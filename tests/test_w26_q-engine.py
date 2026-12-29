"""Emergency-path bug hunt 2026-12-26 (engine/live.py, ninjatrader.py, account_b.py, remote_ctl.py): one check per finding.
Every check marked with a finding id fails on the code before the fix. Offline: fake bots, a simulated NinjaTrader folder,
Sim names, temp files; no network, no real account, data/ is never written.

    python -X utf8 tests/test_w26_q-engine.py            (~10 s)
    LE_TEST_ROOT=<another checkout> python tests/test_w26_q-engine.py     (the same checks on other code, to see them fail)
"""
from __future__ import annotations

import re
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import types

ROOT = os.environ.get("LE_TEST_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import account_b as AB  # noqa: E402
from engine import entry_pause, guards, live  # noqa: E402
from engine import ninjatrader as NT  # noqa: E402
from engine import remote_ctl as rc  # noqa: E402

ET = NT.ET
RES = []
WED = dt.datetime(2026, 10, 21, 10, 5, tzinfo=ET).timestamp()
live.LiveBot._push_send = lambda self, *a, **k: None               # no phone notice from a test


def check(fid, name, ok, info=""):
    RES.append((fid, bool(ok)))
    print(f"{'ok  ' if ok else 'FAIL'} {fid:<3} {name}" + (f"  -> {str(info)[:300]}" if info and not ok else ""), flush=True)


def case(fn):
    """One case in its own temp folder; an exception is that case's failure, never the end of the run."""
    tmp = tempfile.mkdtemp(prefix="w26qe_")
    try:
        fn(tmp)
    except Exception as e:  # noqa: BLE001
        check(fn.__name__.split("_")[0].upper(), f"{fn.__name__}: no exception", False, f"{e.__class__.__name__}: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------- remote control
def ctl(tmp, hooks=None, now=WED, bot=None):
    notes = []
    b = bot or types.SimpleNamespace(running=True, cfg={"adapter": "ninjatrader"}, state={}, adapter=None, kill=False, health={},
                                     _open_routed=None)
    c = rc.RemoteControl(b, hooks={"beat": lambda: {"ok": True}, **(hooks or {})}, cwd=tmp, done_path=os.path.join(tmp, "remote_done.json"),
                         clock=lambda: now, notify=lambda t, m, k: notes.append((t, m)), log=lambda t: None, env={"LE_REMOTE": "1"})
    return c, notes


def cmd(name, i=1, now=WED, **kw):
    return {"id": f"{name}-{i}", "ts": now, "cmd": name, **kw}


def feed(c, texts, inbox=(), ok=True):
    """The control branch as fetched: no git, no network."""
    rc.fetch = lambda *a, **k: {"ok": ok, "text": json.dumps(texts), "commit": f"c{time.monotonic_ns()}", "inbox": list(inbox)}
    return c.tick()


def r1_kill_when_disk_full(tmp):
    real, calls = rc.save_done, []

    def broken(*a, **k):
        raise OSError(28, "No space left on device")
    c, notes = ctl(tmp, {"kill": lambda: calls.append(1) or {"ok": True}, "start": lambda b: calls.append("start") or {"ok": True}})
    rc.save_done = broken
    try:
        try:
            feed(c, cmd("kill"))
        except OSError:
            pass
        check("R1", "disk full: the phone's KILL still runs", calls == [1], calls)
        try:
            feed(c, cmd("kill"))
        except OSError:
            pass
        check("R1", "and only once, though its id could not be saved", calls == [1], calls)
        c.bot.running = False
        try:
            feed(c, cmd("start", account="paper"))
        except OSError:
            pass
        check("R1", "a start is not run then (after a restart it would run again), and the owner is told",
              calls == [1] and any("not run" in m for _, m in notes), (calls, notes))
    finally:
        rc.save_done = real


def r2_command_that_breaks_is_told(tmp):
    real = entry_pause.set_pause

    def broken(*a, **k):
        raise PermissionError("locked")
    entry_pause.set_pause = broken
    try:
        c, notes = ctl(tmp)
        try:
            feed(c, cmd("pause", until="tomorrow"))
        except PermissionError:
            pass
        check("R2", "a pause that could not be written: the owner hears it failed", any("NOT done" in m for _, m in notes), notes)
        last = rc.load_done(c.done_path)["done"]["pause-1"]["status"]
        check("R2", "its record says failed, not running", last == "failed", last)
    finally:
        entry_pause.set_pause = real


def r3_flatten_reports_every_account(tmp):
    r = {"ok": True, "had_position": False, "result": {}, "extras": [{"id": "account_b", "ok": False, "error": "x"}]}
    c, notes = ctl(tmp, {"flatten": lambda: r, "stop": lambda: {"ok": True}})
    out = feed(c, cmd("flatten"))
    check("R3", "another account not closed: flatten says so", out[0][2] == "failed" and "account_b" in out[0][3], out)
    out = feed(c, cmd("stop", now=WED) | {"now": True})
    check("R3", "the same for stop now", out[0][2] == "failed" and "account_b" in out[0][3], out)
    r["extras"] = [{"id": "account_b", "ok": True}, {"id": "of_lane", "ok": True}]
    out = feed(c, cmd("flatten", 2))
    check("R3", "only another account had a trade: 'position closed', not 'no open position'", "position closed" in out[0][3], out)
    r["extras"] = [{"id": "of_lane", "ok": True}]
    out = feed(c, cmd("flatten", 3))
    check("R3", "really flat still says 'no open position'", out[0][2] == "done" and "no open position" in out[0][3], out)


def r4_inbox_without_command_json(tmp):
    from tests.test_remote_ctl import git
    import subprocess
    from engine import autoupdate
    real = autoupdate.trusted_url
    autoupdate.trusted_url = lambda u: True
    try:
        bare, pc = os.path.join(tmp, "b.git"), os.path.join(tmp, "pc")
        subprocess.run(["git", "init", "-q", "--bare", bare], check=True)
        subprocess.run(["git", "init", "-q", pc], check=True)
        for a in (("remote", "add", "origin", bare), ("config", "user.name", "t"), ("config", "user.email", "t@t"),
                  ("checkout", "-q", "-b", "control")):
            git(pc, *a)
        os.makedirs(os.path.join(pc, "control", "inbox"))
        with open(os.path.join(pc, "control", "inbox", f"kill-{int(WED)}-a.json"), "w") as f:
            json.dump(cmd("kill"), f)
        git(pc, "add", "-A"), git(pc, "commit", "-q", "-m", "x"), git(pc, "push", "-q", "origin", "control")
        f = FETCH(pc)
        check("R4", "command.json gone: the one-tap files are still read", f["ok"] and len(f.get("inbox") or []) == 1, f)
        with open(os.path.join(pc, "control", "command.json"), "w") as fh:
            fh.write("x" * (rc.MAX_FILE + 10))
        git(pc, "add", "-A"), git(pc, "commit", "-q", "-m", "y"), git(pc, "push", "-q", "origin", "control")
        f = FETCH(pc)
        check("R4", "command.json too large: the same", f["ok"] and len(f.get("inbox") or []) == 1, f)
    finally:
        autoupdate.trusted_url = real


def r5_bad_id_no_push_every_minute(tmp):
    beats = []
    c, _ = ctl(tmp, {"beat": lambda: beats.append(1) or {"ok": True}})
    for _ in range(3):
        feed(c, cmd("status") | {"id": "bad id with spaces"})
    check("R5", "a bad id left in the file: no heartbeat push each minute", beats == [], beats)
    feed(c, cmd("status", 2))
    check("R5", "a real command still pushes one", beats == [1], beats)


def r6_ts_nan_infinity(tmp):
    calls = []
    c, _ = ctl(tmp, {"kill": lambda: calls.append(1) or {"ok": True}, "flatten": lambda: calls.append("f") or {"ok": True}})
    check("R6", "NaN / Infinity / a 400-digit ts are no valid time",
          [_safe(rc.parse_ts, v) for v in (float("nan"), float("inf"), float("-inf"), 10 ** 400)] == [None] * 4)
    try:
        feed(c, {"commands": [cmd("flatten") | {"ts": float("nan")}, cmd("flatten", 2) | {"ts": float("-inf")}, cmd("kill")]})
    except (OverflowError, ValueError):
        pass
    check("R6", "a NaN command never runs and a broken ts never blocks the kill after it", calls == [1], calls)


def _safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:  # noqa: BLE001
        return e.__class__.__name__


def r8_telegram_while_busy(tmp):
    calls, said = [], []
    c, _ = ctl(tmp, {"kill": lambda: calls.append(1) or {"ok": True}})
    c.busy = True
    threading.Timer(0.4, lambda: setattr(c, "busy", False)).start()
    c.run_external([cmd("kill")], reply=lambda t: said.append(t) or True)
    check("R8", "Telegram command during a control pass: waits, then runs", calls == [1], calls)
    rc.TG_WAIT_S, old = 0.1, getattr(rc, "TG_WAIT_S", None)
    c.busy = True
    c.run_external([cmd("kill", 2)], reply=lambda t: said.append(t) or True)
    rc.TG_WAIT_S = old
    check("R8", "still busy: the owner is told it did not run", calls == [1] and any("busy" in s for s in said), said)


def r9_closed_console(tmp):
    from engine import handsoff
    c, notes = ctl(tmp, {"kill": lambda: {"ok": True}})

    def closed(t):
        raise OSError("closed")
    c2 = rc.RemoteControl(c.bot, hooks=c.hooks, cwd=tmp, done_path=c.done_path, clock=c.clock, notify=c.notify, log=closed, env={})
    try:
        feed(c2, cmd("kill"))
    except OSError:
        pass
    check("R9", "the PC's console is closed: the owner still gets the kill's answer", any("KILL" in m for _, m in notes), notes)
    real, handsoff.record = handsoff.record, lambda *a, **k: closed("")
    try:
        feed(c, cmd("kill", 2))
    except OSError:
        pass
    finally:
        handsoff.record = real
    check("R9", "nor does a journal file that cannot be written hide it", sum("KILL" in m for _, m in notes) == 2, notes)


def r10_receipt_never_loses_an_id(tmp):
    c, _ = ctl(tmp)
    rc.save_done({"done": {"a": {"t": 1}}, "last": {"id": "a"}}, c.done_path)
    real = rc.load_done

    def slow(p=c.done_path):
        d = real(p)
        time.sleep(0.3)
        return d
    rc.load_done = slow
    try:
        th = threading.Thread(target=c._noticed, args=("a", {"ok": True}))
        th.start()
        time.sleep(0.1)
        rc.save_done({"done": {"a": {"t": 1}, "restart-9": {"t": 2}}, "last": {"id": "restart-9"}}, c.done_path)
        th.join()
    finally:
        rc.load_done = real
    check("R10", "a notice receipt never wipes a newer command's id (it would run again after the restart)",
          "restart-9" in rc.load_done(c.done_path)["done"], rc.load_done(c.done_path))


def r11_cut_off_command_is_told(tmp):
    c, notes = ctl(tmp, {"kill": lambda: {"ok": True}})
    old = int(WED) - 3 * 86400
    rc.save_done({"done": {"flatten-7": {"cmd": "flatten", "t": int(WED) - 60, "status": "running", "msg": ""},
                           "flatten-1": {"cmd": "flatten", "t": old, "status": "running", "msg": ""}}}, c.done_path)      # the PC died in the middle
    feed(c, {})
    check("R11", "the PC died while doing a FLATTEN: after the restart the owner hears it was cut off", len(notes) == 1 and "cut off" in notes[0][1], notes)
    feed(c, {})
    c2, notes2 = ctl(tmp)
    feed(c2, {})
    check("R11", "once, and not for days-old ones", len(notes) == 1 and not notes2, (notes, notes2))


def r12_broken_pending_stop_never_blocks_a_kill(tmp):
    calls = []
    c, _ = ctl(tmp, {"kill": lambda: calls.append(1) or {"ok": True}})
    rc.save_done({"done": {}, "pending_stop": {"id": "stop-1", "t": int(WED) - 60}}, c.done_path)

    def boom():
        raise RuntimeError("state unreadable")
    c._flat = boom
    try:
        feed(c, cmd("kill"))
    except RuntimeError:
        pass
    check("R12", "a waiting 'stop once flat' that breaks: a new KILL is still read and run", calls == [1], calls)


def r13_status_tells_what_is_open(tmp):
    pos = {"entry_t": int(WED), "dir": 1, "qty": 3}
    mk = lambda **k: types.SimpleNamespace(**{"running": True, "cfg": {}, "state": {}, "adapter": None, "kill": False, "health": {},      # noqa: E731
                                              "_open_routed": None, **k})
    b = mk(acct_b=types.SimpleNamespace(position=lambda: {"qty": 2}, adapter=None))
    for f in (rc.bot_status_text, rc.status_sentence):
        s = f(b)
        check("R13", f"{f.__name__}: ATLAS in a trade is not answered as flat", "flat" not in s and "ATLAS has a trade open" in s, s)
        s = f(mk(state={"position": pos}))
        check("R13", f"{f.__name__}: a trade only in the model (entries paused, never sent) is not told as open", "flat" in s and "3" not in re.sub(r"version \S+", "", s), s)   # the version can hold a 3
        s = f(mk(_open_routed=int(WED)))
        check("R13", f"{f.__name__}: a sent trade the model does not show (ATLAS on the same account) is not flat", "flat" not in s, s)
        s = f(mk(state={"position": pos}, _open_routed=int(WED)))
        check("R13", f"{f.__name__}: a real one still is", "flat" not in s and "3" in re.sub(r"version \S+", "", s), s)


# ---------------------------------------------------------------------- the bot
class Ad:
    """A broker adapter that records what it is asked to do."""
    name, kill_flattens_all, loop_tick = "rec", True, False

    def __init__(self, ok=True):
        self.sent, self.ok, self.legs, self.released = [], ok, [], 0

    def send(self, a):
        self.sent.append(a)
        return {"ok": self.ok, **({} if self.ok else {"error": "not reached"})}

    def kill(self, scope="account"):
        self.sent.append({"kill": scope})
        return {"ok": self.ok}

    def release_lock(self, whole_bot=False):
        self.released += 1


def bot(tmp, ok=True, routed=True, pos=True):
    b = live.LiveBot()
    b.state_path = os.path.join(tmp, "state.json")
    b.clock = lambda: WED
    b.cfg = {**live.LIVE_DEFAULTS, "sym": "NQ", "adapter": "paper"}
    b.adapter, b.running, b.started_at = Ad(ok), True, int(WED) - 3600
    T = int(WED) - 300
    b.state = {"price": 24980.0, "position": {"entry_t": T, "dir": 1, "qty": 2, "entry": 25000.0, "stop": 24950.0, "target": 25100.0} if pos else None}
    if routed:
        b._open_routed, b._open_qty = T, 2
    return b, T


def acct(tmp, **kw):
    return types.SimpleNamespace(**{"open_t": 1, "adapter": Ad(), "kill": lambda sym: {"ok": True}, **kw})


def l1_kill_tells_the_truth(tmp):
    b, _ = bot(tmp, ok=False)
    r = b.kill_switch()
    check("L1", "kill the broker did not take: ok False with the reason", r.get("ok") is False and "not reached" in str(r.get("error")), r)
    check("L1", "the bot is stopped and the kill flag is on all the same", b.kill and not b.running)
    b, _ = bot(tmp)
    b.acct_b = acct(tmp, kill=lambda sym: {"ok": False, "error": "flat not confirmed"})
    r = b.kill_switch()
    check("L1", "account B not confirmed: named", r.get("ok") is False and "account_b" in str(r.get("error")), r)
    b, _ = bot(tmp)
    b.acct_b = acct(tmp, open_t=None, adapter=None, kill=lambda sym: {"ok": False, "error": "no adapter"})
    check("L1", "an account that never started is no false alarm", b.kill_switch() == {"ok": True})


def l2_kill_closes_the_eval_lanes(tmp):
    b, _ = bot(tmp)
    a = Ad()
    b.poseidon = {"x": types.SimpleNamespace(open_t=5, adapter=a, acc_id="x")}
    b.kill_switch()
    check("L2", "the kill switch closes the eval lanes the phone FLATTEN closes", {"kill": "account"} in a.sent, a.sent)


def l3_kill_scope_with_second_strategy(tmp):
    b, T = bot(tmp, pos=False)
    b._open_src, b._second_prov = "k", {T: {"key": "k", "short": "K", "dir": 1, "qty": 2, "entry": 25000.0}}
    b.kill_switch()
    check("L3", "a second-strategy trade open: the owner's kill is still the global one", b.adapter.sent[-1].get("scope") == "global", b.adapter.sent)
    b, T = bot(tmp, pos=False)
    b._open_src, b._second_prov = "k", {T: {"key": "k", "short": "K", "dir": 1, "qty": 2, "entry": 25000.0}}
    b.flatten_now()
    check("L3", "the phone FLATTEN stays on its own account", "scope" not in b.adapter.sent[-1], b.adapter.sent)


def l4_kill_books_only_real_trades(tmp):
    b, _ = bot(tmp, routed=False)
    b.kill_switch()
    check("L4", "an entry that was never sent books no P&L on a kill", b.day_pnl_routed() == 0, b.ledger[-1:])
    b, _ = bot(tmp)
    b.kill_switch()
    check("L4", "a real one still books it", b.day_pnl_routed() < -70, b.ledger[-1:])


def l5_flatten_books_the_loss(tmp):
    b, _ = bot(tmp)
    b.flatten_now()
    check("L5", "phone FLATTEN of a losing trade: the day's loss counts it (2 MNQ, 20 pts)", -90 < b.day_pnl_routed() < -70, b.ledger[-1:])
    b, _ = bot(tmp, routed=False)
    b.flatten_now()
    check("L5", "never sent: nothing booked", b.day_pnl_routed() == 0, b.ledger[-1:])
    b, _ = bot(tmp)
    late = dt.datetime(2026, 10, 21, 16, 5, tzinfo=ET).timestamp()
    b.clock = lambda: late
    b._safety_flat_fallback()
    check("L5", "the clock's safety flatten books it too", b.ledger and b.ledger[-1]["reason"] == "TIME SAFETY" and b.day_pnl_routed() < -70, b.ledger[-1:])


def l6_one_broken_account_never_stops_the_kill(tmp):
    b, _ = bot(tmp)

    def boom(sym):
        raise RuntimeError("state unreadable")
    done = []
    b.accts = types.SimpleNamespace(kill=boom, accounts=[], opposite_open=lambda *a, **k: None)
    b.acct_b = acct(tmp, kill=lambda sym: done.append(sym) or {"ok": True})
    try:
        r = b.kill_switch()
    except RuntimeError as e:
        r = {"raised": str(e)}
    check("L6", "one account's error: the next account is still flattened, the bot still stops", done == ["NQ"] and not b.running
          and r.get("ok") is False, (done, b.running, r))


def l7_state_saved_by_two_threads(tmp):
    b, _ = bot(tmp)
    errs, inside, most = [], [0], [0]
    b._note_error = lambda t: errs.append(t)
    blob = b._state_blob

    def slow():
        inside[0] += 1
        most[0] = max(most[0], inside[0])
        time.sleep(0.02)
        try:
            return blob()
        finally:
            inside[0] -= 1
    b._state_blob = slow
    th = [threading.Thread(target=lambda: [b._save_state() for _ in range(5)]) for _ in range(4)]
    [t.start() for t in th], [t.join() for t in th]
    with open(b.state_path) as f:
        json.load(f)
    check("L7", "the poll and a phone / PC kill never write the state file at the same time", most[0] == 1 and not errs, (most, errs[:2]))


def l8_refused_start_keeps_today(tmp):
    for cfg in ({"adapter": "ninjatrader", "armed": False}, {"adapter": "nope", "armed": True}):
        b, _ = bot(tmp)
        b.kill = True
        b.ledger = [{"t": int(WED), "side": "exit", "sym": "NQ", "pnl": -80.0}]
        b._save_state()
        b.running = False
        r = b.start({"sym": "NQ", "tf": "5m", **cfg}, spawn=False)
        b.stop()
        with open(b.state_path) as f:
            s = json.load(f)
        check("L8", f"start refused ({r['error'][:24]}...), then Stop: today's kill flag and ledger stay on disk",
              s["kill"] is True and len(s["ledger"]) == 1, (s["kill"], s["ledger"]))


def l9_newest_seen_keys(tmp):
    b, _ = bot(tmp)
    b.seen = {("entry", int(WED) - i * 60) for i in range(5000)}
    kept = {tuple(k) for k in b._state_blob()["seen"]}
    check("L9", "the state file keeps the newest 2000 sent keys (a dropped one could be sent again after a restart)",
          {("entry", int(WED) - i * 60) for i in range(2000)} == kept, len(kept))


def l10_desync_clears(tmp):
    b, T = bot(tmp, pos=False)
    b.kill = True                                             # no routing in this case: only the check at the top
    b._confirm_provisional = lambda *a: None
    b._route_primary({"trades": []}, "NQ", int(WED), 300)
    on = b.health["desync"]
    b._open_routed = None
    b._route_primary({"trades": []}, "NQ", int(WED), 300)
    check("L10", "the DESYNC warning ends once nothing is open (it stayed on until a restart)", on and not b.health["desync"], (on, b.health["desync"]))


def l11_pause_holds_when_a_guard_breaks(tmp):
    b, T = bot(tmp)
    entry_pause.set_pause("tomorrow", WED, entry_pause.path_for(b), src="test")
    real = guards.entry_problems

    def boom(*a, **k):
        raise KeyError("news")
    guards.entry_problems = boom
    try:
        why = b._guard_entry({"entry_t": int(WED), "dir": 1, "entry": 25000.0, "stop": 24950.0, "target": 25100.0}, 2, "NQ", int(WED))
        check("L11", "another guard broke: the owner's pause still blocks the entry", why and "paused by you" in why, why)
        entry_pause.clear(entry_pause.path_for(b), WED)
        why = b._guard_entry({"entry_t": int(WED), "dir": 1, "entry": 25000.0, "stop": 24950.0, "target": 25100.0}, 2, "NQ", int(WED))
        check("L11", "no pause: as before (the entry goes on)", why is None, why)
    finally:
        guards.entry_problems = real


def l12_two_starts_at_once(tmp):
    b = live.LiveBot()
    b.state_path, b.clock, out = os.path.join(tmp, "s.json"), (lambda: WED), []
    made, real = [], live.ADAPTERS["paper"]

    def slow(cfg):
        made.append(1)
        time.sleep(0.3)
        return real(cfg)
    live.ADAPTERS["paper"] = slow
    try:
        th = [threading.Thread(target=lambda: out.append(b.start({"sym": "NQ", "tf": "5m", "adapter": "paper"}, spawn=False))) for _ in range(2)]
        for t in th:
            t.start()
            time.sleep(0.1)
        [t.join() for t in th]
    finally:
        live.ADAPTERS["paper"] = real
    check("L12", "START pressed twice (PC + phone): one start, the other is refused", len(made) == 1 and sorted(bool(o.get("ok")) for o in out) == [False, True], (made, out))
    b.stop()
    b.state_path = os.path.join(tmp, "s2.json")
    check("L12", "the next start works", b.start({"sym": "NQ", "tf": "5m", "adapter": "paper"}, spawn=False).get("ok") is True)
    b.stop()


def l13_desync_closed_at_flat_time(tmp):
    b, T = bot(tmp, pos=False)
    b._confirm_provisional = lambda *a: None
    b._route_primary({"trades": []}, "NQ", int(WED), 300)
    check("L13", "a trade the model lost: not touched before the flat time", b.health["desync"] and not b.adapter.sent, b.adapter.sent)
    late = int(dt.datetime(2026, 10, 21, 16, 5, tzinfo=ET).timestamp())
    b.clock = lambda: late
    b._route_primary({"trades": []}, "NQ", late, 300)
    check("L13", "past the flat time it is closed from the clock, once", [a.get("reason") for a in b.adapter.sent] == ["TIME SAFETY"]
          and b._open_routed is None, (b.adapter.sent, b._open_routed))
    b._route_primary({"trades": []}, "NQ", late + 60, 300)
    check("L13", "never a second time", len(b.adapter.sent) == 1, b.adapter.sent)


def l14_flatten_goes_on(tmp):
    b, _ = bot(tmp)

    def boom(*a):
        raise RuntimeError("no price")
    b.fleet = types.SimpleNamespace(flatten_all=boom, opposite_open=lambda *a, **k: None)
    try:
        r = b.flatten_now()
    except RuntimeError as e:
        r = {"raised": str(e)}
    saved = json.load(open(b.state_path)) if os.path.exists(b.state_path) else {}
    check("L14", "phone FLATTEN with one broken follower account: the rest still runs and the failure is named",
          any(x.get("id") == "fleet" and not x.get("ok") for x in r.get("extras") or []), r)
    check("L14", "and the closed trade is saved as closed (a restart still saw it open)", saved.get("no_entries_day") == "2026-10-21"
          and saved.get("open_routed") is None, (saved.get("no_entries_day"), saved.get("open_routed")))


def l15_flatten_of_a_trade_never_sent(tmp):
    b, _ = bot(tmp, routed=False)
    r = b.flatten_now()
    check("L15", "entries paused, the model shows a trade that was never sent: 'no open position', not 'closed'", r["had_position"] is False, r)
    b, _ = bot(tmp)
    check("L15", "a real one still says closed", b.flatten_now()["had_position"] is True)


def l16_account_start_is_retried(tmp):
    from engine import account_c as AC
    for mod, key, sync, attr in ((AB, "account_b", "_sync_account_b", "acct_b"), (AC, "account_c", "_sync_account_c", "acct_c")):
        b, _ = bot(tmp)
        b.cfg[key], n, real = {"account": "Sim102"}, [], mod.build

        def build(*a, **k):
            n.append(1)
            if len(n) == 1:
                raise PermissionError("second_model.json is locked")
            return "started"
        mod.build = build
        try:
            for _ in range(3):
                getattr(b, sync)()
        finally:
            mod.build = real
        check("L16", f"{key}: a start that failed once is tried again at the next poll (it stayed off until a restart)",
              getattr(b, attr) == "started" and len(n) == 2, (getattr(b, attr), len(n)))


# ---------------------------------------------------------------------- NinjaTrader
def nt(tmp, tag=None, folder=None, fake=None, **kw):
    folder = folder or os.path.join(tmp, "NinjaTrader 8")
    fake = fake or NT._FakeNT(folder)
    now = [WED]
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955}, "nt_session_from": 480,
           "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, f"s{tag or ''}.json"), "nt_audit_log": os.path.join(tmp, "a.log"),
           "nt_instrument": "MNQ 12-26", **({"nt_file_tag": tag} if tag else {}), **kw}
    ad = NT.NinjaTraderAdapter(cfg, clock=lambda: now[0])
    ad.alerts = []
    ad._alert_fn = lambda *a, **k: ad.alerts.append(a)
    ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
    return ad, fake, now


