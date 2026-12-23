"""ES + neighbours for the playbook cells that hold periods / placebo / Sharpe (PREREG.md, fixed before looking).
ES: d-playbook's own build() + signals() run unchanged on ES 5m bars (load_bars "NQ" -> "ES" while they run), simulated on ES.
Neighbours: same NQ trades, the bin edges moved as PREREG.md says.

    python -X utf8 research/foundry/s-gate-rescore/playbook_es_nb.py --lane <d-playbook folder>   -> updates playbook_cells/results.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TARGETS = {"PB-IB_EXT-tod-1200-1400": ("IB_EXT", "tod"), "PB-OPEN_DRIVE_A-vixchg-flat": ("OPEN_DRIVE_A", "vixchg")}
A0, A1, END = "2021-10-18", "2025-12-31", "2026-12-17"


def load_lane(folder):
    spec = importlib.util.spec_from_file_location("pbrun", os.path.join(folder, "run.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.ROOT = ROOT          # data/news lives in this repo, not next to the lane copy
    return m


def sim_rows(sig, sym):
    rows = []
    for _, s in sig.iterrows():
        one = pd.DataFrame([s.drop(["setup", "sig_t"]).dropna().to_dict()])
        tr = H.simulate(one, sym, eod_mod=955)
        if len(tr):
            r = tr.iloc[0].to_dict()
            r["setup"], r["sig_t"] = s["setup"], s["sig_t"]
            rows.append(r)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane", required=True)
    a = ap.parse_args()
    run = load_lane(a.lane)
    # ---------------- ES: the lane's own code on ES bars
    orig = H.load_bars
    H.load_bars = lambda sym="NQ", tf="5m": orig("ES" if sym == "NQ" else sym, tf)
    try:
        be, de = run.build()
        sig = run.signals(be, de)
    finally:
        H.load_bars = orig
    sig = sig[sig.setup.isin([v[0] for v in TARGETS.values()])]
    tr = sim_rows(sig, "ES")
    tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    pv, cm = H.pv_of("ES"), H.comm_of("ES")
    q = np.clip(np.floor(250.0 / (tr["risk_pts"] * pv)), 1, 40)
    tr["usd250"] = (tr["pts"] * pv - cm) * q
    tr = run.tag(tr, de, {})
    tr["day"] = tr["day"].astype(str)
    tr = tr[tr.day <= END]
    tr.drop(columns=["et"]).to_csv(os.path.join(HERE, "playbook_cells", "es_trades.csv"), index=False)
    # ---------------- NQ neighbours
    bn, dn = run.build()
    nq = pd.read_csv(os.path.join(a.lane, "trades.csv.gz"))
    nq = nq[nq["day"] <= END].copy()
    et = pd.to_datetime(nq["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    nq["mod"] = et.dt.hour * 60 + et.dt.minute
    vc = dn["vixchg"].reindex(pd.to_datetime(nq["day"]).values).to_numpy()
    nq["vc"] = vc
    res = json.load(open(os.path.join(HERE, "playbook_cells", "results.json")))
    for s in res:
        if s["id"] not in TARGETS:
            continue
        setup, ctx = TARGETS[s["id"]]
        e = tr[(tr.setup == setup) & (tr[ctx].astype(str) == s["params"]["bin"])]
        s["es"] = {"net_all": round(float(e["usd250"].sum()), 0), "trades": int(len(e)), "pf": None if not len(e) else
                   (round(float(e.usd250[e.usd250 > 0].sum() / -e.usd250[e.usd250 < 0].sum()), 2) if (e.usd250 < 0).any() else None),
                   "span": f"{e.day.min() if len(e) else None} .. {e.day.max() if len(e) else None}",
                   "by_year": {y: round(float(g["usd250"].sum()), 0) for y, g in e.groupby(e.day.str[:4])}}
        g = nq[(nq.setup == setup) & (nq.day >= A0) & (nq.day <= A1)]
        if ctx == "tod":
            nbs = [("entry 11:30-13:30", (g["mod"] >= 690) & (g["mod"] < 810)), ("entry 12:30-14:30", (g["mod"] >= 750) & (g["mod"] < 870))]
        else:
            nbs = [("VIX change within +-4%", g["vc"].abs() <= 0.04), ("VIX change within +-6%", g["vc"].abs() <= 0.06)]
        s["neighbours"] = [{"name": n, "net_2021_25": round(float(g.loc[m, "usd250"].sum()), 0), "trades_2021_25": int(m.sum())}
                           for n, m in nbs]
        # check: the cell itself rebuilt from these columns = the stored cell
        own = g[(g["mod"] >= 720) & (g["mod"] < 840)] if ctx == "tod" else g[(g["vc"] >= -0.05) & (g["vc"] <= 0.05)]
        s["neighbour_check_own_2125"] = [round(float(own["usd250"].sum()), 0), s["periods"][0]["net"]]
        print(s["id"], s["es"], s["neighbours"], s["neighbour_check_own_2125"], flush=True)
    json.dump(res, open(os.path.join(HERE, "playbook_cells", "results.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
