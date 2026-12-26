"""The only rule that looked better than luck: Nasdaq daily range, 14:00 ET, buy NO where YES bid is 3 to 10c. Is it real? Neighbour hours, neighbour prices, the sister index,
two later-paid tests, and the chance of so few losses when Kalshi's own price is right. Every line is a look, not a new claim.   python research/kalshi26/k-index/tail2h.py"""
import json, math, os, sys
import numpy as np
sys.argv.append("--fresh")
import model as M, study as S
H, Dy = S.load(); B = S.rowset(Dy, (1, 2, 3, 4, 5, 6), True); out = {}
for s in ("KXNASDAQ100", "KXINX"):
    for k in (1, 2, 3, 4, 5, 6):
        for lo, hi in ((.02, .03), (.03, .101), (.11, .16)):
            q = [x for x in B if x["s"] == s and x["k"] == k and x["ask"] - x["bid"] <= .1 + 1e-9 and lo <= x["bid"] <= hi]
            if len(q) < 20: continue
            z = S.stat([S.mk(x, ("NO", round(1 - x["bid"], 4), S.fee(1 - x["bid"]), 1 - x["y"])) for x in q]); lose = sum(x["y"] for x in q); g = np.random.default_rng(1); ev = {}
            for x in q: ev.setdefault(x["ct"], []).append((x["bid"] + x["ask"]) / 2)
            sim = np.zeros(4000)
            for m in ev.values(): u = g.random(4000); sim += u < min(1, sum(m))            # one settle can only sit in one bucket: at most one loss a day
            out[f"{s} {k}h NO at bid {lo}-{hi}"] = dict(n=len(q), days=len(ev), lost=lose, expected_lost=round(sum(sum(m) for m in ev.values()), 1), cents=z["cents"], chance_of_so_few=round(float((sim <= lose).mean()), 4))
for k, v in out.items(): print(k, v)
r = sorted(v["chance_of_so_few"] for v in out.values()); print("lines", len(r), "smallest", r[:3]); json.dump(out, open(os.path.join(M.HERE, "tail2h.json"), "w"), indent=0)
