"""US economic calendar for the next 2 weeks (h5-newscal 2026-12-02) -> data/econ_calendar.json + tools/web_public/nq/econ_calendar.json.

    python -X utf8 tools/econ_calendar.py              fetch the free sources, merge, write both files (the cloud runs it daily)
    python -X utf8 tools/econ_calendar.py --offline    no network: data/news/events.csv + the typed schedule + derived claims
    python -X utf8 tools/econ_calendar.py --days 21    another window (default 14 days from today ET)

Sources (plain GETs, no key, nothing paid; each one may fail on its own, the rest still count):
  data/news/events.csv      CPI / NFP / PPI / FOMC from bls.gov + federalreserve.gov (engine/news_official.py, the PC once a day)
  federalreserve.gov        https://www.federalreserve.gov/json/calendar.json: FOMC decision / press conference / minutes, Beige
                            Book, Board speeches + testimony (the Chair = high, the others = medium)
  census.gov                https://www.census.gov/economic-indicators/calendar-listview.html: Advance Retail Sales (08:30 ET)
  DOL jobless claims        every Thursday 08:30 ET (Wednesday when Thursday is a federal holiday): derived, labelled so
  ForexFactory week JSON    https://nfs.faireconomy.media/ff_calendar_thisweek.json (free, already used by engine/news.py):
                            USD High / Medium rows of THIS week the official lists do not carry (ISM, GDP, PCE, JOLTS, UoM...)
  TYPED (fallback)          the official Dec 2026 - Jan 2027 dates below, read on 2026-12-02 from the pages above, used only
                            when a source cannot be fetched
Every row: date (ET), time "HH:MM" ET, title, kind, impact high|medium, src. Futures prices are not touched here.
Nothing here trades or changes a live setting (the bot's own news block is engine/news.py + data/news/events.csv).
Test: python -X utf8 -m tests.test_econ_calendar
"""
from __future__ import annotations

import argparse
import datetime as dt
import html as html_mod
import json
import os
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
EVENTS = os.path.join(ROOT, "data", "news", "events.csv")
OUT = os.path.join(ROOT, "data", "econ_calendar.json")
OUT_WEB = os.path.join(ROOT, "tools", "web_public", "nq", "econ_calendar.json")
FED_URL = "https://www.federalreserve.gov/json/calendar.json"
CENSUS_URL = "https://www.census.gov/economic-indicators/calendar-listview.html"
FF_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
UA = {"User-Agent": "Mozilla/5.0 (econ calendar reader)"}
TIMEOUT = 25
MAX_BYTES = 3_000_000

# TYPED fallback: official dates read 2026-12-02 (federalreserve.gov calendar.json, census.gov list view). CPI / NFP / PPI /
# FOMC decisions already sit in data/news/events.csv (bls.gov / federalreserve.gov, fetched 2026-11-17).
TYPED = [
    ("2026-12-09", "14:00", "FOMC rate decision + projections", "fomc", "high", "federalreserve.gov calendar (read 2026-12-02)"),
    ("2026-12-09", "14:30", "FOMC press conference", "fomc", "high", "federalreserve.gov calendar (read 2026-12-02)"),
    ("2026-12-30", "14:00", "FOMC minutes (Dec meeting)", "fomc_minutes", "high", "federalreserve.gov calendar (read 2026-12-02)"),
    ("2027-01-15", "08:30", "Retail sales (Dec, advance)", "retail", "high", "census.gov economic indicator calendar (read 2026-12-02)"),
    ("2027-01-27", "14:00", "FOMC rate decision", "fomc", "high", "federalreserve.gov FOMC calendar (events.csv)"),
    ("2027-01-27", "14:30", "FOMC press conference", "fomc", "high", "federalreserve.gov FOMC calendar (events.csv)"),
]
KIND_OF = [  # (regex on a title, kind, impact)
    (r"\bCPI\b|consumer (price|inflation)", "cpi", "high"),
    (r"non-?farm|payroll|employment situation|jobs report|unemployment rate|average hourly", "nfp", "high"),
    (r"\bPPI\b|producer (price|inflation)", "ppi", "medium"),
    (r"FOMC.*minutes", "fomc_minutes", "high"),
    (r"FOMC|federal funds rate|rate decision|press conference", "fomc", "high"),
    (r"retail sales|retail and food", "retail", "high"),
    (r"jobless|unemployment claims|initial claims", "claims", "medium"),
    (r"\bGDP\b", "gdp", "high"),
    (r"\bPCE\b|personal income|core pce", "pce", "high"),
    (r"\bISM\b", "ism", "medium"),
    (r"JOLTS", "jolts", "medium"),
    (r"beige book", "beige", "medium"),
    (r"speaks|speech|testimony|discussion|testifies", "speech", "medium"),
]


def kind_of(title: str) -> tuple:
    for rx, k, imp in KIND_OF:
        if re.search(rx, title or "", re.I):
            return k, imp
    return "other", "medium"


