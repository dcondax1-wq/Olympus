"""REPORT GUARD (owner 2026-12-15 20:00 ET: "I'm tired of 'the PC hasn't reported', make something that keeps it running").

Why: the phone report (tools/pc_report.py) went silent while the PC was ON: 12-14 19:15-22:03 ET (until the owner restarted the
PC by hand) and 12-15 from 19:17 ET. Everything that heals the report lived inside the report itself or inside the bot server
(engine/report_keeper.py, engine/net_watch.py), so one stuck report run (it holds data/pc_report/run.lock: every later run, the
15-minute task's and the keeper's, skips) or a stuck server meant nobody healed anything.

What this is: a SEPARATE Windows task "OlympusReportGuard" (scripts/report_guard_task.ps1, installed by the server's report keeper
at every start; pythonw, every 5 minutes + at sign-in, at most one at a time, limited rights). It imports nothing from the bot or
the report: only the standard library, so a hang there can never hang the guard. Each run (hard limit RUN_MAX_S, then it exits
itself):
  1. quiet  the last GOOD status post (data/pc_report/last.json "status_t") is younger than SILENT_S -> nothing (one tiny file write)
  2. stuck  a pc_report.py process older than STUCK_S (a hung run: the report's own hang timer kills it at ~4.5 min, this catches
            one that timer could not) -> killed by its process id ONLY (never a tree: its children may be NinjaTrader)
  3. lock   data/pc_report/run.lock older than STUCK_S with no pc_report.py process left -> removed
  4. net    engine/net_watch.maybe_run(by="guard") in a child process (the network probe + its no-admin remedy, rate-limited by
            net_watch itself; a child, so a hang there cannot hang the guard)
  5. run    the report now: `tools/pc_report.py --by guard --quiet --force` (a hidden child, RUN_TIMEOUT_S, output to a file)
  6. note   data/pc_report/guard.json (the last look + the last fix) and logs/report_guard.log; the next good core post carries
            "gd" in its "dg" block (what the guard did, when) so the cloud watch can say what broke and what fixed it.
At most one fix per FIX_GAP_S. Never: an order, arming, starting / stopping the bot or NinjaTrader, an admin prompt.
Off: LE_REPORT_GUARD=0 (the task then exits at once; the keeper does not install it). Tests: tests/test_report_guard.py.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "data", "pc_report")
REPORT = os.path.join(ROOT, "tools", "pc_report.py")
STATE_NAME = "guard.json"
LOG_REL = os.path.join("logs", "report_guard.log")
TASK_NAME = "OlympusReportGuard"
SILENT_S = 20 * 60          # the core posts every 10 (RTH) / 15 min: 20 min without a good post = silent
STUCK_S = 6 * 60            # a full report run takes < 1-2 min; its own hang timer stops it at 270 s
FIX_GAP_S = 4 * 60          # the task runs every 5 min: one fix per run at most
RUN_TIMEOUT_S = 290
NET_TIMEOUT_S = 150
RUN_MAX_S = 9 * 60          # the whole guard run, whatever happens (the task's own limit is 10 min)
LOG_MAX_BYTES = 256 * 1024


def enabled(env=None) -> bool:
    e = os.environ if env is None else env
    return str(e.get("LE_REPORT_GUARD", "1")).strip().lower() not in ("0", "off", "false")


def _read_json(p, default=None):
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _replace(src, dst) -> None:
    """os.replace with short retries on PermissionError (Windows / OneDrive holding the file a moment): engine/fsutil.replace's
    stdlib twin, because this guard imports nothing of the engine (night-1217: a bare os.replace could drop guard.json on such a lock)."""
    for w in REPLACE_WAITS + (None,):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if w is None:
                raise
            time.sleep(w)


REPLACE_WAITS = (0.05, 0.1, 0.25, 0.5, 1.0)


def _write_json(p, obj) -> None:
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, separators=(",", ":"))
        _replace(tmp, p)
    except OSError:
        pass


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _hm(t) -> str:
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.fromtimestamp(float(t), ZoneInfo("America/New_York")).strftime("%H:%M")
    except Exception:  # noqa: BLE001
        return dt.datetime.fromtimestamp(float(t)).strftime("%H:%M")


def log(root: str, line: str, now=None) -> None:
    p = os.path.join(root, LOG_REL)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p) and os.path.getsize(p) > LOG_MAX_BYTES:
            _replace(p, p + ".1")
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(f"{_hm(now or time.time())} ET {line}\n")
    except OSError:
        pass


def _kw() -> dict:
    if os.name != "nt":
        return {}
    return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)}


def _python() -> str:
    exe = sys.executable or "python"
    if os.name == "nt" and os.path.basename(exe).lower() == "pythonw.exe":
        alt = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.exists(alt):
            return alt
    return exe


def default_run(argv, timeout, cwd=ROOT):
    """(returncode, output) of a hidden child; output through a temp FILE (never a pipe: a grandchild that kept a pipe open froze
    the keeper for good once), only the direct child is killed on a timeout. Never raises."""
    import tempfile
    try:
        with tempfile.TemporaryFile() as out:
            p = subprocess.Popen(argv, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **_kw())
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
            return rc, out.read(20000).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return -1, e.__class__.__name__


def report_procs(run=None, windows=None) -> list:
    """[{"pid", "age_s"}] of running python processes whose command line names tools\\pc_report.py (Windows: one PowerShell
    Get-CimInstance, 40 s max). [] elsewhere / on any error. Never raises."""
    if not ((os.name == "nt") if windows is None else windows):
        return []
    ps = ("$n=Get-Date; Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
          "Where-Object { $_.CommandLine -match 'pc_report\\.py' } | "
          "ForEach-Object { '{0} {1}' -f $_.ProcessId, [int]($n - $_.CreationDate).TotalSeconds }")
    rc, out = (run or default_run)(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps], 40)
    if rc != 0:
        return []
    return parse_procs(out)


def parse_procs(text: str) -> list:
    rows = []
    for ln in str(text or "").splitlines():
        p = ln.split()
        if len(p) == 2 and p[0].isdigit() and p[1].lstrip("-").isdigit():
            rows.append({"pid": int(p[0]), "age_s": int(p[1])})
    return rows


class Box:
    """The real PC's side effects (tests pass a fake with the same methods)."""
    def __init__(self, root: str = ROOT, windows=None, run=None):
        self.root = root
        self.windows = (os.name == "nt") if windows is None else windows
        self.run = run or default_run

    def procs(self) -> list:
        return report_procs(self.run, self.windows)

    def kill(self, pid: int) -> int:
        if not self.windows:
            return -1
        rc, _ = self.run(["taskkill", "/PID", str(int(pid)), "/F"], 30)       # the process alone: never /T (a child may be NinjaTrader)
        return rc

    def net(self) -> str:
        rc, out = self.run([_python(), "-X", "utf8", "-c",
                            "import json; from engine import net_watch as n; print(json.dumps((n.maybe_run(by='guard') or {}).get('act')))"],
                           NET_TIMEOUT_S)
        if rc != 0:
            return "error" if rc != -1 else "timeout"
        try:
            return str(json.loads(out.strip().splitlines()[-1]) or "-")[:20]
        except Exception:  # noqa: BLE001
            return "-"

    def report(self) -> int:
        rc, _ = self.run([_python(), "-X", "utf8", os.path.join(self.root, "tools", "pc_report.py"), "--by", "guard", "--quiet",
                          "--force"], RUN_TIMEOUT_S)
        return rc


