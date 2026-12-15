r"""SELF-HEAL: the PC doctor's hands (night-selfheal 2026-11-20). docs/SELF_HEAL.md.

Owner 2026-11-20: "Bug fixes/errors: any errors in our overall system. Fix, and have something that will auto fix." and "Save room
for my PC, we need everything to run perfect." The PC doctor (tools/pc_doctor.py) only LOOKS; this fixes the KNOWN faults by itself,
each with one safe remedy, a dry run first, an allow-list of paths, a log line, and ONE board event + IMPORTANT phone alert only when
it could NOT fix something (at most once a day per fault). It runs from the 15-minute PC report task (tools/pc_report.py main ->
maybe_run: at most once an hour, the weekly clean once a week or at once when the disk is low). Never in the live loop, never in
the bot server, never on a trade: it never starts, stops, arms or routes the bot and never writes an order.

  fault        what it looks for                                         the one remedy
  git_lock     a git lock (.git/index.lock, HEAD.lock, refs/**.lock ...)  deleted when 10+ min old and no git is running
               in this folder's .git or the bot's scratch git dirs        (a crashed git leaves it; every later git then fails)
               (data/*_pub.git) left by a killed git
  update       the update source's newest code (the ref the auto-update   * an untracked file in the way: the same bytes as the
               fetched) cannot fast-forward:                                update's -> removed; else moved to logs/self_heal/keep-*/
               "untracked working tree files would be overwritten"        * a bot-made (engine/generated_files) file the last update
               or a bot-made file the last update named                     named: copied to keep-*/, then git checkout HEAD -- it
                                                                          both snapshot first (a commit at refs/olympus/self-heal)
               a hand edit of any other tracked file                      never touched: the alert names the file
  disk         free space on the bot's drive under 10 GB                  the weekly clean at once; still under 2 GB: alert
  tracked_link a link / junction in the bot folder over git-tracked files  the real folder put back (copy back, check, link off,
               (MAKE ROOM before f3c16671 could move research\runs)        rename, check; any error = the link as it was); outside
                                                                            trading, flat; the sh line "put research/runs back"
  room         free under 15 GB (or 10 % of the drive), once a day,       tools/make_room.py auto as an idle detached child (20 min):
               weekdays 17:05-01:30 ET or the weekend, every account flat   cleans + moves research/runs/_cache, backups, old logs
                                                                            sub-folders to the other internal disk (junction); the
                                                                            rest = "needs a click" (TRADE HOME d). day-autoroom
  oif          a bot order file (oif_le_*) in NinjaTrader's incoming\     withdrawn (deleted; a copy in logs/self_heal/oif/): it must
               for 2+ min (NinjaTrader was off), or in le_outbox\          never run late. The adapter's own rule
                                                                            (engine/ninjatrader._sweep_stale_oifs) when no bot runs
  pid          logs/supervisor.pid naming a process that is gone or not   deleted (STOP_BOT would wait for, then stop, that pid)
               PowerShell (a crash / restart)
  server       the bot server does not answer while data/autostart.json   nothing here (the supervisor run_bot.ps1 restarts a crashed
               says the bot should run (both health routes, the            server;
               supervisor's port, a 30 s retry; never while the report
               saw it answer < 10 min ago, its own beat is fresh, or it
               is starting: night-1215-selfheal, server_check)             engine/deadman.py, run by the same report task every
                                                                            15 min, restarts a dead supervisor / a hung server when flat):
                                                                            board event, the step tools/bat/BOTS_BACK.bat
  nt           NinjaTrader.exe not running while data/autostart.json      opened (engine/go.NT_EXE, as START BOT / the auto-resume
               says the bot should run (closed by hand, a crash)            do); it never logs in or arms: the bot reconnects itself
  pip          a package of requirements.txt is not installed             pip install of the missing ones only, outside 01:50-16:00 ET
                                                                            on a weekday and with no trade open
  clock        the bot's clock probe (logs/pc_health.json) 2+ s off       w32tm /resync, else schtasks /run OlympusClock (engine/go.sync_clock); no task: say FIX_CLOCK.bat
  site         tools/site_checks.py: a Kalshi cache != its css/js ?v, a      nothing (REPORT ONLY, info, never an alert: the fix is
               worker precaching an old ?v, launcher copies drifting,       Claude's): named in the HEAL line and the log
               a bot-like tracked file off engine/generated_files' list

Weekly clean (the PC side of tools/disk_clean.py; tools/bat/CLEAN_STORAGE.bat stays the big manual one): only files that rebuild or are
rotation output, by age: dated logs (a YYYYMMDD / YYYY-MM-DD name) and logs/*.gz after 30 days (the order audit
ninjatrader_oif*.gz: 365), OLYMPUS_BACKUP_*.zip code zips after 14 days (the newest 2 stay), backups/le-*.zip after 14 days (the
newest 3 stay), reports/tmp after 7 days, research/runs/_cache after 14 days, __pycache__ files of a deleted .py or of another
Python version, NinjaTrader's own log\\ and trace\\ text files after 14 days, test / browser leftovers in TEMP after 2 days.
NEVER: data/, live_model*.json, second_model.json, notes, .env*, logs/connect-* and logs/self_heal/keep-* (owner copies), any
file git tracks except the documented generated files, NinjaTrader's db / workspaces / templates, anything outside these folders.
Order-flow tick clean (day-pcdisk 2026-12-01, engine/tick_retention.py): nightly after the close, only with no trade open: a data/ticks
day older than 3 days is rewritten NQ rows only (ES is never read; zstd) = about half; data/depth older than 60 days goes; tick days
older than 400 days go (the newest 70 never); with the disk under 5 GB the oldest days beyond 270 days and raw le_ticks csv of stored
days older than 2 days. Dry run: python -X utf8 -m engine.tick_retention [--apply]. Test: tests/test_tick_retention.py.
Sizes (logs, data, ticks, depth, research, runs, zips, __pycache__, .git, NinjaTrader) go to the PC report as one ext line ("sh"; "free" = GB free,
one decimal under 10 GB; the phone's PC health page prints it).

  python -X utf8 -m engine.self_heal               dry run: what it would fix now (changes nothing)
  python -X utf8 -m engine.self_heal --apply       fix now (what the hourly run does)
  python -X utf8 -m engine.self_heal --clean       dry run of the weekly clean, with sizes; --clean --apply frees it
  python -X utf8 -m engine.self_heal --sizes       what grows in the bot folder
  python -X utf8 -m engine.self_heal --status      the last run
LE_SELF_HEAL=0 = off. It runs by itself on Windows only (LE_SELF_HEAL=1 forces it elsewhere), never in a PC self-test's child. Files: logs/self_heal/ (gitignored):
state.json, tiny.json (the ext line), heal-YYYYMM.log, keep-*/ and oif/ (copies). Tests: tests/test_self_heal_pc.py (temp folders).
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GB = 1024 ** 3
EVERY_S = 55 * 60                           # the hourly run (the report task runs every 15 min)
CLEAN_EVERY_S = 7 * 86400                   # the weekly clean
CLEAN_LOW_EVERY_S = 6 * 3600                # with a low disk: again at most every 6 h
TICKS_EVERY_S = 20 * 3600                   # day-pcdisk: the order-flow tick / depth retention (engine/tick_retention.py), nightly after the close
TICKS_LOW_EVERY_S = 6 * 3600                # with a low disk: again at most every 6 h (still only outside trading, flat)
LOCK_AGE_S = 10 * 60                        # a git lock older than this with no git running = left by a killed git
OIF_AGE_S = 120                             # a bot order file NinjaTrader left this long: withdrawn (the adapter's ack wait is <= 30 s)
DISK_LOW_GB = 10.0                          # as engine/ops_checks (amber < 10 GB)
DISK_RED_GB = 2.0                           # after the clean still below: alert
CLOCK_FIX_SAY = "double-click FIX_CLOCK.bat once, right-click > Run as administrator"   # = engine/go.CLOCK_FIX_SAY (a test keeps them equal)
CLOCK_MAX_S = 2.0                           # engine/pc_health clock_amber_s
HEALTH_FRESH_S = 2 * 3600
ALERT_EVERY_S = 24 * 3600                   # one alert per fault per day
KEEP_HIST = 60
PORT = int(os.environ.get("PORT") or 8766)
# the ages of the weekly clean (days)
AGES = {"dated_log": 30, "gz": 30, "audit_gz": 365, "code_zip": 14, "backup_zip": 14, "reports_tmp": 7, "run_cache": 14,
        "nt_log": 14, "temp": 2}
KEEP_NEWEST = {"code_zip": 2, "backup_zip": 3}
GIT_LOCKS = ("index.lock", "HEAD.lock", "config.lock", "packed-refs.lock", "shallow.lock", "ORIG_HEAD.lock", "FETCH_HEAD.lock")
SCRATCH_GIT = ("data/live_pub.git", "data/kalshi_pub.git", "data/heartbeat_pub.git", "data/datapipe_pub.git")
# never touched by any remedy (forward slashes, fnmatch on the path relative to the bot folder)
NEVER = ("data/*", "live_model*.json", "second_model.json", "notify_settings.json", ".env*", "*.env", "logs/connect-*",
         "logs/self_heal/keep-*", "*notes*", "*NOTES*", "STATE.md", "update_source.json")
DATED = re.compile(r"(20\d\d[-_]?[01]\d[-_]?[0-3]\d)")
TEMP_TEST = re.compile(r"^(le_|lesh_|pcst_|selftest_|board_test_|nqbot_dryrun_|playwright_chromiumdev_profile-|playwright-artifacts-|"
                       r"e2e_|privacy-|lite_test|jhome|fleet_dry_)")
LOG_DIR_REL = os.path.join("logs", "self_heal")
SAY_OFF = (lambda *_a, **_k: None)


# ------------------------------------------------------------------------------------------------ small helpers
def _rel(root: str, p: str) -> str:
    try:
        return os.path.relpath(p, root).replace("\\", "/")
    except ValueError:                       # another drive (Windows)
        return p.replace("\\", "/")


def never(rel: str) -> bool:
    r = rel.replace("\\", "/")
    while r.startswith("./"):
        r = r[2:]
    return r.startswith("../") or r == ".." or os.path.isabs(r) or any(fnmatch.fnmatchcase(r, g) for g in NEVER)


def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def _write_json(path, obj):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, separators=(",", ":"), default=str)
        # day-updfix 2026-11-23: the rename AFTER the file is closed. Inside the `with` Windows refuses to rename a file still open
        # for writing (PermissionError, swallowed here): state.json / tiny.json were never written, so the once-a-day alert
        # went out on every 15-minute run and the hourly gate never held (the same bug engine/combo50k._write_switch had)
        from .fsutil import replace as _rep              # retried on a Windows / OneDrive lock
        _rep(tmp, path)
    except Exception:
        pass


def _et(t) -> dt.datetime:
    return dt.datetime.fromtimestamp(float(t), ET)


def in_trading(now) -> bool:
    """Weekday 01:50-16:00 ET (engine/autoupdate blackout: LIT trades 02:00-15:55): no pip there."""
    e = _et(now)
    m = e.hour * 60 + e.minute
    return e.weekday() < 5 and 110 <= m < 960


def gb(n) -> float:
    return round((n or 0) / GB, 2)


def _age(p, now) -> float:
    try:
        return now - os.path.getmtime(p)
    except OSError:
        return -1.0


def _size(p) -> int:
    try:
        if os.path.isfile(p) or os.path.islink(p):
            return os.lstat(p).st_size
    except OSError:
        return 0
    t = 0
    for d, _ds, fs in os.walk(p):
        for f in fs:
            try:
                t += os.lstat(os.path.join(d, f)).st_size
            except OSError:
                pass
    return t


def du(path: str, budget_s: float = 4.0, skip=()) -> tuple:
    """(bytes, complete) of a folder, a walk capped at budget_s (a capped walk is a lower bound)."""
    t0, n, done = time.time(), 0, True
    if not os.path.isdir(path):
        return (_size(path) if os.path.exists(path) else 0), True
    for d, ds, fs in os.walk(path):
        if skip:
            ds[:] = [x for x in ds if x not in skip]
        for f in fs:
            try:
                n += os.lstat(os.path.join(d, f)).st_size
            except OSError:
                pass
        if time.time() - t0 > budget_s:
            done = False
            break
    return n, done


# ------------------------------------------------------------------------------------------------ the facts (fakeable)
def _git_exe() -> str:
    try:
        from . import generated_files
        return generated_files.git_exe()
    except Exception:
        return "git"


def make_git(root: str):
    def git(*args, timeout=60, env=None):
        try:
            r = subprocess.run([_git_exe(), "-C", root, *args], capture_output=True, text=True, timeout=timeout,
                               env={**os.environ, **env} if env else None,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0)
            return r.returncode, (r.stdout or "") + (r.stderr or "")
        except Exception as e:
            return 127, f"{e.__class__.__name__}: {e}"
    return git


def proc_names() -> list:
    """[(pid, lower name)] of the running processes; [] when unknown (psutil, else tasklist / ps)."""
    try:
        import psutil
        out = []
        for p in psutil.process_iter(["pid", "name"]):
            try:
                out.append((int(p.info["pid"]), str(p.info.get("name") or "").lower()))
            except Exception:
                continue
        return out
    except Exception:
        pass
    try:
        if os.name == "nt":
            r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=30,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            out = []
            for ln in (r.stdout or "").splitlines():
                parts = [x.strip('"') for x in ln.split('","')]
                if len(parts) >= 2 and parts[1].strip('"').isdigit():
                    out.append((int(parts[1].strip('"')), parts[0].strip('"').lower()))
            return out
        r = subprocess.run(["ps", "-eo", "pid=,comm="], capture_output=True, text=True, timeout=30)
        out = []
        for ln in (r.stdout or "").splitlines():
            a = ln.strip().split(None, 1)
            if len(a) == 2 and a[0].isdigit():
                out.append((int(a[0]), os.path.basename(a[1]).lower()))
        return out
    except Exception:
        return []


def ping_server(port: int = PORT, timeout: float = 8.0, tries: int = 2) -> bool:
    """The bot server answers: the bare async /api/health/alive (answered by the event loop itself, 4 s) or the sync
    /api/health/ping (8 s: slow under load; night-1215-selfheal, as tools/pc_report.server_up since f1-srvflag 12-02). tries
    rounds 3 s apart: a busy moment is not "down"."""
    for i in range(tries):
        for route, tmo in (("alive", 4.0), ("ping", timeout)):
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{port}/api/health/{route}", headers={"User-Agent": "olympus-self-heal/1"})
                with urllib.request.urlopen(req, timeout=tmo) as r:
                    if r.status == 200:
                        return True
            except Exception:
                pass
        if i + 1 < tries:
            time.sleep(3)
    return False


def nt_folder(env=None) -> str | None:
    env = os.environ if env is None else env
    if env.get("NINJATRADER_FOLDER"):
        return env["NINJATRADER_FOLDER"]
    try:
        from .ninjatrader import default_folder
        f = default_folder()
        return f if f and os.path.isdir(f) else None
    except Exception:
        return None


class Ctx:
    """Everything a remedy reads or runs, injectable for the tests (temp folders, fake git / processes / pip / clock)."""

    def __init__(self, root: str = ROOT, now=None, apply: bool = False, env=None, git=None, procs=None, ping=None, run=None,
                 nt=..., temp=None, pkgs=None, sync_clock=None, flat=None, is_windows=None, say=SAY_OFF, open_nt=None, spawn=None,
                 total=None, wait=None):
        self.root = root
        self.now = time.time() if now is None else float(now)
        self.apply = apply
        self.env = os.environ if env is None else env
        self.git = git or make_git(root)
        self._procs = procs
        self.ping = ping or (lambda: any(ping_server(p, tries=1) for p in server_ports(root)))
        # fix_server's retry window: real sleeps for the real probe; a test's fake ping never waits unless it passes wait=
        self.wait = wait or ((lambda s: None) if ping else time.sleep)
        self.run = run or subprocess.run
        self.nt = nt_folder(self.env) if nt is ... else nt
        self.temp = temp if temp is not None else (self.env.get("TEMP") or self.env.get("TMP") or None)
        self.pkgs = pkgs                     # fake installed packages {name_lower: version}; None = importlib.metadata
        self.sync_clock = sync_clock
        self.flat = flat                     # fn() -> None (flat) or why not
        self.open_nt = open_nt               # fn() -> True when NinjaTrader was started (None = engine/go's NT_EXE)
        self.is_windows = (os.name == "nt") if is_windows is None else is_windows
        self.say = say
        self.stamp = _et(self.now).strftime("%Y%m%d-%H%M")
        self.home = os.path.join(root, LOG_DIR_REL)
        self.moved: list = []                # fix_update: [(rel, copy path or None)] it moved / removed (restore_untracked)
        self.spawn = spawn                   # fix_room: fn(cmd) starts the hands-free MAKE ROOM child (None = a detached idle process)
        self.total = total                   # fn() -> the bot drive's size in bytes (None = shutil.disk_usage)

    def procs(self) -> list:
        if self._procs is None:
            self._procs = proc_names()
        return self._procs() if callable(self._procs) else self._procs

    def keep_dir(self) -> str:
        return os.path.join(self.home, f"keep-{self.stamp}")


def item(fault, key, status, text, step="", paths=None, freed=0) -> dict:
    """status: fixed | would | need | info. need = could NOT fix (the only kind that alerts)."""
    return {"fault": fault, "key": key, "status": status, "text": text, "step": step, "paths": list(paths or [])[:8], "freed": int(freed or 0)}


def _act(ctx, label, fn) -> bool:
    """Run one change when ctx.apply; the log line either way. True = done (or would be, on a dry run)."""
    if not ctx.apply:
        ctx.say(f"  [dry] would {label}")
        return True
    try:
        fn()
        ctx.say(f"  [fix] {label}")
        return True
    except Exception as e:
        ctx.say(f"  [..]  could not {label}: {e.__class__.__name__}")
        return False


def _copy_keep(ctx, src: str, rel: str) -> str:
    dst = os.path.join(ctx.keep_dir(), rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return dst


# ------------------------------------------------------------------------------------------------ 1. git locks
def git_dirs(root: str) -> list:
    """This folder's git dir (.git, or the gitdir a .git file names) + the bot's scratch git dirs that exist."""
    out = []
    g = os.path.join(root, ".git")
    if os.path.isfile(g):
        try:
            with open(g, encoding="utf-8") as fh:
                ln = fh.read().strip()
            if ln.startswith("gitdir:"):
                p = ln.split(":", 1)[1].strip()
                g = p if os.path.isabs(p) else os.path.normpath(os.path.join(root, p))
        except OSError:
            g = None
    if g and os.path.isdir(g):
        out.append(g)
    for s in SCRATCH_GIT:
        p = os.path.join(root, *s.split("/"))
        if os.path.isdir(p):
            out.append(p)
    return out


def git_running(ctx) -> bool:
    return any(n.split(".")[0] in ("git", "git-remote-https", "git-remote-http", "git-lfs") for _pid, n in ctx.procs())


def find_git_locks(root: str) -> list:
    out = []
    for g in git_dirs(root):
        for n in GIT_LOCKS:
            p = os.path.join(g, n)
            if os.path.isfile(p):
                out.append(p)
        refs = os.path.join(g, "refs")
        for d, _ds, fs in os.walk(refs):
            for f in fs:
                if f.endswith(".lock"):
                    out.append(os.path.join(d, f))
    return out


def fix_git_locks(ctx) -> list:
    locks = [p for p in find_git_locks(ctx.root) if _age(p, ctx.now) >= LOCK_AGE_S]
    if not locks:
        return []
    names = [_rel(ctx.root, p) for p in locks]
    if not ctx.procs():
        return [item("git_lock", "git_lock", "info", f"{len(locks)} old git lock(s) ({', '.join(names[:3])}) but the running "
                     "programs cannot be read: left as they are (never guessed)", paths=names)]
    if git_running(ctx):
        return [item("git_lock", "git_lock", "info", f"{len(locks)} old git lock(s) ({', '.join(names[:3])}) but git is running now: "
                     "left for the next run", paths=names)]
    ok = all(_act(ctx, f"delete the stale git lock {n} ({_age(p, ctx.now) / 60:.0f} min old, no git running)", lambda p=p: os.remove(p))
             for p, n in zip(locks, names))
    if ok:
        return [item("git_lock", "git_lock", "fixed" if ctx.apply else "would",
                     f"{'removed' if ctx.apply else 'would remove'} {len(locks)} stale git lock(s) left by a killed git: {', '.join(names[:3])}",
                     paths=names)]
    return [item("git_lock", "git_lock", "need", f"a stale git lock could not be deleted: {', '.join(names[:3])} (another program holds it?)",
                 "restart the PC once, then double-click UPDATE.bat", names)]


# ------------------------------------------------------------------------------------------------ 2. the auto-update's blockers
def _sha(out: str):
    m = re.search(r"\b[0-9a-f]{40}\b", out or "")
    return m.group(0) if m else None


def update_ref(ctx) -> str | None:
    """The ref the auto-update fast-forwards to (update_source.json: <remote>/<branch>, else origin/main), when it exists here."""
    try:
        from . import autoupdate
        src = autoupdate.source(ctx.root, env=ctx.env)
        ref = f"{src['remote']}/{src['branch']}"
    except Exception:
        ref = "origin/main"
    c, out = ctx.git("rev-parse", "--verify", "-q", ref)
    return ref if c == 0 and _sha(out) else None


def _last_update(ctx) -> dict:
    return (_read_json(os.path.join(ctx.root, "data", "autoupdate.json"), {}) or {}).get("last") or {}


SNAP_REF = "refs/olympus/self-heal"           # every file the update remedy moves or resets, as git objects (never lost)
_WHO = {"GIT_AUTHOR_NAME": "olympus-self-heal", "GIT_AUTHOR_EMAIL": "self-heal@localhost",
        "GIT_COMMITTER_NAME": "olympus-self-heal", "GIT_COMMITTER_EMAIL": "self-heal@localhost"}


def snapshot(ctx, rels) -> str | None:
    """A commit of these files exactly as they are on disk (a temp index: nothing else in the repo changes), chained at
    SNAP_REF; the same kind of snapshot engine/autoupdate makes before a connect. Put one back:
    git checkout refs/olympus/self-heal -- <file>. None = failed (then the remedy does not run)."""
    rels = [r for r in rels if os.path.isfile(os.path.join(ctx.root, *r.split("/")))]
    if not rels:
        return None
    os.makedirs(ctx.home, exist_ok=True)
    idx = os.path.join(ctx.home, "snap.idx")
    try:
        os.remove(idx)
    except OSError:
        pass
    env = {"GIT_INDEX_FILE": idx}
    try:
        c, prev = ctx.git("rev-parse", "--verify", "-q", SNAP_REF)
        prev = _sha(prev) if c == 0 else None
        if prev:
            ctx.git("read-tree", prev, env=env)          # keep the earlier snapshots' files too
        c, out = ctx.git("update-index", "--add", "--", *rels, env=env)
        if c != 0:
            return None
        c, out = ctx.git("write-tree", env=env)
        tree = _sha(out) if c == 0 else None
        if not tree:
            return None
        c, out = ctx.git("commit-tree", tree, *(["-p", prev] if prev else []), "-m", f"OLYMPUS self-heal {ctx.stamp}: {', '.join(rels[:6])}",
                         env=_WHO)
        commit = _sha(out) if c == 0 else None
        if not commit or ctx.git("update-ref", SNAP_REF, commit)[0] != 0:
            return None
        return commit
    finally:
        try:
            os.remove(idx)
        except OSError:
            pass


def fix_update(ctx, untracked: str = "apply", generated: bool = True, new: str | None = None) -> list:
    """The two blockers a self-heal can clear without touching the owner's work: an untracked file the update brings, and a bot-made
    file the last update named as in the way. A hand edit of any other tracked file is only reported (need).
    untracked: "apply" (move / remove them; engine/autoupdate.fast_forward calls it so right before its `git merge --ff-only`, and
    puts them back with restore_untracked when the merge still fails) | "report" (the hourly run, redteam 2026-11-20: only names
    them; removing a file the running bot may import an hour or a trading day before the update that brings it back could break
    the bot) | "off". generated: part b (the last update's named bot-made files). new: the commit the update moves to (else the
    update source's ref). Moved / removed files are listed in ctx.moved [(rel, copy path or None)]."""
    if new is None:
        ref = update_ref(ctx)
        if not ref:
            return []
        c2, new = ctx.git("rev-parse", ref)
        new = _sha(new) if c2 == 0 else None
    c, head = ctx.git("rev-parse", "HEAD")
    head = _sha(head) if c == 0 else None
    if not head or not new or head == new:
        return []
    if ctx.git("merge-base", "--is-ancestor", head, new)[0] != 0:
        return []                                         # not a fast-forward: the auto-update says why itself
    out = []
    # a. untracked files the update adds (git refuses: "untracked working tree files would be overwritten by merge")
    c, added = ctx.git("diff", "--name-only", "--diff-filter=A", head, new)
    added = [p.strip() for p in added.splitlines() if p.strip()] if c == 0 else []
    in_way = []
    for i in range(0, len(added), 200) if untracked != "off" else ():
        c, un = ctx.git("ls-files", "--others", "--exclude-standard", "--", *added[i:i + 200])
        in_way += [p.strip() for p in un.splitlines() if p.strip()] if c == 0 else []
    fixed, need, later = [], [], []
    moved = ctx.moved
    for rel in in_way:
        p = os.path.join(ctx.root, *rel.split("/"))
        if not os.path.isfile(p):
            continue
        if never(rel):
            need.append(rel)
            continue
        if untracked != "apply":
            later.append(rel)                             # the next update clears it right before its merge
            continue
        c, mine = ctx.git("hash-object", "--", rel)
        c2, theirs = ctx.git("rev-parse", f"{new}:{rel}")
        same = c == 0 and c2 == 0 and _sha(mine) and _sha(mine) == _sha(theirs)
        if same:
            def rm(p=p, rel=rel):
                os.remove(p)
                moved.append((rel, None))
            done = _act(ctx, f"remove {rel}: the update brings the very same file (git would refuse to overwrite it)", rm)
        else:
            def move(p=p, rel=rel):
                if not snapshot(ctx, [rel]):
                    raise RuntimeError("snapshot failed: the file stays")
                cp = _copy_keep(ctx, p, rel)
                os.remove(p)
                moved.append((rel, cp))
            done = _act(ctx, f"move {rel} to {_rel(ctx.root, ctx.keep_dir())}/ (the update brings its own copy; yours is kept there)", move)
        (fixed if done else need).append(rel)
    if fixed:
        out.append(item("update", "update_untracked", "fixed" if ctx.apply else "would",
                        f"{'cleared' if ctx.apply else 'would clear'} {len(fixed)} untracked file(s) in the update's way: {', '.join(fixed[:3])}"
                        + (f" (copies in {_rel(ctx.root, ctx.keep_dir())})" if ctx.apply else ""), paths=fixed))
    if later:
        out.append(item("update", "update_untracked", "info",
                        f"{len(later)} untracked file(s) in the update's way ({', '.join(later[:3])}): the next auto-update clears them "
                        "right before its merge (copies kept)", paths=later))
    # b. a bot-made tracked file the LAST update named as in the way (a write between the update's reset and its merge)
    from . import generated_files
    reason = str(_last_update(ctx).get("reason") or "")
    gen, other = [], []                                   # (the autoupdate's own call: it handles its dirty files itself)
    if generated:
        c, st = ctx.git("status", "--porcelain", "--untracked-files=no")
        gen, other = generated_files.split_dirty(st) if c == 0 else ([], [])
    named = [p for p in gen if p in reason] if generated and ("overwritten" in reason or "refused" in reason or "local changes" in reason) else []
    need += [p for p in named if re.search(r"journal|trade", p, re.I)]      # a trade journal is never reset by the self-heal
    named = [p for p in named if not re.search(r"journal|trade", p, re.I)]
    if named:
        def reset():
            if not snapshot(ctx, named):
                raise RuntimeError("snapshot failed: the files stay")
            for rel in named:
                src = os.path.join(ctx.root, *rel.split("/"))
                if os.path.isfile(src):
                    _copy_keep(ctx, src, rel)
            c3, o3 = generated_files.discard(ctx.git, named)
            if c3 != 0:
                raise RuntimeError(o3[-120:])
        if _act(ctx, f"put {len(named)} bot-made file(s) back to HEAD (copies kept): {', '.join(named[:3])}", reset):
            out.append(item("update", "update_generated", "fixed" if ctx.apply else "would",
                            f"{'reset' if ctx.apply else 'would reset'} {len(named)} bot-made file(s) the last update tripped on: {', '.join(named[:3])}",
                            paths=named))
        else:
            need += named
    # c. a hand edit of a tracked file blocks every update (engine/autoupdate.fast_forward): never touched, named once a day
    try:
        from .autoupdate import TRACKED_LOCAL
    except Exception:
        TRACKED_LOCAL = "second_model.json"
    c, upd = ctx.git("diff", "--name-only", "--no-renames", head, new)
    upd = {ln.strip() for ln in upd.splitlines() if ln.strip()} if c == 0 else None
    for rel in other:
        if not rel:
            continue
        if rel == TRACKED_LOCAL:
            continue                                      # the auto-update moves ATLAS's block out of it itself
        if upd is not None and rel not in upd:
            continue                                      # day-updfix: the update does not touch it, so it never blocks (autoupdate keeps it)
        c, mine = ctx.git("hash-object", "--", rel)
        c2, theirs = ctx.git("rev-parse", f"{new}:{rel}")
        if c == 0 and c2 == 0 and _sha(mine) and _sha(mine) == _sha(theirs):
            continue                                      # already the new version (checked out by hand): the update takes it
        need.append(rel)
    need = [p for p in need if p]
    hand = [p for p in need if p in other and parkable(p)]          # day-zerotouch2: a hand edit the update rewrites is parked
    if hand and ctx.apply:
        pk = park_local(ctx.root, ctx.git, hand, now=ctx.now, log=ctx.say, via="self-heal (hourly)",
                        flat=trade_open(ctx) or "")
        if pk["parked"]:
            out.append(item("update", "update_parked", "fixed", pk["line"], paths=pk["parked"]))
            need = [p for p in need if p not in pk["parked"]]
    elif hand:
        out.append(item("update", "update_parked", "would", f"would park the local edit to {', '.join(hand[:3])} (git stash) so the "
                        "update can install", paths=hand))
        need = [p for p in need if p not in hand]
    if need:
        # day-updfix: the file names FIRST (the public feed cuts a board line at 90 characters: the names used to fall off the end)
        out.append(item("update", "update_blocked", "need",
                        f"update held back by {', '.join(need[:3])}{' +' + str(len(need) - 3) if len(need) > 3 else ''}: "
                        "a local change it may not touch",
                        "send Claude this line: 'update blocked by " + ", ".join(need[:2]) + "' (strategy / account files are never parked: "
                        "keep or drop the change)", need))
    return out


# ------------------------------------------------------------------------------------------------ 2b. auto-park (day-zerotouch2)
# Owner 2026-11-24 (the PC's update was held back from 21:30 by one locally edited tracked file): "never stuck again". A local edit
# of a tracked file the update rewrites is PARKED: `git stash push -m "auto-park <date> <files>" -- <only those files>` (nothing is
# lost: git stash list / git stash show -p / git stash pop), one record in logs/self_heal/parked.jsonl + parked.json, the feed's sh
# block ("pk"), ONE phone line, and the update goes on. Never for the strategy / account files (second_model.json, live_model*.json,
# data/) nor anything self_heal.never() protects: those still alert (needs you). Never while a trade may be open, never weekdays
# 01:50-16:00 ET (the auto-update's own rules hold too: engine/autoupdate.run_update only calls it with park=True after its
# window + flat checks).
# red team 2026-11-24: + the rule files the running bot reads (engine/autoupdate.RESTART_DATA: MFFU / firm rules), the combo rule
# values (engine/combo50k RULES_REL) and the owner's Decide answers (engine/combo50k.decide_yes reads them): an owner's local
# edit there changes what the bot does, so it blocks + alerts instead of silently going to the stash
PARK_NEVER = ("second_model.json", "live_model*.json", "data/*", "*journal*", "research/lit/mffu_rules.json",
              "research/props/firm_rules.json", "research/lab/combo_50k.json", "tools/web_public/business/decisions.json")
FORCE_NEVER = ("update_source.json",)       # red team #7: never parked, not even by the owner's '/update force'
PARKED_JSON = "parked.json"
PARKED_LOG = "parked.jsonl"


# day-handsfree 2026-11-25 (owner: "I want an easier process"; failure map G11): the TRACKED market data under data/ (the cloud
# refreshes it and ships it with the code; the PC's copy is an import / cache) may be parked too, so a bar import on the PC can never
# hold the update back. The owner's own data/ files (accounts, switches, state) are gitignored: they never reach this check.
PARK_DATA_OK = ("data/NQ_*.csv", "data/ES_*.csv", "data/*_rolls.json", "data/*_imported_days.json", "data/ltf/*", "data/clean/*",
                "data/board/shared.jsonl", "data/tv_exports/*", "data/tv_mnq_*.csv", "data/SEAMS.md")


def parkable(rel: str) -> bool:
    r = str(rel or "").replace("\\", "/").strip()
    if r and any(fnmatch.fnmatchcase(r, g) for g in PARK_DATA_OK) and "journal" not in r:
        return True
    return bool(r) and not never(r) and not any(fnmatch.fnmatchcase(r, g) for g in PARK_NEVER)


def _board(kind, who, text, meta):
    from . import board_events
    return board_events.emit(kind, who, text, meta)


def park_line(files) -> str:
    f = list(files or [])
    return (f"Parked a local edit to {', '.join(f[:2])}{' +' + str(len(f) - 2) if len(f) > 2 else ''} so the update could install; "
            "nothing lost: git stash list")


def read_parked(root: str = ROOT) -> dict:
    d = _read_json(os.path.join(root, LOG_DIR_REL, PARKED_JSON), {}) or {}
    return d if isinstance(d, dict) else {}


def park_local(root: str, git, rels, now=None, log=None, via: str = "self-heal", push=None, board=None, flat=None,
               force: bool = False) -> dict:
    """Park the local edits of these tracked files (only those) with git stash so the update can fast-forward. Returns
    {"parked": [...], "kept": [files it may never park: they still block + alert], "stash": sha | None, "line", "why"}.
    flat: why a trade may be open (None = flat; default engine/autoupdate.files_flat_reason). Never raises."""
    now = time.time() if now is None else float(now)
    log = log or SAY_OFF
    rels = [str(r).replace("\\", "/") for r in (rels or []) if r]
    # force (day-handsfree, the owner's Telegram '/update force' only): every tracked file inside the bot folder may be parked
    # (strategy / account / rule files too: git stash keeps them, nothing is lost); never a path outside it or a .env file
    # red team #7: update_source.json (where the PC updates FROM) stays never-parked even under force
    can = (lambda r: bool(r) and not r.startswith(("../", "/")) and not os.path.isabs(r) and ".env" not in r
           and r not in FORCE_NEVER) if force else parkable
    out = {"parked": [], "kept": [r for r in rels if not can(r)], "stash": None, "line": "", "why": ""}
    ok = [r for r in rels if can(r)]
    if not ok:
        return out
    try:
        if in_trading(now):
            out["why"] = "trading hours (never 01:50-16:00 ET on a weekday)"
            return out
        if flat is None:                                # every bot's files: LIT's live_state + each NinjaTrader state file
            import types
            flat = trade_open(types.SimpleNamespace(flat=None, root=root, now=now))
        busy = flat
        if busy:
            out["why"] = f"a trade may be open: {busy}"
            return out
        day = _et(now).strftime("%Y-%m-%d %H:%M")
        msg = f"auto-park {day} {' '.join(ok[:6])}" + (f" +{len(ok) - 6}" if len(ok) > 6 else "")
        c, o = git("stash", "push", "-m", msg, "--", *ok, timeout=120)
        if c != 0:
            out["why"] = f"git stash refused: {str(o).strip()[-160:]}"
            log(f"auto-park: {out['why']}")
            return out
        c, st = git("status", "--porcelain", "--untracked-files=no", "--", *ok)
        left = [ln[3:].strip() for ln in (st or "").splitlines() if ln.strip()] if c == 0 else ok
        parked = [r for r in ok if r not in left]
        c, sha = git("rev-parse", "-q", "--verify", "refs/stash")
        out.update(parked=parked, stash=_sha(sha) if c == 0 else None, line=park_line(parked) if parked else "")
        out["kept"] += [r for r in ok if r in left]
        if not parked:
            out["why"] = "git stash left the files as they were"
            return out
        log(f"auto-park ({via}): {msg} -> {str(out['stash'] or '?')[:10]}")
        home = os.path.join(root, LOG_DIR_REL)
        rec = {"t": int(now), "files": parked[:20], "stash": out["stash"], "msg": msg, "via": via}
        try:
            os.makedirs(home, exist_ok=True)
            with open(os.path.join(home, PARKED_LOG), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
        except OSError:
            pass
        pk = read_parked(root)
        hist = [h for h in pk.get("hist") or [] if isinstance(h, dict) and now - float(h.get("t") or 0) <= 30 * 86400]
        _write_json(os.path.join(home, PARKED_JSON), {"last": rec, "hist": (hist + [{"t": int(now), "n": len(parked)}])[-50:]})
        tp = os.path.join(home, "tiny.json")
        ti = _read_json(tp, None)
        if isinstance(ti, dict):                        # the feed's sh block shows it at the next 15-minute report
            ti["pk"] = park_tiny(root, now)
            _write_json(tp, ti)
        try:
            (board or _board)("self_heal", "pc", out["line"][:290], {"fault": "update", "key": "update_parked"})
        except Exception:  # noqa: BLE001
            pass
        try:
            m = {"key": f"heal:parked:{int(now)}", "kind": "pc_health", "title": "PC self-heal: update unblocked", "body": out["line"][:500],
                 "priority": "default", "tags": "package", "t": int(now)}
            out["push"] = bool((push or _push)(m))
        except Exception:  # noqa: BLE001
            out["push"] = False
        return out
    except Exception as e:  # noqa: BLE001
        out["why"] = f"{e.__class__.__name__}: {str(e)[:120]}"
        return out


def park_tiny(root: str, now) -> dict | None:
    """{"n": parks in the last 7 days, "f": the last parked files (<= 2, 40 chars), "t": when} or None."""
    pk = read_parked(root)
    last = pk.get("last") or {}
    if not last.get("t"):
        return None
    n = sum(1 for h in pk.get("hist") or [] if isinstance(h, dict) and now - float(h.get("t") or 0) <= 7 * 86400)
    return {"n": n, "f": [str(x)[:40] for x in (last.get("files") or [])[:2]], "t": int(last["t"])}


def restore_untracked(ctx, new: str | None = None) -> list:
    """Put back the untracked files fix_update moved / removed (ctx.moved), when the merge they were moved for still failed:
    the copy kept in keep-*/, else (a removed identical file) the update's own blob. -> the paths put back. Never raises."""
    back = []
    for rel, cp in list(getattr(ctx, "moved", None) or []):
        p = os.path.join(ctx.root, *rel.split("/"))
        try:
            if os.path.exists(p):
                continue
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if cp and os.path.isfile(cp):
                shutil.copy2(cp, p)
            elif new:
                c, _o = ctx.git("cat-file", "-e", f"{new}:{rel}")
                if c != 0:
                    continue
                r = subprocess.run([_git_exe(), "-C", ctx.root, "show", f"{new}:{rel}"], capture_output=True, timeout=60,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0)
                if r.returncode != 0:
                    continue
                with open(p, "wb") as fh:
                    fh.write(r.stdout)
            else:
                continue
            back.append(rel)
        except Exception:  # noqa: BLE001
            continue
    ctx.moved = []
    return back


def before_merge(root: str, git, new: str, log=None, now=None):
    """engine/autoupdate.fast_forward's hook, right before `git merge --ff-only <new>` (night-selfheal's proposal, landed by the
    redteam 2026-11-20): the untracked files the update brings are cleared (same bytes: removed; other bytes: snapshot + copy in
    logs/self_heal/keep-*/, then removed). The update already checked flat / the hours. -> (ctx, items); the caller passes ctx to
    restore_untracked when the merge still fails. Never raises: (None, []) on any problem (the merge then says why itself)."""
    try:
        ctx = Ctx(root=root, now=now, apply=True, git=lambda *a, timeout=60, env=None: git(*a, timeout=timeout, env=env),
                  say=log or SAY_OFF, flat=lambda: None, procs=[], ping=lambda: True, nt=None, temp="", pkgs={})
        items = fix_update(ctx, untracked="apply", generated=False, new=new)
        return ctx, items
    except Exception:  # noqa: BLE001
        return None, []


GATED = ("update", "pid", "clock")              # never while a trade may be open (redteam 2026-11-20); update also never 01:50-16:00


def trade_open(ctx) -> str | None:
    """Why a trade may be open now (None = flat): LIT's own files (engine/autoupdate.files_flat_reason) + every NinjaTrader state
    file of the bot (data/ninjatrader_state*.json: LIT, ATLAS, account C, the extra accounts, the Rapid lanes). Unreadable = not flat."""
    if ctx.flat is not None:
        return ctx.flat()
    try:
        why = _flat_reason(ctx.root, ctx.now)
    except Exception as e:  # noqa: BLE001
        return f"cannot tell if flat ({e.__class__.__name__})"
    if why:
        return why
    import glob
    for p in sorted(glob.glob(os.path.join(ctx.root, "data", "ninjatrader_state*.json"))):
        try:
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
        except FileNotFoundError:
            continue
        except Exception:  # noqa: BLE001
            return f"{os.path.basename(p)} unreadable"
        for lg in (d.get("legs") if isinstance(d, dict) else None) or []:
            if isinstance(lg, dict) and lg.get("status") in OPEN_LEGS:
                return f"an open NinjaTrader bracket ({os.path.basename(p)})"
    return None


OPEN_LEGS = ("entry_sent", "pending", "cancel_pending", "protected", "unprotected", "closing")   # engine/ninjatrader.OPEN_STATUSES


# ------------------------------------------------------------------------------------------------ 3. NinjaTrader order files
def fix_oif(ctx) -> list:
    if not ctx.nt or not os.path.isdir(ctx.nt):
        return []
    stuck = []
    for sub in ("incoming", "le_outbox"):
        d = os.path.join(ctx.nt, sub)
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for n in names:
            p = os.path.join(d, n)
            if n.startswith("oif_le_") and os.path.isfile(p) and _age(p, ctx.now) >= OIF_AGE_S:
                stuck.append((sub, n, p))
    if not stuck:
        return []
    keep = os.path.join(ctx.home, "oif")
    done, left = [], []
    for sub, n, p in stuck:
        def withdraw(p=p, n=n, sub=sub):
            os.makedirs(keep, exist_ok=True)
            shutil.copy2(p, os.path.join(keep, f"{ctx.stamp}-{sub}-{n}"))
            os.remove(p)
        (done if _act(ctx, f"withdraw the bot order file {sub}\\{n} ({_age(p, ctx.now) / 60:.0f} min unprocessed: it must never run late)",
                      withdraw) else left).append(f"{sub}/{n}")
    out = []
    if done:
        out.append(item("oif", "oif", "fixed" if ctx.apply else "would",
                        f"{'withdrew' if ctx.apply else 'would withdraw'} {len(done)} bot order file(s) NinjaTrader never processed "
                        "(it was off): they can never run late", paths=done))
    if left:
        out.append(item("oif", "oif_stuck", "need", f"{len(left)} old bot order file(s) could not be removed from NinjaTrader's folder",
                        "close NinjaTrader, delete the oif_le_ files in Documents\\NinjaTrader 8\\incoming, start it again", left))
    return out


# ------------------------------------------------------------------------------------------------ 4. stale pid / lock files
SUP_NAMES = ("powershell", "pwsh")


def fix_pids(ctx) -> list:
    p = os.path.join(ctx.root, "logs", "supervisor.pid")
    if not os.path.isfile(p):
        return []
    try:
        with open(p, encoding="ascii", errors="replace") as fh:
            pid = int((fh.read().strip().splitlines() or ["0"])[0] or 0)
    except (OSError, ValueError):
        pid = 0
    procs = ctx.procs()
    if not procs:
        return []                                         # cannot see the processes: never guess
    name = next((n for q, n in procs if q == pid), None)
    if name is not None and name.split(".")[0] in SUP_NAMES:
        return []                                         # the supervisor runs
    if name is not None and not name.strip():
        return []                                         # the pid runs but its name could not be read (access denied): never guess
    why = "is not running" if name is None else f"is now another program ({name})"
    if _act(ctx, f"delete logs/supervisor.pid: pid {pid} {why} (a crash or restart left it; STOP_BOT would wait for that pid)",
            lambda: os.remove(p)):
        return [item("pid", "pid", "fixed" if ctx.apply else "would", f"{'removed' if ctx.apply else 'would remove'} a stale "
                     f"supervisor.pid (pid {pid} {why})", paths=["logs/supervisor.pid"])]
    return [item("pid", "pid", "need", "a stale logs/supervisor.pid could not be deleted", "restart the PC once", ["logs/supervisor.pid"])]


# ------------------------------------------------------------------------------------------------ 5. the bot server
# night-1215-selfheal: 2026-12-14 16:32 ET the board said "Self-heal could not fix: the bot server does not answer" while the
# report's own posts at 16:20 and 16:35 ET both showed the server up. Self-heal probed only the sync /api/health/ping with 4 s
# (the weak probe the report itself dropped on 12-02, f1-srvflag). Now "down" needs ALL of: no answer on either health route over
# a short retry window, on the supervisor's port too; no fresh report run that saw it answer; no fresh own heartbeat while the
# probe has failed only briefly; and no server start in progress (supervisor / update restart). A truly dead server fails every
# one of these in the same run, so its alarm comes exactly when it did before.
SERVER_RETRY_S = 30                         # re-probe for this long before "down" (a busy or restarting moment is not "down")
SERVER_RETRY_EVERY_S = 5
SERVER_START_WAIT_S = 90                    # a server that is starting gets this long to open its port
SERVER_START_S = 180                        # a supervisor start / update restart this recent = "starting up"
SERVER_CRASH_RUNS = 2                       # this many "server exited" lines in SERVER_CRASH_WIN_S = a crash loop, not a start
SERVER_CRASH_WIN_S = 600
REPORT_FRESH_S = 600                        # the report run (data/pc_report/last.json) saw the server answer this recently
HB_VOUCH_S = 180                            # = tools/pc_report.HB_VOUCH_S
PROBE_VOUCH_MAX_S = 300                     # = tools/pc_report.PROBE_VOUCH_MAX_S (a hung loop keeps the beat thread alive)
_START_RX = re.compile(r"^(supervisor pid \d+ starting|starting server\.py|server updated itself)")
_EXIT_RX = re.compile(r"^server exited with code")


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def server_ports(root: str, port: int = PORT) -> list:
    """The ports to probe: the supervisor's own (its log's last 'starting; port N' line: the task's PORT may differ), then PORT."""
    out = []
    try:
        from .deadman import sup_port
        out.append(int(sup_port(root, port)))
    except Exception:  # noqa: BLE001
        pass
    return out + ([port] if port not in out else [])


def report_saw_up(root: str, now) -> float | None:
    """Seconds since the PC report's last full run saw the server answer (data/pc_report/last.json t + server), else None."""
    rec = _read_json(os.path.join(root, "data", "pc_report", "last.json"), {}) or {}
    t = _num(rec.get("t")) if isinstance(rec, dict) else None
    if not t or not rec.get("server"):
        return None
    age = float(now) - t
    return age if -60 <= age <= REPORT_FRESH_S else None


def hb_vouch(root: str, now) -> float | None:
    """Seconds since the server process's OWN heartbeat (logs/pc_hb/heartbeat.json, running) when it vouches the server is alive
    (as tools/pc_report.server_hb), and the report's probe has not been failing longer than PROBE_VOUCH_MAX_S; else None."""
    hb = _read_json(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), {}) or {}
    t = _num(hb.get("t")) if isinstance(hb, dict) else None
    if not t or not hb.get("running"):
        return None
    age = float(now) - t
    if not 0 <= age <= min(HB_VOUCH_S, 2 * int(_num(hb.get("every_s")) or 60) + 30):
        return None
    pr = _read_json(os.path.join(root, "data", "pc_report", "probe.json"), {}) or {}
    since = _num(pr.get("fail_since")) if isinstance(pr, dict) else None
    if since and float(now) - since > PROBE_VOUCH_MAX_S:
        return None                                       # failing for 5+ min with a beating thread = a hung server: no vouch
    return age


def starting_up(root: str, now, lines=None) -> str | None:
    """Why the server may be starting right now (None = it is not): the supervisor's newest start / update-restart line is under
    SERVER_START_S old and it is not crash-looping (SERVER_CRASH_RUNS exits in SERVER_CRASH_WIN_S)."""
    try:
        from .deadman import log_tail, sup_events
        ev = sup_events(log_tail(root, 32 * 1024) if lines is None else lines)
    except Exception:  # noqa: BLE001
        return None
    now = float(now)
    starts = [(t, x) for t, x in ev if _START_RX.search(x) and -60 <= now - t]
    exits = [t for t, x in ev if _EXIT_RX.search(x) and 0 <= now - t <= SERVER_CRASH_WIN_S]
    if not starts or len(exits) >= SERVER_CRASH_RUNS:
        return None
    t, x = starts[-1]
    if now - t > SERVER_START_S:
        return None
    what = "an update restart" if x.startswith("server updated") else "a supervisor start"
    return f"{what} {max(0, int(now - t))} s ago"


def server_check(ctx) -> tuple:
    """("up" | "vouched" | "starting" | "down", why). Reads before it waits; waits only while it still looks down."""
    if ctx.ping():
        return "up", ""
    a = report_saw_up(ctx.root, ctx.now)
    if a is not None:
        return "vouched", f"the PC report saw it answer {int(max(a, 0))} s ago"
    a = hb_vouch(ctx.root, ctx.now)
    if a is not None:
        return "vouched", f"its own heartbeat is {int(a)} s old"
    start = starting_up(ctx.root, ctx.now)
    budget, spent = (SERVER_START_WAIT_S if start else SERVER_RETRY_S), 0.0
    while spent < budget:                                 # the probes' own time counts too: a hung server never doubles the wait
        ctx.wait(SERVER_RETRY_EVERY_S)
        t0 = time.monotonic()
        ok = ctx.ping()
        spent += SERVER_RETRY_EVERY_S + (time.monotonic() - t0)
        if ok:
            return "up", f"answered a re-probe after {int(spent)} s" + (f" ({start})" if start else "")
    if start:
        return "starting", start
    return "down", ""


def _server_ladder(ctx, state: str, why: str) -> dict | None:
    """The tiered recovery record (engine/recovery_ladder.py) for this look, only on a real run (ctx.apply). A re-probe that
    answered = tier 1 verified_ok; 'down' = tier 4 (the dead-man's guarded restart, OFF unless LE_RECOVERY_T4=1) then tier 5.
    Tier 5 here is the board line + the report's own 'bot down' push (never a second phone push). Never raises."""
    if not ctx.apply or state not in ("up", "down") or (state == "up" and not why):
        return None
    try:
        from . import recovery_ladder as RL
        lad = RL.Ladder(ctx.root, env=ctx.env, clock=lambda: ctx.now, sleep=ctx.wait, notify=lambda *a: None)
        what = "the bot server did not answer its health probe"
        if state == "up":
            return lad.recover("server", what, [RL.Step(1, "re-probe both health routes", lambda: None,
                                                        verify=lambda: (True, why))], detected_by="self_heal")

        def restart():
            from . import deadman
            return deadman.maybe_run(server_up=False, root=ctx.root, env=ctx.env) or {}   # its own switch + guards (LE_DEADMAN)

        def verify():
            if not ctx.ping():
                return False, "still no answer"
            flat = RL.files_flat(ctx.root)
            return (flat is None), ("answers again; every account still flat by the files (reconciled)" if flat is None
                                    else f"answers again but NOT reconciled: {flat}")
        return lad.recover("server", what, [RL.Step(4, "dead-man safe restart (flat only)", restart, verify=verify, verify_s=120)],
                           detected_by="self_heal", state_before="no answer on either health route over the retry window",
                           safe=lambda: RL.files_flat(ctx.root), logs=["logs/deadman.log", "logs/self_heal"])
    except Exception:  # noqa: BLE001
        return None


def fix_server(ctx) -> list:
    if not os.path.isfile(os.path.join(ctx.root, "data", "autostart.json")):
        return []                                         # stopped on purpose (/api/live/stop deletes it): nothing to say
    state, why = server_check(ctx)
    inc = _server_ladder(ctx, state, why)
    if state == "up":
        return []
    if state == "down" and inc and inc.get("result") == "verified_ok":
        return [item("server", "server", "fixed", "the bot server was down; the safe restart brought it back (verified: "
                     f"{inc.get('verified_by', '')[:80]})")]
    if state == "vouched":
        return [item("server", "server", "info", f"the bot server was slow to answer just now, but {why}: not down")]
    if state == "starting":
        return [item("server", "server", "info", f"the bot server is starting ({why}): looked at again next hour; the dead-man "
                     "restart watches it every 15 minutes")]
    return [item("server", "server", "need", "the bot server does not answer while it should run (data/autostart.json is there); "
                 "the supervisor restarts a crashed server by itself, this one stayed down",
                 "double-click tools/bat/BOTS_BACK.bat (a real account is never armed by it: you type the live phrase yourself)")]


# ------------------------------------------------------------------------------------------------ 5b. NinjaTrader closed
NT_BACKOFF_S = 6 * 3600                     # closed again within 6 h of self-heal's own open = on purpose: left closed
NT_MAX_DAY = 2                              # at most 2 opens a day


def _start_nt() -> bool:
    from . import go
    if not os.path.exists(go.NT_EXE):
        return False
    subprocess.Popen([go.NT_EXE], cwd=os.path.dirname(go.NT_EXE))
    return True


def fix_nt(ctx) -> list:
    """NinjaTrader.exe is not running while the bot should run (data/autostart.json is there; night-zerotouch 2026-11-22: a
    closed NinjaTrader mid-week stayed closed until the owner noticed): it is opened (the same program START BOT and the
    auto-resume open). It never logs in, arms or starts anything: the running bot reconnects by itself once NinjaTrader's
    own saved log-in connects. Windows only; never guessed when the process list cannot be read."""
    if not ctx.is_windows or not os.path.isfile(os.path.join(ctx.root, "data", "autostart.json")):
        return []
    procs = ctx.procs()
    if not procs or any(n.startswith("ninjatrader") for _q, n in procs):
        return []
    # red team 2026-11-23: closing NinjaTrader by hand is not STOP BOT, but the owner may close it on purpose (an NT update, a
    # break): reopen at most NT_MAX_DAY times a day, and never again when it was closed within NT_BACKOFF_S of our own open
    # (closed again = on purpose): then one "need" line, the owner decides.
    sp = os.path.join(ctx.root, "data", "self_heal_nt.json")
    try:
        with open(sp, encoding="utf-8") as fh:
            st = json.load(fh)
        st = st if isinstance(st, dict) else {}
    except Exception:
        st = {}
    day = _et(ctx.now).date().isoformat()
    opens = [float(t) for t in (st.get("opens") or []) if isinstance(t, (int, float))]
    today = [t for t in opens if _et(t).date().isoformat() == day]
    if (opens and ctx.now - max(opens) < NT_BACKOFF_S) or len(today) >= NT_MAX_DAY:
        return [item("nt", "nt", "need", "NinjaTrader is closed again after self-heal opened it: left closed (closed on purpose?)",
                     "open NinjaTrader and log in when you want the bot to trade; STOP BOT if you want it stopped")]
    ok = {"v": False}

    def go_open():
        ok["v"] = bool((ctx.open_nt or _start_nt)())
        if not ok["v"]:
            raise RuntimeError("NinjaTrader.exe not found")
    if _act(ctx, "open NinjaTrader (it was closed while the bot should run)", go_open):
        if ctx.apply and ok["v"]:
            try:
                os.makedirs(os.path.dirname(sp), exist_ok=True)
                with open(sp, "w", encoding="utf-8") as fh:
                    json.dump({"opens": (opens + [ctx.now])[-10:]}, fh)
            except Exception:
                pass
        return [item("nt", "nt", "fixed" if ctx.apply else "would", f"{'opened' if ctx.apply else 'would open'} NinjaTrader "
                     "(it was closed); it connects with its saved log-in")]
    return [item("nt", "nt", "need", "NinjaTrader is closed and could not be opened", "open NinjaTrader and log in")]


# ------------------------------------------------------------------------------------------------ 6. Python packages
_REQ = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*([<>=!~].*)?$")


def requirements(root: str) -> list:
    """[(name, spec line)] of requirements.txt (comments, options and markers left out)."""
    out = []
    try:
        with open(os.path.join(root, "requirements.txt"), encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.split("#", 1)[0].split(";", 1)[0].strip()
                if not ln or ln.startswith("-"):
                    continue
                m = _REQ.match(ln)
                if m:
                    out.append((m.group(1), ln.replace(" ", "")))
    except OSError:
        pass
    return out


def missing_packages(ctx) -> list:
    out = []
    for name, spec in requirements(ctx.root):
        if ctx.pkgs is not None:
            if name.lower().replace("_", "-") not in ctx.pkgs:
                out.append(spec)
            continue
        try:
            from importlib import metadata
            metadata.version(name)
        except Exception:
            out.append(spec)
    return out


def fix_pip(ctx) -> list:
    miss = missing_packages(ctx)
    if not miss:
        return []
    if in_trading(ctx.now):
        return [item("pip", "pip", "info", f"{len(miss)} package(s) missing ({', '.join(miss[:3])}): installed after 16:00 ET", paths=miss)]
    why = None
    try:
        why = trade_open(ctx)
    except Exception:
        why = None
    if why:
        return [item("pip", "pip", "info", f"{len(miss)} package(s) missing ({', '.join(miss[:3])}): waiting until no trade is open ({why})", paths=miss)]
    res = {}

    def install():
        r = ctx.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-q", *miss], capture_output=True, text=True,
                    timeout=400, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0)
        res["code"], res["out"] = r.returncode, ((r.stdout or "") + (r.stderr or ""))[-200:]
        if r.returncode != 0:
            raise RuntimeError(res["out"])
    if _act(ctx, f"pip install the missing package(s): {' '.join(miss)}", install):
        return [item("pip", "pip", "fixed" if ctx.apply else "would", f"{'installed' if ctx.apply else 'would install'} {len(miss)} missing "
                     f"package(s): {', '.join(miss[:4])}", paths=miss)]
    return [item("pip", "pip", "need", f"pip could not install {', '.join(miss[:3])} ({str(res.get('out') or '')[-80:].strip()})",
                 "python -m pip install -r requirements.txt", miss)]


def _flat_reason(root, now):
    from .autoupdate import files_flat_reason
    return files_flat_reason(root, now)


# ------------------------------------------------------------------------------------------------ 7. the clock
def clock_drift(root: str, now) -> float | None:
    blk = _read_json(os.path.join(root, "logs", "pc_health.json"), {}) or {}
    try:
        if now - float(blk.get("t") or 0) > HEALTH_FRESH_S:
            return None
    except (TypeError, ValueError):
        return None
    for ln in blk.get("lines") or []:
        if isinstance(ln, dict) and ln.get("key") == "clock" and ln.get("value") is not None:
            try:
                return float(ln["value"])
            except (TypeError, ValueError):
                return None
    return None


def fix_clock(ctx) -> list:
    d = clock_drift(ctx.root, ctx.now)
    if d is None or abs(d) <= CLOCK_MAX_S:
        return []
    words = f"the PC clock is {abs(d):.1f} s {'behind' if d > 0 else 'ahead of'} internet time"
    if not ctx.is_windows and ctx.sync_clock is None:
        return [item("clock", "clock", "info", words + " (clock sync is Windows only)")]
    res = {}

    def sync():
        fn = ctx.sync_clock
        if fn is None:
            from .go import sync_clock as fn
        r = fn()
        res.update(r or {})
        if not (r or {}).get("ok"):
            raise RuntimeError(str((r or {}).get("error") or "refused")[:120])
    if _act(ctx, f"sync the clock (w32tm /resync): {words}", sync):
        return [item("clock", "clock", "fixed" if ctx.apply else "would", f"{'synced' if ctx.apply else 'would sync'} the clock ({words})")]
    return [item("clock", "clock", "need", words + f"; Windows did not sync it and the OlympusClock task is not set up: {CLOCK_FIX_SAY}",
                 CLOCK_FIX_SAY[0].upper() + CLOCK_FIX_SAY[1:])]


# ------------------------------------------------------------------------------------------------ 8. the weekly clean + sizes
def _dated_old(name: str, now, days: int) -> bool:
    m = DATED.search(name)
    if not m:
        return False
    s = re.sub(r"[-_]", "", m.group(1))
    try:
        d = dt.datetime.strptime(s, "%Y%m%d").replace(tzinfo=ET)
    except ValueError:
        return False
    return (now - d.timestamp()) > days * 86400


def _pyc_orphan(path: str) -> bool:
    """A __pycache__ file of a .py that no longer exists, or of another Python version (cpython-312 under 3.13)."""
    name = os.path.basename(path)
    parts = name.split(".")
    if len(parts) < 3 or not name.endswith((".pyc", ".pyo")):
        return False
    vtag = parts[-3] if parts[-2].startswith("opt-") and len(parts) >= 4 else parts[-2]
    if vtag != sys.implementation.cache_tag:
        return True
    src = os.path.join(os.path.dirname(os.path.dirname(path)), parts[0] + ".py")
    return not os.path.exists(src)


def clean_plan(ctx) -> list:
    """[(kind, path, bytes)]: what the weekly clean removes. Only the allow-listed kinds below; NEVER() paths are skipped."""
    root, now, out = ctx.root, ctx.now, []

    def add(kind, p):
        rel = _rel(root, p)
        if not rel.startswith("..") and never(rel):
            return
        out.append((kind, p, _size(p)))
    logs = os.path.join(root, "logs")
    if os.path.isdir(logs):
        for d, ds, fs in os.walk(logs):
            rel_d = _rel(root, d)
            ds[:] = [x for x in ds if not never(f"{rel_d}/{x}")]
            for f in fs:
                p = os.path.join(d, f)
                if f.endswith(".gz"):
                    days = AGES["audit_gz"] if f.startswith("ninjatrader_oif") else AGES["gz"]
                    if _age(p, now) > days * 86400:
                        add("old log", p)
                elif f.endswith((".log", ".txt", ".jsonl", ".out", ".err")) and _dated_old(f, now, AGES["dated_log"]) \
                        and _age(p, now) > AGES["dated_log"] * 86400:
                    add("old log", p)
    for kind, pattern, folder in (("code_zip", r"(?i)^OLYMPUS_BACKUP_.*\.zip$", root),
                                  ("backup_zip", r"^le-(backup|pre-restore)-.*\.zip$", os.path.join(root, "backups"))):
        try:
            zs = sorted((os.path.join(folder, n) for n in os.listdir(folder) if re.match(pattern, n)), key=lambda p: -os.path.getmtime(p))
        except OSError:
            zs = []
        for p in zs[KEEP_NEWEST[kind]:]:
            if _age(p, now) > AGES[kind] * 86400:
                add("old zip", p)
                sha = re.sub(r"\.zip$", ".sha256.txt", p)
                if sha != p and os.path.isfile(sha):
                    add("old zip", sha)
    for kind, rel, days in (("reports/tmp", ("reports", "tmp"), AGES["reports_tmp"]), ("run cache", ("research", "runs", "_cache"), AGES["run_cache"])):
        d0 = os.path.join(root, *rel)
        if os.path.isdir(d0):
            for d, _ds, fs in os.walk(d0):
                for f in fs:
                    p = os.path.join(d, f)
                    if _age(p, now) > days * 86400:
                        add(kind, p)
    skip = {".git", "data", "logs", "backups", "node_modules", ".venv", "venv", "env", "site-packages", ".claude"}
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in skip and not x.endswith(".git")]
        if os.path.basename(d) == "__pycache__":
            for f in fs:
                p = os.path.join(d, f)
                if _pyc_orphan(p) and _age(p, now) > 3600:
                    add("__pycache__", p)
    if ctx.nt and os.path.isdir(ctx.nt):
        for sub in ("log", "trace"):
            d = os.path.join(ctx.nt, sub)
            try:
                names = os.listdir(d)
            except OSError:
                continue
            for n in names:
                p = os.path.join(d, n)
                if n.lower().endswith((".txt", ".log")) and os.path.isfile(p) and _age(p, now) > AGES["nt_log"] * 86400:
                    out.append(("NinjaTrader log", p, _size(p)))
    if ctx.temp and os.path.isdir(ctx.temp):
        try:
            names = os.listdir(ctx.temp)
        except OSError:
            names = []
        for n in names:
            p = os.path.join(ctx.temp, n)
            if TEMP_TEST.match(n) and not os.path.islink(p) and _newest(p) < now - AGES["temp"] * 86400:
                out.append(("test leftovers", p, _size(p)))
    return out


