"""More label shuffles for the logistic model: python leak2.py <scratch> <seed> <n>. same_clock = labels of another day, same minute; moved_clock = another day AND shifted by a random time of day"""
import sys, numpy as np, pandas as pd
from stats import Lab, zr
from wf import cols, fit_L
L = Lab(sys.argv[1]); X = L.D[cols(L.D, "PF")].to_numpy("f4"); y = L.y[5]; tr = np.where((L.yr == 2024) & (y != 0))[0]; te = np.where(L.yr == 2025)[0]; yz = L.yz[5]; g = np.random.default_rng(int(sys.argv[2]) + 50); e = L.eth[te]
tab = pd.DataFrame(dict(day=L.day, c=L.eth, m=L.t % 1440, v=(y > 0) * 1.0)).set_index(["day", "c", "m"]).v; days = np.unique(L.day[tr])
for _ in range(int(sys.argv[3])):
    mp = dict(zip(days, g.permutation(days))); d2 = np.array([mp[d] for d in L.day[tr]]); sh = 5 * g.integers(1, 287); o = []
    for add in (0, sh):
        v = tab.reindex(pd.MultiIndex.from_arrays([d2, L.eth[tr], (L.t[tr] + add) % 1440])).to_numpy(); ok = np.isfinite(v); s = fit_L(X[tr][ok], v[ok].astype(int))(X[te]); o.append(np.mean([np.mean(zr(s[e == k]) * yz[te[e == k]]) for k in (0, 1)]))
    print(*[f"{q:.4f}" for q in o], flush=True)
