"""Part A: the ten published dip rules, alone and together. PRIMARY = ANY10-M. python -X utf8 run_a.py"""
from core import *


def slide(day_usd, on, n=5000, seed=1, lo='2021-01-01', hi='2026-12-31', days_=None):
    """The signal calendar slid to a random date (wraps): how often does a slid one earn at least as much per held day?"""
    m = (days_ >= np.datetime64(lo)) & (days_ <= np.datetime64(hi)); x, o = day_usd[m], on[m].astype(bool)
    rng = np.random.default_rng(seed); real = x[o].mean(); k = rng.integers(10, len(x) - 10, n)
    f = np.array([x[np.roll(o, s)].mean() for s in k]); return dict(real=round(real, 2), slid=round(f.mean(), 2), p=round((1 + (f >= real).sum()) / (n + 1), 4))


def book(sym, d, start=199):
    F = rules(d); P = {k: hold(*v) for k, v in F.items()}; M = np.array(list(P.values())); return P, M.sum(0)


if __name__ == '__main__':
    R = {'versions': 0}; sym = 'NQ'; d = daily(sym); P, cnt = book(sym, d); n = len(d)
    every = np.ones(n, int); every[:199] = 0
    ALL = {fm: price(legs(sym, d, np.ones(n, int), fm), sym) for fm in 'MD'}          # every day long, the yardstick
    dd = d.day.to_numpy()[1:].astype('datetime64[D]')
    U = {fm: ALL[fm].usd.to_numpy() for fm in 'MD'}
    assert all(len(U[f]) == n - 1 for f in 'MD')
    sel = {}                                                                          # name -> position vector
    sel['ANY10'] = (cnt >= 1).astype(int)
    for k in range(2, 11): sel[f'{k} of 10'] = (cnt >= k).astype(int)
    for k, v in P.items(): sel[k] = v
    for x in (5, 15, 20): sel[f'RSI2<{x}'] = hold(*rules(d, rsi=x)['RSI2'])
    for x in (.1, .15, .25, .3): sel[f'IBS<{x}'] = hold(*rules(d, ibs=x)['IBS'])
    for x in (5, 6, 8, 10): sel[f'D7={x}'] = hold(*rules(d, d7=x)['D7'])
    out = {}
    for nm, pos in sel.items():
        for fm in 'MD':
            f = price(legs(sym, d, pos, fm), sym)
            if len(f) < 5: continue
            w = price(legs(sym, d, pos, fm), sym, 'worst'); R['versions'] += 1
            out[f'{nm}-{fm}'] = dict(mid=table(f, sym), worst=table(w, sym), slide=slide(U[fm], pos[:-1], days_=dd),
                                     slide_2125=slide(U[fm], pos[:-1], hi='2025-12-31', days_=dd))
            if nm == 'ANY10': f.to_csv(os.path.join(HERE, f'raw_ANY10_{fm}.csv'), index=False)
        h = held(sym, d, pos); R['versions'] += 1
        if len(h) >= 5: out[f'{nm}-H'] = dict(mid=table(h, sym), days=round(h.ndays.mean(), 1))
    for fm in 'MD': out[f'ALWAYS LONG-{fm}'] = dict(mid=table(ALL[fm], sym), worst=table(price(legs(sym, d, np.ones(n, int), fm), sym, 'worst'), sym))
    R['A'] = out
    json.dump(R, open(os.path.join(HERE, 'results_a.json'), 'w'), indent=0, default=str)
    c = lambda s: f"{s.get('net', 0):+7,} pf {s.get('pf')}" if s.get('n') else '      -'
    print('versions', R['versions']); print(f"{'':14} wk  win  2021-25          2026H1          2026H2           all $/mo  dd  | worst fills 21-25 | slide real/slid/p")
    for k, v in out.items():
        m = v['mid']; w = v.get('worst', {}).get('2021-25', {}); s = v.get('slide', {})
        print(f"{k:14} {m['all'].get('wk')} {m['all'].get('win')} {c(m['2021-25'])} | {c(m['2026H1'])} | {c(m['2026H2'])} | {m['all'].get('mo')} {m['all'].get('dd')} | {w.get('net')} | {s.get('real')} {s.get('slid')} {s.get('p')} | 21-25 p {v.get('slide_2125', {}).get('p')}")
    p = out['ANY10-M']['mid']; print('\nPRIMARY by span'); [print(k, v) for k, v in p.items()]; print('ALWAYS LONG-M'); [print(k, v) for k, v in out['ALWAYS LONG-M']['mid'].items()]
