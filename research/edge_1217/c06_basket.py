"""Night 1217, ADDENDUM B / C06 (NQ + ES part): the repo's noise-area momentum rule `na_vm125_1000_n99_fixed` on ES, and
whether an NQ + ES basket diversifies it. Pre-registered in DESIGN.md addendum B (commit 47eec21e). Paper research only.

    python -X utf8 research/edge_1217/c06_basket.py      # -> c06.json

tools/div_search.py is used unchanged; for ES its module constants are swapped inside this process only (PV $5 = MES,
same $1.90 commission + 1 tick a fill) and its data root points at a temp folder whose data/NQ_5m.csv IS data/ES_5m.csv.
"""
from __future__ import annotations

import collections
import json
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from tools import div_search as ds  # noqa: E402

CID = "na_vm125_1000_n99_fixed"
CFG = {"fam": "NA", "vm": 1.25, "start": (10, 0), "maxn": 99, "exit": "fixed", "upd": "check", "vxn": None}
SPANS = {"ES-span": ("2025-04-14", "2026-12-31"), "2025 Apr-Dec": ("2025-04-14", "2025-12-31"),
         "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-10-31"), "NovDec": ("2026-11-01", "2026-12-31")}


def run_market(sym, pv, risk_usd):
    ds._D.clear()
    if sym == "ES":
        tmp = tempfile.mkdtemp(prefix="c06_")
        os.makedirs(os.path.join(tmp, "data"))
        os.symlink(os.path.join(ROOT, "data", "ES_5m.csv"), os.path.join(tmp, "data", "NQ_5m.csv"))
        os.symlink(os.path.join(ROOT, "data", "VXN_1d.csv"), os.path.join(tmp, "data", "VXN_1d.csv"))
        old = (ds.ROOT, ds.PV)
        ds.ROOT, ds.PV = tmp, pv
        try:
            W = ds.run_na(CFG)
            T = ds.booked(W, risk_usd=risk_usd)
        finally:
            ds.ROOT, ds.PV = old
            ds._D.clear()
    else:
        W = ds.run_na(CFG)
        T = ds.booked(W, risk_usd=risk_usd)
    return T


def daily(T):
    by = collections.defaultdict(float)
    for t in T:
        by[t["day"]] += t["pnl"]
    return by


def stats(by, days):
    u = np.array([by.get(d, 0.0) for d in days])
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min()) if len(u) else 0.0
    traded = u[u != 0]
    g, l = traded[traded > 0].sum(), -traded[traded < 0].sum()
    return {"net": round(float(u.sum())), "mo": round(float(u.sum()) / (len(days) / 21.0)) if days else None,
            "max_dd": round(dd), "worst_day": round(float(u.min())) if len(u) else None,
            "pf_days": round(g / l, 2) if l > 0 else None}


def main():
    TN = run_market("NQ", 2.0, 500.0)
    TE = run_market("ES", 5.0, 500.0)
    TN2 = run_market("NQ", 2.0, 250.0)
    TE2 = run_market("ES", 5.0, 250.0)
    dn, de = daily(TN), daily(TE)
    dn2, de2 = daily(TN2), daily(TE2)
    # common calendar: days both files have a full session (ES file from 2025-04-14)
    B = ds.D()
    nq_days = set(B.days)
    out = {"made": "2026-12-17", "design": "DESIGN.md addendum B (47eec21e)", "rule": CID, "spans": {}}
    for sp, (a, z) in SPANS.items():
        days = sorted(x for x in nq_days if a <= x <= z)
        if not days:
            continue
        x = np.array([dn.get(d, 0.0) for d in days])
        y = np.array([de.get(d, 0.0) for d in days])
        both = (x != 0) & (y != 0)
        corr_all = float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else None
        corr_both = float(np.corrcoef(x[both], y[both])[0, 1]) if both.sum() > 5 else None
        basket = {d: dn2.get(d, 0.0) + de2.get(d, 0.0) for d in days}
        nt = sum(1 for t in TN if a <= t["day"] <= z)
        et_ = sum(1 for t in TE if a <= t["day"] <= z)
        out["spans"][sp] = {"sessions": len(days), "nq_trades": nt, "es_trades": et_,
                            "corr_daily_pnl_all_days": round(corr_all, 3) if corr_all is not None else None,
                            "corr_daily_pnl_both_traded": round(corr_both, 3) if corr_both is not None else None,
                            "same_side_share_both_traded": None,
                            "NQ_alone_500": stats(dn, days), "ES_alone_500": stats(de, days),
                            "basket_250_each": stats(basket, days)}
    corr = out["spans"]["ES-span"]["corr_daily_pnl_all_days"]
    out["killed"] = bool(corr is not None and corr > 0.6)
    json.dump(out, open(os.path.join(HERE, "c06.json"), "w"), indent=1)
    for sp, r in out["spans"].items():
        print(sp, json.dumps(r))
    print("KILLED (corr > 0.6):", out["killed"])
    return out


if __name__ == "__main__":
    main()
