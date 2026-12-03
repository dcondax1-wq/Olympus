"""engine/hyperprop.HyperpropAdapter against a fake Hyperprop server (tests/fakes/hyperprop_fake.py). No network, made-up ids.

    python -X utf8 -m tests.test_hyperprop_adapter        # ~2 s

Covers: bracket placed (one request, server-side stop + target), stop moved, bracket exit booked, flatten, kill (this account
only + lockout), partial fill, rejected order (signal free again, lock text), token expiry mid-trade, WebSocket drop + REST
reconcile, double entry on retry (idempotency key; a lost answer is never re-sent, it is found), stale / unreadable positions
(fail closed), missing server bracket (repair, else flatten), one position per account, the hedge guard vs a NinjaTrader
account, secrets never logged, state restore, and the wiring (OFF by default, nothing changes for NinjaTrader accounts).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import types
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import hand_hedge as HH  # noqa: E402
from engine import hyperprop as HP  # noqa: E402
from engine.tradovate import LIVE_PHRASE  # noqa: E402
from tests.fakes.hyperprop_fake import FakeHyperprop  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []
NAME = "HP-TEST-RAPID"
C = "MNQZ6"


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({info})" if info and not cond else ""), flush=True)


class Clock:
    def __init__(self, t):
        self.t = float(t)

    def __call__(self):
        return self.t


def ts(h, mi):
    return int(dt.datetime(2026, 12, 3, h, mi, tzinfo=ET).timestamp())


def make(tmp, clock, fake, **over):
    allow = os.path.join(tmp, "allow.json")
    HP.allow(NAME, path=allow)
    cfg = {"sym": "NQ", "adapter": "hyperprop", "nt_account": NAME, "hp_account_id": fake.acct, "armed": True, "confirm": LIVE_PHRASE,
           "params": {"max_micros": 20, "flat_mod": 955}, "nt_state_path": os.path.join(tmp, "ninjatrader_state_rapid.json"),
           "hp_allow_path": allow, "hp_key_fn": lambda: FakeHyperprop.KEY, "hp_ws": False, "nt_max_entries_day": 50, **over}
    ad = HP.HyperpropAdapter(cfg, http=fake, clock=clock, stream=fake.stream, env={"NINJATRADER_LIVE": "1"})
    ad._sleep = lambda s: setattr(clock, "t", clock.t + s)
    ad.alerts = []
    ad._alert_fn = ad.alerts.append
    return ad


def buy(et, qty=3, stop=24990.0, target=25040.0, side="buy"):
    return {"side": side, "qty": qty, "stop": stop, "target": target, "entry": 25000.0, "sym": "NQ", "entry_t": et}


def kids(fake, kind=None, status="working"):
    return [o for o in fake.orders.values() if o.get("bracket_type") and (kind is None or o["bracket_type"] == kind)
            and (status is None or o["status"] == status)]


def run(tmp):
    clock = Clock(ts(10, 0))
    fake = FakeHyperprop(clock)
    ad = make(tmp, clock, fake)
    check("0. armed + phrase + NINJATRADER_LIVE + allowlist + id + key = enabled", ad.disabled is None, ad.disabled)

    # 1. bracket placed: ONE request carries entry + stop + target; client id = idempotency key
    r = ad.send(buy(ts(9, 55)))
    posts = [c for c in fake.calls if c[0] == "POST" and c[1] == "/order"]
    lg = ad.legs[0] if ad.legs else {}
    check("1. bracket: one market order with stop_loss + take_profit, protected, stop working at 24990 x3",
          r.get("ok") and len(posts) == 1 and posts[0][2]["stop_loss"] == 24990.0 and posts[0][2]["take_profit"] == 25040.0
          and posts[0][2]["client_order_id"] == lg.get("entry_id") and posts[0][2]["contract"] == C and lg.get("status") == "protected"
          and [o["stop_price"] for o in kids(fake, "stop_loss")] == [24990.0] and kids(fake, "stop_loss")[0]["quantity"] == 3, (r, lg))
    check("1b. position_for reads like NinjaTrader's (LONG 3 MNQ 12-26)",
          (lambda p: p["side"] == "LONG" and p["qty"] == 3)(ad.position_for("MNQ 12-26")), ad.position_for("MNQ 12-26"))

    # 2. stop moved (position-level set-bracket, target kept)
    r = ad.send({"side": "modify", "stop": 25000.25, "entry_t": ts(9, 55)})
    check("2. stop moved to 25000.25 at Hyperprop, target untouched", r.get("ok") and [o["stop_price"] for o in kids(fake, "stop_loss")] == [25000.25]
          and [o["limit_price"] for o in kids(fake, "take_profit")] == [25040.0] and ad.legs[0]["stop"] == 25000.25, r)

    # 3. the server-side target fires; tick books it from REST
    fake.move(25040.0)
    clock.t += 60
    ad.tick()
    h = list(ad.history)[-1]
    check("3. target filled at the server -> leg retired with exit TARGET @ 25040", not ad.legs and h.get("exit_kind") == "TARGET"
          and h.get("exit_fill_px") == 25040.0 and "target" in h.get("closed", ""), h)

    # 4. flatten
    ad.send(buy(ts(10, 5)))
    r = ad.send({"side": "exit", "reason": "TIME STOP", "entry_t": ts(10, 5)})
    check("4. flatten: position closed, its stop + target cancelled, leg retired", r.get("ok") and not fake.positions and not kids(fake)
          and not ad.legs, r)

    # 6. partial fill: bracket on the filled part, grows with the rest
    fake.partial_next = 1
    r = ad.send(buy(ts(10, 10)))
    lg = ad.legs[0]
    st1 = (lg["filled"], kids(fake, "stop_loss")[0]["quantity"])
    entry = [o for o in fake.entries() if o["status"] == "partially_filled"][0]
    fake.fill_rest(entry["id"])
    clock.t += 60
    ad.tick()
    check("6. partial fill: protected on 1, then 3 once the rest fills (stop grows with it)",
          st1 == (1, 1) and lg["filled"] == 3 and kids(fake, "stop_loss")[0]["quantity"] == 3 and lg["status"] == "protected", (st1, lg))
    ad.send({"side": "exit", "reason": "x"})

    # 8. token expiry mid-trade
    ad.send(buy(ts(10, 15)))
    n0 = fake.sessions
    clock.t += 16 * 60                    # past the 15-min token
    r1 = ad.send({"side": "modify", "stop": 24995.0})
    fake.tokens.clear()                   # the server drops every token early: 401 -> refresh once -> retried
    r2 = ad.send({"side": "modify", "stop": 24997.0})
    check("8. token expiry mid-trade: refreshed (15 min and on a 401), stop moves went through",
          r1.get("ok") and r2.get("ok") and fake.sessions >= n0 + 2 and kids(fake, "stop_loss")[0]["stop_price"] == 24997.0, (r1, r2))

    # 9. WebSocket drop + REST reconcile: the stop fires while the stream is down; REST books it
    fake.stream.drop()
    fake.move(24997.0)
    clock.t += 60
    ad.tick()
    h = list(ad.history)[-1]
    check("9. stream dropped, stop filled meanwhile: the tick logs the drop and books STOP from REST",
          not ad.legs and h.get("exit_kind") == "STOP" and any("dropped" in x["text"] for x in ad.trace), h)

    # 10. double entry on retry
    clock.t = ts(11, 0)
    n10 = len(fake.entries())
    fake.net_fail, fake.net_fail_path = 1, "/order"
    r = ad.send(buy(ts(10, 55)))
    fake.net_fail_path = None
    check("10. network error on the first try: retried with the SAME key, one entry", r.get("ok") and len(fake.entries()) == n10 + 1
          and len({c[2]["client_order_id"] for c in fake.calls if c[1] == "/order" and c[0] == "POST" and c[2].get("client_order_id", "").startswith("LE" + str(ts(10, 55)))}) == 1,
          (r, len(fake.entries())))
    ad.send({"side": "exit", "reason": "x"})
    n_before = len(fake.entries())
    fake.lose_answer = 3                  # placed, but every answer lost
    r = ad.send(buy(ts(11, 5)))
    pending = dict(ad.legs[0]) if ad.legs else {}
    clock.t += 60
    ad.tick()
    r_again = ad.send(buy(ts(11, 5)))
    check("10b. answer lost 3x: placed ONCE, never re-sent; the next poll finds it and verifies the stop",
          not r.get("ok") and pending.get("status") == "entry_sent" and len(fake.entries()) == n_before + 1
          and ad.legs and ad.legs[0]["status"] == "protected" and not r_again.get("ok") and len(fake.entries()) == n_before + 1, (r, pending, r_again))
    ad.send({"side": "exit", "reason": "x"})

    # 10c. answer lost AND the order cannot be matched (an UNVERIFIED field differs): the position is adopted, its stop verified
    fake.lose_answer = 3
    ad.send(buy(ts(11, 7)))
    for o in fake.entries():
        o["quantity"] = 99                 # the match rule can no longer find it
    clock.t += 70
    ad.tick()
    check("10c. answer lost and no order provably ours, yet a position on our side: NOT adopted (could be another lane's or a"
          " hand trade), alert only, entries stay blocked by it",
          not ad.legs and any("cannot prove" in a for a in ad.alerts) and fake.positions, (ad.legs, ad.alerts[-2:]))
    fake.positions.clear()
    for o in fake.orders.values():
        if o["status"] == "working":
            o["status"] = "cancelled"
    n_before = len(fake.entries())

    # 11. stale / unreadable positions: fail closed
    fake.unreadable = True
    r = ad.send(buy(ts(11, 10)))
    p = ad.position_for("MNQ 12-26")
    check("11. positions unreadable: entry REFUSED, nothing sent; position_for says UNKNOWN (never flat)",
          not r.get("ok") and "unreadable" in r.get("error", "") and p["side"] == "UNKNOWN" and len(fake.entries()) == n_before, (r, p))
    fake.unreadable = False
    clock.t += HP.BREAKER_S + 1           # the breaker after the outage: no network until its window ends
    ad._snapshot(force=True)
    clock.t += HP.SNAP_STALE_S + 5        # no tick for a while: the snapshot is stale
    bot = types.SimpleNamespace(adapter=None, accts=types.SimpleNamespace(accounts=[types.SimpleNamespace(adapter=ad)]))
    fresh_ok = HH.hyperprop_opposite(1, bot)          # stale -> one fresh read -> flat -> allowed
    fake.unreadable = True
    clock.t += HP.SNAP_STALE_S + 5
    stale_no = HH.hyperprop_opposite(1, bot)
    fake.unreadable = False
    clock.t += HP.BREAKER_S + 1
    check("11b. hedge guard: a stale snapshot is re-read once; unreadable = entries refused on every account (fails closed)",
          fresh_ok is None and "unreadable" in (stale_no or ""), (fresh_ok, stale_no))

    # 7. rejected order: the signal is free again, MFFU lock text surfaces
    ad.tick()
    fake.reject_next = "Your maximum order quantity has been met. Limit: 0 Current: 1"
    r = ad.send(buy(ts(11, 15)))
    check("7. rejected: not OK, nothing open, lock text returned, the same signal may go again",
          not r.get("ok") and not ad.legs and r.get("locked") and ts(11, 15) not in ad.entries_day.get("ts", []), r)

    # 13. no server bracket -> set-bracket repair; repair refused -> flattened
    fake.no_bracket_next = True
    r = ad.send(buy(ts(11, 20)))
    check("13. bracket missing after the fill: re-set at the position level, protected", r.get("ok") and ad.legs[0]["status"] == "protected"
          and [o["stop_price"] for o in kids(fake, "stop_loss")] == [24990.0], r)
    ad.send({"side": "exit", "reason": "x"})
    fake.no_bracket_next, fake.set_bracket_fails = True, True
    r = ad.send(buy(ts(11, 25)))
    check("13b. no stop and the repair refused: flattened at once + alert (never hold without a stop)",
          not r.get("ok") and not fake.positions and not ad.legs and any("flattening" in a for a in ad.alerts), r)
    fake.set_bracket_fails = False

    # 14. one position per account (a hand trade on Hyperprop)
    fake.positions[C] = {"qty": -2, "avg": 25010.0}
    r = ad.send(buy(ts(11, 30)))
    check("14. Hyperprop already shows a position: entry refused (one position per account)", not r.get("ok") and "one position" in r["error"], r)

    # 12. hedge: a hand SHORT on Hyperprop blocks a LONG on a NinjaTrader account; a SHORT is fine
    ad._snapshot(force=True)
    h_long, h_short = HH.hyperprop_opposite(1, bot), HH.hyperprop_opposite(-1, bot)
    nt_bot = types.SimpleNamespace(adapter=types.SimpleNamespace(name="ninjatrader", folder=None, account="Sim101", legs=[]),
                                   accts=bot.accts)
    via_main = HH.opposite_hand(1, nt_bot, None)
    check("12. hedge vs a NinjaTrader account: Hyperprop SHORT (hand) refuses a LONG anywhere, allows a SHORT; opposite_hand applies it",
          "hedging guard: Hyperprop shows SHORT 2" in (h_long or "") and h_short is None and via_main == h_long, (h_long, h_short, via_main))
    check("12b. no Hyperprop adapter = the hedge check is exactly today's (None)",
          HH.hyperprop_opposite(1, types.SimpleNamespace(adapter=None)) is None)
    fake.positions.clear()
    ad._snapshot(force=True)

    # 5. kill: this account only + lockout; never a flatten without account_ids
    ad.send(buy(ts(11, 35)))
    r = ad.send({"side": "exit", "reason": "KILL SWITCH", "scope": "global"})
    fl = [c for c in fake.calls if c[1] == "/flatten"]
    r2 = ad.send(buy(ts(11, 40)))
    try:
        ad._call("flatten", {})
        guard = False
    except HP.ApiError:
        guard = True
    check("5. kill: flattened with account_ids=[this account], locked for the day, no entry after; flatten-all refused in code",
          r.get("ok") and r.get("locked") and fl and fl[-1][2]["account_ids"] == [fake.acct] and not fake.positions and fake.locked
          and not r2.get("ok") and guard and not getattr(fake, "flattened_all", False), (r, r2))

    # 15. secrets never logged / saved
    blob = json.dumps(list(ad.trace)) + open(ad.state_path, encoding="utf-8").read() + json.dumps(ad.status(), default=str)
    check("15. the key and tokens appear nowhere (trace, state file, status); redact() scrubs them",
          FakeHyperprop.KEY not in blob and "eyJfake" not in blob and HP.redact("x hpp_abcdefgh123 Bearer eyJab.cdefgh.ij") == "x [secret] [secret]", blob[:200])

    # 17. restore
    clock2 = Clock(ts(12, 0))
    fake2 = FakeHyperprop(clock2)
    t2 = os.path.join(tmp, "r")
    os.makedirs(t2)
    a1 = make(t2, clock2, fake2)
    a1.send(buy(ts(11, 58)))
    a2 = make(t2, clock2, fake2)
    a2.tick()
    check("17. restart: the open bracket comes back from the state file and stays protected", a2.legs and a2.legs[0]["status"] == "protected"
          and a2.legs[0]["entry_id"] == a1.legs[0]["entry_id"], a2.legs)
    sp = os.path.join(t2, "nt.json")
    json.dump({"account": NAME, "day": "2026-12-03", "legs": [{"status": "protected", "entry_t": 1}]}, open(sp, "w"))
    a3 = make(t2, clock2, fake2, nt_state_path=sp)
    check("17b. a NinjaTrader state file of the same Name with an open bracket: entries held (never mixed)",
          a3.state_problem and not a3.send(buy(ts(11, 59))).get("ok"), a3.state_problem)

    # 16. gates + wiring
    off = HP.HyperpropAdapter({"nt_account": NAME, "hp_account_id": fake.acct, "armed": True, "confirm": LIVE_PHRASE,
                               "nt_state_path": os.path.join(tmp, "x.json"), "hp_ws": False, "hp_key_fn": lambda: "k",
                               "hp_allow_path": os.path.join(tmp, "allow.json")}, http=fake, env={})
    unarmed = HP.HyperpropAdapter({"nt_account": NAME, "hp_account_id": fake.acct, "nt_state_path": os.path.join(tmp, "y.json"),
                                   "hp_ws": False}, http=fake, env={"NINJATRADER_LIVE": "1"})
    check("16. gate: no NINJATRADER_LIVE=1 or not armed = disabled, nothing sent",
          "NINJATRADER_LIVE" in (off.disabled or "") and "not armed" in (unarmed.disabled or "") and not off.send(buy(ts(12, 1))).get("ok"))
    from engine import live, multi_account as MA, rapid as RP
    blk = {"account": NAME, "plan": "mffu_rapid_eod_25k", "eval_start": "2026-12-03", "armed": False}
    s_nt = RP.lane_spec(blk, {"adapter": "ninjatrader"})
    s_hp = RP.lane_spec({**blk, "broker": "hyperprop", "hp_account_id": fake.acct}, {"adapter": "ninjatrader"})
    s_pp = RP.lane_spec({**blk, "broker": "hyperprop"}, {"adapter": "paper"})
    n_hp = MA.normalize(s_hp)
    n_bad = MA.normalize({"id": "x1", "adapter": "hyperprop", "nt_account": "Q", "preset": "mffu_builder_25k"})
    check("16b. wiring: Rapid block without broker = NinjaTrader exactly as before; broker hyperprop routes to it (bot live only);"
          " paper bot = paper; multi_account accepts it only for a Rapid lane; ADAPTERS has it",
          s_nt["adapter"] == "ninjatrader" and "hp_account_id" not in s_nt and s_hp["adapter"] == "hyperprop" and s_hp["hp_account_id"] == fake.acct
          and s_pp["adapter"] == "paper" and n_hp["problem"] is None and n_hp.get("hp_account_id") == fake.acct
          and "Rapid" in (n_bad["problem"] or "") and "hyperprop" in live.ADAPTERS, (s_nt, s_hp, n_hp, n_bad))
    ra = types.SimpleNamespace()
    ok_cfg = RP.RapidAtlas.adapter_cfg
    base = {"adapter": "ninjatrader", "nt_account": NAME}
    fakeself = RP.RapidAtlas.__new__(RP.RapidAtlas)
    fakeself.state_path, fakeself.slot, fakeself.real_bot, fakeself.hp_route = os.path.join(tmp, "s.json"), "rapid", (lambda: False), None
    orig = RP.AB.AccountB.adapter_cfg
    RP.AB.AccountB.adapter_cfg = lambda self: dict(base)
    try:
        c_nt = ok_cfg(fakeself)
        fakeself.hp_route = {"hp_account_id": fake.acct}
        c_hp = ok_cfg(fakeself)
    finally:
        RP.AB.AccountB.adapter_cfg = orig
    check("16c. the Rapid's ATLAS lane: NinjaTrader unless its block routes to Hyperprop", c_nt["adapter"] == "ninjatrader"
          and c_hp["adapter"] == "hyperprop" and c_hp["hp_account_id"] == fake.acct, (c_nt, c_hp, ra))
    check("16d. contract names: MNQ 12-26 <-> MNQZ6, MNQ 03-27 <-> MNQH7", HP.hp_contract("MNQ 12-26") == "MNQZ6"
          and HP.nt_name("MNQZ6", dt.date(2026, 12, 3)) == "MNQ 12-26" and HP.hp_contract("MNQ 03-27") == "MNQH7"
          and HP.nt_name("MNQH7", dt.date(2026, 12, 3)) == "MNQ 03-27")


def rt_checks(tmp):
    """Red team D9 (2026-12-03): a hanging Hyperprop never stalls the bot; a read blip never flattens; ids masked."""
    import time as _t
    clock = Clock(ts(10, 0))
    fake = FakeHyperprop(clock)
    t3 = os.path.join(tmp, "rt")
    os.makedirs(t3)
    ad = make(t3, clock, fake)
    ad.tick()
    bot = types.SimpleNamespace(adapter=None, accts=types.SimpleNamespace(accounts=[types.SimpleNamespace(adapter=ad)]))
    fake.hang, fake.hang_cap = True, 0.2
    clock.t += HP.SNAP_STALE_S + 5
    w0 = _t.time()
    first = HH.hyperprop_opposite(1, bot)
    w1 = _t.time()
    n_calls = len(fake.calls)
    lat = []
    for _ in range(5):                     # five NinjaTrader entries + polls while Hyperprop still hangs
        a0 = _t.time()
        HH.hyperprop_opposite(1, bot)
        ad.tick()
        lat.append(_t.time() - a0)
    check("RT1. Hyperprop hangs: reads use a short timeout (<= 3 s), then the breaker answers at once (no network) and stays CLOSED",
          first and "unreadable" in first and max(fake.timeouts) <= 3.0 and len(fake.calls) == n_calls and max(lat) < 0.2
          and w1 - w0 < 1.5, (first, fake.timeouts, lat, len(fake.calls) - n_calls))
    r = ad.send(buy(ts(10, 1)))
    check("RT1b. an entry while the breaker is open: refused at once, nothing sent", not r.get("ok") and len(fake.calls) == n_calls, r)
    fake.hang = False
    clock.t += 61
    ad.tick()
    check("RT1c. after the breaker window the next poll reads again", ad.snap is not None and HH.hyperprop_opposite(1, bot) is None)

    # RT2: a read blip after the repair never flattens; positive evidence still does
    fake.no_bracket_next, fake.read_fail_after_set_bracket = True, True
    r = ad.send(buy(ts(10, 5)))
    held = dict(fake.positions)
    check("RT2. set-bracket sent, then the read blips: NOT flattened, marked unverified, alert", held and ad.legs
          and ad.legs[0]["status"] == "unprotected" and ad.legs[0].get("unverified_since") and not r.get("ok"), (r, held, ad.legs))
    fake.unreadable, fake.read_fail_after_set_bracket = False, False
    ad._cb_until = 0
    clock.t += 60
    ad.tick()
    check("RT2b. the next good read shows the stop working: protected, never flattened", ad.legs and ad.legs[0]["status"] == "protected"
          and fake.positions, ad.legs)
    for o in kids(fake, "stop_loss"):
        o["status"] = "cancelled"          # positive evidence: the stop is gone while reads work
    fake.set_bracket_fails = True
    clock.t += 60
    ad.tick()
    clock.t += 60
    ad.tick()
    check("RT2c. stop gone while reads work and the repair is refused: flattened", not fake.positions and not ad.legs, ad.legs)
    fake.set_bracket_fails = False

    # RT3: ids masked
    ad._note_problem(f"order 7f3a2b1c-9d4e-4f6a-8b2c-1e5d7a9c3b60 on {fake.acct} refused")
    red = HP.redact(f"acct {fake.acct} key hpp_AB/CD+EF=12 token " + (ad._tok or {}).get("token", ""))
    check("RT3. UUIDs / the account id masked in order_problem and redact(); the live key and token scrubbed by value",
          fake.acct not in json.dumps(ad.order_problem) and "7f3a2b1c-9d4e" not in json.dumps(ad.order_problem)
          and fake.acct not in red and "hpp_AB" not in red and "eyJfake" not in red, (ad.order_problem, red))
    check("RT4. KEY_RE accepts hpp_ + any non-space chars", HP.KEY_RE.match("hpp_AB/CD+EF=12") and not HP.KEY_RE.match("hpp_ab cd"))


def d3_checks(tmp):
    """Red team D3 (2026-12-03): wrong entry id never cancels a stop; other accounts' orders never count; a late fill is adopted."""
    clock = Clock(ts(10, 0))
    fake = FakeHyperprop(clock)
    t4 = os.path.join(tmp, "d3")
    os.makedirs(t4)
    ad = make(t4, clock, fake)
    # D3-1: the submit answer names the STOP child as the order
    fake.submit_echo = "stop"
    fake.partial_next = 2                 # the entry stays partly filled: the pending path runs on later ticks
    r = ad.send(buy(ts(9, 58)))
    for _ in range(3):
        clock.t += 60
        ad.tick()
    stops = kids(fake, "stop_loss")
    cancels = [c for c in fake.calls if c[1] == "/order/cancel"]
    rest = [o for o in fake.entries() if o["quantity"] == 3 and o["filled_quantity"] == 2]
    check("D3-1. the submit answer names the stop child: never taken as the entry, the stop is never cancelled; the entry's"
          " unfilled rest IS cancelled after the timeout",
          stops and rest and rest[0]["status"] == "cancelled" and all(c[2]["order_id"] not in {o["id"] for o in fake.orders.values() if o.get("bracket_type")} for c in cancels)
          and ad.legs and ad.legs[0]["hp_entry"] != stops[0]["id"], (r, cancels, ad.legs))
    fake.submit_echo = None
    ad.send({"side": "exit", "reason": "x"})
    # D3-2: another account's working stop on the same contract never protects our fill
    other = {"id": "11111111-1111-4111-8111-111111111111", "account_id": "00000000-0000-4000-8000-0000000000ff", "contract": C,
             "side": "sell", "quantity": 3, "filled_quantity": 0, "order_type": "stop", "bracket_type": "stop_loss", "status": "working",
             "stop_price": 24990.0}
    fake.extra_orders = [other]
    fake.no_bracket_next, fake.set_bracket_fails = True, True
    r = ad.send(buy(ts(10, 5)))
    check("D3-2. no stop of OUR account (another account's stop at the same price): never 'protected', flattened",
          not r.get("ok") and not fake.positions and not ad.legs, (r, ad.legs))
    fake.set_bracket_fails = False
    fake.extra_orders = [{**other, "id": "22222222-2222-4222-8222-222222222222", "account_id": None}]
    r = ad.send(buy(ts(10, 10)))
    check("D3-2b. an /orders row with no account_id: the read is unscoped -> no entry (fail closed)",
          not r.get("ok") and "account" in r.get("error", "") and not fake.positions, r)
    fake.extra_orders = []
    clock.t += HP.BREAKER_S + 1
    # D3-3: answer lost, the order executes only after the 50 s window: adopted, its bracket verified
    fake.lose_answer, fake.delay_until = 3, clock.t + 90
    r3 = ad.send(buy(ts(10, 15)))
    clock.t += 60
    ad.tick()
    gone = not ad.legs
    clock.t += 40
    ad.tick()
    check("D3-3. the order shows up after the leg was retired 'never reached': the position is adopted and its stop verified",
          gone and ad.legs and ad.legs[0]["status"] == "protected" and ad.legs[0]["entry_t"] == ts(10, 15) and fake.positions
          and ts(10, 15) in ad.entries_day.get("ts", []), (r3, ad.legs, list(ad.history)[-1].get("closed"), fake.positions))
    fake.delay_until = None
    ad.send({"side": "exit", "reason": "x"})

    # D3-4: LIT's entry never reached Hyperprop; ATLAS (same account, own adapter) enters the same side: LIT never adopts it
    atl = make(t4, clock, fake, nt_state_path=os.path.join(t4, "ninjatrader_state_acctr.json"))
    fake.net_fail, fake.net_fail_path = 3, "/order"
    ad.send(buy(ts(10, 25)))
    fake.net_fail_path = None
    clock.t += 60
    ad.tick()
    retired = not ad.legs
    ra = atl.send(buy(ts(10, 26)))
    clock.t += 60
    ad.tick()
    atl.tick()
    check("D3-4. LIT's lost entry + ATLAS's own entry (same side, same account): only ATLAS manages it, LIT never adopts it",
          retired and ra.get("ok") and not ad.legs and atl.legs and atl.legs[0]["status"] == "protected", (ra, ad.legs, atl.legs))
    atl.send({"side": "exit", "reason": "x"})
    atl.release_lock()

    # D3-5: LIT's entry never reached; the owner buys by hand 10 min later: never adopted, alert only
    fake.net_fail, fake.net_fail_path = 3, "/order"
    ad.send(buy(ts(10, 30)))
    fake.net_fail_path = None
    clock.t += 60
    ad.tick()
    clock.t += 540
    fake.hand_trade("buy", 3)
    n_alert = len(ad.alerts)
    ad.tick()
    check("D3-5. a hand BUY of the same size after LIT gave up on its entry: never adopted / managed by the bot",
          not ad.legs and fake.positions, (ad.legs, ad.alerts[n_alert:]))
    fake.positions.clear()


