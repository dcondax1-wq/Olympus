"""MORPHEUS (Atomic Edge round 2): market regimes you can see in real time, and whether LIT / ATLAS do better or worse in them.

(a) Buckets: daily-volatility percentile (ATR14 of the prior days vs the prior 250 days) x trend strength (20-day efficiency
    ratio = |net move| / sum of |daily moves|, as a percentile of the prior 250 days); terciles of each. Past data only.
(b) A Gaussian hidden Markov model (2 or 3 states, picked by BIC) on two daily features (log of the day's range / close and the
    close-to-close log return), fitted on 2026 Jan-Jun ONLY; every day is labelled with the one-step-ahead forecast made at the
    prior close (forward filter, never smoothed: no look-ahead).
Do the bots' trade results differ by regime in BOTH 2026 halves (and in 2021-25)? Is the label stable (transition matrix,
average run length)? Tests: difference in mean $ per trade (regime vs the rest), day-block bootstrap, BH with everything.

RESEARCH ONLY.   python -X utf8 research/atomic/morpheus.py   (reads research/atomic/nemesis_results.json for the trades)
"""
from __future__ import annotations

import collections
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research"))
from atomic import atomic as A  # noqa: E402

PERIODS = ("2021-25", "2026H1", "2026H2")
NB = int(os.environ.get("ATOMIC_NBOOT", "2000"))
FIT = ("2026-01-01", "2026-06-30")


def jf(x, nd=4):
    if x is None:
        return None
    x = float(x)
    return None if not math.isfinite(x) else round(x, nd)


# ------------------------------------------------------------------ daily features (past only)
def past_pct(x, k, lb=250, min_n=60):
    past = x[max(0, k - lb):k]
    past = past[~np.isnan(past)]
    if len(past) < min_n or np.isnan(x[k]):
        return np.nan
    return float((past < x[k]).mean())


def daily_table(B):
    """Per trading day k: features known at the START of day k (built from days < k only) and the day's own observation
    (used by the HMM only as the input of the NEXT day's forecast)."""
    nd = len(B.ds)
    cl, hi, lo = B.d_close, B.d_hi, B.d_lo
    seg_s = B.seg[B.ds]
    seg_e = B.seg[B.de - 1]
    ret = np.full(nd, np.nan)
    for k in range(1, nd):
        if seg_s[k] == seg_e[k - 1]:          # no contract roll between the two closes
            ret[k] = math.log(cl[k] / cl[k - 1])
    lrng = np.log(np.maximum(hi - lo, 0.25) / cl)
    # efficiency ratio over the 20 days before day k
    er = np.full(nd, np.nan)
    for k in range(21, nd):
        r = ret[k - 20:k]
        if np.isnan(r).any():
            continue
        tot = np.abs(r).sum()
        er[k] = abs(r.sum()) / tot if tot > 0 else np.nan
    er_pct = np.array([past_pct(er, k) for k in range(nd)])
    return {"ret": ret, "lrng": lrng, "vol_pct": B.datr_pct, "er": er, "er_pct": er_pct}


def tercile(p):
    return np.where(np.isnan(p), -1, np.where(p < 1 / 3, 0, np.where(p < 2 / 3, 1, 2)))


# ------------------------------------------------------------------ Gaussian HMM (diagonal), numpy
def _logN(X, mu, var):
    return -0.5 * (np.log(2 * np.pi * var)[None, :, :] + (X[:, None, :] - mu[None]) ** 2 / var[None]).sum(-1)


