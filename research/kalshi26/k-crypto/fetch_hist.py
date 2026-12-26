#!/usr/bin/env python3
"""B2x, days before Oct 27: two strikes a day through historical/. -> data/old_h<part>.json.gz     python fetch_hist.py 0|1|2 (every third day)"""
import sys, os, json, gzip, math, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
import kx, spot
NY = ZoneInfo("America/New_York"); f = lambda x: float(x) if x not in (None, "") else None; part = int(sys.argv[1]); S = Spot("BTC"); ev, out = {}, []
for p in ("kalshi_edge_B/data/KXBTC15M_older", "kalshi_edge_B/data/KXBTC15M", "kalshi_edge_K4/data/crypto_BTC"): ev.update({int(r["close"]): r["ev"] for r in gz(REPO + "/research/%s.json.gz" % p) if r["ev"]})
for n in range(part, 48, 3):
    d = dt.date(2026, 10, 26) - dt.timedelta(n); c = int(dt.datetime(d.year, d.month, d.day, 17, tzinfo=NY).timestamp()); t = c - 20 * 3600
    if S.i(t - 7 * 86400) < 1: break
    s0 = S.px(t); sd = math.sqrt((.5 * S.rv(t - 86400, t) / 24 + .5 * S.rv(t - 7 * 86400, t) / 168) * 20)
    for w in (1, -1):
        k = round(s0 * math.exp(1.5 * w * sd) / 250) * 250 - .01; tk = "KXBTCD-%s17-T%.2f" % (d.strftime("%y%b%d").upper(), k)
        r = kx.get("historical/markets/%s/candlesticks" % tk, start_ts=c - 21 * 3600, end_ts=c, period_interval=60) or {}
        cs = [[(c - x["end_period_ts"]) // 3600, f(x["yes_bid"]["close"]), f(x["yes_ask"]["close"]), f(x["volume"])] for x in r.get("candlesticks", [])]
        if cs: out.append(dict(t=tk, sym="BTC", k=k, c=c, ev=ev.get(c) or S.px(c), sure=c in ev, q=cs))
        q = [x for x in cs if x[0] == 20]; print(tk, len(cs), round(s0), q, flush=True)
    json.dump(out, gzip.open(os.path.join(DAT, "old_h%d.json.gz" % part), "wt"))
