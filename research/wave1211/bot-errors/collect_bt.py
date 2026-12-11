"""wave1211 bot-errors: copy of research/twins-2026-12-02/collect.py writing bt_trades_full.json here (data to 2026-12-03).
Twins study, step 1: every LIT and ATLAS backtest trade 2021-2026, costs in. PAPER RESEARCH ONLY (reads the repo).

    python -X utf8 research/twins-2026-12-02/collect.py   -> trades.json (next to this file)

Re-uses the identity-checked live simulators of research/learned-exit-2026-12-01 (hook off = live exits: LIT 0 of 638,
EMA 0 of 651, S/R 0 of 379, MACD 0 of 2,631 candidates differ). Costs as that study: LIT +1 tick entry, +1 tick on every
non-target exit, $0.50/micro commission (0.25 pt); ATLAS the engine/costs.py extra entry / stop ticks. R = net points / risk.
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
LE = os.path.join(REPO, "research", "learned-exit-2026-12-01")
sys.path.insert(0, LE)
t0 = time.time()

import lit_run as LR  # noqa: E402  (module import builds the LIT market)
import atlas_run as AR  # noqa: E402


def lit_trades():
    U = LR.costed(LR.units(None))
    out = []
    for u in U:
        d = int(u["dir"])
        out.append({"bot": "LIT", "member": "LIT", "day": u["day"], "entry_t": u["entry_t"], "exit_t": u["exit_t"], "dir": d,
                    "entry": u["entry_px"], "stop": u["stop_px"], "target": u["target_px"], "risk": u["risk"],
                    "exit_kind": str(u["exit"]), "R": round(u["pts"] / u["risk"], 4), "mfe_r": u["mfe"],
                    "mae_r": round(-u["w1"] / u["risk"], 3), "tgt_r": round(u["tgt"] / u["risk"], 3)})
    return out


def atlas_trades():
    from engine import lit
    from tools import second_ema as SE, second_sr as SR, second_md as SM
    rows = AR.ema_rows()
    T_live = SR.run_key(AR.SR_KEY)
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **AR.MD_CFG["gen"])
    L = AR.run_all(rows, X, C, T_live, None)
    out = []
    for m in AR.MEMBERS:
        for t in L[m]:
            net = t["run_pts"] - AR.ENTRY_X - t["mkt_share"] * AR.EXIT_X
            risk = float(t["risk"])
            d = int(t["dir"])
            out.append({"bot": "ATLAS", "member": m, "day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]),
                        "dir": d, "entry": t["entry"], "stop": t["stop"], "target": t["target"], "risk": round(risk, 2),
                        "exit_kind": str(t["exit_kind"]), "R": round(net / risk, 4), "mfe_r": t["mfe_r"],
                        "mae_r": round(-(float(t["worst"]) - AR.ENTRY_X) / risk, 3),
                        "tgt_r": round((t["target"] - t["entry"]) * d / risk, 3)})
    return out


if __name__ == "__main__":
    A = lit_trades()
    print(f"[{time.time() - t0:4.0f}s] LIT {len(A)}", flush=True)
    B = atlas_trades()
    print(f"[{time.time() - t0:4.0f}s] ATLAS {len(B)}", flush=True)
    T = sorted(A + B, key=lambda x: (x["entry_t"], x["bot"], x["member"]))
    json.dump({"made": "2026-12-02", "src": "research/twins-2026-12-02/collect.py", "n": len(T), "trades": T},
              open(os.path.join(REPO, "research/wave1211/bot-errors", "bt_trades_full.json"), "w"), separators=(",", ":"))
    print("-> trades.json", T[0]["day"], T[-1]["day"])
