"""Data hub 03, Event clock (day-1220-hubs-events, owner 12-20: "make each one look better with more information").

    python -X utf8 tools/hubs/events_build.py              fetch the free calendars, rebuild -> tools/web_public/nq/hubs/events.json
    python -X utf8 tools/hubs/events_build.py --offline    no network: the official calendar + the old file's feed rows

What it writes (public: no $ figure, no account word, no bot name):
  events    every US release from today (ET) for 5 weeks: date, time ET, title, impact high | medium | low, kind, and, when the free
            week feed carries them, its lines with forecast / previous / actual ("lines": [{t, f, p, a}]). Official dates come from
            tools/econ_calendar.py (data/news/events.csv = bls.gov / federalreserve.gov, the Fed's own calendar, census.gov, derived
            jobless claims); the ForexFactory week JSON (free, no key; the feed engine/news.py and econ_calendar.py already read)
            adds the medium / low rows and the forecast / previous numbers. That feed has no actual figure, so "a" stays empty unless a
            later feed carries one: the page says so instead of guessing.
  week      the next 7 days (ET): how many high / medium / low releases each day, a 0..1 load (high 3, medium 2, low 1, full at 9),
            a market holiday when the feed says so. The page draws it as the heat ring.
  reactions NQ futures' move after past releases of the same kind, from nq/hubs/news.json (tools/hubs/build_news.py, the event study
            on NQ 1m/5m futures bars): typical (median) and 1-in-5 (p80) first-5-minute and first-hour runs in points, how often the
            first 5-minute move continued / held / faded by the hour, how many releases. Points only: the $ lines in news.json are
            never copied.
  headline  one plain sentence for the shared strip: the next high-impact release and the busiest day of the week.
A failed fetch keeps the old file's feed rows (still inside the window) and says so in "feed"; the page shows the file's age.
Run nightly by tools/hubs/nightly.py (step "datahubs"); checked by tests/test_events_build.py. Nothing here imports the bot.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import econ_calendar as EC  # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "events.json")
NEWS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "news.json")
ET = EC.ET
DAYS = 35
W = {"high": 3, "medium": 2, "low": 1}
BANNED = re.compile(r"\$|\bbalance|\bprofit|\bpayout|\bdrawdown|\bfunded\b|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ)\b", re.I)
KIND_NAME = {"cpi": "CPI", "nfp": "Jobs report", "ppi": "PPI", "fomc": "Fed decision", "fomc_pc": "Fed press conference",
             "claims": "Jobless claims", "ism_m": "ISM manufacturing", "ism_s": "ISM services"}


def clean(s, n: int = 90) -> str:
    s = re.sub(r"\s+", " ", str(s if s is not None else "")).strip()[:n]
    return "" if BANNED.search(s) else s


def react_kind(kind: str, title: str):
    """The news.json kind whose past NQ moves describe this release (None = no study for it)."""
    t = title or ""
    if kind == "fomc":
        return "fomc_pc" if re.search(r"press conference", t, re.I) else ("fomc" if not re.search(r"minutes", t, re.I) else None)
    if kind == "ism":
        return "ism_m" if re.search(r"manufactur", t, re.I) else "ism_s" if re.search(r"services|non-?manufactur", t, re.I) else None
    return kind if kind in ("cpi", "nfp", "ppi", "claims") else None


def feed_rows(raw: bytes) -> list:
    """The free week feed -> every USD row (High / Medium / Low; Holiday kept as a day note) with forecast / previous / actual."""
    out = []
    for e in json.loads(raw.decode("utf-8-sig")) or []:
        if str(e.get("country")) != "USD":
            continue
        imp = str(e.get("impact") or "")
        if imp not in ("High", "Medium", "Low", "Holiday"):
            continue
        try:
            t = dt.datetime.fromisoformat(str(e["date"])).astimezone(ET)
        except (KeyError, ValueError):
            continue
        title = clean(e.get("title"))
        if not title:
            continue
        out.append({"date": t.date().isoformat(), "time": t.strftime("%H:%M"), "title": title, "impact": imp.lower(),
                    "f": clean(e.get("forecast"), 16), "p": clean(e.get("previous"), 16), "a": clean(e.get("actual"), 16)})
    return out


def merge(official: list, feed: list) -> tuple:
    """Official rows first; each feed line joins the official row of the same day + time + kind (CPI m/m, core CPI ... -> the CPI
    row), else stands as its own row with the feed's impact. -> (rows, holidays {date: title})."""
    rows, hol = [], {}
    for r in official:
        title = clean(r.get("title"))
        if not title:
            continue
        rows.append({"date": r["date"], "time": r.get("time") or "", "title": title, "impact": r.get("impact") or "medium",
                     "kind": r.get("kind") or "other", "src": "official" if "ForexFactory" not in str(r.get("src")) else "feed", "lines": []})
    for f in feed:
        if f["impact"] == "holiday":
            hol[f["date"]] = f["title"]
            continue
        k = EC.kind_of(f["title"])[0]
        hit = None
        for r in rows:
            if r["date"] != f["date"] or r["time"] != f["time"]:
                continue
            if r["title"].lower() == f["title"].lower() or (k != "other" and k not in ("speech",) and r["kind"] == k):
                hit = r
                break
        line = {"t": f["title"], "f": f["f"], "p": f["p"], "a": f["a"]}
        if hit is not None:
            if not any(x["t"] == line["t"] for x in hit["lines"]):
                hit["lines"].append(line)
            if W[f["impact"]] > W.get(hit["impact"], 0) and hit["src"] == "feed":
                hit["impact"] = f["impact"]
            continue
        rows.append({"date": f["date"], "time": f["time"], "title": f["title"], "impact": f["impact"], "kind": k, "src": "feed",
                     "lines": [line] if (line["f"] or line["p"] or line["a"]) else []})
    for r in rows:
        r["react"] = react_kind(r["kind"], r["title"])
        if not r["lines"]:
            r.pop("lines")
        if not r["react"]:
            r.pop("react")
    rows.sort(key=lambda r: (r["date"], r["time"] or "99:99", -W.get(r["impact"], 0), r["title"]))
    return rows, hol


