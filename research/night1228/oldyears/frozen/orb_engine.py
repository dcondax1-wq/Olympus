"""Lane orb, night of 2026-12-28: published opening-range rules on [session, bar] matrices. Rules are fixed in PREREG.md. Paper research only, no orders."""
import os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import div_search as S
T = .25
INST = {'NQ': (2.0, 1.9), 'ES': (5.0, 1.9)}
SPANS = [('2021', '2021-01-01', '2021-12-31'), ('2022', '2022-01-01', '2022-12-31'), ('2023', '2023-01-01', '2023-12-31'), ('2024', '2024-01-01', '2024-12-31'), ('2025', '2025-01-01', '2025-12-31'),
         ('2021-25', '2021-01-01', '2025-12-31'), ('26H1', '2026-01-01', '2026-06-30'), ('26H2', '2026-07-01', '2026-12-31'), ('2026', '2026-01-01', '2026-12-31'), ('all', '2000-01-01', '2100-01-01')]
SEAM = '2026-10-16'


def bars5(sym):
    """The same session matrices noise27 uses (full 78-bar sessions; early closes only count as a previous close)."""
    if sym == 'NQ': return S.D()
    rd = pd.read_csv
    S.pd.read_csv = lambda p, *a, **k: rd(p.replace('NQ_5m', 'ES_5m') if isinstance(p, str) else p, *a, **k)
    try: return S.Days()
    finally: S.pd.read_csv = rd


def past_mean(x, n):
    """Average of the n sessions BEFORE each session."""
    out = np.full(len(x), np.nan)
    for k in range(n, len(x)): out[k] = x[k - n:k].mean()
    return out


