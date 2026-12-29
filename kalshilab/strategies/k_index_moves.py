"""S&P and Nasdaq close and hourly markets next to how far NQ / ES really moved from this clock time since 2021. WATCH ONLY: tested on 2026 in
research/kalshi26/k-index and it did not beat Kalshi's price, so it gives a fair number and never a range (the engine sizes nothing without one).

Centre = the middle of Kalshi's own ladder (no live index feed is read), width = real moves at this clock scaled by the VIX / VXN close of the day before."""
from __future__ import annotations

import csv
import json
import os
from datetime import timedelta
from zoneinfo import ZoneInfo

from ..base import Strategy, num, when

ET = ZoneInfo("America/New_York")
HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = {"KXINX": "ES", "KXINXU": "ES", "KXNASDAQ100": "NQ", "KXNASDAQ100U": "NQ"}
FEAR = {"ES": "VIX_1d.csv", "NQ": "VXN_1d.csv"}
GAP, SHOW, OLD = .03, 3, 6                # cents after the ask to be listed, how many an event, days a fear index may be old


def table():
    with open(os.path.join(HERE, "..", "models", "index_moves.json")) as f:
        return json.load(f)


def fear(sym, day, folder=None):
    """the last close strictly before `day`, or None when the file is too old"""
    best = None
    try:
        with open(os.path.join(folder or os.path.join(HERE, "..", "..", "data"), FEAR[sym])) as f:
            for r in csv.DictReader(f):
                if r["date"] < day.isoformat() and num(r["close"]):
                    best = r
    except OSError:
        return None
    return num(best["close"]) if best and best["date"] >= (day - timedelta(days=OLD)).isoformat() else None


def span(m):
    """(low, high) of what the market pays on, None = open end"""
    lo, hi, t = num(m.get("floor_strike")), num(m.get("cap_strike")), m.get("strike_type")
    if t in ("greater", "greater_or_equal"):
        return lo, None
    if t == "less":
        return None, hi
    return (lo, hi) if t == "between" else (None, None)


def step(xs, ys, x):
    if x <= xs[0]:
        return ys[0] / 2
    if x >= xs[-1]:
        return (1 + ys[-1]) / 2
    i = next(i for i, v in enumerate(xs) if v >= x)
    a, b = xs[i - 1], xs[i]
    return ys[i] if b == a else ys[i - 1] + (ys[i] - ys[i - 1]) * (x - a) / (b - a)


def centre(rows):
    """the level where Kalshi's own prices put half the chance; rows = [(low, high, middle price)]"""
    up = sorted((lo, p) for lo, hi, p in rows if hi is None and lo is not None)
    if len(up) >= 6:                                        # above / below ladder
        for (a, p), (b, q) in zip(up, up[1:]):
            if p >= .5 >= q and p > q:
                return a + (b - a) * (p - .5) / (p - q)
        return None
    s, run = sum(p for *_, p in rows), 0.0
    if not .7 <= s <= 1.5:
        return None
    for lo, hi, p in sorted(rows, key=lambda r: r[0] if r[0] is not None else -1):
        if run + p / s >= .5:
            return None if lo is None or hi is None else lo + (hi - lo) * (.5 - run) * s / p
        run += p / s
    return None


class IndexMoves(Strategy):
    id = "k_index_moves"
    name = "S&P and Nasdaq against five years of moves"
    level = 0
    info = {"version": "1", "hypothesis": "The clock and the fear index say how far the index still moves; a range priced too far from that is wrong.",
            "fails": "Kalshi's price already holds the same width. It did in 2026.", "verdict": "Watched, never sized."}

    def scan(self, ctx):
        now, tab, out = ctx.now.astimezone(ET), table(), []
        for e in ctx.events:
            sym = SERIES.get(e.get("series_ticker") or e["event_ticker"].split("-")[0])
            ms = [m for m in e.get("markets") or [] if ctx.tradable(m)]
            if not sym or not ms:
                continue
            c = when(ms[0]["close_time"]).astimezone(ET)
            left = (c - now).total_seconds() / 300
            if c.date() != now.date() or c.minute or not 2 <= left <= 72 or now.hour * 60 + now.minute < 545:
                continue
            slot = c.hour * 12
            near = min((k for k in tab["moves"][sym] if k.endswith(f"-{slot}")), key=lambda k: abs(slot - int(k.split("-")[0]) - left), default=None)
            v = fear(sym, now.date())
            if near is None or v is None:
                continue
            k, n, xs = tab["moves"][sym][near]
            width = k * v / 100 / 252 ** .5 * (left / (slot - int(near.split("-")[0]))) ** .5
            q = [(m, span(m), ctx.quote(m)) for m in ms]
            # a step without a real two-sided price says nothing: read as 0% it pulled the centre to itself (12-29, "58c cheap")
            mid = centre([(lo, hi, ((b or 0) + (a or 1)) / 2 if b or a else 0) for _, (lo, hi), (b, _, a, _) in q
                          if (lo, hi) != (None, None) and (lo is not None and hi is not None or (a or 1) - (b or 0) <= .10)])
            if not mid:
                continue
            ys, best = [p / 100 for p in tab["points"]], []
            f = lambda x: step(xs, ys, (x / mid - 1) / width)
            for m, (lo, hi), (b, _, a, _) in q:
                if (lo, hi) == (None, None) or b is None or a is None or a - b > .10:
                    continue
                p = (1 if hi is None else f(hi)) - (0 if lo is None else f(lo))
                side, fair, pay = max((("YES", p, a), ("NO", 1 - p, 1 - b)), key=lambda x: x[1] - x[2])
                if fair - pay >= GAP:
                    best.append((fair - pay, m["ticker"], side, fair))
            for gap, tk, side, fair in sorted(best, reverse=True)[:SHOW]:
                out.append({"ticker": tk, "side": side, "fair": round(fair, 4), "group": f"index-{sym}-{c:%Y%m%d}",
                            "why": f"{n} days of {sym} moves from this clock time, scaled by yesterday's fear index at {v:g}, call it {100 * gap:.0f}c cheap.",
                            "evidence": "Tested on 2026: these bets did not beat the price after fees (research/kalshi26/k-index).", "fails": self.info["fails"]})
        return out
