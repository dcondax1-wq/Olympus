"""e7 2026-12-02 (adversarial pass on the order paths): an exit routed to a lane's adapter that holds NO open bracket of its
own sends CLOSEPOSITION for the whole account+contract. On an account two lanes of this process share (the Rapid's LIT +
ATLAS + BLITZ lanes, ATLAS's funded 25K with LIT25, a combo lane) that closed THE OTHER LANE's trade, left its stop + target
working on a flat account (a stop that fills there = a new naked position) and booked it as a hand close. Upstream only the
LIT lane checks (_shared_holds); now the adapter itself refuses that blind close while another adapter of this process holds
an open bracket on the same account. Its own open bracket still closes as before; an unshared account still gets the
"in case" flatten.

    python -X utf8 -m tests.test_nt_shared_close     # seconds, temp folders only, nothing sent to a broker
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import ninjatrader as NT  # noqa: E402

FAILS = []
ET0 = 1796220000          # a Wednesday 10:20 ET (2026-12-02)
PX = 27250.0


def check(name, ok, detail=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(detail)[:400]}"), flush=True)
    if not ok:
        FAILS.append(name)


def mk(tmp, fake, now, tag, state):
    folder = os.path.dirname(fake.inc)
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "armed": True, "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, state), "nt_audit_log": os.path.join(tmp, "oif.log"),
           "nt_file_tag": tag}
    ad = NT.NinjaTraderAdapter(cfg, clock=lambda: now[0])
    ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
    ad._alert_fn = lambda *_: None
    return ad


def closes(fake):
    return [ln for f in getattr(fake, "files", []) for ln in (f if isinstance(f, list) else [f]) if "CLOSEPOSITION" in str(ln)]


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_ntshared_")
    try:
        import datetime as dt
        global ET0
        ET0 = int(dt.datetime(2026, 12, 2, 10, 20, tzinfo=NT.ET).timestamp())
        now = [ET0 + 5]
        fake = NT._FakeNT(os.path.join(tmp, "NinjaTrader 8"), price=PX)
        lit = mk(tmp, fake, now, "", "nt_lit.json")
        atl = mk(tmp, fake, now, "acctr_", "nt_acctr.json")
        r = atl.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": PX - 20, "target": PX + 80, "entry": PX, "entry_t": ET0})
        check("ATLAS's lane: LONG 2 MNQ protected on the shared account", r.get("ok") and atl.legs and atl.legs[0]["status"] == "protected", r)
        inst = atl.legs[0]["instrument"]
        res = lit.send({"sym": "NQ", "side": "exit", "qty": 3, "reason": "TIME", "entry_t": ET0 - 600})
        fake.process()
        p = atl.position_for(inst)
        check("LIT's lane (no open bracket) gets a TIME exit: NO CLOSEPOSITION, ATLAS's LONG 2 and its bracket untouched",
              p and p["side"] == "LONG" and int(p["qty"]) == 2 and atl.legs and atl.legs[0]["status"] == "protected", (res, p))
        check("... the answer says why (no flatten while another lane holds the account)",
              "another lane" in str(res.get("note") or res.get("error") or ""), res)
        alerts = []
        lit._alert_fn = lambda t: alerts.append(t)
        r1 = lit.send({"sym": "NQ", "side": "exit", "qty": 3, "reason": "TIME", "entry_t": ET0 - 1200})
        r2 = lit.send({"sym": "NQ", "side": "exit", "qty": 3, "reason": "TIME", "entry_t": ET0 - 1200})
        check("D2: the refused flatten answers NOT ok (the lane must not book itself flat) and alerts ONCE",
              r1.get("ok") is False and r2.get("ok") is False and len(alerts) == 1 and "another lane" in alerts[0], (r1, alerts))
        res = lit.send({"sym": "NQ", "side": "exit", "reason": "RECONCILE", "entry_t": None})
        fake.process()
        p = atl.position_for(inst)
        check("a no-entry exit (reconcile) from the lane without a bracket: also not sent", p and p["side"] == "LONG", (res, p))
        # D2: an adapter of a STOPPED bot (its lock given back) keeps its frozen legs in memory: it never refuses a later flatten
        old_atl = mk(tmp, fake, now, "acctr_", "nt_acctr_old.json")
        old_atl.legs = [dict(atl.legs[0], entry_t=ET0 - 3600)]
        old_atl.release_lock()
        check("D2: a stopped bot's adapter (lock released) is not a sibling", old_atl._stopped and lit._sibling_holds() is not None
              and "acctr_" in lit._sibling_holds(), lit._sibling_holds())
        res = atl.send({"sym": "NQ", "side": "exit", "qty": 2, "reason": "TIME", "entry_t": ET0})
        fake.process()
        p = atl.position_for(inst)
        check("ATLAS's own exit of its own bracket still closes it (flat)", (p or {}).get("side") == "FLAT" and not atl.legs, (res, p))
        # unshared account: the old "in case" flatten stays
        tmp2 = tempfile.mkdtemp(dir=tmp)
        fake2 = NT._FakeNT(os.path.join(tmp2, "NinjaTrader 8"), price=PX)
        solo = mk(tmp2, fake2, now, "", "nt_solo.json")
        fake2.pos[(solo.account, inst)] = [1, PX]
        fake2._write_pos(solo.account, inst)
        res = solo.send({"sym": "NQ", "side": "exit", "reason": "TIME", "entry_t": ET0})
        fake2.process()
        p = solo.position_for(inst)
        check("one lane on its account: the 'in case' flatten still goes (flat)", (p or {}).get("side") == "FLAT", (res, p))
        old_atl.legs[0]["status"] = "protected"
        check("D2: ... with only the stopped adapter left holding legs, no sibling blocks", lit._sibling_holds() is None, lit._sibling_holds())
        # the kill switch is never held back
        atl.send({"sym": "NQ", "side": "buy", "qty": 1, "stop": PX - 20, "target": PX + 80, "entry": PX, "entry_t": ET0 + 900})
        res = lit.send({"sym": "NQ", "side": "exit", "reason": "KILL SWITCH", "entry_t": None})
        fake.process()
        p = atl.position_for(inst)
        check("KILL SWITCH from any lane still flattens the account", (p or {}).get("side") == "FLAT", (res, p))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nnt shared close: {'ALL PASS' if not FAILS else 'FAILED: ' + str(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
