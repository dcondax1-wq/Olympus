"""team-killdrill 2026-11-28 (read-only audit): emergency-path gaps found on the POSEIDON Sim lane (engine/of_lane.py).
These tests FAIL today on purpose; they pass when the gap is closed. Sim account only (no real $), no network.
  1. the owner's pause (phone /safety/ PAUSE, Telegram /pause) must stop POSEIDON's new entries like every other lane
     (LIT, extra accounts, ATLAS all go through engine/guards._owner_blocks -> entry_pause.problem; of_lane.entry_guards does not)
  2. the phone FLATTEN (Bot.flatten_now) must also close an open POSEIDON trade (kill reaches it through live_state.json "kill",
     flatten reaches nothing)
    python -X utf8 -m tests.test_killdrill_gaps
"""
from __future__ import annotations

import inspect
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"), flush=True)


def t_pause_blocks_poseidon():
    from engine import entry_pause, of_lane as L
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        now = time.time()
        r = entry_pause.set_pause("tomorrow", now, os.path.join(td, "data", entry_pause.NAME), src="test")
        class _A:
            folder = td
            outgoing = os.path.join(td, "outgoing")
        why, _q, _ = L.entry_guards(L.new_state("2026-11-25"), {**L.DEFAULT_CFG, "on": True, "_root": td}, _A(),
                                    {"d": 1, "stop": 100.0, "day": "2026-11-25", "t_sig": int(now) - 305}, now, 110.0, False, [])
        check("1. owner pause set (%s): POSEIDON entry_guards lists a 'paused' reason" % (r.get("ok") if isinstance(r, dict) else r),
              any("paus" in w.lower() for w in why), why)


def t_flatten_reaches_poseidon():
    from engine import live
    src = inspect.getsource(live.Bot.flatten_now) if hasattr(live, "Bot") else ""
    if not src:
        cls = next(c for n, c in vars(live).items() if inspect.isclass(c) and hasattr(c, "flatten_now"))
        src = inspect.getsource(cls.flatten_now)
    check("2. Bot.flatten_now also closes the POSEIDON Sim lane (of_lane)", "of_lane" in src or "oflane" in src.lower(),
          "flatten_now touches LIT, extra accts, ATLAS, BLITZ, fleet only")


if __name__ == "__main__":
    t_pause_blocks_poseidon()
    t_flatten_reaches_poseidon()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)
