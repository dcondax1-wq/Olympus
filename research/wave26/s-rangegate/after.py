"""Afterwards (not in PREREG): is the gap there inside the same half-year, how much of it is cost, and an honest luck line that shuffles whole quarters. -> after.json"""
import json, os
import numpy as np
from run import HERE, HALF, PER, frame, ranges

rng, out = np.random.default_rng(9), {}
r = ranges("NQ")[0]
E = r.rolling(20).mean().shift(1)
for n in ("ATLAS", "LIT", "OPENING RANGE"):
    f, _ = frame(n)
    f = f.assign(E=f.day.map(E)).dropna(subset="E")
    f = f[f.day <= "2025-12-31"].reset_index(drop=True)
    k = (f.E >= 320).to_numpy()
    o = out[n] = {}
    a, b = f[k], f[~k]
    o["gap_R"] = round(float(a.R_CM.mean() - b.R_CM.mean()), 3)
    o["of_which_cost_R"] = round(float((b.gross - b.R_CM).mean() - (a.gross - a.R_CM).mean()), 3)
    rows = []
    for p, (x, z) in HALF.items():
        q = f[(f.day >= x) & (f.day <= z)]
        g, s = q[q.E >= 320].R_CM, q[q.E < 320].R_CM
        if len(g) >= 5 and len(s) >= 5:
            rows.append((p, len(g), len(s), float(g.mean() - s.mean()), 1 / (1 / len(g) + 1 / len(s))))
    o["same_half_year"] = {p: [i, j, round(d, 3)] for p, i, j, d, _ in rows}
    o["same_half_year_gap_R"] = round(sum(d * w for *_, d, w in rows) / sum(w for *_, w in rows), 3)
    # whole quarters of the day calendar re-dealt: keeps the slow waves inside a quarter, about 17 independent pieces
    qd = (f.day.str[:4] + "Q" + ((f.day.str[5:7].astype(int) + 2) // 3).astype(str)).to_numpy()
    qs = np.unique(qd)
    parts = {q: f.R_CM.to_numpy()[qd == q] for q in qs}
    flag = {q: k[qd == q] for q in qs}
    def deal(perm):
        A = B = na = nb = 0.0
        for q, s in zip(qs, perm):
            R, m = parts[q], flag[s]
            m = m[np.minimum((np.arange(len(R)) * len(m)) // len(R), len(m) - 1)]
            A += R[m].sum(); na += m.sum(); B += R[~m].sum(); nb += (~m).sum()
        return A / na - B / nb
    real = deal(qs)
    null = np.array([deal(rng.permutation(qs)) for _ in range(5000)])
    o["quarters_shuffled"] = {"quarters": len(qs), "gap": round(float(real), 3), "p": round(float((1 + (null >= real - 1e-12).sum()) / 5001), 3)}
json.dump(out, open(os.path.join(HERE, "after.json"), "w"), indent=1)
print(json.dumps(out, indent=0))
