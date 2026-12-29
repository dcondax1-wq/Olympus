"""Addendum 1 + part D: stress on IBS<0.2 form M (post hoc), accounts for it, for the failed primary and for noise27. python -X utf8 run_d.py"""
from concurrent.futures import ProcessPoolExecutor
from core import *
from run_a import book, slide


def noise(sym='NQ'):
    """noise27 rule P exactly (tools/div_search.py), priced as in noise27 (4 in / 2 stop)."""
    import div_search as S
    W = S.run_na(dict(fam='NA', vm=1.0, start=(10, 0), maxn=99, exit='trail', upd='check')); X = S.D(); T = bars(sym)['T']; r = []
    for w in W:
        i, j = (int(np.searchsorted(T, X.t[w['k'], q])) for q in (w['j'] + 1, w['exit_j'])); d = w['dir']
        u = (w['pts'] - 3 * TICK - (TICK if w['exit'] == 'STOP' else 0)) * 2 - COMM
        r.append((i, j, d, w['entry'] - d * TICK, w['exit_px'] + d * TICK, w['exit'], w['mae'], w['pts'] + 2 * TICK, u, min(u, w['mae'] * 2 - COMM - 1.5), np.datetime64(X.days[w['k']])))
    return pd.DataFrame(r, columns=['i', 'j', 'side', 'entry', 'exit', 'why', 'mae', 'gross', 'usd', 'low', 'day'])


def acct(job):
    nm, frames, a, z, flat, ac = job
    fr = [f[(f.day >= np.datetime64(a)) & (f.day <= np.datetime64(z))] for f in frames]; ds = dayseries(fr, 'NQ', flat)
    dd = np.array([d for d, _ in days('NQ')]); return nm, evals(ds[(dd >= np.datetime64(a)) & (dd <= np.datetime64(z))], ac)


if __name__ == '__main__':
    d = daily('NQ'); P, cnt = book('NQ', d); pos = P['IBS']; one = np.ones(len(d), int); O = {}; ver = 0
    f = price(legs('NQ', d, pos), 'NQ'); O['years'] = table(f, 'NQ'); f.to_csv(os.path.join(HERE, 'raw_IBS_M.csv'), index=False)
    u = price(legs('NQ', d, one), 'NQ').usd.to_numpy()
    M = {k: v[:-1].astype(bool) for k, v in P.items()}; tt = lambda x: x.mean() / (x.std(ddof=1) / len(x) ** .5)
    real = {k: tt(u[m]) for k, m in M.items()}; rng = np.random.default_rng(11)
    mx = np.array([max(tt(u[np.roll(m, s)]) for m in M.values()) for s in rng.integers(10, len(u) - 10, 5000)])
    O['b_family'] = dict(t={k: round(v, 2) for k, v in real.items()}, best=max(real, key=real.get), p_best_of_ten=round((1 + (mx >= real['IBS']).sum()) / 5001, 4))
    s = np.sort(f.usd.to_numpy()); O['c_without_best10'] = round(s[:-10].sum()); O['c_2125'] = round(np.sort(f[f.day < np.datetime64('2026-01-01')].usd.to_numpy())[:-10].sum())
    O['d_late'] = {m: {k: v['net'] for k, v in table(price(legs('NQ', d, pos, late=m // 5), 'NQ'), 'NQ').items() if k in ('2021-25', '2026H1', '2026H2', 'all')} for m in (5, 60)}
    e = daily('ES'); ep = rules(e)['IBS'][0].to_numpy().astype(int); eall = price(legs('ES', e, np.ones(len(e), int)), 'ES', ticks=(2, 1, 1))
    O['e_ES'] = {k: table(price(legs('ES', e, ep), 'ES', ticks=t), 'ES') for k, t in (('2/1', (2, 1, 1)), ('4/2', (4, 2, 1)))}; O['e_ES_always'] = stat(eall, 'ES')
    B = bars('NQ'); N = []; day = []
    for k in np.flatnonzero(pos[:-1]):
        N.append(walk('NQ', int(np.searchsorted(B['DAY'], np.datetime64(d.day.iat[k + 1], 'D'))), 1, end_mod=570)); day.append(walk('NQ', int(d['first'].iat[k + 1]), 1))
    O['f_night'] = table(price(N, 'NQ'), 'NQ'); O['f_day'] = table(price(day, 'NQ'), 'NQ')
    kk = np.flatnonzero(pos[:-1]); up = (d.c > d.s200).to_numpy()[kk]; kn = d.s200.notna().to_numpy()[kk]
    O['g'] = {'above200': stat(f[up & kn], 'NQ'), 'below200': stat(f[~up & kn], 'NQ'), 'first200days': stat(f[~kn], 'NQ')}
    O['h_until_.8'] = table(price(legs('NQ', d, hold(d.ibs < .2, d.ibs > .8)), 'NQ'), 'NQ'); O['h_short_.8'] = table(price(legs('NQ', d, (d.ibs > .8).to_numpy().astype(int), side=-1), 'NQ'), 'NQ'); ver += 2
    n = noise(); print('noise27 check', len(n), round(n.usd.sum())); g = lambda x: x.groupby('day').usd.sum()
    j = pd.concat([g(f), g(n)], axis=1, sort=True).fillna(0); O['j_corr'] = round(float(j.corr().iloc[0, 1]), 3)
    both = f.day.isin(set(n.day)); O['j_overlap_days'] = [int(both.sum()), len(f)]
    x = f.usd; O['k_trades_needed'] = round(((1.645 + .84) * x.std() / x.mean()) ** 2); O['k_per_year'] = round(len(f) / (len(d) / 252), 1)
    any10 = price(legs('NQ', d, P and (cnt >= 1).astype(int)), 'NQ'); sets = {'IBS': [f], 'noise27': [n], 'IBS+noise27': [f, n], 'ANY10': [any10]}
    O['book'] = table(pd.concat([f, n]).sort_values('i').reset_index(drop=True), 'NQ'); O['noise27'] = table(n, 'NQ')
    jobs = [(f'{k}|{sp}|{ac}|' + ('no edge' if fl else 'real'), v, a, z, fl, ac) for k, v in sets.items() for sp, a, z in (('2021-25', '2021-01-01', '2025-12-31'), ('all', '2021-01-01', '2026-12-31')) for ac in ACCT for fl in (0, 1)]
    with ProcessPoolExecutor(4) as ex: O['i'] = dict(ex.map(acct, jobs))
    O['versions'] = ver; json.dump(O, open(os.path.join(HERE, 'results_d.json'), 'w'), indent=0, default=str)
    sh = lambda x: float(x) if isinstance(x, np.floating) else x
    for k, v in O.items():
        print('##', k, '' if isinstance(v, dict) else v)
        for a, b in (v.items() if isinstance(v, dict) else ()):
            keep = ('n', 'wk', 'win', 'pf', 'net', 'mo', 'dd', 't', 'worst', 'months', 'losing')
            if isinstance(b, dict) and 'net' in b: b = {q: sh(b[q]) for q in keep}
            if isinstance(b, dict) and k == 'e_ES': b = {q: (w.get('n'), w.get('net'), str(w.get('pf'))) for q, w in b.items() if w.get('n')}
            print('   ', a, b)
