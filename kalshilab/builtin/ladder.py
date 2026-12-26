"""Ladder and range consistency: sets of contracts on one event whose prices cannot all be right at once.

Four sets, all bought at real asks:
  every-NO    outcomes that exclude each other: at most one can win, so NO on k of them pays at least k - 1
  every-YES   ranges that also cover every value (below / between ... / above): exactly one wins, so YES on all pays 1
  steps       "above a" and "above b" with a < b: YES on the easy one + NO on the hard one always pays at least 1
  deadlines   "before June" and "before July": YES on the later + NO on the earlier always pays at least 1
The proof is arithmetic IF the rules are read right and every leg fills. Those two ifs are the risk, so a set is never called risk-free.
"""
from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal

from ..base import Strategy, num


def _k(price, mult=1.0):
    """Price plus a quick fee estimate, for picking candidates only."""
    return price + 0.07 * mult * price * (1 - price)


def covers_everything(markets) -> float:
    """The step between ranges (1, 0.1, 0.01 ...) when the strikes prove that every value on that grid is in exactly one range, else 0.
    One 'less', one 'greater', and 'between' ranges that each start one step after the last one ended."""
    less = [m for m in markets if m.get("strike_type") == "less"]
    more = [m for m in markets if m.get("strike_type") == "greater"]
    mid = sorted((m for m in markets if m.get("strike_type") == "between"), key=lambda m: num(m.get("floor_strike")) or 0)
    if len(less) != 1 or len(more) != 1 or len(less) + len(more) + len(mid) != len(markets) or not mid:
        return 0
    raw = [less[0].get("cap_strike")] + [x for m in mid for x in (m.get("floor_strike"), m.get("cap_strike"))] + [more[0].get("floor_strike")]
    if any(num(x) is None for x in raw):
        return 0
    v = [Decimal(str(x)) for x in raw]
    lo, hi, rng = v[0], v[-1], list(zip(v[1:-1:2], v[2:-1:2]))
    if lo != rng[0][0] or hi != rng[-1][1] or any(b < a for a, b in rng):
        return 0
    steps = {b[0] - a[1] for a, b in zip(rng, rng[1:])} or {Decimal(1)}
    g = steps.pop()
    if steps or g not in (Decimal(1), Decimal("0.1"), Decimal("0.01"), Decimal("0.001"), Decimal("0.0001")) or any(x % g for x in v):
        return 0
    return float(g)


_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def same_question(a, b, lo, hi) -> bool:
    """Two threshold markets ask the same thing: same rules text apart from one number, and that number is the strike."""
    if a.get("custom_strike") != b.get("custom_strike") or a.get("close_time") != b.get("close_time"):
        return False
    ra, rb = a.get("rules_primary") or "", b.get("rules_primary") or ""
    if not ra or _NUM.sub("#", ra) != _NUM.sub("#", rb) or (a.get("rules_secondary") or "") != (b.get("rules_secondary") or ""):
        return False
    na, nb = ([float(x.replace(",", "")) for x in _NUM.findall(r)] for r in (ra, rb))
    diff = {(x, y) for x, y in zip(na, nb) if x != y}
    return len(diff) == 1 and all(abs(x - lo) <= 1 and abs(y - hi) <= 1 and x < y for x, y in diff)


_DATE = re.compile(r"(before|by) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2}), (\d{4})", re.I)


def _dates(text):
    return [datetime.strptime(f"{m[2][:3].title()} {m[3]} {m[4]}", "%b %d %Y") for m in _DATE.finditer(text)]


def earlier_deadline(a, b) -> bool:
    """a and b ask the same thing with one deadline, and a's comes first: whenever a pays YES, b must too."""
    ra, rb = a.get("rules_primary") or "", b.get("rules_primary") or ""
    sa, sb = a.get("rules_secondary") or "", b.get("rules_secondary") or ""
    da, db = _dates(ra), _dates(rb)
    if not da or len(da) != len(db) or _DATE.sub("#", ra) != _DATE.sub("#", rb) or _DATE.sub("#", sa) != _DATE.sub("#", sb):
        return False
    diff = {(x, y) for x, y in zip(da + _dates(sa), db + _dates(sb)) if x != y}
    return len(diff) == 1 and all(x < y for x, y in diff) and str(a.get("close_time")) < str(b.get("close_time"))


