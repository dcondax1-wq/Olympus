"""Step 3: new strategy families F1-F5 (PREREG.md), full bar: four periods, costs, placebo x2, DSR (N=7), evals.
-> strategies.json, strategies.md, trades_F*.csv. Paper research only."""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

from common import HERE, ROOT, H, PERIODS, daily

sys.path.insert(0, ROOT)
from tools.quant import events_study as EVS  # noqa: E402

N_VARIANTS = 7
TICK = 0.25
FEATS = ["vix", "vxn_vix", "vix9d_vix", "vix_vix3m", "vvix", "gex_z", "nq_ret1", "range_ratio"]


def et(day, hhmm):
    return pd.Timestamp(f"{pd.Timestamp(day).strftime('%Y-%m-%d')} {hhmm}").tz_localize(H.ET)


def atr14():
    b = H.load_bars("NQ", "1d")
    h, l, c = b["high"].values, b["low"].values, b["close"].values
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    s = pd.Series(tr, index=pd.DatetimeIndex(b["day"].values)).rolling(14).mean().shift(1)   # known at D-1
    return s


def range_forecast(d):
    """Walk-forward ridge (alpha 1, standardized) of xrng on FEATS, refit monthly on all earlier rows (>= 250)."""
    X = d[FEATS]
    y = d["xrng"]
    ok = X.notna().all(axis=1) & y.notna()
    fc = pd.Series(np.nan, index=d.index)
    months = sorted(set(d.index.to_period("M")))
    for m in months:
        tr = ok & (d.index < m.start_time)
        te = (d.index.to_period("M") == m) & X.notna().all(axis=1)
        if tr.sum() < 250 or not te.any():
            continue
        mu, sd = X[tr].mean(), X[tr].std().replace(0, 1)
        A = ((X[tr] - mu) / sd).to_numpy()
        b = y[tr].to_numpy() - y[tr].mean()
        w = np.linalg.solve(A.T @ A + 1.0 * np.eye(A.shape[1]), A.T @ b)
        fc[te] = ((X[te] - mu) / sd).to_numpy() @ w + y[tr].mean()
    pct = fc.rolling(250, min_periods=60).apply(lambda v: (v[:-1] < v[-1]).mean() if len(v) > 1 else np.nan, raw=True)
    return fc, pct


def rth_days():
    b = H.load_bars("NQ", "5m")
    r = b[b.rth]
    return {k: g for k, g in r.groupby("day")}


def f1_f2(d, pct):
    days = rth_days()
    s1, s2 = [], []
    for day, g in days.items():
        q = pct.get(pd.Timestamp(day), np.nan)
        if not np.isfinite(q):
            continue
        orb = g[(g["mod"] >= 570) & (g["mod"] < 600)]
        if len(orb) < 6:
            continue
        oh, ol = orb["high"].max(), orb["low"].min()
        w = g[(g["mod"] >= 600) & (g["mod"] < 720)]
        if q >= 2 / 3:                               # F1 break
            for t, row in w.iterrows():
                if row["close"] > oh or row["close"] < ol:
                    side = 1 if row["close"] > oh else -1
                    stop = ol - TICK if side == 1 else oh + TICK
                    ref = row["close"]
                    s1.append({"time": int(row["t"]) + 300, "side": side, "stop": stop,
                               "target": ref + side * 2 * abs(ref - stop), "exit_time": et(day, "15:55")})
                    break
        elif q <= 1 / 3:                             # F2 failed-break fade
            wv = w.reset_index()
            for i in range(len(wv)):
                c = wv.loc[i, "close"]
                if ol <= c <= oh:
                    continue
                up = c > oh
                for j in range(i + 1, min(i + 4, len(wv))):
                    cj = wv.loc[j, "close"]
                    if ol <= cj <= oh:
                        ext = wv.loc[i:j, "high"].max() if up else wv.loc[i:j, "low"].min()
                        side = -1 if up else 1
                        s2.append({"time": int(wv.loc[j, "t"]) + 300, "side": side, "stop": ext + TICK if up else ext - TICK,
                                   "target": ol if up else oh, "exit_time": et(day, "15:55")})
                        break
                break                                 # only the first outside close of the day is judged
    return pd.DataFrame(s1), pd.DataFrame(s2)


def f3(atr):
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    fomc = sorted(set(ev.loc[ev["event"].str.startswith("FOMC rate decision"), "date"]))
    alld = sorted(set(H.load_bars("NQ", "5m")["day"]))
    rows = []
    for f in fomc:
        fd = pd.Timestamp(f)
        if fd < pd.Timestamp("2021-10-20") or fd > pd.Timestamp(H.END):
            continue
        i = np.searchsorted(alld, fd)
        if i == 0 or i >= len(alld) or alld[i] != fd:
            continue
        prev = alld[i - 1]
        a = atr.get(fd, np.nan)
        if not np.isfinite(a):
            continue
        rows.append({"time": et(prev, "14:00"), "side": 1, "stop_pts": a, "exit_time": et(fd, "13:55")})
    return pd.DataFrame(rows)


