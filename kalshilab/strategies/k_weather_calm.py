"""Calm-day favourite: the evening before, buy the most likely high-temperature bucket only in cities where the National Blend's own ensemble spread is 1F or less.
Research, every variant counted: research/kalshi26/k-weather/ (PREREG.md, REPORT.md). It failed its own check on Nov 11 - Dec 25, so it only watches."""
from __future__ import annotations

import csv
import datetime as dt
import io
import time
import urllib.request

from ..base import Strategy

IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py"
# series: (city, station, hours from UTC in standard time)
CITIES = {"KXHIGHNY": ("New York", "KNYC", -5), "KXHIGHCHI": ("Chicago", "KMDW", -6), "KXHIGHMIA": ("Miami", "KMIA", -5), "KXHIGHAUS": ("Austin", "KAUS", -6), "KXHIGHLAX": ("Los Angeles", "KLAX", -8),
          "KXHIGHDEN": ("Denver", "KDEN", -7), "KXHIGHPHIL": ("Philadelphia", "KPHL", -5), "KXHIGHTSFO": ("San Francisco", "KSFO", -8), "KXHIGHTPHX": ("Phoenix", "KPHX", -7), "KXHIGHTATL": ("Atlanta", "KATL", -5),
          "KXHIGHTSEA": ("Seattle", "KSEA", -8), "KXHIGHTBOS": ("Boston", "KBOS", -5), "KXHIGHTDAL": ("Dallas", "KDFW", -6), "KXHIGHTDC": ("Washington", "KDCA", -5), "KXHIGHTLV": ("Las Vegas", "KLAS", -8),
          "KXHIGHTHOU": ("Houston", "KHOU", -6), "KXHIGHTMIN": ("Minneapolis", "KMSP", -6), "KXHIGHTOKC": ("Oklahoma City", "KOKC", -6), "KXHIGHTNOLA": ("New Orleans", "KMSY", -6), "KXHIGHTSATX": ("San Antonio", "KSAT", -6)}
CALM, FROM, SHRINK = 1.0, 15, .5         # spread in F; not before 15:00 local; half of the measured edge is believed
EDGE, HALF = .0645, .055                 # favourite at 19:00 on calm days: +6.45c after costs (May 26 - Nov 9), 95% range about +-5.5c


def blend(station, day, now):
    """(forecast max, its ensemble spread) for that local day from the newest run; None when the archive does not answer (then no row, never a guess)"""
    a, b = (now - dt.timedelta(hours=14)).strftime("%Y-%m-%dT%H:00Z"), now.strftime("%Y-%m-%dT%H:59Z")
    u = f"{IEM}?station={station}&model=NBS&sts={a}&ets={b}&format=csv"
    for wait in (1.0, 4.0):                 # the archive is free and asks for one slow reader
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=8) as r:
                rows = [x for x in csv.DictReader(io.StringIO(r.read().decode())) if x["ftime"][:13] == f"{day + dt.timedelta(1)} 00" and x.get("txn") and x.get("xnd")]
            x = max(rows, key=lambda x: x["runtime"])
            return float(x["txn"]), float(x["xnd"])
        except (OSError, KeyError, ValueError):
            continue
    return None


class CalmFavourite(Strategy):
    id = "k_weather_calm"
    name = "Calm-day favourite (temperature)"
    level = 0          # failed its own check on Nov 11 - Dec 25: watched, never sized
    info = {"version": "calm-1", "hypothesis": "When all forecast runs agree, the most likely bucket wins more often than its price says.",
            "fails": "One season of data; the edge is a few cents and shrinks if the big quoters start reading the same spread."}
    blend = staticmethod(blend)
    MISSES = 2          # the forecast archive is down: stop asking after this many cities, a scan must not wait for it

    def scan(self, ctx):
        out, missed = [], 0
        for e in ctx.events:
            c = CITIES.get(e.get("series_ticker"))
            if not c:
                continue
            city, st, off = c
            local = ctx.now + dt.timedelta(hours=off)
            day = local.date() + dt.timedelta(days=1)
            if local.hour < FROM or not e["event_ticker"].endswith("-" + day.strftime("%y%b%d").upper()):
                continue
            q = [(m, *ctx.quote(m)[::2]) for m in e.get("markets") or [] if ctx.tradable(m)]
            q = [(m, b or 0.0, a) for m, b, a in q if a is not None]
            if len(q) < 4:
                continue
            m, bid, ask = max(q, key=lambda x: x[1] + x[2])
            if ask - bid > .06 or not .02 <= ask <= .98:
                ctx.reject("favourite too wide")
                continue
            if missed >= self.MISSES:
                ctx.reject("forecast archive not answering")
                continue
            f = self.blend(st, day, ctx.now)
            if f is None:
                missed += 1
                ctx.reject("no ensemble spread")
                continue
            if f[1] > CALM:
                ctx.reject("not a calm day")
                continue
            fair = min(.99, ask + SHRINK * EDGE)
            out.append({"ticker": m["ticker"], "side": "YES", "fair": round(fair, 4), "lo": round(max(0.0, fair - HALF), 4), "hi": round(min(1.0, fair + HALF), 4), "group": f"calm-{day}",
                        "why": f"{city}: the forecast runs agree within {f[1]:.0f} degree on {f[0]:.0f}. Recorded only: this rule failed its check on new days.",
                        "evidence": "Looked good May 26 - Nov 9 2026 (+6.5c on 305 bets), then nothing on the 45 days nobody had read: -0.8c and -0.2c a contract in two counts of 175 bets. Not a bet.", "fails": "All cities share one weather system; half a year of data."})
        return out
