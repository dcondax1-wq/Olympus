"""Uniform eval-speed sim (DESIGN.md): every session of a split is a start; EOD balances only.
25K = +$1,500 / $1,000 EOD trailing at $250 a trade; 50K = +$3,000 / $2,000 at $500 a trade (trade $ = R x risk, costs in R).
Trailing floor stops at the start balance (MFFU EOD trailing locks at the starting balance once reached)."""
from __future__ import annotations

import collections

import numpy as np

ACCTS = {"25K": (1500.0, 1000.0, 250.0), "50K": (3000.0, 2000.0, 500.0)}


def run(trades, sess, span, acct):
    """trades: [(day, R)] (R after costs, x size m); sess: every session in order; span (a, b)."""
    tgt, dd, risk = ACCTS[acct]
    by = collections.defaultdict(float)
    for d, r in trades:
        by[d] += r * risk
    pnl = np.array([by.get(s, 0.0) for s in sess])
    idx = [k for k, s in enumerate(sess) if span[0] <= s <= span[1]]
    if not idx:
        return None
    last = idx[-1]
    res = []
    for k0 in idx:
        bal = peak = 0.0
        out = None
        for j, k in enumerate(range(k0, last + 1)):
            bal += pnl[k]
            if bal >= tgt:
                out = ("pass", j + 1); break
            peak = max(peak, bal)
            floor = min(peak - dd, 0.0)
            if bal <= floor:
                out = ("fail", j + 1); break
        res.append(out or ("open", last - k0 + 1))
    n = len(res)
    p10 = sum(1 for o, j in res if o == "pass" and j <= 10)
    f10 = sum(1 for o, j in res if o == "fail" and j <= 10)
    p30 = sum(1 for o, j in res if o == "pass" and j <= 30)
    f30 = sum(1 for o, j in res if o == "fail" and j <= 30)
    pj = [j for o, j in res if o == "pass"]
    return {"starts": n, "pass10": round(100.0 * p10 / n, 1), "fail10": round(100.0 * f10 / n, 1),
            "pass30": round(100.0 * p30 / n, 1), "fail30": round(100.0 * f30 / n, 1),
            "pass_med_days": float(np.median(pj)) if pj else None}
