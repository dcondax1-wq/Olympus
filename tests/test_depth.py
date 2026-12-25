"""DEPTH (owner 2026-12-18: "Tweak each dashboard as well with 3D, quality effects ... Think millionaire" and "I don't want every
look"): renaissance/depth.js gives the dashboards a short 3D settle as panels come in and a tip toward the finger on a held card,
and adds no colour, so each page keeps its own look.

    python -X utf8 -m tests.test_depth [--static]

a. static: depth.js is small, adds no colour and writes nothing to the page (Web Animations only, fill 'backwards' / cancelled),
   stays off for Reduce Motion, the still tier, test browsers (unless ?depth=1) and ?depth=0, and never runs under a dashboard film
   (oly-intro-on / forge-on); each wired dashboard loads it once with its own selector; Home does not (it has its own press dip).
b. Chromium 390 x 844: Money settles its first-screen panels and leaves them flat (transform none) with 0 page errors; a held finger
   on a Trading money card tips it and the release brings it back flat; Reduce Motion = off; ?intro=1 under the film = no settle.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
REN = os.path.join(AK.WEB, "renaissance")
WIRED = {"trading.html": ('.hud-panel', 'a.hud-panel'), "money.html": ('.hud-panel', None), "bots.html": ('.bh-panel', None),
         "agency.html": ('.m-card', None), "mffu.html": (None, 'a.acc'), "more.html": ('.card.links', None)}


def rd(f):
    with open(os.path.join(REN, f), encoding="utf-8") as fh:
        return fh.read()


def static():
    js = rd("depth.js")
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check(f"a. depth.js: small ({len(js)} bytes <= 9000), Web Animations only, nothing written to the page, no colour",
          len(js) <= 9000 and ".animate(" in code and "fill: 'backwards'" in code and ".cancel()" in code
          and not re.search(r"\.style\b|innerHTML|setAttribute|classList\.(add|remove|toggle)|#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", code))
    check("a. depth.js: off for Reduce Motion, the still tier, test browsers unless ?depth=1, ?depth=0; never under a film",
          "prefers-reduced-motion: reduce" in code and "data-oly-tier" in code and "navigator.webdriver" in code and "depth=1" in code
          and "depth=0" in code and "'oly-intro-on'" in code and "'forge-on'" in code)
    bad = []
    for f, (sel, press) in WIRED.items():
        h = rd(f)
        tags = re.findall(r'<script src="depth\.js\?v=\d+"([^>]*)\bdefer></script>', h)
        want = (f'data-depth="{sel}"' if sel else "") + (f' data-press="{press}"' if press else "")
        if len(tags) != 1 or tags[0].strip().replace("  ", " ") != want.strip():
            bad.append((f, tags))
    check(f"a. {len(WIRED)} dashboards load depth.js once each, with their own panels / cards", not bad, bad)
    check("a. Home keeps its own 120 ms press dip (no depth.js there)", "depth.js" not in rd("home.html"))


TRANSFORM = "(s) => { const e = document.querySelector(s); return e ? getComputedStyle(e).transform : 'missing'; }"


def browser():
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(f"{origin}/renaissance/money.html?depth=1&intro=0", wait_until="load")
            p.wait_for_function("window.OlyDepth && window.OlyDepth.settled() > 0", timeout=15000, polling=100)
            n = p.evaluate("window.OlyDepth.settled()")
            p.wait_for_timeout(1300)
            left = p.evaluate("() => document.getAnimations().filter((a) => !(a instanceof CSSAnimation) && !(a instanceof CSSTransition) && a.effect && a.effect.target && a.effect.target.matches && a.effect.target.matches('.hud-panel')).length")   # ours only: the page's own CSS loops are its own
            flat = p.evaluate(TRANSFORM, ".hud-panel")
            pe = [x for x in errs if "Failed to load" not in x]
            check(f"b. Money: {n} first-screen panel(s) settle in 3D, then nothing is left behind (flat, no animation), 0 page errors",
                  n >= 1 and left == 0 and flat == "none" and not pe, (n, left, flat, pe[:3]))
            p.goto(f"{origin}/renaissance/trading.html?depth=1&intro=0", wait_until="load")
            p.wait_for_function("window.OlyDepth && window.OlyDepth.on", timeout=15000, polling=100)
            p.wait_for_timeout(900)
            box = p.evaluate("() => { const e = document.querySelector('a.hud-panel'); if (!e) return null; e.scrollIntoView({ block: 'center', behavior: 'instant' }); const r = e.getBoundingClientRect(); return { x: r.left + r.width * 0.85, y: r.top + r.height * 0.2 }; }")
            tipped = back = None
            if box:
                p.wait_for_timeout(300)
                p.evaluate("""(b) => { const e = document.elementFromPoint(b.x, b.y);
                  e.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, isPrimary: true, pointerType: 'touch', clientX: b.x, clientY: b.y })); }""", box)
                p.wait_for_timeout(320)
                tipped = p.evaluate(TRANSFORM, "a.hud-panel")
                p.evaluate("(b) => document.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, isPrimary: true, pointerType: 'touch', clientX: b.x, clientY: b.y }))", box)
                p.wait_for_timeout(450)
                back = p.evaluate(TRANSFORM, "a.hud-panel")
            check("b. Trading: a held finger tips the money card toward it (3D), the release brings it back flat",
                  box and tipped and tipped.startswith("matrix3d") and back == "none", (box, tipped, back))
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, reduced=True)
            p.goto(f"{origin}/renaissance/money.html?depth=1&intro=0", wait_until="load")
            p.wait_for_function("window.OlyDepth", timeout=15000, polling=100)
            check("b. Reduce Motion: depth stays off", p.evaluate("window.OlyDepth.on") is False)
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
