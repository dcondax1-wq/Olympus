"""Data hub `headlines` (wave 12-26, lane d-news): official US releases as they land, and how loud each one was for NQ.

  releases  the real release days since 2021-10-18 (where the NQ 5-minute bars start), 17 kinds, each at its own fixed ET minute:
              alfred.stlouisfed.org release dates   CPI, jobs report, PPI, GDP, PCE, retail sales, jobless claims, JOLTS, durable goods,
                                                    industrial production, new home sales, trade balance, wages (employment cost index)
              federalreserve.gov/json/calendar.json Fed decision, Fed minutes, Beige Book, Fed Chair speeches (their announced start time)
            ALFRED also lists days on which only old numbers were revised; clean() keeps the one scheduled print of a month. BEA's feed
            corrects a release time where it gives one.
  loud      NQ's high to low in the first 5 minutes after the release, divided by the median of the same 5 minutes on the last 60
            weekdays with nothing in this list at that minute (so 1.0 = a normal morning, 4.0 = four times a normal one). Prices are NQ
            futures bars in data/ only. `after` = the same over 60 minutes. `pct` = where NQ was after 5 and 60 minutes, in %.
  base      the same number on those quiet days: how often is a minute with NO release twice as loud as normal?
  landed    the newest official items with their own first sentence and time (BEA, Census and Federal Reserve feeds).
  up next   official days still to come (Fed calendar, Census calendar) in the next 14 days.

    python -X utf8 tools/hubs/headlines_build.py [--offline] [--out PATH]
bls.gov and dol.gov refuse automatic readers, so nothing is asked there. Free official sources, generic User-Agent, a pause between requests; a
failed fetch keeps the last good part. No account file, no bot import. Checked by tests/test_w26_d-news.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import email.utils
import html
import json
import os
import re
import statistics
import sys

try:
    from tools.hubs import earnings_build as E
    from tools.hubs import fedvoice_build as F
except ImportError:
    import earnings_build as E  # type: ignore
    import fedvoice_build as F  # type: ignore

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "headlines.json")
ET, UTC = E.ET, E.UTC
ALFRED = "https://alfred.stlouisfed.org/release/downloaddates?rid={rid}&ff=txt"
BEA = "https://apps.bea.gov/rss/rss.xml"
SCHED = "https://www.census.gov/economic-indicators/calendar-listview.html"
EVENTS = os.path.join(ROOT, "data", "news", "events.csv")                 # the repo's copy of the bls.gov schedule (CPI, jobs, PPI to come)
CENSUS = "https://www.census.gov/economic-indicators/indicator.xml"
FEDALL = F.FED + "/feeds/press_all.xml"
FIRST = "2021-10-18"
QUIET_N = 60
# id: (name, plain words, ET time, ALFRED release id or 0, ordering when two land in the same minute: the smaller owns it)
KINDS = {
    "fomc": ("Fed decision", "The Fed sets the interest rate", "14:00", 0, 1),
    "cpi": ("CPI", "Consumer inflation", "08:30", 10, 2),
    "jobs": ("Jobs report", "Jobs added and unemployment", "08:30", 50, 3),
    "ppi": ("PPI", "Prices businesses pay", "08:30", 46, 4),
    "pce": ("PCE", "The Fed's own inflation number", "08:30", 54, 5),
    "gdp": ("GDP", "How fast the economy grew", "08:30", 53, 6),
    "retail": ("Retail sales", "What shoppers spent", "08:30", 9, 7),
    "wages": ("Wages (ECI)", "What workers cost", "08:30", 11, 8),
    "minutes": ("Fed minutes", "Notes of the last Fed meeting", "14:00", 0, 9),
    "chair": ("Fed Chair speaks", "A speech or testimony", "", 0, 10),
    "claims": ("Jobless claims", "New unemployment filings, weekly", "08:30", 180, 14),
    "jolts": ("Job openings", "JOLTS: open positions", "10:00", 192, 11),
    "durable": ("Durable goods", "Big orders to factories", "08:30", 95, 12),
    "trade": ("Trade balance", "Exports and imports", "08:30", 51, 13),
    "homes": ("New home sales", "New houses sold", "10:00", 97, 15),
    "output": ("Industrial output", "What factories made", "09:15", 13, 16),
    "beige": ("Beige Book", "The Fed's look around the regions", "14:00", 0, 17),
}


# ALFRED days that were table updates, not a GDP report; and the 2025 shutdown, when BEA moved PCE to other days and hours:
# those two come from BEA's own release pages (FIXED)
DROP = {"gdp": {"2022-10-06", "2024-10-02"}}
UNSURE = {"pce": ("2025-10-01", "2026-02-15")}
# past days read once on the official pages: bea.gov/news/2025 and /2026 "embargoed until" lines; federalreserve.gov beigebook2023xx / 2024xx
FIXED = {"pce": [[d, "10:00", ""] for d in ("2025-12-05", "2026-01-22")],
         "beige": [[d, "14:00", ""] for d in (
             "2023-01-18", "2023-03-08", "2023-04-19", "2023-05-31", "2023-07-12", "2023-09-06", "2023-10-18", "2023-11-29",
             "2024-01-17", "2024-03-06", "2024-04-17", "2024-05-29", "2024-07-17", "2024-09-04", "2024-10-23", "2024-12-04")]}


def merge_repo(days: list, repo: list) -> list:
    """the repo's own copy of the bls.gov schedule wins in every month it covers (it knows both prints of a doubled month)"""
    months = {d[:7] for d in repo}
    return sorted({d for d in days if d[:7] not in months} | {d for d in repo if d >= FIRST})


