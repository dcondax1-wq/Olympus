"""Daily high temperature against the National Weather Service forecast. TESTED AND LOSING: buying what the forecast calls 5c too cheap lost 15% per $1 on six
new weeks (and 12% in the study before). It stays as a measuring stick: the fair price is the market's own, so the engine can only answer PASS."""
from __future__ import annotations

import datetime as dt
import json
import urllib.request
from zoneinfo import ZoneInfo

from ..base import Strategy
from ..models import weather

CITIES = {"KXHIGHNY": ("New York", 40.7789, -73.9692, "America/New_York"), "KXHIGHCHI": ("Chicago", 41.7842, -87.7553, "America/Chicago"),
          "KXHIGHMIA": ("Miami", 25.7880, -80.3169, "America/New_York"), "KXHIGHAUS": ("Austin", 30.1831, -97.6799, "America/Chicago"),
          "KXHIGHLAX": ("Los Angeles", 33.9382, -118.3866, "America/Los_Angeles"), "KXHIGHDEN": ("Denver", 39.8466, -104.6562, "America/Denver"),
          "KXHIGHPHIL": ("Philadelphia", 39.8733, -75.2268, "America/New_York")}


def nws_highs(lat, lon):
    """{'2026-12-26': 41.0} from the free public forecast; {} when it does not answer (then there are no rows, never a guess)"""
    def g(u):
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client", "Accept": "application/geo+json"}), timeout=8) as r:
            return json.load(r)
    try:
        p = g(g(f"https://api.weather.gov/points/{lat:.4f},{lon:.4f}")["properties"]["forecast"])["properties"]["periods"]
        return {x["startTime"][:10]: float(x["temperature"]) for x in p if x.get("isDaytime") and x.get("temperatureUnit") == "F"}
    except (OSError, KeyError, TypeError, ValueError):
        return {}


class WeatherForecast(Strategy):
    id = "weather_forecast"
    name = "Weather forecast against the price"
    level = 0
    info = {"rank": 5, "version": weather.VERSION}
    highs = staticmethod(nws_highs)

    def scan(self, ctx):
        out = []
        for e in ctx.events:
            c = CITIES.get(e.get("series_ticker"))
            if not c:
                continue
            city, lat, lon, tz = c
            day = ctx.now.astimezone(ZoneInfo(tz)).date() + dt.timedelta(days=1)
            if not e["event_ticker"].endswith("-" + day.strftime("%y%b%d").upper()):
                continue
            fc = self.highs(lat, lon).get(str(day))
            if fc is None:
                ctx.reject("no public forecast")
                continue
            for m in e.get("markets") or []:
                bid, _, ask, _ = ctx.quote(m)
                if not ctx.tradable(m) or bid is None or ask is None or ask - bid > 0.06:
                    continue
                mid, pm = (bid + ask) / 2, weather.prob(fc, weather.SD["evening"], *weather.bounds(m))
                for side, p, mine, mkt in (("YES", ask, pm, mid), ("NO", 1 - bid, 1 - pm, 1 - mid)):
                    gap = mine - p - 0.07 * p * (1 - p)
                    if gap >= 0.05:
                        fair = weather.fair(mkt, mine)
                        out.append((gap, dict(ticker=m["ticker"], side=side, fair=fair, lo=min(mine, mkt), hi=max(mine, mkt),
                                              why=f"{city}: the forecast says {fc:.0f} degrees, which makes this look {gap * 100:.0f}c too cheap. We do not act on it.",
                                              evidence="The same rule lost 15% per $1 on about 4,500 past bets (range -19% to -11%): the price already knows the forecast.",
                                              fails="The price is a better forecaster than the public forecast.", cancel="watch only")))
        return [r for _, r in sorted(out, key=lambda x: -x[0])[:12]]