def _newest(p) -> float:
    try:
        t = os.lstat(p).st_mtime
    except OSError:
        return time.time()
    if os.path.isdir(p):
        for d, ds, fs in os.walk(p):
            for n in ds + fs:
                try:
                    t = max(t, os.lstat(os.path.join(d, n)).st_mtime)
                except OSError:
                    pass
    return t


def clean(ctx) -> dict:
    """The weekly clean: {"n", "bytes", "kinds": {kind: bytes}, "errors"}; a dry run removes nothing."""
    plan = clean_plan(ctx)
    res = {"n": 0, "bytes": 0, "kinds": {}, "errors": 0, "apply": ctx.apply}
    for kind, p, n in plan:
        if ctx.apply:
            try:
                if os.path.isdir(p) and not os.path.islink(p):
                    shutil.rmtree(p)
                else:
                    os.remove(p)
            except OSError:
                res["errors"] += 1
                continue
        res["n"] += 1
        res["bytes"] += n
        res["kinds"][kind] = res["kinds"].get(kind, 0) + n
    for d in (os.path.join(ctx.root, "reports", "tmp"), os.path.join(ctx.root, "research", "runs", "_cache")):
        if ctx.apply and os.path.isdir(d):              # empty sub-folders left behind
            for dd, ds, fs in sorted(os.walk(d), key=lambda x: -len(x[0])):
                if dd != d and not ds and not fs:
                    try:
                        os.rmdir(dd)
                    except OSError:
                        pass
    return res


