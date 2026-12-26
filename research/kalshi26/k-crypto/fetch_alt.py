#!/usr/bin/env python3
"""G: SOL, XRP, DOGE 5 PM markets, hourly quotes. -> data/alt_<SYM>.json.gz     python fetch_alt.py SOL"""
import sys, os, json, gzip, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, "/home/user/kshare"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kx, spot
HERE = os.path.dirname(os.path.abspath(__file__)); NY = ZoneInfo("America/New_York"); f = lambda x: float(x) if x not in (None, "") else None; sym = sys.argv[1]


def px(t):
    c = [x for x in spot.cb(spot.API % sym + "candles?granularity=60&start=%s&end=%s" % (spot.iso(t - 1200), spot.iso(t))) if x[0] < t]; return max(c)[4]


m = kx.get("markets", event_ticker="KX%sD-26DEC2217" % sym, limit=1000)["markets"]
ks = sorted((float(x.get("floor_strike") or (x.get("custom_strike") or {}).get("floor_strike") or 0), x["ticker"].split("-T")[1]) for x in m if "-T" in x["ticker"]); step = min(round(b[0] - a[0], 8) for a, b in zip(ks, ks[1:])); off = ks[0][0] - round(ks[0][0] / step) * step; dec = len(ks[0][1].split(".")[1]) if "." in ks[0][1] else 0
print(sym, len(ks), ks[:3], ks[-1], "step", step, "off", off, "decimals", dec, flush=True)
days, out = [], []; d = dt.date(2026, 12, 25)
while d >= dt.date(2026, 11, 15):
    c = int(dt.datetime(d.year, d.month, d.day, 17, tzinfo=NY).timestamp()); s = px(c - 6 * 3600); n = round(s / step); half = min(16, int(.07 * s / step) + 1)
    days.append((c, [("KX%sD-%s17-T%.*f" % (sym, d.strftime("%y%b%d").upper(), dec, i * step + off), i * step + off) for i in range(n - half, n + half + 1)])); d -= dt.timedelta(1)
    if sum(len(x[1]) for x in days) + 2 * half + 1 > 100 or len(days) == 5 or d < dt.date(2026, 11, 15):
        J = [(t, k, c) for c, L in days for t, k in L][:100]
        r = kx.get("markets/candlesticks", market_tickers=",".join(j[0] for j in J), start_ts=days[-1][0] - 21 * 3600, end_ts=days[0][0], period_interval=60) or {}
        q = {m["market_ticker"]: m["candlesticks"] for m in r.get("markets", [])}
        for t, k, c in J:
            cs = [[(c - x["end_period_ts"]) // 3600, f(x["yes_bid"].get("close_dollars")), f(x["yes_ask"].get("close_dollars")), f(x.get("volume_fp"))] for x in q.get(t, []) if c - 25 * 3600 <= x["end_period_ts"] <= c]
            if cs: out.append(dict(t=t, sym=sym, k=k, c=c, q=cs))
        json.dump(out, gzip.open(os.path.join(HERE, "data", "alt_%s.json.gz" % sym), "wt")); print(d, len(J), len(q), len(out), flush=True); days = []
