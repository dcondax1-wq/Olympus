"""Lane liquidity engine: pools, sweeps, structure shift, fills. Rules in PREREG.md. Reads data/ only, no orders, nothing live."""
import bisect, importlib.util, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_s = importlib.util.spec_from_file_location("bstops_core", os.path.join(ROOT, "research/flowbase/b-stops/core.py"))
core = importlib.util.module_from_spec(_s); _s.loader.exec_module(core)
TICK = .25
PV = {"NQ": 2., "ES": 5.}
COMM = 1.9
MID, WORST, SOFT = (4, 2, 1), (8, 4, 2), (1, 1, 1)          # ticks worse: entry, stop, time exit
E0200, E1500, E1555 = 480, 1260, 1315                          # minutes since 18:00
SPANS = [("2021", "2021-01-01", "2021-12-31"), ("2022", "2022-01-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"),
         ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("2021-25", "2021-01-01", "2025-12-31"),
         ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31"), ("2026", "2026-01-01", "2026-12-31"),
         ("all", "2000-01-01", "2100-01-01")]


class Mkt:
    """bars + pools of one market. sw_hi / sw_lo: strict 2-bar fractals (known 2 bars later)."""
    def __init__(m, sym="NQ", tf=5, start=None):
        B = m.B = core.Bars(sym, tf, start=start)
        m.sym, m.tf, m.pv = sym, tf, PV[sym]
        m.o, m.h, m.l, m.c, m.e, m.di, m.ds, m.de, m.days, m.n = B.o, B.h, B.l, B.c, B.e, B.di, B.ds, B.de, B.days, B.n
        N = m.n; hi = np.ones(N, bool); lo = np.ones(N, bool)
        for s in (1, 2):
            hi[s:] &= m.h[s:] > m.h[:-s]; hi[:-s] &= m.h[:-s] > m.h[s:]
            lo[s:] &= m.l[s:] < m.l[:-s]; lo[:-s] &= m.l[:-s] < m.l[s:]
        hi[:2] = hi[-2:] = lo[:2] = lo[-2:] = False
        m.sw = {1: np.flatnonzero(hi), -1: np.flatnonzero(lo)}
        close = m.c[m.de - 1]
        m.ma20 = pd.Series(close).rolling(20).mean().shift(1).to_numpy(); m.pc = np.r_[np.nan, close[:-1]]
        m.first = 20                                            # first trade day = 21st day of the file
        m.eod = np.array([m.at(k, E1555) for k in range(len(m.days))])      # bar whose open is the 15:55 exit (or day end)
        m.mid = np.array([m.o[m.at(k, 360)] if m.at(k, 360) < m.de[k] else np.nan for k in range(len(m.days))])
        m.levels()

    def at(m, k, e):
        """first bar of day k starting at or after minute e"""
        return m.ds[k] + int(np.searchsorted(m.e[m.ds[k]:m.de[k]], e))

    def rng(m, k, a, b):
        i, j = m.at(k, a), m.at(k, b)
        return (m.h[i:j].max(), m.l[i:j].min(), i, j) if j - i >= 3 else None

    def levels(m):
        R = []
        for k in range(1, len(m.days)):
            s, z = m.ds[k], m.de[k]
            for ty, a, b, live in (("PD", None, None, 0), ("AS", 0, 360, 360), ("LO", 480, 660, 660), ("ON", 0, 930, 930)):
                if ty == "PD": hi, lo, b0 = m.h[m.ds[k - 1]:m.de[k - 1]].max(), m.l[m.ds[k - 1]:m.de[k - 1]].min(), s
                else:
                    r = m.rng(k, a, b)
                    if r is None: continue
                    hi, lo, b0 = r[0], r[1], m.at(k, live)
                if b0 < z: R += [(ty, 1, hi, b0, z), (ty, -1, lo, b0, z)]
        L = core.levels(m.B); L = L[L.ty == "EQ"]
        R += list(zip(L.ty, L.d, L.px, L.b0, L.e1))
        out = []
        for ty, d, px, b0, e1 in R:                             # touch = first bar trading 1 tick through (level is used up there)
            x = (m.h[b0:e1] if d == 1 else -m.l[b0:e1]) >= px * d + TICK - 1e-9
            t = b0 + int(np.argmax(x)) if x.any() else m.n + 1
            out.append((ty, d, px, b0, e1, t))
        m.L = pd.DataFrame(out, columns=["ty", "d", "px", "b0", "e1", "touch"])
        m.lv = {d: tuple(m.L.loc[m.L.d == d, c].to_numpy() for c in ("px", "b0", "e1", "touch")) for d in (1, -1)}

    def opp(m, side, j, px, dist):
        """nearest pool in the trade's direction, live and untouched at the close of bar j, at least dist away from px; None if none"""
        p, b0, e1, t = m.lv[side]
        q = p[(b0 <= j + 1) & (e1 > j + 1) & (t > j) & ((p - px) * side >= dist - 1e-9)]
        return None if not len(q) else (q.min() if side == 1 else q.max())


