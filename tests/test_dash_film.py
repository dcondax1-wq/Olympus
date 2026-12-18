"""DASH v7 FILM lane (dash7-film 2026-12-03): the 2-second first-visit boot of the NQ deck (nq/x-film.js + x-film.css), an overlay over Command.

  a. static: x-film.js <= 60 KB, ES5 (Safari 16), no WebGL context of its own (the deck's ONE context is x-gl's), NQX.film.play/skip/state,
     localStorage in try/catch, the off switches (reduced motion, NQX.motion low, Save-Data, ?film=0, automation unless ?film=1), never edits v5.html
  b. Chromium 390 x 844 @2x, nq/v5.html (+ the one wiring line frame adds) with the real-shape fixture: ?film=1 plays and ends by itself in ~2 s,
     the day $ it decodes is Command's own text (or "—"), 0 console errors, no extra WebGL context, Command usable after; one tap leaves it
     playing, three quick taps skip it (owner 12-18: no "TAP TO SKIP" drawn; no tap lands on Command); off under reduced motion, Low motion, ?film=0, automation without ?film=1; once per New York day;
     first paint is not held (FCP before the film's end); frames saved to research/handoff/2026-12-03/dash8/film/ (390 px, dpr 2)

    python -X utf8 tests/test_dash_film.py [--static]
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
JS, CSS = os.path.join(NQ, "x-film.js"), os.path.join(NQ, "x-film.css")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash8", "film")
WIRE = '<link rel="stylesheet" href="x-film.css?v=1"><script defer src="x-film.js?v=2" data-auto></script>'
REAL_PHONE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
GL_SPY = "(() => { const o = HTMLCanvasElement.prototype.getContext; window.__gl = []; HTMLCanvasElement.prototype.getContext = function (t, ...a) { if (/webgl/.test(t)) window.__gl.push(String((new Error()).stack || '').includes('x-film') ? 'film' : 'other'); return o.call(this, t, ...a); }; })()"
FCP = "(() => { window.__fcp = 0; try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') window.__fcp = e.startTime; }).observe({ type: 'paint', buffered: true }); } catch (e) {} })()"
ST = "window.__nqxFilm ? JSON.parse(JSON.stringify(window.__nqxFilm)) : null"
RES: list = []


def check(name, ok, info=None):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def static():
    js = read(JS)
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check("a. x-film.js <= 60 KB, x-film.css present", len(js.encode()) <= 60 * 1024 and os.path.isfile(CSS), len(js.encode()))
    check("a. ES5 for Safari 16: no arrow functions, let, const, class, template strings", not re.search(r"=>|\blet\s|\bconst\s|\bclass\s|`", code))
    check("a. canvas 2D only: never a WebGL context of its own (the deck's ONE context is x-gl's)", "webgl" not in code.lower() and "getContext('2d')" in code)
    check("a. the API: NQX.film = { play, skip, state }, data-auto, window.__nqxFilm, 'nqx-film-end'",
          all(k in js for k in ("W.NQX.film = { play: play, boot: boot, sting: sting, skip:", "data-auto", "W.__nqxFilm", "'nqx-film-end'")))
    check("a. the off switches: reduced motion, NQX.motion.low(), Save-Data, ?film=0, automation unless ?film=1, once per New York day",
          all(k in js for k in ("prefers-reduced-motion", "M.low()", "saveData", "film=0", "navigator.webdriver && !forced", "'nqx.film.day'", "America/New_York")))
    check("a. decode shows block glyphs only while unlocked: never another digit (no believable wrong $)", "GLYPHS = '\\u2588" in js)
    check("a. localStorage only inside try/catch", all("try" in ln for ln in js.splitlines() if "localStorage" in ln and not ln.strip().startswith("*")))
    check("a. the day $ comes from Command itself (#nqfCmd .xc-big) or frame's play({day}), '—' when none: never invented",
          "#nqfCmd .xc-big" in js and "'—'" in js and not re.search(r"\$\d", code))


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.split("?")[0] == "/nq/v5.html":
            html = read(os.path.join(NQ, "v5.html")).replace("</body>", WIRE + "</body>", 1).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionResetError):
            pass


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def page(b, base, q="", real=False, reduced=False, storage=None, w=390, h=844):
    home = json.loads(read(os.path.join(NQ, "fixture.json")))["home"]
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True,
                        reduced_motion="reduce" if reduced else "no-preference")
    errs: list = []
    ctx.add_init_script(GL_SPY)
    ctx.add_init_script(FCP)
    if real:
        ctx.add_init_script(REAL_PHONE)
    for k, v in (storage or {}).items():
        ctx.add_init_script("try { localStorage.setItem(%s, %s); } catch (e) {}" % (json.dumps(k), json.dumps(v)))
    ctx.route("**/*", lambda r: r.fulfill(status=200, body="", content_type="text/plain") if not r.request.url.startswith(base)
              else (r.fulfill(status=200, body=json.dumps(home), content_type="application/json") if r.request.url.split("?")[0].endswith("/home.json") else r.continue_()))
    pg = ctx.new_page()

    def con(m):
        if m.type != "error":
            return
        u = (m.location or {}).get("url", "")
        if "Failed to load resource" in m.text and not ("x-film" in u):
            return   # another lane's file not on this branch (the frame shows "coming")
        errs.append(m.text[:160] + " @ " + u[-60:])
    pg.on("console", con)
    pg.on("pageerror", lambda e: errs.append("page: " + str(e)[:160]))
    pg.goto(base + "/nq/v5.html" + q)
    return ctx, pg, errs


def wait_end(pg, ms=20000):
    pg.wait_for_function("window.__nqxFilm && !/^(idle|waiting|playing)$/.test(window.__nqxFilm.state)", timeout=ms, polling=100)
    return pg.evaluate(ST)


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print(f"SKIP b. browser part: {e.__class__.__name__}")
        return
    srv, base = serve()
    try:
        with sync_playwright() as pw:
            try:   # the shared launcher (the pre-installed Chromium, SwiftShader flags, load-scaled timeouts)
                sys.path.insert(0, os.path.join(ROOT, "tests"))
                import browser_kit as BK
                b = BK.launch(pw)
            except ImportError:
                b = pw.chromium.launch()
            # 1. plays with ?film=1 and ends by itself; the day $ is Command's own
            ctx, pg, errs = page(b, base, "?film=1")
            pg.wait_for_function("window.__nqxFilm && window.__nqxFilm.state === 'playing' && window.__nqxFilm.frames > 1", timeout=20000, polling=50)
            had = pg.evaluate("!!document.querySelector('.nqx-film canvas')")
            s = wait_end(pg)
            pg.wait_for_timeout(2500)
            cmd = pg.evaluate("(document.querySelector('#nqfCmd .xc-big') || {}).textContent || ''")
            check("b. ?film=1: the opening plays (an overlay canvas) and ends by itself (done) in ~2.5 s, the overlay gone",
                  had and s["state"] == "done" and s["ms"] < 5000 and pg.evaluate("!document.querySelector('.nqx-film') && !document.documentElement.classList.contains('nqx-film-on')"), s)
            check("b. the day $ it decoded is Command's own number (or '—' before Command had one); never a stand-in", s["day"] in (cmd.strip(), "—"), (s["day"], cmd))
            gl = pg.evaluate("window.__gl")
            check("b. no WebGL context from the film (the deck keeps ONE: x-gl's)", "film" not in gl and len(gl) <= 1, gl)
            check("b. Command is usable after: its hero is the top element under a tap", pg.evaluate(
                "(() => { const c = document.querySelector('#nqfCmd'); if (!c) return false; const r = c.getBoundingClientRect(); return c.contains(document.elementFromPoint(r.left + r.width / 2, Math.max(r.top + 30, 80))); })()"))
            fcp = pg.evaluate("window.__fcp")
            check("b. first paint is not held: first-contentful-paint happened (the film is an overlay over a painted page)", fcp > 0, fcp)
            check("b. 0 console errors, 0 page errors", not errs, errs)
            ctx.close()
            # 1b. frame's boot({onDone}): called once when it does not play (automation)
            ctx, pg, errs = page(b, base, "?film=0")
            pg.wait_for_function("window.NQX && window.NQX.film", timeout=20000)
            got = pg.evaluate("new Promise((r) => { let n = 0; window.NQX.film.boot({ onDone: (s) => { n++; setTimeout(() => r([n, s]), 300); } }); })")
            check("b. NQX.film.boot({onDone}): onDone runs exactly once even when the film does not play", got == [1, "off"], got)
            ctx.close()
            # 2. owner 12-18: one tap leaves it playing, three quick taps skip it, and never land on Command
            ctx, pg, errs = page(b, base, "?film=1")
            pg.wait_for_function("window.__nqxFilm && window.__nqxFilm.frames > 2", timeout=20000, polling=50)
            url = pg.url
            pg.mouse.click(195, 420)
            pg.wait_for_timeout(300)
            one = pg.evaluate("window.__nqxFilm.state")
            t0 = time.time()
            for _ in range(3):
                pg.mouse.click(195, 420)
            s = wait_end(pg, 5000)
            pg.wait_for_timeout(400)
            check("b. one tap leaves it playing; three quick taps anywhere skip it (skipped, well under a second) and do not open anything",
                  one == "playing" and s["state"] == "skipped" and pg.url == url and time.time() - t0 < 3, (one, s, pg.url, round(time.time() - t0, 2)))
            ctx.close()
            # 3. off: reduced motion, Low motion, ?film=0, automation without ?film=1
            for name, kw in (("reduced motion (even with ?film=1)", {"q": "?film=1", "reduced": True}), ("Low motion (nqx.motion = low, even with ?film=1)", {"q": "?film=1", "storage": {"nqx.motion": "low"}}),
                             ("?film=0 on a real phone", {"q": "?film=0", "real": True}), ("automation without ?film=1", {"q": ""})):
                ctx, pg, errs = page(b, base, **kw)
                pg.wait_for_function("window.NQX && window.NQX.film", timeout=20000)
                pg.wait_for_timeout(500)
                s = pg.evaluate(ST)
                check(f"b. off under {name}: no overlay", s["state"] == "off" and not pg.evaluate("!!document.querySelector('.nqx-film')"), s)
                ctx.close()
            # 4. once per New York day (a real phone: navigator.webdriver false)
            ctx, pg, errs = page(b, base, "", real=True)
            pg.wait_for_function("window.__nqxFilm && window.__nqxFilm.state !== 'idle'", timeout=20000, polling=50)
            first = pg.evaluate(ST)["state"]
            wait_end(pg)
            pg.reload()
            pg.wait_for_function("window.NQX && window.NQX.film && window.__nqxFilm.state !== 'idle'", timeout=20000)
            again = pg.evaluate(ST)
            check("b. once per New York day: the first visit plays, the next that day does not", first == "playing" and again["state"] == "off" and again["why"] == "seen today", (first, again))
            ctx.close()
            # 5. frames for the critic (390 px, dpr 2), the clock held (?filmat)
            os.makedirs(SHOTS, exist_ok=True)
            for name, t in (("1_space_dive", 0.35), ("2_planet_lights", 0.75), ("3_atmosphere_entry", 1.0), ("4_nq_city_descent", 1.45), ("5_city_settles", 1.75),
                            ("6_day_decodes", 2.0), ("6b_day_decodes_demo", 2.0), ("7_handoff_command", 2.2)):
                ctx, pg, errs = page(b, base, f"?film=1&filmat={t}" + ("&demo=1" if "demo" in name else ""))
                pg.wait_for_function("window.__nqxFilm && (window.__nqxFilm.hold || 0) > 3", timeout=20000, polling=50)
                if t >= 1.9:
                    pg.wait_for_timeout(2500)   # Command has its number by now: the frame decodes the real one
                pg.screenshot(path=os.path.join(SHOTS, name + ".png"))
                ctx.close()
            # 6. the station stingers: prepared in idle time, they play over the page (no film needed), hide after, and stay off under reduced motion
            ctx, pg, errs = page(b, base)
            pg.wait_for_function("window.NQX && window.NQX.film", timeout=20000)
            pg.wait_for_timeout(1500)
            check("b. stingers: the canvas + context are made in idle time after load (before any tab change)", pg.evaluate("!!window.__nqxFilm.stingReady && !!document.querySelector('.nqx-sting')"))
            for kind in ("sweep", "flare", "warp"):
                pg.evaluate(f"window.NQX.film.sting('{kind}', {{ hold: 0.45 }})")   # the capture: one held moment
                pg.wait_for_timeout(300)
                pg.screenshot(path=os.path.join(SHOTS, f"8_sting_{kind}.png"))
                ms = pg.evaluate(f"window.NQX.film.sting('{kind}')")                 # the real one replaces it
                pg.wait_for_timeout(ms + 400)
                gone = pg.evaluate("(() => { const s = document.querySelector('.nqx-sting'); return !!s && s.style.visibility === 'hidden' && s.width <= innerWidth && getComputedStyle(s).pointerEvents === 'none'; })()")
                check(f"b. sting('{kind}'): plays {ms} ms (300-420) over the page at 1 CSS px per pixel, never takes a tap, hides after", 300 <= ms <= 420 and gone, (ms, gone))
            # motion round 2: at 4x CPU every stinger step stays under 50 ms (the 373 ms first step came from re-allocating the canvas)
            cdp = ctx.new_cdp_session(pg)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            for kind in ("sweep", "flare", "warp", "sweep"):
                ms = pg.evaluate(f"window.NQX.film.sting('{kind}')")
                pg.wait_for_timeout(ms + 300)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            sm = pg.evaluate("[window.__nqxFilm.stingMax, window.__nqxFilm.stingSlow || 0]")
            check("b. 4x CPU: the longest stinger step < 50 ms, none cut short", sm[0] < 50 and sm[1] == 0, sm)
            check("b. stingers: 0 console errors", not errs, errs)
            ctx.close()
            ctx, pg, errs = page(b, base, reduced=True)
            pg.wait_for_function("window.NQX && window.NQX.film", timeout=20000)
            check("b. stingers off under reduced motion (sting() returns 0)", pg.evaluate("window.NQX.film.sting('flare')") == 0)
            ctx.close()
            ctx, pg, errs = page(b, base)
            pg.wait_for_timeout(3000)
            pg.screenshot(path=os.path.join(SHOTS, "9_command_after.png"))
            ctx.close()
            check("b. 12 frames saved in research/handoff/2026-12-03/dash8/film/", len([f for f in os.listdir(SHOTS) if f.endswith(".png")]) >= 12)
            b.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    bad = RES.count(False)
    print(f"\nfilm: {len(RES) - bad}/{len(RES)} passed", flush=True)
    sys.exit(1 if bad else 0)
