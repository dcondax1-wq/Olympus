"""addendum 5: trying to break stage G. python -X utf8 attack.py -> attack.json, trades of the lead in _cache/lead.pkl"""
import json, os, pickle
from multiprocessing import Pool
import numpy as np
import liq as E, grid as R, checks as K, extra as X, dayread as G
LEAD = ("M", "EOD", 2); SP3 = ("2021-25", "2026 Jan-Jun", "2026 Jul-Dec")

def state_twins(m, st, W, n=2000, seed=5):
    """same side, same minute, another day within 40 whose last check was outside the band on that side too; stop x ATR ratio. -> n x (2021-25, H1, H2, all), adds' days"""
    g = np.random.default_rng(seed); F = np.full((len(m.days), 288), -1); F[m.di, m.e // m.tf] = np.arange(m.n); at = m.B.atr; col = np.zeros((n, len(W)), int); fac = np.ones((n, len(W))); thin = 0
    for q, w in enumerate(W):
        e = m.e[w["i"]] // m.tf; ks = np.arange(max(m.first, w["k"] - 40), min(len(m.days), w["k"] + 41)); b = F[ks, e]; j = F[ks, e - 1]
        ok = (b >= 0) & (j >= 0) & (ks != w["k"]); ok[ok] = st[j[ok]] == w["s"]; c = b[ok]; thin += len(c) < 5
        if not len(c): c = np.array([w["i"]])
        col[:, q] = g.choice(c, n); fac[:, q] = at[col[:, q]] / at[w["i"]]
    s = np.tile([w["s"] for w in W], n); r = np.maximum(np.round((np.tile([w["risk"] for w in W], n) * fac.ravel()) * 4) / 4, 1.5); mu = np.tile([w["tgt"][1] if w["tgt"] else 1e6 for w in W], n)
    u = np.nan_to_num(E.walk_many(m, col.ravel(), s, r, mu, np.full(len(s), np.nan))).reshape(n, -1); y = m.days[[w["k"] for w in W]]; per = np.where(y < "2026", 0, np.where(y < "2026-07", 1, 2))
    return np.array([u[:, per == q].sum(1) for q in range(3)] + [u.sum(1)]).T, u, col, thin

def near(a):
    vm, nb = a; st, back = G.states(M, vm=vm); out = {}
    for en in "RM":
        for wt in (6, 12, 24):
            D = G.dips(M, st, en, True, wt, nb)
            for how in ("EOD", "2R", "BAND"): T = E.table(M, G.book(M, D, how, 2, back)); out[f"{en}|{how}|band {vm}|swing {nb}|wait {wt}"] = {s: (T[s]["n"], T[s]["wk"], T[s]["pf"], T[s]["mo"]) if s in T else (0, 0, None, 0) for s in SP3}
    return out

if __name__ == "__main__":
    M = m = R.M = E.Mkt("NQ"); fr = [G.fr(m, n) for n in (1, 3)]; G.S.D(); out = {}
    with Pool(4) as p: N = {k: v for r in p.map(near, [(v, n) for v in (.75, 1., 1.25) for n in (1, 2, 3)], chunksize=1) for k, v in r.items()}
    for en in "RM":
        V = [v for k, v in N.items() if k[0] == en]; c = lambda *s: sum(all(v[x][3] > 0 for x in s) for v in V)
        out["near " + en] = dict(n=len(V), pos_2021_25=c("2021-25"), pos_H1=c(SP3[1]), pos_H2=c(SP3[2]), pos_all_three=c(*SP3), median_mo=[int(np.median([v[s][3] for v in V])) for s in SP3], wk=[min(v["2021-25"][1] for v in V), max(v["2021-25"][1] for v in V)]); print("type", en, out["near " + en])
        for d, i in (("out", 1), ("band", 2), ("swing", 3), ("wait", 4)):
            q = {}; [q.setdefault(k.split("|")[i], []).append([v[s][3] for s in SP3]) for k, v in N.items() if k[0] == en]; print("   by", d, {a: np.median(b, 0).astype(int).tolist() for a, b in q.items()})
    st, back = G.states(m); es = E.Mkt("ES"); se, be = G.states(es, "ES"); g = lambda W, mm=m: {s: (v["n"], v["net"], v["pf"]) for s, v in E.table(mm, W).items()}
    for en in "RM":
        mk = lambda mm, s, b, c=E.MID, l=0: G.book(mm, G.dips(mm, s, en), "EOD", 2, b, c, l); W = mk(m, st, back); x = np.sort([w["usd"] for w in W if m.days[w["k"]] < "2026"]); T, u, col, thin = state_twins(m, st, W); tot = np.array([w["usd"] for w in W]); y = m.days[[w["k"] for w in W]]
        real = [tot[y < "2026"].sum(), tot[(y >= "2026") & (y < "2026-07")].sum(), tot[y >= "2026-07"].sum(), tot.sum()]
        K.G = dict(W={"G": W}); od = K.twins("G")[1]; P = lambda tw: [round((1 + int((tw[:, q] >= real[q]).sum())) / (1 + len(tw)), 4) for q in range(4)]
        o = out["type " + en] = dict(by_year=g(W), t=round(x.mean() / x.std(ddof=1) * len(x) ** .5, 2), worst=g(mk(m, st, back, E.WORST)), late=g(mk(m, st, back, E.MID, 1)), no_best5=round(x[:-5].sum()), no_best10=round(x[:-10].sum()), ES=g(mk(es, se, be), es),
            longs=g([w for w in W if w["s"] == 1]), shorts=g([w for w in W if w["s"] == -1]), real=[round(v) for v in real], same_state=dict(mean=[round(v) for v in T.mean(0)], p=P(T), thin=int(thin)), other_day=dict(mean=[round(v) for v in od.mean(0)], p=P(od)), median_risk=round(2 * float(np.median([w["risk"] for w in W]))))
        print("\n## type", en); [print("  ", k, v) for k, v in o.items()]
    json.dump(dict(out, all_near=N), open(os.path.join(E.HERE, "attack.json"), "w"), indent=0, default=float); pickle.dump((W, u, col), open(f"{R.CACHE}/lead.pkl", "wb"))
