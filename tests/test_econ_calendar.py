"""h5-newscal (2026-12-02): tools/econ_calendar.py (free US calendar, 2 weeks) + the NQ home "News today" strip (nq/newsstrip.js).

    python -X utf8 -m tests.test_econ_calendar          # a. parsers / merge / fallback (offline fakes), b. page rules, c. browser 390 + 1440
No network: every fetch is a fake; the tracked json files are never rewritten here.
"""
from __future__ import annotations

import datetime as dt
import functools
import http.server
import json
import os
import re
import sys
import tempfile
import threading
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import econ_calendar as E  # noqa: E402

ET = ZoneInfo("America/New_York")
WEB = os.path.join(ROOT, "tools", "web_public")
RES = []

FED = json.dumps({"events": [
    {"title": "FOMC Meeting", "time": "2:00 p.m.", "month": "2026-12", "days": "9", "type": "FOMC"},
    {"title": "FOMC Press Conference", "time": "2:30 p.m.", "month": "2026-12", "days": "9", "type": "FOMC"},
    {"title": "FOMC Minutes", "time": "2:00 p.m.", "month": "2026-12", "days": "30", "type": "FOMC"},
    {"title": "Speech - Chairman Kevin Warsh", "time": "12:00 p.m.", "month": "2026-12", "days": "3", "type": "Speeches"},
    {"title": "Speech - Governor Christopher J. Waller", "time": "9:10 a.m.", "month": "2026-12", "days": "7", "type": "Speeches"},
    {"title": "Testimony - Vice Chair for Supervision Michelle W. Bowman", "time": "10:00 a.m.", "month": "2026-12", "days": "1", "type": "Testimony"},
    {"title": "Beige Book", "time": "2:00 p.m.", "month": "2027-01", "days": "13", "type": "Beige"},
    {"title": "H.4.1", "time": "4:30 p.m.", "month": "2026-12", "days": "3", "type": "Stat"},
]}).encode("utf-8-sig")
CENSUS = b"""<table><tr><th>Indicator</th><th>Release Date</th><th>Time</th><th>Period Covered</th></tr>
<tr><td><a href="x">Advance Monthly Sales for Retail and Food Services</a></td><td>December 15, 2026</td><td>8:30 AM</td><td>November 2026</td></tr>
<tr><td>Construction Spending</td><td>January 4, 2027</td><td>10:00 AM</td><td>November 2026</td></tr></table>"""
FF = json.dumps([
    {"title": "ISM Services PMI", "country": "USD", "date": "2026-12-03T10:00:00-05:00", "impact": "Medium"},
    {"title": "Non-Farm Employment Change", "country": "USD", "date": "2026-12-04T08:30:00-05:00", "impact": "High"},
    {"title": "Unemployment Rate", "country": "USD", "date": "2026-12-04T08:30:00-05:00", "impact": "High"},
    {"title": "Fed Chair Warsh Speaks", "country": "USD", "date": "2026-12-03T12:00:00-05:00", "impact": "High"},
    {"title": "German ZEW", "country": "EUR", "date": "2026-12-03T05:00:00-05:00", "impact": "High"},
    {"title": "Crude Oil Inventories", "country": "USD", "date": "2026-12-03T10:30:00-05:00", "impact": "Low"},
]).encode()


def check(name, ok, info=None):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:400]) if not ok and info is not None else ''}", flush=True)
    RES.append(bool(ok))


def fake(url):
    return {E.FED_URL: FED, E.CENSUS_URL: CENSUS, E.FF_URL: FF}[url]


