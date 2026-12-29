"""Addendum 1: what really happened in the unclear entry bars (2026, 1-minute), the clean one-bar-late form, and the days the 12-23 Crabel test skipped."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, engine as G
M = G.market('NQ'); m1 = G.market_1m(M); have = {d: i for i, d in enumerate(m1.days)}; R = {}
for m in (5, 15, 30, 60):
    w, b = G.z_rule(M, m, .1, bar='worst'), G.z_rule(M, m, .1, bar='best'); amb = ((w.jx == w.j) & w.stop & ~((b.jx == b.j) & b.stop)).to_numpy(); uw, ub = G.usd(w), G.usd(b); o = G.z_rule(m1, m, .1)
    one = {m1.days[k]: (j // 5, jx // 5, s) for k, j, jx, s in zip(o.k, o.j, o.jx, o.stop)}; n = st = 0
    for i in np.flatnonzero(amb):
        q = one.get(M.days[w.k[i]])
        if q: n += 1; st += q[2] and q[1] == w.j[i]
    a = G.in_span(M, '2021', '2025-12-31')[w.k.to_numpy()]; p = st / n; est = uw[a].sum() + (1 - p) * (ub[a] - uw[a]).sum(); l = G.late(M, w); ul = G.usd(l)
    R[f'Z{m}'] = dict(unclear_2125=int((amb & a).sum()), of=int(a.sum()), unclear_2026=n, really_stopped=int(st), share=round(p, 2), worst_2125=round(uw[a].sum()), best_2125=round(ub[a].sum()), estimate_2125=round(est), late=G.summary(M, l, ul))
    x = np.bincount(l.k, weights=ul, minlength=len(M.days)); print(f'Z{m}', {k: v for k, v in R[f'Z{m}'].items() if k != 'late'}); print('   late, by day t', round(x.mean() / x.std(ddof=1) * len(x) ** .5, 2)); [print('  ', s, v) for s, v in R[f'Z{m}']['late'].items()]
c = G.cr_rule(M); u = G.usd(c); sk = np.array([M.H[k, j] >= max(e, s) and M.L[k, j] <= min(e, s) for k, j, e, s in zip(c.k, c.j, c.e, c.s)]); a = G.in_span(M, '2021', '2025-12-31')[c.k.to_numpy()]
R['crabel_both_sides_in_one_bar'] = dict(days_2125=int((sk & a).sum()), usd_2125=round(u[sk & a].sum()), days_2026=int((sk & ~a).sum()), usd_2026=round(u[sk & ~a].sum()), without_them_2125=round(u[~sk & a].sum())); print(R['crabel_both_sides_in_one_bar'])
json.dump(R, open(os.path.join(HERE, 'settle.json'), 'w'), indent=1)