def hmm_fit(X, K, n_init=12, n_iter=200, seed=7):
    """EM (Baum-Welch, scaled) for a K-state HMM with diagonal Gaussian emissions. Returns the best of n_init starts."""
    rng = np.random.default_rng(seed)
    T, D = X.shape
    best = None
    for _ in range(n_init):
        mu = X[rng.choice(T, K, replace=False)].copy()
        var = np.tile(X.var(0), (K, 1))
        Am = np.full((K, K), 0.1 / max(K - 1, 1)) + np.eye(K) * (0.9 - 0.1 / max(K - 1, 1))
        pi = np.full(K, 1.0 / K)
        ll_old = -np.inf
        for _ in range(n_iter):
            lB = _logN(X, mu, var)
            mx = lB.max(1, keepdims=True)
            Bm = np.exp(lB - mx)
            al = np.zeros((T, K)); c = np.zeros(T)
            al[0] = pi * Bm[0]; c[0] = al[0].sum(); al[0] /= c[0]
            for t in range(1, T):
                al[t] = (al[t - 1] @ Am) * Bm[t]; c[t] = al[t].sum(); al[t] /= c[t]
            be = np.ones((T, K))
            for t in range(T - 2, -1, -1):
                be[t] = (Am @ (Bm[t + 1] * be[t + 1])) / c[t + 1]
            ga = al * be
            ga /= ga.sum(1, keepdims=True)
            xi = np.zeros((K, K))
            for t in range(T - 1):
                m = al[t][:, None] * Am * (Bm[t + 1] * be[t + 1])[None, :] / c[t + 1]
                xi += m / m.sum()
            ll = float(np.log(c).sum() + mx.sum())
            pi = ga[0] + 1e-6; pi /= pi.sum()
            Am = xi + 1e-6; Am /= Am.sum(1, keepdims=True)
            w = ga.sum(0) + 1e-9
            mu = (ga.T @ X) / w[:, None]
            var = np.maximum((ga.T @ X ** 2) / w[:, None] - mu ** 2, 1e-4)
            if ll - ll_old < 1e-6:
                break
            ll_old = ll
        if best is None or ll > best["ll"]:
            best = {"ll": ll, "mu": mu, "var": var, "A": Am, "pi": pi, "K": K}
    order = np.argsort(best["mu"][:, 0])                      # state 0 = the calmest (smallest log range)
    best["mu"], best["var"] = best["mu"][order], best["var"][order]
    best["A"] = best["A"][np.ix_(order, order)]
    best["pi"] = best["pi"][order]
    n_par = K * K - 1 + 2 * K * D
    best["bic"] = -2 * best["ll"] + n_par * math.log(T)
    return best


def hmm_forecast(X, H):
    """One-step-ahead state forecast for every row t from rows < t only: P(s_t | x_1..x_{t-1}) (forward filter).
    Rows with a missing x are skipped in the update (the forecast just propagates)."""
    T, K = len(X), H["K"]
    out = np.zeros((T, K))
    a = H["pi"].copy()
    for t in range(T):
        pred = a @ H["A"] if t > 0 else a
        out[t] = pred
        if np.isnan(X[t]).any():
            a = pred
            continue
        lb = _logN(X[t:t + 1], H["mu"], H["var"])[0]
        w = pred * np.exp(lb - lb.max())
        a = w / w.sum()
    return out


def transitions(lab, K):
    """Empirical day-to-day transition matrix of a label sequence (-1 = unlabelled, skipped) and the mean run length."""
    Mx = np.zeros((K, K))
    runs, cur, n = [], None, 0
    for x in lab:
        if x < 0:
            if cur is not None:
                runs.append(n)
            cur, n = None, 0
            continue
        if cur is not None:
            Mx[cur, x] += 1
        if x == cur:
            n += 1
        else:
            if cur is not None:
                runs.append(n)
            cur, n = x, 1
    if cur is not None:
        runs.append(n)
    rs = Mx.sum(1, keepdims=True)
    P = np.divide(Mx, rs, out=np.zeros_like(Mx), where=rs > 0)
    return {"matrix": [[jf(v, 3) for v in row] for row in P], "stay": jf(np.trace(Mx) / max(Mx.sum(), 1), 3),
            "mean_run_days": jf(np.mean(runs) if runs else np.nan, 2), "share": [jf((lab == k).sum() / max((lab >= 0).sum(), 1), 3) for k in range(K)]}


