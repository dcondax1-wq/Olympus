"""d-risk: regenerate the LIVE LIT + LIVE ATLAS trade streams 2021-10 -> 2026-12 with the existing backtest tools (engine READ ONLY),
keeping the fields the path rules need (entry/exit time, entry, stop, target, exit kind). Same calls as tools/livegap.lit_twin /
atlas_twin (the live params), only more fields kept and since 2021-10-18. Paper research only.

    python -X utf8 research/discretion/d-risk/regen.py lit|atlas   -> regen_<bot>.json next to this file
"""
import datetime as dt
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
SINCE = "2021-10-18"
PV = 2.0


def lit_stream():
    from engine import lit
    from tools import lit_final as F
    from tools import lit_rev_exit as R
    c = R.cx()
    M = c["M"]
    ss = [str(d) for d, s, e in M.days if str(d) >= SINCE]
    P = {**lit.DEFAULTS, **R.LIVE}
    Mm, C = F.market(P["ref"], P["extra_boxes"])
    T = lit.run_x(Mm, C, P, ss, B1=F.bars(M, "1m"), B5=F.bars(M, "5m"))
    out = []
    for t in T:
        q = int(t["qty"])
        pts = (t["pnl"] + lit.COMM * q) / (PV * q)
        risk = abs(t["entry_px"] - t["stop_px"])
        out.append({"bot": "lit", "day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t.get("exit_t") or 0),
                    "dir": int(t["dir"]), "exit": t.get("exit"), "entry": t["entry_px"], "stop": t["stop_px"],
                    "target": t["target_px"], "risk": round(risk, 2), "pts": round(pts, 4), "r": round(pts / risk, 3),
                    "mfe": t.get("mfe"), "tf": t.get("tf"), "qty_base": q})
    return out, ss


def atlas_stream():
    import pandas as pd
    from engine import second
    from tools.livegap import ATLAS_MEMBERS
    from zoneinfo import ZoneInfo
    d5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    d1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    lo = int(dt.datetime.fromisoformat(SINCE).replace(tzinfo=ZoneInfo("America/New_York")).timestamp())
    d5 = d5[d5.time >= lo - 86400 * 45].reset_index(drop=True)
    r = second.run(d5, one_min=d1, now=int(d5.time.max()) + 300, cfg=second.load_cfg(), lit=[])
    out = []
    for k, m in ATLAS_MEMBERS.items():
        for t in r["strategies"][k]["trades"]:
            if t["day"] >= SINCE and t.get("exit_kind") and t.get("exit_t"):
                out.append({"bot": "atlas", "member": m, "day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]),
                            "dir": int(t["dir"]), "exit": t["exit_kind"], "exit_px": t.get("exit"), "entry": t["entry"],
                            "stop": t["stop"], "target": t.get("target"), "r": round(float(t["r"]), 4), "risk": float(t["risk_pts"]),
                            "qty_base": int(t.get("qty") or 0)})
    out.sort(key=lambda t: t["entry_t"])
    busy = 0
    for t in out:                                   # ATLAS one-position rule (livegap.atlas_twin)
        t["one_position_skip"] = t["entry_t"] < busy
        if not t["one_position_skip"]:
            busy = t["exit_t"]
    return out


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] == "lit":
        T, ss = lit_stream()
        json.dump({"lit": T, "sessions": ss, "since": SINCE}, open(os.path.join(HERE, "regen_lit.json"), "w"))
    else:
        T = atlas_stream()
        json.dump({"atlas": T, "since": SINCE}, open(os.path.join(HERE, "regen_atlas.json"), "w"))
    print(sys.argv[1], len(T), "trades", round(time.time() - t0), "s")
