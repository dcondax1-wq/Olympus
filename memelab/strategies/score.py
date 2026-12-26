"""From trades to honest numbers: costs in, both halves, against cash and bitcoin, without the lucky part, and the price of having tried 12 things."""
from __future__ import annotations

import numpy as np

from . import engine as E


class Clock:
    """Bitcoin's price at any hour, and the calendar the money is laid out on."""

    def __init__(self, btc_h, start, end):
        self.t, self.o, self.c = btc_h["t"], btc_h["o"], btc_h["c"]
        self.d0 = (start - E.MONDAY) // E.WEEK * E.WEEK + E.MONDAY       # begin on a Monday
        self.end = end
        self.days = (end - self.d0 + E.DAY - 1) // E.DAY
        self.weeks = (self.days + 6) // 7
        ends = self.d0 + (np.arange(self.days) + 1) * E.DAY
        self.close = self.c[np.clip(np.searchsorted(self.t, ends) - 1, 0, None)]

    def at(self, t):
        i = int(np.searchsorted(self.t, t))
        return float(self.o[i]) if i < len(self.t) and self.t[i] == t else float(self.c[max(0, min(i, len(self.t)) - 1)])


def layout(clock, p0, p1, t0, t1, closes, final):
    """Daily change of one $100 trade, marked at what a sale would leave: (first day, changes). They add up to `final` exactly."""
    a = (t0 - clock.d0) // E.DAY
    b = max(a, min(clock.days - 1, (t1 - 1 - clock.d0) // E.DAY))
    marks = np.array([E.money(p0, c) for c in closes[a:b]] + [final])
    return a, np.diff(np.concatenate([[0.0], marks]))


def coin_closes(k, clock):
    """Close of every calendar day, carried over days without a trade."""
    ends = clock.d0 + (np.arange(clock.days) + 1) * E.DAY
    i = np.searchsorted(k["t"], ends) - 1
    return np.where(i >= 0, k["c"][np.clip(i, 0, None)], np.nan)


def paths(trades, closes, clock):
    """(days of money, days of money if the same dollars had been in bitcoin, dollars out each day)."""
    me, btc, out = np.zeros(clock.days), np.zeros(clock.days), np.zeros(clock.days)
    for r in trades:
        a, d = layout(clock, r["p0"], r["p1"], r["t0"], r["t1"], closes[r["coin"]], r["pnl"])
        me[a:a + len(d)] += d
        out[a:a + len(d)] += 100
        a, d = layout(clock, clock.at(r["t0"]), clock.at(r["t1"]), r["t0"], r["t1"], clock.close, r["btc"])
        btc[a:a + len(d)] += d
    return me, btc, out


def by_week(days):
    return np.add.reduceat(days, np.arange(0, len(days), 7))


def drawdown(days):
    e = np.concatenate([[0.0], np.cumsum(days)])
    return float((np.maximum.accumulate(e) - e).max())


def prepare(trades, clock):
    for r in trades:
        r["pnl"] = E.pnl(r)
        r["btc"] = E.money(clock.at(r["t0"]), clock.at(r["t1"]))
    return trades


def r2(x, n=2):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def part(trades):
    p, b = np.array([r["pnl"] for r in trades]), np.array([r["btc"] for r in trades])
    if not len(p):
        return dict(trades=0, weeks=0, net=None, median=None, win=None, btc=None, total=0.0)
    return dict(trades=len(p), weeks=len({E.week(r["t0"]) for r in trades}), net=r2(p.mean()), median=r2(np.median(p)), win=r2((p > 0).mean(), 3), btc=r2(b.mean()), total=r2(p.sum()))


def card(trades, closes, clock, split):
    """Everything one rule has to show."""
    out = dict(all=part(trades), older=part([r for r in trades if r["t0"] < split]), newer=part([r for r in trades if r["t0"] >= split]))
    if not trades:
        return out, np.zeros(clock.weeks), np.zeros(clock.weeks)
    p = np.array([r["pnl"] for r in trades])
    wk = np.array([E.week(r["t0"]) for r in trades])
    sums = {w: p[wk == w].sum() for w in set(wk.tolist())}
    best_w = max(sums, key=sums.get)
    cut = int(np.ceil(len(p) * 0.05))
    order = np.sort(p)
    rest = p[wk != best_w]
    best = max(trades, key=lambda r: r["pnl"])
    gross = np.array([(0.0 if r["why"] == "stopped" else r["p1"]) / r["p0"] for r in trades])
    me, btc, money = paths(trades, closes, clock)
    out.update(
        no_best_trade=r2(order[:-1].mean()) if len(p) > 1 else None,
        no_best_5pct=r2(order[:-cut].mean()) if len(p) > cut else None,
        no_best_week=r2(rest.mean()) if len(rest) else None,
        best=dict(coin=best["coin"], t0=best["t0"], pnl=r2(best["pnl"])), worst=r2(p.min()),
        drawdown=r2(drawdown(me)), drawdown_btc=r2(drawdown(btc)), most_money_in=r2(money.max(), 0), avg_money_in=r2(money.mean(), 0),
        days_held=r2(np.mean([(r["t1"] - r["t0"]) / E.DAY for r in trades]), 1),
        before_costs=r2(100 * (gross.mean() - 1)), break_even_cost=r2(100 * (1 - 1 / gross.mean())) if gross.mean() > 1 else 0.0,
        half_costs=r2(np.mean([E.pnl(r, 0.5) for r in trades])), double_costs=r2(np.mean([E.pnl(r, 2.0) for r in trades])),
        stopped=sum(r["why"] == "stopped" for r in trades), still_open=sum(r["why"] == "open" for r in trades),
        stopped_at_last_price=r2(np.mean([E.pnl(r, stopped_zero=False) for r in trades])),
        left=sum(r["why"] == "left" for r in trades), net_if_left_is_zero=r2(np.mean([E.money(r["p0"], 0) if r["why"] == "left" else r["pnl"] for r in trades])),
        coins=len({r["coin"] for r in trades}), coins_up=sum(sum(r["pnl"] for r in trades if r["coin"] == n) > 0 for n in {r["coin"] for r in trades}))
    return out, by_week(me), by_week(me - btc)


def luck(weeks, block=4, n=10000, seed=1226):
    """weeks: rules x weeks of dollars. One shuffle of blocks for all rules at once, so their moving together is kept.
    Returns (chance alone, chance counting every try) per rule, one sided, that a rule with no edge does this well."""
    w = np.asarray(weeks, float)
    R, T = w.shape
    rng = np.random.default_rng(seed)
    m = w.mean(1)
    ix = (rng.integers(0, T, (n, -(-T // block)))[:, :, None] + np.arange(block)).reshape(n, -1)[:, :T] % T
    boot = np.stack([w[r][ix].mean(1) for r in range(R)])
    se = boot.std(1)
    ok = se > 0
    z = np.where(ok, m / np.where(ok, se, 1), -np.inf)
    null = np.where(ok[:, None], (boot - m[:, None]) / np.where(ok, se, 1)[:, None], -np.inf)
    alone = (1 + (null >= z[:, None]).sum(1)) / (n + 1)
    top = null.max(0)
    counted = (1 + (top[None, :] >= z[:, None]).sum(1)) / (n + 1)
    return alone, counted


def could_see(trades, clock, tries_z, block=4, n=5000, seed=1226):
    """How big the true net per $100 had to be for this test to notice it: (half the time, 8 times in 10), counting all tries. Same shuffles as net_range."""
    x = shuffles(trades, clock, block, n, seed)
    return [r2(tries_z * x.std()), r2((tries_z + 0.84) * x.std())]


def needed(weeks, block=4, n=10000, seed=1226):
    """How many standard errors the best of all rules reaches by luck 1 time in 20."""
    w = np.asarray(weeks, float)
    T = w.shape[1]
    ix = (np.random.default_rng(seed).integers(0, T, (n, -(-T // block)))[:, :, None] + np.arange(block)).reshape(n, -1)[:, :T] % T
    b = np.stack([r[ix].mean(1) for r in w if r.std() > 0])
    return float(np.percentile(((b - b.mean(1, keepdims=True)) / b.std(1, keepdims=True)).max(0), 95))


def net_range(trades, clock):
    """90% range of the net per $100 trade, whole weeks shuffled in blocks."""
    x = shuffles(trades, clock)
    return [r2(np.percentile(x, 5)), r2(np.percentile(x, 95))] if len(x) else None


def shuffles(trades, clock, block=4, n=5000, seed=1226):
    s, c = np.zeros(clock.weeks), np.zeros(clock.weeks)
    for r in trades:
        w = min(clock.weeks - 1, (r["t0"] - clock.d0) // E.WEEK)
        s[w] += r["pnl"]
        c[w] += 1
    T = clock.weeks
    ix = (np.random.default_rng(seed).integers(0, T, (n, -(-T // block)))[:, :, None] + np.arange(block)).reshape(n, -1)[:, :T] % T
    a, b = s[ix].sum(1), c[ix].sum(1)
    return a[b > 0] / b[b > 0]


def marks(c):
    """The six pass marks, in the order of rules.json."""
    o, n = c["older"], c["newer"]
    good = lambda x: x is not None and x > 0
    return [good(o["net"]), good(n["net"]), bool(o["trades"] and n["trades"] and o["net"] > o["btc"] and n["net"] > n["btc"]),
            good(c.get("no_best_trade")) and good(c.get("no_best_week")), c["all"]["weeks"] >= 30, c.get("luck_counted", 1.0) <= 0.05]


def verdict(c):
    return "PASS" if all(c["marks"]) else "NOT PROVEN" if (c["all"]["net"] or 0) > 0 else "LOSES"


def pick(cards):
    can = [i for i, c in cards.items() if c["older"]["weeks"] >= 20]
    return max(can, key=lambda i: cards[i]["older"]["net"]) if can else None
