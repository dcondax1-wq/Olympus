"""Foundry wave 2, lane s-volbreak: volatility breakouts as SWING rules (paper research only). Rules: PREREG.md (5b53cf56).

    python -X utf8 research/foundry/s-volbreak/run.py            # 5m (default)
    python -X utf8 research/foundry/s-volbreak/run.py --tf 1m    # when the NT 1-minute history is built (H.span_1m)
    python -X utf8 research/foundry/s-volbreak/run.py --quick    # no placebos (smoke)
    python -X utf8 research/foundry/s-volbreak/run.py --set 2    # PREREG2: single CME session forms (MFFU fit)
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TF = "1m" if "--tf" in sys.argv and sys.argv[sys.argv.index("--tf") + 1] == "1m" else "5m"
QUICK = "--quick" in sys.argv
SET = 2 if "--set" in sys.argv and sys.argv[sys.argv.index("--set") + 1] == "2" else 1
N_VARIANTS = 36 if SET == 2 else 18                              # PREREG2: 18 new on top of PREREG's 18
N_PLACEBO = 200
RISK = 250.0
TICK = 0.25
PROP_NOTE = ("fits every MFFU account (one CME session 18:00 -> flat 16:05 ET, no weekend)" if SET == 2 else
             "needs overnight + weekend holds: no MFFU account allows it (intraday only, flat 16:10 ET)")
SIM = (lambda sig, sym: H.simulate_1m(sig, sym, one_at_a_time=True)) if TF == "1m" else \
      (lambda sig, sym: H.simulate(sig, sym, one_at_a_time=True))


# ------------------------------------------------------------------------------------------------ data
_cache = {}


def ctx(sym):
    """Daily RTH table + per-day bar arrays of the trigger timeframe."""
    if sym in _cache:
        return _cache[sym]
    dt = H.day_table(sym).dropna(subset=["o", "h", "l", "c"]).copy()
    b = H.load_bars(sym, TF)
    r = b[b.rth]
    days = list(dt.index)
    per = {}
    for d, g in r.groupby("day"):
        per[pd.Timestamp(d)] = (g["t"].to_numpy(np.int64), g["open"].to_numpy(float), g["high"].to_numpy(float),
                                g["low"].to_numpy(float), g["mod"].to_numpy(int))
    # 5m RTH open bar / last RTH bar per day (time exits are 5m-bar based in both modes)
    b5 = H.load_bars(sym, "5m")
    r5 = b5[b5.rth]
    first = r5.groupby("day")["t"].min()
    o930 = r5.groupby("day")["open"].first()
    last = r5[r5["mod"] <= 955].groupby("day")["t"].max()       # the 15:55 bar (or the last bar on a half day)
    dt["t_open"] = first.reindex(dt.index).to_numpy()
    dt["o930"] = o930.reindex(dt.index).to_numpy()
    dt["t_last"] = last.reindex(dt.index).to_numpy()
    _cache[sym] = (dt.dropna(subset=["t_open"]), per, days)
    return _cache[sym]


def step(tf):
    return 60 if tf == "1m" else 300


def stop_trigger(per_day, up, dn):
    """OCO buy stop at up / sell stop at dn on the day's RTH bars (trigger bar starts 09:30..15:50 for 5m).
    Returns (side, signal time = the next bar's start) or None. Both in one bar = skipped day."""
    if per_day is None:
        return None
    t, o, h, l, m = per_day
    lim = 955 - (step(TF) // 60)                                  # last trigger bar so the fill bar starts <= 15:55
    for i in range(len(t)):
        if m[i] > lim:
            break
        hu = up is not None and h[i] >= up
        hd = dn is not None and l[i] <= dn
        if hu and hd:
            return None
        if hu or hd:
            return (1 if hu else -1), int(t[i]) + step(TF)
    return None


def qty_for(dist_pts, sym):
    pv = H.pv_of(sym)
    return float(max(1, int(np.floor(RISK / (dist_pts * pv))))) if dist_pts > 0 else 1.0


# ------------------------------------------------------------------------------------------------ strategies
def wvb(sym, k=0.5, max_opens=10):
    dt, per, _ = ctx(sym)
    rows = []
    idx = list(dt.index)
    opens = dt["o930"].to_numpy(float)
    topen = dt["t_open"].to_numpy(np.int64)
    for j in range(1, len(idx)):
        d = idx[j]
        rng = dt["h"].iloc[j - 1] - dt["l"].iloc[j - 1]
        op = opens[j]
        if not rng > 0 or np.isnan(op):
            continue
        up, dn = op + k * rng, op - k * rng
        tr = stop_trigger(per.get(d), up, dn)
        if not tr:
            continue
        side, ts = tr
        lvl = up if side == 1 else dn
        stop = op - side * TICK
        fill_ref = lvl                                               # profit test vs the trigger level (fill estimate)
        ex = None
        for q in range(j + 1, min(j + 1 + max_opens, len(idx))):
            if (opens[q] - fill_ref) * side > 0 or q == j + max_opens:
                ex = int(topen[q])
                break
        if ex is None:
            continue
        rows.append({"time": ts, "side": side, "stop": stop, "exit_time": ex, "qty": qty_for(abs(lvl - stop), sym)})
    return pd.DataFrame(rows)


def nr_swing(sym, n=7, inside=False, hold=3):
    dt, per, _ = ctx(sym)
    idx = list(dt.index)
    H_, L_ = dt["h"].to_numpy(float), dt["l"].to_numpy(float)
    R = H_ - L_
    tlast = dt["t_last"].to_numpy(np.int64)
    rows = []
    for j in range(n - 1, len(idx) - 1):                             # j = setup day, j+1 = entry day
        if R[j] > R[j - n + 1:j + 1].min() or not R[j] > 0:
            continue
        if inside and not (H_[j] <= H_[j - 1] and L_[j] >= L_[j - 1]):
            continue
        up, dn = H_[j] + TICK, L_[j] - TICK
        tr = stop_trigger(per.get(idx[j + 1]), up, dn)
        if not tr:
            continue
        side, ts = tr
        q = j + hold                                                 # hold sessions counting the entry day (j+1)
        if q >= len(idx):
            continue
        stop = dn if side == 1 else up
        rows.append({"time": ts, "side": side, "stop": stop, "exit_time": int(tlast[q]), "qty": qty_for(up - dn, sym)})
    return pd.DataFrame(rows)


def _channel_rules(sym, mid, upper, lower):
    dt, _, _ = ctx(sym)
    C, H_, L_ = dt["c"].to_numpy(float), dt["h"].to_numpy(float), dt["l"].to_numpy(float)
    topen, o930 = dt["t_open"].to_numpy(np.int64), dt["o930"].to_numpy(float)
    rows = []
    n = len(C)
    for j in range(n - 1):
        if np.isnan(upper[j]) or np.isnan(lower[j]):
            continue
        side = 1 if C[j] > upper[j] else (-1 if C[j] < lower[j] else 0)
        if not side:
            continue
        stop = (L_[j] - TICK) if side == 1 else (H_[j] + TICK)
        ex = None
        for q in range(j + 1, n - 1):                                # entry at open j+1; first close q >= j+1 back through mid
            if (C[q] - mid[q]) * side < 0:
                ex = int(topen[q + 1])
                break
        if ex is None:
            continue
        rows.append({"time": int(topen[j + 1]), "side": side, "stop": stop, "exit_time": ex,
                     "qty": qty_for(abs(o930[j + 1] - stop), sym)})
    return pd.DataFrame(rows)


def kc10(sym, n=10):
    dt, _, _ = ctx(sym)
    tp = (dt["h"] + dt["l"] + dt["c"]) / 3
    mid = tp.rolling(n).mean()
    band = (dt["h"] - dt["l"]).rolling(n).mean()
    return _channel_rules(sym, mid.to_numpy(), (mid + band).to_numpy(), (mid - band).to_numpy())


def atrc(sym, mult=2.0, n_ema=20, n_atr=10):
    dt, _, _ = ctx(sym)
    pc = dt["c"].shift(1)
    trr = pd.concat([dt["h"] - dt["l"], (dt["h"] - pc).abs(), (dt["l"] - pc).abs()], axis=1).max(axis=1)
    atr = trr.ewm(alpha=1 / n_atr, adjust=False, min_periods=n_atr).mean()        # Wilder
    mid = dt["c"].ewm(span=n_ema, adjust=False, min_periods=n_ema).mean()
    return _channel_rules(sym, mid.to_numpy(), (mid + mult * atr).to_numpy(), (mid - mult * atr).to_numpy())


STRATS = [
    ("WVB", "Williams volatility breakout, swing (first profitable open)", "Larry Williams, Long-Term Secrets to Short-Term Trading (1999)",
     wvb, {"k": 0.5}, [{"k": 0.4}, {"k": 0.6}]),
    ("NR7S", "Crabel NR7 breakout, 3-session hold", "Toby Crabel, Day Trading with Short Term Price Patterns and ORB (1990)",
     nr_swing, {"n": 7, "hold": 3}, [{"n": 7, "hold": 2}, {"n": 7, "hold": 4}]),
    ("NR4S", "Crabel NR4 breakout, 3-session hold", "Toby Crabel (1990)",
     nr_swing, {"n": 4, "hold": 3}, [{"n": 4, "hold": 2}, {"n": 4, "hold": 4}]),
    ("IDNR4S", "ID/NR4 breakout, 3-session hold", "Crabel (1990); Raschke & Connors, Street Smarts (1995)",
     nr_swing, {"n": 4, "inside": True, "hold": 3}, [{"n": 4, "inside": True, "hold": 2}, {"n": 4, "inside": True, "hold": 4}]),
    ("KC10", "Keltner 10-day moving-average rule (daily)", "Chester Keltner, How to Make Money in Commodities (1960)",
     kc10, {"n": 10}, [{"n": 8}, {"n": 12}]),
    ("ATRC", "ATR channel breakout EMA20 +/- 2 ATR10 (daily)", "modern Keltner channel (StockCharts / L. Raschke default)",
     atrc, {"mult": 2.0}, [{"mult": 1.5}, {"mult": 2.5}]),
]


# ------------------------------------------------------------------------------------------------ PREREG2: single CME session
_scache = {}


def ctx_sess(sym):
    """Per CME day D (18:00 D-1 -> 16:55 D): trigger-TF bars, the 18:00 open, the 16:05 exit bar, the full-session H / L."""
    if sym in _scache:
        return _scache[sym]
    b = H.load_bars(sym, TF)
    per = {}
    for d, g in b.groupby("day"):
        per[pd.Timestamp(d)] = (g["t"].to_numpy(np.int64), g["open"].to_numpy(float), g["high"].to_numpy(float),
                                g["low"].to_numpy(float), g["mod"].to_numpy(int))
    b5 = H.load_bars(sym, "5m")
    g5 = b5.groupby("day")
    info = pd.DataFrame({"t0": g5["t"].min(), "o0": g5["open"].first(), "sh": g5["high"].max(), "sl": g5["low"].min()})
    late = b5[(b5["mod"] >= 965) & (b5["mod"] < 1080)].groupby("day")["t"].min()
    info["tx"] = late.reindex(info.index)
    info["tx"] = info["tx"].fillna(g5["t"].max())                # half day: the last bar of the session
    info.index = pd.to_datetime(info.index)
    _scache[sym] = (info, per)
    return _scache[sym]


def stop_trigger_sess(per_day, up, dn):
    """OCO stops over the whole session; trigger bars from 18:00 up to the bar before 15:55 (fill bar <= 15:55)."""
    if per_day is None:
        return None
    t, o, h, l, m = per_day
    lim = 955 - (step(TF) // 60)
    for i in range(len(t)):
        if lim < m[i] < 1080:
            break                                               # past 15:50 on day D
        hu = up is not None and h[i] >= up
        hd = dn is not None and l[i] <= dn
        if hu and hd:
            return None
        if hu or hd:
            return (1 if hu else -1), int(t[i]) + step(TF)
    return None


def wvbd(sym, k=0.5):
    info, per = ctx_sess(sym)
    idx = list(info.index)
    rows = []
    for j in range(1, len(idx)):
        d = idx[j]
        rng = info["sh"].iloc[j - 1] - info["sl"].iloc[j - 1]
        op = info["o0"].iloc[j]
        if not rng > 0:
            continue
        up, dn = op + k * rng, op - k * rng
        tr = stop_trigger_sess(per.get(d), up, dn)
        if not tr:
            continue
        side, ts = tr
        lvl = up if side == 1 else dn
        stop = op - side * TICK
        rows.append({"time": ts, "side": side, "stop": stop, "exit_time": int(info["tx"].iloc[j]), "qty": qty_for(abs(lvl - stop), sym)})
    return pd.DataFrame(rows)


def nr_day(sym, n=7, inside=False):
    dt, _, _ = ctx(sym)
    info, per = ctx_sess(sym)
    idx = list(dt.index)
    H_, L_ = dt["h"].to_numpy(float), dt["l"].to_numpy(float)
    R = H_ - L_
    rows = []
    for j in range(n - 1, len(idx) - 1):
        if R[j] > R[j - n + 1:j + 1].min() or not R[j] > 0:
            continue
        if inside and not (H_[j] <= H_[j - 1] and L_[j] >= L_[j - 1]):
            continue
        d = pd.Timestamp(idx[j + 1])
        if d not in info.index:
            continue
        up, dn = H_[j] + TICK, L_[j] - TICK
        tr = stop_trigger_sess(per.get(d), up, dn)
        if not tr:
            continue
        side, ts = tr
        stop = dn if side == 1 else up
        rows.append({"time": ts, "side": side, "stop": stop, "exit_time": int(info.loc[d, "tx"]), "qty": qty_for(up - dn, sym)})
    return pd.DataFrame(rows)


def _channel_day(sym, upper, lower):
    dt, _, _ = ctx(sym)
    info, _ = ctx_sess(sym)
    C, H_, L_ = dt["c"].to_numpy(float), dt["h"].to_numpy(float), dt["l"].to_numpy(float)
    idx = list(dt.index)
    rows = []
    for j in range(len(C) - 1):
        if np.isnan(upper[j]) or np.isnan(lower[j]):
            continue
        side = 1 if C[j] > upper[j] else (-1 if C[j] < lower[j] else 0)
        if not side:
            continue
        d = pd.Timestamp(idx[j + 1])
        if d not in info.index:
            continue
        stop = (L_[j] - TICK) if side == 1 else (H_[j] + TICK)
        rows.append({"time": int(info.loc[d, "t0"]), "side": side, "stop": stop, "exit_time": int(info.loc[d, "tx"]),
                     "qty": qty_for(abs(info.loc[d, "o0"] - stop), sym)})
    return pd.DataFrame(rows)


def kc10d(sym, n=10):
    dt, _, _ = ctx(sym)
    tp = (dt["h"] + dt["l"] + dt["c"]) / 3
    mid = tp.rolling(n).mean()
    band = (dt["h"] - dt["l"]).rolling(n).mean()
    return _channel_day(sym, (mid + band).to_numpy(), (mid - band).to_numpy())


def atrcd(sym, mult=2.0, n_ema=20, n_atr=10):
    dt, _, _ = ctx(sym)
    pc = dt["c"].shift(1)
    trr = pd.concat([dt["h"] - dt["l"], (dt["h"] - pc).abs(), (dt["l"] - pc).abs()], axis=1).max(axis=1)
    atr = trr.ewm(alpha=1 / n_atr, adjust=False, min_periods=n_atr).mean()
    mid = dt["c"].ewm(span=n_ema, adjust=False, min_periods=n_ema).mean()
    return _channel_day(sym, (mid + mult * atr).to_numpy(), (mid - mult * atr).to_numpy())


STRATS2 = [
    ("WVBD", "Williams volatility breakout, single CME session (18:00 open +/- 0.5 x prior session range)",
     "Larry Williams, Long-Term Secrets to Short-Term Trading (1999)", wvbd, {"k": 0.5}, [{"k": 0.4}, {"k": 0.6}]),
    ("NR7D", "Crabel NR7 breakout, next CME session only", "Toby Crabel (1990)", nr_day, {"n": 7}, [{"n": 6}, {"n": 8}]),
    ("NR4D", "Crabel NR4 breakout, next CME session only", "Toby Crabel (1990)", nr_day, {"n": 4}, [{"n": 3}, {"n": 5}]),
    ("IDNR4D", "ID/NR4 breakout, next CME session only", "Crabel (1990); Raschke & Connors, Street Smarts (1995)",
     nr_day, {"n": 4, "inside": True}, [{"n": 3, "inside": True}, {"n": 5, "inside": True}]),
    ("KC10D", "Keltner 10-day rule signal, one CME session", "Chester Keltner (1960)", kc10d, {"n": 10}, [{"n": 8}, {"n": 12}]),
    ("ATRCD", "ATR channel EMA20 +/- 2 ATR10 signal, one CME session", "modern Keltner channel", atrcd, {"mult": 2.0},
     [{"mult": 1.5}, {"mult": 2.5}]),
]


# ------------------------------------------------------------------------------------------------ prop eval
def eval_odds(tr, target, max_loss, soft, horizon=None):
    """Rolling start every trading day; closed-trade $ (already sized to $250 risk) booked on the EXIT day; EOD trailing floor
    locks at +$100; soft daily stop pauses the rest of that day. Paths still open at the data end are not counted."""
    if len(tr) == 0:
        return None, None
    days = [str(d.date()) for d in sorted(set(H.load_bars("NQ", "5m")["day"])) if pd.Timestamp("2021-10-18") <= d <= pd.Timestamp(H.END)]
    xd = (pd.to_datetime(tr["exit_t"], unit="s", utc=True).dt.tz_convert(H.ET) + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
    t = tr.assign(d=xd.values)
    by = {k: g.sort_values("exit_t")["usd"].to_numpy(float) for k, g in t.groupby("d")}
    res = []
    for s in range(len(days)):
        bal, hi, floor, out, n = 0.0, 0.0, -max_loss, None, 0
        for d in days[s:]:
            n += 1
            if horizon and n > horizon:
                out = "timeout"
                break
            dp = 0.0
            for x in by.get(d, ()):
                if dp <= -soft:
                    continue
                bal += x
                dp += x
                if bal <= floor:
                    out = "fail"
                    break
            if out:
                break
            if bal >= target:
                out = "pass"
                break
            hi = max(hi, bal)
            floor = min(max(floor, hi - max_loss), 100.0)
        if out:
            res.append((out, n))
    if not res:
        return None, None
    p = [n for o, n in res if o == "pass"]
    return round(100 * len(p) / len(res), 1), (int(np.median(p)) if p else None)


def evals(tr):
    p50, d50 = eval_odds(tr, 3000.0, 2000.0, 1000.0)
    p25, d25 = eval_odds(tr, 1500.0, 1000.0, 600.0)
    p50_40, _ = eval_odds(tr, 3000.0, 2000.0, 1000.0, horizon=40)
    p25_40, _ = eval_odds(tr, 1500.0, 1000.0, 600.0, horizon=40)
    return {"p50k": p50, "days50k": d50, "p25k": p25, "days25k": d25, "p50k_40d": p50_40, "p25k_40d": p25_40,
            "prices": "Builder 50K $91.80; 25K $63 / $43; Rapid 25K $97.20"}


# ------------------------------------------------------------------------------------------------ scoring
def periods(tr, sym):
    st = H.stats(tr, sym=sym)
    out = []
    for name, _, _ in H.PERIODS:
        r = st.loc[name]
        out.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]),
                    "pf": float(r["PF"]) if pd.notna(r["PF"]) else None, "net": float(r["net$"]), "usd_month": float(r["$/mo"]),
                    "max_dd": float(r["maxDD$"]), "win_pct": float(r["win%"]) if pd.notna(r["win%"]) else None})
    return out, st


