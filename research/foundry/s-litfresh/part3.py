"""Part 3: data seam at Oct 16 + independent rebuild of the FRESH trades from 1m bars + replay vs live fills. -> part3.json"""
from __future__ import annotations
import collections, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
from engine import lit
from tools import lit_final as F

M, LIVE = B.M, B.LIVE
OUT = {}
# ---- 1) bar grid per period: 5m bars per trading day, bars in 02-08 (72 expected), duplicates, off-grid stamps
d5 = pd.read_csv("data/NQ_5m.csv"); d1 = pd.read_csv("data/NQ_1m.csv")
OUT["dup_5m"] = int(d5.time.duplicated().sum()); OUT["dup_1m"] = int(d1.time.duplicated().sum())
OUT["offgrid_5m"] = int((d5.time % 300 != 0).sum()); OUT["offgrid_1m"] = int((d1.time % 60 != 0).sum())
B1 = F.bars(M, "1m")
grid = {}
for sp in ("H1", "H2", "FRESH"):
    a, z = B.SPANS[sp]
    n5, nw, full, gaps = [], [], 0, 0
    days = [(k, d, s, e) for k, (d, s, e) in enumerate(M.days) if a <= str(d) <= z and str(d) in set(B.ALL)]
    for k, d, s, e in days:
        mod = M.mod[s:e]
        n5.append(e - s); nw.append(int(((mod >= 120) & (mod < 480)).sum()))
        full += k in B1.full
        dt = np.diff(M.t[s:e]); gaps += int(((dt > 300) & (dt < 3600)).sum())   # holes inside the session (not the halt)
    grid[sp] = {"days": len(days), "bars5_med": float(np.median(n5)), "win_bars_med": float(np.median(nw)),
                "win_full_share": round(100 * np.mean([x == 72 for x in nw]), 1), "1m_full_days_pct": round(100 * full / max(1, len(days)), 1),
                "holes_5_60min": gaps}
