"""DASH v5 frame (dash-frame 2026-12-03): the NQ home's shell (nq/x-frame.js + x-frame.css, nq/index.html, nq/lab-frame.html).

a. static: index.html is a frame page (data-nqf), 7 tab panels, 7 lane slots (#nqx-<lane>), every old card id still on the page, the boot line
   before the first paint, x-frame.js ES5-safe (Safari 16), text only through textContent, nqnav gives the frame its dock place
b. lab page (390 px): the bottom bar's 7 tabs switch panels, the hash follows, a lane mounts on its tab's first open only (lazy), a late lane
   mounts on nqx:ready, a lane that throws stays hidden, #pastCard opens its tab, the verdict reads the gate rows, keyboard arrows move tabs
c. NQ home ?demo=1 at 390 and 1440: no sideways scroll, the top bar sticks, the right tab from a deep link (#journal, #gateCard), every tab
   shows something, the 1440 layout is 2 columns with the segmented bar (the bottom bar hidden), no page errors
Run: python -X utf8 -m tests.test_dash_frame          (--no-browser skips b and c)
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RES: list[bool] = []
LANES = ["cockpit", "chart", "accounts", "perf", "market", "system", "journal"]
TABS = ["trade", "accounts", "perf", "market", "system", "journal", "more"]
OLD_IDS = ["todayCard", "hero", "chartCard", "newsStrip", "brainNow", "stratNav", "status", "src", "battle", "alertsDrawer", "waCard", "decCard",
           "jump", "liveDoor", "banner", "pillarsStrip", "storyCard", "ports", "vaultCard", "acctMore", "goalCard", "acctCard", "k7Card", "numCard",
           "gateCard", "landCard", "dayCard", "sceneCard", "planCard", "thinkCard", "botsMore", "bots", "newsCard", "tradesCard", "qualCard",
           "pastCard", "factsCard", "moreCard", "foot", "readyDoor", "dolDoor", "stratDoor", "marketDoor", "shareDoor", "demo", "lite"]


def check(name: str, ok, detail=None) -> None:
    RES.append(bool(ok))
    print(("[ok] " if ok else "[FAIL] ") + name + ("" if ok or detail is None else f"  -> {str(detail)[:600]}"))


def read(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def static() -> None:
    html, js, css = read(os.path.join(NQ, "index.html")), read(os.path.join(NQ, "x-frame.js")), read(os.path.join(NQ, "x-frame.css"))
    nav = read(os.path.join(NQ, "nqnav.js"))
    check("a. index.html is a frame page (data-nqf + data-ag-noshell), loads x-frame.css and x-frame.js",
          re.search(r"<html[^>]*\bdata-nqf\b[^>]*data-ag-noshell", html) and 'href="x-frame.css?v=' in html and 'src="x-frame.js?v=' in html)
    panels = re.findall(r'data-nqf-panel="(\w+)"', html)
    check("a. 7 tab panels in order; only Trade shown in the markup", panels == TABS
          and re.search(r'data-nqf-panel="trade"[^>]*role="tabpanel"[^>]*aria-label="Trade">', html)
          and all(re.search(rf'data-nqf-panel="{t}"[^>]*hidden>', html) for t in TABS[1:]), panels)
    check("a. a lane slot per lane: <section id=\"nqx-<lane>\" data-nqx=\"<lane>\"> hidden until mounted",
          all(re.search(rf'<section class="nqx-slot" id="nqx-{ln}" data-nqx="{ln}"[^>]*hidden>', html) for ln in LANES))
    ids = re.findall(r'\bid="([^"]+)"', html)
    missing = [i for i in OLD_IDS if i not in ids]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    check("a. every old card is still on the page (nothing lost), no id twice", not missing and not dup, (missing, dup))
    check("a. the boot line picks the tab before the first paint (hash, an old card id, the visit's last tab; ?tabs=all shows them all)",
          "dash-frame: the right tab before the first paint" in html and "sessionStorage.getItem('nqf.tab')" in html and "tabs=all" in html)
    check("a. x-frame.js is ES5 for Safari 16: no arrow functions, let/const, classes, template strings, optional chaining",
          not re.search(r"=>|\blet |\bconst |\bclass |`|\?\.", js))
    check("a. text only through textContent, same-origin reads only, sessionStorage only (no localStorage)",
          "innerHTML" not in js and "insertAdjacentHTML" not in js and "localStorage" not in js and "w.location.origin" in js)
    check("a. nqnav gives the frame page its place: no global dock, no floating pill there (the top bar holds the pill)",
          "var nqf = html.hasAttribute('data-nqf')" in nav and "if (!framed && !nqf)" in nav and 'data-nq-pc-pill' in html)
    check("a. OLYMPUS NIGHT colours, no cyan/brown/olive; motion only under no-preference; sticky without a scrolling parent (clip)",
          all(c in css for c in ("#000", "#16131e", "#3e255e", "#4d2e76", "#9d59ee", "#f1c14b", "#77db89"))
          and not re.search(r"#0ff\b|#00ffff|cyan|olive|brown", css, re.I)
          and "prefers-reduced-motion: no-preference" in css and "overflow-x: clip" in css)
    check("a. the 3D loaders are inert until their tab opens (type text/x-nqf-lazy), the Pillars 3D import waits for its tab",
          html.count('type="text/x-nqf-lazy" data-load="../olympus/lazy3d.js?v=l2"') == 2 and 'src="../olympus/lazy3d.js' not in html
          and "go.d = 1; import('../pillars/hero.js" in html)
    check("a. lab page: the frame alone with stand-in lanes, noindex", os.path.isfile(os.path.join(NQ, "lab-frame.html"))
          and 'name="robots" content="noindex"' in read(os.path.join(NQ, "lab-frame.html")))


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # noqa: D401
        pass

    def handle(self):   # a page closed mid-file: not an error
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass


def serve():
    h = functools.partial(_Quiet, directory=WEB)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def browser() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print(f"SKIP b/c. browser part: {e.__class__.__name__}")
        return
    srv, base = serve()
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            lab(b, base)
            home(b, base)
            b.close()
    finally:
        srv.shutdown()


def lab(b, base: str) -> None:
    pg = b.new_page(viewport={"width": 390, "height": 844})
    errs: list[str] = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base + "/nq/lab-frame.html?demo=1&late=1&throw=1")
    pg.wait_for_function("window.NQF && document.querySelector('.nqf-bar')")
    bar = pg.evaluate("[...document.querySelectorAll('.nqf-bar [data-tab]')].map(a => a.dataset.tab)")
    check("b. lab 390: the bottom bar has the 7 tabs, Trade on, the cockpit + chart lanes mounted (and only those: lazy)",
          bar == TABS and pg.evaluate("NQF.current()") == "trade" and pg.evaluate("LAB.mounts.slice().sort().join()") == "chart,cockpit"
          and pg.is_visible("#nqx-cockpit [data-lab=cockpit]"), (bar, pg.evaluate("LAB.mounts")))
    check("b. the verdict reads the gate rows: one GO of 3 -> GO 1 of 3",
          pg.evaluate("document.getElementById('nqfVerdict').dataset.v") == "go" and pg.inner_text("#nqfVerdict").replace("\n", " ").strip() == "GO 1 of 3",
          pg.inner_text("#nqfVerdict"))
    pg.click(".nqf-bar [data-tab=accounts]")
    pg.wait_for_timeout(300)
    check("b. tap Accounts: its panel shows, the rest hidden, the hash says #accounts, its lane mounts with ctx.demo",
          pg.evaluate("[...document.querySelectorAll('[data-nqf-panel]')].filter(p => !p.hidden).map(p => p.id).join()") == "nqf-accounts"
          and pg.evaluate("location.hash") == "#accounts" and "ctx.demo=true" in pg.inner_text("#nqx-accounts")
          and pg.get_attribute(".nqf-bar [data-tab=accounts]", "aria-selected") == "true")
    pg.click(".nqf-bar [data-tab=system]")
    pg.wait_for_timeout(300)
    check("b. a lane that throws stays hidden; the tab's other cards still show; the page has no error",
          pg.is_hidden("#nqx-system") and pg.is_visible("#labSys") and not errs, errs)
    pg.click(".nqf-bar [data-tab=journal]")
    early = pg.evaluate("document.getElementById('nqx-journal').hidden")
    pg.wait_for_function("!!document.querySelector('#nqx-journal [data-lab=journal]')", timeout=8000)
    check("b. a lane that arrives late (nqx:ready) mounts into the open tab", early is True and pg.is_visible("#nqx-journal [data-lab=journal]"))
    pg.focus(".nqf-bar [data-tab=journal]")
    pg.keyboard.press("ArrowRight")
    check("b. keyboard: ArrowRight moves to the next tab (More)", pg.evaluate("NQF.current()") == "more")
    pg.goto(base + "/nq/lab-frame.html#pastCard")
    pg.wait_for_function("window.NQF && NQF.current()")
    check("b. an old card link (#pastCard) opens the tab that holds it", pg.evaluate("NQF.current()") == "journal" and pg.is_visible("#pastCard"))
    check("b. tabOf: names, aliases, card ids; junk is not ours",
          pg.evaluate("[NQF.tabOf('#perf').tab, NQF.tabOf('#performance').tab, NQF.tabOf('#gateCard').tab, NQF.tabOf('#<img>'), NQF.tabOf('#nope')]")
          == ["perf", "perf", "trade", None, None])
    check("b. verdict(): any GO -> GO, else WAIT, all HALT -> HALT, none -> '-'",
          pg.evaluate("[NQF.verdict(['halt','go']).word, NQF.verdict(['wait','halt']).word, NQF.verdict(['halt']).word, NQF.verdict([]).word]")
          == ["GO", "WAIT", "HALT", "-"])
    pg.close()


def home(b, base: str) -> None:
    for w, h in ((390, 844), (1440, 900)):
        pg = b.new_page(viewport={"width": w, "height": h})
        errs: list[str] = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/nq/index.html?demo=1")
        pg.wait_for_function("window.NQF && document.querySelector('#gates .dk-gate')", timeout=20000)
        pg.wait_for_timeout(600)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        vis = pg.evaluate("[...document.querySelectorAll('[data-nqf-panel]')].filter(p => !p.hidden).map(p => p.id).join()")
        check(f"c. home {w}: Trade open, the chart in it, no sideways scroll, a verdict word in the top bar",
              vis == "nqf-trade" and (pg.is_visible("#chartCard") or pg.evaluate("!document.getElementById('nqx-chart').hidden")) and sw <= w and pg.evaluate("document.getElementById('nqfVerdict').dataset.v") != "none",
              (vis, sw))
        pg.mouse.wheel(0, 1800)
        pg.wait_for_timeout(400)
        top = pg.evaluate("Math.round(document.getElementById('nqfTop').getBoundingClientRect().top)")
        check(f"c. home {w}: the top bar sticks after a scroll", top == 0, top)
        shown = {}
        for t in TABS:
            pg.evaluate(f"NQF.show('{t}')")
            pg.wait_for_timeout(120)
            shown[t] = pg.evaluate(f"[...document.getElementById('nqf-{t}').children].filter(c => c.getBoundingClientRect().height > 20).length")
        check(f"c. home {w}: every tab shows at least one card", all(v > 0 for v in shown.values()), shown)
        if w == 1440:
            cols = pg.evaluate("getComputedStyle(document.getElementById('nqfGrid')).gridTemplateColumns.split(' ').length")
            check("c. home 1440: 2 columns (screen 1 | the tab), the segmented bar shown, the bottom bar hidden",
                  cols == 2 and pg.is_visible("#nqfSeg") and pg.is_hidden(".nqf-bar"), cols)
        else:
            check("c. home 390: the bottom bar shown (7 tabs within the screen), the segmented bar hidden",
                  pg.is_visible(".nqf-bar") and pg.is_hidden("#nqfSeg")
                  and pg.evaluate(f"[...document.querySelectorAll('.nqf-bar .nqn-tab')].every(t => {{ const r = t.getBoundingClientRect(); return r.left >= 0 && r.right <= {w} && r.width >= 44; }})"))
        check(f"c. home {w}: no page errors", not errs, errs)
        pg.close()
    pg = b.new_page(viewport={"width": 390, "height": 844})
    pg.add_init_script("(() => { const o = HTMLCanvasElement.prototype.getContext; window.__gl = 0; HTMLCanvasElement.prototype.getContext = function (t, ...a) { if (/webgl/.test(t)) window.__gl++; return o.call(this, t, ...a); }; })()")
    reqs: list[str] = []
    pg.on("request", lambda r: reqs.append(r.url))
    pg.goto(base + "/nq/index.html?demo=1")
    pg.wait_for_function("window.NQF && document.querySelector('#gates .dk-gate')", timeout=20000)
    pg.wait_for_timeout(5000)
    check("c. home 390, Trade: no WebGL context, no three.js / Cinzel / 3D modules on the first screen (the 3D loaders wake with their tab)",
          pg.evaluate("window.__gl") == 0 and not [r for r in reqs if any(k in r for k in ("three.module", "cinzel", "nqland.js", "nqscene.js", "pillars/hero.js"))],
          (pg.evaluate("window.__gl"), [r for r in reqs if "three" in r or "cinzel" in r]))
    check("c. home 390: the 'Main copy' line is gone, Ask Jarvis sits in the top bar (never over a card), the Home row's place is held",
          pg.evaluate("!document.querySelector('.gn-facts') || getComputedStyle(document.querySelector('.gn-facts')).display === 'none'")
          and pg.evaluate("!!document.querySelector('#nqfTop .oly-ask-btn')") and pg.evaluate("Math.round(document.getElementById('nqfTop').getBoundingClientRect().top)") == 54)
    check("c. home 390: a wired lane that is not on the site gives its old card back (the chart card is in Trade)",
          pg.evaluate("document.getElementById('chartCard').closest('[data-nqf-panel]').id") == "nqf-trade" if not os.path.isfile(os.path.join(NQ, "x-chart.js"))
          else pg.evaluate("document.getElementById('chartCard').closest('[data-nqf-panel]').id") == "nqf-more")
    pg.evaluate("NQF.show('market')")
    pg.wait_for_timeout(2500)
    check("c. home: the Ports card (3+ screens) is clamped with a 'Show all' button",
          pg.evaluate("(() => { const p = document.getElementById('ports'); return p.hidden || (p.getBoundingClientRect().height <= 700 && !document.querySelector('.nqf-more').hidden); })()"))
    pg.goto(base + "/nq/index.html?demo=1#gateCard")
    pg.wait_for_function("window.NQF && NQF.current()")
    pg.wait_for_timeout(8600)   # the cards above fill in: the frame keeps the card pinned for ~8 s
    check("c. home: #gateCard (the Ares link) opens Trade and scrolls to the card",
          pg.evaluate("NQF.current()") == "trade" and pg.evaluate("Math.abs(document.getElementById('gateCard').getBoundingClientRect().top) < 300"))
    pg.goto(base + "/nq/index.html?demo=1#journal")
    pg.wait_for_function("window.NQF && NQF.current()")
    check("c. home: #journal opens Journal (the story, the last 10 trades, past days)",
          pg.evaluate("NQF.current()") == "journal" and pg.evaluate("!document.getElementById('nqf-journal').hidden && !!document.getElementById('tradesCard')"))
    pg.close()


if __name__ == "__main__":
    static()
    if "--no-browser" not in sys.argv:
        browser()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    sys.exit(0 if ok == n else 1)
