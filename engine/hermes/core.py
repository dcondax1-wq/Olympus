"""HERMES executor: event-driven order lifecycle over NinjaTrader's ATI file interface (Sim only, OFF by default).

One Hermes instance = one NinjaTrader account (one lane). It never blocks: submit_bracket() reserves (journal, fsync) and
publishes the entry OIF atomically and returns; pump() reads NinjaTrader's outgoing\\ files and moves every order along
engine/hermes/states.TRANSITIONS, placing the stop + target the moment a fill (even a partial one) is reported. A caller
that wants to wait (HermesAdapter.send) waits on wait_change(), which wakes as soon as a file in outgoing\\ / incoming\\
changes instead of on a fixed sleep.

Ground truth is ONLY what NinjaTrader writes in outgoing\\ (<ORDER ID>.txt order states, *_Position.txt positions).
The disappearance of our incoming\\ file means "NinjaTrader read it" (consumed_at), never an acknowledgement or a fill.

No retry can create a duplicate position:
  * an entry is never re-sent by HERMES, ever. Its signal id is journaled as used BEFORE the file goes out; only proof
    that it never traded (we withdrew the unread file ourselves, or every report is REJECTED / CANCELLED with 0 filled)
    frees the signal for the bot's next poll;
  * a protective order is re-placed (new ids) only when the old one is proven dead and NinjaTrader's position file shows
    the position it protects;
  * anything we cannot prove becomes UNKNOWN, which blocks every new entry on the account until it is reconciled
    (position file FLAT and no live order of ours);
  * a position larger than our journal explains (a duplicate delivery, a hand trade) is flattened at once and blocks entries.
"""
from __future__ import annotations

import os
import secrets
import time

from .. import ninjatrader as nt
from . import states as S
from .journal import Journal

DEFAULTS = {
    "pickup_s": 4.0,          # our file still in incoming\ after this: withdrawn (deleted = proof it never ran)
    "ack_s": 10.0,            # consumed but no outgoing report after this: UNKNOWN
    "entry_fill_s": 45.0,     # a MARKET entry acknowledged but not filled after this: CANCEL the rest
    "protect_ack_s": 6.0,     # stop / target not acknowledged after this: flatten (never hold without proven protection)
    "oco_s": 5.0,             # one protective filled, its OCO partner still live after this: CANCEL it ourselves
    "mismatch_s": 2.0,        # position != what the journal explains for this long: act
    "flat_confirm_s": 6.0,    # a close not confirmed FLAT after this: close again (a CLOSEPOSITION on flat is harmless)
}


def _nonce(n=4) -> str:
    return "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(n))


def _sig(d: int) -> int:
    return 1 if d > 0 else -1


