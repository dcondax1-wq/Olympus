"""Addendum 3: the opening-range family with nothing picked, and what is left after the noise-area rule -> family.json"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, pandas as pd, engine as G, book as K
R = {}; tt = lambda x: round(float(x.mean() / x.std(ddof=1) * len(x) ** .5), 2)
def fam(M): return pd.concat([G.t_rule(M, m, c).assign(w=1 / 12) for m in (10, 15, 20, 30, 45, 60) for c in (False, True)], ignore_index=True)
for sym in ('NQ', 'ES'):
    M = K.M if sym == 'NQ' else G.market('ES'); t = fam(M); p = G.usd(t, sym); d = G.day_sum(M, t, p); a = G.in_span(M, '2021', '2025-12-31'); s = {}
    for n, x, z in G.SPANS:
        q = G.in_span(M, x, z)
        if q.sum() > 5: e = np.cumsum(d[q]); s[n] = dict(net=round(float(e[-1])), mo=round(float(e[-1] / (q.sum() / 21))), drop=round(float((e - np.maximum.accumulate(np.r_[0, e])[1:]).min())))
    r = np.random.default_rng(4); k, j0, ds = t.k.to_numpy(), t.j.to_numpy(), np.abs(t.e - t.s).to_numpy(); hit = np.zeros(2); nd = len(M.days)
    for _ in range(500 if sym == 'NQ' else 200):                     # one coin a day for all twelve (they are one bet), entry bars shuffled
        side = r.choice([-1, 1], nd)[k]; j = r.permutation(j0); e = M.O[k, j]; b = G.book(M, k, j, side, e, e - side * ds, 'all'); b['w'] = 1 / 12; q = G.day_sum(M, b, G.usd(b, sym)); hit += [q[a].sum() >= d[a].sum(), q.sum() >= d.sum()]
    N = 500 if sym == 'NQ' else 200; R[sym] = dict(spans=s, t_2125=tt(d[a]), t_2026=tt(d[~a]), t_all=tt(d), twins_2125=round((hit[0] + 1) / (N + 1), 3), twins_all=round((hit[1] + 1) / (N + 1), 3)); print(sym, R[sym])
    if sym == 'NQ': f = d
M = K.M; A = K.noise(); n = np.bincount(A.k, weights=A.usd, minlength=len(M.days)); V = G.versions(M); X = {x: G.day_sum(M, V[x], G.usd(V[x])) for x in ('CR', 'T30c', 'Q5')} | {'FAMILY': f}
i = K.saved('research/foundry/s-ibext/trades_main.csv'); X['first hour with the gap*'] = np.bincount(i.k, weights=i.usd, minlength=len(M.days)); R['after_noise'] = {}
for nm, y in X.items():
    for s, (a, z) in K.SP.items():
        q = G.in_span(M, a, z); Z = np.c_[np.ones(q.sum()), n[q]]; b, *_ = np.linalg.lstsq(Z, y[q], rcond=None); e = y[q] - Z @ b; I = np.linalg.inv(Z.T @ Z); se = (I @ (Z * e[:, None] ** 2).T @ Z @ I)[0, 0] ** .5
        R['after_noise'][f'{nm} {s}'] = dict(before_mo=round(float(y[q].mean() * 21)), left_mo=round(float(b[0] * 21)), t=round(float(b[0] / se), 2), moves_with_noise=round(float(b[1]), 2))
    print(nm, {s: R['after_noise'][f'{nm} {s}'] for s in K.SP})
json.dump(R, open(os.path.join(HERE, 'family.json'), 'w'), indent=1)
