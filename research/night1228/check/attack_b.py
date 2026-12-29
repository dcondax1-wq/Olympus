"""Attack 3 and 1-minute truth, news calendar, opposite sides at once."""
from compare import *
RU = ('O5', 'IBX', 'OD'); S = sess(); OUT = {}; FULL = [k for k, s in enumerate(S) if s['full']]; rng = np.random.default_rng(11); N = 1000
M = {x: run(signals(x), rule=x) for x in RU}; NZ = noise2(); MT = {'O5': None, 'IBX': 2., 'OD': 2.}; WIN = {'O5': (3, 66), 'IBX': (3, 66), 'OD': (3, 66)}
SPN = ('2021-25', '26H1', '26H2', '2026', 'all'); inn = lambda d: np.array([[SP[s][0] <= x <= SP[s][1] for x in d] for s in SPN])
def one(k, j, sd, dist, tm, gross=False):
    s = S[k]; x, px, why, w = walk(s, j, sd, dist, tm); g = (px - s['O'][j]) * sd
    return g if gross else (g - (4 + {'STOP': 2, 'TIME': 1, 'TARGET': 0}[why]) * TICK) * 2 - 1.9
def part(x):
    f = M[x]; mk = inn(f.d); real = mk @ f.usd.to_numpy(); r = np.random.default_rng(5 + RU.index(x)); K, J, D = f.k.to_numpy(), f.j.to_numpy(), f.dist.to_numpy()
    lo = np.array([one(k, j, 1, d, MT[x]) for k, j, d in zip(K, J, D)]); sh = np.array([one(k, j, -1, d, MT[x]) for k, j, d in zip(K, J, D)])
    flip = np.where(r.random((N, len(f))) < .5, lo, sh) @ mk.T; a, z = WIN[x]; grid = np.array([[[one(k, j, s, d, MT[x]) for s in (1, -1)] for j in range(a, z)] for k, d in zip(K, D)])
    rt = np.zeros((N, len(f)))
    for i in range(N): rt[i] = grid[np.arange(len(f)), r.integers(0, z - a, len(f)), r.integers(0, 2, len(f))]
    tw = rt @ mk.T; sd = f.side.to_numpy()
    al = lo @ mk.T, sh @ mk.T; sf = {}
    pos = {k: i for i, k in enumerate(FULL)}
    for n in range(1, 21):
        g = [(one(FULL[pos[k] + n], j, s, d, MT[x], True) * 2, S[k]['d']) for k, j, s, d in zip(K, J, sd, D) if pos[k] + n < len(FULL)]; sf[n] = round(sum(v for v, _ in g))
    o = dict(real={s: round(v) for s, v in zip(SPN, real)}, gross=round(f.gross.sum() * 2), flip_p={s: round(float((flip[:, i] >= real[i]).mean()), 3) for i, s in enumerate(SPN)}, flip_mean=round(flip[:, 4].mean()), random_p={s: round(float((tw[:, i] >= real[i]).mean()), 3) for i, s in enumerate(SPN)}, random_mean=round(tw[:, 4].mean()),
             always_long={s: round(v) for s, v in zip(SPN, al[0])}, always_short={s: round(v) for s, v in zip(SPN, al[1])}, longs=int((sd > 0).sum()), long_usd=round(f.usd[sd > 0].sum()), short_usd=round(f.usd[sd < 0].sum()), shifted_gross=sf, shifted_mean=round(np.mean(list(sf.values()))))
    return x, o, flip, tw