def http_get(url: str, timeout: int = TIMEOUT) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:   # noqa: S310 (fixed https URLs above)
        return r.read(MAX_BYTES + 1)[:MAX_BYTES]


def _hm(txt: str) -> str:
    """'2:00 p.m.' / '8:30 AM' -> '14:00' / '08:30'; '' when unreadable."""
    m = re.search(r"(\d{1,2}):(\d{2})\s*([ap])\.?\s*m\.?", str(txt or ""), re.I)
    if not m:
        return ""
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
    return f"{h:02d}:{int(m.group(2)):02d}"


def official_rows(path: str = EVENTS) -> list:
    out = []
    try:
        import csv
        with open(path, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                d, t, ev = (r.get("date") or "").strip(), (r.get("time_et") or r.get("time") or "").strip(), (r.get("event") or "").strip()
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) or not ev:
                    continue
                k, imp = kind_of(ev)
                imp = (r.get("impact") or imp).strip().lower() or imp
                out.append({"date": d, "time": t[:5], "title": ev, "kind": k, "impact": "high" if imp == "high" else "medium",
                            "src": (r.get("source") or "data/news/events.csv").strip()[:120]})
    except OSError:
        pass
    return out


def fed_rows(raw: bytes) -> list:
    d = json.loads(raw.decode("utf-8-sig"))
    out = []
    for e in (d.get("events") if isinstance(d, dict) else d) or []:
        typ, title = str(e.get("type") or ""), html_mod.unescape(str(e.get("title") or "")).strip()
        try:
            day = dt.date.fromisoformat(f"{e['month']}-{int(str(e['days']).split('-')[-1].strip()):02d}").isoformat()
        except (KeyError, ValueError, TypeError):
            continue
        t = _hm(e.get("time"))
        if typ == "FOMC":
            if "minutes" in title.lower():
                k, ttl = "fomc_minutes", "FOMC minutes"
            elif "press" in title.lower():
                k, ttl = "fomc", "FOMC press conference"
            elif "meeting" in title.lower():
                k, ttl = "fomc", "FOMC rate decision"
            else:
                continue
            out.append({"date": day, "time": t, "title": ttl, "kind": k, "impact": "high", "src": "federalreserve.gov calendar"})
        elif typ == "Beige":
            out.append({"date": day, "time": t, "title": "Beige Book", "kind": "beige", "impact": "medium", "src": "federalreserve.gov calendar"})
        elif typ in ("Speeches", "Testimony"):
            who = re.sub(r"\s+", " ", title.split(" - ", 1)[-1]).strip()
            chair = bool(re.match(r"(Chairman|Chair)\b", who)) and "Vice" not in who and "Supervision" not in who
            what = "Testimony" if typ == "Testimony" else title.split(" - ", 1)[0].strip() or "Speech"
            out.append({"date": day, "time": t, "title": f"{what}: {who}"[:90], "kind": "speech", "impact": "high" if chair else "medium",
                        "src": "federalreserve.gov calendar"})
    return out


def census_rows(raw: bytes) -> list:
    h = raw.decode("utf-8", "replace")
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", h, re.S | re.I):
        cells = [re.sub(r"\s+", " ", html_mod.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S | re.I)]
        cells = [c for c in cells if c]
        if len(cells) < 3 or "retail and food" not in cells[0].lower():
            continue
        try:
            day = dt.datetime.strptime(cells[1], "%B %d, %Y").date().isoformat()
        except ValueError:
            continue
        per = cells[3] if len(cells) > 3 else ""
        out.append({"date": day, "time": _hm(cells[2]) or "08:30", "title": "Retail sales" + (f" ({per[:3]}, advance)" if per else " (advance)"),
                    "kind": "retail", "impact": "high", "src": "census.gov economic indicator calendar"})
    return out


def ff_rows(raw: bytes) -> list:
    out = []
    for e in json.loads(raw.decode("utf-8-sig")) or []:
        if str(e.get("country")) != "USD" or str(e.get("impact")) not in ("High", "Medium"):
            continue
        try:
            t = dt.datetime.fromisoformat(str(e["date"])).astimezone(ET)
        except (KeyError, ValueError):
            continue
        title = str(e.get("title") or "").strip()
        k, _imp = kind_of(title)
        out.append({"date": t.date().isoformat(), "time": t.strftime("%H:%M"), "title": title[:90], "kind": k,
                    "impact": "high" if e["impact"] == "High" else "medium", "src": "ForexFactory week calendar"})
    return out


def _federal_holiday(d: dt.date) -> bool:
    y = d.year
    if d in (dt.date(y, 1, 1), dt.date(y, 7, 4), dt.date(y, 12, 25), dt.date(y, 6, 19), dt.date(y, 11, 11)):
        return True
    thanks = dt.date(y, 11, 1) + dt.timedelta(days=(3 - dt.date(y, 11, 1).weekday()) % 7 + 21)
    return d == thanks


