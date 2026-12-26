"""Prices you could really trade at, exact fees, and the value of a bet after every cost.

Money is Decimal inside the fee code (Kalshi works in $0.000001 steps) and float in the statistics.
Fee source: docs.kalshi.com/getting_started/fee_rounding (read 2026-12-25) for the rounding; the 0.07 / 0.0175 rates are Kalshi's published
quadratic taker / maker rates, times the series' own fee_multiplier from the API.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

D = Decimal
MICRO = D("0.000001")


def dec(x) -> Decimal:
    return x if isinstance(x, Decimal) else D(str(x))


def _step(x: Decimal, step: Decimal, how) -> Decimal:
    return (x / step).to_integral_value(rounding=how) * step


@dataclass(frozen=True)
class FeeModel:
    """One market's fee rule: type and multiplier come from the series (or an event override)."""
    type: str = "quadratic"
    multiplier: Decimal = D(1)
    taker: Decimal = D("0.07")
    maker: Decimal = D("0.0175")
    precision: Decimal = D("0.0001")

    def known(self) -> bool:
        return self.type in ("quadratic", "quadratic_with_maker_fees", "quadratic_with_combo_maker_fees")

    def model(self, price, count, maker=False) -> Decimal:
        if not self.known():
            raise ValueError(f"fee type {self.type!r} is not supported: no fee is guessed")
        p, n = dec(price), dec(count)
        # combo maker fees are for combos; charging them on a single market too is the careful choice
        rate = (D(0) if self.type == "quadratic" else self.maker) if maker else self.taker
        return rate * self.multiplier * n * p * (1 - p)

    def order_fee(self, fills, maker=False, sell=False) -> Decimal:
        """Total fee of one order over its fills [(price, count), ...], with the per-order rounding accumulator."""
        acc = total = D(0)
        for price, count in fills:
            revenue = dec(price) * dec(count) * (1 if sell else -1)
            trade = _step(self.model(price, count, maker), MICRO, ROUND_CEILING)
            rounding = (revenue - trade) - _step(revenue - trade, self.precision, ROUND_FLOOR)
            acc += rounding
            rebate = min(_step(acc, self.precision, ROUND_FLOOR), _step(trade + rounding, self.precision, ROUND_FLOOR))
            acc -= rebate
            total += trade + rounding - rebate
        return total


def fee_model(cfg=None, series=None, override=None) -> FeeModel:
    f = (cfg or {}).get("fees") or {}
    s, o = series or {}, override or {}
    mult = o.get("fee_multiplier_override")
    mult = s.get("fee_multiplier", 1) if mult is None else mult
    return FeeModel(o.get("fee_type_override") or s.get("fee_type") or "quadratic", dec(mult),
                    dec(f.get("taker", "0.07")), dec(f.get("maker", "0.0175")), dec(f.get("precision", "0.0001")))


@dataclass
class Fill:
    levels: list                 # [(price, count)]
    count: int
    wanted: int
    fee: float = 0.0

    @property
    def cost(self) -> float:
        return float(sum(dec(p) * dec(n) for p, n in self.levels))

    @property
    def avg(self) -> float | None:
        return self.cost / self.count if self.count else None

    @property
    def worst(self) -> float | None:
        return float(self.levels[-1][0]) if self.levels else None


