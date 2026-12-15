"""ARGUS v2 GATES: what other code asks ARGUS before it acts (night-1215).

  entry_gate(now)        -> None (go) or the reason no NEW entry may be sent. OFF by default: only with LE_ARGUS_GATE=1 or
                            data/argus.json {"gate": true}. It reads the watchdog's last look (logs/argus/v2_state.json); a look
                            older than GATE_FRESH_S (the watchdog is not running) = no block (fails OPEN: a dead watchdog must not
                            stop trading; its absence is itself reported). Never blocks an exit, a stop or a target.
  may(action, now)       -> (allowed, why) for "restart_nt" | "retry_order" | "auto_recover" | "rearm". Always on, fails CLOSED:
                            these only ever FORBID a risky step. A stale look is refreshed first (one watchdog look, read-only
                            towards the bot); if no fresh look can be had, the answer is no.
Lanes that restart NinjaTrader, retry an order or re-arm (self-heal, hermes, ARGUS v1) call may() first.
"""
from __future__ import annotations

import json
import os
import time

from . import ROOT, _d, _read_json

STATE_REL = os.path.join("logs", "argus", "v2_state.json")
SWITCH_REL = os.path.join("data", "argus.json")
GATE_FRESH_S = 180
ACTIONS = ("restart_nt", "retry_order", "auto_recover", "rearm")


def gate_on(root: str = ROOT, env=None) -> bool:
    e = os.environ if env is None else env
    sw = str(e.get("LE_ARGUS_GATE", "")).strip().lower()
    if sw in ("1", "on", "true", "yes"):
        return True
    if sw in ("0", "off", "false", "no"):
        return False
    return _d(_read_json(os.path.join(root, SWITCH_REL), {})).get("gate") is True


def read_state(root: str = ROOT) -> dict:
    return _d(_read_json(os.path.join(root, STATE_REL), {}))


def fresh(st: dict, now=None) -> bool:
    now = float(now or time.time())
    try:
        t = float(_d(st).get("t") or 0)
    except (TypeError, ValueError):
        return False
    return 0 <= now - t <= GATE_FRESH_S


def entry_gate(root: str = ROOT, now=None, env=None) -> str | None:
    """None = entries may go; else why not ("ARGUS: DATA_STALE: ..."). OFF by default. Never raises."""
    try:
        if not gate_on(root, env):
            return None
        st = read_state(root)
        if not fresh(st, now):
            return None
        pol = _d(st.get("policy"))
        if pol.get("entries") is False:
            return f"ARGUS: {st.get('state')}: {str(st.get('why') or '')[:160]}".rstrip(": ")
        return None
    except Exception:  # noqa: BLE001
        return None


def may(action: str, root: str = ROOT, now=None, env=None, refresh=None) -> tuple:
    """(allowed, why). Fails closed. refresh(): a fresh watchdog look when the saved one is stale (tests pass a fake)."""
    if action not in ACTIONS:
        return False, f"unknown action {action!r}"
    try:
        now = float(now or time.time())
        st = read_state(root)
        if not fresh(st, now):
            try:
                if refresh is None:
                    from .watchdog import run_once
                    run_once(root=root, now=now, env=env)
                else:
                    refresh()
            except Exception:  # noqa: BLE001
                pass
            st = read_state(root)
            if not fresh(st, now):
                return False, "ARGUS has no fresh look at the PC: not allowed"
        pol = _d(st.get("policy"))
        if pol.get(action) is True:
            return True, f"ARGUS {st.get('state')}: allowed"
        return False, f"ARGUS {st.get('state')}: {action} not allowed ({str(st.get('why') or 'see logs/argus/v2_state.json')[:140]})"
    except Exception as e:  # noqa: BLE001
        return False, f"ARGUS check failed ({e.__class__.__name__}): not allowed"


def main(argv=None) -> int:
    import sys
    a = list(sys.argv[1:] if argv is None else argv)
    if a and a[0] in ACTIONS:
        print(json.dumps(may(a[0])))
    else:
        print(json.dumps({"entry_gate": entry_gate(), "gate_on": gate_on()}))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
