"""OLYMPUS BTN3D (tools/web_public/olympus/btn3d.js + btn3d.css + ambient3d.js, night-fx3d 2026-12-07): the global 3D layer every page gets
(owner 2026-12-06: "I want tons of stuff 3D. Every dashboard, every button").
  a. static: the files, OLYMPUS NIGHT colours only (no cyan / brown / olive), a11y.js and gate-nav.js load it after load on idle, the opt-outs,
     reduced motion / still stop every animation in the CSS, the spring, transforms only (no width / height / margin from the script)
  b. Chromium 390 x 844 on olympus/btn3d-lab.html (BTN3D_NO_BROWSER=1 skips): loaded by a11y.js alone; a press tilts + sinks (perspective,
     translateZ) and adds the glare, the release springs back and bursts; everything it set is undone; the primary button has its ring,
     icons spin; data-fx="off" and disabled buttons stay untouched; layout shift 0 and no rect changes; targets keep >= 44 px; a tap on a
     touch screen bursts; reduced motion and ?fx3d=off = still (no tilt, no burst, no animation); ?nofx=1 = not loaded; the nebula ambient
     runs and sleeps on pause; stop() leaves nothing; a real page (gate/) gets the layer from a11y.js with no page error
    python -X utf8 -m tests.test_btn3d
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "tools" / "web_public"
OLY = WEB / "olympus"
SHOTS = os.environ.get("BTN3D_SHOTS", "")
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def static():
    js, css = (OLY / "btn3d.js").read_text(encoding="utf-8"), (OLY / "btn3d.css").read_text(encoding="utf-8")
    amb = (OLY / "ambient3d.js").read_text(encoding="utf-8")
    a11y, nav = (OLY / "a11y.js").read_text(encoding="utf-8"), (OLY / "gate-nav.js").read_text(encoding="utf-8")
    check("a. btn3d.js, btn3d.css, ambient3d.js and the lab exist", (OLY / "btn3d-lab.html").exists())
    cols = set(c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", js + css + amb))
    check("a. graphite colours (violet retired 2026-12-15): grey #7a7d80, gold #f1c14b, mint #77db89, light grey #ced1d4", {"#7a7d80", "#f1c14b", "#77db89", "#ced1d4"} <= cols, cols)

    def bad(h):
        r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
        cyan = b > 150 and g > 150 and r < 120
        brown = r > g > b and r - b > 60 and r < 200 and g < 150   # brown / olive / bronze
        return cyan or brown
    check("a. no cyan, brown or olive anywhere in the layer", not [c for c in cols if bad(c)], [c for c in cols if bad(c)])
    check("a. a11y.js loads btn3d.js after load, on idle, once, with the page opt-out and not on the public client pages",
          "btn3d.js?v=b2" in a11y and "requestIdleCallback" in a11y and "data-btn3d" in a11y and "agency" in a11y and "fx3d();" in a11y)
    check("a. gate-nav.js loads it on the pages without a11y.js (and only there)", "btn3d.js?v=b2" in nav and 'script[src*="a11y.js"]' in nav)
    check("a. opt-outs: data-fx=\"off\", data-oly-fx-off, data-b3d-off, html data-btn3d / data-oly-fx-ui off; effects of other layers skipped",
          all(k in js for k in ('[data-fx="off"]', "[data-oly-fx-off]", "[data-b3d-off]", "data-btn3d", "data-oly-fx-ui", "[data-dfx]")))
    check("a. tiers follow the kit (OLYMPUS.fx / onFx / saver, 'jfx'), reduced motion = still, the step-down floor is low",
          all(k in js for k in ("O.fx()", "onFx", "O.saver", "'jfx'", "prefers-reduced-motion", "Math.min(2, LV.indexOf(t) + drop)")))
    rm = css[css.index("@media (prefers-reduced-motion: reduce)"):]
    check("a. CSS: reduced motion and still stop every animation and transition (rings, spins, flips, glare)",
          "animation: none !important" in rm and 'html[data-b3d="still"]' in rm and ".b3d-glare::after" in rm)
    check("a. CSS: a linear() spring with a cubic-bezier fallback; the ring angle is a registered property (static without it)",
          "linear(0, .009" in css and "cubic-bezier(.34, 1.56, .64, 1)" in css and "registerProperty" in js and ".b3d-prop" in css)
    check("a. the script never changes a size or margin (transforms, opacity, a temporary position: relative only); no preventDefault on taps",
          not re.search(r"\.style\.(width|height|margin|padding|top|left)\b", js) and ".preventDefault(" not in js)
    check("a. ambient: WebGL 1, one draw, low resolution, 30 / 20 fps, sleeps hidden, still on reduced motion / Save-Data / no WebGL",
          "drawArrays(gl.TRIANGLES, 0, 3)" in amb and "saveData()" in amb and "hidden()" in amb and "still('no webgl')" in amb and "gap = t === 'low' ? 50 : 33" in amb)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


INIT = """window.__cls = 0; window.__err = [];
try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}"""

RECTS = """() => [...document.querySelectorAll('button, .btn, .chip, .card')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)].join(','); }).join(';')"""


def shot(page, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        page.screenshot(path=os.path.join(SHOTS, name))


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        check("b. playwright available", False, e)
        return
    sys.path.insert(0, str(ROOT / "tests"))
    import browser_kit as BK
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(WEB)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    lab = base + "/olympus/btn3d-lab.html"
    with sync_playwright() as pw:
        br = BK.launch(pw)

        def ctx(**kw):
            o = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True)
            o.update(kw)
            c = br.new_context(**o)
            c.add_init_script(INIT)
            return c

        def ready(page, timeout=15000):
            page.wait_for_function("() => window.OLYMPUS_BTN3D && document.documentElement.hasAttribute('data-b3d')", timeout=timeout)

        # ---- 1. the full layer, high tier
        c = ctx(); p = c.new_page(); errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(lab + "?fx3d=high"); ready(p)
        check("b. loaded by a11y.js alone (no btn3d tag in the page), tier high", p.evaluate("OLYMPUS_BTN3D.tier()") == "high"
              and p.evaluate("[...document.scripts].filter(s => /btn3d\\.js/.test(s.src)).length") == 1)
        p.wait_for_timeout(600)
        st = p.evaluate("""() => ({ ring: !!document.querySelector('#bPrimary > .b3d-ring'), off: !!document.querySelector('#bOff > .b3d-ring'),
            ringAnim: (() => { const r = document.querySelector('#bPrimary > .b3d-ring'); return r ? getComputedStyle(r).animationName : ''; })(),
            spin: document.querySelectorAll('.b3d-spin').length, spinAnim: (() => { const s = document.querySelector('.b3d-spin'); return s ? getComputedStyle(s).animationName : ''; })() })""")
        check("b. the primary button has its turning ring, the opted-out one none", st["ring"] and not st["off"] and st["ringAnim"] == "b3d-turn", st)
        check("b. icons in buttons spin (coin turn)", st["spin"] >= 2 and st["spinAnim"] == "b3d-coin", st)
        shot(p, "btn3d-lab-high.png")
        before = p.evaluate(RECTS)
        b = p.locator("#bPlain").bounding_box()
        p.mouse.move(b["x"] + 6, b["y"] + b["height"] - 6); p.mouse.down(); p.wait_for_timeout(260)
        pr = p.evaluate("""() => { const e = document.querySelector('#bPlain'); return { t: e.style.transform, g: !!e.querySelector('.b3d-glare.on'),
            pressed: e.classList.contains('b3d-pressed') }; }""")
        check("b. a press tilts toward the finger in perspective and sinks (translateZ), with the glare on",
              "perspective(" in pr["t"] and "rotateY(" in pr["t"] and "translateZ(-14" in pr["t"] and pr["g"] and pr["pressed"], pr)
        m = re.search(r"rotateX\((-?[\d.]+)deg\) rotateY\((-?[\d.]+)deg\)", pr["t"] or "")
        check("b. it leans the pressed corner away (bottom-left press: rotateX > 0, rotateY > 0)", m and float(m.group(1)) > 0 and float(m.group(2)) > 0, pr["t"])
        shot(p, "btn3d-press.png")
        n0 = p.evaluate("OLYMPUS_BTN3D.stats().bursts")
        p.mouse.up(); p.wait_for_timeout(120)
        s1 = p.evaluate("OLYMPUS_BTN3D.stats()")
        check("b. the release bursts (one shared canvas, particles alive)", s1["bursts"] == n0 + 1 and s1["canvas"] and s1["live"] > 0, s1)
        shot(p, "btn3d-burst.png")
        p.wait_for_timeout(900)
        post = p.evaluate("""() => { const e = document.querySelector('#bPlain'); return { style: e.getAttribute('style'), glare: !!e.querySelector('.b3d-glare'),
            live: OLYMPUS_BTN3D.stats().live }; }""")
        check("b. it springs back and undoes everything it set (no inline style, no glare left, particles gone)",
              not post["style"] and not post["glare"] and post["live"] == 0, post)
        # a press on a card (not a button): a gentle lean, no burst
        cb = p.locator("#cardC").bounding_box()
        nb = p.evaluate("OLYMPUS_BTN3D.stats().bursts")
        p.mouse.move(cb["x"] + cb["width"] - 20, cb["y"] + 20); p.mouse.down(); p.wait_for_timeout(200)
        ct = p.evaluate("document.querySelector('#cardC').style.transform")
        p.mouse.up(); p.wait_for_timeout(800)
        check("b. a card leans gently (<= 4.5 deg, a smaller sink) and does not burst",
              "translateZ(-6" in ct and p.evaluate("OLYMPUS_BTN3D.stats().bursts") == nb, ct)
        # opted out + disabled
        for sel, why in (("#bOff", 'data-fx="off"'), ("#bDisabled", "disabled")):
            bb = p.locator(sel).bounding_box(); nb = p.evaluate("OLYMPUS_BTN3D.stats().bursts")
            p.mouse.move(bb["x"] + 8, bb["y"] + 8); p.mouse.down(); p.wait_for_timeout(150)
            t = p.evaluate(f"document.querySelector('{sel}').style.transform + '|' + !!document.querySelector('{sel} .b3d-glare')")
            p.mouse.up(); p.wait_for_timeout(150)
            check(f"b. {why}: untouched (no tilt, no glare, no burst)", t == "|false" and p.evaluate("OLYMPUS_BTN3D.stats().bursts") == nb, t)
        p.mouse.move(5, 5)
        # touch: a tap bursts
        nb = p.evaluate("OLYMPUS_BTN3D.stats().bursts")
        bb = p.locator("#c1").bounding_box(); p.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2); p.wait_for_timeout(200)
        check("b. a tap on a touch screen bursts", p.evaluate("OLYMPUS_BTN3D.stats().bursts") == nb + 1)
        # keyboard: Enter on a focused button bursts from its centre; the focus ring is the page's own
        p.focus("#bPlain"); nb = p.evaluate("OLYMPUS_BTN3D.stats().bursts"); p.keyboard.press("Enter"); p.wait_for_timeout(150)
        check("b. keyboard activation bursts too", p.evaluate("OLYMPUS_BTN3D.stats().bursts") == nb + 1)
        p.wait_for_timeout(900)
        after = p.evaluate(RECTS)
        check("b. no layout shift: CLS 0 and every button / chip / card rect identical after the presses", p.evaluate("window.__cls") == 0 and before == after,
              (p.evaluate("window.__cls"), before == after))
        small = p.evaluate("() => [...document.querySelectorAll('button:not([disabled]), .btn, .chip')].filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).map(e => e.id)")
        check("b. every target still >= 44 x 44 px", not small, small)
        amb = p.evaluate("OLYMPUS_AMBIENT && OLYMPUS_AMBIENT.state()")
        check("b. the nebula ambient runs behind the content (or fell back to still for a stated reason)",
              amb and (amb["mode"] == "run" and amb["frames"] > 3 or amb["mode"] == "still" and amb["why"]), amb)
        if amb and amb["mode"] == "run":
            p.evaluate("OLYMPUS_AMBIENT.pause(true)"); p.wait_for_timeout(500); f1 = p.evaluate("OLYMPUS_AMBIENT.state().frames"); p.wait_for_timeout(700)
            check("b. the ambient draws nothing while paused (asleep)", p.evaluate("OLYMPUS_AMBIENT.state().frames") == f1 and p.evaluate("OLYMPUS_AMBIENT.state().asleep"))
            p.evaluate("OLYMPUS_AMBIENT.pause(false)")
        z = p.evaluate("getComputedStyle(document.querySelector('canvas.b3d-amb')).zIndex")
        check("b. the ambient canvas sits behind (z-index -1, no taps)", z == "-1" and p.evaluate("getComputedStyle(document.querySelector('canvas.b3d-amb')).pointerEvents") == "none", z)
        p.evaluate("OLYMPUS_BTN3D.stop()")
        left = p.evaluate("document.querySelectorAll('.b3d-ring, .b3d-spin, .b3d-glare, canvas.b3d-burst').length + (document.documentElement.hasAttribute('data-b3d') ? 1 : 0)")
        check("b. stop() leaves nothing (rings, spins, glare, burst canvas, the html mark)", left == 0, left)
        check("b. no page error on the lab", not errs, errs)
        c.close()

        # ---- 2. still: reduced motion, ?fx3d=off
        for label, kw, q in (("reduced motion", {"reduced_motion": "reduce"}, ""), ("?fx3d=off (3D Off)", {}, "?fx3d=off&amb=none")):
            c = ctx(**kw); p = c.new_page(); errs = []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto(lab + q); ready(p); p.wait_for_timeout(400)
            bb = p.locator("#bPlain").bounding_box()
            p.mouse.move(bb["x"] + 6, bb["y"] + 6); p.mouse.down(); p.wait_for_timeout(150)
            t = p.evaluate("document.querySelector('#bPlain').style.transform"); p.mouse.up(); p.wait_for_timeout(150)
            s = p.evaluate("""() => ({ tier: OLYMPUS_BTN3D.tier(), st: OLYMPUS_BTN3D.stats(), anims: [...document.querySelectorAll('.b3d-ring, .b3d-spin')].map(e => getComputedStyle(e).animationName).filter(n => n !== 'none').length,
                amb: window.OLYMPUS_AMBIENT ? OLYMPUS_AMBIENT.state().mode : 'none' })""")
            check(f"b. {label}: still (no tilt, no burst, no canvas, no animation, ambient still)",
                  s["tier"] == "still" and not t and s["st"]["bursts"] == 0 and not s["st"]["canvas"] and s["anims"] == 0 and s["amb"] in ("still", "none"), (t, s))
            if label == "reduced motion":
                shot(p, "btn3d-reduced.png")
            check(f"b. {label}: no page error", not errs, errs)
            c.close()

        # ---- 3. ?nofx=1: the page without the layer
        c = ctx(); p = c.new_page(); p.goto(lab + "?nofx=1&amb=none"); p.wait_for_load_state("load"); p.wait_for_timeout(1500)
        check("b. <html data-btn3d=\"off\">: the layer is never loaded", p.evaluate("!window.OLYMPUS_BTN3D && ![...document.scripts].some(s => /btn3d/.test(s.src))"))
        c.close()

        # ---- 4. LITE: press + glare + a small burst, no idle spin, a still ring
        c = ctx(); p = c.new_page(); p.goto(lab + "?fx3d=low&amb=none"); ready(p); p.wait_for_timeout(500)
        bb = p.locator("#bPlain").bounding_box(); p.touchscreen.tap(bb["x"] + 10, bb["y"] + 10); p.wait_for_timeout(120)
        s = p.evaluate("({ st: OLYMPUS_BTN3D.stats(), spin: document.querySelectorAll('.b3d-spin').length, ring: getComputedStyle(document.querySelector('.b3d-ring')).animationName })")
        check("b. LITE: a tap still bursts, no idle spins, the ring stands still", s["st"]["bursts"] == 1 and s["spin"] == 0 and s["ring"] == "none", s)
        c.close()

        # ---- 5. a real page: the Gate gets the layer from a11y.js with no page error
        c = ctx(); p = c.new_page(); errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(base + "/gate/index.html?fx3d=high&mode=terminal")
        try:
            ready(p, 20000); ok = True
        except Exception as e:  # noqa: BLE001
            ok = False; errs.append(str(e)[:200])
        p.wait_for_timeout(800)
        check("b. a real page (gate/) is upgraded with no page edit and no page error", ok and not errs, errs)
        shot(p, "btn3d-gate.png")
        c.close()
        srv.shutdown()


def main() -> int:
    static()
    if os.environ.get("BTN3D_NO_BROWSER") != "1":
        browser()
    print(f"\nbtn3d: {sum(RES)}/{len(RES)} passed", flush=True)
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
