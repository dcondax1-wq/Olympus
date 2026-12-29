"""day-deadman (2026-12-08): the dead-man restart from the 15-minute report task (engine/deadman.py, docs/SELF_HEAL.md).

    python -X utf8 -m tests.test_deadman          (~2 s, temp folders + fakes: never a real process, port or network)

a. dead supervisor + flat + autostart: nothing on the 1st silent run, ONE start on the 2nd (>= 4 min later), then a fresh wait
b. a trade may be open: never a start or a kill, ONE phone line for the episode
c. STOP: logs/supervisor.stop, no data/autostart.json, STOP_BOT's marker, the supervisor's own "stop" line -> never;
   -KeepAutostart holds 1 h only; a supervisor start after the stop makes it eligible again
d. off: LE_DEADMAN=0, a PC self-test's child, not Windows (unless LE_DEADMAN=1)
e. no loop: MAX_ACTS per 2 h (hang_guard's kills count for kills), MAX_DAY a day, one "limit" line a day
f. a live supervisor: a hang guard = left to it; a python on the port = killed (never started beside it); another program on the
   port = report only; the auto-update child = wait; a hung server child = killed; stuck with no child = restarted; a crash loop
   = report only; anything unreadable = nothing
g. the server answers: the episode ends, "back" line only after an action
h. privacy: the why line (paths, user / PC name, email, account digits masked; hex exit codes kept; <= 200 chars) + pc_report's
   reporter.why in the posted core (and none while the server answers)
i. the real start command: run_bot.ps1 hidden, no extra argument (nothing that arms), the report's own env marker removed
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import deadman as DM  # noqa: E402

RES = []


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:400]) if info and not ok else ''}")
    RES.append(bool(ok))


T0 = 1765197000.0           # 2025-12-08 07:30 ET (a Monday)


class Fake:
    """A fake PC: the processes, the port, the flat files, what was started / killed / told."""

    def __init__(self, root, sup=("dead", 0, None), owner=None, flat=None, guard=False, kids=(), quiet=0.0, hg=0, up=False):
        self.root, self.sup_v, self.owner, self.flat_v, self.guard_v = root, sup, owner, flat, guard
        self.kids, self.quiet_v, self.hg, self.up = (None if kids is None else list(kids)), quiet, hg, up
        self.starts, self.kills_py, self.kills_sup, self.told = 0, [], [], []
        self.servers = []
        self.boot = None

    def box(self):
        def kill_py(pid):
            self.kills_py.append(pid)
            self.owner = None
            return True

        def kill_sup(pid):
            self.kills_sup.append(pid)
            return True

        def start():
            self.starts += 1
            return True
        return DM.Box(root=self.root, env={}, ping=lambda: self.up, flat=lambda: self.flat_v, sup=lambda: self.sup_v,
                      port_owner=lambda: self.owner, children=lambda pid, now: self.kids, guard=lambda: self.guard_v,
                      quiet=lambda now: self.quiet_v, start=start, kill_py=kill_py, kill_sup=kill_sup, wait=lambda s: None,
                      notify=lambda title, body, key: self.told.append((title, body, key)), hg_kills=lambda now: self.hg,
                      servers=lambda: self.servers,
                      stopped=lambda now, seen=None: DM.stopped_on_purpose(self.root, now, seen_t=seen, booted=self.boot))


def fresh(autostart=True):
    d = tempfile.mkdtemp(prefix="le_deadman_")
    os.makedirs(os.path.join(d, "data"))
    os.makedirs(os.path.join(d, "logs"))
    if autostart:
        with open(os.path.join(d, "data", "autostart.json"), "w") as fh:
            json.dump({"cfg": {"adapter": "paper"}}, fh)
    return d


def run(f, *ts):
    return [DM.step(f.box(), now=T0 + t)["act"] for t in ts]


def sup_line(t, text):
    return "[supervisor] " + time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) + " " + text


def write_log(root, lines, mtime=None):
    p = os.path.join(root, "logs", "server-20251208.log")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    if mtime:
        os.utime(p, (mtime, mtime))
    return p


def main() -> int:
    tmp = []
    # night-pcfix: deadman.step emits board events (engine/board_events); without its own LE_BOARD_DIR every run wrote fake
    # "self_heal" lines into the checkout's REAL data/board/events.jsonl (311 of them by 2026-12-09). A temp board, restored after.
    bd = tempfile.mkdtemp(prefix="le_deadman_board_"); tmp.append(bd)
    keep_env = {k: os.environ.get(k) for k in ("LE_BOARD_DIR", "LE_INBOX_DIR")}
    os.environ.update(LE_BOARD_DIR=os.path.join(bd, "board"), LE_INBOX_DIR=os.path.join(bd, "inbox"))
    T_START = time.time() - 1
    try:
        # a. ------------------------------------------------------------------------------------------------
        d = fresh(); tmp.append(d)
        f = Fake(d)
        acts = run(f, 0, 900)
        check("a1 1st silent run waits, 2nd (15 min later) starts the supervisor once", acts == ["waiting", "started"] and f.starts == 1, acts)
        check("a2 one phone line, a 'restarted' line (clears the bot-down topic)", len(f.told) == 1 and f.told[0][0].endswith(": restarted")
              and f.told[0][2].startswith("hang:restart:dm:"), f.told)
        real_ev = os.path.join(ROOT, "data", "board", "events.jsonl")
        check("a2b the start's board event went to the test's own board (never the checkout's data/board)",
              os.path.isfile(os.path.join(bd, "board", "events.jsonl")) and (not os.path.isfile(real_ev) or os.path.getmtime(real_ev) < T_START),
              os.listdir(bd))
        acts = run(f, 960)
        check("a3 after the start: a fresh wait (no second start on the next run)", acts[0] == "waiting" and f.starts == 1, (acts, f.starts))
        acts = run(f, 1800)
        check("a4 still down two runs later: started again (2nd)", acts[0] == "started" and f.starts == 2, (acts, f.starts))
        d2 = fresh(); tmp.append(d2)
        f2 = Fake(d2)
        acts = run(f2, 0, 60, 120)
        check("a5 runs minutes apart are not '2 runs' (>= 4 min)", f2.starts == 0 and acts[-1] == "waiting", acts)
        f3 = Fake(fresh()); tmp.append(f3.root)
        acts = run(f3, 0, 3 * 3600)
        check("a6 a look 3 h after the last (PC asleep) starts a new episode", f3.starts == 0 and acts == ["waiting", "waiting"], acts)
        f4 = Fake(fresh(), owner=(4242, "python.exe")); tmp.append(f4.root)
        acts = run(f4, 0, 900)
        check("a7 no supervisor + a hung python on the port: killed, then the supervisor started",
              f4.kills_py == [4242] and f4.starts == 1 and acts[-1] == "restarted", (acts, f4.kills_py, f4.starts))

        f5 = Fake(fresh()); tmp.append(f5.root)
        f5.servers = [3131]
        acts = run(f5, 0, 900, 1800)
        check("a8 no supervisor but a server.py runs elsewhere (another port / not answering): never a second bot",
              f5.starts == 0 and acts[-1] == "report" and len(f5.told) == 1, (acts, f5.told))
        f6 = Fake(fresh(), owner=(4243, "python.exe")); tmp.append(f6.root)
        f6.servers = [4243]
        acts = run(f6, 0, 900)
        check("a9 ... the hung server ON the port is not 'another': killed + started", f6.kills_py == [4243] and f6.starts == 1, acts)
        f7 = Fake(fresh()); tmp.append(f7.root)
        f7.servers = None
        acts = run(f7, 0, 900)
        check("a10 the python processes cannot be read: nothing", f7.starts == 0 and acts[-1] == "unknown", acts)
        f8 = Fake(fresh(), sup=("alive", 99, T0 - 86400), kids=[], quiet=1800.0); tmp.append(f8.root)
        f8.servers = [5151]
        acts = run(f8, 0, 900)
        check("a11 a stuck supervisor is not restarted while a server.py runs outside it", not f8.kills_sup and f8.starts == 0, acts)

        # b. ------------------------------------------------------------------------------------------------
        f = Fake(fresh(), flat="an open MNQ leg in data/ninjatrader_state_acctb.json (protected)", owner=(7, "python.exe")); tmp.append(f.root)
        acts = run(f, 0, 900, 1800, 2700, 3600)
        check("b1 a trade may be open: never a start or a kill", f.starts == 0 and not f.kills_py and set(acts[1:]) == {"open"}, acts)
        check("b2 ONE phone line for the episode", len(f.told) == 1 and "NOT restarted" in f.told[0][0], f.told)
        f.flat_v = None
        acts = run(f, 4500)
        check("b3 flat again: the hung server is stopped and the supervisor started", f.kills_py == [7] and f.starts == 1, (acts, f.kills_py))
        f = Fake(fresh(), flat="cannot tell if flat (ValueError)"); tmp.append(f.root)
        run(f, 0, 900)
        check("b4 'cannot tell if flat' counts as open", f.starts == 0, f.starts)

        d = fresh(); tmp.append(d)
        nt = os.path.join(d, "nt"); os.makedirs(os.path.join(nt, "outgoing"))
        check("b5 the real flat test: no files = flat", DM.flat_reason(d, T0, nt_folder=nt) is None, DM.flat_reason(d, T0, nt_folder=nt))
        pf = os.path.join(nt, "outgoing", "MNQ 12-25_MFFUEVBLDR123456789_Position.txt")
        open(pf, "w").write("SHORT;2;25020.25")
        os.utime(pf, (T0 - 3600, T0 - 3600))
        why = DM.flat_reason(d, T0, nt_folder=nt)
        check("b6 NinjaTrader's own position file says SHORT: not flat (the hung bot may not have written its fill)",
              bool(why) and "SHORT" in why and "123456789" not in why, why)
        open(pf, "w").write("FLAT;0;0")
        check("b7 ... FLAT: flat", DM.flat_reason(d, T0 + 10, nt_folder=nt) is None, "")
        open(pf, "w").write("LONG;1;25000")
        os.utime(pf, (T0 - 9 * 86400, T0 - 9 * 86400))
        check("b8 ... a 9-day-old leftover file is not a trade", DM.flat_reason(d, T0, nt_folder=nt) is None, "")
        sf = os.path.join(nt, "outgoing", "MNQ 12-25 Globex_Sim101_Position.txt")
        open(sf, "w").write("LONG;1;25000")
        os.utime(sf, (T0 - 60, T0 - 60))
        check("b8a a practice trade (Sim101) never holds the real accounts' restart back", DM.flat_reason(d, T0, nt_folder=nt) is None, "")
        os.rename(sf, os.path.join(nt, "outgoing", "MNQ 12-25 Globex_SIM-MFFU-1_Position.txt"))
        check("b8b ... an account that only looks like it still does", bool(DM.flat_reason(d, T0, nt_folder=nt)), "")
        os.rename(os.path.join(nt, "outgoing", "MNQ 12-25 Globex_SIM-MFFU-1_Position.txt"), os.path.join(nt, "outgoing", "MNQ 12-25 Globex_EVAL_Sim101_Position.txt"))
        check("b8c ... and so does a Name that only ends like it", bool(DM.flat_reason(d, T0, nt_folder=nt)), "")
        os.remove(os.path.join(nt, "outgoing", "MNQ 12-25 Globex_EVAL_Sim101_Position.txt"))
        with open(os.path.join(d, "data", "ninjatrader_state_acctb.json"), "w") as fh:
            json.dump({"legs": [{"status": "protected", "instrument": "MNQ"}]}, fh)
        check("b9 the bot's own leg file with an open leg: not flat", bool(DM.flat_reason(d, T0, nt_folder=nt)), "")
        write_log(d, [sup_line(T0 - 300, "supervisor pid 11 starting; port 8770; python x")])
        check("b10 the port comes from the supervisor's own start line", DM.sup_port(d) == 8770 and DM.Box(root=d).port == 8770, DM.sup_port(d))

        # c. ------------------------------------------------------------------------------------------------
        d = fresh(); tmp.append(d)
        open(os.path.join(d, "logs", "supervisor.stop"), "w").write("x")
        f = Fake(d)
        acts = run(f, 0, 900, 1800)
        check("c1 logs/supervisor.stop: never", f.starts == 0 and acts[-1] == "stopped" and not f.told, acts)
        f = Fake(fresh(autostart=False)); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("c2 no data/autostart.json (STOP / kill switch): never", f.starts == 0 and acts[-1] == "stopped", acts)
        d = fresh(); tmp.append(d)
        write_log(d, [sup_line(T0 - 7200, "supervisor pid 11 starting; port 8766"), sup_line(T0 - 60, "stop file found; exiting"),
                      sup_line(T0 - 59, "supervisor stopped")])
        f = Fake(d)
        acts = run(f, 0, 900, 1800, 2700)
        check("c3 the supervisor's last word was a stop request: never (old PC code, no marker)", f.starts == 0 and acts[-1] == "stopped", acts)
        write_log(d, [sup_line(T0 - 7200, "supervisor pid 11 starting; port 8766"), sup_line(T0 - 60, "stop file found; exiting"),
                      sup_line(T0 - 30, "supervisor pid 12 starting; port 8766")])
        f = Fake(d)
        acts = run(f, 6 * 3600, 6 * 3600 + 900)
        check("c4 a supervisor start after that stop: eligible again", f.starts == 1, acts)
        d = fresh(); tmp.append(d)
        write_log(d, [sup_line(T0 - 7200, "supervisor pid 11 starting; port 8766")])
        with open(os.path.join(d, "logs", "stop_bot.json"), "w") as fh:
            json.dump({"t": T0 - 100, "keep": False}, fh)
        f = Fake(d)
        acts = run(f, 0, 900) + run(f, 4 * 3600, 4 * 3600 + 900)
        check("c5 STOP_BOT's marker (STOP BOT): never, even hours later", f.starts == 0 and acts[-1] == "stopped", acts)
        with open(os.path.join(d, "logs", "stop_bot.json"), "w") as fh:
            json.dump({"t": T0 - 100, "keep": True}, fh)
        write_log(d, [sup_line(T0 - 7200, "supervisor pid 11 starting; port 8766"),
                      sup_line(T0 - 98, "server exited (code 1) after stop request; exiting")])
        os.remove(os.path.join(d, DM.STATE_REL))
        f = Fake(d)
        acts = run(f, 0, 900)
        check("c6 -KeepAutostart (UPDATE / START's restart): held for 1 h", f.starts == 0 and acts[-1] == "stopped", acts)
        acts = run(f, 3700, 4600)
        check("c7 ... and brought back after that hour when nothing started it", f.starts == 1, acts)

        d = fresh(); tmp.append(d)
        write_log(d, [sup_line(T0 - 7200, "supervisor pid 11 starting; port 8766")])
        f = Fake(d)
        f.boot = T0 - 600
        acts = run(f, 0, 900)
        check("c8 the PC restarted since the supervisor's last start: the logon task decides, not this", f.starts == 0
              and acts[-1] == "stopped", acts)
        f.boot = T0 - 9000
        acts = run(f, 1800, 2700)
        check("c9 ... a boot before that start changes nothing", f.starts == 1, acts)
        d = fresh(); tmp.append(d)
        with open(os.path.join(d, "logs", "stop_bot.json"), "w") as fh:
            json.dump({"t": T0 - 7 * 86400, "keep": False}, fh)
        open(os.path.join(d, "logs", "supervisor.pid"), "w").write("123")
        os.utime(os.path.join(d, "logs", "supervisor.pid"), (T0 - 3 * 86400, T0 - 3 * 86400))
        f = Fake(d)
        acts = run(f, 0, 900)
        check("c10 a week-old STOP marker vs a supervisor running for 3 days (start line in an older log): not a stop", f.starts == 1, acts)
        os.remove(os.path.join(d, "logs", "supervisor.pid"))
        os.remove(os.path.join(d, DM.STATE_REL))
        f = Fake(d)
        f.up = True
        run(f, 1000)
        check("c11 (no pid file, no start line: the marker wins = stopped)", run(Fake(d), 1100, 2000)[-1] == "stopped", "")
        st = json.load(open(os.path.join(d, DM.STATE_REL)))
        st["sup_t"] = int(T0 - 3 * 86400)
        json.dump(st, open(os.path.join(d, DM.STATE_REL), "w"))
        f = Fake(d)
        acts = run(f, 3000, 3900)
        check("c12 ... unless the dead-man saw that supervisor's start while it answered (state sup_t)", f.starts == 1, acts)

        # d. ------------------------------------------------------------------------------------------------
        d = fresh(); tmp.append(d)
        f = Fake(d)
        r = [DM.maybe_run(server_up=False, root=d, env={"LE_DEADMAN": "0"}, box=f.box(), now=T0 + t) for t in (0, 900, 1800)]
        check("d1 LE_DEADMAN=0: never runs", r == [None, None, None] and f.starts == 0, r)
        r = [DM.maybe_run(server_up=False, root=d, env={"LE_DEADMAN": "1", "LE_SELFTEST_CHILD": "1"}, box=f.box(), now=T0 + t) for t in (0, 900)]
        check("d2 a PC self-test's child: never", r == [None, None] and f.starts == 0, r)
        check("d3 not Windows: off unless LE_DEADMAN=1", DM.enabled({}) == (os.name == "nt") and DM.enabled({"LE_DEADMAN": "1"}), "")
        r = [DM.maybe_run(server_up=False, root=d, env={"LE_DEADMAN": "1"}, box=f.box(), now=T0 + t) for t in (0, 900)]
        check("d4 LE_DEADMAN=1: maybe_run acts like step", f.starts == 1 and r[-1]["act"] == "started", r)
        check("d5 the run lock is released", not os.path.exists(os.path.join(d, "data", "deadman.lock")), "")

        # e. ------------------------------------------------------------------------------------------------
        f = Fake(fresh()); tmp.append(f.root)
        acts = run(f, *[i * 900 for i in range(9)])
        check("e1 at most 3 restarts in 2 h, then 'limit'", f.starts == 3 and "limit" in acts, (acts, f.starts))
        n_lim = sum(1 for t in f.told if "NOT restarted" in t[0])
        check("e2 ONE 'limit' line that day", n_lim == 1, f.told)
        acts = run(f, *[3 * 3600 + i * 900 for i in range(40)])
        check("e3 never more than 5 a day", f.starts == 5, f.starts)
        f = Fake(fresh(), sup=("alive", 99, T0 - 86400), owner=(55, "python.exe"), hg=3); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("e4 hang_guard's 3 kills in 2 h count: no 4th kill", not f.kills_py and acts[-1] == "limit", acts)

        # f. ------------------------------------------------------------------------------------------------
        alive = ("alive", 99, T0 - 86400)
        f = Fake(fresh(), sup=alive, guard=True, owner=(55, "python.exe")); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f1 a running hang guard: left to it", acts[-1] == "guard" and not f.kills_py and f.starts == 0, acts)
        f = Fake(fresh(), sup=alive, owner=(55, "python.exe")); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f2 live supervisor, hung python on the port, no guard: killed, NOT started beside it",
              f.kills_py == [55] and f.starts == 0 and acts[-1] == "restarted", (acts, f.kills_py, f.starts))
        f = Fake(fresh(), sup=alive, owner=(66, "nginx.exe")); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f3 another program on the port: nothing killed / started, one line", not f.kills_py and f.starts == 0 and acts[-1] == "report"
              and len(f.told) == 1, acts)
        f = Fake(fresh(), owner=(66, "nginx.exe")); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f3b no supervisor + another program on the port: no start", f.starts == 0 and acts[-1] == "report", acts)
        f = Fake(fresh(), sup=alive, kids=[(70, 900.0, False)]); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f4 the auto-update on start (a non-server python child): wait", acts[-1] == "waiting" and not f.kills_py, acts)
        f = Fake(fresh(), sup=alive, kids=[(71, 900.0, True)]); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f5 a server child that never opened the port in 5 min: killed", f.kills_py == [71] and f.starts == 0, (acts, f.kills_py))
        f = Fake(fresh(), sup=alive, kids=[(72, 30.0, True)], quiet=5.0); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f6 a crash-at-start loop (young child, busy log): report only", acts[-1] == "report" and not f.kills_py and f.starts == 0, acts)
        f = Fake(fresh(), sup=alive, kids=[], quiet=1800.0); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f7 a supervisor stuck with no server and a silent log: restarted", f.kills_sup == [99] and f.starts == 1, (acts, f.kills_sup))
        f = Fake(fresh(), sup=alive, kids=[], quiet=30.0); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f8 ... but not while its log is busy (the restart back-off)", not f.kills_sup and acts[-1] == "report", acts)
        for name, kw in (("supervisor", {"sup": ("unknown", 9, None)}), ("port", {"owner": "unknown"}),
                         ("children", {"sup": alive, "kids": None})):
            f = Fake(fresh(), **kw); tmp.append(f.root)
            if kw.get("kids", 0) is None:
                f.kids = None
            acts = run(f, 0, 900)
            check(f"f9 the {name} cannot be read: nothing", acts[-1] == "unknown" and f.starts == 0 and not f.kills_py, acts)
        f = Fake(fresh(), sup=("alive", 99, T0 + 800)); tmp.append(f.root)
        acts = run(f, 0, 900)
        check("f10 a supervisor started a moment ago: wait", acts[-1] == "waiting" and f.starts == 0, acts)

        # g. ------------------------------------------------------------------------------------------------
        f = Fake(fresh()); tmp.append(f.root)
        run(f, 0, 900)
        f.up = True
        acts = run(f, 1800)
        check("g1 the server answers: ok + a 'back' line after the restart", acts == ["ok"] and f.told[-1][2].startswith("hang:back:dm:"), f.told)
        n = len(f.told)
        f.up = False
        run(f, 2700)
        f.up = True
        run(f, 3600)
        check("g2 a short blip with no action: no 'back' line", len(f.told) == n, f.told[n:])
        st = json.load(open(os.path.join(f.root, DM.STATE_REL)))
        check("g3 state saved", st.get("since") is None and st.get("hist"), st)
        f = Fake(fresh()); tmp.append(f.root)
        r = DM.step(f.box(), server_up=True, now=T0)
        check("g4 the report's own probe says up: no ping needed", r["act"] == "ok", r)

        # h. ------------------------------------------------------------------------------------------------
        env = {"USERNAME": "Zorblax", "COMPUTERNAME": "DESKTOP-QQ7"}
        raw = (r'File "C:\Users\Zorblax\OneDrive\olympus\engine\lit_live.py", line 812 on DESKTOP-QQ7 for zorblax.trader@gmail.com '
               r'account MFFUEVBLDR123456789 /home/zorblax/bot/x.py exit -1073741510')
        m = DM.mask(raw, env)
        bad = [w for w in ("Zorblax", "zorblax", "DESKTOP-QQ7", "gmail", "123456789", "OneDrive", "Users", "/home") if w in m]
        check("h1 mask: no folder, user, PC name, email or account digits", not bad and "lit_live.py" in m, (bad, m))
        m2 = DM.mask(r'File "C:\Users\John Smith\OneDrive - Acme Inc\bot\server.py", line 9; /home/jane doe/x.py', {})
        check("h1b a user folder with a space, an employer's OneDrive name", not any(w in m2 for w in ("John", "Smith", "Acme", "jane"))
              and "server.py" in m2, m2)
        check("h2 a hex exit code survives the digit mask", DM.mask("exit 0xC000013A", env) == "exit 0xC000013A", DM.mask("exit 0xC000013A", env))
        d = fresh(); tmp.append(d)
        write_log(d, [sup_line(T0 - 300, "supervisor pid 11 starting; port 8766"),
                      "07:36:01 Traceback (most recent call last):",
                      r'07:36:01 OSError: [Errno 28] No space left on device: C:\Users\Zorblax\olympus\data\live_state.json acct 98765432',
                      sup_line(T0 - 200, "server exited with code -1073741510 after 12 s; restarting in 5 s"),
                      sup_line(T0 - 190, "server exited with code 1 after 3 s; restarting in 15 s")], mtime=T0 - 180)
        w = DM.why_down(d, T0, env=env, sup="alive")
        check("h3 why: exit codes, the error line, the supervisor, <= 200 chars", len(w) <= 200 and "exit 1 after 3s (x2)" in w
              and "No space left" in w and "sup alive" in w and "log quiet 3m" in w, w)
        check("h4 why is masked", not any(x in w for x in ("Zorblax", "98765432", "Users")), w)
        check("h5 why never raises on an empty folder", DM.why_down(tempfile.gettempdir() + "/nope_deadman", T0) == "", "")
        from tools import pc_report as PR
        snap = {"t": int(T0), "server": False, "server_hb": False, "why": w, "market_open": True, "nt": True}
        core, _exts = PR.split(PR.full(snap))
        rw = (core.get("reporter") or {}).get("why")
        check("h6 pc_report: the core post carries reporter.why while the server is down", bool(rw) and "No space left" in rw
              and len(rw) <= 200, core.get("reporter"))
        snap = {"t": int(T0), "server": True, "why": w, "market_open": True, "nt": True}
        core, _exts = PR.split(PR.full(snap))
        check("h7 ... and none while it answers", "why" not in (core.get("reporter") or {}), core.get("reporter"))
        big = {"t": int(T0), "server": False, "why": "x" * 900}
        check("h8 the post field is capped at 200", len(PR.full(big)["reporter"]["why"]) == 200, "")

        # i. ------------------------------------------------------------------------------------------------
        import subprocess as SP
        seen = []

        class P:
            def __init__(self, cmd, **kw):
                seen.append((cmd, kw))
        old = SP.Popen
        SP.Popen = P
        os.environ["LE_PC_REPORT"] = "1"
        try:
            d = fresh(); tmp.append(d)
            os.makedirs(os.path.join(d, "scripts"))
            open(os.path.join(d, "scripts", "run_bot.ps1"), "w").write("#")
            ok = DM.start_supervisor(d)
        finally:
            SP.Popen = old
            os.environ.pop("LE_PC_REPORT", None)
        cmd, kw = seen[0] if seen else ([], {})
        check("i1 the start = run_bot.ps1 hidden, nothing after -File <run_bot.ps1> (no phrase, no arming argument)",
              ok and cmd[0] == "powershell" and cmd[-2] == "-File" and cmd[-1].endswith("run_bot.ps1") and "-WindowStyle" in cmd, cmd)
        check("i2 the report's own marker is not passed to the bot server", "LE_PC_REPORT" not in kw.get("env", {}), sorted(kw.get("env", {}))[:5])
        check("i3 no run_bot.ps1 = no start", DM.start_supervisor(fresh()) is False, "")
        d = fresh(); tmp.append(d)
        check("i4 the real supervisor test: no pid file = dead", DM.sup_state(d)[0] == "dead", DM.sup_state(d))
        open(os.path.join(d, "logs", "supervisor.pid"), "w").write(str(os.getpid()))
        check("i5 a pid that is not PowerShell = dead (this python)", DM.sup_state(d)[0] in ("dead", "unknown"), DM.sup_state(d))
        check("i6 never a kill aimed at this process or its parents", DM.kill_python(os.getpid()) is False
              and DM.kill_python(os.getppid()) is False and DM.kill_supervisor(os.getppid()) is False, "")
        import inspect
        src = inspect.getsource(PR.main)
        check("i7 pc_report runs the dead-man only from the task (never the server's own keeper child, never a dry run)",
              'a.by != "keeper"' in src and "not a.dry_run" in src and "_dm.maybe_run(" in src, "")
        # j. clear_frozen (BOTS_BACK / START): the frozen listener + the old supervisor holding the mutex ----------------
        def cf(owner=(8001, "python.exe"), sups=((9001, 0.0),), srv=(8001,), up=False, flat=None, ages=None, held=0):
            k = {"py": [], "sup": [], "held": held}

            def po():
                if k["held"] > 0:
                    k["held"] -= 1
                    return owner
                return None if (k["py"] or k["sup"]) else owner
            fns = {"port_owner": po, "supervisors": lambda: list(sups) if sups is not None else None,
                   "servers": lambda: list(srv) if srv is not None else None, "up": lambda: up, "flat": lambda: flat,
                   "kill_py": lambda p: k["py"].append(p) or True, "kill_sup": lambda p: k["sup"].append(p) or True,
                   "wait": lambda x: None, "age": (lambda p: (ages or {}).get(p, 3600.0))}
            code, text = DM.clear_frozen(tmp[0], 8766, fns=fns)
            return code, text, k
        code, text, k = cf()
        check("j1 frozen python on the port + an old supervisor (mutex), flat: both stopped, supervisor first, exit 0",
              code == 0 and k["sup"] == [9001] and k["py"] == [8001] and text.startswith("stopped"), (code, text, k))
        code, text, k = cf(up=True)
        check("j2 the server answers: nothing stopped", code == 0 and not k["py"] and not k["sup"], (code, text))
        code, text, k = cf(owner=None, sups=(), srv=())
        check("j3 nothing in the way: nothing stopped", code == 0 and text == "nothing in the way" and not k["py"], text)
        code, text, k = cf(flat="an open MNQ leg in data/ninjatrader_state.json (protected)")
        check("j4 a trade may be open: refused (exit 1), nothing stopped", code == 1 and not k["py"] and not k["sup"], (code, text))
        code, text, k = cf(owner=(66, "nginx.exe"), srv=())
        check("j5 another program on the port: refused, nothing stopped", code == 1 and not k["py"] and not k["sup"], text)
        code, text, k = cf(ages={8001: 20.0})
        check("j6 a server started 20 s ago (still starting): not stopped", code == 0 and not k["py"] and "starting" in text, text)
        code, text, k = cf(ages={9001: None})
        check("j7 a bot process that cannot be read: refused (STOP_BOT)", code == 1 and not k["py"], text)
        code, text, k = cf(sups=None)
        check("j8 psutil missing: nothing stopped, the start goes on as before", code == 0 and not k["py"], text)
        code, text, k = cf(held=99)
        check("j9 the port still held after the stop: exit 1 (a FIX line, never a false OK)", code == 1, text)
        code, text, k = cf(owner=None, sups=((9002, 0.0),), srv=())
        check("j10 only an old supervisor holding the mutex (no listener): stopped", code == 0 and k["sup"] == [9002], (code, text, k))
        k14 = []
        code, text = DM.clear_frozen(tmp[0], 8766, fns={"env": {"LE_DEADMAN": "0"}, "kill_py": lambda p: k14.append(p) or True,
                                                        "kill_sup": lambda p: k14.append(p) or True})
        check("j14 LE_DEADMAN=0 (the off switch) covers clear_frozen too: nothing looked at or stopped", code == 0 and not k14, text)
        import subprocess as _subp
        gone = _subp.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        code, text, k = cf(ages={9001: float("inf")})
        check("j15 a process that ended between the listing and the look is not 'unreadable': no refusal of START / BOTS_BACK",
              DM._proc_age(gone.pid) == float("inf") and code == 0 and text.startswith("stopped"), (DM._proc_age(gone.pid), code, text))
        old_fs = DM.find_supervisors
        DM.find_supervisors = lambda root: [(4444, 12.0)]
        try:
            d = fresh(); tmp.append(d)
            st = DM.sup_state(d)
        finally:
            DM.find_supervisors = old_fs
        check("j11 no pid file but a run_bot.ps1 PowerShell runs: the dead-man sees a live supervisor (never starts beside it)",
              st == ("alive", 4444, 12.0), st)
        from tools import bots_back as BB
        check("j12 BOTS_BACK has --clear-frozen", "clear_frozen" in open(os.path.join(ROOT, "tools", "bots_back.py")).read()
              and "--clear-frozen" in open(os.path.join(ROOT, "scripts", "bots_back.ps1")).read() and BB is not None, "")
        import engine.go as GO
        check("j13 START's start_server clears a frozen server first", "clear_frozen()" in inspect.getsource(GO.start_server), "")
        # k. a REAL frozen listener (a python server.py that accepts and never answers) found by psutil and stopped ----------
        import socket
        import subprocess
        d = fresh(); tmp.append(d)
        with socket.socket() as so:
            so.bind(("127.0.0.1", 0))
            port = so.getsockname()[1]
        open(os.path.join(d, "server.py"), "w").write(
            "import socket, time\ns = socket.socket()\ns.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
            f"s.bind(('127.0.0.1', {port}))\ns.listen(5)\ntime.sleep(600)\n")
        pr = subprocess.Popen([sys.executable, "server.py"], cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            owner = None
            for _ in range(50):
                owner = DM.port_owner(port)
                if owner and owner != "unknown":
                    break
                time.sleep(0.1)
            seen = DM.server_procs(d)
            check("k1 psutil finds the frozen listener on the port and its server.py", isinstance(owner, tuple) and owner[0] == pr.pid
                  and seen == [pr.pid], (owner, seen))
            code, text = DM.clear_frozen(d, port, fns={"flat": lambda: None, "up": lambda: False, "age": lambda p: 3600.0,
                                                       "supervisors": lambda: []})
            gone = pr.wait(timeout=10) is not None
            check("k2 clear_frozen stops it and the port is free (flat)", code == 0 and gone and not DM.port_owner(port), (code, text))
        finally:
            if pr.poll() is None:
                pr.kill()
    finally:
        for d in tmp:
            shutil.rmtree(d, ignore_errors=True)
        for k, v in keep_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
