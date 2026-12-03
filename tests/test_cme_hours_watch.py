"""tools/cme_hours_watch.py (WORKLIST #11): CME holiday hours vs engine/cme_calendar, report only.
    python -X utf8 -m tests.test_cme_hours_watch
a. Dec 3 2026: Dec 24 halt 13:15, Dec 25 closed, Dec 31 full day, Jan 1 closed watched; nothing entered -> "not yet" line
b. all confirmed and equal -> "confirmed"; one CME value different -> "DIFFER" + exit 2 with --check; the engine is unchanged
c. alerts: one per difference (key per value), "not confirmed" only within 7 days; --set refuses a bad value
d. the tool never fetches cmegroup.com (blocked to scripts + CME's terms) and never writes engine/cme_calendar
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cme_hours_watch as W  # noqa: E402

RES = []


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:400]) if info and not ok else ''}")
    RES.append(bool(ok))


def main() -> int:
    today = dt.date(2026, 12, 3)
    r = W.check(today, {})
    days = {x["day"]: x["engine"] for x in r["rows"]}
    check("a. watched: Dec 24 halt 13:15 ET, Dec 25 closed, Dec 31 full day, Jan 1 closed",
          days == {"2026-12-24": "halt 13:15 ET", "2026-12-25": "closed", "2026-12-31": "full day", "2027-01-01": "closed"}, days)
    check("a. nothing entered -> 'not yet' phone line naming the days", r["level"] == "not_yet"
          and r["line"].startswith("Holiday hours not yet CME-confirmed") and "Dec 24 halt 13:15 ET" in r["line"], r["line"])
    conf = {"days": {d: {"cme": v} for d, v in days.items()}}
    ok = W.check(today, conf)
    check("b. all four entered and equal -> confirmed", ok["level"] == "confirmed" and "confirmed by CME" in ok["line"], ok["line"])
    conf["days"]["2026-12-24"] = {"cme": "Halt 13:00 et"}
    bad = W.check(today, conf)
    check("b. CME says 13:00 on Dec 24 -> DIFFER, both values in the line", bad["level"] == "differs" and "bot halt 13:15 ET" in bad["line"]
          and "CME halt 13:00 ET" in bad["line"], bad["line"])
    al = W.alerts(bad)
    check("c. one alert for the difference, keyed per value; no 'not confirmed' push 21 days out",
          [a["key"] for a in al] == ["cmehours:diff:2026-12-24:halt 13:00 ET"], al)
    late = W.alerts(W.check(dt.date(2026, 12, 18), {}))
    check("c. Dec 18, nothing entered: 'not confirmed' push for Dec 24 / Dec 25 only (within 7 days)",
          [a["key"] for a in late] == ["cmehours:todo:2026-12-24", "cmehours:todo:2026-12-25"], late)
    tmp = tempfile.mkdtemp(prefix="cmeh_")
    p = os.path.join(tmp, "c.json")
    W.set_days(["2026-12-24=halt 13:15 ET", "2026-12-31=full day"], today, p)
    d = W.load(p)
    check("c. --set stores the value, the day checked and the source", d["days"]["2026-12-24"]["cme"] == "halt 13:15 ET"
          and d["days"]["2026-12-31"]["checked"] == "2026-12-03" and "cmegroup.com" in d["days"]["2026-12-31"]["source"], d)
    try:
        W.set_days(["2026-12-24=early"], today, p)
        refused = False
    except ValueError:
        refused = True
    check("c. --set refuses a value that is not closed / full day / halt HH:MM ET", refused)
    keep = W.PATH
    try:
        W.PATH = p
        conf2 = {"days": {**{k: {"cme": v} for k, v in days.items()}, "2026-12-31": {"cme": "halt 13:15 ET"}}}
        W.save(conf2, p)
        rc = W.main(["--today", "2026-12-03", "--check"])
    finally:
        W.PATH = keep
    from engine import cme_calendar as CC
    check("b. --check exits 2 on a difference, and the engine still says Dec 31 full day (never changed by the tool)",
          rc == 2 and CC.early_close("2026-12-31") is None and not CC.full_closure("2026-12-31"), rc)
    src = open(os.path.join(ROOT, "tools", "cme_hours_watch.py"), encoding="utf-8").read()
    check("d. no urlopen / requests on cmegroup.com, no write to engine/", "urlopen" not in src and "import requests" not in src
          and "engine/cme_calendar.py" not in src.replace("engine/cme_calendar before", ""))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
