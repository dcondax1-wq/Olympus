"""Data hubs 07 Twin days + 09 Earnings radar, the day-1220-hubs-twins upgrade (owner 12-20: "What else can you do to all the data hubs
to make each one look better with more information?"). Offline: fixtures, no network.

  a. twin_days_build: each twin carries its weekday, its own move / range in points, that day's releases (events.csv + the heavyweights'
     report dates), the next session's direction (up / flat / down, flat = under a tenth of a normal day's range); the verdict bar counts;
     the walk-forward score keeps the last 20 calls one by one, the last 60 and the rate by agreement (5-0 / 4-1 / 3-2); one plain headline
  b. earnings_build: SEC XBRL earnings per share -> one value a quarter (a Q4 = the year minus its 3 quarters, the latest filing wins);
     each report matched to its quarter with "grew vs a year earlier"; before / after the bell + the usual time from the filing times; the
     hand-kept index weights; the 13-week season; one plain headline
  c. the committed data files carry the new fields (and no $ / account word / bot name)
  d. the pages: twins.html has the scrub chart, verdict bar, hit dots, twin chips + twins.css; earnings.html has the season band +
     earnings.css; the scene modules build these with textContent (no innerHTML from data), have touch + mouse scrub, sleep-safe

    python -X utf8 -m tests.test_hubs_twins_earnings        # < 10 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import twin_days_build as T  # noqa: E402
from tools.hubs import earnings_build as E  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
HUBS = os.path.join(WEB, "renaissance", "hubs")
BANNED = re.compile(r"\$\s?\d|\bbalance|\bprofit\b(?! per share)|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)
RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


# ------------------------------------------------------------------ a. twin days
def sessions():
    et = ZoneInfo("America/New_York")
    rows, day, n = [], dt.date(2024, 1, 2), 0
    while n < 160:
        if day.weekday() < 5:
            start = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(18, 0), et)
            base, shape = 100 + n * 0.5, n % 4
            for k in range(92):
                t = start + dt.timedelta(minutes=15 * k)
                if t.hour == 17:
                    continue
                x = k / 92
                c = base + [10 * x, -10 * x, 10 * (1 - abs(2 * x - 1)), -0.3 * x][shape]
                rows.append((int(t.timestamp()), c, c + 2, c - 2, c))
            n += 1
        day += dt.timedelta(days=1)
    return T.sessions_from_bars(rows)


def a_twins():
    sess = sessions()
    ev = {sess[i]["d"]: ["CPI", "NVDA report"] for i in range(0, len(sess), 4)}
    d = T.build(sess, 5, do_score=True, events=ev)
    tw = d["twins"]
    check("a. each twin: weekday, own move + range in points, next direction", all(t["dow"] in ("Mon", "Tue", "Wed", "Thu", "Fri")
          and isinstance(t["day_pts"], int) and t["day_rng"] > 0 and t["next_dir"] in ("up", "flat", "down") for t in tw), tw[0])
    check("a. twins carry that day's releases (a list, max 4)", all(isinstance(t["events"], list) and len(t["events"]) <= 4 for t in tw)
          and any(t["events"] for t in tw) == any(t["d"] in ev for t in tw), [(t["d"], t["events"]) for t in tw])
    flat_ok = all((t["next_dir"] == "flat") == (abs(t["next_move"]) < T.FLAT) for t in tw)
    b = d["verdict"]["bar"]
    check("a. verdict bar: up + flat + down = n; flat = under a tenth of a day's range", flat_ok and b["up"] + b["flat"] + b["down"] == len(tw), b)
    s = d["score"]
    check("a. score: last 20 calls one by one (d, call, real, right)", 0 < len(s["recent"]) <= 20 and all(
        set(r) == {"d", "call", "real", "right"} and r["call"] in ("up", "down") for r in s["recent"]), s["recent"][:2])
    check("a. score: last 60 [hits, tries] and by agreement (5-0 / 4-1 / 3-2) adding up to all tries",
          s["last60"][1] <= 60 and sum(v[1] for v in s["agree"].values()) == s["tries"] and set(s["agree"]) <= {"5-0", "4-1", "3-2"}, s)
    h = d["headline"]
    check("a. one plain headline sentence (context only, no $ / bot word)", isinstance(h, str) and 30 < len(h) < 220 and "context only" in h
          and not BANNED.search(h), h)
    with tempfile.TemporaryDirectory() as tmp:
        ep, jp = os.path.join(tmp, "events.csv"), os.path.join(tmp, "earnings.json")
        with open(ep, "w", encoding="utf-8") as fh:
            fh.write("date,time_et,event,impact,source\n2024-03-12,08:30,CPI (consumer inflation),high,bls.gov\n"
                     "2024-03-20,14:00,FOMC rate decision,high,federalreserve.gov\n2024-03-20,14:30,FOMC press conference,high,federalreserve.gov\n"
                     "2024-03-21,10:00,Some low thing,low,x\n")
        with open(jp, "w", encoding="utf-8") as fh:
            json.dump({"cos": [{"tick": "NVDA", "releases": ["2024-02-21T16:22-05:00"]}]}, fh)
        r = T.read_events(ep, jp)
        check("a. read_events: plain short names, one per kind a day, high impact only, + report dates",
              r.get("2024-03-12") == ["CPI"] and r.get("2024-03-20") == ["Fed decision"] and "2024-03-21" not in r
              and r.get("2024-02-21") == ["NVDA report"], r)
        check("a. read_events: missing files = {}", T.read_events(os.path.join(tmp, "no.csv"), os.path.join(tmp, "no.json")) == {})


# ------------------------------------------------------------------ b. earnings
def concept():
    """EPS facts: quarters of FY2025 (Q1-Q3 as 3-month facts + the year), FY2026 the same; one restated value filed later."""
    U = []
    def q(st, en, v, filed):
        U.append({"start": st, "end": en, "val": v, "filed": filed})
    q("2025-01-01", "2025-03-31", 1.0, "2025-04-30"); q("2025-04-01", "2025-06-30", 1.1, "2025-07-30")
    q("2025-07-01", "2025-09-30", 1.2, "2025-10-29"); q("2025-01-01", "2025-12-31", 4.6, "2026-01-28")
    q("2025-01-01", "2025-06-30", 2.1, "2025-07-30")                                   # a 6-month fact: ignored
    q("2026-01-01", "2026-03-31", 1.5, "2026-04-29"); q("2026-04-01", "2026-06-30", 0.9, "2026-07-29")
    q("2026-04-01", "2026-06-30", 1.0, "2026-10-01")                                   # restated later: the latest filing wins
    q("2026-07-01", "2026-09-30", 1.4, "2026-10-28")
    return {"units": {"USD/shares": U}}


def b_earnings():
    qs = E.quarters(concept())
    ends = [x["end"] for x in qs]
    check("b. quarters: one value a quarter, Q4 = year minus 3 quarters", ends == ["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31",
          "2026-03-31", "2026-06-30", "2026-09-30"] and abs(qs[3]["eps"] - 1.3) < 1e-6 and qs[3]["q4"], qs)
    check("b. quarters: a later filing replaces the old value", next(x for x in qs if x["end"] == "2026-06-30")["eps"] == 1.0, qs)
    e = E.eps_for("2026-07-29", qs)
    check("b. a report -> its quarter + grew vs a year earlier", e and e["q_end"] == "2026-06-30" and e["eps_prev"] == 1.1 and e["grew"] is False
          and e["yoy_pct"] == -9.1, e)
    e2 = E.eps_for("2026-01-28", qs)
    check("b. a Q4 report uses the derived Q4 (marked)", e2 and e2["derived"] and e2["q_end"] == "2025-12-31", e2)
    check("b. no quarter close enough -> None", E.eps_for("2024-01-01", qs) is None)
    check("b. before / after the bell + the usual time (median)", E.bell_of(["2026-01-28T16:04-05:00", "2026-04-29T16:10-04:00", "2026-07-29T16:20-04:00"])
          == {"bell": "after", "usual_at": "16:10"} and E.bell_of(["2026-01-28T07:00-05:00"])["bell"] == "before" and E.bell_of([])["bell"] is None)
    w = E.read_weights()
    check("b. the hand-kept index weights: 8 names, a date, about half of the NQ", len(w["w"]) == 8 and w["asof"] and 35 < sum(w["w"].values()) < 65, w)
    cos = [{"tick": "MSFT", "next": "2027-01-27", "weight": 8.5}, {"tick": "META", "next": "2027-01-28", "weight": 3.8},
           {"tick": "NVDA", "next": "2027-02-24", "weight": 9.5}, {"tick": "X", "next": None}]
    sz = E.season(cos, dt.date(2026, 12, 19))
    check("b. season: 13 Monday weeks, names + combined weight", len(sz) == 13 and sz[0]["wk"] == "2026-12-14"
          and next(x for x in sz if x["ticks"] == ["MSFT", "META"])["weight"] == 12.3 and sum(len(x["ticks"]) for x in sz) == 3, sz)
    h = E.headline({"next": {"tick": "MSFT", "d": "2027-01-27"}, "weight": 50.3, "x_base": 1.4}, cos, dt.date(2026, 12, 19))
    check("b. headline: one plain sentence (weight, next up, how much NQ moves)", "50% of the NQ" in h and "MSFT" in h and "1.4x" in h
          and not BANNED.search(h), h)
    # build() with a fake fetcher: the EPS endpoint is read and matched to the prints
    rows = {"filings": {"recent": {"form": ["8-K"] * 5, "filingDate": ["2025-07-30", "2025-10-29", "2026-01-28", "2026-04-29", "2026-07-29"],
            "acceptanceDateTime": ["2025-07-30T20:05:00.000Z", "2025-10-29T20:05:00.000Z", "2026-01-28T21:05:00.000Z", "2026-04-29T20:05:00.000Z",
                                   "2026-07-29T20:05:00.000Z"], "items": ["2.02"] * 5}, "files": []}}
    seen = []

    def fake(url):
        seen.append(url)
        return json.dumps(concept() if "companyconcept" in url else rows).encode()
    d0 = dt.date(2025, 7, 1)
    days = [d0 + dt.timedelta(days=i) for i in range(400) if (d0 + dt.timedelta(days=i)).weekday() < 5]
    t, o, hh, ll, c, a = [], [], [], [], [], []
    for k, d in enumerate(days):
        for hr in range(9, 17):
            px = 20000.0 + 10 * k + (hr - 15)
            t.append(int(dt.datetime(d.year, d.month, d.day, hr, tzinfo=E.ET).timestamp())); o.append(px); hh.append(px + 5); ll.append(px - 5); c.append(px); a.append(0.0)
    import time as _t
    sl, _t.sleep = _t.sleep, (lambda s: None)
    try:
        r = E.build(None, now=dt.datetime(2026, 8, 20, 12, tzinfo=E.ET), fetcher=fake, bars={"t": t, "o": o, "h": hh, "l": ll, "c": c, "adj": a})
    finally:
        _t.sleep = sl
    co = r["cos"][0]
    check("b. build: only data.sec.gov, the EPS endpoint read", seen and all(u.startswith("https://data.sec.gov/") for u in seen)
          and any("EarningsPerShareDiluted" in u for u in seen), seen[:3])
    check("b. build: prints carry eps, companies carry bell / quarters / weight, summary carries season / weight / headline",
          any(h.get("eps") for h in co["hist"]) and co["bell"] == "after" and co["quarters"] and co.get("weight")
          and len(r["summary"]["season"]) == 13 and r["summary"]["weight"] and isinstance(r["headline"], str), (co.get("bell"), r["summary"].get("weight")))
    check("b. build output: no $ / account word / bot name", not BANNED.search(json.dumps(r)))


# ------------------------------------------------------------------ c. committed files
def c_files():
    tdp, ep = os.path.join(WEB, "nq", "hubs", "twin_days.json"), os.path.join(WEB, "nq", "hubs", "earnings.json")
    td, er = json.loads(read(tdp)), json.loads(read(ep))
    check("c. twin_days.json: headline, verdict bar, twins with events / next_dir, recent calls",
          td.get("headline") and td["verdict"].get("bar") and all("events" in t and "next_dir" in t for t in td["twins"])
          and td.get("score", {}).get("recent"), list(td))
    check("c. earnings.json: headline, season, weight, bell + eps on the prints",
          er.get("headline") and len(er["summary"].get("season") or []) == 13 and er["summary"].get("weight")
          and all(c.get("bell") for c in er["cos"]) and sum(1 for c in er["cos"] for h in c["hist"][-8:] if h.get("eps")) >= 32, list(er))
    check("c. no $ / account word / bot name in either file", not BANNED.search(read(tdp)) and not BANNED.search(read(ep)))


# ------------------------------------------------------------------ d. pages
def d_pages():
    th, tj, tc = read(os.path.join(HUBS, "twins.html")), read(os.path.join(HUBS, "s_twins.js")), read(os.path.join(HUBS, "twins.css"))
    eh, ej, ec = read(os.path.join(HUBS, "earnings.html")), read(os.path.join(HUBS, "s_earnings.js")), read(os.path.join(HUBS, "earnings.css"))
    check("d. twins.html: scrub chart, verdict bar, hit dots, twin chips, twins.css", all(x in th for x in (
        'id="twSvg"', 'id="twRead"', 'id="twVbar"', 'id="twDots"', 'id="twList"', 'href="twins.css')))
    check("d. s_twins.js: touch + mouse scrub (pointer events, capture), glow by similarity, chips pick the 3D path",
          all(x in tj for x in ("'pointerdown'", "'pointermove'", "setPointerCapture", "function glows", "ST.scene.scrub", "ST.scene.pick", "function pick(")))
    check("d. s_twins.js: hit rate from the walk-forward score (recent + agree), events from the file, staleness line",
          all(x in tj for x in ("sc.recent", "sc.agree", "t.events", "ageDays(")))
    check("d. earnings.html: the season band + earnings.css", all(x in eh for x in ('id="erBand"', 'id="erWeight"', 'href="earnings.css')))
    check("d. s_earnings.js: band, report card with 8 mini bars + EPS dot, bell line, weight", all(x in ej for x in (
        "function band(", "function card(", "slice(-8)", "x.eps", "bellTxt(", "c.weight")))
    for nm, js in (("s_twins.js", tj), ("s_earnings.js", ej)):
        code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
        check(f"d. {nm}: no innerHTML (data goes in as text), no URL text, seeded", "innerHTML" not in code and not re.search(r"https?://", code)
              and "Math.random" not in code)
        check(f"d. {nm}: no $ amount, account word or bot name in its text", not BANNED.search(re.sub(r"\bprofit per share\b", "", code)))
    for nm, css in (("twins.css", tc), ("earnings.css", ec)):
        check(f"d. {nm}: no gold, no serif, light-mode colours", not re.search(r"gold|champagne|#FFD700|serif\b", re.sub(r"sans-serif", "", css), re.I)
              and 'data-theme="light"' in css)


if __name__ == "__main__":
    a_twins()
    b_earnings()
    c_files()
    d_pages()
    n = sum(RES)
    print(f"\n{n}/{len(RES)} passed")
    sys.exit(0 if n == len(RES) else 1)
