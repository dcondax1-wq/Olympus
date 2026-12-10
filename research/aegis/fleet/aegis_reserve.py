"""AEGIS risk reservation (night 2026-12-10). RESEARCH DESIGN ONLY: not imported by engine/, server.py or any PC code; it
never sizes, sends, changes or cancels an order. Design: research/aegis/fleet/FLEET.md ("The AEGIS reservation check").

Before an order goes out, the strategy asks AEGIS to RESERVE the order's worst-case $ (a full stop-out: stop + slippage ticks,
commission) against (1) the account's room to its trailing floor, (2) the account's soft daily loss left, (3) one position per
account, (4) no hedging across the fleet, (5) the fleet's $ cap for ONE signal, (6) the fleet's cap on ALL open risk, (7) the most
accounts one signal may use. The answer is ALLOW (the asked size), REDUCE (fewer micros, the binding limit named) or BLOCK (no
trade, the reason in plain words). A reservation is released when the trade is closed or the order is cancelled; it is kept
across a restart and only dropped for an account that FRESH broker data confirms flat with no working order.

    from research.aegis.fleet import aegis_reserve as AG      (or put research/aegis/fleet on sys.path)
    r = AG.Reserver({"signal_cap_usd": 500})
    r.update_account({"id": "z50", "stage": "eval", "balance": 1565, "floor": 79, "dll": 1000, "day_pnl": 0, "max_micros": 40,
                      "asof": now})
    d = r.request({"signal_id": "ATLAS-EMA-2026-12-09T03:05", "strategy": "ATLAS", "account": "z50", "qty": 6,
                   "stop_pts": 17.5, "dir": -1, "ts": now})
    d.action, d.qty, d.usd, d.reasons, AG.explain(d)

Pure python, no third-party imports. Fails closed: unknown account, stale numbers, bad stop, paused / dead account = BLOCK.
"""
from __future__ import annotations

import copy
import json
import math
import time
from dataclasses import asdict, dataclass, field

INSTRUMENTS = {"MNQ": {"tick": 0.25, "pv": 2.0, "comm": 1.90}}   # $ per point per micro; $1.90 a micro round trip (MFFU, engine/costs)
ALLOW, REDUCE, BLOCK = "ALLOW", "REDUCE", "BLOCK"

DEFAULT_CFG = {
    "instrument": "MNQ",
    "slip_ticks": 1,                 # stop slippage priced into the reserved $ (research: 1 tick; the bot's DLL guard uses 2)
    "signal_cap_usd": None,          # fleet $ at risk for ONE signal (None = off). FLEET.md proposal: see the write-up
    "fleet_open_cap_usd": None,      # fleet $ at risk for ALL open reservations together (None = off)
    "max_accounts_per_signal": None,  # None = off
    "min_room_left_usd": 100.0,      # after a full stop-out the account keeps at least this much room (MFFU stuck line)
    "room_frac_max": 1.0,            # one order's $ <= this x (room - min left): a backstop, the sizers already use 40-60%
    "one_position": True,            # first_in: an account with an open reservation takes no second one
    "no_hedge": True,                # never long and short the same underlying across the owner's accounts (MFFU rule)
    "half_below_room_usd": None,     # EVAL accounts with less room than this: half the asked size (None = off)
    "state_max_age_s": 120.0,        # account numbers older than this = fail closed
}


@dataclass
class Decision:
    action: str
    qty: int
    usd: float
    asked: int
    account: str
    signal_id: str
    strategy: str
    reasons: list = field(default_factory=list)
    limits: dict = field(default_factory=dict)
    reservation_id: str | None = None

    def to_dict(self):
        return asdict(self)


def risk1(stop_pts: float, cfg: dict) -> float:
    """$ of a full stop-out of ONE micro: (stop + slip ticks) x $ a point + the round-trip commission."""
    ins = INSTRUMENTS[cfg.get("instrument", "MNQ")]
    return (float(stop_pts) + float(cfg.get("slip_ticks", 1)) * ins["tick"]) * ins["pv"] + ins["comm"]


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if v != v else v


