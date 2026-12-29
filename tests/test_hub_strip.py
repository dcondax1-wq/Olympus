"""The shared strip on all 10 Data hubs (day-1220-hubs-rates, renaissance/hubs/strip.js, injected by hubs.js; the Scout loads it itself).

  static   strip.js exists, hubs.js imports it and calls strip(mod.id), scout.html loads it; every hub has an entry; values go in as text
           (no innerHTML), no URL text, no account file, no Math.random; the CSS has the four dot states (no gold) and the phone fold
  logic    (node) freshness on fixed clocks: weekend = market closed (grey), Monday morning = up to date, Monday night before the update =
           a day behind, two sessions = old data; Christmas / New Year / Good Friday = closed; the data-file date formats in use;
           the CME holiday list matches engine/cme_calendar.full_closure (+ Good Friday) for 2021-2030; 'how right' totals from scores.json
  browser  all 10 hubs at 402 x 874 (dark + light) and 1920 x 1080 (dark): the strip shows, the dot has a state, graded hubs carry
           'Right x of y' (a tap opens the last session's calls), ungraded hubs none, a file's headline shows as 'What it means', no
           $ / account word / bot name, nothing scrolls sideways, and the strip never covers the hub's own top bar, Scout strip,
           slider or controls (the Scout: its reading controls); a stale file (fixture) shows 'Old data' in red, 0 page errors

    python -X utf8 -m tests.test_hub_strip            # static + logic + browser (~2 min)
    python -X utf8 -m tests.test_hub_strip --static   # no browser
"""
from __future__ import annotations

import datetime as dt
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
HUBDIR = os.path.join(WEB, "renaissance", "hubs")
HUBS = ("terrain", "vol", "calendar", "brain", "liquidity", "gamma", "twins", "scout", "earnings", "rates")
GRADED = {"terrain": "dayplan", "vol": "intermarket", "calendar": "news", "liquidity": "liquidity", "twins": "twins"}
ACCOUNT_WORDS = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount", re.I)
BOT_WORDS = re.compile(r"\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b")
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  -> " + str(why)[:400]))


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def static():
    sp = os.path.join(HUBDIR, "strip.js")
    check("strip.js exists", os.path.isfile(sp))
    if not os.path.isfile(sp):
        return
    s, h, sc, css = read(sp), read(os.path.join(HUBDIR, "hubs.js")), read(os.path.join(HUBDIR, "scout.html")), read(os.path.join(HUBDIR, "hubs.css"))
    code = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    check("hubs.js imports the strip and calls strip(mod.id) in boot", re.search(r"import \{ strip \} from './strip\.js\?v=\w+'", h) and "strip(mod.id)" in h)
    check("scout.html (no hub runtime) loads strip.js as a module", re.search(r'<script type="module" src="strip\.js\?v=\w+"></script>', sc))
    for hub in HUBS:
        check("strip.js: an entry for %s" % hub, re.search(r"\b%s: \{ files: \[" % hub, s))
    for hub, g in GRADED.items():
        check("strip.js: %s is graded as '%s'" % (hub, g), re.search(r"\b%s: \{[^}]*grade: '%s'" % (hub, g), s))
    check("strip.js: values as text only (no innerHTML / insertAdjacentHTML)", "innerHTML" not in code and "insertAdjacentHTML" not in code)
    check("strip.js: no URL text (relative fetches only)", not re.search(r"https?://", code))
    check("strip.js: no account file, no Math.random", not re.search(r"(?<!hubs/)(?<!hubs/local)trades\.json|money/|truth\.json|accounts\.json|board[/_.]|dash[\w-]*\.json|mffu", s, re.I) and "Math.random" not in s)
    check("strip.js: drops a text with an account word, $ amount or bot name", "export function stripSafe" in s and "BOTS.test" in s and "BAD.test" in s)
    check("strip.js: reads scores.json + today_grade.json and each file's headline", "nq/hubs/scores.json" in s and "nq/hubs/today_grade.json" in s and "j.headline" in s)
    check("strip.js: no timer; re-checks the dot when the page comes back", "setInterval" not in code and "visibilitychange" in code)
    for st in ("is-fresh", "is-aging", "is-stale", "is-closed"):
        check("hubs.css: dot state %s" % st, (".hub-fresh." + st) in css)
    check("hubs.css: market closed is calm grey (not a warning colour)", re.search(r"\.hub-fresh\.is-closed[^{]*\{ --fr-c: #8A93A0", css))
    check("hubs.css: the phone folds 'what it means' to 2 lines", re.search(r"@media \(max-width: 899px\) \{\s*\.hub-means \{[^}]*-webkit-line-clamp: 2", css))
    check("hubs.css: strip colours are not gold (the aging dot is orange #FF9A3C, hue < 36)", "#FF9A3C" in css and not re.search(r"gold|champagne|#D4AF37|#C9A227", css, re.I))