SIZE_KEYS = (("logs", ("logs",)), ("data", ("data",)), ("bars", ("data", "nt_bars")), ("ticks", ("data", "ticks")), ("depth", ("data", "depth")),
             ("research", ("research",)),
             ("runs", ("research", "runs")), ("git", (".git",)))


def sizes(ctx, budget_s: float = 4.0) -> dict:
    """GB of what grows in the bot folder (each walk capped at budget_s; '+' = at least)."""
    out = {}
    for key, rel in SIZE_KEYS:
        n, ok = du(os.path.join(ctx.root, *rel), budget_s)
        out[key] = gb(n) if ok else f"{gb(n)}+"
    zips = 0
    for folder, rx in ((ctx.root, r"(?i)\.zip$"), (os.path.join(ctx.root, "backups"), r"(?i)\.zip$")):
        try:
            zips += sum(_size(os.path.join(folder, n)) for n in os.listdir(folder) if re.search(rx, n))
        except OSError:
            pass
    out["zips"] = gb(zips)
    pyc = 0
    skip = {".git", "data", "logs", "backups", "node_modules", ".venv", "venv"}
    t0 = time.time()
    for d, ds, fs in os.walk(ctx.root):
        ds[:] = [x for x in ds if x not in skip and not x.endswith(".git")]
        if os.path.basename(d) == "__pycache__":
            pyc += sum(_size(os.path.join(d, f)) for f in fs)
        if time.time() - t0 > budget_s:
            break
    out["pycache"] = gb(pyc)
    tot, ok = du(ctx.root, budget_s * 3)
    out["bot"] = gb(tot) if ok else f"{gb(tot)}+"
    if ctx.nt and os.path.isdir(ctx.nt):
        n, ok = du(ctx.nt, budget_s)                        # NinjaTrader's own folder, its db (history cache) included: measured, never cleaned
        out["nt"] = gb(n) if ok else f"{gb(n)}+"
    try:
        out["free"] = round(shutil.disk_usage(ctx.root).free / GB, 1)
    except OSError:
        pass
    return out


