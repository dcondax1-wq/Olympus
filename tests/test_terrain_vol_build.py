"""Data hubs 01 Market terrain + 02 Volatility weather (day-1220-hubs-terrain): tools/hubs/terrain_vol_build.py and the page parts it feeds.

Builder (offline, fixtures + the repo's own data/ files, seconds):
  - the expected move = price x vol / 100 / sqrt(252); the CME calendar (Christmas / New Year's / Good Friday closed, US holidays and
    Christmas Eve short); CBOE's history file parses (both shapes)
  - sessions from 5-minute bars: the session date (6 PM ET belongs to the next day), the overnight high / low (6 PM -> 9:30 AM ET),
    the opening range (9:30 -> 10:00 AM ET), the range by hour
  - terrain.json: headline 'plus or minus N points', the band (that day's expected range from the VXN close before it), 5 weekday norms
    with 23 hourly values, the holidays list; vol.json: the term structure words (contango = calm curve, backwardation = fear right now),
    the analog range at today's price, 5 forecast days (a high-impact event raises the level, a holiday is closed), a storm level 0..1
  - main(--out <dir>/vol.json) builds that hub only; nightly.py rebuilds both; the committed files carry no $, account word or bot name
Browser (402 x 874, under the browser lock):
  - terrain: the session chip names a session, ?session=ny switches it, the weekday-norms strip has 5 columns, the corridor and the
    flags have tags, a tap on the corridor opens its card; vol: the fear curve says contango / backwardation / mixed in words, the 5-day
    outlook has 5 cells, the expected move shows +-N pts, the usual range shows; both: 0 page errors, no sideways scroll

    python -X utf8 -m tests.test_terrain_vol_build              # builder + browser
    python -X utf8 -m tests.test_terrain_vol_build --static     # builder only
"""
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
sys.path.insert(0, ROOT)
from tools.hubs import terrain_vol_build as B  # noqa: E402
from tools.hubs import nightly as N  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
ET = ZoneInfo("America/New_York")
BAD = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount", re.I)
BOTS = re.compile(r"\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b")
RESULTS = []


def check(name, ok, why=""):
    RESULTS.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]))


def et(y, m, d, h, mi=0):
    return int(dt.datetime(y, m, d, h, mi, tzinfo=ET).timestamp())


def fake_session(day: dt.date, base: float, on_hi=30.0, on_lo=-20.0, or_hi=40.0, or_lo=-35.0):
    """5-minute bars for one CME session (6 PM the evening before -> 5 PM), a calm line with known extremes."""
    prev = day - dt.timedelta(days=1)
    while prev.weekday() == 5:
        prev -= dt.timedelta(days=1)
    t0, bars = et(prev.year, prev.month, prev.day, 18), []
    for k in range(276):
        t = t0 + k * 300
        m = (t - t0) / 60
        px = base + (k % 7) - 3
        h, l = px + 1, px - 1
        if m == 120:
            h = base + on_hi
        if m == 300:
            l = base + on_lo
        if 930 <= m < 960:                                       # 9:30 -> 10:00 AM ET
            h, l = max(h, base + (or_hi if m == 945 else 0)), min(l, base + (or_lo if m == 950 else 0))
        bars.append((t, px, h, l, px))
    return bars


