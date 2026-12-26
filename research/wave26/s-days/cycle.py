"""s-days addendum B (PREREG.md): three-day cycle and a selector that forgets. -> cycle.json. Research only."""
import json
import os
from multiprocessing import Pool

import numpy as np
import pandas as pd

import cells as C
import run as R


def cycle_cells(days):
    g = C.H.load_bars("NQ", "5m")
    g = g[g.rth & (g["day"].dt.dayofweek < 5)].groupby("day")["close"].last()
    n = np.arange(len(g))
    out = {f"count_{k + 1}": pd.Series(n % 3 == k, g.index) for k in range(3)}
    for nm, hit in (("low", g <= g.rolling(10).min()), ("high", g >= g.rolling(10).max())):
        last = pd.Series(np.where(hit, n, np.nan), g.index).ffill().shift(1)       # last hit known at the prior close
        for k in (1, 2, 3):
            out[f"{k}_after_{nm}"] = (n - last) == k
    return pd.DataFrame(out).reindex(days, fill_value=False).astype(bool)


def forget(G, tcut, p, win=250, nmin=15):
    p = np.arange(len(G.days)) if p is None else p
    cs = {nm: [np.vstack([np.zeros(G.X.shape[1]), np.cumsum(G.X * v[p][:, None], 0)]) for v in (G.N[nm], G.D["A", nm], G.Q[nm])] for nm in ("all", "late")}
    gain = np.zeros(len(p))
    for m in dict.fromkeys(G.month):
        if m < R.WF0[:7]:
            continue
        ix = np.flatnonzero(G.month == m)
        e, s0 = ix[0], max(0, ix[0] - win)
        n, s, q = (np.where(G.lateC, cs["late"][j][e] - cs["late"][j][s0], cs["all"][j][e] - cs["all"][j][s0]) for j in range(3))
        nn = np.maximum(n, 2)
        mu = s / nn
        t = mu / np.sqrt(np.maximum((q - nn * mu ** 2) / (nn - 1), 1e-9) / nn)
        on = (n >= nmin) & (mu < 0) & (t <= tcut)
        a = G.X[np.ix_(ix, on & ~G.lateC)].any(1)
        l = ~a & G.X[np.ix_(ix, on & G.lateC)].any(1)
        gain[ix] = -(a * G.D["A", "all"][p][ix] + l * G.D["A", "late"][p][ix])
    return gain


def one(tc):
    t, _, _ = R.load_book()
    X, clock = C.cells()
    G = R.Grid(t, R.with_holidays(X, t), clock)
    g = forget(G, tc, None)
    rng = np.random.default_rng(41)
    null = np.array([forget(G, tc, G.slide(rng)).sum() for _ in range(300)])
    return str(tc), {"gain": [round(float(g[ix].sum())) for ix in G.per], "p": round(float((null >= g.sum()).mean()), 3), "luck_mid": round(float(np.median(null)))}


if __name__ == "__main__":
    with Pool(3) as P:
        sel = P.map_async(one, (-1.0, -0.5, -1.5))
        t, _, _ = R.load_book()
        X = R.with_holidays(cycle_cells(C.cells()[0].index), t)
        G = R.Grid(t, X, dict.fromkeys(X.columns, "P"))
        g, z = G.score()
        gB, _ = G.score(k="B")
        lk, _ = R.luck(G, 2000, seed=40)
        out = {"cycle": {c: {"gainA": [round(float(v)) for v in g[i]], "gainB": [round(float(v)) for v in gB[i]], "z": round(float(z[i]), 2)} for i, c in enumerate(G.names)},
               "cycle_luck": lk, "forgetting_selector": dict(sel.get())}
    json.dump(out, open(os.path.join(R.HERE, "cycle.json"), "w"), indent=1)
    print(json.dumps(out, indent=0))