def free_gb(root) -> float | None:
    try:
        return shutil.disk_usage(root).free / GB
    except OSError:
        return None


def fix_ticks(ctx, state: dict, free, low) -> list:
    """day-pcdisk: the order-flow tick / depth retention (engine/tick_retention.py: ES rows + zstd on days older than 3, old depth, the
    400-day cap, with the disk low the oldest days). Nightly: only outside trading hours and with no trade open; never raises."""
    last = float(state.get("ticks_t") or 0)
    if ctx.now - last < (TICKS_LOW_EVERY_S if low else TICKS_EVERY_S) or in_trading(ctx.now):
        return []
    why = trade_open(ctx)
    if why:
        return [item("disk", "ticks", "info", f"tick retention waits: {why}")]
    from . import tick_retention as TR
    r = TR.run(ctx.root, ctx.now, ctx.nt, apply=ctx.apply, free_gb=free)
    if ctx.apply:
        state["ticks_t"] = int(ctx.now)
        state["ticks_freed"] = round(r["bytes"] / GB, 2)
    if not r["n"]:
        return []
    kinds = ", ".join(f"{k} {v / GB:.2f}" for k, v in sorted(r["kinds"].items(), key=lambda x: -x[1])[:3])
    return [item("disk", "ticks", "fixed" if ctx.apply else "would", f"order-flow tick clean: {'freed' if ctx.apply else 'would free'} "
                 f"{r['bytes'] / GB:.2f} GB in {r['n']} file(s) ({kinds})", freed=r["bytes"])]


