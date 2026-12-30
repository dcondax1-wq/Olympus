"""How fresh are the cloud's NQ / ES bars? (night-1215-datapull, lead 12-15: "the cloud's NQ/ES bars stop at 2026-12-11 and every
nightly grader/learner has nothing new")

One small answer, shared by tools/data_pull.py (--catchup: ask the PC only when bars are missing; --commit-data) and the hourly
watch (tools/claude_watch.py: the "data:bars" line, the alarm):

    check(data_dir, now) -> {"last_t", "last_day", "file", "need", "behind", "stale"}
        last_day = the CME trading day (18:00 ET starts the next one) of the OLDEST newest bar of data/NQ_1m, NQ_5m, ES_5m.csv
        need     = the newest CME session that has closed (17:05 ET on a trading weekday; weekends and full closures such as
                   Christmas / New Year's Day skipped: engine/cme_calendar.full_closure)
        behind   = closed sessions after last_day up to need (0 = current). A newest session whose bars stop before the
                   16:00 ET close (the PC's export ends there by design, lead 12-19; or an early close's halt, 15 min slack)
                   counts as missing (night-1217: bars to Wed 05:00 ET read "current" all Wednesday night, so the catch-up never
                   asked for the rest of the session)
        tail     = info only: current to 16:00 ET, the 16:00-17:00 ET evening tail not in data/ (never partial, never exit 2)
        partial  = that case: last_day == need but its bars stop early (the line says where they stop)
        stale    = behind > 1: MORE than one session old. One session behind is normal for a few hours every evening (the
                   session closes 17:00 ET, the nightly pull runs 20:47 ET), so it never alarms.

    python -X utf8 tools/bars_fresh.py            one line, exit 0 fresh / 1 stale / 2 unreadable
Stdlib + engine/cme_calendar only (no pandas): the hourly watch imports it. Never raises from check().
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = ZoneInfo("America/New_York")
DATA = os.path.join(ROOT, "data")
FILES = ("NQ_1m", "NQ_5m", "ES_5m")      # the files the graders / learners read; the coarser ones are built from these
DUE_FROM = 17 * 60 + 5                   # engine/datapipe.DUE_FROM: a session counts as closed from 17:05 ET
STALE_AFTER = 1                          # more than this many sessions behind = stale


def _closed(day: dt.date) -> bool:
    """No CME session on this trading date: a weekend or a full closure."""
    if day.weekday() >= 5:
        return True
    try:
        from engine.cme_calendar import full_closure
        return bool(full_closure(day.isoformat()))
    except Exception:  # noqa: BLE001
        return False


def last_bar_t(path: str) -> int | None:
    """The newest bar's time (epoch s, first column of the last line; ~400 bytes read), or None."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 400))
            last = [ln for ln in fh.read().decode("utf-8", "replace").splitlines() if ln.strip()][-1]
        t = int(float(last.split(",", 1)[0]))
        return t if 1_500_000_000 < t < 4_000_000_000 else None
    except Exception:  # noqa: BLE001
        return None


def bar_day(t) -> str:
    """The CME trading day of a bar time: 18:00 ET starts the next day (engine/datapipe.trading_day)."""
    return (dt.datetime.fromtimestamp(int(t), ET) + dt.timedelta(hours=6)).date().isoformat()


def last_session(now) -> str:
    """The newest closed session: today from 17:05 ET on a trading weekday, else the trading weekday before."""
    e = dt.datetime.fromtimestamp(int(now), ET)
    d = e.date()
    if not _closed(d) and e.hour * 60 + e.minute >= DUE_FROM:
        return d.isoformat()
    d -= dt.timedelta(days=1)
    while _closed(d):
        d -= dt.timedelta(days=1)
    return d.isoformat()


RTH_CLOSE = 16 * 60                     # the PC's export ends at the 16:00 ET cash close by design (lead 12-19)