def step(box, now=None, env=None) -> dict:
    """One guard look -> {"act": "off" | "quiet" | "wait" | "fixed" | "tried", "why", ...}. Never raises."""
    now = float(now or time.time())
    root = box.root
    work = os.path.join(root, "data", "pc_report")
    sp = os.path.join(work, STATE_NAME)
    st = _read_json(sp, {}) or {}
    if not isinstance(st, dict):
        st = {}
    res = {"t": int(now), "act": "quiet"}
    try:
        if not enabled(env):
            res["act"] = "off"
            return res
        last = _read_json(os.path.join(work, "last.json"), {}) or {}
        ok_t = _num(last.get("status_t")) or 0
        age = (now - ok_t) if ok_t else None
        res["age_s"] = int(age) if age is not None else None
        if age is not None and 0 <= age < SILENT_S:
            if st.get("since"):                       # a silence just ended: say once what fixed it
                log(root, f"BACK: posts again (silent since {_hm(st['since'])} ET; last fix: {st.get('fix') or 'none needed'})", now)
            st.update(t=int(now), since=None, ok=1)
            _write_json(sp, st)
            return res
        if not st.get("since"):
            st["since"] = int(ok_t or now)
            log(root, f"SILENT since {_hm(st['since'])} ET (last good post {('%d min ago' % (age // 60)) if age is not None else 'never'}; "
                      f"last error: {str(last.get('post_err') or '-')[:80]})", now)
        if now - float(_num(st.get("fix_t")) or 0) < FIX_GAP_S:
            res["act"] = "wait"
            st.update(t=int(now), ok=0)
            _write_json(sp, st)
            return res
        did = []
        procs = box.procs()
        stuck = [p for p in procs if int(p.get("age_s") or 0) >= STUCK_S]
        for p in stuck:
            rc = box.kill(p["pid"])
            did.append(f"killed a stuck report run ({int(p['age_s']) // 60} min old, rc {rc})")
        lock = os.path.join(work, "run.lock")
        try:
            lock_age = now - os.path.getmtime(lock)
        except OSError:
            lock_age = None
        if lock_age is not None and lock_age >= STUCK_S and (len(stuck) == len(procs)):
            try:
                os.remove(lock)
                did.append(f"removed a stale report lock ({int(lock_age) // 60} min old)")
            except OSError:
                pass
        net = box.net()
        if net not in ("-", "ok", "wait", None):
            did.append(f"network check: {net}")
        before = ok_t
        rc = box.report()
        last2 = _read_json(os.path.join(work, "last.json"), {}) or {}
        ok2 = _num(last2.get("status_t")) or 0
        fixed = ok2 > before
        did.append(f"ran the report (rc {rc}): {'posted' if fixed else 'still no post (' + str(last2.get('post_err') or last2.get('core_skipped') or '?')[:70] + ')'}")
        fix = "; ".join(did)
        st.update(t=int(now), fix_t=int(now), fix=fix[:240], ok=1 if fixed else 0, n=int(_num(st.get("n")) or 0) + 1)
        if fixed:
            st["fixed_t"] = int(now)
        _write_json(sp, st)
        log(root, ("FIXED: " if fixed else "TRIED: ") + fix, now)
        res.update(act="fixed" if fixed else "tried", why=fix)
        return res
    except Exception as e:  # noqa: BLE001
        res.update(act="error", why=e.__class__.__name__)
        try:
            log(root, f"error {e.__class__.__name__}: {str(e)[:120]}", now)
        except Exception:  # noqa: BLE001
            pass
        return res