def fix_disk(ctx, state: dict, force_clean=False, disk_free=None) -> tuple:
    """(items, clean result or None): the weekly clean when due (outside trading hours), at once when the disk is low."""
    free = free_gb(ctx.root) if disk_free is None else disk_free
    low = free is not None and free < DISK_LOW_GB
    tk = []
    try:
        tk = fix_ticks(ctx, state, free, low)
    except Exception as e:  # noqa: BLE001
        tk = [item("disk", "ticks", "info", f"tick retention failed softly ({e.__class__.__name__}: {str(e)[:80]})")]
    tk_bytes = sum(i["freed"] for i in tk if i["status"] == "fixed")
    if tk_bytes and disk_free is None:
        free = free_gb(ctx.root)
    elif tk_bytes and ctx.apply:
        free = (free or 0) + tk_bytes / GB
    low = free is not None and free < DISK_LOW_GB
    last = float(state.get("clean_t") or 0)
    due = force_clean or (ctx.now - last >= CLEAN_EVERY_S and not in_trading(ctx.now)) or (low and ctx.now - last >= CLEAN_LOW_EVERY_S)
    if not due:
        if low and free < DISK_RED_GB:
            return tk + [item("disk", "disk", "need", f"only {free:.1f} GB free on the bot's drive (the clean ran {((ctx.now - last) / 3600):.0f} h ago)",
                              "double-click tools/bat/CLEAN_STORAGE.bat (dry run first; it also clears Windows' own junk)")], None
        return tk, None
    res = clean(ctx)
    res["sizes"] = sizes(ctx)
    after = free_gb(ctx.root) if disk_free is None else (free + (res["bytes"] / GB if ctx.apply else 0))
    items = list(tk)
    if res["n"]:
        items.append(item("disk", "clean", "fixed" if ctx.apply else "would", f"weekly clean: {'freed' if ctx.apply else 'would free'} "
                          f"{res['bytes'] / GB:.2f} GB in {res['n']} old file(s) ("
                          + ", ".join(f"{k} {v / GB:.2f}" for k, v in sorted(res["kinds"].items(), key=lambda x: -x[1])[:3]) + ")",
                          freed=res["bytes"]))
    if after is not None and after < DISK_RED_GB:
        items.append(item("disk", "disk", "need", f"only {after:.1f} GB free on the bot's drive after the clean",
                          "double-click tools/bat/CLEAN_STORAGE.bat (dry run first; it also clears Windows' own junk)"))
    return items, res


