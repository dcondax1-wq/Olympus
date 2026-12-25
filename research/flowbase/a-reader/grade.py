"""Grade the exam. python grade.py <secret_dir> <answers.json> [--out results.json]   (answers.json = {arm: {rNN/cNN: {p, act, why}}})"""
import json, os, sys, warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from common import FEATS, NQ_COST_USD, NQ_USD_PT, CR_TAKER, HERE


def cl(x, g, w=None):
    """Mean of x with a standard error clustered by date; one-sided p that the mean is above 0."""
    x = np.asarray(x, float); w = np.ones(len(x)) if w is None else np.asarray(w, float)
    k = w > 0; x, w, g = x[k], w[k], np.asarray(g)[k]
    if len(x) < 3:
        return dict(n=float(w.sum()), mean=None, lo=None, hi=None, p=None)
    m = (w * x).sum() / w.sum(); u, gi = np.unique(g, return_inverse=True)
    s = np.bincount(gi, w * (x - m)); G = len(u)
    se = np.sqrt((s ** 2).sum() * G / (G - 1)) / w.sum(); t = stats.t(G - 1)
    return dict(n=round(float(w.sum()), 1), mean=float(m), lo=float(m - t.ppf(.975) * se), hi=float(m + t.ppf(.975) * se), p=float(t.sf(m / se)) if se > 0 else None)


def formula(sec):
    """The simple formula: logistic regression on 7 flow / price numbers, no intercept, learned on 200 OTHER crypto days."""
    T = json.load(open(os.path.join(sec, "train.json")))
    X = np.array([[r[f] for f in FEATS] for r in T]); y = np.array([r["y"] for r in T]); sd = X.std(0)
    m = LogisticRegression(C=1.0, fit_intercept=False).fit(X / sd, y)
    return lambda F: m.predict_proba(np.array([[f[k] for k in FEATS] for f in F]) / sd)[:, 1], dict(zip(FEATS, m.coef_[0].round(3).tolist())), len(T)


def top(p, frac=.2):
    """Weights of the 20% most confident answers; ties at the edge share the remaining places. 50 = no side."""
    c = np.abs(p - .5).round(6); need = frac * len(p); w = np.zeros(len(p))
    for v in sorted(set(c), reverse=True):
        k = c == v
        if v == 0 or need <= 0:
            break
        a = min(1, need / k.sum()); w[k] = a; need -= a * k.sum()
    return w


def money(side, K):
    """R gross, R net and $ per case (1 MNQ; crypto has no $, its net R uses the taker fee)."""
    g = np.array([k["g"] for k in K]) * side; R = np.array([k["R"] for k in K]); nq = np.array([k["mkt"] == "NQ" for k in K])
    c = np.where(nq, NQ_COST_USD / (R * NQ_USD_PT), 2 * CR_TAKER * np.array([k["px"] for k in K]) / R)
    return g, g - c, np.where(nq, (g - c) * R * NQ_USD_PT, np.nan)


def recal(p, y, fold):
    """Leave-one-pack-out rescaling of the odds: what is left once the over- or underconfidence is taken out."""
    x = np.log(np.clip(p, .02, .98) / (1 - np.clip(p, .02, .98)))[:, None]; q = np.zeros(len(p))
    for f in np.unique(fold):
        k = fold == f
        q[k] = LogisticRegression(C=1e6).fit(x[~k], y[~k]).predict_proba(x[k])[:, 1] if len(np.unique(x[~k])) > 1 else y[~k].mean()
    return q


def describe(p, act, K, fold):
    y = np.array([k["y"] for k in K]); d = np.array([k["day"] for k in K]); o = dict(n=len(K), up_rate=float(y.mean()))
    b = (p - y) ** 2; o["brier"] = float(b.mean()); o["skill_vs_50"] = cl(.25 - b, d); o["auc"] = float(roc_auc_score(y, p))
    rs = np.random.default_rng(1); u, gi = np.unique(d, return_inverse=True); idx = [np.nonzero(gi == i)[0] for i in range(len(u))]; A = []
    for _ in range(300):
        s = np.concatenate([idx[i] for i in rs.integers(0, len(u), len(u))])
        if 0 < y[s].mean() < 1: A.append(roc_auc_score(y[s], p[s]))
    o["auc_ci"] = np.percentile(A, [2.5, 97.5]).round(3).tolist()
    x = np.log(np.clip(p, .02, .98) / (1 - np.clip(p, .02, .98)))[:, None]
    o["cal_slope"] = float(LogisticRegression(C=1e6).fit(x, y).coef_[0][0]) if np.ptp(x) > 0 else None
    o["brier_recal"] = float(((recal(p, y, fold) - y) ** 2).mean()); o["mean_p"] = float(p.mean()); o["mean_conf"] = float(np.abs(p - .5).mean())
    side = np.sign(p - .5); k = side != 0; o["right_side"] = cl((side[k] == np.where(y[k] == 1, 1, -1)) - .5, d[k])
    said = np.where(p > .5, p, 1 - p); hit = np.where(p > .5, y, 1 - y); B = []
    for lo, hi in ((.5, .53), (.53, .56), (.56, .60), (.60, .65), (.65, 1.01)):
        q = (said > lo) & (said <= hi) if lo > .5 else (said > .5) & (said <= hi)
        if q.sum(): B.append(dict(said=f"{lo * 100:.0f}-{min(hi, 1) * 100:.0f}", n=int(q.sum()), avg_said=float(said[q].mean()), came_true=float(hit[q].mean())))
    o["calibration"] = B
    w = top(p); _, net, usd = money(side, K); gr = money(side, K)[0]
    o["top20"] = dict(hit=cl((hit - .5), d, w), said=float((w * said).sum() / max(w.sum(), 1e-9)), gross_R=cl(gr, d, w), net_R=cl(net, d, w))
    if K[0]["mkt"] == K[-1]["mkt"] == "NQ": o["top20"]["usd"] = cl(usd, d, w)
    if act is not None:
        s = np.array([dict(long=1, short=-1).get(a, 0) for a in act]); g, net, usd = money(s, K); w = (s != 0).astype(float)
        o["trades"] = dict(n=int(w.sum()), longs=int((s > 0).sum()), shorts=int((s < 0).sum()), gross_R=cl(g, d, w), net_R=cl(net, d, w))
        if K[0]["mkt"] == K[-1]["mkt"] == "NQ": o["trades"]["usd"] = cl(usd, d, w)
    return o


