"""Leak checks (PREREG 6). python leak.py <scratch>: labels shuffled by day -> IC must be ~0; a peeking feature -> must light up. Train 2024, test 2025, 5 min."""
import sys, json, numpy as np, pandas as pd
from stats import Lab, zr
from wf import cols, fit_L, fit_T
L = Lab(sys.argv[1]); D = L.D; C = cols(D, "PF"); X = D[C].to_numpy("f4"); y = L.y[5]; tr = np.where((L.yr == 2024) & (y != 0))[0]; te = np.where(L.yr == 2025)[0]; yz = L.yz[5]; g = np.random.default_rng(0); out = {}
def ic(f, Z): s = f(Z); e = L.eth[te]; return round(float(np.mean([np.mean(zr(s[e == k]) * yz[te[e == k]]) for k in (0, 1)])), 4)
lab = (y > 0).astype(int); tab = pd.DataFrame(dict(day=L.day, c=L.eth, m=L.t % 1440, v=lab)).set_index(["day", "c", "m"]).v; days = np.unique(L.day[tr])
for M, fit in (("L", fit_L), ("T", lambda a, b: fit_T(a, b, 4))):
    out[f"{M}_real"] = ic(fit(X[tr], lab[tr]), X[te]); r = []
    for k in range(5 if M == "L" else 2):
        mp = dict(zip(days, g.permutation(days))); key = pd.MultiIndex.from_arrays([[mp[d] for d in L.day[tr]], L.eth[tr], L.t[tr] % 1440]); v = tab.reindex(key).to_numpy(); ok = np.isfinite(v); r.append(ic(fit(X[tr][ok], v[ok].astype(int)), X[te]))
    out[f"{M}_shuffled_days"] = r
    pk = np.clip(np.nan_to_num(y / (L.sg * 5 ** .5)), -5, 5).astype("f4") + g.normal(0, 3, len(y)).astype("f4"); out[f"{M}_peek_feature"] = ic(fit(np.c_[X, pk][tr], lab[tr]), np.c_[X, pk][te])
print(out); json.dump(out, open("leak.json", "w"), indent=1)
