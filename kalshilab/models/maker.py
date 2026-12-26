"""A resting order, honestly: place in the queue, fills only from real public trades, and the reward a small order really earns.
Pure functions, no network. Used by research/kalshi26/k-maker (paper only: nothing here can place an order)."""
from __future__ import annotations

import math

EPS = 1e-9


def taker_price(trade, side):
    """What this trade paid a bid resting on `side` ("yes" / "no"), or None when its taker was on the same side as the bid."""
    taker = trade.get("taker_outcome_side") or trade["taker_side"]
    if taker == side:
        return None
    return float(trade[side + "_price_dollars"])


def fill(trades, side, price, size, ahead, books=None):
    """Fills of one bid of `size` contracts at `price`, with `ahead` contracts in front of it.
    trades: [(seconds, trade dict)] after the order, oldest first. A trade at my price eats the queue first; a trade through my price means the queue is gone,
    and I get no more than that trade's size. books: optional [(seconds, size shown at my price without me)]: if less is shown than was ahead, those ahead cancelled.
    Returns {"fills": [(seconds, count)], "left": not filled, "ahead": still in front, "traded": contracts traded at or through my price}"""
    left, q, out, traded, bi = float(size), float(ahead), [], 0.0, 0
    books = books or []
    for t, tr in trades:
        while bi < len(books) and books[bi][0] <= t:
            q = min(q, max(0.0, books[bi][1])); bi += 1
        p = taker_price(tr, side)
        if p is None or p > price + EPS:
            continue
        n = float(tr["count_fp"]); traded += n
        if p < price - EPS:
            q = 0.0
        else:
            eat = min(n, q); q -= eat; n -= eat
        got = min(n, left)
        if got > EPS:
            out.append((t, got)); left -= got
        if left <= EPS:
            break
    for t, s in books[bi:]:
        q = min(q, max(0.0, s))
    return {"fills": out, "left": max(0.0, left), "ahead": q, "traded": traded}


def maker_fee(price, n, fee_type="quadratic", mult=1.0):
    """Kalshi's resting fee where the series has one: 0.0175 x n x p x (1-p) x multiplier, up to the next $0.0001; 0 elsewhere."""
    if "maker" not in str(fee_type or ""):
        return 0.0
    return math.ceil(0.0175 * mult * n * price * (1 - price) * 1e4 - EPS) / 1e4


def side_state(levels, target, discount, tick=0.01):
    """(reference price, lowest price that still scores, everyone's score) of one side's bids; None when the side never reaches Target
    (then nobody is paid for that second). levels: [(price, size)]."""
    lv = sorted(((round(float(p), 4), float(s)) for p, s in levels if float(s) > 0), reverse=True)
    cum, ref, low = 0.0, None, None
    for p, s in lv:
        cum += s
        if ref is None and cum >= target / 5 - EPS:
            ref = p
        if cum >= target - EPS:
            low = p
            break
    if low is None:
        return None
    return ref, low, sum(s * discount ** max(0, round((ref - p) / tick)) for p, s in lv if p >= low - EPS)


def reward_day(mine, other, price, size, target, discount, pool_day, tick=0.01):
    """$ a day for one bid of `size` at `price` if both books stood still all day (0 when the second would not count). Each side shares half the pot."""
    if side_state(other, target, discount, tick) is None:
        return 0.0
    st = side_state(list(mine) + [(price, size)], target, discount, tick)
    if st is None or price < st[1] - EPS:
        return 0.0
    return pool_day / 2 * size * discount ** max(0, round((st[0] - price) / tick)) / st[2]


def paid(usd):
    """One program pays whole cents and nothing under $1."""
    c = math.floor(usd * 100 + EPS) / 100
    return c if c >= 1 - EPS else 0.0
