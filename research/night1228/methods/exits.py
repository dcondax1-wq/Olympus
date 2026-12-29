"""Lesson test: the same ten entries, four exits (diagnostic, never a pick). -> exits.json"""
import json, os, numpy as np, core as K, ten as X
m = X.NQ = X.M("NQ"); B = m.B; o = K.mask(B, "2021-10-01", "2025-12-31"); out = {}
def run(T, f):
    R = []
    for t in T:
        e, d, k, j = t["e"], t["d"], t["k"], t["j"]; q = f(t, e, d, k, j)
        if q: R.append(q)
    v = np.array([K.usd(q) for q in R]); y = np.array([o[q["k"]] for q in R]); return [len(R), round(v[y].sum()), round(v[~y].sum()), round(K.pf(v[y]), 2), round(K.pf(v[~y]), 2), round(100 * (v > 0).mean())]
def a5(k, j): return max(4., B.atr5[k, j] if j >= 0 else B.atr5[k, 0])
EX = {"structural stop, hold to 15:55": lambda t, e, d, k, j: t, "structural stop, 2R goal": lambda t, e, d, k, j: K.walk(B, k, j, d, e - d * t["risk"], e + d * 2 * t["risk"]), "structural stop, 1R goal": lambda t, e, d, k, j: K.walk(B, k, j, d, e - d * t["risk"], e + d * t["risk"]),
      "1 ATR(5m) stop, 2R goal (the mill)": lambda t, e, d, k, j: K.walk(B, k, j, d, e - d * a5(k, j), e + d * 2 * a5(k, j)), "1 ATR(5m) stop, hold to 15:55": lambda t, e, d, k, j: K.walk(B, k, j, d, e - d * a5(k, j))}
tot = {n: np.zeros(3) for n in EX}
for id_, nm, fn, _ in X.IDEAS:
    T = X.trades(m, fn); out[id_] = {n: run(T, f) for n, f in EX.items()}
    for n in EX: r = out[id_][n]; tot[n] += [r[0], r[1], r[2]]
for n in EX: print(f"{n:38s} trades {tot[n][0]:.0f}  2021-25 ${tot[n][1]:+,.0f}  2026 ${tot[n][2]:+,.0f}  a trade ${(tot[n][1]+tot[n][2])/tot[n][0]:+.2f}  ideas up 21-25 {sum(out[i][n][1]>0 for i in out)}/10, 2026 {sum(out[i][n][2]>0 for i in out)}/10  avg win% {np.mean([out[i][n][5] for i in out]):.0f}")
json.dump(dict(by_idea=out, total={n: list(map(float, v)) for n, v in tot.items()}), open(os.path.join(K.HERE, "exits.json"), "w"), indent=0, default=float)
