"""addendum 6: three more random checks. python -X utf8 later.py -> later.json   (needs grid, bare, attack caches)
later = same minute, 1 to 20 trading days later, random side (the judge); same day = random time and side; flip = own entry times, side by coin"""
import json, os, pickle
from multiprocessing import Pool
import numpy as np
import liq as E, grid as R
NAMES = ("A simple sweeps", "C night sweep, NY turn", "F LIT without filters", "G trend-day dip, type R", "G trend-day dip, type M")
def job(a):
    name, kind = a; W = B[name]; n = 1000; g = np.random.default_rng(11); N = len(W); k = np.array([w["k"] for w in W]); i = np.array([w["i"] for w in W]); s = np.array([w["s"] for w in W], float); risk = np.array([w["risk"] for w in W]); at = M.B.atr
    P = [w["tgt"] for w in W]; mult = np.array([1e6 if t is None else t[1] if t[0] == "R" else np.nan for t in P]); dist = np.array([abs(w["tp"] - w["fill"]) if t and t[0] == "P" else np.nan for w, t in zip(W, P)])
    side = np.where(g.random((n, N)) < .5, 1., -1.); f = np.ones((n, N)); ok = np.ones((n, N), bool)
    if kind == "later":
        q = k + g.integers(1, 21, (n, N)); ok = q < len(M.days); q = np.minimum(q, len(M.days) - 1); F = np.full((len(M.days), 1440 // M.tf), -1); F[M.di, M.e // M.tf] = np.arange(M.n); b = F[q, np.tile(M.e[i] // M.tf, (n, 1))]; ok &= b >= 0; b = np.where(ok, b, 0); f = np.where(ok, at[b] / at[i], 1.)
    elif kind == "same day": lo, hi = {"A": (480, 1265), "C": (870, 1025), "F": (480, 1260), "G": (965, 1265)}[name[0]]; A = np.array([M.at(d, lo) for d in k]); Z = np.maximum(np.array([M.at(d, hi) for d in k]), A + 1); b = A + (g.random((n, N)) * (Z - A)).astype(int)
    else: b = np.tile(i, (n, 1))
    r = np.maximum(np.round(risk * f * 4) / 4, 1.5); y = M.days[k]; per = np.where(y < "2026", 0, np.where(y < "2026-07", 1, 2)); o = {}
    for nm, c in (("free", (0, 0, 0)), ("paid", E.MID)):
        u = E.walk_many(M, b.ravel(), side.ravel(), r.ravel(), np.tile(mult, n), (dist * f).ravel(), c).reshape(n, N); u[~ok] = np.nan
        if nm == "free": o["before costs, $ a random trade"] = round(float(np.nanmean(u)) + E.COMM, 2)
        else: u = np.nan_to_num(u); T = np.array([u[:, per == q].sum(1) for q in range(3)] + [u.sum(1)]).T
    usd = np.array([w["usd"] for w in W]); real = [usd[per == q].sum() for q in range(3)] + [usd.sum()]; o.update(real=[round(v) for v in real], random_mean=[round(v) for v in T.mean(0)], p=[round((1 + int((T[:, q] >= real[q]).sum())) / (n + 1), 3) for q in range(4)]); return name, kind, o
if __name__ == "__main__":
    P = lambda n: pickle.load(open(f"{R.CACHE}/{n}.pkl", "rb")); M = E.Mkt("NQ"); G, D = P("grid")["W"], P("dayread"); V = []
    for w in P("bare")["F|cisd|limit60|VIX|1"]: V.append(dict(w, i=int(np.searchsorted(M.B.t, w["t"], side="right") - 1), fill=w["px0"] + w["s"], risk=w["risk"] + 1., tgt=("P", w["tp"])))
    B = dict(zip(NAMES, (G[R.HEAD_A], G[R.BASE_C], V, D["G2|R|EOD|2"], D["G2|M|EOD|2"]))); out = {}
    with Pool(4) as p:
        for n, k, o in p.imap(job, [(n, k) for n in NAMES for k in ("later", "same day", "flip")], chunksize=1): out.setdefault(n, {})[k] = o; print(f"{n:26s}{k:9s}", o, flush=True)
    json.dump(out, open(os.path.join(E.HERE, "later.json"), "w"), indent=0, default=float)
