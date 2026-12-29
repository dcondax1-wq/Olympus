"""looking back (addendum 3): what the exit does, longs / shorts, family against random entries. python -X utf8 why.py -> why.json"""
import json, os, pickle
from multiprocessing import Pool
import numpy as np
import liq as E, grid as R, checks as K
SP = [("2021-25", "2021", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31")]

def boot(x, nb=4000, L=5, seed=1):
    n = len(x); g = np.random.default_rng(seed); i = (g.integers(0, n, (nb, n // L + 1))[..., None] + np.arange(L)).reshape(nb, -1)[:, :n] % n
    b = x[i].mean(1) * 21; return [round(x.mean() * 21), round(np.quantile(b, .025)), round(np.quantile(b, .975)), round(float((b <= 0).mean()), 3)]

if __name__ == "__main__":
    G = pickle.load(open(f"{R.CACHE}/grid.pkl", "rb"))["W"]; F = pickle.load(open(f"{R.CACHE}/bare.pkl", "rb")); m = R.M = E.Mkt("NQ"); A = {**G, **F}; D = {k: E.daily(m, W) for k, W in A.items()}
    per = lambda a, z: (np.arange(len(m.days)) >= m.first) & (m.days >= a) & (m.days <= z); out = {}
    fam = {"A pools, simple": [k for k in G if k[0] == "A" and k.endswith("|day")], "C night sweep, NY turn": [k for k in G if k[0] == "C"], "F LIT without filters": list(F)}
    t_of = {"A pools, simple": 3, "C night sweep, NY turn": 4, "F LIT without filters": 3}
    print("average of ALL entry versions of a family, $ a month on 1 MNQ")
    for f, ks in fam.items():
        pos = t_of[f]; T = {}
        for k in ks: T.setdefault(k.split("|")[pos].replace("EOD", "15:55"), []).append(D[k])
        S = {t: np.mean(v, 0) for t, v in T.items()}; out[f] = {}
        for s, a, z in SP:
            p = per(a, z); row = {t: round(v[p].mean() * 21) for t, v in S.items()}; d = boot((S["15:55"] - S["2R"])[p]); out[f][s] = dict(by_target=row, eod_minus_2R=d, eod=boot(S["15:55"][p])); print(f"{f:26s}{s:13s}", row, "15:55 minus 2R:", d, "| 15:55 alone:", out[f][s]["eod"])
    print("\nlongs / shorts, $ a month (family average, held to 15:55)")
    for f, ks in fam.items():
        q = [k for k in ks if k.split("|")[t_of[f]] in ("EOD", "15:55")]
        for sd, nm in ((1, "longs"), (-1, "shorts")): r = [round(np.mean([sum(w["usd"] for w in A[k] if w["s"] == sd and a <= m.days[w["k"]] <= z) for k in q]) / per(a, z).sum() * 21) for _, a, z in SP]; out[f][nm] = r; print(f"{f:26s}{nm:7s}", r)
    # random entries for the LIT core: entry bar, fill, stop and target distance taken from the engine's trades
    X = {}
    for k in ("F|cisd|limit60|VIX|1", "F|cisd|limit60|15:55|1"):
        V = []
        for w in F[k]:
            i = int(np.searchsorted(m.B.t, w["t"], side="right") - 1); r = w["risk"] + 1.
            V.append(dict(w, i=i, fill=w["px0"] + w["s"], risk=r, tp=None if "15:55" in k else w["tp"], tgt=None if "15:55" in k else ("P", w["tp"])))
        X[k] = V
    K.G = dict(W=X); print("\nLIT core against random entries (p = share of 400 random books that did as well: 2021-25, H1, H2, all)")
    for k, V in X.items():
        T = K.twins(k); real = [sum(w["usd"] for w in V if a <= m.days[w["k"]] <= z) for _, a, z in SP]; real.append(sum(real))
        out[k] = {nm: dict(mean=[round(v) for v in tw.mean(0)], p=[round((1 + int((tw[:, q] >= real[q]).sum())) / 401, 3) for q in range(4)]) for nm, tw in zip(("same_day", "other_day"), T)}; out[k]["real"] = [round(v) for v in real]; print(k, out[k])
    json.dump(out, open(os.path.join(E.HERE, "why.json"), "w"), indent=0)
