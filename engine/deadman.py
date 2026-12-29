"""DEAD-MAN restart: the bot server is brought back from OUTSIDE the server (day-deadman 2026-12-08). docs/SELF_HEAL.md.

What happened (2026-12-08): the PC's bot server stopped answering at ~07:36 ET and stayed down all day in market hours (all
accounts flat, NinjaTrader up). Nothing brought it back: scripts/run_bot.ps1 only restarts a server that EXITS; engine/hang_guard
is started BY server.py (gone with the server tree / the supervisor); engine/self_heal.fix_server only REPORTED it; Telegram
/restart and the auto-update live INSIDE the dead server. The only process still alive was the 15-minute report task
(tools/pc_report.py). So this runs there: tools/pc_report.main -> maybe_run(), right after the report run.

One step per report run (rate: the task's 15 minutes):
  * the server answers (the report's own probe, else GET /api/health/alive twice) -> the episode ends; nothing else.
  * it does not answer: counted. It acts only on the 2nd silent run in a row that is >= MIN_DOWN_S after the first, and only when
      - data/autostart.json says the bot should run, logs/supervisor.stop is absent, and the last stop was not on purpose
        (stopped_on_purpose: STOP_BOT's marker logs/stop_bot.json / the supervisor's own "stop" lines are newer than its last start;
        the PC restarted since that start = the logon task LiquidityEngine decides, not this);
      - EVERY account is flat by the files (engine/autoupdate.files_flat_reason, as hang_guard / the update): a trade may be
        open = never anything (ONE phone line), the stop and target sit at the broker;
      - the process list can be read (psutil); anything it cannot tell = nothing is done.
    Then exactly one remedy:
      a. NO live supervisor (logs/supervisor.pid gone / dead / another program; same test as self_heal's pid fault): a hung
         python left on the port is killed first (hang_guard.kill_tree: python only), then scripts/run_bot.ps1 is started
         hidden, the SAME start as START BOT / BOTS_BACK / the logon task (engine/go.start_server). The server's own
         auto-resume then decides arming with the owner's existing opt-in (engine/autoresume.py): nothing here arms, passes a
         phrase, or places an order. run_bot.ps1 itself refuses a second copy (mutex + port), and nothing starts while any
         server.py of this folder still runs off the port (server_procs), so it can never double a bot.
      b. a live supervisor but no running hang guard (data/hang_guard_<pid>.lock): a python holding the port that does not
         answer is killed (the supervisor restarts it in ~5 s); a supervisor child python that never opened the port for
         START_GRACE_S is killed; a supervisor whose log has been silent LOG_QUIET_S with no server child at all (stuck on a
         pipe) is killed and a fresh run_bot.ps1 started. A crash-at-start loop (the log is busy) is REPORTED only: the "why"
         line below names it.
      c. a running hang guard: left to it (it restarts / holds by itself).
    At most MAX_ACTS actions per WINDOW_S (hang_guard's own kills count too) and MAX_DAY per ET day: then ONE line, a human looks.
    One phone line per action (engine/alert_bus, else the PC's ntfy notice: hang_guard.default_notify).
  * why_down(): the tiny privacy-safe "why" (<= 200 chars) the report adds to its status post while the server is down: the last
    error line of logs/server-*.log, the supervisor's exit codes, the hang stack's top frame, the supervisor's state, this
    module's last action. No folder, no user / PC name, no email, digit runs of 5+ masked.

Off: LE_DEADMAN=0. Windows only (LE_DEADMAN=1 forces it elsewhere); never in a PC self-test's child. State: data/deadman.json,
log: logs/deadman.log (both gitignored). Tests: tests/test_deadman.py.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_REL = os.path.join("data", "deadman.json")
LOG_REL = os.path.join("logs", "deadman.log")
RUN_BOT_REL = os.path.join("scripts", "run_bot.ps1")
PORT = int(os.environ.get("PORT") or 8766)

DOWN_RUNS = 2                    # silent report runs in a row before anything is done
MIN_DOWN_S = 240                 # ... and the first one at least this long ago (two runs seconds apart are not "2 runs")
STALE_GAP_S = 45 * 60            # the last look older than this (PC asleep / task off): a new episode starts at 1
SUP_GRACE_S = 300                # a supervisor started this recently may still be starting (auto-update on start, imports)
START_GRACE_S = 300              # a supervisor's server child this old that never opened the port = hung at start
LOG_QUIET_S = 600                # a supervisor whose server log is silent this long, with no server child = stuck
KEEP_STOP_S = 3600               # STOP_BOT -KeepAutostart (UPDATE.bat, START's restart): a stop on purpose for this long
MAX_ACTS, WINDOW_S = 3, 2 * 3600  # as hang_guard: no restart loop
MAX_DAY = 5                      # and never more than this a day
WHY_MAX = 200
SUP_NAMES = ("powershell", "pwsh")


def _now() -> float:
    return time.time()


def _hm(t) -> str:
    return dt.datetime.fromtimestamp(float(t), ET).strftime("%H:%M")


def _day(t) -> str:
    return dt.datetime.fromtimestamp(float(t), ET).date().isoformat()


def _read_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _write_json(p, obj) -> None:
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(obj, fh)
        from .fsutil import replace as _replace          # Windows / OneDrive locks: retries
        _replace(p + ".tmp", p)
    except OSError:
        pass


def enabled(env=None) -> bool:
    e = os.environ if env is None else env
    sw = str(e.get("LE_DEADMAN", "")).strip().lower()
    if sw in ("0", "off", "false", "no"):
        return False
    if e.get("LE_SELFTEST_CHILD") == "1":
        return False                                  # a PC self-test's child (sealed temp folders)
    return os.name == "nt" or sw in ("1", "on", "true", "yes")


# ------------------------------------------------------------------------------------------------ privacy
def mask(s, env=None) -> str:
    """One line, privacy-safe: no folder (a path keeps its file name), no user / PC name, no email, digit runs of 5+ masked
    (broker ids, pids); then site_privacy's generic masks. Never raises."""
    e = os.environ if env is None else env
    try:
        t = " ".join(str(s or "").split())
        t = re.sub(r"(?i)([\\/](?:users|home|documents and settings)[\\/])[^\\/\"'<>|]{1,64}?(?=[\\/])", r"\1~", t)   # a name with spaces
        t = re.sub(r"(?i)onedrive[^\\/\"'<>|]{0,64}?(?=[\\/])", "OneDrive", t)                     # "OneDrive - <employer>"
        t = re.sub(r"(?:[^\s\\\"'<>|]*\\)+", "", t)                    # Windows folders (C:\...\, \\server\share\): the file name stays
        t = re.sub(r"(?<![\w.])/(?:home|Users|root|mnt|tmp|var|opt|srv)/[^\s\"'<>|,;]*",
                   lambda m: m.group(0).rstrip("/").split("/")[-1] or "<path>", t)
        t = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "<email>", t)
        for k, rep in (("USERNAME", "<you>"), ("USER", "<you>"), ("COMPUTERNAME", "<pc>"), ("USERDOMAIN", "<pc>")):
            v = str(e.get(k) or "").strip()
            if len(v) >= 3:
                t = re.sub(re.escape(v), rep, t, flags=re.I)
        t = re.sub(r"0x[0-9A-F]{8}|\d{5,}", lambda m: m.group(0) if m.group(0).startswith("0x") else "#", t)
        try:
            from tools import site_privacy as _sp
            t = _sp.clean_string(t)
        except Exception:  # noqa: BLE001
            pass
        return t
    except Exception:  # noqa: BLE001
        return ""