def signals(m, pool="ALL", entry="M", wa=E0200, wz=E1500, wait=12):
    """[(signal bar j, trade side, stop price, level type)] sorted. Short after a high is taken."""
    key0 = (pool, entry, wa, wz, wait); memo = m.__dict__.setdefault("_sig", {})
    if key0 in memo: return memo[key0]
    if "_ls" not in m.__dict__: m._ls = [x.tolist() for x in (m.h, m.l, m.c, m.e, m.di)]; m._sw = {d: x.tolist() for d, x in m.sw.items()}
    hh, ll, cc, ee, dd = m._ls
    L = m.L if pool == "ALL" else m.L[m.L.ty == pool]
    S = {}
    for ty, d, px, t in zip(L.ty.tolist(), L.d.tolist(), L.px.tolist(), L.touch.tolist()):
        if t >= m.n: continue
        k = dd[t]
        if k < m.first or not (wa <= ee[t] < wz): continue
        end = min(t + wait, int(m.de[k])); ext, xi, P = -1e18, t, px * d
        for j in range(t, end):
            if ee[j] - ee[t] >= wait * m.tf: break
            H = hh[j] if d == 1 else -ll[j]
            if H > ext: ext, xi = H, j
            c = cc[j] * d
            if c < P - 1e-9:
                if entry == "M":
                    sw = m._sw[-d]; q = bisect.bisect_left(sw, xi) - 1
                    while q >= 0 and sw[q] + 2 > j: q -= 1
                    if q < 0: continue
                    if not c < (ll[sw[q]] if d == 1 else -hh[sw[q]]) - 1e-9: continue
                i = j + 1
                if i < m.de[k] and ee[i] <= wz and i < m.eod[k]:
                    key = (j, -d); st = (ext + TICK) * d
                    if key not in S or (st - S[key][0]) * d > 0: S[key] = (st, ty)
                break
    memo[key0] = [(j, s, v[0], v[1]) for (j, s), v in sorted(S.items())]
    return memo[key0]


def follow(m, wait=6):
    """B3 / B4: a pool breaks and no bar closes back inside for `wait` bars -> go with it"""
    S = {}
    for ty, d, px, t in zip(m.L.ty, m.L.d, m.L.px, m.L.touch):
        if t >= m.n: continue
        k = m.di[t]
        if k < m.first or not (E0200 <= m.e[t] < E1500): continue
        j = t + wait - 1
        if j + 1 >= m.de[k] or m.e[j + 1] > E1500 or j + 1 >= m.eod[k]: continue
        if (m.c[t:j + 1] * d < px * d - 1e-9).any(): continue
        a = max(t - 1, m.ds[k]); st = (m.l[a:j + 1].min() - TICK) if d == 1 else (m.h[a:j + 1].max() + TICK)
        if (j, d) not in S: S[(j, d)] = (st, ty)
    return [(j, s, v[0], v[1]) for (j, s), v in sorted(S.items())]


