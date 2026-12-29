"""the attack on every judged version: worst fills, one bar late, without the 10 best, random twins, ES, neighbourhood, reality check
python -X utf8 checks.py -> checks.json"""
import json, pickle, os
from multiprocessing import Pool
import numpy as np
import liq as E, grid as R

def net(m, W, a="2021-01-01", z="2025-12-31"): return sum(w["usd"] for w in W if a <= m.days[w["k"]] <= z)
def twins(name, n=400, seed=1):
    """two random controls -> [n x (2021-25, H1, H2, all)] each. T1: same day, random bar of the window, random side. T2: same minute and side, another day within 40, distances x ATR ratio"""
    W = G["W"][name]; m = R.M; g = np.random.default_rng(seed); lo, hi = (E.E0200, E.E1500) if name[0] != "C" else (870, 1020 if "|11|" in name else 1080)
    if name[0] == "C": hi += 5
    k = np.array([w["k"] for w in W]); i = np.array([w["i"] for w in W]); s = np.array([w["s"] for w in W], float); risk = np.array([w["risk"] for w in W])
    mult = np.array([w["tgt"][1] if w["tgt"] and w["tgt"][0] == "R" else np.nan for w in W]); dist = np.array([abs(w["tp"] - w["fill"]) if w["tgt"] and w["tgt"][0] == "P" else np.nan for w in W])
    mult = np.where(np.isnan(mult) & np.isnan(dist), 1e6, mult); per = np.digitize([int(m.days[q][:4]) * 12 + int(m.days[q][5:7]) for q in k], [2026 * 12 + 1, 2026 * 12 + 7])
    A = np.array([m.at(q, lo) for q in k]); Z = np.maximum(np.array([m.at(q, hi) for q in k]), A + 1); at = m.B.atr; N = len(W); T = np.tile; res = []
    def score(u): u = np.nan_to_num(u).reshape(n, N); return np.array([u[:, per == q].sum(1) for q in range(3)] + [u.sum(1)]).T
    b = (A + (g.random((n, N)) * (Z - A)).astype(int)).ravel(); res.append(score(E.walk_many(m, b, np.where(g.random(n * N) < .5, 1., -1.), T(risk, n), T(mult, n), T(dist, n))))
    e = m.e[i]; pos = {}                                                    # bar of minute e on day q
    off = g.integers(1, 41, (n, N)) * np.where(g.random((n, N)) < .5, 1, -1); q = k + off; bad = (q < m.first) | (q >= len(m.days)); q = np.where(bad, k - off, q); q = np.clip(q, m.first, len(m.days) - 1)
    F = np.full((len(m.days), 1440 // m.tf), -1); F[m.di, m.e // m.tf] = np.arange(m.n); b = F[q, T(e // m.tf, (n, 1))].ravel(); ok = b >= 0; b = np.where(ok, b, 0)
    f = at[b] / T(at[i], n); u = E.walk_many(m, b, T(s, n), np.maximum(np.round(T(risk, n) * f * 4) / 4, 1.5), T(mult, n), T(dist, n) * f); u[~ok] = np.nan; res.append(score(u))
    return res

def reality(X, nb=2000, L=5, seed=3):
    """X days x versions. best t of the mean over all versions against the same after removing each average (stationary blocks of 5 days)"""
    n = len(X); sd = X.std(0) + 1e-9; t = X.mean(0) / sd * n ** .5; Y = (X - X.mean(0)) / sd; g = np.random.default_rng(seed); best = []
    for _ in range(nb):
        i = (g.integers(0, n, n // L + 1)[:, None] + np.arange(L)).ravel()[:n] % n
        best.append((Y[i].sum(0) / n ** .5).max())
    return t, float((np.array(best) >= t.max()).mean()), float(np.quantile(best, .95))

def one(n):
    a = R.JUDGED[n]; m, W = R.M, G["W"][n]; x = np.sort([w["usd"] for w in W if m.days[w["k"]] < "2026"]); full = np.array([w["usd"] for w in W]); T = twins(n)
    real = [net(m, W), net(m, W, "2026-01-01", "2026-06-30"), net(m, W, "2026-07-01", "2026-12-31"), full.sum()]; yr = lambda V: [round(net(m, V)), round(net(m, V, "2026-01-01", "2026-12-31"))]
    e = R.job(a, ES)[n]
    return n, dict(t_2021_25=round(x.mean() / (x.std(ddof=1) / len(x) ** .5), 2), worst=yr(R.job(a, m, E.WORST)[n]), late=yr(R.job(a, m, E.MID, 1)[n]), no_slip=yr(R.job(a, m, (0, 0, 0))[n]), no_best10=round(x[:-10].sum()),
        **{f"{nm}_{q}": v for nm, tw in zip(("same_day", "other_day"), T) for q, v in (("mean", [round(v) for v in tw.mean(0)]), ("p", [round((1 + int((tw[:, q] >= real[q]).sum())) / (1 + len(tw)), 3) for q in range(4)]))},
        real=[round(v) for v in real], ES={k: (v["n"], v["net"], v["pf"]) for k, v in E.table(ES, e).items() if k in ("2025", "2026", "all")},
        cost_a_trade=round(np.mean([1.9 + 2 * E.TICK * (4 + (2 if w["why"] == "STOP" else 1 if w["why"] == "TIME" else 0)) for w in W]), 2),
        median_risk=round(2 * float(np.median([w["risk"] for w in W]))), stop=round(np.mean([w["why"] == "STOP" for w in W]), 2), target=round(np.mean([w["why"] == "TARGET" for w in W]), 2))

if __name__ == "__main__":
    G = pickle.load(open(f"{R.CACHE}/grid.pkl", "rb")); m = R.M = E.Mkt("NQ"); ES = E.Mkt("ES"); out = {}; E.signals(m); E.signals(ES)
    with Pool(4) as p:
        for n, d in p.imap(one, R.JUDGED, chunksize=1): out[n] = d; print("\n##", n, json.dumps(d), flush=True)
    names = list(G["W"]); X = np.array([E.daily(m, G["W"][n]) for n in names]).T; a = m.first; z = int(np.searchsorted(m.days, "2026"))
    for sp, Y in (("2021-25", X[a:z]), ("all", X[a:])):
        t, p, q = reality(Y); b = np.argsort(-t)[:5]; out["reality " + sp] = dict(best=[(names[i], round(float(t[i]), 2)) for i in b], p=p, luck95=round(q, 2)); print(sp, out["reality " + sp])
    json.dump(out, open(os.path.join(E.HERE, "checks.json"), "w"), indent=1)