def use_slot_checks(tmp):
    p = os.path.join(tmp, "rapid.json")
    blocks = {"rapid": {"account": NAME, "armed": True, "plan": "mffu_rapid_eod_25k"}}
    rp = types.SimpleNamespace(SLOTS=("rapid",), slot_path=lambda sl: p, read=lambda path: blocks.get("rapid"),
                               save=lambda b, path: blocks.__setitem__("rapid", dict(b)), slot_no=lambda sl: 1)
    old = HP.ALLOW_PATH
    HP.ALLOW_PATH = os.path.join(tmp, "allow2.json")
    try:
        r = HP.use_slot(NAME, "00000000-0000-4000-8000-000000000009", rapid_mod=rp)
        b1 = dict(blocks["rapid"])
        bad = HP.use_slot(NAME, "not-a-uuid", rapid_mod=rp)
        back = HP.use_slot(NAME, remove=True, rapid_mod=rp)
        check("18. --use routes the slot to Hyperprop DISARMED (even if it was armed), --unuse puts it back; bad id refused",
              r["ok"] and b1["broker"] == "hyperprop" and b1["armed"] is False and NAME not in HP.allowed(HP.ALLOW_PATH)
              and back["ok"] and "broker" not in blocks["rapid"] and not bad["ok"], (r, b1, back))
    finally:
        HP.ALLOW_PATH = old


