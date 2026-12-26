"""How much, if anything. Every limit is a percent of equity; the account's size only decides how many whole contracts that buys."""
from __future__ import annotations

from dataclasses import dataclass, field

from .pricing import kelly


@dataclass
class Portfolio:
    equity: float
    cash: float
    peak: float
    halted: bool = False                                     # the drawdown stop fired and has not cleared yet
    by_event: dict = field(default_factory=dict)             # dollars at risk
    by_group: dict = field(default_factory=dict)
    by_category: dict = field(default_factory=dict)
    total: float = 0.0

    @property
    def drawdown(self) -> float:
        return max(0.0, 1 - self.equity / self.peak) if self.peak > 0 else 0.0

    def add(self, sig, dollars):
        self.cash -= dollars
        self.total += dollars
        for d, k in ((self.by_event, sig.get("event")), (self.by_group, sig.get("group")), (self.by_category, sig.get("category"))):
            d[k] = d.get(k, 0.0) + dollars


# ------------------------------------------------------------------ the sizing rules compared in the simulations
def full_kelly(p, lo, c, dd=0.0, pol=None):
    return kelly(p, c)


def half_kelly(p, lo, c, dd=0.0, pol=None):
    return 0.5 * kelly(p, c)


def quarter_kelly(p, lo, c, dd=0.0, pol=None):
    return 0.25 * kelly(p, c)


def careful_p(p, lo, pol):
    """The chance used for sizing: pulled toward the low end of its range."""
    return p - pol["uncertainty"] * max(0.0, p - lo)


def uncertain_kelly(p, lo, c, dd=0.0, pol=None):
    return pol["kelly_fraction"] * kelly(careful_p(p, lo, pol), c)


def dd_scale(dd, pol) -> float:
    """1 up to dd_start, then a straight line down to 0 at dd_stop. A loss can only ever make the next bet smaller."""
    a, b = pol["dd_start"], pol["dd_stop"]
    return min(1.0, max(0.0, (b - dd) / (b - a)))


def policy_fraction(p, lo, c, dd=0.0, pol=None):
    """The house rule: quarter Kelly on the careful chance, shrunk in a drawdown, capped a trade."""
    return min(pol["max_trade"], uncertain_kelly(p, lo, c, dd, pol) * dd_scale(dd, pol))


def halted(dd, was_halted, pol) -> bool:
    return dd >= (pol["dd_resume"] if was_halted else pol["dd_stop"]) - 1e-9


def size(sig, pf: Portfolio, pol: dict, depth: int | None = None) -> dict:
    """{fraction, dollars, count, limit, reasons}. `sig` needs fair, lo, cost (all-in, a contract), level, event, group, category.
    Zero is a normal answer. One contract over the budget = skip, never round up."""
    c, E = sig["cost"], pf.equity
    none = lambda why: {"fraction": 0.0, "dollars": 0.0, "count": 0, "limit": why, "reasons": [why]}  # noqa: E731
    if E <= 0 or c <= 0:
        return none("no equity")
    if halted(pf.drawdown, pf.halted, pol):
        return none(f"drawdown stop: {pf.drawdown:.0%} below the peak")
    lvl = pol["level_scale"].get(str(int(sig.get("level") or 0)), 0.0)
    if lvl <= 0:
        return none("evidence level 0: ideas are watched, not traded")
    want = policy_fraction(sig["fair"], sig["lo"], c, pf.drawdown, pol) * lvl
    cap = pol["max_trade"] if int(sig.get("level") or 0) >= 4 else pol["max_trade_unproven"]
    test = sig.get("test")                                    # a frozen rule being measured on paper: one contract for every $100, whatever our own estimate says
    if test:
        want = max(1, int(E // 100)) * c / E
    if want <= 0:
        return none("no edge left at the careful end of the range")
    room = {
        "sizing rule": want,
        "trade cap": cap,
        "event cap": pol["max_event"] - pf.by_event.get(sig.get("event"), 0.0) / E,
        "correlated cap": pol["max_group"] - pf.by_group.get(sig.get("group"), 0.0) / E,
        "category cap": pol["max_category"] - pf.by_category.get(sig.get("category"), 0.0) / E,
        "total cap": pol["max_total"] - pf.total / E,
        "cash floor": pf.cash / E - pol["min_cash"],
    }
    why = min(room, key=room.get)
    f = max(0.0, room[why])
    unit = c * (sig.get("payout") or 1)                       # dollars one contract (or one whole set) ties up
    n = int(f * E / unit + 1e-9)
    if n < 1 and why == "sizing rule" and not test:           # a drawdown alone must not silence a bet for good: one contract stays while it fits every cap
        whole = policy_fraction(sig["fair"], sig["lo"], c, 0.0, pol) * lvl
        if min(whole, *(v for k, v in room.items() if k != "sizing rule")) * E / unit >= 1:
            n, why, f = 1, "one contract", unit / E
    if depth is not None and int(depth * pol["max_depth"]) < n:
        n, why = int(depth * pol["max_depth"]), "size on offer"
    if n < 1:
        out = none("one contract is over the budget" if why == "sizing rule" or f > 0 else f"{why} is used up")
        out["fraction"] = f
        return out
    return {"fraction": f, "dollars": n * unit, "count": n, "limit": why, "reasons": [why]}
