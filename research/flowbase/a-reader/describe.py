"""Where Claude leans and where it is wrong. Looked at AFTER the verdict: description only, no test. python describe.py <secret_dir>"""
import json, os, re, sys
import numpy as np
from grade import cl, formula
from common import FEATS, HERE
K = json.load(open(os.path.join(sys.argv[1], "key.json"))); A = json.load(open(os.path.join(HERE, "answers.json"))); ids = sorted(K)
y = np.array([K[i]["y"] for i in ids]); d = np.array([K[i]["day"] for i in ids]); nq = np.array([K[i]["mkt"] == "NQ" for i in ids]); F = np.array([[K[i]["feats"][f] for f in FEATS] for i in ids])
P = {a: np.array([A[a][i]["p"] for i in ids], float) for a in A}; out = {}
print("agreement of the arms (correlation of odds)"); print(np.corrcoef([P[a] for a in P]).round(2), list(P))
print("\nwhat the odds follow (correlation of the odds with ...), last row = with the truth")
for a in P: print(f"{a:6s}", {f: round(float(np.corrcoef(P[a], F[:, j])[0, 1]), 2) for j, f in enumerate(FEATS)})
print("truth ", {f: round(float(np.corrcoef(y, F[:, j])[0, 1]), 2) for j, f in enumerate(FEATS)})
hit = lambda s, m: (lambda r: f"n {int(r['n'])} right {50 + 100 * r['mean']:.0f}% [{50 + 100 * r['lo']:.0f}, {50 + 100 * r['hi']:.0f}]" if r["mean"] is not None else "n<3")(cl((s[m] == np.where(y[m] == 1, 1, -1)) - .5, d[m]))
print("\nside by market, and leaning with / against the last 6 bars' move and delta")
for a in P:
    s = np.sign(P[a] - 50); tr = np.sign(F[:, FEATS.index("r6")]); de = np.sign(F[:, FEATS.index("d6")]); w = np.where(P[a] > 50, "up", "dn")
    print(f"{a}: up {int((s > 0).sum())} down {int((s < 0).sum())} fifty {int((s == 0).sum())}; mean {P[a].mean():.1f}, range {P[a].min():.0f}-{P[a].max():.0f}")
    for n, m in (("NQ", nq), ("crypto", ~nq)):
        q = m & (s != 0); print(f"   {n:6s} with move: {hit(s, q & (s == tr))} | against move: {hit(s, q & (s != tr))} | with delta: {hit(s, q & (s == de))} | against delta: {hit(s, q & (s != de))}")
print("\nby words in the reason, arm flow + guide + slow (one case can count up to 3 times; error bars by date)")
W = dict(absorbed=r"absorb", trapped_or_failed=r"trap|fail|reject|reclaim|sweep", trend=r"trend|one-way|steady|persistent", breakout=r"break|new (session )?(high|low)", stretched=r"stretch|exten|exhaust|climax|overdone",
         big_trades=r"\bbig\b|large", vwap=r"vwap", divergence=r"diverg", balance=r"balanc|range|chop|middle|mid-range|mixed|no edge")
for k, rx in W.items():
    s, yy, dd, c = [], [], [], []
    for a in ("flow", "guide", "slow"):
        for j, i in enumerate(ids):
            if P[a][j] != 50 and re.search(rx, A[a][i].get("why", ""), re.I):
                s.append(np.sign(P[a][j] - 50)); yy.append(1 if y[j] else -1); dd.append(d[j]); c.append(abs(P[a][j] - 50))
    if len(s) < 20: print(f"   {k:18s} n {len(s)}: too few"); continue
    r = cl((np.array(s) == np.array(yy)) - .5, np.array(dd))
    print(f"   {k:18s} n {len(s):4d} said {50 + np.mean(c):.0f}% right {50 + 100 * r['mean']:.0f}% [{50 + 100 * r['lo']:.0f}, {50 + 100 * r['hi']:.0f}]")
R = json.load(open(os.path.join(HERE, "results.json")))
print("\ncalibration, all 600"); [print("  ", a, [(b["said"], b["n"], round(100 * b["came_true"])) for b in R["arms"][a]["all"]["calibration"]]) for a in R["arms"]]
print("\nskill against 50/50 x1000: normal | flipped"); [print("  ", a, *[round(1000 * R["arms"][a][s]["skill_vs_50"]["mean"], 1) for s in ("normal", "flipped")]) for a in R["arms"]]
print("\nup rate", {s: round(R["arms"]["flow"][s]["up_rate"], 3) for s in R["arms"]["flow"]}, "formula", R["formula"])
for a in R["arms"]:
    t = R["arms"][a]["NQ"]; q = t["top20"]; print(a, "NQ top20 $", {k: round(v, 2) for k, v in q["usd"].items()}, "hit", {k: round(v, 3) for k, v in q["hit"].items()}, "trades $", {k: (round(v, 2) if v is not None else None) for k, v in t.get("trades", {}).get("usd", {}).items()})
print("median NQ risk pts", np.median([K[i]["R"] for i in ids if K[i]["mkt"] == "NQ"]).round(1), "cost in R", np.median([2.9 / 2 / K[i]["R"] for i in ids if K[i]["mkt"] == "NQ"]).round(3), "crypto taker cost R", np.median([K[i]["px"] * .001 / K[i]["R"] for i in ids if K[i]["mkt"] == "CR"]).round(2), "bars to outcome", np.median([K[i]["bars"] for i in ids]))