def market(sym):
    """5-minute bars + everything known before the open (ATR14, stretch10, narrow-range flags) and the range volumes."""
    B = bars5(sym); M = types.SimpleNamespace(sym=sym, step=5, days=B.days, O=B.O, H=B.H, L=B.L, C=B.C, V=B.V, B5=B, t=B.t)
    h, l, pc = B.H.max(1), B.L.min(1), B.PC
    tr = np.maximum(h, np.where(np.isfinite(pc), pc, h)) - np.minimum(l, np.where(np.isfinite(pc), pc, l))
    M.atr = past_mean(tr, 14); o = B.O[:, 0]; M.stretch = past_mean(np.minimum(h - o, o - l), 10)
    r = h - l; n = len(r); M.nr4 = np.zeros(n, bool); M.nr7 = np.zeros(n, bool); M.idnr4 = np.zeros(n, bool)
    for k in range(8, n):                                              # all about the session BEFORE k
        p = k - 1; M.nr4[k] = r[p] < r[p - 3:p].min(); M.nr7[k] = r[p] < r[p - 6:p].min()
        M.idnr4[k] = M.nr4[k] and h[p] <= h[p - 1] and l[p] >= l[p - 1]
    post = [k for k, d in enumerate(B.days) if d > SEAM][:14]; M.rv = {}
    for m in (5, 15, 30, 60):
        v = B.V[:, :m // 5].sum(1); q = v / past_mean(v, 14); q[post] = np.nan; M.rv[m] = q
    return M


def market_1m(M):
    """The same sessions on 1-minute bars where they exist (NQ from 2025-12-29); everything known before the open comes from the 5-minute file."""
    d = pd.read_csv(os.path.join(ROOT, 'data', f'{M.sym}_1m.csv')); et = pd.to_datetime(d.time, unit='s', utc=True).dt.tz_convert('America/New_York')
    mod = (et.dt.hour * 60 + et.dt.minute).to_numpy(); day = et.dt.date.astype(str).to_numpy(); r = (mod >= 570) & (mod < 960); d = d[r]; day = day[r]
    pos = {x: k for k, x in enumerate(M.days)}; g = pd.Series(np.arange(len(d))).groupby(day).groups; ks, rows = [], []
    for x, ix in g.items():
        if len(ix) == 390 and x in pos: ks.append(pos[x]); rows.append(np.sort(np.asarray(ix)))
    ks = np.array(ks); ix = np.array(rows); A = [d[c].to_numpy(float)[ix] for c in ('open', 'high', 'low', 'close')]
    m = types.SimpleNamespace(sym=M.sym, step=1, days=[M.days[k] for k in ks], O=A[0], H=A[1], L=A[2], C=A[3])
    for a in ('atr', 'stretch', 'nr4', 'nr7', 'idnr4'): setattr(m, a, getattr(M, a)[ks])
    m.rv = {q: v[ks] for q, v in M.rv.items()}
    return m


# ------------------------------------------------------------------------------------------------ exits
def outs(M, k, j, d, e, s, fillbar):
    """Exit of many trades at once. e = fill before slippage, s = stop (nan = none). fillbar: 'all' = the entry bar counts in full (market entries),
    'worst' / 'best' = an order filled inside bar j: worst counts any touch of the stop in that bar, best only a certain one."""
    k, j, d = np.asarray(k), np.asarray(j), np.asarray(d); e, s = np.asarray(e, float), np.asarray(s, float); n = len(k)
    if not n: return np.zeros(0), np.zeros(0, int), np.zeros(0, bool), np.zeros(0)
    X = 385 // M.step; O, H, L, C = M.O[k], M.H[k], M.L[k], M.C[k]; col = np.arange(O.shape[1])[None, :]; J, D, E, ST = j[:, None], d[:, None], e[:, None], s[:, None]
    adv = np.where(D == 1, L, H)
    live = (col >= J) & (col < X); hit = live & ((adv - ST) * D <= 0)
    if fillbar == 'best':
        r = np.arange(n); sure = ((O[r, j] - e) * d >= 0) | ((C[r, j] - s) * d <= 0); hit[r, j] &= sure
    st = hit.any(1); jx = np.where(st, hit.argmax(1), X); r = np.arange(n); ox = O[r, jx]
    later = jx > j; px = np.where(st, np.where(later & ((ox - s) * d < 0), ox, s), ox)
    path = np.where(live & (col <= jx[:, None]), (adv - E) * D, 0.).min(1)           # deepest open loss in points
    if fillbar == 'best':                                                            # the entry bar's own low may be from before the fill
        a = np.where(live & (col <= jx[:, None]) & (col > J), (adv - E) * D, 0.).min(1); path = np.minimum(a, np.minimum(0, (px - e) * d))
    return px, jx, st, np.minimum(path, 0)


def book(M, k, j, d, e, s, fillbar, w=1.0):
    px, jx, st, mae = outs(M, k, j, d, e, s, fillbar)
    return pd.DataFrame(dict(k=np.asarray(k, int), j=np.asarray(j, int), d=np.asarray(d, int), e=np.asarray(e, float), s=np.asarray(s, float), x=px, jx=jx, stop=st, mae=mae, w=w))


# ------------------------------------------------------------------------------------------------ entries
def z_rule(M, m, frac, rv=False, bar='worst'):
    """2024 paper: order at the opening range's edge in the range candle's own direction, stop = frac x ATR14 from the fill."""
    n = m // M.step; last = 370 // M.step; K = []
    for k in range(len(M.days)):
        a = M.atr[k]
        if not np.isfinite(a) or (rv and not M.rv[m][k] >= 1.0): continue
        c, o = M.C[k, n - 1], M.O[k, 0]
        if c == o: continue
        d = 1 if c > o else -1; lv = M.H[k, :n].max() if d == 1 else M.L[k, :n].min()
        ex = M.H[k, n:last + 1] if d == 1 else M.L[k, n:last + 1]; q = np.flatnonzero((ex - lv) * d >= 0)
        if not len(q): continue
        j = n + q[0]; e = max(lv, M.O[k, j]) if d == 1 else min(lv, M.O[k, j]); K.append((k, j, d, e, e - d * frac * a))
    return book(M, *zip(*K), bar)


def m_rule(M, frac):
    """2023 paper: market order at 09:35 in the first candle's direction, stop = frac x ATR14."""
    n = 5 // M.step; K = []
    for k in range(len(M.days)):
        c, o = M.C[k, n - 1], M.O[k, 0]
        if c == o or not np.isfinite(M.atr[k]): continue
        d = 1 if c > o else -1; e = M.O[k, n]; K.append((k, n, d, e, e - d * frac * M.atr[k]))
    return book(M, *zip(*K), 'all')


def two_sided(M, levels, j0, j1, nostop=False):
    """One buy stop and one sell stop, first one filled is the trade, the other level is its stop. levels(k) -> (up, down, stop_long, stop_short) or None."""
    K = []
    for k in range(len(M.days)):
        lv = levels(k)
        if lv is None: continue
        up, dn, sl, ss = lv; H, L, O, C = M.H[k], M.L[k], M.O[k], M.C[k]
        q = np.flatnonzero((H[j0:j1] >= up) | (L[j0:j1] <= dn))
        if not len(q): continue
        j = j0 + q[0]; both = H[j] >= up and L[j] <= dn
        if O[j] >= up: d, e = 1, O[j]
        elif O[j] <= dn: d, e = -1, O[j]
        elif both:
            if nostop: x = O[385 // M.step]; d = 1 if x - up < dn - x else -1          # the worse of the two sides
            else: d = 1 if C[j] < O[j] else -1                                         # a full loss either way
            e = up if d == 1 else dn
        else: d = 1 if H[j] >= up else -1; e = up if d == 1 else dn
        K.append((k, j, d, e, np.nan if nostop else (sl if d == 1 else ss)))
    return book(M, *zip(*K), 'worst')


def t_rule(M, m, close=False):
    n = m // M.step; end = 330 // M.step
    hi, lo = M.H[:, :n].max(1), M.L[:, :n].min(1)
    if not close: return two_sided(M, lambda k: (hi[k] + T, lo[k] - T, lo[k] - T, hi[k] + T), n, end)
    p = 5 // M.step; K = []
    for k in range(len(M.days)):
        for j in range(n + p - 1, end, p):
            c = M.C[k, j]; d = 1 if c > hi[k] else -1 if c < lo[k] else 0
            if d: K.append((k, j + 1, d, M.O[k, j + 1], lo[k] - T if d == 1 else hi[k] + T)); break
    return book(M, *zip(*K), 'all')


def cr_rule(M, flag=None):
    def lv(k):
        s = M.stretch[k]
        if not np.isfinite(s) or s < T or (flag is not None and not flag[k]): return None
        s = round(s / T) * T; o = M.O[k, 0]; return o + s, o - s, o - s, o + s
    return two_sided(M, lv, 0, 120 // M.step)


def ts_rule(M):
    n = 5 // M.step; return two_sided(M, lambda k: (M.H[k, :n].max() + T, M.L[k, :n].min() - T, 0, 0), n, 330 // M.step, nostop=True)


def versions(M, bar='worst'):
    V = {f'Z{m}': z_rule(M, m, .10, bar=bar) for m in (5, 15, 30, 60)}
    V |= {f'Z{m}v': z_rule(M, m, .10, rv=True, bar=bar) for m in (5, 15, 30, 60)}
    for n, q in (('ZC', ''), ('ZCv', 'v')): V[n] = pd.concat([V[f'Z{m}{q}'].assign(w=.25) for m in (5, 15, 30, 60)]).sort_values(['k', 'j'], ignore_index=True)
    V['Q5'] = m_rule(M, .05); V['M10'] = m_rule(M, .10)
    V |= {'T15s': t_rule(M, 15), 'T30s': t_rule(M, 30), 'T15c': t_rule(M, 15, True), 'T30c': t_rule(M, 30, True)}
    V |= {'CR': cr_rule(M), 'CR4': cr_rule(M, M.nr4), 'CR7': cr_rule(M, M.nr7), 'CRI': cr_rule(M, M.idnr4), 'TS5': ts_rule(M)}
    return V


# ------------------------------------------------------------------------------------------------ money
def usd(t, sym='NQ', ti=4, to=2):
    pv, cm = INST[sym]; return (((t.x - t.e) * t.d - ti * T - np.where(t.stop, to, 1) * T) * pv - cm).to_numpy() * t.w.to_numpy()


def late(M, t):
    """The same trade one bar later at that bar's open, same stop price; no trade if price is already past the stop."""
    j = t.j.to_numpy() + 1; ok = j < 385 // M.step - 1; t = t[ok]; j = j[ok]; k = t.k.to_numpy(); e = M.O[k, j]; s = t.s.to_numpy(); d = t.d.to_numpy(); ok = ~((e - s) * d <= 0)
    r = book(M, k[ok], j[ok], d[ok], e[ok], s[ok], 'all'); r['w'] = t.w.to_numpy()[ok]; return r


def day_sum(M, t, p): return np.bincount(t.k.to_numpy(), weights=p, minlength=len(M.days))


def in_span(M, a, z): return np.array([a <= x <= z for x in M.days])


def summary(M, t, p):
    out = {}
    for n, a, z in SPANS:
        dm = in_span(M, a, z); q = p[dm[t.k.to_numpy()]]; nd = dm.sum()
        if not nd or len(q) < 3: continue
        dd = day_sum(M, t, p)[dm]; e = np.cumsum(q); drop = (e - np.maximum.accumulate(np.r_[0, e])[1:]).min(); loss = -q[q < 0].sum(); mon = np.array([x[:7] for x, y in zip(M.days, dm) if y])
        ms = [dd[mon == u].sum() for u in sorted(set(mon))]
        out[n] = dict(n=int(len(q)), wk=round(len(q) / (nd / 5), 1), win=round(100 * float((q > 0).mean())), pf=round(float(q[q > 0].sum() / loss), 2) if loss else None, net=round(float(q.sum())),
                      mo=round(float(q.sum() / (nd / 21))), drop=round(float(min(drop, 0))), lose_m=f'{sum(m < 0 for m in ms)}/{len(ms)}')
    return out


# ------------------------------------------------------------------------------------------------ evals (noise27/accts.py's method, any rule)
def day_paths(M, trades):
    """trades = [(k, minute_in, pnl, worst open $)] -> per session list in time order."""
    D = [[] for _ in M.days]
    for k, j, p, m in sorted(trades): D[k].append((p, m))
    return D


def pool(M, D, a, z, flat):
    ks = [k for k in range(14, len(M.days)) if a <= M.days[k] <= z]; allp = [p for k in ks for p, _ in D[k]]; sub = np.mean(allp) if flat and allp else 0.; out = []
    for k in ks:
        c = lo = 0.
        for p, m in D[k]: lo = min(lo, c + min(m, p)); c += p - sub
        out.append((c, min(lo, c)))
    return np.array(out)


def evaluate(pl, N=4000, H=252, seed=3, x0=0., fl0=-2000., cap=100., tr=2000., goal=3000.):
    r = np.random.default_rng(seed); st = r.integers(0, len(pl) - 5, (N, H // 5 + 1)); ix = (st[:, :, None] + np.arange(5)).reshape(N, -1)[:, :H]; c, lo = pl[ix, 0], pl[ix, 1]
    x = np.full(N, float(x0)); fl = np.full(N, float(fl0)); state = np.zeros(N, int); t = np.zeros(N, int)
    for q in range(H):
        a = state == 0; f = a & (x + lo[:, q] <= fl); state[f] = 2; a &= ~f; x[a] += c[a, q]; fl[a] = np.minimum(cap, np.maximum(fl[a], x[a] - tr)); w = a & (x >= goal); state[w] = 1; t[w] = q + 1
    return dict(pas=round(100 * float((state == 1).mean())), fail=round(100 * float((state == 2).mean())), days=int(np.median(t[state == 1])) if (state == 1).any() else None)