def part_a():
    check("a. 12h times", (E._hm("2:00 p.m."), E._hm("8:30 AM"), E._hm("12:00 p.m."), E._hm("12:15 a.m."), E._hm("TBA")) == ("14:00", "08:30", "12:00", "00:15", ""))
    cl = [c["date"] for c in E.claims_rows(dt.date(2026, 11, 20), dt.date(2027, 1, 10))]
    check("a. claims: Thanksgiving week on Wed 11-25, Christmas Eve Thu 12-24, Dec 31 Thu", "2026-11-25" in cl and "2026-11-26" not in cl
          and "2026-12-24" in cl and "2026-12-31" in cl and "2027-01-07" in cl, cl)
    fr = E.fed_rows(FED)
    k = {(r["date"], r["title"]): r for r in fr}
    check("a. Fed: decision / presser / minutes high, H.4.1 skipped", k[("2026-12-09", "FOMC rate decision")]["impact"] == "high"
          and ("2026-12-30", "FOMC minutes") in k and not any("H.4.1" in r["title"] for r in fr), list(k))
    sp = [r for r in fr if r["kind"] == "speech"]
    check("a. Fed: the Chair high, a governor / vice chair medium", {r["title"]: r["impact"] for r in sp} ==
          {"Speech: Chairman Kevin Warsh": "high", "Speech: Governor Christopher J. Waller": "medium",
           "Testimony: Vice Chair for Supervision Michelle W. Bowman": "medium"}, sp)
    cr = E.census_rows(CENSUS)
    check("a. Census: retail sales 12-15 08:30 high, other rows ignored", cr == [{"date": "2026-12-15", "time": "08:30", "title": "Retail sales (Nov, advance)",
                                                                                "kind": "retail", "impact": "high", "src": "census.gov economic indicator calendar"}], cr)
    ff = E.ff_rows(FF)
    check("a. FF: USD High / Medium only", len(ff) == 4 and all(r["date"].startswith("2026-12") for r in ff), ff)
    with tempfile.TemporaryDirectory() as td:
        ev = os.path.join(td, "events.csv")
        with open(ev, "w", encoding="utf-8") as fh:
            fh.write("date,time_et,event,impact,source\n2026-12-04,08:30,Non-Farm Payrolls (jobs report),high,bls.gov release schedule\n"
                     "2026-12-09,14:00,FOMC rate decision + projections,high,federalreserve.gov FOMC calendar\n"
                     "2026-12-10,08:30,CPI (consumer inflation),high,bls.gov release schedule\n2020-01-01,08:30,old,high,x\n")
        rec = E.build(dt.date(2026, 12, 2), 14, fetch=fake, events_path=ev)
        rows = rec["events"]
        check("a. window 12-02 .. 12-15, sorted", rec["from"] == "2026-12-02" and rec["to"] == "2026-12-15"
              and [r["date"] for r in rows] == sorted(r["date"] for r in rows) and all("2026-12-02" <= r["date"] <= "2026-12-15" for r in rows), rows)
        jobs = [r for r in rows if r["date"] == "2026-12-04" and r["kind"] == "nfp"]
        check("a. jobs report once (BLS row wins over FF's 2 lines)", len(jobs) == 1 and "bls.gov" in jobs[0]["src"], jobs)
        fomc = [r for r in rows if r["date"] == "2026-12-09" and r["kind"] == "fomc"]
        check("a. FOMC decision + presser, no doubles", sorted(r["time"] for r in fomc) == ["14:00", "14:30"], fomc)
        warsh = [r for r in rows if r["kind"] == "speech" and "Warsh" in r["title"]]
        check("a. the Chair's speech once (Fed's row, FF's dropped)", len(warsh) == 1 and "federalreserve" in warsh[0]["src"], warsh)
        check("a. retail sales + claims Thursdays in", any(r["kind"] == "retail" for r in rows)
              and sum(r["kind"] == "claims" for r in rows) == 2, [r["title"] for r in rows])
        check("a. all sources ok, no typed fallback", all(v["ok"] for v in rec["sources"].values()) and "typed" not in rec["sources"], rec["sources"])

        def down(url):
            raise OSError("blocked by proxy")
        rec2 = E.build(dt.date(2026, 12, 2), 60, fetch=down, events_path=ev)
        r2 = rec2["events"]
        check("a. network blocked: typed official dates fill in (FOMC minutes 12-30, retail 01-15), errors kept",
              "typed" in rec2["sources"] and any(r["date"] == "2026-12-30" and r["kind"] == "fomc_minutes" for r in r2)
              and any(r["date"] == "2027-01-15" and r["kind"] == "retail" for r in r2)
              and not rec2["sources"]["federal_reserve"]["ok"] and "blocked" in rec2["sources"]["federal_reserve"]["error"], rec2["sources"])
        check("a. offline run: no fetch at all", E.build(dt.date(2026, 12, 2), 14, fetch=None, offline=True, events_path=ev)["sources"]["census"]["error"] == "offline run")
        a, b = os.path.join(td, "a.json"), os.path.join(td, "b.json")
        E.write(rec, (a, b))
        check("a. both files written, same content, no tmp", open(a).read() == open(b).read() and not os.path.exists(a + ".tmp"))
        blob = open(a).read()
        check("a. no account names / ids in the public file", not re.search(r"MFFU|Zlarior|\d{7,}", blob))
    real = E.build(offline=True)
    check("a. real events.csv offline: builds", real["kind"] == "econ-calendar" and real["sources"]["events_csv"]["ok"])


