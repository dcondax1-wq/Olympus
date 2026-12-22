"""Scout hub 08 · THE OBSIDIAN (day-1220-scout). Owner 12-20: "I don't like the honeycomb on the spider crawlers so either get rid or
change that ... maybe the obsidian controls everything. Everything we learn as Olympus as a whole ... stays in that Olympus or obsidian."

  a. static: no hexagon / honeycomb anywhere on the Scout page (html, scripts, css, the 3D web); the stone + sheet modules are public-safe
     (no address text, no account file / words, no bot names, no Math.random, text set as text); HUB_USE mirrors each hub's scout config.
  b. browser 402x874 DPR 3 (phone): the corner stone draws at 3x pixels, its count = the Scout's facts; no hexagon element; tap opens THE
     OBSIDIAN (full-height sheet): the stone large (lit pixels, 3x), 3 lessons, 8 spiders with their next read, the blocked site in plain
     words, every fact grouped by source with 'used by' tags, reading mode on by default, Open the full brain -> ../brainview.html, Esc
     closes; 0 page / console errors; no sideways scroll; the frame loop keeps running and the wall is not repainted under the sheet.
  c. with tests/fixtures/brain_summary.sample.json (served fresh): the corner number = the brain's total, 5 areas with counts and new this
     week, the newest learnings (an unsafe line dropped), the brain's 3 lessons. An old summary (10 days) -> the Scout's facts only.
  d. a stale crawler.json (5 days) -> a plain 'Last read' line; no spiders/blocked fields -> the schedule falls back, no error.
  e. PC 1920x1080: the stone in the screen's bottom-left corner, the sheet is one wide two-column panel.
Run: python -X utf8 -m tests.test_scout_obsidian [--static]
"""
from __future__ import annotations

import datetime as dt
import functools
import http.server
import json
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
HUBS = os.path.join(WEB, "renaissance", "hubs")
FIX = os.path.join(ROOT, "tests", "fixtures", "brain_summary.sample.json")
RES = []
ACCOUNT_FILES = re.compile(r"trading/trades\.json|money/|goals\.json|truth\.json|accounts\.json|board[/_.]|dash[\w-]*\.json|payday|mffu", re.I)
ACCOUNT_WORDS = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount", re.I)
BOT_WORDS = re.compile(r"\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b")


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok or not why else "  -> " + str(why)[:300]))


def read(name):
    with open(os.path.join(HUBS, name), encoding="utf-8") as fh:
        return fh.read()


def code(src):
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S))


