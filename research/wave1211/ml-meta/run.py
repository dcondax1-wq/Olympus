"""WAVE 1211 ml-meta: purged walk-forward meta-label (logistic + boosting) on LIT / ATLAS / pooled, the skip gate in $, eval sims,
random-skip placebo and label-permutation p. Design: DESIGN.md (committed before this ran).

    python -X utf8 research/wave1211/ml-meta/run.py [n_perm_lr n_perm_gb]   -> results.json, summary.json
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
import warnings
from multiprocessing import Pool
from zoneinfo import ZoneInfo

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CACHE = os.path.join(ROOT, "research", "runs", "_cache")
ET = ZoneInfo("America/New_York")
EMBARGO_S = 2 * 86400
MIN_TRAIN = 150
RISK = 250.0
SKIP_Q = 0.25
SEED = 1211
NON_FEAT = {"id", "strat", "member", "day", "entry_t", "exit_t", "entry", "stop", "target", "R", "exit_kind", "mfe_R", "mae_R",
            "bars_held", "usd", "usd_meas", "y"}


def load():
    X = pd.read_pickle(os.path.join(CACHE, "w1211_feats.pkl")).sort_values("entry_t").reset_index(drop=True)
    micros = 125.0 / X.risk_pts                       # $250 risk at $2 a point a micro
    X["usd"] = RISK * X.R - np.where(X.strat == "LIT", 0.50 * micros, 0.0)          # LIT book $1.40 -> MFFU $1.90
    X["usd_meas"] = X.usd - np.where(X.strat == "ATLAS", 2.45 * micros, 0.0)       # ATLAS + measured 4.9 ticks / entry
    X["y"] = (X.R > 0).astype(int)
    for m in ("EMA", "MD", "SR"):
        X[f"member={m}"] = (X.member == m).astype(float)
    X["strat=LIT"] = (X.strat == "LIT").astype(float)
    return X


def feat_cols(X, kind):
    cols = [c for c in X.columns if c not in NON_FEAT and not c.startswith("session=asia")]
    if kind == "LIT":
        cols = [c for c in cols if not c.startswith("member=") and c != "strat=LIT"]
    elif kind == "ATLAS":
        cols = [c for c in cols if c not in ("fill_1m", "strat=LIT")]
    return cols


def mk(model):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    if model == "lr":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.1, max_iter=2000))
    return HistGradientBoostingClassifier(max_depth=3, max_iter=100, learning_rate=0.05, min_samples_leaf=30, l2_regularization=1.0,
                                          random_state=SEED)


def month_ts(m):
    return int(dt.datetime.fromisoformat(m + "-01").replace(tzinfo=ET).timestamp())


def folds(X):
    months = sorted(X.day.str[:7].unique())
    ex = X.exit_t.to_numpy(); mo = X.day.str[:7].to_numpy()
    out = []
    for m in months:
        tr = np.nonzero(ex < month_ts(m) - EMBARGO_S)[0]
        te = np.nonzero(mo == m)[0]
        if len(tr) >= MIN_TRAIN and len(te):
            out.append((tr, te))
    return out


def walk(A, y, F, model):
    """OOS p, and the skip threshold (25th pct of the training predictions) per trade."""
    n = len(y)
    P = np.full(n, np.nan); TH = np.full(n, np.nan)
    for tr, te in F:
        m = mk(model)
        m.fit(A[tr], y[tr])
        P[te] = m.predict_proba(A[te])[:, 1]
        TH[te] = np.quantile(m.predict_proba(A[tr])[:, 1], SKIP_Q)
    return P, TH


def auc(y, p):
    from sklearn.metrics import roc_auc_score
    ok = ~np.isnan(p)
    return float(roc_auc_score(y[ok], p[ok]))


def _perm(args):
    A, y, F, model, seed = args
    rng = np.random.default_rng(seed)
    ys = rng.permutation(y)
    P, _ = walk(A, ys, F, model)
    return auc(ys, P)


# ------------------------------------------------------------------ money
def spans_of(kind):
    if kind == "LIT":
        return {"2021-25": ("2000", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
                "2026Jul-Oct16": ("2026-07-01", "2026-10-16"), "2026Oct17-Dec3": ("2026-10-17", "2026-12-03")}
    return {"2021-25": ("2000", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-03")}


def stats(D, col, first_day, last_day):
    u = D[col].to_numpy()
    days = (dt.date.fromisoformat(last_day) - dt.date.fromisoformat(first_day)).days + 1
    if len(u) == 0:
        return {"n": 0}
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq][1:].clip(min=None))).min()) if len(eq) else 0.0
    dd = float(np.min(eq - np.maximum.accumulate(np.maximum(eq, 0)))) if len(eq) else 0.0
    gp, gl = u[u > 0].sum(), -u[u < 0].sum()
    return {"n": int(len(u)), "trades_wk": round(len(u) / (days / 7), 2), "win_pct": round(100 * (u > 0).mean(), 1),
            "pf": round(gp / gl, 2) if gl > 0 else None, "net_usd": round(float(u.sum())), "usd_month": round(float(u.sum()) / (days / 30.44)),
            "max_dd_usd": round(dd)}


def eval_sim(D, col, sess_days, target, dd_amt, scale=1.0):
    """Rolling daily starts over sess_days; EOD trailing floor (locks at +100); pass on a trade reaching target."""
    by_day = {}
    for d, u in zip(D.day, D[col] * scale):
        by_day.setdefault(d, []).append(u)
    res = []
    for s0 in range(len(sess_days)):
        bal, peak, floor = 0.0, 0.0, -dd_amt
        out = None
        for k in range(s0, len(sess_days)):
            for u in by_day.get(sess_days[k], []):
                bal += u
                if bal >= target:
                    out = ("pass", k - s0 + 1); break
                if bal <= floor:
                    out = ("fail", k - s0 + 1); break
            if out:
                break
            peak = max(peak, bal)
            floor = min(max(floor, peak - dd_amt), 100.0)
        res.append(out)
    n = len(res)
    if not n:
        return {}
    pas = [o[1] for o in res if o and o[0] == "pass"]
    fal = [o[1] for o in res if o and o[0] == "fail"]
    return {"starts": n, "median_days_to_pass": float(np.median(pas)) if pas else None,
            "pass10": round(100 * sum(d <= 10 for d in pas) / n, 1), "fail10": round(100 * sum(d <= 10 for d in fal) / n, 1),
            "pass30": round(100 * sum(d <= 30 for d in pas) / n, 1), "fail30": round(100 * sum(d <= 30 for d in fal) / n, 1)}


def session_days():
    d5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])
    et = pd.to_datetime(d5.time, unit="s", utc=True).dt.tz_convert(ET)
    s = sorted(set((et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")))
    return [d for d in s if dt.date.fromisoformat(d).weekday() < 5]


def run_set(X, kind, model, n_perm, sess_all, pool):
    D = X if kind == "POOLED" else X[X.strat == kind].reset_index(drop=True)
    cols = feat_cols(D, kind)
    A = D[cols].to_numpy(float); y = D.y.to_numpy()
    F = folds(D)
    t0 = time.time()
    P, TH = walk(A, y, F, model)
    oos = ~np.isnan(P)
    a = auc(y, P)
    base = np.array([y[tr].mean() for tr, te in F for _ in te])
    yo, po = y[oos], P[oos]
    brier = float(np.mean((po - yo) ** 2)); brier0 = float(np.mean((base - yo) ** 2))
    perms = pool.map(_perm, [(A, y, F, model, SEED + 1 + i) for i in range(n_perm)]) if n_perm else []
    p_perm = (1 + sum(x >= a for x in perms)) / (1 + len(perms)) if perms else None
    D = D.assign(p=P, th=TH, oos=oos, skip=oos & (P < TH))
    first_oos = D.day[oos].min()
    rng = np.random.default_rng(SEED)
    out = {"kind": kind, "model": model, "n_feats": len(cols), "n_oos": int(oos.sum()), "first_oos_day": first_oos,
           "auc_oos": round(a, 3), "brier_skill": round(1 - brier / brier0, 4), "perm_p": None if p_perm is None else round(p_perm, 4),
           "n_perm": len(perms), "perm_auc_p95": round(float(np.quantile(perms, 0.95)), 3) if perms else None, "secs": round(time.time() - t0)}
    strats = ["LIT", "ATLAS"] if kind == "POOLED" else [kind]
    out["by"] = {}
    for s in strats:
        Ds = D[(D.strat == s) & D.oos]
        sp = {}
        for nm, (a0, a1) in spans_of(s).items():
            lo = max(a0, first_oos) if nm == "2021-25" else a0
            Z = Ds[(Ds.day >= lo) & (Ds.day <= a1)]
            hi = min(a1, Ds.day.max()) if nm.startswith("2021") else a1
            ya = Z.y.to_numpy(); pa = Z.p.to_numpy()
            row = {"auc": round(auc(ya, pa), 3) if len(set(ya)) == 2 and len(ya) >= 10 else None}
            for col in ("usd", "usd_meas") if s == "ATLAS" else ("usd",):
                row[f"all_{col}"] = stats(Z, col, lo, hi)
                row[f"gated_{col}"] = stats(Z[~Z.skip], col, lo, hi)
            row["skipped"] = int(Z.skip.sum())
            row["skipped_usd"] = round(float(Z[Z.skip].usd.sum()))
            k = int(Z.skip.sum())
            if k and len(Z) > k:
                u = Z.usd.to_numpy()
                gated = u.sum() - Z[Z.skip].usd.sum()
                rnd = np.array([u.sum() - u[rng.choice(len(u), k, replace=False)].sum() for _ in range(2000)])
                row["placebo_p"] = round(float((1 + (rnd >= gated).sum()) / 2001), 4)
            sp[nm] = row
        out["by"][s] = sp
    # eval sims (all trades vs gated), 2026 starts and 2021-25 OOS starts; one account (pooled = both strategies on it)
    ev = {}
    Do = D[D.oos]
    for nm, (a0, a1) in {"2026": ("2026-01-01", "2026-12-03"), "2021-25": (first_oos, "2025-12-31")}.items():
        sd = [d for d in sess_all if a0 <= d <= a1]
        Z = Do[(Do.day >= a0) & (Do.day <= a1)]
        ev[nm] = {}
        for lab, ZZ in (("all", Z), ("gated", Z[~Z.skip])):
            ev[nm][lab] = {"25K_250": eval_sim(ZZ, "usd", sd, 1500, 1000), "50K_500": eval_sim(ZZ, "usd", sd, 3000, 2000, scale=2.0)}
            if kind != "LIT":
                ev[nm][lab]["25K_250_meas"] = eval_sim(ZZ, "usd_meas", sd, 1500, 1000)
    out["eval"] = ev
    # pass bar
    money_ok = all(r["gated_usd"].get("net_usd", -1e9) > r["all_usd"].get("net_usd", 0) and
                   (r["gated_usd"].get("pf") or 0) > (r["all_usd"].get("pf") or 0) for s in out["by"].values() for r in s.values())
    h2 = [r for s in out["by"].values() for nm, r in s.items() if nm in ("2026H2", "2026Jul-Oct16", "2026Oct17-Dec3")]
    plac_ok = all((r.get("placebo_p") or 1) <= 0.05 for r in h2)
    ev_ok = (ev["2026"]["gated"]["25K_250"].get("pass30", 0) >= ev["2026"]["all"]["25K_250"].get("pass30", 0))
    skill_ok = a > 0.5 and p_perm is not None and p_perm < 0.05 / 6
    out["gate"] = {"skill": skill_ok, "money_every_span": money_ok, "placebo_h2": plac_ok, "eval_25k": ev_ok,
                   "PASS": bool(skill_ok and money_ok and plac_ok and ev_ok)}
    # descriptive: boosting / logistic permutation importance on the OOS trades of the last fit (last fold model, OOS months)
    D.loc[:, ["id", "strat", "member", "day", "R", "usd", "p", "th", "skip"]].assign(model=model).to_csv(
        os.path.join(HERE, f"oos_{kind}_{model}.csv.gz"), index=False, compression="gzip", float_format="%.4f")
    print(kind, model, "AUC", out["auc_oos"], "p", out["perm_p"], "gate", out["gate"], f"{out['secs']}s", flush=True)
    return out


def importance(X, kind):
    """Descriptive only: which features the boosting leans on (permutation importance, fit on <= 2025, scored on 2026)."""
    from sklearn.inspection import permutation_importance
    D = X if kind == "POOLED" else X[X.strat == kind].reset_index(drop=True)
    cols = feat_cols(D, kind)
    tr = (D.day <= "2025-12-31").to_numpy(); te = ~tr
    m = mk("gb").fit(D[cols][tr].to_numpy(float), D.y[tr])
    r = permutation_importance(m, D[cols][te].to_numpy(float), D.y[te], scoring="roc_auc", n_repeats=20, random_state=SEED)
    o = sorted(zip(cols, r.importances_mean), key=lambda z: -z[1])[:10]
    return [(c, round(float(v), 4)) for c, v in o]


def univariate(X):
    """Descriptive: win % and $ by the sign of the owner's named indicators, per strategy, 2026 vs 2021-25 (no rule picked)."""
    out = {}
    for s in ("LIT", "ATLAS"):
        D = X[X.strat == s]
        for f in ("with_trend", "ema_stack_1h", "ema50_1h_side", "macd_hist_5m", "macd_hist_1h", "htf_trend_1d", "macd_div_5m"):
            for per, Z in (("2021-25", D[D.day < "2026"]), ("2026", D[D.day >= "2026"])):
                v = np.sign(Z[f]) if f not in ("with_trend", "macd_div_5m") else Z[f]
                g = {}
                for k in sorted(set(v)):
                    zz = Z[v == k]
                    g[str(int(k))] = {"n": int(len(zz)), "win": round(100 * zz.y.mean(), 1), "usd_per_trade": round(float(zz.usd.mean()), 1)}
                out[f"{s}|{f}|{per}"] = g
    return out


def main():
    n_lr = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    n_gb = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    X = load()
    sess_all = session_days()
    res = {"design": "research/wave1211/ml-meta/DESIGN.md", "n_trades": X.strat.value_counts().to_dict(),
           "span": [X.day.min(), X.day.max()], "variants": []}
    with Pool(4) as pool:
        for kind in ("LIT", "ATLAS", "POOLED"):
            for model in ("lr", "gb"):
                res["variants"].append(run_set(X, kind, model, n_lr if model == "lr" else n_gb, sess_all, pool))
                json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    res["importance_gb_fit_2021_25_score_2026"] = {k: importance(X, k) for k in ("LIT", "ATLAS")}
    res["univariate"] = univariate(X)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print("done")


if __name__ == "__main__":
    main()