# ------------------------------------------------------------------------------------------------ one run
# ------------------------------------------------------------------------------------------------ auto room (day-autoroom 2026-12-02)
# Owner 2026-12-02: no time for PC steps ("figure it out"). When the disk is low, once a day, outside the trading day (weekdays from
# 17:05 ET, weekends any time) and with every account flat: tools/make_room.py auto runs as a detached, idle-priority child (20-minute
# budget): the self-heal clean + pip / npm / old TEMP, then MOVES what is safe with the bot running (research/runs/_cache, backups, logs
# sub-folders untouched for a day) to the other internal disk behind a junction (copy -> check -> rename -> junction -> delete; any
# error = back), then git gc. Ticks / depth / NinjaTrader's history / hibernation / DISM are listed as "needs a click" (TRADE HOME d).
# The next hourly run reads logs/self_heal/room.json: the "sh" line shows free before -> after + moved; ONE phone line a day when it
# freed / moved 1 GB+, or when under 2 GB stays free and it could not fix (the disk alert, once a day).
ROOM_LOW_GB = 15.0
ROOM_LOW_FRAC = 0.10
ROOM_GOOD = GB                             # 1 GB freed or moved = worth one phone line
ROOM_FILE = "room.json"


def _room_start(ctx, cmd) -> bool:
    if ctx.spawn is not None:
        return bool(ctx.spawn(cmd))
    flags = 0
    if os.name == "nt":                     # IDLE_PRIORITY_CLASS | CREATE_NO_WINDOW | DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        flags = 0x00000040 | 0x08000000 | 0x00000008 | 0x00000200
    subprocess.Popen(cmd, cwd=ctx.root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=flags, close_fds=True, start_new_session=(os.name != "nt"))
    return True


def room_low(ctx, free) -> bool:
    if free is None:
        return False
    try:
        total = ctx.total() if ctx.total else shutil.disk_usage(ctx.root).total
    except Exception:  # noqa: BLE001
        total = 0
    return free < ROOM_LOW_GB or (total > 0 and free * GB < ROOM_LOW_FRAC * total)


def fix_room(ctx, state: dict, free=None) -> list:
    """Collect a finished hands-free run (items + the sh numbers), else start one when due. Never raises (run() wraps it)."""
    from tools import make_room as MR
    items = []
    out = os.path.join(ctx.home, ROOM_FILE)
    r = _read_json(out, None)
    if isinstance(r, dict) and r.get("t_end") and float(r["t_end"]) > float(state.get("room_seen") or 0):
        if ctx.apply:
            state["room_seen"] = int(r["t_end"])
        for t in r.get("tl") or []:                    # links over git-tracked files the child put back (or could not)
            if not (isinstance(t, list) and len(t) >= 3):
                continue
            if t[1]:
                items.append(item("tracked_link", "tracked_link", "fixed", f"put the real {t[0]} back from the other disk", paths=[t[0]]))
                if ctx.apply:
                    state["tl"] = {"t": int(r["t_end"]), "p": t[0]}
            else:
                items.append(item("tracked_link", "tracked_link", "need", f"{t[0]} is a link to another disk and could not be put back: "
                                  f"{str(t[2])[:110]}", "send Claude a photo of TRADE HOME 1 (status); the update may stop until it is back",
                                  paths=[t[0]]))
        kept = []
        for d in r.get("done") or []:                  # what a killed run left, put right: logged; in doubt KEPT = needs you
            if not (isinstance(d, list) and d):
                continue
            if MR.KEPT in str(d[0]):
                kept.append(str(d[0]))
            elif any(w in str(d[0]) for w in ("interrupted", "half copy", "half put-back", "old copy")):
                items.append(item("disk", "room_fix", "fixed", str(d[0])[:160]))
        if kept:
            items.append(item("disk", "room_kept", "need", f"a moved folder's leftover was kept (it may hold the only copy): {kept[0][:120]}"
                              + (f" (+{len(kept) - 1} more)" if len(kept) > 1 else ""),
                              "nothing was deleted; send Claude a photo of TRADE HOME 1 (status)"))
        if r.get("mode") == "repair":
            pass
        elif r.get("ok"):
            b, a, mv = r.get("free_before"), r.get("free_after"), int(r.get("moved") or 0)
            freed = max(0, int(a or 0) - int(b or 0)) if a is not None and b is not None else 0
            clicks = [c for c in r.get("click") or [] if isinstance(c, list) and c and c[1]]
            click_gb = sum(int(c[1] or 0) for c in clicks) / GB
            if ctx.apply:
                state["room"] = {"t": int(r["t_end"]), "b": round((b or 0) / GB, 1), "a": round((a or 0) / GB, 1), "mv": round(mv / GB, 1),
                                 "to": r.get("to"), "ck": round(click_gb, 1)}
            text = (f"auto room: freed {freed / GB:.1f} GB on the bot's drive"
                    + (f", moved {mv / GB:.1f} GB to {r.get('to')}" if mv else "")
                    + (f" (now {a / GB:.1f} GB free)" if a is not None else "")
                    + (f"; {click_gb:.0f} GB more needs a click (TRADE HOME d after 5 PM with the bot stopped)" if click_gb >= 1 else ""))
            it = item("disk", "room", "fixed" if (freed or mv) else "info", text, freed=freed)
            if freed + mv >= ROOM_GOOD:
                it["good"] = (f"PC freed {freed / GB:.1f} GB by itself" + (f" (moved {mv / GB:.1f} GB to {r.get('to')})" if mv else "")
                              + (f". {a / GB:.0f} GB free now." if a is not None else "."))
            items.append(it)
            if a is not None and a / GB < DISK_RED_GB:
                items.append(item("disk", "disk", "need", f"only {a / GB:.1f} GB free after the automatic clean and moves",
                                  "after 5 PM: close NinjaTrader, stop the bot, TRADE HOME d (Make room), then START the bot"))
        else:
            items.append(item("disk", "room", "info", f"auto room did not run: {r.get('why') or 'unknown'}"))
    # start one?
    day = _et(ctx.now).strftime("%Y-%m-%d")
    if state.get("room_day") == day or not room_low(ctx, free):
        return items
    if not MR.auto_window(ctx.now) or not MR.auto_window(ctx.now + MR.AUTO_BUDGET_S + 600):   # it must END before 01:50 ET too
        return items
    if not (ctx.is_windows or ctx.spawn is not None):
        return items
    lock = out + ".lock"
    try:
        if os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 3600:
            return items + [item("disk", "room", "info", "auto room is running")]
    except OSError:
        pass
    why = trade_open(ctx)
    if why:
        return items + [item("disk", "room", "info", f"auto room waits: {why}")]
    if not ctx.apply:
        return items + [item("disk", "room", "would", f"would start auto room ({free:.1f} GB free)")]
    cmd = [sys.executable, "-X", "utf8", os.path.join(ctx.root, "tools", "make_room.py"), "auto", "--bot", ctx.root, "--out", out]
    if ctx.nt:
        cmd += ["--nt", ctx.nt]
    state["room_day"] = day                  # once a day, even when the start fails (no retry storm)
    try:
        ok = _room_start(ctx, cmd)
    except Exception as e:  # noqa: BLE001
        return items + [item("disk", "room", "info", f"auto room could not start ({e.__class__.__name__})")]
    if not ok:
        return items + [item("disk", "room", "info", "auto room could not start")]
    return items + [item("disk", "room", "info", f"auto room started ({free:.1f} GB free): result in the next hourly run")]


