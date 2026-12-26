"""s-days addendum A (PREREG.md): pairs, bigger on good days, drawdown only, the trap, no peeking. -> more.json. Research only."""
import itertools
import json
import os

import numpy as np
import pandas as pd

import cells as C
import run as R

HERE = R.HERE


def pairs(G, n=500):
    """All pairs: a pair is known at the later of its two clocks."""
    I = np.array(list(itertools.combinations(range(len(G.names)), 2)))
    X = G.X.astype(np.float32)
    late = G.lateC[I[:, 0]] | G.lateC[I[:, 1]]

    def cross(v, ix):
        M = (X[ix] * v[ix, None].astype(np.float32)).T @ X[ix]
        return M[I[:, 0], I[:, 1]]

    def score(p):
        g = np.stack([-np.where(late, cross(G.D["A", "late"][p], ix), cross(G.D["A", "all"][p], ix)) for ix in G.per], 1)
        k = np.where(late, cross((G.N["late"][p] > 0) * 1.0, slice(None)), cross((G.N["all"][p] > 0) * 1.0, slice(None)))
        nt = np.stack([np.where(late, cross(G.N["late"][p], ix), cross(G.N["all"][p], ix)) for ix in G.per], 1)
        sd = np.where(late, G.D["A", "late"][G.N["late"] > 0].std(), G.D["A", "all"][G.N["all"] > 0].std())
        ok = (nt.sum(1) >= 30) & (nt[:, 1:] >= 3).all(1)
        return g, np.where(ok, g.sum(1) / (sd * np.sqrt(np.maximum(k, 1))), -9), ok, nt
    p0 = np.arange(len(X))
    g, z, ok, nt = score(p0)
    rng = np.random.default_rng(31)
    mz, nb = [], []
    for _ in range(n):
        gg, zz, kk, _nt = score(G.slide(rng))
        mz.append(zz.max())
        nb.append(int(((gg > 0).all(1) & kk).sum()))
    nm = lambda j: f"{G.names[I[j, 0]]} + {G.names[I[j, 1]]}"
    real = (g > 0).all(1) & ok
    return {"pairs_tested": int(ok.sum()), "best_z": round(float(z.max()), 2), "z95": round(float(np.quantile(mz, .95)), 2), "p_best": round(float((np.array(mz) >= z.max()).mean()), 3),
            "better_in_all_3": int(real.sum()), "luck_mid": int(np.median(nb)), "luck_90": [int(v) for v in np.quantile(nb, (.05, .95))],
            "p_count": round(float((np.array(nb) >= real.sum()).mean()), 3),
            "top": [{"pair": nm(j), "z": round(float(z[j]), 2), "gain": [round(float(v)) for v in g[j]], "trades": [int(v) for v in nt[j]]} for j in np.argsort(-z)[:8]],
            "top_all3": [{"pair": nm(j), "z": round(float(z[j]), 2), "gain": [round(float(v)) for v in g[j]], "trades": [int(v) for v in nt[j]]}
                         for j in sorted(np.flatnonzero(real), key=lambda j: -z[j])[:8]]}


def bigger(G):
    g, z = G.score()
    use = z > -9
    rng = np.random.default_rng(32)
    m = np.array([min(zz[zz > -9]) for zz in (G.score(G.slide(rng))[1] for _ in range(2000))])
    i = int(np.where(use, z, 9).argmin())

    def sel(p):
        out = np.zeros(3)
        cs = {nm: [np.cumsum(G.X * v[p][:, None], axis=0) for v in (G.N[nm], G.D["A", nm], G.Q[nm])] for nm in ("all", "late")}
        pk = {}
        for mo in dict.fromkeys(G.month):
            if mo < R.WF0[:7]:
                continue
            ix = np.flatnonzero(G.month == mo)
            n, s, q = (np.where(G.lateC, cs["late"][j][ix[0] - 1], cs["all"][j][ix[0] - 1]) for j in range(3))
            nn = np.maximum(n, 2)
            mu = s / nn
            t = mu / np.sqrt(np.maximum((q - nn * mu ** 2) / (nn - 1), 1e-9) / nn)
            on = (n >= 30) & (t >= 2)
            pk[mo] = [G.names[a] for a in np.flatnonzero(on)]
            a_ = G.X[np.ix_(ix, on & ~G.lateC)].any(1)
            l_ = ~a_ & G.X[np.ix_(ix, on & G.lateC)].any(1)
            add = 0.5 * (a_ * G.D["A", "all"][p][ix] + l_ * G.D["A", "late"][p][ix])
            out[0 if mo < "2026" else 1 if mo < "2026-07" else 2] += add.sum()
        return out, pk
    real, pk = sel(np.arange(len(G.days)))
    null = np.array([sel(G.slide(rng))[0].sum() for _ in range(300)])
    return {"best_cell": G.names[i], "z": round(float(z[i]), 2), "luck_z05": round(float(np.quantile(m, .05)), 2), "p": round(float((m <= z[i]).mean()), 3),
            "selector_extra": [round(float(v)) for v in real], "selector_p": round(float((null >= real.sum()).mean()), 3), "luck_mid": round(float(np.median(null))),
            "picks": {k: v for k, v in pk.items() if k[-2:] in ("01", "07")}}


