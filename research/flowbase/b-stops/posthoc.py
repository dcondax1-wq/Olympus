"""Post-hoc robustness (NOT registered; never graded above C on their own). Needs run.py's pickles in $TMPDIR.  python posthoc.py"""
import json, os, sys
import numpy as np, pandas as pd
import core
from core import NAMED, compare, cells
from run_util import rnd, split, dedupe
T_ = os.environ.get("TMPDIR", "/tmp"); rd = lambda k: pd.read_pickle(f"{T_}/bstops_{k}.pkl")
E, S, O, P, LT = map(rd, "ESOPT"); OUT = {}
def app(B, X):  # approach: how far price travelled toward the level from the 60-min low, in ATR (known at the sweep)
    b = X.b.to_numpy(); r = {d: pd.Series(B.l if d == 1 else -B.h).rolling(B.w).min().shift(1).to_numpy() for d in (1, -1)}
    return (X.px * X.d - np.where(X.d == 1, r[1][b], r[-1][b])) / X.atr
B = core.Bars("NQ", 5); E["app"] = app(B, E); P["app"] = app(B, P); BS = core.Bars("ES", 5); S["app"] = app(BS, S)
def rematch(X, col, k=6):
    """cells: side x day/night x quantile of col (replaces hour x vol; volatility is already in the ATR unit)"""
    q = np.nanquantile(X[col], np.arange(1, k) / k); X = X.copy()
    X["cell"] = (X.d > 0) * 24 + X.hb.clip(0, 3).astype(int) * 6 + np.clip(np.digitize(X[col], q), 0, 5); return X
def pr(k, *v): print(k.ljust(42), " | ".join("-" if x is None else f"{x['real']:.3f} {x['rand']:.3f} {x['diff']:+.3f} [{x['lo']:+.3f},{x['hi']:+.3f}] p{x['p']:.3f}" for x in v))
print("A. survivors matched on approach distance: 2021-25 | 2026 | ES"); OUT["approach_matched"] = {}
for ty, ms in (("PD", ["vr", "retake", "ov60", "rec30"]), ("ON", ["retake"]), ("AS", ["rec30", "retake"]), ("LO", ["retake"]), ("EQ", ["vr", "rec30", "retake"]), ("R100", ["ov60", "rec30", "vr", "retake"]), ("R500", ["ov60", "rec30", "vr"])):
    for m in ms:
        v = []
        for X in (*split(E), S):
            X = rematch(X[(X.ty == ty) & (X.touch == 1) & (X.ctl < 2)], "app"); v.append(compare(X[X.ctl == 0], X[X.ctl == 1], m, 500))
        OUT["approach_matched"][f"{ty} {m}"] = v; pr(f"{ty} {m}", *v)
print("B. retake matched on stop size (ATR)"); OUT["retake_stop_matched"] = {}
for ty in ("PD", "ON", "AS", "LO", "R100"):
    v = []
    for X in (*split(E), S):
        X = rematch(X[(X.ty == ty) & (X.touch == 1) & (X.ctl < 2) & X.retake.notna()], "stop_atr"); v.append(compare(X[X.ctl == 0], X[X.ctl == 1], "retake", 500))
    OUT["retake_stop_matched"][ty] = v; pr(ty, *v)
print("C. equal highs/lows vs plain single swings"); OUT["EQ_vs_SW"] = {}
X = E[E.ty.isin(["EQ", "SW"]) & (E.touch == 1) & (E.ctl == 0)]; X = rematch(X, "app")
for m in ("vr", "ov60", "rec30", "go", "fade", "retake"):
    v = [compare(Y[Y.ty == "EQ"], Y[Y.ty == "SW"], m, 500) for Y in split(X)]; OUT["EQ_vs_SW"][m] = v; pr(m, *v)
print("D. every phase of the 100-point grid, NQ: 00 against 19 others"); OUT["phase"] = {}
R = []
for k in range(14, len(B.days)):
    s, e = B.ds[k], B.de[k]; g = B.gap[s]; lo, hi = B.l[s:e].min() - g, B.h[s:e].max() - g
    for of in range(0, 100, 5):
        for q in np.arange(np.ceil((lo - of) / 100), np.floor((hi - of) / 100) + 1):
            for d in (1, -1):
                for b, m in core._hits(B, d, q * 100 + of + g, s, e)[:1]: R.append((of, d, q * 100 + of + g, b, 1, 0, 0))
F = core.outcomes(B, R)
for nm, Y in zip(("2021-25", "2026"), split(F)):
    G = Y.groupby("ty")[["ov60", "rec30", "vr", "go", "retake"]].mean(); OUT["phase"][nm] = G.round(4).to_dict()
    print(nm, {m: f"00={G[m][0]:.3f} rank {int(G[m].rank(ascending=False)[0])}/20, 50={G[m][50]:.3f} rank {int(G[m].rank(ascending=False)[50])}, others {G[m].drop([0, 50]).mean():.3f}+-{G[m].drop([0, 50]).std():.3f}" for m in G})