def reactions(news: dict) -> dict:
    """news.json kinds -> points only (never its $ lines)."""
    out = {}
    for k, v in ((news or {}).get("kinds") or {}).items():
        if k not in KIND_NAME or not isinstance(v, dict):
            continue
        m5, m60, c = v.get("mv5") or {}, v.get("mv60") or {}, v.get("cont") or {}
        if not m5.get("n"):
            continue
        r = {"name": KIND_NAME[k], "n": int(m5.get("n") or 0), "m5": round(float(m5.get("med_pts") or 0)), "p5": round(float(m5.get("p80_pts") or 0))}
        if m60.get("n"):
            r.update({"m60": round(float(m60.get("med_pts") or 0)), "p60": round(float(m60.get("p80_pts") or 0))})
        if c.get("n"):
            r.update({"cont": round(float(c.get("continues") or 0)), "hold": round(float(c.get("holds") or 0)), "fade": round(float(c.get("fades") or 0))})
        if v.get("settle_med") is not None:
            r["settle"] = round(float(v["settle_med"]))
        out[k] = r
    return out


def week(rows: list, hol: dict, today: dt.date) -> list:
    out = []
    for i in range(7):
        d = today + dt.timedelta(days=i)
        ds = d.isoformat()
        n = {"high": 0, "medium": 0, "low": 0}
        for r in rows:
            if r["date"] == ds:
                n[r["impact"]] = n.get(r["impact"], 0) + 1
        load = min(1.0, (3 * n["high"] + 2 * n["medium"] + n["low"]) / 9.0)
        top = next((r["title"] for r in rows if r["date"] == ds and r["impact"] == "high"), "") or \
            next((r["title"] for r in rows if r["date"] == ds and r["impact"] == "medium"), "")
        row = {"date": ds, "wd": d.strftime("%a"), "high": n["high"], "medium": n["medium"], "low": n["low"], "load": round(load, 2), "top": top}
        if ds in hol:
            row["holiday"] = hol[ds]
        out.append(row)
    return out


def _md(ds: str) -> str:
    d = dt.date.fromisoformat(ds)
    return d.strftime("%a %b ") + str(d.day)


def _clock(t: str) -> str:
    h, m = (int(x) for x in (t or "0:0").split(":"))
    return f"{(h + 11) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}"


