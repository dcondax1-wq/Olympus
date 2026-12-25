"""Turns the simulator's scratch output into statistics. python analyze.py <scratch/out> -> results.json (statistics only)."""
import sys, json, numpy as np
D = sys.argv[1]; NS = 7; SZ = [1, 2, 4, 5, 10, 20, 40]; Q = 240
rng = np.random.default_rng(1225); R = {}
def rd(x, w): return np.fromfile(f'{D}/{x}', 'f4').reshape(-1, w).astype('f8')
def r2(x): return None if x is None or not np.isfinite(x) else round(float(x), 3)
def boot(x, t, n=2000, b=1800):
    """moving-block bootstrap over time (30 min), mean, 95% range, two-sided p"""
    k = np.isfinite(x); x, t = x[k], t[k]; m = int(t.max() // 60) + 1; s = np.bincount((t // 60).astype(int), x, m); c = np.bincount((t // 60).astype(int), minlength=m)
    L = b // 60; st = rng.integers(0, m, (n, int(np.ceil(m / L)))); S = np.concatenate([[0], np.cumsum(np.tile(s, 2))]); C = np.concatenate([[0], np.cumsum(np.tile(c, 2))])
    z = (S[st + L] - S[st]).sum(1) / np.maximum(1, (C[st + L] - C[st]).sum(1)); mu = x.mean(); p = 2 * min((z <= 0).mean(), (z >= 0).mean())
    return dict(mean=r2(mu), lo=r2(np.percentile(z, 2.5)), hi=r2(np.percentile(z, 97.5)), p=round(max(p, 1 / n), 4), n=int(len(x)))
BANDS = [('Asia 18:00-02:00', 18, 26), ('London 02:00-08:00', 26, 32), ('08:00-09:30', 32, 33.5), ('09:30-10:00', 33.5, 34), ('10:00-12:00', 34, 36), ('12:00-16:00', 36, 40), ('16:00-17:00', 40, 41)]
def band(sec): h = 18 + sec / 3600; return np.select([(h >= a) & (h < b) for _, a, b in BANDS], range(len(BANDS)), -1)
for d in ('nq', 'mnq'):
    out = {}; g = rd(d + '.grid', 4 + 2 * NS); o = rd(d + '.open', 4); mid = (g[:, 0] + g[:, 1]) / 2; T = np.arange(len(g)) / 4; b = band(T); nm = len(o)
    szs = [0, 1, 2] if d == 'nq' else [0, 1, 3, 4, 5, 6]; name = lambda i: str(SZ[i]); cost = (g[:, 4:4 + NS] + g[:, 4 + NS:]) / 2
    # 1 market orders: every quarter second and at the entry instant (0.25 s after each minute)
    out['market_vs_mid_ticks'] = {'all day': {name(i): r2(np.nanmean(cost[:, i])) for i in szs}, **{B[0]: {name(i): r2(np.nanmean(cost[b == j, i])) for i in szs} for j, B in enumerate(BANDS)}}
    out['market_p95_ticks'] = {B[0]: {name(i): r2(np.nanpercentile(cost[b == j, i], 95)) for i in szs} for j, B in enumerate(BANDS)}
    out['spread_ticks_median'] = {B[0]: r2(np.nanmedian((g[:, 1] - g[:, 0])[b == j])) for j, B in enumerate(BANDS)}
    out['hourly_market_cost_ticks'] = {f'{(18 + h) % 24:02d}': {name(i): r2(np.nanmean(cost[h * 14400:(h + 1) * 14400, i])) for i in szs} for h in range(23) if (h + 1) * 14400 <= len(g) + 400}
    sec = (np.arange(len(g)) // 4) % 60; five = (np.arange(len(g)) // Q) % 5 == 0
    out['second_of_minute_cost_1'] = {'first 3 s': r2(np.nanmean(cost[sec < 3, 0])), 'first 3 s of a 5-minute bar': r2(np.nanmean(cost[(sec < 3) & five, 0])), 'rest': r2(np.nanmean(cost[sec >= 3, 0]))}
    # 2 delay vs "first trade of the minute + 1 tick"
    op = o[:, 0]; mi = np.arange(nm); dl = {}
    mm = mid[np.minimum(mi * Q, len(g) - 1)]; ld = np.nan_to_num(np.sign(np.r_[0, mm[1:] - mm[:-1]])); f5 = np.nan_to_num(np.r_[np.zeros(5), np.sign(mm[5:] - mm[:-5])])
    for lab, off in (('0.25', 1), ('0.75', 3), ('2.75', 11), ('5', 20), ('15', 60)):
        k = mi * Q + off; k = k[k < len(g)]; m = k // Q; ok = op[m] > 0
        by = mid[k] + g[k, 4] - op[m] - 1; se = op[m] - (mid[k] - g[k, 4 + NS]) - 1; both = np.r_[by[ok], se[ok]]; dirn = np.where(ld[m] > 0, by, np.where(ld[m] < 0, se, np.nan)); lon = ok & (b[k] == 1)
        fm = (m % 5 == 0) & ok; d5 = np.where(f5[m] > 0, by, np.where(f5[m] < 0, se, np.nan))
        dl[lab] = dict(mean=r2(np.nanmean(both)), sd=r2(np.nanstd(both)), p90=r2(np.nanpercentile(both, 90)), p10=r2(np.nanpercentile(both, 10)), london_mean=r2(np.nanmean(np.r_[by[lon], se[lon]])), london_sd=r2(np.nanstd(np.r_[by[lon], se[lon]])),
                       with_last_1m_bar=boot(dirn[ok], T[k][ok]), with_last_5m_bar_at_5m_open=boot(d5[fm], T[k][fm]))
    out['delay_vs_open_plus_1tick'] = dl
    # 3-5 limits
    L = rd(d + '.limits', 10 + NS); L = L[(L[:, 6] < T[-1] - 960) | (L[:, 0] == 1)]; near = L[L[:, 0] == 0]; lim = {}
    def tm(x, i): t = x[:, 10 + i]; return np.where(t < 0, np.inf, t)
    for off in (0, 1, 2, 4, 8, 20):
        x = near[near[:, 1] == off]; e = {}
        for i in szs:
            t = tm(x, i); f = np.isfinite(t); e[name(i)] = dict(filled_10s=r2((t <= 10).mean()), filled_60s=r2((t <= 60).mean()), filled_5m=r2((t <= 300).mean()), filled_15m=r2(f.mean()), wait_median_s=r2(np.median(t[f])) if f.any() else None, wait_p90_s=r2(np.percentile(t[f], 90)) if f.any() else None)
        e['ahead_median'] = r2(np.median(x[:, 7])); lim[str(off)] = e
    out['limit_fill'] = lim
    x = near[near[:, 1] == 0]; bb = band(x[:, 6]); out['limit_best_fill_60s_by_band'] = {B[0]: r2((tm(x[bb == j], 0) <= 60).mean()) for j, B in enumerate(BANDS)}
    def at(sec): return np.clip(np.ceil(np.nan_to_num(sec, posinf=0) * 4 + 1e-6).astype(int), 0, len(g) - 1)
    def ltm(x, i, to):  # cost vs mid at arrival, limit then market after `to` seconds
        sgn = np.where(x[:, 3] == 0, 1, -1); t = tm(x, i); k = at(x[:, 6] + to); mk = np.where(sgn > 0, mid[k] + g[k, 4 + i], mid[k] - g[k, 4 + NS + i]); fill = np.where(t <= to, x[:, 4], mk)
        k0 = at(x[:, 6] - 0.1); m0 = np.where(sgn > 0, g[k0, 4 + i], g[k0, 4 + NS + i]); return sgn * (fill - x[:, 5]), m0, t <= to
    lm = {}
    for off in (0, 2, 4, 8):
        x = near[near[:, 1] == off]; lm[str(off)] = {}
        for i in (szs if off == 0 else szs[:1]):
            z = {}
            for to in (10, 30, 60, 300):
                c, m0, f = ltm(x, i, to); s = boot(c - m0, x[:, 6]); z[str(to)] = dict(limit_then_market=r2(np.nanmean(c)), market=r2(np.nanmean(m0)), diff=s, filled=r2(f.mean()), missed_cost=r2(np.nanmean(c[~f])) if (~f).any() else None, worst_5pct=r2(np.nanpercentile(c, 95)))
            lm[str(off)][name(i)] = z
    out['limit_then_market'] = lm
    x = near[near[:, 1] == 0]; m = x[:, 2].astype(int); sgn = np.where(x[:, 3] == 0, 1, -1); w = {}
    for to in (10, 60, 300):
        c, m0, f = ltm(x, 0, to); k = ld[m] == sgn; w[str(to)] = dict(diff_with_1m_bar=boot((c - m0)[k], x[k, 6]), diff_against=boot((c - m0)[~k], x[~k, 6]), filled_with=r2(f[k].mean()), filled_against=r2(f[~k].mean()))
        big = np.nan_to_num(np.abs(np.r_[0, mm[1:] - mm[:-1]]))[m]; q = k & (big >= np.percentile(big, 80)); w[str(to)]['diff_with_big_1m_bar'] = boot((c - m0)[q], x[q, 6])
    out['limit_then_market_direction'] = w
    ma = {}
    for lab, ent in (('limit', None), ('market', 1)):
        t = tm(x, 0); f = np.isfinite(t); y = x[f]; tt = y[:, 6] + t[f]; sg = sgn[f]; px = y[:, 4]
        if ent: y = x; tt = x[:, 6]; sg = sgn; k0 = at(tt - 0.1); px = np.where(sg > 0, mid[k0] + g[k0, 4], mid[k0] - g[k0, 4 + NS])
        e = {}
        for h in (1, 5, 30, 60, 300):
            k = np.ceil((tt + h) * 4).astype(int); q = k < len(g); v = np.full(len(k), np.nan); v[q] = sg[q] * (mid[k[q]] - px[q]); e[f'{h}s'] = boot(v, tt)
        ma[lab + '_fill_then_mid'] = e
    out['after_fill_ticks'] = ma
    tg = L[L[:, 0] == 1]; tc = tg[:, 8] >= 0; z = tg[tc]; te = {}
    for i in szs:
        t = z[:, 10 + i]; te[name(i)] = dict(filled_of_touched=r2((t >= 0).mean()), within_1s=r2(((t >= 0) & (t - z[:, 8] <= 1)).mean()), within_60s=r2(((t >= 0) & (t - z[:, 8] <= 60)).mean()), before_trade_through=r2(((t >= 0) & ((z[:, 9] < 0) | (t < z[:, 9]))).mean()))
    out['target_limit'] = dict(n=int(len(tg)), touched=int(tc.sum()), touched_never_through=int((z[:, 9] < 0).sum()), by_size=te)
    # 6 stops
    s = rd(d + '.stops', 8 + NS); vm = (o[:, 1] - o[:, 2]); vm[o[:, 0] == 0] = np.nan; smin = np.clip((s[:, 4] // 60).astype(int), 0, nm - 1); srng = vm[smin]; thr = np.nanpercentile(vm, 95); st = {}
    def one(q, i): _, u = np.unique(np.round(s[q, 4], 3), return_index=True); v = s[q, 8 + i]; return dict(per_order=boot(v, s[q, 4]), per_trigger=boot(v[u], s[q, 4][u]), per_trigger_median=r2(np.median(v[u])))
    def desc(v, tt): v = np.asarray(v); q = np.isfinite(v); v = v[q]; return dict(mean=r2(v.mean()), median=r2(np.median(v)), p90=r2(np.percentile(v, 90)), p99=r2(np.percentile(v, 99)), max=r2(v.max()), n=int(len(v)), triggers=int(len(np.unique(np.round(tt[q], 3))))) if len(v) else None
    for j, lt in enumerate(('0ms', '5ms', '50ms', '250ms')):
        q = s[:, 6] == j; e = {'all': {name(i): desc(s[q, 8 + i], s[q, 4]) for i in szs}}
        e['headline'] = {name(i): one(q, i) for i in szs}; e['headline swing stop'] = {name(i): one(q & (s[:, 0] == 1), i) for i in szs}
        fast = q & (srng >= thr); e['fastest 5% of minutes'] = {name(i): desc(s[fast, 8 + i], s[fast, 4]) for i in szs}; e['other minutes'] = {name(i): desc(s[q & ~(srng >= thr), 8 + i], s[q & ~(srng >= thr), 4]) for i in szs}
        for kd, kn in ((1, '1 tick beyond 30-min high/low'), (32, '8 pt'), (80, '20 pt'), (160, '40 pt')): e[kn] = {name(i): desc(s[q & (s[:, 0] == kd), 8 + i], s[q & (s[:, 0] == kd), 4]) for i in szs[:1] + szs[-3:]}
        if j <= 1: sb = band(s[:, 4]); e['by band'] = {B[0]: {name(i): desc(s[q & (sb == n), 8 + i], s[q & (sb == n), 4]) for i in szs} for n, B in enumerate(BANDS)}
        st[lt] = e
    out['stops'] = st; bad = np.isnan(g[:, 0]); out['no_two_sided_book_seconds'] = {B[0]: r2(bad[b == j].sum() / 4) for j, B in enumerate(BANDS)}; out['fast_minute_range_pts'] = r2(thr / 4); out['median_minute_range_pts'] = r2(np.nanmedian(vm) / 4)
    # 9 worst clock slots (15 min), as names only
    q15 = np.arange(len(g)) // 3600; a = {int(z): np.nanmean(cost[q15 == z, 4 if d == 'mnq' else 0]) for z in np.unique(q15)}; w = sorted(a, key=a.get); lab = lambda z: f'{(18 + z // 4) % 24:02d}:{z % 4 * 15:02d}'
    out['worst_15min'] = [(lab(z), r2(a[z])) for z in w[::-1][:8]]; out['best_15min'] = [(lab(z), r2(a[z])) for z in w[:8]]
    R[d] = out
json.dump(R, open(sys.argv[2] if len(sys.argv) > 2 else 'results.json', 'w'), indent=1)