def _code(c: str) -> str:
    """A Windows exit code as Windows shows it: -1073741510 -> 0xC000013A (the masks would eat the long decimal)."""
    try:
        n = int(c)
    except ValueError:
        return c
    return f"0x{n & 0xFFFFFFFF:08X}" if (n < 0 or n > 255) else str(n)


# ------------------------------------------------------------------------------------------------ the server log
SUP_RX = re.compile(r"\[supervisor\] (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (.*)")
ERR_RX = re.compile(r"(Traceback|Error\b|Error:|Exception\b|Exception:|FATAL|CRITICAL|Errno|failed|cannot|could not)", re.I)


def log_files(root: str) -> list:
    return sorted(glob.glob(os.path.join(root, "logs", "server-*.log")))[-2:]


def log_tail(root: str, max_bytes: int = 96 * 1024) -> list:
    """The last lines of the newest two supervisor logs (oldest first)."""
    out = []
    for p in log_files(root):
        try:
            with open(p, "rb") as fh:
                fh.seek(0, 2)
                n = fh.tell()
                fh.seek(max(0, n - max_bytes))
                out += fh.read().decode("utf-8", "replace").splitlines()[1 if n > max_bytes else 0:]
        except OSError:
            continue
    return out


def _sup_t(stamp: str) -> float | None:
    try:
        return time.mktime(time.strptime(stamp, "%Y-%m-%d %H:%M:%S"))   # the supervisor writes the PC's local time
    except (ValueError, OverflowError):
        return None


def sup_events(lines) -> list:
    """[(t, text)] of the supervisor's own lines."""
    out = []
    for ln in lines:
        m = SUP_RX.search(ln)
        if m:
            t = _sup_t(m.group(1))
            if t is not None:
                out.append((t, m.group(2)))
    return out


def log_quiet_s(root: str, now: float) -> float | None:
    """Seconds since the newest server log was written (None: no log)."""
    fs = log_files(root)
    try:
        return max(0.0, now - os.path.getmtime(fs[-1])) if fs else None
    except OSError:
        return None


def pid_t(root: str) -> float | None:
    """When the supervisor wrote logs/supervisor.pid (= its start; the file stays while it runs and after a hard kill)."""
    try:
        return os.path.getmtime(os.path.join(root, "logs", "supervisor.pid"))
    except OSError:
        return None


def boot_t() -> float | None:
    ps = _ps()
    try:
        return float(ps.boot_time()) if ps is not None else None
    except Exception:  # noqa: BLE001
        return None


def stopped_on_purpose(root: str, now: float, lines=None, seen_t=None, booted=...) -> str | None:
    """Why the bot is stopped on purpose (None = not): the stop file, no autostart.json, STOP_BOT's marker newer than the
    supervisor's last start (a -KeepAutostart stop: for KEEP_STOP_S), the supervisor's own last word was a stop request, or the
    PC restarted since the supervisor last started (the logon task LiquidityEngine decides that start, not this).
    The last start = the newest of its "starting" log line, logs/supervisor.pid's time and seen_t (the pid file time this
    module saw while the server answered: a supervisor running for days has its start line in an older log)."""
    if os.path.isfile(os.path.join(root, "logs", "supervisor.stop")):
        return "logs/supervisor.stop is there (STOP BOT)"
    if not os.path.isfile(os.path.join(root, "data", "autostart.json")):
        return "the bot was stopped on purpose (no data/autostart.json)"
    ev = sup_events(log_tail(root) if lines is None else lines)
    start_t = max([t for t, x in ev if "starting;" in x and "supervisor pid" in x] + [pid_t(root) or 0.0, float(seen_t or 0)])
    bt = boot_t() if booted is ... else booted
    if bt and start_t and bt > start_t + 60:
        return "the PC restarted since the bot last started (its logon start decides)"
    stop_t = max([t for t, x in ev if "stop file found" in x or "after stop request" in x] or [0.0])
    mk = _read_json(os.path.join(root, "logs", "stop_bot.json"), None)
    mt = 0.0
    if isinstance(mk, dict):
        try:
            mt = float(mk.get("t") or 0)
        except (TypeError, ValueError):
            mt = 0.0
    if mt and mt >= start_t - 5:                       # STOP_BOT ran after the supervisor's last start (scripts/stop_bot.ps1)
        if not mk.get("keep"):
            return f"STOP_BOT ran at {_hm(mt)} ET"
        if now - mt < KEEP_STOP_S:
            return f"a restart (STOP_BOT -KeepAutostart) began at {_hm(mt)} ET"
        if not stop_t or mt - 30 <= stop_t <= mt + 180:
            return None                                # that restart's stop, an hour ago, and nothing started since: bring it back
    if stop_t and stop_t >= start_t:
        return "the supervisor's last word was a STOP request"
    return None