def room_may_run(ctx) -> str | None:
    """None when a hands-free MAKE ROOM child may run now, else why not: outside the trading day, ending before 01:50 ET too."""
    from tools import make_room as MR
    if in_trading(ctx.now) or not MR.auto_window(ctx.now) or not MR.auto_window(ctx.now + MR.AUTO_BUDGET_S + 600):
        return "after 17:05 ET (weekdays) or at the weekend"
    return None


def _room_running(ctx) -> bool:
    lock = os.path.join(ctx.home, ROOM_FILE + ".lock")
    try:
        return os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 3600
    except OSError:
        return False


def fix_tracked_links(ctx, state: dict | None = None) -> list:
    """Red team 2026-12-02. (a) a link / junction whose target is gone (the other disk off / BitLocker-locked / unplugged): a NEEDS YOU
    item (the bot cannot write there). (b) a link over git-tracked files (MAKE ROOM before f3c16671 could move research\\runs) or what a
    killed run left (.le_old / .le_back): put right by the idle child (tools/make_room.py auto --mode repair: 20-minute budget, never into
    the trading day, every account flat), at most once an hour; its result comes back through fix_room (the sh line "put ... back")."""
    from tools import make_room as MR
    state = {} if state is None else state
    out = []
    for base, rel, _tgt in MR.dangling(ctx.root, ctx.nt):
        where = "the bot folder" if base == "bot" else "NinjaTrader's folder"
        out.append(item("dangling", "dangling", "need", f"{rel} in {where} points at a disk that is not there (off, unplugged or locked)",
                        "turn the other disk on / unlock it (BitLocker), then restart the PC", paths=[rel]))
    links = MR.find_tracked_links(ctx.root)
    left = MR.leftovers(ctx.root, ctx.nt)
    if not links and not left:
        return out
    what = ", ".join(links + [os.path.basename(p) for p in left])[:120]
    why = room_may_run(ctx)
    if why:
        return out + [item("tracked_link", "tracked_link", "info", f"{what}: put right {why}")]
    busy = trade_open(ctx)
    if busy:
        return out + [item("tracked_link", "tracked_link", "info", f"{what}: put right once flat ({busy})")]
    if _room_running(ctx):
        return out + [item("tracked_link", "tracked_link", "info", f"{what}: the background run is busy")]
    if ctx.now - float(state.get("repair_t") or 0) < 3600:
        return out
    if not (ctx.is_windows or ctx.spawn is not None):
        return out
    if not ctx.apply:
        return out + [item("tracked_link", "tracked_link", "would", f"would put right {what} (in the background)")]
    cmd = [sys.executable, "-X", "utf8", os.path.join(ctx.root, "tools", "make_room.py"), "auto", "--mode", "repair", "--bot", ctx.root,
           "--out", os.path.join(ctx.home, ROOM_FILE)] + (["--nt", ctx.nt] if ctx.nt else [])
    state["repair_t"] = int(ctx.now)
    try:
        ok = _room_start(ctx, cmd)
    except Exception as e:  # noqa: BLE001
        return out + [item("tracked_link", "tracked_link", "info", f"{what}: the background run could not start ({e.__class__.__name__})")]
    return out + [item("tracked_link", "tracked_link", "info", f"{what}: putting right in the background" if ok else f"{what}: could not start")]


def fix_site(ctx) -> list:
    """REPORT ONLY (day-quality 2026-11-20): this week's site faults (tools/site_checks.py): a Kalshi cache name that is not its
    css/js ?v, a worker precaching an older ?v than its pages load, the phone / PC launcher copies drifting apart, and a tracked
    file the PC rewrites that is not on the bot-made list (the next update stops on it). Status info: the fix is Claude's, so
    the owner is never alerted; the PC DOCTOR HEAL line and the log name it. Changes nothing."""
    try:
        sys.path.insert(0, ctx.root)
        from tools import site_checks
    except Exception:  # noqa: BLE001
        return []
    finally:
        sys.path.pop(0)
    c, st = ctx.git("status", "--porcelain", "--untracked-files=no")
    out = []
    for it in site_checks.run(ctx.root, st if c == 0 else None):
        out.append(item("site", f"site_{it['kind']}", "info", it["text"], "send Claude this line", it.get("paths")))
    return out


def fix_ninjascript(ctx) -> list:
    """day-handsfree: the order-flow add-on (ninjatrader/LE_TickRec.cs) copied into NinjaTrader's AddOns when the repo has a new
    build (outside trading hours, flat), and ONE 'press F5 once' line per build when NinjaTrader still runs the old compiled
    code 30 min later (engine/ns_sync.py). Off: LE_NS_SYNC=0. Never touches a file it did not ship."""
    if str(ctx.env.get("LE_NS_SYNC", "1")) == "0" or not ctx.nt:
        return []
    from . import ns_sync
    rows = ns_sync.check(ctx.root, ctx.nt, ctx.now, apply=ctx.apply, flat=lambda: trade_open(ctx) or None)
    st = {"copied": "fixed", "need": "need", "would": "would"}
    return [item("ninjascript", "ninjascript", st[r["status"]], r["text"], r.get("step", ""))
            for r in rows if r.get("status") in st]


def fix_roll(ctx) -> list:
    """day-ops2: the hands-free quarterly roll (engine/roll_auto.py): LE_Feed in shadow mode before the roll, compared with the
    chart, switched over only when equal, back to the chart when it goes silent, one 'Roll done' line. Off: LE_ROLL_AUTO=0."""
    if not ctx.nt:
        return []
    from . import roll_auto
    rows = roll_auto.tick(ctx.root, ctx.nt, ctx.now, flat=lambda: trade_open(ctx) or None, env=ctx.env, apply=ctx.apply)
    return [item("roll", "roll", r["status"], r["text"]) for r in rows if r.get("status") in ("fixed", "would", "need")]


def fix_backup(ctx) -> list:
    """day-ops2: the weekly encrypted backup of the PC's private state (engine/pc_backup.py), outside trading hours."""
    if str(ctx.env.get("LE_PC_BACKUP", "1")) == "0" or not ctx.is_windows and str(ctx.env.get("LE_PC_BACKUP", "")) != "1":
        return []
    from . import pc_backup
    r = pc_backup.weekly(ctx.root, ctx.env, ctx.now, apply=ctx.apply)
    if r is None:
        return []
    if r.get("would"):
        return [item("backup", "backup", "would", "would make the weekly encrypted backup")]
    if not r.get("ok"):
        return [item("backup", "backup", "need", f"weekly backup failed: {r.get('error')}", "python -X utf8 -m engine.pc_backup --now")]
    txt = f"weekly encrypted backup made ({r.get('files')} files)"
    # night 2026-11-27: a backup that WORKED is "fixed", never "need" (the PC's board said "Self-heal could not fix: weekly encrypted
    # backup made"). The recovery code is shown by START (pc_backup.code_line) until the owner confirms he saved it.
    return [item("backup", "backup", "fixed",
                 txt + ("; START shows your recovery code once: save it in your phone's notes" if r.get("first") else ""))]


REMEDIES = (("git_lock", fix_git_locks), ("update", fix_update), ("oif", fix_oif), ("pid", fix_pids), ("server", fix_server),
            ("nt", fix_nt), ("pip", fix_pip), ("clock", fix_clock), ("site", fix_site), ("roll", fix_roll), ("backup", fix_backup),
            ("ninjascript", fix_ninjascript))


def run(ctx, state: dict | None = None, force_clean: bool = False, only=None, disk_free=None) -> dict:
    """Every remedy once (dry run unless ctx.apply). Never raises: a remedy that crashes is one 'info' item."""
    state = {} if state is None else state
    items = []
    busy = None
    if not only or "tracked_link" in only:              # before the update check: a link over tracked files can block the update
        try:
            items += fix_tracked_links(ctx, state)
        except Exception as e:  # noqa: BLE001
            items.append(item("tracked_link", "tracked_link", "info", f"check failed softly ({e.__class__.__name__}: {str(e)[:80]})"))
    for name, fn in REMEDIES:
        if only and name not in only:
            continue
        try:
            if name in GATED:
                if name == "update" and in_trading(ctx.now):
                    continue                              # the update itself waits for 16:00 ET: nothing to clear before it
                if busy is None:
                    busy = trade_open(ctx) or ""
                if busy:
                    items.append(item(name, name, "info", f"not now: {busy} (never touched while a trade may be open)"))
                    continue
            items += (fix_update(ctx, untracked="report") if name == "update" else fn(ctx)) or []
        except Exception as e:  # noqa: BLE001
            items.append(item(name, name, "info", f"check failed softly ({e.__class__.__name__}: {str(e)[:80]})"))
    cl = None
    if not only or "disk" in only:
        try:
            its, cl = fix_disk(ctx, state, force_clean=force_clean, disk_free=disk_free)
            items += its
        except Exception as e:  # noqa: BLE001
            items.append(item("disk", "disk", "info", f"check failed softly ({e.__class__.__name__}: {str(e)[:80]})"))
    if not only or "room" in only:
        try:
            free = free_gb(ctx.root) if disk_free is None else disk_free
            rm = fix_room(ctx, state, free)
            if any(i["status"] == "need" and i["key"] == "disk" for i in rm):     # ONE disk alert: the auto room's, with its click
                items = [i for i in items if not (i["status"] == "need" and i["key"] == "disk")]
            items += rm
        except Exception as e:  # noqa: BLE001
            items.append(item("disk", "room", "info", f"auto room failed softly ({e.__class__.__name__}: {str(e)[:80]})"))
    return {"t": int(ctx.now), "apply": ctx.apply, "items": items, "clean": cl,
            "fixed": [i for i in items if i["status"] == "fixed"], "need": [i for i in items if i["status"] == "need"]}


