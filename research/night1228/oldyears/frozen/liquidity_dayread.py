"""stage G: the noise area reads the day, the sweep times the entry (addendum 4). python -X utf8 dayread.py -> dayread.json"""
import json, os, pickle, sys
import numpy as np
import liq as E, grid as R, checks as K, extra as X
sys.path.insert(0, os.path.join(E.ROOT, "tools")); import div_search as S

def states(m, sym="NQ", vm=1.0, B=None):
    """per bar: trend side at the last half-hour check (0 inside the band, nan before 10:00 / no band), and the band of that side"""
    if B is not None: pass
    elif sym == "NQ": B = S.D()
    else:
        rd = S.pd.read_csv; S.pd.read_csv = lambda p, *a, **k: rd(p.replace("NQ_5m", "ES_5m") if isinstance(p, str) else p, *a, **k)
        try: B = S.Days()
        finally: S.pd.read_csv = rd
    ix = {d: k for k, d in enumerate(m.days)}; st = np.full(m.n, np.nan); back = np.zeros((m.n, 2), bool)
    for q, d in enumerate(B.days):
        k = ix.get(d)
        if k is None: continue
        a = m.at(k, 930)
        for n, j in enumerate(S.CHECKS):
            if j < 5: continue
            lv = S.na_levels(B, q, j, vm, 14)
            if lv is None: break
            assert m.c[a + j] == B.C[q, j]
            z = S.CHECKS[n + 1] if n + 1 < len(S.CHECKS) else 78; c = m.c[a + j]
            st[a + j:a + z] = 1 if c > lv[0] else -1 if c < lv[1] else 0          # known at the close of bar j
            back[a + j] = (c <= lv[0], c >= lv[1])                                 # a long / a short is back inside at this check
    return st, back

def fr(m, nb):
    """strict swings with nb bars on each side"""
    if nb == 2: return m.sw
    memo = m.__dict__.setdefault("_fr", {})
    if nb not in memo:
        hi, lo = np.ones(m.n, bool), np.ones(m.n, bool)
        for s in range(1, nb + 1):
            hi[s:] &= m.h[s:] > m.h[:-s]; hi[:-s] &= m.h[:-s] > m.h[s:]; lo[s:] &= m.l[s:] < m.l[:-s]; lo[:-s] &= m.l[:-s] < m.l[s:]
        hi[:nb] = hi[-nb:] = lo[:nb] = lo[-nb:] = False; memo[nb] = {1: np.flatnonzero(hi), -1: np.flatnonzero(lo)}
    return memo[nb]

def dips(m, st, entry="R", with_trend=True, wait=12, nb=2):
    """swing (2 bars each side, made since 09:30, untouched) taken against the trend, then a close back -> go with the trend"""
    out = []
    for k in range(m.first, len(m.days)):
        a, z = m.at(k, 930), min(m.eod[k], m.de[k] - 1)
        if z - a < 12 or not np.isfinite(st[a:z]).any(): continue
        for s in (1, -1):                                       # s = trade side; the swing taken is a low for a long
            lo, hi, c = (m.l, m.h, m.c) if s == 1 else (-m.h, -m.l, -m.c); piv, opp = fr(m, nb)[-s], fr(m, nb)[s]
            P = [p for p in piv[(piv >= a + nb) & (piv < z)]]; act = None; live = []; q = 0
            for j in range(a + 5, z):
                while q < len(P) and P[q] + nb < j: live.append(P[q]); q += 1     # confirmed by bars closed before j
                if act is None:
                    if live and lo[j] <= lo[live[-1]] - E.TICK + 1e-9: act = [j, lo[live[-1]], lo[j], j]; live = [p for p in live if lo[p] < lo[j]]
                    else:
                        continue
                if j - act[0] >= wait: act = None; continue
                if lo[j] < act[2]: act[2:] = [lo[j], j]
                live = [p for p in live if lo[p] < act[2]]
                if c[j] > act[1] + 1e-9:
                    if entry == "M":
                        r = opp[(opp < act[3]) & (opp + nb <= j)]
                        if not len(r) or not c[j] > hi[r[-1]] + 1e-9: continue
                    if m.e[j + 1] <= E.E1500 and st[j] == (s if with_trend else -s): out.append((j, s, (act[2] - E.TICK) * s, "DIP"))
                    act = None
    return sorted(out)

