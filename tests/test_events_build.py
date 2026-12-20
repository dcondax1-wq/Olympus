"""Data hub 03, Event clock (day-1220-hubs-events): tools/hubs/events_build.py -> nq/hubs/events.json, and the page parts that read it.
Offline: a fake fetcher, no network.
  a. the free week feed -> USD rows only, every impact (High / Medium / Low), Holiday kept as a day note, forecast / previous / actual
  b. merge: a feed line joins the official row of the same day + time + kind (CPI m/m -> CPI); other feed rows stand alone
  c. reactions: points only from news.json kinds (typical + 1 in 5, first 5 min / first hour, kept / held / turned), no $ line
  d. week: 7 days from today, counts per impact, a 0..1 load, the holiday
  e. build(): a failed feed keeps the old file's feed rows ahead of today (kept_old); a headline sentence; --offline fetches nothing
  f. no $ / account word / bot name anywhere in the output; the committed events.json (if any) passes the same
  g. page: s_calendar.js reads events.json (falls back to news_week.json), sizes moons by impact, has the heat ring, the reaction
     line, forecast / previous, a countdown to the next HIGH release, MINT (no GOLD constant), text only (esc() on tags); calendar.html
     carries the strip, the notes and the stale line; nightly runs the builder

  python -X utf8 -m tests.test_events_build        # < 2 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import events_build as E  # noqa: E402

RES = []
NOW = dt.datetime(2026, 12, 20, 10, 0, tzinfo=E.ET)
BANNED = re.compile(r"\$|\bbalance|\bprofit|\bpayout|\bdrawdown|\bfunded\b|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ)\b", re.I)
FEED = json.dumps([
    {"title": "CPI m/m", "country": "USD", "date": "2026-12-22T08:30:00-05:00", "impact": "High", "forecast": "0.3%", "previous": "0.2%"},
    {"title": "Core CPI m/m", "country": "USD", "date": "2026-12-22T08:30:00-05:00", "impact": "High", "forecast": "0.2%", "previous": "0.2%", "actual": "0.4%"},
    {"title": "CB Consumer Confidence", "country": "USD", "date": "2026-12-22T10:00:00-05:00", "impact": "Medium", "forecast": "101.6", "previous": "103.3"},
    {"title": "Richmond Manufacturing Index", "country": "USD", "date": "2026-12-23T10:00:00-05:00", "impact": "Low", "forecast": "4", "previous": "3"},
    {"title": "Bank Holiday", "country": "USD", "date": "2026-12-25T08:00:00-05:00", "impact": "Holiday", "forecast": "", "previous": ""},
    {"title": "German Ifo", "country": "EUR", "date": "2026-12-22T04:00:00-05:00", "impact": "High", "forecast": "", "previous": ""},
]).encode()
NEWS = {"kinds": {"cpi": {"n": 37, "mv5": {"n": 37, "med_pts": 75.0, "p80_pts": 162.6}, "mv60": {"n": 37, "med_pts": 69.0, "p80_pts": 157.4},
                          "cont": {"n": 37, "continues": 27.0, "holds": 54.1, "fades": 18.9}, "settle_med": 35.0},
                  "fomc": {"n": 42, "mv5": {"n": 42, "med_pts": 49.0, "p80_pts": 86.0}}, "odd": {"mv5": {"n": 3}}},
        "today": [{"k": "x", "v": "$163/MNQ"}], "asof": "2026-12-18T23:29 ET"}


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def fetcher(fail=()):
    def f(url, timeout=20):
        if any(x in url for x in fail):
            raise OSError("no route")
        if "faireconomy" in url:
            return FEED
        raise OSError("not in the fixture")
    return f


def main() -> int:
    # a
    rows = E.feed_rows(FEED)
    check("a. feed: USD only, every impact, holiday kept, forecast / previous / actual", len(rows) == 5 and {r["impact"] for r in rows} == {"high", "medium", "low", "holiday"}
          and rows[1]["a"] == "0.4%" and rows[0]["f"] == "0.3%" and rows[0]["time"] == "08:30", rows)
    # b
    off = [{"date": "2026-12-22", "time": "08:30", "title": "CPI (consumer inflation)", "kind": "cpi", "impact": "high", "src": "bls.gov"}]
    m, hol = E.merge(off, rows)
    cpi = [r for r in m if r["kind"] == "cpi"]
    check("b. merge: CPI m/m + Core CPI join the official CPI row; the others stand alone; holiday noted",
          len(cpi) == 1 and len(cpi[0]["lines"]) == 2 and cpi[0]["react"] == "cpi" and hol.get("2026-12-25") == "Bank Holiday"
          and any(r["title"] == "Richmond Manufacturing Index" and r["impact"] == "low" for r in m), m)
    check("b. react kinds: FOMC press conference -> fomc_pc, minutes -> none, ISM services -> ism_s",
          E.react_kind("fomc", "FOMC press conference") == "fomc_pc" and E.react_kind("fomc", "FOMC minutes") is None and E.react_kind("ism", "ISM Services PMI") == "ism_s")
    # c
    rx = E.reactions(NEWS)
    check("c. reactions: points, typical + 1 in 5, an hour on, kept / held / turned; unknown kinds out",
          rx["cpi"] == {"name": "CPI", "n": 37, "m5": 75, "p5": 163, "m60": 69, "p60": 157, "cont": 27, "hold": 54, "fade": 19, "settle": 35}
          and "odd" not in rx and "m60" not in rx["fomc"], rx)
    # d
    wk = E.week(m, hol, NOW.date())
    check("d. week: 7 days from today, counts, load 0..1, holiday", len(wk) == 7 and wk[0]["date"] == "2026-12-20" and wk[2]["high"] == 1 and wk[2]["medium"] == 1
          and 0 < wk[2]["load"] <= 1 and wk[5].get("holiday") == "Bank Holiday" and wk[0]["load"] == 0, wk)
    # e
    rec = E.build(None, now=NOW, fetch=fetcher(fail=("federalreserve", "census")), news=NEWS)
    check("e. build: id, events in the window, week, reactions, headline names the next big release", rec["id"] == "events" and rec["events"]
          and all(rec["from"] <= r["date"] <= rec["to"] for r in rec["events"]) and len(rec["week"]) == 7 and "cpi" in rec["reactions"]
          and rec["headline"].startswith("Next big US release") and rec["feed"]["ok"], rec["headline"])
    rec2 = E.build(rec, now=NOW, fetch=fetcher(fail=("faireconomy", "federalreserve", "census")), news=NEWS)
    check("e. a failed feed keeps the old feed rows ahead (kept_old) with their forecast", rec2["feed"].get("kept_old")
          and any(r["title"] == "CB Consumer Confidence" and r.get("lines") and r["lines"][0]["f"] == "101.6" for r in rec2["events"]), rec2["feed"])
    rec3 = E.build(None, offline=True, now=NOW, fetch=fetcher(fail=("http",)), news=NEWS)
    check("e. --offline: no fetch, official rows still there", not rec3["feed"]["ok"] and any(r["impact"] == "high" for r in rec3["events"]) or not rec3["events"], rec3["feed"])
    # f
    txt = json.dumps(rec, ensure_ascii=False)
    check("f. output: no $, account word or bot name", not BANNED.search(txt), (BANNED.search(txt) or [""])[0])
    p = E.OUT
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as fh:
            j = json.load(fh)
        t = json.dumps(j, ensure_ascii=False)
        check("f. committed events.json: id events, a headline, clean", j.get("id") == "events" and j.get("headline") and not BANNED.search(t), (BANNED.search(t) or [""])[0])
    # g
    web = os.path.join(ROOT, "tools", "web_public", "renaissance", "hubs")
    js = open(os.path.join(web, "s_calendar.js"), encoding="utf-8").read()
    html = open(os.path.join(web, "calendar.html"), encoding="utf-8").read()
    check("g. s_calendar.js: events.json first, news_week.json fallback", "nq/hubs/events.json" in js and "nq/news_week.json" in js and "maybe(" in js)
    check("g. moons by impact (three lanes), the heat ring, the reaction line, forecast / previous, countdown to the next HIGH release",
          all(x in js for x in ("const LANE", "high:", "medium:", "low:", "week heat ring", "uL[7]", "function reactLine", "1 in 5 moved over", "function fpa", "s.imp === 'high' && s.ms > now")))
    check("g. MINT, not GOLD; tag text escaped", "const MINT = 0x8be9ad" in js and "GOLD" not in js and "const esc =" in js
          and not re.search(r"ctx\.tag\([^)]*short\(e\.title\)", js))
    check("g. calendar.html: strip, reaction + expected notes, stale line, light/dark tokens", all(x in html for x in ('id="evWeek"', 'data-k="react"', 'data-k="fp"', 'data-k="stale"', "var(--hub-acc-ink)")))
    check("g. no gold / purple in the page's own style", not re.search(r"gold|champagne|#FFD700|purple", html, re.I))
    check("g. nightly runs events_build.py", "events_build.py" in open(os.path.join(ROOT, "tools", "hubs", "nightly.py"), encoding="utf-8").read())
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
