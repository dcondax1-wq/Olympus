"""Does the frozen gold / silver clock rule also hold on metals nobody here has tested? Platinum, palladium, copper 15-minute markets, the SAME two windows and
sides (London 10:15 DOWN, 16:45 ET UP), Nov 11 - Dec 24 2026. Written before any result was read; 6 cells + 1 pool, all reported.
Entry = the YES ask / NO ask (1 - YES bid) at the end of the first minute (public 1-minute candle), 70c cap, spread over 10c skipped, fee 0.07 p (1-p), hold to settle."""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import numpy as np
from kget import get
from study import stat
HERE = os.path.dirname(os.path.abspath(__file__)); ET = ZoneInfo("America/New_York"); LD = ZoneInfo("Europe/London")
SER = ["KXPLATINUM15M", "KXPALLADIUM15M", "KXCOPPER15M"]; SKIP = {"2026-11-26", "2026-11-27", "2026-12-24", "2026-12-25"}
W = []
d = dt.date(2026, 11, 11)
while d <= dt.date(2026, 12, 24):
    if d.weekday() < 5:
        W.append((d, "05:15 DOWN", dt.datetime(d.year, d.month, d.day, 10, 15, tzinfo=LD), "no"))
        if str(d) not in SKIP: W.append((d, "16:45 UP", dt.datetime(d.year, d.month, d.day, 16, 45, tzinfo=ET), "yes"))
    d += dt.timedelta(days=1)
tk = lambda s, o: (lambda c: f"{s}-{c.strftime('%y%b%d%H%M').upper()}-{c.strftime('%M')}")((o + dt.timedelta(minutes=15)).astimezone(ET))
allt = [tk(s, o) for _, _, o, _ in W for s in SER]; res = {}
for i in range(0, len(allt), 100):
    for m in (get("/markets", tickers=",".join(allt[i:i + 100]), limit=1000) or {}).get("markets", []): res[m["ticker"]] = m["result"]
rows, skips = [], {"no market": 0, "no quote": 0, "wide or over 70c": 0}
for d, nm, o, side in W:
    T = [t for t in (tk(s, o) for s in SER) if res.get(t) in ("yes", "no")]; skips["no market"] += 3 - len(T)
    if not T: continue
    a = int(o.timestamp()); j = get("/markets/candlesticks", market_tickers=",".join(T), start_ts=a, end_ts=a + 120, period_interval=1)
    for x in (j or {}).get("markets", []):
        c = [k for k in x["candlesticks"] if k["end_period_ts"] == a + 60]
        if not c or c[0]["yes_ask"]["close_dollars"] is None: skips["no quote"] += 1; continue
        A, B = float(c[0]["yes_ask"]["close_dollars"]), float(c[0]["yes_bid"]["close_dollars"]); p = A if side == "yes" else 1 - B
        if A - B > .1001 or not .01 <= p <= .7: skips["wide or over 70c"] += 1; continue
        w = res[x["market_ticker"]] == side
        rows.append((x["market_ticker"].split("-")[0], nm, (str(d), p, w - p - .07 * p * (1 - p), float(w))))
out = {"about": __doc__, "skips": skips, "pool": stat([r[2] for r in rows]), "windows": {n: stat([r[2] for r in rows if r[1] == n]) for n in ("05:15 DOWN", "16:45 UP")},
       "cells": {f"{s} {n}": stat([r[2] for r in rows if r[0] == s and r[1] == n]) for s in SER for n in ("05:15 DOWN", "16:45 UP")}}
json.dump(out, open(os.path.join(HERE, "clock_replication.json"), "w"), indent=1); print(json.dumps(out, indent=0)[600:])
