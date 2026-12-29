"""Unpicked check of the exit lesson: every trigger the mill has, both ways, first signal of the day 10:00-15:00, 5m bars, two exits.
A = the mill's (stop 1 ATR of 5m bars, 2R goal); B = a day trade (stop 0.25 x the 14-day range, out 15:55). Real fills. Totals only, nothing is picked. -> mill_exits.json"""
import json, os, numpy as np, core as K, grammar as G, ideamill as IM
B = K.days("NQ"); X = G.context("5m"); pos = {int(t): i for i, t in enumerate(X["time"])}; IX = np.array([[pos.get(int(B.t[k, j]), -1) for j in range(5, 66)] for k in range(len(B.days))]); o = K.mask(B, "2021-10-01", "2025-12-31"); R = {}
for tr, fn in G.TRIGGERS.items():
    if tr in G.NEEDS: continue
    s = fn(X).astype(int); S = np.where(IX >= 0, s[IX], 0)
    for side, nm in ((1, "with"), (-1, "fade")):
        a, b, y = [], [], []
        for k in range(15, len(B.days)):
            z = np.flatnonzero(S[k])
            if not len(z): continue
            j = 5 + int(z[0]); d = side * int(np.sign(S[k, z[0]])); e = B.O[k, j + 1]; r = max(4., B.atr5[k, j]); q = .25 * B.adr[k]
            a.append(K.usd(K.walk(B, k, j, d, e - d * r, e + d * 2 * r))); b.append(K.usd(K.walk(B, k, j, d, e - d * q))); y.append(o[k])
        a, b, y = map(np.array, (a, b, y))
        if len(a) >= 100: R[f"{tr}|{nm}"] = dict(n=len(a), mill=[round(a[y].sum()), round(a[~y].sum())], hold=[round(b[y].sum()), round(b[~y].sum())], t=[round(float(v[y].mean() / v[y].std() * y.sum() ** .5), 2) for v in (a, b)])
print(len(R), "trigger x side with 100+ trades")
for nm in ("with", "fade", ""):
    Q = [v for k, v in R.items() if k.endswith(nm)]; n = sum(v["n"] for v in Q)
    for ex in ("mill", "hold"): p = np.array([v[ex] for v in Q]); print(f"{nm or 'all':5s}{ex:5s} rules {len(Q)} trades {n} 2021-25 ${p[:,0].sum():+,} 2026 ${p[:,1].sum():+,} a trade ${p.sum()/n:+.2f}; up in 2021-25 {(p[:,0]>0).sum()}, 2026 {(p[:,1]>0).sum()}, both {((p>0).all(1)).sum()}")
for k, v in sorted(R.items(), key=lambda x: -x[1]["hold"][0])[:12]: print(k, v)
json.dump(R, open(os.path.join(K.HERE, "mill_exits.json"), "w"), indent=0)
