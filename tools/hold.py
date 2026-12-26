"""ONE RULE FOR OLD MONEY FORECASTS (2026-12-26), for the builders. The pages use tools/web_public/olympus/hold.js, the same rule.

Hide a forecast while trading is on hold (business/goals.json hold.until is after today) and, once the hold is over, for as long as the
forecast's own date is before the hold's end: it comes back by itself with the first numbers made after the hold.
goals.json forgets the hold once it is over, so LAST keeps the newest end date (a later date in goals.json wins). Reads one file only.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOALS = os.path.join(ROOT, "tools", "web_public", "business", "goals.json")
ATLAS = os.path.join(ROOT, "tools", "web_public", "business", "atlas_only.json")
FROM, LAST = "2026-12-22", "2027-01-05"


def _ymd(s) -> str:
    m = re.match(r"\d{4}-\d\d-\d\d", str(s or ""))
    return m.group(0) if m else ""


def load(path: str = GOALS):
    try:
        with open(path, encoding="utf-8") as fh:
            j = json.load(fh)
        return j if isinstance(j, dict) else None
    except (OSError, ValueError):
        return None


def et_day(t: float | None = None) -> str:
    z = ZoneInfo("America/New_York")
    return (dt.datetime.fromtimestamp(t, z) if t is not None else dt.datetime.now(z)).date().isoformat()


def end(goals: dict | None) -> str:
    """the hold's end from goals.json ('' = the file says no hold); no file at all = the last end we know"""
    return _ymd((goals.get("hold") or {}).get("until")) if isinstance(goals, dict) else LAST


def on_hold(goals: dict | None, day: str | None = None) -> bool:
    t = day or et_day()
    return FROM <= t < end(goals)


def old(made, goals: dict | None, day: str | None = None) -> bool:
    """True = do not show this forecast. made = the day its numbers were made."""
    t, u = day or et_day(), end(goals)
    return t >= FROM and (t < u or _ymd(made) < max(u, LAST))


def words(day: str) -> str:
    """'Tue Jan 5'"""
    d = dt.date.fromisoformat(day)
    return f"{d:%a} {d:%b} {d.day}"
