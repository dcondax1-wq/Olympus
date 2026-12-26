"""k-struct: find sets of contracts that must pay more than they cost. Paper research, public reads only.

One idea does every number ladder: let F(x) be the price of "the result is at least x". Every quote is a limit on F(a) - F(b), and so is common sense
(F falls as x rises, F = $1 below everything, $0 above everything). If the limits contradict each other, the chain that contradicts is a set of
contracts that pays more than it costs. A loop with a negative sum in that graph = such a set, and no loop = there is none, whatever the combination."""
import gzip
import json
import math
import re
import sys
from collections import defaultdict

sys.path.insert(0, "/home/user/kshare")


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(x) for x in f]


def fee1(p, mult=1.0, rate=.07):
    """fee of one contract, not rounded (rounding is applied to the whole order when a set is sized)"""
    return rate * mult * p * (1 - p)


def quote(m):
    """(yes bid, yes ask) or None where nobody quotes. A set always buys: YES at the ask, NO at 1 - bid."""
    b, a = num(m.get("yes_bid_dollars")), num(m.get("yes_ask_dollars"))
    return (b if b and b > 0 and (num(m.get("yes_bid_size_fp")) or 0) >= 1 else None, a if a and a < 1 and (num(m.get("yes_ask_size_fp")) or 0) >= 1 else None)


# ------------------------------------------------------------------ number ladders as a graph of limits
def cut(m):
    """The market as limits on F: (kind, low node, high node). node = (value, 0) for 'at or above value', (value, 1) for 'above value'."""
    t, f, c = m.get("strike_type"), num(m.get("floor_strike")), num(m.get("cap_strike"))
    if t in ("less", "greater") and f is not None and c is not None:         # Kalshi files "exactly 9" as "less" with both ends set: not a step
        return None
    if t == "greater" and f is not None:
        return (f, 1), "HI"
    if t == "greater_or_equal" and f is not None:
        return (f, 0), "HI"
    if t == "less" and c is not None:
        return "LO", (c, 0)
    if t == "less_or_equal" and c is not None:
        return "LO", (c, 1)
    if t == "between" and f is not None and c is not None:
        return (f, 0), (c, 1)
    return None


def merge_nodes(points, grid):
    """(a, above) and (a + grid, at or above) are the same line when results only come in steps of `grid`."""
    if not grid:
        return {p: p for p in points}
    out = {}
    for v, s in points:
        out[(v, s)] = (round(v + grid, 6), 0) if s else (round(v, 6), 0)
    return out


def bucket_grid(ms):
    """The step between two neighbouring ranges, if they show one."""
    b = sorted((num(m["floor_strike"]), num(m["cap_strike"])) for m in ms if m.get("strike_type") == "between" and num(m.get("floor_strike")) is not None and num(m.get("cap_strike")) is not None)
    d = {round(y[0] - x[1], 6) for x, y in zip(b, b[1:])}
    return d.pop() if len(d) == 1 and 0 < min(d | {9}) <= 1 else 0


def cycles(legs, grid=0, mid=False, flip=False):
    """legs: [(market id, low node, high node, bid, ask, fee mult)]. Returns the best set as (edge per set, [(id, side)]) or None.
    Bellman-Ford over limits F(u) - F(v) <= w."""
    pts = {n for x in legs for n in x[1:3] if n not in ("LO", "HI")}
    mg = merge_nodes(pts, grid)
    order = ["LO"] + sorted(set(mg.values())) + ["HI"]
    ix = {n: i for i, n in enumerate(order)}
    E = [(ix["HI"], 0, 1.0, None), (0, ix["HI"], -1.0, None)]                 # F(LO) - F(HI) = 1 exactly
    for i in range(len(order) - 1):                                          # F never rises
        E.append((i, i + 1, 0.0, None))                                      # F(i+1) - F(i) <= 0 : edge i -> i+1
    for t, lo, hi, bid, ask, mult in legs:
        u, v = ix[mg.get(lo, lo)], ix[mg.get(hi, hi)]
        if u == v:
            continue
        if ask is not None:
            E.append((v, u, ask + fee1(ask, mult), (t, "YES")))              # F(u) - F(v) <= ask + fee
        if bid is not None:
            E.append((u, v, -bid + fee1(bid, mult), (t, "NO")))              # F(v) - F(u) <= -bid + fee
    n = len(order)
    d, pre = [0.0] * n, [None] * n
    x = None
    for _ in range(n + 1):
        x = None
        for k, (a, b, w, _l) in enumerate(E):
            if d[a] + w < d[b] - 1e-9:
                d[b], pre[b], x = d[a] + w, k, b
        if x is None:
            return None
    for _ in range(n):
        x = E[pre[x]][0]
    cyc, y = [], x
    while True:
        k = pre[y]
        cyc.append(E[k])
        y = E[k][0]
        if y == x:
            break
    return -sum(e[2] for e in cyc), [e[3] for e in cyc if e[3]]


