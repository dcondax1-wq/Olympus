"""step 3: is it just the best of many? (playbook cells) + the gate CG-1 fed with rules that have no edge"""
import gzip, io, itertools, json
from step1_rules import *
rng = np.random.default_rng(3)
out = {}
rows = list(csv.DictReader(io.TextIOWrapper(gzip.open(os.path.join(ROOT, "research/discretion/d-playbook/trades.csv.gz")), encoding="utf-8")))
CTX = ["daytype", "onr", "gap", "gapdir", "vix", "vixchg", "gex", "news", "tod", "pdtype"]
days = np.array([int(m.days[k]) for k in m.rt]); rix = {d: i for i, d in enumerate(days)}
n = len(days)
usd = np.array([float(r["usd250"]) for r in rows]); di = np.array([rix[dn(r["day"][:10])] for r in rows]); per = np.array([r["period"] for r in rows])
setup = np.array([r["setup"] for r in rows]); C = {c: np.array([r[c] for r in rows]) for c in CTX}
def cells(pairs):
    out_ = {}
    for s in np.unique(setup):
        qs = setup == s; out_[(s, "all")] = qs
        sing = [(c, b) for c in CTX for b in np.unique(C[c][qs]) if b not in ("na", "nan")]
        for c, b in sing: out_[(s, f"{c}={b}")] = qs & (C[c] == b)
        if pairs:
            for (c, b), (c2, b2) in itertools.combinations(sing, 2):
                if c != c2: out_[(s, f"{c}={b} & {c2}={b2}")] = qs & (C[c] == b) & (C[c2] == b2)
    return {k: v for k, v in out_.items() if (v & (per == "A")).sum() >= 30 and (v & (per == "B")).sum() >= 20}
