"""Brain view (day-brainview 2026-12-14; the owner sent two "Claude / Obsidian brain" screen recordings: the same look, free, real data):
renaissance/brainview.html + brainview.js + brainview.css, reading renaissance/kgraph.json (the Knowledge Graph's file) with the vendored
three r160 + its bloom pass.

    python -X utf8 -m tests.test_brainview          (~1 min; the browser part under the lock when run by tests/run_area.py)

a. static: the page links brainview.css / brainview.js with ?v=, imports only the vendored three + three-addons (no CDN, no outside host),
   builds no markup from data (no innerHTML), names no hidden bot, a back link to data.html, reduced motion in the JS and the CSS,
   site_privacy --scan of the page + its data finds 0.
b. browser, phone 390 x 844: 0 console errors; the counts on screen = kgraph.json (notes, links, each group's count); the WebGL canvas
   draws light; a tap on a hub opens its real summary, a tap on empty space backs out; Watch it grow starts at the core and counts up;
   no sideways scroll at 375 / 390 / 430 / 1280; ?q=low draws without bloom; ?rec=1 = window.T 15 and render(t) is a pure function
   (render(8.5) after render(6) = a fresh render(8.5), pixel for pixel); reduced motion = no orbit, and the frame loop goes to sleep.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
check = AK.check


def read(name):
    with open(os.path.join(REN, name), encoding="utf-8") as fh:
        return fh.read()


def static_checks():
    html, js, css = read("brainview.html"), read("brainview.js"), read("brainview.css")
    d = json.loads(read("kgraph.json"))
    check("a. brainview.html: brainview.css?v= and brainview.js?v= (module), the home-screen meta, a back link to data.html (its room)",
          re.search(r'href="brainview\.css\?v=\d+"', html) and re.search(r'<script type="module" src="brainview\.js\?v=\d+"', html)
          and "apple-mobile-web-app-capable" in html and "viewport-fit=cover" in html and 'class="bv-back" href="data.html"' in html)
    imports = re.findall(r"^import .* from '([^']+)';", js, re.M)
    check("a. imports: only the vendored three + the vendored three-addons (no CDN), no outside host in the page",
          imports and all(i == "../jarvis/three.module.min.js" or i.startswith("../olympus/three-addons/") for i in imports)
          and all(os.path.isfile(os.path.normpath(os.path.join(REN, i))) for i in imports)
          and not re.search(r"https?://", html + js + css), imports)
    check("a. no markup built from data (no innerHTML / insertAdjacentHTML / document.write)",
          not re.search(r"innerHTML|insertAdjacentHTML|document\.write", js))
    check("a. reduced motion honoured in the code (matchMedia + the CSS block); ?rec=1 capture mode with window.render / window.T",
          "prefers-reduced-motion: reduce" in js and "@media (prefers-reduced-motion: reduce)" in css and "window.render" in js and "window.T" in js)
    check("a. no clock or random in the page's render path (seeded mulberry32; Math.random never used)", "Math.random" not in js and "Date.now" not in js)
    try:
        from engine import hidden_bots as HB
        hide = [h.lower() for h in HB.hidden() if h]
    except Exception:
        hide = []
    low = (html + js + css).lower()
    check("a. no hidden bot named in the page", not any(h in low for h in hide))
    check("a. the colours: gold / mint present, no violet chrome (owner 12-15: no purple), no brown or olive", all(c in js for c in ("#4baff1", "#77db89"))
          and "#9d59ee" not in css and "157, 89, 238" not in css and not re.search(r"#(8b4513|a0522d|808000|6b8e23|556b2f)", (js + css).lower()))
    tmp = tempfile.mkdtemp(prefix="brainview-privacy-")
    try:
        for f in ("kgraph.json", "brainview.html", "brainview.js", "brainview.css"):
            shutil.copy(os.path.join(REN, f), tmp)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "site_privacy.py"), "--scan", tmp], capture_output=True, text=True, timeout=120)
        check("a. site_privacy --scan of the page + its data: 0 findings", r.returncode == 0 and "0 findings" in r.stdout, r.stdout[-600:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return d


def lit(png_bytes):
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes)).convert("L").resize((130, 280))
    px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
    return sum(1 for v in px if v > 40) / len(px)


def wait_ready(p, q=""):
    p.wait_for_function("window.__bv && (window.__bv.ready === true)", timeout=60000)


def browser_checks(d):
    n, e, g = d["n"], d["e"], d["g"]
    counts = [0] * len(g)
    for r in n:
        counts[r[2]] += 1
    srv, origin = AK.serve()
    url = origin + "/renaissance/brainview.html"
    try:
        with AK.browser() as br:
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844)
            p.goto(url)
            wait_ready(p)
            p.wait_for_function("__bv.state().mode === 'idle'", timeout=60000)      # the 2.6 s opening (slower in a software-GL browser)
            p.wait_for_timeout(500)
            bv = p.evaluate("({ notes: __bv.notes, links: __bv.links, frames: __bv.frames })")
            check("b. the page's counts = kgraph.json (notes, links)", bv["notes"] == len(n) and bv["links"] == len(e) // 2, bv)
            rows = p.evaluate("[...document.querySelectorAll('.bv-g')].map(b => [b.title || b.querySelector('b').textContent, b.querySelector('em').textContent])")
            want = {gr[1]: f"{counts[i]:,}" for i, gr in enumerate(g) if counts[i]}
            check("b. the group list: every group with its real count (counted from the rows)", len(rows) == len(want) and all(want.get(a) == b for a, b in rows), rows)
            foot = p.evaluate("document.getElementById('bvFoot').textContent")
            check("b. the footer line: '<notes> notes. Each one is real.' with the real numbers", f"{len(n):,} notes. Each one is real." in foot and f"{len(e) // 2:,} links" in foot, foot)
            check("b. the WebGL canvas draws light (the brain is visible)", lit(p.screenshot()) > 0.02)
            hub = p.evaluate("""() => { for (const id of ['ZEUS Home', 'Zlarior (LIT)', 'ATLAS', 'ZEUS Lessons', 'ZEUS Trades']) {
                const w = __bv.where(id); if (w && w.front && w.x > 30 && w.x < 360 && w.y > 120 && w.y < 640) return [id, w.x, w.y]; } return null; }""")
            if hub:
                p.mouse.click(hub[1], hub[2])
                p.wait_for_timeout(1800)
                card = p.evaluate("[document.getElementById('bvCard').classList.contains('is-on'), document.getElementById('bvCTitle').textContent, document.getElementById('bvCSum').textContent]")
                summ = next((r[6] for r in n if r[0] == card[1]), None)
                check("b. a tap on a hub opens its note: the real title and summary", card[0] and summ is not None and card[2].strip()[:40] == re.sub(r"\s+", " ", summ.replace("[[", "").replace("]]", "")).strip()[:40], [hub, card])
                # an empty spot: no visible dot within 40 px (the vault grew, so a fixed spot can now hold dots)
                ids = [r[0] for r in n]
                spot = p.evaluate("""(ids) => { const pts = ids.map(id => __bv.where(id)).filter(w => w && w.front);
                    for (let y = 70; y < 600; y += 14) for (let x = 20; x < 372; x += 14) {
                      if (pts.every(w => Math.hypot(w.x - x, w.y - y) > 40)) return [x, y]; } return [195, 96]; }""", ids)
                p.mouse.click(spot[0], spot[1])
                p.wait_for_timeout(1600)
                check("b. a tap on empty space backs out (card closed, nothing picked)",
                      not p.evaluate("document.getElementById('bvCard').classList.contains('is-on')") and p.evaluate("__bv.state().sel") is None)
            else:
                check("b. a hub is on screen to tap", False, "no hub found in front")
            p.click("#bvGrow")
            p.wait_for_timeout(900)
            grown = p.evaluate("[...document.querySelectorAll('.bv-g')].map(b => [b.title || b.querySelector('b').textContent, b.querySelector('em').textContent])")
            check("b. while the picture grows the list keeps the real totals (never a 0 that reads as no data)", grown == rows and all(x[1] != "0" for x in grown), grown)
            st = p.evaluate("[__bv.state().mode, document.getElementById('bvHudN').textContent, document.getElementById('bvHudDate').textContent]")
            m = re.match(r"([\d,]+) / ([\d,]+) notes", st[1])
            check("b. Watch it grow: grow mode, the counter counts real notes up to the total", st[0] == "grow" and m and m.group(2) == f"{len(n):,}" and int(m.group(1).replace(",", "")) < len(n), st)
            for w in (375, 390, 430):
                p.set_viewport_size({"width": w, "height": 844})
                p.wait_for_timeout(250)
                check(f"b. no sideways scroll at {w} px", not p.evaluate("document.documentElement.scrollWidth > innerWidth"))
            check("b. phone: 0 console errors", not errs, errs[:3])
            ctx.close()
            # wide screen
            ctx, p, errs, _s, _o = AK.page(br, origin, w=1280, h=800)
            p.goto(url)
            wait_ready(p)
            p.wait_for_timeout(1500)
            check("b. 1280 x 800: no sideways scroll, draws, 0 errors", not p.evaluate("document.documentElement.scrollWidth > innerWidth") and lit(p.screenshot()) > 0.01 and not errs, errs[:3])
            ctx.close()
            # low tier
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844)
            p.goto(url + "?q=low")
            wait_ready(p)
            p.wait_for_timeout(1500)
            st = p.evaluate("__bv.state()")
            check("b. ?q=low: the low tier, no bloom, still draws", st["tier"] == "low" and st["bloom"] is False and lit(p.screenshot()) > 0.01 and not errs, [st, errs[:2]])
            ctx.close()
            # capture mode: a pure render(t)
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844)
            p.goto(url + "?rec=1")
            wait_ready(p)
            T = p.evaluate("window.T")
            p.evaluate("render(6)")
            p.evaluate("render(8.5)")
            a = p.screenshot()
            p.goto(url + "?rec=1")
            wait_ready(p)
            p.evaluate("render(8.5)")
            b = p.screenshot()
            check("b. ?rec=1: window.T = 15 and render(t) is pure (render(8.5) after render(6) = a fresh render(8.5))", T == 15 and a == b and lit(a) > 0.02, T)
            check("b. ?rec=1: 0 console errors", not errs, errs[:3])
            ctx.close()
            # reduced motion
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844, reduced=True)
            p.goto(url)
            wait_ready(p)
            p.wait_for_timeout(1500)
            y0 = p.evaluate("__bv.state().yaw")
            f0 = p.evaluate("__bv.frames")
            p.wait_for_timeout(1200)
            y1, f1, sl = p.evaluate("__bv.state().yaw"), p.evaluate("__bv.frames"), p.evaluate("__bv.sleeping")
            check("b. reduced motion: no orbit, the frame loop sleeps when nothing changes", y0 == y1 and sl is True and f1 - f0 <= 2, [y0, y1, f0, f1, sl])
            check("b. reduced motion: 0 console errors", not errs, errs[:3])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    data = static_checks()
    browser_checks(data)
    AK.finish()