def tiny(root: str = ROOT, now=None) -> dict | None:
    """The core's dg "gd": the guard's last fix within 24 h -> {"t": when, "ok": 1 posted / 0 not, "n": fixes} or None. Never raises."""
    try:
        st = _read_json(os.path.join(root, "data", "pc_report", STATE_NAME), {}) or {}
        ft = _num(st.get("fix_t"))
        now = float(now or time.time())
        if not ft or now - ft > 86400:
            return None
        return {"t": int(ft), "ok": 1 if _num(st.get("fixed_t")) and _num(st.get("fixed_t")) >= ft else 0, "n": int(_num(st.get("n")) or 0)}
    except Exception:  # noqa: BLE001
        return None


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not enabled():
        return 0
    killer = threading.Timer(RUN_MAX_S, lambda: os._exit(5))   # whatever happens, this run ends (the next task run starts fresh)
    killer.daemon = True
    killer.start()
    try:
        sys.path.insert(0, ROOT)
        from engine import pc_identity                          # a sandbox / a clone never heals (or posts for) the real PC
        if not pc_identity.may_post("report guard", log=lambda *_: None):
            return 0
    except Exception:  # noqa: BLE001
        pass
    r = step(Box(ROOT))
    if "--print" in argv:
        print(json.dumps(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
