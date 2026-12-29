"""Lane meanrev, shared engine (paper research). Rules: PREREG.md. 5m bars, 1 micro, gross points first, costs priced after."""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'tools', 'quant'), os.path.join(ROOT, 'tools')]
import harness as H
TICK, COMM = .25, 1.90
PV = {'NQ': 2., 'ES': 5.}
FILLS = {'mid': (4, 2, 1), 'worst': (8, 4, 1)}                  # ticks worse: entry, stop, other exit
SPANS = [('2021', '2021-01-01', '2021-12-31'), ('2022', '2022-01-01', '2022-12-31'), ('2023', '2023-01-01', '2023-12-31'),
         ('2024', '2024-01-01', '2024-12-31'), ('2025', '2025-01-01', '2025-12-31'), ('2021-25', '2021-01-01', '2025-12-31'),
         ('2026H1', '2026-01-01', '2026-06-30'), ('2026H2', '2026-07-01', '2026-12-31'), ('2026', '2026-01-01', '2026-12-31'),
         ('all', '2021-01-01', '2026-12-31')]
_C = {}


def bars(sym):
    if sym not in _C:
        b = H.load_bars(sym, '5m')
        day = b['day'].values.astype('datetime64[D]')
        r = json.load(open(os.path.join(ROOT, 'data', f'{sym}_rolls.json')))['rolls']
        t = b['t'].to_numpy(np.int64)
        off = np.zeros(len(t))
        for x in r:
            off[t < int(x['switch_t'])] += x['gap']               # adjusted price - off = the price traded that day
        _C[sym] = dict(T=t, O=b.open.to_numpy(float), H=b.high.to_numpy(float), L=b.low.to_numpy(float), C=b.close.to_numpy(float),
                       V=b.volume.to_numpy(float), MOD=b['mod'].to_numpy(), DAY=day, RTH=b['rth'].to_numpy(), off=off)
    return _C[sym]


def days(sym):
    """RTH sessions: list of (day, index array); a session needs its 09:30 bar and 12 bars."""
    k = 'days' + sym
    if k not in _C:
        B = bars(sym); pos = np.flatnonzero(B['RTH']); d = B['DAY'][pos]
        cut = np.flatnonzero(d[1:] != d[:-1]) + 1
        _C[k] = [(B['DAY'][g[0]], g) for g in np.split(pos, cut) if len(g) >= 12 and B['MOD'][g[0]] == 570]
    return _C[k]


def walk(sym, i, side, stop=np.nan, target=np.nan, end_mod=955):
    """Enter at the open of bar i, out at stop / target / the 15:55 open of that trading day (else its last bar). Gross points."""
    B = bars(sym); O, Hh, L, C, D, M = (B[k] for k in ('O', 'H', 'L', 'C', 'DAY', 'MOD'))
    n = len(O); j = i; e = O[i]
    if (stop - e) * side >= 0 or (target - e) * side <= 0:
        return None                                              # nan compares False: no stop / no target is fine
    mae = 0.; X = (abs(stop - e), abs(target - e))
    while True:
        if j > i and M[j] >= end_mod and M[j] < 1080:
            return i, j, side, e, O[j], 'TIME', mae, *X
        lo = (L[j] - e) if side > 0 else (e - Hh[j])
        if (L[j] <= stop) if side > 0 else (Hh[j] >= stop):
            px = stop if j == i else (min(stop, O[j]) if side > 0 else max(stop, O[j]))
            return i, j, side, e, px, 'STOP', min(mae, (px - e) * side), *X
        mae = min(mae, lo)
        if (Hh[j] >= target + TICK) if side > 0 else (L[j] <= target - TICK):
            return i, j, side, e, target, 'TARGET', mae, *X
        if j + 1 >= n or D[j + 1] != D[i]:
            return i, j, side, e, C[j], 'LAST', mae, *X
        j += 1


def at(sym, t, slack=1800):
    """First bar at or after t, within slack seconds; -1 if none."""
    T = bars(sym)['T']; i = int(np.searchsorted(T, t))
    return i if i < len(T) - 1 and T[i] - t <= slack else -1


def price(W, sym, fill='mid', ticks=None):
    """[(walk tuple)] -> frame with $ on one micro."""
    ti, to, tx = ticks or FILLS[fill]; B = bars(sym); pv = PV[sym]
    r = [w for w in W if w]
    f = pd.DataFrame(r, columns=['i', 'j', 'side', 'entry', 'exit', 'why', 'mae', 'sd', 'td'])
    pts = (f.exit - f.entry) * f.side; slip = np.where(f.why == 'STOP', to, tx) + ti
    f['gross'] = pts; f['usd'] = (pts - slip * TICK) * pv - COMM
    f['low'] = np.minimum(f.usd, (f.mae - ti * TICK) * pv - COMM)
    f['day'] = B['DAY'][f.i.to_numpy(int)]
    return f.sort_values('i').reset_index(drop=True)