def part_noise(x):
    f = NZ; mk = inn(f.d); real = mk @ f.usd.to_numpy(); r = np.random.default_rng(9); cost = f.gross.to_numpy() * 2 - f.usd.to_numpy(); g = f.gross.to_numpy() * 2; sd = f.side.to_numpy(); hold = (f.x - f.j).to_numpy(); K, D = f.k.to_numpy(), f.dist.to_numpy()
    flip = (np.where(r.random((N, len(f))) < .5, 1, -1) * g - cost) @ mk.T
    def go(k, j, s, d, h):                                                             # same first stop, same time held
        q = S[k]; e = q['O'][j]; z = min(77, j + max(h, 0)); bad = (q['L'][j:max(z, j + 1)] - e) if s > 0 else (e - q['H'][j:max(z, j + 1)])
        hit = np.flatnonzero(bad <= -d); return (-d if len(hit) else (q['O'][z] - e) * s if z > j else (q['C'][j] - e) * s) * 2
    grid = np.array([[[go(k, j, s, d, h) for s in (1, -1)] for j in range(6, 67)] for k, d, h in zip(K, D, hold)]); tw = np.stack([grid[np.arange(len(f)), r.integers(0, 61, len(f)), r.integers(0, 2, len(f))] - cost for _ in range(N)]) @ mk.T
    pos = {k: i for i, k in enumerate(FULL)}; sf = {n: round(sum(go(FULL[pos[k] + n], j, s, d, h) for k, j, s, d, h in zip(K, f.j, sd, D, hold) if pos[k] + n < len(FULL))) for n in range(1, 21)}
    return x, dict(real={s: round(v) for s, v in zip(SPN, real)}, gross=round(g.sum()), flip_p={s: round(float((flip[:, i] >= real[i]).mean()), 3) for i, s in enumerate(SPN)}, flip_mean=round(flip[:, 4].mean()), random_p={s: round(float((tw[:, i] >= real[i]).mean()), 3) for i, s in enumerate(SPN)}, random_mean=round(tw[:, 4].mean()), longs=int((sd > 0).sum()), long_usd=round(f.usd[sd > 0].sum()), short_usd=round(f.usd[sd < 0].sum()), shifted_gross=sf, shifted_mean=round(np.mean(list(sf.values())))), flip, tw
def job(x): return part_noise(x) if x == 'NOISE' else part(x)
def minute():
    m = load('NQ', '1m'); m = m[(m.m >= 570) & (m.m < 960)]; by = {d: g for d, g in m.groupby('d')}; R = {}
    for x in RU:
        f = M[x][M[x].d >= '2026']; T = []
        for w in f.itertuples():
            g = by.get(w.d); i0 = None if g is None else np.searchsorted(g.time.to_numpy(), w.t_in)
            if g is None or len(g) < 385 or g.time.iloc[i0] != w.t_in: T.append((w.d, w.usd, np.nan, w.why, 'no 1m')); continue
            O, H, L, tm = g.open.to_numpy(float), g.high.to_numpy(float), g.low.to_numpy(float), g.m.to_numpy(); e = O[i0]; stp = e - w.side * w.dist; tg = None if MT[x] is None else e + w.side * MT[x] * w.dist; px = None; end = np.searchsorted(tm, 955)
            for i in range(i0, end):
                b, u = (L[i], H[i]) if w.side > 0 else (H[i], L[i])
                if (b - stp) * w.side <= 0: px, why = (stp if i == i0 or (O[i] - stp) * w.side >= 0 else O[i]), 'STOP'; break
                if tg is not None and (u - tg) * w.side >= TICK: px, why = tg, 'TARGET'; break
            if px is None: px, why = O[end], 'TIME'
            T.append((w.d, w.usd, ((px - e) * w.side - (4 + {'STOP': 2, 'TIME': 1, 'TARGET': 0}[why]) * TICK) * 2 - 1.9, w.why, why))
        t = pd.DataFrame(T, columns=['d', 'm5', 'm1', 'w5', 'w1']); k = t.dropna(); R[x] = dict(trades=len(t), with_1m=len(k), five_minute=round(k.m5.sum()), one_minute=round(k.m1.sum()), h1=[round(k[k.d < '2026-07'].m5.sum()), round(k[k.d < '2026-07'].m1.sum())], h2=[round(k[k.d >= '2026-07'].m5.sum()), round(k[k.d >= '2026-07'].m1.sum())], other_exit=int((k.w5 != k.w1).sum()), without_1m=round(t[t.m1.isna()].m5.sum()))
    return R