def rc(cl, B=2000, block=5, only=None):
    names = list(cl); X = np.zeros((len(names), n))
    for i, k in enumerate(names): np.add.at(X[i], di[cl[k]], usd[cl[k]])
    if only is not None: X = X[:, only]
    N = X.shape[1]; mu = X.mean(1); sd = X.std(1, ddof=1); t = mu / sd * np.sqrt(N)
    Z = X - mu[:, None]; best = np.empty(B)
    for b in range(B):
        st = rng.integers(0, N, N // block + 1); ix = ((st[:, None] + np.arange(block)).ravel()[:N]) % N
        w = np.bincount(ix, minlength=N).astype(float)
        s1 = Z @ w / N; s2 = (Z * Z) @ w / N - s1 * s1
        best[b] = np.nanmax(s1 / np.sqrt(np.maximum(s2, 1e-9)) * np.sqrt(N))
    return names, t, best
A_only = days <= dn("2025-12-31")
for lab, pr in (("single conditions (as searched)", False), ("pairs too (the final rule is a pair)", True)):
    cl = cells(pr)
    for span, on in (("all days", None), ("2021-25 only", A_only)):
        names, t, best = rc(cl, 2000 if not pr else 600, only=on); o = np.argsort(-t)[:6]
        r = {"cells": len(names), "luck_best_median": round(float(np.median(best)), 2), "luck_best_95": round(float(np.quantile(best, .95)), 2),
             "top": [(" ".join(names[i]), round(float(t[i]), 2), round(float((1 + (best >= t[i]).sum()) / (len(best) + 1)), 4)) for i in o]}
        for want in (("IB_EXT", "gapdir=with"), ("IB_EXT", "tod=1200-1400"), ("OPEN_DRIVE_A", "vixchg=flat"), ("OPEN_DRIVE_A", "all"), ("IB_EXT", "gapdir=with & news=quiet")):
            if want in cl:
                i = names.index(want); r[" ".join(want)] = (round(float(t[i]), 2), round(float((1 + (best >= t[i]).sum()) / (len(best) + 1)), 4))
        out[f"{lab} | {span}"] = r; print(lab, "|", span); [print("   ", k, v) for k, v in r.items()]
# ------------------------------------------------------------- the gate CG-1 fed with coin-flip rules on real bars
def pnl_all(m, mods, stop_mult, rr, flat=955):
    """$ at $250 risk for a long and a short at each minute of each cash day; stop = mult x ADR20"""
    P = np.full((len(m.rt), len(mods), 2), 0.0)
    for a, k in enumerate(m.rt):
        adr = m.adr[20][a]
        if not np.isfinite(adr): continue
        for b, mm in enumerate(mods):
            j = m.idx(k, mm - 5, mm)
            if not len(j): continue
            i = int(j[-1]); e = i + 1
            if e >= len(m.T) or m.D[e] != m.D[i]: continue
            d = stop_mult * adr
            for c, s in enumerate((1, -1)):
                t = fill(m, (int(k), i, s, m.O[e] - s * d, None if rr is None else m.O[e] + s * rr * d), flat=flat)
                if t: P[a, b, c] = t["usd"]
    return P
mods = list(range(580, 901, 20)); geo = [(0.15, 2.0), (0.25, 2.0), (0.35, None), (0.25, None)]
Pn = [pnl_all(m, mods, *g) for g in geo]; Pe = [pnl_all(es, mods, *g) for g in geo]
dm, de = np.array([int(m.days[k]) for k in m.rt]), np.array([int(es.days[k]) for k in es.rt])
from math import erf
def dsr1(x):
    s = x.mean() / x.std(ddof=1); z = (x - x.mean()) / x.std(); g3, g4 = (z ** 3).mean(), (z ** 4).mean()
    return 0.5 * (1 + erf(s * np.sqrt(len(x) - 1) / np.sqrt(max(1e-9, 1 - g3 * s + (g4 - 1) / 4 * s * s)) / np.sqrt(2)))
def periods(x, d):
    return [x[(d >= dn(a)) & (d <= dn(z))].sum() for _, a, z in PER]
mon = np.array([ds(d)[:7] for d in dm]); umon, im = np.unique(mon, return_inverse=True)
def gate(x, y, L):
    """x NQ daily $, y ES daily $, L (n,2) $ of both sides on the traded days: exact normal version of the random-side placebo"""
    p = periods(x, dm)
    r = [min(p[:3]) > 0 and sum(p[1:]) > 0]
    mu, sd = L.mean(1).sum(), np.sqrt((((L[:, 0] - L[:, 1]) / 2) ** 2).sum())
    r.append((x.sum() - mu) / sd > 1.645)
    r.append(dsr1(x) >= 0.95); r.append(y.sum() > 0)
    b = np.bincount(im, x); r.append(x.sum() > 0 and b.max() <= 0.4 * x.sum())
    return r
G, cor = {}, []
for wk in (1, 2, 5):
    res = []
    for q in range(4000):
        g, b = rng.integers(len(geo)), rng.integers(len(mods)); on = rng.random(len(dm)) < wk / 5; sd = rng.integers(0, 2, len(dm))
        x = np.where(on, Pn[g][np.arange(len(dm)), b, sd], 0.0); oe = rng.random(len(de)) < wk / 5; se = rng.integers(0, 2, len(de))
        # same rule on ES = same days, same side where both trade (as a real rule would)
        mp = {d: i for i, d in enumerate(dm)}; ii = np.array([mp.get(d, -1) for d in de]); ok = ii >= 0
        y = np.zeros(len(de)); y[ok] = np.where(on[ii[ok]], Pe[g][np.flatnonzero(ok), b, sd[ii[ok]]], 0.0)
        res.append(gate(x, y, Pn[g][on, b, :]))
    R_ = np.array(res); allp = R_.all(1).mean()
    G[f"{wk} a week"] = {"pass_each": [round(float(v), 3) for v in R_.mean(0)], "pass_all": round(float(allp), 4)}
    print("coin flips,", wk, "a week", G[f"{wk} a week"])
p = float(np.mean([v["pass_all"] for v in G.values()]))
out["gate_noise"] = {"per_rule": G, "neighbour_rule": "left out (coin flips have no neighbours), so this is an upper bound for that part",
                     "chance_of_1plus_in_179": round(1 - (1 - p) ** 179, 3), "expected_in_179": round(179 * p, 2), "mean_pass": round(p, 4)}
print(out["gate_noise"])
# best of 300 correlated cells -> then the gate: what a playbook-style search does to the false-pass rate
def search_then_gate(ncell, tries=400):
    hit = 0; nsurv = []
    for _ in range(tries):
        g = rng.integers(len(geo)); b = rng.integers(len(mods)); sd = rng.integers(0, 2, len(dm)); xb = Pn[g][np.arange(len(dm)), b, sd]
        mp = {d: i for i, d in enumerate(dm)}; ii = np.array([mp.get(d, -1) for d in de]); ok = ii >= 0
        yb = np.zeros(len(de)); yb[ok] = Pe[g][np.flatnonzero(ok), b, sd[ii[ok]]]
        c = 0
        for _ in range(ncell):
            on = rng.random(len(dm)) < rng.choice([0.2, 0.35, 0.5, 0.7]); x = np.where(on, xb, 0.0)
            if x.sum() <= 0: continue
            y = np.zeros(len(de)); y[ok] = np.where(on[ii[ok]], yb[ok], 0.0)
            c += all(gate(x, y, Pn[g][on, b, :]))
        nsurv.append(c); hit += c > 0
    return round(hit / tries, 3), round(float(np.mean(nsurv)), 2)
for nc in (30,):
    out[f"search_{nc}_cells_one_setup"] = search_then_gate(nc); print("one no-edge setup cut into", nc, "context cells: chance at least one cell passes", out[f"search_{nc}_cells_one_setup"])
json.dump(out, open("step3.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