def cut(m, W, back, cost=E.MID):
    """out at the first half-hour check that closes back inside the band (next open, 1 tick worse)"""
    out = []
    for w in W:
        c = 0 if w["s"] == 1 else 1; b = np.flatnonzero(back[w["i"]:w["x"], c]); w = dict(w)
        if len(b):
            x = w["i"] + int(b[0]) + 1
            if x < w["x"] or (x == w["x"] and w["why"] != "TIME"):
                px = m.o[x] - w["s"] * cost[2] * E.TICK; seg = slice(w["i"], x); adv = w["fill"] - m.l[seg].min() if w["s"] == 1 else m.h[seg].max() - w["fill"]
                pts = (px - w["fill"]) * w["s"]; w.update(x=x, px=px, why="BAND", pts=pts, usd=pts * m.pv - E.COMM, low=min(pts, -adv) * m.pv - E.COMM)
        out.append(w)
    return out

def book(m, sig, how, n, back, cost=E.MID, late=0):
    if how != "BAND": return E.run(m, sig, how, n, cost, late)
    out, busy, cnt = [], -1, {}
    for q in sig:                                               # one position at a time with the earlier exit
        k = m.di[q[0]]
        if q[0] + 1 + late <= busy or cnt.get(k, 0) >= n: continue
        W = cut(m, E.run(m, [q], "EOD", 1, cost, late), back, cost)
        if W: out += W; busy = W[0]["x"]; cnt[k] = cnt.get(k, 0) + 1
    return out

HEAD = "G2|R|EOD|2"
def build(m, st, back, cost=E.MID, late=0, only=None):
    out = {}; D = {en: dips(m, st, en) for en in (("R",) if only else ("R", "M"))}
    for en in D:
        for how in ("EOD", "2R", "BAND"):
            for n in (1, 2):
                nm = f"G2|{en}|{how}|{n}"
                if only in (None, nm): out[nm] = book(m, D[en], how, n, back, cost, late)
    if only: return out
    f = [q for q in E.signals(m) if st[q[0]] == 0]; out["G1|range day|2R"] = E.run(m, f, "2R", 2, cost, late); out["G1|range day|EOD"] = E.run(m, f, "EOD", 2, cost, late)
    out["G3|against the trend|EOD|2"] = E.run(m, dips(m, st, "R", False), "EOD", 2, cost, late); return out

if __name__ == "__main__":
    m, es = E.Mkt("NQ"), E.Mkt("ES"); st, back = states(m); se, be = states(es, "ES"); W = build(m, st, back); G = {k: E.table(m, v) for k, v in W.items()}
    for k in G: print(f"{k:28s}", X.line(G[k]))
    h = W[HEAD]; print("\nheadline G by year", {s: (v["n"], v["net"], v["pf"], v["dd"], v["lose_mo"]) for s, v in G[HEAD].items()})
    out = dict(grid=G); g = lambda V, mm=m: {s: (v["n"], v["net"], v["pf"]) for s, v in E.table(mm, V).items() if s in ("2021-25", "2026 Jan-Jun", "2026 Jul-Dec", "all")}
    out["worst"] = g(build(m, st, back, E.WORST, 0, HEAD)[HEAD]); out["late"] = g(build(m, st, back, E.MID, 1, HEAD)[HEAD]); out["ES"] = g(build(es, se, be, E.MID, 0, HEAD)[HEAD], es)
    x = np.sort([w["usd"] for w in h if m.days[w["k"]] < "2026"]); out["no_best10"] = round(x[:-10].sum()); out["t"] = round(x.mean() / x.std(ddof=1) * len(x) ** .5, 2)
    R.M = m; K.G = dict(W={"G": h}); T = K.twins("G"); real = [sum(w["usd"] for w in h if a <= m.days[w["k"]] <= z) for _, a, z in X.SP]; real.append(sum(real))
    for nm, tw in zip(("same_day (void: it knows the day trended)", "other_day"), T): out[nm] = dict(mean=[round(v) for v in tw.mean(0)], p=[round((1 + int((tw[:, q] >= real[q]).sum())) / 401, 3) for q in range(4)])
    for k in ("worst", "late", "ES", "no_best10", "t", "other_day"): print(k, out[k])
    json.dump(out, open(os.path.join(E.HERE, "dayread.json"), "w"), indent=0, default=float); pickle.dump(W, open(f"{R.CACHE}/dayread.pkl", "wb"))