def trade_home_checks():
    from engine import trade_home as T
    added, used = [], []
    orig = HP.use_slot
    HP.use_slot = lambda name, *a, **k: used.append(name) or {"ok": True, "say": f"[OK] Rapid #1 routes to Hyperprop, NOT armed."}
    asks = iter(["H", "2", ""])
    out = []
    try:
        ok, line = T.add_flow(ask=lambda q: next(asks), out=out.append, run=lambda a: 0, unseen={},
                              hp_ids=["00000000-0000-4000-8000-00000000ff01", "00000000-0000-4000-8000-00000000abcd"],
                              add_fn=lambda k, n: added.append((k, n)) or {"ok": True, "say": "[OK] Rapid added"}, infer=lambda n, b: {},
                              check_fn=lambda n, k: (k == "rapideod25", f"[OK] checked {k}"))
    finally:
        HP.use_slot = orig
    asks2 = iter(["SOME-NT-NAME", "8"])
    ok2, l2 = T.add_flow(ask=lambda q: next(asks2), out=lambda *_: None, run=lambda a: 0, unseen={}, hp_ids=[],
                         add_fn=lambda k, n: added.append((k, n)) or {"ok": True}, infer=lambda n, b: {})
    check("19. TRADE_HOME add -> H -> pick 2 (= ..abcd) -> Enter (plan 8 marked): a Rapid 25K routed to Hyperprop, HELD, ids masked;"
          " plan 8 on a typed Name refused",
          not ok2 and "type H" in l2 and any("2 = ..abcd" in x for x in out) and ok and added == [("rapideod25", "00000000-0000-4000-8000-00000000abcd")] and used == ["00000000-0000-4000-8000-00000000abcd"]
          and any("NOT armed" in x for x in out) and not any("00000000abcd" in x for x in out), (ok, line, out))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_hp_")
    try:
        run(tmp)
        use_slot_checks(tmp)
        rt_checks(tmp)
        d3_checks(tmp)
        trade_home_checks()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nhyperprop adapter: {sum(RES)}/{len(RES)} " + ("ALL PASS" if all(RES) else "FAILED"))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