BUY = {"side": "buy", "qty": 2, "stop": 24990.0, "target": 25080.0, "entry": 25020.0, "entry_t": int(WED)}


def n1_no_entry_after_stop(tmp):
    ad, fake, _ = nt(tmp)
    ad.release_lock()                                         # LiveBot.stop() while a poll is still computing
    r = ad.send(dict(BUY))
    check("N1", "Stop pressed during a poll: its entry is refused", r.get("ok") is False and not fake.orders, (r, list(fake.orders)))


def n2_shared_account_lock(tmp):
    a, fake, _ = nt(tmp)
    b, _, _ = nt(tmp, tag="x_", folder=a.folder, fake=fake)
    key = a._lock_key
    b.release_lock()
    check("N2", "one of two lanes on an account stops: the account stays locked for the other", key and key in NT._LOCKS, list(NT._LOCKS))
    a.release_lock()
    check("N2", "the last lane gives it back", key not in NT._LOCKS)


def n7_stop_gives_a_rebuilt_lane_back(tmp):
    old, fake, _ = nt(tmp)                                    # ATLAS as it started ...
    new, _, _ = nt(tmp, folder=old.folder, fake=fake)         # ... rebuilt when its block changed: the old object still lives
    other, _, _ = nt(tmp, tag="x_", folder=old.folder, fake=fake)
    key, b = new._lock_key, bot(tmp, pos=False)[0]
    other.release_lock()
    check("N7", "one lane switched off while the bot runs: still locked", key and key in NT._LOCKS)
    b.adapter, seen = new, []

    class Locks(dict):                                        # what could still open a trade at the moment the account is freed
        def pop(self, k, *a):
            seen.append([ad._stopped for ad in (old, new, other)])
            return dict.pop(self, k, *a)
    real, NT._LOCKS = NT._LOCKS, Locks(NT._LOCKS)
    try:
        b.stop()
        left = key in NT._LOCKS
    finally:
        real.pop(key, None)
        NT._LOCKS = real
    check("N7", "STOP gives the account back although an older adapter of that lane still lives", not left)
    check("N7", "no adapter can open a trade once the account is free", seen and all(seen[0]), seen)
    r = old.send(dict(BUY))
    check("N7", "the older adapter's entry is refused after STOP", r.get("ok") is False and "stopped" in str(r.get("error")) and not fake.orders, r)


