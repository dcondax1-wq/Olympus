"""One command reruns the lane: python research/night1228/orb/run.py   -> results.json, trades_*.csv, tables on screen. Rules: PREREG.md. Paper only."""
import sys, os, json
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, pandas as pd, engine as G
FILL = {'1/1': (1, 1), '4/2': (4, 2), '8/4': (8, 4)}
P25 = ('2021-01-01', '2025-12-31')


def twins(M, t, sym, N=1000, seed=11):
    """Same days, same stop distance, same exit; coin-flip side, entry bar drawn from the rule's own."""
    r = np.random.default_rng(seed); k = t.k.to_numpy(); js = np.maximum(t.j.to_numpy(), 1); dist = np.abs(t.e - t.s).to_numpy(); w = t.w.to_numpy(); real = G.usd(t, sym); dm25 = G.in_span(M, *P25)[k]; hit = hit25 = 0; m = []
    for _ in range(N):
        j = r.choice(js, len(k)); d = r.choice([-1, 1], len(k)); e = M.O[k, j]; b = G.book(M, k, j, d, e, e - d * dist, 'all'); b['w'] = w; q = G.usd(b, sym); hit += q.sum() >= real.sum(); hit25 += q[dm25].sum() >= real[dm25].sum(); m.append(q.sum())
    return dict(p_all=round((hit + 1) / (N + 1), 3), p_2125=round((hit25 + 1) / (N + 1), 3), twin_avg=round(float(np.mean(m))))


def _twin(n): return n, twins(_M, _V[n], 'NQ')


def reality(X, N=2000, L=10, seed=5):
    """White's Reality Check, studentised, stationary blocks: chance that the best of all versions looks this good with no edge anywhere."""
    r = np.random.default_rng(seed); n, m = X.shape; mu = X.mean(0); sd = X.std(0, ddof=1); real = mu / sd * n ** .5; best = np.empty(N)
    for b in range(N):
        new = r.random(n) < 1 / L; new[0] = True; st = r.integers(0, n, n); idx = np.zeros(n, int); last = np.maximum.accumulate(np.where(new, np.arange(n), 0)); idx = (st[last] + np.arange(n) - last) % n
        best[b] = ((X[idx].mean(0) - mu) / sd * n ** .5).max()
    return real, [float((best >= t).mean()) for t in real]


def main():
    global _M, _V
    R = {}
    for sym in ('NQ', 'ES'):
        M = G.market(sym); V = G.versions(M); B = G.versions(M, 'best'); R[sym] = {}
        if sym == 'NQ':
            _M, _V = M, V
            with ProcessPoolExecutor(3) as ex: TW = dict(ex.map(_twin, [n for n, t in V.items() if not t.s.isna().all()]))
        for n, t in V.items():
            o = {f: G.summary(M, t, G.usd(t, sym, *x)) for f, x in FILL.items()}; tb = B[n]; o['best_bar 4/2'] = G.summary(M, tb, G.usd(tb, sym)); p = G.usd(t, sym); o['no_best10'] = round(float(np.sort(p)[:-10].sum()))
            q = p[G.in_span(M, *P25)[t.k.to_numpy()]]; o['no_best10_2125'] = round(float(np.sort(q)[:-10].sum())) if len(q) > 10 else None; l = G.late(M, t); o['late 4/2'] = G.summary(M, l, G.usd(l, sym)); o['median_stop_pts'] = None if t.s.isna().all() else round(float(np.median(np.abs(t.e - t.s))), 1)
            if sym == 'NQ' and n in TW: o['twins'] = TW[n]
            R[sym][n] = o
        if sym == 'NQ':
            X = np.stack([G.day_sum(M, t, G.usd(t)) for t in V.values()], 1); real, pv = reality(X); a = G.in_span(M, *P25); r25, p25 = reality(X[a])
            for n, t_, p_, t2, p2 in zip(V, real, pv, r25, p25): R[sym][n]['t'] = round(float(t_), 2); R[sym][n]['reality_p'] = round(p_, 3); R[sym][n]['t_2125'] = round(float(t2), 2); R[sym][n]['reality_p_2125'] = round(p2, 3)
            R['grid'] = {f'{m}m x {f:g}': {s: {q: (v[q]['net'], v[q]['pf']) for q in ('2021-25', '26H1', '26H2') if q in v} for s, v in ((b, G.summary(M, x, G.usd(x))) for b in ('worst', 'best') for x in [G.z_rule(M, m, f, bar=b)])} for m in (5, 15, 30, 60) for f in (.05, .075, .10, .15, .20, .30, .50)}
            m1 = G.market_1m(M); ks = {d: 1 for d in m1.days}; R['1m_2026'] = {}
            for n, t in G.versions(m1).items():
                tb = G.versions(m1, 'best')[n] if n[0] == 'Z' else t; f = lambda x, y: round(float(G.usd(y)[[x.days[k] in ks for k in y.k]].sum())); R['1m_2026'][n] = dict(one_min_worst=f(m1, t), one_min_best=f(m1, tb), five_worst=f(M, V[n]), five_best=f(M, B[n]))
    json.dump(R, open(os.path.join(HERE, 'results.json'), 'w'), indent=1); show(R)


def show(R):
    for sym in ('NQ', 'ES'):
        print(f"\n{sym}, 1 micro, 4 in / 2 out, worst-case entry bar"); print('id    n   /wk win  PF25 |' + ''.join(f'{s:>9}' for s in ('2021', '2022', '2023', '2024', '2025', '2021-25', '26H1', '26H2')) + ' |  mo25  mo26  drop loseM | 8/4 25  26 | best bar 25  H1  H2 | -10 25 | late25 26 | t  twin  RC')
        for n, o in R[sym].items():
            s = o['4/2']; g = lambda x, k: x.get(k, {}).get('net', 0); a = s['all']; w = o['8/4']; b = o['best_bar 4/2']; l = o['late 4/2']
            print(f"{n:5}{a['n']:5}{a['wk']:5}{a['win']:4}{s.get('2021-25', {}).get('pf') or 0:6.2f} |" + ''.join(f'{g(s, k):9,}' for k in ('2021', '2022', '2023', '2024', '2025', '2021-25', '26H1', '26H2')) + f" |{s.get('2021-25', {}).get('mo', 0):6}{s['2026']['mo']:6}{a['drop']:8,} {a['lose_m']:>6} |{g(w, '2021-25'):8,}{g(w, '2026'):7,} |{g(b, '2021-25'):8,}{g(b, '26H1'):7,}{g(b, '26H2'):7,} |{o['no_best10_2125'] or 0:8,} |{g(l, '2021-25'):8,}{g(l, '2026'):7,} | {o.get('t', '')} {o.get('twins', {}).get('p_all', '')} {o.get('reality_p', '')}")
    print('\n2026 on 1-minute bars (same sessions, 4/2)');
    for n, o in R['1m_2026'].items(): print(f'{n:5}', o)
    print('\nstop x range, 2021-25 / H1 / H2, worst bar | best bar')
    for n, o in R['grid'].items(): print(f'{n:12}', o['worst'], '|', o['best'])


if __name__ == '__main__': main()