class Ladder(Strategy):
    id = "ladder"
    name = "Ladder and range consistency"
    level = 2
    info = {
        "rank": 2,
        "hypothesis": "Prices on one event must add up. When people quote each contract alone, the set can briefly cost less than it must pay.",
        "edge": "Arithmetic, not a forecast: buy a full set below its smallest possible payout.",
        "evidence": "The logic is proven and past hourly quotes show rare, tiny gaps; whether they can be filled is what the paper record measures.",
        "data": "Kalshi's public events and order books.",
        "risk": "A leg that does not fill, rules that differ from the title, a voided market.",
        "capital": "Whole set paid up front until settlement.",
        "scale": "Small: limited by the thinnest leg.",
        "competition": "High: fast market makers check the same sums.",
        "fails": "The gap is gone before every leg fills, or a tie / void pays differently.",
        "verdict": "Paper only until fills on the second look are proven.",
    }

    def candidates(self, ctx):
        """(rough edge a set, event, kind, legs[(market, side)], smallest payout) from the listing's best quotes."""
        near = ctx.cfg["scan"]["near_miss"]
        for e in ctx.events:
            ms = [m for m in e.get("markets") or [] if ctx.tradable(m)]
            if len(ms) < 2:
                continue
            q = {m["ticker"]: ctx.quote(m) for m in ms}
            best = []
            if e.get("mutually_exclusive"):
                legs = [m for m in ms if q[m["ticker"]][0] and _k(1 - q[m["ticker"]][0]) < 1]
                if len(legs) >= 2:
                    edge = len(legs) - 1 - sum(_k(1 - q[m["ticker"]][0]) for m in legs)
                    best.append((edge, e, "every-NO", [(m, "NO") for m in legs], len(legs) - 1))
                if len(ms) == len(e["markets"]) and covers_everything(ms) and all(q[m["ticker"]][2] for m in ms):
                    edge = 1 - sum(_k(q[m["ticker"]][2]) for m in ms)
                    best.append((edge, e, "every-YES", [(m, "YES") for m in ms], 1))
            else:
                best += self._steps(e, ms, q, near) + self._deadlines(e, ms, q, near)
            best = [b for b in best if b[0] / b[4] > -near]
            if best:
                yield max(best, key=lambda b: b[0] / b[4])

    @staticmethod
    def _steps(e, ms, q, near):
        out = []
        for kind, key, sign in (("greater", "floor_strike", 1), ("greater_or_equal", "floor_strike", 1), ("less", "cap_strike", -1), ("less_or_equal", "cap_strike", -1)):
            rows = [(num(m.get(key)), m) for m in ms if m.get("strike_type") == kind and num(m.get(key)) is not None]
            rows.sort(key=lambda r: sign * r[0])                     # easiest first
            for i, (sa, a) in enumerate(rows):
                ask = q[a["ticker"]][2]
                if not ask:
                    continue
                for sb, b in rows[i + 1:]:
                    bid = q[b["ticker"]][0]
                    if not bid or sa == sb:
                        continue
                    edge = 1 - _k(ask) - _k(1 - bid)
                    lo, hi = (a, b) if sa < sb else (b, a)
                    if edge > -near and same_question(lo, hi, min(sa, sb), max(sa, sb)):
                        out.append((edge, e, "steps", [(a, "YES"), (b, "NO")], 1))
        return out

    @staticmethod
    def _deadlines(e, ms, q, near):
        rows = sorted((m for m in ms if _DATE.search(m.get("rules_primary") or "")), key=lambda m: str(m.get("close_time")))
        out = []
        for i, a in enumerate(rows):
            bid = q[a["ticker"]][0]
            for b in rows[i + 1:] if bid else []:
                ask = q[b["ticker"]][2]
                if ask and 1 - _k(ask) - _k(1 - bid) > -near and earlier_deadline(a, b):
                    out.append((1 - _k(ask) - _k(1 - bid), e, "deadlines", [(b, "YES"), (a, "NO")], 1))
        return out

    WORDS = {
        "deadlines": "If it happens before the first date it also happened before the second, so YES on the later plus NO on the earlier always pays at least $1.",
        "every-NO": "At most one of these {n} outcomes can win, so NO on all of them pays at least ${pay}.",
        "every-YES": "These {n} ranges cover every possible result, so exactly one YES pays $1.",
        "steps": "The first is easier than the second, so YES on it plus NO on the other always pays at least $1.",
    }

    def scan(self, ctx):
        cands = sorted(self.candidates(ctx), key=lambda c: -c[0] / c[4])[:ctx.cfg["scan"]["max_sets"]]
        hair = ctx.cfg["paper"]["basket_haircut"]
        out = []
        for _, e, kind, legs, pay in cands:
            names = [f"{side} {m.get('yes_sub_title') or m['ticker']}" for m, side in legs]
            out.append({
                "ticker": legs[0][0]["ticker"] if kind in ("steps", "deadlines") else e["event_ticker"], "event": e["event_ticker"], "title": e.get("title") or "",
                "contract": " + ".join(names) if len(names) <= 4 else f"{names[0]} + {names[1]} + {len(names) - 2} more like it",
                "side": "SET", "set": kind, "payout": pay, "legs": [{"ticker": m["ticker"], "side": side} for m, side in legs],
                "fair": 1 - hair, "lo": 1 - 2 * hair, "hi": 1.0, "category": e.get("category"), "group": "ladder:" + e["event_ticker"],
                "why": self.WORDS[kind].format(n=len(legs), pay=pay),
                "evidence": "Arithmetic on the contract terms; the paper record decides whether it can be filled.",
                "fails": "A leg does not fill, the rules differ from the titles, or a market is voided." + (
                    " A result between two ranges depends on how the source rounds." if kind == "every-YES" and covers_everything([m for m, _ in legs]) < 1 else
                    " The two deadlines settle at different times, so the money waits for the later one." if kind == "deadlines" else ""),
                "order": "limit, every leg at once, take or cancel", "cancel": "any leg missing at its price: no set",
            })
        return out
