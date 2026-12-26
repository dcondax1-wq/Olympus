"""Lane s-phase, addendum 2. python -X utf8 research/wave26/s-phase/gap.py <folder> -> gap.json"""
import json, os, sys
import numpy as np
from score import Y, books, HERE, MM
S = sys.argv[1]; NQ = Y.Mkt("NQ"); J = lambda f: books(json.load(open(f"{S}/{f}.json")), NQ); B = [J("nq")] + [J(f"f{s}_{h}") for s in range(1, 6) for h in range(1, 5)]; rng = np.random.default_rng(30); R = {}
for m in MM:
    for p in ("2021-25", "2026"):
        o = {}
        for f in ("gross_r", "r"):
            K = [Y.weeks(Y.inp(Y.own(b[m], "NQ"), p), f) for b in B]; W = sorted(set().union(*K)); s = np.array([[sum(k.get(w, [])) for w in W] for k in K]); n = np.array([[len(k.get(w, [])) for w in W] for k in K])
            x = np.empty((Y.NBOOT, 2))
            for q in range(0, Y.NBOOT, 1000): i = rng.integers(0, len(W), (1000, len(W))); v = s[:, i].sum(-1) / np.maximum(n[:, i].sum(-1), 1); x[q:q + 1000] = np.stack([v[0] - v[1:].mean(0), v[1:].mean(0)], 1)
            o["gap_90" if f == "gross_r" else "gap_net_90"] = Y.rngs(x[:, 0]); o["shifted_90" if f == "gross_r" else "shifted_net_90"] = Y.rngs(x[:, 1]); o["p_gap_le_0" if f == "gross_r" else "p_net_gap_le_0"] = round(float((x[:, 0] <= 0).mean()), 3)
        R[f"{m} {p}"] = o; print(m, p, o)
json.dump(R, open(os.path.join(HERE, "gap.json"), "w"), indent=1)
