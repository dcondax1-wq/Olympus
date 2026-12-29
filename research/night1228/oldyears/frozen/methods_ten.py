"""Part C: ten ideas thrown out for the wrong reason, in plain form (PREREG addendum 2). python -X utf8 ten.py -> ten.json, trades_*.csv"""
import csv, json, math, os, sys
import multiprocessing as mp
import numpy as np, pandas as pd
import core as K, score as SC
NB = 78; LASTJ = 65                                                    # last signal bar closes 15:00


class M:
    """One market's day matrices + what the ten rules need (nothing looks past the signal bar)."""
    def __init__(s, sym):
        B = s.B = K.days(sym); s.sym = sym; s.n = len(B.days); O, H, L, C = B.O, B.H, B.L, B.C; s.O, s.H, s.L, s.C = O, H, L, C; s.pv = 2.0 if sym == "NQ" else 5.0; s.minstop = 10.0 if sym == "NQ" else 2.5
        s.dh, s.dl, s.dc = H.max(1), L.min(1), C[:, -1]; r = s.dh - s.dl; pc = np.r_[np.nan, s.dc[:-1]]; tr = np.fmax(s.dh, pc) - np.fmin(s.dl, pc)
        f = lambda x, n: pd.Series(x).rolling(n).mean().shift(1).to_numpy()
        s.atr, s.adr14, s.adr30 = f(tr, 14), f(r, 14), f(r, 30)
        wk = pd.to_datetime(pd.Series(B.days)).dt.strftime("%G-%V").to_numpy(); u = pd.DataFrame({"w": wk, "h": s.dh, "l": s.dl}).groupby("w").agg(h=("h", "max"), l=("l", "min")).shift(1); s.pwh, s.pwl = u.h.reindex(wk).to_numpy(), u.l.reindex(wk).to_numpy()
        tp = (H + L + C) / 3; V = np.maximum(B.V, 1); cv = V.cumsum(1); s.vw = (tp * V).cumsum(1) / cv; s.vsd = np.sqrt(np.maximum((tp * tp * V).cumsum(1) / cv - s.vw ** 2, 0))
        d = pd.read_csv(os.path.join(K.ROOT, "data", f"{sym}_5m.csv")); t = d.time.to_numpy(); s.lo3 = np.full(s.n, np.nan); s.hi3 = s.lo3.copy(); s.o3 = s.lo3.copy(); s.c925 = s.lo3.copy()
        for k in range(s.n):                                            # 03:00-09:30 ET = 78 bars before the open
            t0 = int(B.t[k, 0]); a, z = np.searchsorted(t, [t0 - 6.5 * 3600, t0])
            if z - a >= 70 and t[a] == t0 - 6.5 * 3600: s.lo3[k], s.hi3[k], s.o3[k], s.c925[k] = d.low.values[a:z].min(), d.high.values[a:z].max(), d.open.values[a], d.close.values[z - 1]
        h = d.groupby(d.time // 3600 * 3600).agg(h=("high", "max"), l=("low", "min"), c=("close", "last")); p = h.c.shift(); tr = np.maximum(h.h - h.l, np.maximum((h.h - p).abs(), (h.l - p).abs())); s.hc = h.c; s.hatr = tr.rolling(14).mean(); s.B = B


def first(m, k, j0, j1, hi, lo):
    c = m.C[k, j0:j1 + 1]; x = np.flatnonzero((c > hi) | (c < lo))
    return None if not len(x) else (j0 + int(x[0]), 1 if c[x[0]] > hi else -1)


# every rule yields (day, signal column, side, stop price)
def r1(m, a=.10, nb=3):
    for k in range(m.n):
        if np.isfinite(m.adr30[k]):
            h, l = m.H[k, :nb].max(), m.L[k, :nb].min(); A = a * m.adr30[k]; f = first(m, k, nb, LASTJ, h + A, l - A)
            if f: yield k, f[0], f[1], (l - .25 if f[1] == 1 else h + .25)
def r2(m, K_=.5, n=4):
    for k in range(n, m.n):
        a = slice(k - n, k); R = max(m.dh[a].max() - m.dc[a].min(), m.dc[a].max() - m.dl[a].min()); o = m.O[k, 0]; u, d = o + K_ * R, o - K_ * R; f = first(m, k, 0, LASTJ, u, d)
        if f: yield k, f[0], f[1], (d if f[1] == 1 else u)
def r3(m, q=.15):
    for k in range(m.n):
        h, l = m.H[k, :12].max(), m.L[k, :12].min(); R = h - l; o, c = m.O[k, 0], m.C[k, 11]
        if R > 0 and o - l <= q * R and h - c <= q * R: yield k, 11, 1, l - .25
        elif R > 0 and h - o <= q * R and c - l <= q * R: yield k, 11, -1, h + .25
def r4(m, end=46, back=12):
    for k in range(m.n):
        for j in range(30, end + 1):
            h, l = m.H[k, :j].max(), m.L[k, :j].min(); c = m.C[k, j]
            if c > h or c < l:
                d = 1 if c > h else -1; a = max(0, j + 1 - back); yield k, j, d, (m.L[k, a:j + 1].min() - .25 if d == 1 else m.H[k, a:j + 1].max() + .25); break
def r5(m, a=30, z=48):
    for k in range(m.n):
        h, l = m.H[k, a:z].max(), m.L[k, a:z].min(); f = first(m, k, z, LASTJ, h, l)
        if f: yield k, f[0], f[1], (l - .25 if f[1] == 1 else h + .25)
def r6(m, q=.25):
    for k in range(m.n):
        x = (m.c925[k] - m.o3[k]) / m.atr[k] if np.isfinite(m.o3[k]) and np.isfinite(m.atr[k]) else 0
        if abs(x) >= q: d = 1 if x > 0 else -1; yield k, -1, d, (m.lo3[k] - .25 if d == 1 else m.hi3[k] + .25)
def r7(m, n=20, mult=2.0):
    e = m.hc.ewm(span=n, adjust=False).mean(); u, d = e + mult * m.hatr, e - mult * m.hatr; s = np.where((m.hc > u) & (m.hc.shift() <= u.shift()), 1, np.where((m.hc < d) & (m.hc.shift() >= d.shift()), -1, 0)); S = dict(zip(m.hc.index, s)); E = e.to_dict()
    for k in range(m.n):
        for j in range(5, LASTJ + 1, 12):                              # columns 5, 17 ... close at 10:00, 11:00 ... 15:00
            t = int(m.B.t[k, j]) // 3600 * 3600; g = S.get(t, 0)
            if g: yield k, j, int(g), E[t]; break
def r8(m, q=.25):
    for k in range(m.n):
        if m.pwl[k] < m.O[k, 0] < m.pwh[k] and np.isfinite(m.adr14[k]):
            f = first(m, k, 0, LASTJ, m.pwh[k], m.pwl[k])
            if f: yield k, f[0], f[1], ("d", q * m.adr14[k])
def r9(m, n=2, lv=None):
    for k in range(1, m.n):
        h, l = m.dh[k - 1], m.dl[k - 1]; c = m.C[k, 5::6]
        for i in range(n - 1, 11):
            w = c[i - n + 1:i + 1]; d = 1 if (w > h).all() else -1 if (w < l).all() else 0
            if d:
                a, z = 6 * (i - n + 1), 6 * i + 6
                if lv is None: st = m.L[k, a:z].min() - .25 if d == 1 else m.H[k, a:z].max() + .25
                else: st = (h if d == 1 else l) - d * lv * m.atr[k]
                yield k, z - 1, d, st; break
def r10(m, sd=2.0, j0=5):
    for k in range(m.n):
        for j in range(j0, LASTJ + 1):
            x = m.C[k, j] - m.vw[k, j]
            if abs(x) > sd * m.vsd[k, j] > 0: yield k, j, (1 if x > 0 else -1), m.vw[k, j]; break


IDEAS = [("R1", "Fisher ACD A", r1, [dict(a=x) for x in (.05, .15, .2)] + [dict(nb=x) for x in (2, 4, 6)]), ("R2", "Dual Thrust", r2, [dict(K_=x) for x in (.3, .4, .6, .7)] + [dict(n=x) for x in (3, 5)]),
         ("R3", "Trend day after first hour", r3, [dict(q=x) for x in (.1, .2, .25, .3)]), ("R4", "New extreme at lunch", r4, [dict(end=x) for x in (41, 53)] + [dict(back=x) for x in (6, 18)]),
         ("R5", "Lunch-range break", r5, [dict(z=x) for x in (42, 54)] + [dict(a=x) for x in (24, 36)]), ("R6", "London into New York", r6, [dict(q=x) for x in (.15, .2, .3, .35)]),
         ("R7", "Keltner break, 1-hour", r7, [dict(n=x) for x in (10, 30, 50)] + [dict(mult=x) for x in (1.5, 2.5, 3.)]), ("R8", "Prior-week high/low break", r8, [dict(q=x) for x in (.15, .2, .3, .4)]),
         ("R9", "Dalton acceptance", r9, [dict(n=x) for x in (1, 3)] + [dict(lv=x) for x in (.1, .2)]), ("R10", "VWAP 2-sigma break", r10, [dict(sd=x) for x in (1.5, 2.5, 3.)] + [dict(j0=x) for x in (11, 17)])]


def trades(m, fn, late=0, **kw):
    T = []
    for k, j, d, st in fn(m, **kw):
        j2 = j + late
        if j2 + 1 >= 77: continue
        e0 = m.O[k, j + 1]; e = m.O[k, j2 + 1]; stop = e0 - d * st[1] if isinstance(st, tuple) else float(st)
        if not np.isfinite(stop): continue
        if (e0 - stop) * d < m.minstop: stop = e0 - d * m.minstop
        t = K.walk(m.B, k, j2, d, stop)
        if t is None: continue
        o = K.walk(m.B, k, j2, -d, e + d * t["risk"]); t["opp"] = K.usd(o, pv=m.pv); T.append(t)
    return T


def twins(m, T, n=400, seed=5):
    """Random bar 10:00-14:30 and random side, same days, same stop size, out 15:55; share of draws that make as much, 2021-25 and all."""
    r = np.random.default_rng(seed); o = K.mask(m.B, "2021-10-01", "2025-12-31"); SL = [j for j in K.S.CHECKS if 5 <= j <= 59]; k = np.array([t["k"] for t in T]); W = np.zeros((2, len(T), len(SL)))
    for i, t in enumerate(T):
        for x, j in enumerate(SL):
            e = m.O[t["k"], j + 1]
            for y, d in enumerate((1, -1)): W[y, i, x] = K.usd(K.walk(m.B, t["k"], j, d, e - d * t["risk"]), pv=m.pv)
    I = np.arange(len(T)); v = np.array([K.usd(t, pv=m.pv) for t in T]); X = np.array([W[r.integers(0, 2, len(T)), I, r.integers(0, len(SL), len(T))] for _ in range(n)])
    return [round(float((1 + (X[:, s].sum(1) >= v[s].sum()).sum()) / (n + 1)), 3) for s in (o[k], np.ones(len(T), bool))]


def evals(m, T, v, a="2021", z="2027", n=4000, H=252, seed=3, goal=3000, room=2000):
    """Fresh Builder 50K at 1 micro: pass +$3,000, end-of-day trailing $2,000 floor that stops at +$100, open losses count. (pass %, median sessions, blown %)"""
    ks = [k for k in range(m.n) if a <= m.B.days[k] <= z]; D = {k: (0., 0.) for k in ks}; r = np.random.default_rng(seed)
    for t, u in zip(T, v):
        if t["k"] in D: c, lo = D[t["k"]]; D[t["k"]] = (c + u, min(lo, c + min(u, t["mae"] * m.pv - 4.4)))
    P = np.array([D[k] for k in ks]); s = r.integers(0, len(ks) - 5, (n, H // 5 + 1)); ix = (s[:, :, None] + np.arange(5)).reshape(n, -1)[:, :H]; c, lo = P[ix, 0], P[ix, 1]
    eq = np.cumsum(c, 1); pv = np.c_[np.zeros(n), eq[:, :-1]]; fl = np.minimum(100, np.maximum.accumulate(np.c_[np.zeros(n), eq[:, :-1]], 1) - room); dead = pv + lo <= fl; win = eq >= goal
    fd = np.where(dead.any(1), dead.argmax(1), 9999); fw = np.where(win.any(1), win.argmax(1), 9999); ps = fw < fd
    return [round(100 * float(ps.mean()), 1), int(np.median(fw[ps]) + 1) if ps.any() else None, round(100 * float(((fd < 9999) & ~ps).mean()), 1)]


def one(i):
    id_, nm, fn, nbs = IDEAS[i]; m = NQ; T = trades(m, fn); v = np.array([K.usd(t) for t in T]); s = SC.standard(m.B, T, v, 200); tab = K.table(m.B, T, v)
    three = s["ok"][1] and s["ok"][2] and s["ok"][3]; verdict = "PASS" if s["pass"] else "WATCH" if three and s["t"] >= 1 else "NO"
    D = K.daily(m.B, T, v); nb = []
    for kw in nbs: t2 = trades(m, fn, **kw); x = K.table(m.B, t2, [K.usd(t) for t in t2]); nb.append(dict(kw=kw, n=x["all"]["n"], net21=x["2021-25"]["net"], net26=x["2026"]["net"], pf=x["all"]["pf"]))
    lt = trades(m, fn, late=1); lv = K.table(m.B, lt, [K.usd(t) for t in lt]); w = [K.usd(t, K.WORST) for t in T]; wt = K.table(m.B, T, w); te = trades(ES, fn); et = K.table(ES.B, te, [K.usd(t, pv=5.0) for t in te])
    R = v / (np.array([t["risk"] for t in T]) * 2); ml = SC.mill(m.B, K.daily(m.B, T, R), T, R, json.load(open(os.path.join(K.HERE, "sims_meta.json"))))
    with open(os.path.join(K.HERE, f"trades_{id_}.csv"), "w", newline="") as f:
        c = csv.writer(f); c.writerow("time_in_et,time_out_et,side,entry,exit,stop_points,why,usd_1mnq_real_fills".split(","))
        for t, u in zip(T, v):
            q = lambda j: pd.Timestamp(int(m.B.t[t["k"], j]), unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"); c.writerow([q(t["j"] + 1), q(t["jx"]), "long" if t["d"] == 1 else "short", round(t["e"] + t["d"], 2), round(t["x"], 2), round(t["risk"], 2), t["why"], round(u, 2)])
    return dict(id=id_, name=nm, tab=tab, std=s, verdict=verdict, mill=ml, neighbours=nb, late={x: lv[x]["net"] for x in ("2021-25", "2026")}, worst={x: wt[x]["net"] for x in ("2021-25", "2026")}, es={x: [et[x]["n"], et[x]["net"], et[x]["pf"]] for x in ("2025", "2026")},
                twins=twins(m, T), corr_noise=round(float(np.corrcoef(D, NOISE)[0, 1]), 2), eval_all=evals(m, T, v), eval_noedge=evals(m, T, v - v.mean()), eval_2526=evals(m, T, v, "2025"), stop=round(float(np.median([t["risk"] for t in T])), 1), day=[round(float(x), 2) for x in D])


NQ = ES = NOISE = None
def boot():
    global NQ, ES, NOISE
    import known as KN
    NQ, ES = M("NQ"), M("ES"); T = KN.noise(); NOISE = K.daily(NQ.B, T, [K.usd(t) for t in T])


def show(r):
    a = r["tab"]; s = r["std"]; f = lambda x: f"{x['net']:+7,d} pf{x['pf']:5.2f}"
    print(f"{r['id']:4s}{r['name'][:27]:28s}{a['all']['n']:5d}t {a['all']['wk']:4.1f}/wk win {a['all']['win']:4.0f}% | 21-25 {f(a['2021-25'])} ${a['2021-25']['mo']:4d}/mo | 26H1 {f(a['26H1'])} | 26H2 {f(a['26H2'])} | dd {a['all']['dd']:5d} | t {s['t']:5.2f} side p {s['p_twin']:.3f} rnd p {r['twins']} wo10 {s['wo10']:+6d} | nb {sum(x['net21'] > 0 for x in r['neighbours'])}/{len(r['neighbours'])} & 26 {sum(x['net26'] > 0 for x in r['neighbours'])} | late {r['late']['2021-25']:+d}/{r['late']['2026']:+d} | worst {r['worst']['2021-25']:+d}/{r['worst']['2026']:+d} | ES {r['es']['2025'][1]:+d}/{r['es']['2026'][1]:+d} | c {r['corr_noise']} | eval {r['eval_all']} no-edge {r['eval_noedge']} | {r['verdict']}")


if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"; boot()
    with mp.get_context("fork").Pool(4) as P: out = P.map(one, range(10), chunksize=1)
    for r in out: show(r)
    json.dump(out, open(os.path.join(K.HERE, "ten.json"), "w"), default=float)
