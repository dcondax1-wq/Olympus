"""Attack on the two that held (R1 Fisher ACD A, R7 Keltner 1-hour) + the reality check over all ten. python -X utf8 attack.py -> attack.json"""
import itertools, json, math, os, sys
import numpy as np, pandas as pd
import core as K, ten as X, known as KN
X.boot(); m = X.NQ; B = m.B; A21 = K.mask(B, "2021-10-01", "2025-12-31"); out = {}
TT = {i[0]: X.trades(m, i[2]) for i in X.IDEAS}
# 1. the best of ten: flip whole days to the mirror trade, all ten rules together (their overlap stays)
rng = np.random.default_rng(11); Z = []; act = {}; P = {}
for n, T in TT.items():
    T = [t for t in T if A21[t["k"]]]; v = np.array([K.usd(t) for t in T]); o = np.array([t["opp"] for t in T]); k = np.array([t["k"] for t in T]); s = math.sqrt((((v - o) / 2) ** 2).sum()); P[n] = (v, o, k, s); act[n] = ((v - o) / 2).sum() / s
F = rng.integers(0, 2, (5000, len(B.days))) * 2 - 1
mx = np.max([(F[:, k] * ((v - o) / 2)).sum(1) / s for v, o, k, s in P.values()], 0)
out["best_of_ten"] = {n: [round(z, 2), round(float((1 + (mx >= z).sum()) / 5001), 4)] for n, z in act.items()}; print("z and p after counting all ten:", out["best_of_ten"])
Tn = KN.noise(); vn = np.array([K.usd(t) for t in Tn]); Dn = K.daily(B, Tn, vn); nd = {}
for t in Tn: nd.setdefault(t["k"], []).append(t["d"])
def net(T, c=K.REAL): x = K.table(B, T, [K.usd(t, c) for t in T]); return x
for n in ("R1", "R7"):
    T = TT[n]; v = np.array([K.usd(t) for t in T]); x = net(T); r = out[n] = {}; d = np.array([t["d"] for t in T]); D = K.daily(B, T, v)
    r["years"] = {y: x[y]["net"] for y in ("2022", "2023", "2024", "2025", "26H1", "26H2")}; r["t_all"] = round(K.tval(D), 2); r["losing_months"] = x["losing_months"]
    r["long_short"] = {s: [int((d == q).sum()), round(v[d == q].sum()), round(K.pf(v[d == q]), 2)] for s, q in (("long", 1), ("short", -1))}
    r["without_best"] = {q: round(np.sort(v)[:-q].sum()) for q in (5, 10, 20, 30)}; r["by_exit"] = {w: [int(sum(t["why"] == w for t in T)), round(sum(u for t, u in zip(T, v) if t["why"] == w))] for w in ("STOP", "TIME")}
    hr = pd.Series(v).groupby([9 + (30 + 5 * (t["j"] + 1)) // 60 for t in T]).agg(["size", "sum"]).round(); r["by_hour"] = {int(a): [int(b["size"]), int(b["sum"])] for a, b in hr.iterrows()}
    same = np.array([t["d"] in nd.get(t["k"], []) for t in T]); r["overlap"] = dict(same_day_same_side_as_noise=round(100 * same.mean()), net_when_overlap=round(v[same].sum()), net_when_not=[int((~same).sum()), round(v[~same].sum()), round(K.pf(v[~same]), 2)])
    q = net(Tn + T); r["stop_median_usd"] = round(2 * float(np.median([t["risk"] for t in T]))); r["stop_p90_usd"] = round(2 * float(np.percentile([t["risk"] for t in T], 90)))
    both = np.r_[vn, v]; TB = Tn + T; r["with_noise"] = dict(tab={s: q[s] for s in ("2021-25", "2026", "all")}, eval_all=X.evals(m, TB, both), noedge=X.evals(m, TB, both - both.mean()), eval_2526=X.evals(m, TB, both, "2025"), corr=round(float(np.corrcoef(D, Dn)[0, 1]), 2))
    print(n, json.dumps(r, default=float))
out["noise_alone_eval"] = [X.evals(m, Tn, vn), X.evals(m, Tn, vn - vn.mean()), X.evals(m, Tn, vn, "2025")]; print("noise alone eval", out["noise_alone_eval"])
# 2. whole neighbourhoods (shown, never picked)
def grid(fn, G):
    R = []
    for kw in G: a = net(X.trades(m, fn, **kw)); R.append((kw, a["2021-25"]["net"], a["26H1"]["net"], a["26H2"]["net"], a["all"]["pf"]))
    return R
for n, fn, G in (("R1", X.r1, [dict(a=a, nb=q) for a in (0., .05, .1, .15, .2, .25) for q in (1, 2, 3, 4, 6, 9, 12)]), ("R7", X.r7, [dict(n=a, mult=q) for a in (10, 15, 20, 30, 40, 50) for q in (1., 1.5, 2., 2.5, 3.)])):
    g = grid(fn, G); out[n]["grid"] = g; print(n, len(g), "settings; positive 2021-25", sum(x[1] > 0 for x in g), "H1", sum(x[2] > 0 for x in g), "H2", sum(x[3] > 0 for x in g), "2026", sum(x[2] + x[3] > 0 for x in g), "median 21-25", np.median([x[1] for x in g]), "median 26", np.median([x[2] + x[3] for x in g]))
# 3. R7: does it hang on the clock? hour bars that start at :05 ... :55 instead of :00
d = pd.read_csv(os.path.join(K.ROOT, "data", "NQ_5m.csv")); ph = {}
for off in range(0, 60, 5):
    o = off * 60; h = d.groupby((d.time - o) // 3600 * 3600 + o).agg(h=("high", "max"), l=("low", "min"), c=("close", "last")); p = h.c.shift(); tr = np.maximum(h.h - h.l, np.maximum((h.h - p).abs(), (h.l - p).abs())); at = tr.rolling(14).mean(); e = h.c.ewm(span=20, adjust=False).mean(); u, w = e + 2 * at, e - 2 * at
    s = np.where((h.c > u) & (p <= u.shift()), 1, np.where((h.c < w) & (p >= w.shift()), -1, 0)); S = dict(zip(h.index, s)); E = e.to_dict(); T = []
    for k in range(m.n):
        for j in range(5, X.LASTJ + 1):
            t = int(B.t[k, j]) + 300 - 3600
            if (t - o) % 3600 == 0 and S.get(t, 0):
                g = int(S[t]); en = B.O[k, j + 1]; st = E[t]; st = en - g * 10 if (en - st) * g < 10 else st; q = K.walk(B, k, j, g, st); T.append(q) if q else None; break
    a = net(T); ph[off] = [a["all"]["n"], a["2021-25"]["net"], a["26H1"]["net"], a["26H2"]["net"], a["all"]["pf"]]
out["R7"]["clock"] = ph; print("R7 hour bars starting at minute:", ph)
json.dump(out, open(os.path.join(K.HERE, "attack.json"), "w"), default=float)