NODE = r"""
const m = await import(process.argv[1]);
const out = {};
const F = (d, n) => m.freshness(d, new Date(n)).state;
out.f = [
  F('2026-12-18', '2026-12-20T12:00:00-05:00'), F('2026-12-18', '2026-12-21T10:00:00-05:00'), F('2026-12-18', '2026-12-21T21:00:00-05:00'),
  F('2026-12-18', '2026-12-23T10:00:00-05:00'), F('2026-12-24', '2026-12-25T12:00:00-05:00'), F('2026-12-31', '2027-01-01T12:00:00-05:00'),
  F('2027-03-25', '2027-03-26T12:00:00-04:00'), F('2026-12-18', '2026-12-20T19:00:00-05:00'), F(null, '2026-12-21T10:00:00-05:00'),
  F('2026-12-19', '2026-12-21T09:00:00-05:00')];
out.stale = m.freshness('2026-12-10', new Date('2026-12-21T10:00:00-05:00'));
out.days = [m.dataDay('2026-12-19 04:24 UTC'), m.dataDay('2026-12-18 16:00 ET'), m.dataDay('2026-12-19T11:29:17-05:00'),
  m.dataDay(1797627600), m.dataDay('2026-12-18T16:05:00-0500'), m.dataDay('2026-12-18'), m.dataDay('nonsense'),
  m.fileDay({ data_day: '2026-12-18', asof: '2026-12-20T09:00:00-05:00' }), m.fileDay({ built: '2026-12-18 21:02 ET' })];
const cl = [];
for (let d = '2021-01-01'; d <= '2030-12-31'; d = m.addDays(d, 1)) if (m.cmeClosed(d)) cl.push(d);
out.closed = cl;
out.score = m.score({ days: [{ hubs: { a: [3, 4] } }, { hubs: { a: [0, 0] } }, { hubs: { a: [2, 3], b: [1, 1] } }] },
  { day: '2026-12-18', hubs: [{ id: 'a', right: 2, calls: 3, items: [{ name: 'x', hit: true }] }] }, 'a');
out.none = m.score({ days: [{ hubs: { a: [0, 0] } }] }, null, 'a');
out.safe = [m.stripSafe('Dealers lean lower'), m.stripSafe('profit up $5'), m.stripSafe('LIT took it')];
console.log(JSON.stringify(out));
"""


def logic():
    try:
        r = subprocess.run(["node", "--input-type=module", "-e", NODE, "file://" + os.path.join(HUBDIR, "strip.js")],
                           capture_output=True, text=True, timeout=60)
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        check("logic: node runs strip.js", False, e)
        return
    f = o["f"]
    check("freshness: Sunday with Friday's data = market closed", f[0] == "closed", f)
    check("freshness: Monday morning with Friday's data = up to date", f[1] == "fresh", f)
    check("freshness: Monday night before the nightly update = a day behind", f[2] == "aging", f)
    check("freshness: two sessions missed = old data", f[3] == "stale" and o["stale"]["behind"] >= 5 and o["stale"]["label"] == "Data to Dec 10", (f, o["stale"]))
    check("freshness: Christmas / New Year's Day / Good Friday = market closed", f[4] == f[5] == f[6] == "closed", f)
    check("freshness: Sunday evening (Globex open again) with Friday's data = up to date", f[7] == "fresh", f)
    check("freshness: no date = 'none' (grey, plain words)", f[8] == "none", f)
    check("freshness: a file newer than the last session = up to date", f[9] == "fresh", f)
    d = o["days"]
    check("data dates: UTC moved to ET, ET kept, offsets, epoch seconds, plain dates",
          d[:6] == ["2026-12-18", "2026-12-18", "2026-12-19", "2026-12-18", "2026-12-18", "2026-12-18"] and d[6] is None, d)
    check("data dates: data_day wins over the build time; 'built ... ET' read", d[7] == "2026-12-18" and d[8] == "2026-12-18", d)
    from engine import cme_calendar as C
    py = []
    day = dt.date(2021, 1, 1)
    while day <= dt.date(2030, 12, 31):
        if C.full_closure(day) or day == C._easter(day.year) - dt.timedelta(days=2):
            py.append(day.isoformat())
        day += dt.timedelta(days=1)
    check("CME holidays in JS = engine/cme_calendar.full_closure + Good Friday, 2021-2030", o["closed"] == py,
          sorted(set(o["closed"]) ^ set(py))[:10])
    s = o["score"]
    check("how right: totals over graded days only, the last session's calls", s["right"] == 5 and s["calls"] == 7 and s["days"] == 2
          and s["last"]["right"] == 2 and len(s["last"]["items"]) == 1, s)
    check("how right: a hub with no graded calls shows none", o["none"] is None, o["none"])
    check("safe text: plain words pass, $ / account word / bot name dropped", o["safe"] == ["Dealers lean lower", None, None], o["safe"])


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def overlap(a, b):
    return a and b and a["l"] < b["r"] - 1 and a["r"] > b["l"] + 1 and a["t"] < b["b"] - 1 and a["b"] > b["t"] + 1


