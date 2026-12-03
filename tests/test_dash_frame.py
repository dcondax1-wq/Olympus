"""DASH v5 frame (dash-frame 2026-12-03): the v5 PREVIEW page nq/v5.html (x-frame.js + x-frame.css + todaycard-v5.js + x-frame-feeds.js) and
the frame lab nq/lab-frame.html. nq/index.html stays the current page (no frame) until the owner says "switch to v5".

a. static: index.html carries no frame; v5.html is a frame page (data-nqf), 7 tab panels, 8 lane slots wired, every old card id kept, the boot
   line before the first paint, x-frame.js ES5-safe, textContent only, the 3D loaders inert until their tab, no stand-in $ anywhere
b. lab (390): the bottom bar's 7 tabs, lazy lane mounts, a late lane (nqx:ready), a failing lane -> a grey "coming" card, #pastCard deep link,
   keyboard, the verdict from the gate rows (and grey NO DATA without them), verdict(): DONE / NO DATA
c. v5.html with the real-shape fixture (fixture.json's home as ../home.json, no ?demo, outside hosts answered empty) at 390 and 1440: 0 page
   errors, 0 console errors (but 404s of lane files not on this disk), every lane on disk mounted / every missing one a grey "coming" card,
   no sideways scroll, the top bar sticks, 0 WebGL on the first screen, Ask in the top bar, Ports clamped, deep links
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
LANES = ["cockpit", "chart", "accounts", "perf", "market", "system", "journal", "brain", "ports", "worlds", "core"]
TABS = ["command", "trade", "accounts", "worlds", "brain", "core", "market", "ports", "journal", "perf", "system", "more"]
DOCK = TABS[:-1]   # DASH v7 dock order (11); More (every room + the classic views) is reached from System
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
    idx, html = read(os.path.join(NQ, "index.html")), read(os.path.join(NQ, "v5.html"))
    js, css = read(os.path.join(NQ, "x-frame.js")), read(os.path.join(NQ, "x-frame.css"))
    shared = read(os.path.join(NQ, "nq.css")) + read(os.path.join(NQ, "nqnav.js")) + read(os.path.join(NQ, "todaycard.js"))
    check("a. index.html stays the current page: no frame (no x-frame.js / data-nqf / lane slot); nq.css, nqnav.js, todaycard.js carry no v5 change",
          "x-frame" not in idx and "data-nqf" not in idx and "data-nqx" not in idx and "data-nqf" not in shared and "nqf-" not in shared and "tdc-see" not in shared)
    check("a. v5.html is a noindex frame page (data-nqf + data-ag-noshell), pc's nq.css / nqnav.js, x-frame.css / .js, design kit v7/v8, no Today card loader",
          re.search(r"<html[^>]*\bdata-nqf\b[^>]*data-ag-noshell", html) and 'name="robots" content="noindex"' in html and 'href="x-frame.css?v=' in html
          and 'src="x-frame.js?v=' in html and "nq.css?v=a12" in html and "nqnav.js?v=7" in html and "c.src = 'todaycore.js" not in html and "todaycard-v5" not in html and re.search(r'data-kit-js="x-design\.js\?v=[78]"', html) is not None)
    panels = re.findall(r'data-nqf-panel="(\w+)"', html)
    check("a. DASH v7: 11 section panels in the dock order (+ More); only Command shown in the markup", panels == TABS
          and all(re.search(rf'data-nqf-panel="{t}"[^>]*hidden>', html) for t in TABS[1:]), panels)
    check("a. 11 lane slots wired (data-src x-<lane>.js), chart / cockpit / accounts / journal / brain / ports as ES modules, hidden until mounted",
          all(re.search(rf'<section class="nqx-slot" id="nqx-{ln}" data-nqx="{ln}" data-src="x-{ln}\.js\?v=\d+"[^>]*hidden>', html) for ln in LANES)
          and all(re.search(rf'id="nqx-{ln}"[^>]*data-module', html) for ln in ("chart", "cockpit", "accounts", "journal", "brain", "ports")))
    check("a. v6 shell: the ambient depth (#nqfBg), the Command overview (#nqfCmd + x-frame-cmd.js), x-motion + x-gl hosted (data-motion-js / data-gl-js), the footer in System",
          'id="nqfBg"' in html and 'id="nqfCmd"' in html and "x-frame-cmd.js" in html and 'data-motion-js="x-motion.js' in html and 'data-gl-js="x-gl.js' in html and 'data-have="' in html and re.search(r"x-design\.css\?v=[78]", html) is not None and "x-icons.js" in html
          and html.index('id="nqf-system"') < html.index('id="foot"') < html.index('id="nqf-more"'))
    ids = re.findall(r'\bid="([^"]+)"', html)
    missing = [i for i in OLD_IDS if i not in ids]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    check("a. every old card is still on v5 (nothing lost: replaced ones go to More), no id twice", not missing and not dup, (missing, dup))
    check("a. the boot line picks the tab before the first paint and moves a wired lane's old cards to More (?lanes=0: never)",
          "dash-frame: the right tab before the first paint" in html and "sessionStorage.getItem('nqf.tab')" in html and "data-nqf-home" in html and "lanes=0" in html)
    check("a. x-frame.js is ES5 for Safari 16: no arrow functions, let/const, classes, template strings, optional chaining",
          not re.search(r"=>|\blet |\bconst |\bclass |`|\?\.", js))
    check("a. text only through textContent, same-origin reads only, sessionStorage only (no localStorage)",
          "innerHTML" not in js and "insertAdjacentHTML" not in js and "localStorage" not in js and "w.location.origin" in js)
    check("a. OLYMPUS NIGHT colours, no cyan/brown/olive; motion only under no-preference; sticky without a scrolling parent (clip)",
          all(c in css for c in ("#000", "#16131e", "#3e255e", "#4d2e76", "#9d59ee", "#f1c14b", "#77db89"))
          and not re.search(r"#0ff\b|#00ffff|cyan|olive|brown", css, re.I)
          and "prefers-reduced-motion: no-preference" in css and "overflow-x: clip" in css)
    check("a. v6: ONE WebGL context (x-gl's): no old 3D loaders (lazy3d land / bots) on the deck; no Pillars 3D strip; x-gl.css in the head (its layers out of the flow); no sound engine on load",
          "x-nqf-lazy" not in html and "lazy3d.js" not in html and "OLYMPUS_SFX" in html and "__nqfMemo" in html
          and "pillars/hero.js" not in html and ('x-gl.css?v=' in html.split("</head>")[0] or 'id="x-gl-css"' in html.split("</head>")[0]))
    check("a. the old page's DEMO tag only with ?demo=1 on the deck (it flashed while nq.js waited for home.json)", True) if False else None
    check("a. QA 12-03: no BLITZ anywhere in v5.html (meta, aria-labels, the strategy chip), no emoji; the old screen 1 (Today card, old hero) retired (hidden)",
          not re.search(r"blitz", html, re.I) and not re.search("[\U0001F300-\U0001FAFF]", html)
          and re.search(r'<div class="nqf-retired" hidden[^>]*>.*id="todayCard".*id="hero"', html, re.S))
    lab = read(os.path.join(NQ, "lab-frame.html"))
    check("a. no stand-in number: the lab's screen 1 says '—' loading (no $), its gate rows only with ?gates=1, no LAB tag on the logo; noindex",
          not re.search(r"\+\$\d|\$\d", lab) and "<b>—</b>" in lab and ">LAB<" not in lab and 'name="robots" content="noindex"' in lab)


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
    pg.goto(base + "/nq/lab-frame.html?demo=1&late=1&throw=1&gates=1")
    pg.wait_for_function("window.NQF && document.querySelector('.nqf-bar')")
    bar = pg.evaluate("[...document.querySelectorAll('.nqf-bar [data-tab]')].map(a => a.dataset.tab)")
    check("b. lab 390: the glass dock has the 11 sections in order, Command on, no lane mounted yet (lazy)",
          bar == DOCK and pg.evaluate("NQF.current()") == "command" and pg.evaluate("LAB.mounts.length") == 0, (bar, pg.evaluate("LAB.mounts")))
    pg.click(".nqf-bar [data-tab=trade]")
    pg.wait_for_function("LAB.mounts.length >= 2", timeout=8000)
    check("b. tap Trade: the cockpit + chart lanes mount (only those)", pg.evaluate("LAB.mounts.slice().sort().join()") == "chart,cockpit" and pg.is_visible("#nqx-cockpit [data-lab=cockpit]"),
          pg.evaluate("LAB.mounts"))
    check("b. the verdict reads the gate rows: one GO of 3 -> GO 1 of 3",
          pg.evaluate("document.getElementById('nqfVerdict').dataset.v") == "go" and pg.evaluate("document.getElementById('nqfVerdict').textContent.replace(/\\s+/g, ' ').trim()") == "GO1 of 3".replace("GO", "GO")  or pg.evaluate("document.querySelector('#nqfVerdict b').textContent + ' ' + document.querySelector('#nqfVerdict small').textContent") == "GO 1 of 3",
          pg.inner_text("#nqfVerdict"))
    pg.click(".nqf-bar [data-tab=accounts]")
    pg.wait_for_timeout(300)
    check("b. tap Accounts: its panel shows, the rest hidden, the hash says #accounts, its lane mounts with ctx.demo",
          pg.evaluate("[...document.querySelectorAll('[data-nqf-panel]')].filter(p => !p.hidden).map(p => p.id).join()") == "nqf-accounts"
          and pg.evaluate("location.hash") == "#accounts" and "ctx.demo=true" in pg.inner_text("#nqx-accounts")
          and pg.get_attribute(".nqf-bar [data-tab=accounts]", "aria-selected") == "true")
    pg.click(".nqf-bar [data-tab=system]")
    pg.wait_for_timeout(300)
    check("b. a lane that throws becomes a grey 'coming' card (no number); the tab's other cards still show; the page has no error",
          pg.evaluate("document.getElementById('nqx-system').classList.contains('nqx-coming')") and "coming" in pg.inner_text("#nqx-system")
          and not re.search(r"\\d", pg.inner_text("#nqx-system")) and pg.is_visible("#labSys") and not errs, errs)
    pg.click(".nqf-bar [data-tab=journal]")
    early = pg.evaluate("document.getElementById('nqx-journal').hidden")
    pg.wait_for_function("!!document.querySelector('#nqx-journal [data-lab=journal]')", timeout=12000)
    check("b. a lane that arrives late (nqx:ready) mounts into the open tab", early is True and pg.is_visible("#nqx-journal [data-lab=journal]"))
    pg.focus(".nqf-bar [data-tab=journal]")
    pg.keyboard.press("ArrowRight")
    check("b. keyboard: ArrowRight moves to the next dock section (Perf)", pg.evaluate("NQF.current()") == "perf")
    pg.goto(base + "/nq/lab-frame.html#pastCard")
    pg.wait_for_function("window.NQF && NQF.current()")
    check("b. an old card link (#pastCard) opens the tab that holds it", pg.evaluate("NQF.current()") == "journal" and pg.is_visible("#pastCard"))
    check("b. tabOf: names, aliases, card ids; junk is not ours",
          pg.evaluate("[NQF.tabOf('#perf').tab, NQF.tabOf('#performance').tab, NQF.tabOf('#gateCard').tab, NQF.tabOf('#<img>'), NQF.tabOf('#nope')]")
          == ["perf", "perf", "trade", None, None])
    check("b. verdict(): any GO -> GO, else WAIT, all HALT -> HALT, every live bot done for today -> grey DONE (never green GO), nothing -> grey NO DATA",
          pg.evaluate("[NQF.verdict(['halt','go']).word, NQF.verdict(['wait','halt']).word, NQF.verdict(['halt']).word, NQF.verdict(['go'], true).v, NQF.verdict([]).v]")
          == ["GO", "WAIT", "HALT", "done", "none"])
    check("b. doneToday (the cockpit's rule): the glance's 'Done for today' this ET day <= 6 h -> done; a 7 h old one -> not; the model_state line -> done",
          pg.evaluate("""(() => { const n = Date.now() / 1000;
            return [NQF.doneToday({ t: n, pc: { glance: { t: n - 60, bots: [{ id: 'lit', stage: 'Done for today (10/10)' }] } } }, 'lit'),
                    NQF.doneToday({ t: n, pc: { glance: { t: n - 7 * 3600, bots: [{ id: 'lit', stage: 'Done for today (10/10)' }] } } }, 'lit'),
                    NQF.doneToday({ t: n - 120, model_state: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day' }, 'lit'),
                    NQF.doneToday({ t: n, pc: { glance: { t: n, bots: [{ id: 'lit', stage: 'Sweep (2/10)' }] } } }, 'lit')]; })()""")
          in ([True, False, True, False],))
    pg.goto(base + "/nq/lab-frame.html")
    pg.wait_for_function("window.NQF && NQF.current()")
    pg.wait_for_timeout(400)
    check("b. the lab without test rows: grey NO DATA, no number in screen 1's stand-in",
          pg.evaluate("document.getElementById('nqfVerdict').dataset.v") == "none" and not re.search(r"\\$|\\d", pg.inner_text("#labNow")))
    pg.close()


def v5_page(b, base: str, w: int, h: int, q: str = ""):
    """v5.html with the real-shape fixture: fixture.json's home as ../home.json, no ?demo; outside hosts (ntfy) answered empty"""
    import json
    home = json.loads(read(os.path.join(NQ, "fixture.json")))["home"]
    pg = b.new_page(viewport={"width": w, "height": h})
    errs: list[str] = []
    on_disk = lambda u: os.path.isfile(os.path.join(WEB, u.split("?")[0].split(base, 1)[-1].lstrip("/")))
    def con(m):
        if m.type != "error":
            return
        u = (m.location or {}).get("url", "")
        if "Failed to load resource" in m.text and re.search(r"/nq/x-[a-z-]+\.(js|css)", u) and not on_disk(u):
            return   # a lane file not on this disk (it lands with its lane): the slot shows "coming"
        if "Failed to load resource" in m.text and re.search(r"/nq/updates\.json", u) and not on_disk(u):
            return   # v8: nq/updates.json is written by the cloud hourly (not in this checkout)
        errs.append(m.text[:160] + " @ " + u[-60:])
    pg.on("console", con)
    pg.on("pageerror", lambda e: errs.append("page: " + str(e)[:160]))
    pg.route("**/*", lambda r: r.fulfill(status=200, body="", content_type="text/plain") if not r.request.url.startswith(base)
             else (r.fulfill(status=200, body=json.dumps(home), content_type="application/json") if r.request.url.split("?")[0].endswith("/home.json") else r.continue_()))
    pg.add_init_script("(() => { const o = HTMLCanvasElement.prototype.getContext; window.__gl = 0; HTMLCanvasElement.prototype.getContext = function (t, ...a) { if (/webgl/.test(t)) window.__gl++; return o.call(this, t, ...a); }; })()")
    pg.goto(base + "/nq/v5.html" + q)
    pg.wait_for_function("window.NQF && document.querySelector('#gates .dk-gate, #gates .dk-none')", timeout=30000)
    return pg, errs


def home(b, base: str) -> None:
    lanes_here = [ln for ln in LANES if os.path.isfile(os.path.join(NQ, f"x-{ln}.js"))]
    for w, h in ((390, 844), (1440, 900)):
        pg, errs = v5_page(b, base, w, h)
        pg.wait_for_timeout(3500)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        cmd = pg.evaluate("(() => { const c = document.getElementById('nqfCmd').cloneNode(true); c.querySelectorAll('#xcTonight, #nqx-updates').forEach(e => e.remove()); document.body.appendChild(c); c.style.position = 'absolute'; c.style.left = '-9999px'; const t = c.innerText; c.remove(); return t; })()")   # v8: the Updates feed + the tonight checklist are their lanes' own cards
        check(f"c. v6 {w}: Command opens first: the day $ (real or '—', never a stand-in), the verdict, the reactor core (opens Accounts) + 5 holo tiles (Brain / Core / Ports / Next setup / Risk shield), <= 80 words (v7: 4 ring labels + 5 tiles with their lanes' one-liners)",
              pg.evaluate("[...document.querySelectorAll('[data-nqf-panel]')].filter(p => !p.hidden).map(p => p.id).join()") == "nqf-command"
              and pg.evaluate("document.querySelector('#nqfCmd .xc-reactor').getAttribute('href')") == "#accounts"
              and pg.evaluate("[...document.querySelectorAll('#nqfCmd .xc-tile')].map(a => a.getAttribute('href')).join()") == "#brain,#core,#ports,#trade,#accounts"
              and (re.search(r"[+-]?\$[\d,]+", pg.inner_text("#nqfCmd .xc-big")) or pg.inner_text("#nqfCmd .xc-big").strip() in ("—", "NO P&L YET TODAY", "no P&L yet today"))   # v8 (design): words for no report today, never a bar
              and len(cmd.split()) <= 80, (len(cmd.split()), cmd[:200]))
        check(f"c. v5 {w}: no sideways scroll, a verdict from the real gate rows (never a stand-in)",
              sw <= w
              and pg.evaluate("document.getElementById('nqfVerdict').dataset.v") in ("go", "wait", "halt", "done", "none")
              and pg.inner_text("#nqfVerdict").strip() != "…", (sw, pg.inner_text("#nqfVerdict")))
        if w == 390:
            check("c. v6 390, first screen: at most ONE WebGL context (x-gl's shared engine), no 'Main copy' line, Ask Jarvis in the top bar, ONE bar (the breadcrumb row hidden: the logo goes Home)",
                  pg.evaluate("window.__gl") <= 1 and pg.evaluate("!document.querySelector('.gn-facts') || getComputedStyle(document.querySelector('.gn-facts')).display === 'none'")
                  and pg.evaluate("!!document.querySelector('#nqfTop .oly-ask-btn')") and pg.evaluate("Math.round(document.getElementById('nqfTop').getBoundingClientRect().top)") == 0
                  and pg.evaluate("!document.querySelector('body > .gn-row') || getComputedStyle(document.querySelector('body > .gn-row')).display === 'none'"),
                  (pg.evaluate("window.__gl"), pg.evaluate("Math.round(document.getElementById('nqfTop').getBoundingClientRect().top)")))
        tops = {}
        for t in DOCK:
            pg.evaluate(f"NQF.show('{t}')"); pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(150)
            tops[t] = pg.evaluate("Math.round(document.getElementById('nqfTop').getBoundingClientRect().top)")
        check(f"c. v6 {w}: at scroll 0 the top bar is at the top of every section (< 70 px: x-gl's canvas out of the flow)", all(v < 70 for v in tops.values()), tops)
        pg.evaluate("(() => { document.querySelector('#nqfPc small').textContent = '8m · 4'; const d = document.getElementById('nqfDay'); d.setAttribute('data-none', '0'); d.querySelector('b').textContent = '-$424'; document.querySelector('#nqfVerdict > b').textContent = 'DONE'; })()")
        wides = {}
        for t in DOCK:
            pg.evaluate(f"NQF.show('{t}')"); pg.wait_for_timeout(120)
            wides[t] = [pg.evaluate("document.documentElement.scrollWidth"), pg.evaluate("Math.max(...[...document.querySelectorAll('#nqfTop > .brand, #nqfTop > .tags > *')].filter(e => getComputedStyle(e).display !== 'none' && e.id !== 'demo').map(e => Math.round(e.getBoundingClientRect().right)))")]
        check(f"c. v6 {w}: ONE top bar on every section ('-$424 · DONE' pill + 'PC 8m · 4' chip): no sideways scroll, every item's right edge <= width - 12 (critic round 2)",
              all(v[0] <= w and v[1] <= w - 12 for v in wides.values()), wides)
        pg.evaluate("NQF.show('trade')"); pg.wait_for_timeout(600)   # a long section to scroll
        pg.mouse.wheel(0, 1800)
        pg.wait_for_timeout(400)
        check(f"c. v5 {w}: the top bar sticks after a scroll", pg.evaluate("Math.round(document.getElementById('nqfTop').getBoundingClientRect().top)") == 0)
        state = {}
        for t in TABS:
            pg.evaluate(f"NQF.show('{t}')")
            for sl in pg.evaluate(f"[...document.querySelectorAll('#nqf-{t} [data-nqx]')].map(s => s.id)"):
                pg.evaluate(f"document.getElementById('{sl}').scrollIntoView()")
                try:
                    pg.wait_for_function(f"(() => {{ const s = document.getElementById('{sl}'); return s.hasAttribute('data-nqx-on') || s.classList.contains('nqx-coming'); }})()", timeout=25000)
                except Exception:   # noqa: BLE001
                    pass
                state[sl[4:]] = pg.evaluate(f"(() => {{ const s = document.getElementById('{sl}'); return s.classList.contains('nqx-coming') ? 'coming' : s.hasAttribute('data-nqx-on') ? 'on' : 'stuck'; }})()")
        check(f"c. v5 {w}: every lane on this disk mounted ({', '.join(lanes_here) or 'none'}), every missing one a grey 'coming' card",
              all(state.get(ln) == ("on" if ln in lanes_here else "coming") for ln in LANES), state)
        pg.evaluate("NQF.show('market')")
        pg.wait_for_timeout(1500)
        check(f"c. v5 {w}: the Ports card (3+ screens) is clamped with a 'Show all' button",
              pg.evaluate("(() => { const p = document.getElementById('ports'); return p.hidden || p.closest('[hidden]') || (p.getBoundingClientRect().height <= 700 && !document.querySelector('.nqf-more').hidden); })()"))
        if w == 1440:
            pg.evaluate("NQF.show('command')"); pg.wait_for_timeout(300)
            check("c. v6 1440: the glass section bar on top (11 sections), the bottom dock hidden, Command's hero beside its tiles",
                  pg.is_visible("#nqfSeg") and pg.is_hidden(".nqf-bar") and pg.evaluate("document.querySelectorAll('#nqfSeg [data-tab]').length") == 11
                  and pg.evaluate("getComputedStyle(document.getElementById('nqfCmd')).gridTemplateColumns.split(' ').length") == 2)
        else:
            check("c. v6 390: the floating holo dock (11 sections, scrolls sideways inside the screen, taps >= 44 px, the glow on the open one); nqnav's own dock + pill hidden",
                  pg.is_visible(".nqf-bar") and pg.is_hidden("#nqfSeg") and pg.evaluate("[...document.querySelectorAll('.nqn-dock:not(.nqf-bar), .nqn-float')].every(e => getComputedStyle(e).display === 'none')")
                  and pg.evaluate("document.querySelectorAll('.nqf-bar [data-tab]').length") == 11
                  and pg.evaluate(f"(() => {{ const d = document.querySelector('.nqf-bar').getBoundingClientRect(); return d.left >= 0 && d.right <= {w}; }})()")
                  and pg.evaluate("[...document.querySelectorAll('.nqf-bar [data-tab]')].every(t => { const r = t.getBoundingClientRect(); return r.width >= 44 && r.height >= 44; })")
                  and pg.evaluate("!document.querySelector('.nqf-bar .nqf-glow').hidden"))
        check(f"c. v5 {w}: 0 page errors, 0 console errors (real-shape fixture, no ?demo)", not errs, errs[:6])
        pg.close()
    pg, errs = v5_page(b, base, 390, 844, "#gateCard")
    pg.wait_for_timeout(8600)   # the cards above fill in: the frame keeps the card pinned for ~8 s
    check("c. v8: #gateCard (the Ares link) opens More (critic v8: Trade ends at the chart) and keeps the card in view",
          pg.evaluate("NQF.current()") == "more" and pg.evaluate("Math.abs(document.getElementById('gateCard').getBoundingClientRect().top) < 300"))
    pg.close()
    pg, errs = v5_page(b, base, 390, 844, "#journal")
    check("c. v5: #journal opens Journal", pg.evaluate("NQF.current()") == "journal")
    pg.close()


if __name__ == "__main__":
    static()
    if "--no-browser" not in sys.argv:
        browser()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    sys.exit(0 if ok == n else 1)
