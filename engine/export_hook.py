"""EXPORT ALL hook (day-1221-exportall): the PC finishes the one-click export by itself (tools/export_all.py, docs/EXPORT_ALL.md).

Called from engine/ops_checks.py every 5 minutes; stdlib only and cheap. It starts ONE detached below-normal-priority child
`python -X utf8 tools/export_all.py run --from-hook --quiet` (no window) when:
  - the owner pressed tools/bat/EXPORT_ALL.bat at least once (data/export_all/state.json "clicked"): never starts by itself before that;
  - outside 01:50-16:00 ET on a weekday (any time Saturday / Sunday): the bot trades in that window;
  - something is still queued / waiting, or (all done) once a day after 17:30 ET to add the new day;
  - at most once every 55 minutes, one child at a time (lock with the child's pid, stale after 3 h).
Each stage in the child checks its own gates again (flat, time window, disk). Off: LE_EXPORT_ALL=0 (on Windows it is on by
default; elsewhere LE_EXPORT_ALL=1 turns it on, so the cloud and the tests never start a child by accident).
SAFETY: imports nothing that can trade; the child never places / changes an order, never arms, never touches incoming\\.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAP_S = 55 * 60
STALE_LOCK_S = 3 * 3600


def work_dir() -> str:
    return os.environ.get("EXPORT_ALL_DIR") or os.path.join(ROOT, "data", "export_all")


def _read(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _write(path, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)
    from .fsutil import replace as _rep
    _rep(tmp, path)


def in_freeze(now: float) -> bool:
    e = dt.datetime.fromtimestamp(float(now), ET)
    m = e.hour * 60 + e.minute
    return e.weekday() < 5 and 110 <= m < 960


def remote_go(root: str | None = None) -> bool:
    """The owner's go sent from the cloud chat instead of the click (owner 2026-12-21 15:40 ET: "i wont be home around 4:30-5 so
    everything has to happen now find a way"): config/export_all_go.json {"go": true}, shipped to the PC by its auto-update,
    counts as the EXPORT_ALL.bat click for the hourly hidden runs. Only the PC's own default work folder honours it (tests pass
    their own folder). The sign-in still needs GitHub's saved login (GITHUB_SIGNIN.bat / the click); without it every stage but
    the upload runs and the upload waits. Never raises."""
    try:
        j = _read(os.path.join(root or ROOT, "config", "export_all_go.json"), {}) or {}
        return isinstance(j, dict) and j.get("go") is True
    except Exception:  # noqa: BLE001
        return False


def due(now: float, st: dict, hk: dict, go: bool = False) -> tuple:
    """(due?, why). go = the cloud's go file (remote_go) stands in for the click."""
    if not st.get("clicked") and not go:
        return False, "never clicked"
    if in_freeze(now):
        return False, "trading hours"
    gap = GAP_S if int(st.get("stale_runs") or 0) < 6 else 6 * 3600      # 6 runs without progress: every 6 h instead
    if now - float(hk.get("last_start") or 0) < gap:
        return False, "ran recently"
    if st.get("all_done"):
        e = dt.datetime.fromtimestamp(now, ET)
        if now - float(st.get("last_run") or 0) < 20 * 3600 or (e.weekday() < 5 and e.hour * 60 + e.minute < 17 * 60 + 30):
            return False, "all done; the next day is added after 17:30 ET"
    return True, ""


def _pid_alive(pid) -> bool:
    try:
        from .learn_loop import _pid_alive as _a
        return bool(_a(pid))
    except Exception:  # noqa: BLE001
        return False


def spawn(work: str) -> int | None:
    try:
        import subprocess
        os.makedirs(work, exist_ok=True)
        lp = os.path.join(work, "child.log")
        try:
            big = os.path.getsize(lp) > 1_000_000
        except OSError:
            big = False
        cmd = [sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "export_all.py"), "run", "--from-hook", "--quiet"]
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8",
               "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
        with open(lp, "w" if big else "a", encoding="utf-8") as lg:
            kw = {"cwd": ROOT, "stdout": lg, "stderr": lg, "stdin": subprocess.DEVNULL, "env": env}
            if os.name == "nt":
                base = 0x00004000 | 0x08000000 | 0x00000200          # BELOW_NORMAL | CREATE_NO_WINDOW | NEW_PROCESS_GROUP
                try:
                    return subprocess.Popen(cmd, creationflags=base | 0x01000000, **kw).pid
                except OSError:
                    return subprocess.Popen(cmd, creationflags=base, **kw).pid
            kw["start_new_session"] = True
            kw["preexec_fn"] = lambda: os.nice(10)
            return subprocess.Popen(cmd, **kw).pid
    except Exception:  # noqa: BLE001
        return None


def maybe_run(now=None, env=None, work: str | None = None, spawn_fn=None) -> int | None:
    """engine/ops_checks every 5 min: start the export child when due. -> the child's pid, else None. Never raises."""
    try:
        e = os.environ if env is None else env
        sw = str(e.get("LE_EXPORT_ALL", "")).strip()
        if sw == "0" or (os.name != "nt" and sw != "1"):
            return None
        now = float(now if now is not None else time.time())
        w = work or work_dir()
        st = _read(os.path.join(w, "state.json"), {}) or {}
        hp = os.path.join(w, "hook.json")
        hk = _read(hp, {}) or {}
        ok, _why = due(now, st, hk, go=(work is None and remote_go()))
        if not ok:
            return None
        lk = hk.get("running") or {}
        if lk and now - float(lk.get("t") or 0) < STALE_LOCK_S and (spawn_fn is not None or _pid_alive(lk.get("pid"))):
            return None
        hk["last_start"] = now                     # written BEFORE the child starts: an unwritable file = no child
        hk["running"] = {"pid": None, "t": now}
        _write(hp, hk)
        pid = (spawn_fn or spawn)(w)
        cur = _read(hp, {}) or {}
        r = cur.get("running")
        if isinstance(r, dict) and r.get("t") == now and r.get("pid") is None:
            if pid:
                r["pid"] = pid
            else:
                cur.pop("running", None)
            _write(hp, cur)
        return pid
    except Exception:  # noqa: BLE001
        return None


def finished(res: dict, work: str | None = None) -> None:
    try:
        w = work or work_dir()
        hp = os.path.join(w, "hook.json")
        hk = _read(hp, {}) or {}
        hk.pop("running", None)
        hk["last_end"] = time.time()
        _write(hp, hk)
    except Exception:  # noqa: BLE001
        pass