def n8_stop_with_an_open_trade_can_still_close_it(tmp):
    ad, fake, now = nt(tmp)
    dup, _, _ = nt(tmp, folder=ad.folder, fake=fake)
    ad.send(dict(BUY))
    fake.process()
    ad.tick()
    held = [v for v in fake.pos.values() if v[0]]
    dup.release_lock(whole_bot=True)
    stops = [o for o in fake.orders.values() if o["state"] in ("ACCEPTED", "WORKING")]
    r = ad.kill()
    fake.process()
    check("N8", "STOP with a trade open: its orders stay at the broker and a KILL after it still closes it", held and stops
          and not [v for v in fake.pos.values() if v[0]], (held, len(stops), r, fake.pos))


def n3_unreported_entry(tmp):
    for how in ("kill", "flatten"):
        t = os.path.join(tmp, how)
        os.makedirs(t)
        ad, fake, now = nt(t)
        fake.hold_market, fake.close_cancels, quiet = True, False, fake._state
        fake._state = lambda oid, o: None                     # NinjaTrader took the file, its order report is late
        ad.send(dict(BUY))
        eid = ad.legs[0]["entry_id"]
        ad.kill() if how == "kill" else ad.send({"side": "exit", "reason": "TIME", "entry_t": int(WED)})
        fake.process()
        check("N3", f"{how} with an entry NinjaTrader has not reported yet: the entry is cancelled", fake.orders[eid]["state"] == "CANCELLED", fake.orders[eid])
        fake._state = quiet
        fake.orders[eid]["state"] = "ACCEPTED"
        fake._fill(eid, 2, 25021.0)                           # the cancel came too late
        for _ in range(4):
            now[0] += 30
            ad.tick()
            fake.process()
        held = [v for v in fake.pos.values() if v[0]]
        check("N3", f"{how}: if it fills anyway, the position is closed (it had no stop)", not held, fake.pos)
        ad.release_lock()