def clean(kind: str, days: list) -> list:
    """ALFRED's days -> the scheduled prints. A second day in the same month is a revision of old numbers: a jobs print is on a Friday, the
    advance durable goods report comes late in the month, everything else is the entry nearest to the kind's usual day of the month."""
    days = sorted(d for d in set(days) if d >= FIRST and dt.date.fromisoformat(d).weekday() < 5)
    if kind == "claims":
        return days
    if kind == "durable":
        days = [d for d in days if int(d[8:]) >= 22]
    a, z = UNSURE.get(kind, ("9", "0"))
    days = [d for d in days if d not in DROP.get(kind, ()) and not a <= d <= z]
    usual = statistics.median(int(d[8:]) for d in days) if days else 15
    by = {}
    for d in days:
        by.setdefault(d[:7], []).append(d)
    out = []
    for m, v in sorted(by.items()):
        if len(v) > 1 and int(v[-1][8:]) - int(v[0][8:]) < 21 or kind in ("cpi", "ppi", "retail", "output"):
            fri = [d for d in v if dt.date.fromisoformat(d).weekday() == 4] if kind == "jobs" else []
            v = [min(fri or v, key=lambda d: (abs(int(d[8:]) - usual), d))]
        out += v
    return out


def alfred_days(txt: str) -> list:
    return re.findall(r"^\d{4}-\d\d-\d\d", txt, re.M)


def hm(s: str) -> str:
    """'2:00 p.m.' -> '14:00' ('' when it is not a clock time)"""
    m = re.match(r"\s*(\d{1,2}):(\d\d)\s*([ap])\.?m", s or "", re.I)
    if not m:
        return ""
    return f"{int(m.group(1)) % 12 + (12 if m.group(3).lower() == 'p' else 0):02d}:{m.group(2)}"


