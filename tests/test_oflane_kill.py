"""day-oflane-kill 2026-11-30 (killdrill findings, Sim lane only): the owner's PAUSE stops POSEIDON lane entries; the phone FLATTEN
(engine/live.Bot.flatten_now) closes an open Sim lane trade (a flag file the lane runner reads) and blocks new lane entries that day.
Fake NinjaTrader folder, temp roots; nothing real trades.
    python -X utf8 -m tests.test_oflane_kill
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"), flush=True)


def main():
    from engine import of_lane as L, entry_pause as EP
    from engine.ninjatrader import _FakeNT
    now0 = dt.datetime(2026, 11, 30, 10, 30, tzinfo=ET).timestamp()
    day = "2026-11-30"
    row = {"d": 1, "stop": 24990.0, "day": day, "t_sig": int(now0) - 305}

    class _A:
        legs, history = [], []
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        _A.folder, _A.outgoing = td, os.path.join(td, "outgoing")
        cfg = {**L.DEFAULT_CFG, "on": True, "_root": td}
        w0, _, _ = L.entry_guards(L.new_state(day), cfg, _A(), row, now0, 25000.0, False, [])
        check("a. no pause: no pause reason", not any("paus" in x for x in w0), w0)
        EP.set_pause("14:00", now0, os.path.join(td, "data", EP.NAME), src="test")
        w1, _, _ = L.entry_guards(L.new_state(day), cfg, _A(), row, now0, 25000.0, False, [])
        check("a. the owner's PAUSE (data/entry_pause.json) -> the lane refuses new entries", any("paused by you" in x for x in w1), w1)
        w2, _, _ = L.entry_guards(L.new_state(day), cfg, _A(), row, dt.datetime(2026, 11, 30, 14, 1, tzinfo=ET).timestamp(), 25000.0, False, [])
        check("a. after the pause ends -> no pause reason", not any("paus" in x for x in w2), w2)
    with tempfile.TemporaryDirectory() as td:
        nd = os.path.join(td, "NinjaTrader 8")
        os.makedirs(os.path.join(td, "data"))
        fk = _FakeNT(nd, price=25000.0)
        now = [now0]
        json.dump({**L.DEFAULT_CFG, "on": True, "account": "Sim102", "nt_folder": nd}, open(os.path.join(td, "data", L.CFG_NAME), "w"))
        ad = L.make_adapter(L.load_cfg(td), td, nd, clock=lambda: now[0])
        ad._sleep = lambda s: (fk.process(), now.__setitem__(0, now[0] + s))
        ad._alert_fn = lambda *_: None
        et = int(now0) // 300 * 300
        r = ad.send({"side": "buy", "qty": 2, "stop": 24990.0, "target": 25020.0, "entry": 25000.25, "sym": "NQ", "entry_t": et})
        S = L.new_state(day)
        S["trades"].append({"id": "L|x", "row_id": "A|x", "day": day, "d": 1, "t_sig": et - 300, "entry_t": et, "stop": 24990.0,
                            "status": "open", "qty": 2, "how": "market", "decided_t": int(now0)})
        L.save_state(S, td)
        before = any(v[0] for v in fk.pos.values())
        L.tick(now=now[0] + 30, root=td, nd=nd, ad=ad, news_events=[], clock=lambda: now[0])
        still = any(v[0] for v in fk.pos.values())
        json.dump({"t": int(now[0]) + 40, "day": day, "reason": "REMOTE FLATTEN"}, open(os.path.join(td, "data", L.FLATTEN_NAME), "w"))
        now[0] += 60
        L.tick(now=now[0], root=td, nd=nd, ad=ad, news_events=[], clock=lambda: now[0])
        fk.process(); ad.tick()
        S2 = L.load_state(td)
        tr = S2["trades"][0]
        check("b. an open Sim lane trade, no flatten yet: still open", r.get("ok") and before and still, (r, fk.pos))
        check("b. the phone FLATTEN flag -> the lane closes the Sim trade and books it", not any(v[0] for v in fk.pos.values())
              and tr["status"] == "closed" and any("phone FLATTEN" in n["text"] for n in S2["log"]), (fk.pos, tr, S2["log"][-2:]))
        L.tick(now=now[0] + 30, root=td, nd=nd, ad=ad, news_events=[], clock=lambda: now[0] + 30)
        S3 = L.load_state(td)
        check("b. the same press is acted on once (no second flatten)", sum("phone FLATTEN" in n["text"] for n in S3["log"]) == 1, S3["log"][-3:])
        w, _, _ = L.entry_guards(S3, {**L.load_cfg(td), "_root": td}, ad, {**row, "t_sig": int(now[0]) - 305}, now[0], 25000.0, False, [])
        check("b. after the FLATTEN no new lane entry today", any("flattened by you today" in x for x in w), w)
        w_next, _, _ = L.entry_guards(L.new_state("2026-12-01"), {**L.load_cfg(td), "_root": td}, ad,
                                      {**row, "day": "2026-12-01"}, now[0] + 86400, 25000.0, False, [])
        check("b. the next trading day the FLATTEN no longer blocks", not any("flattened" in x for x in w_next), w_next)
        ad.release_lock()
    src = open(os.path.join(ROOT, "engine", "live.py"), encoding="utf-8").read().split("def flatten_now", 1)[1].split("\n    def ", 1)[0]
    check("c. Bot.flatten_now writes the lane's flag next to its own state file, never imports the lane", "of_lane_flatten.json" in src
          and "import of_lane" not in src and "from . import of_lane" not in src and "os.path.dirname(self.state_path)" in src)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
