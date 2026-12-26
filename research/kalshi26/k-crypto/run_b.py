#!/usr/bin/env python3
"""B: 5 PM New York above/below markets. Rules as in PREREG.md. -> results_b.json"""
import json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
NY = ZoneInfo("America/New_York"); day = lambda t: dt.datetime.fromtimestamp(t, NY).strftime("%m-%d")
SP = {s: Spot(s) for s in ("BTC", "ETH")}; D = [r for s in SP if os.path.exists(os.path.join(DAT, "daily_%s.json.gz" % s)) for r in gz(os.path.join(DAT, "daily_%s.json.gz" % s))]
D = [r for r in D if r["c"] <= max(x["c"] for x in D)]; ds = sorted({r["c"] for r in D}); SPL = ds[int(len(ds) * .6)]; print("days", len(ds), "check from", day(SPL))
_v = {}
def var(sym, t, left):
    """expected variance over the coming `left` seconds: half last 24 h, half last 7 d, times the usual hour-of-week shape"""
    if (sym, t, left) not in _v:
        s = SP[sym]; lvl = .5 * s.rv(t - 86400, t) / 24 + .5 * s.rv(t - 7 * 86400, t) / 168
        sh = np.mean([s.rv(t - 604800 * k, t - 604800 * k + left) for k in range(1, 5)]) / (s.rv(t - 28 * 86400, t) / 672)   # hours of usual variance
        _v[(sym, t, left)] = lvl * sh
    return _v[(sym, t, left)]
B = {}; br = {}
def add(k, r, side, p, h): B.setdefault(k, []).append(dict(t=r["t"], side=side, p=round(p, 4), fee=fee(p), win=int((r["ev"] > r["k"]) == (side == "yes")), ct=r["c"], day=day(r["c"]), dec=r["c"] - h * 3600))
for r in D:
    q = {x[0]: x for x in r["q"]}
    for h in (20, 12, 6, 3, 1):
        x = q.get(h)
        if not x or x[1] is None or x[2] is None: continue
        b, a = x[1], x[2]
        if not (0 < b < a < 1) or a - b > .051: continue
        t = r["c"] - h * 3600; f = Phi(math.log(SP[r["sym"]].px(t) / r["k"]) / math.sqrt(var(r["sym"], t, h * 3600))); y = r["ev"] > r["k"]
        if .02 < (a + b) / 2 < .98: br.setdefault(h, []).append(((f - y) ** 2, ((a + b) / 2 - y) ** 2, r["c"], f, (a + b) / 2, y))
        for side, p, fs in (("yes", a, f), ("no", 1 - b, 1 - f)):
            if .05 <= p <= .95:
                for mg in (.03, .06):
                    if fs - p - fee(p) > mg: add(("B1", h, mg), r, side, p, h)
            if .85 <= p <= .95: add(("B2 favourite", h), r, side, p, h)
        if .03 <= a <= .12: add(("B2 no on long shot", h), r, "no", 1 - b, h)
R = [row(B[k], SPL, " ".join(map(str, k))) for k in sorted(B, key=str)]; cal = []
for h, z in sorted(br.items()):
    a = np.array([w[:2] for w in z]).mean(0); cal.append([h, len(z), round(float(a[0]), 4), round(float(a[1]), 4)]); print("squared error, %d h left: model %.4f price %.4f n %d" % (h, a[0], a[1], len(z)))
json.dump(dict(days=len(ds), check_from=day(SPL), rows=R, sq_err=cal), open(os.path.join(HERE, "results_b.json"), "w"), indent=1); json.dump({" ".join(map(str, k)): v for k, v in B.items()}, gzip.open(os.path.join(DAT, "bets_b_raw.json.gz"), "wt"))