def check(req: dict, accounts: dict, ledger: list, cfg: dict | None = None, now: float | None = None) -> Decision:
    """The pure decision for one order request (nothing is recorded). accounts = {id: state}; ledger = open reservations."""
    c = {**DEFAULT_CFG, **(cfg or {})}
    now = time.time() if now is None else float(now)
    acc_id, sig, strat = str(req.get("account")), str(req.get("signal_id")), str(req.get("strategy") or "?")
    asked = int(_num(req.get("qty")) or 0)

    def out(action, q, reasons, limits=None, usd1=0.0):
        return Decision(action, int(q), round(q * usd1, 2), asked, acc_id, sig, strat, reasons, limits or {})

    a = accounts.get(acc_id)
    if a is None:
        return out(BLOCK, 0, [f"unknown account {acc_id}: fail closed"])
    age = now - float(_num(a.get("asof")) or 0.0)
    if age > float(c["state_max_age_s"]):
        return out(BLOCK, 0, [f"account numbers {age:,.0f} s old (max {c['state_max_age_s']:,.0f} s): fail closed"])
    if str(a.get("status", "active")) != "active":
        return out(BLOCK, 0, [f"account {a.get('status')}: no new trade"])
    stop = _num(req.get("stop_pts"))
    if asked < 1 or stop is None or stop <= 0:
        return out(BLOCK, 0, ["no size or no stop distance: fail closed"])
    d = int(_num(req.get("dir")) or 0)
    if d not in (1, -1):
        return out(BLOCK, 0, ["direction unknown: fail closed"])
    u1 = risk1(stop, c)
    mine = [r for r in ledger if r["account"] == acc_id]
    if any(r["signal_id"] == sig for r in mine):
        return out(BLOCK, 0, ["already reserved for this signal on this account (duplicate request)"], usd1=u1)
    if c["no_hedge"]:
        opp = [r for r in ledger if int(r["dir"]) == -d]
        if opp:
            return out(BLOCK, 0, [f"no hedging: an opposite {opp[0]['strategy']} position is open on {opp[0]['account']}"], usd1=u1)
    if c["one_position"] and mine:
        return out(BLOCK, 0, [f"one position per account: {mine[0]['strategy']} is open here"], usd1=u1)

    caps, reasons = {}, []
    held = sum(float(r["usd"]) for r in mine)
    bal, floor = _num(a.get("balance")), _num(a.get("floor"))
    if bal is None or floor is None:
        return out(BLOCK, 0, ["balance / floor unknown: fail closed"])
    room = bal - floor - held
    usable = (room - float(c["min_room_left_usd"])) * float(c["room_frac_max"])
    caps["room"] = (int(math.floor(max(0.0, usable) / u1 + 1e-9)),
                    f"room ${room:,.0f} to the floor (keep ${c['min_room_left_usd']:,.0f})")
    dll = _num(a.get("dll"))
    if dll:
        left = dll + float(_num(a.get("day_pnl")) or 0.0) - held
        caps["dll"] = (int(math.floor(max(0.0, left) / u1 + 1e-9)), f"${left:,.0f} left of today's ${dll:,.0f} soft daily loss")
    mq = _num(a.get("max_micros"))
    if mq:
        caps["max_micros"] = (int(mq) - sum(int(r["qty"]) for r in mine), f"max {int(mq)} micros")
    on_sig = [r for r in ledger if r["signal_id"] == sig]
    if c["max_accounts_per_signal"] is not None and len({r["account"] for r in on_sig}) >= int(c["max_accounts_per_signal"]):
        return out(BLOCK, 0, [f"this signal already uses {int(c['max_accounts_per_signal'])} account(s) (fleet max)"], usd1=u1)
    if c["signal_cap_usd"] is not None:
        used = sum(float(r["usd"]) for r in on_sig)
        caps["signal_cap"] = (int(math.floor(max(0.0, float(c["signal_cap_usd"]) - used) / u1 + 1e-9)),
                              f"fleet cap ${float(c['signal_cap_usd']):,.0f} for one signal (${used:,.0f} already reserved)")
    if c["fleet_open_cap_usd"] is not None:
        used = sum(float(r["usd"]) for r in ledger)
        caps["fleet_open"] = (int(math.floor(max(0.0, float(c["fleet_open_cap_usd"]) - used) / u1 + 1e-9)),
                              f"fleet cap ${float(c['fleet_open_cap_usd']):,.0f} on all open trades (${used:,.0f} reserved)")
    want = asked
    if c["half_below_room_usd"] is not None and str(a.get("stage")) == "eval" and room < float(c["half_below_room_usd"]):
        want = max(1, asked // 2)
        reasons.append(f"eval room ${room:,.0f} < ${float(c['half_below_room_usd']):,.0f}: half size {asked} -> {want}")
    q = want
    bind = None
    for k, (cap, why) in caps.items():
        if cap < q:
            q, bind = cap, (k, why)
    limits = {k: v[0] for k, v in caps.items()}
    limits["usd_per_micro"] = round(u1, 2)
    if q < 1:
        why = bind[1] if bind else "no size left"
        return out(BLOCK, 0, reasons + [f"1 micro's full stop-out ${u1:,.0f} does not fit: {why}"], limits, u1)
    if q < asked:
        if bind:
            reasons.append(f"{asked} -> {q} micros: {bind[1]}")
        return out(REDUCE, q, reasons, limits, u1)
    return out(ALLOW, q, reasons, limits, u1)


def allocate(sig: dict, wants: list, accounts: dict, cfg: dict | None = None, mode: str = "prorata") -> dict:
    """One signal reaching several accounts at once (what research/aegis/fleet/fleet_sim.apply_policy simulates):
    wants = [(account id, asked micros)], sig = {"stop_pts", "strategy"}. -> {account id: micros before check()}.
    mode "prorata": every account x min(1, signal cap / total $), rounded down (a 0 = skipped there).
    mode "priority": max_accounts_per_signal accounts, funded ones first (cfg "home" first), then evals by room, most first."""
    c = {**DEFAULT_CFG, **(cfg or {})}
    u1 = risk1(sig["stop_pts"], c)
    out = {k: int(q) for k, q in wants}
    if mode == "prorata":
        cap = c.get("signal_cap_usd")
        tot = sum(q * u1 for _, q in wants)
        if cap is not None and tot > float(cap):
            f = float(cap) / tot
            out = {k: int(math.floor(q * f + 1e-9)) for k, q in wants}
        return out
    if mode == "priority":
        n = c.get("max_accounts_per_signal")
        if n is None:
            return out
        home = c.get("home")

        def room(k):
            a = accounts.get(k) or {}
            return float(_num(a.get("balance")) or 0.0) - float(_num(a.get("floor")) or 0.0)
        fund = sorted((k for k, _ in wants if (accounts.get(k) or {}).get("stage") == "funded"), key=lambda k: (k != home, -room(k)))
        evs = sorted((k for k, _ in wants if (accounts.get(k) or {}).get("stage") != "funded"), key=lambda k: -room(k))
        keep = set((fund + evs)[:int(n)])
        return {k: (q if k in keep else 0) for k, q in out.items()}
    raise ValueError(mode)


def explain(d: Decision) -> str:
    """One plain line for the phone / the log."""
    head = {ALLOW: "ALLOW", REDUCE: "REDUCE", BLOCK: "BLOCK"}[d.action]
    if d.action == BLOCK:
        return f"{head} {d.strategy} on {d.account}: {d.reasons[-1] if d.reasons else 'no reason'}"
    tail = f" ({d.reasons[-1]})" if d.reasons else ""
    return f"{head} {d.strategy} on {d.account}: {d.qty} micros, ${d.usd:,.0f} at risk{tail}"


class Reserver:
    """The in-memory ledger around check(): request -> reserve, release on close / cancel, persist + reload across a restart."""

    def __init__(self, cfg: dict | None = None, clock=time.time):
        self.cfg = {**DEFAULT_CFG, **(cfg or {})}
        self.clock = clock
        self.accounts: dict = {}
        self.ledger: list = []
        self.log: list = []
        self._n = 0

    def update_account(self, state: dict):
        s = dict(state)
        s.setdefault("asof", self.clock())
        self.accounts[str(s["id"])] = s

    def request(self, req: dict) -> Decision:
        d = check(req, self.accounts, self.ledger, self.cfg, now=self.clock())
        if d.action in (ALLOW, REDUCE):
            self._n += 1
            d.reservation_id = f"R{self._n:06d}"
            self.ledger.append({"id": d.reservation_id, "signal_id": d.signal_id, "account": d.account, "strategy": d.strategy,
                                "dir": int(req["dir"]), "qty": d.qty, "usd": d.usd, "ts": self.clock()})
        self.log.append(d.to_dict())
        return d

    def release(self, reservation_id: str, realized_pnl: float | None = None) -> bool:
        """The trade closed (realized_pnl books into the account's day and balance) or the order was cancelled (None)."""
        for i, r in enumerate(self.ledger):
            if r["id"] == reservation_id:
                del self.ledger[i]
                a = self.accounts.get(r["account"])
                if a is not None and realized_pnl is not None:
                    a["day_pnl"] = float(_num(a.get("day_pnl")) or 0.0) + float(realized_pnl)
                    a["balance"] = float(_num(a.get("balance")) or 0.0) + float(realized_pnl)
                return True
        return False

    def confirm_flat(self, account: str, fresh: bool) -> int:
        """Broker data says the account is flat with no working order. Only FRESH data releases its reservations (never on
        unconfirmed or old data: a missing position file is not 'flat'). -> how many were released."""
        if not fresh:
            return 0
        keep = [r for r in self.ledger if r["account"] != account]
        n = len(self.ledger) - len(keep)
        self.ledger = keep
        return n

    def open_usd(self, account: str | None = None) -> float:
        return round(sum(float(r["usd"]) for r in self.ledger if account is None or r["account"] == account), 2)

    def to_json(self) -> str:
        return json.dumps({"v": 1, "cfg": self.cfg, "ledger": self.ledger, "n": self._n}, sort_keys=True)

    @classmethod
    def from_json(cls, text: str, clock=time.time) -> "Reserver":
        d = json.loads(text)
        r = cls(d.get("cfg"), clock=clock)
        r.ledger = copy.deepcopy(d.get("ledger") or [])
        r._n = int(d.get("n") or 0)
        return r
