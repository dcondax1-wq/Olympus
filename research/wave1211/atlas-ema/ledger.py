"""WAVE 1211 lane atlas-ema: every ATLAS London EMA pullback trade + the shared feature set + a cause per loser.
PAPER RESEARCH ONLY (DESIGN.md, committed before this ran). Writes ledger.csv.gz, ledger_meta.json here.

    python -X utf8 research/wave1211/atlas-ema/ledger.py
"""
from __future__ import annotations

import bisect
import collections
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools import retail_standalone as RS  # noqa: E402
from tools import second_ema as SE  # noqa: E402

TICK, PV, COMM = 0.25, 2.0, 1.90
COSTS = {"bt": (11.0, 9.0), "meas": (4.9, 1.0)}    # extra ticks beyond the stored 1-tick fills: entry / non-target exit
PACK = os.path.join(ROOT, "research", "aegis", "autopsy", "pc_pack_mnq_5m_2026-12-03_09.csv")


def frame():
    df = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    info = {"pack": None}
    if os.path.exists(PACK):
        pk = pd.read_csv(PACK, comment="#")[["time", "open", "high", "low", "close", "volume"]]
        ov = df.merge(pk, on="time", suffixes=("", "_p"))
        if len(ov) >= 20:
            off = (ov["close"] - ov["close_p"]).values
            info["pack"] = {"overlap_bars": int(len(ov)), "offset_mean": round(float(off.mean()), 3), "offset_sd": round(float(off.std()), 3)}
            if off.std() <= 1.0:
                add = pk[pk["time"] > df["time"].max()].copy()
                for c in ("open", "high", "low", "close"):
                    add[c] = add[c] + float(np.median(off))
                df = pd.concat([df, add], ignore_index=True)
                info["pack"]["appended_bars"] = int(len(add))
    return df, info


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def rsi(c, n=14):
    dlt = np.diff(c, prepend=c[0])
    up = pd.Series(np.maximum(dlt, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.maximum(-dlt, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    return 100 - 100 / (1 + up / np.maximum(dn, 1e-9))


def macd_hist(c):
    m = ema(c, 12) - ema(c, 26)
    return m - ema(m, 9)


def main():
    df, info = frame()
    RS.load_frame(df)
    d = SE.load()
    # VIX ends 2026-12-03 in data/: the Dec 9 session's prior close (Dec 8) is backed out of the LIVE trade's VIX-band target
    # (DEC9_AUTOPSY.md row 14: 26,325.25 from open18) -> VIX 21.83; Dec 4 / Dec 8 keep the stale Dec 3 close (flagged)
    import math
    for s_, day_ in enumerate(d["days"]):
        if str(day_) == "2026-12-09":
            vm = d["open18"][s_] - 26325.25
            d["vix"][s_] = round(vm / d["open18"][s_] * math.sqrt(252) * 100, 2)
            d["vmove"][s_] = vm
            info["dec9_vix_implied"] = d["vix"][s_]
    cfg = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]["ema_lon_vix"]
    E, X = dict(cfg["entry"]), dict(cfg["exit"])
    U = SE.trades_of(E, X, span=("2021-11-01", "2026-12-31"))
    cand = SE.candidates()
    ck = {(int(r.ei), int(r.dir)): r for r in cand.itertuples(index=False)}
    n = d["n"]
    o, h, l, c, sid, mod = d["o"], d["h"], d["l"], d["c"], d["sid"], d["mod"]
    days = d["days"]
    # ---------------- 5m indicators
    I5 = {"e9": ema(c, 9), "e21": ema(c, 21), "e50": ema(c, 50), "e200": ema(c, 200)}
    atr5 = d["atr"]
    mh5 = macd_hist(c) / atr5
    rsi5 = rsi(c)
    adx5 = SE.adx({"h": h, "l": l, "c": c})
    # ---------------- HTF (closed bars only, RS.to5)
    HT = {}
    for tf, nm in ((15, "15m"), (60, "1h")):
        H = RS.htf(tf)
        hc = H["c"]
        a = RS.atr(H)
        ee = {p: ema(hc, p) for p in (9, 21, 50, 200)}
        HT[nm] = {f"side{p}": RS.to5(H, np.sign(hc - ee[p])) for p in ee}
        HT[nm]["stack"] = RS.to5(H, np.where((ee[9] > ee[21]) & (ee[21] > ee[50]) & (ee[50] > ee[200]), 1,
                                             np.where((ee[9] < ee[21]) & (ee[21] < ee[50]) & (ee[50] < ee[200]), -1, 0)).astype(float))
        HT[nm]["mh"] = RS.to5(H, macd_hist(hc) / a)
        if nm == "1h":
            sl = (ee[50] - np.r_[np.full(3, np.nan), ee[50][:-3]]) / a
            HT[nm]["slope50"] = RS.to5(H, sl)
            HT[nm]["rsi"] = RS.to5(H, rsi(hc))
            tr = np.where((hc > ee[50]) & (sl > 0), 1, np.where((hc < ee[50]) & (sl < 0), -1, 0))
            HT[nm]["trend"] = RS.to5(H, tr.astype(float))
    st5 = np.where((I5["e9"] > I5["e21"]) & (I5["e21"] > I5["e50"]) & (I5["e50"] > I5["e200"]), 1,
                   np.where((I5["e9"] < I5["e21"]) & (I5["e21"] < I5["e50"]) & (I5["e50"] < I5["e200"]), -1, 0))
    # ---------------- 1m (2026 only): EMA sides at the last 1m bar closed before entry
    m1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv")).drop_duplicates("time").sort_values("time")
    t1 = m1["time"].values.astype(np.int64)
    c1 = m1["close"].values.astype(float)
    E1 = {p: ema(c1, p) for p in (9, 21, 50, 200)}
    # ---------------- per-session context
    ns = len(days)
    rth = (mod >= 570) & (mod < 960)
    rh = pd.Series(np.where(rth, h, -np.inf)).groupby(sid).max().reindex(range(ns)).values
    rl = pd.Series(np.where(rth, l, np.inf)).groupby(sid).min().reindex(range(ns)).values
    rc = pd.Series(np.where(rth, c, np.nan)).groupby(sid).last().reindex(range(ns)).values
    lastc = pd.Series(c).groupby(sid).last().reindex(range(ns)).values
    first = d["sfirst"]
    rc = pd.Series(rc).ffill().values
    sma20 = pd.Series(rc).rolling(20, min_periods=10).mean().values
    # weeks: ISO week of the session date
    wk = np.array([dt.date.fromisoformat(str(x)).isocalendar()[:2] for x in days])
    wkey = wk[:, 0] * 100 + wk[:, 1]
    sh = pd.Series(h).groupby(sid).max().reindex(range(ns)).values
    slo = pd.Series(l).groupby(sid).min().reindex(range(ns)).values
    wh = pd.Series(sh).groupby(wkey).max()
    wl = pd.Series(slo).groupby(wkey).min()
    uw = sorted(set(wkey.tolist()))
    prevw = {w: (uw[k - 1] if k else None) for k, w in enumerate(uw)}
    tp = (h + l + c) / 3
    vwap = pd.Series(tp * d["v"]).groupby(sid).cumsum().values / np.maximum(pd.Series(d["v"]).groupby(sid).cumsum().values, 1e-9)
    # news (data/news/events.csv high impact; econ_calendar.json covers Dec 2-15 only)
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    ev = ev[ev["impact"] == "high"]
    news = collections.defaultdict(list)
    for a, b in zip(ev["date"], ev["time_et"]):
        hh, mm = str(b).split(":")
        news[str(a)].append(int(hh) * 60 + int(mm))
    # ES (from 2025-04)
    es = pd.read_csv(os.path.join(ROOT, "data", "ES_5m.csv")).drop_duplicates("time").set_index("time")
    rows = []
    for k, u in enumerate(U):
        i, ei, xi, dr = u["sig_i"], u["ei"], u["exit_i"], int(u["dir"])
        s = int(sid[i])
        day = str(days[s])
        q = max(1, min(40, int(500.0 / (u["risk_pts"] * PV))))
        q25 = max(1, min(40, int(250.0 / (u["risk_pts"] * PV))))
        e, sp, risk = u["entry"], u["stop"], u["risk_pts"]
        seg = slice(ei, xi + 1)
        mfe = float(((h[seg] - e) if dr > 0 else (e - l[seg])).max()) / risk
        mae = float(((e - l[seg]) if dr > 0 else (h[seg] - e)).max()) / risk
        ekind = {"STOP": "stop", "TARGET": "target", "BE": "be", "FLAT": "time"}.get(u["exit_kind"], str(u["exit_kind"]).lower())
        r = {"id": f"EMA-{day}-{k}", "strat": "ATLAS", "member": "EMA", "day": day,
             "entry_t": pd.Timestamp(u["entry_t"], unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
             "entry_ts": int(u["entry_t"]), "side": dr, "entry": e, "stop": sp, "target": u["target"], "risk_pts": round(risk, 2),
             "R": u["r"], "q": q, "q25": q25, "mfe_R": round(mfe, 3), "mae_R": round(mae, 3), "hit_1R_first": bool(mfe >= 1.0),
             "bars_held": int(xi - ei + 1), "exit_kind": ekind, "worst_pts": u["worst_pts"]}
        gross = q * PV * u["r"] * risk               # stored: 1 tick in / out + $1.90 per micro
        for cn, (ein, eout) in COSTS.items():
            ext = ein + (0.0 if ekind == "target" else eout)
            r[f"usd_{cn}"] = round(gross - q * PV * TICK * ext, 2)
            r[f"low_{cn}"] = round(min(0.0, r[f"usd_{cn}"], q * (PV * (u["worst_pts"] - ein * TICK)) - q * COMM), 2)
            r[f"usd25_{cn}"] = round(r[f"usd_{cn}"] * q25 / q, 2)
            r[f"low25_{cn}"] = round(r[f"low_{cn}"] * q25 / q, 2)
        r["usd"] = r["usd_bt"]
        # EMA sides
        for p in (9, 21, 50, 200):
            r[f"ema{p}_5m_side"] = int(np.sign(c[i] - I5[f"e{p}"][i]))
            r[f"ema{p}_15m_side"] = int(np.nan_to_num(HT["15m"][f"side{p}"][i]))
            r[f"ema{p}_1h_side"] = int(np.nan_to_num(HT["1h"][f"side{p}"][i]))
        j1 = bisect.bisect_right(t1, int(u["entry_t"]) - 60) - 1
        for p in (9, 21, 50, 200):
            r[f"ema{p}_1m_side"] = int(np.sign(c1[j1] - E1[p][j1])) if j1 >= 200 and int(u["entry_t"]) - t1[j1] <= 600 else None
        r["ema21_5m_slope"] = round(float((I5["e21"][i] - I5["e21"][i - 3]) / atr5[i]), 3)
        r["ema50_1h_slope"] = round(float(HT["1h"]["slope50"][i]), 3)
        r["ema_stack_5m"] = int(st5[i]); r["ema_stack_1h"] = int(np.nan_to_num(HT["1h"]["stack"][i]))
        r["macd_hist_5m"] = round(float(mh5[i]), 3)
        r["macd_hist_15m"] = round(float(HT["15m"]["mh"][i]), 3)
        r["macd_hist_1h"] = round(float(HT["1h"]["mh"][i]), 3)
        # divergence: the pullback extreme (last 12 bars) beyond the prior 13-36 bars' extreme, MACD hist not
        a0, a1 = max(0, i - 36), max(0, i - 12)
        if dr > 0:
            r["macd_div_5m"] = bool(l[a1:i + 1].min() < l[a0:a1].min() and mh5[a1:i + 1].min() > mh5[a0:a1].min())
        else:
            r["macd_div_5m"] = bool(h[a1:i + 1].max() > h[a0:a1].max() and mh5[a1:i + 1].max() < mh5[a0:a1].max())
        r["rsi14_5m"] = round(float(rsi5[i]), 1); r["rsi14_1h"] = round(float(HT["1h"]["rsi"][i]), 1)
        r["atr14_5m_pts"] = round(float(atr5[i]), 2); r["atr14_1d_pts"] = round(float(d["atr_d"][s]), 1)
        r["vix"] = d["vix"][s]; r["vxn"] = d["vxn"][s]; r["adx14_5m"] = round(float(adx5[i]), 1)
        # levels
        f0 = int(first[s])
        onh, onl = float(h[f0:i + 1].max()), float(l[f0:i + 1].min())
        pdh, pdl = (rh[s - 1], rl[s - 1]) if s > 0 else (np.nan, np.nan)
        pw = prevw.get(wkey[s])
        wkh, wkl = (float(wh[pw]), float(wl[pw])) if pw is not None else (np.nan, np.nan)
        unadj = e - d["adj"][ei] if dr else e
        r100 = (np.ceil(unadj / 100) * 100 if dr > 0 else np.floor(unadj / 100) * 100) + d["adj"][ei]
        lv = {"pdh": pdh, "pdl": pdl, "onh": onh, "onl": onl, "wkh": wkh, "wkl": wkl, "vwap": vwap[i], "round100": r100}
        for nm, v in lv.items():
            r[f"dist_{nm}_R"] = round(float((v - e) * dr / risk), 2) if np.isfinite(v) else None
        # room: untouched levels ahead (PDH/PDL/WK not traded through since 18:00; ON extremes are ahead by definition)
        ahead = []
        for nm in ("pdh", "pdl", "onh", "onl", "wkh", "wkl"):
            v = lv[nm]
            if not np.isfinite(v):
                continue
            dist = (v - e) * dr
            if dist <= 0:
                continue
            if nm in ("pdh", "pdl", "wkh", "wkl") and (onh >= v if dr > 0 else onl <= v):
                continue
            ahead.append(dist / risk)
        r["room_to_next_level_R"] = round(min(ahead), 2) if ahead else 99.0
        r["htf_trend_1h"] = int(np.nan_to_num(HT["1h"]["trend"][i]))
        r["htf_trend_1d"] = int(np.sign(rc[s - 1] - sma20[s - 1])) if s > 0 and np.isfinite(sma20[s - 1]) else 0
        r["prior_day_range_pts"] = round(float(pdh - pdl), 1) if np.isfinite(pdh) else None
        r["gap_pts"] = round(float(o[f0] - lastc[s - 1]), 2) if s > 0 else None
        r["overnight_range_pts"] = round(onh - onl, 1)
        # ES SMT: ES did not also take its prior (13-48 bars) extreme during the last 12 bars
        smt = None
        tt = d["t"][max(0, i - 48):i + 1]
        if tt[0] in es.index and d["t"][i] in es.index:
            ee_ = es.reindex(tt)
            if ee_["low"].notna().sum() >= 40:
                if dr > 0:
                    smt = bool(ee_["low"].values[-12:].min() >= np.nanmin(ee_["low"].values[:-12]))
                else:
                    smt = bool(ee_["high"].values[-12:].max() <= np.nanmax(ee_["high"].values[:-12]))
        r["es_nq_smt"] = smt
        em = int(mod[ei])
        r["news_tier1_within_30m"] = bool(any(abs(x - em) <= 30 for x in news.get(day, [])))
        r["dow"] = int(d["dow"][ei]); r["hour"] = em // 60; r["session"] = "london" if em < 570 else "ny_am"
        cr = ck.get((ei, dr))
        r["sweep_depth_pts"] = round(float(cr.sdepth * atr5[i]), 2) if cr is not None else None
        r["cisd_body_atr"] = round(float(cr.disp), 2) if cr is not None else None
        r["stop_vs_atr"] = round(risk / atr5[i], 2)
        r["with_trend"] = bool(dr == r["htf_trend_1h"])
        r["chase_atr"] = round(float((e - I5["e50"][i]) * dr / atr5[i]), 2)
        r["ovn_vs_datr"] = round((onh - onl) / d["atr_d"][s], 3) if np.isfinite(d["atr_d"][s]) else None
        rows.append(r)
    L = pd.DataFrame(rows)
    # ---------------- causes (DESIGN.md 3)
    def flags(x):
        f = collections.OrderedDict()
        f["news"] = bool(x["news_tier1_within_30m"])
        f["into_level"] = x["room_to_next_level_R"] < 1.0
        f["vs_daily"] = x["htf_trend_1d"] == -x["side"]
        f["vs_1h"] = x["htf_trend_1h"] == -x["side"]
        f["chase"] = x["chase_atr"] > 1.0
        f["noise_stop"] = x["stop_vs_atr"] < 1.5
        f["chop"] = x["adx14_5m"] < 20
        f["low_vol"] = bool(np.isfinite(x["vix"]) and x["vix"] < 15)
        f["gave_back"] = bool(x["hit_1R_first"])
        return f
    F = [flags(x) for x in L.to_dict("records")]
    for nm in F[0]:
        L[f"f_{nm}"] = [f[nm] for f in F]
    L["cause"] = [next((k for k, v in f.items() if v), "clean") for f in F]
    L["causes_all"] = ["+".join(k for k, v in f.items() if v) or "clean" for f in F]
    L["fast"] = L["bars_held"] <= 3
    L["never_worked"] = L["mfe_R"] < 0.3
    L.to_csv(os.path.join(HERE, "ledger.csv.gz"), index=False, compression="gzip")
    info.update(n=len(L), first=L["day"].min(), last=L["day"].max(), entry=E, exit=X)
    json.dump(info, open(os.path.join(HERE, "ledger_meta.json"), "w"), indent=1, default=str)
    print(json.dumps(info, default=str))


if __name__ == "__main__":
    main()
