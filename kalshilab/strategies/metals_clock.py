"""Gold and silver 15-minute markets at three fixed clock times. The only rule in this repo that stayed positive on days after it was found; still small
and unproven (69 bets, and the same clock does nothing on platinum, palladium and copper), so it runs on paper only.

The bet exists for 45 seconds: 15 to 60 s after the window opens. Start `python -m kalshilab run --minutes 5 --only metals_clock` at 05:12 and 16:42 ET on weekdays; the scan
waits (at most 150 s) for the open. At any other time it returns nothing."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from ..api import ApiError
from ..base import Strategy
from ..models import clock

ET, LONDON = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
FIRST, LAST, WAIT = 15, 60, 150          # seconds
LEGS = (("KXGOLD15M", LONDON, (10, 15), "NO", "am", "gold down into the London gold auction"),
        ("KXGOLD15M", ET, (16, 45), "YES", "pm", "gold up in the last quarter hour before the futures close"),
        ("KXSILVER15M", ET, (16, 45), "YES", "pm", "silver up in the last quarter hour before the futures close"))
NAMES = ("gold_down_am", "gold_up_pm", "silver_up_pm")              # the leg's name in the record (kalshilab/clocktest.py)
SKIP = {"am": {"2026-12-25", "2026-12-28", "2027-01-01", "2027-03-26", "2027-03-29"},       # no London auction
        "pm": {"2026-12-24", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26"}}      # futures closed or early close
WHY_SKIP = {"am": "no London gold auction that day", "pm": "gold and silver futures are closed or close early that day"}


def windows(day):
    """[(open time, series, side, reason)] of one US weekday"""
    return [(w["opened"], w["series"], w["side"], w["why"]) for w in schedule(day) if not w["skip"]]


def schedule(day):
    """Every window of one US weekday, the skipped ones too: [{opened, series, side, leg, why, skip}]; skip = the plain reason, or None"""
    if day.weekday() > 4:
        return []
    return [{"opened": dt.datetime(day.year, day.month, day.day, *hm, tzinfo=tz), "series": s, "side": side, "leg": name, "why": why,
             "skip": WHY_SKIP[part] if str(day) in SKIP[part] else None} for name, (s, tz, hm, side, part, why) in zip(NAMES, LEGS)]


def ticker(series, opened):
    c = (opened + dt.timedelta(minutes=15)).astimezone(ET)
    return f"{series}-{c.strftime('%y%b%d%H%M').upper()}-{c.strftime('%M')}"


class MetalsClock(Strategy):
    id = "metals_clock"
    name = "Gold and silver clock"
    level = 3
    info = {"rank": 1, "version": clock.VERSION}

    def scan(self, ctx):
        t = ctx.now
        near = [w for w in windows(t.astimezone(ET).date()) if -WAIT <= (t - w[0]).total_seconds() <= LAST]
        if not near:
            return []
        early = FIRST + 5 - (t - near[0][0]).total_seconds()
        if early > 0 and near[0][0] > t - dt.timedelta(seconds=FIRST):
            end = getattr(ctx.api, "deadline", None)
            if end is not None and ctx.api.clock() + early > end - 10:
                return []                                       # this run stops before the bet exists
            ctx.api.sleep(early)
        fair, lo, hi = clock.prob()
        out = []
        for opened, series, side, why in near:
            tk = ticker(series, opened)
            try:
                m = ctx.api.market(tk)                          # the market opened a moment ago: the event list cannot know it yet
                if tk not in ctx.by_market:
                    e = {"event_ticker": m["event_ticker"], "series_ticker": series, "category": "Commodities", "title": m.get("title"),
                         "settlement_sources": [{"name": "Pyth"}], "markets": [m]}
                    ctx.by_event[e["event_ticker"]] = e
                    ctx.by_market[tk] = (m, e)
                else:
                    ctx.by_market[tk] = (m, ctx.by_market[tk][1])
            except ApiError:
                ctx.reject("clock market not found")
                continue
            out.append(dict(ticker=tk, side=side, fair=fair, lo=lo, hi=hi, group=f"metals-clock:{opened.isoformat()}",
                            why=f"Fixed clock bet: {why}. Hold to the result, 15 minutes.",
                            evidence="After discovery (Nov 19 - Dec 24): 69 bets, 65% won at 53c, +24% per $1 (range +4% to +44%). Newest 14 trading days alone: +21% (range -7% to +52%).",
                            fails="Others copy the clock and the price rises, or it was luck: the same clock does nothing on platinum, palladium or copper.",
                            cancel="more than 60 seconds after the open, or the ask is over the highest price"))
        return out