OUT["grid"] = grid
# ---- 2) volume step (MNQ volume after the seam) and wick size (high-low of 5m bars vs ATR-free: range / |close-open|)
d5["day"] = pd.to_datetime(d5.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
d5["rng"] = d5.high - d5.low; d5["body"] = (d5.close - d5.open).abs(); d5["wick"] = d5.rng - d5.body
ws = {}
for sp in ("H1", "H2", "FRESH"):
    a, z = B.SPANS[sp]; x = d5[(d5.day >= a) & (d5.day <= z)]
    ws[sp] = {"vol_med": float(x.volume.median()), "wick_share": round(float((x.wick / x.rng.replace(0, np.nan)).mean()), 3),
              "rng_med": float(x.rng.median())}
OUT["bars_shape"] = ws
# MNQ vs NQ in the TV era (same minutes, the TV MNQ1! export overlap): wick bias
mq = pd.read_csv("data/tv_exports/MNQ1_5m_ETH_badj_2026-10-16.csv").rename(columns=str.lower)
mm = mq.merge(d5[["time", "open", "high", "low", "close", "day"]], on="time", suffixes=("_m", "_n"))
mm["off"] = mm.groupby("day")["close_m"].transform("median") - mm.groupby("day")["close_n"].transform("median")
mm["off"] = (mm.close_m - mm.close_n).groupby(mm.day).transform("median")     # per-day basis (the two exports roll-adjust differently)
off = float(mm.off.median())
OUT["mnq_vs_nq_tv"] = {"bars": len(mm), "offset_med": off, "high_bias": round(float((mm.high_m - mm.off - mm.high_n).mean()), 3),
                       "low_bias": round(float((mm.low_m - mm.off - mm.low_n).mean()), 3),
                       "range_bias": round(float(((mm.high_m - mm.low_m) - (mm.high_n - mm.low_n)).mean()), 3),
                       "from": str(pd.to_datetime(mm.time.min(), unit="s").date()), "to": str(pd.to_datetime(mm.time.max(), unit="s").date())}
# ---- 3) roll check around NQZ26 -> NQH27 (12-11): biggest 5m open gap vs prior close in Dec
dd = d5[(d5.day >= "2026-12-08") & (d5.day <= "2026-12-14")].copy()
dd["jump"] = dd.open - dd.close.shift()
j = dd.loc[dd.jump.abs().idxmax()]
OUT["roll_dec11"] = {"max_jump_pts": float(j.jump), "at": str(pd.to_datetime(j.time, unit="s", utc=True).tz_convert("America/New_York")),
                     "atr_then": float(np.nanmean(M.atr[np.searchsorted(M.t, j.time) - 12: np.searchsorted(M.t, j.time)]))}

# ---- 4) independent rebuild of every FRESH trade from the 1m bars (own code: no engine call)
T = B.live_trades()
FR = [t for t in T if B.span_of(t["day"]) == "FRESH"]
# add the last 6 H2 trades so 20 are rebuilt
H2 = [t for t in T if B.span_of(t["day"]) == "H2"][-6:]
d1 = d1.drop_duplicates("time").sort_values("time").reset_index(drop=True)
t1 = d1.time.to_numpy(); o1, h1, l1, c1 = (d1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
et1 = pd.to_datetime(t1, unit="s", utc=True).tz_convert("America/New_York"); mod1 = (et1.hour * 60 + et1.minute).to_numpy()
rb = []
for t in H2 + FR:
    d = t["dir"]; e = float(t["entry_px"]); s = float(t["stop_px"]); g = float(t["target_px"]); risk = abs(e - s)
    k = int(np.searchsorted(t1, int(t["entry_t"])))
    fill_ok = bool(l1[k] - 0.25 <= e <= h1[k] + 0.25) if k < len(t1) and t1[k] == int(t["entry_t"]) else None
    # walk: stop / target / 1R (breakeven trigger) from the bar after the fill bar (fill bar: stop only, as the engine)
    first, be_t, stop_t, tgt_t = None, None, None, None
    for q in range(k, min(k + 1000, len(t1))):
        if mod1[q] >= 955 and mod1[q] < 1080:
            first = first or "EOD"; break
        hit_s = (l1[q] <= s) if d == 1 else (h1[q] >= s)
        hit_g = ((h1[q] >= g) if d == 1 else (l1[q] <= g)) and q > k
        hit_1r = ((h1[q] >= e + risk) if d == 1 else (l1[q] <= e - risk)) and q > k
        if hit_s and stop_t is None:
            stop_t = int(t1[q]); first = first or "STOP"
        if hit_g and tgt_t is None:
            tgt_t = int(t1[q]); first = first or "TARGET"
        if hit_1r and be_t is None:
            be_t = int(t1[q])
        if first:
            break
    raw = first
    pen = None
    if stop_t is not None:          # how far price went past the stop within 30 min of the stop bar (ticks): would NQ wicks (0.3 pt smaller) still stop it?
        q0 = int(np.searchsorted(t1, stop_t)); seg = slice(q0, q0 + 30)
        pen = round(((s - l1[seg].min()) if d == 1 else (h1[seg].max() - s)) / 0.25, 1)
    eng = t["exit"]
    # agreement: engine exit explained by the rebuild (BE needs 1R before the stop; CUT_T15 = 15-min check, EOD = flat 15:55)
    if eng == "STOP":
        agree = raw == "STOP" and (be_t is None or be_t >= (stop_t or 0))
    elif eng == "TARGET":
        agree = raw == "TARGET"
    elif eng == "BE":
        agree = be_t is not None and (stop_t is None or be_t < stop_t or raw == "STOP")
    else:
        agree = True
    rb.append({"day": t["day"], "sp": B.span_of(t["day"]), "et": str(pd.Timestamp(int(t["entry_t"]), unit="s", tz="UTC").tz_convert("America/New_York"))[11:16],
               "side": "L" if d == 1 else "S", "entry": e, "stop": s, "target": g, "risk": round(risk, 2), "qty": t["qty"],
               "fill_in_bar": fill_ok, "engine_exit": eng, "rebuild_first": raw, "one_R_before_stop": bool(be_t and (stop_t is None or be_t < stop_t)),
               "agree": bool(agree), "stop_pen_ticks_30m": pen, "pnl": t["pnl"], "r": t.get("r"), "mfe": t.get("mfe")})
OUT["rebuild"] = rb
OUT["rebuild_agree"] = f"{sum(r['agree'] for r in rb)}/{len(rb)}"
OUT["fill_ok"] = f"{sum(1 for r in rb if r['fill_in_bar'])}/{len(rb)}"
# replay vs live fills (d-review trades_labeled.csv, contract prices: +276.75 before the 12-11 roll).
# The fills are real, so the file stays on the machine that made it (review.py); without it this part is skipped.
LV_DAYS = ("2026-10-19", "2026-10-27", "2026-10-28", "2026-11-16", "2026-12-03", "2026-12-15", "2026-12-22")
LV, _csv = [], os.path.join(B.HERE, "..", "..", "discretion", "d-review", "trades_labeled.csv")
if os.path.isfile(_csv):
    _t = pd.read_csv(_csv)
    _t = _t[(_t.bot == "LIT") & _t.src.isin(["live", "paper"]) & _t.day.isin(LV_DAYS)].drop_duplicates("day")
    LV = [(x.day, float(x.entry), float(x.stop), x.exit, x.src) for x in _t.itertuples()]
else:
    print("live vs replay skipped: trades_labeled.csv is not on this machine (run d-review/review.py)")
cmp_ = []
for day, e, s_, ex, src in LV:
    adj = 276.75 if day < "2026-12-11" else 0.0
    r = next((x for x in rb if x["day"] == day), None)
    cmp_.append({"day": day, "src": src, "live_exit": ex,   # tick differences only: no real fill price in a public file
                 "replay_entry": r and r["entry"], "replay_stop": r and r["stop"], "replay_exit": r and r["engine_exit"],
                 "entry_diff_ticks": r and round((e + adj - r["entry"]) / 0.25, 1), "stop_diff_ticks": r and round((s_ + adj - r["stop"]) / 0.25, 1)})
OUT["live_vs_replay"] = cmp_
OUT["data_last_bar"] = str(pd.to_datetime(int(d5.time.max()), unit="s", utc=True).tz_convert("America/New_York"))
json.dump(OUT, open(os.path.join(B.HERE, "part3.json"), "w"), indent=1, default=str)
for k, v in OUT.items():
    if k != "rebuild":
        print(k, v)
for r in rb:
    print(r)
