"""Live execution, designed and OFF. There is no order transport in this repo: `Executor()` refuses every order. Tests use a fake exchange.

Five switches must all be on before a ticket could leave: a transport object, live=true in the caller's own config, KALSHILAB_LIVE=1 in the environment,
the session phrase typed by the owner, and a separate approval for each ticket. Then every guard below is checked again at send time.
"""
from __future__ import annotations

import hashlib
import json
import os
import time

from . import config, risk
from .scanner import legs_of

PHRASE = "I ACCEPT REAL MONEY RISK"
MAX_BOOK_AGE_S = 5
MAX_ERRORS = 3
OPEN = ("sending", "unknown", "resting")


class Refused(Exception):
    pass


class Executor:
    def __init__(self, cfg=None, transport=None, folder=None, env=None, wall=time.time):
        self.cfg, self.tx, self.wall = cfg or config.load(), transport, wall
        self.env = os.environ if env is None else env
        self.dir = folder or os.path.join(config.STORE_DIR, "execution")
        self.log_path, self.stop_path = os.path.join(self.dir, "audit.jsonl"), os.path.join(self.dir, "STOP")
        self.phrase_ok, self.approved, self.errors = False, set(), 0
        self.orders = {}                                    # rebuilt from the audit log, so a restart cannot repeat an order
        if os.path.exists(self.log_path):
            with open(self.log_path, encoding="utf-8") as fh:
                for r in map(json.loads, filter(str.strip, fh)):
                    if r.get("coid"):
                        self.orders.setdefault(r["coid"], {}).update(r)

    def audit(self, what, **d):
        os.makedirs(self.dir, exist_ok=True)
        row = {"at": self.wall(), "what": what, **d}
        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        if d.get("coid"):
            self.orders.setdefault(d["coid"], {}).update(row)
        return row

    # ------------------------------------------------------------ switches
    def why_off(self):
        if os.path.exists(self.stop_path):
            return "emergency stop is on"
        if self.tx is None:
            return "no order transport: this build cannot reach the exchange"
        if self.cfg.get("live") is not True:
            return "live is not turned on in the config"
        if self.env.get("KALSHILAB_LIVE") != "1":
            return "KALSHILAB_LIVE is not set"
        if not self.phrase_ok:
            return "the owner has not typed the phrase in this session"
        return None

    def authorize(self, typed):
        self.phrase_ok = typed == PHRASE
        self.audit("authorize", ok=self.phrase_ok)
        return self.phrase_ok

    def stop(self, why="pressed"):
        """Works in every state. Blocks new orders first, then cancels what is resting."""
        os.makedirs(self.dir, exist_ok=True)
        with open(self.stop_path, "w", encoding="utf-8") as fh:
            fh.write(why)
        self.audit("stop", why=why)
        for coid, o in list(self.orders.items()):
            if self.tx is not None and o.get("state") in OPEN:
                try:
                    self.tx.cancel(coid)
                    self.audit("cancel", coid=coid)
                except Exception as e:  # noqa: BLE001  keep cancelling the others
                    self.audit("cancel_failed", coid=coid, error=str(e))

    # ------------------------------------------------------------ one order
    def ticket(self, sig, count):
        """Turn a single-contract signal into an order ticket. The id depends only on signal + day, so the same idea cannot be sent twice."""
        if len(legs_of(sig)) != 1 or sig["side"].upper() not in ("YES", "NO"):
            raise Refused("sets are paper only: no safe way to fill every leg at once")
        day = time.strftime("%Y%m%d", time.gmtime(self.wall()))
        coid = "kl-" + hashlib.sha256(f"{sig['id']}|{day}".encode()).hexdigest()[:24]
        yes = sig["side"].upper() == "YES"
        price = sig["maxPrice"]
        # V2 orders quote the YES price on one book: buying NO at p is selling YES at 1 - p
        body = {"ticker": sig["ticker"], "client_order_id": coid, "side": "bid" if yes else "ask", "count": f"{int(count)}.00",
                "price": f"{price if yes else 1 - price:.4f}", "time_in_force": "immediate_or_cancel", "self_trade_prevention_type": "taker_at_cross"}
        return {"coid": coid, "sig": sig, "count": int(count), "body": body}

    def approve(self, coid):
        self.approved.add(coid)
        self.audit("approve", coid=coid)

    def check(self, t, book, pf):
        """The reason this ticket may not go, or None."""
        s, side = t["sig"], t["sig"]["side"]
        off = self.why_off()
        if off:
            return off
        if any(o.get("state") == "unknown" for o in self.orders.values()):
            return "an earlier order has no clear answer yet: reconcile first"
        if self.orders.get(t["coid"], {}).get("state"):
            return "duplicate: this order was already sent"
        if t["coid"] not in self.approved:
            return "this ticket was not approved by hand"
        if s.get("decision") != "PAPER" or int(s.get("level") or 0) < 4:
            return "the strategy is not forward validated (level 4)"
        if self.wall() - book.at > MAX_BOOK_AGE_S:
            return "stale price"
        ask = book.ask(side)
        if ask is None or book.crossed():
            return "no usable price"
        if not 0 < s["maxPrice"] < 1 or ask > s["maxPrice"] + 1e-9:
            return "the price is above the maximum"
        z = risk.size(s, pf, self.cfg["policy"], book.depth(side, s["maxPrice"]))
        if t["count"] < 1 or t["count"] > z["count"]:
            return f"over the exposure limit ({z['limit']})"
        return None

    def send(self, t, book, pf):
        why = self.check(t, book, pf)
        if why:
            self.audit("refused", ticket=t["coid"], why=why)
            raise Refused(why)
        self.audit("send", coid=t["coid"], state="sending", want=t["count"], body=t["body"])          # written before the wire
        try:
            r = self.tx.place(t["body"])
        except Exception as e:  # noqa: BLE001  the order may or may not exist: treat it as unknown, never as failed
            self.errors += 1
            self.audit("no_answer", coid=t["coid"], state="unknown", error=str(e))
            if self.errors >= MAX_ERRORS:
                self.stop("too many errors in a row")
            return self.orders[t["coid"]]
        self.errors = 0
        return self._fill(t["coid"], t["count"], r)

    def _fill(self, coid, want, r):
        got, rest = float(r.get("fill_count") or 0), float(r.get("remaining_count") or 0)
        state = "filled" if got >= want else "resting" if rest > 0 else "partial" if got > 0 else "missed"
        self.audit("result", coid=coid, state=state, filled=got, remaining=rest)
        return self.orders[coid]

    def reconcile(self):
        """Ask the exchange about every order without a final state. The exchange's answer wins."""
        if self.tx is None:
            raise Refused(self.why_off())
        for coid, o in list(self.orders.items()):
            if o.get("state") in OPEN:
                r = self.tx.find(coid)
                if r is None:
                    self.audit("result", coid=coid, state="never_arrived", filled=0, remaining=0)
                else:
                    self._fill(coid, o.get("want", 0), r)
        return self.orders
