"""Part B: published intraday fades at one contract, part C: where NQ gives a move back. python -X utf8 run_b.py"""
import importlib.util, multiprocessing
from concurrent.futures import ProcessPoolExecutor
from core import *


def mod(name, path):
    s = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


RV = mod('rv', 'research/foundry/revert/strats.py'); VW = mod('vw', 'research/foundry/s-vwap/strats.py'); AU = mod('au', 'research/foundry/auction/run.py')


def from_sig(sym, s):
    W = []
    for r in s.itertuples():
        i = at(sym, int(r.time))
        if i >= 0: W.append(walk(sym, i, int(r.side), float(r.stop), float(getattr(r, 'target', np.nan))))
    return W


def gap(sym, hi=.005, frac=1.):
    """Percent of the price really traded that day (unadjusted)."""
    B = bars(sym); D = days(sym); W = []
    for (d0, g0), (d1, g) in zip(D, D[1:]):
        if B['MOD'][g0[-1]] < 955: continue                       # yesterday was a half day
        pc, op = B['C'][g0[-1]], B['O'][g[0]]; x = op - pc; pct = abs(x) / (pc - B['off'][g0[-1]])
        if .001 <= pct < hi:
            s = -1 if x > 0 else 1; W.append(walk(sym, g[0], s, op - s * abs(x), op + s * frac * abs(x)))
    return W


def pdhl(sym, back=6, tgt='mid'):
    B = bars(sym); D = days(sym); W = []; Hh, L, C, M = B['H'], B['L'], B['C'], B['MOD']
    for (d0, g0), (d1, g) in zip(D, D[1:]):
        ph, pl = Hh[g0].max(), L[g0].min(); m = (ph + pl) / 2
        for s, lv in ((-1, ph), (1, pl)):
            brk = None; ext = -np.inf
            for i in g:
                if M[i] + 5 > 900: break
                e = Hh[i] if s < 0 else -L[i]; lev = lv if s < 0 else -lv; c = C[i] if s < 0 else -C[i]
                if brk is None:
                    if e < lev + TICK: continue
                    brk = i
                ext = max(ext, e)
                if i - brk >= back: break                         # stayed outside: accepted, no fade
                if c < lev:
                    stop = (ext + TICK) if s < 0 else -(ext + TICK); t = {'mid': m, 'far': pl if s < 0 else ph, 'none': np.nan}[tgt]
                    W.append(walk(sym, i + 1, s, stop, t)); break
    return W


def twins(sym, W, n=500, seed=3):
    """Same days, random side, random bar 09:35-15:00, same stop and target distances. Net at middle fills, whole sample and 2021-25."""
    B = bars(sym); W = [w for w in W if w]; rng = np.random.default_rng(seed); idx = dict((np.datetime64(d, 'D'), g) for d, g in days(sym)); A = np.zeros((n, 2))
    real = price(W, sym); r = [real.usd.sum(), real[real.day < np.datetime64('2026-01-01')].usd.sum()]
    for q in range(n):
        T = []
        for w in W:
            g = idx[B['DAY'][w[0]]]; g = g[(B['MOD'][g] >= 575) & (B['MOD'][g] < 900)]; i = int(rng.choice(g)); s = 1 if rng.random() < .5 else -1; e = B['O'][i]
            T.append(walk(sym, i, s, e - s * w[7], e + s * w[8]))
        f = price([t for t in T], sym); A[q] = f.usd.sum(), f[f.day < np.datetime64('2026-01-01')].usd.sum()
    return dict(p_all=round((1 + (A[:, 0] >= r[0]).sum()) / (n + 1), 3), p_2125=round((1 + (A[:, 1] >= r[1]).sum()) / (n + 1), 3), twin_all=round(A[:, 0].mean()), twin_2125=round(A[:, 1].mean()))


def blocks(sym):
    B = bars(sym); D = [(d, g) for d, g in days(sym) if len(g) == 78]; O, C = B['O'], B['C']; out = {}
    G = np.array([g for _, g in D]); dy = np.array([d for d, _ in D], 'datetime64[D]')
    def add(nm, a, b, date):                                       # a = move before, b = move after, usual size = mean |a| of the last 20 at the same slot
        u = pd.DataFrame(np.abs(a)).rolling(20).mean().shift(1).to_numpy(); z = np.abs(a) / u
        for s0, s1, lab in (('2021-01-01', '2025-12-31', '2021-25'), ('2026-01-01', '2026-06-30', '2026H1'), ('2026-07-01', '2026-12-31', '2026H2')):
            m = ((date >= np.datetime64(s0)) & (date <= np.datetime64(s1)))[:, None]
            for lo in (1., 2.):
                for sd, sl in ((1, 'up'), (-1, 'down')):
                    k = m & (z > lo) & (np.sign(a) == sd); x = -sd * b[k]; x = x[~np.isnan(x)]
                    out[f'{nm}|{lab}|>{lo:.0f}x|{sl}'] = (len(x), round(x.mean(), 2) if len(x) else None, round(x.mean() / (x.std(ddof=1) / len(x) ** .5), 1) if len(x) > 5 else None)
    for h in (1, 3, 6, 12, 24):
        k = 78 // h; mv = np.stack([C[G[:, (q + 1) * h - 1]] - O[G[:, q * h]] for q in range(k)], 1); add(f'{h * 5} min', mv[:, :-1], mv[:, 1:], dy)
    dd = daily(sym); dt = dd.day.to_numpy().astype('datetime64[D]'); o, c = dd.o.to_numpy(), dd.c.to_numpy(); v = lambda x: x[:, None]
    on = np.r_[np.nan, o[1:] - c[:-1]]; dm = c - o; nx = lambda x: np.r_[x[1:], np.nan]
    add('overnight -> day', v(on), v(dm), dt); add('day -> overnight', v(dm), v(nx(on)), dt); add('day -> next day', v(dm), v(nx(dm)), dt)
    cc = np.r_[np.nan, np.diff(c)]
    for q in (1, 2, 3, 5): add(f'{q} days -> next 24h', v(np.r_[[np.nan] * q, c[q:] - c[:-q]]), v(nx(cc)), dt)
    return out


