"""Attacks 1, 2, 4: readings, same-bar, 1-minute truth, raw prices, rolls, half days, late, worst fills, best trades, neighbours, ES."""
from compare import *
RU = ('O5', 'IBX', 'OD'); OUT = {}; COL = ('2021-25', '26H1', '26H2', '2026', 'all')
ln = lambda f, sym='NQ': {s: st(f, s, sym)['net'] for s in COL}
NZ = noise2()
def three(kw=None, theirs=False, sym='NQ', **r):                                       # {rule: trades}; kw = extra reading for all rules that take it
    return {x: run(signals(x, sym, **{**(KW[x] if theirs else {}), **((kw or {}).get(x, {}))}), sym, rule=x, **r) for x in RU}
def books(t, nz=NZ): return dict(A=book([t[x] for x in RU]), C=book([t['O5'], t['IBX']]), **({'B': book([t['O5'], t['IBX'], nz])} if nz is not None else {}))
def show(nm, t, nz=NZ, sym='NQ'):
    b = books(t, nz); OUT[nm] = {**{x: ln(t[x], sym) for x in t}, **{'book ' + k: ln(v, sym) for k, v in b.items()}}
    print(f"{nm:44}", ' '.join(f"{k}:" + '/'.join(f'{v[s]:+,}' for s in ('2021-25', '26H1', '26H2')) for k, v in OUT[nm].items()), flush=True); return b
if __name__ == '__main__':
    S = sess(); print('sessions', len(S), 'full', sum(s['full'] for s in S), 'not full', [(s['d'], len(s['C'])) for s in S if not s['full'] and len(s['C']) not in (42, 43, 45)][:9])
    M = three(); show('MY MAIN READING', M); show('THEIR READING', three(theirs=True))
    print('\n-- readings'); al = lambda d: {x: d for x in RU}
    show('averages count half days', three(al(dict(avg='a')))); show('yesterday = last FULL session', three(al(dict(pc='pc_full')))); show('news = every high row', three(dict(IBX=dict(cal='high'))))
    show('complete news calendar (BLS dates added)', three(dict(IBX=dict(cal='full')))); show('no news filter', three(dict(IBX=dict(cal='none')))); show('other side first cancels', three(dict(IBX=dict(cancel=True)))); show('target from the signal close', three(dict(IBX=dict(tfrom='close')))); show('target from the fill', three(from_fill=1.))
    show('gap from raw contract prices', three(al(dict(raw=True))), noise2(raw=True)); import itertools; allr = []
    for a, p, c, x, tf in itertools.product(('f', 'a'), ('pc', 'pc_full'), ('fed', 'high'), (False, True), ('open', 'close')):
        t = three(dict(O5=dict(avg=a, pc=p), IBX=dict(avg=a, pc=p, cal=c, cancel=x, tfrom=tf), OD=dict(avg=a, pc=p))); b = books(t); allr.append({**{k: ln(v) for k, v in t.items()}, **{'book ' + k: ln(v) for k, v in b.items()}})
    OUT['range over 32 readings'] = {k: {s: [min(r[k][s] for r in allr), max(r[k][s] for r in allr)] for s in COL} for k in allr[0]}
    for k, v in OUT['range over 32 readings'].items(): print('  32 readings', k, v)
    print('\n-- same bar'); show('friendly (target first)', three(mode='friendly')); show('no stop inside the entry bar', three(mode='noentry'))
    for x in RU: f = M[x]; print('  ', x, 'stopped in the entry bar', int(((f.why == 'STOP') & (f.x == f.j)).sum()), 'of', len(f), f.why.value_counts().to_dict())
    print('\n-- costs and lateness'); W = three(fill='worst'); nw = NZ.assign(usd=NZ.usd - 2. - np.where(NZ.why == 'STOP', 1., 0.)); show('worst fills 8/4', W, nw); show('one bar late', three(late=1), noise2(late=1)); show('two bars late', three(late=2), None)
    for q in (0, 12, 16, 20): show(f'entry {q} ticks worse, stop {q // 2}', three(fill=(q, q // 2, 1, 0)), None)
    print('\n-- without the 10 best trades'); B0 = books(M)
    for k, f in {**M, 'NOISE': NZ, **{'book ' + k: v for k, v in B0.items()}}.items(): OUT['w/o 10 best ' + k] = {s: round(span(f, s).usd.sum() - span(f, s).usd.nlargest(10).sum()) for s in COL}; print('  ', k, OUT['w/o 10 best ' + k])
    for k, f in B0.items(): g = f.drop(f.usd.nlargest(10).index); OUT['10 best of all years, book ' + k] = ln(g); print('   the 10 best of all five years together, book', k, ln(g))
    print('\n-- rolls, half days'); rk = {k for k, s in enumerate(S) if s['roll']}; hk = {k for k, s in enumerate(S) if s['after_half']}
    for nm, ks in (('roll day', rk), ('day after a roll', {k + 1 for k in rk}), ('day after a half day', hk)):
        OUT[nm] = {x: [int(M[x].k.isin(ks).sum()), round(M[x][M[x].k.isin(ks)].usd.sum())] for x in RU}; print('  ', nm, OUT[nm])
    print('\n-- years'); 
    for k, f in {**M, 'NOISE': NZ, **{'book ' + k: v for k, v in B0.items()}}.items(): OUT['years ' + k] = {s: st(f, s) for s in ('2022', '2023', '2024', '2025', '2026', '2021-25')}; print('  ', k, {s: v['net'] for s, v in OUT['years ' + k].items()}, 'pf', [OUT['years ' + k][s].get('pf') for s in ('2021-25', '2026')], 'dd', [OUT['years ' + k][s].get('dd') for s in ('2021-25', '2026')], 't', st(f, 'all')['t'])
    print('\n-- neighbours, one step each side'); NB = [('O5', dict(gap=.4)), ('O5', dict(gap=.6)), ('O5', dict(n=5)), ('O5', dict(n=7)), ('O5', dict(n=12)), ('IBX', dict(gap=.05)), ('IBX', dict(gap=.15)), ('IBX', dict(gap=.2)), ('IBX', dict(n=6)), ('IBX', dict(n=9)), ('IBX', dict(n=18)), ('IBX', dict(tgt=1.5)), ('IBX', dict(tgt=3.)), ('IBX', dict(tgt=None)), ('OD', dict(move=.075)), ('OD', dict(move=.15)), ('OD', dict(against=.025)), ('OD', dict(against=.1)), ('OD', dict(n=2)), ('OD', dict(n=4)), ('OD', dict(tgt=1.5)), ('OD', dict(tgt=3.)), ('OD', dict(tgt=None))]
    for x, kw in NB: f = run(signals(x, **kw), rule=x); OUT[f'nb {x} {kw}'] = ln(f); print('  ', x, kw, len(f), OUT[f'nb {x} {kw}'])
    print('\n-- ES, 1 MES'); E = three(sym='ES'); show('ES 1 MES', E, noise2(sym='ES', floor=2.5), 'ES'); print('  ES trades', {x: len(E[x]) for x in RU})
    json.dump(OUT, open(os.path.join(HERE, 'attack_a.json'), 'w'), indent=1)
