r"""ARGUS v1: the PC's health watch (night-argus 2026-12-10). Owner guide: docs/ARGUS.md.

night-1215 (ARGUS v2): this file moved from engine/argus.py into the package unchanged in behaviour (its state-change log is now
logs/argus/transitions.jsonl). v2 lives beside it: beats.py (one heartbeat per subsystem), machine.py (10 states + policy),
incidents.py (the shared incident schema, logs/argus/incidents.jsonl), watchdog.py (the independent process), gates.py (gates).

Why (2026-12-09): NinjaTrader closed at ~20:10 ET and the bots were blind for 2 hours; ~5 five-minute FEED STALE gaps a day;
the bot server froze on 12-08 (engine/deadman.py landed for that). Until now the PC report had one light per problem
(bot down / NinjaTrader closed / FEED STALE). ARGUS keeps SEPARATE signals and folds them into ONE state with a cause.

OBSERVE AND REPORT FIRST. ARGUS never starts, stops, arms or routes the bot, never sends an order, never kills or restarts a
running NinjaTrader, never blocks protective-order management. Its only action is OFF by default (below).

Signals (each with its own age, measured from the PC's own files, independent of the strategy process):
  nt   NinjaTrader.exe process: 1 up, 0 gone, None unknown (tasklist; not Windows = None)
  b1   seconds since the last completed 1-minute bar closed (NinjaTrader's le_feed\<root>_1m.csv, time = bar OPEN; since the
       session (re)open when no bar came after it). Fallback: the bot heartbeat's own last_1m_t
  b5   the same for the 5-minute bar
  ac   age of the newest le_feed\accounts.csv row (LE_BarFeed / LE_Feed write it once a minute: the last account update)
  cn   NinjaTrader's own connection files (outgoing\<connection>.txt CONNECTED / DISCONNECTED): 1 one connected, 0 none, None unknown
  hb   age of the Python bot server's own heartbeat (logs/pc_hb/heartbeat.json)
  dk   free GB on the bot's drive        ck   clock drift in seconds (logs/pc_health.json, the bot's clock probe)
The deployed commit is NOT repeated here: engine/pc_checklist.version already posts it (ck.up: v = running sha7, p = a pending
update). ARGUS writes it into each incident line only (version()).

States: HEALTHY, DEGRADED, DATA_STALE, ORDER_CONNECTION_LOST, RECOVERY_PENDING, RECOVERING, RECONCILING, TRADING_BLOCKED,
HUMAN_ACTION_REQUIRED, each with a cause class: data | frozen | nt | order_conn | python | bot | storage | clock.
FROZEN FEED (cause "frozen", lead 2026-12-10 after Dec 9 20:43-22:35 ET: the price stood at 26796.5 after NinjaTrader reconnected,
only a restart fixed it): NinjaTrader runs, its connection file says CONNECTED, and no new 1-minute bar for > 5 min (FROZEN_S, any
open session kind) -> DATA_STALE, after 10 min HUMAN_ACTION_REQUIRED. ARGUS never closes NinjaTrader: the recovery check NAMES it
(flag on or off): "SAFE to restart NinjaTrader by hand now" when every account is proven flat (incident would_restart_nt), else
"do NOT restart NinjaTrader yet: <why>".
Session aware (ET, DST safe via zoneinfo): the 17:00-18:00 break, the weekend (Fri 17:00 -> Sun 18:00) and CME holidays
(engine/cme_calendar.halted) never count as stale; a reopen counts from 18:00 ET; the bar thresholds follow the hour:
  liquid  weekdays 08:00-16:15 ET   warn > 90 s,  stale > 180 s since the last 1m bar closed
  london  weekdays 03:00-08:00 ET   warn > 150 s, stale > 300 s
  quiet   every other open hour      warn > 300 s, stale > 600 s (overnight NQ / MNQ can print a minute without a trade)
The outage path: DATA_STALE -> (10 min) RECOVERY_PENDING -> [the action, if allowed] RECOVERING -> data back -> RECONCILING
(until the bot's own heartbeat confirms fresh bars, max 15 min) -> HEALTHY. No automatic path (auto-recovery off, NinjaTrader
running but sending no bars, accounts not proven flat) -> HUMAN_ACTION_REQUIRED after 20 min. NinjaTrader gone or its connection
DISCONNECTED while an account shows an open position -> HUMAN_ACTION_REQUIRED at once (the protection cannot be confirmed here).

The only action (OFF by default; on: data/argus.json {"recover": true} via `python -m engine.argus --recover on`, or
LE_ARGUS_RECOVER=1): NinjaTrader.exe is OPENED (never restarted, never killed) when ALL of these hold:
  the market is open, the state is RECOVERY_PENDING with cause nt (the NinjaTrader process is gone and bars are stale >= 10 min),
  the bot is meant to run (data/autostart.json, no supervisor.stop, not stopped on purpose: engine/deadman.stopped_on_purpose),
  Windows and NinjaTrader.exe exists, the restart budget holds (2 opens an hour, ARGUS's own + self-heal's, 4 a day),
  and EVERY account is proven flat with no working order: the bot's own files + NinjaTrader's position files
  (engine/deadman.flat_reason), NinjaTrader's order files in outgoing\ (none WORKING / ACCEPTED / ... / PARTFILLED, every file
  read), and NinjaTrader's last account snapshot (accounts.csv, written within 5 min of the last minute ARGUS saw NinjaTrader
  running, at most 6 h ago, every account's unrealized P&L exactly 0, Sim accounts included). Anything unknown = no action.
  It runs only from the 15-minute report task (tools/pc_report.main, never the bot server's 60-s keeper tick: that child lives in
  the server's process tree). With the flag off the same check runs as a shadow: "would open NinjaTrader" goes to the incident log.
  Rollback: `python -m engine.argus --recover off` (or delete data/argus.json); LE_ARGUS=0 turns ARGUS off entirely.

Files (gitignored, logs/argus/): state.json (the current state + today's counts), transitions.jsonl (every state change and every
recovery decision, capped; was incidents.jsonl until 2026-12-15, which now holds the shared incident schema: engine/argus/incidents.py). The status post carries tiny(): reporter.ag in tools/pc_report.py's core post (~150 bytes).

  python -X utf8 -m engine.argus                  the state now (reads, writes nothing)
  python -X utf8 -m engine.argus --incidents 20   the last incidents
  python -X utf8 -m engine.argus --recover on|off the auto-recovery switch (default off)
Tests: tests/test_argus.py (pure functions, temp folders, fake processes; never the real NinjaTrader).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # engine/argus/__init__.py -> the repo

HEALTHY, DEGRADED, DATA_STALE = "HEALTHY", "DEGRADED", "DATA_STALE"
ORDER_LOST, PENDING, RECOVERING = "ORDER_CONNECTION_LOST", "RECOVERY_PENDING", "RECOVERING"
RECONCILING, BLOCKED, HUMAN = "RECONCILING", "TRADING_BLOCKED", "HUMAN_ACTION_REQUIRED"
STATES = (HEALTHY, DEGRADED, DATA_STALE, ORDER_LOST, PENDING, RECOVERING, RECONCILING, BLOCKED, HUMAN)
CAUSES = ("data", "frozen", "nt", "order_conn", "python", "bot", "storage", "clock")
OUTAGE = (DATA_STALE, PENDING, RECOVERING)            # the data-outage family ("time in DATA_STALE today" counts all three)
FINE = (HEALTHY, RECONCILING)
SIG_ORDER = ("nt", "b1", "b5", "ac", "cn", "hb", "dk", "ck")   # tiny()["g"]: the signals in this order

# bar thresholds: (warn, stale) seconds since the last completed bar closed, per session kind
BAR_LIMITS = {"liquid": (90, 180), "london": (150, 300), "quiet": (300, 600)}
FROZEN_S = 300                   # NinjaTrader runs, its connection file says CONNECTED, and no new 1m bar this long = a FROZEN feed
                                 # (lead 2026-12-10: Dec 9 20:43-22:35 ET the price stood at 26796.5 after NinjaTrader reconnected;
                                 # only a NinjaTrader restart fixed it). Its own cause "frozen", in every open session kind.
RECOVER_AFTER_S = 600            # DATA_STALE this long -> RECOVERY_PENDING (owner brief: "DATA_STALE > 10 min")
HUMAN_AFTER_S = 1200             # an outage with no automatic path this long -> HUMAN_ACTION_REQUIRED
PENDING_MAX_S = 2700             # a recovery that should have run by now (the 15-min task is late / off) -> HUMAN
RECOVER_WAIT_S = 600             # after opening NinjaTrader: RECOVERING this long (start, log-in, connect, chart) before a retry
RECONCILE_MAX_S = 900            # data back: the bot's own heartbeat must confirm fresh bars within this long, else DEGRADED
ORDER_HUMAN_S = 1200             # ORDER_CONNECTION_LOST this long -> HUMAN_ACTION_REQUIRED
BUDGET_HOUR, BUDGET_DAY = 2, 4   # NinjaTrader opens (ARGUS + engine/self_heal.fix_nt) an hour / an ET day
SNAP_SLACK_S = 300               # the account snapshot must be this close to the last minute NinjaTrader was seen running
SNAP_MAX_S = 6 * 3600            # ... and NinjaTrader seen running at most this long ago
MAX_GAP_S = 1200                 # a gap between two looks longer than this (PC asleep, task off) is not counted as outage time
ACCT_STALE_S = 300               # accounts.csv older than this while bars are fresh = account updates stopped (DEGRADED)
ACCT_EVER_S = 86400              # ... only when the file was written in the last day (the writer may be off on purpose)
DISK_LOW_GB, DISK_RED_GB = 10.0, 2.0
CLOCK_MAX_S = 2.0
HB_LATE_GRACE_S = 90
INC_KEEP = 2000                  # incidents.jsonl: trimmed to the newest INC_KEEP // 2 lines past this
SCAN_MAX_FILES, SCAN_MAX_S = 5000, 4.0
LIVE_ORDER_STATES = {"INITIALIZED", "SUBMITTED", "ACCEPTED", "TRIGGERPENDING", "WORKING", "CHANGEPENDING", "CHANGESUBMITTED",
                     "CANCELPENDING", "CANCELSUBMITTED", "PENDINGSUBMIT", "PENDINGCHANGE", "PENDINGCANCEL", "PARTFILLED"}
STATE_REL = os.path.join("logs", "argus", "state.json")
INC_REL = os.path.join("logs", "argus", "transitions.jsonl")   # night-1215 ARGUS v2: v1's state changes; incidents.jsonl = the shared schema (engine/argus/incidents.py)
AUDIT_REL = os.path.join("logs", "argus", "win_audit.json")
SWITCH_REL = os.path.join("data", "argus.json")
SH_NT_REL = os.path.join("data", "self_heal_nt.json")
AUDIT_FRESH_S = 8 * 86400


# ------------------------------------------------------------------------------------------------ small helpers
def _et(t) -> dt.datetime:
    return dt.datetime.fromtimestamp(float(t), ET)


def _hm(t) -> str:
    return _et(t).strftime("%H:%M")


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _int(x):
    v = _num(x)
    return None if v is None else int(round(v))


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _write_json(path, obj) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, separators=(",", ":"), default=str)
    from ..fsutil import replace as _fs_replace   # retried: Windows / OneDrive lock the target a moment
    _fs_replace(tmp, path)


def enabled(env=None) -> bool:
    e = os.environ if env is None else env
    return str(e.get("LE_ARGUS", "")).strip().lower() not in ("0", "off", "false", "no")


def day_of(t) -> str:
    """The trading day a time belongs to (ET date of t + 6 h: 18:00 ET starts the next day's session)."""
    return (_et(t) + dt.timedelta(hours=6)).date().isoformat()


# ------------------------------------------------------------------------------------------------ the session clock
def _halted(now) -> bool:
    try:
        from ..cme_calendar import halted
        return bool(halted(float(now)))
    except Exception:  # noqa: BLE001
        return False


def session(now) -> dict:
    """{"open", "kind": liquid | london | quiet | break | weekend | holiday, "open_t": the last (re)open (18:00 ET), "warn",
    "stale"}. Every CME equity closure (the daily break, the weekend, a holiday or an early halt) ends at 18:00 ET."""
    e = _et(now)
    wd, m = e.weekday(), e.hour * 60 + e.minute
    if wd == 5 or (wd == 6 and m < 1080) or (wd == 4 and m >= 1020):
        return {"open": False, "kind": "weekend"}
    if 1020 <= m < 1080:
        return {"open": False, "kind": "break"}
    if _halted(now):
        return {"open": False, "kind": "holiday"}
    d = e.date() if m >= 1080 else e.date() - dt.timedelta(days=1)
    open_t = int(dt.datetime(d.year, d.month, d.day, 18, 0, tzinfo=ET).timestamp())
    kind = "liquid" if wd < 5 and 480 <= m < 975 else "london" if wd < 5 and 180 <= m < 480 else "quiet"
    w, s = BAR_LIMITS[kind]
    return {"open": True, "kind": kind, "open_t": open_t, "warn": w, "stale": s}


def bar_age(last_open_t, tf_s: int, now, open_t=None):
    """Seconds since the last completed bar (time = its OPEN) closed; counted from the session (re)open when that is later
    (a reopen after the break is not stale for the first minutes). None = no bar known."""
    t = _num(last_open_t)
    if t is None:
        return None
    ref = t + tf_s
    if open_t and open_t > ref:
        ref = open_t
    return max(0, int(now - ref))


# ------------------------------------------------------------------------------------------------ readers (never raise)
def version(root: str = ROOT) -> str | None:
    """The running commit (sha7) for the incident log + the CLI: engine/pc_checklist.version, the one that already rides the
    status post (ck.up.v, with its pending-update flag). Not repeated in ARGUS's status block. None if unknown; never raises."""
    try:
        from ..pc_checklist import version as _v
        return _v(root).get("v")
    except Exception:  # noqa: BLE001
        return None


def nt_folder(env=None):
    try:
        from ..self_heal import nt_folder as _f
        return _f(env)
    except Exception:  # noqa: BLE001
        return None


def read_accounts(folder) -> tuple:
    """(rows {name: {"t", "unrealized", ...}} of le_feed\\accounts.csv, file mtime) or ({}, None). Never raises."""
    if not folder:
        return {}, None
    p = os.path.join(folder, "le_feed", "accounts.csv")
    try:
        mt = os.path.getmtime(p)
        with open(p, encoding="utf-8", errors="replace") as fh:
            text = fh.read(256 * 1024)
    except OSError:
        return {}, None
    try:
        from ..broker_balance import parse
        return parse(text), mt
    except Exception:  # noqa: BLE001
        return {}, mt


def latest_rows(rows: dict, slack: int = 120) -> list:
    """The rows of the newest accounts.csv write (an account no longer in NinjaTrader keeps no fresh row)."""
    ts = [_num(_d(r).get("t")) for r in (rows or {}).values()]
    ts = [t for t in ts if t is not None]
    if not ts:
        return []
    top = max(ts)
    return [r for r in rows.values() if (_num(_d(r).get("t")) or 0) >= top - slack]


_ORDER_NAME = re.compile(r"^(LE.*|[0-9a-f]{32}|\d+)$", re.I)


def connections(folder) -> dict | None:
    """NinjaTrader's own word on its connections: {"up": n CONNECTED, "down": n DISCONNECTED} from outgoing\\<name>.txt, or None
    (no folder / no connection file). Order files (the bot's LE..., NinjaTrader's hex / numeric ids) and position files are skipped
    without opening them; only small files are read. Never raises."""
    if not folder:
        return None
    og = os.path.join(folder, "outgoing")
    up = down = 0
    try:
        t0 = time.monotonic()
        for e in os.scandir(og):
            n = e.name
            if not n.lower().endswith(".txt") or "_position" in n.lower() or _ORDER_NAME.match(n[:-4]):
                continue
            if time.monotonic() - t0 > SCAN_MAX_S:
                break
            try:
                if e.stat().st_size > 40:
                    continue
                with open(e.path, encoding="utf-8", errors="replace") as fh:
                    v = fh.read(64).replace("﻿", "").strip().upper()
            except OSError:
                continue
            if v == "CONNECTED":
                up += 1
            elif v == "DISCONNECTED":
                down += 1
    except OSError:
        return None
    return {"up": up, "down": down} if (up or down) else None


def working_orders(folder) -> int | None:
    """How many of NinjaTrader's order files (outgoing\\*.txt, every one, not the position / connection files) say the order is
    still live (WORKING, ACCEPTED, ... PARTFILLED). None = cannot tell (no folder, too many files, too slow, unreadable)."""
    if not folder:
        return None
    og = os.path.join(folder, "outgoing")
    if not os.path.isdir(og):
        return None
    n = seen = 0
    t0 = time.monotonic()
    try:
        for e in os.scandir(og):
            nm = e.name.lower()
            if not nm.endswith(".txt") or "_position" in nm:
                continue
            seen += 1
            if seen > SCAN_MAX_FILES or time.monotonic() - t0 > SCAN_MAX_S:
                return None
            try:
                with open(e.path, encoding="utf-8", errors="replace") as fh:
                    raw = fh.read(512)
            except OSError:
                return None
            lines = [x.strip() for x in raw.replace("﻿", "").splitlines() if x.strip()]
            if not lines:
                continue
            st = re.sub(r"[\s_]", "", lines[-1].split(";")[0]).upper()
            if st in LIVE_ORDER_STATES:
                n += 1
    except OSError:
        return None
    return n


def positions_open(folder, rows: dict, now) -> str | None:
    """'open' | 'flat' | None (unknown) from NinjaTrader's own files: a LONG / SHORT position file (at most 4 days old:
    engine/deadman.NT_POS_FRESH_S) or a row of the newest accounts.csv write with unrealized P&L not 0 = open."""
    known = False
    try:
        from ..deadman import nt_open
        if nt_open(folder, now):
            return "open"
        if folder and os.path.isdir(os.path.join(folder, "outgoing")):
            known = any(n.lower().endswith("_position.txt") for n in os.listdir(os.path.join(folder, "outgoing")))
    except Exception:  # noqa: BLE001
        pass
    for r in latest_rows(rows):
        u = _num(_d(r).get("unrealized"))
        if u is None:
            continue
        known = True
        if abs(u) >= 0.005:
            return "open"
    return "flat" if known else None


def nt_process(env=None):
    """NinjaTrader.exe runs: True / False on Windows (tasklist), None elsewhere or unknown. LE_PR_T_NT=1|0 for tests (the
    same switch as tools/pc_report.nt_running)."""
    e = os.environ if env is None else env
    if e.get("LE_PR_T_NT") in ("0", "1"):
        return e["LE_PR_T_NT"] == "1"
    if os.name != "nt":
        return None
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq NinjaTrader.exe", "/NH"], capture_output=True, text=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return tasklist_says(r.returncode, r.stdout)
    except Exception:  # noqa: BLE001
        return None


def tasklist_says(rc, out):
    """tasklist's answer -> True (NinjaTrader.exe listed) / False (exit 0, not listed) / None. Red team 2026-12-10: a FAILED tasklist
    ("ERROR: ...", exit 1) is unknown, never "NinjaTrader is gone": the recovery gate opens NinjaTrader only on a proven False."""
    if "ninjatrader.exe" in str(out or "").lower():
        return True
    return False if rc == 0 else None


def disk_free_gb(root: str = ROOT):
    try:
        return round(shutil.disk_usage(root).free / 1024 ** 3, 1)
    except OSError:
        return None


def clock_drift(root: str, now):
    try:
        from ..self_heal import clock_drift as _cd
        v = _cd(root, now)
        return None if v is None else round(float(v), 1)
    except Exception:  # noqa: BLE001
        return None


def should_run(root: str = ROOT) -> bool:
    """The bot is meant to run: data/autostart.json is there and logs/supervisor.stop is not (engine/deadman's first test)."""
    return os.path.isfile(os.path.join(root, "data", "autostart.json")) and not os.path.exists(os.path.join(root, "logs", "supervisor.stop"))


def audit_line(root: str, now) -> str | None:
    """The Windows audit's short line (tools/win_audit.py -> logs/argus/win_audit.json, at most 8 days old): "ok" or the keys of
    what needs a look ("sleep,nic"), <= 40 chars. None = no recent audit."""
    a = _read_json(os.path.join(root, AUDIT_REL), None)
    if not isinstance(a, dict) or not _num(a.get("t")) or now - float(a["t"]) > AUDIT_FRESH_S:
        return None
    bad = [str(f.get("key"))[:12] for f in a.get("findings") or [] if isinstance(f, dict) and f.get("level") in ("warn", "bad")]
    return (",".join(bad)[:40] or "ok") if isinstance(a.get("findings"), list) else None


def recover_flag(root: str = ROOT, env=None) -> bool:
    """The auto-recovery switch, OFF by default: LE_ARGUS_RECOVER=1|0 wins, else data/argus.json {"recover": true}."""
    e = os.environ if env is None else env
    sw = str(e.get("LE_ARGUS_RECOVER", "")).strip().lower()
    if sw in ("1", "on", "true", "yes"):
        return True
    if sw in ("0", "off", "false", "no"):
        return False
    return bool(_d(_read_json(os.path.join(root, SWITCH_REL), {})).get("recover") is True)


# ------------------------------------------------------------------------------------------------ observe (from the report's look)
def observe(root: str, snap: dict, now, env=None, folder=...) -> dict:
    """Everything ARGUS reads this look, as plain values (step / condition / gate are pure on it). snap = tools/pc_report.gather's
    look (nt, hb, hb_age, server, server_hb, entry_hours, ag_bars). folder: NinjaTrader 8's folder (... = the real one; "" or None
    = none, a test's own root). Never raises."""
    snap = _d(snap)
    now = int(now)
    if folder is ...:
        f0 = snap.get("nt_folder", ...)
        folder = nt_folder(env) if f0 in (..., None) else f0
    hb = _d(snap.get("hb"))
    feed = _d(_d(hb.get("health")).get("feed"))
    bars = _d(snap.get("ag_bars"))
    rows, ac_mt = read_accounts(folder)
    lr = latest_rows(rows)
    ac_t = max((_num(r.get("t")) or 0 for r in lr), default=None) or None
    obs = {"t": now, "nt": snap.get("nt") if snap.get("nt") in (True, False) else None,
           "b1": _num(bars.get("m1")), "b5": _num(bars.get("m5")), "bsrc": bars.get("src"), "px": _num(bars.get("px")),
           "hb_b1": _num(feed.get("last_1m_t")), "hb_b5": _num(feed.get("last_5m_t")),
           "ac": ac_t, "ac_mt": ac_mt, "cn": connections(folder),
           "hb_t": _num(hb.get("t")), "hb_age": _num(snap.get("hb_age")), "hb_every": _num(hb.get("every_s")) or 300,
           "hb_run": hb.get("running") if isinstance(hb.get("running"), bool) else None,
           "hb_stale": bool(feed.get("stale")) if feed else None,
           "srv": bool(snap.get("server") or snap.get("server_hb")),
           "disk": disk_free_gb(root), "clock": clock_drift(root, now),
           "run": should_run(root), "entry": bool(snap.get("entry_hours")),
           "pos": positions_open(folder, rows, now), "audit": audit_line(root, now)}
    return obs


# ------------------------------------------------------------------------------------------------ pure: signals, condition, step
def _bars(obs: dict, sess: dict, now):
    """(1m age, 5m age, source) from NinjaTrader's files, else the bot heartbeat's own bar times."""
    ot = sess.get("open_t") if sess.get("open") else None
    b1, b5, src = obs.get("b1"), obs.get("b5"), "nt"
    hb_age = _num(obs.get("hb_age"))
    if b1 is None and b5 is None and hb_age is not None and hb_age <= 2 * (_num(obs.get("hb_every")) or 300) + HB_LATE_GRACE_S:
        b1, b5, src = obs.get("hb_b1"), obs.get("hb_b5"), "hb"      # only a FRESH heartbeat speaks for the bars
    a1, a5 = bar_age(b1, 60, now, ot), bar_age(b5, 300, now, ot)
    return a1, a5, (src if (a1 is not None or a5 is not None) else None)


def signals(obs: dict, now, sess: dict | None = None) -> dict:
    """{nt, b1, b5, ac, cn, hb, dk, ck}: each signal's value / age (seconds), None = unknown."""
    sess = sess or session(now)
    a1, a5, _src = _bars(obs, sess, now)
    cn = obs.get("cn")
    return {"nt": None if obs.get("nt") is None else int(bool(obs["nt"])), "b1": a1, "b5": a5,
            "ac": None if obs.get("ac") is None else max(0, int(now - obs["ac"])),
            "cn": None if not isinstance(cn, dict) else int(cn.get("up", 0) > 0),
            "hb": None if obs.get("hb_age") is None else max(0, int(obs["hb_age"])),
            "dk": obs.get("disk"), "ck": obs.get("clock")}


def condition(obs: dict, now, sess: dict | None = None) -> tuple:
    """(kind, cause, why) of this look alone: kind ok | degraded | blocked | order_lost | stale | unsafe. Pure."""
    sess = sess or session(now)
    sig = signals(obs, now, sess)
    a1, a5, src = _bars(obs, sess, now)
    age = a1 if a1 is not None else (None if a5 is None else max(0, a5 - 240))
    nt_gone = obs.get("nt") is False
    lost = obs.get("nt") is not False and sig["cn"] == 0
    if sess.get("open"):
        if (nt_gone or lost) and obs.get("pos") == "open":
            return ("unsafe", "nt" if nt_gone else "order_conn",
                    ("NinjaTrader is closed" if nt_gone else "NinjaTrader says DISCONNECTED") + " while an account shows an open "
                    "position: its stop / target cannot be confirmed from here. Check NinjaTrader / the broker now")
        if nt_gone:
            return ("stale", "nt", "NinjaTrader is closed: no bars, no order updates")
        if obs.get("nt") is True and sig["cn"] == 1 and src == "nt" and age is not None and age > FROZEN_S:   # NinjaTrader's own bar file
            px = _num(obs.get("px"))
            return ("stale", "frozen", f"FROZEN FEED: NinjaTrader is connected but no new 1-minute bar for {age // 60} min {age % 60} s"
                    + (f" (price stuck at {px:g})" if px is not None else "") + ". On Dec 9 only a NinjaTrader restart fixed this")
        if age is not None and age > sess["stale"]:
            return ("stale", "data", f"no new 1-minute bar for {age // 60} min {age % 60} s"
                                     + (" (NinjaTrader runs)" if obs.get("nt") else ""))
        if lost:
            return ("order_lost", "order_conn", "NinjaTrader's connection file says DISCONNECTED (orders and account updates)")
        if obs.get("run") and obs.get("entry"):
            if not obs.get("srv"):
                return ("blocked", "python", "the bot server does not answer (the dead-man restarts it when every account is flat)")
            if obs.get("hb_run") is False:
                return ("blocked", "bot", "the bot server runs but the bot is stopped in entry hours")
    deg = []
    if sess.get("open"):
        if age is not None and age > sess["warn"]:
            deg.append(("data", f"1-minute bars late ({age} s)"))
        if age is None and obs.get("nt"):
            deg.append(("data", "no bar file to read (LE_BarFeed / LE_Feed)"))
        ac_mt = _num(obs.get("ac_mt"))
        if (obs.get("nt") and age is not None and age <= sess["warn"] and sig["ac"] is not None and sig["ac"] > ACCT_STALE_S
                and ac_mt is not None and now - ac_mt <= ACCT_EVER_S):
            deg.append(("order_conn", f"account updates stopped {sig['ac'] // 60} min ago (accounts.csv) while bars are fresh"))
        if obs.get("srv") and sig["hb"] is not None and obs.get("run") and sig["hb"] > 2 * int(obs.get("hb_every") or 300) + HB_LATE_GRACE_S:
            deg.append(("python", f"the bot's heartbeat is {sig['hb'] // 60} min old"))
    elif sess.get("kind") == "break" and nt_gone and obs.get("run"):
        deg.append(("nt", "NinjaTrader is closed (the market reopens at 18:00 ET)"))
    dk = _num(obs.get("disk"))
    if dk is not None and dk < DISK_LOW_GB:
        deg.append(("storage", f"{dk:.1f} GB free on the bot's drive" + (" (critical)" if dk < DISK_RED_GB else "")))
    ck = _num(obs.get("clock"))
    if ck is not None and abs(ck) > CLOCK_MAX_S:
        deg.append(("clock", f"the PC clock is {abs(ck):.1f} s off"))
    if deg:
        return ("degraded", deg[0][0], "; ".join(w for _c, w in deg)[:200])
    return ("ok", None, "")


def _acts_in(acts, now, span: int) -> int:
    return sum(1 for a in acts or [] if _num(a) is not None and 0 <= now - float(a) < span)


def step(prev: dict | None, obs: dict, now, flag: bool = False, sess: dict | None = None, ext_opens=()) -> tuple:
    """(new record, [incident events]) from the last record + this look. Pure. ext_opens: other NinjaTrader opens to count in the
    restart budget (engine/self_heal.fix_nt's, data/self_heal_nt.json)."""
    now = int(now)
    sess = sess or session(now)
    p = _d(prev)
    st0 = p.get("state") if p.get("state") in STATES else HEALTHY
    kind, cause, why = condition(obs, now, sess)
    rec = {k: p.get(k) for k in ("out_t", "back_t", "acts", "rec_t", "nt_seen", "hold", "would_t", "since")}
    rec["acts"] = [int(a) for a in (p.get("acts") or []) if _num(a) is not None and now - float(a) < 2 * 86400][-20:]
    d = _d(p.get("day"))
    if d.get("d") != day_of(now):
        d = {"d": day_of(now), "ds": 0, "n": 0, "cz": {}}
    d = {"d": d["d"], "ds": int(_num(d.get("ds")) or 0), "n": int(_num(d.get("n")) or 0), "cz": dict(_d(d.get("cz")))}
    last_t = _num(p.get("last_t"))
    if (st0 in OUTAGE or (st0 == HUMAN and p.get("out_t"))) and last_t is not None and 0 < now - last_t <= MAX_GAP_S:
        d["ds"] += int(now - last_t)
    if obs.get("nt") is True:
        rec["nt_seen"] = now
    out_t = _num(p.get("out_t"))
    budget_h = _acts_in(rec["acts"] + list(ext_opens or []), now, 3600)
    budget_d = sum(1 for a in rec["acts"] + list(ext_opens or []) if _num(a) is not None and day_of(float(a)) == day_of(now))
    new, ncause, nwhy = HEALTHY, cause, why
    if kind in ("stale", "unsafe"):
        out_t = out_t if out_t is not None else now
        dur = now - out_t
        rec_t = _num(rec.get("rec_t"))
        if kind == "unsafe":
            new = HUMAN
        elif not obs.get("run"):
            new, nwhy = DATA_STALE, why + " (the bot is off: nothing is done)"
        elif rec_t is not None and rec_t >= out_t and now - rec_t < RECOVER_WAIT_S:
            new, nwhy = RECOVERING, f"NinjaTrader opened at {_hm(rec_t)} ET, waiting for its bars ({why})"
        elif dur < RECOVER_AFTER_S:
            new = DATA_STALE
        elif cause == "frozen":                          # no automatic path: ARGUS never closes a running NinjaTrader
            new, nwhy = HUMAN, why + ": " + (rec.get("hold") or "restart NinjaTrader by hand (File > Exit, open it again) once "
                                                                "every account is flat")
        elif cause == "nt" and (budget_h >= BUDGET_HOUR or budget_d >= BUDGET_DAY):
            new, nwhy = HUMAN, (f"NinjaTrader was opened {budget_h} times in the last hour" if budget_h >= BUDGET_HOUR else
                                f"NinjaTrader was opened {budget_d} times today") + ": restart budget used. Open it and log in by hand"
        elif cause == "nt" and flag and not rec.get("hold") and dur < PENDING_MAX_S:
            new, nwhy = PENDING, why + ": ARGUS opens NinjaTrader at the next 15-minute check (every account flat)"
        elif dur >= HUMAN_AFTER_S:
            new = HUMAN
            nwhy = why + (f": {rec['hold']}" if rec.get("hold") else
                          ": NinjaTrader runs but sends no bars. Check its connection / log-in and the LE_BarFeed chart"
                          if cause == "data" else "")
        else:
            new = PENDING
            nwhy = why + (f": {rec['hold']}" if rec.get("hold") else ": waiting for NinjaTrader's own reconnect" if cause == "data" else "")
        rec["out_t"] = int(out_t)
    else:
        if out_t is not None:                            # the outage ended: data back (market open) or the market closed
            rec["out_t"], rec["hold"] = None, None
            if sess.get("open"):
                rec["back_t"] = now
        if out_t is not None and sess.get("open") and obs.get("run"):
            new, ncause, nwhy = RECONCILING, cause or "data", "bars are back: waiting for the bot to confirm them"
        elif st0 == RECONCILING and sess.get("open") and obs.get("run") and _num(rec.get("back_t")) is not None:
            bt = float(rec["back_t"])
            ok = obs.get("hb_t") is not None and obs["hb_t"] >= bt and obs.get("hb_stale") is not True and obs.get("srv")
            if ok or kind == "blocked":
                new, ncause, nwhy = _plain(kind), cause, why
            elif now - bt > RECONCILE_MAX_S:
                new, ncause, nwhy = DEGRADED, "python", f"the bot has not confirmed fresh bars since {_hm(bt)} ET"
            else:
                new, ncause, nwhy = RECONCILING, p.get("cause") or "data", "bars are back: waiting for the bot to confirm them"
        else:
            new = _plain(kind)
            if new == ORDER_LOST and st0 in (ORDER_LOST, HUMAN) and p.get("cause") == "order_conn" and _num(p.get("since")) \
                    and now - float(p["since"]) >= ORDER_HUMAN_S:
                new, nwhy = HUMAN, why + f" for {int(now - float(p['since'])) // 60} min"
            elif new == ORDER_LOST and st0 == HUMAN and p.get("cause") == "order_conn":
                new = HUMAN                                  # stays with the owner until NinjaTrader connects again
    if new == HEALTHY:
        ncause, nwhy = None, ""
    rec.update(state=new, cause=ncause, why=str(nwhy or "")[:240], last_t=now, day=d,
               since=int(_num(p.get("since")) or now) if new == st0 else now)
    events = []
    if new != st0 or (new != HEALTHY and ncause != p.get("cause") and new != RECONCILING):
        events.append({"t": now, "from": st0, "to": new, "c": ncause, "why": rec["why"], "g": signals(obs, now, sess),
                       "ss": sess.get("kind")})
        if new != st0 and new not in FINE and (st0 in FINE or st0 == DEGRADED):   # an incident: the PC left HEALTHY (or got
            d["n"] += 1                                                           # worse than DEGRADED); its escalations are not new
            if ncause:
                d["cz"][ncause] = int(d["cz"].get(ncause, 0)) + 1
    return rec, events


def _plain(kind: str) -> str:
    return {"ok": HEALTHY, "degraded": DEGRADED, "blocked": BLOCKED, "order_lost": ORDER_LOST, "stale": DATA_STALE,
            "unsafe": HUMAN}.get(kind, HEALTHY)


def tiny(rec: dict, obs: dict, now, flag: bool = False, sess: dict | None = None) -> dict:
    """The status post's block (tools/pc_report.py core, reporter.ag; ~150 bytes):
    {"s": state, "c": cause, "f": since, "ss": session kind, "g": [nt, b1, b5, ac, cn, hb, dk, ck] (SIG_ORDER),
     "d": [seconds in the outage states today, incidents today, {cause: n}], "r": auto-recovery 1/0, "w": audit line}."""
    sess = sess or session(now)
    rec = _d(rec)
    sig = signals(obs, now, sess)
    d = _d(rec.get("day"))
    out = {"s": rec.get("state") or HEALTHY, "c": rec.get("cause"), "f": _int(rec.get("since")), "ss": sess.get("kind"),
           "g": [sig[k] for k in SIG_ORDER],
           "d": [int(_num(d.get("ds")) or 0), int(_num(d.get("n")) or 0), {k: v for k, v in _d(d.get("cz")).items() if v}],
           "r": int(bool(flag))}
    if obs.get("audit"):
        out["w"] = str(obs["audit"])[:40]
    return {k: v for k, v in out.items() if v is not None}


# ------------------------------------------------------------------------------------------------ the record + incident log
def read_state(root: str = ROOT) -> dict:
    return _d(_read_json(os.path.join(root, STATE_REL), {}))


def append_incidents(root: str, events: list) -> None:
    if not events:
        return
    p = os.path.join(root, INC_REL)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as fh:
            for e in events:
                fh.write(json.dumps(e, separators=(",", ":"), default=str) + "\n")
        if os.path.getsize(p) > INC_KEEP * 400:
            with open(p, encoding="utf-8") as fh:
                lines = fh.readlines()
            if len(lines) > INC_KEEP:
                tmp = p + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    fh.writelines(lines[-(INC_KEEP // 2):])
                from ..fsutil import replace as _fs_replace   # retried: Windows / OneDrive locks
                _fs_replace(tmp, p)
    except OSError:
        pass


def read_incidents(root: str = ROOT, n: int = 20) -> list:
    out = []
    try:
        with open(os.path.join(root, INC_REL), encoding="utf-8") as fh:
            for ln in fh.readlines()[-max(1, int(n)):]:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def _ext_opens(root: str) -> list:
    """engine/self_heal.fix_nt's own NinjaTrader opens (data/self_heal_nt.json): they share ARGUS's restart budget."""
    return [float(t) for t in _d(_read_json(os.path.join(root, SH_NT_REL), {})).get("opens") or [] if _num(t) is not None]


def evaluate(root: str, snap: dict, now=None, env=None, write: bool = False, folder=...) -> dict | None:
    """One ARGUS look inside the PC report (tools/pc_report.gather): observe, step from the saved record, and (write=True: a real
    report run) save the record + append the incidents. -> tiny() for the status post, None when off. Never raises."""
    try:
        if not enabled(env):
            return None
        now = int(now or time.time())
        sess = session(now)
        obs = observe(root, snap, now, env=env, folder=folder)
        flag = recover_flag(root, env)
        rec, events = step(read_state(root), obs, now, flag=flag, sess=sess, ext_opens=_ext_opens(root))
        if write:
            try:
                _write_json(os.path.join(root, STATE_REL), rec)
            except OSError:
                pass
            if events:
                v = version(root)
                for e in events:
                    e["v"] = v
            append_incidents(root, events)
        return tiny(rec, obs, now, flag=flag, sess=sess)
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------ the one action (OFF by default)
def recoverable(rec: dict) -> bool:
    """An open outage whose cause is the NinjaTrader process: RECOVERY_PENDING, or HUMAN_ACTION_REQUIRED that may still turn safe
    (the gate decides; a used budget or an open position keeps it with the owner)."""
    rec = _d(rec)
    return rec.get("cause") in ("nt", "frozen") and _num(rec.get("out_t")) is not None and rec.get("state") in (PENDING, HUMAN)


def gate(rec: dict, obs: dict, now, ctx: dict) -> tuple:
    """(ok, why): may ARGUS open NinjaTrader now? ctx: windows, exe (bool), run_ok (None or why the bot is not meant to run),
    ext_opens, bot_flat() -> None | why, orders() -> n | None. Pure apart from the two ctx callables. Any unknown = no."""
    rec, now = _d(rec), int(now)
    sess = session(now)
    if not sess.get("open"):
        return False, "the market is closed"
    if not recoverable(rec):
        return False, "nothing to recover"
    frozen = rec.get("cause") == "frozen"       # the frozen feed: the same flat proof, for the OWNER's restart (ARGUS never closes it)
    if frozen:
        if obs.get("nt") is not True:
            return False, "NinjaTrader is not running (or unknown)"
    elif obs.get("nt") is not False:
        return False, "NinjaTrader is running (ARGUS never restarts a running NinjaTrader)"
    if ctx.get("run_ok"):
        return False, str(ctx["run_ok"])[:120]
    if not frozen:
        if not ctx.get("windows"):
            return False, "Windows only"
        if not ctx.get("exe"):
            return False, "NinjaTrader.exe not found"
        acts = list(rec.get("acts") or []) + list(ctx.get("ext_opens") or [])
        if _acts_in(acts, now, 3600) >= BUDGET_HOUR or sum(1 for a in acts if day_of(float(a)) == day_of(now)) >= BUDGET_DAY:
            return False, "restart budget used"
    seen = _num(rec.get("nt_seen"))
    if seen is None:
        return False, "positions unknown: ARGUS never saw NinjaTrader running before it closed"
    if now - seen > SNAP_MAX_S:
        return False, f"positions unknown: NinjaTrader last seen running {int((now - seen) // 3600)} h ago"
    try:
        why = ctx["bot_flat"]()
    except Exception as e:  # noqa: BLE001
        why = f"cannot tell if flat ({e.__class__.__name__})"
    if why:
        return False, f"not proven flat: {str(why)[:120]}"
    try:
        n = ctx["orders"]()
    except Exception:  # noqa: BLE001
        n = None
    if n is None:
        return False, "NinjaTrader's order files could not all be read: working orders unknown"
    if n:
        return False, f"{n} order(s) still working at NinjaTrader"
    rows = latest_rows(ctx.get("rows") or {})
    if not rows:
        return False, "no account snapshot from NinjaTrader (le_feed accounts.csv): positions unknown"
    top = max(_num(r.get("t")) or 0 for r in rows)
    if top < seen - SNAP_SLACK_S:
        return False, f"NinjaTrader's last account snapshot ({_hm(top)} ET) is older than its last running minute"
    for r in rows:
        u = _num(r.get("unrealized"))
        if u is None or abs(u) >= 0.005:
            return False, "an account showed open or unknown P&L in NinjaTrader's last snapshot"
    a2 = ctx.get("argus2")                       # night-1215: ARGUS v2 must agree (engine/argus/gates.may("restart_nt"), fails closed):
    if callable(a2):                             # never while a position / protective order is unknown
        try:
            ok2, why2 = a2()
        except Exception as e:  # noqa: BLE001
            ok2, why2 = False, f"ARGUS v2 check failed ({e.__class__.__name__})"
        if not ok2:
            return False, str(why2)[:160]
    return True, f"every account flat at NinjaTrader's last snapshot ({_hm(top)} ET), no working order, the bot's files flat"


def _run_ok(root: str, now) -> str | None:
    if not should_run(root):
        return "the bot is not meant to run (no data/autostart.json or a supervisor.stop)"
    try:
        from ..deadman import stopped_on_purpose
        return stopped_on_purpose(root, now)
    except Exception:  # noqa: BLE001
        return None


def _exe() -> str | None:
    try:
        from ..go import NT_EXE
        return NT_EXE if os.path.isfile(NT_EXE) else None
    except Exception:  # noqa: BLE001
        return None


def launch_nt(exe: str) -> bool:
    """NinjaTrader.exe started detached (it outlives the report task: breakaway when the task's job allows it), in this
    interactive session (the report task runs Interactive). It is only OPENED: its own saved connections log in by themselves
    ("Connect on startup", docs/ARGUS.md); ARGUS never types a password or touches a login window."""
    kw = {"cwd": os.path.dirname(exe), "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
          "close_fds": True}
    if os.name == "nt":
        # NORMAL_PRIORITY_CLASS (red team 2026-12-10): the report task runs at Task Scheduler's default priority 7 (below normal) and
        # a child inherits it: NinjaTrader must not run below normal because ARGUS (not the owner) opened it
        try:
            subprocess.Popen([exe], creationflags=0x00000200 | 0x01000000 | 0x00000020, **kw)   # NEW_PROCESS_GROUP + BREAKAWAY_FROM_JOB
        except OSError:
            subprocess.Popen([exe], creationflags=0x00000200 | 0x00000020, **kw)
    else:
        subprocess.Popen([exe], start_new_session=True, **kw)
    return True


def maybe_recover(root: str = ROOT, env=None, now=None, say=None, ctx: dict | None = None, launch=None, folder=...) -> dict | None:
    """tools/pc_report.main's hook after a full report run (never the keeper's tick). Off (LE_ARGUS=0) or nothing pending -> None.
    The gate runs in shadow mode with the flag off ("would open NinjaTrader", once an outage). Never raises."""
    try:
        if not enabled(env):
            return None
        now = int(now or time.time())
        rec = read_state(root)
        if not recoverable(rec):
            return None
        flag = recover_flag(root, env)
        rec0 = rec.get("state")
        if folder is ...:
            folder = nt_folder(env)
        if ctx is None:
            ctx = {"windows": os.name == "nt", "exe": bool(_exe()), "run_ok": _run_ok(root, now), "ext_opens": _ext_opens(root),
                   "rows": read_accounts(folder)[0], "orders": lambda: working_orders(folder)}
            ctx["bot_flat"] = lambda: _bot_flat(root, now, folder)
            ctx["argus2"] = lambda: __import__("engine.argus.gates", fromlist=["may"]).may("restart_nt", root, now, env=env)
        ok, why = gate(rec, {"nt": nt_process(env)}, now, ctx)
        out_t = _num(rec.get("out_t")) or now
        res = {"act": None, "why": why, "flag": flag}
        ev = None
        if rec.get("cause") == "frozen":            # named, never acted on (flag on or off): ARGUS never closes a running NinjaTrader
            if ok:
                rec["hold"] = ("SAFE to restart NinjaTrader by hand now (File > Exit, open it again): every account flat, no working "
                               "order. ARGUS does not close it itself")
                if (_num(rec.get("would_t")) or 0) < out_t:
                    rec["would_t"] = now
                    ev = {"t": now, "act": "would_restart_nt", "c": "frozen", "why": why[:200]}
                res["act"] = "would_restart"
            else:
                changed = rec.get("hold") != ("do NOT restart NinjaTrader yet: " + why)[:160]
                rec["hold"] = ("do NOT restart NinjaTrader yet: " + why)[:160]
                if changed:
                    ev = {"t": now, "act": "held", "c": "frozen", "why": why[:200]}
                res["act"] = "held"
        elif ok and flag:
            try:
                did = bool((launch or (lambda: launch_nt(_exe() or "")))())
            except Exception as e:  # noqa: BLE001
                did, why = False, f"could not open NinjaTrader ({e.__class__.__name__})"
            if did:
                rec["acts"] = (list(rec.get("acts") or []) + [now])[-20:]
                rec.update(rec_t=now, state=RECOVERING, since=now, hold=None, why=f"NinjaTrader opened at {_hm(now)} ET: {why}")
                res["act"] = "open_nt"
                ev = {"t": now, "from": rec0, "to": RECOVERING, "c": "nt", "act": "open_nt", "why": why[:200]}
            else:
                rec["hold"] = why[:160]
                res["act"] = "failed"
                ev = {"t": now, "act": "open_failed", "c": "nt", "why": why[:200]}
        elif ok:
            rec["hold"] = "auto-recovery is off (ARGUS would open NinjaTrader now: every account flat)"
            if (_num(rec.get("would_t")) or 0) < out_t:
                rec["would_t"] = now
                ev = {"t": now, "act": "would_open_nt", "c": "nt", "why": why[:200]}
            res["act"] = "would"
        else:
            changed = rec.get("hold") != why[:160]
            rec["hold"] = why[:160]
            if changed:
                ev = {"t": now, "act": "held", "c": "nt", "why": why[:200]}
            res["act"] = "held"
        _write_json(os.path.join(root, STATE_REL), rec)
        append_incidents(root, [ev] if ev else [])
        if say and res["act"] in ("open_nt", "failed", "would_restart"):
            say(f"  [..]  ARGUS: {res['act']}: {why[:100]}")
        return res
    except Exception as e:  # noqa: BLE001
        try:
            if say:
                say(f"  [..]  ARGUS recovery check failed softly: {e.__class__.__name__}")
        except Exception:  # noqa: BLE001
            pass
        return None


def _bot_flat(root: str, now, folder) -> str | None:
    from ..deadman import flat_reason
    return flat_reason(root, now, nt_folder=folder)


def set_recover(on: bool, root: str = ROOT) -> str:
    p = os.path.join(root, SWITCH_REL)
    cur = _d(_read_json(p, {}))
    cur.update(recover=bool(on), t=int(time.time()))
    _write_json(p, cur)
    return p


# ------------------------------------------------------------------------------------------------ CLI
def status_text(root: str = ROOT, now=None) -> str:
    now = int(now or time.time())
    rec = read_state(root)
    sess = session(now)
    lines = [f"ARGUS: {rec.get('state') or 'no look yet'}" + (f" ({rec.get('cause')})" if rec.get("cause") else "")
             + (f" since {_hm(rec['since'])} ET" if _num(rec.get("since")) else ""),
             f"  why: {rec.get('why') or '-'}", f"  session: {sess.get('kind')}" + (" (open)" if sess.get("open") else " (closed)"),
             f"  auto-recovery: {'ON' if recover_flag(root) else 'off (default)'}"]
    d = _d(rec.get("day"))
    if d:
        lines.append(f"  today ({d.get('d')}): {int(_num(d.get('ds')) or 0) // 60} min without fresh bars, {d.get('n') or 0} incidents "
                     + ", ".join(f"{k} {v}" for k, v in _d(d.get("cz")).items()))
    if rec.get("hold"):
        lines.append(f"  recovery held: {rec['hold']}")
    lines.append(f"  deployed: {version(root) or '?'}")
    return "\n".join(lines)


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if "--recover" in a:
        i = a.index("--recover")
        v = (a[i + 1] if i + 1 < len(a) else "").lower()
        if v not in ("on", "off"):
            print("usage: python -m engine.argus --recover on|off")
            return 2
        p = set_recover(v == "on")
        print(f"ARGUS auto-recovery {'ON' if v == 'on' else 'off'} ({os.path.relpath(p, ROOT)})")
        return 0
    if "--incidents" in a:
        i = a.index("--incidents")
        n = int(a[i + 1]) if i + 1 < len(a) and a[i + 1].isdigit() else 20
        for e in read_incidents(ROOT, n):
            print(json.dumps(e, default=str))
        return 0
    print(status_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
