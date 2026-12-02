"""Factory round 3 extra numbers (pre-registered in research/factory3-2026-12-02/PREREG.md). PAPER RESEARCH ONLY.
Per family: stress (+1 tick entry +1 tick exit per micro), corr with LIT / ATLAS, 25K eval alone and as a third bot on
the ATLAS 25K (ATLAS book + family daily $) vs ATLAS alone. Usage: python tools/factory3_extra.py name1 name2 ...
"""
import csv
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.factory import core as K  # noqa: E402
from engine import analytics as AN  # noqa: E402

STRESS_PER_MICRO = 1.0   # +1 tick entry + 1 tick exit on MNQ ($0.50 a tick)


def load_trades(name):
    with open(os.path.join(ROOT, "research", "factory", name, "trades.csv")) as f:
        return [{**r, "usd": float(r["usd"]), "mae_usd": float(r["mae_usd"]), "qty": int(r["qty"])} for r in csv.DictReader(f)]


def ev25(daily, dates):
    days = [{"date": d, "pnl": p, "low_intraday": min(0.0, p)} for d, p in zip(dates, daily)]
    r = AN.rolling_evals(days, K.PLAN_25K)
    n = len(r["runs"])
    passes = [x["days"] for x in r["runs"] if x["result"] == "PASS"]
    return {"pass_pct": round(100 * len(passes) / n, 1) if n else None, "fail_pct": round(100 * r["fail"] / n, 1) if n else None,
            "median_sessions": float(np.median(passes)) if passes else None}


def main(names):
    books = json.load(open(os.path.join(ROOT, "research", "factory", "_books.json")))
    bsess = books["sessions"]
    ctx_dates = [d for d, _ in K.sessions("NQ", "5m")]
    out = {}
    for n in names:
        T = load_trades(n)
        row = {}
        for sp in ("PICK", "CHECK", "REF"):
            dates = [d for d in ctx_dates if K.in_split(d, sp)]
            ts = [t for t in T if t["date"] in set(dates)]
            st = [t["usd"] - STRESS_PER_MICRO * t["qty"] for t in ts]
            r = {"stress_net": round(float(sum(st)), 0), "stress_pf": K.pf(st)}
            bd = [d for d in dates if d in set(bsess)]
            if len(bd) >= 20:
                me, _ = K.daily_series(ts, bd)
                me = np.array(me)
                at = np.array([books["daily"]["ATLAS"].get(d, 0.0) for d in bd])
                li = np.array([books["daily"]["LIT"].get(d, 0.0) for d in bd])
                c = lambda a, b: round(float(np.corrcoef(a, b)[0, 1]), 3) if a.std() > 0 and b.std() > 0 else None  # noqa: E731
                r.update(corr_LIT=c(me, li), corr_ATLAS=c(me, at), books_sessions=len(bd),
                         atlas25k=ev25(list(at), bd), atlas_plus25k=ev25(list(at + me), bd), alone25k=ev25(list(me), bd))
            row[sp] = r
        out[n] = row
    return out


if __name__ == "__main__":
    res = main(sys.argv[1:])
    p = os.path.join(ROOT, "research", "factory3-2026-12-02", "extra.json")
    json.dump(res, open(p, "w"), indent=1)
    print(json.dumps(res, indent=1))