def sessions_in(sym, a, z):
    d = np.array([x for x, _ in days(sym)]); return int(((d >= np.datetime64(a)) & (d <= np.datetime64(z))).sum())


def stat(f, sym, a='2021-01-01', z='2026-12-31'):
    x = f[(f.day >= np.datetime64(a)) & (f.day <= np.datetime64(z))]; n = len(x); s = sessions_in(sym, a, z)
    if n == 0 or s == 0:
        return dict(n=n)
    u = x.usd.to_numpy(); e = np.cumsum(u); dd = (e - np.maximum.accumulate(np.r_[0., e])[1:]).min(); g = -u[u < 0].sum()
    m = x.groupby(x.day.astype('datetime64[ns]').dt.to_period('M')).usd.sum()
    return dict(n=n, wk=round(n / (s / 5), 2), win=round(100 * (u > 0).mean()), pf=round(u[u > 0].sum() / g, 2) if g else None,
                net=round(u.sum()), mo=round(u.sum() / (s / 21)), dd=round(dd), avg=round(u.mean(), 2), gross_pts=round(x.gross.mean(), 2),
                t=round(u.mean() / (u.std(ddof=1) / n ** .5), 2) if n > 2 else None, worst=round(u.min()), months=len(m), losing=int((m < 0).sum()))


def table(f, sym):
    return {n: stat(f, sym, a, z) for n, a, z in SPANS}


