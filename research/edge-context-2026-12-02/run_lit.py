"""LIT part of the context-edge test (DESIGN.md). PAPER RESEARCH ONLY; writes only next to this file.
    python -X utf8 research/edge-context-2026-12-02/run_lit.py  -> lit_results.json
Trades = the identity-checked live LIT replay of research/dol-targets-2026-12-01/lit_run.py (unchanged)."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import ctx as CX  # noqa: E402
import lit_run as LR  # noqa: E402  (chdir REPO, loads the live LIT market)
import rules as RU  # noqa: E402


def main():
    t0 = time.time()
    U0 = LR.units(None)
    T = LR.E.ctx()["T"]
    bad = sum(1 for t, u in zip(T, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    print(f"identity: {len(U0)} trades, {bad} differ", flush=True)
    C0 = LR.costed(U0)
    rows = []
    for u, c in zip(U0, C0):
        f = CX.feats(u["entry_t"], u["dir"], u["entry_px"], u["target_px"], u["day"])
        xd = dt.datetime.fromtimestamp(u["exit_t"], CX.ET).strftime("%Y-%m-%d")
        rows.append({"day": u["day"], "exit_day": xd, "f": f, "x": CX.X(f) if f else None,
                     "y": int(c["pts"] / c["risk"] > 0.25), "R": c["pts"] / c["risk"]})
    res = RU.score_bot("LIT", U0, rows, LR, t0)
    RU.dump_train("LIT", rows, {})
    res["meta"] = {"identity_mismatches": bad, "trades": len(U0), "first": U0[0]["day"], "last": U0[-1]["day"],
                   "secs": round(time.time() - t0)}
    json.dump(res, open(os.path.join(HERE, "lit_results.json"), "w"), indent=1, default=float)
    print("-> lit_results.json", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
