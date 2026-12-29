"""Overlap with the noise-area rule and the two-rule book (PREREG.md): python research/night1228/orb/book.py -> book.json, trades_*.csv"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'noise27')]
import numpy as np, pandas as pd, engine as G
import importlib.util
sp = importlib.util.spec_from_file_location('n27', os.path.join(HERE, '..', '..', 'noise27', 'run.py')); N = importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
M = G.market('NQ'); pos = {d: k for k, d in enumerate(M.days)}; ND = len(M.days)


def noise():
    W = G.S.run_na(N.P, B=M.B5); return pd.DataFrame([dict(k=w['k'], j=w['j'] + 1, d=w['dir'], jx=w['exit_j'], usd=N.pnl(w, 4, 2, 2., 1.9), low=w['mae'] * 2 - 3.4) for w in W])


def mine(t): return pd.DataFrame(dict(k=t.k, j=t.j, d=t.d, jx=t.jx, usd=G.usd(t), low=(t.mae - 1.) * 2 * t.w - 1.9 * t.w))


def saved(path):
    """Trades of an earlier lane, 1 MNQ, re-priced from 1 / 1 to 4 / 2 ticks."""
    t = pd.read_csv(os.path.join(G.ROOT, path)); f = lambda x: pd.to_datetime(x, unit='s', utc=True).dt.tz_convert('America/New_York'); a, b = f(t.entry_t), f(t.exit_t); c = lambda x: ((x.dt.hour * 60 + x.dt.minute - 570) // 5).to_numpy()
    pts = t.pts if 'pts' in t else (t.usd / t.qty + 1.9) / 2
    r = pd.DataFrame(dict(k=[pos.get(x, -1) for x in a.dt.date.astype(str)], j=c(a), d=t.side, jx=c(b), usd=(pts - .75 - np.where(t.reason.str.startswith('STOP'), .25, 0)) * 2 - 1.9, low=t.mae * 2 - 3.4 if 'mae' in t else 0.)); return r[r.k >= 0].reset_index(drop=True)


def clash(a, b):
    """Merge two rules in time order; an entry against an open position of the other rule is dropped."""
    a, b = a.assign(r=0), b.assign(r=1); keep = []; n = [0, 0]
    for k, g in pd.concat([a, b]).sort_values(['k', 'j', 'r']).groupby('k'):
        on = []
        for q in g.itertuples():
            if any(o.r != q.r and o.d != q.d and o.jx >= q.j for o in on): n[q.r] += 1; continue
            on.append(q); keep.append(q)
    return pd.DataFrame(keep).drop(columns='Index'), n


def curve(v, a='2021', z='2026-12-31'):
    s = G.in_span(M, a, z); x = v[s]; e = np.cumsum(x); m = np.array([d[:7] for d, q in zip(M.days, s) if q]); ms = np.array([x[m == u].sum() for u in sorted(set(m))])
    return dict(net=round(float(x.sum())), mo=round(float(x.sum() / (len(x) / 21))), drop=round(float((e - np.maximum.accumulate(np.r_[0, e])[1:]).min())), lose=f'{(ms < 0).sum()}/{len(ms)}')


def ev(sets, a, z):
    out = []
    for flat in (False, True):
        pl = 0
        for t in sets: pl = pl + G.pool(M, G.day_paths(M, list(zip(t.k, t.j, t.usd, t.low))), a, z, flat)
        out.append(G.evaluate(pl))
    return f"{out[0]['pas']} ({out[1]['pas']}) {out[0]['days']}d, fails {out[0]['fail']}"


SP = {'2021-25': ('2021', '2025-12-31'), '2026': ('2026', '2026-12-31'), 'all': ('2021', '2026-12-31')}


def main():
    A = noise(); da = np.bincount(A.k, weights=A.usd, minlength=ND); on = np.bincount(A.k, minlength=ND) > 0; V = {n: mine(t) for n, t in G.versions(M).items()}
    V['IBX*'] = saved('research/foundry/s-ibext/trades_main.csv'); V['OD*'] = saved('research/discretion/d-native/trades/OD-N_template.csv.gz'); R = {}
    for f, w in (('noise x1', 1), ('noise x2', 2)):
        A2 = A.assign(usd=A.usd * w, low=A.low * w); R[f] = {s: curve(da * w, *q) | dict(eval=ev([A2], *q)) for s, q in SP.items()}; print(f, R[f])
    print('noise trades on', on.sum(), 'of', ND, 'sessions')
    for n, t in V.items():
        d = np.bincount(t.k, weights=t.usd, minlength=ND); o = np.bincount(t.k, minlength=ND) > 0; first = t.drop_duplicates('k').set_index('k').d; fa = A.drop_duplicates('k').set_index('k').d; both = first.index.intersection(fa.index)
        B, drop = clash(A, t); db = np.bincount(B.k, weights=B.usd, minlength=ND); z = o & ~on; ls = o & (da < 0)
        R[n] = dict(days=int(o.sum()), shared=round(100 * (o & on).sum() / o.sum()), same_side=round(100 * float((first[both] == fa[both]).mean())), corr=round(float(np.corrcoef(da, d)[0, 1]), 2), corr_shared=round(float(np.corrcoef(da[o & on], d[o & on])[0, 1]), 2),
                    alone_days=int(z.sum()), alone_usd=round(float(d[z].sum())), noise_loses_usd=round(float(d[ls].sum())), dropped=drop, alone={s: curve(d, *q) | dict(eval=ev([t], *q)) for s, q in SP.items()},
                    book={s: curve(db, *q) | dict(eval=ev([B[B.r == 0], B[B.r == 1]], *q)) for s, q in SP.items()})
        q = R[n]; print(f"{n:5} days {q['days']:5} shared {q['shared']}% same side {q['same_side']}% corr {q['corr']} | on {q['alone_days']} days noise is out {q['alone_usd']:+,} | on noise's losing days {q['noise_loses_usd']:+,} | dropped {drop}")
        for w in ('alone', 'book'): print('      ', w, ' || '.join(f"{s}: {v['mo']:+}/mo drop {v['drop']:,} lose {v['lose']} pass {v['eval']}" for s, v in q[w].items()))
    json.dump(R, open(os.path.join(HERE, 'book.json'), 'w'), indent=1)
    hm = lambda j: f'{(570 + 5 * j) // 60:02d}:{(570 + 5 * j) % 60:02d}'
    for n in ('CR', 'T30c', 'Z5'):
        t = G.versions(M)[n]; pd.DataFrame(dict(day=[M.days[k] for k in t.k], time_in=[hm(j) for j in t.j], time_out=[hm(j) for j in t.jx], side=np.where(t.d > 0, 'long', 'short'), price_in=t.e + t.d, stop=t.s.round(2), price_out=t.x - t.d * np.where(t.stop, .5, .25), exit=np.where(t.stop, 'stop', '15:55'), usd=G.usd(t).round(2))).to_csv(os.path.join(HERE, f'trades_{n}.csv'), index=False)


if __name__ == '__main__': main()
