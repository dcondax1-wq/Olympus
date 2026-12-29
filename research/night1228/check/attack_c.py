"""Attack 5: fresh Builder 50K, my own account model. A day = its bars: closed trades plus the worst open price of every open trade, bar by bar."""
from sim import *
S = sess(); IX = {s['d']: k for k, s in enumerate(S)}
def days(f, keep=1., a='2021-12-01', z='2026-12-22'):
    """[(day result, lowest open equity, trades)]; keep = share of the average trade that is left (1 as tested, .5 half, 0 none)"""
    cut = (1 - keep) * f.usd.mean(); by = {k: g for k, g in f.groupby('k')}; out = []
    for k, s in enumerate(S):
        if not a <= s['d'] <= z: continue
        g = by.get(k)
        if g is None: out.append((0., 0., 0)); continue
        eq = np.zeros(79)
        for w in g.itertuples():
            j, x = int(w.j), int(w.x); u = w.usd - cut
            worst = ((s['L'][j:x + 1] - w.entry) if w.side > 0 else (w.entry - s['H'][j:x + 1])) * 2 - 2 - 1.9 - cut   # 4 ticks worse in, cost, at the bar's worst price
            if len(worst): worst[-1] = max(min(worst[-1], u), w.low - cut) if w.why != 'TIME' else min(u, 0.)
            eq[j:x + 1] += worst; eq[x + 1:] += u
        t = float((g.usd - cut).sum()); out.append((t, min(eq.min(), t, 0.), len(g)))
    return np.array(out)
def account(D, N=10000, H=252, seed=101, goal=3000., dd=2000., lock=100., day=1000., first=2600., B=5):
    r = np.random.default_rng(seed); n = len(D); i = (r.integers(0, n - B + 1, (N, H // B + 1))[:, :, None] + np.arange(B)).reshape(N, -1)[:, :H]
    U, L, T = D[i, 0], D[i, 1], D[i, 2]; soft = L <= -day; U, L = np.where(soft, -day, U), np.where(soft, -day, L)
    ev = np.full(N, -1); lost = np.full(N, -1); pay = np.full(N, -1); flost = np.zeros(N, bool)
    for p in range(N):                                                                 # one account at a time, plainly
        x, fl, stage, nd, best, t0 = 0., -dd, 0, 0, 0., None
        for t in range(H):
            if x + L[p, t] <= fl:
                if stage: flost[p] = True
                else: lost[p] = t
                break
            x += U[p, t]; fl = min(lock, max(fl, x - dd))
            if stage == 0:
                if x >= goal and T[p, t] > 0: ev[p] = t; x, fl, stage = 0., -dd, 1     # funded starts at $0 the next day
            else:
                if T[p, t] > 0:
                    nd += 1; t0 = t if t0 is None else t0
                best = max(best, U[p, t])
                if x >= first and nd >= 2 and t - t0 >= 2 and best <= .5 * x: pay[p] = t; break
    pc = lambda v: round(100 * float((v >= 0).mean()))
    return dict(passes=pc(ev), fails=pc(lost), days_to_pass=int(np.median(ev[ev >= 0]) + 1) if (ev >= 0).any() else None, first_payout=pc(pay), funded_lost_first=round(100 * float(flost.mean())))
POOL = {'2021-25': ('2021-12-01', '2025-12-31'), '2025-26': ('2025-01-01', '2026-12-22')}
def go(a): nm, f, kp, pl = a; return nm, kp, pl, account(days(f, kp, *POOL[pl]))
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    r = {x: run(signals(x, cal='full'), rule=x) for x in ('O5', 'IBX', 'OD')}; N_ = noise2(); BK = dict(A=book([r['O5'], r['IBX'], r['OD']]), B=book([r['O5'], r['IBX'], N_]), C=book([r['O5'], r['IBX']]), noise=N_, IBX=r['IBX'], P=book([r['IBX'], N_]))
    J = [(nm, f, kp, pl) for nm, f in BK.items() for kp in (1., .5, 0.) for pl in POOL]; OUT = {}
    with ProcessPoolExecutor(4, mp_context=mp.get_context('fork')) as ex:
        for nm, kp, pl, o in ex.map(go, J, chunksize=1): OUT[f'{nm} {pl} edge x{kp}'] = o; print(f'{nm:6}{pl:9} edge x{kp:<4}', o, flush=True)
    for nm in BK:
        for pl in POOL: d = days(BK[nm], 1., *POOL[pl]); OUT[f'{nm} {pl} days'] = dict(mean_day=round(d[:, 0].mean(), 1), sd_day=round(d[:, 0].std(), 1), worst_day=round(d[:, 0].min()), worst_open=round(d[:, 1].min()), days_open_below_1000=int((d[:, 1] <= -1000).sum())); print(nm, pl, OUT[f'{nm} {pl} days'])
    json.dump(OUT, open(os.path.join(HERE, 'attack_c.json'), 'w'), indent=1, default=float)
