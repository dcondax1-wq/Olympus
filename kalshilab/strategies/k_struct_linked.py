"""Linked events: contracts of DIFFERENT events that hang on the same number, whose prices cannot all be true together.

builtin/ladder.py checks one event at a time and pairs of steps. This one also joins
  the hourly crypto steps, the hourly ranges and the 15-minute up / down market that end on the same 60-second average,
  a game's winner market and both teams' "wins by over X" steps,
  steps and ranges inside one event in any mix of legs.
Research, counts and what was left after fees: research/kalshi26/k-struct/REPORT.md
"""
from __future__ import annotations

import json
import re
from collections import defaultdict

from ..base import Strategy, num
from ._struct_graph import bucket_grid, cut, cycles, fee1

COINS = ("BTC", "ETH", "SOL", "XRP", "BNB", "HYPE")
ONE_LINE = {"KXSOLE": "KXSOL"}                                    # Kalshi's own odd name for the Solana ranges


def family(e):
    """events that end on the same number at the same second share this key"""
    s, code = e.get("series_ticker") or "", e["event_ticker"].split("-", 1)[-1]
    s = ONE_LINE.get(s, s)
    for c in COINS:
        if s in ("KX" + c, "KX" + c + "D"):
            return "KX" + c, code
        if s == "KX" + c + "15M" and code.endswith("00"):
            return "KX" + c, code[:-2]                            # ...26DEC261800 ends with the 6 PM hour
    return None


def margin(ms, teams):
    """[(market, low node, high node)] on the line 'how much the first team wins by'"""
    a, b = teams
    out = []
    for m in ms:
        suf = m["ticker"].rsplit("-", 1)[-1]
        if suf == "TIE":
            out.append((m, (0, 0), (0, 1)))
        elif suf in teams:
            out.append((m, (0, 1), "HI") if suf == a else (m, "LO", (0, 0)))
        else:
            f, t = num(m.get("floor_strike")), re.sub(r"\d+$", "", suf)
            if f is not None and t in teams and m.get("strike_type") == "greater":
                out.append((m, (f, 1), "HI") if t == a else (m, "LO", (-f, 0)))
    return out


class Linked(Strategy):
    id = "k_struct_linked"
    name = "Linked events that must agree"
    level = 2
    info = {
        "rank": 6,
        "hypothesis": "Markets on the same number are quoted by different people, so for a moment they can contradict each other.",
        "edge": "Arithmetic: a set that must pay more than it costs.",
        "evidence": "Dec 26 2026, 12,164 open events: one proven gap in the real books, worth 5 cents. See research/kalshi26/k-struct/REPORT.md.",
        "data": "Kalshi's public events and order books.",
        "risk": "A leg that does not fill, a postponed game or a rounding rule that differs between the two markets.",
        "capital": "Whole set paid up front until settlement.",
        "scale": "Tiny: limited by the thinnest leg.",
        "competition": "High: market makers quote these markets from one model.",
        "fails": "The gap is gone before every leg fills.",
        "verdict": "Watch only: almost nothing to take.",
    }

    def boards(self, ctx):
        """(title, event, [(market, low, high)], grid)"""
        fam, games = defaultdict(list), {}
        for e in ctx.events:
            k = family(e)
            if k:
                fam[k].append(e)
            else:
                games[(e.get("series_ticker"), e["event_ticker"].split("-", 1)[-1])] = e
                rng = [m for m in e.get("markets") or [] if m.get("strike_type") == "between"]
                if len(rng) > 1 and len({json.dumps(m.get("custom_strike"), sort_keys=True) for m in e["markets"]}) == 1:
                    yield e, [(m, *cut(m)) for m in e["markets"] if cut(m)], bucket_grid(rng)
        for es in fam.values():
            ms = [m for e in es for m in e.get("markets") or []]
            if len({m.get("close_time") for m in ms}) == 1:
                yield es[0], [(m, *cut(m)) for m in ms if cut(m)], bucket_grid(ms)
        for (s, code), e in games.items():
            sp = games.get(((s or "")[:-4] + "SPREAD", code)) if (s or "").endswith("GAME") else None
            if not sp:
                continue
            teams = [m["ticker"].rsplit("-", 1)[-1] for m in e.get("markets") or [] if not m["ticker"].endswith("-TIE")]
            if len(teams) == 2:
                yield e, margin(e["markets"] + (sp.get("markets") or []), teams), 0

    def scan(self, ctx):
        hair, out = ctx.cfg["paper"]["basket_haircut"], []
        for e, board, grid in self.boards(ctx):
            legs, by = [], {}
            for m, lo, hi in board:
                if ctx.tradable(m):
                    b, _, a, _ = ctx.quote(m)
                    by[m["ticker"]] = m
                    legs.append((m["ticker"], lo, hi, b, a, 1.0))
            r = cycles(legs, grid) if len(legs) > 1 else None
            if not r or r[0] <= 0:
                continue
            px = [legs_px(next(x for x in legs if x[0] == t), sd) for t, sd in r[1]]
            pay = round(r[0] + sum(p + fee1(p) for p in px))
            names = [f"{sd} {by[t].get('yes_sub_title') or t}" for t, sd in r[1]]
            out.append({
                "ticker": e["event_ticker"], "event": e["event_ticker"], "title": e.get("title") or "", "contract": " + ".join(names[:4]) + (f" + {len(names) - 4} more" if len(names) > 4 else ""),
                "side": "SET", "set": "linked", "payout": pay, "legs": [{"ticker": t, "side": sd} for t, sd in r[1]],
                "fair": 1 - hair, "lo": 1 - 2 * hair, "hi": 1.0, "category": e.get("category"), "group": "ladder:" + e["event_ticker"],
                "why": f"These {len(names)} contracts hang on one number. Whatever it turns out to be, they pay at least ${pay} together.",
                "evidence": "Arithmetic on the contract terms; the paper record decides whether it can be filled.",
                "fails": "A leg does not fill, a game is postponed or voided, or the two markets round the same number differently.",
                "order": "limit, every leg at once, take or cancel", "cancel": "any leg missing at its price: no set",
            })
        return out


def legs_px(x, side):
    return x[4] if side == "YES" else 1 - x[3]
