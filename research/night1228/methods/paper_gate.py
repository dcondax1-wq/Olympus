"""How often does a dead rule get 'promoted' by the paper log we already run (tools/forward_paper.py: 20 trades, sum > 0, z >= -1, dropped at
-8 R or z <= -2, looked at after every trade; whichever comes first counts)? Made-up strategies only. python -X utf8 paper_gate.py -> paper_gate.json"""
import json, os
import numpy as np
import core as K, gatesim as GS
r = np.random.default_rng(9); out = {}; N = 250
def pool(t):
    q = GS.solve("H", t); D = [GS.draw(r, "H", 5, q) for _ in range(200)]
    return tuple(np.concatenate([GS.U[u][1][x[2], x[0], x[1]] for x in D]) for u in ("H", "HR"))
P = {n: pool(t) for n, t in (("no edge", 1.0), ("PF 1.20", 1.2), ("PF 1.30", 1.3))}
mu, sd = P["PF 1.30"][1].mean(), P["PF 1.30"][1].std()                # the band its lucky backtest promised, in R
first = lambda m: np.where(m.any(1), m.argmax(1), 10 ** 6)
for nm, (usd, R) in P.items():
    ix = r.integers(0, len(usd), (8000, N)); X, U = R[ix], usd[ix]; S = X.cumsum(1); n = np.arange(1, N + 1); z = (S / n - mu) / (sd / np.sqrt(n))
    b = first((S <= -8) | ((n >= 10) & (z <= -2))); a = first((n >= 20) & (S > 0) & (z >= -1)); o = out[nm] = {}
    for q in (20, 60, 100, N): o[f"by trade {q}"] = dict(promoted=round(100 * float(((a < q) & (a < b)).mean()), 1), dropped=round(100 * float(((b < q) & (b < a)).mean()), 1))
    pf = np.clip(U, 0, None).sum(1) / -np.clip(U, None, 0).sum(1); o["one look at 250 trades, PF >= 1.10"] = round(100 * float((pf >= 1.1).mean()), 1)
    print(nm, json.dumps(o))
json.dump(out, open(os.path.join(K.HERE, "paper_gate.json"), "w"), indent=1)
