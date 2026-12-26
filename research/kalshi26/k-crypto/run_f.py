#!/usr/bin/env python3
"""F (added after C, D, E): the 15-minute market and the hourly ladder settle on the SAME 60-second average at every full hour.
If ladder strike L <= 15-minute strike K: YES on L + NO on K always pays $1 or more (the other way round for L >= K). Is the pair ever sold under $1 after both fees?
Same-minute quotes, and both legs one minute later. Data in the repo, BTC Oct 27 - Nov 10, ETH Oct 20 - Nov 10. -> results_f.json"""
import json, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
def quotes(r): return {int(round((r["close"] - c[0]) / 60)): (c[1], c[2]) for c in r["c"] or [] if c[1] is not None and c[2] is not None and 0 < c[2] < 1 and 0 < c[1] < c[2]}
out = {}
for sym in ("BTC", "ETH"):
    q15 = {int(r["close"]): (r, quotes(r)) for r in gz(REPO + "/research/kalshi_edge_K4/data/crypto_%s.json.gz" % sym)}
    seen, hit, nearest = 0, [], []
    for r in gz(REPO + "/research/kalshi_edge_B/data/KX%sD.json.gz" % sym):
        c = int(r["close"])
        if c not in q15: continue
        a, qa = q15[c]; qd = quotes(r)
        for m in range(1, 14):
            if m not in qa or m not in qd: continue
            seen += 1
            def cost(m):
                b1, a1 = qd[m]; b2, a2 = qa[m]
                p, q = (a1, 1 - b2) if r["k"] <= a["k"] else (1 - b1, a2)          # ladder leg, 15-minute leg
                return p + q + fee(p) + fee(q)
            x = cost(m); nearest.append(x)
            if x < .995:
                yes_d, yes_a = r["res"] == "yes", a["res"] == "yes"; pay = (yes_d + (not yes_a)) if r["k"] <= a["k"] else ((not yes_d) + yes_a)
                hit.append(dict(t=r["t"], k=a["k"], m=m, cost=round(x, 4), pay=int(pay), late=round(cost(m - 1), 4) if m - 1 in qa and m - 1 in qd else None, day=dt.datetime.fromtimestamp(c, dt.timezone.utc).strftime("%m-%d")))
    late = [h for h in hit if h["late"] is not None]
    o = dict(pairs=seen, hits=len(hit), markets=len({h["t"] for h in hit}), days=len({h["day"] for h in hit}), profit_c=round(100 * float(np.mean([h["pay"] - h["cost"] for h in hit])), 2) if hit else 0,
             locked_c=round(100 * float(np.mean([1 - h["cost"] for h in hit])), 2) if hit else 0, late_n=len(late), late_locked_c=round(100 * float(np.mean([1 - h["late"] for h in late])), 2) if late else 0,
             late_still=sum(h["late"] < .995 for h in late), pay_under_1=sum(h["pay"] < 1 for h in hit), best=sorted(hit, key=lambda h: h["cost"])[:8])
    out[sym] = o; print(sym, {k: v for k, v in o.items() if k != "best"}); [print("  ", h) for h in o["best"]]
json.dump(out, open(os.path.join(HERE, "results_f.json"), "w"), indent=1)