if __name__ == "__main__":
    sec, ans = sys.argv[1:3]; key = json.load(open(os.path.join(sec, "key.json"))); A = json.load(open(ans))
    ids = sorted(key); K = [key[i] for i in ids]; f, coef, ntr = formula(sec); y = np.array([k["y"] for k in K]); d = np.array([k["day"] for k in K])
    fold = np.array([i[:3] for i in ids]); P = {"formula": (f([k["feats"] for k in K]), None)}; miss = {}
    for arm, a in A.items():
        bad = [i for i in ids if not (isinstance(a.get(i, {}).get("p"), (int, float)) and 0 <= a[i]["p"] <= 100)]; miss[arm] = len(bad)
        P[arm] = (np.array([.5 if i in bad else a[i]["p"] / 100 for i in ids]), [a.get(i, {}).get("act", "pass") for i in ids])
    nq = np.array([k["mkt"] == "NQ" for k in K]); up = np.array([k["m"] > 0 for k in K])
    S = dict(all=np.ones(len(K), bool), NQ=nq, crypto=~nq, normal=up, flipped=~up)
    out = dict(formula=dict(coef=coef, trained_on=ntr), missing=miss, arms={})
    for arm, (p, act) in P.items():
        out["arms"][arm] = {s: describe(p[k], None if act is None else [a for a, q in zip(act, k) if q], [x for x, q in zip(K, k) if q], fold[k]) for s, k in S.items()}
    b = {a: (p - y) ** 2 for a, (p, _) in P.items()}; T = {}
    if "flow" in P:
        T["H1 flow reader beats 50/50"] = cl(.25 - b["flow"], d); T["H2 flow reader beats the formula"] = cl(b["formula"] - b["flow"], d)
        T["H5 NQ $ on the 20% most confident, flow reader"] = out["arms"]["flow"]["NQ"]["top20"]["usd"]
    if "guide" in P and "flow" in P:
        T["H3 the guide makes it better"] = cl(b["flow"] - b["guide"], d); T["H6 NQ $ on the 20% most confident, guide reader"] = out["arms"]["guide"]["NQ"]["top20"]["usd"]
    if "price" in P and "flow" in P:
        T["H4 seeing flow beats price only"] = cl(b["price"] - b["flow"], d)
    if "slow" in P and "flow" in P:
        T["H7 arguing both sides first makes it better"] = cl(b["flow"] - b["slow"], d)
    out["tests"] = T
    json.dump(out, open(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "results.json"), "w"), indent=1)
    for k, v in T.items(): print(f"{k}: {v['mean']:+.4f} [{v['lo']:+.4f}, {v['hi']:+.4f}] p {v['p'] if v['p'] is not None else float('nan'):.3f} n {v['n']}")
    for arm in out["arms"]:
        for s in ("all", "NQ", "crypto"):
            o = out["arms"][arm][s]; q = o["top20"]; t = o.get("trades")
            print(f"{arm:8s}{s:7s} brier {o['brier']:.4f} auc {o['auc']:.3f} {o['auc_ci']} slope {o['cal_slope'] or 0:.2f} recal {o['brier_recal']:.4f} right {o['right_side']['mean'] + .5:.3f} conf {o['mean_conf']:.3f}"
                  f" | top20 hit {q['hit']['mean'] + .5:.3f} said {q['said']:.3f} netR {q['net_R']['mean']:+.3f}" + (f" ${q['usd']['mean']:+.1f}" if 'usd' in q else "")
                  + (f" | trades {t['n']} netR {t['net_R']['mean'] or 0:+.3f}" + (f" ${t['usd']['mean'] or 0:+.1f}" if 'usd' in t else "") if t else ""))
