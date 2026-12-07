"""payodds (helper research 2026-12-07): shared loaders. PAPER RESEARCH ONLY: reads stored backtest trades (costs in),
changes nothing live. Engines reused, not rewritten:
  * research/fleetplan-2026-12-02/plan.py -> research/fleet/fleet.py -> research/onebook/book.py -> research/plans/rank.py
    (evals + funded accounts of every MFFU type, real fills, costs in, live eval sizing two_week room_f 0.4 to session 80)
  * research/payoutmax-2026-12-02/payoutmax.py (ATLAS funded at TODAY's live sizing: 40% of room, <= $750, 1 micro after
    2 losses in a row, 1-micro mode under $100 room; Builder / Rapid funded payout rules)
"""
from __future__ import annotations

import logging
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "fleetplan-2026-12-02"))
sys.path.insert(0, os.path.join(ROOT, "research", "payoutmax-2026-12-02"))
logging.getLogger("engine.sizing").setLevel(logging.ERROR)

import numpy as np  # noqa: E402
import plan as PL  # noqa: E402

F, B, R, U, SOA = PL.F, PL.B, PL.R, PL.U, PL.SOA

SPANS = {"2026": ("2026-01-01", "2026-10-16"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-10-16"),
         "2021-25": ("2021-11-01", "2025-12-31")}


def sessions():
    return SOA.data()["S"]


def span_ix(S, span):
    a, z = SPANS[span]
    ix = [i for i, d in enumerate(S) if a <= d <= z]
    return ix[0], ix[-1] + 1


def roll_mondays(S):
    """index of the Monday (first session) of each CME roll week in S (the week of 8 days before the 3rd Friday of
    Mar / Jun / Sep / Dec), same definition as fleetplan._pools."""
    _, roll = PL._pools(S)
    return sorted(v[0] for v in roll)


def block_paths(S, span, n, length, seed, block=5):
    a, z = span_ix(S, span)
    rng = np.random.default_rng(seed)
    P = np.empty((n, length), dtype=int)
    for i in range(n):
        s = []
        while len(s) < length:
            b = int(rng.integers(a, z - block + 1))
            s.extend(range(b, b + block))
        P[i] = s[:length]
    return P


def eval_now(key, book, bal, peak, floor, s, dtr, best):
    sp = PL.spec(key, book)
    e = sp["ev"]()
    e.bal, e.peak, e.floor, e.s, e.dtr, e.best = bal, peak, floor, s, dtr, best
    return sp, e


def ev_step(sp, e, si):
    B.CFG.clear()
    B.CFG.update(sp["knobs"])
    r, _ = e.step(sp["BYe"][si])
    B.CFG.clear()
    return r
