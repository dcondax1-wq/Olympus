"""s-entry step 1: the fixed ATLAS signals with their swept level, CISD level and VIX-band price. Research only.

    python -X utf8 research/wave26/s-entry/signals.py        -> signals_NQ.json, signals_ES.json

Runs the same generators as research/foundry/s-live-cg1/atlas_runs.py (read only) and stops if one trade differs from the stored file.
"""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CG = os.path.join(ROOT, "research", "foundry", "s-live-cg1", "runs")
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
END = "2026-12-22"


def build(sym):
    from engine import lit
    from engine.data import load
    from tools import atlas_es as AE
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    from tools import second_md as SM
    from tools import second_sr as SR
    k = 1.0 if sym == "NQ" else AE.K
    lit.BU_TOL_MIN = 1.5 * k
    cfg = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]
    RS.load_frame(pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv")))
    if sym != "NQ":
        adj = np.zeros(len(RS.D["t"]))
        for r in json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"]:
            adj[RS.D["t"] < r["switch_t"]] += r["gap"]
        RS.D["adj"] = adj
    out = []

    def add(mem, t, level, cisd, vix):
        out.append({"mem": mem, "day": str(t["day"]), "entry_t": int(t["entry_t"]), "dir": int(t["dir"]), "entry": float(t["entry"]),
                    "stop": float(t["stop"]), "target": None if t["target"] is None else float(t["target"]),
                    "exit": float(t["exit"]), "level": round(float(level), 2), "cisd": round(float(cisd), 2),
                    "vix": None if vix is None else round(float(vix), 2)})
    # EMA
    c = cfg["ema_lon_vix"]
    E, X = dict(c["entry"]), dict(c["exit"])
    SE.MIN_STOP, SE.MAX_STOP, SE.CPTS = 6.0 * k, 80.0 * k, AE.COMM / AE.PVI[sym]
    if sym != "NQ":
        X["beo"] = AE.BEO_ES
    U = SE.trades_of(E, X, span=("2021-10-01", END))
    d, df = SE.load(), SE.candidates()
    ix = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(df["sig"], df["dir"]))}
    for u in U:
        r = df.iloc[ix[(u["sig_i"], u["dir"])]]
        i, dr = int(r["sig"]), int(r["dir"])
        low = float(r["stop"]) + SE.TICK                                     # direction space
        s = d["sid"][i]
        add("EMA", u, dr * (low + float(r["sdepth"]) * d["atr"][i]), dr * float(r["lvl"]), d["open18"][s] + dr * d["vmove"][s])
    # S/R
    key = dict(cfg["sr_nyreclaim"]["key"])
    key["max_stop"] = 80.0 * k
    SR.outcomes.__defaults__ = (120.0 * k, 6.0 * k, 1.5)
    SR.D.clear(); SR._OC.clear()
    d = SR.data()
    LV = SR.levels(d, SR.LV_SETS[key["lv"]])
    for t in SR.set_targets(SR.trades_of(SR.run_key(key), "usd500", "nyreclaim"), key):
        x = t["_x"]
        p = [q for q, nm, _ in LV[x["s"]] if nm == x["nm"]]
        assert len(p) == 1
        add("SR", t, p[0], p[0], None)
    # MACD
    c = cfg["macd_sweep"]
    gen, sim, flt = dict(c["gen"]), dict(c["sim"]), dict(c["flt"])
    SM.MIN_STOP, SM.MAX_STOP = 6.0 * k, 80.0 * k
    M = lit.Market(bars=load(sym, "5m"))
    Xc = SM.Ctx(M, None if sym == "NQ" else "none")
    C = SM.md_cands(Xc, **gen)
    for z, r in SM.greedy(Xc, C, [SM.sim_x(Xc, z, sim) for z in C], flt["kz"], flt["maxpd"], SM.md_filter(flt)):
        cx = M.ctx[int(Xc.day[z["j"]])]
        add("MD", SM.tr_rec(Xc, z, r, 1, "MD"), z["level"], z["cisd"], cx["open18"] + z["dir"] * cx["vix_move"])
    # parity with the stored route
    old = json.load(open(os.path.join(CG, f"atlas_{sym}_1.0.json")))
    a = sorted((m, t["entry_t"], t["dir"], t["entry"], t["stop"], round(t["exit"], 2)) for m in old for t in old[m])
    b = sorted((t["mem"], t["entry_t"], t["dir"], t["entry"], t["stop"], round(t["exit"], 2)) for t in out)
    new = [q for q in b if q not in set(a)]                             # the ES file grew by one day after the stored run
    assert not set(a) - set(b), "a stored trade is missing"
    assert all(q[1] > max(x[1] for x in a) - 2 * 86400 for q in new), new
    print(sym, "newer than the stored file:", len(new))
    out.sort(key=lambda t: (t["entry_t"], t["mem"]))
    json.dump(out, open(os.path.join(HERE, f"signals_{sym}.json"), "w"), separators=(",", ":"))
    print(sym, len(out), "signals, every stored live-route trade reproduced to the cent")
    for m in ("EMA", "MD", "SR"):
        q = [t for t in out if t["mem"] == m]
        lr = [(t["entry"] - t["level"]) * t["dir"] / ((t["entry"] - t["stop"]) * t["dir"]) for t in q]
        cr = [(t["entry"] - t["cisd"]) * t["dir"] / ((t["entry"] - t["stop"]) * t["dir"]) for t in q]
        print("  ", m, len(q), "level sits R below entry, 10/50/90%:", np.round(np.percentile(lr, [10, 50, 90]), 2),
              "CISD:", np.round(np.percentile(cr, [10, 50, 90]), 2), "min/max", round(min(lr), 2), round(max(lr), 2))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        build(sys.argv[1])
    else:
        for s in ("NQ", "ES"):
            subprocess.run([sys.executable, "-X", "utf8", __file__, s], check=True)
