"""Data hub dollar (wave 12-26, lane d-crypto): how hard the dollar, the yen and oil pull at NQ.

    python -X utf8 tools/hubs/dollar_build.py [--out FILE] [--offline]

Source: FRED csv (free, no key): DTWEXBGS = Federal Reserve broad dollar index, DEXJPUS = yen per dollar, DCOILWTICO = WTI oil at Cushing (EIA).
The Fed's H.10 rates are noon New York buying rates, so NQ is read at 12:00 New York time too (data/NQ_5m.csv). The EIA gives no clock time
for its oil price, so oil keeps a small mismatch. The levels are kept in the output file; --offline (or a failed fetch) uses them.
"""
from __future__ import annotations

import argparse
import io
import json
import os

import numpy as np
import pandas as pd

import cross_core as cc

IDS = {"usd": "DTWEXBGS", "yen": "DEXJPUS", "oil": "DCOILWTICO"}
F, GRIP, FIT, PULL = ("usd", "yen", "oil"), 120, 120, 20


def levels(old: dict, offline: bool) -> tuple:
    if offline:
        return pd.DataFrame([r[:4] for r in old["px"]], columns=["d", *F]).set_index("d").astype(float), old.get("read", "")
    x = {}
    for k, i in IDS.items():
        t = pd.read_csv(io.BytesIO(cc.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}&cosd=2021-10-01")), index_col=0)
        x[k] = pd.to_numeric(t.iloc[:, 0], errors="coerce").dropna()
        if len(x[k]) < 1000:
            raise SystemExit(f"{i}: the file looks cut off")
    return pd.DataFrame(x).dropna(), pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d %H:%M ET")


def fit(X, y):
    """least squares with an intercept -> slopes, share of the moves explained"""
    A = np.column_stack([np.ones(len(X)), X])
    w = np.linalg.lstsq(A, y, rcond=None)[0]
    e = y - A @ w
    return w[1:], 1 - float((e ** 2).sum() / ((y - y.mean()) ** 2).sum())


def build(P: pd.DataFrame, read: str) -> dict:
    j = cc.nq_marks(cc.bars(), 720).join(P, how="inner").sort_index()
    j["nq"] = cc.nq_ret(j["c"], j["p"])
    for k in F:
        j["r_" + k] = j[k].pct_change()
        j["g_" + k] = j["nq"].rolling(GRIP).corr(j["r_" + k])
    d = j.iloc[1:].copy()
    X, y = d[["r_" + k for k in F]].values, d["nq"].values
    rows = []
    for i in range(len(d)):
        r = d.iloc[i]
        pull, r2, mv, nqm = None, None, None, None
        if i >= FIT - 1:
            w, r2 = fit(X[i - FIT + 1:i + 1], y[i - FIT + 1:i + 1])
            s = X[i - PULL + 1:i + 1].sum(0)
            # the pull adds up daily moves (what the fit was made of); what is shown as 'moved' is the true move, start to end
            pull, mv, nqm = [round(float(v) * 100, 2) for v in w * s], [round(float(v) * 100, 2) for v in np.prod(1 + X[i - PULL + 1:i + 1], 0) - 1], round(float(np.prod(1 + y[i - PULL + 1:i + 1]) - 1) * 100, 2)
        rows.append([d.index[i], *(None if not np.isfinite(r["g_" + k]) else round(float(r["g_" + k]), 2) for k in F), *(pull or [None] * 3), None if r2 is None else round(r2, 3), nqm, *(mv or [None] * 3)])
    yr, g = d.index.str[:4], {}
    _, allr2 = fit(X, y)
    # the strongest test of a fit is days it never saw: the slopes of the 120 days before, on the next 20
    e, t = 0.0, 0.0
    for a in range(FIT, len(d) - PULL + 1, PULL):
        w, _ = fit(X[a - FIT:a], y[a - FIT:a])
        m = y[a - FIT:a].mean()
        p = m + (X[a:a + PULL] - X[a - FIT:a].mean(0)) @ w
        e += ((y[a:a + PULL] - p) ** 2).sum()
        t += ((y[a:a + PULL] - m) ** 2).sum()
    nx = d["nq"].shift(-1)
    for k in F:
        r = d["r_" + k]
        lo, hi = r.quantile(0.05), r.quantile(0.95)
        c = cc.corr(d["nq"], r)
        g[k] = {"all": round(c, 3), "ci": cc.corr_ci(c, len(d)), "now": rows[-1][1 + F.index(k)], "cut": [round(float(lo) * 100, 2), round(float(hi) * 100, 2)],
                "years": [[int(a), round(cc.corr(z["nq"], z["r_" + k]), 2), len(z)] for a, z in d.groupby(yr) if len(z) >= 40],
                "up": cc.after(r >= hi, d["nq"]), "up1": cc.after(r >= hi, nx), "dn": cc.after(r <= lo, d["nq"]), "dn1": cc.after(r <= lo, nx),
                "range": [round(float(d["g_" + k].min()), 2), round(float(d["g_" + k].max()), 2)], "last": round(float(d[k].iloc[-1]), 2)}
    L = rows[-1]
    name = {"usd": "the dollar", "yen": "the yen", "oil": "oil"}
    top = max(F, key=lambda k: abs(L[4 + F.index(k)]))
    v = L[4 + F.index(top)]
    nqm = L[8]
    but = "and NQ did move that way" if v * nqm > 0 else f"yet NQ {'rose' if nqm > 0 else 'fell'} {abs(nqm):.1f}%"
    one = (f"{name[top][0].upper() + name[top][1:]} pulls hardest: worth about {abs(v):.1f}% {'up' if v > 0 else 'down'} in NQ over the last {PULL} days, {but}. "
           f"All three together explain only {round(L[7] * 100)}% of NQ's daily moves.")
    return {"id": "dollar", "asof": d.index[-1], "read": read, "since": d.index[0], "n": len(d), "one": one, "grip": GRIP, "fit": FIT, "pull": PULL,
            "src": "Federal Reserve noon rates (H.10) and EIA oil prices through FRED, NQ futures 5-minute bars read at noon New York time",
            "r2": round(allr2, 3), "r2new": round(float(1 - e / t), 3), "f": g, "days": rows,
            "px": [[i, *(round(float(r[k]), 4) for k in F)] for i, r in P.iterrows()]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(cc.OUT, "dollar.json"))
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    live = os.path.join(cc.OUT, "dollar.json")
    src = a.out if os.path.exists(a.out) else live
    old = json.load(open(src, encoding="utf-8")) if os.path.exists(src) else {}
    try:
        got = levels(old, a.offline)
    except OSError as e:                                                                    # no network tonight: the saved levels, their own read time
        if not old:
            raise
        print("source not reached, saved prices used:", e)
        got = levels(old, True)
    cc.write(a.out, build(*got))


if __name__ == "__main__":
    main()
