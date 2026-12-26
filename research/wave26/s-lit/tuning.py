"""s-lit addendum C: 450 random settings of the same LIT idea.   python -X utf8 research/wave26/s-lit/tuning.py [near] -> tuning.json / tuning_near.json (1 min each)"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import study as S  # noqa: E402
G = {"window": [[[120, 930]], [[0, 1440]], [[120, 480]], [[120, 660]]], "disp": [0., .4, .8, 1.2], "depth": [0., .5, 1.], "idm_a": [None, [1., 36, 1], [2., 36, 1]],
     "cisd1m": [10, 15, 22, 30], "wait": [4, 6, 12], "be_r": [None, 1., 1.5], "max_rr": [5., 8., None], "min_rr": [1., 1.5, 2.], "max_stop": [60., 80., 120.],
     "monday": [True, False], "t_check": [S.LIVE["t_check"], None]}


def one(a):
    _, T = S.job(a); o = {}
    for s in S.SPANS:
        x = [t for t in T if S.span(t[0]) == s]; m = S.summ([t[0] for t in x], [t[3] for t in x], s)
        o[s] = [len(x), round(float(np.mean([t[4] for t in x])), 3) if x else 0., m["month"]]
    return a[0], o


def rank(x):
    return np.argsort(np.argsort(x)).astype(float)


def main(near=False):
    rng = np.random.default_rng(30 if near else 29); P = {"LIVE": {}}
    while len(P) < (301 if near else 451):
        c = {k: v[int(rng.integers(len(v)))] for k, v in G.items()}
        if near:
            ks = rng.choice(list(G), int(rng.integers(1, 4)), replace=False); c = {k: c[k] for k in ks if c[k] != S.LIVE[k]}
            if not c: continue
        P[json.dumps(c, sort_keys=True)] = c
    with Pool(3) as p: R = dict(p.imap_unordered(one, list(P.items()), chunksize=8))
    L = R.pop("LIVE"); A = {s: np.array([r[s] for r in R.values()], float) for s in S.SPANS}; out = {"settings": len(R), "spans": {}}
    for s, a in A.items():
        out["spans"][s] = {"live_month": L[s][2], "live_R": L[s][1], "middle_month": round(float(np.median(a[:, 2]))), "middle_R": round(float(np.median(a[:, 1])), 2), "p10_p90_month": [round(float(x)) for x in np.percentile(a[:, 2], [10, 90])],
                           "make_money_pct": round(100 * float((a[:, 2] > 0).mean())), "live_beats_pct_by_dollars": round(100 * float((a[:, 2] < L[s][2]).mean())), "live_beats_pct_by_R": round(100 * float((a[:, 1] < L[s][1]).mean()))}
    top = A["H1"][:, 2] >= np.percentile(A["H1"][:, 2], 90)
    out["after_picking_on_H1"] = {s: {"best_tenth_month": round(float(A[s][top, 2].mean())), "all_others_month": round(float(A[s][~top, 2].mean()))} for s in S.SPANS}
    tr = A["H1"][:, 1] >= np.percentile(A["H1"][:, 1], 90)
    out["after_picking_on_H1_by_R"] = {s: {"best_tenth_month": round(float(A[s][tr, 2].mean())), "best_tenth_R": round(float(A[s][tr, 1].mean()), 2), "all_others_month": round(float(A[s][~tr, 2].mean())), "all_others_R": round(float(A[s][~tr, 1].mean()), 2)} for s in S.SPANS}
    out["rank_corr"] = {f"H1->{s}": {"dollars": round(float(np.corrcoef(rank(A["H1"][:, 2]), rank(A[s][:, 2]))[0, 1]), 2), "R": round(float(np.corrcoef(rank(A["H1"][:, 1]), rank(A[s][:, 1]))[0, 1]), 2)} for s in ("H2", "FRESH", "REF")}
    json.dump(out, open(os.path.join(HERE, "tuning_near.json" if near else "tuning.json"), "w"), indent=1); return out


if __name__ == "__main__":
    for k, v in main("near" in sys.argv).items(): print(k, json.dumps(v))
