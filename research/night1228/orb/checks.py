"""Engine checks: python research/night1228/orb/checks.py   (all must print OK)"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, engine as G
from book import N   # noise27's own run.py, loaded by path (this folder has a run.py too)
M = G.market('NQ'); S = G.S; BAD = []
def ok(n, c, x=''): print('OK  ' if c else 'FAIL', n, x); BAD.extend([] if c else [n])
t = G.m_rule(M, .10); p = G.usd(t); bad = 0
for r, v in zip(t.itertuples(), p):
    w = S.walk(M.B5, r.k, r.j - 1, r.d, r.s, 'fixed'); bad += abs((w['pts'] - .75 - (.25 if w['exit'] == 'STOP' else 0)) * 2 - 1.9 - v) > .01
ok('market-entry trades = tools/div_search.walk (other author)', bad == 0, f'{len(t)} trades, {bad} differ')
W = S.run_na(N.P, B=M.B5); q = [N.pnl(w, 4, 2, 2., 1.9) for w in W]; ok('noise27 total', round(sum(q)) == 17264, round(sum(q)))
D = G.day_paths(M, [(w['k'], w['j'], v, w['mae'] * 2 - 3.4) for w, v in zip(W, q)]); a, b = [G.evaluate(G.pool(M, D, '2021', '2026-12-31', f), x0=1238, fl0=79) for f in (False, True)]
ok('noise27 eval from the live balance 73 (34), 72 days', abs(a['pas'] - 73) <= 3 and abs(b['pas'] - 34) <= 3, (a, b))
# slow, plain re-count of the two order-entry rules, bar by bar
def slow_z(k, m):
    n = m // 5; o, c = M.O[k, 0], M.C[k, n - 1]
    if c == o or not np.isfinite(M.atr[k]): return None
    d = 1 if c > o else -1; lv = max(M.H[k, i] for i in range(n)) if d > 0 else min(M.L[k, i] for i in range(n)); pos = None
    for j in range(n, 77):
        O, H, L = M.O[k, j], M.H[k, j], M.L[k, j]
        if pos is None:
            if j > 74 or not (H >= lv if d > 0 else L <= lv): continue
            pos = max(O, lv) if d > 0 else min(O, lv); st = pos - d * .1 * M.atr[k]
            if (L <= st if d > 0 else H >= st): return d * (st - pos)
        elif (L <= st if d > 0 else H >= st): return d * ((min(O, st) if d > 0 else max(O, st)) - pos)
    return None if pos is None else d * (M.O[k, 77] - pos)
def slow_t(k, m):
    n = m // 5; hi = M.H[k, :n].max() + .25; lo = M.L[k, :n].min() - .25; d = 0
    for j in range(n, 77):
        O, H, L = M.O[k, j], M.H[k, j], M.L[k, j]
        if not d:
            if j >= 66: return None
            if H >= hi and L <= lo: return -(max(O, hi) - lo) if O >= hi else -(hi - min(O, lo)) if O <= lo else -(hi - lo)
            if H >= hi: d, e = 1, max(O, hi)
            elif L <= lo: d, e = -1, min(O, lo)
            continue
        if d > 0 and L <= lo: return min(O, lo) - e
        if d < 0 and H >= hi: return e - max(O, hi)
    return d * (M.O[k, 77] - e) if d else None
for nm, slow, V in (('Z5', lambda k: slow_z(k, 5), G.z_rule(M, 5, .1)), ('Z30', lambda k: slow_z(k, 30), G.z_rule(M, 30, .1)), ('T15s', lambda k: slow_t(k, 15), G.t_rule(M, 15)), ('T30s', lambda k: slow_t(k, 30), G.t_rule(M, 30))):
    f = dict(zip(V.k, (V.x - V.e) * V.d)); s = {k: v for k in range(len(M.days)) if (v := slow(k)) is not None}
    ok(f'{nm} fast = slow bar-by-bar recount', f.keys() == s.keys() and all(abs(f[k] - s[k]) < 1e-6 for k in s), len(s))
sys.exit(bool(BAD))
