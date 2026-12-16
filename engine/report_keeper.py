"""REPORT KEEPER (night team C, 2026-11-16): the phone report keeps going even when its Windows task is missing.

Why: on 2026-11-15 the bots ran LIVE ARMED all evening, but the public ntfy status topic (tools/web_public/status_feed.json)
got nothing for 12+ hours and no trade pushes went out. The 15-minute report (tools/pc_report.py) only runs from the Windows
task "OlympusPCReport", and only tools/bat/BOTS_BACK.bat (or SETUP_EVERYTHING step 3, which it skips when both evals are already armed)
installs that task. Nothing re-installed it, nothing noticed it was missing.

What it does (a daemon thread of the bot server, started with the other watchers in server.py; read-only towards the bot):
  1. once per server start, on Windows: is the task OlympusPCReport there (schtasks /Query)? If not, it installs it the same
     way tools/bat/BOTS_BACK.bat does (scripts/pc_report_task.ps1, hidden window). So the next bot start or auto-update heals it.
  2. once per server start: `tools/pc_report.py --test` (makes your private alert topic when there is none and sends the one
     test push; a no-op when that topic was already tested). Its output is never logged (the topic stays private).
  3. every 5 minutes: when the report's own last run (data/pc_report/last.json "t") is older than LATE_S or missing, it runs
     the report itself (`tools/pc_report.py --quiet`, a hidden below-normal child). pc_report's run lock means the task and
     the keeper never send twice; when the task works, the keeper never runs anything.
  4. once per server start, on Windows: tools/task_audit.fix (night-tasks 2026-11-23: two schedulers posted the report
     every 15 min, 122 s apart): exactly one task runs the report; pc_report itself skips a full run within 5 min of the last.
  4b. once per server start, on Windows: engine/task_hide.repair (night-noflash 2026-12-05, at most once a day): our own scheduled
     tasks that would flash a console window are switched to a hidden launch (logs/task_hide.log).
  5. every 60 s (day-fastpost 2026-11-30): `tools/pc_report.py --tick --quiet`, the fast tick: an EVENT post on the public status
     topic at once when an account's position / today's $ / armed changed or the bot stopped (pc_report.fingerprint, debounced
     60 s, its own daily cap), else the hour's cadence post when due (RTH 09:25-16:10 ET: the core every 10 min). The phone
     probes ntfy every 60 s, so a trade shows there within ~1-2 minutes, not up to 15. Off alone: LE_FAST_TICK=0.
  6. (night-pcsilence 2026-12-15) every full tick: engine/net_watch.py (no good status post for 20 min -> probe the network ->
     one no-admin remedy: flush DNS / renew / Wi-Fi reconnect, a Wi-Fi off/on only when flat).
  7. (night-pcsilence) the keeper can no longer die or hang silently: every child's output goes through a file, never a pipe (a
     grandchild the report started - a PowerShell, NinjaTrader - kept the pipe open and subprocess.run(capture_output, timeout)
     waited for it forever), a timed-out child is stopped (only it: a grandchild may be NinjaTrader); every loop writes
     data/pc_report/keeper.json {t, pid, gen, revived}; a guard thread starts a fresh loop when the beat is STUCK_S old (the
     post's "dg" block shows ka / kr), and when a revived loop is stuck again: the server restart the phone's "restart" does
     (engine/remote_ctl._gated: supervised, every account flat, not 01:50-16:00 ET on a weekday while the bot runs, at most once
     per RESTART_GAP_S; exit 75 -> run_bot.ps1 starts it, the owner's own auto-resume decides arming).
  8. (owner 2026-12-15) once per server start, on Windows: the separate task OlympusReportGuard (engine/report_guard.py, every
     5 min OUTSIDE this server) is there, else installed (scripts/report_guard_task.ps1). Off: LE_REPORT_GUARD=0.
Never arms, starts, stops or routes anything; never reads the private ntfy settings itself. Every failure is soft (one log line).
Off: LE_REPORT_KEEPER=0, a dev / test server (LE_NO_AUTOSTART=1), the self-test's children (LE_SELFTEST_CHILD=1).
Tests: tests/test_report_keeper.py.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "data", "pc_report")
REPORT = os.path.join(ROOT, "tools", "pc_report.py")
TASK_PS1 = os.path.join(ROOT, "scripts", "pc_report_task.ps1")
TASK_NAME = "OlympusPCReport"
ARGUS_PS1 = os.path.join(ROOT, "scripts", "argus_task.ps1")
ARGUS_TASK = "OlympusArgus"          # night-1215: the independent ARGUS v2 watchdog task (installed only with LE_ARGUS_TASK=1)
GUARD_PS1 = os.path.join(ROOT, "scripts", "report_guard_task.ps1")
GUARD_TASK = "OlympusReportGuard"    # owner 12-15: the report guard task (engine/report_guard.py), on by default (LE_REPORT_GUARD=0 off)
FIRST_S = 120.0                  # after the server start (the bot's first heartbeat is written by then)
EVERY_S = 300.0
LATE_S = 20 * 60                 # the task runs every 15 minutes: older than this = the task is not doing its job
RUN_TIMEOUT_S = 300
TICK_S = 60.0                    # the fast tick (pc_report --tick): events at once, the RTH cadence
TICK_TIMEOUT_S = 120


def _kw() -> dict:
    if os.name != "nt":
        return {}
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
    return {"creationflags": flags}


BEAT_PATH = os.path.join(WORK, "keeper.json")
STUCK_S = 15 * 60                # the loop beats every TICK_S (60 s); a full tick may run a 5-min report: 15 min = stuck
GUARD_S = 60.0
RESTART_GAP_S = 6 * 3600
RESTART_STATE = os.path.join(ROOT, "data", "keeper_restart.json")


def default_run(argv, timeout):
    """(returncode, stdout) of a hidden child; never raises, never outlives its timeout by more than ~10 s.
    night-pcsilence: stdout goes to a temp FILE, not a pipe: with capture_output a grandchild that inherited the pipe (the
    report may open NinjaTrader / start a detached job) kept subprocess.run reading to EOF after the child ended or timed out
    (on Windows without end), so one such grandchild froze the keeper for good. Only the direct child is killed on a timeout,
    never its tree: a grandchild may be NinjaTrader or a server the report started on purpose."""
    import tempfile
    try:
        with tempfile.TemporaryFile() as out:
            p = subprocess.Popen(argv, cwd=ROOT, stdout=out, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **_kw())
            try:
                rc = p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:
                    p.kill()
                    p.wait(timeout=10)
                except Exception:  # noqa: BLE001
                    pass
                return -1, "TimeoutExpired"
            out.seek(0)
            return rc, out.read(200000).decode("utf-8", "replace")
    except Exception as e:
        return -1, f"{e.__class__.__name__}"


def safe_restart(why: str, now=None, env=None, exit_fn=None, flat_fn=None, bot=None, state_path: str = RESTART_STATE, log=print) -> str:
    """The phone's "restart" (engine/remote_ctl._gated) from the keeper guard: -> 'restart' (exits unless exit_fn) | why not.
    Supervised only (run_bot.ps1 starts it again on exit 75), every account flat (engine/deadman.flat_reason: the bot's files AND
    NinjaTrader's own position files), not 01:50-16:00 ET on a weekday while the bot runs, at most once per RESTART_GAP_S.
    Never arms: the server's own auto-resume (the owner's opt-in) decides after the start."""
    e = os.environ if env is None else env
    now = float(now or time.time())
    if e.get("LE_SUPERVISED") != "1":
        return "not supervised (run_bot.ps1 would not start it again)"
    try:
        why_open = (flat_fn or (lambda: __import__("engine.deadman", fromlist=["flat_reason"]).flat_reason(ROOT)))()
    except Exception as ex:  # noqa: BLE001
        why_open = f"cannot tell if flat ({ex.__class__.__name__})"
    if why_open:
        return f"not flat ({str(why_open)[:80]})"
    try:
        from . import autoupdate as au
        if bot is None:
            from . import live as _live
            bot = _live.BOT
        if getattr(bot, "running", False) and au.in_blackout(now):
            return "trading hours (no restart 01:50-16:00 ET on a weekday while the bot runs)"
    except Exception as ex:  # noqa: BLE001
        return f"cannot check the hours ({ex.__class__.__name__})"
    try:
        with open(state_path, "r", encoding="utf-8") as fh:
            last_t = float((json.load(fh) or {}).get("t") or 0)
    except Exception:  # noqa: BLE001
        last_t = 0.0
    if 0 <= now - last_t < RESTART_GAP_S:
        return "restarted for this less than 6 h ago"
    try:
        os.makedirs(os.path.dirname(state_path), exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump({"t": int(now), "why": str(why)[:120]}, fh)
    except OSError:
        pass
    log(f"[report keeper] {why}: every account flat, restarting the server (exit 75; the supervisor starts it again)")
    if exit_fn is not None:
        exit_fn(75)
        return "restart"
    try:
        from .autoupdate import mark_deliberate_restart
        mark_deliberate_restart("report keeper stuck")
    except Exception:  # noqa: BLE001
        pass
    try:
        bot._save_state()
    except Exception:  # noqa: BLE001
        pass
    try:
        from .autoupdate import RESTART_CODE
    except Exception:  # noqa: BLE001
        RESTART_CODE = 75
    os._exit(RESTART_CODE)
    return "restart"


def _python() -> str:
    exe = sys.executable or "python"
    if os.name == "nt" and os.path.basename(exe).lower() == "pythonw.exe":
        alt = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.exists(alt):
            return alt
    return exe


class Keeper:
    def __init__(self, work: str = WORK, run=None, clock=time.time, is_windows: bool | None = None, log=None):
        self.work, self.run, self.clock = work, run or default_run, clock
        self.windows = (os.name == "nt") if is_windows is None else is_windows
        self.log = log or (lambda t: print(t, flush=True))
        self.task_checked = False
        self.argus_checked = False
        self.guard_checked = False
        self.tested = False
        self.cleaned = False
        self.hidden = False
        self.last: dict = {}
        self._stop = threading.Event()
        self._thread = None
        self._guard = None
        self.gen = 0                  # night-pcsilence: the loop generation (a revived loop makes the stuck one exit when it wakes)
        self.beat_t = 0.0
        self.revived = 0
        self.revived_t = 0.0
        self.beat_path = BEAT_PATH if work == WORK else os.path.join(work, "keeper.json")

    # ------------------------------------------------------------------ pieces
    def report_age(self, now=None):
        now = int(now or self.clock())
        try:
            with open(os.path.join(self.work, "last.json"), "r", encoding="utf-8") as fh:
                t = int(float((json.load(fh) or {}).get("t") or 0))
        except Exception:
            t = 0
        return (now - t) if t else None

    def ensure_task(self) -> str:
        """'there' | 'installed' | 'failed' | 'skip' (not Windows / no script). Once per server start."""
        self.task_checked = True
        if not self.windows:
            return "skip"
        rc, _ = self.run(["schtasks", "/Query", "/TN", TASK_NAME], 20)
        if rc == 0:
            return "there"
        if not os.path.exists(TASK_PS1):
            return "skip"
        rc, out = self.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", TASK_PS1,
                            "-Python", _python()], 120)
        ok = rc == 0
        self.log(f"[report keeper] the phone report task {TASK_NAME} was missing: {'re-installed' if ok else 'could not re-install it (the keeper runs the report itself)'}")
        return "installed" if ok else "failed"

    def ensure_argus_task(self, env=None) -> str:
        """night-1215: 'off' (LE_ARGUS_TASK is not 1: the default) | 'skip' | 'there' | 'installed' | 'failed'. Once per start."""
        self.argus_checked = True
        e = os.environ if env is None else env
        if str(e.get("LE_ARGUS_TASK", "")).strip() != "1":
            return "off"
        if not self.windows or not os.path.exists(ARGUS_PS1):
            return "skip"
        rc, _ = self.run(["schtasks", "/Query", "/TN", ARGUS_TASK], 20)
        if rc == 0:
            return "there"
        rc, _ = self.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", ARGUS_PS1,
                          "-Python", _python()], 120)
        self.log(f"[report keeper] the ARGUS watchdog task {ARGUS_TASK} was missing: {'installed' if rc == 0 else 'could not install it'}")
        return "installed" if rc == 0 else "failed"

    def ensure_guard_task(self, env=None) -> str:
        """owner 2026-12-15 ("make something that keeps it running"): the independent report guard task (engine/report_guard.py,
        every 5 min, outside this server) -> 'off' (LE_REPORT_GUARD=0) | 'skip' | 'there' | 'installed' | 'failed'. Once per start."""
        self.guard_checked = True
        e = os.environ if env is None else env
        if str(e.get("LE_REPORT_GUARD", "1")).strip().lower() in ("0", "off", "false"):
            return "off"
        if not self.windows or not os.path.exists(GUARD_PS1):
            return "skip"
        rc, _ = self.run(["schtasks", "/Query", "/TN", GUARD_TASK], 20)
        if rc == 0:
            return "there"
        rc, _ = self.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", GUARD_PS1,
                          "-Python", _python()], 120)
        self.log(f"[report keeper] the report guard task {GUARD_TASK}: {'installed' if rc == 0 else 'could not install it'}")
        return "installed" if rc == 0 else "failed"

    def ensure_topic(self) -> bool:
        """pc_report --test once per server start: makes the private alert topic if there is none, one test push the first
        time. Its output (it names the topic) is never logged."""
        self.tested = True
        rc, _ = self.run([_python(), "-X", "utf8", REPORT, "--test"], 60)
        return rc == 0

    def run_report(self) -> bool:
        rc, _ = self.run([_python(), "-X", "utf8", REPORT, "--by", "keeper", "--quiet"], RUN_TIMEOUT_S)
        return rc == 0

    def fast_tick(self) -> int:
        """pc_report --tick once (a hidden child; exit 3 = a report run holds the lock: the next tick tries again)."""
        rc, _ = self.run([_python(), "-X", "utf8", REPORT, "--tick", "--quiet"], TICK_TIMEOUT_S)
        return rc

    def clean_tasks(self) -> dict:
        """Once per server start (the server restarts after every update): tools/task_audit.fix, ONE task runs the report
        (our own extra report tasks removed by exact name, a foreign one only named in logs/task_cleanup.log). Soft."""
        self.cleaned = True
        if not self.windows:
            return {"ok": False, "why": "not Windows"}
        try:
            from tools import task_audit
            r = task_audit.fix(run=self.run, is_windows=True, python=_python())
            for ln in r.get("lines") or []:
                self.log(f"[report keeper] {ln}")
            return r
        except Exception as e:
            return {"ok": False, "why": f"{e.__class__.__name__}"}

    def hide_tasks(self) -> dict:
        """Once per server start (engine/task_hide, itself once a day): our own scheduled tasks that would flash a console in the
        owner's session are switched to a hidden launch (pythonw / wscript hidden.vbs). Only on the real PC run (a test's fake
        runner skips it). Soft."""
        self.hidden = True
        if not self.windows or self.run is not default_run:
            return {"ok": False, "why": "skip"}
        try:
            from . import task_hide
            r = task_hide.repair()
            if r.get("fixed"):
                self.log(f"[report keeper] no console flashes: {', '.join(r['fixed'])} now run hidden (logs/task_hide.log)")
            return r
        except Exception as e:
            return {"ok": False, "why": f"{e.__class__.__name__}"}

    # ------------------------------------------------------------------ one tick
    def tick(self, now=None) -> dict:
        now = int(now or self.clock())
        res = {"t": now}
        try:
            if not self.task_checked:
                res["task"] = self.ensure_task()
            if not self.cleaned:
                res["tasks"] = (self.clean_tasks() or {}).get("report_tasks")
            if not self.hidden:
                res["hidden"] = (self.hide_tasks() or {}).get("fixed")
            if not self.tested:
                res["topic"] = self.ensure_topic()
            if not self.argus_checked:
                res["argus_task"] = self.ensure_argus_task()
            if not self.guard_checked:
                res["guard_task"] = self.ensure_guard_task()
            age = self.report_age(now)
            res["age_s"] = age
            if age is None or age > LATE_S:
                res["ran"] = self.run_report()
                if not self.last.get("ran_once"):
                    self.log(f"[report keeper] the 15-minute phone report was {'never run' if age is None else f'{age // 60} min late'}: "
                             f"the bot server ran it {'(sent)' if res['ran'] else '(failed softly)'}")
                res["ran_once"] = True
            else:
                res["ran"] = False
                res["ran_once"] = self.last.get("ran_once", False)
            if self.run is default_run:          # night-pcsilence: no good post for 20 min -> probe + one no-admin remedy
                try:
                    from . import net_watch
                    nw = net_watch.maybe_run(by="keeper")
                    res["net"] = (nw or {}).get("act")
                except Exception as e:  # noqa: BLE001
                    res["net"] = f"error {e.__class__.__name__}"
        except Exception as e:
            res["error"] = f"{e.__class__.__name__}: {e}"
        self.last = res
        return res

    # ------------------------------------------------------------------ beat + guard (night-pcsilence)
    def beat(self, now=None) -> None:
        self.beat_t = float(now or self.clock())
        try:
            os.makedirs(os.path.dirname(self.beat_path), exist_ok=True)
            tmp = self.beat_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"t": int(self.beat_t), "pid": os.getpid(), "gen": self.gen, "revived": self.revived,
                           "net": self.last.get("net"), "fast_rc": self.last.get("fast_rc")}, fh)
            from .fsutil import replace as _fs_replace   # retried: Windows / OneDrive lock the target a moment
            _fs_replace(tmp, self.beat_path)
        except OSError:
            pass

    def guard_step(self, now=None, restart=None) -> str:
        """One guard look: 'ok' | 'revived' | <safe_restart's answer>. A loop whose beat is STUCK_S old gets a fresh loop thread
        (the stuck one exits when it wakes: its generation is old); stuck again within 2 h of a revival = the safe restart."""
        now = float(now or self.clock())
        if not self.beat_t or now - self.beat_t < STUCK_S:
            return "ok"
        if self.revived and now - self.revived_t < 2 * 3600 and now - self.revived_t >= STUCK_S:
            r = (restart or safe_restart)(f"the report keeper was stuck twice (beat {int((now - self.beat_t) // 60)} min old)")
            self.log(f"[report keeper] stuck again after a revive: {r}")
            self.revived_t = now                     # one restart try per STUCK_S
            return r
        if self.revived and now - self.revived_t < STUCK_S:
            return "ok"
        self.revived += 1
        self.revived_t = now
        self.log(f"[report keeper] the loop has not beaten for {int((now - self.beat_t) // 60)} min: a fresh loop starts (revive {self.revived})")
        self._spawn()
        return "revived"

    def _guard_loop(self):
        while not self._stop.wait(GUARD_S):
            try:
                self.guard_step()
            except Exception:  # noqa: BLE001
                pass

    def _spawn(self, first: bool = False):
        self.gen += 1
        self._thread = threading.Thread(target=self._loop, args=(self.gen, first), name=f"report-keeper-{self.gen}", daemon=True)
        self._thread.start()

    # ------------------------------------------------------------------ thread
    def _loop(self, gen: int = 0, first: bool = True):
        if first:
            self.beat()                          # the guard counts from the start, not from the first tick
            if self._stop.wait(FIRST_S):
                return
        fast = os.environ.get("LE_FAST_TICK") != "0"
        next_full = 0.0
        while gen == self.gen:                   # a revived loop took over: this one (it woke up after all) leaves
            now = self.clock()
            try:                                 # night-pcsilence: nothing in one tick may end the loop
                if now >= next_full:
                    self.tick()
                    next_full = now + EVERY_S
                elif fast:
                    self.last["fast_rc"] = self.fast_tick()
            except Exception:  # noqa: BLE001
                pass
            if gen != self.gen:
                return
            self.beat()
            if self._stop.wait(TICK_S if fast else EVERY_S):
                return

    def start(self):
        if os.environ.get("LE_REPORT_KEEPER") == "0" or os.environ.get("LE_NO_AUTOSTART") == "1" \
                or os.environ.get("LE_SELFTEST_CHILD") == "1":
            return False
        if self._thread and self._thread.is_alive():
            return True
        from . import pc_identity                    # day-noleak 2026-11-26: a sandbox's keeper posted a real status
        if not pc_identity.may_post("report keeper", log=self.log):
            return False
        self._spawn(first=True)
        self._guard = threading.Thread(target=self._guard_loop, name="report-keeper-guard", daemon=True)
        self._guard.start()
        return True

    def stop(self):
        self._stop.set()

    def status(self) -> dict:
        return {**self.last, "beat_t": int(self.beat_t), "revived": self.revived, "gen": self.gen}
