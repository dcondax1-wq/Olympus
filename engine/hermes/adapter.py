"""HermesAdapter: the LiveBot adapter contract (send / tick / status / positions / kill) with entries, stop moves, exits and
kills routed through engine/hermes/core.Hermes. NinjaTrader SIM ACCOUNTS ONLY, OFF by default (engine/hermes/__init__.py).

It keeps every gate of the file bridge (NinjaTraderAdapter._gate: kill switch, session hours, CME holidays, the message
throttle; _split: size caps; the roll / contract check; a hand position on the account; every connection down) and the
bridge's own kill / flat-time machinery for anything outside HERMES. What changes is the order path:
  * send() returns as soon as the entry is filled AND its stop + target are acknowledged (or fill_wait passes); it wakes on
    NinjaTrader's file writes (Hermes.wait_change, ~10 ms) instead of fixed 50 ms sleeps, and the stop + target go out the
    moment the FIRST (even partial) fill is reported;
  * every order has a journaled lifecycle (le_hermes\\<lane>_<account>.jsonl next to the state file);
  * no entry is ever retried; scale-in adds are refused (v1).
"""
from __future__ import annotations

import os
import time

from .. import ninjatrader as nt
from . import states as S
from .core import Hermes


class HermesAdapter(nt.NinjaTraderAdapter):
    name = "ninjatrader"
    route_adds = False                   # v1: LIT scale-in adds are not routed (LiveBot reads this flag)

    def __init__(self, cfg: dict | None = None, readonly: bool = False, clock=None):
        super().__init__(cfg, readonly=readonly, clock=clock)
        self.exec_mode = "hermes"
        if not self.sim and not self.disabled:
            self.disabled = "HERMES runs on NinjaTrader Sim accounts only (paper); this account keeps the file bridge"
        lane = (cfg or {}).get("nt_file_tag") or (cfg or {}).get("lane") or "LIT"
        jdir = os.path.join(os.path.dirname(self.state_path), "le_hermes")
        self.hermes = Hermes(self.folder, self.account, lane=lane,
                             journal_path=os.path.join(jdir, f"{''.join(c for c in str(lane) if c.isalnum())[:8]}_{self.account}.jsonl"),
                             clock=self.clock, cfg=(cfg or {}).get("hermes_timing"), log=self._log,
                             alert=lambda t: self._risk(t, alert=True), close_suffix=self.close_suffix)

    # ------------------------------------------------------------------ entries
    def place_bracket(self, action: dict) -> dict:
        g = self._gate("entry")
        if g:
            return g
        sp = self._split(action)
        if not sp["ok"]:
            return sp
        if sp["minis"]:
            return {"ok": False, "error": "REFUSED: HERMES v1 routes micro contracts only"}
        if not action.get("stop") or not action.get("target"):
            return {"ok": False, "error": "REFUSED: a bracket needs stop and target"}
        if action.get("entry_limit"):
            return {"ok": False, "error": "REFUSED: HERMES v1 routes MARKET entries only"}
        side = "BUY" if action.get("side") == "buy" else "SELL"
        d = 1 if side == "BUY" else -1
        ref = action.get("entry")
        stop, target = nt._tick(action["stop"]), nt._tick(action["target"])
        if ref and not ((ref - stop) * d > 0 and (target - ref) * d > 0):
            return {"ok": False, "error": f"REFUSED: stop {stop} / target {target} on the wrong side of entry {ref} for a {side}"}
        if self.nt_reset:
            return {"ok": False, "error": "REFUSED: " + self._reset_text()}
        day = nt._trading_day(self.clock())
        if self.entries_day.get("day") != day:
            self.entries_day = {"day": day, "n": 0}
        if self.entries_day["n"] >= self.max_entries_day:
            return {"ok": False, "error": f"REFUSED: {self.max_entries_day} entries already sent today on {self.account} (hard cap)"}
        inst = self._instruments()["micro"]
        bad = self._contract_mismatch([inst])
        if bad:
            self._risk(bad, alert=True)
            return {"ok": False, "error": "REFUSED: " + bad}
        fam = self._nq_family()
        if fam:
            return {"ok": False, "error": f"REFUSED: NinjaTrader shows {fam[0]['side']} {fam[0]['qty']} {fam[0]['instrument']} "
                                          f"on {self.account}: not adding to it"}
        conn = self.connections()
        if self._all_disconnected(conn):
            return {"ok": False, "error": f"REFUSED: NinjaTrader reports every connection DISCONNECTED ({', '.join(conn)})"}
        et = int(action.get("entry_t") or self.clock())
        lane = self.hermes.lane
        intent = {"signal_id": f"{lane}:{self.account}:{et}", "strategy_id": str(action.get("who") or lane)[:40],
                  "instrument": inst, "side": side, "qty": sp["micros"], "stop": stop, "target": target,
                  "ref": float(ref) if ref else None, "entry_t": et}
        self.hermes.pump()
        r = self.hermes.submit_bracket(intent)
        if not r.get("ok"):
            return {"ok": False, "adapter": self.name, "account": self.account, "error": r.get("error")}
        self.entries_day["n"] += 1
        self._save()
        eid = r["order_id"]
        t_end = self.clock() + self.fill_wait + self.verify_wait
        while True:
            self.hermes.pump()
            e = self.hermes.orders[eid]
            if e["state"] in (S.PROTECTED, S.REJECTED, S.CANCELLED, S.RECONCILED, S.UNKNOWN):
                break
            left = t_end - self.clock()
            if left <= 0:
                break
            self.hermes.wait_change(min(left, 0.5), sleep=self._sleep)
        return self._entry_result(e)

    def _entry_result(self, e) -> dict:
        ok = e["state"] == S.PROTECTED
        leg = {"instrument": e["instrument"], "qty": e["qty_intended"], "filled": e["qty_filled"], "fill_px": e["px_actual"],
               "ok": ok, "state": e["state"], "order_id": e["order_id"]}
        if e["qty_filled"] and e.get("ref"):
            pass
        if e["qty_filled"] and not self.__dict__.get("_pushed", {}).get(e["order_id"]):
            self.__dict__.setdefault("_pushed", {})[e["order_id"]] = True
            try:
                self._push_fill({"instrument": e["instrument"], "qty": e["qty_intended"], "filled": e["qty_filled"],
                                 "fill_px": e["px_actual"], "side": e["side"], "entry_t": e.get("entry_t"),
                                 "stop": e["stop"], "target": e["target"], "dir": e["dir"]})
            except Exception:
                pass
        out = {"ok": ok, "adapter": self.name, "account": self.account, "env": self.env, "side": e["side"],
               "legs": [leg], "exec": "hermes"}
        if not ok:
            why = {S.REJECTED: "entry REJECTED", S.CANCELLED: "entry cancelled / withdrawn unread", S.UNKNOWN:
                   "entry state UNKNOWN (no report): new entries blocked until reconciled"}.get(e["state"])
            out["error"] = why or (f"entry {e['state']}: the stop and target follow the moment NinjaTrader reports "
                                   "(next poll)" if e["qty_filled"] or e["state"] in (S.SUBMITTED, S.ACKNOWLEDGED) else e["state"])
        return out

    # ------------------------------------------------------------------ the rest of the contract
    def has_open_bracket(self, entry_t=None) -> bool:
        return any(e["state"] == S.PROTECTED and (entry_t is None or int(e.get("entry_t") or 0) == int(entry_t))
                   for e in self.hermes.open_entries())

    def modify_stop(self, new_stop, action: dict | None = None) -> dict:
        g = self._gate("modify")
        if g:
            return g
        ents = [e for e in self.hermes.open_entries() if e["state"] == S.PROTECTED]
        if not ents:
            return {"ok": False, "error": "no protected HERMES position to move the stop of"}
        return self.hermes.modify_stop(ents[0]["order_id"], new_stop)

    def add_to_position(self, action: dict) -> dict:
        return {"ok": False, "error": "REFUSED: HERMES v1 does not route scale-in adds"}

    def flatten(self, action: dict | None = None) -> dict:
        if self.readonly:
            return {"ok": False, "error": "REFUSED: read-only adapter"}
        why = str((action or {}).get("reason") or "exit")
        r = self.hermes.flatten(None, why)
        t_end = self.clock() + self.verify_wait
        while self.hermes.open_entries() and self.clock() < t_end:
            self.hermes.wait_change(min(0.5, t_end - self.clock()), sleep=self._sleep)
            self.hermes.pump()
        return {"ok": r.get("ok", False) and not self.hermes.open_entries(), "adapter": self.name, "exec": "hermes",
                **({} if not self.hermes.open_entries() else {"error": "close sent, FLAT not confirmed yet (pump retries)"})}

    def cancel_all(self) -> dict:
        ids = [o["order_id"] for o in self.hermes.orders.values() if o["state"] in (S.SUBMITTED, S.ACKNOWLEDGED)
               and o["role"] == "entry"]
        for i in ids:
            self.hermes.cancel(i)
        return {"ok": True, "cancelled": len(ids), "ids": ids}

    def kill(self, scope: str = "account") -> dict:
        if self.readonly:
            return {"ok": False, "error": "REFUSED: read-only adapter"}
        if scope != "global":
            self.hermes.flatten(None, "kill switch")
        return super().kill(scope)

    def tick(self) -> dict:
        r = super().tick()                          # the bridge's own sweeps, flat-time account sweep, reset detection
        try:
            with self.lock:
                self.hermes.pump()
                now = self.clock()
                e = nt._et(now)
                if e.weekday() < 5 and self.hermes.open_entries():
                    flat = self._flat_today(e)
                    mod = e.hour * 60 + e.minute
                    past = (nt._tday(mod) >= nt._tday(flat) or nt._tday(mod) < nt._tday(self.session_from)) if self.all_hours \
                        else (mod >= flat or mod < self.session_from)
                    if past and not any(x.get("closing") for x in self.hermes.open_entries()):
                        self._risk("flat time passed with a HERMES trade open: flattening")
                        self.hermes.flatten(None, "flat time")
        except Exception as ex:  # noqa: BLE001
            return {"ok": False, "error": f"HERMES tick: {ex.__class__.__name__}: {ex}"}
        return {**r, "hermes_open": len(self.hermes.open_entries()), "hermes_block": self.hermes.blocked()}

    def status(self) -> dict:
        s = super().status()
        s["exec"] = "hermes"
        s["hermes"] = {"open": [{k: e.get(k) for k in ("order_id", "state", "qty_filled", "px_actual", "stop", "target")}
                                for e in self.hermes.open_entries()],
                       "blocked": self.hermes.blocked(), "journal": self.hermes.journal.path}
        return s


def make(cfg: dict | None = None, **kw):
    """engine/nt_socket.make_adapter hook: a HermesAdapter only for a proven NinjaTrader Sim account, else None (caller keeps
    the file bridge)."""
    try:
        if nt.is_sim(nt.resolve_account(cfg or {})):
            return HermesAdapter(cfg, **kw)
    except Exception:  # noqa: BLE001
        return None
    return None
