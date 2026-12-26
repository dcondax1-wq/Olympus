#!/usr/bin/env python3
"""Description, no bet: the movement the 15-minute prices imply (10 minutes left) against what really came, by New York hour. -> results_vol.json"""
import json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
from statistics import NormalDist
inv = NormalDist().inv_cdf; NY = ZoneInfo("America/New_York"); H = {}
for sym in ("BTC", "ETH"):
    s = Spot(sym); L = gz(REPO + "/research/kalshi_edge_K4/data/crypto_%s.json.gz" % sym); g = {int(r["close"]): r["ev"] / s.o4[s.i(r["close"])] - 1 for r in L if r["ev"] and 0 < s.i(r["close"]) < s.n}
    for r in L:
        c = int(r["close"]); t = c - 600; q = [x for x in r["c"] or [] if x[0] == t]
        if not q or None in q[0][1:3] or t - 300 not in g: continue
        S = s.px(t) * (1 + g[t - 300]); m = (q[0][1] + q[0][2]) / 2; d = math.log(S / r["k"])
        if not .08 < m < .92 or .45 < m < .55 or abs(d) < 1e-4: continue
        iv = d / inv(m)                                             # one standard move the price implies
        if iv <= 0 or iv > .02: continue
        h = dt.datetime.fromtimestamp(c - 1, NY).hour // 3 * 3; H.setdefault(h, []).append((iv, math.log(r["ev"] / S), t))
T = []; mid = np.median([x[2] for v in H.values() for x in v])
for h, v in sorted(H.items()):
    a = np.array(v); f = lambda z: float(np.median(z[:, 0]) / np.sqrt(np.mean(np.minimum(np.abs(z[:, 1]), .02) ** 2)))
    fa = lambda z: float(np.mean(z[:, 0]) * math.sqrt(2 / math.pi) / np.mean(np.abs(z[:, 1])))
    T.append(dict(hours="%d-%d" % (h, h + 3), n=len(v), implied_pct=round(100 * float(np.mean(a[:, 0])), 3), avg_move_pct=round(100 * float(np.mean(np.abs(a[:, 1]))), 3), implied_over_real=round(fa(a), 3), first_half=round(fa(a[a[:, 2] < mid]), 3), second_half=round(fa(a[a[:, 2] >= mid]), 3))); print(T[-1])
json.dump(T, open(os.path.join(HERE, "results_vol.json"), "w"), indent=1)
