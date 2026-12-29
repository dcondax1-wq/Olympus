"""Their readings with one correction: the Fed / CPI / jobs calendar as the words say it (complete, nothing extra). Then the marks from PLAN.md for every rule and book."""
from compare import *
RU = ('O5', 'IBX', 'OD'); COL = ('2021-25', '26H1', '26H2', '2026', 'all'); from math import comb, erfc
def full(kw=None, **r):
    K2 = {'O5': dict(avg='a'), 'IBX': dict(avg='a', cal='full', tfrom='close'), 'OD': dict(avg='a')} if kw is None else kw
    t = {x: run(signals(x, **K2[x]), rule=x, **r) for x in RU}; return t
def books(t, nz): return dict(A=book([t[x] for x in RU]), B=book([t['O5'], t['IBX'], nz]), C=book([t['O5'], t['IBX']]))
net = lambda f: [round(span(f, s).usd.sum()) for s in ('2021-25', '26H1', '26H2')]
if __name__ == '__main__':
    N = noise2(); nw = N.assign(usd=N.usd - 2. - np.where(N.why == 'STOP', 1., 0.)); T = full(); B = books(T, N); O = {}
    W = full(fill='worst'); Bw = books(W, nw); L = full(late=1); nl = noise2(late=1); Bl = books(L, nl); S = sess(); idx = [s['d'] for s in S]
    pv = json.load(open(os.path.join(HERE, 'attack_b.json'))); fp = {**{x: pv[x]['flip_p']['all'] for x in RU + ('NOISE',)}, **{k: pv['book ' + k]['flip_p']['all'] for k in 'ABC'}}
    for nm, f, w, l in [(x, T[x], W[x], L[x]) for x in RU] + [('NOISE', N, nw, nl)] + [(k, B[k], Bw[k], Bl[k]) for k in 'ABC']:
        d = f.groupby('d').usd.sum().reindex(idx, fill_value=0.); q = lambda s: st(f, s); mo = f.groupby(f.d.str[:7]).usd.sum(); t = d.mean() / (d.std(ddof=1) / len(d) ** .5); p = .5 * erfc(t / 2 ** .5)
        O[nm] = dict(net=net(f), month=[q('2021-25')['mo'], q('2026')['mo']], pf=[q('2021-25')['pf'], q('2026')['pf']], worst_drop=q('all')['dd'], years={y: q(y)['net'] for y in ('2022', '2023', '2024', '2025', '2026')}, worst_fills=net(w), late=net(l), without_10_best=round(f.usd.sum() - f.usd.nlargest(10).sum()), t_by_day=round(float(t), 2), one_sided_p=float(f'{p:.2g}'), flip_p=fp[nm])
        print(nm, O[nm])
    for k, m in (('IBX', 1), ('C', 2), ('A', 3), ('B', 3)): print('pick luck, plain multiply', k, 'of 16:', min(1, round(O[k]['one_sided_p'] * comb(16, m), 3)), 'of 128:', min(1, round(O[k]['one_sided_p'] * comb(128, m), 3)))
    sf = {k: [sum(pv[x]['shifted_gross'][str(n)] for x in m) for n in range(1, 21)] for k, m in (('A', RU), ('B', ('O5', 'IBX', 'NOISE')), ('C', ('O5', 'IBX')))}; gr = {k: round(B[k].gross.sum() * 2) for k in 'ABC'}
    for k in sf: O['moved ' + k] = dict(real_gross=gr[k], moved_mean=round(np.mean(sf[k])), moved_best=max(sf[k])); print('moved 1-20 days', k, O['moved ' + k])
    json.dump(O, open(os.path.join(HERE, 'corrected.json'), 'w'), indent=1)
