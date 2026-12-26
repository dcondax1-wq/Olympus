"""US releases against the public nowcast (Cleveland Fed prices, Atlanta Fed growth). A measuring stick, never a bet: on past releases the price was closer than the nowcast
(research/kalshi26/k-econ), so the fair chance stays the market's own middle and the engine can only answer PASS."""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import urllib.request

from ..base import Strategy

CLE = "https://www.clevelandfed.org/-/media/files/webcharts/inflationnowcasting/nowcast_%s.json"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDPNOW"
MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
# series: (chart, line, average miss, spread of the miss), measured on releases before Kalshi listed them (prices 2013-2020, growth 2011-2019)
SERIES = {"KXCPI": ("month", "CPI Inflation", .003, .094), "KXCPICORE": ("month", "Core CPI Inflation", 0.0, .125), "KXPCECORE": ("month", "Core PCE Inflation", -.006, .064),
          "KXCPIYOY": ("year", "CPI Inflation", .004, .105), "KXCPICOREYOY": ("year", "Core CPI Inflation", 0.0, .131), "KXGDP": ("gdp", "", .02, .741)}


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0"}), timeout=20) as r:
        return r.read().decode()


def lines(chart):
    """{"2026-12": {"CPI Inflation": 0.02, ...}}: the newest value of each line, the last 4 months only"""
    out = {}
    for x in chart[-4:]:
        y, m = x["chart"]["subcaption"].split("-")
        out[f"{y}-{int(m):02d}"] = {s["seriesname"]: float(v[-1]) for s in x["dataset"] if not s["seriesname"].startswith("Actual") for v in [[p["value"] for p in s["data"] if p.get("value") not in (None, "")]] if v}
    return out


def fetch(kind):
    """{} when the source does not answer: then there are no rows, never a guess"""
    try:
        if kind == "gdp":
            d, v = _get(FRED).strip().splitlines()[-1].split(",")
            return {f"{d[:4]}-Q{(int(d[5:7]) + 2) // 3}": {"": float(v)}}
        return lines(json.loads(_get(CLE % kind)))
    except (OSError, KeyError, TypeError, ValueError, IndexError):
        return {}


def period(series, event, close):
    if series == "KXGDP":
        q = (close.month - 1) // 3
        return f"{close.year - (q == 0)}-Q{q or 4}"
    t = re.search(r"-(\d\d)([A-Z]{3})$", event)
    return f"20{t.group(1)}-{MON.index(t.group(2)) + 1:02d}" if t and t.group(2) in MON else None


def above(strike, now, miss, spread):
    """chance that the published number, one decimal, is above the strike"""
    return 1 - .5 * (1 + math.erf((strike + .05 - now - miss) / spread / math.sqrt(2)))


class EconNowcast(Strategy):
    id = "econ_nowcast"
    name = "Inflation and growth releases against the nowcast"
    level = 0
    info = {"rank": 9}
    source = staticmethod(fetch)
    days = 5

    def scan(self, ctx):
        out, got = [], {}
        for e in ctx.events:
            c = SERIES.get(e.get("series_ticker"))
            ms = [m for m in e.get("markets") or [] if ctx.tradable(m) and m.get("strike_type") == "greater" and m.get("floor_strike") is not None]
            if not c or not ms:
                continue
            close = dt.datetime.fromisoformat(ms[0]["close_time"].replace("Z", "+00:00"))
            if close > ctx.now + dt.timedelta(days=self.days):
                continue
            kind, line, miss, spread = c
            if kind not in got:
                key = "econ_nowcast:" + kind
                got[kind] = (ctx.store.get(key, 43200) if ctx.store else None) or self.source(kind)
                if ctx.store and got[kind]:
                    ctx.store.put(key, got[kind])
            now = got[kind].get(period(e["series_ticker"], e["event_ticker"], close) or "", {}).get(line)
            if now is None:
                ctx.reject("no public nowcast")
                continue
            for m in ms:
                bid, _, ask, _ = ctx.quote(m)
                if bid is None or ask is None or ask - bid > 0.06:
                    continue
                mid, pm = (bid + ask) / 2, above(float(m["floor_strike"]), now, miss, spread)
                for side, p, mine, mkt in (("YES", ask, pm, mid), ("NO", 1 - bid, 1 - pm, 1 - mid)):
                    gap = mine - p - 0.07 * p * (1 - p)
                    if gap >= 0.05:
                        out.append((gap, dict(ticker=m["ticker"], side=side, fair=mkt, lo=min(mine, mkt), hi=max(mine, mkt), group=e["event_ticker"],
                                              why=f"The public nowcast says {now:.2f}%, which makes this look {gap * 100:.0f}c too cheap. We do not act on it.",
                                              evidence=EVIDENCE, fails="The price is a better forecaster than the public nowcast.", cancel="watch only")))
        return [r for _, r in sorted(out, key=lambda x: -x[0])[:12]]


EVIDENCE = "The same rule made -1.7% per $1 (range -15.2% to +12.2%), 379 bets on 79 release days: the price already knows the nowcast."
