"""The owner's pause with "keepalive": true (owner 2026-12-22: "Don't take trades at all" + "Keep the accounts alive with
the keep-alive trades"): every strategy entry stays blocked, ONLY the 7-day keep-alive (engine/keepalive.py) gets through.

  a. engine/entry_pause: the flag is stored strictly (only the bool true), allows_keepalive only for an ACTIVE flagged pause,
     an old file without the key = no keep-alive (as before), problem() / active() unchanged.
  b. no strategy passes a flagged pause: guards.entry_problems (LIT), guards._owner_blocks default (ATLAS account_b /
     account_c), multi_account bot_block (the extra accounts), blitz_lane.paused, of_lane.paused; only keepalive.py may
     call _owner_blocks with include_pause.
  c. the keep-alive end to end (fake NinjaTrader): no flag = blocked; flag = 1 MNQ placed; expired = placed; flag + kill /
     remote flatten / clock / presence still block.
  d. the remote "pause" command: keepalive true -> flag + "the 7-day keep-alive still runs"; "true" string / 1 / missing -> off.

Run: python -X utf8 -m tests.test_keepalive_pause
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import entry_pause as EP  # noqa: E402
from engine import guards as G  # noqa: E402
from engine import keepalive as K  # noqa: E402
from tests.test_keepalive import PX, Bot, Env, hook, replay, ts  # noqa: E402

RESULTS = []
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else f"  -> {detail!r}"), flush=True)


T9 = ts(2026, 11, 20, 9)                      # the pause is set Fri 09:00 ET, "tomorrow" = until Sat 00:00 ET
T_IN = ts(2026, 11, 20, 15, 33, 2)            # inside the keep-alive window


# ------------------------------------------------------------------------------------------------ a. the file
def t_file():
    print("a. entry_pause: the keepalive flag", flush=True)
    tmp = tempfile.mkdtemp(prefix="le_kap_")
    try:
        p = os.path.join(tmp, "entry_pause.json")
        r = EP.set_pause("tomorrow", now=T9, path=p)
        check("default set_pause: keepalive false in the record, allows_keepalive False, problem/active as before",
              r["ok"] and r["keepalive"] is False and EP.load(p)["keepalive"] is False and not EP.allows_keepalive(p, T9 + 60)
              and EP.active(T9 + 60, p) and "paused by you" in str(EP.problem(types.SimpleNamespace(state_path=os.path.join(tmp, "live_state.json")), T9 + 60)), r)
        r = EP.set_pause("tomorrow", now=T9, path=p, keepalive=True)
        check("keepalive=True: stored true, allows_keepalive True while active, problem() STILL gives the pause reason",
              r["keepalive"] is True and EP.allows_keepalive(p, T9 + 60)
              and "paused by you" in str(EP.problem(types.SimpleNamespace(state_path=os.path.join(tmp, "live_state.json")), T9 + 60)), r)
        check("expired flagged pause: allows_keepalive False (no pause at all = normal)",
              not EP.allows_keepalive(p, r["until"] + 1) and EP.active(r["until"] + 1, p) is None)
        for v in ("true", 1, "yes", [True], None):
            r = EP.set_pause("tomorrow", now=T9, path=p, keepalive=v)
            check(f"keepalive={v!r} (not the bool true): stored false, no keep-alive", r["keepalive"] is False
                  and not EP.allows_keepalive(p, T9 + 60), r)
        with open(p, "w", encoding="utf-8") as fh:       # an old file, written before the flag existed
            json.dump({"until": T9 + 86400, "label": "tomorrow", "set_t": T9, "src": "phone", "id": "x"}, fh)
        check("old pause file (no 'keepalive' key): blocks the keep-alive like before, still an active pause",
              not EP.allows_keepalive(p, T9 + 60) and EP.active(T9 + 60, p))
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({"until": T9 + 86400, "label": "tomorrow", "keepalive": "true"}, fh)
        check("a hand-edited file with keepalive \"true\" (string): no keep-alive", not EP.allows_keepalive(p, T9 + 60))
        check("no file / broken file: allows_keepalive False", not EP.allows_keepalive(os.path.join(tmp, "none.json"), T9))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ b. no strategy passes
def t_strategies():
    print("b. a keepalive-flagged pause still blocks LIT, ATLAS, the extra accounts, BLITZ and the OF lane", flush=True)
    env = Env()
    try:
        bot = Bot(env.tmp, env.adapter(), env.now)
        bot._note_error = lambda *a, **k: None
        bot.day_pnl_routed = lambda: 0.0
        env.now[0] = T_IN
        EP.set_pause("tomorrow", now=T9, path=EP.path_for(bot), keepalive=True)
        check("guards._owner_blocks (default, as LIT / account_b / account_c call it): the pause is in it",
              any("paused by you" in x for x in G._owner_blocks(bot, {}, T_IN)))
        check("guards._owner_blocks include_pause=False leaves it out (the keep-alive's call only)",
              not any("paused by you" in x for x in G._owner_blocks(bot, {}, T_IN, include_pause=False)))
        ent = {"entry_t": T_IN - 60, "side": 1, "entry": PX, "stop": PX - 20, "target": PX + 40}
        act = {"side": "buy", "qty": 1, "stop": PX - 20, "target": PX + 40}
        try:
            pr = G.entry_problems(bot, ent, act, 1, T_IN, c={}, s={})
            check("guards.entry_problems (LIT's own account): blocked by the flagged pause",
                  any("paused by you" in str(x) for x in pr), pr)
        except Exception as e:  # noqa: BLE001
            check("guards.entry_problems (LIT's own account): blocked by the flagged pause", False, repr(e))
        from engine import multi_account as MA
        acct = types.SimpleNamespace(bot=bot, _note=lambda *a, **k: None, trade_check=lambda ent: None)
        try:
            why = MA.AccountRouter.bot_block(acct, dict(ent, tf="5m"), T_IN, state={})
        except Exception as e:  # noqa: BLE001
            why = repr(e)
        check("multi_account AccountRouter.bot_block (the extra accounts' LIT copies): blocked by the flagged pause",
              "paused by you" in str(why), why)
        root = env.tmp
        os.makedirs(os.path.join(root, "data"), exist_ok=True)
        EP.set_pause("tomorrow", now=T9, path=os.path.join(root, "data", EP.NAME), keepalive=True)
        from engine import blitz_lane, of_lane
        check("blitz_lane.paused + of_lane.paused: blocked by the flagged pause",
              "paused by you" in str(blitz_lane.paused(root, T_IN)) and "paused by you" in str(of_lane.paused(root, T_IN)))
        callers = []
        for d, _, fs in os.walk(os.path.join(ROOT, "engine")):
            for f in fs:
                if f.endswith(".py"):
                    src = open(os.path.join(d, f), encoding="utf-8").read()
                    if re.search(r"include_pause\s*=", src) or "allows_keepalive(" in src:
                        callers.append(f)
        check("only keepalive.py (and the defining guards.py / entry_pause.py) touch include_pause / allows_keepalive",
              sorted(set(callers)) == ["entry_pause.py", "guards.py", "keepalive.py"], sorted(set(callers)))
    finally:
        env.done()


# ------------------------------------------------------------------------------------------------ c. the keep-alive
def t_keepalive():
    print("c. the keep-alive end to end (fake NinjaTrader)", flush=True)
    keep_clock = G.clock_problem

    def run(mut, flag=True, set_t=T9, until="tomorrow"):
        env = Env()
        hook(env)
        try:
            bot = Bot(env.tmp, env.adapter(), env.now)
            bot._note_error = lambda *a, **k: None
            if flag is not None:
                EP.set_pause(until, now=set_t, path=EP.path_for(bot), keepalive=flag)
            mut(bot)
            replay(env, bot, ts(2026, 11, 20, 15), ts(2026, 11, 20, 16, 20))
            told = [p.get("body", "") for k, p in env.alerts if "did not go through" in p.get("title", "")]
            return env.entries(), told
        finally:
            G.clock_problem = keep_clock
            K.ALERT_HOOK = None
            env.done()

    e, told = run(lambda b: None, flag=False)
    check("pause WITHOUT the flag: no order, 'your pause blocks the keep-alive' (as today)",
          not e and told and "your pause blocks the keep-alive" in told[0], (e, told))
    e, told = run(lambda b: None, flag=True)
    check("pause WITH the flag: the 1 MNQ keep-alive goes through", len(e) == 1 and not told, (e, told))
    e, told = run(lambda b: None, flag=False, set_t=ts(2026, 11, 19, 9), until="tomorrow")
    check("expired pause (ran out at 00:00 ET): normal, the keep-alive goes through", len(e) == 1, (e, told))
    e, told = run(lambda b: None, flag=None)
    check("no pause: the keep-alive goes through", len(e) == 1, (e, told))
    e, told = run(lambda b: setattr(b, "kill", True))
    check("flag + kill switch: no order", not e, e)
    e, told = run(lambda b: setattr(b, "_no_entries_day", "2026-11-20"))
    check("flag + remote flatten ('no new entries today'): no order", not e and told and "flattened remotely" in told[0], (e, told))

    def clock(b):
        G.clock_problem = lambda bot, c: "PC clock 9.0 s behind internet time (max 5 s)"
    e, told = run(clock)
    check("flag + PC clock guard: no order", not e and told and "PC clock" in told[0], (e, told))
    e, told = run(lambda b: b.cfg.update(guards={"presence_required": True, "presence_hours": 12}))
    check("flag + presence check-in missing: no order ('your stop blocks the keep-alive (no check-in')",
          not e and told and "no check-in" in told[0] and "paused by you" not in told[0], (e, told))

    def startup(b):
        b._startup_ok = None
        b.adapter.startup_problems = lambda: ["NinjaTrader connection not confirmed yet"]
    e, told = run(startup)
    check("flag + startup reconcile not passed: no order (STARTUP DISARMED)", not e and told and "STARTUP DISARMED" in told[0],
          (e, told))
    e, told = run(lambda b: setattr(b, "day_pnl_routed", lambda: -1200.0))
    check("flag + LIT's soft daily loss: no order", not e and told and "soft daily loss" in told[0], (e, told))


# ------------------------------------------------------------------------------------------------ d. the remote command
def t_remote():
    print("d. the remote 'pause' command: keepalive strict bool", flush=True)
    from engine import remote_ctl as rc
    tmp = tempfile.mkdtemp(prefix="le_kap_rc_")
    try:
        p = os.path.join(tmp, "entry_pause.json")
        stub = types.SimpleNamespace(pause_path=p, presence_path=os.path.join(tmp, "presence.jsonl"),
                                     bot=types.SimpleNamespace(state={}, running=True))
        now = ts(2026, 12, 22, 12)
        for v, want in ((True, True), ("true", False), (1, False), ("missing", False), (False, False)):
            c = {"cmd": "pause", "until": "2027-01-05", "id": "t"}
            if v != "missing":
                c["keepalive"] = v
            st, text = rc.RemoteControl._owner(stub, "pause", c, now)
            d = EP.load(p) or {}
            ok = st == "done" and d.get("keepalive") is want and EP.allows_keepalive(p, now + 60) is want \
                and (("the 7-day keep-alive still runs" in text) is want) and "no new entries until" in text
            check(f"pause keepalive={v!r}: flag {want}, the reply {'says' if want else 'does not say'} the keep-alive runs",
                  ok, (st, text, d))
        st, text = rc.RemoteControl._owner(stub, "resume_entries", {"cmd": "resume_entries"}, now)
        check("resume_entries lifts a flagged pause", "pause lifted" in text and EP.load(p) is None, text)
        EP.set_pause("2027-01-05", now=now, path=p, keepalive=True)
        hb = rc._extras(tmp, now)
        check("heartbeat pause block carries keepalive true", (hb.get("pause") or {}).get("keepalive") is True, hb)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    t_file()
    t_strategies()
    t_keepalive()
    t_remote()
    bad = [n for n, ok in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(bad)}/{len(RESULTS)} passed" + (f"; FAILED: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
