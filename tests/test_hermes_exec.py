"""HERMES (engine/hermes) against a simulated NinjaTrader folder: lifecycle, durable intents, faults. Paper only, no network.

  python -X utf8 -m tests.test_hermes_exec
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import ninjatrader as nt  # noqa: E402
from engine.hermes import states as S  # noqa: E402
from engine.hermes.core import Hermes  # noqa: E402
from engine.hermes.sim import SimNT  # noqa: E402
from engine.hermes import ready  # noqa: E402

ET = nt.ET
INST = "MNQ 12-26"
FAST = {"pickup_s": 4, "ack_s": 10, "entry_fill_s": 45, "protect_ack_s": 6, "oco_s": 5, "mismatch_s": 2, "flat_confirm_s": 6}
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not cond else ""))
    return bool(cond)


class Rig:
    def __init__(self, tmp, name):
        self.folder = os.path.join(tmp, name, "NinjaTrader 8")
        self.sim = SimNT(self.folder)
        self.now = [dt.datetime(2026, 12, 16, 10, 5, tzinfo=ET).timestamp()]
        self.jp = os.path.join(tmp, name, "journal.jsonl")
        self.alerts = []
        self.h = self.new()

    def new(self):
        return Hermes(self.folder, "Sim101", lane="LIT", journal_path=self.jp, clock=lambda: self.now[0], cfg=FAST,
                      alert=self.alerts.append, fsync=False)

    def adv(self, s):
        self.now[0] += s

    def step(self, n=1, dt_s=0.1):
        for _ in range(n):
            self.sim.process()
            self.adv(dt_s)
            self.h.pump()

    def intent(self, sig="LIT:Sim101:1", qty=2, side="BUY"):
        d = 1 if side == "BUY" else -1
        return {"signal_id": sig, "strategy_id": "LIT", "instrument": INST, "side": side, "qty": qty,
                "stop": 25020 - 30 * d, "target": 25020 + 90 * d, "ref": 25020.0, "entry_t": 1797000000}

    def entry(self):
        return [o for o in self.h.orders.values() if o["role"] == "entry"][-1]

    def kids(self, role):
        e = self.entry()
        return [o for o in self.h.orders.values() if o.get("parent") == e["order_id"] and o["role"] == role]

    def market_places(self):
        return [ln for _, ls in self.sim.files for ln in ls if ln.startswith("PLACE") and ";MARKET;" in ln]

    def pos(self):
        return self.sim.pos.get(("Sim101", INST), [0, 0])[0]


def t_happy(tmp):
    r = Rig(tmp, "happy")
    r.sim.delay = True
    res = r.h.submit_bracket(r.intent())
    e = r.entry()
    inc = os.listdir(os.path.join(r.folder, "incoming"))
    check("submit: non-blocking, SUBMITTED, one complete file in incoming, le_outbox empty",
          res["ok"] and e["state"] == S.SUBMITTED and inc == [e["oif_file"]]
          and not os.listdir(os.path.join(r.folder, "le_outbox")), json.dumps(res))
    check("journal: the intent was RESERVED (journaled) before SUBMITTED; signal marked used first",
          [h[1] for h in e["history"]][:3] == [S.INTENDED, S.RESERVED, S.SUBMITTED] and r.h.journal.signal_used("LIT:Sim101:1"))
    check("record: signal / order / strategy id, account, instrument, intended qty + prices, timestamps",
          all(e.get(k) is not None for k in ("signal_id", "order_id", "strategy_id", "account", "instrument", "qty_intended",
                                             "px_intended", "stop", "target", "reserved_at", "submitted_at")))
    r.step()
    e = r.entry()
    check("file disappeared (NinjaTrader read it) = consumed only: still SUBMITTED, nothing filled, no stop/target sent",
          e["state"] == S.SUBMITTED and e.get("consumed_at") and e["qty_filled"] == 0 and not r.kids("stop"))
    r.sim.delay = False
    r.sim.release_delayed()
    r.h.pump()
    e = r.entry()
    check("fill reported in outgoing -> FILLED, stop + target published at once (one OCO file)",
          e["state"] == S.FILLED and e["px_actual"] == 25020.0 and len(r.kids("stop")) == 1 and len(r.kids("target")) == 1
          and r.kids("stop")[0]["oif_file"] == r.kids("target")[0]["oif_file"])
    r.step()
    e = r.entry()
    check("both protective orders acknowledged -> PROTECTED", e["state"] == S.PROTECTED, e["state"])
    names = [n for n, _ in r.sim.files]
    check("unique OIF names, all oif*.txt", len(set(names)) == len(names) and all(n.startswith("oif") and n.endswith(".txt") for n in names))
    check("no error in the fake NinjaTrader's grammar check", not r.sim.errors, str(r.sim.errors))
    check("blocked while the position is open", r.h.blocked() is not None)
    row = r.h.fill_row(r.entry()["order_id"])
    need = ("decision_t", "send_t", "ack_t", "fill_t", "exch_fill_t", "quote_at_send", "exit_send_t", "exit_fill_px",
            "exit_fill_t", "filled_qty", "reject_reason", "commission_usd", "acct_pnl_usd")
    check("fill_row: the lead's / chronos's field names, send_t <= ack_t <= fill_t, filled_qty 2",
          all(k in row for k in need) and row["send_t"] <= row["ack_t"] <= row["fill_t"] and row["filled_qty"] == 2, json.dumps(row))
    return r


def t_duplicate_signal(tmp):
    r = Rig(tmp, "dupsig")
    r.h.submit_bracket(r.intent())
    r.step(3)
    again = r.h.submit_bracket(r.intent())
    check("same signal again: refused (one entry per signal)", not again["ok"] and again.get("duplicate"))
    r.h = r.new()
    again = r.h.submit_bracket(r.intent())
    check("same signal after a restart (journal replay): refused", not again["ok"] and again.get("duplicate"))
    check("exactly one MARKET entry ever written", len(r.market_places()) == 1)


def t_dup_delivery(tmp):
    r = Rig(tmp, "dupdel")
    r.sim.dup_delivery = True
    r.h.submit_bracket(r.intent(qty=2))
    r.step(1)
    check("duplicate delivery: broker shows +4 for a 2-lot entry", r.pos() == 4, str(r.pos()))
    r.sim.dup_delivery = False
    r.step(30)
    e = r.entry()
    check("position larger than our orders -> flattened, entry RECONCILED, alert sent",
          r.pos() == 0 and e["state"] == S.RECONCILED and any("explain" in a for a in r.alerts), f"{r.pos()} {e['state']}")
    check("HERMES itself wrote one MARKET entry (the duplicate came from the delivery, never from a retry)",
          sum(1 for _, ls in r.sim.files for ln in ls if ";MARKET;" in ln) == 1)


def t_partial(tmp):
    r = Rig(tmp, "partial")
    r.sim.hold_partial = True
    r.h.submit_bracket(r.intent(qty=4))
    r.step(1)
    e = r.entry()
    st = r.kids("stop")
    check("partial fill 2/4 -> PARTIALLY_FILLED and the stop + target go in for 2 at once",
          e["state"] == S.PARTIALLY_FILLED and st and st[0]["qty_intended"] == 2, f"{e['state']} {st and st[0]['qty_intended']}")
    r.step(1)
    r.sim.release()
    r.step(3)
    e = r.entry()
    so = r.kids("stop")[0]
    check("rest filled -> stop + target resized to 4 by CHANGE (no second bracket), PROTECTED",
          e["state"] == S.PROTECTED and len(r.kids("stop")) == 1 and r.sim.orders[so["order_id"]]["qty"] == 4,
          f"{e['state']} {len(r.kids('stop'))} {r.sim.orders[so['order_id']]['qty']}")


def t_rejected_entry(tmp):
    r = Rig(tmp, "rejentry")
    r.sim.reject = {"MARKET"}
    r.h.submit_bracket(r.intent())
    r.step(2)
    e = r.entry()
    check("rejected entry -> REJECTED, no stop/target, signal freed (proven not traded), not blocked",
          e["state"] == S.REJECTED and not r.kids("stop") and not r.h.journal.signal_used("LIT:Sim101:1") and r.h.blocked() is None)


def t_rejected_protective(tmp):
    r = Rig(tmp, "rejstop")
    r.sim.reject = {"STOPMARKET"}
    r.h.submit_bracket(r.intent())
    r.step(6)
    e = r.entry()
    check("rejected stop -> flattened at once, entry RECONCILED, account flat",
          r.pos() == 0 and e["state"] == S.RECONCILED and any("never hold" in a for a in r.alerts), f"{r.pos()} {e['state']}")
    check("the flatten is a CLOSEPOSITION (no stop cancelled before flat)",
          any(ln.startswith("CLOSEPOSITION;Sim101;MNQ 12-26") for _, ls in r.sim.files for ln in ls))


def t_delayed_ack(tmp):
    r = Rig(tmp, "frozen")
    r.sim.running = False
    r.h.submit_bracket(r.intent())
    r.adv(5)
    r.h.pump()
    e = r.entry()
    check("NinjaTrader not reading files: withdrawn after pickup_s -> CANCELLED, signal freed, incoming empty",
          e["state"] == S.CANCELLED and not os.listdir(os.path.join(r.folder, "incoming"))
          and not r.h.journal.signal_used("LIT:Sim101:1"))
    r.sim.running = True
    r.step(2)
    check("NinjaTrader back: the withdrawn order never executes", r.pos() == 0 and not r.sim.files)

    r = Rig(tmp, "slowack")
    r.sim.delay = True
    r.h.submit_bracket(r.intent())
    r.step(1)
    r.adv(11)
    r.h.pump()
    e = r.entry()
    check("read but no report within ack_s -> UNKNOWN, new entries blocked, alert", e["state"] == S.UNKNOWN
          and "UNKNOWN" in (r.h.blocked() or "") and r.alerts)
    check("UNKNOWN entry is never re-sent", len(r.market_places()) == 1)
    r.sim.delay = False
    r.sim.release_delayed()
    r.step(3)
    e = r.entry()
    check("late report revives it: UNKNOWN -> FILLED -> PROTECTED, one bracket", e["state"] == S.PROTECTED and len(r.kids("stop")) == 1,
          e["state"])


def t_disconnect(tmp):
    r = Rig(tmp, "disc")
    inc = os.path.join(r.folder, "incoming")
    os.rename(inc, inc + "_gone")
    res = r.h.submit_bracket(r.intent())
    e = r.entry()
    check("disconnect during submission (incoming unreachable) -> CANCELLED, signal freed, nothing left in le_outbox",
          not res["ok"] and e["state"] == S.CANCELLED and not r.h.journal.signal_used("LIT:Sim101:1")
          and not os.listdir(os.path.join(r.folder, "le_outbox")))
    os.rename(inc + "_gone", inc)
    res2 = r.h.submit_bracket(r.intent())
    check("the bot's next poll may send that signal again (it never reached NinjaTrader)", res2["ok"])


def t_restart(tmp):
    r = Rig(tmp, "restart")
    r.h.submit_bracket(r.intent())
    r.h = r.new()                                  # process restart: before NinjaTrader read the file
    check("restart: journal restored the SUBMITTED entry", r.entry()["state"] == S.SUBMITTED)
    r.step(3)
    check("restart: fill found, bracket placed once, PROTECTED, one MARKET ever",
          r.entry()["state"] == S.PROTECTED and len(r.kids("stop")) == 1 and len(r.market_places()) == 1)

    r = Rig(tmp, "crashfill")                      # crash between the fill and the protection
    r.h.submit_bracket(r.intent())
    r.sim.process()
    r.h = r.new()
    r.step(3)
    check("crash after the fill, before the stop: the new process protects it (once)",
          r.entry()["state"] == S.PROTECTED and len(r.kids("stop")) == 1)

    r = Rig(tmp, "crashreserve")                   # crash after the file was published, before SUBMITTED was journaled
    r.h.submit_bracket(r.intent())
    e = r.entry()
    rec = dict(e, state=S.RESERVED)
    r.h.journal.put(rec)
    r.h = r.new()
    e = r.entry()
    check("crash between publish and journal: unread file withdrawn on restart -> CANCELLED, never executes",
          e["state"] == S.CANCELLED and not os.listdir(os.path.join(r.folder, "incoming")))
    r.step(2)
    check("... and NinjaTrader never trades it", r.pos() == 0)

    r = Rig(tmp, "crashreserve2")                  # same, but NinjaTrader already read it: no proof -> UNKNOWN
    r.sim.delay = True
    r.h.submit_bracket(r.intent())
    r.sim.process()
    r.h.journal.put(dict(r.entry(), state=S.RESERVED))
    r.h = r.new()
    check("crash, file already read, no report: UNKNOWN (no retry), entries blocked", r.entry()["state"] == S.UNKNOWN
          and r.h.blocked())


def t_modify(tmp):
    r = Rig(tmp, "modstop")
    r.h.submit_bracket(r.intent())
    r.step(3)
    e = r.entry()
    so = r.kids("stop")[0]
    r.h.modify_stop(e["order_id"], 25020.25)
    r.step(2)
    check("stop modify ok: CHANGE confirmed, stop now 25020.25 at NinjaTrader",
          r.sim.orders[so["order_id"]]["stop"] == 25020.25 and not r.h.orders[so["order_id"]].get("pending_change")
          and r.entry()["state"] == S.PROTECTED)
    r.sim.change_ignore = {"*"}
    r.h.modify_stop(e["order_id"], 25030.0)
    r.step(1)
    r.adv(11)
    r.h.pump()
    check("stop modify ignored: alert after ack_s, old stop kept, still PROTECTED",
          r.sim.orders[so["order_id"]]["stop"] == 25020.25 and r.entry()["state"] == S.PROTECTED
          and any("CHANGE not confirmed" in a for a in r.alerts))
    r.sim.change_ignore = set()
    r.sim.change_reject = {so["order_id"]}
    r.h.modify_stop(e["order_id"], 25030.0)
    r.step(6)
    check("stop modify kills the stop at the broker -> flattened (never hold without a stop), RECONCILED",
          r.pos() == 0 and r.entry()["state"] == S.RECONCILED, f"{r.pos()} {r.entry()['state']}")

    r = Rig(tmp, "modtgt")
    r.h.submit_bracket(r.intent())
    r.step(3)
    to = r.kids("target")[0]
    r.sim.change_reject = {to["order_id"]}
    r.h.modify_target(r.entry()["order_id"], 25200.0)
    r.step(3)
    check("target modify kills the target: the stop stays, position kept, owner told",
          r.pos() == 2 and r.kids("stop")[0]["state"] == S.ACKNOWLEDGED and any("no target" in a for a in r.alerts))


def t_oco(tmp):
    r = Rig(tmp, "oco")
    r.h.submit_bracket(r.intent())
    r.step(3)
    r.sim.move(25110.0)
    r.step(2)
    st, tg = r.kids("stop")[0], r.kids("target")[0]
    check("target filled -> NinjaTrader's OCO cancels the stop -> entry RECONCILED, flat",
          tg["state"] == S.RECONCILED and st["state"] == S.CANCELLED and r.entry()["state"] == S.RECONCILED and r.pos() == 0,
          f"{tg['state']} {st['state']} {r.entry()['state']}")

    r = Rig(tmp, "ocolazy")
    r.sim.oco_lazy = True
    r.h.submit_bracket(r.intent())
    r.step(3)
    r.sim.move(24980.0)
    r.step(1)
    r.adv(6)
    r.step(2)
    tg = r.kids("target")[0]
    check("stop filled but the target stays live (OCO did not fire) -> HERMES cancels it; RECONCILED",
          r.sim.orders[tg["order_id"]]["state"] == "CANCELLED" and r.entry()["state"] == S.RECONCILED and r.pos() == 0,
          f"{r.sim.orders[tg['order_id']]['state']} {r.entry()['state']}")


def t_recovery(tmp):
    r = Rig(tmp, "adopt")
    r.h.submit_bracket(r.intent())
    r.step(3)
    n = len(r.sim.files)
    r.h = r.new()
    r.step(3)
    check("restart with an open protected position: adopted, no order written", r.entry()["state"] == S.PROTECTED
          and len(r.sim.files) == n)

    r = Rig(tmp, "foreign")
    r.sim._do("PLACE;Sim101;MNQ 12-26;BUY;1;MARKET;0;0;DAY;;HANDTRADE1;;")
    r.h.pump()
    res = r.h.submit_bracket(r.intent())
    check("a position no HERMES order explains (hand trade): entries blocked, owner alerted",
          not res["ok"] and "explains" in res["error"] and r.alerts, res.get("error"))

    r = Rig(tmp, "ntrestart")
    r.h.submit_bracket(r.intent())
    r.step(3)
    r.sim.restart()
    r.step(1)
    r.adv(11)
    r.h.pump()
    check("NinjaTrader restart wiped outgoing: never read as flat -> UNKNOWN, entries blocked",
          r.entry()["state"] == S.UNKNOWN and r.h.blocked())
    r.sim.rewrite_positions()
    r.step(2)
    check("position file back (LONG): still not reconciled", r.entry()["state"] == S.UNKNOWN)
    r.sim._do("CLOSEPOSITION;Sim101;MNQ 12-26;;;;;;;;;;")
    r.step(2)
    check("position file FLAT: UNKNOWN entry reconciled, entries free again, signal stays used",
          r.entry()["state"] == S.RECONCILED and r.h.blocked() is None and r.h.journal.signal_used("LIT:Sim101:1"))


def t_transitions():
    bad = 0
    for a, b in ((S.FILLED, S.SUBMITTED), (S.CANCELLED, S.FILLED), (S.INTENDED, S.FILLED), (S.RECONCILED, S.PROTECTED)):
        try:
            S.check(a, b)
        except S.IllegalTransition:
            bad += 1
    check("state machine: illegal transitions raise (4/4)", bad == 4)
    check("state machine: NinjaTrader states map", S.from_nt("WORKING", 0, 2) == S.ACKNOWLEDGED and S.from_nt("PARTFILLED", 1, 2)
          == S.PARTIALLY_FILLED and S.from_nt("CANCELLED", 1, 2) == S.PARTIALLY_FILLED and S.from_nt("REJECTED", 0, 1) == S.REJECTED)


def t_journal(tmp):
    from engine.hermes.journal import Journal
    p = os.path.join(tmp, "j", "j.jsonl")
    j = Journal(p)
    j.put({"order_id": "A", "state": "RESERVED"})
    with open(p, "ab") as fh:
        fh.write(b'{"op":"put","rec":{"order_id":"B","st')       # a torn last line (power cut)
    j2 = Journal(p)
    check("journal: torn last line ignored, earlier records kept", "A" in j2.orders and "B" not in j2.orders and j2.bad_lines == 1)


def t_ready(tmp):
    d = os.path.join(tmp, "feed")
    os.makedirs(d)
    b = 1797000300                                     # a 5m boundary
    with open(os.path.join(d, "MNQ_1m.csv"), "w") as fh:
        fh.write(f"{b - 120},1,2,0.5,1.5,10\n")
    with open(os.path.join(d, "MNQ_5m.csv"), "w") as fh:
        fh.write(f"{b - 600},1,2,0.5,1.5,10\n")
    check("ready: nothing written yet -> 3 things missing", len(ready.missing(d, "MNQ", b)) == 3)
    with open(os.path.join(d, "MNQ_1m.csv"), "a") as fh:
        fh.write(f"{b - 60},1,2,0.5,25010")            # half-appended line (no newline)
    with open(os.path.join(d, "MNQ_1m_open.csv"), "w") as fh:
        fh.write(f"{b},25011\n")
    check("ready: a half-appended 1m line does not count", any("1m bar" in m for m in ready.missing(d, "MNQ", b)))
    with open(os.path.join(d, "MNQ_1m.csv"), "a") as fh:
        fh.write(".25,12\n")
    check("ready: 1m complete + open; 5m still missing at a 5m boundary", ready.missing(d, "MNQ", b) == [f"MNQ 5m bar {b - 300}"])
    with open(os.path.join(d, "MNQ_5m.csv"), "a") as fh:
        fh.write(f"{b - 300},1,2,0.5,1.5,10\n")
    clk = [b + 0.05]
    w = ready.wait_ready(d, "MNQ", b, clock=lambda: clk[0], sleep=lambda s: clk.__setitem__(0, clk[0] + s))
    check("ready: all in -> returns at once (no fixed 2 s)", w["ready"] and w["waited"] == 0.0, json.dumps(w))
    clk = [b + 0.05]
    w = ready.wait_ready(d, "MNQ", b + 60, clock=lambda: clk[0], sleep=lambda s: clk.__setitem__(0, clk[0] + s))
    check("ready: never later than the usual +2 s", not w["ready"] and clk[0] <= b + 60 + 2.0 + 0.02, json.dumps(w))


def t_switch(tmp):
    from engine import nt_socket
    from engine.hermes.adapter import HermesAdapter
    folder = os.path.join(tmp, "sw", "NinjaTrader 8")
    SimNT(folder)
    base = {"adapter": "ninjatrader", "nt_folder": folder, "nt_state_path": os.path.join(tmp, "sw", "st.json"),
            "nt_audit_log": os.path.join(tmp, "sw", "oif.log"), "nt_account": "Sim101"}
    a = nt_socket.make_adapter(dict(base))
    check("switch default OFF: the file bridge", type(a) is nt.NinjaTraderAdapter)
    a.release_lock()
    a = nt_socket.make_adapter(dict(base, nt_exec="hermes"))
    check("switch ON + Sim101: HermesAdapter", isinstance(a, HermesAdapter))
    a.release_lock()
    a = nt_socket.make_adapter(dict(base, nt_exec="hermes", nt_account="MFFUEVAL1",
                                    nt_state_path=os.path.join(tmp, "sw", "st2.json")))
    check("switch ON + a non-Sim account: never HERMES", not isinstance(a, HermesAdapter))
    a.release_lock()


def t_adapter(tmp):
    from engine.hermes.adapter import HermesAdapter
    folder = os.path.join(tmp, "ad", "NinjaTrader 8")
    sim = SimNT(folder)
    now = [dt.datetime(2026, 12, 16, 10, 5, tzinfo=ET).timestamp()]
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_state_path": os.path.join(tmp, "ad", "st.json"), "nt_audit_log": os.path.join(tmp, "ad", "oif.log"),
           "nt_account": "Sim101", "nt_exec": "hermes"}
    ad = HermesAdapter(cfg, clock=lambda: now[0])
    ad._sleep = lambda s: (sim.process(), now.__setitem__(0, now[0] + s))
    ad._alert_fn = lambda t: None
    inst = ad._instruments()["micro"]
    T = int(dt.datetime(2026, 12, 16, 10, 0, tzinfo=ET).timestamp())
    r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990.13, "target": 25080.0, "entry": 25020.0, "entry_t": T})
    check("adapter: send -> filled + protected in one call (event wait), LONG 2", r["ok"] and r["legs"][0]["filled"] == 2
          and sim.pos.get(("Sim101", inst), [0])[0] == 2, json.dumps(r)[:300])
    r2 = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990.13, "target": 25080.0, "entry": 25020.0, "entry_t": T})
    check("adapter: second entry refused", not r2["ok"])
    m = ad.send({"side": "modify", "stop": 25020.25, "entry_t": T})
    ad.tick()
    sim.process()
    ad.tick()
    check("adapter: breakeven modify routed", m["ok"])
    x = ad.send({"side": "exit", "reason": "TIME STOP", "entry_t": T})
    check("adapter: exit -> flat confirmed", x["ok"] and sim.pos.get(("Sim101", inst), [0])[0] == 0, json.dumps(x))
    check("adapter: scale-in add refused (v1)", not ad.send({"side": "add", "qty": 1, "dir": 1, "entry_t": T})["ok"])
    ad.release_lock()


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="hermes_test_")
    saved = {k: os.environ.pop(k, None) for k in ("NINJATRADER_ACCOUNT", "NINJATRADER_FOLDER", "LE_NT_EXEC", "LE_NT_TRANSPORT")}
    try:
        print("HERMES offline tests (simulated NinjaTrader folder)")
        t_transitions()
        t_journal(tmp)
        t_happy(tmp)
        t_duplicate_signal(tmp)
        t_dup_delivery(tmp)
        t_partial(tmp)
        t_rejected_entry(tmp)
        t_rejected_protective(tmp)
        t_delayed_ack(tmp)
        t_disconnect(tmp)
        t_restart(tmp)
        t_modify(tmp)
        t_oco(tmp)
        t_recovery(tmp)
        t_ready(tmp)
        t_switch(tmp)
        t_adapter(tmp)
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    ok = sum(1 for _, c in RESULTS if c)
    print(f"\n{ok}/{len(RESULTS)} passed")
    return 0 if ok == len(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