RECTS = """() => {
  const R = (e) => { if (!e || !e.offsetParent && getComputedStyle(e).position !== 'fixed') return null; const r = e.getBoundingClientRect();
    return r.width && r.height ? { l: r.left, r: r.right, t: r.top, b: r.bottom } : null; };
  const s = document.querySelector('.hub-strip'), card = document.querySelector('.hub-card');
  const own = [...document.querySelectorAll('.hub-back, .thm-slot, a.hub-scout, .hub-scrub, .hub-nav, #crHud button, #crHud .cr-pill, .cr-hud')]
    .filter((e) => !(s && s.contains(e))).map((e) => ({ k: e.className || e.id, r: R(e) })).filter((x) => x.r);
  return { strip: R(s), card: R(card), inCard: !!(card && s && card.contains(s)), top: R(document.querySelector('.hub-top')),
    scout: card && card.querySelector('a.hub-scout') ? null : R(document.querySelector('a.hub-scout')), own,   /* team-1225: on a phone it is a row of the sheet */ text: s ? s.innerText : '', state: window.HUB_STRIP || null,
    right: document.querySelector('.hub-right') ? document.querySelector('.hub-right').innerText : '',
    means: (() => { const m = document.querySelector('.hub-means'); return m ? { t: m.innerText, vis: !!m.offsetHeight } : null; })(),
    sw: document.documentElement.scrollWidth, vw: innerWidth };
}"""


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        check("playwright available", False, e)
        return
    heads = {}
    for hub in HUBS:
        src = read(os.path.join(HUBDIR, "strip.js"))
        m = re.search(r"\b%s: \{ files: \[([^\]]*)\]" % hub, src)
        files = re.findall(r"'([^']+)'", m.group(1)) if m else []
        hd = None
        for f in files:
            p = os.path.join(WEB, f)
            if os.path.isfile(p):
                try:
                    j = json.loads(read(p))
                except ValueError:
                    continue
                if isinstance(j, dict) and isinstance(j.get("headline"), str) and j["headline"].strip():
                    hd = j["headline"]
                    break
        heads[hub] = hd
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            for nm, opt, theme in (("phone dark", dict(viewport={"width": 402, "height": 874}, device_scale_factor=2, is_mobile=True, has_touch=True), "dark"),
                                   ("phone light", dict(viewport={"width": 402, "height": 874}, device_scale_factor=2, is_mobile=True, has_touch=True), "light"),
                                   ("PC dark", dict(viewport={"width": 1920, "height": 1080}), "dark")):
                ctx = b.new_context(**opt)
                ctx.add_init_script("try { localStorage.setItem('ren.theme', '%s'); } catch (e) {}" % theme)
                for hub in HUBS:
                    pg = ctx.new_page()
                    errs = []
                    pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                    pg.goto(base + "renaissance/hubs/%s.html" % hub, wait_until="load")
                    try:
                        pg.wait_for_function("window.HUB_STRIP && window.HUB_STRIP.ready", timeout=45000)
                    except Exception:
                        pass
                    pg.wait_for_timeout(1500 if hub != "scout" else 2500)
                    tag = "%s (%s)" % (hub, nm)
                    if hub != "scout" and nm.startswith("phone"):     # team-1225: the sheet starts folded (title, number, one sentence); More opens the rest
                        f = pg.evaluate("() => { const c = document.querySelector('.hub-card'), o = document.querySelector('.hub-one'), m = document.querySelector('.hub-more'), b = c.getBoundingClientRect(); return { h: b.height, one: !!(o && o.offsetHeight), more: m ? m.innerText.trim() + m.getAttribute('aria-expanded') : '', mh: m ? m.offsetHeight : 0 }; }")
                        check(tag + ": folded sheet: under half the screen, the one sentence, a 44 px More button", f["h"] < 874 * 0.5 and f["one"] and f["more"] == "Morefalse" and f["mh"] >= 44, f)
                        pg.click(".hub-more")
                        pg.wait_for_timeout(600)
                    r = pg.evaluate(RECTS)
                    st = r["state"] or {}
                    check(tag + ": strip shown with a freshness state", r["strip"] and st.get("fresh") in ("fresh", "aging", "stale", "closed", "none"), st)
                    if hub == "scout":
                        check(tag + ": the Scout's strip sits in its top bar", r["top"] and r["strip"] and r["strip"]["t"] >= r["top"]["t"] - 1 and r["strip"]["b"] <= r["top"]["b"] + 1, r)
                    else:
                        check(tag + ": strip at the top of the plain-words card", r["inCard"], r)
                        check(tag + ": the card stays below the top bar and the Scout strip", r["card"] and r["top"] and r["card"]["t"] >= r["top"]["b"] - 1
                              and not overlap(r["card"], r["scout"]), (r["card"], r["top"], r["scout"]))   # PC: side by side is fine
                    hit = [o["k"] for o in r["own"] if overlap(r["strip"], o["r"])]
                    check(tag + ": strip covers none of the hub's own controls", not hit, hit)
                    if hub in GRADED and st.get("right"):
                        check(tag + ": 'Right x of y · last n days'", re.match(r"Right \d+ of \d+ · last \d+ days?$", re.sub(r"\s+", " ", r["right"]).replace(" ·", " ·").replace("RIGHT", "Right").replace("OF", "of").replace("LAST", "last").replace("DAYS", "days").replace("DAY", "day")), r["right"])
                    elif hub not in GRADED:
                        check(tag + ": ungraded: no 'how right' chip", not r["right"], r["right"])
                    if heads.get(hub) and hub != "scout":
                        check(tag + ": the file's headline shows as 'What it means'", r["means"] and r["means"]["vis"] and (r["means"]["t"].split(" ", 3)[-1][:20] in heads[hub] or (hub == "liquidity" and "No side stands out: " in r["means"]["t"])), r["means"])
                    bad = ACCOUNT_WORDS.search(r["text"]) or BOT_WORDS.search(r["text"])
                    check(tag + ": no $ / account word / bot name in the strip", not bad, bad.group(0) if bad else "")
                    check(tag + ": no sideways scroll", r["sw"] <= r["vw"] + 1, r["sw"])
                    if hub in GRADED and st.get("right") and nm == "phone dark":
                        pg.click(".hub-right")
                        pg.wait_for_timeout(200)
                        lt = pg.evaluate("() => { const l = document.querySelector('.hub-right-list'); return l && !l.hidden ? l.innerText : ''; }")
                        check(tag + ": a tap on the chip lists the last graded session", "How right it has been" in lt, lt[:120])
                    check(tag + ": 0 page errors", not errs, "; ".join(errs)[:300])
                    pg.close()
                ctx.close()
            # a stale file says its day, calmly (fixture: the rates file dated 2020)
            ctx = b.new_context(viewport={"width": 402, "height": 874}, is_mobile=True, has_touch=True)
            pg = ctx.new_page()
            real = json.loads(read(os.path.join(WEB, "nq", "hubs", "rates.json")))
            real["data_day"] = "2020-01-02"
            body = json.dumps(real)
            pg.route("**/nq/hubs/rates.json*", lambda rt, rq: rt.fulfill(status=200, content_type="application/json", body=body))
            pg.goto(base + "renaissance/hubs/rates.html", wait_until="load")
            pg.wait_for_function("window.HUB_STRIP && window.HUB_STRIP.ready", timeout=45000)
            r = pg.evaluate("() => { const f = document.querySelector('.hub-fresh'); return { c: f.className, t: f.innerText, col: getComputedStyle(f.querySelector('i')).backgroundColor }; }")
            check("stale fixture: calm grey dot, 'Data to Jan 2' (n2-looks-b: words, not an alarm)", "is-stale" in r["c"] and "DATA TO JAN 2" in r["t"].upper()
                  and r["col"].replace(" ", "") == "rgb(138,147,160)", r)
            ctx.close()
            b.close()
    finally:
        srv.shutdown()


def main():
    static()
    logic()
    if "--static" not in sys.argv:
        browser()
    print("%d/%d passed" % (sum(RES), len(RES)))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