def claims_rows(start: dt.date, end: dt.date) -> list:
    out, d = [], start
    while d <= end:
        if d.weekday() == 3:
            day = d - dt.timedelta(days=1) if _federal_holiday(d) else d
            if start <= day <= end:
                out.append({"date": day.isoformat(), "time": "08:30", "title": "Jobless claims (weekly)", "kind": "claims",
                            "impact": "medium", "src": "DOL weekly schedule (derived: every Thursday, Wednesday on a holiday)"})
        d += dt.timedelta(days=1)
    return out


def typed_rows() -> list:
    return [{"date": d, "time": t, "title": ti, "kind": k, "impact": imp, "src": s} for d, t, ti, k, imp, s in TYPED]


RANK = {"data/news/events.csv": 0, "federalreserve.gov calendar": 1, "census.gov economic indicator calendar": 1}


def merge(groups: list) -> list:
    """Dedupe across sources: one row per (date, kind, time) - an FOMC decision from events.csv and from the Fed's own JSON are
    the same event; NFP sub-lines (unemployment rate, hourly earnings) fold into the jobs report. Official sources win."""
    best = {}
    for rows in groups:
        for r in rows:
            k = r["kind"]
            key = (r["date"], k, r["time"]) if k in ("speech", "other", "ism", "jolts") else (r["date"], k, r["time"] if k == "fomc" else "")
            if k in ("speech", "other", "ism", "jolts"):
                key = key + (r["title"].lower()[:40],)
            cur = best.get(key)
            src_rank = 0 if "bls.gov" in r["src"] or "events.csv" in r["src"] else RANK.get(r["src"], 2)
            if cur is None or src_rank < cur[0] or (src_rank == cur[0] and r["impact"] == "high" and cur[1]["impact"] != "high"):
                best[key] = (src_rank, r)
    rows = [v[1] for v in best.values()]
    # a speech the FF list carries as "<Name> Speaks" next to the Fed's own row for the same person and day: keep the Fed's
    fed_sp = {(r["date"], w) for r in rows if r["kind"] == "speech" and "federalreserve" in r["src"] for w in r["title"].split()[-1:]}
    rows = [r for r in rows if not (r["kind"] == "speech" and "ForexFactory" in r["src"] and
                                    any((r["date"], w) in fed_sp for w in r["title"].split()))]
    return sorted(rows, key=lambda r: (r["date"], r["time"] or "99:99", r["impact"] != "high", r["title"]))


def build(today: dt.date | None = None, days: int = 14, fetch=http_get, offline: bool = False, events_path: str = EVENTS) -> dict:
    today = today or dt.datetime.now(ET).date()
    end = today + dt.timedelta(days=days - 1)
    src, groups = {}, []
    off = official_rows(events_path)
    groups.append(off)
    src["events_csv"] = {"ok": bool(off), "rows": len(off), "note": "CPI / NFP / PPI / FOMC (bls.gov, federalreserve.gov via the PC)"}
    for name, url, fn in (("federal_reserve", FED_URL, fed_rows), ("census", CENSUS_URL, census_rows), ("forexfactory", FF_URL, ff_rows)):
        if offline:
            src[name] = {"ok": False, "rows": 0, "url": url, "error": "offline run"}
            continue
        try:
            rows = fn(fetch(url))
            groups.append(rows)
            src[name] = {"ok": True, "rows": len(rows), "url": url}
        except Exception as e:  # noqa: BLE001
            src[name] = {"ok": False, "rows": 0, "url": url, "error": f"{e.__class__.__name__}: {str(e)[:120]}"}
    if not (src["federal_reserve"]["ok"] and src["census"]["ok"]):
        groups.append(typed_rows())
        src["typed"] = {"ok": True, "rows": len(TYPED), "note": "official Dec 2026 - Jan 2027 dates typed in 2026-12-02 (a source failed)"}
    cl = claims_rows(today, end)
    groups.append(cl)
    src["claims_derived"] = {"ok": True, "rows": len(cl)}
    a, z = today.isoformat(), end.isoformat()
    rows = [r for r in merge(groups) if a <= r["date"] <= z]
    return {"v": 1, "kind": "econ-calendar", "built": dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M ET"), "from": a, "to": z,
            "tz": "ET", "sources": src, "events": rows,
            "note": "US events that move NQ. High = CPI, jobs report, FOMC, retail sales, GDP / PCE, the Fed Chair. Times ET."}


def write(rec: dict, paths=(OUT, OUT_WEB)) -> list:
    done = []
    for p in paths:
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, p)
        done.append(p)
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    rec = build(days=a.days, offline=a.offline)
    for k, v in rec["sources"].items():
        print(f"  {k:<16} {'ok ' if v['ok'] else 'NO '} {v['rows']:>3} rows" + (f"  ({v['error']})" if v.get("error") else ""))
    for r in rec["events"]:
        print(f"  {r['date']} {r['time'] or '--:--'} {r['impact']:<6} {r['title']}")
    if not a.dry_run:
        for p in write(rec):
            print(f"wrote {os.path.relpath(p, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
