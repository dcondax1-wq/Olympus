"""Which coin-flip test is honest? Fake markets with no edge, and with a planted one (PREREG addendum 3). python -X utf8 fair.py -> fair.json (4 processes, under a minute)"""
import json, math, os, sys
import multiprocessing as mp
import numpy as np
from numba import njit
import core as K, ten as X
B = K.days("NQ"); ND = len(B.days); O, H, L, C = B.O, B.H, B.L, B.C; PC = np.c_[O[:, :1], C[:, :-1]]
GO, GH, GL, GC = O - PC, H - PC, L - PC, C - PC; DR = 300; JUDGES = ("M", "SD", "SS", "LS", "LR", "BS"); NW = 400


@njit(cache=True)
def world(GO, GH, GL, GC, P0, F):
    n, m = GO.shape; o = np.empty((n, m)); h = o.copy(); l = o.copy(); c = o.copy()
    for k in range(n):
        p = P0[k]
        for j in range(m):
            f = F[k, j]; o[k, j] = p + f * GO[k, j]; c[k, j] = p + f * GC[k, j]
            if f > 0: h[k, j] = p + GH[k, j]; l[k, j] = p + GL[k, j]
            else: h[k, j] = p - GL[k, j]; l[k, j] = p - GH[k, j]
            p = c[k, j]
    return o, h, l, c


@njit(cache=True)
def pts(o, h, l, k, j, d, q, e_, s_, x_):
    """in at the open of j+1, stop q away, out at the 15:55 open; e_ / s_ / x_ = points of cost at entry, stop, close (0 = before costs)"""
    e = o[k, j + 1]; st = e - d * q
    for x in range(j + 1, 77):
        if (d == 1 and l[k, x] <= st) or (d == -1 and h[k, x] >= st):
            px = min(o[k, x], st) if d == 1 else max(o[k, x], st); return (px - e) * d - e_ - s_
    return (o[k, 77] - e) * d - e_ - x_


@njit(cache=True)
def signals(o, h, l, c, adr, a, nb):
    n = len(o); K_ = np.empty(n, np.int64); J = K_.copy(); D = K_.copy(); Q = np.empty(n); z = 0
    for k in range(n):
        if not np.isfinite(adr[k]): continue
        hi = h[k, :nb].max(); lo = l[k, :nb].min(); A = a * adr[k]
        for j in range(nb, 66):
            d = 1 if c[k, j] > hi + A else (-1 if c[k, j] < lo - A else 0)
            if d:
                e = o[k, j + 1]; K_[z], J[z], D[z] = k, j, d; Q[z] = max(10., (e - lo if d == 1 else hi - e) + .25); z += 1; break
    return K_[:z], J[:z], D[:z], Q[:z]


@njit(cache=True)
def draws(o, h, l, k, j, d, q, kind, n, seed, e_, s_, x_):
    np.random.seed(seed); R = np.zeros(n); ND = len(o)
    for r in range(n):
        for i in range(len(k)):
            kk, jj, dd = k[i], j[i], d[i]
            if kind >= 3:                                              # LS, LR, BS: another day
                s = np.random.randint(1, 21); s = -s if kind == 5 and np.random.random() < .5 else s; kk = kk + s
                if kk >= ND or kk < 0: kk = k[i]
            if kind in (1, 2, 4): jj = np.random.randint(5, 60)
            if kind in (1, 4): dd = 1 if np.random.random() < .5 else -1
            R[r] += pts(o, h, l, kk, jj, dd, q[i], e_, s_, x_)
    return R


def judge(W, S, side, seed):
    o, h, l, c = W; k, j, d, q = S; d = d * side; out = {}
    for nm, cost in (("gross", (0., 0., 0.)), ("net", (1.95, .5, .25))):          # 4 ticks + $1.90 of commission in, 2 ticks on a stop, 1 at the close
        v = np.array([pts(o, h, l, a, b, s, r, *cost) for a, b, s, r in zip(k, j, d, q)]); u = np.array([pts(o, h, l, a, b, -s, r, *cost) for a, b, s, r in zip(k, j, d, q)]); act = v.sum()
        g = (v - u) / 2; out[nm, "M"] = (K.norm_sf(g.sum() / math.sqrt((g ** 2).sum())), 2 * float((v + u).mean() / 2)); out[nm, "pnl"] = (K.pf(v), 2 * float(v.mean()))
        for i, jn in enumerate(JUDGES[1:], 1): n = DR if nm == "net" else 40; R = draws(o, h, l, k, j, d, q, i, n, seed + i, *cost); out[nm, jn] = ((1 + (R >= act).sum()) / (n + 1), 2 * float(R.mean() / len(k)))
    return out


def part(a):
    seed, n, A_, Q0 = a; r = np.random.default_rng(seed); P0 = O[:, 0].astype(float); res = []
    for w in range(n):
        F = r.integers(0, 2, O.shape) * 2 - 1; W = world(GO, GH, GL, GC, P0, F); rg = W[1].max(1) - W[2].min(1); adr = np.array([rg[k - 30:k].mean() if k >= 30 else np.nan for k in range(ND)]); S = signals(*W, adr, A_, 3); res.append(("breakout", "net", "n", len(S[0]), 0.))
        for nm, s in (("breakout", 1), ("fade", -1)): res += [(nm, *x, *y) for x, y in judge(W, S, s, int(r.integers(1 << 30))).items()]
        for k, j, d, q in zip(*S):                                     # planted: on 13% of signal days the rest of the day goes the trade's way
            if r.random() < Q0 and pts(*W[:3], k, j, d, q, 0., 0., 0.) < pts(*W[:3], k, j, -d, q, 0., 0., 0.): F[k, j + 1:] *= -1
        W = world(GO, GH, GL, GC, P0, F)                               # signals are unchanged: only bars after the signal bar were turned
        S2 = (S[0], S[1], S[2], np.array([max(10., (W[0][k, j + 1] - W[2][k, :3].min() if d == 1 else W[1][k, :3].max() - W[0][k, j + 1]) + .25) for k, j, d in zip(*S[:3])])); res += [("planted breakout", *x, *y) for x, y in judge(W, S2, 1, int(r.integers(1 << 30))).items()]
    return res


SETS = {"every day (A = 0.10)": (.10, .13, (100, 500)), "choosy (A = 0.60)": (.60, .13, (900,))}
if __name__ == "__main__":
    part((1, 1, .10, .13)); import pandas as pd; out = {}               # compile once, then fork
    with mp.get_context("fork").Pool(4) as P:
        for nm, (A_, q, seeds) in SETS.items():
            R = sum(P.map(part, [(sd + i, 25, A_, q) for sd in seeds for i in range(NW // 25)], chunksize=1), []); D = pd.DataFrame(R, columns=["rule", "cost", "judge", "p", "usd"]); o = out[nm] = {"worlds": NW * len(seeds), "trades": int(D[D.judge == "n"].p.mean())}
            for (a, b, c), g in D[D.judge != "n"].groupby(["rule", "cost", "judge"]): o[f"{a} | {b} | {c}"] = dict(pf=round(float(g.p.mean()), 3), usd_a_trade=round(float(g.usd.mean()), 2)) if c == "pnl" else dict(says_good=round(100 * float((g.p <= .05).mean()), 1), random_makes_usd_a_trade=round(float(g.usd.mean()), 2))
            print(nm, o["worlds"], "worlds", o["trades"], "trades", flush=True)
            for k, v in o.items():
                if "|" in k and ("net" in k or "breakout | gross" in k): print("  ", k, v, flush=True)
    json.dump(out, open(os.path.join(K.HERE, "fair.json"), "w"), indent=1)
