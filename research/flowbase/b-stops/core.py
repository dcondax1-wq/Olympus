"""b-stops engine: every sweep of a known level and of random prices, with outcomes. Rules: PREREG.md. Reads data/ only."""
import json, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
D = os.path.join(ROOT, "data")
NAMED = ["PD", "ON", "AS", "LO", "PW"]
SPEC = {"NQ": dict(tick=.25, pv=2.0, cost=2.90, eqmin=1.0, r1=100, r5=500, o1=[13, 27, 37, 63, 73, 87], o5=[37, 113, 163, 287, 337, 413]),
        "ES": dict(tick=.25, pv=5.0, cost=4.40, eqmin=.25, r1=25, r5=100, o1=[3.5, 6.5, 9, 16, 18.5, 21.5], o5=[13, 37, 41, 63, 87, 91])}
HB = [0, 480, 660, 930, 990, 1200, 1380]   # minutes since 18:00: 18-02, 02-05, 05-09:30, 09:30-10:30, 10:30-14, 14-17
HN = ["18-02", "02-05", "05-09:30", "09:30-10:30", "10:30-14", "14-16"]


def _atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


class Bars:
    def __init__(s, sym, tf=5, start=None, end=None):
        s.sym, s.tf, s.sp = sym, tf, SPEC[sym]
        d = pd.read_csv(f"{D}/{sym}_{tf}m.csv")
        et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
        s.e = ((et.dt.hour * 60 + et.dt.minute - 1080) % 1440).to_numpy()
        td = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
        keep = s.e < 1380
        if start: keep &= (td >= start).to_numpy()
        if end: keep &= (td <= end).to_numpy()
        d, s.e, td = d[keep], s.e[keep], td[keep].to_numpy()
        s.t = d.time.to_numpy()
        s.o, s.h, s.l, s.c, s.v = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
        s.n = len(s.c)
        s.days, first = np.unique(td, return_index=True)
        s.di = np.searchsorted(s.days, td)
        s.ds, s.de = first, np.r_[first[1:], s.n]          # day start / end (exclusive)
        rng = np.array([s.h[a:b].max() - s.l[a:b].min() for a, b in zip(s.ds, s.de)])
        s.adr = pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
        # true contract price = adjusted - gaps of rolls after the bar
        s.gap = np.zeros(s.n)
        for r in json.load(open(f"{D}/{sym}_rolls.json"))["rolls"]:
            s.gap[s.t < r["switch_t"]] += r["gap"]
        # 5m view for ATR and swings
        k = 5 // tf
        g = s.t // 300
        u, i0 = np.unique(g, return_index=True)
        i1 = np.r_[i0[1:], s.n]
        s.h5 = np.maximum.reduceat(s.h, i0); s.l5 = np.minimum.reduceat(s.l, i0); s.c5 = s.c[i1 - 1]
        s.end5 = i1                                         # first fine bar after each 5m bar
        a5 = _atr(s.h5, s.l5, s.c5)
        s.idx5 = np.repeat(np.arange(len(u)), i1 - i0)
        s.atr5 = a5
        s.atr = np.r_[a5[0], a5][s.idx5]                    # ATR of the last completed 5m bar
        s.w = 60 // tf
        s.rm = {d_: pd.Series(s.h if d_ == 1 else -s.l).rolling(s.w).max().shift(1).to_numpy() for d_ in (1, -1)}
        p = pd.DataFrame({"d": s.di, "e": s.e, "v": s.v}).pivot_table(index="d", columns="e", values="v")
        med = p.rolling(20, min_periods=10).median().shift(1)
        seam = np.searchsorted(s.days, "2026-10-17")
        med.iloc[seam:seam + 20] = np.nan
        m = med.stack(future_stack=True)
        s.vr = s.v / m.reindex(pd.MultiIndex.from_arrays([s.di, s.e])).to_numpy()
        vx = pd.read_csv(f"{D}/VIX_1d.csv")
        pct = vx.close.rolling(252, min_periods=60).rank(pct=True)
        j = np.searchsorted(vx.date.to_numpy(str), s.days) - 1       # last close strictly before the trade day
        s.vix = np.where(j >= 0, vx.close.to_numpy()[np.maximum(j, 0)], np.nan)
        s.vixp = np.where(j >= 0, pct.to_numpy()[np.maximum(j, 0)], np.nan)


