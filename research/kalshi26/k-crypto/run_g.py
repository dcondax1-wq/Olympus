#!/usr/bin/env python3
"""G: both tails, 6 hours left, on SOL / XRP / DOGE. -> results_g.json"""
import glob, json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
NY = ZoneInfo("America/New_York"); day = lambda t: dt.datetime.fromtimestamp(t, NY).strftime("%m-%d"); MID = dt.datetime(2026, 12, 6, tzinfo=NY).timestamp()
def end(r):
    x = next((x for x in r["q"] if x[0] == 0), None)
    if not x: return None
    b, a = x[1] or 0, 1 if x[2] is None else x[2]
    return 1 if b >= .9 else 0 if a <= .1 else None
ok = n = 0
for p in glob.glob(os.path.join(DAT, "daily_*.json.gz")):
    for r in gz(p):
        e = end(r)
        if e is not None: n += 1; ok += e == (r["ev"] > r["k"])
print("outcome read from the last quote is right on", ok, "of", n, "BTC / ETH strikes")
B = {}; drop = tot = 0
for p in sorted(glob.glob(os.path.join(DAT, "alt_*.json.gz"))):
    for r in gz(p):
        x = next((x for x in r["q"] if x[0] == 6), None); e = end(r)
        if not x or x[1] is None or x[2] is None or not 0 < x[1] < x[2] < 1 or x[2] - x[1] > .051: continue
        b, a = x[1], x[2]
        for side, p_, z in (("no", 1 - b, a), ("yes", a, 1 - b)):
            if .03 <= z <= .12:
                tot += 1
                if e is None: drop += 1; continue
                y = dict(t=r["t"], side=side, p=round(p_, 4), fee=fee(p_), win=int(e == (side == "yes")), ct=r["c"], day=day(r["c"]), dec=r["c"] - 21600)
                for k in ("G both tails 6 h", "  only " + r["sym"], "  up side (NO)" if side == "no" else "  down side (YES)"): B.setdefault(k, []).append(y)
print("bets", tot, "dropped for an unclear end", drop); R = [row(v, MID, k) for k, v in B.items()]; [print(r["name"], r["all"]) for r in R]
json.dump(dict(check=[ok, n], dropped=drop, rows=R), open(os.path.join(HERE, "results_g.json"), "w"), indent=1); json.dump(B, gzip.open(os.path.join(DAT, "bets_g_raw.json.gz"), "wt"))
