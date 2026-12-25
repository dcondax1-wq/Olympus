"""p values clustered by date AND by pack (20 readers); asked for by the study's checker, run after grading. python packs.py <secret_dir> -> tests.csv"""
import csv, json, os, sys
import numpy as np
from grade import cl, formula, money, top
from common import HERE
K = json.load(open(os.path.join(sys.argv[1], "key.json"))); A = json.load(open(os.path.join(HERE, "answers.json"))); ids = sorted(K); k = [K[i] for i in ids]
y = np.array([x["y"] for x in k]); d = np.array([x["day"] for x in k]); g = np.array([i[:3] for i in ids]); nq = np.array([x["mkt"] == "NQ" for x in k])
P = {a: np.array([A[a][i]["p"] / 100 for i in ids]) for a in A}; P["formula"] = formula(sys.argv[1])[0]([x["feats"] for x in k]); b = {a: (p - y) ** 2 for a, p in P.items()}
def usd(a):
    p = P[a][nq]; return money(np.sign(p - .5), [x for x, q in zip(k, nq) if q])[2], top(p)
T = [("H1", "beats 50/50", .25 - b["flow"], None, "all"), ("H2", "beats formula", b["formula"] - b["flow"], None, "all"), ("H3", "guide helps", b["flow"] - b["guide"], None, "all"),
     ("H4", "flow beats price only", b["price"] - b["flow"], None, "all"), ("H5", "NQ $ boldest 20% flow", *usd("flow"), "nq"), ("H6", "NQ $ boldest 20% guide", *usd("guide"), "nq"), ("H7", "arguing both sides helps", b["flow"] - b["slow"], None, "all")]
with open(os.path.join(HERE, "tests.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test_id", "family", "p", "n", "effect"])
    for t, name, x, wt, s in T:
        m = nq if s == "nq" else np.ones(len(ids), bool); a, c = cl(x, d[m], wt), cl(x, g[m], wt)
        print(f"{t} {name}: mean {a['mean']:+.4f} | by date p {a['p']:.3f} | by pack p {c['p']:.3f} [{c['lo']:+.4f}, {c['hi']:+.4f}]")
        w.writerow([f"a-reader-{t}", "a-reader " + name, round(max(a["p"], c["p"]), 4), int(a["n"]), f"{a['mean']:+.4f} " + ("$ a trade" if s == "nq" else "Brier gain")])