def fed_events(cal: list) -> list:
    """the Fed's calendar file -> [kind, iso day, HH:MM, title]"""
    out = []
    for e in cal:
        ti, ty = (e.get("title") or "").strip(), e.get("type")
        t = hm(e.get("time"))
        k = ("minutes" if ti == "FOMC Minutes" else "fomc" if ti.lower() == "fomc meeting" else "beige" if ti == "Beige Book" else
             "chair" if ty in ("Speeches", "Testimony") and re.search(r"- Chair(?:man)? (?!for)", ti) else "")
        if not k or not t or not e.get("month"):
            continue
        for x in str(e.get("days") or "").split(","):
            if x.strip().isdigit():
                out.append([k, f"{e['month']}-{int(x):02d}", t, html.unescape(re.sub(r"<[^>]+>", "", html.unescape(e.get("description") or ""))).strip()[:80]
                            if k == "chair" else ""])
    return out


def feed(txt: str, src: str) -> list:
    out = []
    for it in re.findall(r"<item.*?</item>", txt, re.S):
        g = lambda t: html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(rf"<{t}[^>]*>(.*?)</{t}>", it, re.S) or [0, ""])[1])).strip()  # noqa: E731,B023
        try:
            t = email.utils.parsedate_to_datetime(g("pubDate").replace("EST", "-0500").replace("EDT", "-0400")).astimezone(ET)
        except (TypeError, ValueError, IndexError):
            continue
        x = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(g("description")))).strip()
        m = re.match(r"(.{40,420}?[a-z0-9%)][.])(?=\s+[A-Z]|$)", x)
        out.append({"t": t.isoformat(timespec="minutes"), "src": src, "h": re.sub(r"\s+", " ", g("title"))[:110],
                    "x": (m.group(1) if m else x[:420]).replace(" , ", ", "), "url": g("link")})
    return out


def census_next(page: str) -> list:
    """the Census release calendar -> [[kind, iso day, HH:MM]]"""
    t = re.sub(r"(\s*\|\s*)+", "|", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "|", page)))
    out = []
    for name, day, clock in re.findall(r"\|([^|]{8,120})\|([A-Z][a-z]+ \d+, \d{4})\|(\d+:\d\d [AP]M)\|", t):
        k = ("retail" if name.startswith("Advance Monthly Sales") else "durable" if name.startswith("Advance Report on Durable") else
             "homes" if name.startswith("New Residential Sales") else "trade" if name.startswith("U.S. International Trade in Goods") else "")
        if k:
            out.append([k, dt.datetime.strptime(day, "%B %d, %Y").date().isoformat(), hm(clock.replace("AM", "am").replace("PM", "pm"))])
    return out


def repo_next(path: str, today: str) -> list:
    out = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                k = next((k for rx, k in (("CPI", "cpi"), ("Non-Farm", "jobs"), ("PPI", "ppi")) if r["event"].startswith(rx)), "")
                if k and r["date"] >= today:
                    out.append([k, r["date"], r["time_et"]])
    except OSError:
        pass
    return out


def clip(s: str) -> str:
    """one plain sentence: no brackets, no 'according to ... released today by', never cut inside a word"""
    s = re.sub(r"\s*\([^)]*\)\*?", "", s)
    s = re.sub(r",? according to (?:(?!, ).){0,60}? released today by the U\.?S?\.? ?Bur.*$", ".", s)
    return s if len(s) <= 230 else re.sub(r"[\s,;]+\S*$", "", s[:226]) + " ..."


