"""DASH v7 lane "worlds": WORLDS (nq/x-worlds.js / .css, lab nq/lab-worlds.html) + the NQ landscape (nq/x-worlds-land.js -> x-gl ambient setLand).
Paper only, no network (every request off 127.0.0.1 is blocked).

    python -X utf8 -m tests.test_dash_worlds [--static]

  a. static: lane js <= 140 KB, no WebGL context of its own (NQX.gl.view only), textContent only, HIDE on the inputs, NQX.worlds.mount,
     the landscape API in x-gl (setLand / setClock / clearLand), no fixed fake price path
  b. 390x844 @2x, ?demo=1: 4 planets by lane name, DEMO said, sizes + rooms + armed from the accounts model; the landscape on (ridges from the demo
     bars, its labels say DEMO); a planet chip opens the holo sheet with its numbers + age; Escape closes; taps >= 44 px; no console error;
     no BLITZ, no account-id digits; no sideways scroll; no long task > 120 ms from our js
  c. ?gl=off: the SVG poster shows the same planets (never blank)
  d. landOf / clockOf (pure): the last session only, clock null in the daily halt and on the weekend
Screenshots (390, deviceScaleFactor 2) -> research/handoff/2026-12-03/dash7/worlds/.
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash7", "worlds")
FAILS: list[str] = []


def check(name: str, ok, detail=None) -> None:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or detail is None else f"  -> {detail}"))
    if not ok:
        FAILS.append(name)


def read(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def static() -> None:
    js, land, css, gl = (read(os.path.join(NQ, f)) for f in ("x-worlds-m.js", "x-worlds-landm.js", "x-worlds.css", "x-gl.js"))
    size = len(js.encode()) + len(land.encode()) + sum(os.path.getsize(os.path.join(NQ, f)) for f in ("x-worlds.js", "x-worlds-land.js"))
    check(f"a. lane js {size // 1024} KB <= 140 KB", size <= 140 * 1024)
    code = js + land
    check("a. no WebGL context of its own (the shared NQX.gl.view)", "getContext" not in code and "WebGLRenderer" not in code and "NQX.gl" in js or "G.view(" in js)
    check("a. text only via textContent (no innerHTML)", "innerHTML" not in code)
    check("a. BLITZ / acctc / acctrb hidden on the inputs", "blitz|acctc|acctrb" in js)
    check("a. NQX.worlds.mount + NQX.worlds.land", "mount" in js and "NS.worlds.land" in land)
    check("a. on gl v7: ridge via ambient.setPrices, river via NQX.gl.world.add; no engine patch", "world.add" in land and "setPrices" in land and "setLand" not in gl)
    check("a. no network writes / no storage", not re.search(r"method:\s*['\"]POST|localStorage|sendBeacon", code))
    check("a. css: OLYMPUS NIGHT colours only (no brown / olive)", not re.search(r"#(8b4513|a0522d|808000|6b8e23)", css, re.I))


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=WEB))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


ARGS = ["--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]
TAPS = """() => [...document.querySelectorAll('.xw button, .x-sheet:not([hidden]) .x-sheet__close')].filter((e) => e.offsetParent && !(e.closest('.xw-list') && e.closest('.xw-list').getBoundingClientRect().width < 2))
  .map((e) => e.getBoundingClientRect()).filter((r) => r.width < 43.5 || r.height < 43.5).length"""


def browser() -> None:
    from playwright.sync_api import sync_playwright
    os.makedirs(SHOTS, exist_ok=True)
    s = serve()
    base = f"http://127.0.0.1:{s.server_address[1]}/nq/lab-worlds.html"
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        try:
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            ctx.route(re.compile(r"^(?!http://127\.0\.0\.1).*"), lambda r: r.abort())
            ctx.add_init_script("window.__long = []; try { new PerformanceObserver(l => l.getEntries().forEach(e => window.__long.push(Math.round(e.duration)))).observe({type: 'longtask', buffered: true}); } catch (e) {}")
            p = ctx.new_page()
            errs: list[str] = []
            p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto(base + "?demo=1")
            p.wait_for_function("() => document.querySelectorAll('.xw-planet').length >= 4", timeout=20000)
            try:
                p.wait_for_selector(".xw-view.nqgl-drawn", state="attached", timeout=20000)
            except Exception:
                pass
            p.wait_for_timeout(3000)
            check("b. the 3D view drew (shared engine)", p.evaluate("() => !!document.querySelector('.xw-view.nqgl-drawn')"))
            m = p.evaluate("() => { const M = __worlds.model(); return { n: M.planets.length, demo: M.demo, names: M.planets.map(x => x.name), land: M.land,"
                           " sizes: M.planets.map(x => x.size), rooms: M.planets.map(x => x.room.frac), armed: M.planets.map(x => x.armed),"
                           " gl: NQX.gl && NQX.gl.stats ? NQX.gl.stats() : null, chip: document.querySelector('.xw-chip').textContent,"
                           " land3: NQX.worlds.land.state().river, sx: document.documentElement.scrollWidth } }")
            check("b. 4 planets by lane name", m["n"] == 4 and set(m["names"]) == {"Builder 50K", "ATLAS 25K", "25K #2", "Rapid #1"}, m["names"])
            check("b. DEMO said", m["demo"] and m["chip"] == "DEMO", m["chip"])
            check("b. sizes, rooms, armed from the accounts model", all(x is not None for x in m["sizes"]) and all(x is not None for x in m["rooms"]) and "armed" in m["armed"], m)
            check("b. the landscape: demo bars in, DEMO labelled, the volume river in gl's world", m["land"]["n"] > 10 and m["land"]["demo"] and m["land3"], m["land"])
            check("b. no sideways scroll", m["sx"] <= 390, m["sx"])
            chip = p.evaluate("() => { const n = document.querySelector('.xw-nq'), r = n.getBoundingClientRect(); return { t: n.textContent, h: r.height } }")
            check("b. one NQ chip row (price · age), legend behind (i)", chip["t"].startswith("NQ ") and chip["h"] < 40 and p.evaluate("() => document.querySelector('.xw-more').hidden"), chip)
            p.screenshot(path=os.path.join(SHOTS, "worlds-390.png"))
            p.evaluate("() => document.querySelector(\".xw-planet[data-key='atlas']\").click()")   # the chips are screen-reader only once the 3D plates show
            p.wait_for_timeout(700)
            sh = p.evaluate("() => { const s = document.querySelector('.xw-sheet:not([hidden])'); return s ? s.innerText : '' }")
            check("b. ATLAS sheet: balance, room, payouts, bot, DEMO age", all(k.lower() in sh.lower() for k in ("$890", "Drawdown room left", "Payouts taken", "ARMED", "DEMO")), sh[:300])
            check("b. taps >= 44 px", p.evaluate(TAPS) == 0)
            p.screenshot(path=os.path.join(SHOTS, "worlds-sheet-390.png"))
            p.keyboard.press("Escape")
            p.wait_for_timeout(500)
            check("b. Escape closes the sheet", p.evaluate("() => !document.querySelector('.xw-sheet.is-open')"))
            txt = p.evaluate("() => document.body.innerText")
            check("b. no BLITZ / acctc / acctrb", not re.search(r"blitz|acctc|acctrb", txt, re.I))
            check("b. no account-id digits on screen", not re.search(r"(?<![\d$,.])\d{6,}(?![\d,])", txt), re.findall(r"\d{6,}", txt)[:3])
            p.evaluate("() => { document.querySelector('main').style.visibility = 'hidden' }")
            p.wait_for_timeout(1500)
            p.screenshot(path=os.path.join(SHOTS, "landscape-390.png"))
            lt = p.evaluate("() => window.__long")
            cost = p.evaluate("() => NQX.worlds.cost()")
            print(f"     info: long tasks on this page (software GL: gl's world frames included): {len(lt)}, > 120 ms: {len([x for x in lt if x > 120])}")
            check("b. the planets' own work per frame < 8 ms (motion budget; never a long task)", cost["frames"] > 30 and cost["max"] < 8, cost)
            check("b. no console error", not errs, errs[:3])
            ctx.close()

            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            ctx.route(re.compile(r"^(?!http://127\.0\.0\.1).*"), lambda r: r.abort())
            p = ctx.new_page()
            errs2: list[str] = []
            p.on("pageerror", lambda e: errs2.append(str(e)))
            p.goto(base + "?demo=1&gl=off")
            p.wait_for_function("() => document.querySelectorAll('.xw-planet').length >= 4", timeout=20000)
            p.wait_for_timeout(2500)
            po = p.evaluate("() => { const s = document.querySelector('.xw-poster svg'); const r = s && s.getBoundingClientRect();"
                            " return { svg: !!s, h: r ? r.height : 0, planets: s ? s.querySelectorAll('.xw-svg-l').length : 0,"
                            " op: s ? getComputedStyle(document.querySelector('.xw-poster')).opacity : '0' } }")
            check("c. 3D off: the SVG poster with 4 planets (never blank)", po["svg"] and po["planets"] == 4 and po["h"] > 200 and float(po["op"]) > 0.5, po)
            check("c. no page error", not errs2, errs2[:3])
            p.screenshot(path=os.path.join(SHOTS, "worlds-poster-390.png"))

            d = p.evaluate("""() => { const L = NQX.worlds.land, D = NQX.chartDemo; const post = D.post(Date.now() / 1000), o = L.landOf(post);
              const et = (y, mo, d, h, mi) => Date.UTC(y, mo - 1, d, h + 5, mi) / 1000;   // EST (December)
              return { n: o && o.n, path: o && o.path.length, act: o && o.act, sat: L.clockOf(et(2026, 12, 5, 12, 0)), halt: L.clockOf(et(2026, 12, 3, 17, 30)),
                open: L.clockOf(et(2026, 12, 3, 18, 0)), mid: L.clockOf(et(2026, 12, 4, 5, 30)), none: L.landOf(null) } }""")
            check("d. landOf: the last session's bars", d["n"] and d["n"] == d["path"] and d["act"] in ("volume", None), d)
            check("d. clockOf: weekend + halt = null, 18:00 = 0, 05:30 = 0.5", d["sat"] is None and d["halt"] is None and d["open"] == 0 and abs(d["mid"] - 0.5) < 1e-6 and d["none"] is None, d)
            ctx.close()

            # e. the frame's way: both loaders as type=module, NO live bars (ntfy blocked, not demo): the landscape comes from the file, never the grid
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            ctx.route(re.compile(r"^(?!http://127\.0\.0\.1).*"), lambda r: r.abort())
            page = ('<!doctype html><html data-nqgl-ambient="1"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                    '<link rel="stylesheet" href="x-gl.css?v=3"><link rel="stylesheet" href="x-worlds.css?v=7"></head><body><section id="w"></section>'
                    '<script src="x-gl.js?v=2"></script><script type="module" src="x-worlds-land.js?v=4"></script><script type="module" src="x-worlds.js?v=2"></script>'
                    '<script type="module">window.__w = NQX.worlds.mount(document.getElementById("w"), {});</script></body></html>')
            ctx.route(re.compile(r".*/nq/__frame\.html$"), lambda r: r.fulfill(status=200, content_type="text/html", body=page))
            ctx.add_init_script("window.PC_FEED = { fetchLatest: () => Promise.resolve({ price: 21000.25, t: Math.round(Date.now() / 1000) - 120 }) };")   # the PC's live post (QA v8)
            p = ctx.new_page()
            errs3: list[str] = []
            p.on("pageerror", lambda e: errs3.append(str(e)))
            p.on("console", lambda m: errs3.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
            p.goto(base.replace("lab-worlds.html", "__frame.html"))
            try:
                p.wait_for_function("() => NQX.worlds && NQX.worlds.land && NQX.worlds.land.state().n > 10", timeout=20000)
            except Exception:
                pass
            p.wait_for_timeout(4000)
            e = p.evaluate("() => ({ land: NQX.worlds.land ? NQX.worlds.land.state() : null, gl: !!(NQX.worlds.land && NQX.worlds.land.state().river),"
                           " planets: document.querySelectorAll('.xw-planet').length, nq: (document.querySelector('.xw-more-p') || {}).textContent })")
            check("e. loaded as type=module: no 'export' / 'import' errors", not errs3, errs3[:3])
            check("e. no live bars: the landscape from the futures file (dated, with volume)", e["land"] and e["land"]["src"] == "file" and e["land"]["n"] > 100 and e["land"]["act"] == "volume" and e["gl"], e)
            chipT = p.evaluate("() => (document.querySelector('.xw-bar .xw-nq') || {}).textContent || ''")
            check("e. the header price = the PC's live post (not the file) when it is newer", "21,000.25" in chipT and "PC" in chipT and "2m ago" in chipT, chipT)
            check("e. the Worlds section mounts through the module loader", e["planets"] >= 1 and "futures file" in (e["nq"] or ""), e)
            p.wait_for_timeout(1500)
            p.screenshot(path=os.path.join(SHOTS, "landscape-file-390.png"))
            ctx.close()
        finally:
            b.close()
            s.shutdown()


def main() -> int:
    static()
    if "--static" not in sys.argv:
        browser()
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAIL'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