# ---------------------------------------------------------------- daily bars and the ten dip rules
def daily(sym):
    B = bars(sym); D = days(sym)
    d = pd.DataFrame({'day': [x for x, _ in D], 'o': [B['O'][g[0]] for _, g in D], 'h': [B['H'][g].max() for _, g in D],
                      'l': [B['L'][g].min() for _, g in D], 'c': [B['C'][g[-1]] for _, g in D], 'last': [g[-1] for _, g in D], 'first': [g[0] for _, g in D]})
    c = d.c
    def rsi(n):
        ch = c.diff(); u = ch.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); v = (-ch.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
        return pd.Series(np.where(v > 0, 100 - 100 / (1 + u / v.replace(0, np.nan)), 100.), index=c.index)
    d['s200'] = c.rolling(200).mean(); d['s5'] = c.rolling(5).mean(); d['rsi2'] = rsi(2); d['rsi4'] = rsi(4)
    sd = c.rolling(5).std(ddof=0); d['pb'] = (c - (d.s5 - sd)) / (2 * sd)
    d['ibs'] = (c - d.l) / (d.h - d.l).replace(0, np.nan)
    return d


def rules(d, rsi=10, ibs=.2, d7=7):
    c, r2 = d.c, d.rsi2; up = c > d.s200; F = {}
    F['RSI2'] = (up & (r2 < rsi), c > d.s5)
    F['IBS'] = (d.ibs < ibs, pd.Series(True, index=d.index))
    F['D7'] = (up & (c <= c.rolling(d7).min()), c >= c.rolling(d7).max())
    dn = (d.h < d.h.shift()) & (d.l < d.l.shift())
    F['HL3'] = (up & (c < d.s5) & dn & dn.shift(1, fill_value=False) & dn.shift(2, fill_value=False), c > d.s5)
    F['R3'] = (up & (r2 < r2.shift()) & (r2.shift() < r2.shift(2)) & (r2.shift(2) < r2.shift(3)) & (r2.shift(3) < 60) & (r2 < 10), r2 > 70)
    F['PB'] = (up & (d.pb < .2) & (d.pb.shift() < .2) & (d.pb.shift(2) < .2), d.pb > .8)
    F['MDD'] = (up & (c < d.s5) & ((c.diff() < 0).rolling(5).sum() >= 4), c > d.s5)
    F['RSI4'] = (up & (d.rsi4 < 25), d.rsi4 > 55)
    F['TPS'] = (up & (r2 < 25) & (r2.shift() < 25), r2 > 70)
    F['CUM'] = (up & (r2 + r2.shift() < 35), r2 > 65)
    return F


def hold(ent, ext):
    """1 = long from this close to the next. In at a setup close, out at the first later close whose exit shows; a fresh setup on that close re-enters."""
    ent, ext = ent.to_numpy(bool), ext.to_numpy(bool); p = np.zeros(len(ent), int); on = 0
    for i in range(len(ent)):
        if on and ext[i]:
            on = 0
        if not on and ent[i]:
            on = 1
        p[i] = on
    return p


def legs(sym, d, pos, form='M', late=0, side=1):
    """One trade per held day k -> k+1. M: 18:00 (first bar of the next trading day) to 15:55. D: 09:30 to 15:55."""
    B = bars(sym); W = []
    for k in np.flatnonzero(pos[:-1]):
        nd = np.datetime64(d.day.iat[k + 1], 'D')
        i = int(np.searchsorted(B['DAY'], nd)) if form == 'M' else int(d['first'].iat[k + 1])
        W.append(walk(sym, i + late, side))
    return W


def held(sym, d, pos, ti=4, tx=1):
    """Form H: close to close, several days, $ per position; one extra round trip each quarterly roll crossed."""
    B = bars(sym); pv = PV[sym]; r = []; k = 0; c = d.c.to_numpy(); n = len(d)
    while k < n - 1:
        if pos[k]:
            j = k + 1
            while j < n - 1 and pos[j]:
                j += 1
            i0, i1 = d['last'].iat[k], d['last'].iat[j]; rolls = len(np.unique(B['off'][i0:i1 + 1])) - 1
            g = c[j] - c[k]; u = (g - (ti + tx) * TICK * (1 + rolls)) * pv - COMM * (1 + rolls)
            r.append((d['last'].iat[k], i1, 1, c[k], c[j], 'TIME', B['L'][i0 + 1:i1 + 1].min() - c[k], g, u, 0., d.day.iat[k + 1], j - k)); k = j
        else:
            k += 1
    return pd.DataFrame(r, columns=['i', 'j', 'side', 'entry', 'exit', 'why', 'mae', 'gross', 'usd', 'low', 'day', 'ndays'])


# ---------------------------------------------------------------- the account
def dayseries(frames, sym='NQ', demean=False):
    """[(usd, low, trades)] for every session, open losses counted bar by bar over all trades of that day."""
    B = bars(sym); pv = PV[sym]; by = {}
    for f in frames:
        m = f.usd.mean() if demean else 0.
        for w in f.itertuples():
            by.setdefault(np.datetime64(w.day, 'D'), []).append((w, m))
    out = []
    for dday, _ in days(sym):
        L = by.get(dday)
        if not L:
            out.append((0., 0., 0)); continue
        a, z = min(w.i for w, _ in L), max(w.j for w, _ in L); eq = np.zeros(z - a + 2)
        for w, m in L:
            wp = (B['L'][w.i:w.j + 1] - w.entry) if w.side > 0 else (w.entry - B['H'][w.i:w.j + 1])
            op = np.maximum(wp * pv, w.mae * pv) - COMM - 2.
            eq[w.i - a:w.j + 1 - a] += np.minimum(op, 0.) if len(L) > 1 else op
            eq[w.j + 1 - a:] += w.usd - m
        tot = sum(w.usd - m for w, m in L); out.append((tot, min(eq.min(), tot, 0.), len(L)))
    return np.array(out)


ACCT = {'50K': dict(goal=3000, dd=2000, dll=1000), '25K': dict(goal=1500, dd=1000, dll=600)}


def evals(ds, acct='50K', N=5000, H_=252, seed=7):
    """Fresh Builder eval: pass %, fail %, median TRADING DAYS to pass. 5-day blocks, trailing floor at the close, stops at +$100."""
    A = ACCT[acct]; rng = np.random.default_rng(seed); n = len(ds)
    st = rng.integers(0, n - 5, (N, H_ // 5 + 1)); ix = (st[:, :, None] + np.arange(5)).reshape(N, -1)[:, :H_]
    u, lo = ds[:, 0][ix], ds[:, 1][ix]; stop = lo <= -A['dll']; u = np.where(stop, -A['dll'], u); lo = np.maximum(lo, -A['dll'])
    x = np.zeros(N); fl = np.full(N, -float(A['dd'])); st = np.zeros(N, int); t = np.zeros(N, int)
    for k in range(H_):
        live = st == 0; bad = live & (x + lo[:, k] <= fl); st[bad] = 2; live &= ~bad
        x = np.where(live, x + u[:, k], x); ok = live & (x >= A['goal']); st[ok] = 1; t[ok] = k + 1
        fl = np.where(live, np.minimum(100., np.maximum(fl, x - A['dd'])), fl)
    return dict(pas=round(100 * (st == 1).mean()), fail=round(100 * (st == 2).mean()), days=int(np.median(t[st == 1])) if (st == 1).any() else None)
