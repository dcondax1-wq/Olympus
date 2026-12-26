"""k-struct: books, sizes, dates and rules text for the scans in this folder. Paper research, public reads only.
The set finder itself is kalshilab/strategies/_struct_graph.py."""
import gzip
import json
import math
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, "/home/user/kshare")


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from kalshilab.strategies._struct_graph import bucket_grid, cut, cycles, fee1, num  # noqa: E402,F401  one copy of the finder: the paper strategy uses it too


def load(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(x) for x in f]


def books(kx, tickers):
    """{ticker: book}, 100 to a request. Kalshi wants `tickers=a&tickers=b` here: with commas it silently answers for one market only."""
    out = {}
    for i in range(0, len(tickers), 100):
        r = kx.get("markets/orderbooks?" + "&".join("tickers=" + t for t in tickers[i:i + 100]), fresh=True) or {}
        out |= {b["ticker"]: b for b in r.get("orderbooks", [])}
    return out


def quote(m):
    """(yes bid, yes ask) or None where nobody quotes. A set always buys: YES at the ask, NO at 1 - bid."""
    b, a = num(m.get("yes_bid_dollars")), num(m.get("yes_ask_dollars"))
    return (b if b and b > 0 and (num(m.get("yes_bid_size_fp")) or 0) >= 1 else None, a if a and a < 1 and (num(m.get("yes_ask_size_fp")) or 0) >= 1 else None)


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
    if any(x.least == 1 for x in legs):                               # a Kalshi leg: whole contracts only
        ends = {math.floor(n + 1e-9) for n in ends}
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
