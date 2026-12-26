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
SKIP = {"am": {"2026-12-25", "2026-12-28", "2027-01-01", "2027-03-26", "2027-03-29"},       # no London auction
        "pm": {"2026-12-24", "2026-12-25", "2027-01-01", "2027-03-26"}}                     # futures closed or early close


def windows(day):
    """[(open time, series, side, reason)] of one US weekday"""
    if day.weekday() > 4:
        return []
    return [(dt.datetime(day.year, day.month, day.day, *hm, tzinfo=tz), s, side, why) for s, tz, hm, side, part, why in LEGS if str(day) not in SKIP[part]]


def ticker(series, opened):
    c = (opened + dt.timedelta(minutes=15)).astimezone(ET)
    return f"{series}-{c.strftime('%y%b%d%H%M').upper()}-{c.strftime('%M')}"


class MetalsClock(Strategy):
    id = "metals_clock"
    name = "Gold and silver clock"
    level = 2                                                   # 12-26: the rebuilt range includes zero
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
                out.append(dict(ticker=tk, side=side, fair=fair, lo=lo, hi=hi, event=tk.rsplit("-", 1)[0], category="Commodities", group=f"metals-clock:{opened.isoformat()}", version=clock.VERSION,
                                test={"cap": clock.CAP}, closes=(opened + dt.timedelta(minutes=15)).isoformat(), title="Gold or silver, 15 minutes", skip="the market did not answer", why=f"Fixed clock bet: {why}."))
                continue
            out.append(dict(ticker=tk, side=side, fair=fair, lo=lo, hi=hi, group=f"metals-clock:{opened.isoformat()}", until=(opened + dt.timedelta(seconds=LAST)).isoformat(),
                            why=f"Fixed clock bet: {why}. Hold to the result, 15 minutes.",
                            test={"cap": clock.CAP, "rule": "one contract for every $100, up to 70c, at every window"}, version=clock.VERSION,
                            evidence="71 tested windows since we found it (Nov 19 - Dec 24): 65% won at 53.6c, +21% per $1, range +1% to +41%; at equal contracts the range includes zero: not proven. "
                                     "This desk is the test: every window up to 70c, also where our own careful estimate says the price is too high.",
                            fails="Others copy the clock and the price rises, or it was luck: the same clock does nothing on platinum, palladium or copper.",
                            cancel="more than 60 seconds after the open, or the ask is over the highest price"))
        return out