def drawdown(G, n=1000):
    def dds(p):
        a, l = G.D["A", "all"][p][:, None], G.D["A", "late"][p][:, None]
        V = np.where(G.lateC, a - l * G.X, a * (1 - G.X))
        c = np.vstack([np.zeros(V.shape[1]), np.cumsum(V, 0)])
        return (np.maximum.accumulate(c, 0) - c).max(0)
    base = lambda p: float((lambda c: (np.maximum.accumulate(c) - c).max())(np.r_[0, np.cumsum(G.D["A", "all"][p])]))
    p0 = np.arange(len(G.days))
    b0, d0 = base(p0), dds(p0)
    g, _ = G.score()
    rng = np.random.default_rng(33)
    null = []
    for _ in range(n):                                        # slide the FACTS, keep the trade order: the live drawdown stays the same
        p = G.slide(rng)
        X, G.X = G.X, G.X[p]
        null.append(dds(p0))
        G.X = X
    null = np.array(null)
    cheap = (g[:, 1:] > -1000).all(1)
    rows = {c: {"dd": round(float(d0[i])), "luck_mid_dd": round(float(np.median(null[:, i]))), "p": round(float((null[:, i] <= d0[i]).mean()), 3), "gain": [round(float(v)) for v in g[i]],
                "cheap": bool(cheap[i])} for i, c in enumerate(G.names)}
    return {"live_dd": round(b0), "best": G.names[int(d0.argmin())], "best_dd": round(float(d0.min())), "p_best_of_list": round(float((null.min(1) <= d0.min()).mean()), 3),
            "useful": sorted([c for c in rows if rows[c]["cheap"] and rows[c]["p"] < .05]), "lowest": dict(sorted(rows.items(), key=lambda kv: kv[1]["dd"])[:8]), "cheap": {c: r for c, r in rows.items() if r["cheap"]}}


def trap(t, G):
    S = {"2021-23": ("2021-10-18", "2023-12-31"), "2024-25": ("2024-01-01", "2025-12-31"), "2026H1": R.PER["2026H1"], "2026H2": R.PER["2026H2"]}
    M, K = {}, {}
    for k, (a, z) in S.items():
        ix = np.flatnonzero((G.days >= a) & (G.days <= z))
        s = np.where(G.lateC, G.D["A", "late"][ix] @ G.X[ix], G.D["A", "all"][ix] @ G.X[ix])
        n = np.where(G.lateC, G.N["late"][ix] @ G.X[ix], G.N["all"][ix] @ G.X[ix])
        base = np.where(G.lateC, G.D["A", "late"][ix].sum() / G.N["late"][ix].sum(), G.D["A", "all"][ix].sum() / G.N["all"][ix].sum())
        M[k] = np.where(n >= 5, s / np.maximum(n, 1) - base, np.nan)       # $ a trade against the average trade of that period
        K[k] = -s
    F = pd.DataFrame(M, index=G.names)
    top = {}
    for k in S:
        b = np.argsort(-K[k])[:5]
        top[k] = {"best5": [G.names[i] for i in b], "gain_where_picked": round(float(K[k][b].mean())), "gain_elsewhere": {j: round(float(K[j][b].mean())) for j in S if j != k}}
    return {"rank_corr": F.corr("spearman").round(2).to_dict(), "pick_then_check": top}


def no_peek(n=40, seed=34):
    """Facts rebuilt from data cut at the clock: 18:00 (first bar only) / 01:59 / 09:29. Daily files cut to rows dated before the session."""
    X, ck = C.cells()
    raw, H = C.H.load_bars("NQ", "5m"), C.H.load_bars
    rng = np.random.default_rng(seed)
    bad, done = [], 0
    for d in sorted(rng.choice(len(X), n, replace=False)):
        day = X.index[d]
        dd = raw[(raw.index >= day.tz_localize("America/New_York") - pd.Timedelta(days=560)) & (raw["day"] <= day)]
        for c, stop in (("P", None), ("A", 120), ("O", 570)):
            same = dd["day"] == day
            m = dd["mod"]
            keep = ~same | ((m >= 1080) | (m < stop) if stop else (np.cumsum(same.to_numpy()) == 1))
            C.H.load_bars = lambda *a, _x=dd[keep]: _x
            try:
                f, B, _ = C.facts()
                f0, B0, _ = FULL
                cols = {"P": C.CONT_P, "A": C.CONT_A, "O": C.CONT_O}[c]
                for k in cols:
                    a, b = f.loc[day, k], f0.loc[day, k]
                    done += 1
                    if not (np.isnan(a) and np.isnan(b)) and not np.isclose(a, b, rtol=1e-9, atol=1e-9):
                        bad.append([str(day.date()), k, float(a), float(b)])
                for k in B:
                    if ck[k] == c:
                        done += 1
                        if bool(B[k][-1]) != bool(B0[k][FULLDAYS.get_loc(day)]):
                            bad.append([str(day.date()), k])
            finally:
                C.H.load_bars = H
    return {"sessions": n, "facts_checked": done, "different": bad[:10], "n_different": len(bad)}


if __name__ == "__main__":
    t, live, W = R.load_book()
    X, clock = C.cells()
    G = R.Grid(t, R.with_holidays(X, t), clock)
    FULL = C.facts()
    FULLDAYS = FULL[0].index
    out = {"A5_no_peek": no_peek()}
    print(out["A5_no_peek"], flush=True)
    for k, f in (("A1_pairs", lambda: pairs(G)), ("A2_bigger", lambda: bigger(G)), ("A3_drawdown", lambda: drawdown(G)), ("A4_trap", lambda: trap(t, G))):
        out[k] = f()
        print(k, json.dumps(out[k]), flush=True)
    json.dump(out, open(os.path.join(HERE, "more.json"), "w"), indent=1)
