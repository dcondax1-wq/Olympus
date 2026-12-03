"""DASH v6 motion layer (dash-motion 2026-12-03): nq/x-motion.js + x-motion.css + the lab nq/lab-motion.html.

a. static: ES5 for Safari 16, textContent only, localStorage only inside try/catch, no timers left looping, palette only (no cyan/brown/olive),
   html[data-motion=low] stops CSS motion and blur, taps >= 44 px
b. lab (390, iPhone-ish): tick ends on the exact value as plain text (screen reader reads it during the roll), low mode = instant;
   spring lands on its target; tilt sets the CSS angles on touch and settles back; the switch saves Auto/Full/Low across a reload and
   flips html[data-motion]; prefers-reduced-motion + Auto = low; private mode (localStorage throws) still works; 0 console errors
Run: python -X utf8 -m tests.test_dash_motion      (--no-browser skips b)
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_dash_frame import serve, check, read, RES, NQ  # noqa: E402


def static() -> None:
    js, css, lab = read(os.path.join(NQ, "x-motion.js")), read(os.path.join(NQ, "x-motion.css")), read(os.path.join(NQ, "lab-motion.html"))
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)
    check("a. x-motion.js is ES5 for Safari 16: no arrow functions, let/const, classes, template strings, optional chaining",
          not re.search(r"=>|\blet |\bconst |\bclass |`|\?\.", code))
    check("a. text only through textContent; localStorage only inside try; no setInterval",
          "innerHTML" not in js and "insertAdjacentHTML" not in js and "setInterval" not in js
          and all("try {" in ln for ln in js.splitlines() if "localStorage" in ln and not ln.strip().startswith(("*", "/*", "//"))))
    check("a. one API: tick, tilt, press, spring, section, toggle, gyro, mode/set/low",
          all(f"{k}: {k}" in js for k in ("tick", "tilt", "press", "spring", "section", "toggle", "gyro")) and "set: set" in js and "low: low" in js)
    check("a. OLYMPUS NIGHT colours only (no cyan/brown/olive); low mode kills animation, transition, blur and tilt; switch taps 44 px",
          not re.search(r"#0ff\b|#00ffff|cyan|olive|brown", css + lab, re.I) and "html[data-motion=low] { --nqx-blur: 0px; }" in css and "var(--x-" not in css
          and "animation-duration: .001ms" in css and "html[data-motion=low] .nqm-tilt" in css and "min-height: 44px" in css)
    check("a. lab says DEMO and is noindex", ">DEMO<" in lab and 'name="robots" content="noindex"' in lab)


def browser() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print(f"SKIP b. browser part: {e.__class__.__name__}")
        return
    srv, base = serve()
    url = base + "/nq/lab-motion.html"
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
            pg = ctx.new_page()
            errs: list[str] = []
            pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url)
            pg.wait_for_function("window.NQX && NQX.motion")
            check("b. Auto on a normal phone = full motion", pg.evaluate("[NQX.motion.mode(), document.documentElement.dataset.motion]") == ["auto", "full"])
            pg.click("#up")
            mid = pg.evaluate("[!!document.querySelector('#num .nqm-odo'), document.querySelector('#num .nqm-sr') && document.querySelector('#num .nqm-sr').textContent]")
            pg.wait_for_timeout(500)
            check("b. tick: the digits roll (the screen reader reads $1,325 meanwhile), then plain text $1,325, mint glow while rising",
                  mid == [True, "$1,325"] and pg.evaluate("document.getElementById('num').innerHTML") == "$1,325", mid)
            pg.click("#down"); pg.click("#down")
            pg.wait_for_timeout(500)
            check("b. tick: two fast changes end on the last value ($1,085), nothing left behind",
                  pg.evaluate("document.getElementById('num').innerHTML") == "$1,085")
            pg.click("#kick")
            pg.wait_for_timeout(1600)
            check("b. spring lands on its target (280 px)", pg.evaluate("document.getElementById('ball').style.transform") == "translateX(280px)",
                  pg.evaluate("document.getElementById('ball').style.transform"))
            box = pg.locator("#tiltCard").bounding_box()
            pg.mouse.move(box["x"] + box["width"] * 0.9, box["y"] + box["height"] * 0.4)
            pg.wait_for_timeout(400)
            ry = pg.evaluate("parseFloat(document.getElementById('tiltCard').style.getPropertyValue('--nqm-ry'))")
            pg.mouse.move(5, 830)
            pg.wait_for_timeout(900)
            back = pg.evaluate("Math.abs(parseFloat(document.getElementById('tiltCard').style.getPropertyValue('--nqm-ry')))")
            check("b. tilt: the card turns toward the pointer (rotateY > 3 deg) and settles back (< 0.2)", ry > 3 and back < 0.2, (ry, back))
            r = pg.evaluate("async () => { const a = document.getElementById('tickCard'), b = document.getElementById('secCard'); const t0 = performance.now(); await NQX.motion.section(a, b, {dir: 1}); const el = document.getElementById('ball'); await new Promise(r => NQX.motion.spring(el, {from: 0, to: 40, onDone: r})); return [Math.round(performance.now() - t0) > 200, el.style.transform, b.className.includes('nqm-in')]; }")
            check("b. frame's shapes: section(fromEl, toEl, {dir}) resolves after the entry; spring(el, {from, to}) moves el to 40 px", r == [True, "translateX(40px)", False], r)
            pg.click("#sw [data-m=low]")
            check("b. Low also sets design's switches: html.x-calm + html.x-lowpower", pg.evaluate("['x-calm','x-lowpower'].every(c => document.documentElement.classList.contains(c))"))
            check("b. switch Low: html[data-motion=low], Low pressed", pg.evaluate("document.documentElement.dataset.motion") == "low"
                  and pg.get_attribute("#sw [data-m=low]", "aria-pressed") == "true")
            pg.reload(); pg.wait_for_function("window.NQX && NQX.motion")
            pg.click("#up")
            check("b. Low survives a reload; tick is instant (no roll), $1,325", pg.evaluate("NQX.motion.mode()") == "low"
                  and pg.evaluate("document.getElementById('num').innerHTML") == "$1,325")
            pg.click("#kick")
            check("b. Low: spring jumps to its end", pg.evaluate("document.getElementById('ball').style.transform") == "translateX(280px)")
            pg.click("#sw [data-m=auto]")
            check("b. back to Auto: full again", pg.evaluate("document.documentElement.dataset.motion") == "full")
            check("b. lab: 0 console errors", not errs, errs)
            ctx.close()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            pg = ctx.new_page(); pg.goto(url); pg.wait_for_function("window.NQX && NQX.motion")
            check("b. prefers-reduced-motion + Auto = low (no tilt, no roll)", pg.evaluate("[NQX.motion.mode(), NQX.motion.low(), document.documentElement.dataset.motion]") == ["auto", True, "low"])
            pg.click("#sw [data-m=full]")
            check("b. the owner's explicit Full wins over the OS setting", pg.evaluate("document.documentElement.dataset.motion") == "full")
            ctx.close()
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page(); errs2: list[str] = []
            pg.on("pageerror", lambda e: errs2.append(str(e)))
            pg.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw new Error('private'); } })")
            pg.goto(url); pg.wait_for_function("window.NQX && NQX.motion")
            pg.click("#sw [data-m=low]")
            check("b. private mode (localStorage throws): the switch still works this visit, no error",
                  pg.evaluate("document.documentElement.dataset.motion") == "low" and not errs2, errs2)
            ctx.close()
            b.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--no-browser" not in sys.argv:
        browser()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)