def why_down(root: str = ROOT, now: float | None = None, env=None, sup=None) -> str:
    """The tiny "why" for the status post while the server is down (<= WHY_MAX chars, masked). Never raises."""
    try:
        now = _now() if now is None else now
        lines = log_tail(root, 48 * 1024)
        parts = []
        ev = sup_events(lines)
        codes = []
        for t, x in ev[-12:]:
            m = re.search(r"exited with code (-?\d+) after (\d+) s", x)
            if m:
                codes.append((_code(m.group(1)), int(m.group(2))))
        if codes:
            last = codes[-1]
            parts.append(f"exit {last[0]} after {last[1]}s" + (f" (x{len(codes)})" if len(codes) > 1 else ""))
        elif ev:
            parts.append("sup: " + ev[-1][1][:50])
        err = next((ln for ln in reversed(lines) if "[supervisor]" not in ln and ERR_RX.search(ln)), "")
        if err:
            err = mask(re.sub(r"^\d\d:\d\d:\d\d\s+", "", err.strip()), env)
            parts.append("err: " + err[:90])
        try:
            from . import hang_guard as _hg
            where = _hg.where_stuck(now - 6 * 3600 + _hg.DUMP_S + 60, os.path.join(root, "logs", "hang_stacks.txt"))
        except Exception:  # noqa: BLE001
            where = ""
        if where:
            parts.append("stuck: " + os.path.basename(where.replace("\\", "/"))[:60])
        try:                                 # night-pcfix: the web listener closed by a failed accept (engine/listener_guard.py)
            from . import listener_guard as _lg
            lf = _lg.last(root, now, since=now - 3600)
        except Exception:  # noqa: BLE001
            lf = None
        if lf:
            parts.insert(0, f"{'port closed' if lf.get('closed') else 'accept err'} {_hm(lf['t'])}: {str(lf.get('exc') or '')[:70]}")
        q = log_quiet_s(root, now)
        if q is not None and q >= 120:
            parts.append(f"log quiet {int(q // 60)}m")
        if sup:
            parts.append(f"sup {sup}")
        st = _read_json(os.path.join(root, STATE_REL), {}) or {}
        la = st.get("last") if isinstance(st.get("last"), dict) else None
        if la and now - float(la.get("t") or 0) < 6 * 3600:
            parts.append(f"dm {la.get('act')} {_hm(la['t'])}" + ("" if la.get("ok") else " FAILED"))
        return mask(" | ".join(parts), env)[:WHY_MAX]
    except Exception:  # noqa: BLE001
        return ""


# ------------------------------------------------------------------------------------------------ the PC's processes (psutil)
def _ps():
    try:
        import psutil
        return psutil
    except Exception:  # noqa: BLE001
        return None


def ping(port: int = PORT, tries: int = 2, timeout: float = 10.0) -> bool:
    for i in range(tries):
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/health/alive", headers={"User-Agent": "olympus-deadman/1"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.status == 200:
                    return True
        except Exception:  # noqa: BLE001
            pass
        if i + 1 < tries:
            time.sleep(3)
    return False


def find_supervisors(root: str) -> list | None:
    """[(pid, started_t)] of every PowerShell running scripts/run_bot.ps1 of this bot folder (by command line), whatever
    logs/supervisor.pid says: a frozen old supervisor still holds the mutex Local\\LiquidityEngineSupervisor, so a new
    run_bot.ps1 exits silently ("mutex held"). None when psutil is missing."""
    ps = _ps()
    if ps is None:
        return None
    want = os.path.normcase(os.path.realpath(root))
    out = []
    try:
        for p in ps.process_iter(["pid", "name", "cmdline", "create_time"]):
            try:
                if str(p.info.get("name") or "").lower().split(".")[0] not in SUP_NAMES:
                    continue
                cl = " ".join(p.info.get("cmdline") or []).lower()
                if "run_bot" not in cl:
                    continue
                if want.lower() in os.path.normcase(cl).lower() or "scripts" not in cl:
                    out.append((int(p.info["pid"]), float(p.info.get("create_time") or 0)))
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        return None
    return out


