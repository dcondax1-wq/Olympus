"""s-days addendum C (PREREG.md): the 62 day facts on ATLAS's rules traded on ES. -> es.json. Research only.
    python3 -X utf8 tools/atlas_es.py members ES $ATL_TMP/es.json ; python3 -X utf8 research/wave26/s-days/es.py"""
import json
import os

import numpy as np
import pandas as pd

import cells as C
import run as R

PER = {"2025 Apr-Dec": ("2025-04-14", "2025-12-31"), "2026H1": R.PER["2026H1"], "2026H2": R.PER["2026H2"]}
NEAR = ["month_last3", "open_above", "post_holiday", "vix9d_vix_low", "on_range_low"]


def book(raw):
    U = sorted((dict(t, src=m) for m in ("EMA", "MD", "SR") for t in raw[m]), key=lambda t: (t["entry_t"], {"EMA": 0, "MD": 1, "SR": 2}[t["src"]]))
    out, busy, n = [], 0, {}
    for t in U:
        if t["entry_t"] < busy or n.get(t["day"], 0) >= 2 or not C.SINCE <= t["day"] <= C.END:
            continue
        busy, n[t["day"]] = t["exit_t"], n.get(t["day"], 0) + 1
        q = min(20, max(1, int(250 // (t["risk_pts"] * 5))))
        out.append({"day": t["day"], "src": t["src"], "entry_t": t["entry_t"], "A": (t["pts"] * 5 - 1.90) * q})
    d = pd.DataFrame(out)
    et = pd.to_datetime(d.entry_t, unit="s", utc=True).dt.tz_convert("America/New_York")
    m = et.dt.hour * 60 + et.dt.minute
    d["late"], d["B"] = (m >= 570) & (m < 1080), d.A
    return d


def effects(t, X, clock, per):
    G = R.Grid(t, X, clock)
    G.per = [np.flatnonzero((X.index >= a) & (X.index <= z)) for a, z in per.values()]
    g, _ = G.score()
    ix = np.concatenate(G.per)
    s, n = (np.where(G.lateC, v["late"][ix] @ G.X[ix], v["all"][ix] @ G.X[ix]) for v in ({k: G.D["A", k] for k in ("all", "late")}, G.N))
    b = np.where(G.lateC, G.D["A", "late"][ix].sum() / G.N["late"][ix].sum(), G.D["A", "all"][ix].sum() / G.N["all"][ix].sum())
    return G.names, g, np.where(n >= 10, s / np.maximum(n, 1) - b, np.nan)


if __name__ == "__main__":
    X, clock = C.cells()
    te = book(json.load(open(os.path.join(os.environ["ATL_TMP"], "es.json"))))
    tn, _, _ = R.load_book()
    nm, ge, ee = effects(te, R.with_holidays(X, te), clock, PER)
    _, gn, en = effects(tn, R.with_holidays(X, tn), clock, PER)
    f = pd.DataFrame({"es": ee, "nq": en}).dropna()
    out = {"es_book": {k: R.st(te.A[(te.day >= a) & (te.day <= z)], a, z) for k, (a, z) in PER.items()},
           "nearest_on_es": {c: [round(float(v)) for v in ge[nm.index(c)]] for c in NEAR},
           "es_better_in_all_3": [c for i, c in enumerate(nm) if (ge[i] > 0).all()], "of_those_nq_same_dates": {c: [round(float(v)) for v in gn[nm.index(c)]] for i, c in enumerate(nm) if (ge[i] > 0).all()},
           "rank_corr_nq_es_same_dates": round(float(f.corr("spearman").iloc[0, 1]), 2), "cells_compared": len(f)}
    json.dump(out, open(os.path.join(R.HERE, "es.json"), "w"), indent=1)
    print(json.dumps(out, indent=0))
