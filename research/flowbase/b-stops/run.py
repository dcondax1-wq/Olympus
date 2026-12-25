"""python run.py [--smoke]  -> results.json (all 135 registered tests + the descriptive tables). About a minute."""
import json, os, sys
import numpy as np, pandas as pd
import core
from core import NAMED, HN, compare, cells

HERE = os.path.dirname(os.path.abspath(__file__)); SM = "--smoke" in sys.argv
NB = 100 if SM else 1000
OUT = {}
def rnd(x):
    if isinstance(x, dict): return {str(k): rnd(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [rnd(v) for v in x]
    if isinstance(x, (float, np.floating)): return None if not np.isfinite(x) else (round(float(x), 4) if abs(x) > 1e-3 or x == 0 else float(f"{x:.2e}"))
    return int(x) if isinstance(x, np.integer) else x
def bh(ps, q=.05):
    p = np.array([1 if v is None else v for v in ps]); o = np.argsort(p); k = np.flatnonzero(p[o] <= q * np.arange(1, len(p) + 1) / len(p))
    r = np.zeros(len(p), bool)
    if len(k): r[o[:k[-1] + 1]] = True
    return r
def judge(T):
    ok = bh([t["learn"] and t["learn"]["p"] for t in T])
    for t, k in zip(T, ok):
        a, b = t["learn"], t["check"]
        t["bh"] = bool(k); t["kept"] = bool(k and b and a["diff"] * b["diff"] > 0 and b["p"] < .10)
    return T
def dedupe(X): return X.sort_values(["b", "px"]).drop_duplicates(["b", "d", "ctl", "draw"])
def split(E): y = E.day.str[:4]; return E[y < "2026"], E[y >= "2026"]

kw = dict(start="2025-08-01", end="2026-04-30") if SM else {}
B, E = core.build("NQ", 5, **kw)
_, S = core.build("ES", 5, **kw)
L0, C0 = split(E)
edges = np.nanquantile(L0.va[L0.ctl == 0], [.25, .5, .75])
E["cell"] = cells(E, edges); S["cell"] = cells(S); L0, C0 = split(E)
M1 = ["ov60", "rec30", "go", "fade", "vr", "retake"]
TY = ["PD", "ON", "AS", "LO", "PW", "EQ", "R100", "R500"]

# F1
F1 = []
for ty in TY:
    for m in M1:
        f = lambda X, c: compare(X[(X.ty == ty) & (X.touch == 1) & (X.ctl == 0)], X[(X.ty == ty) & (X.touch == 1) & (X.ctl == c)], m, NB)
        F1.append(dict(type=ty, measure=m, learn=f(L0, 1), check=f(C0, 1), es=f(S, 1), p2=f(E, 2) if ty[0] != "R" or ty == "PW" else None))
OUT["F1"] = judge(F1)

# F2
P = E[E.ty.isin(NAMED + ["EQ"])]; P = dedupe(P[P.ctl < 2]); PL, PC = split(P)
R0 = PL[PL.ctl == 0]; q = lambda c: np.nanquantile(R0[c], [1 / 3, 2 / 3])
qr, qv = q("rr"), q("vr"); OUT["edges"] = dict(range_atr=list(qr), volume_ratio=list(np.exp(qv)), va=list(edges))
def conds(X):
    yield from (("hour " + HN[i], X.hb == i) for i in range(6))
    yield from (("VIX " + n, (X.vixp > a) & (X.vixp <= b)) for n, a, b in (("low", -1, 1 / 3), ("mid", 1 / 3, 2 / 3), ("high", 2 / 3, 1)))
    yield "touch 1", X.touch == 1
    yield "touch 2+", X.touch > 1
    for nm, c, z in (("bar size", "rr", qr), ("volume", "vr", qv)):
        yield nm + " small", X[c] <= z[0]; yield nm + " mid", (X[c] > z[0]) & (X[c] <= z[1]); yield nm + " big", X[c] > z[1]
F2 = []
cl, cc = dict(conds(PL)), dict(conds(PC))
for k in cl:
    for m in ["rec30", "go", "fade"]:
        g = lambda X, msk: compare(X[msk & (X.ctl == 0)], X[msk & (X.ctl == 1)], m, NB)
        F2.append(dict(cond=k, measure=m, learn=g(PL, cl[k]), check=g(PC, cc[k])))
OUT["F2"] = judge(F2)
OUT["pooled_named"] = {m: dict(learn=compare(PL[PL.ctl == 0], PL[PL.ctl == 1], m, NB), check=compare(PC[PC.ctl == 0], PC[PC.ctl == 1], m, NB)) for m in M1 + ["usd", "win3", "dep", "rec5", "rec60"]}

# F3: 1 minute
B1, O = core.build("NQ", 1, **({"start": "2026-02-01", "end": "2026-04-30"} if SM else {}))
O["cell"] = cells(O); F3 = []
for g, ts in (("named", NAMED), ("EQ", ["EQ"]), ("R100", ["R100"]), ("R500", ["R500"])):
    X = dedupe(O[O.ty.isin(ts) & (O.touch == 1) & (O.ctl < 2)])
    for m in ("vr", "ov3", "rec5"):
        F3.append(dict(type=g, measure=m, check=compare(X[X.ctl == 0], X[X.ctl == 1], m, NB)))
for t, k in zip(F3, bh([t["check"] and t["check"]["p"] for t in F3])): t["kept_2026_only"] = bool(k)
OUT["F3"] = F3

# F4b: which reclaimed sweeps run 3R before the stop
P["beyond"] = P.rec_n; P["from930"] = (P.e - 930).abs()
FE = dict(depth="dep", minutes_beyond="rec_n", volume="vr", bar_range="rr", minutes_from_0930="from930", touch="touch", levels_together="stack", vix="vix", atr_to_adr="va", day_run="run", yesterday_with="trend1d", stop_atr="stop_atr")
def rcorr(X, f, y, nb=NB):
    X = X[[f, y, "day"]].dropna()
    if len(X) < 40: return None
    a = X[f].rank().to_numpy(); b = X[y].rank().to_numpy(); a = (a - a.mean()) / (a.std() or 1); b = (b - b.mean()) / (b.std() or 1)
    dd, iv = np.unique(X.day, return_inverse=True); s = np.bincount(iv, a * b, len(dd)); n = np.bincount(iv, minlength=len(dd)).astype(float)
    r = s.sum() / n.sum(); W = np.random.default_rng(3).multinomial(len(dd), np.full(len(dd), 1 / len(dd)), nb); se = ((W @ s) / (W @ n)).std()
    from math import erfc
    return dict(n=len(X), diff=float(r), p=float(erfc(abs(r / se) / 2 ** .5)) if se else 1.)
rl = lambda X: X[(X.ctl == 0) & X.win3.notna() & (X.e >= 480) & (X.e < 1290)]
PL, PC = split(P); F4b = [dict(feature=k, learn=rcorr(rl(PL), c, "win3"), check=rcorr(rl(PC), c, "win3")) for k, c in FE.items()]
# F4a: LIT's own trades
W = os.path.join(core.ROOT, "research/wave1211/lit-autopsy/")
T = pd.concat([pd.read_csv(W + "ledger_2021_25.csv"), pd.read_csv(W + "ledger_12m.csv")]).drop_duplicates("id")
T["day"] = T.entry_t.str[:10]; ts = pd.to_datetime(T.entry_t).dt.tz_localize("America/New_York").astype("int64")
ts = ts // (10 ** 9 if ts.iloc[0] > 1e17 else 10 ** 6 if ts.iloc[0] > 1e14 else 1)
b = np.searchsorted(B.t, (ts - T.mins_sweep_to_entry * 60).to_numpy(), "right") - 1; b = np.clip(b, 1, B.n - 1); d = np.where(T.side == "short", 1, -1)
T["dep"] = T.sweep_depth_pts / T.atr14_5m_pts; T["rec_n"] = T.mins_sweep_to_entry; T["vr"] = np.log(np.clip(B.vr[b], .02, 50)); T["rr"] = (B.h[b] - B.l[b]) / B.atr[b]
T["from930"] = (pd.to_datetime(T.entry_t).dt.hour * 60 + pd.to_datetime(T.entry_t).dt.minute - 570).abs(); T["touch"] = T.room_to_next_level_R; T["stack"] = T.swept.fillna("").str.count(r"\+") + 1
T["va"] = T.atr14_5m_pts / T.atr14_1d_pts; T["run"] = (B.c[b] - B.o[B.ds[B.di[b]]]) * d / T.atr14_1d_pts; T["trend1d"] = T.htf_trend_1d * d; T["stop_atr"] = T.stop_vs_atr
if SM: T = T[T.day.between("2025-08-15", "2026-04-30")]
TL, TC = split(T); F4a = [dict(feature=k if k != "touch" else "room_to_next_level(for touch)", learn=rcorr(TL, c, "R"), check=rcorr(TC, c, "R")) for k, c in FE.items()]
F4 = judge([dict(sample="all named sweeps, 3R race", **t) for t in F4b] + [dict(sample="LIT trades, R", **t) for t in F4a]); OUT["F4"] = F4
def prof(X, y, hi, lo):
    return {k: [float(X.loc[X[y] >= hi, c].median()), float(X.loc[X[y] <= lo, c].median())] for k, c in FE.items()} | dict(n=[int((X[y] >= hi).sum()), int((X[y] <= lo).sum())])
OUT["LIT_profile_median_best(R>=2)_vs_worst(R<=-0.9)"] = dict(learn=prof(TL, "R", 2, -.9), check=prof(TC, "R", 2, -.9))

# descriptive tables: real vs random (raw, touch 1), pts for recent market
def desc(X):
    f = lambda c: [float(v) for v in X[c].dropna().quantile([.25, .5, .75, .9])]
    return dict(n=len(X), depth_atr=f("dep"), depth_pts=[float(v) for v in (X.dep * X.atr).quantile([.25, .5, .75, .9])], minutes_beyond=[float(v) for v in X.rec_n.fillna(9999).quantile([.25, .5, .75, .9])],
                back5=float(X.rec5.mean()), back30=float(X.rec30.mean()), back60=float(X.rec60.mean()), go=float(X.go.mean()), retake60=float(X.retake.mean()), more_when_retaken_atr=f("more"),
                fade_usd=float(X.usd.mean()), fade_usd_se_naive=float(X.usd.std() / max(X.usd.notna().sum(), 1) ** .5), win3=float(X.win3.mean()), volume_x=float(np.exp(X.vr.median())), range_atr=float(X.rr.median()))
OUT["table"] = {p: {ty: {("real" if c == 0 else "random"): desc(X[(X.ty == ty) & (X.touch == 1) & (X.ctl == c)]) for c in (0, 1) if ((X.ty == ty) & (X.touch == 1) & (X.ctl == c)).sum() > 20} for ty in TY + ["SW"]}
                for p, X in (("NQ 2021-25", L0), ("NQ 2026", C0), ("ES 2025-26", S), ("NQ 1m 2026", O))}
OUT["table_cond"] = {p: {k: {("real" if c == 0 else "random"): desc(X[m & (X.ctl == c)]) for c in (0, 1)} for k, m in conds(X)} for p, X in (("NQ 2021-25", PL), ("NQ 2026", PC))}
OUT["tests"] = len(F1) + len(F2) + len(F3) + len(F4)
if not SM:
    json.dump(rnd(OUT), open(os.path.join(HERE, "results.json"), "w"), indent=0)
    P.drop(columns=["beyond"]).to_pickle(os.environ.get("TMPDIR", "/tmp") + "/bstops_P.pkl"); E.to_pickle(os.environ.get("TMPDIR", "/tmp") + "/bstops_E.pkl"); S.to_pickle(os.environ.get("TMPDIR", "/tmp") + "/bstops_S.pkl"); O.to_pickle(os.environ.get("TMPDIR", "/tmp") + "/bstops_O.pkl"); T.to_pickle(os.environ.get("TMPDIR", "/tmp") + "/bstops_T.pkl")
g = lambda t: "      -       " if not t else f"{t.get('real', 0):7.3f} {t.get('rand', 0):7.3f} {t['diff']:+.3f} p{t['p']:.3f} n{t['n']}"
print("tests", OUT["tests"], "events", len(E), len(S), len(O))
for nm in ("F1", "F2", "F4"):
    print("==", nm)
    for t in OUT[nm]: print(("KEPT " if t["kept"] else "bh   " if t["bh"] else "     ") + " ".join(str(t[k]) for k in ("type", "cond", "measure", "sample", "feature") if k in t).ljust(48), "|", g(t["learn"]), "|", g(t["check"]), "|", g(t.get("es")) if "es" in t else "", "| P2", g(t.get("p2")) if "p2" in t else "")
print("== F3"); [print("KEPT " if t["kept_2026_only"] else "     ", t["type"], t["measure"], g(t["check"])) for t in F3]
print("== pooled"); [print(m, g(v["learn"]), "|", g(v["check"])) for m, v in OUT["pooled_named"].items()]
