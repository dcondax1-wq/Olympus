"""ORACLE (Atomic Edge round 2): a calibrated probability that a LIT setup reaches its target before its stop.

Every LIT candidate that passes the live setup filters is filled and walked by LIT's own backtest (engine/lit.simulate_x,
read-only) with its live stop and target but no breakeven and no 15-minute check, so each ends at the target (1), the stop (0)
or the 15:55 flat (dropped: neither barrier). One row per fill (same day + entry time + side = one row).
A logistic regression on at most 5 features known at the entry (picked by forward selection on 2026 Jan-Jun only, blocked
5-fold cross-validated log loss), fitted on Jan-Jun, scored on Jul-Dec (and 2021-25 for reference): Brier score and log loss
vs the Jan-Jun base rate, a reliability table, and whether the top half of the forecasts earns more R than the bottom half.

RESEARCH ONLY.   python -X utf8 research/atomic/oracle.py
"""
from __future__ import annotations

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

NB = int(os.environ.get("ATOMIC_NBOOT", "2000"))
FEATS = ["disp", "depth_atr", "risk_atr", "rr", "idm_n", "vol_pct", "vix", "pre0930", "long"]
MAX_F = 5


def jf(x, nd=4):
    if x is None:
        return None
    x = float(x)
    return None if not math.isfinite(x) else round(x, nd)


