"""tools/atlas_fills.units(): no ATLAS unit loses more than its stop (night-1215 atlase4; research
research/night-1215/atlaslate/RESULT.md "Data fix"). Run: python -X utf8 -m tests.test_atlas_fills_cap"""
from __future__ import annotations

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atlas_fills as AF  # noqa: E402

RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:400]}"), flush=True)


def main():
    pt = np.array([100, 160, 220, 280], np.int64)
    bad = {"day": "2026-01-09", "src": "MD", "dir": -1, "entry_t": 40, "exit_t": 280, "exit": "HEDGE", "risk": 40.75,
           "tgt": 195.15, "pts": -314.25, "w1": -314.25, "pt": pt, "po": np.array([-275.5, -270.0, -305.0, -314.0]),
           "pw": np.array([0.0, -41.0, -41.0, -41.0])}
    u, why = AF.sane_unit(bad)
    check("a HEDGE unit 314 pts past its 40.75-pt stop: booked as STOP -41.00 (the stop + the stored 1 tick)",
          u["pts"] == -41.0 and u["exit"] == "STOP" and u["w1"] == -41.0 and why and "past the 40.75-pt stop" in why, u)
    check("... at the first path minute that reached the stop (160), not the stored hedge time", u["exit_t"] == 160, u["exit_t"])
    check("... the raw values are kept for the audit", u["raw_pts"] == -314.25 and u["raw_exit"] == "HEDGE")
    ok = {**bad, "pts": -41.0, "w1": -41.0, "exit": "STOP"}
    check("a normal stop-out (-risk - 1 tick) is untouched (same object)", AF.sane_unit(ok)[0] is ok)
    win = {**bad, "pts": 120.0, "w1": -10.0, "exit": "TARGET"}
    check("a winner is untouched", AF.sane_unit(win)[0] is win)
    nopath = {**bad, "pt": np.zeros(0, np.int64), "pw": np.zeros(0)}
    u2, _ = AF.sane_unit(nopath)
    check("no path: capped at the stop, the stored exit time kept", u2["pts"] == -41.0 and u2["exit_t"] == 280, u2)
    try:
        U = AF.units()
    except Exception as e:                                       # the research bars are not on every machine
        print(f"[SKIP] real units not loadable here ({e.__class__.__name__}: {e})")
        U = None
    if U is not None:
        worst = [u for u in U if float(u["pts"]) < -float(u["risk"]) - AF.STORED_EXIT_TICKS * AF.TICK - 1e-9]
        check(f"the real units ({len(U)}): none loses more than its stop (+1 tick)", not worst and U,
              [(u["day"], u["src"], u["risk"], u["pts"]) for u in worst[:5]])
        cap = AF.capped_units()
        check(f"... the {len(cap)} corrected units are listed with a reason (2026-01-09 MD SHORT among them)",
              cap and any(d == "2026-01-09" for d, _, _ in cap) and all("unit artifact" in w for _, _, w in cap), cap[:3])
    n, k = len(RES), sum(RES)
    print(f"\n{k}/{n} passed")
    return 0 if k == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