def builder():
    check("expected move: 28,000 x 25.2 / 100 / sqrt(252) = 444.5 points", abs(B.expected_move(28000, 25.2) - 444.5) < 0.2, B.expected_move(28000, 25.2))
    md = B.market_day
    cal = {"2026-12-25": "closed", "2026-12-24": "short", "2027-01-01": "closed", "2027-03-26": "closed", "2026-11-26": "short",
           "2026-12-21": "open", "2026-12-19": "closed", "2027-01-18": "short", "2027-07-05": "short"}
    got = {k: md(dt.date.fromisoformat(k)) for k in cal}
    check("CME calendar: Christmas / New Year / Good Friday closed, holidays + Christmas Eve short, weekends closed", got == cal, got)
    raw = b"DATE,OPEN,HIGH,LOW,CLOSE\n12/17/2026,1,1,1,20.38\n12/18/2026,1,1,1,17.39\n"
    raw2 = b"DATE,VVIX\n12/18/2026,87.58\n"
    check("CBOE history file parses (OHLC and one-column shapes)", B.cboe_parse(raw) == {"2026-12-17": 20.38, "2026-12-18": 17.39}
          and B.cboe_parse(raw2) == {"2026-12-18": 87.58})
    bad = False
    try:
        B.cboe_parse(b"<html>moved</html>")
    except ValueError:
        bad = True
    check("a CBOE page that is not a history file is refused (the stored closes stay)", bad)
    fb = {"2026-12-17": 20.0}
    s, w = B.cboe_series("VIX", fb, getter=lambda u: (_ for _ in ()).throw(OSError("down")))
    check("CBOE down: the stored closes are used, source says 'file'", s == fb and w == "file", (s, w))

    # sessions
    days = [dt.date(2026, 10, 1) + dt.timedelta(days=i) for i in range(80)]
    days = [d for d in days if d.weekday() < 5]
    bars = []
    for i, d in enumerate(days):
        bars += fake_session(d, 25000 + i * 10)
    ses = B.sessions_of(bars)
    s0 = ses[0]
    check("sessions: one per weekday, a Monday session (opening Sunday 6 PM) is dated Monday", len(ses) == len(days) and ses[0]["d"] == days[0].isoformat()
          and any(x["wd"] == 0 for x in ses), (len(ses), ses[0]["d"]))
    check("overnight high / low = 6 PM -> 9:30 AM ET", s0["on_h"] == 25030 and s0["on_l"] == 24980, (s0["on_h"], s0["on_l"]))
    check("opening range = 9:30 -> 10:00 AM ET", s0["or_h"] == 25040 and s0["or_l"] == 24965, (s0["or_h"], s0["or_l"]))
    check("range by hour: 23 values, never shrinking", len(s0["hours"]) == 23 and all(b >= a for a, b in zip(s0["hours"], s0["hours"][1:])))

    vxn = {}
    for d in days:
        vxn[(d - dt.timedelta(days=1)).isoformat()] = 22.0
        vxn[d.isoformat()] = 24.0
    now = dt.datetime(2026, 12, 20, 10, 0, tzinfo=ET)
    T = B.build_terrain(ses, vxn, now)
    check("terrain: id, headline says 'plus or minus N points', expected move from the last VXN",
          T["id"] == "terrain" and "plus or minus" in T["headline"] and abs(T["expected"]["pts"] - B.expected_move(ses[-1]["c"], 24.0)) < 0.2, T["headline"])
    b0 = T["band"][-1]
    check("terrain band: that day's range from the VXN close BEFORE it, around the prior close",
          b0["vxn"] == B.prior(vxn, b0["d"])[1] == vxn[(dt.date.fromisoformat(b0["d"]) - dt.timedelta(days=1)).isoformat()]
          and abs(b0["pts"] - B.expected_move(ses[-2]["c"], b0["vxn"])) < 0.2 and b0["anchor"] == ses[-2]["c"], b0)
    check("terrain: 5 weekday norms, each with 23 hourly values and median inside the middle half",
          len(T["norms"]) == 5 and all(len(n["by_hour"]) == 23 and n["p25"] <= n["med"] <= n["p75"] for n in T["norms"]), T["norms"][0])
    check("terrain: the latest session's flags (overnight + opening range) and holidays", T["latest"]["on_h"] and T["latest"]["or_l"]
          and isinstance(T["days"], list), T["latest"])
    check("terrain: inside-band stats are percentages", 0 <= T["band_stats"]["close_in_pct"] <= 100)

    ser = {"vix": {"2026-12-17": 16.0, "2026-12-18": 15.0}, "vxn": {"2026-12-17": 21.0, "2026-12-18": 20.0},
           "vix9d": {"2026-12-18": 12.0}, "vix3m": {"2026-12-18": 18.0}}
    for d in days:
        ser["vxn"].setdefault(d.isoformat(), 20.0 + (d.day % 5))
    ev = [{"d": "2026-12-23", "time": "08:30", "title": "CPI (consumer inflation)", "impact": "high"}]
    sv = ses[:-1] + [dict(ses[-1], d="2026-12-18", wd=4)]
    V = B.build_vol(sv, ser, ev, now, {"vix": "file"})
    check("vol: contango = 'Calm curve' in words", V["term"]["shape"] == "contango" and V["term"]["words"].startswith("Calm curve"), V["term"])
    ser2 = dict(ser, vix9d={"2026-12-18": 22.0}, vix3m={"2026-12-18": 13.0})
    V2 = B.build_vol(sv, ser2, ev, now, {})
    check("vol: backwardation = 'Fear right now' in words", V2["term"]["shape"] == "backwardation" and V2["term"]["words"].startswith("Fear right now"), V2["term"])
    fc = {f["d"]: f for f in V["forecast"]}
    check("vol: 5 forecast days after the last session; Christmas closed, Christmas Eve short",
          len(V["forecast"]) == 5 and fc["2026-12-25"]["level"] == "closed" and fc["2026-12-24"]["state"] == "short", list(fc))
    order = {"calm": 0, "breezy": 1, "stormy": 2}
    check("vol: a high-impact event day is one level stormier than a plain day, and names the event",
          order[fc["2026-12-23"]["level"]] == min(2, order[fc["2026-12-22"]["level"]] + 1) and fc["2026-12-23"]["events"][0]["t"] == "CPI", fc["2026-12-23"])
    check("vol: storm 0..1, expected move, analog range at today's price (p25 <= p50 <= p75)",
          0 <= V["level"]["storm"] <= 1 and V["expected"]["pts"] > 0 and V["analog"]["p25"] <= V["analog"]["p50"] <= V["analog"]["p75"]
          and V["analog"]["at_price"] == sv[-1]["c"], V["analog"])
    check("vol: rings carry the last 30 closes of VIX / VXN / VIX3M", len(V["rings"]["vxn"]) == 30 and V["rings"]["vix3m"], len(V["rings"]["vxn"]))
    for o in (T, V):
        txt = json.dumps(o)
        check(o["id"] + ": no $ amount, account word or bot name in the file", not BAD.search(txt) and not BOTS.search(txt),
              (BAD.search(txt) or BOTS.search(txt)))

    # main + nightly wiring + the committed files
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "vol.json")
        rc = B.main(["--offline", "--out", out])
        d = json.load(open(out, encoding="utf-8"))
        check("main --out <dir>/vol.json builds the vol hub only (the name picks it)", rc == 0 and d["id"] == "vol" and not os.path.exists(os.path.join(tmp, "terrain.json")), d.get("id"))
    hubs = dict(N.DATA_HUBS)
    check("nightly.py rebuilds both (terrain + vol -> terrain_vol_build.py)", hubs.get("terrain") == "terrain_vol_build.py" and hubs.get("vol") == "terrain_vol_build.py", N.DATA_HUBS)
    for h in ("terrain", "vol"):
        p = os.path.join(WEB, "nq", "hubs", h + ".json")
        ok = os.path.isfile(p)
        d = json.load(open(p, encoding="utf-8")) if ok else {}
        txt = json.dumps(d)
        check("nq/hubs/%s.json committed: id, headline, no $ / account word / bot name" % h,
              ok and d.get("id") == h and d.get("headline") and not BAD.search(txt) and not BOTS.search(txt), p)
    for js in ("s_terrain.js", "s_vol.js"):
        src = open(os.path.join(WEB, "renaissance", "hubs", js), encoding="utf-8").read()
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        check(js + ": reads nq/hubs/" + ("terrain" if "terrain" in js else "vol") + ".json, no web address in the code",
              ("nq/hubs/terrain.json" in code or "nq/hubs/vol.json" in code) and not re.search(r"https?://", code))
        check(js + ": data goes in as text (no innerHTML in the new sheet parts)", "innerHTML" not in code)
    for h in ("terrain", "vol"):
        html = open(os.path.join(WEB, "renaissance", "hubs", h + ".html"), encoding="utf-8").read()
        check(h + ".html: loads tv.css (the strips) and keeps theme.js", 'href="tv.css' in html and "../theme.js" in html)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        check("playwright available", False, e)
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/renaissance/hubs/" % srv.server_address[1]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            ctx = b.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=2, is_mobile=True, has_touch=True)

            def open_(path):
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(base + path, wait_until="load")
                try:
                    pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 20", timeout=45000)
                except Exception:
                    pass
                pg.wait_for_timeout(4500)
                return pg, errs

            pg, errs = open_("terrain.html")
            r = pg.evaluate("""() => ({ sess: HUB.session, chip: document.getElementById('tvSess').textContent, ds: document.getElementById('tvSess').dataset.sess,
                cols: document.querySelectorAll('#tvNormsRow .tv-wd').length, today: document.querySelectorAll('#tvNormsRow .tv-wd.is-today').length,
                norms: !document.getElementById('tvNorms').hidden, exp: document.querySelector('[data-k="exp"]').textContent,
                tags: [...document.querySelectorAll('.hub-tag')].map(t => t.textContent),
                sw: document.documentElement.scrollWidth, txt: document.body.innerText })""")
            check("terrain: 0 page errors", not errs, errs)
            check("terrain: the session chip names the session (Asia / London / New York / closed)",
                  r["sess"] in ("asia", "london", "ny", "closed") and r["ds"] == r["sess"] and re.search(r"session|closed", r["chip"], re.I), r["chip"])
            check("terrain: expected range shows +-N pts", re.match(r"^±[\d,]+ pts$", r["exp"]), r["exp"])
            check("terrain: weekday norms strip: 5 columns, today marked when it is a weekday", r["norms"] and r["cols"] == 5 and r["today"] <= 1, r)
            check("terrain: corridor + flag tags (Expected, Overnight high / low, Opening range)",
                  any(t.startswith("Expected") for t in r["tags"]) and any("Overnight high" in t for t in r["tags"])
                  and any("Opening range" in t for t in r["tags"]), r["tags"])
            check("terrain: no sideways scroll, no $ / account word / bot name", r["sw"] <= 403 and not BAD.search(r["txt"]) and not BOTS.search(r["txt"]))
            # read the point and tap it in ONE call (the camera keeps turning), newest picks first (the corridor / flags come last)
            n = pg.evaluate("() => HUB.pickables().length")
            opened = False
            for i in range(n):
                k = pg.evaluate("""(i) => { const p = HUB.pickables(), q = p[p.length - 1 - i]; if (!q) return '';
                    HUB.tapAt(q[0], q[1]); const d = document.querySelector('.hub-detail'); return d && !d.hidden ? d.querySelector('.hub-detail-k').textContent : '' }""", i)
                if k.startswith("Expected range") or k.startswith("Flag") or k.startswith("Opening range"):
                    opened = True
                    break
            check("terrain: a tap on the corridor / a flag opens its card", opened)
            pg.close()
            pg, errs = open_("terrain.html?session=ny")
            check("terrain: ?session=ny lights the New York sky", pg.evaluate("() => HUB.session") == "ny" and not errs)
            pg.close()

            pg, errs = open_("vol.html")
            r = pg.evaluate("""() => ({ shape: document.getElementById('tvTermRow').dataset.shape, w: document.querySelector('[data-k="termW"]').textContent,
                term: !document.getElementById('tvTerm').hidden, cells: document.querySelectorAll('#tvFcRow li').length,
                lv: [...document.querySelectorAll('#tvFcRow li span')].map(s => s.textContent), move: document.querySelector('[data-k="move"]').textContent,
                usual: document.querySelector('[data-k="usual"]').textContent, sw: document.documentElement.scrollWidth, txt: document.body.innerText })""")
            check("vol: 0 page errors", not errs, errs)
            check("vol: the fear curve in plain words (contango / backwardation / mixed)", r["term"] and r["shape"] in ("contango", "backwardation", "mixed")
                  and re.search(r"Calm curve|Fear right now|Mixed curve", r["w"]), r)
            check("vol: the days ahead (days already over are dropped), each calm / breezy / stormy / closed", 0 <= r["cells"] <= 5 and all(x in ("calm", "breezy", "stormy", "closed") for x in r["lv"]), r["lv"])
            check("vol: expected move +-N pts and the usual range X-Y pts", re.match(r"^±[\d,]+ pts$", r["move"]) and re.match(r"^[\d,]+–[\d,]+ pts$", r["usual"]), (r["move"], r["usual"]))
            check("vol: no sideways scroll, no $ / account word / bot name", r["sw"] <= 403 and not BAD.search(r["txt"]) and not BOTS.search(r["txt"]))
            pg.close()
            b.close()
    finally:
        srv.shutdown()


def main():
    builder()
    if "--static" not in sys.argv:
        browser()
    n = len(RESULTS)
    print("\n%d/%d passed" % (sum(RESULTS), n))
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
