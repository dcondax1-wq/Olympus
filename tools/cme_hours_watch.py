"""CME holiday hours watcher (WORKLIST #11, 2026-12-03). REPORT ONLY: it never changes the bot's trading hours.

engine/cme_calendar decides every halt / flat time from a rule proven on 2021-2025 bars; Dec 24 / Dec 31 / Jan 1 are marked
"not yet CME-confirmed" there. This tool compares the engine's answer for each holiday day in the next WINDOW_DAYS with what CME
published, and gives the phone one line: "holiday hours confirmed" / "not yet" / "DIFFER".

Why no automatic CME fetch: cmegroup.com refuses scripts (tested 2026-12-03 from the cloud with stdlib urllib: HTTP 403 "This IP
address is blocked due to suspected web scraping activity ...", and CME's Data Terms of Use prohibit scripts / robots on the site;
the holiday PDFs sit on the same host). Getting around that would break CME's terms, so we do not. The source is therefore a
person reading cmegroup.com/trading-hours.html (or the holiday PDFs) once, ~2 weeks before each holiday, and entering it:

    python -X utf8 tools/cme_hours_watch.py                                 the table + the phone line
    python -X utf8 tools/cme_hours_watch.py --set 2026-12-24="halt 13:15 ET" --set 2026-12-31="full day" --set 2027-01-01=closed
    python -X utf8 tools/cme_hours_watch.py --check [--alert] [--json out.json]   nightly (cloud or PC): exit 2 on a difference

Values: "closed" (no Globex session), "halt HH:MM ET" (early close, ET wall clock; CME's 12:15 CT = 13:15 ET), "full day".
Stored in data/cme_hours_confirmed.json (repo, no secrets). --alert pushes through engine/alert_bus.send_critical (zero setup):
ONE push per difference (key cmehours:diff:<day>:<value>) and ONE "not confirmed yet" push per holiday 7 days before it.
A difference never moves the bot's hours: the lead fixes engine/cme_calendar by hand (tests/test_holidays.py).
Tests: python -X utf8 -m tests.test_cme_hours_watch
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from engine import cme_calendar as CC  # noqa: E402

ET = ZoneInfo("America/New_York")
PATH = os.path.join(ROOT, "data", "cme_hours_confirmed.json")
WINDOW_DAYS = 45
REMIND_DAYS = 7
CME_URL = "https://www.cmegroup.com/trading-hours.html"
VALUE_RX = re.compile(r"^(closed|full day|halt ([01]\d|2[0-3]):[0-5]\d ET)$")


def engine_says(day: dt.date) -> str:
    if CC.full_closure(day):
        return "closed"
    m = CC.early_close(day)
    return f"halt {m // 60:02d}:{m % 60:02d} ET" if m is not None else "full day"


def watched(today: dt.date, window: int = WINDOW_DAYS) -> list:
    """Weekdays in [today, today + window] the engine treats as a holiday (closed / early halt), plus Dec 31 (the engine says a
    full day there: CME has to confirm that too)."""
    out = []
    for i in range(window + 1):
        d = today + dt.timedelta(days=i)
        if d.weekday() >= 5:
            continue
        if CC.full_closure(d) or CC.early_close(d) is not None or (d.month == 12 and d.day == 31):
            out.append(d)
    return out


def norm(v) -> str | None:
    s = re.sub(r"\s+", " ", str(v or "").strip().lower())
    s = re.sub(r" et$", " ET", s)
    return s if VALUE_RX.match(s) else None


def load(path: str | None = None) -> dict:
    try:
        with open(path or PATH, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(d: dict, path: str | None = None) -> None:
    path = path or PATH
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(d, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(path + ".tmp", path)


def set_days(pairs: list, today: dt.date, path: str | None = None) -> dict:
    d = load(path)
    days = d.setdefault("days", {})
    for p in pairs:
        day, _, val = p.partition("=")
        dt.date.fromisoformat(day.strip())
        v = norm(val)
        if not v:
            raise ValueError(f"{p!r}: use closed | full day | halt HH:MM ET")
        days[day.strip()] = {"cme": v, "checked": today.isoformat(), "source": CME_URL + " (read by hand)"}
    d["note"] = "CME holiday hours read by hand from cmegroup.com (scripts are blocked there). tools/cme_hours_watch.py"
    save(d, path)
    return d


def check(today: dt.date, conf: dict | None = None) -> dict:
    """{"level": confirmed | not_yet | differs | none, "rows": [...], "line": the phone line}."""
    conf = (conf if conf is not None else load()).get("days") or {}
    rows = []
    for d in watched(today):
        eng = engine_says(d)
        c = conf.get(d.isoformat()) or {}
        cme = norm(c.get("cme"))
        state = "not_yet" if not cme else "ok" if cme == eng else "differs"
        rows.append({"day": d.isoformat(), "engine": eng, "cme": cme, "checked": c.get("checked"), "state": state,
                     "in_days": (d - today).days})
    bad = [r for r in rows if r["state"] == "differs"]
    todo = [r for r in rows if r["state"] == "not_yet"]
    lab = lambda r: f"{dt.date.fromisoformat(r['day']):%a %b %d}"
    if not rows:
        level, line = "none", "Holiday hours: no CME holiday in the next 45 days"
    elif bad:
        level = "differs"
        line = "Holiday hours DIFFER from CME: " + "; ".join(f"{lab(r)} bot {r['engine']}, CME {r['cme']}" for r in bad) + \
               " (the bot still uses its own: tell Claude)"
    elif todo:
        level = "not_yet"
        line = "Holiday hours not yet CME-confirmed: " + ", ".join(f"{lab(r)} {r['engine']}" for r in todo) + \
               " (the bot uses its own calendar)"
    else:
        level = "confirmed"
        line = "Holiday hours confirmed by CME: " + ", ".join(f"{lab(r)} {r['engine']}" for r in rows)
    return {"level": level, "rows": rows, "line": line, "today": today.isoformat()}


def alerts(res: dict) -> list:
    """[{"key", "title", "body"}]: one per difference, one 'not confirmed' per holiday at <= REMIND_DAYS days."""
    out = []
    for r in res["rows"]:
        d = dt.date.fromisoformat(r["day"])
        if r["state"] == "differs":
            out.append({"key": f"cmehours:diff:{r['day']}:{r['cme']}", "title": f"CME hours differ on {d:%a %b %d}",
                        "body": f"CME says {r['cme']}, the bot's calendar says {r['engine']}. Nothing changed by itself: tell "
                                "Claude to fix engine/cme_calendar before that day."})
        elif r["state"] == "not_yet" and r["in_days"] <= REMIND_DAYS:
            out.append({"key": f"cmehours:todo:{r['day']}", "title": f"CME hours for {d:%a %b %d} not confirmed",
                        "body": f"The bot uses {r['engine']} (its own rule). Check {CME_URL} and tell Claude what CME says."})
    return out


def send(msgs: list) -> list:
    sent = []
    try:
        from engine import alert_bus as AB
        for m in msgs:
            r = AB.send_critical({"kind": "problem", "key": m["key"], "title": m["title"], "body": m["body"],
                                  "notify_type": "problems"}, wait=True)
            sent.append((m["key"], r))
    except Exception as e:                                       # noqa: BLE001
        sent.append(("error", f"{e.__class__.__name__}: {e}"))
    return sent


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -X utf8 tools/cme_hours_watch.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--today")
    ap.add_argument("--set", action="append", default=[], help='DAY=VALUE, e.g. 2026-12-24="halt 13:15 ET"')
    ap.add_argument("--check", action="store_true", help="exit 2 when CME's hours differ from the engine")
    ap.add_argument("--alert", action="store_true", help="push differences / missing confirmations (alert_bus.send_critical)")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(ET).date()
    if a.set:
        set_days(a.set, today)
    res = check(today)
    for r in res["rows"]:
        print(f"  {r['day']}  bot {r['engine']:<14} CME {r['cme'] or '-':<14} {r['state']}")
    print(f"  {res['line']}")
    if a.alert:
        res["sent"] = send(alerts(res))
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return 2 if a.check and res["level"] == "differs" else 0


if __name__ == "__main__":
    raise SystemExit(main())
