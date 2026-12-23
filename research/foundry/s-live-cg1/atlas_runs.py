"""s-live-cg1: ATLAS members (EMA / MD / SR exactly as second_model.json) for the ES rule and the stop-range neighbours.
Copy of tools/atlas_es.members (READ ONLY use of tools/second_*.py, engine/) with two changes only, both in PREREG.md:
span end 2026-12-22 (atlas_es stops EMA at 2026-10-31) and a stop-range factor `ks` (neighbours x0.8 / x1.25 on NQ).
ES = atlas_es's own port (k 0.28, BE offset 0.75, build-up tol x k). One process per run (the generators keep module state).

    python -X utf8 research/foundry/s-live-cg1/atlas_runs.py NQ 0.8 out.json
    python -X utf8 research/foundry/s-live-cg1/atlas_runs.py ES 1.0 out.json
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
from tools import atlas_es as AE  # noqa: E402

END = "2026-12-22"


def members(sym, ks, path):
    from engine import lit
    from engine.data import load
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    from tools import second_md as SM
    from tools import second_sr as SR
    k = (1.0 if sym == "NQ" else AE.K)
    kst = k * ks                                        # stop range factor (neighbours); build-up tol follows the market only
    lit.BU_TOL_MIN = 1.5 * k
    cfg = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]
    df = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv"))
    RS.load_frame(df)
    if sym != "NQ":
        rolls = json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"]
        adj = np.zeros(RS.D["n"] if "n" in RS.D else len(RS.D["t"]))
        for r in rolls:
            adj[RS.D["t"] < r["switch_t"]] += r["gap"]
        RS.D["adj"] = adj
    out = {}
    t0 = time.time()
    c = cfg["ema_lon_vix"]
    E, X = dict(c["entry"]), dict(c["exit"])
    SE.MIN_STOP, SE.MAX_STOP = 6.0 * kst, 80.0 * kst
    SE.CPTS = AE.COMM / AE.PVI[sym]
    if sym != "NQ":
        X["beo"] = AE.BEO_ES
    U = SE.trades_of(E, X, span=("2021-10-01", END))
    out["EMA"] = [AE._rec(u, u["worst_pts"]) for u in U]
    print(sym, ks, "EMA", len(out["EMA"]), f"{time.time() - t0:.0f}s", flush=True)
    c = cfg["sr_nyreclaim"]
    key = dict(c["key"])
    key["max_stop"] = 80.0 * kst
    SR.outcomes.__defaults__ = (120.0 * kst, 6.0 * kst, 1.5)
    SR.D.clear(); SR._OC.clear()
    SR.data()
    TT = SR.set_targets(SR.trades_of(SR.run_key(key), "usd500", "nyreclaim"), key)
    out["SR"] = [AE._rec(t, -float(t["mae"]) * float(t["_x"]["risk"])) for t in TT]
    print(sym, ks, "SR", len(out["SR"]), f"{time.time() - t0:.0f}s", flush=True)
    c = cfg["macd_sweep"]
    gen, sim, flt = dict(c["gen"]), dict(c["sim"]), dict(c["flt"])
    SM.MIN_STOP, SM.MAX_STOP = 6.0 * kst, 80.0 * kst
    M = lit.Market(bars=load(sym, "5m"))
    b1 = None if sym == "NQ" else "none"                # NQ: the 1m path (as the live MD); ES: no 1m file -> 5m
    Xc = SM.Ctx(M, b1)
    C = SM.md_cands(Xc, **gen)
    outs = [SM.sim_x(Xc, z, sim) for z in C]
    TM = SM.greedy(Xc, C, outs, flt["kz"], flt["maxpd"], SM.md_filter(flt))
    out["MD"] = [AE._rec(t, t["_worst"]) for t in (SM.tr_rec(Xc, z, r, 1, "MD") for z, r in TM)]
    print(sym, ks, "MD", len(out["MD"]), f"{time.time() - t0:.0f}s", flush=True)
    json.dump(out, open(path, "w"))


if __name__ == "__main__":
    members(sys.argv[1], float(sys.argv[2]), sys.argv[3])