def overnight_moves(sym):
    b = H.load_bars(sym, "5m")
    on = b[(b["mod"] >= 18 * 60) | (b["mod"] < 570)]
    g = on.groupby("day").agg(o=("open", "first"), c=("close", "last"))
    return (g["c"] - g["o"]) / g["o"]     # back-adjusted ES/NQ: overnight % error is tiny (offset / level < 4%) for a z-score


def f4(atr):
    nq, es = overnight_moves("NQ"), overnight_moves("ES")
    j = pd.DataFrame({"nq": nq, "es": es}).dropna()
    rows = []
    for k in range(60, len(j)):
        h = j.iloc[k - 60:k]
        beta = np.cov(h["nq"], h["es"])[0, 1] / np.var(h["es"], ddof=1)
        res_h = h["nq"] - beta * h["es"]
        r = j["nq"].iloc[k] - beta * j["es"].iloc[k]
        z = (r - res_h.mean()) / res_h.std()
        day = j.index[k]
        a = atr.get(pd.Timestamp(day), np.nan)
        if abs(z) > 1.5 and np.isfinite(a):
            rows.append({"time": et(day, "09:30"), "side": -int(np.sign(r)), "stop_pts": 0.5 * a, "exit_time": et(day, "11:30")})
    return pd.DataFrame(rows)


def f5(d, atr, sig="vix1d_vix", ic_sign=1):
    x = d[sig]
    pct = x.rolling(250, min_periods=60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)
    rows = []
    for day, q in pct.items():
        a = atr.get(day, np.nan)
        if not (np.isfinite(q) and np.isfinite(a)):
            continue
        if q >= 2 / 3 or q <= 1 / 3:
            side = ic_sign * (1 if q >= 2 / 3 else -1)
            rows.append({"time": et(day, "09:30"), "side": side, "stop_pts": 0.5 * a, "exit_time": et(day, "15:55")})
    return pd.DataFrame(rows)


def evals(tr):
    out = {}
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"]).dt.strftime("%Y-%m-%d")
    for (name, _, _), (ename, _, _) in zip(PERIODS, EVS.PERIODS):
        try:
            out[name] = EVS.eval_sim(t[["day", "entry_t", "r"]], ename)
        except Exception as e:                       # noqa: BLE001
            out[name] = {"error": str(e)}
    return out


def run(name, sig, note=""):
    if sig is None or len(sig) == 0:
        return {"name": name, "trades": 0, "note": note or "no signals"}
    v = H.verdict(sig, "NQ", n_variants=N_VARIANTS, n_placebo=200, title=name)
    tr = v["trades"]
    tr.to_csv(os.path.join(HERE, f"trades_{name.split()[0]}.csv"), index=False)
    st = v["stats"]
    tw = st.loc[[p for p, _, _ in PERIODS], "tr_wk"]
    return {"name": name, "note": note, "trades": int(len(tr)), "stats": st.reset_index().to_dict("records"),
            "by_year": st.attrs["by_year"], "survivor_periods": st.attrs["survivor_periods"],
            "placebo_dir": v["placebo_dir"], "placebo_time": v["placebo_time"], "dsr": v["dsr"],
            "freq_ok": bool(((tw >= 2) & (tw <= 4)).all()), "survivor": bool(v["survivor"] and ((tw >= 2) & (tw <= 4)).all()),
            "evals": evals(tr)}


def main():
    d = daily()
    atr = atr14()
    fc, pct = range_forecast(d)
    first = pct.first_valid_index()
    s1, s2 = f1_f2(d, pct)
    res = [run("F1 range-forecast ORB break", s1, f"forecast live from {first.date() if first is not None else None}"),
           run("F2 range-forecast failed-break fade", s2, f"forecast live from {first.date() if first is not None else None}"),
           run("F3 pre-FOMC drift", f3(atr), "~8 a year: add-on only"),
           run("F4 NQ-ES overnight residual fade", f4(atr), "ES 2025-04+ only"),
           run("F5 VIX1D/VIX direction", f5(d, atr), "the only T1 PREDICTS signal; 2 F5 slots unused")]
    json.dump(res, open(os.path.join(HERE, "strategies.json"), "w"), indent=1, default=str)
    md = ["| strategy | period | trades | tr/wk | PF | net $ (1 MNQ) | $/mo | max DD $ | eval pass % / med days |", "|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        if not r.get("trades"):
            md.append(f"| {r['name']} | - | 0 | | | | | | {r.get('note')} |")
            continue
        for s in r["stats"]:
            e = r["evals"].get(s["period"], {})
            ev = f"{e.get('pass')}% / {e.get('med_days')}" if "pass" in e else "-"
            md.append(f"| {r['name']} | {s['period']} | {s['trades']} | {s['tr_wk']} | {s['PF']} | {s['net$']:+,.0f} | {s['$/mo']:+,.0f} | {s['maxDD$']:,.0f} | {ev} |")
        md.append(f"| {r['name']} | placebo p dir / time, DSR | | | | {r['placebo_dir']['p']} / {r['placebo_time']['p']} | DSR {r['dsr'].get('dsr')} | 2-4/wk {r['freq_ok']} | **{'SURVIVOR' if r['survivor'] else 'REJECTED'}** |")
    open(os.path.join(HERE, "strategies.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