def po3(m, rg="AS20", night=(480, 660), dead=1020):
    """stage C: one side taken at night, first 5m close back over the 00:00 open from 08:30"""
    out = []
    for k in range(m.first, len(m.days)):
        R = []
        if rg in ("AS20", "AS18", "UN"): R.append(m.rng(k, 120 if rg == "AS20" else 0, 360))
        if rg in ("PD", "UN"): R.append((m.h[m.ds[k - 1]:m.de[k - 1]].max(), m.l[m.ds[k - 1]:m.de[k - 1]].min()))
        N = m.rng(k, *night)
        if N is None or any(r is None for r in R) or not np.isfinite(m.mid[k]): continue
        th = any(N[0] > r[0] for r in R); tl = any(N[1] < r[1] for r in R)
        if th == tl: continue
        s = 1 if tl else -1
        for j in range(m.at(k, 870), m.at(k, dead)):
            if (m.c[j] - m.mid[k]) * s > 0:
                if j + 1 < min(m.de[k], m.eod[k]):
                    far = [r[0] if s == 1 else r[1] for r in R]
                    out.append((j, s, N[1] - TICK if s == 1 else N[0] + TICK, "PO3", far))
                break
    return out


def walk(m, i, s, stop, tgt, cost=MID):
    """trade entered at the open of bar i. tgt: ('R', x) | ('P', price) | None. -> dict or None. Stop first inside one bar; target needs 1 tick through."""
    ei, es, et = (x * TICK for x in cost)
    k = m.di[i]; z = m.eod[k]
    fill = m.o[i] + s * ei; risk = (fill - stop) * s
    if (m.o[i] - stop) * s <= 0 or i >= z: return None          # already past the stop: no trade
    tp = None if tgt is None else fill + s * tgt[1] * risk if tgt[0] == "R" else tgt[1]
    if tp is not None: tp = (np.ceil if s == 1 else np.floor)(tp / TICK - s * 1e-9) * TICK
    A = (m.l[i:z] if s == 1 else -m.h[i:z]) <= stop * s + 1e-9
    a = int(np.argmax(A)) if A.any() else 10 ** 9
    b = 10 ** 9
    if tp is not None:
        T = (m.h[i:z] if s == 1 else -m.l[i:z]) >= tp * s + TICK - 1e-9
        if T.any(): b = int(np.argmax(T))
    if a <= b and a < 10 ** 9:
        x = i + a; px = (min(stop, m.o[x]) if s == 1 else max(stop, m.o[x])) - s * es; why = "STOP"
    elif b < 10 ** 9: x = i + b; px = tp; why = "TARGET"
    elif z < m.de[k]: x = z; px = m.o[z] - s * et; why = "TIME"
    else: x = z - 1; px = m.c[x] - s * et; why = "TIME"
    last = x if why == "TIME" and z < m.de[k] else x + 1
    adv = (fill - m.l[i:last].min()) if s == 1 else (m.h[i:last].max() - fill)
    pts = (px - fill) * s
    return dict(k=int(k), i=int(i), x=int(x), s=int(s), fill=fill, stop=stop, tp=tp, px=px, why=why, risk=risk, pts=pts,
                usd=pts * m.pv - COMM, low=min(pts, -adv if why != "STOP" else pts) * m.pv - COMM)