def _close_ts(day: str, minutes: int) -> int:
    d = dt.date.fromisoformat(str(day))
    return int(dt.datetime(d.year, d.month, d.day, minutes // 60, minutes % 60, tzinfo=ET).timestamp())


def _end_min(day: str) -> int:
    """The session's last minute: an early close's halt (engine/cme_calendar.early_close), else the 17:00 ET close."""
    try:
        from engine.cme_calendar import early_close
        ec = early_close(day)
    except Exception:  # noqa: BLE001
        ec = None
    return int(ec) if ec else 17 * 60


def session_done(t, day: str) -> bool:
    """True when the bar at t reaches the 16:00 ET close of its CME trading day `day` (the 15:55 5m bar / 15:59 1m bar), or an
    early close's halt when that comes first (15 min slack there, as before). The 16:00-17:00 ET evening tail is NOT required:
    the PC's export ends at 16:00 by design (lead 12-19), so requiring it made every run read 'the rest is missing' and exit 2.
    Bars that stop earlier (a gap inside 18:00 -> 16:00 ET) stay partial. Unreadable = True (never alarms)."""
    try:
        end = _end_min(day)
        if end < RTH_CLOSE:
            return int(t) >= _close_ts(day, end) - 15 * 60
        return int(t) >= _close_ts(day, RTH_CLOSE) - 5 * 60
    except Exception:  # noqa: BLE001
        return True


def session_tail(t, day: str) -> bool:
    """Info only: the day is done (16:00 ET reached) but the 16:00-17:00 ET evening tail is not in data/. Never makes it partial."""
    try:
        end = _end_min(day)
        return end > RTH_CLOSE and session_done(t, day) and int(t) < _close_ts(day, end) - 15 * 60
    except Exception:  # noqa: BLE001
        return False


def sessions_behind(last_day: str | None, need: str | None) -> int:
    """Trading sessions after last_day up to and including need (0 when last_day >= need; 99 when unreadable)."""
    try:
        d, e = dt.date.fromisoformat(str(last_day)), dt.date.fromisoformat(str(need))
    except (TypeError, ValueError):
        return 99
    n = 0
    while d < e:
        d += dt.timedelta(days=1)
        n += not _closed(d)
    return n


def check(data_dir: str = DATA, now=None, files=FILES) -> dict:
    """See the module doc. Never raises."""
    import time
    now = int(now if now is not None else time.time())
    need = last_session(now)
    worst = None
    for nm in files:
        t = last_bar_t(os.path.join(data_dir, f"{nm}.csv"))
        if t is None:
            return {"last_t": None, "last_day": None, "file": nm, "need": need, "behind": 99, "stale": True,
                    "why": f"data/{nm}.csv missing or unreadable"}
        if worst is None or t < worst[0]:
            worst = (t, nm)
    if worst is None:
        return {"last_t": None, "last_day": None, "file": None, "need": need, "behind": 99, "stale": True, "why": "no files"}
    day = bar_day(worst[0])
    behind = sessions_behind(day, need)
    part = behind == 0 and day == need and not session_done(worst[0], day)
    if part:
        behind = 1                     # the newest closed session is only partly in data/: the catch-up asks for the rest
    tail = behind == 0 and day == need and session_tail(worst[0], day)
    return {"last_t": worst[0], "last_day": day, "file": worst[1], "need": need, "behind": behind, "stale": behind > STALE_AFTER,
            "partial": part, "tail": tail, "cut": behind > 0 and not session_done(worst[0], day)}      # cut = the last day held stops early


def day_words(day: str | None) -> str:
    try:
        d = dt.date.fromisoformat(str(day))
        return f"{d:%a} {d:%b} {d.day}"
    except (TypeError, ValueError):
        return "?"


def line(info: dict) -> str:
    """One plain line. Its words change only when the bars move (or a file breaks), so a watch that pushes on changed words
    alarms ONCE per stale spell, not every hour (the session count is left out on purpose)."""
    if info.get("why"):
        return f"Cloud price data unreadable ({info['why']}): nightly learning cannot run"
    if info.get("stale"):
        return (f"Cloud NQ/ES bars end {day_words(info.get('last_day'))}, over 1 session old: nightly learning idle "
                f"(data_pull --catchup fetches)")
    if info.get("partial") or info.get("cut"):      # 12-29: bars to Mon 04:00 read "to Mon: current" on Tue night
        try:
            hm = dt.datetime.fromtimestamp(int(info["last_t"]), ET).strftime("%H:%M")
        except Exception:  # noqa: BLE001
            hm = "?"
        return (f"Cloud NQ/ES bars stop at {hm} ET in the {day_words(info.get('last_day'))} session: the rest is missing "
                f"(data_pull --catchup fetches)")
    if info.get("tail"):
        return (f"Cloud NQ/ES bars to {day_words(info.get('last_day'))}: current to the 16:00 ET close "
                f"(info: the 16:00-17:00 ET evening tail is not in the PC's export)")
    return f"Cloud NQ/ES bars to {day_words(info.get('last_day'))}: current"


def main(argv=None) -> int:
    info = check()
    print(line(info) + f" [behind {info['behind']}, need {info['need']}]")
    if info.get("why"):
        return 2
    return 1 if info["stale"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