@dataclass
class Book:
    """Kalshi returns bids only. The YES ask is 1 - the best NO bid, with the same size, and the other way round."""
    ticker: str
    yes: list = field(default_factory=list)          # bids, best first [(Decimal price, Decimal count)]
    no: list = field(default_factory=list)
    at: float = 0.0

    @classmethod
    def parse(cls, raw, ticker=None, at=None) -> "Book":
        fp = raw.get("orderbook_fp") or {}

        def side(k):
            rows = [(dec(p), dec(n)) for p, n in fp.get(k) or []]
            # levels under one whole contract (0.01-lot bids are common) are not a price anyone can trade at
            return sorted([r for r in rows if r[1] >= 1 and 0 < r[0] < 1], reverse=True)
        return cls(ticker or raw.get("ticker") or "", side("yes_dollars"), side("no_dollars"), time.time() if at is None else at)

    def bids(self, side):
        return self.yes if side.upper() == "YES" else self.no

    def asks(self, side):
        return [(1 - p, n) for p, n in self.bids("NO" if side.upper() == "YES" else "YES")]

    def ask(self, side):
        a = self.asks(side)
        return float(a[0][0]) if a else None

    def bid(self, side):
        b = self.bids(side)
        return float(b[0][0]) if b else None

    def sale(self, side, count) -> float:
        """Dollars the bids would pay for `count` contracts now, best first. What nobody bids for is worth nothing."""
        left, out = int(count), 0.0
        for p, n in self.bids(side):
            k = min(left, int(n))
            left, out = left - k, out + float(p) * k
        return out

    def ask_size(self, side):
        a = self.asks(side)
        return float(a[0][1]) if a else 0.0

    def take(self, side, levels):
        """Contracts bought here are gone: the next bet on this look at the book cannot have them too."""
        k, gone = ("no" if side.upper() == "YES" else "yes"), {1 - dec(p): dec(n) for p, n in levels}
        setattr(self, k, [(p, n - gone.get(p, D(0))) for p, n in getattr(self, k) if n - gone.get(p, D(0)) >= 1])

    def crossed(self) -> bool:
        return bool(self.yes and self.no and self.yes[0][0] + self.no[0][0] >= 1)

    def depth(self, side, limit) -> int:
        """Whole contracts for sale at `limit` or better."""
        lim = dec(limit)
        return int(sum((n for p, n in self.asks(side) if p <= lim), D(0)))

    def walk(self, side, count, limit=None, share=1.0) -> Fill:
        """Buy up to `count` whole contracts from the real asks, best first, using only `share` of each level."""
        left, out = int(count), []
        for p, n in self.asks(side):
            if left <= 0 or (limit is not None and p > dec(limit)):
                break
            k = min(left, int(n * dec(share)))
            if k > 0:
                out.append((p, k))
                left -= k
        return Fill(out, int(count) - left, int(count))


def kelly(p, c) -> float:
    """Best share of the bankroll to spend at an all-in cost c (fee included) for a $1 payout with chance p. Never below zero."""
    if not (0 < c < 1):
        return 0.0
    return max(0.0, (p - c) / (1 - c))


def log_growth(p, c, f) -> float:
    """Expected log growth of the bankroll when a share f of it is spent at all-in cost c."""
    if f <= 0:
        return 0.0
    if f >= 1 or c <= 0:
        return float("-inf")
    return p * math.log(1 + f * (1 - c) / c) + (1 - p) * math.log(1 - f)


def breakeven(price, model: FeeModel, count=1, maker=False) -> float:
    """The chance of winning at which the bet earns exactly nothing: price + fee, a contract."""
    return float(price) + float(model.order_fee([(price, count)], maker)) / count


def max_price(p, model: FeeModel, min_edge=0.0, tick="0.01") -> float:
    """The highest price on the grid that still leaves `min_edge` after the fee."""
    t = dec(tick)
    q = _step(min(dec(p), 1 - t), t, ROUND_FLOOR)
    while q > 0:
        if float(p) - float(q) - float(model.model(q, 1)) >= min_edge - 1e-12:
            return float(q)
        q -= t
    return 0.0


def evaluate(p, lo, hi, fill: Fill, best_ask, model: FeeModel, maker=False) -> dict:
    """Every number the brief asks for, a contract, for a fill made on the real book."""
    n = fill.count
    fee_total = float(model.order_fee(fill.levels, maker))
    price, fee = fill.cost / n, fee_total / n
    slip = price - float(best_ask)
    c = price + fee
    f = kelly(p, c)
    return {"price": float(best_ask), "avg": price, "fee": fee, "slip": slip, "cost": c, "implied": float(best_ask), "fair": p, "lo": lo, "hi": hi,
            "breakeven": c, "gross": p - float(best_ask), "net": p - c, "netLo": lo - c, "roi": (p - c) / c if c > 0 else 0.0,
            "maxLoss": c, "maxGain": 1 - c, "kelly": f, "growth": log_growth(p, c, f / 4)}
