"""Daily $ of today's books (LIT, ATLAS, BLITZ) for the factory's portfolio check. PAPER RESEARCH ONLY.

Source: the stored backtest trades via tools/money/stack_one_account.data() (LIT = account4_sim sessions, ATLAS = tools/atlas real
units, BLITZ = tools/blitz25k_lib). Every trade at a fixed $ risk (RISK_USD), costs in (engine/costs.py), summed by session.
Cached in research/factory/_books.json (rebuild: python tools/factory/books.py).
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(ROOT, "research", "factory", "_books.json")
RISK_USD = 250.0
BOOKS = ("LIT", "ATLAS", "BLITZ")


def build() -> dict:
    sys.path.insert(0, ROOT)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    sys.path.insert(0, os.path.join(ROOT, "tools", "money"))
    import stack_one_account as SOA  # noqa: E402
    from engine import costs as C  # noqa: E402
    D = SOA.data()
    pv, comm, slip = C.PV_MNQ, C.COMM_RT, SOA.SLIP
    out = {b: collections.defaultdict(float) for b in BOOKS}
    trades = [t for ts in D["LIT"] for t in ts] + [t for ts in D["OTHER"].values() for t in ts]
    for t in trades:
        q = max(1, int(RISK_USD // ((t["risk"] + slip) * pv + comm)))
        out[t["strat"]][t["day"]] += t["pts"] * pv * q - comm * q
    res = {"built_from": "tools/money/stack_one_account.data()", "risk_usd": RISK_USD, "sessions": list(D["S"]),
           "daily": {b: {d: round(v, 2) for d, v in sorted(out[b].items())} for b in BOOKS}}
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "w") as f:
        json.dump(res, f, separators=(",", ":"))
    return res


def load() -> dict | None:
    """The cached books, or None (the factory then skips the portfolio check and says so on the card)."""
    try:
        with open(CACHE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


if __name__ == "__main__":
    r = build()
    print("books:", {b: len(r["daily"][b]) for b in BOOKS}, "sessions", r["sessions"][0], "->", r["sessions"][-1])