def n4_one_bad_leg(tmp):
    ad, fake, now = nt(tmp)
    ad.send(dict(BUY))
    ad.legs.append({**ad.legs[0], "entry_id": "SECOND"})
    ticked = []

    def leg(lg, t):
        if lg["entry_id"] != "SECOND":
            raise ValueError("bad leg")
        ticked.append("leg")
    ad._tick_leg, ad._tick_watch = leg, lambda t: ticked.append("watch")
    r = ad.tick()
    check("N4", "one leg's error: the next leg and the late-fill watch still run", ticked == ["leg", "watch"], ticked)
    check("N4", "the error is still reported", r.get("ok") is False, r)
    ad.release_lock()


def n5_global_kill_reads_flat_back(tmp):
    ad, fake, _ = nt(tmp)
    ad.send(dict(BUY))
    do = fake._do
    fake._do = lambda ln: None if ln.startswith("FLATTENEVERYTHING") else do(ln)      # taken, nothing closed (disconnected)
    r = ad.kill(scope="global")
    check("N5", "the global kill was taken but the position is still there: not OK", r.get("ok") is False, r)
    ad.release_lock()
    t = os.path.join(tmp, "b")
    os.makedirs(t)
    ad, fake, _ = nt(t)
    ad.send(dict(BUY))
    r = ad.kill(scope="global")
    check("N5", "really flat: OK", r.get("ok") is True and not [v for v in fake.pos.values() if v[0]], r)
    ad.release_lock()