def tiny(state: dict, now) -> dict:
    """The PC report's ext line "sh" (<= ~300 bytes, public: no folder, no name): ok, fixed this week, needs you, sizes."""
    hist = [h for h in state.get("hist") or [] if isinstance(h, dict) and now - float(h.get("t") or 0) <= 7 * 86400]
    fixed = sum(int(h.get("fixed") or 0) for h in hist)
    need = list(state.get("need") or [])[:4]
    sz = state.get("sizes") or {}
    big = sorted(((k, v) for k, v in sz.items() if k in ("logs", "data", "runs", "zips", "pycache", "research", "nt", "ticks", "depth") and isinstance(v, (int, float))),
                 key=lambda x: -x[1])[:3]
    free = state.get("free")
    words = {"update_blocked": "the update is blocked", "server": "the bot server is down", "disk": "the disk is nearly full",
             "pip": "a package will not install", "clock": "the PC clock is off: " + CLOCK_FIX_SAY, "git_lock": "a git lock is stuck",
             "oif_stuck": "an old order file is stuck", "pid": "a pid file is stuck",
             "nt": "NinjaTrader is closed: open it and log in",
             "tracked_link": "a code folder is a link to another disk",
             "dangling": "a moved folder's disk is missing (turn it on / unlock it)",
             "room_kept": "a moved folder's leftover was kept (nothing deleted)"}
    line = ("Self-heal: " + ("needs you: " + ", ".join(words.get(k, k) for k in need) if need else "all fine") + f" · fixed {fixed} this week"
            + (f" · {free:.0f} GB free" if isinstance(free, (int, float)) and free >= 10 else f" · {free:.1f} GB free" if isinstance(free, (int, float)) else "")
            + (f" · bot folder {sz.get('bot')} GB" if sz.get("bot") is not None else "")
            + (" (" + ", ".join(f"{k} {v:.2f}" for k, v in big) + ")" if big else "")
            + (f" · last clean freed {float(state.get('freed') or 0):.2f} GB" if state.get("clean_t") else ""))
    rm = state.get("room") if isinstance(state.get("room"), dict) and now - float((state.get("room") or {}).get("t") or 0) <= 7 * 86400 else None
    tl = state.get("tl") if isinstance(state.get("tl"), dict) and now - float((state.get("tl") or {}).get("t") or 0) <= 7 * 86400 else None
    if tl:                                                # day-autoroom: a folder MAKE ROOM had moved, put back (research/runs)
        line = line.replace("Self-heal: ", f"Self-heal: put {tl.get('p')} back · ", 1)
    if rm:                                                # day-autoroom: free before -> after + moved, in front (the line is cut at 240)
        line = line.replace("Self-heal: ", f"Self-heal: auto room {rm.get('b')}->{rm.get('a')} GB free"
                            + (f", moved {rm.get('mv')} GB to {rm.get('to')}" if rm.get("mv") else "") + " · ", 1)
    return {"t": int(state.get("t") or now), "ok": not need, "fixed": fixed, "need": need,
            **({"blk": list(state.get("blk") or [])[:3]} if state.get("blk") and "update_blocked" in need else {}),
            **({"pk": state["pk"]} if isinstance(state.get("pk"), dict) else {}),
            "free": (round(free) if free >= 10 else round(free, 1)) if isinstance(free, (int, float)) else None, "bot": sz.get("bot"), "big": [[k, v] for k, v in big],
            "freed": round(float(state.get("freed") or 0) / 1, 2) if state.get("clean_t") else None,
            **({"rm": [rm.get("b"), rm.get("a"), rm.get("mv"), rm.get("to")]} if rm else {}),
            **({"tl": tl.get("p")} if tl else {}), "line": line[:240]}


def read_tiny(root: str = ROOT, now=None) -> dict | None:
    """The ext line from logs/self_heal/tiny.json; None when missing or older than 3 days (the PC report then sends none)."""
    now = time.time() if now is None else now
    d = _read_json(os.path.join(root, LOG_DIR_REL, "tiny.json"), None)
    try:
        return d if isinstance(d, dict) and now - float(d.get("t") or 0) <= 3 * 86400 else None
    except (TypeError, ValueError):
        return None


def _log(ctx, lines):
    try:
        os.makedirs(ctx.home, exist_ok=True)
        with open(os.path.join(ctx.home, f"heal-{_et(ctx.now):%Y%m}.log"), "a", encoding="utf-8") as fh:
            for ln in lines:
                fh.write(f"{_et(ctx.now):%Y-%m-%d %H:%M} ET  {ln}\n")
    except OSError:
        pass


def alert(ctx, it: dict, board=None, push=None) -> dict:
    """ONE board event + one IMPORTANT phone push for a fault it could not fix (the caller dedupes per day)."""
    text = f"Self-heal could not fix: {it['text']}" + (f". Next: {it['step']}" if it.get("step") else "")
    res = {"board": False, "push": False}
    try:
        if board is None:
            from . import board_events
            board = board_events.emit
        res["board"] = bool(board("self_heal", "pc", text[:290], {"fault": it["fault"], "key": it["key"]}))
    except Exception:
        pass
    if it["fault"] == "server":
        return res                                       # the 15-minute report already pushes "bot down": never twice
    m = {"key": f"heal:{it['key']}", "kind": "pc_health", "title": "PC self-heal: needs you", "body": text[:500], "priority": "high",
         "tags": "warning", "t": int(ctx.now)}
    try:                                                 # redteam 2026-11-20: the hourly run also runs at night (16:00-01:50 ET): a
        from . import notify as _nt                      # "needs you" never rings in the owner's quiet hours (23:00-07:00 ET)
        if _nt.quiet(ctx.now):
            m["priority"] = "low"
    except Exception:  # noqa: BLE001
        pass
    try:
        if push is None:
            push = _push
        res["push"] = bool(push(m))
    except Exception:
        pass
    return res


def good_news(ctx, text: str, board=None, push=None) -> dict:
    """One board event + one normal-priority phone line (auto room freed space by itself)."""
    res = {"board": False, "push": False}
    try:
        if board is None:
            from . import board_events
            board = board_events.emit
        res["board"] = bool(board("self_heal", "pc", text[:290], {"fault": "disk", "key": "room_good"}))
    except Exception:
        pass
    m = {"key": "heal:room_good", "kind": "pc_health", "title": "PC freed space by itself", "body": text[:300], "priority": "default",
         "tags": "white_check_mark", "t": int(ctx.now)}
    try:
        from . import notify as _nt
        if _nt.quiet(ctx.now):
            m["priority"] = "low"
    except Exception:  # noqa: BLE001
        pass
    try:
        res["push"] = bool((push or _push)(m))
    except Exception:
        pass
    return res


def _push(m: dict) -> bool:
    """The phone app first (engine/push), else the private ntfy topic (tools/pc_report): the report's own way."""
    try:
        from tools import pc_report as PR
    except Exception:
        return False
    try:
        if PR._app_push(m):
            return True
    except Exception:
        pass
    cfg = PR.load_cfg()
    if not cfg.get("topic") or not cfg.get("on"):
        return False
    title, body = m["title"], m["body"]
    try:                                              # day-onesentence: one sentence here too (engine/msg_style; LE_TG_PRETTY=0 = old words)
        if str(os.environ.get("LE_TG_PRETTY", "1")).strip() != "0":
            from engine import msg_style
            title, body = msg_style.ntfy_parts(*msg_style.lines({"kind": "report", "key": str(m.get("key") or ""),
                                                                 "notify_type": m.get("kind")}, title, body))
    except Exception:
        pass
    ok, _why = PR.ntfy_post(cfg["ntfy"], cfg["topic"], body, title=title, priority=m.get("priority"), tags=m.get("tags"))
    return bool(ok)


def heal(ctx, force_clean: bool = False, board=None, push=None, disk_free=None) -> dict:
    """One full run with state: run(), the log, tiny.json, and the alerts for what it could not fix (once a day per fault)."""
    sp = os.path.join(ctx.home, "state.json")
    state = _read_json(sp, {}) or {}
    res = run(ctx, state, force_clean=force_clean, disk_free=disk_free)
    lines = [f"{'APPLY' if ctx.apply else 'DRY'} {i['status'].upper():5} {i['fault']:8} {i['text']}" for i in res["items"]] or \
        [f"{'APPLY' if ctx.apply else 'DRY'} all fine"]
    if not ctx.apply:
        return res
    _log(ctx, lines)
    sent = dict(state.get("sent") or {})
    for it in res["need"]:
        if ctx.now - float(sent.get(it["key"]) or 0) >= ALERT_EVERY_S:
            res.setdefault("alerts", []).append({"key": it["key"], **alert(ctx, it, board=board, push=push)})
            sent[it["key"]] = int(ctx.now)
    for it in res["items"]:                              # auto room's good news: ONE plain phone line a day (never "needs you")
        if it.get("good") and ctx.now - float(sent.get("room_good") or 0) >= ALERT_EVERY_S:
            res.setdefault("alerts", []).append({"key": "room_good", **good_news(ctx, it["good"], board=board, push=push)})
            sent["room_good"] = int(ctx.now)
    state["sent"] = {k: v for k, v in sent.items() if ctx.now - float(v) < 7 * 86400}
    state["t"] = int(ctx.now)
    state["need"] = [i["key"] for i in res["need"]]
    state["blk"] = [str(x)[:60] for i in res["need"] if i.get("key") == "update_blocked" for x in (i.get("paths") or [])][:3]
    state["last"] = [{k: i[k] for k in ("fault", "status", "text")} for i in res["items"]][:12]
    state["hist"] = ([h for h in state.get("hist") or [] if isinstance(h, dict)] + [{"t": int(ctx.now), "fixed": len(res["fixed"]),
                                                                                         "need": len(res["need"])}])[-KEEP_HIST:]
    if res.get("clean") is not None:
        state["clean_t"] = int(ctx.now)
        state["freed"] = res["clean"]["bytes"] / GB
        state["sizes"] = res["clean"].get("sizes") or state.get("sizes")
    state["pk"] = park_tiny(ctx.root, ctx.now)          # day-zerotouch2: the last auto-park (the feed's sh block)
    f = free_gb(ctx.root) if disk_free is None else disk_free
    state["free"] = round(f, 1) if f is not None else None
    _write_json(sp, state)
    _write_json(os.path.join(ctx.home, "tiny.json"), tiny(state, ctx.now))
    return res


def _lock(d: str, now) -> str | None:
    """One self-heal at a time: the lock file's path, or None while another run holds it (a lock over 30 min old is a crash's)."""
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "run.lock")
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w") as fh:
                fh.write(str(int(now)))
            return p
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(p) <= 1800:
                    return None
                os.remove(p)
            except OSError:
                return None
        except OSError:
            return None
    return None


def maybe_run(say=print, now=None, root: str = ROOT, env=None, ctx=None) -> dict | None:
    """The 15-minute report's hook (tools/pc_report.py main): at most once an hour, Windows only (LE_SELF_HEAL=1 forces it,
    =0 turns it off). Never raises."""
    try:
        env = os.environ if env is None else env
        sw = str(env.get("LE_SELF_HEAL", "")).strip()
        if sw == "0" or (os.name != "nt" and sw != "1" and ctx is None) or (env.get("LE_SELFTEST_CHILD") == "1" and ctx is None):
            return None                                   # off, not the Windows PC, or a PC self-test's child (sealed temp folders)
        now = time.time() if now is None else now
        st = _read_json(os.path.join(root, LOG_DIR_REL, "state.json"), {}) or {}
        if now - float(st.get("t") or 0) < EVERY_S:
            return None
        lk = _lock(os.path.join(root, LOG_DIR_REL), now)
        if lk is None:
            return None                                   # the 15-minute task and the report keeper started one at the same time
        try:
            ctx = ctx or Ctx(root=root, now=now, apply=True, env=env)
            res = heal(ctx)
        finally:
            try:
                os.remove(lk)
            except OSError:
                pass
        if res["fixed"] or res["need"]:
            say(f"  [{'..' if res['need'] else 'OK'}]  self-heal: fixed {len(res['fixed'])}" + (f", needs you: {res['need'][0]['text'][:90]}" if res["need"] else ""))
        return res
    except Exception as e:  # noqa: BLE001
        try:
            say(f"  [..]  self-heal failed softly: {e.__class__.__name__}")
        except Exception:
            pass
        return None


def status(root: str = ROOT, now=None) -> dict:
    now = time.time() if now is None else now
    st = _read_json(os.path.join(root, LOG_DIR_REL, "state.json"), {}) or {}
    return {"ran": int(st["t"]) if st.get("t") else None, "need": st.get("need") or [], "last": st.get("last") or [],
            "tiny": tiny(st, now) if st else None}


def card(res: dict) -> str:
    out = []
    for i in res["items"]:
        tag = {"fixed": "FIXED", "would": "WOULD", "need": "NEEDS YOU", "info": ".."}.get(i["status"], i["status"])
        out.append(f"  [{tag}] {i['fault']:<8} {i['text']}")
        if i["status"] == "need" and i.get("step"):
            out.append(f"           -> {i['step']}")
    if not res["items"]:
        out.append("  [OK] nothing to fix: git, the update, NinjaTrader's order files, pid files, the bot server, packages, clock, disk")
    if not res["apply"] and any(i["status"] == "would" for i in res["items"]):
        out.append("  Dry run: nothing was changed. To fix it now: python -X utf8 -m engine.self_heal --apply")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -X utf8 -m engine.self_heal", description="SELF-HEAL: fix the PC's known faults (dry run first)")
    ap.add_argument("--apply", action="store_true", help="fix now (without it: a dry run that changes nothing)")
    ap.add_argument("--clean", action="store_true", help="the weekly clean now (dry run unless --apply)")
    ap.add_argument("--sizes", action="store_true", help="what grows in the bot folder")
    ap.add_argument("--status", action="store_true", help="the last run")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.status:
        s = status()
        print(json.dumps(s, indent=1) if a.json else (s["tiny"] or {}).get("line") or "self-heal never ran on this PC")
        return 0
    ctx = Ctx(apply=a.apply, say=print)
    if a.sizes:
        s = sizes(ctx)
        print(json.dumps(s, indent=1) if a.json else "  " + " · ".join(f"{k} {v} GB" for k, v in s.items()))
        return 0
    if a.clean:
        ctx.say = SAY_OFF
        r = clean(ctx)
        for kind, n in sorted(r["kinds"].items(), key=lambda x: -x[1]):
            print(f"  {'freed' if a.apply else 'would free'} {n / GB:6.2f} GB  {kind}")
        print(f"  {'freed' if a.apply else 'would free'} {r['bytes'] / GB:.2f} GB in {r['n']} file(s)" + ("" if a.apply else " (dry run: add --apply)"))
        return 0
    res = heal(ctx) if a.apply else run(ctx, _read_json(os.path.join(ctx.home, "state.json"), {}) or {})
    print(json.dumps(res, indent=1, default=str) if a.json else card(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