def headline(rows: list, wk: list, now: dt.datetime) -> str:
    nowk = (now.date().isoformat(), now.strftime("%H:%M"))
    nx = next((r for r in rows if r["impact"] == "high" and (r["date"], r["time"] or "23:59") > nowk), None)
    busy = max(wk, key=lambda d: d["load"]) if wk else None
    parts = []
    if nx:
        parts.append(f"Next big US release: {nx['title']}, {_md(nx['date'])} at {_clock(nx['time'] or '08:30')} ET")
    else:
        parts.append("No big US release on the calendar for the next 5 weeks")
    if busy and busy["load"] > 0:
        parts.append(f"the busiest day of the next 7 is {_md(busy['date'])} ({busy['high']} big, {busy['medium']} medium, {busy['low']} small)")
    else:
        parts.append("the next 7 days are quiet")
    return "; ".join(parts) + "."


def build(old: dict | None, offline: bool = False, now: dt.datetime | None = None, fetch=EC.http_get, news: dict | None = None) -> dict:
    now = now or dt.datetime.now(ET)
    today = now.date()
    end = today + dt.timedelta(days=DAYS - 1)
    raw = {}

    def keep(url, timeout=EC.TIMEOUT):          # econ_calendar fetches the feed too: one request, shared
        if url not in raw:
            raw[url] = fetch(url)
        return raw[url]

    off = EC.build(today=today, days=DAYS, fetch=keep, offline=offline)
    feed, fstat = [], {"ok": False}
    if not offline:
        try:
            feed = feed_rows(keep(EC.FF_URL))
            fstat = {"ok": True, "rows": len(feed), "asof": now.strftime("%Y-%m-%d %H:%M ET")}
        except Exception as e:  # noqa: BLE001
            fstat = {"ok": False, "error": f"{e.__class__.__name__}: {str(e)[:100]}"}
    else:
        fstat = {"ok": False, "error": "offline run"}
    if not fstat["ok"] and old:                  # keep the old file's feed rows that are still ahead
        a = today.isoformat()
        for r in old.get("events") or []:
            if r.get("src") == "feed" and a <= str(r.get("date")) <= end.isoformat():
                for ln in r.get("lines") or [{"t": r.get("title"), "f": "", "p": "", "a": ""}]:
                    feed.append({"date": r["date"], "time": r.get("time") or "", "title": clean(ln.get("t")) or clean(r.get("title")),
                                 "impact": r.get("impact") or "low", "f": ln.get("f", ""), "p": ln.get("p", ""), "a": ln.get("a", "")})
        for d in old.get("week") or []:
            if d.get("holiday") and today.isoformat() <= d["date"]:
                feed.append({"date": d["date"], "time": "", "title": d["holiday"], "impact": "holiday", "f": "", "p": "", "a": ""})
        fstat["asof"] = (old.get("feed") or {}).get("asof") or old.get("asof")
        fstat["kept_old"] = True
    a, z = today.isoformat(), end.isoformat()
    official = [r for r in off.get("events") or [] if "ForexFactory" not in str(r.get("src"))]
    rows, hol = merge(official, [f for f in feed if a <= f["date"] <= z])
    rows = [r for r in rows if a <= r["date"] <= z]
    wk = week(rows, hol, today)
    if news is None:
        try:
            with open(NEWS, encoding="utf-8") as fh:
                news = json.load(fh)
        except (OSError, ValueError):
            news = {}
    rx = reactions(news)
    if not rx and old:
        rx = old.get("reactions") or {}
    return {"id": "events", "title": "Event clock", "asof": now.strftime("%Y-%m-%dT%H:%M ET"), "from": a, "to": z,
            "headline": headline(rows, wk, now), "feed": fstat,
            "sources": {k: bool(v.get("ok")) for k, v in (off.get("sources") or {}).items()},
            "events": rows, "week": wk, "reactions": rx,
            "react_src": "NQ futures 1m/5m bars at past releases (nq/hubs/news.json, " + str((news or {}).get("asof") or "older file") + ")",
            "note": "Times ET. Impact: high = can swing NQ hard, medium = often moves it, low = rarely. Forecast and previous come from a "
                    "free week calendar; it has no actual figure."}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    old = None
    try:
        with open(a.out, encoding="utf-8") as fh:
            old = json.load(fh)
    except (OSError, ValueError):
        old = None
    rec = build(old, offline=a.offline)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, a.out)
    print(f"events.json: {len(rec['events'])} releases {rec['from']} -> {rec['to']}, feed {'ok' if rec['feed'].get('ok') else 'kept old / none'}; "
          + rec["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