print("E. 'good sweep' traits: same thing at random prices? 3R odds and net R by tercile"); OUT["traits"] = {}
c = P[P.win3.notna() & (P.e >= 480) & (P.e < 1290)].copy()
c["stop_pts"] = c.stop_atr * c.atr; c["R3"] = 4 * c.win3 - 1; c["netR"] = c.R3 - 2.9 / (2 * c.stop_pts)
for f in ("dep", "rec_n", "rr", "from930", "stop_atr"):
    q = np.nanquantile(c[f][c.ctl == 0], [1 / 3, 2 / 3])
    for nm, Y in zip(("2021-25", "2026"), split(c)):
        z = {("real" if k == 0 else "random"): [[round(float(v), 3) for v in (t.win3.mean(), t.netR.mean(), t.stop_pts.median())] + [len(t)] for t in (W[W[f] <= q[0]], W[(W[f] > q[0]) & (W[f] <= q[1])], W[W[f] > q[1]])] for k, W in Y.groupby("ctl")}
        OUT["traits"][f"{f} {nm}"] = z; print(f, nm, z)
print("F. how far beyond the old extreme a retake goes; odds a stop with extra room is hit within 60 min"); OUT["room"] = {}
for nm, X in (("NQ 2021-25", split(P)[0]), ("NQ 2026", split(P)[1]), ("NQ 1m 2026", dedupe(O[O.ty.isin(NAMED + ["EQ"]) & (O.ctl < 2)]))):
    for k, W in X[X.retake.notna()].groupby("ctl"):
        mo = W.more.fillna(-1) ; z = {str(x): round(float((mo > x).mean()), 3) for x in (0, .25, .5, 1, 2)}; z["atr_pts_median"] = float(W.atr.median()); z["n"] = len(W); OUT["room"][f"{nm} {'real' if k == 0 else 'random'}"] = z; print(nm, k, z)
print("G. LIT best (R>=2) vs worst (R<=-0.9), medians"); r = json.load(open("results.json")); print(json.dumps(r["LIT_profile_median_best(R>=2)_vs_worst(R<=-0.9)"], indent=None))
print("H. money per event, 1 micro after costs (descriptive): fade 60 min / go with 60 min / fade with 3R target, net R; real, random, diff"); OUT["money"] = {}
for g, src, ts in (("named", P, NAMED + ["EQ"]), ("R100", E, ["R100"]), ("R500", E, ["R500"])):
    for m in ("usd", "go_usd", "r3"):
        X = src[src.ty.isin(ts) & (src.ctl < 2)]; v = [compare(Y[Y.ctl == 0], Y[Y.ctl == 1], m, 500) for Y in split(X)]
        OUT["money"][f"{g} {m}"] = v; pr(f"{g} {m}", *v)
print("I. net R of the 3R fade by tercile of each trait, real | random")
for f in ("dep", "rec_n", "rr", "from930", "stop_atr"):
    q = np.nanquantile(c[f][c.ctl == 0], [1 / 3, 2 / 3])
    for nm, Y in zip(("2021-25", "2026"), split(c)):
        z = {k: [round(float(W[np.digitize(W[f], q, right=True) == j].r3.mean()), 3) for j in range(3)] for k, W in Y.groupby("ctl")}; OUT["traits"][f"{f} {nm} r3"] = {("real" if k == 0 else "random"): v for k, v in z.items()}; print(f, nm, z)
print("J. F2 survivors, matched on approach")
q = np.nanquantile(split(P)[0].query("ctl==0").vr, 2 / 3); OUT["F2_matched"] = {}
for nm, msk in (("touch 2+", P.touch > 1), ("volume big", P.vr > q)):
    v = []
    for Y in split(rematch(P[msk], "app")): v.append(compare(Y[Y.ctl == 0], Y[Y.ctl == 1], "rec30", 500))
    OUT["F2_matched"][nm] = v; pr(nm, *v)
print("K. second random seed"); OUT["seed2"] = {}
L = core.levels(B); L["ctl"] = 0; L["draw"] = 0; Z = core.outcomes(B, core.near_known(B, L, core.events(B, core.randoms(B, L, seed=99))))
ed = np.nanquantile(split(E)[0].query("ctl==0").va, [.25, .5, .75]); Z["cell"] = cells(Z, ed)
for ty, m in (("PD", "vr"), ("ON", "retake"), ("AS", "rec30"), ("EQ", "vr"), ("PD", "ov60"), ("PD", "rec30")):
    v = [compare(a[(a.ty == ty) & (a.touch == 1) & (a.ctl == 0)], b[(b.ty == ty) & (b.touch == 1) & (b.ctl == 1)], m, 500) for a, b in zip(split(E), split(Z))]; OUT["seed2"][f"{ty} {m}"] = v; pr(f"{ty} {m}", *v)
json.dump(rnd(OUT), open("posthoc.json", "w"), indent=0)