def _sup_pidfile(root: str) -> tuple:
    p = os.path.join(root, "logs", "supervisor.pid")
    try:
        with open(p, encoding="ascii", errors="replace") as fh:
            pid = int((fh.read().strip().splitlines() or ["0"])[0] or 0)
        pt = os.path.getmtime(p)
    except (OSError, ValueError):
        return "dead", 0, None
    if pid <= 0:
        return "dead", 0, None
    ps = _ps()
    if ps is None:
        return "unknown", pid, pt
    try:
        pr = ps.Process(pid)
        name = (pr.name() or "").lower()
        ct = pr.create_time()
    except ps.NoSuchProcess:
        return "dead", pid, pt
    except Exception:  # noqa: BLE001
        return "unknown", pid, pt
    if name.split(".")[0] not in SUP_NAMES:
        return "dead", pid, pt
    if ct > pt + 120:
        return "dead", pid, pt                         # the pid was reused by a PowerShell started after the pid file
    try:
        cl = " ".join(pr.cmdline() or []).lower()
        if cl and "run_bot" not in cl:
            return "dead", pid, pt                     # a PowerShell that is not the supervisor
    except Exception:  # noqa: BLE001
        pass
    return "alive", pid, ct


def sup_state(root: str) -> tuple:
    """("alive" | "dead" | "unknown", pid, started_t): the supervisor of logs/supervisor.pid ("alive" = that pid runs as
    PowerShell started after the pid file was written, a readable command line naming run_bot.ps1); when that file says
    dead, any other PowerShell running this folder's run_bot.ps1 (a supervisor whose pid file is gone still holds the
    mutex). "unknown" = it cannot tell (never guessed)."""
    st = _sup_pidfile(root)
    if st[0] != "dead":
        return st
    others = find_supervisors(root)
    if others:
        pid, ct = sorted(others, key=lambda x: x[1])[-1]
        return "alive", pid, ct
    return st


def port_owner(port: int = PORT):
    """(pid, lower name) of the process listening on the port, None when nothing listens, "unknown" when it cannot tell."""
    ps = _ps()
    if ps is None:
        return "unknown"
    try:
        for c in ps.net_connections(kind="tcp"):
            if c.status == ps.CONN_LISTEN and c.laddr and c.laddr.port == int(port):
                pid = int(c.pid or 0)
                if not pid:
                    return "unknown"
                try:
                    return pid, (ps.Process(pid).name() or "").lower()
                except Exception:  # noqa: BLE001
                    return pid, ""
        return None
    except Exception:  # noqa: BLE001
        return "unknown"


def py_children(pid: int, now: float) -> list:
    """[(pid, age_s, is_server)] of the supervisor's python children: server.py, or another one (the auto-update on start);
    None when it cannot tell (a command line that cannot be read is never guessed)."""
    ps = _ps()
    if ps is None or not pid:
        return None
    try:
        out = []
        for c in ps.Process(pid).children(recursive=False):
            try:
                if not (c.name() or "").lower().startswith("python"):
                    continue
                cl = " ".join(c.cmdline() or []).lower()
            except ps.NoSuchProcess:
                continue
            if not cl:
                return None
            out.append((c.pid, max(0.0, now - c.create_time()), "server.py" in cl))
        return out
    except Exception:  # noqa: BLE001
        return None


def server_procs(root: str) -> list | None:
    """Pids of every python running server.py from this bot folder (any parent, any port); None when it cannot tell (a python
    whose command line cannot be read: never guessed). The dead-man never starts a supervisor beside one of them."""
    ps = _ps()
    if ps is None:
        return None
    want = os.path.normcase(os.path.realpath(root))
    out = []
    try:
        for p in ps.process_iter(["pid", "name", "cmdline"]):
            try:
                if not str(p.info.get("name") or "").lower().startswith("python"):
                    continue
                cl = p.info.get("cmdline")
                if cl is None:
                    return None
                if not any(os.path.basename(str(x)).lower() == "server.py" for x in cl):
                    continue
                try:
                    cwd = os.path.normcase(os.path.realpath(p.cwd()))
                except Exception:  # noqa: BLE001
                    cwd = None
                if cwd is None or cwd == want or any(want in os.path.normcase(str(x)) for x in cl):
                    out.append(int(p.info["pid"]))
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        return None
    return out


def guard_running(root: str) -> bool:
    """A hang guard watches a live server (data/hang_guard_<server pid>.lock holding a live guard pid)."""
    try:
        from . import hang_guard as _hg
    except Exception:  # noqa: BLE001
        return False
    for p in glob.glob(os.path.join(root, "data", "hang_guard_*.lock")):
        try:
            spid = int(os.path.basename(p)[len("hang_guard_"):-len(".lock")])
            gpid = int(open(p).read().strip() or 0)
        except (OSError, ValueError):
            continue
        if gpid and _hg.alive(gpid) and _hg.alive(spid):
            return True
    return False


def _my_ancestor(pid: int) -> bool:
    """True when pid is this process or one of its parents (never kill the tree this check runs in); True when unsure."""
    ps = _ps()
    if ps is None:
        return True
    try:
        me = ps.Process(os.getpid())
        return int(pid) == me.pid or int(pid) in {p.pid for p in me.parents()}
    except Exception:  # noqa: BLE001
        return True


def kill_python(pid: int) -> bool:
    if _my_ancestor(pid):
        return False
    from . import hang_guard as _hg
    return _hg.kill_tree(pid)                          # python only (it checks the image first)


def kill_supervisor(pid: int) -> bool:
    """The supervisor's PowerShell and its tree (its server, the pipe holders), PowerShell only."""
    ps = _ps()
    if ps is None:
        return False
    if _my_ancestor(pid):
        return False
    try:
        pr = ps.Process(pid)
        if (pr.name() or "").lower().split(".")[0] not in SUP_NAMES:
            return False
        if os.name == "nt":
            r = subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], capture_output=True, text=True, timeout=30,
                               creationflags=0x08000000)
            return r.returncode == 0
        for c in pr.children(recursive=True):
            try:
                c.kill()
            except Exception:  # noqa: BLE001
                pass
        pr.kill()
        return True
    except Exception:  # noqa: BLE001
        return False