def calendar():
    E = [e for e in csv.DictReader(open(os.path.join(ROOT, 'data', 'news', 'events.csv'))) if e['impact'] == 'high']; fed, hi = news('fed'), news('high'); D = {s['d'] for s in S}; o = {}
    for q in ('2022', '2023', '2024', '2025', '2026-01 2026-02 2026-03 2026-04 2026-05 2026-06', '2026-07 2026-08 2026-09', '2026-10 2026-11 2026-12'):
        c = lambda z: sum(1 for d in z & D if any(d.startswith(p) for p in q.split())); days_ = c(D); o[q[:7] + ('..' + q[-2:] if ' ' in q else '')] = dict(sessions=days_, fed_cpi_jobs=c(fed), all_high=c(hi), pct=[round(100 * c(fed) / days_), round(100 * c(hi) / days_)])
    f = run(signals('IBX', cal='fed'), rule='IBX'); n = run(signals('IBX', cal='none') if 0 else signals('IBX', cal='high'), rule='IBX'); gone = f[~f.t_in.isin(n.t_in)]
    from collections import Counter
    return dict(by_period=o, dropped_by_all_high=[(a, round(b)) for a, b in zip(gone.d, gone.usd)], extra_event_names=Counter(e['event'].split('(')[0].strip()[:32] for e in E if e['date'] in hi - fed).most_common(12))
def overlap():
    o = {}; t = dict(M, NOISE=NZ)
    for a, b in (('O5', 'IBX'), ('O5', 'OD'), ('IBX', 'OD'), ('O5', 'NOISE'), ('IBX', 'NOISE'), ('OD', 'NOISE')):
        m = t[a].merge(t[b], on='d', suffixes=('', '_b')); q = m[(m.t_in <= m.t_out_b) & (m.t_in_b <= m.t_out)]; strict = q[(q.t_in < q.t_out_b) & (q.t_in_b < q.t_out)]; op = strict[strict.side != strict.side_b]; ed = q[(q.side != q.side_b)]
        o[f'{a}+{b}'] = dict(same_day=len(m), open_together=len(strict), opposite=len(op), opposite_touching_same_bar=len(ed), when=[(d, r) for d, r in zip(ed.d, ed.t_in)][:5])
    al = pd.concat([M[x] for x in RU]); mx = [max(sum(1 for r in g.itertuples() if r.t_in <= t0 < r.t_out) for t0 in g.t_in) for _, g in al.groupby('d')]
    o['most MNQ open at once, book A (days)'] = {int(k): int(v) for k, v in pd.Series(mx).value_counts().items()}; return o
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    with ProcessPoolExecutor(4, mp_context=mp.get_context('fork')) as ex: P = list(ex.map(job, RU + ('NOISE',)))
    for x, o, _, _ in P: OUT[x] = o; print('\n' + x); [print('  ', k, v) for k, v in o.items()]
    for nm, rs in (('book A', (0, 1, 2)), ('book B', (0, 1, 3)), ('book C', (0, 1))):
        real = sum(np.array(list(P[i][1]['real'].values())) for i in rs); F, R = sum(P[i][2] for i in rs), sum(P[i][3] for i in rs)
        OUT[nm] = dict(real=[int(v) for v in real], flip_p={s: round(float((F[:, i] >= real[i]).mean()), 3) for i, s in enumerate(SPN)}, random_p={s: round(float((R[:, i] >= real[i]).mean()), 3) for i, s in enumerate(SPN)}, shifted_mean=sum(P[i][1]['shifted_mean'] for i in rs)); print('\n' + nm, OUT[nm])
    OUT['minute'] = minute(); print('\n1-minute', *OUT['minute'].items(), sep='\n  '); OUT['calendar'] = calendar(); print('\ncalendar', *OUT['calendar']['by_period'].items(), OUT['calendar']['dropped_by_all_high'], OUT['calendar']['extra_event_names'], sep='\n  '); OUT['overlap'] = overlap(); print('\noverlap', *OUT['overlap'].items(), sep='\n  ')
    json.dump(OUT, open(os.path.join(HERE, 'attack_b.json'), 'w'), indent=1, default=str)