# ---------------------------------------------------------------------- account B
def n6_kill_waits_for_the_tick(tmp):
    ad, fake = nt(tmp)[:2]
    out = []
    with ad.lock:                                             # the poll is in the middle of this account's tick
        th = threading.Thread(target=lambda: out.append(ad.kill(scope="account")))
        th.start()
        time.sleep(0.3)
        early = list(out) or ad.killed
    th.join(20)
    check("N6", "an eval lane's KILL never runs in the middle of the poll's own order work", not early and out and ad.killed, (early, out))


def b2_state_saved_by_two_threads(tmp):
    b = types.SimpleNamespace(clock=lambda: WED, _log=lambda *a, **k: None, state_path=None)
    a = AB.AccountB(b, {"account": "Sim102", "label": "ATLAS", "rules": {}, "plan": "builder25k"}, state_path=os.path.join(tmp, "b.json"))
    inside, most, warn, blob = [0], [0], [], a.blob
    a.log = lambda k, t: warn.append(t)

    def slow():
        inside[0] += 1
        most[0] = max(most[0], inside[0])
        time.sleep(0.02)
        inside[0] -= 1
        return blob()
    a.blob = slow
    th = [threading.Thread(target=lambda: [a.save() for _ in range(5)]) for _ in range(4)]
    [t.start() for t in th], [t.join() for t in th]
    check("B2", "ATLAS's state file: one writer at a time (a kill during a poll)", most[0] == 1 and not warn, (most, warn[:1]))