def start_supervisor(root: str) -> bool:
    """scripts/run_bot.ps1 hidden, as engine/go.start_server (START BOT) does; it outlives this task (breakaway when allowed).
    The child gets this task's environment minus the report's own markers. Never a phrase, never an argument that arms."""
    rb = os.path.join(root, RUN_BOT_REL)
    if not os.path.isfile(rb):
        return False
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", rb]
    env = {k: v for k, v in os.environ.items() if k not in ("LE_PC_REPORT", "LE_SELFTEST_CHILD", "LE_DEADMAN_TEST")}
    kw = {"cwd": root, "env": env, "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
          "close_fds": True}
    if os.name == "nt":
        base = 0x08000000 | 0x00000200                 # CREATE_NO_WINDOW | NEW_PROCESS_GROUP (= engine/go.start_server)
        try:
            subprocess.Popen(cmd, creationflags=base | 0x01000000, **kw)   # + BREAKAWAY_FROM_JOB: survives the task's end
        except OSError:
            subprocess.Popen(cmd, creationflags=base, **kw)
    else:
        subprocess.Popen(cmd, start_new_session=True, **kw)
    return True


NT_POS_FRESH_S = 4 * 86400       # a NinjaTrader position file this old is a leftover of an account no longer traded


def nt_open(folder, now: float) -> str | None:
    """NinjaTrader's OWN word (outgoing/<inst>_<acct>_Position.txt, written by NinjaTrader, not by the hung bot): a LONG / SHORT
    on any real account = a trade is open (NinjaTrader's own Sim accounts do not count). No account name in the answer. Never raises."""
    if not folder:
        return None
    try:
        from .ninjatrader import is_sim, parse_position
        og = os.path.join(folder, "outgoing")
        for n in sorted(os.listdir(og)):
            if not n.lower().endswith("_position.txt"):
                continue
            if is_sim(n[:-len("_position.txt")].partition("_")[2]):       # instruments have no "_"; a real account's Name may
                continue                             # night-1227: fake money (Sim101 ...) never holds back the real accounts' restart
            p = os.path.join(og, n)
            try:
                if now - os.path.getmtime(p) > NT_POS_FRESH_S:
                    continue
                with open(p, encoding="utf-8", errors="replace") as fh:
                    pos = parse_position(fh.read())
            except OSError:
                continue
            if pos and pos.get("side") in ("LONG", "SHORT") and int(pos.get("qty") or 0) > 0:
                return f"NinjaTrader shows an open {pos['side']} {n.split('_', 1)[0]} position"
    except Exception:  # noqa: BLE001
        return None
    return None


def flat_reason(root: str, now: float | None = None, nt_folder=...) -> str | None:
    """None = every account flat: the bot's files (engine/autoupdate.files_flat_reason: LIT + every NinjaTrader leg file, as
    hang_guard and the update) AND NinjaTrader's own position files (the hung bot may not have written its last fill)."""
    try:
        from .autoupdate import files_flat_reason
        why = files_flat_reason(root)
    except Exception as e:  # noqa: BLE001
        return f"cannot tell if flat ({e.__class__.__name__})"
    if why:
        return why
    if nt_folder is ...:
        try:
            from .self_heal import nt_folder as _ntf
            nt_folder = _ntf()
        except Exception:  # noqa: BLE001
            nt_folder = None
    return nt_open(nt_folder, _now() if now is None else now)


def sup_port(root: str, default: int = PORT) -> int:
    """The port the supervisor last started the server on ("supervisor pid N starting; port 8770"): the task's own PORT may
    differ from .env.local.ps1's (a healthy server on another port must never look hung)."""
    for _t, x in reversed(sup_events(log_tail(root, 32 * 1024))):
        m = re.search(r"supervisor pid \d+ starting; port (\d+)", x)
        if m:
            return int(m.group(1))
    return default


class Box:
    """Everything step() reads or does, injectable for the tests."""

    def __init__(self, root: str = ROOT, port: int | None = None, env=None, **fns):
        port = sup_port(root) if port is None and not fns.get("port_owner") else (port or PORT)
        self.root, self.port = root, port
        self.env = os.environ if env is None else env
        self.ping = fns.get("ping") or (lambda: ping(port))
        self.flat = fns.get("flat") or (lambda: flat_reason(root))
        self.sup = fns.get("sup") or (lambda: sup_state(root))
        self.port_owner = fns.get("port_owner") or (lambda: port_owner(port))
        self.children = fns.get("children") or (lambda pid, now: py_children(pid, now))
        self.guard = fns.get("guard") or (lambda: guard_running(root))
        self.servers = fns.get("servers") or (lambda: server_procs(root))
        self.quiet = fns.get("quiet") or (lambda now: log_quiet_s(root, now))
        self.start = fns.get("start") or (lambda: start_supervisor(root))
        self.kill_py = fns.get("kill_py") or kill_python
        self.kill_sup = fns.get("kill_sup") or kill_supervisor
        self.wait = fns.get("wait") or (lambda s: time.sleep(s))
        self.notify = fns.get("notify") or _notify
        self.hg_kills = fns.get("hg_kills") or _hg_kills
        self.stopped = fns.get("stopped") or (lambda now, seen=None: stopped_on_purpose(root, now, seen_t=seen))


ESCALATED_ACTS = ("open", "limit", "report", "failed")   # a human is needed (each has its phone line); started / killed /
                                                          # restarted are NOT success until the server answers again