def call(nm): return ONE(nm)


def main():
    R = {'versions': 0, 'B': {}}
    S = {'NQ': AU.sessions('NQ'), 'ES': AU.sessions('ES')}
    d80 = lambda s, va: from_sig(s, pd.DataFrame(AU.build(s, 'D80', va, S[s], AU.ROW_MAIN[s])))
    V = {'GAP': lambda s: gap(s), 'GAP<.35%': lambda s: gap(s, .0035), 'GAP<.75%': lambda s: gap(s, .0075), 'GAP<1%': lambda s: gap(s, .01), 'GAP any': lambda s: gap(s, 9),
         'GAPH': lambda s: gap(s, .005, .5), 'VWAP': lambda s: from_sig(s, RV.s1_vwap(s, 2.)), 'VWAP 1.5': lambda s: from_sig(s, RV.s1_vwap(s, 1.5)),
         'VWAP 2.5': lambda s: from_sig(s, RV.s1_vwap(s, 2.5)), 'VWAP 3': lambda s: from_sig(s, RV.s1_vwap(s, 3.)),
         'D80': lambda s: d80(s, .7), 'D80 60%': lambda s: d80(s, .6), 'D80 80%': lambda s: d80(s, .8),
         'ONHL': lambda s: from_sig(s, RV.s5_onfade(s, 60)), 'ONHL 30m': lambda s: from_sig(s, RV.s5_onfade(s, 30)), 'ONHL 90m': lambda s: from_sig(s, RV.s5_onfade(s, 90)),
         'PDHL': lambda s: pdhl(s), 'PDHL 3 bars': lambda s: pdhl(s, 3), 'PDHL 12 bars': lambda s: pdhl(s, 12), 'PDHL far': lambda s: pdhl(s, 6, 'far'), 'PDHL none': lambda s: pdhl(s, 6, 'none')}
    for k in (2., 1.5, 2.5):
        V['VWAPR' + ('' if k == 2 else f' {k}')] = lambda s, k=k: from_sig(s, VWR(s, k))
    ctx = {}
    def VWR(s, k):
        ctx.setdefault(s, VW.context(s)); return VW.v2_band_reentry(ctx[s], k)
    MAIN = ('GAP', 'GAPH', 'VWAP', 'VWAPR', 'D80', 'ONHL', 'PDHL')
    def one(nm):
        W = [w for w in V[nm]('NQ') if w]; f = price(W, 'NQ'); w8 = price(W, 'NQ', 'worst'); r = dict(mid=table(f, 'NQ'), worst=table(w8, 'NQ'))
        if nm in MAIN:
            f.to_csv(os.path.join(HERE, f'raw_{nm}.csv'), index=False); E = price([w for w in V[nm]('ES') if w], 'ES', ticks=(2, 1, 1)); r['es'] = stat(E, 'ES'); r['twins'] = twins('NQ', W)
            r['gross'] = {n: stat(f, 'NQ', a, z).get('gross_pts') for n, a, z in SPANS}
        return r
    global ONE; ONE = one; order = sorted(V, key=lambda k: k not in MAIN)
    with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context('fork')) as ex: got = dict(zip(order, ex.map(call, order)))
    for nm in V:
        r = R['B'][nm] = got[nm]; R['versions'] += 1
        m = r['mid']; g = lambda s: f"{m[s].get('net', 0):+7,} pf {m[s].get('pf')} gross {m[s].get('gross_pts')}"
        print(f"{nm:13} wk {m['all']['wk']} win {m['all']['win']} | {g('2021-25')} | {g('2026H1')} | {g('2026H2')} | dd {m['all']['dd']} | worst fills {r['worst']['all']['net']} | ES {r.get('es', {}).get('net')} | twins {r.get('twins')}")
    R['C'] = {s: blocks(s) for s in ('NQ', 'ES')}
    json.dump(R, open(os.path.join(HERE, 'results_b.json'), 'w'), indent=0, default=str); print('versions', R['versions'])


if __name__ == '__main__':
    main()