# ------------------------------------------------------------------ sizing on real books
class Leg:
    """asks: [(price, size)] best first; fee(price) per contract."""

    def __init__(self, asks, rate, step=1e-4, least=1):
        self.asks, self.rate, self.step, self.least = asks, rate, step, least

    def cost(self, n):
        """dollars to buy n, with the fee rounded up; None if the book is too thin"""
        left, c, f = n, 0.0, 0.0
        for p, s in self.asks:
            k = min(left, s)
            c += k * p
            f += self.rate * k * p * (1 - p)
            left -= k
            if left <= 1e-9:
                return c + math.ceil(f / self.step - 1e-9) * self.step, f
        return None


def kalshi_asks(book, side):
    """a Kalshi book holds bids only: the YES ask is 1 - the NO bid"""
    fp = book.get("orderbook_fp") or {}
    rows = [(round(1 - float(p), 6), float(s)) for p, s in fp.get("no_dollars" if side == "YES" else "yes_dollars") or []]
    return sorted((p, math.floor(s)) for p, s in rows if s >= 1 and 0 < p < 1)


def size(legs, pay):
    """(best number of sets, profit $, cost $, fees $, profit of one set). Every extra set must still earn. Whole contracts."""
    if not legs or any(not x.asks for x in legs):
        return 0, 0.0, 0.0, 0.0, None
    least = max(x.least for x in legs)
    one = [x.cost(least) for x in legs]
    first = None if any(c is None for c in one) else (pay * least - sum(c[0] for c in one)) / least
    ends = {least}
    for x in legs:
        s = 0
        for _, k in x.asks:
            s += k
            ends.add(s)
    best = (0, 0.0, 0.0, 0.0)
    for n in sorted(ends):
        if n < least:
            continue
        c = [x.cost(n) for x in legs]
        if any(y is None for y in c):
            break
        tot = sum(y[0] for y in c)
        if pay * n - tot > best[1] + 1e-9:
            best = (n, pay * n - tot, tot, sum(y[1] for y in c))
    return (*best, first)


# ------------------------------------------------------------------ rules text
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
MON = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
DATE = re.compile(rf"\b(?:(?:{MON})[a-z]*\.? \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}|(?:{MON})[a-z]* \d{{4}}|20[2-4]\d)\b", re.I)
_M = {x.lower(): i + 1 for i, x in enumerate(MON.split("|"))}


def date_key(s):
    m = re.match(rf"({MON})[a-z]*\.? (?:(\d{{1,2}})(?:st|nd|rd|th)?,? )?(\d{{4}})", s, re.I)
    return (int(m[3]), _M[m[1].lower()[:3]], int(m[2] or 0)) if m else (int(s), 0, 0)


def deadline(m):
    """(rules with dates blanked, the one 'before / by' date) when the rules carry a single deadline, else None."""
    r = m.get("rules_primary") or ""
    ds = list(DATE.finditer(r))
    if not ds:
        return None
    keys = {date_key(d[0]) for d in ds}
    if len(keys) != 1 or not re.search(r"\b(before|by|prior to)\s*$", r[:ds[0].start()], re.I):
        return None
    return DATE.sub("#", r), keys.pop()


def by_event(es):
    return {e["event_ticker"]: e for e in es}


def groups(items, key):
    g = defaultdict(list)
    for x in items:
        k = key(x)
        if k is not None:
            g[k].append(x)
    return g
