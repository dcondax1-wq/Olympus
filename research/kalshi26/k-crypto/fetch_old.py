#!/usr/bin/env python3
"""B2x: older 5 PM days, $500 grid, five days a request, newest first. -> data/old_<part>.json.gz     python fetch_old.py 2026-11-14 2026-09-10 a"""
import sys, os, json, gzip, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, "/home/user/kshare"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kx, spot
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..")); NY = ZoneInfo("America/New_York")
f = lambda x: float(x) if x not in (None, "") else None
gz = lambda p: json.load(gzip.open(p))


def cbpx(t):
    c = spot.cb(spot.API % "BTC" + "candles?granularity=60&start=%s&end=%s" % (spot.iso(t - 300), spot.iso(t))); c = [x for x in c if x[0] < t]
    return max(c)[4]


def main(a, b, part):
    ev = {}
    for p in ("kalshi_edge_B/data/KXBTC15M_older", "kalshi_edge_B/data/KXBTC15M", "kalshi_edge_K4/data/crypto_BTC"):
        ev.update({int(r["close"]): r["ev"] for r in gz(REPO + "/research/%s.json.gz" % p) if r["ev"]})
    d, end, days, out = dt.date.fromisoformat(a), dt.date.fromisoformat(b), [], []
    while d >= end:
        c = int(dt.datetime(d.year, d.month, d.day, 17, tzinfo=NY).timestamp()); s0 = cbpx(c - 20 * 3600); n = round(s0 / 500)
        days.append((c, "KXBTCD-%s17" % d.strftime("%y%b%d").upper(), ev.get(c), cbpx(c), n)); d -= dt.timedelta(1)
        if len(days) == 5 or d < end:
            J = [("%s-T%.2f" % (e, i * 500 - .01), i * 500 - .01, c, v, s) for c, e, v, s, n in days for i in range(n - 8, n + 8)]
            r = kx.get("markets/candlesticks", market_tickers=",".join(j[0] for j in J), start_ts=days[-1][0] - 21 * 3600, end_ts=days[0][0], period_interval=60) or {}
            q = {m["market_ticker"]: m["candlesticks"] for m in r.get("markets", [])}
            for t, k, c, v, s in J:
                cs = [[(c - x["end_period_ts"]) // 3600, f(x["yes_bid"].get("close_dollars")), f(x["yes_ask"].get("close_dollars")), f(x.get("volume_fp"))] for x in q.get(t, []) if c - 25 * 3600 <= x["end_period_ts"] <= c]
                if cs: out.append(dict(t=t, sym="BTC", k=k, c=c, ev=v or s, sure=bool(v), q=cs))
            json.dump(out, gzip.open(os.path.join(HERE, "data", "old_%s.json.gz" % part), "wt")); print(days[-1][1], len(q), len(out), flush=True); days = []


main(*sys.argv[1:4])
