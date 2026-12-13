"""The phone / cloud "remove" command (engine/remote_ctl.RemoteControl._remove, owner 2026-12-13: "you need to remove it on your
own", the Rapid EOD 50K slot rapid3 that was never bought). Temp files only: the Rapid slot files and the allowlist are stubbed.

    python -X utf8 -m tests.test_remote_remove          (~1 s)

Covers: "remove" passes the command screen; a bad / non-Rapid slot is refused; refused while not flat (nothing written); the
real off switch on a temp rapid3.json (enabled + armed false, read() None, the other slots untouched, the Name leaves the
allowlist); a second remove = done, nothing changed; the message never carries the account Name; "remove" never arms.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import account_cli as AC  # noqa: E402
from engine import rapid as rp  # noqa: E402
from engine import remote_ctl as rc  # noqa: E402

RES = []
NAME3, NAME2 = "PHANTOM50KTEST3", "REALRAPIDTEST2"


def check(name, ok, info=""):
    RES.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {info}"))


class Bot:
    running = True
    state = {}


def main():
    tmp = tempfile.mkdtemp(prefix="rmslot-")
    old = (rp.PATH, rp.PATH2, rp.PATH3, AC._allow)
    allowed = []
    try:
        rp.PATH = os.path.join(tmp, "rapid.json")
        rp.PATH2, rp.PATH3 = os.path.join(tmp, "rapid2.json"), os.path.join(tmp, "rapid3.json")
        for p, nm in ((rp.PATH2, NAME2), (rp.PATH3, NAME3)):
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"account": nm, "enabled": True, "armed": True, "plan": "rapid_eod_50k"}, fh)
        AC._allow = lambda name, remove=False: allowed.append((name, remove))
        done = os.path.join(tmp, "remote_done.json")
        notes = []
        ctl = rc.RemoteControl(Bot(), {}, done_path=done, notify=lambda *a: notes.append(a), log=lambda *a: None)
        now = time.time()

        def send(**kw):
            c = {"id": f"remove-{int(now)}-{os.urandom(3).hex()}", "ts": int(now), "cmd": "remove", **kw}
            return ctl._one(c, now)

        check("'remove' is a known command (passes the screen)", "remove" in rc.COMMANDS and
              rc.screen({"id": "remove-1", "ts": int(now), "cmd": "remove"}, now, {}) is None)

        for bad in ("", "zlarior", "atlas", "rapid4", "../rapid3", None):
            out = send(slot=bad)
            if out[2] != "refused" or "slot must be one of" not in out[3]:
                check(f"bad slot {bad!r} refused", False, out)
                break
        else:
            check("a bad or non-Rapid slot (zlarior / atlas / rapid4 / a path / blank) is refused", True)

        ctl._flat = lambda: "a position is open on the Rapid"
        out = send(slot="rapid3")
        check("not flat: refused, rapid3.json unchanged (still on and armed)",
              out[2] == "refused" and "not flat" in out[3] and (rp.read(rp.PATH3) or {}).get("armed") is True, out)

        ctl._flat = lambda: None
        out = send(slot="rapid3")
        blk3 = rp.load(rp.PATH3)
        check("flat: rapid3 switched off (enabled false, armed false, read() None)",
              out[2] == "done" and blk3.get("enabled") is False and blk3.get("armed") is False and rp.read(rp.PATH3) is None, (out, blk3))
        check("the running bot is told to restart for it to leave", "send restart" in out[3], out)
        check("rapid2 untouched (still on and armed)", (rp.read(rp.PATH2) or {}).get("armed") is True, rp.load(rp.PATH2))
        check("the removed Name leaves the allowlist (remove=True), nothing else", allowed == [(NAME3, True)], allowed)
        check("the message and the phone notice never carry the account Name",
              NAME3 not in out[3] and not any(NAME3 in str(n) for n in notes), (out, notes))
        last = json.load(open(done, encoding="utf-8")).get("last") or {}
        check("recorded in remote_done.json as done (the heartbeat's 'last cmd remove done')",
              last.get("cmd") == "remove" and last.get("status") == "done", last)

        out = send(slot="rapid3")
        check("a second remove of the same slot: done, already off, nothing changed",
              out[2] == "done" and "already off" in out[3] and allowed == [(NAME3, True)], out)
        out = send(slot="rapid")
        check("remove of a slot that was never set (rapid): done, already off", out[2] == "done" and "already off" in out[3], out)

        Bot.running = False
        with open(rp.PATH3, "w", encoding="utf-8") as fh:
            json.dump({"account": NAME3, "enabled": True, "armed": False}, fh)
        out = send(slot="rapid3")
        check("bot stopped: off, 'gone at the next start'", out[2] == "done" and "next start" in out[3], out)
        check("never arms: no slot file ends armed true after removes",
              all(rp.load(p).get("armed") is not True for p in (rp.PATH3,)) and rp.read(rp.PATH3) is None)
    finally:
        rp.PATH, rp.PATH2, rp.PATH3, AC._allow = old
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)}/{len(RES)} passed")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
