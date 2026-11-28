"""day-poscap 2026-11-28: POSEIDON lane A (first-of-day, E5 entry, post-Monday-fix = the live lane) at a per-trade risk cap.
RESEARCH ONLY. 1 micro MNQ; a trade whose 1-micro stop costs more than the cap is SKIPPED (no smaller size exists).
Stop $ per micro = (|fill - stop| + 0.25 slip) * $2 + $1.90 commission (lanea_proof/size.py's rule).
Eval sims: 5-day blocks of the 43 real days resampled (2,000 paths, seed 7), MFFU Builder rules (research/lit/mffu_rules.json):
  25K: target +$1,500, max loss $1,000 EOD trailing (locks at start + $100); 50K: target +$3,000, max loss $2,000 EOD trailing.
  A path ends at the target (pass), at the floor (blown) or after 60 trading days (open). Lane A ALONE (no LIT / ATLAS).
    python -X utf8 research/orderflow/poscap/run.py     (needs data/pc_days/<day>/of: the of-days branch's real_days)
"""
import datetime as dt
import json
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "orderflow", "monfix"))
sys.path.insert(0, ROOT)
import run as MF  # noqa: E402  (monfix: the same days, rows and first-of-day book)

CAPS = [50, 75, 100, 150]
PLANS = {"Builder 25K": (1500.0, 1000.0, 100.0), "Builder 50K": (3000.0, 2000.0, 100.0)}
PATHS, MAXD = 2000, 60


def stop_usd(r):
    return (abs(float(r["fill_e5"]) - float(r["stop"])) + 0.25) * 2 + 1.9


def sim(day_pnl, days, target, mll, lock, rng):
    nd = len(days)
    res = []
    for _ in range(PATHS):
        bal, peak, k, out = 0.0, 0.0, 0, ("open", MAXD, 0.0)
        while k < MAXD:
            s0 = int(rng.integers(0, nd))
            for j in range(5):
                if k >= MAXD:
                    break
                bal += day_pnl[days[(s0 + j) % nd]]; k += 1
                floor = min(peak - mll, lock)
                if bal >= target:
                    out = ("pass", k, bal); break
                if bal <= floor:
                    out = ("blown", k, bal); break
                peak = max(peak, bal)
            if out[0] != "open":
                break
        if out[0] == "open":
            out = ("open", MAXD, bal)
        res.append(out)
    p = [x for x in res if x[0] == "pass"]
    return {"pass_pct": round(100 * len(p) / PATHS, 1), "blown_pct": round(100 * sum(x[0] == "blown" for x in res) / PATHS, 1),
            "open_pct": round(100 * sum(x[0] == "open" for x in res) / PATHS, 1),
            "median_days_to_pass": int(st.median([x[1] for x in p])) if p else None,
            "mean_end_usd": round(float(np.mean([x[2] for x in res])), 0)}


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days")
    R = MF.load(src)
    B, _, _ = MF.P._mods()
    days = [d for d in sorted(R) if dt.date.fromisoformat(d).weekday() < 5 and d not in MF.SKIP and B.has_rth(B.Day(d, R[d]))]
    rows, _ = MF.rows_for(R, days, "after")
    tr, Rk, Uk = MF.book(rows, "first", "e5")
    risks = [stop_usd(r) for r in tr]
    out = {"made": dt.date.today().isoformat(), "days": len(days), "first": days[0], "last": days[-1], "book": "after|first|e5",
           "trades": len(tr), "stop_usd_median": round(st.median(risks), 1), "paths": PATHS, "max_days": MAXD, "caps": {}}
    for cap in CAPS + [None]:
        keep = [r for r, s in zip(tr, risks) if cap is None or s <= cap]
        usd = [float(r[Uk]) for r in keep]
        eq = pk = dd = 0.0
        for u in usd:
            eq += u; pk = max(pk, eq); dd = max(dd, pk - eq)
        gw, gl = sum(u for u in usd if u > 0), -sum(u for u in usd if u < 0)
        dp = {d: 0.0 for d in days}
        for r in keep:
            dp[r["day"]] += float(r[Uk])
        row = {"cap": cap, "trades": len(keep), "per_week": round(len(keep) / (len(days) / 5), 2),
               "win_pct": round(100 * sum(u > 0 for u in usd) / len(usd), 1) if usd else None,
               "mean_R": round(sum(float(r[Rk]) for r in keep) / len(keep), 3) if keep else None,
               "pf": round(gw / gl, 2) if gl else None, "usd": round(sum(usd), 0), "max_dd_usd": round(dd, 0), "plans": {}}
        for plan, (t, m, lock) in PLANS.items():
            row["plans"][plan] = sim(dp, days, t, m, lock, np.random.default_rng(7))
        out["caps"]["none" if cap is None else str(cap)] = row
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(json.dumps(out, indent=1)[:3000])


if __name__ == "__main__":
    main()
