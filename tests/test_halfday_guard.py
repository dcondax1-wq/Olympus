"""night-pcfix (2026-12-10): the half-day halt backstop from OUTSIDE the bot server (engine/halfday_guard.py).

    python -X utf8 -m tests.test_halfday_guard          (< 1 s: temp folders, a fake clock, a fake sender; never a real alert)

a. Dec 24 (halt 13:15 ET), a real account SHORT in NinjaTrader's position file: 12:55 -> ONE loud alert (slot a), again at 13:00
   (the report task) = nothing (de-dup), 13:05 -> "CLOSE THE TRADE NOW" (slot b), 13:10 = nothing; 12:54 / 13:15 = nothing.
b. Flat / a Sim account / a stale position file (> 4 days) = nothing sent; the bot's leg file of a real account with an open leg
   = alert; a Sim lane's leg file = nothing; an unreadable leg file = alert (fails loud).
c. Any other day (Dec 9) = nothing read, no state file; Thanksgiving (halt 13:00) slot a = 12:40-12:50.
d. A failed send is not marked: the next run tries again. The event is an emergency (alert_bus.chat_class), key cond:halt_open:...,
   no full account id (last 4 only).
e. Off: LE_HALFDAY_GUARD=0, a self-test child, not Windows unless =1. Wiring: pc_report's full run (before the lock) and the ops
   tick call maybe_run; it never imports an order path.
f. red team 2026-12-10: the bot server ANSWERS (it flattens at 13:10 itself; its own alarm covers a stopped bot): 12:55 / 13:00 /
   13:05 / 13:10 = nothing ("wait"), 13:11 (still open after the bot's own flat) = "CLOSE THE TRADE NOW"; a health ping that
   raises = treated as down (the slots as before). (a-e run with the server NOT answering.)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import halfday_guard as HD  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []
ACCT = "MFFU1234567890"


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:400]) if info and not ok else ''}")
    RES.append(bool(ok))


def et(y, m, d, hh, mm) -> float:
    return dt.datetime(y, m, d, hh, mm, 10, tzinfo=ET).timestamp()


def world(pos="SHORT;2;21500.25", acct=ACCT, age_s=60, now=None):
    d = tempfile.mkdtemp(prefix="le_halfday_")
    os.makedirs(os.path.join(d, "data"))
    og = os.path.join(d, "nt", "outgoing")
    os.makedirs(og)
    if pos is not None:
        p = os.path.join(og, f"MNQ 12-26_{acct}_Position.txt")
        with open(p, "w") as fh:
            fh.write(pos)
        if now is not None:
            os.utime(p, (now - age_s, now - age_s))
    return d, os.path.join(d, "nt")


def leg_file(root, name, account, status, now, age_s=60, raw=None):
    p = os.path.join(root, "data", name)
    with open(p, "w") as fh:
        fh.write(raw if raw is not None else json.dumps({"version": 1, "account": account, "legs": [
            {"instrument": "MNQ 12-26", "status": status, "filled": 2}]}))
    os.utime(p, (now - age_s, now - age_s))


class Sender:
    def __init__(self, res="sent"):
        self.res, self.evs = res, []

    def __call__(self, ev):
        self.evs.append(ev)
        return self.res


def main() -> int:
    tmp = []
    keep_up = HD._server_up
    HD._server_up = lambda port=None: False             # a-e: the bot server does not answer (never a real ping in a test)
    try:
        # a. ------------------------------------------------------------------------------------------------ Dec 24 replay
        t = {hm: et(2026, 12, 24, *hm) for hm in ((12, 54), (12, 55), (13, 0), (13, 5), (13, 10), (13, 15))}
        root, nt = world(now=t[(12, 55)])
        tmp.append(root)
        s = Sender()
        acts = {hm: HD.check(now=tt, root=root, folder=nt, send=s, by="test")["act"] for hm, tt in sorted(t.items())}
        check("a1 12:54 = nothing (before the slots)", acts[(12, 54)] == "none", acts)
        check("a2 12:55 = ONE alert (slot a), 13:00 = de-dup, 13:05 = slot b, 13:10 = de-dup, 13:15 (the halt) = nothing",
              acts[(12, 55)] == "sent" and acts[(13, 0)] == "dup" and acts[(13, 5)] == "sent" and acts[(13, 10)] == "dup"
              and acts[(13, 15)] == "none" and len(s.evs) == 2, acts)
        a, b = s.evs
        check("a3 slot a: 'Trade open, CME halts at 13:15 ET', names the position, the bot's own flat at 13:10",
              a["title"] == "Trade open, CME halts at 13:15 ET" and "SHORT 2 MNQ 12-26 on account ..7890" in a["body"]
              and "13:10" in a["body"], a)
        check("a4 slot b: 'CLOSE THE TRADE NOW' + close it in NinjaTrader NOW", b["title"] == "CLOSE THE TRADE NOW"
              and "Close it in NinjaTrader NOW" in b["body"], b)
        check("a5 one key per slot per day, cond:halt_open (the bus de-dups across both tasks too)",
              a["key"] == "cond:halt_open:outside:2026-12-24:a" and b["key"] == "cond:halt_open:outside:2026-12-24:b", (a["key"], b["key"]))
        check("a6 the full account id never appears (last 4 only)", all(ACCT not in e["body"] and "123456" not in e["body"] for e in s.evs))
        st = json.load(open(os.path.join(root, HD.STATE_REL)))
        check("a7 state: the day + both slots (logs/, gitignored)", st["day"] == "2026-12-24" and set(st["sent"]) == {"a", "b"}, st)

        # b. ------------------------------------------------------------------------------------------------ what counts as open
        now = t[(13, 5)]
        cases = {"FLAT": world("FLAT;0;0", now=now), "Sim": world(acct="Sim101", now=now),
                 "stale": world(now=now, age_s=5 * 86400), "none": world(pos=None)}
        for name, (r, f) in cases.items():
            tmp.append(r)
            s = Sender()
            res = HD.check(now=now, root=r, folder=f, send=s)
            check(f"b1 {name}: nothing sent", res["act"] == "flat" and not s.evs, res)
        r, f = world(pos=None)
        tmp.append(r)
        leg_file(r, "ninjatrader_state_acctb.json", "MFFUATLAS9876", "protected", now)
        s = Sender()
        res = HD.check(now=now, root=r, folder=f, send=s)
        check("b2 the bot's leg file of a real account with an open leg = alert (NinjaTrader's file missing)",
              res["act"] == "sent" and "MNQ 12-26 protected (acctb)" in s.evs[0]["body"] and "9876" not in s.evs[0]["body"], res)
        r, f = world(pos=None)
        tmp.append(r)
        leg_file(r, "ninjatrader_state_acctc.json", "Sim101", "protected", now)
        leg_file(r, "ninjatrader_state_simcheck.json", "MFFU1", "protected", now)
        leg_file(r, "ninjatrader_state_old.json", "MFFU2", "protected", now, age_s=2 * 86400)
        leg_file(r, "ninjatrader_state.json", "MFFU3", "closed", now)
        s = Sender()
        res = HD.check(now=now, root=r, folder=f, send=s)
        check("b3 a Sim lane / the self-test file / a file older than 24 h / a closed leg = nothing", res["act"] == "flat" and not s.evs, res)
        r, f = world(pos=None)
        tmp.append(r)
        leg_file(r, "ninjatrader_state.json", "MFFU3", "", now, raw="{not json")
        s = Sender()
        res = HD.check(now=now, root=r, folder=f, send=s)
        check("b4 an unreadable leg file = alert (fails loud)", res["act"] == "sent" and "cannot be read" in s.evs[0]["body"], res)

        # c. ------------------------------------------------------------------------------------------------ other days
        r, f = world(now=et(2026, 12, 9, 12, 55))
        tmp.append(r)
        s = Sender()
        res = HD.check(now=et(2026, 12, 9, 12, 55), root=r, folder=f, send=s)
        check("c1 a normal day (Dec 9): nothing read, nothing sent, no state file", res["act"] == "none" and not s.evs
              and not os.path.exists(os.path.join(r, HD.STATE_REL)), res)
        check("c2 Thanksgiving (halt 13:00): slot a = 12:40-12:50, slot b = 12:50-13:00",
              (HD.slot(et(2026, 11, 26, 12, 40)) or ("",))[0] == "a" and (HD.slot(et(2026, 11, 26, 12, 50)) or ("",))[0] == "b"
              and HD.slot(et(2026, 11, 26, 13, 0)) is None and HD.slot(et(2026, 11, 26, 12, 39)) is None)
        check("c3 Thanksgiving Friday + Christmas Eve (halt 13:15) have slots; Dec 31 / a Saturday have none",
              HD.slot(et(2026, 11, 27, 12, 55)) is not None and HD.slot(et(2026, 12, 24, 13, 14)) is not None
              and HD.slot(et(2026, 12, 31, 12, 55)) is None and HD.slot(et(2026, 12, 26, 12, 55)) is None)

        # d. ------------------------------------------------------------------------------------------------ delivery
        r, f = world(now=t[(12, 55)])
        tmp.append(r)
        bad = Sender("failed")
        res1 = HD.check(now=t[(12, 55)], root=r, folder=f, send=bad)
        good = Sender()
        res2 = HD.check(now=t[(13, 0)], root=r, folder=f, send=good)
        check("d1 a failed send is not marked: the next run (13:00) sends slot a", res1["act"] == "failed" and res2["act"] == "sent"
              and len(good.evs) == 1, (res1, res2))
        from engine import alert_bus
        check("d2 the event is an emergency (rings in quiet hours, dual)", alert_bus.chat_class(good.evs[0]) == "emergency"
              and good.evs[0]["dual"] is True, good.evs[0])
        boom = HD.check(now=t[(13, 5)], root=r, folder=f, send=lambda ev: 1 / 0)
        check("d3 a sender that raises never raises out of check()", boom["act"] == "failed", boom)

        # e. ------------------------------------------------------------------------------------------------ switches + wiring
        check("e1 LE_HALFDAY_GUARD=0 = off", HD.enabled({"LE_HALFDAY_GUARD": "0"}) is False)
        check("e2 a PC self-test child = off", HD.enabled({"LE_SELFTEST_CHILD": "1", "LE_HALFDAY_GUARD": "1"}) is False)
        check("e3 not Windows = off unless LE_HALFDAY_GUARD=1", HD.enabled({}) is (os.name == "nt") and HD.enabled({"LE_HALFDAY_GUARD": "1"}))
        check("e4 maybe_run off = None (nothing read)", HD.maybe_run(env={"LE_HALFDAY_GUARD": "0"}) is None)
        src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
        i_main = src.find("def main(argv=None)")
        i_hd, i_lock = src.find("_hdg.maybe_run(by=a.by)", i_main), src.find("lk = None if a.dry_run else run_lock(a.work)\n    if not a.dry_run and lk is None:\n        if not a.quiet:", i_main)
        check("e5 pc_report: the full run calls it before its lock / 5-minute gap", 0 < i_main < i_hd < i_lock, (i_main, i_hd, i_lock))
        oc = open(os.path.join(ROOT, "engine", "ops_checks.py"), encoding="utf-8").read()
        check("e6 the 5-minute ops tick calls it before tick()", oc.find("_hdg.maybe_run(by=\"ops\")") < oc.find("res = tick()")
              and oc.find("_hdg.maybe_run(by=\"ops\")") > 0)
        hs = open(os.path.join(ROOT, "engine", "halfday_guard.py"), encoding="utf-8").read()
        import re
        bad = re.findall(r"(?<![\w.])place\(|\bflatten\(|CLOSEPOSITION|\barm\(|_route\(|\.oif\b|from \.ninjatrader import (?!is_sim|parse_position)", hs)
        check("e7 alert only: no order / flatten / arm call in the module", not bad, bad)

        # f. ------------------------------------------------------------------------------------------------ the server answers
        t2 = {hm: et(2026, 12, 24, *hm) for hm in ((12, 55), (13, 0), (13, 5), (13, 10), (13, 11), (13, 14))}
        root, nt = world(now=t2[(12, 55)])
        tmp.append(root)
        s = Sender()
        acts = {hm: HD.check(now=tt, root=root, folder=nt, send=s, by="test", up=lambda: True)["act"] for hm, tt in sorted(t2.items())}
        check("f1 server answers: 12:55-13:10 = wait (its own flat at 13:10), 13:11 = CLOSE THE TRADE NOW once, 13:14 = de-dup",
              all(acts[hm] == "wait" for hm in ((12, 55), (13, 0), (13, 5), (13, 10))) and acts[(13, 11)] == "sent"
              and acts[(13, 14)] == "dup" and len(s.evs) == 1 and s.evs[0]["title"] == "CLOSE THE TRADE NOW", (acts, s.evs))
        root, nt = world(now=t2[(12, 55)])
        tmp.append(root)
        s = Sender()

        def boom_up():
            raise OSError("ping")
        res = HD.check(now=t2[(13, 5)], root=root, folder=nt, send=s, up=boom_up)
        check("f2 a health ping that raises = down: slot b at 13:05 as before", res["act"] == "sent" and s.evs
              and s.evs[0]["title"] == "CLOSE THE TRADE NOW", res)
        r, f = world(pos="FLAT;0;0", now=t2[(13, 5)])
        tmp.append(r)
        calls = []
        HD.check(now=t2[(13, 5)], root=r, folder=f, send=Sender(), up=lambda: calls.append(1) or True)
        check("f3 flat = no ping at all", calls == [], calls)
    finally:
        HD._server_up = keep_up
        for d in tmp:
            shutil.rmtree(d, ignore_errors=True)
    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
