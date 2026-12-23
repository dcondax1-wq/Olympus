"""s-live-cg1: live LIT re-runs for the CG-1 neighbours (stop range x0.8 / x1.25) and the ES rule. Engine READ ONLY.
Same calls as research/discretion/d-risk/regen.py (live_model.json "lit", sessions since 2021-10-18); ES via
tools/other_markets.run_market (engine/lit_markets route) with an MES spec made here, 5m execution (no ES 1m file).

    python -X utf8 research/foundry/s-live-cg1/lit_runs.py nq     -> runs/lit_base.json, lit_n08.json, lit_n125.json
    python -X utf8 research/foundry/s-live-cg1/lit_runs.py es     -> runs/lit_ES.json
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
SINCE = "2021-10-18"
RUNS = os.path.join(HERE, "runs")


def rows(T, pv, comm_engine, comm=1.90):
    out = []
    for t in T:
        q = int(t["qty"])
        pts = (t["pnl"] + comm_engine * q) / (pv * q)
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t.get("exit_t") or 0), "dir": int(t["dir"]),
                    "exit": t.get("exit"), "entry": t["entry_px"], "stop": t["stop_px"], "target": t["target_px"],
                    "risk": round(abs(t["entry_px"] - t["stop_px"]), 4), "pts": round(pts, 4), "usd_micro": round(pts * pv - comm, 4)})
    return out


def nq():
    from engine import lit
    from tools import lit_final as F
    from tools import lit_rev_exit as R
    c = R.cx()
    M = c["M"]
    ss = [str(d) for d, s, e in M.days if str(d) >= SINCE]
    P0 = {**lit.DEFAULTS, **R.LIVE}
    Mm, C = F.market(P0["ref"], P0["extra_boxes"])
    for nm, f in (("base", 1.0), ("n08", 0.8), ("n125", 1.25)):
        P = dict(P0, min_stop=round(8.0 * f, 4), max_stop=round(80.0 * f, 4))
        t0 = time.time()
        T = lit.run_x(Mm, C, P, ss, B1=F.bars(M, "1m"), B5=F.bars(M, "5m"))
        json.dump({"params": {"min_stop": P["min_stop"], "max_stop": P["max_stop"]}, "trades": rows(T, lit.PV, lit.COMM)},
                  open(os.path.join(RUNS, f"lit_{nm}.json"), "w"))
        print(nm, len(T), f"{time.time() - t0:.0f}s", flush=True)


def es():
    from engine import lit
    from engine import lit_markets as IN
    from tools import other_markets as OM
    s = IN.Spec("ES", "MES", "Micro E-mini S&P 500", "CME", 0.25, 5.0, 1.90, "MFFU CME equity micro $1.90", "VIX", "HMUZ")
    b5, b1 = OM.load_bars("ES", os.path.join(ROOT, "data"))
    k = OM.k_ratio(b5)
    T = OM.run_market(s, b5, None, k["k"], None, ["main"])["main"]
    json.dump({"k": k, "params": IN.params(s, k["k"], "main"), "tf": "5m (no ES 1m file)", "trades": rows(T, 5.0, 1.90)},
              open(os.path.join(RUNS, "lit_ES.json"), "w"))
    print("ES", len(T), k)


if __name__ == "__main__":
    {"nq": nq, "es": es}[sys.argv[1]]()