def _incident(root: str, st: dict, now: float, result: str, how: str) -> None:
    """night-1215-selfheal: the shared incident record (engine/recovery_ladder, logs/argus/incidents.jsonl) for a dead-man episode:
    verified_ok only once the server answers again, escalated when it needs a human. Never raises."""
    try:
        from . import recovery_ladder as RL
        hist = [h for h in (st.get("hist") or []) if isinstance(h, dict) and 0 <= now - float(h.get("t") or 0) < WINDOW_S]
        t_fail = min([float(h.get("since") or now) for h in hist] + [float(st.get("since") or now)])
        RL.write_incident(root, RL.incident(
            "server", "the bot server stopped answering", "deadman", t_fail=t_fail, t_detect=t_fail,
            state_before="no answer on 2 report runs in a row", state_after=how, tier=4 if result == "verified_ok" else 5,
            actions=[{"tier": 4, "do": str(h.get("act") or "restart"), "t": int(float(h.get("t") or 0)), "ran": bool(h.get("ok"))}
                     for h in hist],
            result=result, verified_by=how if result == "verified_ok" else "", human_needed=result != "verified_ok",
            logs=["logs/deadman.log"], now=now))
    except Exception:  # noqa: BLE001
        pass


def _notify(title: str, body: str, key: str) -> None:
    try:
        from .hang_guard import default_notify
        default_notify(title, body, key)
    except Exception:  # noqa: BLE001
        pass


def _hg_kills(now: float) -> int:
    try:
        from . import hang_guard as _hg
        return _hg.recent_kills(_hg.STATE_PATH, now)
    except Exception:  # noqa: BLE001
        return 0


def _log(root: str, text: str) -> None:
    try:
        p = os.path.join(root, LOG_REL)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S ET ") + mask(text)[:300] + "\n")
    except OSError:
        pass


def _tell_once(box, st, what, title, body, key, tag=None) -> bool:
    told = st.setdefault("told", [])
    tag = tag or f"{what}:{int(st.get('since') or 0)}"
    if tag in told:
        return False
    told.append(tag)
    st["told"] = told[-20:]
    box.notify(title, body, key)
    return True


