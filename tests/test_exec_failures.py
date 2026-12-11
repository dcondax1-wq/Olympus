"""Execution failure modes, end to end against a simulated NinjaTrader (wave-execfail 2026-12-02; docs/FAILURE_MODES.md).

Every case drives engine/ninjatrader.NinjaTraderAdapter through the real ATI file folders (incoming / outgoing / le_feed),
played by engine.ninjatrader._FakeNT, and checks the one thing that matters: never a naked position, never a double close,
never stuck, never silently not trading.

  a. NinjaTrader DISCONNECTED mid-trade: alert, entries refused, the model exit retries until it reconnects, then flat
  b. PC / server restart mid-trade: open bracket restored; a crash between the entry file and its fill (write-ahead) protects it
  c. restart across a trading-day boundary with a trade still open (FIXED: was dropped from the state = naked + unknown)
  d. NinjaTrader restarted with "Connect on startup" OFF: reports wiped -> no "flat" guess, entries blocked, recovers on reconnect
  e. NinjaTrader up but the account is not in its list (not connected / renamed): entry refused up front (FIXED: was sent blind,
     a 45 s timeout, then a cancel_pending leg that blocked every entry for 15 min)
  f. partial fills: the bracket covers only what filled, grows with the rest; a partial exit shrinks the sibling
  g. one account fills, the other rejects: the filled one is protected, the other is provably "never placed" and its exit is harmless
  h. duplicate entry of the same signal on the same account (a restart re-sending it): refused (FIXED: only the daily cap of 8)
  i. two brackets on one contract (a withdrawn entry that ran late): one stop filling never closes the other's position
     (FIXED: the "rest" check counted the other bracket's contracts and closed them = double close)
  j. orphan working orders after a crash that lost the state file: found from the audit log, cancelled once flat, entries
     blocked meanwhile (FIXED: a missing state file was a clean start)
  k. OCO leg lost (cancelled / rejected at the broker): flattened at once
  l. stale price feed mid-trade: the broker bracket and the clock-based flat time still act (no bar needed)
  m. two bot processes on one NinjaTrader account: the second sends no order (OS lock)
  n. a flatten that NinjaTrader cannot confirm alerts once per 5 minutes, not every 30 s retry (FIXED: alert spam)

Run: python -X utf8 -m tests.test_exec_failures
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import ninjatrader as N  # noqa: E402

ET = N.ET
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:600]))
    return bool(cond)


class FakeNT(N._FakeNT):
    """_FakeNT plus a connection switch: while disconnected NinjaTrader still takes the order files, but a PLACE is REJECTED
    and a CLOSEPOSITION / CANCEL / CHANGE does nothing (no route to the broker)."""

    def __init__(self, folder, price=25020.0):
        super().__init__(folder, price)
        self.connected = True
        self.reject_accounts = set()

    def set_connected(self, up: bool):
        self.connected = up
        self._write("Tradovate.txt", "CONNECTED" if up else "DISCONNECTED")

    def _do(self, line):
        f = line.split(";")
        if f[0] == "PLACE" and (not self.connected or f[1] in self.reject_accounts):
            oid = f[10]
            self.orders[oid] = {"account": f[1], "instrument": f[2], "action": f[3], "qty": int(f[4]), "type": f[5],
                                "limit": 0, "stop": 0, "oco": f[9], "filled": 0, "avg": None, "state": "REJECTED"}
            self._state(oid, self.orders[oid])
            return
        if not self.connected:
            return
        super()._do(line)

    def wipe(self):
        """NinjaTrader restarted: it empties outgoing\\ (its working orders stay at the broker)."""
        for n in os.listdir(self.out):
            os.remove(os.path.join(self.out, n))


class Rig:
    """One temp NinjaTrader folder, a simulated clock, adapters built the way the bot builds them."""

    def __init__(self, when=(2026, 12, 2, 10, 5), account="Sim101"):
        self.tmp = tempfile.mkdtemp(prefix="le_execfail_")
        self.folder = os.path.join(self.tmp, "NinjaTrader 8")
        self.fake = FakeNT(self.folder)
        self.now = [dt.datetime(*when, tzinfo=ET).timestamp()]
        self.alerts = []
        self.account = account

    def make(self, extra=None, name="st"):
        cfg = {"adapter": "ninjatrader", "sym": "NQ", "armed": True, "nt_folder": self.folder, "nt_account": self.account,
               "params": {"max_micros": 40, "flat_mod": 955}, "nt_lock": False,
               "nt_state_path": os.path.join(self.tmp, f"{name}.json"), "nt_audit_log": os.path.join(self.tmp, f"{name}.log"),
               **(extra or {})}
        ad = N.NinjaTraderAdapter(cfg, clock=lambda: self.now[0])
        ad._sleep = lambda s: (self.fake.process(), self.now.__setitem__(0, self.now[0] + s))
        ad._alert_fn = self.alerts.append
        return ad

    def step(self, ad, secs=2.0, n=1):
        for _ in range(n):
            self.fake.process()
            self.now[0] += secs
            ad.tick()
            self.fake.process()

    def pos(self, inst="MNQ 12-26"):
        return self.fake.pos.get((self.account, inst), [0, 0.0])[0]

    def working(self):
        return [k for k, o in self.fake.orders.items() if o["state"] in N.LIVE_STATES and o["account"] == self.account]

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def T(r):
    return int(r.now[0]) - 300


def buy(ad, r, qty=2, et=None, stop=24990.0, target=25080.0):
    return ad.send({"sym": "NQ", "side": "buy", "qty": qty, "stop": stop, "target": target, "entry": 25020.0,
                    "entry_t": et if et is not None else T(r)})


# ---------------------------------------------------------------------------------------------------- a
def case_a():
    r = Rig()
    ad = r.make()
    res = buy(ad, r)
    lg = ad.legs[0]
    check("a1 disconnect: the bracket is protected before the drop", res["ok"] and lg["status"] == "protected" and r.pos() == 2)
    r.fake.set_connected(False)
    n0 = len(r.alerts)
    r.step(ad)
    check("a2 disconnect mid-trade: one alert (stop / target sit at the broker, the bot cannot see fills)",
          any("DISCONNECTED" in a for a in r.alerts[n0:]), r.alerts[n0:])
    rr = buy(ad, r, et=T(r) + 60)
    check("a3 disconnect: a new entry is refused", rr["ok"] is False, rr)
    ex = ad.send({"sym": "NQ", "side": "exit", "reason": "TIME STOP", "entry_t": lg["entry_t"]})
    check("a4 the model exit while disconnected is not confirmed: the leg is 'closing' (never retired blind)",
          not ex["ok"] and ad.legs and ad.legs[0]["status"] == "closing" and r.pos() == 2, (ex, [x["status"] for x in ad.legs]))
    for _ in range(4):
        r.now[0] += 31
        r.step(ad)
    check("a5 still closing while down, the stop still working at the broker",
          ad.legs and ad.legs[0]["status"] == "closing" and lg["stop_id"] in r.working(), [x["status"] for x in ad.legs])
    r.fake.set_connected(True)
    r.now[0] += 31
    r.step(ad, n=3)
    check("a6 reconnected: the retry closes it, flat, nothing of ours left working, the leg retired (not stuck)",
          r.pos() == 0 and not ad.legs and not r.working(), (r.pos(), ad.legs, r.working()))
    rr = buy(ad, r, et=T(r) + 120)
    check("a7 after the reconnect the next entry goes through (trading resumes by itself)", rr["ok"], rr)
    r.close()


# ---------------------------------------------------------------------------------------------------- b
def case_b():
    r = Rig()
    ad = r.make()
    buy(ad, r)
    S = ad.legs[0]["stop_id"]
    ad2 = r.make()                               # the server restarted: a new adapter reads the state file
    check("b1 restart mid-trade: the open bracket is restored (same ids, protected)",
          len(ad2.legs) == 1 and ad2.legs[0]["stop_id"] == S and ad2.legs[0]["status"] == "protected")
    r.fake.move(24985.0)                         # the stop fills while the new process manages it
    r.step(ad2, n=2)
    check("b2 the restored bracket's stop fill retires it (flat, nothing left)", not ad2.legs and r.pos() == 0 and not r.working(),
          (ad2.legs, r.pos(), r.working()))
    # crash between the entry file and the fill report (write-ahead): NinjaTrader filled, the process died
    r.fake.move(25020.0)
    r.now[0] += 120
    ad3 = r.make(name="wa")
    r.fake.hold_market = True                    # NinjaTrader takes the entry file but has not filled it when the process dies
    ad3.send({"sym": "NQ", "side": "buy", "qty": 1, "stop": 24990.0, "target": 25080.0, "entry": 25020.0, "entry_t": T(r) + 600})
    r.fake.hold_market = False
    eid = next(k for k, o in r.fake.orders.items() if o["type"] == "MARKET" and o["state"] == "ACCEPTED")
    r.fake._fill(eid, 1, 25020.0)                # ... and fills it after the process is gone
    del ad3
    ad4 = r.make(name="wa")
    r.step(ad4, n=2)
    lg = ad4.legs[0] if ad4.legs else {}
    check("b3 restart after a crash before the fill was seen: the restored leg finds the fill and places the stop + target",
          lg.get("status") == "protected" and lg.get("stop_id") in r.working() and lg.get("target_id") in r.working(), lg)
    ad4.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": lg.get("entry_t")})
    r.close()


# ---------------------------------------------------------------------------------------------------- c
def case_c():
    r = Rig(when=(2026, 12, 2, 15, 0))           # Wed 15:00 ET
    ad = r.make()
    buy(ad, r)
    check("c0 open LONG 2 at Wed 15:00", r.pos() == 2 and ad.legs[0]["status"] == "protected")
    # the PC died at 15:01 (no flat-time flatten ran); it comes back Thu 09:00 ET: a new trading day
    r.now[0] = dt.datetime(2026, 12, 3, 9, 0, tzinfo=ET).timestamp()
    ad2 = r.make()
    r.step(ad2, n=3)
    check("c1 restart on a new trading day with the trade still open: the old bracket is carried, flattened (past its flat time) "
          "and alerted, never forgotten", r.pos() == 0 and not ad2.legs and any("carried" in a or "flat time" in a for a in r.alerts),
          (r.pos(), [x["status"] for x in ad2.legs], r.alerts[-3:]))
    check("c2 nothing of the old bracket left working", not r.working(), r.working())
    rr = buy(ad2, r, et=int(r.now[0]) - 60)
    check("c3 the new day trades normally after it", rr["ok"], rr)
    ad2.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": int(r.now[0]) - 60})
    r.close()
    # same, but NinjaTrader was restarted overnight too: no position file at all (unknown, never read as flat)
    r = Rig(when=(2026, 12, 2, 15, 0))
    ad = r.make()
    buy(ad, r)
    r.fake.wipe()
    r.now[0] = dt.datetime(2026, 12, 3, 9, 0, tzinfo=ET).timestamp()
    ad2 = r.make()
    r.step(ad2)
    rr = buy(ad2, r, et=int(r.now[0]) - 60)
    check("c4 new day + NinjaTrader restarted (no position file): entries blocked until flat is proven, the owner alerted",
          rr["ok"] is False and ad2.state_problem and any("carried" in a or "unknown" in a for a in r.alerts), (rr, ad2.state_problem))
    r.close()
    # the owner opened his own LONG today before starting the PC: the stale carried leg must not CLOSEPOSITION it
    r = Rig(when=(2026, 12, 2, 15, 0))
    ad = r.make()
    buy(ad, r)
    st_m = os.path.getmtime(ad.state_path)
    for n in os.listdir(r.fake.out):
        if n.endswith("_Position.txt"):          # the position file changed after the bot's last save (a hand trade)
            os.utime(os.path.join(r.fake.out, n), (st_m + 3600, st_m + 3600))
    r.now[0] = dt.datetime(2026, 12, 3, 9, 0, tzinfo=ET).timestamp()
    ad2 = r.make()
    n0 = len(r.alerts)
    r.step(ad2, n=3)
    rr = buy(ad2, r, et=int(r.now[0]) - 60)
    check("c6 new day, the position file changed while the bot was down (the owner's hand trade?): NOT closed blind, entries "
          "blocked, the owner alerted", r.pos() == 2 and not ad2.legs and rr["ok"] is False and ad2.state_problem
          and any("changed while the bot was down" in a for a in r.alerts[n0:]), (r.pos(), rr, r.alerts[n0:]))
    r.close()
    # an unreadable-state block from yesterday is not forgotten at 18:00
    r = Rig(when=(2026, 12, 2, 16, 30))
    ad = r.make()
    ad.state_problem = {"since": time.time(), "text": "test: state unknown"}
    ad._save()
    r.fake.wipe()
    r.now[0] = dt.datetime(2026, 12, 3, 9, 0, tzinfo=ET).timestamp()
    ad2 = r.make()
    check("c5 an open state problem survives the trading-day change (was dropped at 18:00 = entries allowed blind)",
          bool(ad2.state_problem), ad2.state_problem)
    r.close()


# ---------------------------------------------------------------------------------------------------- d
def case_d():
    r = Rig()
    ad = r.make()
    buy(ad, r)
    lg = ad.legs[0]
    r.step(ad)
    r.fake.wipe()                                # NinjaTrader restarted; "Connect on startup" OFF: no connection, no reports
    r.fake.connected = False
    n0 = len(r.alerts)
    r.step(ad)
    check("d1 NinjaTrader restart mid-trade: the reports vanished -> alert, never read as flat",
          ad.nt_reset and any("vanished" in a for a in r.alerts[n0:]) and ad.legs and ad.legs[0]["status"] == "protected",
          (ad.nt_reset, r.alerts[n0:]))
    rr = buy(ad, r, et=T(r) + 60)
    check("d2 entries refused while NinjaTrader is not connected again", rr["ok"] is False, rr)
    r.now[0] += 600
    r.step(ad, n=3)
    check("d3 ten minutes later still not connected: still blocked, the trade kept (not flattened blind, not retired)",
          ad.nt_reset and ad.legs and ad.legs[0]["status"] == "protected")
    r.fake.set_connected(True)
    r.fake._write_pos(r.account, "MNQ 12-26")    # the owner connects: NinjaTrader writes the position again
    for oid in (lg["stop_id"], lg["target_id"]):
        r.fake._state(oid, r.fake.orders[oid])
    r.step(ad, n=2)
    check("d4 reconnected: the reset clears by itself and the trade is managed again", not ad.nt_reset and ad.legs
          and ad.legs[0]["status"] == "protected", (ad.nt_reset, ad.legs and ad.legs[0]["status"]))
    r.fake.move(25080.0)
    r.step(ad, n=2)
    check("d5 the target fill after the reconnect closes it cleanly", not ad.legs and r.pos() == 0 and not r.working())
    r.close()


# ---------------------------------------------------------------------------------------------------- e
def case_e():
    os.environ[N.LIVE_ENV] = "1"
    try:
        r = Rig(account="MFFUEVTEST1")
        allow = os.path.join(r.tmp, "allow.json")
        with open(allow, "w", encoding="utf-8") as fh:
            json.dump({"accounts": ["MFFUEVTEST1"]}, fh)
        extra = {"confirm": N.LIVE_PHRASE, "nt_allow_path": allow}
        feed = os.path.join(r.folder, "le_feed")
        os.makedirs(feed, exist_ok=True)

        def rows(names):
            with open(os.path.join(feed, "accounts.csv"), "w", encoding="utf-8") as fh:
                fh.write("name,t,cash,realized,unrealized,netliq\n")
                for n in names:
                    fh.write(f"{n},{int(r.now[0]) - 30},50000,0,0,50000\n")

        rows(["Sim101", "MFFUEVOTHER2"])        # NinjaTrader lists accounts, never this one ("Accounts to write" filter)
        ad = r.make(extra)
        check("e0 live adapter enabled for the test account", not ad.disabled, ad.disabled)
        rr = buy(ad, r)
        check("e0b never listed (an 'Accounts to write' filter without it, a Rapid bought today): NOT refused", rr["ok"], rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.now[0] += 600
        rows(["Sim101", "MFFUEVTEST1"])
        rr = buy(ad, r)
        check("e0c listed: the entry goes and the account is remembered as listed", rr["ok"] and ad.listed_seen, rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.now[0] += 600
        rows(["Sim101", "MFFUEVOTHER2"])        # it was listed and is gone now (connection off / Name changed)
        ad = r.make(extra)                      # also across a restart (listed_seen is in the state file)
        n_orders = len(r.fake.orders)
        rr = buy(ad, r)
        check("e1 account missing from NinjaTrader's fresh account list: entry refused up front with the reason, nothing sent",
              rr["ok"] is False and "no longer lists" in str(rr.get("error")) and not ad.legs
              and len(r.fake.orders) == n_orders, rr)
        check("e1b the refusal text names no account id (alerts can reach a public topic)",
              "MFFUEVTEST1" not in str(rr.get("error")) and not any("MFFUEVTEST1" in a for a in r.alerts), (rr, r.alerts[-1:]))
        rows(["Sim101", "MFFUEVTEST1"])
        rr = buy(ad, r)
        check("e2 listed again: the entry goes", rr["ok"], rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        os.remove(os.path.join(feed, "accounts.csv"))
        r.now[0] += 600
        rr = buy(ad, r, et=T(r))
        check("e3 no account list at all (chart mode / old LE_BarFeed): never blocks (unknown is not 'missing')", rr["ok"], rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.close()
        # wave1211 bot-errors: a slot NinjaTrader has NEVER listed (the never-bought Rapid #3): refused after 24 h, kept across a restart
        r = Rig(account="MFFUEVTEST3")
        allow = os.path.join(r.tmp, "allow.json")
        extra = {"confirm": N.LIVE_PHRASE, "nt_allow_path": allow}
        with open(allow, "w", encoding="utf-8") as fh:
            json.dump({"accounts": ["MFFUEVTEST3"]}, fh)
        feed = os.path.join(r.folder, "le_feed")
        os.makedirs(feed, exist_ok=True)
        rows(["Sim101"])
        r.fake.reject_accounts.add("MFFUEVTEST3")   # a never-bought slot: NinjaTrader never fills it (no fill, no position file)
        ad = r.make(extra)
        rr = buy(ad, r)
        check("e4 only Sim accounts listed: proves nothing, the entry was not refused up front, no clock started",
              "never listed" not in str(rr.get("error")) and not ad.unlisted_since, rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.now[0] += 600
        rows(["Sim101", "MFFUEVOTHER2", "MFFUEVOTHER4"])
        rr = buy(ad, r)
        check("e5 never listed, first look: still sent (a Rapid bought today trades), the clock starts",
              "never listed" not in str(rr.get("error")) and ad.unlisted_since, rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.now[0] += 25 * 3600
        rows(["Sim101", "MFFUEVOTHER2", "MFFUEVOTHER4"])
        ad = r.make(extra)                      # across a restart (unlisted_since is in the state file)
        n_orders = len(r.fake.orders)
        rr = buy(ad, r, et=T(r))
        check("e6 never listed for 25 h while 2 other real accounts are: refused, nothing sent, no account id in the text",
              rr["ok"] is False and "never listed" in str(rr.get("error")) and len(r.fake.orders) == n_orders
              and "MFFUEVTEST3" not in str(rr.get("error")), rr)
        rows(["Sim101", "MFFUEVTEST3"])
        r.fake.reject_accounts.discard("MFFUEVTEST3")
        rr = buy(ad, r, et=T(r) + 60)
        check("e7 NinjaTrader lists it at last: the entry goes and the clock clears", rr["ok"] and not ad.unlisted_since, rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.close()
        # w1211 botland red team: a REAL account LE_BarFeed leaves out ("Accounts to write" typed as a subset) is never blocked:
        # it filled before (NinjaTrader's own position file for it is in outgoing\), so it exists, whatever accounts.csv says
        r = Rig(account="MFFUEVTEST6")
        allow = os.path.join(r.tmp, "allow.json")
        extra = {"confirm": N.LIVE_PHRASE, "nt_allow_path": allow}
        with open(allow, "w", encoding="utf-8") as fh:
            json.dump({"accounts": ["MFFUEVTEST6"]}, fh)
        feed = os.path.join(r.folder, "le_feed")
        os.makedirs(feed, exist_ok=True)
        rows(["Sim101", "MFFUEVOTHER2"])
        ad = r.make(extra)
        rr = buy(ad, r)
        clock_on = bool(ad.unlisted_since)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.now[0] += 25 * 3600
        rows(["Sim101", "MFFUEVOTHER2"])
        ad = r.make(extra)                      # a restart a day later: yesterday's fills are not in today's history, the clock is
        rr = buy(ad, r, et=T(r))
        check("e9 a real account left out of accounts.csv but with a NinjaTrader position file: never refused after 25 h",
              rr["ok"] and "never listed" not in str(rr.get("error")) and clock_on, (rr, clock_on))
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.close()
        r = Rig(account="MFFUEVTEST5")
        allow = os.path.join(r.tmp, "allow.json")
        extra = {"confirm": N.LIVE_PHRASE, "nt_allow_path": allow}
        with open(allow, "w", encoding="utf-8") as fh:
            json.dump({"accounts": ["MFFUEVTEST5"]}, fh)
        feed = os.path.join(r.folder, "le_feed")
        os.makedirs(feed, exist_ok=True)
        rows(["MFFUEVOTHER2"])
        ad = r.make({**extra, "nt_unlisted_block_h": 0})
        buy(ad, r)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.now[0] += 48 * 3600
        rows(["MFFUEVOTHER2"])
        rr = buy(ad, r, et=T(r))
        check("e8 nt_unlisted_block_h 0 = off: the old behaviour (never refused for never-listed)", rr["ok"], rr)
        ad.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r)})
        r.close()
    finally:
        os.environ.pop(N.LIVE_ENV, None)


# ---------------------------------------------------------------------------------------------------- f
def case_f():
    r = Rig()
    ad = r.make()
    r.fake.hold_partial = True
    buy(ad, r, qty=4)
    lg = ad.legs[0]
    check("f1 partial entry fill (2 of 4): the stop + target cover exactly the 2 filled",
          lg["filled"] == 2 and lg["bracket_qty"] == 2 and r.fake.orders[lg["stop_id"]]["qty"] == 2, lg)
    r.fake.release()
    r.step(ad)
    check("f2 the rest fills: the bracket grows to 4 (CHANGE qty)", lg["bracket_qty"] == 4 and r.fake.orders[lg["stop_id"]]["qty"] == 4
          and r.fake.orders[lg["target_id"]]["qty"] == 4, (lg["bracket_qty"], r.fake.orders[lg["stop_id"]]["qty"]))
    # the target fills 1 of 4 (a partial exit): the stop must shrink to 3 or a later full stop fill would reverse the position
    o = r.fake.orders[lg["target_id"]]
    r.fake._fill(lg["target_id"], 1, o["limit"])
    r.step(ad)
    check("f3 partial exit: the other leg is resized to the 3 still open", r.fake.orders[lg["stop_id"]]["qty"] == 3,
          r.fake.orders[lg["stop_id"]]["qty"])
    r.fake.hold_partial = False
    r.fake.move(24985.0)
    r.step(ad, n=2)
    check("f4 the stop then fills the 3: flat, never reversed", r.pos() == 0 and not ad.legs and not r.working(), (r.pos(), r.working()))
    r.close()


# ---------------------------------------------------------------------------------------------------- g
def case_g():
    r = Rig()
    r.fake.reject_accounts = {"Sim102"}
    a1 = r.make(name="a1")
    a2 = r.make({"nt_account": "Sim102", "nt_file_tag": "x2_"}, name="a2")
    t = T(r)
    r1, r2 = buy(a1, r, et=t), buy(a2, r, et=t)
    check("g1 the entry fills on account 1 (protected) and is REJECTED on account 2",
          r1["ok"] and a1.legs[0]["status"] == "protected" and r2["ok"] is False and not a2.legs, (r1.get("ok"), r2))
    check("g2 account 2's entry is provably never placed (no P&L, no open record)", N.entry_never_placed(a2, t, r2, now=r.now[0]))
    x2 = a2.send({"sym": "NQ", "side": "exit", "reason": "TIME STOP", "entry_t": t})
    x1 = a1.send({"sym": "NQ", "side": "exit", "reason": "TIME STOP", "entry_t": t})
    check("g3 the model exit is harmless on account 2 (flat) and closes account 1",
          x2["ok"] and x1["ok"] and r.pos() == 0 and r.fake.pos.get(("Sim102", "MNQ 12-26"), [0])[0] == 0, (x1, x2))
    r.close()


# ---------------------------------------------------------------------------------------------------- h
def case_h():
    r = Rig()
    ad = r.make()
    t = T(r)
    buy(ad, r, et=t)
    ad.send({"sym": "NQ", "side": "exit", "reason": "TARGET", "entry_t": t})
    check("h0 first trade of the signal done, flat", r.pos() == 0 and not ad.legs)
    ad2 = r.make()                               # restart; the bot (or an extra account's lane) re-sends the same signal
    rr = buy(ad2, r, et=t)
    check("h1 the same signal (entry_t) sent again on the same account the same day: refused (no double trade)",
          rr["ok"] is False and "already" in str(rr.get("error")) and r.pos() == 0, rr)
    rr = buy(ad2, r, et=t + 300)
    check("h2 a new signal still goes", rr["ok"], rr)
    ad2.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": t + 300})
    # a withdrawn (never delivered) entry may be sent again
    r.fake.running = False
    rr = buy(ad2, r, et=t + 600)
    r.fake.running = True
    rr_wait = buy(ad2, r, et=t + 600)            # find-bot 2026-12-02: a withdrawn entry may still run -> no 2nd entry for 45 s
    r.now[0] += ad2.pending_timeout + 5
    r.step(ad2)
    rr2 = buy(ad2, r, et=t + 600)
    check("h3 an entry withdrawn unprocessed (NinjaTrader frozen) can be sent again for the same signal once its 45 s double-size "
          "guard has passed", rr["ok"] is False and rr_wait["ok"] is False and rr2["ok"],
          (rr.get("error"), rr2))
    ad2.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": t + 600})
    r.close()


# ---------------------------------------------------------------------------------------------------- i
def case_i():
    r = Rig()
    ad = r.make()
    t = T(r)
    buy(ad, r, qty=2, et=t, stop=24990.0)
    A = ad.legs[0]
    # a second bracket on the same contract (an entry the bot had withdrawn that NinjaTrader ran after all, protected by
    # _tick_withdrawn): built here directly, LONG 1 more with a wider stop
    B = dict(A)
    B.update({"entry_t": t + 60, "entry_id": "LEB1E", "stop_id": "LEB1S", "target_id": "LEB1T", "oco": "LEB1O", "qty": 1,
              "filled": 0, "bracket_qty": 0, "status": "pending", "stop": 24970.0, "seen_ids": []})
    r.fake._do(N.place_line(r.account, "MNQ 12-26", "BUY", 1, "MARKET", order_id="LEB1E"))
    ad.legs.append(B)
    r.step(ad, n=2)
    check("i0 two protected brackets on MNQ: LONG 3 at the broker", r.pos() == 3 and all(x["status"] == "protected" for x in ad.legs),
          (r.pos(), [x["status"] for x in ad.legs]))
    r.fake.move(24989.0)                         # A's stop (24990) fills its 2; B (stop 24970) still holds 1 with its own stop
    r.step(ad, n=2)
    check("i1 A's stop filled: B's contract is NOT closed by A's 'remainder' check (no double close), B keeps its stop",
          r.pos() == 1 and [x["entry_id"] for x in ad.legs] == ["LEB1E"] and "LEB1S" in r.working(),
          (r.pos(), [x["entry_id"] for x in ad.legs], r.working()))
    r.fake.move(24969.0)
    r.step(ad, n=2)
    check("i2 B's own stop closes the last contract: flat, nothing working", r.pos() == 0 and not ad.legs and not r.working())
    r.close()


# ---------------------------------------------------------------------------------------------------- j
def live_rig(**kw):
    """A Rig on a non-Sim test account, armed the way the PC arms one (env + phrase + allowlist): for the real-account-only checks."""
    os.environ[N.LIVE_ENV] = "1"
    r = Rig(account="MFFUEVTEST1", **kw)
    allow = os.path.join(r.tmp, "allow.json")
    with open(allow, "w", encoding="utf-8") as fh:
        json.dump({"accounts": ["MFFUEVTEST1"]}, fh)
    return r, {"confirm": N.LIVE_PHRASE, "nt_allow_path": allow}


def case_j():
    try:
        _case_j()
    finally:
        os.environ.pop(N.LIVE_ENV, None)


def _case_j():
    r, extra = live_rig()
    mk = r.make
    r.make = lambda e=None, name="st": mk({**extra, **(e or {})}, name=name)
    ad = r.make()
    buy(ad, r)
    lg = ad.legs[0]
    r.fake._do(N.close_line(r.account, "MNQ 12-26"))       # flat, but this NinjaTrader keeps our stop working (the crash
    r.fake.orders[lg["stop_id"]]["state"] = "WORKING"         # killed the bot before it cancelled the leftover)
    r.fake._state(lg["stop_id"], r.fake.orders[lg["stop_id"]])
    os.remove(ad.state_path)                     # the state file is lost (a re-clone / a wiped data folder)
    for p in (ad.state_path + ".bak",):
        if os.path.exists(p):
            os.remove(p)
    ad5 = r.make({"nt_file_tag": "x2_"}, name="lane2")
    check("j5 another lane on the same account (its own file tag, no state file yet) never claims this lane's working orphan",
          not ad5.state_problem and lg["stop_id"] in r.working(), (ad5.state_problem, r.working()))
    ad2 = r.make()
    check("j1 state file lost, a stop of ours still working with no trade: found from the audit log, entries blocked",
          ad2.state_problem and "working" in ad2.state_problem.get("text", ""), ad2.state_problem)
    r.step(ad2, n=2)
    check("j2 the account is flat: the orphan stop is cancelled (it could open a naked position), entries allowed again",
          lg["stop_id"] not in r.working() and not ad2.state_problem, (r.working(), ad2.state_problem))
    rr = buy(ad2, r, et=T(r) + 60)
    check("j3 trading resumes", rr["ok"], rr)
    ad2.send({"sym": "NQ", "side": "exit", "reason": "TEST", "entry_t": T(r) + 60})
    ad3 = r.make(name="fresh")
    check("j4 a brand-new account (no state file, no audit log) is not blocked", not ad3.state_problem)
    ad.file_tag = ""
    check("j6 own-order filter: file and socket transport names of this lane only",
          ad._own_file("oif_le_1733150000000_3.txt") and ad._own_file("socket#le12")
          and not ad._own_file("oif_le_x2_1733150000000_3.txt") and not ad._own_file("socket#x2_12"))
    r.close()


# ---------------------------------------------------------------------------------------------------- k
def case_k():
    r = Rig()
    ad = r.make()
    buy(ad, r)
    lg = ad.legs[0]
    r.fake._do(N.cancel_line(lg["stop_id"]))       # the stop cancelled at the broker (not by the bot)
    r.step(ad, n=2)
    check("k1 OCO leg lost (stop cancelled outside the bot): flattened at once, alert", r.pos() == 0 and not ad.legs
          and not r.working() and any("flattening" in a for a in r.alerts), (r.pos(), r.working()))
    r.close()


# ---------------------------------------------------------------------------------------------------- l
def case_l():
    r = Rig(when=(2026, 12, 2, 15, 50))
    ad = r.make()
    buy(ad, r)
    r.now[0] = dt.datetime(2026, 12, 2, 15, 56, tzinfo=ET).timestamp()   # no bar file at all (the feed is dead)
    r.step(ad, n=2)
    check("l1 stale / dead feed mid-trade: flat time still flattens by the clock (no bar needed)", r.pos() == 0 and not ad.legs,
          (r.pos(), [x["status"] for x in ad.legs]))
    r.close()


# ---------------------------------------------------------------------------------------------------- m
def case_m():
    if os.name == "nt":
        check("m1 (skipped on Windows: the lock test uses flock)", True)
        return
    r = Rig()
    os.makedirs(os.path.join(r.folder, N.LOCK_DIR), exist_ok=True)
    lock = os.path.join(r.folder, N.LOCK_DIR, "Sim101.lock")
    code = ("import fcntl,sys,time;f=open(sys.argv[1],'a+');fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);"
            "print('held',flush=True);time.sleep(30)")
    p = subprocess.Popen([sys.executable, "-c", code, lock], stdout=subprocess.PIPE, text=True)
    try:
        p.stdout.readline()
        ad = r.make({"nt_lock": True})
        rr = buy(ad, r)
        check("m1 a second bot process on the same NinjaTrader account sends NO order (OS lock)",
              ad.disabled and rr["ok"] is False and not r.fake.orders, (ad.disabled, rr))
    finally:
        p.kill()
        p.wait()
    r.close()


# ---------------------------------------------------------------------------------------------------- n
def case_n():
    r = Rig()
    ad = r.make()
    buy(ad, r)
    r.fake.set_connected(False)
    ad.send({"sym": "NQ", "side": "exit", "reason": "TIME STOP", "entry_t": ad.legs[0]["entry_t"]})
    n0 = len([a for a in r.alerts if "FLATTEN NOT CONFIRMED" in a])
    for _ in range(10):                          # 10 retries, 31 s apart = 5 min
        r.now[0] += 31
        r.step(ad)
    n1 = len([a for a in r.alerts if "FLATTEN NOT CONFIRMED" in a])
    check("n1 a flatten NinjaTrader cannot confirm: retried every 30 s, but the phone hears it at most once per 5 min",
          n0 == 1 and 1 <= n1 - n0 <= 2, (n0, n1))
    r.fake.set_connected(True)
    r.now[0] += 31
    r.step(ad, n=2)
    check("n2 then it closes on the next retry", r.pos() == 0 and not ad.legs)
    r.close()


def main():
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("case_")):
        try:
            fn()
        except Exception as e:
            import traceback
            traceback.print_exc()
            check(f"{name} raised {e.__class__.__name__}: {e}", False)
    ok = all(RESULTS)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
