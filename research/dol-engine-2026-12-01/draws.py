"""Learned draw probabilities (DESIGN.md): samples -> walk-forward monthly logistic models -> out-of-sample stats.
    python -X utf8 research/dol-engine-2026-12-01/draws.py      -> models.json, draw_stats.json (+ scratch cache)
PAPER RESEARCH ONLY.
"""
from __future__ import annotations

import collections
import json
import os
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from engine import dol_map as DM  # noqa: E402

CACHE = os.environ.get("DOL_CACHE", os.path.join(tempfile.gettempdir(), "dol_engine_cache"))
_MAP = {}


def dmap():
    if "M" not in _MAP:
        _MAP["M"] = DM.DolMap.from_csv()
    return _MAP["M"]


def build_samples():
    M = dmap()
    os.makedirs(CACHE, exist_ok=True)
    fp = os.path.join(CACHE, "samples.npz")
    if os.path.exists(fp) and os.path.getmtime(fp) > os.path.getmtime(os.path.join(REPO, "data", "NQ_5m.csv")):
        z = np.load(fp, allow_pickle=True)
        return {k: z[k] for k in z.files}
    cm = (M.mod + 5) % 1440
    wd = np.asarray(M.etday.dayofweek)
    idx = np.flatnonzero((cm % 30 == 0) & (cm >= 120) & (cm <= 930) & (wd < 5)) + 1   # n = bars seen incl. this one
    X, y, rt, sid, kind, tier, clear, dr_, n_ = [], [], [], [], [], [], [], [], []
    t0 = time.time()
    for s, n in enumerate(idx):
        if n < 300 or n >= len(M.t):
            continue
        m = M.at(int(n))
        un = [x for x in m["pools"] if not x["swept"]]
        if not un:
            continue
        risk = (1 + s % 4) * m["atr"]
        un = [x for x in un if x["dist_pts"] / risk <= 10.0]
        if not un:
            continue
        lab, end = M.labels(int(n), m["price"], risk, un)
        for x, yy in zip(un, lab):
            X.append(DM.features(x, risk, m["atr"], m["mod"]))
            y.append(yy); rt.append(end); sid.append(s); kind.append(x["group"]); tier.append(x["tier"])
            clear.append(x["clear"]); dr_.append(x["dist_pts"] / risk); n_.append(n)
        if s % 5000 == 0:
            print(f"  samples {s}/{len(idx)} rows {len(y)} {time.time() - t0:.0f}s", flush=True)
    out = {"X": np.asarray(X, np.float32), "y": np.asarray(y, np.int8), "rt": np.asarray(rt, np.float64),
           "sid": np.asarray(sid, np.int32), "kind": np.asarray(kind), "tier": np.asarray(tier, np.int8),
           "clear": np.asarray(clear, bool), "dr": np.asarray(dr_, np.float32), "n": np.asarray(n_, np.int64)}
    np.savez_compressed(fp, **out)
    return out


def months_all():
    M = dmap()
    a, b = DM.month_key(M.t[0]), DM.month_key(M.t[-1])
    import pandas as pd
    return [p.strftime("%Y-%m") for p in pd.period_range(a, b, freq="M")]


def models(S=None):
    fp = os.path.join(HERE, "models.json")
    if os.path.exists(fp):
        d = json.load(open(fp))
        return {m: (DM.DrawModel.from_json(v) if v else None) for m, v in d.items()}
    S = S or build_samples()
    W = DM.walk_forward(S["X"], S["y"], S["rt"], months_all())
    json.dump({m: (v.to_json() if v else None) for m, v in W.items()}, open(fp, "w"), separators=(",", ":"))
    return W


def auc(y, p):
    o = np.argsort(p)
    r = np.empty(len(p)); r[o] = np.arange(1, len(p) + 1)
    n1 = y.sum(); n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / max(1, n1 * n0))


def main():
    t0 = time.time()
    S = build_samples()
    print(f"samples: {len(S['y'])} rows, base rate {S['y'].mean():.3f} ({time.time() - t0:.0f}s)", flush=True)
    W = models(S)
    M = dmap()
    # out-of-sample predictions: each row with the model of the month its sample was taken in
    mk = np.array([DM.month_key(int(M.tc[n - 1])) for n in S["n"]])
    p = np.full(len(S["y"]), np.nan)
    for m in np.unique(mk):
        if W.get(m) is not None:
            sel = mk == m
            p[sel] = W[m].predict(S["X"][sel])
    ok = ~np.isnan(p)
    y, pp = S["y"][ok].astype(float), p[ok]
    base = float(y.mean())
    st = {"rows": int(len(S["y"])), "oos_rows": int(ok.sum()), "first_model": min(m for m, v in W.items() if v),
          "auc": round(auc(y, pp), 4), "brier": round(float(((pp - y) ** 2).mean()), 4),
          "brier_base": round(float(((base - y) ** 2).mean()), 4), "base_rate": round(base, 4)}
    dec = np.quantile(pp, np.linspace(0, 1, 11))
    st["calibration"] = []
    for a, b in zip(dec[:-1], dec[1:]):
        sel = (pp >= a) & (pp <= b)
        st["calibration"].append({"p_lo": round(float(a), 3), "p_hi": round(float(b), 3), "pred": round(float(pp[sel].mean()), 3),
                                  "hit": round(float(y[sel].mean()), 3), "n": int(sel.sum())})

    def grp(keys):
        out = []
        kk = keys[ok]
        for k in sorted(set(kk.tolist()), key=str):
            sel = kk == k
            out.append({"type": str(k), "hit_rate": round(float(y[sel].mean()), 3), "pred": round(float(pp[sel].mean()), 3),
                        "avg_R": round(float(S["dr"][ok][sel].mean()), 2), "n": int(sel.sum())})
        return out
    st["by_pool_type"] = grp(S["kind"])
    st["by_clear"] = grp(np.where(S["clear"], "clear", "blocked"))
    st["by_tier"] = grp(np.array([f"tier {t}" for t in S["tier"]]))
    near = S["dr"] <= 3.0
    st["by_pool_type_within_3R"] = [dict(r, scope="dist <= 3R") for r in grp(np.where(near, S["kind"], "zz_far"))
                                    if r["type"] != "zz_far"]
    last = W[max(m for m, v in W.items() if v)]
    st["latest_model"] = {"features": list(DM.FEATURES), "coef_std": [round(w, 3) for w in last.w], "n": last.n}
    json.dump(st, open(os.path.join(HERE, "draw_stats.json"), "w"), indent=1)
    print(json.dumps({k: st[k] for k in ("rows", "oos_rows", "first_model", "auc", "brier", "brier_base", "base_rate")}))
    for r in st["by_pool_type"] + st["by_clear"] + st["by_tier"]:
        print(r)
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
