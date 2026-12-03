"""A fake Hyperprop Trade API (in-process): the shapes engine/hyperprop.py's mapping table expects, plus knobs to break it.

    fake = FakeHyperprop(clock=lambda: t[0]); ad = HyperpropAdapter(cfg, http=fake, clock=..., stream=fake.stream)

Behaviour (docs.hyperprop.com, read 2026-12-03): POST /api-keys/session -> 900 s token; POST /order (market + stop_loss /
take_profit = OCO children armed on the fill, sized to the fill); Idempotency-Key replays within 60 s return the first answer and
place nothing; GET /commands/{id}; GET /positions (data.positions); GET /orders; /position/set-bracket; /position/close;
/flatten (account_ids); /order/cancel; /order/modify; /account/lockout. move(px) triggers stops / targets.
Knobs: net_fail (next N calls raise), lose_answer (the order is placed, the answer is lost), reject_next, partial_next,
no_bracket_next, unreadable (GET positions -> 500), expire_tokens (every token invalid), set_bracket_fails.
Made-up ids only.
"""
from __future__ import annotations

import itertools
import uuid


class FakeStream:
    def __init__(self):
        self.drops = 0
        self.connected = True

    def drop(self):
        self.drops += 1

    def stop(self):
        pass


class FakeHyperprop:
    KEY = "hpp_TESTKEY_not_real_0000"

    def __init__(self, clock, account_id="00000000-0000-4000-8000-000000000001", price=25000.0):
        self.clock = clock
        self.acct = account_id
        self.price = price
        self.tokens = {}
        self.positions = {}          # contract -> {"qty", "avg"}
        self.orders = {}
        self.commands = {}
        self.idem = {}
        self.calls = []
        self.locked = False
        self.net_fail = 0
        self.net_fail_path = None
        self.hang = False
        self.hang_cap = 0.05
        self.timeouts = []
        self.read_fail_after_set_bracket = False
        self.submit_echo = None          # "stop": the submit answer's data.order.id is the STOP child (UNVERIFIED field abuse)
        self.delay_until = None          # the order is accepted now but only executes at this clock time
        self.delayed = []
        self.extra_orders = []           # rows /orders returns on top (another account's, or with no account_id)
        self.lose_answer = 0
        self.reject_next = None
        self.partial_next = None
        self.no_bracket_next = False
        self.unreadable = False
        self.expire_tokens = False
        self.set_bracket_fails = False
        self.sessions = 0
        self.stream = FakeStream()
        self._n = itertools.count(1)

    # ---------------------------------------------------------------- transport
    def __call__(self, method, url, body=None, headers=None, timeout=10.0):
        path = url.split("/trade", 1)[1]
        self.calls.append((method, path, body))
        while self.delayed and self.clock() >= self.delay_until:
            self._order(self.delayed.pop(0), now=True)
        if self.hang:                               # a hanging server: the request waits its whole timeout, then fails
            self.timeouts.append(timeout)
            import time as _t
            _t.sleep(min(float(timeout), self.hang_cap))
            raise TimeoutError("fake: server hangs")
        if self.net_fail > 0 and (self.net_fail_path is None or path == self.net_fail_path):
            self.net_fail -= 1
            raise TimeoutError("fake network timeout")
        if path == "/api-keys/session":
            if (body or {}).get("api_key") != self.KEY:
                return 401, {"success": False, "code": "UNAUTHORIZED", "error": "bad key"}
            self.sessions += 1
            tok = f"eyJfake{next(self._n)}.x.y"
            self.tokens[tok] = self.clock() + 900
            return 200, {"access_token": tok, "token_type": "Bearer", "expires_in": 900, "scope": "trade", "account_ids": [self.acct]}
        tok = (headers or {}).get("Authorization", "")[7:]
        if self.expire_tokens or self.tokens.get(tok, 0) <= self.clock():
            return 401, {"success": False, "code": "UNAUTHORIZED", "error": "Invalid or missing JWT token"}
        key = (headers or {}).get("Idempotency-Key")
        if method == "POST" and key:
            k = (path, key)
            if k in self.idem and self.clock() - self.idem[k][0] < 60:
                res = self.idem[k][1]               # a replay: nothing placed again
            else:
                res = self._route(method, path, body or {})
                self.idem[k] = (self.clock(), res)
        else:
            res = self._route(method, path, body or {})
        if self.lose_answer > 0 and path == "/order":
            self.lose_answer -= 1
            raise ConnectionResetError("fake: answer lost after the order was placed")
        return res

    def ok(self, data):
        return 200, {"success": True, "data": data, "error": None, "code": None}

    def err(self, st, code, text):
        return st, {"success": False, "data": None, "error": text, "code": code}

    # ---------------------------------------------------------------- routes
    def _route(self, method, path, b):
        if method == "GET" and path.startswith("/positions"):
            if self.unreadable:
                return self.err(500, "INTERNAL", "fake outage")
            return self.ok({"positions": [{"account_id": self.acct, "contract": c, "quantity": p["qty"], "avg_entry_price": p["avg"],
                                           "updated_at": "2026-12-03T15:00:00Z", "market_data_withheld": True}
                                          for c, p in self.positions.items() if p["qty"]]})
        if method == "GET" and path == "/orders":
            if self.unreadable:
                return self.err(500, "INTERNAL", "fake outage")
            return self.ok(list(self.orders.values()) + list(self.extra_orders))
        if method == "GET" and path.startswith("/commands/"):
            c = self.commands.get(path.rsplit("/", 1)[1])
            return self.ok(c) if c else self.err(404, "NOT_FOUND", "Command not found")
        if method == "GET" and path == "/accounts":
            return self.ok([{"id": self.acct, "name": "FAKE-RAPID"}])
        if path == "/order":
            return self._order(b)
        if path == "/order/cancel":
            o = self.orders.get(b.get("order_id"))
            if not o or o["status"] not in ("working", "pending", "partially_filled"):
                return self.err(404, "NOT_FOUND", "Order not found or not cancellable")
            o["status"] = "cancelled"
            return self._cmd("CancelOrder")
        if path == "/order/modify":
            o = self.orders.get(b.get("order_id"))
            if not o or o["status"] != "working":
                return self.err(404, "NOT_FOUND", "Order not modifiable")
            if b.get("price") is not None:
                o["stop_price" if o["order_type"] == "stop" else "limit_price"] = b["price"]
            return self._cmd("ModifyOrder")
        if path == "/position/set-bracket":
            if self.set_bracket_fails:
                return self.err(400, "BAD_REQUEST", "fake set-bracket refusal")
            c = b["contract"]
            p = self.positions.get(c)
            if not p or not p["qty"]:
                return self.err(400, "NO_POSITION", "no open position")
            res = {"cancelled_orders": [], "stop_loss_orders": [], "take_profit_orders": []}
            for kind, k in (("stop_loss", "stop_loss"), ("take_profit", "take_profit")):
                if b.get(k) is None:
                    continue
                for o in self.orders.values():
                    if o["contract"] == c and o.get("bracket_type") == kind and o["status"] == "working":
                        o["status"] = "cancelled"
                        res["cancelled_orders"].append(o["id"])
                n = self._child(c, kind, b[k], abs(p["qty"]), "sell" if p["qty"] > 0 else "buy", None)
                res[kind + "_orders"].append(n)
            if self.read_fail_after_set_bracket:
                self.unreadable = True               # a read blip right after the repair
            return self.ok(res)
        if path == "/position/close":
            p = self.positions.get(b["contract"])
            if not p or not p["qty"]:
                return self.err(400, "NO_POSITION", "no open position")
            self._flat(b["contract"])
            return self._cmd("ClosePosition")
        if path == "/flatten":
            ids = b.get("account_ids")
            if not ids:
                self.flattened_all = True
            for c in list(self.positions):
                self._flat(c)
            for o in self.orders.values():
                if o["status"] == "working":
                    o["status"] = "cancelled"
            return self._cmd("Flatten")
        if path == "/account/lockout":
            self.locked = True
            return self.ok({"account_id": self.acct, "active": True, "cause": "trader_self_lock"})
        return self.err(404, "NOT_FOUND", path)

    def _cmd(self, kind, status="succeeded", error=None):
        cid = str(uuid.uuid4())
        self.commands[cid] = {"command_id": cid, "command_type": kind, "status": status, "error": error, "account_id": self.acct}
        return self.ok({"accepted": True, "command_id": cid, "command_type": kind, "status": "queued"})

    def _child(self, c, kind, px, qty, side, parent):
        oid = str(uuid.uuid4())
        self.orders[oid] = {"id": oid, "account_id": self.acct, "contract": c, "side": side, "quantity": qty, "filled_quantity": 0,
                            "order_type": "stop" if kind == "stop_loss" else "limit", "bracket_type": kind, "status": "working",
                            "stop_price": px if kind == "stop_loss" else None, "limit_price": px if kind == "take_profit" else None,
                            "filled_price": None, "parent_order_id": parent, "processed_at": self._iso()}
        return self.orders[oid]

    def _order(self, b, now=False):
        if self.delay_until is not None and not now and self.clock() < self.delay_until:
            self.delayed.append(dict(b))
            return self._cmd("SubmitOrder")
        if self.locked:
            return self.err(403, "LOCKOUT_ACTIVE", "Account is locked out")
        if b.get("account_id") != self.acct:
            return self.err(404, "NOT_FOUND", "Account not found")
        if self.reject_next:
            why, self.reject_next = self.reject_next, None
            oid = str(uuid.uuid4())
            self.orders[oid] = {"id": oid, "account_id": self.acct, "contract": b["contract"], "side": b["side"], "quantity": b["quantity"],
                                "filled_quantity": 0, "order_type": "market", "status": "rejected", "reject_reason": why,
                                "processed_at": self._iso()}
            return self._cmd("SubmitOrder", "failed", why)
        c, q = b["contract"], int(b["quantity"])
        d = 1 if b["side"] == "buy" else -1
        f = q if self.partial_next is None else self.partial_next
        self.partial_next = None
        oid = str(uuid.uuid4())
        self.orders[oid] = {"id": oid, "account_id": self.acct, "contract": c, "side": b["side"], "quantity": q, "filled_quantity": f,
                            "order_type": "market", "status": "filled" if f == q else "partially_filled", "filled_price": self.price,
                            "processed_at": self._iso(), "filled_at": self._iso()}
        p = self.positions.setdefault(c, {"qty": 0, "avg": self.price})
        p["qty"] += d * f
        p["avg"] = self.price
        if self.no_bracket_next:
            self.no_bracket_next = False
        elif b.get("bracket_intent") == "position":
            for o in self.orders.values():
                if o["contract"] == c and o.get("bracket_type") and o["status"] == "working":
                    o["quantity"] = abs(p["qty"])
        else:
            opp = "sell" if d == 1 else "buy"
            if b.get("stop_loss") is not None:
                self._child(c, "stop_loss", b["stop_loss"], f, opp, oid)
            if b.get("take_profit") is not None:
                self._child(c, "take_profit", b["take_profit"], f, opp, oid)
        res = self._cmd("SubmitOrder")
        if self.submit_echo == "stop":
            st = [o for o in self.orders.values() if o.get("parent_order_id") == oid and o.get("bracket_type") == "stop_loss"]
            if st:
                res[1]["data"]["order"] = {"id": st[0]["id"]}
        return res

    def _flat(self, c):
        self.positions.pop(c, None)
        for o in self.orders.values():
            if o["contract"] == c and o.get("bracket_type") and o["status"] == "working":
                o["status"] = "cancelled"

    def _iso(self):
        import datetime as _d
        return _d.datetime.fromtimestamp(self.clock(), _d.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def hand_trade(self, side, qty):
        """The owner buys / sells by hand in the Hyperprop terminal (no client id, no bracket)."""
        return self._order({"account_id": self.acct, "contract": "MNQZ6", "side": side, "quantity": qty}, now=True)

    # ---------------------------------------------------------------- market
    def fill_rest(self, oid):
        o = self.orders[oid]
        add = o["quantity"] - o["filled_quantity"]
        o["filled_quantity"], o["status"] = o["quantity"], "filled"
        d = 1 if o["side"] == "buy" else -1
        self.positions.setdefault(o["contract"], {"qty": 0, "avg": self.price})["qty"] += d * add
        for k in self.orders.values():
            if k.get("parent_order_id") == oid and k["status"] == "working":
                k["quantity"] = o["quantity"]

    def move(self, px):
        self.price = px
        for o in list(self.orders.values()):
            if o["status"] != "working" or not o.get("bracket_type"):
                continue
            hit = (o["bracket_type"] == "stop_loss" and ((o["side"] == "sell" and px <= o["stop_price"]) or (o["side"] == "buy" and px >= o["stop_price"]))) or \
                  (o["bracket_type"] == "take_profit" and ((o["side"] == "sell" and px >= o["limit_price"]) or (o["side"] == "buy" and px <= o["limit_price"])))
            if hit:
                o["status"], o["filled_quantity"] = "filled", o["quantity"]
                o["filled_price"] = o.get("stop_price") or o.get("limit_price")
                self.positions.pop(o["contract"], None)
                for k in self.orders.values():
                    if k["contract"] == o["contract"] and k.get("bracket_type") and k["status"] == "working":
                        k["status"] = "cancelled"
                return o
        return None

    def entries(self):
        return [o for o in self.orders.values() if not o.get("bracket_type")]