def levels(B):
    """rows: type, side(+1 high), price, first live bar, expiry bar, day index"""
    R = []
    wk = pd.to_datetime(pd.Series(B.days)).dt.strftime("%G-%V").to_numpy()
    wu, wf = np.unique(wk, return_index=True)
    def add(ty, a, b, b0, e1, di):
        if b - a < 3 or b0 >= e1: return
        R.append((ty, 1, B.h[a:b].max(), b0, e1, di)); R.append((ty, -1, B.l[a:b].min(), b0, e1, di))
    for k in range(1, len(B.days)):
        s, e = B.ds[k], B.de[k]
        E = B.e[s:e]
        p = lambda m: s + int(np.searchsorted(E, m))
        add("PD", B.ds[k - 1], B.de[k - 1], s, e, k)
        add("ON", s, p(930), p(930), e, k)
        add("AS", p(120), p(360), p(360), e, k)
        add("LO", p(480), p(660), p(660), e, k)
    for q in range(1, len(wu)):
        a, b = B.ds[wf[q - 1]], B.ds[wf[q]]
        e1 = B.ds[wf[q + 1]] if q + 1 < len(wu) else B.n
        add("PW", a, b, b, e1, wf[q])
    # swings on 5m bars, 3 each side
    for d in (1, -1):
        x = B.h5 if d == 1 else -B.l5
        r = pd.Series(x)
        sw = np.flatnonzero((x > r.rolling(3).max().shift(1)) & (x >= r[::-1].rolling(3).max().shift(1)[::-1]))
        live = []
        for i in sw:
            live = [j for j in live if i - j <= 288 and x[j + 1:i].max(initial=-1e9) <= x[j]]   # untouched before this swing
            tol = max(.1 * B.atr5[i], B.sp["eqmin"])
            m = [j for j in live if i - j >= 3 and abs(x[i] - x[j]) <= tol]
            if i + 3 < len(x):
                b0 = B.end5[i + 3]
                P = max([x[i]] + [x[j] for j in m])
                if b0 < B.n and x[i + 1:i + 4].max() <= P:
                    R.append(("EQ" if m else "SW", d, P * d, b0, min(B.n, b0 + 288 * 5 // B.tf), B.di[b0]))
            live.append(i)
    L = pd.DataFrame(R, columns=["ty", "d", "px", "b0", "e1", "di"])
    L["ref"] = B.c[L.b0 - 1]
    L["off"] = (L.px - L.ref) * L.d / B.adr[L.di]
    L = L[(L.off > 0) & np.isfinite(L.off)].reset_index(drop=True)
    return L


def randoms(B, L, draws=5, seed=1):
    g = np.random.default_rng(seed)
    X = L[L.ty != "SW"]
    out = []
    for (ty, d), G in X.groupby(["ty", "d"]):
        off = G.off.to_numpy()
        for r in range(draws):
            Y = G.copy(); Y["off"] = off[(np.arange(len(G)) + g.integers(1, len(G), len(G))) % len(G)]; Y["ctl"] = 1; Y["draw"] = r
            out.append(Y)
        Y = G.copy(); Y["off"] = off + g.uniform(.05, .30, len(G)); Y["ctl"] = 2; Y["draw"] = 0
        out.append(Y)
    Y = pd.concat(out)
    real = Y.px.to_numpy().copy()
    Y["px"] = np.round((Y.ref + Y.off * Y.d * B.adr[Y.di]) / B.sp["tick"]) * B.sp["tick"]
    # only the level this price is paired with is excluded here; nearness to other levels is judged at the sweep (near_known), never with
    # levels that did not exist yet (v1 did that: look-ahead, PREREG amendment 1)
    ok = (abs(Y.px.to_numpy() - real) > .03 * B.adr[Y.di]) & ((Y.px - Y.ref) * Y.d > 0).to_numpy()
    return Y[ok]


def _hits(B, d, px, b0, e1):
    """clean sweeps of px between bars; returns (bar, touch number)"""
    S = slice(b0, e1); t = B.sp["tick"]
    H = B.h[S] if d == 1 else -B.l[S]
    P = px * d
    br = H >= P + t - 1e-9
    if not br.any(): return []
    O = B.o[S] * d; rm = B.rm[d][S]
    ix = np.flatnonzero(br & (rm < P + t - 1e-9))
    f = int(np.argmax(br))
    out, n = [], 0
    if not len(ix) or ix[0] != f: n = 1                     # the first break was not a clean one: later ones are touch 2+
    for i in ix:
        n += 1
        if O[i] <= P: out.append((b0 + int(i), n))
    return out


def events(B, L):
    R = []
    for ty, d, px, b0, e1, off, ctl, dr in zip(L.ty, L.d, L.px, L.b0, L.e1, L.off, L.ctl, L.draw):
        for b, n in _hits(B, d, px, b0, e1): R.append((ty, d, px, b, n, ctl, dr))
    return R


def near_known(B, L, R, frac=.03):
    """drop random-price events within frac ADR of a named level that was already live at the sweep bar"""
    K = {}
    for d, px, b0, e1 in L.loc[L.ty.isin(NAMED), ["d", "px", "b0", "e1"]].itertuples(index=False):
        for k in range(B.di[b0], B.di[e1 - 1] + 1): K.setdefault((k, d), []).append((px, b0, e1))
    out = []
    for r in R:
        if r[5] != 0:
            k = B.di[r[3]]; m = frac * B.adr[k]
            if any(b0 <= r[3] < e1 and abs(px - r[2]) <= m for px, b0, e1 in K.get((k, r[1]), ())): continue
        out.append(r)
    return out


def rounds(B):
    sp, R = B.sp, []
    for k in range(14, len(B.days)):
        s, e = B.ds[k], B.de[k]
        g = B.gap[s]; lo, hi = B.l[s:e].min() - g, B.h[s:e].max() - g
        for ty, st, offs in (("R100", sp["r1"], sp["o1"]), ("R500", sp["r5"], sp["o5"])):
            for j, of in enumerate([0] + offs):
                for q in np.arange(np.ceil((lo - of) / st), np.floor((hi - of) / st) + 1):
                    p = q * st + of
                    if ty == "R100" and of == 0 and p % sp["r5"] == 0: continue
                    for d in (1, -1):
                        n = 0
                        for b, m in _hits(B, d, p + g, s, e):
                            n += 1
                            R.append((ty, d, p + g, b, n, 0 if of == 0 else 1, max(j - 1, 0)))
    return R


def outcomes(B, R):
    E = pd.DataFrame(R, columns=["ty", "d", "px", "b", "touch", "ctl", "draw"])
    tf, w, tick = B.tf, B.w, B.sp["tick"]
    e = B.e[E.b]; E["di"] = B.di[E.b]
    E = E[(e <= 1380 - 60 - tf) & np.isfinite(B.adr[E.di]) & (B.atr[E.b] > 0)].reset_index(drop=True)
    W = 276 if tf == 5 else 300
    cols = {k: [] for k in "ov60 dep rec_n go fade usd retake more win3 stop_atr ext close_beyond ov3 fav60 r3 go_usd".split()}
    adr = B.adr[E.di]; at = B.atr[E.b]
    for a in range(0, len(E), 8000):
        G = E.iloc[a:a + 8000]; b = G.b.to_numpy(); d = G.d.to_numpy()[:, None]; P = (G.px * G.d).to_numpy()[:, None]
        A = at[a:a + 8000]; AD = adr[a:a + 8000][:, None]; n = len(G); I = np.arange(n)
        ix = b[:, None] + np.arange(W); bad = ix >= B.de[G.di.to_numpy()][:, None]; ix = np.minimum(ix, B.n - 1)
        up = d == 1
        H = np.where(up, B.h[ix], -B.l[ix]); Lo = np.where(up, B.l[ix], -B.h[ix]); C = B.c[ix] * d; O = B.o[ix] * d
        H[bad] = -np.inf; Lo[bad] = np.inf; C[bad] = np.nan; O[bad] = np.nan
        ov = (H[:, :w].max(1) - P[:, 0]) / A
        ins = C <= P + 1e-9; has = ins.any(1); r = np.where(has, ins.argmax(1), W)
        cm = np.maximum.accumulate(H, 1)
        ext = cm[I, np.minimum(r, W - 1)]
        c0 = C[:, :1]; hu = H[:, 1:] >= c0 + .1 * AD; hd = Lo[:, 1:] <= c0 - .1 * AD
        fu = np.where(hu.any(1), hu.argmax(1), W); fd = np.where(hd.any(1), hd.argmax(1), W)
        go = np.where(fu < fd, 1., np.where(fd < fu, 0., np.nan))
        okr = has & (r + 1 + w <= W) & (r * tf <= 240)
        r1 = np.where(okr, r + 1, 0)
        ent = O[I, r1]; ex = C[I, r1 + w - 1]; okr &= np.isfinite(ent) & np.isfinite(ex)
        fade = np.where(okr, ent - ex, np.nan)
        K = np.arange(W); after = (K >= r1[:, None]) & (K < r1[:, None] + w)
        mx = np.where(after, H, -np.inf).max(1); mn = np.where(after, Lo, np.inf).min(1)
        rt = np.where(okr, mx >= ext + tick - 1e-9, np.nan).astype(float)
        more = np.where(okr & (mx >= ext + tick - 1e-9), (mx - ext) / A, np.nan)
        risk = ext + tick - ent
        em = B.e[ix]; aw = (K >= r1[:, None]) & (em < 1320) & ~bad
        st = aw & (H >= (ext + tick)[:, None] - 1e-9); tg = aw & (Lo <= (ent - 3 * risk)[:, None])
        fs = np.where(st.any(1), st.argmax(1), W); ft = np.where(tg.any(1), tg.argmax(1), W)
        win3 = np.where(okr & (risk > 0) & (B.e[b] < 1290), (ft < fs).astype(float), np.nan)
        lastk = np.where(aw.any(1), W - 1 - aw[:, ::-1].argmax(1), 0)               # open at 16:00: marked at the last close
        r3 = np.where(np.isfinite(win3), np.where(ft < fs, 3., np.where(fs < W, -1., (ent - C[I, lastk]) / np.where(risk > 0, risk, 1))), np.nan)
        r3 = r3 - B.sp["cost"] / (B.sp["pv"] * np.where(risk > 0, risk, 1))          # after costs
        gu = (C[:, w] - O[:, 1]) * B.sp["pv"] - B.sp["cost"]                          # go with the break: next open, out 60 min later
        m3 = max(3 // tf, 1)
        for k, x in dict(ov60=np.minimum(ov, 10), dep=(ext - P[:, 0]) / A, rec_n=np.where(has, (r + 1.) * tf, np.nan), go=go, fade=fade / A,
                         usd=fade * B.sp["pv"] - B.sp["cost"], retake=rt, more=more, win3=win3, stop_atr=np.where(okr, risk / A, np.nan), ext=ext * d[:, 0], r3=r3, go_usd=gu,
                         close_beyond=(C[:, 0] - P[:, 0]) / A, ov3=(H[:, :m3].max(1) - P[:, 0]) / A,
                         fav60=np.where(okr, (ent - mn) / A, np.nan)).items(): cols[k].append(x)
    for k, x in cols.items(): E[k] = np.concatenate(x)
    b = E.b.to_numpy()
    E["rec30"] = (E.rec_n <= 30).astype(float); E["rec5"] = (E.rec_n <= 5).astype(float); E["rec60"] = (E.rec_n <= 60).astype(float)
    E["vr"] = np.log(np.clip(B.vr[b], .02, 50)); E["rr"] = (B.h[b] - B.l[b]) / at
    E["e"] = B.e[b]; E["hb"] = np.digitize(E.e, HB[1:-1]); E["atr"] = at; E["adr"] = adr; E["va"] = at / adr
    E["vix"] = B.vix[E.di]; E["vixp"] = B.vixp[E.di]; E["day"] = B.days[E.di]; E["t"] = B.t[b]
    s = B.ds[E.di]
    E["run"] = (E.px - B.o[s]) * E.d / adr                 # how far the day already ran toward the level
    pc = np.r_[np.nan, B.c[B.de[:-1] - 1]]; pc2 = np.r_[np.nan, pc[:-1]]
    E["trend1d"] = (pc - pc2)[E.di] * E.d / adr           # yesterday's move in the sweep's direction
    return E


def build(sym, tf=5, **kw):
    B = Bars(sym, tf, **kw); L = levels(B); L["ctl"] = 0; L["draw"] = 0
    E = outcomes(B, near_known(B, L, events(B, pd.concat([L, randoms(B, L)]))) + rounds(B))
    n = E[(E.ctl == 0) & E.ty.isin(NAMED + ["EQ"])].groupby(["b", "d"]).ty.nunique()
    E["stack"] = n.reindex(pd.MultiIndex.from_frame(E[["b", "d"]])).fillna(0).to_numpy()
    return B, E


def cells(E, edges=None):
    if edges is None: edges = np.nanquantile(E.va[E.ctl == 0], [.25, .5, .75])
    return (E.d > 0).to_numpy() * 24 + E.hb.to_numpy() * 4 + np.digitize(E.va, edges)


def compare(R, P, m, nb=1000, seed=7):
    """cell-weighted real minus random, bootstrap by day -> dict"""
    R = R[R[m].notna()]; P = P[P[m].notna()]
    if len(R) < 20 or len(P) < 20: return None
    days, inv = np.unique(np.r_[R.day.to_numpy(), P.day.to_numpy()], return_inverse=True)
    n, K = len(days), 48
    def mat(X, iv): 
        S = np.zeros((n, K)); N = np.zeros((n, K)); np.add.at(S, (iv, X.cell), X[m]); np.add.at(N, (iv, X.cell), 1); return S, N
    Sr, Nr = mat(R, inv[:len(R)]); Sp, Np = mat(P, inv[len(R):])
    def stat(W):
        sr, nr, sp, np_ = W @ Sr, W @ Nr, W @ Sp, W @ Np
        ok = (nr > 0) & (np_ > 0); w = np.where(ok, nr, 0)
        with np.errstate(all="ignore"):
            a = np.where(ok, sr / nr, 0); b = np.where(ok, sp / np_, 0)
        t = w.sum(-1); return (w * a).sum(-1) / t, (w * b).sum(-1) / t
    a, b = stat(np.ones((1, n)))
    W = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), nb).astype(float)
    x, y = stat(W); df = x - y; se = df.std()
    from math import erfc, sqrt
    z = (a - b)[0] / se if se else 0
    return dict(n=int(len(R)), n_rand=int(len(P)), real=float(a[0]), rand=float(b[0]), diff=float((a - b)[0]), lo=float(np.quantile(df, .025)), hi=float(np.quantile(df, .975)), p=float(erfc(abs(z) / sqrt(2))))
