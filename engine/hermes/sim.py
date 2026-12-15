"""A simulated NinjaTrader folder for HERMES tests: engine/ninjatrader._FakeNT (the tested OIF grammar, fills, OCO, positions)
plus the faults HERMES must survive. Paper only: it never touches a real NinjaTrader.

Knobs (all off by default):
  dup_delivery      every file is executed twice (the worst case of a duplicate delivery: a second position)
  delay             files are taken out of incoming\\ but executed only on release_delayed() (a slow ack)
  running = False   NinjaTrader frozen / disconnected: files stay in incoming\\ unread
  reject            order types rejected ({"MARKET"} = a rejected entry, {"STOPMARKET"} = a rejected stop)
  hold_partial      market orders fill half now, the rest on release()
  change_reject     order ids (or "*") whose CHANGE kills the order (REJECTED: a broker refusing a stop price through the market)
  change_ignore     order ids (or "*") whose CHANGE is read and silently dropped (no new report)
  oco_lazy          a filled OCO leg does NOT cancel its partner (HERMES must cancel it)
  restart()         NinjaTrader restart: outgoing\\ wiped, working orders forgotten, the broker position kept (rewrite_positions())
"""
from __future__ import annotations

import os

from .. import ninjatrader as nt


class SimNT(nt._FakeNT):
    def __init__(self, folder, price=25020.0, exchange="Globex"):
        super().__init__(folder, price=price, exchange=exchange)
        self.dup_delivery = False
        self.delay = False
        self._delayed: list = []
        self.change_reject: set = set()
        self.change_ignore: set = set()
        self.oco_lazy = False

    def process(self, *_):
        if not self.running:
            return
        for name in sorted(os.listdir(self.inc)):
            path = os.path.join(self.inc, name)
            try:
                with open(path, "rb") as fh:
                    raw = fh.read()
                os.remove(path)
            except OSError:
                continue
            lines = raw.decode("ascii").splitlines()
            self.files.append((name, lines))
            if self.delay:
                self._delayed.append(lines)
                continue
            for ln in lines:
                self._do(ln)
            if self.dup_delivery:
                for ln in lines:
                    self._do(ln)

    def release_delayed(self):
        held, self._delayed = self._delayed, []
        for lines in held:
            for ln in lines:
                self._do(ln)

    def _do(self, line):
        f = line.split(";")
        if f and f[0] == "CHANGE" and len(f) > 10:
            oid = f[10]
            if "*" in self.change_ignore or oid in self.change_ignore:
                return
            if "*" in self.change_reject or oid in self.change_reject:
                o = self.orders.get(oid)
                if o and o["state"] in nt.LIVE_STATES:
                    o["state"] = "REJECTED"
                    self._state(oid, o)
                return
        if f and f[0] == "PLACE" and self.dup_delivery and f[10] in self.orders and f[5] == "MARKET":
            # the same entry id executed again: a second fill at the broker (its report still names one order)
            o = self.orders[f[10]]
            key = (o["account"], o["instrument"])
            q, avg = self.pos.get(key, [0, 0.0])
            dq = int(f[4]) if f[3] == "BUY" else -int(f[4])
            self.pos[key] = [q + dq, avg]
            self._write_pos(*key)
            return
        super()._do(line)

    def _fill(self, oid, qty, px):
        if not self.oco_lazy:
            return super()._fill(oid, qty, px)
        o = self.orders[oid]
        oco, o["oco"] = o["oco"], ""
        try:
            super()._fill(oid, qty, px)
        finally:
            o["oco"] = oco

    def restart(self):
        for n in os.listdir(self.out):
            try:
                os.remove(os.path.join(self.out, n))
            except OSError:
                pass
        self.orders = {}

    def rewrite_positions(self):
        for key in list(self.pos):
            self._write_pos(*key)
        self._write("Tradovate.txt", "CONNECTED")