def walk_many(m, i, s, risk, tgt, dist, cost=MID):
    """many trades at once (random twins): entry bars i, sides s, fill-to-stop distance, target multiple of risk (nan = none) or distance dist. -> usd (nan = no trade)"""
    ei, es, et = (x * TICK for x in cost); i = np.asarray(i); s = np.asarray(s, float); risk = np.asarray(risk, float); out = np.full(len(i), np.nan)
    for a in range(0, len(i), 20000):
        I, S, K = i[a:a + 20000], s[a:a + 20000], risk[a:a + 20000]; z = m.eod[m.di[I]]; W = int((z - I).max())
        if W <= 0: continue
        ix = I[:, None] + np.arange(W); live = ix < z[:, None]; ix = np.minimum(ix, m.n - 1); up = S[:, None] > 0
        O = m.o[ix] * S[:, None]; adv = np.where(up, m.l[ix], -m.h[ix]); fav = np.where(up, m.h[ix], -m.l[ix])
        fill = O[:, 0] + ei; stop = fill - K; tp = fill + np.where(np.isnan(dist[a:a + 20000]), tgt[a:a + 20000] * K, dist[a:a + 20000])
        tp = np.ceil(tp / TICK - 1e-9) * TICK
        A = live & (adv <= stop[:, None] + 1e-9); B = live & (fav >= tp[:, None] + TICK - 1e-9)
        fa = np.where(A.any(1), A.argmax(1), 10 ** 6); fb = np.where(B.any(1), B.argmax(1), 10 ** 6); r = np.arange(len(I))
        has = z < m.de[m.di[I]]; te = np.where(has, m.o[np.minimum(z, m.n - 1)], m.c[z - 1]) * S - et
        px = np.where((fa <= fb) & (fa < 10 ** 6), np.minimum(stop, O[r, np.minimum(fa, W - 1)]) - es, np.where(fb < 10 ** 6, tp, te))
        u = (px - fill) * m.pv - COMM; u[(I >= z) | (O[:, 0] <= stop + 1e-9)] = np.nan; out[a:a + 20000] = u
    return out


def run(m, sig, tgt="2R", per_day=2, cost=MID, late=0, keep=None):
    """sequential book: one position, at most per_day trades a day"""
    out, busy, cnt = [], -1, {}
    for q in sig:
        j, s, stop, ty = q[:4]; i = j + 1 + late; k = m.di[j]
        if i >= m.n or m.di[i] != k or i <= busy or cnt.get(k, 0) >= per_day: continue
        if keep is not None and not keep(m, j, s, k): continue
        t = ("R", float(tgt[:-1])) if tgt.endswith("R") else None
        if tgt == "OPP":
            f = m.o[i] + s * cost[0] * TICK; r = (f - stop) * s
            if len(q) > 4:
                c = [p for p in q[4] if (p - f) * s >= r - 1e-9]; p = (min(c) if s == 1 else max(c)) if c else None
            else: p = m.opp(s, i - 1, f, r)
            t = ("P", p) if p is not None else ("R", 2.)
        w = walk(m, i, s, stop, t, cost)
        if w is None: continue
        w["ty"] = ty; w["tgt"] = t; out.append(w); busy = w["x"]; cnt[k] = cnt.get(k, 0) + 1
    return out


def daily(m, W, key="usd"):
    d = np.zeros(len(m.days))
    for w in W: d[w["k"]] += w[key]
    return d


def table(m, W, spans=SPANS):
    """per span: n, per week, win %, PF, net $, $ a month, worst drop (closed trades), losing months"""
    out = {}; ds = m.days
    ok = np.arange(len(ds)) >= m.first
    for nm, a, z in spans:
        nd = int((ok & (ds >= a) & (ds <= z)).sum()); X = [w for w in W if a <= ds[w["k"]] <= z]
        if nd < 5 or not X: continue
        p = np.array([w["usd"] for w in X]); e = np.cumsum(p); g = -p[p < 0].sum()
        mo = pd.Series(p).groupby([ds[w["k"]][:7] for w in X]).sum(); nm_all = len({d[:7] for d in ds[ok] if a <= d <= z})
        out[nm] = dict(n=len(X), wk=round(len(X) / nd * 5, 1), win=round(100 * (p > 0).mean()), pf=round(p[p > 0].sum() / g, 2) if g else None,
                       net=round(p.sum()), mo=round(p.sum() / nd * 21), dd=round((e - np.maximum.accumulate(np.r_[0, e])[1:]).min()),
                       lose_mo=f"{int((mo < 0).sum())}/{nm_all}", avg=round(p.mean(), 2))
    return out
