"""ARGUS health watch (engine/argus.py, night-argus 2026-12-10; docs/ARGUS.md). Pure functions, temp folders, fake processes:
never the real NinjaTrader, never the network.

  a. the session clock: weekend, the 17:00-18:00 break, a CME holiday, liquid / london / quiet thresholds, a reopen counts from 18:00
  b. condition(): every signal on its own (NinjaTrader gone, bars late by hour, DISCONNECTED, server down, disk, clock, accounts),
     the FROZEN feed (NinjaTrader connected, no bar > 5 min: the Dec 9 20:43-22:35 ET case) as its own cause
  c. step(): the Dec 9 replay (NinjaTrader closed 20:10 ET) with auto-recovery OFF: DATA_STALE -> RECOVERY_PENDING -> HUMAN, a shadow
     "would open" in the log, the time without bars counted
  d. auto-recovery ON: NinjaTrader opened once (fake launch) -> RECOVERING -> RECONCILING -> HEALTHY; every unsafe case holds
     (open position, working order, unreadable orders, old snapshot, never seen running, budget, bot off, NinjaTrader running)
  e. ORDER_CONNECTION_LOST -> HUMAN after 20 min; RECONCILING timeout -> DEGRADED; market close ends an outage; day roll; sleep gap
  f. readers on temp folders: connections, working orders, positions, accounts; the version comes from engine/pc_checklist
  j. the frozen feed: DATA_STALE -> HUMAN at 10 min; the recovery check NAMES it ("SAFE to restart by hand" / "do NOT restart"),
     flag on or off, and never launches or closes anything
  k. tools/pc_report: "pr" rides the 2 ext parts; what they cut whole rides the rotating 3rd part on every 3rd ext post
  g. tiny() size + shape; evaluate() writes only on a real run; LE_ARGUS=0; the switch file
  h. tools/pc_report: reporter.ag in the core post (under the size cap, kept by the last-resort cut); the action never from the keeper
  i. static safety: no kill / taskkill / order words in engine/argus.py; launch_nt is the only Popen

  python -X utf8 -m tests.test_argus
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import argus as A  # noqa: E402

ET = ZoneInfo("America/New_York")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:400]}"), flush=True)


def ts(y, mo, d, h, mi, s=0):
    return int(dt.datetime(y, mo, d, h, mi, s, tzinfo=ET).timestamp())


def obs_ok(now, **kw):
    """A healthy look: NinjaTrader up, bars just closed, accounts fresh, connected, server + bot running, disk + clock fine."""
    m1 = now - now % 60 - 60                        # the last completed 1m bar's OPEN (closed at the top of this minute)
    m5 = now - now % 300 - 300
    o = {"t": now, "nt": True, "b1": m1, "b5": m5, "bsrc": "nt", "hb_b1": m1, "hb_b5": m5, "ac": now - 20, "ac_mt": now - 20,
         "cn": {"up": 1, "down": 0}, "hb_t": now - 30, "hb_age": 30, "hb_every": 60, "hb_run": True, "hb_stale": False, "srv": True,
         "disk": 120.0, "clock": 0.2, "run": True, "entry": False, "pos": "flat", "audit": None}
    o.update(kw)
    return o


def obs_nt_gone(now, since, **kw):
    """NinjaTrader closed at `since`: no new bar or account row after it, its process gone."""
    m1 = since - since % 60 - 60
    o = obs_ok(now, nt=False, b1=m1, b5=since - since % 300 - 300, ac=since - 30, ac_mt=since - 30, hb_b1=m1)
    o.update(kw)
    return o


# ------------------------------------------------------------------------------------------------ a. session clock
def t_session():
    s = A.session(ts(2026, 12, 12, 12, 0))                                  # Saturday
    check("a. Saturday noon = weekend, closed", s["kind"] == "weekend" and not s["open"], s)
    check("a. Friday 17:05 ET = weekend", A.session(ts(2026, 12, 11, 17, 5))["kind"] == "weekend")
    check("a. Sunday 17:59 ET = weekend, Sunday 18:00 = open (quiet)", A.session(ts(2026, 12, 13, 17, 59))["kind"] == "weekend"
          and A.session(ts(2026, 12, 13, 18, 0))["kind"] == "quiet")
    check("a. Wednesday 17:30 ET = the daily break", A.session(ts(2026, 12, 9, 17, 30))["kind"] == "break")
    check("a. Christmas Day 2026 (Fri 12-25) 10:00 ET = holiday", A.session(ts(2026, 12, 25, 10, 0))["kind"] == "holiday", A.session(ts(2026, 12, 25, 10, 0)))
    check("a. Christmas Eve 2026 14:00 ET (after the 13:15 early halt) = holiday", A.session(ts(2026, 12, 24, 14, 0))["kind"] == "holiday")
    s = A.session(ts(2026, 12, 9, 10, 0))
    check("a. Wednesday 10:00 ET = liquid (warn 90 s, stale 180 s), reopened Tue 18:00 ET", s["kind"] == "liquid" and s["stale"] == 180
          and s["open_t"] == ts(2026, 12, 8, 18, 0), s)
    check("a. 05:00 ET = london (stale 300 s)", A.session(ts(2026, 12, 9, 5, 0))["stale"] == 300)
    s = A.session(ts(2026, 12, 9, 20, 10))
    check("a. 20:10 ET = quiet overnight (stale 600 s), open since 18:00 ET today", s["kind"] == "quiet" and s["stale"] == 600
          and s["open_t"] == ts(2026, 12, 9, 18, 0), s)
    s = A.session(ts(2026, 7, 15, 18, 30))
    check("a. summer (EDT): the reopen is 18:00 New York time, not UTC-5", s["open_t"] == ts(2026, 7, 15, 18, 0)
          and dt.datetime.fromtimestamp(s["open_t"], dt.timezone.utc).hour == 22, s)
    now = ts(2026, 12, 9, 18, 3)
    age = A.bar_age(ts(2026, 12, 9, 16, 59), 60, now, A.session(now)["open_t"])
    check("a. 18:03 ET with the last bar from 16:59: age counted from the 18:00 reopen (180 s), not the break", age == 180, age)
    check("a. day_of: 18:00 ET starts the next trading day", A.day_of(ts(2026, 12, 9, 18, 0)) == "2026-12-10"
          and A.day_of(ts(2026, 12, 9, 17, 59)) == "2026-12-09")


# ------------------------------------------------------------------------------------------------ b. condition
def t_condition():
    now = ts(2026, 12, 9, 10, 0, 20)
    check("b. healthy look = ok", A.condition(obs_ok(now), now)[0] == "ok", A.condition(obs_ok(now), now))
    k = A.condition(obs_ok(now, nt=False), now)
    check("b. NinjaTrader gone in an open market = stale, cause nt", k[:2] == ("stale", "nt"), k)
    k = A.condition(obs_ok(now, b1=now - 300), now)               # closed 240 s ago in the liquid hours
    check("b. liquid: last 1m bar 240 s old = stale, cause data", k[:2] == ("stale", "data"), k)
    k = A.condition(obs_ok(now, b1=now - 200), now)               # 140 s: late, not stale
    check("b. liquid: 140 s = degraded (bars late)", k[:2] == ("degraded", "data"), k)
    q = ts(2026, 12, 9, 21, 0, 20)
    k = A.condition(obs_ok(q, b1=q - 460, cn=None), q)            # 400 s in the overnight quiet, no connection file
    check("b. overnight quiet: 400 s (connection unknown) = degraded only (a quiet minute is not an outage)", k[0] == "degraded", k)
    k = A.condition(obs_ok(q, b1=q - 760, cn=None), q)
    check("b. overnight quiet: 700 s (connection unknown) = stale, cause data", k[:2] == ("stale", "data"), k)
    dec9 = ts(2026, 12, 9, 20, 49)                                # Dec 9: last bar 20:43 ET, NinjaTrader reconnected, price stuck
    k = A.condition(obs_ok(dec9, b1=ts(2026, 12, 9, 20, 43), px=26796.5), dec9)
    check("b. FROZEN: NinjaTrader CONNECTED but no 1m bar for 5 min 0 s... not yet (> 5 min needed)", k[1] != "frozen", k)
    k = A.condition(obs_ok(dec9 + 30, b1=ts(2026, 12, 9, 20, 43), px=26796.5), dec9 + 30)
    check("b. FROZEN: NinjaTrader CONNECTED, no 1m bar for 5 min 30 s (overnight) = stale, its own cause 'frozen', names the price",
          k[:2] == ("stale", "frozen") and "26796.5" in k[2] and "CONNECTED".lower() in k[2].lower(), k)
    k = A.condition(obs_ok(now, b1=now - 420), now)
    check("b. FROZEN in the liquid hours too (6 min, connected)", k[:2] == ("stale", "frozen"), k)
    k = A.condition(obs_ok(now, b1=now - 420, cn={"up": 0, "down": 1}), now)
    check("b. DISCONNECTED + no bars = stale data, not frozen (NinjaTrader's own reconnect first)", k[:2] == ("stale", "data"), k)
    br = ts(2026, 12, 9, 17, 30)
    k = A.condition(obs_ok(br, b1=br - 3600, nt=True), br)
    check("b. the 17:00 break: an hour-old bar is not stale", k[0] == "ok", k)
    k = A.condition(obs_ok(br, nt=False), br)
    check("b. the break: NinjaTrader closed while the bot should run = degraded (nt)", k[:2] == ("degraded", "nt"), k)
    k = A.condition(obs_ok(now, nt=False, pos="open"), now)
    check("b. NinjaTrader gone + an open position = unsafe (HUMAN at once)", k[:2] == ("unsafe", "nt"), k)
    k = A.condition(obs_ok(now, cn={"up": 0, "down": 1}), now)
    check("b. connection file DISCONNECTED (bars fresh) = order_lost", k[:2] == ("order_lost", "order_conn"), k)
    k = A.condition(obs_ok(now, cn={"up": 0, "down": 1}, pos="open"), now)
    check("b. DISCONNECTED + open position = unsafe", k[:2] == ("unsafe", "order_conn"), k)
    k = A.condition(obs_ok(now, srv=False, entry=True), now)
    check("b. server down in entry hours = blocked (python)", k[:2] == ("blocked", "python"), k)
    k = A.condition(obs_ok(now, srv=False, entry=True, run=False), now)
    check("b. server down but the bot is off on purpose = not blocked", k[0] == "ok", k)
    k = A.condition(obs_ok(now, hb_run=False, entry=True), now)
    check("b. bot stopped in entry hours = blocked (bot)", k[:2] == ("blocked", "bot"), k)
    k = A.condition(obs_ok(now, disk=1.5), now)
    check("b. 1.5 GB free = degraded (storage, critical)", k[:2] == ("degraded", "storage") and "critical" in k[2], k)
    k = A.condition(obs_ok(now, clock=-3.4), now)
    check("b. clock 3.4 s off = degraded (clock)", k[:2] == ("degraded", "clock"), k)
    k = A.condition(obs_ok(now, ac=now - 900, ac_mt=now - 900), now)
    check("b. accounts.csv 15 min old while bars fresh = degraded (order_conn)", k[:2] == ("degraded", "order_conn"), k)
    k = A.condition(obs_ok(now, ac=now - 5 * 86400, ac_mt=now - 5 * 86400), now)
    check("b. accounts.csv not written for days (writer off) = not a fault", k[0] == "ok", k)
    k = A.condition(obs_ok(now, b1=None, b5=None, hb_b1=now - 900, hb_age=30), now)
    check("b. no NinjaTrader bar file: the fresh heartbeat's own bar time speaks (stale)", k[:2] == ("stale", "data"), k)
    k = A.condition(obs_ok(now, b1=None, b5=None, hb_b1=now - 900, hb_age=3000, srv=False, entry=True), now)
    check("b. ... an OLD heartbeat never speaks for the bars (server down = blocked, not stale)", k[:2] == ("blocked", "python"), k)


# ------------------------------------------------------------------------------------------------ c. Dec 9 replay, recovery OFF
def _run(tmp, prev, o, now, flag=False, ext=()):
    rec, ev = A.step(prev, o, now, flag=flag, ext_opens=ext)
    A._write_json(os.path.join(tmp, A.STATE_REL), rec)
    A.append_incidents(tmp, ev)
    return rec, ev


def _ctx(rows_t, **kw):
    c = {"windows": True, "exe": True, "run_ok": None, "ext_opens": [], "orders": lambda: 0, "bot_flat": lambda: None,
         "rows": {"ACCT-A": {"name": "ACCT-A", "t": rows_t, "unrealized": 0.0}, "Sim101": {"name": "Sim101", "t": rows_t, "unrealized": 0.0}}}
    c.update(kw)
    return c


def t_dec9_off():
    tmp = tempfile.mkdtemp(prefix="argus_c_")
    try:
        t0 = ts(2026, 12, 9, 20, 9)
        rec, _ = _run(tmp, {}, obs_ok(t0), t0)
        check("c. 20:09 ET healthy, NinjaTrader seen running", rec["state"] == A.HEALTHY and rec["nt_seen"] == t0, rec)
        close = ts(2026, 12, 9, 20, 10)
        t1 = close + 60
        rec, ev = _run(tmp, rec, obs_nt_gone(t1, close), t1)
        check("c. 20:11 NinjaTrader gone = DATA_STALE (nt), one incident", rec["state"] == A.DATA_STALE and rec["cause"] == "nt"
              and len(ev) == 1 and rec["day"]["n"] == 1 and rec["day"]["cz"] == {"nt": 1}, (rec, ev))
        for m in range(2, 12):
            rec, ev = _run(tmp, rec, obs_nt_gone(close + 60 * m, close), close + 60 * m)
        check("c. 20:21 (10 min in DATA_STALE) = RECOVERY_PENDING, no new incident counted", rec["state"] == A.PENDING and rec["day"]["n"] == 1, rec)
        env = {"LE_PR_T_NT": "0", "LE_ARGUS_RECOVER": "0"}
        launched = []
        res = A.maybe_recover(tmp, env=env, now=close + 690, ctx=_ctx(t0 - 20), launch=lambda: launched.append(1) or True)
        rec = A.read_state(tmp)
        check("c. recovery OFF: shadow check passes -> 'would', nothing launched, hold says off", res and res["act"] == "would"
              and not launched and "off" in (rec.get("hold") or ""), (res, rec.get("hold")))
        res2 = A.maybe_recover(tmp, env=env, now=close + 720, ctx=_ctx(t0 - 20), launch=lambda: launched.append(1) or True)
        inc = A.read_incidents(tmp, 50)
        check("c. the shadow 'would_open_nt' is logged once per outage", sum(1 for e in inc if e.get("act") == "would_open_nt") == 1
              and res2["act"] == "would", inc)
        for m in range(12, 22):
            rec, ev = _run(tmp, A.read_state(tmp), obs_nt_gone(close + 60 * m, close), close + 60 * m)
        check("c. 20:31 (20 min, no automatic path) = HUMAN_ACTION_REQUIRED with the reason", rec["state"] == A.HUMAN
              and "auto-recovery is off" in rec["why"] and rec["day"]["n"] == 1, rec)
        check("c. 20 min without bars counted (ds = 1200 s: 20:11 -> 20:31)", rec["day"]["ds"] == 1200, rec["day"])
        back = ts(2026, 12, 9, 22, 10)                               # the owner reopened it: bars again
        o = obs_ok(back, hb_t=back - 400)                            # the bot's heartbeat still from before
        rec, ev = _run(tmp, rec, o, back)
        check("c. bars back = RECONCILING until the bot confirms", rec["state"] == A.RECONCILING and rec["back_t"] == back, rec)
        rec, ev = _run(tmp, rec, obs_ok(back + 60, hb_t=back + 30), back + 60)
        check("c. the bot's heartbeat after the return, feed fresh = HEALTHY", rec["state"] == A.HEALTHY and rec["cause"] is None, rec)
        inc = A.read_incidents(tmp, 50)
        tos = [e.get("to") for e in inc if e.get("to")]
        check("c. incident log: every state change in order", tos == [A.DATA_STALE, A.PENDING, A.HUMAN, A.RECONCILING, A.HEALTHY], tos)
        tiny = A.tiny(rec, obs_ok(back + 60), back + 60)
        check("c. the status block counts today's outage minutes + incidents by cause", tiny["d"][1] == 1 and tiny["d"][2] == {"nt": 1}
              and tiny["d"][0] >= 1100, tiny)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ d. recovery ON
def _pending(tmp, flag=True, pos="flat", ext=()):
    t0 = ts(2026, 12, 9, 20, 9)
    rec, _ = _run(tmp, {}, obs_ok(t0), t0, flag=flag)
    close = ts(2026, 12, 9, 20, 10)
    for m in range(1, 12):
        rec, _ = _run(tmp, rec, obs_nt_gone(close + 60 * m, close, pos=pos), close + 60 * m, flag=flag, ext=ext)
    return rec, t0, close


def t_recover_on():
    tmp = tempfile.mkdtemp(prefix="argus_d_")
    env = {"LE_PR_T_NT": "0", "LE_ARGUS_RECOVER": "1"}
    try:
        rec, t0, close = _pending(tmp)
        check("d. ON: 10 min stale with NinjaTrader gone = RECOVERY_PENDING ('opens at the next check')", rec["state"] == A.PENDING
              and "opens NinjaTrader" in rec["why"], rec)
        launched = []
        res = A.maybe_recover(tmp, env=env, now=close + 690, ctx=_ctx(t0 - 20), launch=lambda: launched.append(1) or True)
        rec = A.read_state(tmp)
        check("d. ON + every account flat: NinjaTrader opened ONCE -> RECOVERING, the attempt recorded", res["act"] == "open_nt"
              and launched == [1] and rec["state"] == A.RECOVERING and rec["acts"] == [close + 690], (res, rec))
        res = A.maybe_recover(tmp, env=env, now=close + 710, ctx=_ctx(t0 - 20), launch=lambda: launched.append(1) or True)
        check("d. while RECOVERING nothing is opened again", res is None and launched == [1], res)
        rec, _ = _run(tmp, rec, obs_nt_gone(close + 720, close, nt=True), close + 720, flag=True)
        check("d. NinjaTrader starting, bars not yet back = RECOVERING", rec["state"] == A.RECOVERING, rec)
        b = close + 840
        rec, _ = _run(tmp, rec, obs_ok(b, hb_t=b - 200), b, flag=True)
        check("d. bars back = RECONCILING", rec["state"] == A.RECONCILING, rec)
        rec, _ = _run(tmp, rec, obs_ok(b + 60, hb_t=b + 50), b + 60, flag=True)
        check("d. bot confirms = HEALTHY", rec["state"] == A.HEALTHY, rec)
        inc = A.read_incidents(tmp, 50)
        check("d. incident log has the open_nt action", any(e.get("act") == "open_nt" for e in inc), inc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    def held(name, ctx_kw=None, flag_env="1", pos="flat", nt="0", expect=None, ext=(), prep=None):
        tmp = tempfile.mkdtemp(prefix="argus_h_")
        try:
            rec, t0, close = _pending(tmp, pos=pos, ext=ext)
            if prep:
                prep(tmp, rec)
            launched = []
            c = _ctx(t0 - 20, **(ctx_kw or {}))
            res = A.maybe_recover(tmp, env={"LE_PR_T_NT": nt, "LE_ARGUS_RECOVER": flag_env}, now=close + 690, ctx=c,
                                  launch=lambda: launched.append(1) or True)
            st = A.read_state(tmp)
            ok = not launched and (res is None or res["act"] != "open_nt") and (expect is None or expect in (res or {}).get("why", "") + str(st.get("hold")))
            check("d. held: " + name, ok, (res, st.get("state"), st.get("hold")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    held("open position at NinjaTrader's last snapshot (unrealized -$85)", {"rows": {"ACCT-A": {"t": ts(2026, 12, 9, 20, 9) - 20, "unrealized": -85.0}}},
         expect="open or unknown P&L")
    held("unknown unrealized on an account", {"rows": {"ACCT-A": {"t": ts(2026, 12, 9, 20, 9) - 20, "unrealized": None}}}, expect="unknown P&L")
    held("a working order file at NinjaTrader", {"orders": lambda: 1}, expect="still working")
    held("order files unreadable", {"orders": lambda: None}, expect="working orders unknown")
    held("the bot's own files say a trade may be open", {"bot_flat": lambda: "an open NinjaTrader bracket (ninjatrader_state.json)"}, expect="not proven flat")
    held("no account snapshot at all", {"rows": {}}, expect="no account snapshot")
    held("snapshot older than NinjaTrader's last running minute", {"rows": {"ACCT-A": {"t": ts(2026, 12, 9, 19, 0), "unrealized": 0.0}}}, expect="older than")
    held("the bot is not meant to run (stopped on purpose)", {"run_ok": "the bot was stopped on purpose (no data/autostart.json)"}, expect="on purpose")
    held("NinjaTrader is running (never restarted)", nt="1", expect="never restarts")
    held("not Windows", {"windows": False}, expect="Windows only")
    held("NinjaTrader.exe missing", {"exe": False}, expect="not found")
    held("restart budget: self-heal opened NinjaTrader twice this hour", {"ext_opens": [ts(2026, 12, 9, 20, 0), ts(2026, 12, 9, 20, 15)]},
         expect="budget")

    def never_seen(tmp, rec):
        rec = dict(rec)
        rec["nt_seen"] = None
        A._write_json(os.path.join(tmp, A.STATE_REL), rec)
    held("NinjaTrader never seen running by ARGUS (positions unknown)", prep=never_seen, expect="never saw")

    tmp = tempfile.mkdtemp(prefix="argus_u_")
    try:
        rec, t0, close = _pending(tmp, pos="open")
        check("d. NinjaTrader gone with an open position = HUMAN at once (protection unconfirmed)", rec["state"] == A.HUMAN
              and rec["cause"] == "nt" and "open position" in rec["why"], rec)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp = tempfile.mkdtemp(prefix="argus_b_")                     # the budget: 2 opens an hour, then HUMAN
    try:
        rec, t0, close = _pending(tmp)
        n = 0
        t = close + 600
        for i in range(3):
            res = A.maybe_recover(tmp, env={"LE_PR_T_NT": "0", "LE_ARGUS_RECOVER": "1"}, now=t + 60, ctx=_ctx(t0 - 20),
                                  launch=lambda: True)
            n += int(bool(res) and res["act"] == "open_nt")
            rec = A.read_state(tmp)
            for m in range(2, 13):                                 # NinjaTrader closes again at once: still no bars for 11 min
                rec, _ = _run(tmp, rec, obs_nt_gone(t + 60 * m, close), t + 60 * m, flag=True)
            t += 720
        check("d. budget: NinjaTrader closing again -> at most 2 opens in the hour, then HUMAN (restart budget used)",
              n == 2 and rec["state"] == A.HUMAN and "budget" in rec["why"], (n, rec))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp = tempfile.mkdtemp(prefix="argus_r_")                     # opened, NinjaTrader runs but sends no bars (log-in window)
    try:
        rec, t0, close = _pending(tmp)
        A.maybe_recover(tmp, env={"LE_PR_T_NT": "0", "LE_ARGUS_RECOVER": "1"}, now=close + 690, ctx=_ctx(t0 - 20), launch=lambda: True)
        rec = A.read_state(tmp)
        for m in range(12, 32):
            rec, _ = _run(tmp, rec, obs_nt_gone(close + 60 * m, close, nt=True, cn=None), close + 60 * m, flag=True)
        check("d. opened but no bars after the wait, not connected (log-in window?) = HUMAN 'NinjaTrader runs but sends no bars'",
              rec["state"] == A.HUMAN and "sends no bars" in rec["why"], rec)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp = tempfile.mkdtemp(prefix="argus_o_")                     # the bot is off: report only, never escalates
    try:
        t0 = ts(2026, 12, 9, 20, 9)
        rec, _ = _run(tmp, {}, obs_ok(t0, run=False), t0)
        close = ts(2026, 12, 9, 20, 10)
        for m in range(1, 40):
            rec, _ = _run(tmp, rec, obs_nt_gone(close + 60 * m, close, run=False), close + 60 * m, flag=True)
        check("d. the bot off on purpose: DATA_STALE only (never PENDING / HUMAN), says nothing is done", rec["state"] == A.DATA_STALE
              and "nothing is done" in rec["why"], rec)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ e. other paths
def t_other():
    now = ts(2026, 12, 9, 10, 0)
    rec, ev = A.step({}, obs_ok(now, cn={"up": 0, "down": 1}), now)
    check("e. DISCONNECTED = ORDER_CONNECTION_LOST", rec["state"] == A.ORDER_LOST and rec["cause"] == "order_conn", rec)
    for m in range(1, 21):
        rec, ev = A.step(rec, obs_ok(now + 60 * m, cn={"up": 0, "down": 1}), now + 60 * m)
    check("e. ... 20 min later = HUMAN_ACTION_REQUIRED (one incident, not two)", rec["state"] == A.HUMAN and rec["day"]["n"] == 1, rec)
    rec, ev = A.step(rec, obs_ok(now + 1300, cn={"up": 0, "down": 1}), now + 1300)
    check("e. ... and stays HUMAN while still DISCONNECTED", rec["state"] == A.HUMAN, rec)
    rec, ev = A.step(rec, obs_ok(now + 1360), now + 1360)
    check("e. connected again = HEALTHY", rec["state"] == A.HEALTHY, rec)

    t = ts(2026, 12, 9, 9, 0)
    rec, _ = A.step({}, obs_ok(t), t)
    rec, _ = A.step(rec, obs_ok(t + 600, b1=t + 600 - 400), t + 600)                 # stale (liquid)
    rec, _ = A.step(rec, obs_ok(t + 660, hb_t=t + 100), t + 660)                      # back, bot silent
    for m in range(2, 18):
        rec, _ = A.step(rec, obs_ok(t + 600 + 60 * m, hb_t=t + 100), t + 600 + 60 * m)
    check("e. bars back but the bot never confirms for 15 min = DEGRADED (python)", rec["state"] == A.DEGRADED and rec["cause"] == "python", rec)

    t = ts(2026, 12, 9, 16, 50)
    rec, _ = A.step({}, obs_ok(t, nt=False), t)
    check("e. 16:50 NinjaTrader gone = DATA_STALE", rec["state"] == A.DATA_STALE, rec)
    br = ts(2026, 12, 9, 17, 1)
    rec, _ = A.step(rec, obs_ok(br, nt=False), br)
    check("e. the 17:00 break ends the outage (no RECONCILING, out_t cleared) = DEGRADED nt", rec["state"] == A.DEGRADED
          and rec["out_t"] is None, rec)

    d0 = ts(2026, 12, 9, 17, 58)
    r0 = {"state": A.HEALTHY, "day": {"d": "2026-12-09", "ds": 900, "n": 4, "cz": {"data": 4}}, "last_t": d0 - 60}
    rec, _ = A.step(r0, obs_ok(ts(2026, 12, 9, 18, 1)), ts(2026, 12, 9, 18, 1))
    check("e. 18:00 ET starts a new day's counts", rec["day"] == {"d": "2026-12-10", "ds": 0, "n": 0, "cz": {}}, rec["day"])

    t = ts(2026, 12, 9, 21, 0)
    r0 = {"state": A.DATA_STALE, "cause": "nt", "out_t": t - 300, "last_t": t - 7200, "since": t - 300,
          "day": {"d": "2026-12-10", "ds": 0, "n": 1, "cz": {"nt": 1}}}
    rec, _ = A.step(r0, obs_nt_gone(t, t - 7500), t)
    check("e. a 2-hour gap between looks (PC asleep) is not counted as outage time", rec["day"]["ds"] == 0, rec["day"])


# ------------------------------------------------------------------------------------------------ f. readers
def t_readers():
    tmp = tempfile.mkdtemp(prefix="argus_f_")
    try:
        check("f. no sha reader of its own: the version is engine/pc_checklist.version (ck.up already posts it)",
              not hasattr(A, "read_sha") and (A.version(ROOT) is None or re.fullmatch(r"[0-9a-f]{7}", A.version(ROOT) or "")),
              A.version(ROOT))
        nt = os.path.join(tmp, "nt")
        og = os.path.join(nt, "outgoing")
        os.makedirs(og)
        os.makedirs(os.path.join(nt, "le_feed"))
        w = lambda n, x: open(os.path.join(og, n), "w").write(x)   # noqa: E731
        w("Rithmic for MFFU.txt", "CONNECTED")
        w("Old feed.txt", "DISCONNECTED\n")
        w("LE1765300000stop.txt", "WORKING;0;0")
        w("LE1765300000tgt.txt", "CANCELLED;0;0")
        w("0123456789abcdef0123456789abcdef.txt", "ACCEPTED;0;0")
        w("4471.txt", "FILLED;2;25000.25")
        w("MNQ 03-27 Globex_ACCT-A_Position.txt", "FLAT;0;0")
        check("f. connections: CONNECTED / DISCONNECTED files counted, order files never opened", A.connections(nt) == {"up": 1, "down": 1},
              A.connections(nt))
        check("f. working orders: WORKING + ACCEPTED live, CANCELLED / FILLED / position files not", A.working_orders(nt) == 2, A.working_orders(nt))
        check("f. no folder: connections None, working orders None (unknown, never 0)", A.connections("") is None and A.working_orders(None) is None
              and A.working_orders(os.path.join(tmp, "none")) is None)
        now = ts(2026, 12, 9, 20, 0)
        open(os.path.join(nt, "le_feed", "accounts.csv"), "w").write(
            f"name,time,cash,realized,unrealized,netliq\nACCT-A,{now - 30},51565,0,0,\nSim101,{now - 30},100000,0,0,\nOLD-B,{now - 9000},25000,0,-40,\n")
        rows, mt = A.read_accounts(nt)
        lr = A.latest_rows(rows)
        check("f. accounts.csv: rows parsed, the newest write only (an old account row ignored)", len(rows) == 3
              and sorted(r["name"] for r in lr) == ["ACCT-A", "Sim101"] and mt, (rows, lr))
        check("f. positions: FLAT file + unrealized 0 = flat", A.positions_open(nt, rows, now) == "flat", A.positions_open(nt, rows, now))
        w("MNQ 03-27 Globex_ACCT-A_Position.txt", "SHORT;2;25010.5")
        os.utime(os.path.join(og, "MNQ 03-27 Globex_ACCT-A_Position.txt"), (now, now))
        check("f. positions: a SHORT position file = open", A.positions_open(nt, rows, now) == "open")
        check("f. positions: nothing known = None", A.positions_open("", {}, now) is None)
        root = os.path.join(tmp, "root")
        os.makedirs(os.path.join(root, "data"))
        check("f. should_run: no autostart.json = False", A.should_run(root) is False)
        open(os.path.join(root, "data", "autostart.json"), "w").write("{}")
        check("f. should_run: autostart.json = True; + logs/supervisor.stop = False", A.should_run(root) is True and (
            os.makedirs(os.path.join(root, "logs"), exist_ok=True) or open(os.path.join(root, "logs", "supervisor.stop"), "w").close()
            or A.should_run(root) is False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ g. tiny + evaluate + switch
def t_tiny_eval():
    now = ts(2026, 12, 9, 10, 0, 20)
    rec, _ = A.step({}, obs_ok(now), now)
    tb = A.tiny(rec, obs_ok(now, audit="sleep,nic"), now)
    size = len(json.dumps(tb, separators=(",", ":")))
    check("g. tiny: state, session, 8 signals in SIG_ORDER, today's counts, switch, audit line, NO sha (ck.up has it); <= 200 bytes",
          tb["s"] == A.HEALTHY and tb["ss"] == "liquid" and len(tb["g"]) == len(A.SIG_ORDER) == 8 and "v" not in tb
          and tb["d"] == [0, 0, {}] and tb["r"] == 0 and tb["w"] == "sleep,nic" and size <= 200, (size, tb))
    big = A.tiny({"state": A.HUMAN, "cause": "order_conn", "since": now, "day": {"ds": 86400, "n": 99, "cz": {c: 9 for c in A.CAUSES}}},
                 obs_ok(now, audit="x" * 80), now)
    size = len(json.dumps(big, separators=(",", ":")))
    check("g. tiny worst case (longest state, every cause, long audit) stays under 300 bytes", size <= 300, (size, big))

    tmp = tempfile.mkdtemp(prefix="argus_g_")
    disk0 = A.disk_free_gb
    A.disk_free_gb = lambda root=None: 100.0                     # this sandbox's own disk is nearly full: not what is tested here
    try:
        snap = {"nt": True, "hb": None, "hb_age": None, "server": True, "entry_hours": False, "nt_folder": "",
                "ag_bars": {"m1": now - now % 60 - 60, "m5": now - now % 300 - 300, "src": "nt"}}
        out = A.evaluate(tmp, snap, now, env={}, write=False)
        check("g. evaluate (read-only): a block, nothing written", isinstance(out, dict) and out["s"] in A.STATES
              and not os.path.exists(os.path.join(tmp, "logs", "argus")), out)
        out = A.evaluate(tmp, snap, now, env={}, write=True)
        check("g. evaluate (real run): state.json written", os.path.isfile(os.path.join(tmp, A.STATE_REL)) and out["s"] == A.HEALTHY, out)
        snap2 = dict(snap, nt=False)
        A.evaluate(tmp, snap2, now + 60, env={}, write=True)
        inc = A.read_incidents(tmp)
        check("g. a state change appends an incident line (with the running version from pc_checklist)", inc and inc[-1]["to"] == A.DATA_STALE
              and inc[-1]["c"] == "nt" and "v" in inc[-1], inc)
        check("g. LE_ARGUS=0 = off (None)", A.evaluate(tmp, snap, now, env={"LE_ARGUS": "0"}) is None
              and A.maybe_recover(tmp, env={"LE_ARGUS": "0"}) is None)
        check("g. auto-recovery OFF by default", A.recover_flag(tmp, env={}) is False)
        A.set_recover(True, tmp)
        check("g. data/argus.json {recover: true} = on; LE_ARGUS_RECOVER=0 wins", A.recover_flag(tmp, env={}) is True
              and A.recover_flag(tmp, env={"LE_ARGUS_RECOVER": "0"}) is False)
        A.set_recover(False, tmp)
        check("g. --recover off = off again", A.recover_flag(tmp, env={}) is False)
        os.makedirs(os.path.join(tmp, "logs", "argus"), exist_ok=True)
        A._write_json(os.path.join(tmp, A.AUDIT_REL), {"t": now - 3600, "findings": [{"key": "sleep", "level": "warn"},
                                                                                     {"key": "disk", "level": "ok"}, {"key": "nic", "level": "bad"}]})
        check("g. audit line: the keys that need a look", A.audit_line(tmp, now) == "sleep,nic", A.audit_line(tmp, now))
        A._write_json(os.path.join(tmp, A.AUDIT_REL), {"t": now - 3600, "findings": [{"key": "sleep", "level": "ok"}]})
        check("g. audit line: all fine = ok; 9 days old = None", A.audit_line(tmp, now) == "ok" and A.audit_line(tmp, now + 9 * 86400) is None)
        p = os.path.join(tmp, A.INC_REL)
        with open(p, "a", encoding="utf-8") as fh:
            for i in range(A.INC_KEEP + 50):
                fh.write(json.dumps({"t": i, "pad": "x" * 400}) + "\n")
        A.append_incidents(tmp, [{"t": 1}])
        n = sum(1 for _ in open(p, encoding="utf-8"))
        check("g. the incident log is capped", n <= A.INC_KEEP // 2 + 1, n)
    finally:
        A.disk_free_gb = disk0
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ h. pc_report wiring
def t_pc_report():
    from tools import pc_report as PR
    now = ts(2026, 12, 9, 10, 0, 20)
    rec, _ = A.step({}, obs_ok(now), now)
    ag = A.tiny(rec, obs_ok(now), now)
    snap = {"t": now, "hb": None, "hb_t": now - 30, "hb_age": 30, "server": True, "nt": True, "market_open": True, "entry_hours": True,
            "mode": "Sim", "live": None, "ag": ag}
    out = PR.full(snap)
    check("h. full(): reporter.ag carries the ARGUS block", out["reporter"].get("ag") == ag, out.get("reporter"))
    core, exts = PR.split(out)
    check("h. split(): the public core keeps reporter.ag, under the size cap", core["reporter"].get("ag") == ag
          and PR._size(core) <= PR.MAX_STATUS_BYTES, core.get("reporter"))
    fat = dict(out)
    fat["board"] = {"lit": {"id": "lit", "waiting": "x" * 3000}, "lines": [{"text": "y" * 120}] * 3}
    fat["accounts"] = [{"id": f"a{i}", "name": "z" * 200, "eval": {}, "trades": [], "days": []} for i in range(10)]
    c2 = PR._fit_core(json.loads(json.dumps(fat)), PR.MAX_STATUS_BYTES)
    check("h. the last-resort core cut keeps reporter.ag", _get(c2, "reporter", "ag") == ag and PR._size(c2) <= PR.MAX_STATUS_BYTES,
          (PR._size(c2), list(c2)))
    sig0 = PR.core_sig(core)
    core2 = json.loads(json.dumps(core))
    core2["reporter"]["ag"]["g"][1] = 999
    check("h. the signal ages never change core_sig (no extra ntfy posts)", PR.core_sig(core2) == sig0)
    src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    i_keeper = src.find('if not a.dry_run and a.by != "keeper":')
    i_rec = src.find("_ag.maybe_recover(")
    # the end of main's full run: the hang alarm is cancelled, then the run lock is given back, then the card is printed
    m_fin = re.search(r"\n    finally:\n(?:        if hang is not None:\n            hang\.cancel\(\)\n)?        run_unlock\(lk\)\n    if not a\.quiet:\n        print\(card_text\(rec\[\"card\"\]\)\)", src)
    i_fin = m_fin.start() if m_fin else -1
    check("h. maybe_recover runs only in main's full run, after the dead-man, never from the keeper's tick, inside the run lock",
          0 < i_keeper < i_rec < i_fin and src.count("maybe_recover(") == 1, (i_keeper, i_rec, i_fin))
    check("h. --card / --dry-run never write ARGUS's record (argus_write=not dry; gather's default False)",
          "argus_write: bool = False" in src and src.count("argus_write=not dry") == 3)


# ------------------------------------------------------------------------------------------------ j. the frozen feed
def t_frozen():
    t0 = ts(2026, 12, 9, 20, 42)
    last = ts(2026, 12, 9, 20, 43)                               # the last 1m bar NinjaTrader wrote (OPEN 20:43, closed 20:44)

    def frozen(now, **kw):
        return obs_ok(now, b1=last, b5=ts(2026, 12, 9, 20, 40), hb_b1=last, ac=now - 20, px=26796.5, **kw)
    for flag_env, label in (("0", "OFF"), ("1", "ON")):
        tmp = tempfile.mkdtemp(prefix="argus_j_")
        try:
            rec, _ = _run(tmp, {}, obs_ok(t0), t0, flag=flag_env == "1")
            seen = []
            for m in range(1, 18):                                  # 20:44 + 1..17 min: connected, no bar, the price stuck
                now = last + 60 + 60 * m
                rec, ev = _run(tmp, rec, frozen(now), now, flag=flag_env == "1")
                seen.append((rec["state"], rec["cause"]))
            check(f"j. [{label}] frozen > 5 min = DATA_STALE (frozen), then HUMAN at 10 min with the hand-restart advice",
                  (A.DATA_STALE, "frozen") in seen and seen[-1] == (A.HUMAN, "frozen") and "restart NinjaTrader by hand" in rec["why"]
                  and (A.PENDING, "frozen") not in seen, (seen, rec.get("why")))
            now = last + 60 + 60 * 17 + 30
            launched = []
            res = A.maybe_recover(tmp, env={"LE_PR_T_NT": "1", "LE_ARGUS_RECOVER": flag_env}, now=now, ctx=_ctx(now - 40),
                                  launch=lambda: launched.append(1) or True)
            st = A.read_state(tmp)
            check(f"j. [{label}] every account flat: the check NAMES it ('SAFE to restart NinjaTrader by hand'), launches nothing",
                  res and res["act"] == "would_restart" and not launched and "SAFE to restart" in (st.get("hold") or ""), (res, st.get("hold")))
            inc = A.read_incidents(tmp, 50)
            check(f"j. [{label}] the incident log says would_restart_nt once", sum(1 for e in inc if e.get("act") == "would_restart_nt") == 1, inc)
            rec, _ = _run(tmp, st, frozen(now + 60), now + 60, flag=flag_env == "1")
            check(f"j. [{label}] the next look carries the named advice into the state's why", "SAFE to restart" in rec["why"], rec["why"])
            res = A.maybe_recover(tmp, env={"LE_PR_T_NT": "1", "LE_ARGUS_RECOVER": flag_env}, now=now + 90,
                                  ctx=_ctx(now - 40, orders=lambda: 1), launch=lambda: launched.append(1) or True)
            st = A.read_state(tmp)
            check(f"j. [{label}] a working order: 'do NOT restart NinjaTrader yet', still nothing launched",
                  res["act"] == "held" and "do NOT restart" in (st.get("hold") or "") and not launched, (res, st.get("hold")))
            res = A.maybe_recover(tmp, env={"LE_PR_T_NT": "0", "LE_ARGUS_RECOVER": flag_env}, now=now + 120, ctx=_ctx(now - 40),
                                  launch=lambda: launched.append(1) or True)
            check(f"j. [{label}] NinjaTrader gone meanwhile: the frozen check holds (not running)", res["act"] == "held" and not launched, res)
            b = now + 600
            rec, _ = _run(tmp, A.read_state(tmp), obs_ok(b, hb_t=b - 300), b, flag=flag_env == "1")
            check(f"j. [{label}] bars back (the owner restarted it) = RECONCILING", rec["state"] == A.RECONCILING, rec)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ k. pc_report ext: pr + rotating part
def t_ext_rot():
    from tools import pc_report as PR
    check("k. 'pr' rides right after k7 in EXT_ORDER, not in EXT_LAST", "pr" not in PR.EXT_LAST
          and PR.EXT_ORDER[PR.EXT_ORDER.index("k7") + 1] == "pr")
    fill = {k: {"f": "x" * n} for k, n in (("rc", 160), ("ck", 590), ("fl", 150), ("brd", 630), ("life", 350), ("mf", 720), ("k7", 660),
                                           ("fq", 300), ("board_trades", 560), ("at", 560), ("glance", 1000), ("kalshi_rewards", 180),
                                           ("kalshi_k1", 110), ("kalshi_live", 480), ("ap", 170), ("ofp", 260))}
    pr = {"v": 1, "a": [{"nm": f"Zlarior 50K #{i}", "s": "eval", "lv": "ok", "ps": 921, "rm": 2000, "dl": 1000, "mc": 40, "src": "nt",
                         "ln": f"Zlarior 50K #{i}: $921 to pass | floor $2,000 away | day loss $1,000 of $1,000 left"} for i in range(2, 5)]}
    tail = {"hd": {"hc": [1680, 0, 4], "dn": {"off_h": 3}}, "sh": {"free": 1, "line": "z" * 200}, "bf": {"f": "b" * 1300},
            "glog": ["g" * 80] * 5, "bx": {"f": "q" * 600}, "upd": [{"t": 1, "lvl": "ok", "k": "x", "txt": "y" * 100}] * 10}
    out = {"t": 1765400000, "v": 1, "kind": "le-live", **json.loads(json.dumps(fill)), "pr": pr, **json.loads(json.dumps(tail))}
    core, exts, rot = PR.split3(json.loads(json.dumps(out)))
    c2, e2 = PR.split(json.loads(json.dumps(out)))
    got = {k for e in exts for k in e.get("x", {})}
    rk = set((rot or {}).get("x", {}))
    check("k. a FULL ext (the Dec 9 shape): pr rides the 2 parts, pre-cut to the fields the phone cards read",
          "pr" in got and all(set(r) <= {"nm", "s", "lv", "ln", "ps", "rm", "nx", "pn", "pa"} for e in exts for r in e["x"].get("pr", {}).get("a", [])),
          [list(e["x"]) for e in exts])
    check("k. the blocks the 2 parts cut WHOLE ride the rotating 3rd part (part 2, rot 1), each post under the cap",
          rot and rot.get("part") == PR.EXT_PARTS and rot.get("rot") == 1 and {"upd", "sh", "hd"} <= rk and not (rk & got)
          and all(PR._size(x) <= PR.MAX_STATUS_BYTES for x in [core, *exts, rot]), (sorted(rk), sorted(got)))
    check("k. split() = split3()'s first two (every old caller unchanged)", json.dumps([c2, e2], sort_keys=True) == json.dumps([core, exts], sort_keys=True))
    small = {"t": 1765400000, "v": 1, "kind": "le-live", "rc": {"f": "x"}, "pr": json.loads(json.dumps(pr))}
    check("k. nothing cut = no rotating part", PR.split3(small)[2] is None)
    src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("k. run_once and fast_tick both post the rotating part (split3) and keep its count (x3_n) in last.json",
          src.count("split3(") >= 3 and src.count("x3_n") >= 6 and '"x3_n", "x3_t"' in src)
    wk = PR.day_budget("2026-12-01")
    check(f"k. ntfy day: {wk['core']} core + {wk['ext']} ext ({wk['rot']} rotating) + {wk['bars']} + {wk['events']} + {wk['datafeed']} = "
          f"{wk['total']} <= {PR.FAST_DAY_CAP}; + {PR.TRADE_ALERT_RESERVE} reserve <= {PR.NTFY_DAY_CAP}",
          wk["holds"] and wk["rot"] == wk["ext_runs"] // PR.ROT_EVERY and wk["total"] + 1 + PR.TRADE_ALERT_RESERVE <= PR.NTFY_DAY_CAP, wk)


def _get(o, *ks):
    for k in ks:
        o = o.get(k) if isinstance(o, dict) else None
    return o


# ------------------------------------------------------------------------------------------------ i. static safety
def t_static():
    src = open(os.path.join(ROOT, "engine", "argus", "__init__.py"), encoding="utf-8").read()
    code = "\n".join(ln.split("#", 1)[0] for ln in src.splitlines() if not ln.lstrip().startswith(("#", '"', "'")))
    bad = [w for w in ("taskkill", "kill(", ".kill", "terminate(", "kill_tree", "FLATTEN", "PLACE;", "CLOSEPOSITION", "oif_line",
                       "command.json", "live_model", "/api/live/start", "arm(") if w in code]
    check("i. engine/argus.py never kills, flattens, places, arms or touches live settings", not bad, bad)
    check("i. the only process ARGUS starts is NinjaTrader.exe (launch_nt) + the read-only tasklist", code.count("subprocess.Popen(") == 3
          and code.count("subprocess.run(") == 1 and "tasklist" in code, (code.count("subprocess.Popen("), code.count("subprocess.run(")))
    check("i. the doc names the switch, the rollback and the gate", all(w in src for w in ("OFF by default", "--recover off", "Sim accounts included",
                                                                                         "never restarted")))
    # red team 2026-12-10: a FAILED tasklist is unknown (never "NinjaTrader gone": the gate opens it only on a proven False); an ARGUS
    # open runs at normal priority (the report task's priority 7 is inherited otherwise); no audit after an open in the same task run
    check("i. tasklist: listed = True, exit 0 not listed = False, an ERROR / exit 1 = unknown (None)",
          A.tasklist_says(0, "NinjaTrader.exe   4242 Console   1   812,000 K") is True
          and A.tasklist_says(0, "INFO: No tasks are running which match the specified criteria.") is False
          and A.tasklist_says(1, "ERROR: The RPC server is unavailable.") is None and A.tasklist_says(1, "") is None)
    rep = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("i. launch_nt asks for NORMAL priority; pc_report skips the Windows audit in a run where ARGUS just opened NinjaTrader",
          code.count("0x00000020") == 2 and 'ag_res.get("act") == "open_nt"' in rep
          and rep.find('ag_res.get("act") == "open_nt"') < rep.find("_wa.maybe_run("))


def main() -> int:
    for fn in (t_session, t_condition, t_dec9_off, t_recover_on, t_other, t_readers, t_tiny_eval, t_pc_report, t_frozen, t_ext_rot,
               t_static):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{fn.__name__} raised {e.__class__.__name__}: {e}", False)
    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    for f in FAIL:
        print("FAILED:", f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