def static():
    files = ["scout.html", "s_scout.js", "s_obsidian.js", "s_stone.js", "crawler.css", "web3d.css", "s_web3d.js"]
    hexy = re.compile(r"honeycomb|hexPath|vaultHex|vaultSpots|cr-vgraph|cr-vcomb|cr-vhex|cr-vault|crVault|"
                      r"polygon\(\s*50% 0,\s*100% 25%|M20 3l16 9\.5|Math\.PI / 3\) \* i|\(i \* Math\.PI\) / 3", re.I)
    for f in files:
        src = read(f)
        body = re.sub(r"<!--.*?-->", "", code(src), flags=re.S) if f.endswith(".html") else code(src)
        m = hexy.search(body)
        check("no hexagon / honeycomb in %s" % f, not m, m.group(0) if m else "")
    for f in ["s_obsidian.js", "s_stone.js"]:
        src, c = read(f), code(read(f))
        check("%s: no address text" % f, not re.search(r"https?://", c))
        check("%s: reads no account file" % f, not ACCOUNT_FILES.search(src))
        m = ACCOUNT_WORDS.search(c) or BOT_WORDS.search(c)
        check("%s: no money word or bot name in its code" % f, not m, m.group(0) if m else "")
        check("%s: seeded (no Math.random), never innerHTML" % f, "Math.random" not in src and "innerHTML" not in src)
    sh, so, ss = read("scout.html"), read("s_obsidian.js"), read("s_scout.js")
    check("scout.html: the stone button (canvas + count) and THE OBSIDIAN sheet with its parts",
          all(x in sh for x in ('id="crObB"', '<canvas class="cr-ob-c" id="crObC"', 'id="crOb"', 'id="crObStone"', 'id="crObAreas"', 'id="crObLessons"',
                                'id="crObSched"', 'id="crObRead"', 'id="crObCopy"', 'id="crObDl"', 'href="../brainview.html"')))
    check("s_scout.js: stone from s_stone.js, sheet loaded on tap, brain summary only when crawler.json says it exists",
          "from './s_stone.js" in ss and "import('./s_obsidian.js" in ss and "hint.file !== 'brain_summary.json'" in ss)
    check("s_scout.js: one loop: the corner stone and the open sheet draw inside it; the wall is not repainted under an overlay",
          "obFrame(t, dt);" in ss and "if (!covered()) render(t);" in ss and "requestAnimationFrame(up)" not in ss and "requestAnimationFrame" not in so)
    check("s_scout.js: sparks land on a cached spot (no layout read per frame in drawFly)",
          "getBoundingClientRect" not in ss[ss.index("function drawFly"):ss.index("function drawFly") + 900])
    # HUB_USE mirrors each hub's own scout config
    use = dict(re.findall(r"\['([^']+)', (\{[^}]*\})\]", so))
    names = {"terrain": "Market terrain", "vol": "Volatility weather", "calendar": "Event clock", "brain": "Research galaxy", "liquidity": "Liquidity map",
             "gamma": "Gamma field", "twins": "Twin days", "earnings": "Earnings radar", "rates": "Rates & Fed"}
    bad = []
    for h, n in names.items():
        m = re.search(r"\bscout: (\{[^}]*\})", read("s_%s.js" % h))
        if not m or use.get(n, "").replace(" ", "") != m.group(1).replace(" ", ""):
            bad.append((h, m.group(1) if m else None, use.get(n)))
    check("s_obsidian.js: HUB_USE = each hub's own 'Scout found' rule (so 'used by' is true)", not bad, bad)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        check("playwright available", False, str(e))
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    crawler = json.load(open(os.path.join(WEB, "nq", "hubs", "crawler.json"), encoding="utf-8"))
    nfacts = len([m for m in crawler.get("memory", []) if m.get("t")])
    fix = json.load(open(FIX, encoding="utf-8"))
    now = dt.datetime.now(dt.timezone.utc).astimezone()

    def page(ctx, brain=None, crawl=None):
        pg = ctx.new_page()
        errs, cerrs = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: cerrs.append(m.text) if m.type == "error" else None)
        if crawl is not None or brain is not None:
            cj = dict(crawl if crawl is not None else crawler)
            if brain is not None:
                cj["brain"] = {"file": "brain_summary.json", "asof": brain["asof"], "total": brain["total"]}
                pg.route("**/nq/hubs/brain_summary.json", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(brain)))
            pg.route("**/nq/hubs/crawler.json", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(cj)))
        pg.goto(base + "renaissance/hubs/scout.html", wait_until="load")
        pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 5", timeout=45000)
        pg.wait_for_timeout(600)
        return pg, errs, cerrs

    lit_js = """(id) => { const c = document.getElementById(id), g = c.getContext('2d'), d = g.getImageData(0, 0, c.width, c.height).data;
        let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i] > 40) n++; return { n, w: c.width, cw: c.getBoundingClientRect().width }; }"""
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=3, is_mobile=True, has_touch=True)
            # a. the Scout alone: the real crawler.json minus its brain hint (the live file has one once the vault is built)
            pg, errs, cerrs = page(ctx, crawl={k: v for k, v in crawler.items() if k != "brain"})
            st = pg.evaluate(lit_js, "crObC")
            check("phone: the corner stone draws at 3x pixels (lit)", st["n"] > 40 and abs(st["w"] - round(st["cw"] * 3)) <= 1, st)
            n = pg.evaluate("() => document.getElementById('crObN').textContent")
            check("phone: the corner count = the Scout's facts (no brain summary yet)", n == str(nfacts), (n, nfacts))
            hexn = pg.evaluate("""() => [...document.querySelectorAll('*')].filter((e) => { const c = getComputedStyle(e).clipPath || '';
                return (c.match(/%/g) || []).length >= 12 || /vgraph|vault|hive-cell/.test(e.className && e.className.baseVal != null ? e.className.baseVal : e.className); }).length""")
            check("phone: no hexagon element on the page", hexn == 0, hexn)
            f0 = pg.evaluate("HUB.frames")
            pg.tap("#crObB")
            pg.wait_for_function("window.SCOUT_OB && SCOUT_OB.open", timeout=15000)
            pg.wait_for_timeout(1200)
            o = pg.evaluate("""() => { const s = document.getElementById('crOb'), r = s.querySelector('.cr-obin').getBoundingClientRect();
                return { vis: !s.hidden, h: r.height, top: r.top, lessons: document.querySelectorAll('#crObLessonsL li').length,
                  sched: document.querySelectorAll('#crObSchedL li').length, blk: document.getElementById('crObBlocked').textContent,
                  rows: document.querySelectorAll('#crObL .cr-vfacts li').length, mini: document.querySelectorAll('#crObL .cr-obmini').length,
                  reading: s.classList.contains('is-reading'), brain: document.getElementById('crObBrain').getAttribute('href'),
                  areas: document.getElementById('crObAreas').hidden, total: document.getElementById('crObTotal').textContent,
                  sw: document.documentElement.scrollWidth, read: document.getElementById('crObPick').innerText,
                  snext: document.getElementById('crObSchedS').textContent } }""")
            check("phone: THE OBSIDIAN opens as a full-height sheet", o["vis"] and o["h"] > 800, o)
            st = pg.evaluate(lit_js, "crObStone")
            check("phone: the large stone draws at 3x pixels (lit)", st["n"] > 400 and abs(st["w"] - round(st["cw"] * 3)) <= 1, st)
            check("phone: 3 lessons this week (the Scout's own, no brain yet); no areas block; the count = the Scout's facts",
                  o["lessons"] == 3 and o["areas"] and o["total"] == str(nfacts), o)
            check("phone: 12 spiders with their next read (12 species since 12-21); the blocked site said in plain words",
                  o["sched"] == 12 and o["snext"].startswith("Next read") and ("could not reach" in o["blk"]) == bool(crawler.get("blocked")), (o["sched"], o["snext"], o["blk"][:120]))
            check("phone: every fact listed by source, 'used by' tags on some, reading mode on by default",
                  o["rows"] == nfacts and o["mini"] >= 5 and o["reading"], o)
            check("phone: 'Open the full brain' goes to the Brain view page", o["brain"] == "../brainview.html")
            check("phone: no sideways scroll with the sheet open", o["sw"] <= 403, o["sw"])
            pg.evaluate("() => { const r = [...document.querySelectorAll('#crObL button')].find((b) => b.querySelector('.cr-obmini')); r.click(); }")
            rd = pg.evaluate("() => document.getElementById('crObPick').innerText")
            check("phone: a tapped fact opens in the read card with its 'Used by' tags", "USED BY" in rd.upper() and len(rd) > 30, rd[:160])
            bad = ACCOUNT_WORDS.search(pg.evaluate("() => document.getElementById('crOb').innerText")) or BOT_WORDS.search(pg.evaluate("() => document.getElementById('crOb').innerText"))
            check("phone: no $ amount, money word or bot name in the sheet", not bad, bad.group(0) if bad else "")
            pg.click("#crObRead")
            check("phone: reading mode turns off and on", not pg.evaluate("() => document.getElementById('crOb').classList.contains('is-reading')"))
            pg.click("#crObRead")
            f1 = pg.evaluate("HUB.frames"); pg.wait_for_timeout(700); f2 = pg.evaluate("HUB.frames")
            check("phone: the one frame loop keeps running with the sheet open (the stone turns)", f2 > f1 > f0, (f0, f1, f2))
            check("phone: the wall is not repainted under the sheet", pg.evaluate("() => document.documentElement.classList.contains('cr-ob-open')"))
            pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
            check("phone: Esc closes the Obsidian", pg.evaluate("() => document.getElementById('crOb').hidden && !SCOUT_OB.open"))
            check("phone: 0 page errors, 0 console errors", not errs and not cerrs, "; ".join(errs + cerrs)[:300])
            pg.close()

            # c. with the brain summary (fresh), then old
            fresh = dict(fix, asof=now.isoformat(timespec="seconds"))
            pg, errs, cerrs = page(ctx, brain=fresh)
            pg.wait_for_function("document.getElementById('crObN').textContent === '412'", timeout=8000)
            check("brain: the corner number = everything Olympus knows (the brain's total)", pg.evaluate("() => document.getElementById('crObK').textContent") == "Olympus knows")
            pg.tap("#crObB"); pg.wait_for_function("window.SCOUT_OB && SCOUT_OB.open", timeout=15000); pg.wait_for_timeout(1300)
            o = pg.evaluate("""() => ({ areas: [...document.querySelectorAll('#crObAreas li')].map((l) => l.innerText.replace(/\\s+/g, ' ')),
                newN: document.querySelectorAll('#crObNewL li').length, newT: document.getElementById('crObNewL').innerText,
                les: document.getElementById('crObLessonsL').innerText, head: document.getElementById('crObHead').innerText,
                total: document.getElementById('crObTotal').textContent })""")
            check("brain: 5 areas with counts and new this week", len(o["areas"]) == 5 and "Markets" in o["areas"][0] and "131" in o["areas"][0] and "+9 this week" in o["areas"][0], o["areas"])
            check("brain: the newest learnings (the unsafe line with a $ amount dropped) and the brain's headline",
                  o["newN"] == 3 and "$" not in o["newT"] and "swept the overnight high" in o["newT"] and o["head"].startswith("Olympus learned"), o)
            check("brain: its 3 lessons this week; the big number is its total", "afternoon" in o["les"] and o["les"].count("OLYMPUS") >= 1 and o["total"] == "412", o["les"][:200])
            check("brain: 0 page / console errors", not errs and not cerrs, "; ".join(errs + cerrs)[:300])
            pg.close()
            old = dict(fix, asof=(now - dt.timedelta(days=10)).isoformat(timespec="seconds"))
            pg, errs, cerrs = page(ctx, brain=old)
            pg.tap("#crObB"); pg.wait_for_function("window.SCOUT_OB && SCOUT_OB.open", timeout=15000); pg.wait_for_timeout(1000)
            o = pg.evaluate("() => ({ a: document.getElementById('crObAreas').hidden, n: document.getElementById('crObN').textContent, err: document.getElementById('crObStale').hidden })")
            check("brain old (10 days): the Scout's own facts only, no error", o["a"] and o["n"] == str(nfacts) and not errs and not cerrs, (o, errs, cerrs))
            pg.close()

            # d. stale crawler + no spiders/blocked fields
            cj = {k: v for k, v in crawler.items() if k not in ("spiders", "blocked", "brain")}
            cj["asof"] = (now - dt.timedelta(days=5)).isoformat(timespec="seconds")
            pg, errs, cerrs = page(ctx, crawl=cj)
            pg.tap("#crObB"); pg.wait_for_function("window.SCOUT_OB && SCOUT_OB.open", timeout=15000); pg.wait_for_timeout(1000)
            o = pg.evaluate("() => ({ st: document.getElementById('crObStale'), n: document.querySelectorAll('#crObSchedL li').length })".replace("st: document.getElementById('crObStale')", "st: document.getElementById('crObStale').hidden ? '' : document.getElementById('crObStale').innerText"))
            check("stale crawl (5 days): a plain 'Last read' line", o["st"].startswith("Last read"), o)
            check("no spiders field: the schedule falls back to the 12 species, no error", o["n"] == 12 and not errs and not cerrs, (o, errs, cerrs))
            pg.close()
            ctx.close()

            # e. PC
            ctx = b.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            pg, errs, cerrs = page(ctx)
            r = pg.evaluate("() => { const r = document.getElementById('crObB').getBoundingClientRect(); return { l: r.left, b: innerHeight - r.bottom, w: r.width }; }")
            check("PC: the stone sits in the screen's bottom-left corner", r["l"] < 40 and r["b"] < 40 and r["w"] > 100, r)
            pg.click("#crObB"); pg.wait_for_function("window.SCOUT_OB && SCOUT_OB.open", timeout=15000); pg.wait_for_timeout(900)
            o = pg.evaluate("""() => { const m = document.getElementById('crObMain').getBoundingClientRect(), s = document.getElementById('crObSide').getBoundingClientRect();
                return { two: s.left >= m.right - 2 && Math.abs(s.top - m.top) < 4, w: document.querySelector('.cr-obin').getBoundingClientRect().width } }""")
            check("PC: one wide panel, two columns (the stone + learning left, the facts right)", o["two"] and o["w"] > 1100, o)
            pg.hover("#crObL .cr-vfacts li:nth-child(2) button"); pg.wait_for_timeout(200)
            check("PC: pointing at a fact lights it in the stone (picked)", pg.evaluate("SCOUT_OB.pick") >= 0)
            check("PC: 0 page / console errors", not errs and not cerrs, "; ".join(errs + cerrs)[:300])
            ctx.close(); b.close()
    finally:
        srv.shutdown()


def main():
    static()
    if "--static" not in sys.argv:
        browser()
    n, ok = len(RES), sum(RES)
    print("%d/%d passed" % (ok, n))
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
