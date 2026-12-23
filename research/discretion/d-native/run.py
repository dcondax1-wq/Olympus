"""d-native runner: every PREREG version two ways (template twin vs native rulebook), CG-1 verdict via s-gatecheck's cg1().
Research only. PREREG.md commit 3e9e3aa4.

    python -X utf8 research/discretion/d-native/run.py                 # full: 200 + 200 placebo shuffles each (~15 min, 4 CPUs)
    python -X utf8 research/discretion/d-native/run.py --placebo 20    # quick look
Writes results.json (one dict per version, foundry schema + cg1), trades/<id>_<mode>.csv.gz, prints a summary.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine as E  # noqa: E402
import families as F  # noqa: E402

ROOT = E.ROOT
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "s-gatecheck"))
from rescore import cg1  # noqa: E402

H = E.H
N_TOTAL = 36
PREREG = "3e9e3aa4"


def retarget(specs, k):
    out = []
    for s in specs:
        s = dict(s)
        s["tg"] = [("pts", k * s["stop_d"], None)]
        out.append(s)
    return out


def period_rows(tr, sym):
    st = H.stats(tr, "usd", sym=sym)
    rows = []
    for name in [p[0] for p in H.PERIODS] + ["ALL"]:
        if st.empty:
            rows.append({"name": name, "trades": 0, "per_week": 0, "pf": None, "net": 0.0, "usd_month": 0.0, "max_dd": 0.0})
            continue
        r = st.loc[name]
        rows.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]),
                     "pf": None if pd.isna(r["PF"]) or not np.isfinite(r["PF"]) else float(r["PF"]), "net": float(r["net$"]),
                     "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                     "win_pct": None if pd.isna(r["win%"]) else float(r["win%"])})
    return rows, (st.attrs.get("by_year") if not st.empty else {})


def extras(tr):
    k = (tr["day"] <= pd.Timestamp(H.END)).to_numpy() if len(tr) else []
    x = tr.loc[k, "usd"].to_numpy(float) if len(tr) else np.array([])
    w, l = x[x > 0], x[x < 0]
    eq = np.cumsum(x) if len(x) else np.array([0.0])
    return {"trades": int(len(x)), "net": round(float(x.sum()), 0), "win_pct": round(100 * len(w) / len(x), 1) if len(x) else None,
            "avg_win": round(float(w.mean()), 0) if len(w) else None, "avg_loss": round(float(l.mean()), 0) if len(l) else None,
            "max_dd": round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 0) if len(x) else 0,
            "avg_micros": round(float(tr["qty"].mean()), 2) if len(tr) else None,
            "pf": round(float(w.sum() / -l.sum()), 2) if len(l) and l.sum() < 0 else None}


def month_share(tr):
    if not len(tr):
        return None
    d = pd.to_datetime(tr["day"])
    k = (d <= pd.Timestamp(H.END)).to_numpy()
    m = tr.loc[k, "usd"].groupby(d[k].dt.to_period("M").values).sum()
    tot = m.sum()
    return round(float(m.max() / tot), 3) if tot > 0 else None


def one(job):
    vid, fam, name, mode, n_pl = job
    fn = dict((v[0], v[3]) for v in F.VERSIONS)[vid]
    nat, tem = fn("NQ")
    specs = nat if mode == "native" else tem
    tr = E.simulate(specs, "NQ")
    rows, by_year = period_rows(tr, "NQ")
    out = {"id": f"{vid}-{mode}", "version": vid, "mode": mode, "name": f"{name} [{mode}]", "family": fam, "lane": "d-native",
           "prereg_commit": PREREG, "variants": 1, "periods": rows, "by_year": by_year, "extras": extras(tr),
           "signals": len(specs), "data": "NQ 5m 2021-10-18..2026-12-22; ES 5m 2025-04-14..",
           "prop_note": "holds overnight: no MFFU account" if vid == "GAP-ON" and mode == "native" else "intraday, flat 15:55 ET"}
    pls = {m: E.placebo(specs, "NQ", n_pl, m) for m in ("direction", "time")} if len(tr) else {}
    out["placebo"] = pls
    out["placebo_p_side"] = pls.get("direction", {}).get("p")
    out["placebo_p_time"] = pls.get("time", {}).get("p")
    dly = H.daily(tr) if len(tr) else None
    d1 = H.deflated_sharpe(dly, 1) if dly is not None else {"dsr": float("nan")}
    out["dsr_detail"] = d1
    out["dsr"] = d1.get("dsr")
    out["dsr_wave_n36"] = (H.deflated_sharpe(dly, N_TOTAL).get("dsr") if dly is not None else None)
    out["month_share_max"] = month_share(tr)
    nb = []
    for lab in ("down", "up"):
        if mode == "native":
            sp = fn("NQ", lab)[0]
        else:
            sp = retarget(tem, 1.5 if lab == "down" else 2.5)
        t2 = E.simulate(sp, "NQ")
        r2, _ = period_rows(t2, "NQ")
        nb.append({"label": lab, "periods": r2})
    out["neighbours"] = nb
    en, et = fn("ES")
    te = E.simulate(en if mode == "native" else et, "ES")
    out["es"] = {"net_all": round(float(te["usd"].sum()), 0) if len(te) else 0.0, "trades": int(len(te)),
                 "pf": extras(te)["pf"] if len(te) else None, "note": "ES 5m 2025-04-14..2026-12-22"}
    r = cg1(out)
    out["cg1"] = {k: {"ok": bool(ok), "why": w} for k, (ok, w) in r.items()}
    out["cg1_passed"] = int(sum(ok for ok, _ in r.values()))
    out["cg1_pass"] = out["cg1_passed"] == 6
    os.makedirs(os.path.join(HERE, "trades"), exist_ok=True)
    tr.to_csv(os.path.join(HERE, "trades", f"{vid}_{mode}.csv.gz"), index=False)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    jobs = [(v, f, nm, m, a.placebo) for v, f, nm, _ in F.VERSIONS for m in ("template", "native")
            if not a.only or v in a.only.split(",")]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(one, jobs))
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    for r in res:
        p = r["periods"]
        print(f"{r['id']:16} n{r['extras']['trades']:5} PF21-25 {p[0]['pf']} net {[round(x['net']) for x in p[:4]]} "
              f"pl {r['placebo_p_side']}/{r['placebo_p_time']} dsr {r['dsr']} ES {r['es']['net_all']} "
              f"nb {[round(n['periods'][0]['net']) for n in r['neighbours']]} ms {r['month_share_max']} CG1 {r['cg1_passed']}/6")


if __name__ == "__main__":
    main()