# ---------------------------------------------------------------- how loud
class Loud:
    def __init__(self, bars: dict, busy: dict):
        self.b, self.busy, self.memo = bars, busy, {}

    def win(self, d: dt.date, t: str, n: int):
        """n five-minute bars from t ET: (range, first open, last close, the day's real price) or None"""
        b = self.b
        a = int(dt.datetime(d.year, d.month, d.day, int(t[:2]), int(t[3:]), tzinfo=ET).timestamp()); a -= a % 300
        ix = [b["ix"].get(a + 300 * k) for k in range(n)]
        if ix[0] is None or sum(i is None for i in ix) > n // 6:
            return None
        ix = [i for i in ix if i is not None]
        return (max(b["h"][i] for i in ix) - min(b["l"][i] for i in ix), b["o"][ix[0]], b["c"][ix[-1]], b["o"][ix[0]] - b["adj"][ix[0]])

    def quiet(self, d: dt.date, t: str, n: int):
        """the same window on the last QUIET_N weekdays BEFORE d with nothing on the list at that minute -> their ranges"""
        key = (d, t, n)
        if key not in self.memo:
            out, x = [], d
            for _ in range(QUIET_N * 4):
                x -= dt.timedelta(days=1)
                if x.weekday() < 5 and t not in self.busy.get(x.isoformat(), ()):
                    w = self.win(x, t, n)
                    if w and w[0] > 0:
                        out.append(w[0])
                        if len(out) >= QUIET_N:
                            break
            self.memo[key] = out
        return self.memo[key]

    def score(self, d: dt.date, t: str):
        w5, w60 = self.win(d, t, 1), self.win(d, t, 12)
        if not w5 or not w60:
            return None
        q5, q60 = self.quiet(d, t, 1), self.quiet(d, t, 12)
        if len(q5) < 20 or len(q60) < 20:
            return None
        return {"pts": round(w5[0], 1), "loud": round(w5[0] / statistics.median(q5), 2), "after": round(w60[0] / statistics.median(q60), 2),
                "p5": round((w5[2] - w5[1]) / w5[3] * 100, 2), "p60": round((w60[2] - w60[1]) / w60[3] * 100, 2)}


LAST = 8                                                                   # "about N points" = the middle of this many latest releases of the kind


def forecast_check(ev: list, need: int = LAST) -> dict:
    """is 'about N points' any good? For each release: guess = the middle of the `need` releases of its kind BEFORE it, in points high to low.
    Right = the real move was between half and double the guess; `plain` = the same for guessing that minute's normal quiet size."""
    past, n, ok, plain, over = {}, 0, 0, 0, 0
    for e in ev:
        v = past.setdefault(e["k"], [])
        if len(v) >= need and e["loud"] > 0 and statistics.median(v[-need:]) > 0:
            r = e["pts"] / statistics.median(v[-need:])
            n += 1; ok += 0.5 <= r <= 2; over += r > 2; plain += 0.5 <= e["loud"] <= 2
        v.append(e["pts"])
    return {"n": n, "ok": ok, "over": over, "plain": plain}


