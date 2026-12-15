"""HERMES: event-driven order lifecycle for the NinjaTrader file bridge (night-1215-hermes). BUILT, OFF BY DEFAULT, SIM ONLY.

  states.py   explicit order states + the allowed transitions
  journal.py  durable intent records (fsynced JSONL, written before every submit, replayed on restart)
  core.py     Hermes: atomic unique OIF files, outgoing\\ reports as the only truth, protection on the first fill,
              OCO / overfill / restart reconciliation; never re-sends an entry
  adapter.py  HermesAdapter: the LiveBot adapter contract on top of Hermes (NinjaTrader Sim accounts only)
  ready.py    the bar-ready gate: an event-driven, content-checked replacement for the fixed +2 s poll wait
  sim.py      a simulated NinjaTrader folder with the faults HERMES is tested against (tests/test_hermes_exec.py)

Switch (all three must allow it; default OFF = the file bridge exactly as today):
  start / account cfg {"nt_exec": "hermes"}  or  env LE_NT_EXEC=hermes   AND   the account is a NinjaTrader Sim account.
A live account never gets HERMES from this switch (engine/nt_socket.make_adapter checks is_sim; HermesAdapter refuses again).
"""
from __future__ import annotations

import os

EXEC_ENV = "LE_NT_EXEC"


def wanted(cfg: dict | None = None, env=None) -> bool:
    c = cfg or {}
    e = os.environ if env is None else env
    return str(c.get("nt_exec") or e.get(EXEC_ENV, "") or "").strip().lower() == "hermes"