def pf_span(tr, a, z):
    d = pd.to_datetime(tr["day"].astype(str))
    x = tr.loc[((d >= a) & (d <= z)).to_numpy(), "usd"].to_numpy(float)
    return round(H._pf(x), 3) if len(x) else None, round(float(x.sum()), 0)


def run_one(sid, name, src, fn, kw, nbrs):
    print(f"== {sid} {name}", flush=True)
    sig = fn("NQ", **kw)
    tr = SIM(sig, "NQ")
    tr.to_csv(os.path.join(HERE, f"trades_{sid}_NQ.csv"), index=False)
    per, st = periods(tr, "NQ")
    print(H.report(tr, title=f"{sid} NQ ($250 risk sizing)", sym="NQ"), flush=True)
    if QUICK:
        pdir = ptim = {"p": None}
    else:
        pl = H.placebo_1m if TF == "1m" else H.placebo
        pdir = pl(sig, "NQ", N_PLACEBO, "direction", sim_kw={"one_at_a_time": True})
        ptim = pl(sig, "NQ", N_PLACEBO, "time", sim_kw={"one_at_a_time": True})
    ds = H.deflated_sharpe(H.daily(tr, sym="NQ"), N_VARIANTS) if len(tr) else {}
    print("placebo side", pdir, "\nplacebo time", ptim, "\nDSR", ds, flush=True)
    nb = []
    for k in nbrs:
        t2 = SIM(fn("NQ", **k), "NQ")
        p2, _ = periods(t2, "NQ")
        nb.append({"params": k, "net_2021_25": p2[0]["net"], "pf_2021_25": p2[0]["pf"], "periods": p2})
    tes = SIM(fn("ES", **kw), "ES")
    tes.to_csv(os.path.join(HERE, f"trades_{sid}_ES.csv"), index=False)
    pes, _ = periods(tes, "ES") if len(tes) else ([], None)
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum() if len(tr) else pd.Series(dtype=float)
    tot = float(m.sum())
    msh = round(float(m.max() / tot), 3) if tot > 0 else None
    ev = evals(tr)
    corr = H.corr_with_current(H.daily(tr, sym="NQ")) if len(tr) else {}
    pf_old, _ = pf_span(tr, "2021-10-01", "2025-12-31")
    pf_26, net_26 = pf_span(tr, "2026-01-01", H.END)
    hold_h = float(((tr["exit_t"] - tr["entry_t"]) / 3600).median()) if len(tr) else None
    # tiers
    nets_ok = all(p["net"] > 0 and p["trades"] > 0 for p in per)
    pf_ok = all((p["pf"] or 0) >= 1.15 for p in per)
    nb_ok = all(x["net_2021_25"] > 0 for x in nb)
    es_ok = bool(pes) and pes[0]["net"] > 0
    ps, pt = pdir.get("p"), ptim.get("p")
    fails = []
    if not nets_ok:
        fails.append("net <= 0 in " + ", ".join(p["name"] for p in per if not p["net"] > 0))
    if not pf_ok:
        fails.append("PF < 1.15 in " + ", ".join(p["name"] for p in per if not (p["pf"] or 0) >= 1.15))
    if ps is None or ps >= 0.05:
        fails.append(f"placebo side p {ps}")
    if pt is None or pt >= 0.05:
        fails.append(f"placebo time p {pt}")
    if not ds.get("dsr", 0) >= 0.95:
        fails.append(f"DSR {ds.get('dsr')}")
    if not es_ok:
        fails.append(f"ES Apr-Dec 2025 net {pes[0]['net'] if pes else None}")
    if not nb_ok:
        fails.append("a neighbour loses 2021-25 (" + ", ".join(f"{x['params']} {x['net_2021_25']:+.0f}" for x in nb) + ")")
    if msh is None or msh > 0.4:
        fails.append(f"month share {msh}")
    strong = not fails
    watch = (nets_ok and (pf_old or 0) >= 1.10 and (pf_26 or 0) >= 1.10 and nb_ok
             and ((ps is not None and ps < 0.10) or (pt is not None and pt < 0.10)))
    verdict = "STRONG" if strong else ("WATCH" if watch else "FAIL")
    return {"id": sid, "name": name, "source": src, "family": "volatility breakout (single session)" if SET == 2 else "volatility breakout (swing)", "data": f"NQ/ES {TF} TradingView exports, harness",
            "params": kw, "neighbours": nb, "variants": 3, "periods": per,
            "es": {"net_2021_25": pes[0]["net"] if pes else None, "note": "ES = 2025-04-14..2025-12-31 (all ES 5m there is)", "periods": pes},
            "placebo_p_side": ps, "placebo_p_time": pt, "dsr": ds.get("dsr"), "dsr_detail": ds, "month_share_max": msh,
            "pf_2021_25": pf_old, "pf_2026": pf_26, "net_2026": net_26, "median_hold_hours": hold_h,
            "eval": ev, "corr_live": corr, "prop_note": PROP_NOTE, "by_year": st.attrs.get("by_year"),
            "all": {k: (float(v) if pd.notna(v) else None) for k, v in st.loc["ALL"].to_dict().items()},
            "verdict": verdict, "why": "; ".join(fails) if fails else "passes every STRONG line"}


def main():
    strats = STRATS2 if SET == 2 else STRATS
    only = [a for a in sys.argv[1:] if a in {s[0] for s in strats}]
    res = [run_one(*s) for s in strats if not only or s[0] in only]
    suf = ("2" if SET == 2 else "") + ("" if TF == "5m" else "_1m") + ("_quick" if QUICK else "") + ("_" + "_".join(only) if only else "")
    json.dump(res, open(os.path.join(HERE, f"results{suf}.json"), "w"), indent=1, default=str)
    for r in res:
        p = r["periods"]
        print(f"{r['id']:7s} {r['verdict']:6s} net " + " / ".join(f"{x['net']:+.0f}" for x in p) + "  PF " +
              " / ".join(str(x["pf"]) for x in p) + f"  p {r['placebo_p_side']}/{r['placebo_p_time']} dsr {r['dsr']}  | {r['why']}")


if __name__ == "__main__":
    main()