def build(old: dict | None, offline: bool = False, now: dt.datetime | None = None, cache: str = "", get=None, bars: dict | None = None) -> dict:
    now = now or dt.datetime.now(ET)
    today, old, src = now.date(), old or {}, {}
    get = get or (lambda u, ua="": F.cached(u, cache, ua))
    dates = {k: list(v) for k, v in (old.get("dates") or {}).items()}      # kind -> [[day, HH:MM, note]]
    landed = old.get("landed") or []
    if not offline:
        for k, (_, _, t, rid, _) in KINDS.items():
            if not rid:
                continue
            try:
                ds = clean(k, alfred_days(get(ALFRED.format(rid=rid), "python-urllib")))
                ds = merge_repo(ds, [d for kk, d, _ in repo_next(EVENTS, FIRST) if kk == k and d <= today.isoformat()])
                if len(ds) < 10:
                    raise ValueError("too few days")
                dates[k] = [[d, t, ""] for d in ds]
            except Exception as e:  # noqa: BLE001 - one source failing never stops the rest
                src[k] = f"kept old ({e})"[:120]
        src["alfred"] = "ok" if not src else "partly kept"
        try:
            ev = fed_events(json.loads(get(F.CAL))["events"])
            pg = get(F.MEET)                                                 # 2023 and 2024 are missing in the calendar file: the meeting page has them
            have = {(k, d) for k, d, _, _ in ev}
            for m in sorted(set(re.findall(r"pressreleases/monetary(\d{8})a\.htm", pg))):
                d = f"{m[:4]}-{m[4:6]}-{m[6:]}"
                if ("fomc", d) not in have and d != "2025-08-22":           # that day was the yearly goals paper, not a decision
                    ev.append(["fomc", d, "14:00", ""])
            ev += [["fomc", d, "14:00", ""] for d in F.R.fomc_calendar(pg) if d > today.isoformat() and ("fomc", d) not in have]
            for m in re.findall(r"Released ([A-Z][a-z]+ \d+, \d{4})", pg):
                d = dt.datetime.strptime(m, "%B %d, %Y").date().isoformat()
                if ("minutes", d) not in have:
                    ev.append(["minutes", d, "14:00", ""])
            for k in ("fomc", "minutes", "beige", "chair"):
                rows = sorted([d, t, n] for kk, d, t, n in ev if kk == k and d >= FIRST)
                if rows:
                    dates[k] = rows
            src["fed calendar"] = "ok"
        except Exception as e:  # noqa: BLE001
            src["fed calendar"] = f"kept old ({e})"[:120]
        got = []
        for url, name in ((BEA, "BEA"), (CENSUS, "Census"), (FEDALL, "Federal Reserve")):
            try:
                got += feed(get(url), name); src[name] = "ok"
            except Exception as e:  # noqa: BLE001
                src[name] = f"kept old ({e})"[:120]; got += [x for x in landed if x["src"] == name]
        for x in got:                                                        # BEA's own clock wins over the usual minute
            k = "pce" if x["h"].startswith("Personal Income and Outlays") else "gdp" if re.match(r"GDP \(|GDP, \(", x["h"]) else ""
            for r in dates.get(k, []):
                if r[0] == x["t"][:10] and x["t"][11:15] != r[1][:4]:
                    r[1] = x["t"][11:16]
        got = [dict(x, x=clip(x["x"])) for x in got if x["t"] <= now.isoformat()]
        landed = sorted(got, key=lambda x: x["t"], reverse=True)[:14]
    else:
        src = {"all": "offline (kept)"}
    for k, rs in FIXED.items():
        have = {r[0] for r in dates.get(k, [])}
        dates[k] = sorted(dates.get(k, []) + [r for r in rs if r[0] not in have])
    soon = old.get("soon") or []
    if not offline:
        try:
            soon = census_next(get(SCHED)); src["Census schedule"] = "ok"
        except Exception as e:  # noqa: BLE001
            src["Census schedule"] = f"kept old ({e})"[:120]
    for k, d, t in soon + repo_next(EVENTS, today.isoformat()):
        if d >= today.isoformat() and not any(r[0] == d for r in dates.get(k, [])):
            dates.setdefault(k, []).append([d, t, ""])
    # what is on the list at each minute
    busy = {}
    for k, rs in dates.items():
        for d, t, _ in rs:
            busy.setdefault(d, set()).add(t)
    if bars is None:
        bars = F.bars5()
    L = Loud(bars, busy)
    slot = {}
    for k, rs in dates.items():
        for d, t, note in rs:
            if d <= today.isoformat():
                slot.setdefault((d, t), []).append((KINDS[k][4], k, note))
    ev = []
    for (d, t), ks in sorted(slot.items()):
        ks.sort()
        s = L.score(dt.date.fromisoformat(d), t)
        if s:
            ev.append({"d": d, "t": t, "k": ks[0][1], **({"with": [x[1] for x in ks[1:]]} if len(ks) > 1 else {}), **({"note": ks[0][2]} if ks[0][2] else {}), **s})
    # quiet minutes: the same measure where nothing was due
    q, x = [], dt.date.fromisoformat(FIRST) + dt.timedelta(days=100)
    while x < today:
        if x.weekday() < 5:
            for t in ("08:30", "10:00", "14:00"):
                if t not in busy.get(x.isoformat(), ()):
                    s = L.score(x, t)
                    if s:
                        q.append(s["loud"])
        x += dt.timedelta(days=1)
    kinds = []
    for k, (name, what, t, _, _) in KINDS.items():
        v = [e for e in ev if e["k"] == k]
        if not v:
            continue
        ls = sorted(e["loud"] for e in v)
        near = [e["pts"] for e in v[-LAST:]]                                  # high to low in points, the latest releases of this kind
        kinds.append({"id": k, "now": round(statistics.median(near)), "near": [round(min(near)), round(max(near))], "near_n": len(near), "name": name, "what": what, "time": t or "varies", "n": len(v), "loud": round(statistics.median(ls), 2),
                      "hi": round(ls[int(0.9 * (len(ls) - 1))], 2), "after": round(statistics.median(e["after"] for e in v), 2),
                      "pts": round(statistics.median(e["pts"] for e in v), 1), "x2": sum(a >= 2 for a in ls),
                      "up60": sum(e["p60"] > 0 for e in v), "go": sum((e["p5"] > 0) == (e["p60"] > e["p5"]) for e in v if e["p5"] and e["p60"] != e["p5"]),
                      "go_n": sum(1 for e in v if e["p5"] and e["p60"] != e["p5"])})
    kinds.sort(key=lambda r: -r["loud"])
    nxt = []
    for k, rs in dates.items():
        nxt += [{"d": d, "t": t, "k": k} for d, t, _ in rs if today.isoformat() <= d <= (today + dt.timedelta(days=21)).isoformat()
                and f"{d}T{t}" > now.isoformat()[:16]]
    d = today                                                                # weekly claims: every Thursday (the Labor Department's rule)
    while (d - today).days <= 14:
        if d.weekday() == 3 and f"{d}T08:30" > now.isoformat()[:16] and not any(n["d"] == d.isoformat() and n["k"] == "claims" for n in nxt):
            nxt.append({"d": d.isoformat(), "t": "08:30", "k": "claims", "rule": 1})
        d += dt.timedelta(days=1)
    nxt.sort(key=lambda r: (r["d"], r["t"]))
    out = {"id": "headlines", "asof": now.isoformat(timespec="seconds"),
           "source": "Release days: ALFRED (St. Louis Fed) and federalreserve.gov. News: BEA, Census, Federal Reserve feeds. Moves: NQ futures 5-minute bars",
           "method": "Loud = NQ's high to low in the first 5 minutes / the usual size of those same 5 minutes on the last 60 weekdays without a release.",
           "data_day": ev[-1]["d"] if ev else None, "kinds": kinds, "events": ev, "dates": {k: [r for r in v] for k, v in dates.items()}, "landed": landed,
           "soon": soon, "next": nxt[:14], "base": {"n": len(q), "x2": sum(a >= 2 for a in q), "p90": round(sorted(q)[int(0.9 * (len(q) - 1))], 2) if q else None},
           "check": forecast_check(ev), "loud_check": forecast_check([e for e in ev if e["k"] in {k["id"] for k in kinds if k["loud"] >= 2.5}]),
           "sources": src}
    if kinds:
        k, lo = kinds[0], kinds[-1]
        out["headline"] = (f"{k['name']} is the loudest: NQ's first 5 minutes are usually {k['loud']:.1f}x a normal one. "
                           f"{lo['name']} is close to silent ({lo['loud']:.1f}x).")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true"); ap.add_argument("--out", default=OUT); ap.add_argument("--cache", default="")
    a = ap.parse_args(argv)
    old = None
    for p in (a.out, OUT):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                old = json.load(fh)
            break
    out = build(old, offline=a.offline, cache=a.cache)
    if not out["events"]:
        print("headlines: no release measured, the file on disk stays"); return 1
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"headlines: {len(out['events'])} releases, {len(out['kinds'])} kinds, {os.path.getsize(a.out) // 1024} KB, base {out['base']}, {out['sources']}")
    print(out["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
