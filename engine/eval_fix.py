"""Earlier eval days whose booked P&L never happened at the broker (2026-10-27: every order went to a Name NinjaTrader
does not have, "account does not exist", yet the 50K's eval ledger kept -$965.20 for that day after it rolled into the
previous days at 18:00 and the per-trade void, engine/live.py _void_unplaced_exits, could no longer see it).

void_days(days, folder): the earlier trading days (YYYY-MM-DD keys of LiveBot._eval_prev) to set to $0: NinjaTrader's Log
lines of that TRADING day (18:00 ET the evening before on; e7 2026-12-02, was the calendar date's file) (<NinjaTrader 8>\\log\\log.YYYYMMDD.*.txt) refused at least one of the bot's PLACE orders with
"account does not exist" and shows no Execution at all (nothing filled on any account). A day without its log file, or
with any fill, is left as booked. Read-only; never raises.
"""
from __future__ import annotations

import datetime as _dt
import glob
import os
import time


def _log_text(folder: str, day: str) -> str | None:
    fs = glob.glob(os.path.join(folder, "log", f"log.{day.replace('-', '')}.*.txt"))
    if not fs:
        return None
    out = []
    for f in sorted(fs):
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                out.append(fh.read())
        except Exception:
            return None
    return "\n".join(out)


def _line_day(line: str) -> str | None:
    """The CME trading day of one Log line (its PC-local time, read as ET: 18:00 and later = the next day), None when the
    line has no readable time."""
    try:
        loc = _dt.datetime.strptime(line[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    try:
        from .ninjatrader import ET
        et = _dt.datetime.fromtimestamp(time.mktime(loc.timetuple()), ET).replace(tzinfo=None)
    except Exception:
        et = loc
    d = et.date() + _dt.timedelta(days=1) if et.hour >= 18 else et.date()
    return d.isoformat()


def refused_day(folder: str, day: str) -> bool:
    """True only when the trading day's lines (18:00 ET the evening before -> 17:00 ET; e7 2026-12-02: the logs of the
    calendar day before AND the day itself) show a refused PLACE ("account does not exist") and no Execution. A fill
    line whose time cannot be read, or a missing / unreadable log of the day itself, = not void."""
    try:
        d0 = _dt.date.fromisoformat(day)
    except ValueError:
        return False
    if _log_text(folder, day) is None:
        return False
    texts = [_log_text(folder, (d0 - _dt.timedelta(days=1)).isoformat()) or "", _log_text(folder, day) or ""]
    refused = False
    cur = None
    for txt in texts:
        for line in txt.splitlines():
            ld = _line_day(line)
            if ld is not None:
                cur = ld
            low = line.lower()
            if "execution=" in low and (ld is None and cur is None or (ld or cur) == day):
                return False
            if (ld or cur) == day and "place;" in low and "account does not exist" in low:
                refused = True
    return refused


def void_days(days: dict, folder: str | None) -> list:
    """Days (with a non-zero booked P&L) whose NinjaTrader Log proves nothing was filled; [] when unsure."""
    try:
        if not folder:
            from .ninjatrader import default_folder
            folder = default_folder()
        return [d for d, v in sorted((days or {}).items())
                if d != "0000-00-00" and abs(float(v or 0)) > 1e-9 and refused_day(folder, d)]
    except Exception:
        return []
