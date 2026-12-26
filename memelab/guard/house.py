"""The sums behind the rules of the house. python -m memelab.guard.house writes research/memelab/guard.json. No network, no private figure."""
from __future__ import annotations

import json
import os

from memelab import costs

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "research", "memelab", "guard.json")
POOLS, TRIPS = (2000, 10000, 50000, 250000, 1000000), (1, 5, 20)
# Per side. Sources and dates: SOURCES in memelab/guard/rules.json
PUMP, WALLET = 0.0125, 0.0085                    # pump.fun's own fee on new coins; the fee a popular wallet app adds on most swaps
KRAKEN, COINBASE = 0.0080, 0.0090                # market order, smallest account


def pool_left(usd, liq, trips, fee=costs.POOL_FEE, chain="solana"):
    """What is left of `usd` after `trips` buys and sells in a pool while the coin's price never moves."""
    for _ in range(trips):
        r = costs.pool_round_trip(usd, liq, 1.0, liq, 1.0, fee, chain) if usd > 0 else None
        usd = r["back"] if r else 0.0
    return usd


def listed_left(usd, trips, fee=costs.LISTED_FEE):
    for _ in range(trips):
        usd = costs.listed_round_trip(usd, 1.0, 1.0, fee)["back"]
    return usd


def cost_table(usd=100):
    row = lambda f: [round(f(n), 2) for n in TRIPS]
    both = PUMP + WALLET
    be = lambda fee, liq: (lambda m: None if m is None else round(m, 4))(costs.breakeven_move(usd, liq, fee))
    out = dict(start=usd, trips=list(TRIPS), note="estimate; the coin's price never moves, only costs are taken",
               pools=[dict(liq=q, left=row(lambda n: pool_left(usd, q, n)), breakeven=be(costs.POOL_FEE, q),
                           left_new_coin=row(lambda n: pool_left(usd, q, n, both)), breakeven_new_coin=be(both, q)) for q in POOLS],
               listed=[dict(where=w, fee=f, left=row(lambda n: listed_left(usd, n, f))) for w, f in (("shared cost model", costs.LISTED_FEE), ("Kraken Pro, smallest account", KRAKEN), ("Coinbase Advanced, smallest US account", COINBASE))])
    return out


def plan(total, share=0.05, day_share=0.10):
    """The max-loss plan from ONE number he types himself (never saved, never in the repo): money he can lose completely."""
    if not total or total <= 0:
        raise ValueError("type an amount above zero")
    each = total * share
    return dict(total=round(total, 2), each=round(each, 2), day_stop=round(total * day_share, 2), pause_at=round(total / 2, 2), full_losses_until_done=round(1 / share), refill=0)


def build():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules.json"), encoding="utf-8") as f:
        rules = json.load(f)
    old = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f)
    d = dict(kind="guard", rules=rules, costs=cost_table(), plan=dict(note="You type the first number on your own phone. Nothing is saved or sent.", example_only=plan(100)))
    for k in ("harness", "kill_list"):
        if k in old:
            d[k] = old[k]
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    return d


if __name__ == "__main__":
    print(json.dumps(build()["costs"], indent=1))