# ------------------------------------------------------------------ main
def run(L=None, nem=None):
    B = A.Bars.from_kit("NQ")
    D = daily_table(B)
    days = np.array(B.dkey)
    per = np.array([A.period_of(d) or "" for d in days])
    vt, tt = tercile(D["vol_pct"]), tercile(D["er_pct"])
    # HMM on 2026 Jan-Jun only; inputs: day k's own (log range, return) -> forecast for day k+1
    X = np.column_stack([D["lrng"], D["ret"]])
    fit_m = (days >= FIT[0]) & (days <= FIT[1]) & ~np.isnan(X).any(1)
    mu0, sd0 = X[fit_m].mean(0), X[fit_m].std(0)
    Z = (X - mu0) / sd0
    fits = {K: hmm_fit(Z[fit_m], K) for K in (2, 3)}
    K = min(fits, key=lambda k: fits[k]["bic"])
    H = fits[K]
    fc = hmm_forecast(Z, H)
    hl = np.where(np.arange(len(days)) < 1, -1, fc.argmax(1))
    if nem is None:
        nem = json.load(open(os.path.join(HERE, "nemesis_results.json"), encoding="utf-8"))
    di = {d: k for k, d in enumerate(days)}
    out = {"fit": {"K": K, "bic": {k: jf(f["bic"], 1) for k, f in fits.items()}, "n_fit_days": int(fit_m.sum()),
                   "state_mean_range_pct": [jf(100 * math.exp(m[0] * sd0[0] + mu0[0]), 2) for m in H["mu"]],
                   "state_mean_ret_pct": [jf(100 * (m[1] * sd0[1] + mu0[1]), 3) for m in H["mu"]],
                   "A_fit": [[jf(v, 3) for v in r] for r in H["A"]]},
           "stability": {}, "bots": {}}
    for p in PERIODS:
        m = per == p
        out["stability"][p] = {"vol_tercile": transitions(vt[m], 3), "trend_tercile": transitions(tt[m], 3),
                               "hmm": transitions(hl[m], K)}
    tests = []
    for bot in ("LIT", "ATLAS"):
        T = nem[bot]["trades"]
        k_ = np.array([di.get(t["day"], -1) for t in T])
        ok = k_ >= 0
        T = [t for t, o in zip(T, ok) if o]
        k_ = k_[ok]
        usd = np.array([t["usd"] for t in T], float)
        dd = np.array([t["day"] for t in T])
        pp = per[k_]
        v_, t_, h_ = vt[k_], tt[k_], hl[k_]
        tab = {}
        for p in PERIODS:
            mp = pp == p
            cells = {}
            for a in range(3):
                for b in range(3):
                    mm = mp & (v_ == a) & (t_ == b)
                    cells[f"v{a}t{b}"] = {"n": int(mm.sum()), "mean_usd": jf(usd[mm].mean(), 0) if mm.any() else None,
                                          "net_usd": jf(usd[mm].sum(), 0)}
            hm = {f"s{s}": {"n": int((mp & (h_ == s)).sum()), "mean_usd": jf(usd[mp & (h_ == s)].mean(), 0) if (mp & (h_ == s)).any() else None,
                            "net_usd": jf(usd[mp & (h_ == s)].sum(), 0)} for s in range(K)}
            vm = {f"v{a}": {"n": int((mp & (v_ == a)).sum()), "mean_usd": jf(usd[mp & (v_ == a)].mean(), 0) if (mp & (v_ == a)).any() else None}
                  for a in range(3)}
            tm = {f"t{b}": {"n": int((mp & (t_ == b)).sum()), "mean_usd": jf(usd[mp & (t_ == b)].mean(), 0) if (mp & (t_ == b)).any() else None}
                  for b in range(3)}
            tab[p] = {"grid": cells, "hmm": hm, "vol": vm, "trend": tm, "unlabelled": int((mp & ((v_ < 0) | (t_ < 0))).sum())}
            # pre-registered contrasts: high-vol tercile vs low, strong-trend tercile vs weak, the HMM's most volatile state vs the rest
            for name, g, keep in (("vol hi vs lo", v_ == 2, (v_ == 0) | (v_ == 2)), ("trend strong vs weak", t_ == 2, (t_ == 0) | (t_ == 2)),
                                  (f"hmm s{K - 1} vs rest", h_ == K - 1, h_ >= 0)):
                sel = mp & keep
                if L is not None:
                    L.tried()
                r = A.diff_ci(usd[sel], g[sel], dd[sel], NB)
                row = {"exp": "MORPHEUS", "test": f"MORPHEUS.{bot}.{name}", "period": p, "unit": "$ per trade (in - out)", "note": ""}
                row.update({kk: (None if isinstance(vv, float) and np.isnan(vv) else vv) for kk, vv in r.items()})
                tests.append(row)
                if L is not None:
                    L.tests.append(row)
        out["bots"][bot] = tab
    out["tests"] = tests
    out["labels_last10"] = {"days": list(days[-10:]), "vol": [int(x) for x in vt[-10:]], "trend": [int(x) for x in tt[-10:]],
                            "hmm": [int(x) for x in hl[-10:]]}
    return out


if __name__ == "__main__":
    r = run()
    print(json.dumps(r["fit"]))
    for t in r["tests"]:
        print(t["test"], t["period"], t.get("n_t"), t.get("n_c"), jf(t.get("effect"), 0), jf(t.get("p"), 3))