class Hermes:
    def __init__(self, folder: str, account: str, lane: str = "LIT", journal_path: str | None = None, clock=None,
                 cfg: dict | None = None, log=None, alert=None, fsync: bool = True, close_suffix: str = ""):
        self.folder = folder
        self.close_suffix = str(close_suffix or "")
        self.account = account
        self.lane = "".join(c for c in str(lane or "X") if c.isalnum())[:8] or "X"
        self.incoming = os.path.join(folder, "incoming")
        self.outgoing = os.path.join(folder, "outgoing")
        self.outbox = os.path.join(folder, "le_outbox")
        self.clock = clock or time.time
        self.cfg = {**DEFAULTS, **{k: float(v) for k, v in (cfg or {}).items() if k in DEFAULTS}}
        self._log_fn = log
        self._alert_fn = alert
        jp = journal_path or os.path.join(folder, "le_hermes", f"{self.lane}_{account}.jsonl")
        self.journal = Journal(jp, fsync=fsync)
        self._seq = 0
        self.foreign = None                  # {"instrument", "side", "qty"}: a position no record of ours explains
        self._mismatch_since: dict = {}
        self.events: list = []               # (t, order_id, text) most recent last; capped
        self.reconcile()

    # ------------------------------------------------------------------ small helpers
    def _log(self, text, kind="broker"):
        self.events = (self.events + [(self.clock(), kind, text)])[-300:]
        if self._log_fn:
            try:
                self._log_fn(kind, "HERMES " + text)
            except Exception:
                pass

    def _alert(self, text):
        self._log(text, "risk")
        if self._alert_fn:
            try:
                self._alert_fn(text)
            except Exception:
                pass

    @property
    def orders(self) -> dict:
        return self.journal.orders

    def _put(self, o: dict):
        o["updated"] = self.clock()
        self.journal.put(o)

    def _move(self, o: dict, dst: str, why: str = ""):
        """The only way a state changes: checked against TRANSITIONS, journaled (fsync) before anything else acts on it."""
        src = o["state"]
        if src == dst and dst not in (S.PARTIALLY_FILLED, S.PROTECTED):
            return
        try:
            S.check(src, dst)
        except S.IllegalTransition as e:
            self._err(o, f"illegal transition {e}; marked UNKNOWN")
            if src != S.UNKNOWN and S.UNKNOWN in S.TRANSITIONS.get(src, ()):
                dst = S.UNKNOWN
            else:
                self._put(o)
                return
        o["state"] = dst
        o.setdefault("history", []).append([round(self.clock(), 3), dst] + ([why] if why else []))
        o["history"] = o["history"][-40:]
        self._put(o)
        self._log(f"{o['order_id']} {o['role']} {src} -> {dst}" + (f" ({why})" if why else ""))

    def _err(self, o: dict, text: str):
        o.setdefault("errors", []).append([round(self.clock(), 3), str(text)[:300]])
        o["errors"] = o["errors"][-20:]
        self._log(f"{o['order_id']}: {text}", "error")

    def _children(self, entry: dict, roles=("stop", "target", "close")) -> list:
        return [o for o in self.orders.values() if o.get("parent") == entry["order_id"] and o.get("role") in roles]

    def _live_child(self, entry, role) -> dict | None:
        for o in self._children(entry, (role,)):
            if o["state"] in (S.RESERVED, S.SUBMITTED, S.ACKNOWLEDGED, S.PARTIALLY_FILLED, S.UNKNOWN):
                return o
        return None

    # ------------------------------------------------------------------ OIF out (atomic, unique)
    def _publish(self, o: dict, lines: list) -> bool:
        """RESERVED -> SUBMITTED. The complete file is written + fsynced in le_outbox\\ (same volume as incoming\\), then
        moved in with one call that never replaces an existing file. Any failure before the move = CANCELLED (the file never
        reached incoming\\); the temp copy is removed."""
        for ln in lines:
            bad = nt.validate_line(ln)
            if bad:
                self._err(o, f"invalid OIF line {ln!r}: {bad}")
                self._move(o, S.CANCELLED, "invalid line, never written")
                return False
        data = ("\r\n".join(lines) + "\r\n").encode("ascii")
        os.makedirs(self.outbox, exist_ok=True)
        tmp, dst = os.path.join(self.outbox, o["oif_file"]), os.path.join(self.incoming, o["oif_file"])
        try:
            if not os.path.isdir(self.incoming):
                raise OSError(f"incoming folder missing: {self.incoming}")
            with open(tmp, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            nt._publish(tmp, dst)
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            self._err(o, f"publish failed: {e.__class__.__name__}: {e}")
            self._move(o, S.CANCELLED, "never reached incoming")
            return False
        o["submitted_at"] = self.clock()
        o["oif_lines"] = list(lines)
        self._move(o, S.SUBMITTED)
        return True

    def _reserve(self, role, entry_like: dict, side, qty, order_type, px=None, parent=None, suffix="E", oco="", lines=None):
        self._seq += 1
        base = entry_like["base"]
        oid = base + suffix
        o = {"order_id": oid, "signal_id": entry_like["signal_id"], "strategy_id": entry_like.get("strategy_id", self.lane),
             "lane": self.lane, "account": self.account, "instrument": entry_like["instrument"],
             "contract": entry_like["instrument"], "role": role, "parent": parent, "base": base, "side": side,
             "order_type": order_type, "qty_intended": int(qty), "qty_filled": 0, "px_intended": px, "px_actual": None,
             "stop": entry_like.get("stop"), "target": entry_like.get("target"), "oco": oco,
             "oif_file": f"oif_le_hm_{self.lane}_{oid}_{int(self.clock() * 1000)}_{self._seq}.txt",
             "created": self.clock(), "state": S.INTENDED, "history": [[round(self.clock(), 3), S.INTENDED]], "errors": []}
        if oid in self.orders:                       # an id is used once, ever
            raise ValueError(f"order id {oid} already in the journal")
        self.orders[oid] = o
        o["reserved_at"] = self.clock()
        self._move(o, S.RESERVED)                    # fsynced BEFORE the file exists
        if lines is not None:
            self._publish(o, lines)
        return o

    # ------------------------------------------------------------------ outgoing in
    def _read_state(self, oid):
        path = os.path.join(self.outgoing, f"{oid}.txt")
        raw = nt._read_text(path)
        st = nt.parse_order_state(raw)
        if st is None:
            return None
        try:
            m = os.stat(path)
            st["mtime"], st["sig"] = m.st_mtime, [m.st_mtime_ns, m.st_size, raw]
        except OSError:
            st["mtime"], st["sig"] = None, None
        return st

    def positions(self) -> list:
        suffix = f"_{self.account.lower()}_position.txt"
        out = []
        try:
            names = os.listdir(self.outgoing)
        except OSError:
            return out
        for n in names:
            if not n.lower().endswith(suffix):
                continue
            inst = n[:-len(suffix)]
            if not inst or "_" in inst:
                continue
            pos = nt.parse_position(nt._read_text(os.path.join(self.outgoing, n)))
            if pos:
                out.append({"instrument": inst, **pos})
        return out

    def position_for(self, instrument):
        for p in self.positions():
            if nt.same_instrument(p["instrument"], instrument):
                return p
        return None

    def _signed(self, p) -> int | None:
        if p is None:
            return None
        return 0 if p["side"] == "FLAT" else (p["qty"] if p["side"] == "LONG" else -p["qty"])

    # ------------------------------------------------------------------ entries
    def blocked(self) -> str | None:
        """Why a new entry must not go out now (None = free)."""
        unk = [o for o in self.orders.values() if o["state"] == S.UNKNOWN]
        if unk:
            return f"order {unk[0]['order_id']} ({unk[0]['role']}) is UNKNOWN: reconcile first (NinjaTrader Orders + Positions)"
        if self.foreign:
            return (f"NinjaTrader shows {self.foreign['side']} {self.foreign['qty']} {self.foreign['instrument']} that no order "
                    "of HERMES explains")
        live = [o for o in self.orders.values() if o["role"] == "entry" and o["state"] in S.OPEN]
        if live:
            return f"the entry {live[0]['order_id']} is still open ({live[0]['state']})"
        return None

    def submit_bracket(self, intent: dict) -> dict:
        """intent: {"signal_id", "strategy_id", "instrument", "side": BUY|SELL, "qty", "stop", "target", "ref" (model price),
        "entry_t"}. Non-blocking: returns once the entry file is in incoming\\ (or refused). Never raises."""
        try:
            sid = str(intent.get("signal_id") or "")
            if not sid:
                return {"ok": False, "error": "REFUSED: no signal id"}
            if self.journal.signal_used(sid):
                return {"ok": False, "error": f"REFUSED: signal {sid} already sent on {self.account} (one entry per signal)",
                        "duplicate": True}
            why = self.blocked()
            if why:
                return {"ok": False, "error": "REFUSED: " + why}
            side = str(intent.get("side") or "").upper()
            if side not in ("BUY", "SELL"):
                return {"ok": False, "error": f"REFUSED: side {side!r}"}
            qty = int(intent.get("qty") or 0)
            if qty < 1:
                return {"ok": False, "error": "REFUSED: qty < 1"}
            d = 1 if side == "BUY" else -1
            stop, target = nt._tick(float(intent["stop"])), nt._tick(float(intent["target"]))
            if (target - stop) * d <= 0:
                return {"ok": False, "error": "REFUSED: target is not beyond the stop"}
            inst = str(intent["instrument"])
            p = self.position_for(inst)
            if p and p["side"] != "FLAT":
                return {"ok": False, "error": f"REFUSED: NinjaTrader shows {p['side']} {p['qty']} {inst}: not adding to it"}
            et = int(intent.get("entry_t") or self.clock())
            like = {"base": f"LE{et}H{self.lane[:4]}{_nonce()}", "signal_id": sid, "strategy_id": intent.get("strategy_id") or self.lane,
                    "instrument": inst, "stop": stop, "target": target}
            self.journal.use_signal(sid, self.clock())          # BEFORE the file: a crash after it can never re-send this signal
            o = self._reserve("entry", like, side, qty, "MARKET", px=intent.get("ref"), suffix="E")
            o.update(dir=d, entry_t=et, gen=0, protect_qty=0, decision_t=intent.get("decision_t"),
                     quote_at_send=intent.get("quote_at_send"))
            self._put(o)
            ok = self._publish(o, [nt.place_line(self.account, inst, side, qty, "MARKET", order_id=o["order_id"])])
            if not ok:
                self.journal.free_signal(sid, self.clock())     # never reached incoming: proven not traded
                return {"ok": False, "error": "entry not delivered: " + (o["errors"][-1][1] if o["errors"] else "?"),
                        "order_id": o["order_id"]}
            return {"ok": True, "order_id": o["order_id"], "state": o["state"], "oif": o["oif_file"]}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": f"HERMES submit: {e.__class__.__name__}: {e}"}

    # ------------------------------------------------------------------ protection
    def _protect(self, e: dict):
        """Place / resize the OCO stop + target to the entry's filled quantity (only when NinjaTrader's position shows it)."""
        q = int(e["qty_filled"])
        if q <= 0:
            return
        stop_o, tgt_o = self._live_child(e, "stop"), self._live_child(e, "target")
        if stop_o and tgt_o:
            if int(e.get("protect_qty") or 0) != q and stop_o["state"] == S.ACKNOWLEDGED and tgt_o["state"] == S.ACKNOWLEDGED:
                self._change(stop_o, qty=q)
                self._change(tgt_o, qty=q)
                e["protect_qty"] = q
                self._put(e)
            return
        if stop_o or tgt_o:
            return                                   # one leg live, the other dead: handled by _check_protection
        pos = self._signed(self.position_for(e["instrument"]))
        if pos is None or pos * e["dir"] <= 0:
            self._err(e, "fill reported but NinjaTrader's position file does not show it yet: protection waits")
            return
        e["gen"] = int(e.get("gen") or 0) + 1
        g = e["gen"]
        opp = "SELL" if e["side"] == "BUY" else "BUY"
        oco = f"{e['base']}O{g}"
        like = {**e}
        so = self._reserve("stop", like, opp, q, "STOPMARKET", px=e["stop"], parent=e["order_id"], suffix=f"S{g}", oco=oco)
        to = self._reserve("target", like, opp, q, "LIMIT", px=e["target"], parent=e["order_id"], suffix=f"T{g}", oco=oco)
        lines = [nt.place_line(self.account, e["instrument"], opp, q, "STOPMARKET", stop=e["stop"], oco=oco, order_id=so["order_id"]),
                 nt.place_line(self.account, e["instrument"], opp, q, "LIMIT", limit=e["target"], oco=oco, order_id=to["order_id"])]
        # one file for both legs (NinjaTrader reads the OCO pair together); the target record carries the same file name
        to["oif_file"] = so["oif_file"]
        if self._publish(so, lines):
            to["submitted_at"] = so["submitted_at"]
            to["oif_lines"] = list(lines)
            self._move(to, S.SUBMITTED, "same file as the stop")
        else:
            self._move(to, S.CANCELLED, "the stop's file failed")
            self._alert(f"{e['instrument']} filled {q} but the stop/target file could not be written: flattening")
            self.flatten(e["order_id"], "protection not delivered")
            return
        e["protect_qty"] = q
        e["protect_sent_at"] = self.clock()
        self._put(e)

    def _change(self, o, qty=0, stop=0.0, limit=0.0):
        """CHANGE of a live protective order (journaled first, then the file). The outcome is read from outgoing."""
        lines = [nt.change_line(o["order_id"], qty=qty, limit=limit, stop=stop)]
        self._seq += 1
        name = f"oif_le_hm_{self.lane}_{o['order_id']}_C{int(self.clock() * 1000)}_{self._seq}.txt"
        st0 = self._read_state(o["order_id"])
        o["pending_change"] = {"qty": qty, "stop": stop, "limit": limit, "t": self.clock(), "file": name,
                               "sig0": st0.get("sig") if st0 else None}
        self._put(o)
        tmp, dst = os.path.join(self.outbox, name), os.path.join(self.incoming, name)
        try:
            os.makedirs(self.outbox, exist_ok=True)
            with open(tmp, "wb") as fh:
                fh.write(("\r\n".join(lines) + "\r\n").encode("ascii"))
                fh.flush()
                os.fsync(fh.fileno())
            nt._publish(tmp, dst)
            return True
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            o.pop("pending_change", None)
            self._err(o, f"CHANGE not delivered: {e}")
            self._put(o)
            return False

    def _plain(self, lines, label) -> str | None:
        """A CANCEL / CLOSEPOSITION file (no order record of its own beyond the caller's). Returns the file name or None."""
        self._seq += 1
        name = f"oif_le_hm_{self.lane}_{label}_{int(self.clock() * 1000)}_{self._seq}.txt"
        tmp, dst = os.path.join(self.outbox, name), os.path.join(self.incoming, name)
        try:
            os.makedirs(self.outbox, exist_ok=True)
            with open(tmp, "wb") as fh:
                fh.write(("\r\n".join(lines) + "\r\n").encode("ascii"))
                fh.flush()
                os.fsync(fh.fileno())
            nt._publish(tmp, dst)
            self._log(f"{label}: " + " | ".join(lines))
            return name
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            self._log(f"{label} not delivered: {e}", "error")
            return None

    def modify_stop(self, entry_id: str, new_stop: float) -> dict:
        e = self.orders.get(entry_id)
        if not e or e["role"] != "entry" or e["state"] not in (S.PROTECTED, S.PARTIALLY_FILLED):
            return {"ok": False, "error": f"no protected entry {entry_id}"}
        so = self._live_child(e, "stop")
        if not so or so["state"] != S.ACKNOWLEDGED:
            return {"ok": False, "error": "no acknowledged stop to change"}
        px = nt._tick(float(new_stop))
        if (e["target"] - px) * e["dir"] <= 0:
            return {"ok": False, "error": "REFUSED: new stop is not on the stop side of the target"}
        if not self._change(so, stop=px):
            return {"ok": False, "error": "CHANGE not delivered"}
        e["stop_req"] = px
        self._put(e)
        return {"ok": True, "pending": True, "stop": px}

    def modify_target(self, entry_id: str, new_target: float) -> dict:
        e = self.orders.get(entry_id)
        if not e or e["role"] != "entry" or e["state"] not in (S.PROTECTED, S.PARTIALLY_FILLED):
            return {"ok": False, "error": f"no protected entry {entry_id}"}
        to = self._live_child(e, "target")
        if not to or to["state"] != S.ACKNOWLEDGED:
            return {"ok": False, "error": "no acknowledged target to change"}
        px = nt._tick(float(new_target))
        if (px - e["stop"]) * e["dir"] <= 0:
            return {"ok": False, "error": "REFUSED: new target is not beyond the stop"}
        if not self._change(to, limit=px):
            return {"ok": False, "error": "CHANGE not delivered"}
        e["target_req"] = px
        self._put(e)
        return {"ok": True, "pending": True, "target": px}

    def flatten(self, entry_id: str | None = None, why: str = "exit") -> dict:
        """CLOSEPOSITION for the entry's instrument + CANCEL of every live protective order of it. Confirmed by pump() only when
        NinjaTrader's position file says FLAT; re-sent after flat_confirm_s if not."""
        ents = [self.orders[entry_id]] if entry_id in self.orders else \
            [o for o in self.orders.values() if o["role"] == "entry" and o["state"] in S.OPEN]
        if not ents and self.foreign:
            name = self._plain([nt.close_line(self.account, self.foreign["instrument"] + self.close_suffix)], "CLOSE_FOREIGN")
            return {"ok": bool(name), "foreign": True}
        done = []
        for e in ents:
            # CLOSEPOSITION only: NinjaTrader cancels the account's working orders on that instrument itself (help guide), and
            # the stop / target are cancelled by us only once the position file says FLAT (_close_entry), so a close that
            # fails never leaves the position without its stop (the file bridge's kill rule, engine/ninjatrader._kill_account)
            lines = [nt.close_line(self.account, e["instrument"] + self.close_suffix)]
            if e["state"] in (S.SUBMITTED, S.ACKNOWLEDGED, S.PARTIALLY_FILLED):
                lines.append(nt.cancel_line(e["order_id"]))    # the rest of a partially filled entry never fills later
            n = sum(1 for c in self._children(e, ("close",)))
            co = self._reserve("close", {**e}, "CLOSE", 0, "CLOSEPOSITION", parent=e["order_id"], suffix=f"X{n + 1}")
            co["why"] = why
            ok = self._publish(co, lines)
            e["closing"] = {"t": self.clock(), "why": why}
            self._put(e)
            done.append({"entry": e["order_id"], "ok": ok})
        return {"ok": all(x["ok"] for x in done), "closes": done}

    def cancel(self, order_id: str) -> dict:
        o = self.orders.get(order_id)
        if not o or o["state"] not in (S.SUBMITTED, S.ACKNOWLEDGED, S.PARTIALLY_FILLED, S.UNKNOWN):
            return {"ok": False, "error": f"{order_id} is not live"}
        name = self._plain([nt.cancel_line(order_id)], f"CANCEL_{order_id}")
        if name:
            o["cancel_sent_at"] = self.clock()
            self._put(o)
        return {"ok": bool(name)}

    # ------------------------------------------------------------------ the pump
    def pump(self, now: float | None = None) -> dict:
        """Read outgoing\\ and move every open order. Cheap (one listdir + small reads). Never raises."""
        now = self.clock() if now is None else now
        try:
            for o in sorted(self.orders.values(), key=lambda x: x.get("created") or 0):
                if o["state"] in S.TERMINAL or o["role"] == "close":
                    continue
                self._pump_order(o, now)
            for e in [o for o in self.orders.values() if o["role"] == "entry" and o["state"] not in S.TERMINAL]:
                self._pump_entry(e, now)
            for c in [o for o in self.orders.values() if o["role"] == "close" and o["state"] not in S.TERMINAL]:
                self._pump_close(c, now)
            self._check_positions(now)
            return {"ok": True}
        except Exception as e:  # noqa: BLE001
            self._log(f"pump failed: {e.__class__.__name__}: {e}", "error")
            return {"ok": False, "error": str(e)}

    def _consumed(self, o) -> bool:
        if o.get("consumed_at"):
            return True
        if not os.path.exists(os.path.join(self.incoming, o["oif_file"])):
            o["consumed_at"] = self.clock()          # NinjaTrader read the file. NOT an ack, NOT a fill
            self._put(o)
            return True
        return False

    def _pump_order(self, o, now):
        st = self._read_state(o["order_id"])
        if st is not None:
            o["nt_state"] = st["state"]
            dst = S.from_nt(st["state"], st["filled"], o["qty_intended"])
            if st["filled"] > int(o["qty_filled"] or 0):
                o["qty_filled"] = min(int(st["filled"]), int(o["qty_intended"]))
                o["px_actual"] = st["avg"]
                o.setdefault("fill_at", now)
                if st["filled"] > o["qty_intended"]:
                    self._err(o, f"NinjaTrader reports {st['filled']} filled of {o['qty_intended']} (overfill)")
            if not o.get("ack_at"):
                o["ack_at"] = now
            pc = o.get("pending_change")
            if pc and st.get("sig") is not None and st["sig"] != pc.get("sig0"):
                # NinjaTrader rewrote the report after our CHANGE (its outgoing file has no price: a live state after it = taken)
                if dst in (S.ACKNOWLEDGED, S.PARTIALLY_FILLED, S.FILLED):
                    o["pending_change"] = None
                    for k, f in (("qty", "qty_intended"), ("stop", "px_intended"), ("limit", "px_intended")):
                        if pc.get(k):
                            o[f] = pc[k]
                    if pc.get("stop"):
                        o["stop"] = pc["stop"]
                    if pc.get("limit"):
                        o["target"] = pc["limit"]
            if dst and dst != o["state"]:
                if o["state"] in (S.PROTECTED,):
                    pass
                elif o["state"] == S.FILLED and dst == S.FILLED:
                    pass
                else:
                    self._move(o, dst, f"NinjaTrader {st['state']} {st['filled']}/{o['qty_intended']}")
                    if o["role"] == "entry" and o["state"] in (S.REJECTED, S.CANCELLED) and int(o["qty_filled"] or 0) == 0:
                        self.journal.free_signal(o["signal_id"], now)     # NinjaTrader says: dead, nothing filled
                        if o["state"] == S.REJECTED:
                            self._alert(f"entry {o['order_id']} REJECTED by NinjaTrader / the broker (nothing traded)")
            elif dst == S.PARTIALLY_FILLED and o["state"] == S.PARTIALLY_FILLED:
                self._put(o)
            if o["state"] in (S.CANCELLED, S.REJECTED) and o.get("pending_change"):
                self._err(o, f"died with a CHANGE pending ({o['pending_change']})")
                o["pending_change"] = None
                self._put(o)
            elif pc and o.get("pending_change") and now - float(pc["t"]) > self.cfg["ack_s"]:
                o["pending_change"] = None
                self._err(o, "CHANGE not confirmed by NinjaTrader: the order keeps its old price / qty")
                self._alert(f"{o['role']} {o['order_id']}: CHANGE not confirmed within {self.cfg['ack_s']:.0f}s; the old one still "
                            "works. Check NinjaTrader's Orders tab.")
            return
        # no report (yet)
        if o["state"] == S.SUBMITTED:
            if not self._consumed(o):
                if now - float(o["submitted_at"]) > self.cfg["pickup_s"]:
                    try:
                        os.remove(os.path.join(self.incoming, o["oif_file"]))
                        self._move(o, S.CANCELLED, f"not read within {self.cfg['pickup_s']:.0f}s: withdrawn unread")
                        self._withdrawn_siblings(o)
                    except OSError:
                        o["consumed_at"] = now       # NinjaTrader took it at the last moment
                        self._put(o)
            elif now - float(o["consumed_at"]) > self.cfg["ack_s"]:
                self._move(o, S.UNKNOWN, f"read by NinjaTrader but no report within {self.cfg['ack_s']:.0f}s")
                self._alert(f"{o['role']} {o['order_id']} on {self.account}: NinjaTrader read it but never reported it. New entries "
                            "blocked until reconciled. Check NinjaTrader Orders + Positions.")
        elif o["state"] in (S.ACKNOWLEDGED, S.PARTIALLY_FILLED, S.FILLED, S.PROTECTED) and o.get("ack_at"):
            # the report file vanished: NinjaTrader restarted (it wipes outgoing\). Never read as flat / dead
            if not o.get("report_lost_at"):
                o["report_lost_at"] = now
                self._put(o)
            elif now - float(o["report_lost_at"]) > self.cfg["ack_s"]:
                self._move(o, S.UNKNOWN, "NinjaTrader's report file disappeared (NinjaTrader restart?)")

    def _withdrawn_siblings(self, o):
        """A protective file withdrawn unread: its partner in the same file never ran either."""
        for x in self.orders.values():
            if x is not o and x.get("oif_file") == o["oif_file"] and x["state"] == S.SUBMITTED:
                self._move(x, S.CANCELLED, "same file withdrawn unread")
        if o["role"] == "entry":
            self.journal.free_signal(o["signal_id"], self.clock())

    def _pump_entry(self, e, now):
        st = e["state"]
        if st == S.ACKNOWLEDGED and e.get("ack_at") and now - float(e["ack_at"]) > self.cfg["entry_fill_s"] \
                and not e.get("cancel_sent_at"):
            self.cancel(e["order_id"])
        if st in (S.REJECTED, S.CANCELLED):
            if int(e["qty_filled"] or 0) == 0:
                self.journal.free_signal(e["signal_id"], now)   # proven never traded
            return
        if st == S.UNKNOWN:
            self._resolve_unknown(e, now)
            return
        if st in (S.PARTIALLY_FILLED, S.FILLED, S.PROTECTED) and not e.get("closing"):
            self._protect(e)
            self._check_protection(e, now)
        if e.get("closing"):
            for c in self._children(e, ("stop", "target")):
                if c["state"] == S.SUBMITTED and c.get("consumed_at") is None:
                    self._consumed(c)

    def _resolve_unknown(self, e, now):
        """An UNKNOWN entry is closed out only on proof: NinjaTrader's position file for its instrument EXISTS and says FLAT
        and no order of it is live. A missing file proves nothing (a NinjaTrader restart wipes outgoing\\). Its signal stays
        used: an entry that may have traded is never sent again."""
        p = self.position_for(e["instrument"])
        if p is None or p["side"] != "FLAT":
            return
        live = [c for c in self._children(e, ("stop", "target")) if c["state"] in (S.SUBMITTED, S.ACKNOWLEDGED, S.PARTIALLY_FILLED)]
        if live:
            for c in live:
                if not c.get("cancel_sent_at"):
                    self.cancel(c["order_id"])
            return
        for c in self._children(e, ("stop", "target")):
            if c["state"] in (S.UNKNOWN, S.FILLED):
                self._move(c, S.RECONCILED, "position FLAT")
        self._move(e, S.RECONCILED, "position file FLAT, nothing live")

    def confirm_flat(self, who: str = "owner") -> int:
        """The owner checked NinjaTrader (account flat, no working orders) after a restart that wiped outgoing\\: every UNKNOWN
        order is closed out. Returns how many."""
        n = 0
        for o in list(self.orders.values()):
            if o["state"] == S.UNKNOWN:
                self._move(o, S.RECONCILED, f"confirmed flat by {who}")
                n += 1
        self.foreign = None
        return n

    def _check_protection(self, e, now):
        stop_o, tgt_o = self._live_child(e, "stop"), self._live_child(e, "target")
        kids = self._children(e, ("stop", "target"))
        filled_exit = sum(int(c["qty_filled"] or 0) for c in kids)
        # a protective leg filled: OCO partner must die; when the position is flat the trade is over
        if filled_exit > 0:
            for c in kids:
                if c["state"] in (S.ACKNOWLEDGED, S.SUBMITTED) and int(c["qty_filled"] or 0) == 0:
                    partner_done = any(k["state"] == S.FILLED for k in kids if k is not c and k.get("oco") == c.get("oco"))
                    if partner_done:
                        c.setdefault("oco_wait_since", now)
                        if now - float(c["oco_wait_since"]) > self.cfg["oco_s"] and not c.get("cancel_sent_at"):
                            self._err(c, "OCO partner filled but this leg is still live: cancelling it")
                            self.cancel(c["order_id"])
            if self._signed(self.position_for(e["instrument"])) == 0 and filled_exit >= int(e["qty_filled"] or 0):
                self._close_entry(e, now)
            return
        if stop_o and tgt_o:
            if stop_o["state"] == S.ACKNOWLEDGED and tgt_o["state"] == S.ACKNOWLEDGED and int(e.get("protect_qty") or 0) >= int(e["qty_filled"]) \
                    and not stop_o.get("pending_change") and not tgt_o.get("pending_change"):
                if e["state"] == S.FILLED or (e["state"] == S.PARTIALLY_FILLED and e.get("nt_state") in ("FILLED", "CANCELLED", "CANCELED")):
                    if e["state"] == S.PARTIALLY_FILLED:
                        e["qty_intended_final"] = e["qty_filled"]
                    self._move(e, S.PROTECTED)
                    e.setdefault("protected_at", now)
                    self._put(e)
            elif e.get("protect_sent_at") and now - float(e["protect_sent_at"]) > self.cfg["protect_ack_s"]:
                self._alert(f"stop/target of {e['order_id']} not acknowledged within {self.cfg['protect_ack_s']:.0f}s: flattening")
                self.flatten(e["order_id"], "protection not acknowledged")
            return
        if e.get("protect_qty"):
            dead = [c for c in kids if c["state"] in (S.REJECTED, S.CANCELLED)]
            if dead:
                if e["state"] == S.PROTECTED:
                    self._move(e, S.FILLED, "a protective leg died")
                what = ", ".join(f"{c['role']} {c['state']}" for c in dead)
                live = stop_o or tgt_o
                if live is not None and live["role"] == "stop":
                    # the target died (a failed target CHANGE, a cancel by hand); the stop still protects: keep it, say so
                    if not e.get("target_missing_told"):
                        e["target_missing_told"] = now
                        self._put(e)
                        self._alert(f"{what} for {e['instrument']}: the stop still protects the position; no target now")
                    return
                self._alert(f"{what} for {e['instrument']}: flattening at once (never hold without a stop)")
                self.flatten(e["order_id"], f"{what}")

    def _pump_close(self, c, now):
        if c["state"] == S.SUBMITTED:
            self._consumed(c)
        e = self.orders.get(c.get("parent"))
        pos = self._signed(self.position_for(c["instrument"]))
        if pos == 0:
            if c["state"] == S.SUBMITTED:
                self._move(c, S.FILLED, "NinjaTrader shows FLAT")
            if c["state"] == S.FILLED:
                self._move(c, S.RECONCILED)
            if e is not None:
                self._close_entry(e, now)
            return
        if c["state"] == S.SUBMITTED and now - float(c["submitted_at"]) > self.cfg["flat_confirm_s"] and not c.get("resent"):
            c["resent"] = now
            self._put(c)
            self._alert(f"{c['instrument']} not FLAT {self.cfg['flat_confirm_s']:.0f}s after CLOSEPOSITION: closing again")
            self._plain([nt.close_line(self.account, c["instrument"] + self.close_suffix)], "CLOSE_AGAIN")

    def _close_entry(self, e, now):
        """The position is FLAT: the entry and its children are over. Live protectives are cancelled first."""
        for c in self._children(e, ("stop", "target")):
            if c["state"] in (S.ACKNOWLEDGED, S.SUBMITTED, S.PARTIALLY_FILLED) and not c.get("cancel_sent_at"):
                self.cancel(c["order_id"])
            if c["state"] == S.FILLED:
                self._move(c, S.RECONCILED)
            if c["state"] == S.UNKNOWN:
                self._move(c, S.RECONCILED, "position FLAT")
        if e["state"] in (S.FILLED, S.PROTECTED, S.PARTIALLY_FILLED, S.UNKNOWN):
            self._move(e, S.RECONCILED, "position FLAT")

    def _expected(self, inst) -> int:
        n = 0
        for o in self.orders.values():
            if not nt.same_instrument(o["instrument"], inst) and o["instrument"] != inst:
                continue
            if o["state"] in (S.RECONCILED,) or o["role"] == "close":
                continue
            q = int(o["qty_filled"] or 0)
            if o["role"] == "entry":
                n += q * (1 if o["side"] == "BUY" else -1)
            else:
                n += q * (1 if o["side"] == "BUY" else -1)
        return n

    def _check_positions(self, now):
        insts = {o["instrument"] for o in self.orders.values() if o["state"] not in (S.RECONCILED, S.CANCELLED, S.REJECTED)}
        for p in self.positions():
            pos = self._signed(p)
            mine = [i for i in insts if nt.same_instrument(p["instrument"], i)]
            if not mine:
                if pos and not self.foreign:
                    self.foreign = {"instrument": p["instrument"], "side": p["side"], "qty": p["qty"], "t": now}
                    self._alert(f"NinjaTrader shows {p['side']} {p['qty']} {p['instrument']} on {self.account} that no HERMES "
                                "order explains (hand trade?): new entries blocked until it is flat")
                elif pos == 0 and self.foreign and nt.same_instrument(p["instrument"], self.foreign["instrument"]):
                    self._log(f"foreign position {self.foreign['instrument']} is flat again")
                    self.foreign = None
                continue
            inst = mine[0]
            exp = self._expected(inst)
            closing = any(o["role"] == "close" and o["state"] == S.SUBMITTED and nt.same_instrument(o["instrument"], inst)
                          for o in self.orders.values())
            if pos == 0 or closing:
                self._mismatch_since.pop(inst, None)
                continue
            if abs(pos) > abs(exp) or (exp and pos * exp < 0):
                t0 = self._mismatch_since.setdefault(inst, now)
                if now - t0 >= self.cfg["mismatch_s"]:
                    self._mismatch_since.pop(inst, None)
                    self._alert(f"NinjaTrader shows {pos:+d} {inst} but HERMES's orders explain {exp:+d} (duplicate fill?): "
                                "flattening the whole position")
                    ents = [o for o in self.orders.values() if o["role"] == "entry" and o["state"] in S.OPEN
                            and nt.same_instrument(o["instrument"], inst)]
                    if ents:
                        for e in ents:
                            self._err(e, f"position {pos:+d} vs expected {exp:+d}: flattened")
                            self.flatten(e["order_id"], "position larger than our orders")
                    else:
                        self._plain([nt.close_line(self.account, inst + self.close_suffix)], "CLOSE_MISMATCH")
            else:
                self._mismatch_since.pop(inst, None)

    # ------------------------------------------------------------------ restart
    def reconcile(self):
        """At start: every journaled order still open is checked against the files. RESERVED orders are resolved (withdrawn
        unread, adopted from outgoing, or UNKNOWN); the rest continue under pump() with their journaled timestamps."""
        now = self.clock()
        for o in list(self.orders.values()):
            if o["state"] == S.INTENDED:
                self._move(o, S.CANCELLED, "restart: never reserved")
            elif o["state"] == S.RESERVED:
                inc = os.path.join(self.incoming, o["oif_file"])
                tmp = os.path.join(self.outbox, o["oif_file"])
                st = self._read_state(o["order_id"])
                if os.path.exists(inc):
                    try:
                        os.remove(inc)
                        self._move(o, S.CANCELLED, "restart: published but unread, withdrawn")
                        if o["role"] == "entry":
                            self.journal.free_signal(o["signal_id"], now)
                        continue
                    except OSError:
                        pass
                if st is not None:
                    o["submitted_at"] = o.get("reserved_at") or now
                    o["consumed_at"] = now
                    self._move(o, S.SUBMITTED, "restart: NinjaTrader has a report")
                elif os.path.exists(tmp) and os.name == "nt":
                    os.remove(tmp)             # Windows rename is atomic: the temp copy still there = never published
                    self._move(o, S.CANCELLED, "restart: never published")
                    if o["role"] == "entry":
                        self.journal.free_signal(o["signal_id"], now)
                else:
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                    self._move(o, S.UNKNOWN, "restart: cannot prove whether the file reached NinjaTrader")
        self.pump(now)

    # ------------------------------------------------------------------ waiting (event-driven)
    def _signature(self):
        sig = []
        for d in (self.outgoing, self.incoming):
            try:
                with os.scandir(d) as it:
                    for de in it:
                        try:
                            s = de.stat()
                            sig.append((d[-3:], de.name, s.st_mtime_ns, s.st_size))
                        except OSError:
                            continue
            except OSError:
                continue
        return tuple(sorted(sig))

    def wait_change(self, timeout: float, sleep=None, step: float = 0.01) -> bool:
        """Block until a file in outgoing\\ or incoming\\ changes (True) or `timeout` s pass (False). Wakes within ~10 ms of
        NinjaTrader's write instead of a fixed wait."""
        sleep = sleep or time.sleep
        s0 = self._signature()
        n = max(1, int(timeout / step))
        for _ in range(n):
            sleep(step)
            if self._signature() != s0:
                return True
        return False

    # ------------------------------------------------------------------ views
    def entry_view(self, entry_id) -> dict:
        e = self.orders.get(entry_id)
        if not e:
            return {}
        kids = self._children(e)
        return {"entry": e, "children": kids}

    def fill_row(self, entry_id) -> dict:
        """One entry's timing / fill row under the field names engine/datapipe (fills.jsonl.gz) and the chronos lane join on
        (lead's list 2026-12-15): unix SECONDS like datapipe (chronos's waterfall uses ms: x1000 there). None = not known.
        exch_fill_t: NinjaTrader's ATI files carry no exchange time, so always None here (needs LE_Bridge / Tradovate)."""
        e = self.orders.get(entry_id)
        if not e or e.get("role") != "entry":
            return {}
        kids = self._children(e, ("stop", "target", "close"))
        ex = [c for c in kids if c["role"] in ("stop", "target") and int(c.get("qty_filled") or 0) > 0]
        cl = [c for c in kids if c["role"] == "close"]
        rej = [x[1] for x in (e.get("errors") or [])] if e["state"] == S.REJECTED else []
        return {"entry_t": e.get("entry_t"), "signal_t": e.get("entry_t"), "decision_t": e.get("decision_t"),
                "signal_id": e["signal_id"], "order_id": e["order_id"], "strategy_id": e.get("strategy_id"),
                "lane": e["lane"], "account": e["account"], "instrument": e["instrument"], "side": e["side"],
                "qty": e["qty_intended"], "filled_qty": int(e.get("qty_filled") or 0), "model_px": e.get("px_intended"),
                "fill_px": e.get("px_actual"), "stop_px": e.get("stop"), "target_px": e.get("target"),
                "quote_at_send": e.get("quote_at_send"), "send_t": e.get("submitted_at"), "consumed_t": e.get("consumed_at"),
                "ack_t": e.get("ack_at"), "fill_t": e.get("fill_at"), "exch_fill_t": None,
                "protect_t": e.get("protected_at"), "state": e["state"],
                "reject_reason": ("; ".join(rej) or e.get("nt_state")) if e["state"] == S.REJECTED else None,
                "exit_order": ex[0]["role"] if ex else ("CLOSEPOSITION" if cl else None),
                "exit_send_t": (cl[0].get("submitted_at") if cl else None),
                "exit_fill_px": ex[0].get("px_actual") if ex else None, "exit_fill_t": ex[0].get("fill_at") if ex else None,
                "exit_filled": sum(int(c.get("qty_filled") or 0) for c in ex),
                "commission_usd": None, "acct_pnl_usd": None, "exec": "hermes"}

    def open_entries(self) -> list:
        return [o for o in self.orders.values() if o["role"] == "entry" and o["state"] in S.OPEN]