def part_b():
    js = open(os.path.join(WEB, "nq", "newsstrip.js"), encoding="utf-8").read()
    html = open(os.path.join(WEB, "nq", "index.html"), encoding="utf-8").read()
    check("b. textContent only", not re.search(r"innerHTML|insertAdjacentHTML|document\.write|outerHTML", js))
    check("b. GET only, the local file only", 'method: "GET"' in js and re.findall(r'fetch\("([^"?]+)', js) == ["./econ_calendar.json"])
    check("b. NQ home carries the strip (hidden until data), its css + js", 'id="newsStrip"' in html and "newsstrip.js" in html and "newsstrip.css" in html
          and html.index('id="chartCard"') < html.index('id="newsStrip"') < html.index('id="stratNav"'))   # f2-nqpage: right under the live chart (the owner's #1 ask: the chart under the hero)
    css = open(os.path.join(WEB, "nq", "newsstrip.css"), encoding="utf-8").read()
    check("b. OLYMPUS NIGHT colours", all(c in css for c in ("#16131e", "#9d59ee", "#4baff1", "#77db89")))


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def part_c():
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"SKIP c. browser part: {e.__class__.__name__}")
        return
    today = dt.datetime.now(ET).date()
    d1 = (today + dt.timedelta(days=2)).isoformat()
    cal = {"v": 1, "kind": "econ-calendar", "built": "test", "from": today.isoformat(), "to": d1, "events": [
        {"date": today.isoformat(), "time": "00:01", "title": "Early thing", "kind": "claims", "impact": "medium", "src": "t"},
        {"date": today.isoformat(), "time": "23:59", "title": "CPI (consumer inflation) with a long name to wrap on a phone", "kind": "cpi", "impact": "high", "src": "t"},
        {"date": d1, "time": "14:00", "title": "FOMC rate decision", "kind": "fomc", "impact": "high", "src": "t"}]}
    empty = dict(cal, events=[cal["events"][2]])
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    read = """() => { const b = document.getElementById('newsStrip'); const r = b.getBoundingClientRect();
      const small = [...b.querySelectorAll('summary,a,button')].filter((e) => { const q = e.getBoundingClientRect(); return q.width && q.height < 44; }).length;
      return { hidden: b.hidden, w: r.width, right: r.right, vw: document.documentElement.clientWidth, items: b.querySelectorAll(':scope > ul > li').length,
        hi: b.querySelectorAll(':scope > ul > li.hi').length, done: b.querySelectorAll(':scope > ul > li.done').length,
        empty: (b.querySelector('.nws-empty') || {}).textContent || '', next: (b.querySelector('.nws-next') || {}).textContent || '',
        week: b.querySelectorAll('.nws-wk li').length, small, text: b.innerText,
        over: [...b.querySelectorAll('*')].filter((e) => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1).length }; }"""
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, data in (("390", 390, 844, cal), ("1440", 1440, 900, cal), ("empty-390", 390, 844, empty), ("missing-390", 390, 844, None)):
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                sends = []
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if r.method != "GET" else None)
                pg.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda route, _r=None: route.abort())
                body = json.dumps(data) if data is not None else None
                pg.route("**/econ_calendar.json*", lambda route, _r=None, body=body: route.fulfill(status=200, content_type="application/json", body=body)
                         if body is not None else route.fulfill(status=404, body="no"))
                pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
                if data is not None:
                    pg.wait_for_function("!document.getElementById('newsStrip').hidden", timeout=20000)
                else:
                    pg.wait_for_timeout(2500)
                o = pg.evaluate(read)
                o["sends"] = sends
                out[name] = o
                ctx.close()
    finally:
        srv.shutdown()
    for k in ("390", "1440"):
        v = out[k]
        check(f"c. {k}: strip shown, 2 rows today (1 high, 1 done), next big one + 2-week list, inside the screen, taps >= 44 px, GET only",
              not v["hidden"] and v["items"] == 2 and v["hi"] == 1 and v["done"] == 1 and "CPI" in v["next"] and v["week"] == 1
              and v["right"] <= v["vw"] + 1 and not v["over"] and not v["small"] and not v["sends"], v)
        check(f"c. {k}: no NaN / undefined / null", not re.search(r"NaN|undefined|null", v["text"]), v["text"])
    e = out["empty-390"]
    check("c. no event today: plain sentence + next big one", "No US market news" in e["empty"] and "Fed rate decision" in e["next"] and e["items"] == 0, e)
    check("c. calendar missing: strip stays hidden", out["missing-390"]["hidden"], out["missing-390"])


def main() -> int:
    part_a()
    part_b()
    if "--no-browser" not in sys.argv:
        part_c()
    n, bad = len(RES), RES.count(False)
    print(f"\n{n - bad}/{n} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
