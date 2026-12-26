"""One cost model for every lane, so results can be compared.

Pools: the constant product formula (x * y = k), half of the pool's USD in each side. Buying and selling each move the price against you; the buy's own push
is taken as gone by the time you sell (others trade it away), so a round trip pays it twice. Concentrated pools can be better near the price and far worse
away from it, and a launch curve holds less real money than its site shows: for those this is an estimate.
Not in here, so pool results are a little too good: being traded ahead of, tips, the seconds between the look and the fill. pump.fun coins cost 1.25% a side (2.1% in a wallet app).
The constants marked ESTIMATE are assumptions, not quotes. Show them as such.
"""
from __future__ import annotations

POOL_FEE = 0.01                    # ESTIMATE per side when a pool's own fee is unknown (0.25% to 1% is common, plus what an app adds)
FAILED_RATE = 0.10                 # ESTIMATE: share of sends that fail and still cost the network fee
NETWORK_FEE = {"solana": 0.10, "base": 0.05, "bsc": 0.20, "ethereum": 3.00}   # ESTIMATE, USD per send, priority tip included
NETWORK_FEE_OTHER = 0.50           # ESTIMATE
LISTED_FEE = 0.009                 # per side, smallest account, market order: 0.80% (Kraken Pro) to 0.90% (Coinbase US); sources in memelab/guard/rules.json. Was 0.6% until 12-26 18:00
LISTED_SLIP = 0.001                # ESTIMATE per side: half the spread plus slip on a small order


def network(chain):
    """USD for one send that works, with the failed ones before it."""
    return NETWORK_FEE.get(chain, NETWORK_FEE_OTHER) / (1 - FAILED_RATE)


def buy(usd, liq, price, fee=POOL_FEE, tax=0.0):
    """Coins you get for `usd` put into the pool (network fee not included). 0 when the pool is empty or unknown."""
    if not usd or not liq or not price or usd <= 0 or liq <= 0 or price <= 0:
        return 0.0
    side = liq / 2.0
    put = usd * (1 - fee)
    return (side / price) * put / (side + put) * (1 - tax)


def sell(coins, liq, price, fee=POOL_FEE, tax=0.0):
    """USD the pool pays for `coins`. A dead, empty or missing pool pays 0. Can never pay out more than its own cash side."""
    if not coins or not liq or not price or coins <= 0 or liq <= 0 or price <= 0:
        return 0.0
    side = liq / 2.0
    put = coins * (1 - tax) * (1 - fee)
    return side * put / (side / price + put)


def pool_round_trip(usd, liq0, price0, liq1, price1, fee=POOL_FEE, chain="solana", buy_tax=0.0, sell_tax=0.0):
    """What `usd` (all in, network fee included) turns into. liq1 or price1 None or 0 = the coin is dead: back = 0. Returns None if it could not be bought."""
    net = network(chain)
    coins = buy(usd - net, liq0, price0, fee, buy_tax)
    if coins <= 0:
        return None
    back = max(0.0, sell(coins, liq1, price1, fee, sell_tax) - net)     # not worth the fee = you leave it there
    return {"in": usd, "back": back, "pnl": back - usd, "ret": back / usd - 1, "coins": coins, "entry": (usd - net) / coins}


def listed_round_trip(usd, price0, price1, fee=LISTED_FEE, slip=LISTED_SLIP):
    """Buy and sell on an exchange. price1 None or 0 = dead or delisted at nothing."""
    if not price0 or price0 <= 0:
        return None
    back = usd * (1 - fee) * (1 - slip) * ((price1 or 0) / price0) * (1 - slip) * (1 - fee)
    return {"in": usd, "back": back, "pnl": back - usd, "ret": back / usd - 1}


def breakeven_move(usd, liq, fee=POOL_FEE, chain="solana", sell_tax=0.0):
    """How far the price must rise, pool cash growing with it (sqrt), for the round trip to give your money back. 0.2 = up 20%. None = never within 1000x."""
    def ok(m):
        r = pool_round_trip(usd, liq, 1.0, liq * m ** 0.5, m, fee, chain, 0.0, sell_tax)
        return r is not None and r["back"] >= usd
    lo, hi = 1.0, 1000.0
    if not ok(hi):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return hi - 1
