"""Addendum 2: how solid are the two that made money everywhere (CR, T30c)? -> solid.json"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, pandas as pd, engine as G, book as K
M = K.M; R = {}; short = lambda t: {s: (v['net'], v['pf']) for s, v in G.summary(M, t, G.usd(t)).items() if s in ('2021-25', '26H1', '26H2')} | {'drop': G.summary(M, t, G.usd(t))['all']['drop']}
h, l, o = M.H.max(1), M.L.min(1), M.O[:, 0]; keep = M.stretch
print('Crabel: stretch multiple x sessions')
for f in (.5, .75, 1, 1.25, 1.5):
    for n in (5, 10, 20): M.stretch = f * G.past_mean(np.minimum(h - o, o - l), n); R[f'CR x{f} {n}d'] = q = short(G.cr_rule(M)); print(f'  x{f:<5}{n:3}d', q)
M.stretch = keep; print('Ranges')
for c in (False, True):
    for m in (10, 15, 20, 30, 45, 60): R[f"T{m}{'c' if c else 's'}"] = q = short(G.t_rule(M, m, c)); print(f"  {m:3} min {'close outside' if c else 'order at edge'}", q)
# second coders
t = G.cr_rule(M); a = pd.read_csv(os.path.join(G.ROOT, 'research/discretion/d-native/trades/ORB-C_native.csv.gz')); mine = {(int(M.t[k, j]), d): e for k, j, d, e in zip(t.k, t.j, t.d, t.e)}
hit = [(x, s) in mine for x, s in zip(a.entry_t, a.side)]; dif = [abs(mine[(x, s)] + s * .25 - e) for x, s, e in zip(a.entry_t, a.side, a.entry) if (x, s) in mine]; R['CR_vs_dnative'] = dict(theirs=len(a), mine=len(t), same_bar_and_side=int(sum(hit)), entry_diff_max=max(dif), entry_diff_median=float(np.median(dif))); print(R['CR_vs_dnative'])
def slow(k):
    hi, lo = max(M.H[k, i] for i in range(6)) , min(M.L[k, i] for i in range(6))
    for j in range(6, 66):
        d = 1 if M.C[k, j] > hi else -1 if M.C[k, j] < lo else 0
        if d:
            e, s = M.O[k, j + 1], (lo - .25 if d > 0 else hi + .25)
            for i in range(j + 1, 77):
                if (M.L[k, i] <= s if d > 0 else M.H[k, i] >= s): return d * ((min(M.O[k, i], s) if d > 0 else max(M.O[k, i], s)) - e if i > j + 1 else s - e)
            return d * (M.O[k, 77] - e)
u = G.t_rule(M, 30, True); f = dict(zip(u.k, (u.x - u.e) * u.d)); s = {k: v for k in range(len(M.days)) if (v := slow(k)) is not None}; R['T30c_slow_recount_same'] = bool(f.keys() == s.keys() and all(abs(f[k] - s[k]) < 1e-6 for k in s)); print('T30c slow recount the same:', R['T30c_slow_recount_same'], len(s))
mon = np.array([d[:7] for d in M.days])
for n, t in (('CR', t), ('T30c', u)):
    p = G.usd(t); d = G.day_sum(M, t, p); ms = pd.Series(d).groupby(mon).sum().sort_values(ascending=False); tt = lambda x: round(float(x.mean() / x.std(ddof=1) * len(x) ** .5), 2); a = G.in_span(M, '2021', '2025-12-31'); st = np.abs(t.e - t.s)
    R[n] = dict(long=round(float(p[t.d > 0].sum())), short=round(float(p[t.d < 0].sum())), t_2125=tt(d[a]), t_2026=tt(d[~a]), best_months={k: round(float(v)) for k, v in ms.head(5).items()}, without_best_3_months=round(float(d.sum() - ms.head(3).sum())), stop_usd_median_2125=round(float(np.median(st[a[t.k]]) * 2)), stop_usd_median_2026=round(float(np.median(st[~a[t.k]]) * 2)), biggest_loss=round(float(p.min()))); print(n, R[n])
A = K.noise(); B, _ = K.clash(A, K.saved('research/foundry/s-ibext/trades_main.csv')); a, b = B[B.r == 0], B[B.r == 1]; b0 = b.assign(usd=b.usd - b.usd.mean(), low=b.low)
R['noise_plus_first_hour'] = {s: dict(as_tested=K.ev([a, b], *q), first_hour_without_edge=K.ev([a, b0], *q), noise_alone=K.ev([A], *q)) for s, q in K.SP.items()}; print(json.dumps(R['noise_plus_first_hour'], indent=1))
# luck of the pick over EVERY version looked at tonight
import run as RUN
L = {n: t for n, t in G.versions(M).items()}
for m in (5, 15, 30, 60):
    L[f'late Z{m}'] = G.late(M, L[f'Z{m}'])
    for f in (.05, .075, .15, .20, .30, .50): L[f'Z{m} x{f}'] = G.z_rule(M, m, f)
for f in (.5, .75, 1, 1.25, 1.5):
    for n in (5, 10, 20):
        M.stretch = f * G.past_mean(np.minimum(h - o, o - l), n)
        if (f, n) != (1, 10): L[f'CR x{f} {n}d'] = G.cr_rule(M)
M.stretch = keep
for m in (10, 20, 45, 60): L[f'T{m}s'] = G.t_rule(M, m); L[f'T{m}c'] = G.t_rule(M, m, True)
X = np.stack([G.day_sum(M, t, G.usd(t)) for t in L.values()] + [np.mean([G.day_sum(M, L[f'T{m}{c}'], G.usd(L[f'T{m}{c}'])) for m in (10, 15, 20, 30, 45, 60) for c in 'sc'], 0)], 1); nm = list(L) + ['FAMILY']; a = G.in_span(M, '2021', '2025-12-31'); R['luck_over_everything'] = dict(versions=len(nm))
for s, Y in (('all', X), ('2021-25', X[a])):
    t, p = RUN.reality(Y); b = int(np.argmax(t)); R['luck_over_everything'][s] = dict(best=nm[b], t=round(float(t[b]), 2), p=round(p[b], 3)) | {n: (round(float(t[nm.index(n)]), 2), round(p[nm.index(n)], 3)) for n in ('CR', 'T30c', 'T30s', 'FAMILY')}
print(json.dumps(R['luck_over_everything']))
json.dump(R, open(os.path.join(HERE, 'solid.json'), 'w'), indent=1)
