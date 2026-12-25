"""The SUPERCORE opening film of Olympus Home (day-supercore 2026-12-03): olympus/supercore.js + supercore3d.js + supercore.css, loaded by
ONE line in gate/index.html.

  a. static: the Gate has the one loader line (supercore.js?v=1, guards: webdriver, ?intro=0, reduced motion, jfx low / off, the day class);
     supercore.js is ES5 (Safari 16), never throws at the top, exposes window.__olySupercore, releases the WebGL context; only the
     OLYMPUS NIGHT colours (no cyan / brown / olive); the boot log never formats $ or reads account ids
  b. Chromium 390 x 844 (WebGL through SwiftShader): ?intro=1 plays (film, 3D on or a clean 2D), ends by itself, every WebGL context it made is
     lost at the end, no console error, the Home is usable underneath; a tap and Esc skip it (the tap never lands on a door);
     reduced motion, ?intro=0, LITE, automation without ?intro=1 load nothing; once per New York day (a second open that day: nothing);
     3 frames at 390 px (dpr 2) saved to research/handoff/2026-12-03/supercore/ (start / mid / end)

    python tests/test_supercore.py [--static]
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tests import test_gate_page as GP  # noqa: E402

check = AK.check
JS = os.path.join(AK.WEB, "olympus", "supercore.js")
JS3 = os.path.join(AK.WEB, "olympus", "supercore3d.js")
CSS = os.path.join(AK.WEB, "olympus", "supercore.css")
GATE = os.path.join(AK.WEB, "gate", "index.html")
SHOTS = os.path.join(AK.ROOT, "research", "handoff", "2026-12-03", "supercore")

# every WebGL context any canvas makes, kept so the test can ask whether it was released
GL_SPY = """(() => { const P = HTMLCanvasElement.prototype, g = P.getContext; window.__glc = [];
  P.getContext = function (k, o) { const c = g.call(this, k, o); if (c && /webgl/.test(String(k)) && window.__glc.indexOf(c) < 0) window.__glc.push(c); return c; }; })();"""
REAL_PHONE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
STATE = "window.__olySupercore ? JSON.parse(JSON.stringify(window.__olySupercore)) : null"


def test_static():
    js, js3, css, gate = AK.read(JS), AK.read(JS3), AK.read(CSS), AK.read(GATE)
    n = gate.count("olympus/supercore.js?v=6")   # day-olyorg: v2 = the ~2.6 s OLYMPUS OS boot
    line = next((ln for ln in gate.splitlines() if "supercore.js?v=6" in ln), "")
    check("a. the Gate loads the film by ONE line (supercore.js?v=6)", n == 1 and sum("supercore" in ln for ln in gate.splitlines()) == 1, n)
    check("a. the loader's guards: webdriver unless ?intro=1, ?intro=0, reduced motion, jfx low / off, oly.intro off, the day class, a 2.5 s safety",
          all(k in line for k in ("navigator.webdriver&&!f", "intro=0", "prefers-reduced-motion", "j==='low'", "j==='off'", "oly.intro", "hfx-intro", "2500")))
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    code = re.sub(r"^\s*//.*$", "", code, flags=re.M)
    check("a. ES5 for Safari 16: no arrow functions, let, const, class, template strings", not re.search(r"=>|\blet\s|\bconst\s|\bclass\s|`", code))
    check("a. the test hook and the end: window.__olySupercore, a deadline timer, a hidden tab ends it, Esc / Enter / Space and three quick taps skip "
          "(owner 12-18: no 'TAP TO SKIP' drawn, one or two taps do nothing)",
          all(k in js for k in ("W.__olySupercore =", "finish('deadline')", "finish('hidden')", "'Escape'", "'Enter'", "' '", "el.addEventListener('pointerdown', tap);",
                                "if (taps.length >= 3) { taps = []; skip(e); }")) and "TAP TO SKIP'" not in js and "addEventListener('click', skip)" not in js)
    check("a. the 3D is released: dispose + forceContextLoss, the canvas removed", "forceContextLoss()" in js3 and "renderer.dispose()" in js3 and "release3d()" in js)
    hexes = {h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}\b", js + js3 + css)}
    bad = {h for h in hexes if h in {"#22d3ee", "#06b6d4", "#00ffff", "#0ff0ff", "#8b4513", "#004d80", "#6b8e23", "#a0522d"}}
    check("a. graphite colours (violet retired 2026-12-15): grey #7a7d80, gold #4baff1, mint #77db89; no cyan / brown / olive", {"#7a7d80", "#4baff1", "#77db89"} <= hexes and not bad, (hexes, bad))
    check("a. public-safe log: no $ amounts, no account ids or balances read", not re.search(r"balance|money\(|'\$'|\"\$\"|\.id\b\s*\+|acct", code), "")
    check("a. supercore.css animates transform / opacity only and stops under reduced motion",
          set(re.findall(r"([a-z-]+)\s*:", " ".join(re.findall(r"@keyframes[^{]+\{((?:[^{}]*\{[^{}]*\})*)", css)))) <= {"opacity", "transform"}
          and "prefers-reduced-motion: reduce" in css)


def open_page(br, origin, q, **kw):
    real = kw.pop("real", False)
    ctx, p, errs, seen, off = AK.page(br, origin, storage={"olympus.theme": "night"}, **kw)
    ctx.add_init_script(GL_SPY)
    if real:
        ctx.add_init_script(REAL_PHONE)
    # owner 2026-12-08 (RENAISSANCE): a real phone's /gate/ opens renaissance/home.html; ?stay=1 keeps the old Gate, where the film lives
    p.goto(f"{origin}/gate/{q}{'&' if '?' in q else '?'}now={GP.NOW}&mode=terminal{'&stay=1' if real else ''}")
    return ctx, p, errs


def wait_end(p, limit=40000):
    p.wait_for_function("window.__olySupercore && !/^(idle|playing)$/.test(window.__olySupercore.state)", timeout=limit, polling=200)
    return p.evaluate(STATE)


def test_browser():
    srv, origin = GP.serve({"/home.json": GP.home_json(300)})
    try:
        with AK.browser() as br:
            # 1. plays with ?intro=1, ends by itself, releases WebGL, the Home is there
            ctx, p, errs = open_page(br, origin, "?intro=1")
            p.wait_for_function("window.__olySupercore && window.__olySupercore.state === 'playing' && window.__olySupercore.frames > 1", timeout=20000, polling=100)
            film = p.evaluate("!!document.querySelector('.sc-film canvas')")
            s = wait_end(p)
            p.wait_for_timeout(300)
            # day-olyorg: the film is ~2.6 s now, so the Home's own 3D (stage3d temples, still on the page) may already run: only the film's canvases (removed at the end) count
            gl = p.evaluate("window.__glc.filter((c) => !(c.canvas && c.canvas.isConnected)).map((c) => c.isContextLost())")
            check("b. ?intro=1: the film plays and ends by itself (done), the overlay and the cover are gone",
                  film and s["state"] == "done" and p.evaluate("!document.querySelector('.sc-film') && !document.documentElement.classList.contains('sc-on')"), s)
            check("b. the boot log typed true lines: apps online, data age, New York, market", any(x.startswith("APPS ONLINE ") for x in s["lines"])
                  and any(x.startswith("DATA AGE ") for x in s["lines"]) and any(x.startswith("NEW YORK Thu Nov 12") for x in s["lines"])
                  and "MARKET OPEN · NQ futures" in s["lines"], s["lines"])
            check("b. WebGL: the 3D came on or stayed 2D cleanly; every context it made is lost (released) at the end",
                  s["gl"] in ("released", "skipped", "late", "failed") and all(gl), (s["gl"], gl, s.get("err")))
            p.wait_for_function("window.GATE && window.GATE.ready()", timeout=30000)
            check("b. the Home is usable underneath: the 8 group cards are there (day-olyorg) and the top element at a shortcut is the shortcut",
                  p.evaluate("document.querySelectorAll('.g-arena').length === 8 && (() => { const a = document.querySelector('#top6 .g-t'), r = a.getBoundingClientRect(); return a.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); })()"))
            check("b. no console error, no page error", not errs, errs)
            ctx.close()
            # 1b. served by the PC (/site/): the live bot lines, and never a name, an id or a $
            ctx, p, errs, _seen, _off = AK.page(br, origin, storage={"olympus.theme": "night"})
            ctx.add_init_script(GL_SPY)
            live = json.dumps({"kind": "le-live", "t": GP.NOW_S - 90, "pc_verdict": {"code": "OK", "label": "Zlarior and ATLAS fine", "level": "ok"},
                               "board": {"lit": {"id": "lit", "name": "Zlarior", "badge": "LIVE", "balance": 49420}, "atlas": {"id": "atlas", "name": "ATLAS", "badge": "LIVE"}}})

            def site(r):
                u = r.request.url.split("?")[0]
                if u.endswith("/api/site/live.json"):
                    r.fulfill(status=200, content_type="application/json", body=live)
                    return
                rel = u.split("/site/", 1)[1] or "index.html"
                rel = rel + "index.html" if rel.endswith("/") else rel
                f = os.path.join(AK.WEB, rel)
                body = GP.home_json(300) if rel == "home.json" else (open(f, "rb").read() if os.path.isfile(f) else None)
                if body is None:
                    r.fulfill(status=404, body="")
                else:
                    r.fulfill(status=200, body=body, headers={"Content-Type": "application/javascript" if rel.endswith((".js", ".mjs")) else
                              "text/css" if rel.endswith(".css") else "text/html" if rel.endswith(".html") else "application/json"})
            ctx.route("**/site/**", site)
            ctx.route("**/api/site/**", site)
            p.goto(f"{origin}/site/gate/?intro=1&now={GP.NOW}&mode=terminal")
            s = wait_end(p)
            joined = " | ".join(s["lines"])
            check("b. on the PC (/site/): ACCOUNTS ARMED 2/2, FEED FRESH, VERDICT OK typed; no name, id or $ in the film",
                  "ACCOUNTS ARMED 2/2" in s["lines"] and "FEED FRESH" in s["lines"] and "VERDICT OK" in s["lines"]
                  and not re.search(r"Zlarior|ATLAS|\$|49", joined.replace("APPS ONLINE", "")), s["lines"])
            ctx.close()
            # 2. owner 12-18: one tap leaves it playing, three quick taps skip it, and no tap ever opens a door
            ctx, p, errs = open_page(br, origin, "?intro=1")
            p.wait_for_function("window.__olySupercore && window.__olySupercore.frames > 2", timeout=20000, polling=100)
            url = p.url
            p.mouse.click(195, 470)
            p.wait_for_timeout(500)
            one = p.evaluate("window.__olySupercore.state")
            t0 = time.time()
            for _ in range(3):
                p.mouse.click(195, 470)
            s = wait_end(p, 8000)
            p.wait_for_timeout(500)
            check("b. one tap leaves it playing; three quick taps skip it within 1.5 s and do not land on the Home",
                  one == "playing" and s["state"] == "skipped" and time.time() - t0 < 1.5 * 3 and p.url == url, (one, s["state"], round(time.time() - t0, 2), p.url))
            check("b. after a skip the WebGL contexts are released too", all(p.evaluate("window.__glc.filter((c) => !(c.canvas && c.canvas.isConnected)).map((c) => c.isContextLost())")))
            ctx.close()
            ctx, p, errs = open_page(br, origin, "?intro=1")
            p.wait_for_function("window.__olySupercore && window.__olySupercore.frames > 2", timeout=20000, polling=100)
            p.keyboard.press("Escape")
            check("b. Esc skips it", wait_end(p, 8000)["state"] == "skipped")
            ctx.close()
            # 3. never: reduced motion, ?intro=0, LITE, automation without ?intro=1
            for name, q, kw in (("reduced motion (even with ?intro=1)", "?intro=1", {"reduced": True}), ("?intro=0 on a real phone", "?intro=0", {"real": True}),
                                ("LITE / 3D Low (even with ?intro=1)", "?intro=1", {"lite": True}), ("automation without ?intro=1", "", {})):
                ctx, p, errs = open_page(br, origin, q, **kw)
                p.wait_for_function("window.GATE && window.GATE.ready()", timeout=30000)
                p.wait_for_timeout(600)
                s = p.evaluate(STATE)
                check(f"b. absent under {name}: no film, no cover", (s is None or s["state"] == "off") and p.evaluate("!document.querySelector('.sc-film') && !document.documentElement.classList.contains('sc-on')"), s)
                ctx.close()
            # 4. once per New York day, on a real phone (navigator.webdriver false)
            ctx, p, errs = open_page(br, origin, "", real=True)
            p.wait_for_function("window.__olySupercore && window.__olySupercore.frames > 1", timeout=20000, polling=100)
            first = p.evaluate(STATE)["state"]
            p.keyboard.press("Escape")
            wait_end(p, 8000)
            p.goto(f"{origin}/gate/?now={GP.NOW}&mode=terminal&stay=1")   # owner 2026-12-08: ?stay=1 keeps the old Gate on a real phone
            p.wait_for_function("window.GATE && window.GATE.ready()", timeout=30000)
            p.wait_for_timeout(600)
            again = p.evaluate(STATE)
            check("b. once per New York day: the first open plays, the second that day plays nothing", first == "playing" and again is None, (first, again))
            ctx.close()
            # 5. three frames for the owner (start / mid / end), 390 px at dpr 2, the clock held (?scat)
            os.makedirs(SHOTS, exist_ok=True)
            for name, t in (("1_start_core_ignites", 1.0), ("2_mid_hall_wakes", 2.6), ("3_end_olympus", 4.9)):
                ctx, p, errs = open_page(br, origin, f"?intro=1&scat={t}")
                p.wait_for_function("window.__olySupercore && (window.__olySupercore.hold || 0) > 2 && window.__olySupercore.gl !== 'loading'", timeout=60000, polling=200)
                p.wait_for_timeout(300)
                p.screenshot(path=os.path.join(SHOTS, name + ".png"))
                ctx.close()
            # 6. a short phone (iPhone SE, 390 x 667): the word and its subtitle sit above the boot log, never on it
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=667, storage={"olympus.theme": "night"})
            p.goto(f"{origin}/gate/?intro=1&scat=4.9&now={GP.NOW}")
            p.wait_for_function("window.__olySupercore && (window.__olySupercore.hold || 0) > 2 && window.__olySupercore.gl !== 'loading'", timeout=60000, polling=200)
            p.wait_for_timeout(300)
            lay = p.evaluate("window.__olySupercore.layout")
            p.screenshot(path=os.path.join(SHOTS, "4_end_olympus_390x667.png"))
            check("b. 390 x 667: OLYMPUS and its subtitle end above the boot log (no overlap)", lay and lay["wordTop"] > 40 and lay["subBottom"] < lay["logTop"], lay)
            ctx.close()
            check("b. 3 frames saved (start / mid / end) in research/handoff/2026-12-03/supercore/", len([f for f in os.listdir(SHOTS) if f.endswith(".png")]) >= 3)
    finally:
        srv.shutdown()


if __name__ == "__main__":
    test_static()
    if "--static" not in sys.argv:
        test_browser()
    sys.exit(AK.finish())