def b1_flat_time_when_the_model_breaks(tmp):
    from engine import second
    now = dt.datetime(2026, 10, 21, 15, 56, tzinfo=ET).timestamp()
    b = types.SimpleNamespace(cfg={"adapter": "paper", "sym": "NQ"}, state={"price": 25010.0}, health={}, kill=False, accts=None, ledger=[],
                              state_path=os.path.join(tmp, "s.json"), clock=lambda: now, _log=lambda *a, **k: None,
                              _note_error=lambda *a: None, _forming={}, _push_send=lambda p: None)
    key = next(iter(second.load_cfg()["strategies"]))
    spec = {"account": "Sim102", "label": "ATLAS", "rules": {"max_micros": 30, "dll": 1e9, "start": 25000.0}, "keys": [key], "plan": "builder25k",
            "plan_label": "25K", "sizing": "x"}
    a = AB.AccountB(b, spec, state_path=os.path.join(tmp, "b.json"))
    a.adapter = Ad()
    a.adapter.legs = None
    T = int(WED)
    a.open_t = T
    a.prov = {T: {"key": key, "short": "K", "dir": 1, "qty": 2, "entry": 25000.0, "day": "2026-10-21"}}
    a.ledger = [{"side": "buy", "entry_t": T, "result": {"ok": True}, "t": T}]
    a._lifecycle = a.broker_tick = a.void_refused_days = lambda *x: None
    a._price_limit = lambda *x: None
    a.entry = lambda *x: None
    real = second.run

    def boom(*x, **k):
        raise ValueError("bars")
    second.run = boom
    try:
        import pandas as pd
        df = pd.DataFrame([{"time": int(now) // 300 * 300 - 300, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}])
        a.tick(df, None, "NQ", int(now))
    finally:
        second.run = real
    check("B1", "ATLAS's model fails at 15:56: its trade is still closed at the flat time", a.open_t is None
          and any(x.get("reason") == "TIME" for x in a.adapter.sent), (a.open_t, a.adapter.sent))


def acct_b(tmp, now):
    b = types.SimpleNamespace(cfg={"adapter": "ninjatrader", "sym": "NQ"}, state={"price": 25010.0}, health={}, kill=False, accts=None, ledger=[],
                              state_path=os.path.join(tmp, "s.json"), clock=lambda: now, _log=lambda *a, **k: None,
                              _note_error=lambda *a: None, _forming={}, _push_send=lambda p: None)
    spec = {"account": "Sim102", "label": "ATLAS", "rules": {"max_micros": 30, "dll": 1e9, "start": 25000.0}, "keys": ["k"], "plan": "builder25k"}
    a = AB.AccountB(b, spec, state_path=os.path.join(tmp, "b.json"))
    a.adapter = Ad()
    T = int(WED)
    a.open_t = T
    a.prov = {T: {"key": "k", "short": "K", "dir": 1, "qty": 2, "entry": 25000.0, "day": "2026-10-21"}}
    a.ledger = [{"side": "buy", "entry_t": T, "result": {"ok": True}, "t": T}]
    return a, T


def b3_never_placed_books_nothing(tmp):
    a, T = acct_b(tmp, WED + 60)
    a.adapter.ok, a.adapter.legs = False, [{"entry_t": T, "status": "pending"}]
    a.flatten(T, "HEDGE", "NQ", int(WED) + 60)                # LIT goes the other way; NinjaTrader has not answered yet
    waiting = len(a.closing_open()) == 1
    a.adapter.legs = []
    a._drop_unplaced(T, {"ok": False, "error": "rejected"}, int(WED) + 90)      # NinjaTrader: rejected, never a position
    a.settle_closing("NQ", int(WED) + 90)
    check("B3", "an ATLAS entry NinjaTrader rejected: no P&L is booked for it", waiting and a.closes == [], (waiting, a.closes))


def b4_model_exit_not_confirmed(tmp):
    a, T = acct_b(tmp, WED + 600)
    a.adapter.route_all_exits = True
    a.adapter.ok, a.adapter.legs = False, [{"entry_t": T, "status": "closing"}]
    view = {"strategies": {"k": {"trades": [{"entry_t": T, "entry": 25000.0, "exit": 24990.0, "exit_kind": "STOP", "qty": 2, "usd": -44.0,
                                            "exit_t": T + 300}]}}}
    a.manage(view, "NQ", int(WED) + 600, int(WED) + 300)
    check("B4", "ATLAS's exit refused while NinjaTrader still holds the trade: not marked flat", a.open_t == T and a.closes == [], (a.open_t, a.closes))
    a.adapter.ok, a.adapter.legs = True, []
    a.settle_closing("NQ", int(WED) + 630)
    check("B4", "confirmed flat: booked once, at the strategy's own result", a.open_t is None and [c[2] for c in a.closes] == [-44.0], (a.open_t, a.closes))
    a.manage(view, "NQ", int(WED) + 660, int(WED) + 300)
    check("B4", "and never again", len(a.closes) == 1 and a.prov[T].get("final") is True, (a.closes, a.prov[T]))


def b5_kill_not_confirmed(tmp):
    a, T = acct_b(tmp, WED + 60)
    a.adapter.legs = [{"entry_t": T, "status": "closing"}]      # NinjaTrader took the close (ok), the position is still there
    r = a.kill("NQ")
    check("B5", "KILL: ATLAS's close sent but not flat yet: it says not confirmed, not ok", r.get("ok") is False and r.get("error"), r)
    a, T = acct_b(tmp, WED + 60)
    a.prov[T].pop("closing", None)
    check("B5", "confirmed flat: ok", a.kill("NQ").get("ok") is True and a.open_t is None)


def b6_late_fill_counts_toward_the_daily_limit(tmp):
    a, T = acct_b(tmp, WED + 60)
    a.ledger[0]["result"] = {"ok": False, "error": "fill not reported yet"}      # NinjaTrader filled it a moment later: a real trade
    check("B6", "an ATLAS entry confirmed late is one of its 2 trades a day (a third could go out)", a.entries_today("2026-10-21") == 1,
          a.entries_today("2026-10-21"))
    a._drop_unplaced(T, {"ok": False, "error": "rejected"}, int(WED) + 90)
    check("B6", "one NinjaTrader never took still is not", a.entries_today("2026-10-21") == 0, a.entries_today("2026-10-21"))


FETCH = rc.fetch

if __name__ == "__main__":
    t0 = time.time()
    for fn in [v for k, v in list(globals().items()) if k[:2] in ("r1", "r2", "r3", "r4", "r5", "r6", "r8", "r9", "l1", "l2", "l3", "l4", "l5", "l6",
                                                                 "l7", "l8", "l9", "n1", "n2", "n3", "n4", "n5", "n6", "n7", "n8", "b1", "b2", "b3", "b4", "b5", "b6") and callable(v)]:
        case(fn)
    bad = sorted({f for f, ok in RES if not ok})
    print(f"\n{sum(ok for _, ok in RES)}/{len(RES)} passed in {time.time() - t0:.0f} s" + (f"; failing: {', '.join(bad)}" if bad else ""))
    sys.exit(1 if bad else 0)