# ------------------------------------------------------------------ logistic regression (Newton, small ridge)
def logit_fit(X, y, lam=1e-2, it=50):
    X1 = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X1.shape[1])
    R = lam * np.eye(X1.shape[1]); R[0, 0] = 0.0
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(X1 @ w, -30, 30)))
        g = X1.T @ (p - y) + R @ w
        Hm = (X1 * (p * (1 - p))[:, None]).T @ X1 + R
        step = np.linalg.solve(Hm, g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def logit_pred(w, X):
    return 1 / (1 + np.exp(-np.clip(np.column_stack([np.ones(len(X)), X]) @ w, -30, 30)))


def logloss(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())


def brier(y, p):
    return float(((p - y) ** 2).mean())


def reliability(y, p, nb=5):
    qs = np.quantile(p, np.linspace(0, 1, nb + 1))
    out = []
    for i in range(nb):
        m = (p >= qs[i]) & ((p <= qs[i + 1]) if i == nb - 1 else (p < qs[i + 1]))
        if m.any():
            out.append({"p_lo": jf(qs[i], 3), "p_hi": jf(qs[i + 1], 3), "n": int(m.sum()), "pred": jf(p[m].mean(), 3), "obs": jf(y[m].mean(), 3)})
    return out


# ------------------------------------------------------------------ rows
def build_rows():
    from engine import lit
    lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
    P = {**lit.DEFAULTS, **lm["lit"]}
    M = lit.Market(extra_boxes=P["extra_boxes"])
    C = lit.candidates(M, ref=P["ref"])
    B1 = lit.bars_1m(M) if P["tf"] == "1m" else None
    B5 = lit.bars_5m(M)
    Bk = A.Bars.from_kit("NQ")
    Pq = {**P, "be_r": None, "t_check": None}
    names = set(P["sweep_names"]) if P.get("sweep_names") else None
    rows, seen = [], set()
    dm, age, _ = P["idm_a"]
    for z in C:
        if z["day"] < "2021-11-09" or z.get("mkt") or not lit.setup_ok(z, P, names):
            continue
        ep = min(float(z["ref_d"]), z["trig_c"])
        stop = z["ext_d"] - P["stop_buf"]
        risk = ep - stop
        if not (P["min_stop"] <= risk <= P["max_stop"]):
            continue
        sh = z["entry_d"] - ep
        TT = {c: [x + sh for x in v] for c, v in lit.targets_x(M, z, P).items()}
        best = None
        for c in P["classes"]:
            for dist in TT.get(c, []):
                if dist >= P["min_rr"] * risk:
                    best = dist if best is None else min(best, dist)
                    break
        if best is None:
            continue
        tp = min(best, P["max_rr"] * risk) if P["max_rr"] else best
        use1 = P["tf"] == "1m" and B1 is not None and int(M.day_of[z["entry_i"]]) in B1.full
        Bx = B1 if use1 else B5
        tgt = ("lvl", ep + tp, False) if P.get("cisd1m") else ("pts", tp)
        t = lit.simulate_x(M, Bx, z, ep, tgt, stop, Pq)
        if not t or t.get("pending"):
            continue
        key = (z["day"], int(t["entry_t"]), int(z["dir"]))
        if key in seen:
            continue
        seen.add(key)
        if t["exit"] not in ("TARGET", "STOP"):
            continue
        k = int(M.day_of[z["entry_i"]])
        vix = M.ctx[k].get("vix")
        # every feature is known at the entry: setup geometry (bars up to the trigger), prior-day VIX, prior-days ATR pct
        A.need(int(z["entry_i"]), int(z["entry_i"]), "oracle features")
        rows.append({"day": z["day"], "y": 1 if t["exit"] == "TARGET" else 0, "r": float(t["r"]),
                     "disp": float(z["disp"]), "depth_atr": float(z["depth_atr"]), "risk_atr": risk / max(float(z["atr"]), 1e-9),
                     "rr": tp / risk,
                     "idm_n": float(sum(1 for dd, aa in (z.get("idm_a") or []) if dd <= dm and aa <= age)),
                     "vol_pct": float(Bk.datr_pct[k]) if k < len(Bk.datr_pct) else np.nan, "vix": float(vix) if vix is not None else np.nan,
                     "pre0930": float(z["mod"] < 570), "long": float(z["dir"] > 0), "tf": Bx.secs // 60})
    return rows


def matrix(rows, feats):
    return np.array([[r[f] for f in feats] for r in rows], float)


def cv_logloss(rows, feats, k=5, lam=1e-2):
    n = len(rows)
    idx = np.array_split(np.arange(n), k)                 # contiguous blocks in time order
    X = matrix(rows, feats)
    y = np.array([r["y"] for r in rows], float)
    ll = []
    for f in idx:
        tr = np.setdiff1d(np.arange(n), f)
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
        w = logit_fit((X[tr] - mu) / sd, y[tr], lam)
        ll.append(logloss(y[f], logit_pred(w, (X[f] - mu) / sd)) * len(f))
    return sum(ll) / n


def run(L=None, rows=None, lam=1e-2):
    """lam = ridge on the standardised coefficients. The pre-registered run is lam = 0.01 (almost none); lam = 10 is a
    post-hoc sensitivity added after the first run (round-2 honesty log), never put through BH."""
    rows = build_rows() if rows is None else rows
    rows.sort(key=lambda r: r["day"])
    for r in rows:
        if np.isnan(r["vix"]):
            r["vix"] = 20.0                                  # 3 days without a VIX print: a neutral fill (disclosed)
        if np.isnan(r["vol_pct"]):
            r["vol_pct"] = 0.5
    per = {p: [r for r in rows if A.period_of(r["day"]) == p] for p in ("2021-25", "2026H1", "2026H2")}
    D, Ck = per["2026H1"], per["2026H2"]
    yD = np.array([r["y"] for r in D], float)
    base_cv = cv_logloss_base(D)
    chosen, path, tried = [], [], 0
    cur = base_cv
    while len(chosen) < MAX_F:
        scores = {}
        for f in FEATS:
            if f in chosen:
                continue
            scores[f] = cv_logloss(D, chosen + [f], lam=lam)
            tried += 1
        f_best = min(scores, key=scores.get)
        if scores[f_best] >= cur - 1e-4:
            break
        chosen.append(f_best); cur = scores[f_best]
        path.append({"add": f_best, "cv_logloss": jf(cur)})
    if L is not None:
        L.tried(tried)
    out = {"lam": lam, "n": {p: len(v) for p, v in per.items()}, "base_rate_disc": jf(yD.mean(), 3), "cv_logloss_base": jf(base_cv),
           "chosen": chosen, "path": path, "configs_tried": tried, "eval": {}}
    if not chosen:
        out["note"] = "no feature beat the base rate in Jan-Jun cross-validation: nothing to carry to Jul-Dec"
        return out, rows
    X = matrix(D, chosen)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    w = logit_fit((X - mu) / sd, yD, lam)
    out["coef_std"] = {f: jf(c, 3) for f, c in zip(["const"] + chosen, w)}
    for p in ("2026H1", "2026H2", "2021-25"):
        R = per[p]
        y = np.array([r["y"] for r in R], float)
        pr = logit_pred(w, (matrix(R, chosen) - mu) / sd)
        b = np.full(len(y), yD.mean())
        days = np.array([r["day"] for r in R])
        # per-row log-loss improvement over the base rate, day-block bootstrap (positive = the model helps)
        p_ = np.clip(pr, 1e-6, 1 - 1e-6)
        imp = -(y * np.log(b) + (1 - y) * np.log(1 - b)) + (y * np.log(p_) + (1 - y) * np.log(1 - p_))
        ci = A.mean_ci(imp, days, NB)
        rr = np.array([r["r"] for r in R], float)
        top = pr >= np.median(pr)
        dif = A.diff_ci(rr, top, days, NB)
        ev = {"n": int(len(y)), "base_rate": jf(y.mean(), 3), "brier_model": jf(brier(y, pr)), "brier_base": jf(brier(y, b)),
              "brier_skill": jf(1 - brier(y, pr) / brier(y, b), 4), "logloss_model": jf(logloss(y, pr)), "logloss_base": jf(logloss(y, b)),
              "logloss_gain": {k: jf(v) for k, v in ci.items() if k in ("effect", "lo", "hi", "p")},
              "top_half_minus_bottom_R": {k: jf(v) for k, v in dif.items() if k in ("effect", "lo", "hi", "p")},
              "reliability": reliability(y, pr)}
        out["eval"][p] = ev
        if L is not None and p != "2026H1":
            for nm, rr_ in (("logloss gain vs base rate", ci), ("top-half minus bottom-half R", dif)):
                row = {"exp": "ORACLE", "test": f"ORACLE.{nm}", "period": p, "unit": "nats per setup" if "logloss" in nm else "R", "note": ""}
                row.update({kk: (None if isinstance(vv, float) and np.isnan(vv) else vv) for kk, vv in rr_.items()})
                L.tests.append(row)
    return out, rows


def cv_logloss_base(rows, k=5):
    n = len(rows)
    y = np.array([r["y"] for r in rows], float)
    tot = 0.0
    for f in np.array_split(np.arange(n), k):
        tr = np.setdiff1d(np.arange(n), f)
        tot += logloss(y[f], np.full(len(f), y[tr].mean())) * len(f)
    return tot / n


if __name__ == "__main__":
    o, rows = run()
    print(json.dumps(o, indent=1)[:4000])