def step(box: Box, server_up=None, now: float | None = None) -> dict:
    """One look. -> {"act": ok | waiting | stopped | open | guard | report | limit | unknown | started | killed | restarted |
    failed, "why": text}. Saves data/deadman.json. Never raises into the report."""
    now = _now() if now is None else float(now)
    sp = os.path.join(box.root, STATE_REL)
    st = _read_json(sp, {}) or {}
    st = st if isinstance(st, dict) else {}
    res = {"act": "ok", "why": ""}
    up = box.ping() if server_up is not True else True
    if up:
        if st.get("since"):
            if st.get("acted_ep"):
                box.notify("PC bot server is back", f"The bot server answers again ({_hm(now)} ET) after the dead-man restart.",
                           f"hang:back:dm:{int(st['since'])}")
                _incident(box.root, st, now, "verified_ok", "the server answers again after the dead-man restart")
            _log(box.root, f"server answers again (down since {_hm(st['since'])} ET)")
        st.update(since=None, runs=0, look=int(now), acted_ep=None)
        pt = pid_t(box.root)
        if pt:
            st["sup_t"] = int(pt)                      # the running supervisor's start (stopped_on_purpose's "last start")
        _write_json(sp, st)
        return res
    look = float(st.get("look") or 0)
    if not st.get("since") or now - look > STALE_GAP_S or now < look - 60:   # stale, or the clock went back
        st.update(since=int(now), runs=0, acted_ep=None)
    st["runs"] = int(st.get("runs") or 0) + 1
    st["look"] = int(now)
    since = float(st["since"])

    def done(act, why=""):
        res.update(act=act, why=why)
        if act in ESCALATED_ACTS and st.get("inc_ep") != f"{int(since)}:{act}":
            st["inc_ep"] = f"{int(since)}:{act}"           # one incident per episode and outcome (the phone line is _tell_once's)
            _incident(box.root, st, now, "escalated", f"{act}: {why}")
        st["res"] = {"t": int(now), "act": act, "why": mask(why)[:160]}
        _write_json(sp, st)
        return res

    if st["runs"] < DOWN_RUNS or now - since < MIN_DOWN_S:
        return done("waiting", f"silent run {st['runs']} since {_hm(since)} ET")
    why = box.stopped(now, st.get("sup_t"))
    if why:
        return done("stopped", why)                    # a manual STOP stays stopped: nothing, no line (STOP is not news)
    try:
        open_why = box.flat()
    except Exception as e:  # noqa: BLE001
        open_why = f"cannot tell if flat ({e.__class__.__name__})"
    if open_why:
        _tell_once(box, st, "open", "PC bot server down: NOT restarted",
                   f"The bot server has not answered since {_hm(since)} ET. {open_why}: nothing is restarted or killed while a "
                   "trade may be open (the stop and target sit at the broker). It is retried every 15 minutes once flat.",
                   f"hang:open:dm:{int(since)}")
        return done("open", open_why)
    sup, spid, s_t = box.sup()
    if sup == "unknown":
        return done("unknown", "the supervisor's process cannot be read: nothing is done")
    if sup == "alive" and s_t and now - float(s_t) < SUP_GRACE_S:
        return done("waiting", "the supervisor started just now")
    if sup == "alive" and box.guard():
        return done("guard", "the hang guard watches this server")
    owner = box.port_owner()
    if owner == "unknown":
        return done("unknown", "the port's owner cannot be read: nothing is done")
    if owner and not str(owner[1]).startswith("python"):
        _tell_once(box, st, "port", "PC bot server down: port taken",
                   f"The bot server has not answered since {_hm(since)} ET and another program holds its port. On the PC: restart "
                   "the PC once (nothing was killed).", f"hang:loop:dm:port:{int(since)}")
        return done("report", "another program holds the port")

    # what would be done
    if sup != "alive" or not owner:
        srv = box.servers()                            # a second bot is never started beside a running server.py
        if srv is None:
            return done("unknown", "the running python processes cannot be read: nothing is done")
        stray = [p for p in srv if not owner or p != owner[0]]
        if stray and sup != "alive":
            _tell_once(box, st, "stray", "PC bot server down: NOT restarted",
                       f"The bot server has not answered since {_hm(since)} ET and a server.py runs without its supervisor (not on "
                       "the bot's port): left alone so a second bot never starts. On the PC: STOP_BOT.bat, then START_BOT.bat.",
                       f"hang:loop:dm:stray:{int(since)}")
            return done("report", "a server.py runs without its supervisor")
    if sup != "alive":
        plan = ("kill+start" if owner else "start", owner[0] if owner else None)
    elif owner:
        plan = ("kill", owner[0])
    else:
        kids = box.children(spid, now)
        if kids is None:
            return done("unknown", "the supervisor's children cannot be read: nothing is done")
        if any(not k[2] for k in kids):
            return done("waiting", "the supervisor runs another python first (the auto-update on start)")
        old = [k for k in kids if k[2] and k[1] >= START_GRACE_S]
        q = box.quiet(now)
        if old:
            plan = ("kill", old[0][0])
        elif not kids and q is not None and q >= LOG_QUIET_S and not stray:
            plan = ("resup", spid)
        else:
            return done("report", "the supervisor is restarting a crashing server (see the why line)")

    kind, pid = plan
    hist = [h for h in (st.get("hist") or []) if isinstance(h, dict) and now - float(h.get("t") or 0) < 2 * 86400]
    n_win = sum(1 for h in hist if now - float(h["t"]) < WINDOW_S) + (box.hg_kills(now) if kind != "start" else 0)
    n_day = sum(1 for h in hist if _day(h["t"]) == _day(now))
    if n_win >= MAX_ACTS or n_day >= MAX_DAY:
        _tell_once(box, st, "limit", "PC bot server down again: NOT restarted",
                   f"The bot server has not answered since {_hm(since)} ET and was already restarted {n_win} times in 2 h "
                   f"({n_day} today), so it is left as it is (no restart loop). On the PC: STOP_BOT.bat, then START_BOT.bat.",
                   f"hang:loop:dm:{int(since)}", tag=f"limit:{_day(now)}")
        return done("limit", f"{n_win} in 2 h, {n_day} today")

    ok = False
    try:
        if kind == "kill":
            ok = bool(box.kill_py(pid))
        elif kind == "kill+start":
            box.kill_py(pid)                           # (a hang guard may have stopped it a moment ago: the port decides)
            for _ in range(15):                        # run_bot.ps1 refuses to start while the port is taken
                if not box.port_owner():
                    break
                box.wait(1)
            ok = (not box.port_owner()) and bool(box.start())
        elif kind == "resup":
            if box.kill_sup(pid):
                box.wait(3)
                ok = bool(box.start())
        else:
            ok = bool(box.start())
    except Exception:  # noqa: BLE001
        ok = False
    act = ("started" if kind == "start" else "restarted") if ok else "failed"
    rec = {"t": int(now), "act": kind, "ok": ok, "since": int(since)}
    st["hist"] = (hist + [rec])[-30:]
    st["last"] = rec
    words = {"start": "the supervisor was gone: started it again (scripts/run_bot.ps1)",
             "kill+start": "the supervisor was gone and a hung server held the port: stopped it and started the supervisor",
             "kill": "the server was hung (no hang guard): stopped it; the supervisor starts it again",
             "resup": "the supervisor was stuck with no server: restarted it"}[kind]
    _log(box.root, f"{'OK' if ok else 'FAILED'} {kind} (pid {pid}): {words}; down since {_hm(since)} ET")
    try:
        from . import board_events
        board_events.emit("self_heal", "pc", (f"PC server down since {_hm(since)} ET: " + (words if ok else f"{kind} FAILED"))[:200],
                          {"fault": "server_down", "key": "deadman"})
    except Exception:  # noqa: BLE001
        pass
    if ok:
        box.notify("PC bot server was down: restarted",
                   f"The bot server did not answer since {_hm(since)} ET; every account was flat, so {words}. A paper / Sim bot "
                   "comes back by itself; a real eval only through your own auto-resume opt-in (nothing else arms it).",
                   f"hang:restart:dm:{int(since)}")
    else:
        box.notify("PC bot server down: restart FAILED",
                   f"The bot server has not answered since {_hm(since)} ET and the dead-man restart ({kind}) failed. On the PC: "
                   "double-click tools/bat/BOTS_BACK.bat.", f"hang:loop:dm:fail:{int(since)}")
    st.update(since=int(now), runs=0, acted_ep=int(now))   # a new wait: the restarted server gets DOWN_RUNS runs to answer
    return done(act, words if ok else f"{kind} failed")


def _alive_or_ping(port: int) -> bool:
    """The server answers either health route (the bare async /api/health/alive or /api/health/ping): never cleared."""
    if ping(port):
        return True
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/health/ping", headers={"User-Agent": "olympus-deadman/1"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


CLEAR_GRACE_S = 180              # clear_frozen never stops a bot process younger than this (a start in progress)


