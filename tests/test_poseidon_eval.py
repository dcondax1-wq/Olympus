"""w1211 of-live: the POSEIDON eval lane (engine/poseidon_eval.py) on a fake NinjaTrader (engine.ninjatrader._FakeNT), a fake bot
and a fake extra account (temp folders; the account is a Sim name so the adapter's live gate is never involved; nothing real).
  a. OFF by default: no switch / no harness block = no lane, nothing read beyond the switch; live.py calls it only when a
     switch exists; the switch needs the exact typed phrase (Claude never writes it)
  b. a fresh HC signal -> ONE market bracket: stop = the rule's stop, target 2R, size = min($ risk, 40% room) / 1 micro's loss
  c. never chased / never twice: a stale signal (> 75 s after the bar close), another day's, the same signal again
  d. every guard refuses with a plain reason: one position (LIT holds, a LIT entry pending, ATLAS holds, NinjaTrader shows a
     position on the account), quiet days (LIT / ATLAS traded today), 1 a day / 3 a week, no hedging (an opposite position on
     another account; unreadable = refused), news, kill, entry cut, size 0 (HC's wide stop at $100), room unknown,
     PLAN.md's stop rule (sum <= -$300, room < $400)
  e. exits: the bracket's target / stop fill closes the trade, $ after costs, booked in the account's shared book (closes);
     the kill switch closes an open trade
  f. wiring: live.py (tick hook, lock release, kill), multi_account.sharers (LIT sees POSEIDON as the other strategy)
    python -X utf8 -m tests.test_poseidon_eval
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
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


class Acc:
    def __init__(self, nd, name="Sim101"):
        self.id, self.name, self.open_t, self.lock = "z25b", name, None, None
        self.adapter = type("A", (), {"legs": []})()
        self.n_today, self.news, self.room, self.shs = 0, None, 1000.0, []

    def disabled_reason(self):
        return None

    def entries_today(self, day):
        return self.n_today

    def in_news(self, now):
        return self.news

    def state(self, day, mode=None):
        return None if self.room is None else {"room": self.room}

    def sharers(self):
        return list(self.shs)


class Accts:
    def __init__(self, nd, acc):
        self.nd, self.accounts, self.k = nd, [acc], False

    def adapter_cfg(self, acc):
        d = os.path.dirname(self.nd)
        return {"adapter": "ninjatrader", "sym": "NQ", "nt_account": acc.name, "nt_contract": "micro", "nt_folder": self.nd,
                "params": {"max_micros": 40, "flat_mod": 955}, "nt_session_from": 0, "nt_all_hours": True,
                "nt_file_tag": f"{acc.id}_", "nt_state_path": os.path.join(d, f"ninjatrader_state_{acc.id}.json"),
                "nt_audit_log": os.path.join(d, f"ninjatrader_oif_{acc.id}.log")}

    def killed(self):
        return self.k


class Bot:
    def __init__(self, td, nd, block):
        self.state_path = os.path.join(td, "live_state.json")
        self.cfg = {"poseidon": block} if block is not None else {}
        self.acc = Acc(nd)
        self.accts = Accts(nd, self.acc)
        self.kill, self.state, self.logs = False, {"price": None}, []

    def _log(self, kind, msg):
        self.logs.append((kind, msg))

    def _note_error(self, msg):
        self.logs.append(("error", msg))


def rig(td, block=None, clock=None):
    from engine.ninjatrader import NinjaTraderAdapter, _FakeNT
    nd = os.path.join(td, "NinjaTrader 8")
    for s in ("incoming", "outgoing", "le_locks", "le_feed"):
        os.makedirs(os.path.join(nd, s), exist_ok=True)
    fake = _FakeNT(nd, price=21000.0)
    bot = Bot(td, nd, {"on": True, **(block or {})})
    now = [0.0]

    def fac(cfg):
        ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
        ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
        return ad
    return bot, fake, now, fac


def wed(h, m, s=0):
    return int(dt.datetime(2026, 12, 16, h, m, s, tzinfo=ET).timestamp())


def signal(td, rule="HC", d=1, stop=20980.0, t_sig=None, px=21000.0, day="2026-12-16"):
    t_sig = t_sig if t_sig is not None else wed(10, 25)
    os.makedirs(os.path.join(td, "data"), exist_ok=True)
    json.dump({"day": day, "rule": rule, "d": d, "stop": stop, "t_sig": t_sig, "entry_t": t_sig + 300, "decided_t": t_sig + 302,
               "model_px": px, "risk_pts": abs(px - stop)}, open(os.path.join(td, "data", "poseidon_signal.json"), "w"))


def lane_of(bot, fac, now_t):
    from engine import poseidon_eval as PE
    if not getattr(bot, "poseidon", None):
        bot.poseidon = {}
        bot.poseidon[bot.acc.id] = PE.PoseidonLane(bot, bot.acc, bot.cfg["poseidon"], adapter_factory=fac)
    return bot.poseidon[bot.acc.id]


def step(bot, fake, now, fac, t):
    from engine import poseidon_eval as PE
    now[0] = float(t)
    fake.process()
    x = lane_of(bot, fac, t)
    x.tick("NQ", t)
    fake.process()
    x.tick("NQ", t + 1)
    return x


def last_why(x):
    t = x.trades[-1] if x.trades else {}
    return t.get("status"), t.get("why")


def main():
    from engine import poseidon_eval as PE
    import io
    from contextlib import redirect_stdout
    # ---- a. OFF by default + the phrase
    with tempfile.TemporaryDirectory() as td:
        bot = Bot(td, os.path.join(td, "nt"), None)
        PE.sync_and_tick(bot, "NQ", wed(10, 30))
        check("a. no switch / no harness block -> no lane (OFF = today's bot)", bot.poseidon == {} and not bot.logs, bot.logs)
        r0 = PE.set_on("MFFU25K2", "yes", root=td)
        no_file = not os.path.exists(os.path.join(td, "data", PE.SWITCH))
        r1 = PE.set_on("MFFU25K2", "  i accept   live risk ", root=td)
        sw = PE.read_switch(td)
        r2 = PE.set_off(root=td)
        check("a. ON needs the exact typed phrase; then the switch names the account at $100 (PLAN.md step 2); OFF writes on:false",
              not r0["ok"] and no_file and r1["ok"] and sw.get("account") == "MFFU25K2" and sw.get("risk_usd") == 100.0
              and PE.read_switch(td) == {} and r2["ok"], (r0, r1, sw))
    with tempfile.TemporaryDirectory() as td:          # w1211 botland red team: a cfg key never arms a real-folder bot
        bot = Bot(td, os.path.join(td, "nt"), {"on": True, "account": "Sim101"})
        bot.cfg["poseidon"]["account"] = bot.acc.name
        bot.state_path = os.path.join(ROOT, "data", "live_state_tool_copy.json")   # a tool's bot in the PC's data folder
        PE.sync_and_tick(bot, "NQ", wed(10, 30))
        check("a. a start-cfg 'poseidon' block on a bot whose state is in the real data/ folder starts NO lane (only the owner's "
              "phrase-written switch can)", not bot.poseidon and not PE.harness_ok(bot), (bot.poseidon, bot.logs))
        bot.state_path = os.path.join(td, "live_state.json")
        check("a. the same block in a temp-folder harness is honoured (the rehearsals)", PE.harness_ok(bot))
    src = open(os.path.join(ROOT, "engine", "live.py"), encoding="utf-8").read()
    check("a. live.py: the hook runs only when a lane exists or the switch file exists (real bot) / the harness block (others)",
          'if getattr(self, "poseidon", None) or self._poseidon_switch():' in src
          and 'os.path.exists(os.path.join(DATA_DIR, "poseidon_eval.json"))' in src)
    # ---- b. one fresh HC signal -> one bracket
    with tempfile.TemporaryDirectory() as td:
        bot, fake, now, fac = rig(td)
        signal(td, stop=20980.0)                         # 20 pts: 1 micro loses 20*2 + 0.5 + 1.9 = $42.4 -> 2 micros at $100
        bot.state["price"] = 21000.0
        x = step(bot, fake, now, fac, wed(10, 30, 5))
        tr = x.trades[-1]
        o = fake.orders.get(tr.get("target_id") or "")
        st = fake.orders.get(tr.get("stop_id") or "")
        check("b. a fresh HC LONG -> ROUTED MARKET 2 MNQ (min($100, 40% of $1,000) / $42.4), stop = the rule's stop, target 2R "
              "from the fill", tr["status"] == "open" and tr["qty"] == 2 and tr.get("filled") == 2 and st and abs(st["stop"] - 20980.0) < 1e-9
              and o and abs(o["limit"] - (tr["fill_px"] + 2 * (tr["fill_px"] - 20980.0))) <= 0.25 + 1e-9, (tr, o, st, bot.logs[-3:]))
        n_files = len(fake.files)
        x.tick("NQ", wed(10, 30, 30))
        check("c. the same signal again -> never sent twice", len(fake.files) == n_files and len(x.trades) == 1, len(fake.files))
        # e. target fill closes it into the account's book
        fake.move(21000.0 + 2 * (tr["fill_px"] - 20980.0) + 1)
        fake.process()
        now[0] = wed(10, 45)
        x.tick("NQ", wed(10, 45))
        tr = x.trades[-1]
        check("e. the target fill closes it: +2R $ after $1.90 a micro, booked in closes (the account's shared book)",
              tr["status"] == "closed" and tr.get("why") == "target" and tr["pnl"] > 0 and x.closes and x.closes[-1][2] == tr["pnl"]
              and x.closes[-1][3] == "poseidon", (tr, x.closes))
        signal(td, rule="DF", d=-1, stop=21050.0, t_sig=wed(11, 0))
        x = step(bot, fake, now, fac, wed(11, 5, 5))
        check("d. 1 a day: a DF after today's HC trade is refused", last_why(x)[0] == "refused" and "max 1" in str(last_why(x)[1]),
              last_why(x))
        x.save()
        S = json.load(open(x.path))
        check("e. the lane's book is saved next to the bot's state (trades, closes, seen)", len(S["closes"]) == 1 and S["seen"], S)
    # ---- c. stale / other day
    with tempfile.TemporaryDirectory() as td:
        bot, fake, now, fac = rig(td)
        signal(td)
        x = step(bot, fake, now, fac, wed(10, 31, 20))   # 80 s after the 10:30 close of the 10:25 bar
        a = list(x.trades)
        signal(td, day="2026-12-15", t_sig=wed(10, 25) - 86400)
        x = step(bot, fake, now, fac, wed(10, 30, 5))
        check("c. a stale signal (> 75 s after the bar close) or yesterday's -> nothing (never chased)", not a and not x.trades
              and not fake.files[1:], (a, x.trades))
        signal(td)
        x = step(bot, fake, now, fac, wed(9, 0))                     # rehearsal find: a signal read BEFORE its bar closed
        check("c. a signal whose bar has not closed yet (now before 10:30) -> nothing", not x.trades, x.trades)
    # ---- d. the guards
    cases = []

    def guard(name, setup, want, block=None, stop=20980.0, rule="HC", d=1, px=21000.0):
        with tempfile.TemporaryDirectory() as td:
            bot, fake, now, fac = rig(td, block)
            bot.state["price"] = px
            signal(td, rule=rule, d=d, stop=stop, px=px)
            x = lane_of(bot, fac, wed(10, 30))
            setup(bot, x, td, fake)
            x = step(bot, fake, now, fac, wed(10, 30, 5))
            st, why = last_why(x)
            ok = st == "refused" and want in str(why) and not any(f[0].startswith("oif") and "PLACE" in " ".join(f[1]) for f in fake.files
                                                                 if f[1])
            cases.append((name, ok, why))
            x.adapter.release_lock()

    guard("LIT holds the account", lambda b, x, td, f: setattr(b.acc, "open_t", 1), "Zlarior (LIT) holds")
    guard("a LIT entry pending", lambda b, x, td, f: b.state.update(enter_now={"entry_t": 1}), "Zlarior entry is pending")
    sh = type("S", (), {"open_t": 5, "label": "ATLAS on Z25K2", "adapter": None, "entries_today": lambda self, d: 0})()
    guard("ATLAS holds the account", lambda b, x, td, f: b.acc.shs.append(sh), "ATLAS on Z25K2 holds")
    guard("quiet day: LIT traded today", lambda b, x, td, f: setattr(b.acc, "n_today", 1), "quiet days only: LIT")
    sh2 = type("S", (), {"open_t": None, "label": "ATLAS", "adapter": None, "entries_today": lambda self, d: 1})()
    guard("quiet day: ATLAS traded today", lambda b, x, td, f: b.acc.shs.append(sh2), "quiet days only: ATLAS")
    guard("news", lambda b, x, td, f: setattr(b.acc, "news", "CPI 10:30"), "news blackout")
    guard("kill", lambda b, x, td, f: setattr(b, "kill", True), "kill switch")
    guard("room unknown", lambda b, x, td, f: setattr(b.acc, "room", None), "room is unknown")
    guard("stop rule: room < $400", lambda b, x, td, f: setattr(b.acc, "room", 350.0), "room $350 is under $400")
    guard("stop rule: sum <= -$300", lambda b, x, td, f: x.closes.extend([["2026-12-10", 1, -150.0], ["2026-12-11", 2, -160.0]]),
          "sum on this account -$310")
    guard("size 0: HC's 150-pt stop at $100", lambda b, x, td, f: None, "size 0: 1 micro risks $302", stop=20850.0)

    def opp(b, x, td, f):
        with open(os.path.join(f.out, "MNQ 03-27_Sim999_position.txt"), "w") as fh:
            fh.write("SHORT;1;21000")
    guard("no hedging: Sim999 holds the other side", opp, "no hedging: Sim999")

    def mine(b, x, td, f):
        with open(os.path.join(f.out, "MNQ 03-27_Sim101_position.txt"), "w") as fh:
            fh.write("LONG;1;21000")
    guard("NinjaTrader shows a position on the account", mine, "one position per account")

    def week(b, x, td, f):
        x.trades += [{"day": d_, "status": "closed", "filled": 1, "pnl": 10.0, "entry_t": 1} for d_ in ("2026-12-14", "2026-12-15")] + \
            [{"day": "2026-12-15", "status": "closed", "filled": 1, "pnl": 10.0, "entry_t": 2}]
    guard("3 a week", week, "trades this week already (max 3)")
    for name, ok, why in cases:
        check(f"d. guard: {name} -> refused, no order sent ({why})", ok, why)
    with tempfile.TemporaryDirectory() as td:
        bot, fake, now, fac = rig(td)
        signal(td)
        x = lane_of(bot, fac, wed(10, 30))
        x.positions = lambda: (_ for _ in ()).throw(OSError("locked"))
        bot.state["price"] = 21000.0
        x = step(bot, fake, now, fac, wed(10, 30, 5))
        check("d. NinjaTrader positions unreadable -> refused (the hedge check fails closed)", "fails closed" in str(last_why(x)[1]),
              last_why(x))
        x.adapter.release_lock()
    with tempfile.TemporaryDirectory() as td:
        bot, fake, now, fac = rig(td)
        bot.state["price"] = 21000.0
        signal(td, t_sig=wed(15, 50))
        x = step(bot, fake, now, fac, wed(15, 55, 5))
        check("d. after the 15:55 entry cut -> refused", "entry cut" in str(last_why(x)[1]), last_why(x))
        x.adapter.release_lock()
    # ---- e. kill closes an open trade
    with tempfile.TemporaryDirectory() as td:
        bot, fake, now, fac = rig(td)
        bot.state["price"] = 21000.0
        signal(td)
        x = step(bot, fake, now, fac, wed(10, 30, 5))
        was_open = x.open_t is not None
        bot.kill = True
        now[0] = wed(10, 40)
        x.tick("NQ", wed(10, 40))
        fake.process()
        x.tick("NQ", wed(10, 40, 5))
        pos = [v for v in fake.pos.values() if v[0]]
        check("e. the kill switch closes POSEIDON's open trade (NinjaTrader flat, the trade booked)",
              was_open and x.open_t is None and not pos and x.trades[-1]["status"] == "closed", (was_open, x.trades[-1], pos))
        x.adapter.release_lock()
    # ---- e. LIT has priority: a LIT entry on the account closes POSEIDON first (multi_account calls yield_to_lit)
    with tempfile.TemporaryDirectory() as td:
        bot, fake, now, fac = rig(td)
        bot.state["price"] = 21000.0
        signal(td)
        x = step(bot, fake, now, fac, wed(10, 30, 5))
        was_open = x.open_t is not None
        now[0] = wed(10, 50)
        bot.state["price"] = 21010.0
        ok1 = x.yield_to_lit(-1, "NQ", wed(10, 50), any_side=True)
        fake.process()
        ok2 = ok1 or x.yield_to_lit(-1, "NQ", wed(10, 50, 30), any_side=True)
        pos = [v for v in fake.pos.values() if v[0]]
        tr = x.trades[-1]
        check("e. LIT has priority: yield_to_lit closes POSEIDON's position at market, True once flat, booked at the bot's price",
              was_open and ok2 and not pos and tr["status"] == "closed" and tr.get("exit_est") and abs(tr["exit_px"] - 21010.0) < 1e-9,
              (was_open, ok1, ok2, pos, tr))
        check("e. yield_to_lit with nothing open -> True at once (LIT never waits on a flat POSEIDON)",
              x.yield_to_lit(1, "NQ", wed(11, 0)) is True)
        x.adapter.release_lock()
    with tempfile.TemporaryDirectory() as td:
        bot, fake, now, fac = rig(td)
        bot.state["price"] = 21000.0
        signal(td)
        x = step(bot, fake, now, fac, wed(10, 30, 5))
        same_side = x.yield_to_lit(1, "NQ", wed(10, 40))            # a LONG elsewhere while POSEIDON is LONG: no hedge
        still = x.open_t is not None and [v for v in fake.pos.values() if v[0]]
        pv = x.prov
        check("e. another account entering the SAME side (any_side false) -> True, POSEIDON kept; prov gives its side",
              same_side is True and still and list(pv.values()) == [{"dir": 1}], (same_side, still, pv))
        x.adapter.release_lock()
    # ---- f. wiring
    ma = open(os.path.join(ROOT, "engine", "multi_account.py"), encoding="utf-8").read()
    check("f. multi_account.sharers adds POSEIDON on its account (one position, one shared book for LIT)",
          'getattr(getattr(self.router, "bot", None), "poseidon", None)' in ma)
    check("f. live.py: POSEIDON's adapter lock released on stop; its open trade closed by the kill / phone flatten",
          '(getattr(self, "poseidon", None) or {}).values()]:' in src and 'px_.adapter.kill(scope="account")' in src)
    ab = open(os.path.join(ROOT, "engine", "account_b.py"), encoding="utf-8").read()
    check("f. priority LIT > ATLAS > POSEIDON wired: live._hedge_clear asks POSEIDON, ATLAS's _c_yield closes it first, "
          "multi_account.others_opposite sees it", 'self._rapid_atlases() + list((getattr(self, "poseidon", None) or {}).values())' in src
          and 'px_.yield_to_lit(d, sym, now, px=px, any_side=same)' in ab
          and 'rows += [(o, getattr(o, "label", "POSEIDON")) for o in (getattr(b, "poseidon", None) or {}).values()]' in ma)
    lane = open(os.path.join(ROOT, "engine", "of_lane.py"), encoding="utf-8").read()
    check("f. the signal comes from engine/of_lane.hd_step (its own process); the server never summarizes ticks",
          "PE.write_signal(" in lane and "summary_of" not in open(os.path.join(ROOT, "engine", "poseidon_eval.py")).read())
    from engine import of_grad as G
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        json.dump({"closes": [{"day": "2026-12-14", "t": 1, "pnl": -150.0, "R": -1.0, "id": "H|x|HC", "rule": "HC"}]},
                  open(os.path.join(td, "data", "of_lane_state.json"), "w"))
        og = G.tiny(td)
    check("f. the PC status block ck.og counts POSEIDON's practice trades apart (h = 1, lane A n = 0), still small",
          og.get("h") == 1 and og.get("n") == 0 and len(json.dumps(og, separators=(",", ":"))) <= 160, og)
    with redirect_stdout(io.StringIO()):
        rc = PE.main(["--status"])
    check("f. CLI --status works and never needs the phrase", rc == 0)
    import subprocess                              # w1211 botland red team: the switch can never arrive through git (public repo)
    names = ["data/poseidon_eval.json", "data/poseidon_signal.json", "data/poseidon_state_acc1.json", "data/of_lane_seed.json",
             "data/of_lane.json"]
    try:
        out = subprocess.run(["git", "check-ignore"] + names, cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.split()
    except Exception as e:  # noqa: BLE001
        out = [f"git failed: {e}"]
    check("g. POSEIDON's switch / signal / book and the Sim lane seed are gitignored (never pulled onto the PC, never pushed)",
          sorted(out) == sorted(names), out)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
