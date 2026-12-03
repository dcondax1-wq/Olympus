"""DASH v5 lane "design" (tools/web_public/nq/x-design.css + x-design.js + lab-design.html, 2026-12-03): the v5 design system.
  a. static: files exist; OLYMPUS NIGHT tokens (no cyan / brown / olive); tokens at zero specificity; ES5-ish JS (no arrow functions,
     no template strings, no let/const, no innerHTML); reduced motion turns every animation off; motion is transform / opacity only
  b. Chromium 390 x 844 (dsf 2) and 1440 x 900 on nq/lab-design.html?demo=1 (DASH_NO_BROWSER=1 skips): draws with no error, no
     horizontal scroll, every component present, count-up ends on the exact text, seg + arrow keys, sheet opens / Esc closes,
     toast shows, ticker has a hidden copy, age chip levels, empty state "No data since HH:MM ET", reduced motion: no running animation
    python -X utf8 -m tests.test_dash_design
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
NQ = ROOT / "tools" / "web_public" / "nq"
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def static():
    css_p, js_p, lab_p = NQ / "x-design.css", NQ / "x-design.js", NQ / "lab-design.html"
    check("a. x-design.css, x-design.js and lab-design.html exist", css_p.exists() and js_p.exists() and lab_p.exists())
    core, js = css_p.read_text(encoding="utf-8"), js_p.read_text(encoding="utf-8")
    more_p = NQ / "x-design-more.css"
    check("a. lazy half x-design-more.css exists and the JS links it by itself", more_p.exists() and "x-design-more.css?v=" in js and "function more()" in js)
    more = more_p.read_text(encoding="utf-8") if more_p.exists() else ""
    css = core + more
    check("a. speed budget: x-design.css <= 20 KB, x-design.js <= 60 KB (lead 2026-12-03)",
          len(core.encode()) <= 20000 and len(js.encode()) <= 60000, [len(core.encode()), len(js.encode())])
    check("a. no web font: numbers use the system font stack", "@import" not in css and "font-face" not in css and "Cinzel" not in css)
    toks = {"--x-bg0": "#000000", "--x-card-a": "#16131e", "--x-line": "#3e255e", "--x-line-2": "#4d2e76", "--x-violet": "#9d59ee",
            "--x-gold": "#f1c14b", "--x-up": "#77db89", "--x-dn-line": "#ef4444"}
    miss = [k for k, v in toks.items() if f"{k}: {v};" not in css]
    check("a. OLYMPUS NIGHT tokens (black, violet line/glow, gold accent, mint up, red down)", not miss, miss)
    check("a. tokens sit at zero specificity (:where(:root))", ":where(:root) {" in core)
    low = re.sub(r"/\*.*?\*/|//[^\n]*", "", css + js, flags=re.S).lower()
    bad = [c for c in ("#00ffff", "#22d3ee", "#06b6d4", "cyan", "#231d16", "brown", "olive", "#8b5a2b") if c in low]
    check("a. no cyan / brown / olive anywhere", not bad, bad)
    check("a. tabular numbers token on $ classes", "tabular-nums" in css and ".x-big__usd" in css and ".x-metric__v" in css)
    classes = ["x-card", "x-card__head", "x-age", "x-skel", "x-big", "x-ring", "x-bar", "x-pill", "x-spark", "x-seg", "x-tabbar", "x-sheet",
               "x-toast", "x-empty", "x-grid", "x-metric", "x-ticker", "x-live", "x-flip", "x-flash", "x-enter", "x-btn", "x-chip"]
    miss = [c for c in classes if "." + c + " " not in css and "." + c + "{" not in css and "." + c + "," not in css]
    check("a. every component class is in the CSS", not miss, miss)
    keys = re.findall(r"@keyframes (\w+) \{(.*?)\}\s*\}", css, re.S) + re.findall(r"@keyframes (\w+) \{([^{}]*\{[^{}]*\})\s*\}", css)
    props = set()
    for _, body in re.findall(r"@keyframes (\w+) \{((?:[^{}]*\{[^{}]*\})+)\s*\}", css):
        props |= set(re.findall(r"([a-z-]+)\s*:", body))
    check("a. keyframes animate transform / opacity only", props and props <= {"transform", "opacity"}, props)
    trans = set(re.findall(r"transition:\s*([a-z-]+)", css)) - {"none"}
    check("a. transitions are transform / opacity / colour only", trans <= {"transform", "opacity", "color"}, trans)
    rm = core[core.index("@media (prefers-reduced-motion: reduce)"):]
    rm2 = more[more.index("@media (prefers-reduced-motion: reduce)"):] if "prefers-reduced-motion" in more else ""
    check("a. reduced motion (both files): animations + transitions off, enter shows at once, ticker becomes a swipe strip",
          "animation: none !important" in rm and "transition: none !important" in rm and ".x-enter" in rm and "overflow-x: auto" in rm2 and "transition: none !important" in rm2)
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)
    es6 = [k for k, rx in (("arrow", r"=>"), ("template", r"`"), ("let/const", r"\b(let|const)\s"), ("class", r"\bclass\s+\w+\s*\{")) if re.search(rx, code)]
    check("a. ES5-safe script (no arrow, template string, let/const, class)", not es6, es6)
    check("a. text only via textContent (no innerHTML / insertAdjacentHTML / document.write)",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", code))
    check("a. no network calls in the design module", not re.search(r"fetch\(|XMLHttpRequest|import\(", code))
    check("a. exposes window.NQX.design.mount + helpers", "NQX.design = {" in js and all(k in js for k in ("mount: mount", "card: card", "big: big", "ring: ring", "bar: bar", "pill: pill", "spark: spark", "seg: seg", "sheet: sheet", "toast: toast", "empty: empty", "grid: grid", "ticker: ticker", "enter: enter", "age: age")))
    pub = (js + lab_p.read_text(encoding="utf-8")).lower()
    check("a. public-safe: no BLITZ / acctc / acctrb / emails", not re.search(r"blitz|acctc|acctrb|@gmail|@[a-z]+\.com", pub))
    check("a. handoff README lists the classes", (ROOT / "research/handoff/2026-12-03/dash/design/README.md").exists())


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    if os.environ.get("DASH_NO_BROWSER") == "1":
        print("[SKIP] browser part (DASH_NO_BROWSER=1)")
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        check("b. playwright is available", False, e)
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "tools" / "web_public")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/nq/lab-design.html?demo=1"
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:  # noqa: BLE001  (cloud box: the pre-installed Chromium)
            b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        for w, h, dsf in ((390, 844, 2), (1440, 900, 1)):
            errs = []
            p = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dsf)
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.on("console", lambda m: m.type == "error" and errs.append(m.text))
            p.goto(url)
            p.wait_for_function("document.documentElement.dataset.xReady", timeout=8000)
            p.wait_for_timeout(1200)
            tag = f"b{w}."
            check(tag + " lab draws (data-x-ready=1), no page / console error", p.evaluate("document.documentElement.dataset.xReady") == "1" and not errs, errs)
            check(tag + " the lazy half was linked once by the JS", p.evaluate("document.querySelectorAll('link[href*=\"x-design-more.css\"]').length") == 1)
            check(tag + " no horizontal scroll", p.evaluate("document.documentElement.scrollWidth") <= w)
            counts = p.evaluate("""() => { const q = s => document.querySelectorAll(s).length;
              return {card: q('.x-card'), age: q('.x-age'), skel: q('.x-skel'), big: q('.x-big'), ring: q('.x-ring'), bar: q('.x-bar'), pill: q('.x-pill'),
                      spark: q('svg.x-spark'), seg: q('.x-seg'), tab: q('.x-tabbar'), empty: q('.x-empty'), grid: q('.x-grid'), ticker: q('.x-ticker')}; }""")
            check(tag + " every component is drawn", all(v > 0 for v in counts.values()), counts)
            levels = p.evaluate("[...document.querySelectorAll('.x-age')].map(a => a.className.replace('x-age x-age--',''))")
            check(tag + " age chips show fresh / stale / old / none / demo", {"fresh", "stale", "old", "none", "demo"} <= set(levels), levels)
            check(tag + " the stale state says 'No data since HH:MM ET'",
                  p.evaluate("[...document.querySelectorAll('.x-empty__t')].some(t => /^No data since \\d\\d:\\d\\d ET$/.test(t.textContent))"))
            p.wait_for_timeout(600)
            hero = p.evaluate("document.querySelector('.x-big--hero .x-big__usd').textContent")
            check(tag + " count-up ends on the exact text ($ first, R second)", hero == "+$643" and
                  p.evaluate("document.querySelector('.x-big--hero .x-big__r').textContent") == "+1.6R", hero)
            check(tag + " loss is red, win is mint", p.evaluate("""() => { const c = s => getComputedStyle(document.querySelector(s)).color;
                  return [c('.x-big.is-up .x-big__usd'), c('.x-big.is-dn .x-big__usd')]; }""") == ["rgb(119, 219, 137)", "rgb(248, 113, 113)"])
            # segmented: click + arrow keys
            p.click(".x-seg__btn:nth-of-type(3)")
            p.keyboard.press("ArrowRight")
            sel = p.evaluate("[...document.querySelectorAll('.x-seg__btn')].filter(b => b.getAttribute('aria-selected')==='true').map(b => b.textContent)")
            check(tag + " segmented control: click + arrow key move the selection", sel == ["All"] and p.evaluate("document.querySelector('.xl-out').textContent") == "Showing: All", sel)
            # sheet
            p.click("[data-xl=sheet]")
            p.wait_for_timeout(450)
            op = p.evaluate("(() => { const s = document.querySelector('.x-sheet'); const r = s.getBoundingClientRect(); return [s.classList.contains('is-open'), r.bottom <= innerHeight + 1, r.top < innerHeight]; })()")
            p.keyboard.press("Escape")
            p.wait_for_timeout(450)
            check(tag + " bottom sheet opens on screen and Esc closes it", op == [True, True, True] and p.evaluate("document.querySelector('.x-sheet').hidden"), op)
            p.click("[data-xl=toast2]")
            p.wait_for_timeout(400)
            check(tag + " toast appears (aria-live region)", p.evaluate("!!document.querySelector('.x-toasts[aria-live] .x-toast.x-toast--dn.is-in')"))
            check(tag + " ticker has one real copy + one aria-hidden copy", p.evaluate("document.querySelectorAll('.x-ticker__group').length === 2 && document.querySelectorAll('.x-ticker__group[aria-hidden=true]').length === 1"))
            tap = p.evaluate("[...document.querySelectorAll('.x-btn, .x-tab, .x-seg__btn, .x-sheet__close')].filter(b => b.offsetParent).every(b => b.offsetHeight >= 44)")
            check(tag + " buttons, tabs and segment buttons are >= 44 px tall", tap)
            p.close()
        # reduced motion
        ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        p = ctx.new_page()
        p.goto(url)
        p.wait_for_function("document.documentElement.dataset.xReady", timeout=8000)
        running = p.evaluate("document.getAnimations().filter(a => a.playState === 'running').length")
        hero = p.evaluate("document.querySelector('.x-big--hero .x-big__usd').textContent")
        hidden = p.evaluate("[...document.querySelectorAll('.x-card')].filter(c => getComputedStyle(c).opacity !== '1').length")
        check("b. reduced motion: no animation running, final numbers at once, every card visible", running == 0 and hero == "+$643" and hidden == 0, [running, hero, hidden])
        ctx.close()
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    sys.exit(0 if ok == n else 1)
