"""s-opendrive-fwd part 3: MFFU odds for the opening drive (OD-N template) alone, ORB-C native alone (watch), ATLAS alone and
ATLAS + OD, with s-prop's MFFU rules simulator exactly as s-combo-fwd used it (research/foundry/s-combo-fwd/sprop/, unchanged copy;
owner prices Builder 50K $91.80, Builder 25K $63, Rapid 25K $97.20 are in its mffu_sim.py). Research only.

    python -X utf8 research/foundry/s-opendrive-fwd/mffu.py [--paths 4000]   # ~3 min -> mffu.json

Rows: r = the trade's $ / ($ at risk) at its own size; open loss = the 5m-bar worst point against the fill (d-native engine 'mae'),
stop trades = their realised R; size per account = floor(account risk / (stop pts x $2)) whole micros ($500 on a 50K, $250 on 25K).
ATLAS = s-funded / s-combo-fwd's atlas_rows (real open losses, s-book refresh).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FOUNDRY))
SPROP = os.path.join(FOUNDRY, "s-combo-fwd", "sprop")
PATHS = 4000
_SP = {}


def sp():
    if "m" not in _SP:
        sys.path.insert(0, SPROP)
        spec = importlib.util.spec_from_file_location("sod_sprop_run", os.path.join(SPROP, "run.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["sod_sprop_run"] = m
        spec.loader.exec_module(m)
        _SP["m"] = m
    return _SP["m"]


def atlas_rows():
    SPr = sp()
    R = json.load(open(os.path.join(ROOT, "research", "anatomy", "trades_atlas.json")))
    out = []
    for x in (dict(zip(R["cols"], r)) for r in R["rows"]):
        mae = x.get("mae_r")
        out.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]), "mae_r": None if mae is None else -abs(float(mae)),
                    "pts": float(x["risk_pts"]) if x.get("risk_pts") else None, "exit_m": SPr.et_min(x["exit_t"])})
    last = max(r["day"] for r in out)
    F = json.load(open(os.path.join(FOUNDRY, "s-book", "atlas_refresh", "atlas.json")))
    for x in F["trades"]:
        if x["day"] > last:
            out.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]), "mae_r": None,
                        "pts": abs(float(x["entry"]) - float(x["stop"])), "exit_m": SPr.et_min(x["exit_t"])})
    return out


def dn_rows(path):
    SPr = sp()
    t = pd.read_csv(path)
    out = []
    for x in t.itertuples():
        r = float(x.usd) / (float(x.risk_pts) * 2.0 * float(x.qty))
        mae = r if x.reason == "STOP" else max(min(float(x.mae) / float(x.risk_pts), 0.0), -1.0)
        out.append({"day": pd.Timestamp(x.day).strftime("%Y-%m-%d"), "entry_t": int(x.entry_t), "r": r, "mae_r": min(mae, 0.0),
                    "pts": float(x.risk_pts), "exit_m": SPr.et_min(x.exit_t)})
    return out


def job(a):
    key, rows, start = a
    SPr = sp()
    _, r = SPr.sim_cell((key, rows, SPr.calendar(), start, PATHS, SPr.MAE_DEFAULT))
    return key, start, r


def main():
    global PATHS
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=4000)
    a = ap.parse_args()
    PATHS = a.paths
    od = dn_rows(os.path.join(HERE, "trades_od.csv.gz"))
    oc = dn_rows(os.path.join(ROOT, "research", "discretion", "d-native", "trades", "ORB-C_native.csv.gz"))
    at = atlas_rows()
    sets = {"OD alone": od, "ORB-C native alone (watch)": oc, "ATLAS alone": at, "ATLAS + OD": sorted(at + od, key=lambda x: x["entry_t"])}
    jobs = [(k, v, s) for k, v in sets.items() for s in (None, "2026-01-01")]
    with Pool(4) as p:
        res = p.map(job, jobs)
    out = {"paths": PATHS, "sim": "research/foundry/s-combo-fwd/sprop (s-prop mffu_sim, unchanged)", "sets": {}}
    for k, s, r in res:
        out["sets"].setdefault(k, {})["2026" if s else "all"] = r
    json.dump(out, open(os.path.join(HERE, "mffu.json"), "w"), indent=1)
    for k, v in out["sets"].items():
        for pool, r in v.items():
            print(f"{k:28s} {pool:4s} " + " | ".join(
                f"{acc} pass {x['p_pass']:.0%} d{x['pass_days_med']} pay {x['p_first_payout']:.0%} d{x['days_to_first_payout_med']} "
                f"${x['owner_usd_month']:.0f}/mo EV {x['ev_per_eval']:.0f}" for acc, x in r.items()))


if __name__ == "__main__":
    main()
