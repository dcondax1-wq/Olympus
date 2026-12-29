"""The marks written in PLAN.md before any run, applied by code. Main reading, middle fills. Also: no signal may change when every later bar of its day is junk."""
from compare import *
from corrected import RU, books
if __name__ == '__main__':
    M = {x: run(signals(x), rule=x) for x in RU}; W = {x: run(signals(x), rule=x, fill='worst') for x in RU}; L = {x: run(signals(x), rule=x, late=1) for x in RU}; N = noise2(); nw = N.assign(usd=N.usd - 2. - np.where(N.why == 'STOP', 1., 0.)); nl = noise2(late=1)
    TA, TB = theirs('trades_B3.csv'), theirs('trades_N3.csv'); TH = {**{x: TA[TA.rule == x] for x in RU}, 'NOISE': TB[TB.rule == 'NOISE'], 'A': TA, 'B': TB, 'C': TA[TA.rule != 'OD']}
    pb = json.load(open(os.path.join(HERE, 'attack_b.json'))); g = lambda f, s: float(span(f, s).usd.sum()); three = ('2021-25', '26H1', '26H2'); O = {}
    for nm, f, w, l in [(x, M[x], W[x], L[x]) for x in RU] + [('NOISE', N, nw, nl)] + [(k, books(M, N)[k], books(W, nw)[k], books(L, nl)[k]) for k in 'ABC']:
        p = pb[nm if nm in pb else 'book ' + nm]['flip_p']['all']; gap = {s: g(f, s) / g(TH[nm], s) - 1 for s in ('2021-25', '2026')}
        m = {'within 10% of theirs': all(abs(v) <= .1 for v in gap.values()), 'all three periods > 0': all(g(f, s) > 0 for s in three), 'worst fills > 0': all(g(w, s) > 0 for s in three), 'one bar late > 0': all(g(l, s) > 0 for s in three), 'without 10 best > 0': f.usd.sum() - f.usd.nlargest(10).sum() > 0, 'coin flip p < 0.05': p < .05}
        v = 'BROKEN' if min(g(f, '2021-25'), g(f, '2026')) <= 0 or min(g(TH[nm], '2021-25'), g(TH[nm], '2026')) <= 0 else 'HOLDS' if all(m.values()) else 'WEAKER'
        O[nm] = dict(verdict=v, fails=[k for k, x in m.items() if not x], gap_pct={s: round(100 * x, 1) for s, x in gap.items()}, flip_p=p); print(nm, O[nm])
    S = sess(); r = np.random.default_rng(3); bad = n = 0
    for x in RU:
        sig = signals(x); keep = []
        for k, j, *_ in sig:
            s = S[k]; keep.append((s, [s[c].copy() for c in 'OHLC']))
            for c in 'OHLC': s[c] = s[c].copy(); s[c][j:] = s['O'][0] + r.normal(0, 400, 78 - j)
        new = {q[0]: q[1:] for q in signals(x)}; bad += sum(new.get(q[0]) != q[1:] for q in sig); n += len(sig)
        for s, a in keep:
            for c, v in zip('OHLC', a): s[c] = v
    O['look-ahead'] = dict(signals=n, changed=bad); print('look-ahead', O['look-ahead'])
    json.dump(O, open(os.path.join(HERE, 'verdict.json'), 'w'), indent=1)