def _proc_age(pid: int) -> float | None:
    """Seconds since the process started; None = it cannot be read (access denied: refused); inf = it is gone already (it ended
    between the listing and this look: not in the way, never a refusal of the owner's START / BOTS_BACK)."""
    ps = _ps()
    if ps is None:
        return None
    try:
        return max(0.0, _now() - ps.Process(int(pid)).create_time())
    except ps.NoSuchProcess:
        return float("inf")
    except Exception:  # noqa: BLE001
        return None


def clear_frozen(root: str = ROOT, port: int | None = None, fns=None, say=None) -> tuple:
    """BOTS_BACK / START (2026-12-08: the owner ran BOTS_BACK + GO_LIVE_EVAL and the bot still did not come back: a frozen
    python server still LISTENED on the port and/or an old supervisor held the mutex, so the new run_bot.ps1 exited silently).
    Before such a start: when the server answers neither health route but a python holds the port, a run_bot.ps1 supervisor
    runs, or a server.py of this folder runs, and EVERY account is flat (flat_reason), those are stopped (python / PowerShell
    only, never this process' own tree; the same effect as STOP_BOT -KeepAutostart: data/autostart.json stays, so the start
    that follows resumes as usual and a real account arms only through the owner's own phrase / opt-in).
    -> (0, text) nothing in the way / cleared; (1, text) refused or could not clear: the caller prints a FIX line and does not
    claim a start. Never raises."""
    f = dict(fns or {})
    e = f.get("env") or os.environ
    if str(e.get("LE_DEADMAN", "")).strip().lower() in ("0", "off", "false", "no") or e.get("LE_SELFTEST_CHILD") == "1":
        return 0, "the dead-man is off (LE_DEADMAN=0) or a self-test: nothing cleared"   # the documented off switch covers kills too
    try:
        port = int(port or sup_port(root))
        owner = (f.get("port_owner") or (lambda: port_owner(port)))()
        sups = (f.get("supervisors") or (lambda: find_supervisors(root)))()
        srv = (f.get("servers") or (lambda: server_procs(root)))()
        if owner == "unknown" or sups is None or srv is None:
            return 0, "the processes cannot be read (psutil): nothing cleared"
        if not owner and not sups and not srv:
            return 0, "nothing in the way"
        if (f.get("up") or (lambda: _alive_or_ping(port)))():
            return 0, "the bot server answers"
        why = (f.get("flat") or (lambda: flat_reason(root)))()
        if why:
            return 1, f"the bot server does not answer but a trade may be open ({mask(why)[:120]}): nothing was stopped"
        if owner and not str(owner[1]).startswith("python"):
            return 1, f"another program ({mask(owner[1])[:40]}) holds port {port}: restart the PC once"
        age = f.get("age") or _proc_age
        ages = [age(p) for p in [*(x[0] for x in sups), *([owner[0]] if owner else []), *srv]]
        if any(a is None for a in ages):
            return 1, "a bot process cannot be read (started as administrator?): double-click STOP_BOT.bat, then try again"
        if any(a < CLEAR_GRACE_S for a in ages):
            return 0, "a bot server is starting right now: not stopped (wait for it)"
        kpy = f.get("kill_py") or kill_python
        ksup = f.get("kill_sup") or kill_supervisor
        wait = f.get("wait") or time.sleep
        done = []
        for pid, _ct in sups:                          # the supervisors first: none of them restarts what is stopped next
            if ksup(pid):
                done.append("supervisor")
        for pid in sorted({*([owner[0]] if owner else []), *srv}):
            if kpy(pid):
                done.append("server")
        for _ in range(15):
            o = (f.get("port_owner") or (lambda: port_owner(port)))()
            if not o:
                break
            wait(1)
        else:
            return 1, f"a frozen bot server still holds port {port} after the stop: restart the PC once"
        _log(root, f"cleared before a start: {', '.join(done) or 'nothing'} (port {port})")
        return 0, "stopped a frozen " + (" + ".join(sorted(set(done))) or "process") + " (every account flat)"
    except Exception as e:  # noqa: BLE001
        return 0, f"check skipped ({e.__class__.__name__})"


def _lock(root: str, now: float):
    p = os.path.join(root, "data", "deadman.lock")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(int(now)).encode())
            os.close(fd)
            return p
        except FileExistsError:
            try:
                if now - os.path.getmtime(p) <= 900:
                    return None
                os.remove(p)
            except OSError:
                return None
        except OSError:
            return None
    return None


def maybe_run(server_up=None, root: str = ROOT, env=None, box=None, now=None, say=None) -> dict | None:
    """tools/pc_report.main's hook, after each full report run. server_up: the report's own probe (True skips the ping).
    None when off. Never raises."""
    try:
        env = os.environ if env is None else env
        if not enabled(env):
            return None
        now = _now() if now is None else now
        lk = _lock(root, now)
        if lk is None:
            return None
        try:
            res = step(box or Box(root=root, env=env), server_up=server_up, now=now)
        finally:
            try:
                os.remove(lk)
            except OSError:
                pass
        if say and res.get("act") not in ("ok", "waiting"):
            say(f"  [..]  dead-man: {res['act']}: {res.get('why', '')[:100]}")
        return res
    except Exception as e:  # noqa: BLE001
        try:
            if say:
                say(f"  [..]  dead-man failed softly: {e.__class__.__name__}")
        except Exception:  # noqa: BLE001
            pass
        return None


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if "--why" in a:
        print(why_down() or "(nothing)")
        return 0
    st = _read_json(os.path.join(ROOT, STATE_REL), {}) or {}
    print(json.dumps({"enabled": enabled(), "state": st, "stopped": stopped_on_purpose(ROOT, _now()),
                      "supervisor": sup_state(ROOT)[0]}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
