"""CHRONOS nightly hook (night-chronos 2026-12-10): starts tools/chronos.py once a night from the PC's 5-minute ops task.

Stdlib only and cheap (the ops task calls it every 5 minutes): it reads one small state file and, when due, starts ONE detached
below-normal-priority child `python -X utf8 tools/chronos.py run --from-hook --quiet` with no window (the same way engine/datapipe
and engine/pc_dock start theirs). The child archives the PC's recorded bars / ticks / depth (docs/CHRONOS.md).

When: a weekday from 17:20 ET (every session is over at 17:00 ET; LE_TickRec's own history pass starts 17:15 ET), Saturday /
Sunday any time, at most once per ET date, never inside 01:30-16:10 ET on a weekday (the bot trades). One child at a time (a lock
with the child's pid, stale after 3 h). Retries a failed night at most 3 times, 30 minutes apart.

SAFETY: observe-and-report only. Nothing here or in the child imports a trading module, places / changes an order, touches
NinjaTrader's process, or deletes a recorder / store file. Off: LE_CHRONOS=0 (on Windows it is on by default; elsewhere LE_CHRONOS=1
turns it on, so the cloud and the tests never start a child by accident). Rollback: LE_CHRONOS=0, or revert the commit; the archive
folder (data/chronos/) can simply be deleted, nothing reads it to trade.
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
START_MIN = 17 * 60 + 20          # 17:20 ET on a weekday
STALE_LOCK_S = 3 * 3600
RETRY_GAP_S = 1800
MAX_TRIES = 3


def work_dir() -> str:
    d = os.environ.get("CHRONOS_DIR")
    if d:
        return d
    try:
        with open(os.path.join(ROOT, "data", "chronos.json"), encoding="utf-8") as fh:
            j = json.load(fh)
        if isinstance(j, dict) and j.get("dir"):
            return str(j["dir"])
    except Exception:  # noqa: BLE001
        pass
    return os.path.join(ROOT, "data", "chronos")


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
    from .fsutil import replace as _rep                  # Windows / OneDrive lock retries (tests/test_selfheal bans a bare replace)
    _rep(tmp, path)


def _pid_alive(pid) -> bool:
    try:
        from .learn_loop import _pid_alive as _a
        return bool(_a(pid))
    except Exception:  # noqa: BLE001
        return False


def due(now: float, st: dict) -> tuple[bool, str]:
    """(due?, the ET date it would run for). Weekday after 17:20 ET, weekend any time; once per ET date; failed nights retried."""
    et = dt.datetime.fromtimestamp(now, ET)
    day = et.date().isoformat()
    m = et.hour * 60 + et.minute
    if et.weekday() < 5 and m < START_MIN:
        return False, day
    h = (st.get("hook") or {})
    if h.get("done_day") == day:
        return False, day
    tries = (h.get("tries") or {}).get(day, 0)
    if tries >= MAX_TRIES:
        return False, day
    if tries and now - float(h.get("last_start") or 0) < RETRY_GAP_S:
        return False, day
    return True, day


def spawn(work: str) -> int | None:
    """One detached, below-normal-priority child with no window (it outlives the 5-minute task)."""
    try:
        import subprocess
        os.makedirs(work, exist_ok=True)
        lp = os.path.join(work, "child.log")
        try:                                             # red team 2026-12-10: the child's log never grows past ~1 MB
            big = os.path.getsize(lp) > 1_000_000
        except OSError:
            big = False
        cmd = [sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "chronos.py"), "run", "--from-hook", "--quiet"]
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8"}
        with open(lp, "w" if big else "a", encoding="utf-8") as lg:     # the child keeps its own copy of the handle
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
    """engine/ops_checks.tick every 5 min: start the nightly CHRONOS child when due. -> the child's pid, else None. Never raises."""
    try:
        e = os.environ if env is None else env
        sw = str(e.get("LE_CHRONOS", "")).strip()
        if sw == "0" or (os.name != "nt" and sw != "1"):
            return None
        now = float(now if now is not None else time.time())
        w = work or work_dir()
        sp = os.path.join(w, "hook.json")
        st = _read(sp, {}) or {}
        ok, day = due(now, st)
        if not ok:
            return None
        lk = st.get("running") or {}
        if lk and now - float(lk.get("t") or 0) < STALE_LOCK_S and (spawn_fn is not None or _pid_alive(lk.get("pid"))):
            return None
        # red team 2026-12-10: the try is written BEFORE the child starts. Was: written after, so a state file that could not be
        # written (a full disk, a locked file) started a new child every 5 minutes; now no record = no child, and a record that
        # stands caps the night at MAX_TRIES starts 30 minutes apart.
        h = st.setdefault("hook", {})
        h["tries"] = {day: int((h.get("tries") or {}).get(day, 0)) + 1}
        h["last_start"] = now
        st["running"] = {"pid": None, "t": now, "day": day}
        _write(sp, st)
        pid = (spawn_fn or spawn)(w)
        try:                                             # the pid goes in only if the child has not already finished (re-read)
            cur = _read(sp, {}) or {}
            r = cur.get("running")
            if isinstance(r, dict) and r.get("t") == now and r.get("pid") is None:
                if pid:
                    r["pid"] = pid
                else:
                    cur.pop("running", None)             # nothing started: no lock (the try still counts)
                _write(sp, cur)
        except Exception:  # noqa: BLE001
            pass
        return pid
    except Exception:  # noqa: BLE001
        return None


def finished(res: dict, work: str | None = None, now: float | None = None) -> None:
    """Called by the child at its end: the night counts as done when the run worked (or was paused for disk: retrying cannot help)."""
    try:
        w = work or work_dir()
        sp = os.path.join(w, "hook.json")
        st = _read(sp, {}) or {}
        now = float(now if now is not None else time.time())
        day = (st.get("running") or {}).get("day") or dt.datetime.fromtimestamp(now, ET).date().isoformat()
        h = st.setdefault("hook", {})
        if res.get("ok") or res.get("paused"):
            h["done_day"] = day
        h["last_end"] = now
        h["last_ok"] = bool(res.get("ok"))
        st.pop("running", None)
        _write(sp, st)
    except Exception:  # noqa: BLE001
        pass
