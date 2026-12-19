"""OlyPerf (tools/web_public/olympus/perf.js, day-olyperf 2026-12-07): the one performance governor of the phone site.

  a. static: perf.js is tiny (< 12 kB), has no imports / CDNs, guards a second load, and the pages this branch wired load it early
  b. contract in Chromium (iPhone size): the tier (full by default on a strong device; off under prefers-reduced-motion or jfx/oly.fx = off;
     lite on jfx = low or deviceMemory <= 4; ?oly-tier= forces it), the classes on html + body, on() told on a change, dpr() caps,
     ONE shared raf loop that sleeps while the page is hidden and wakes on visibilitychange, skips an element off screen, drops a throwing fn,
     gl() refuses the 3rd simultaneous WebGL context, loading it twice keeps one OlyPerf
  c. budget: the measured pages (tools/perf_lag.py's last sweep, research or scratch json) never run a rAF loop while hidden
    python -X utf8 -m tests.test_oly_perf            (--static: only a.)
Browser part under /tmp/olympus_browser.lock (tests/run_area.py takes it itself).
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
PERF = os.path.join(WEB, "olympus", "perf.js")
RES: list = []
# pages wired to OlyPerf in this branch: perf.js must come before their effect scripts
WIRED = ["business/index.html", "business/accounts.html", "planner/index.html", "trading/index.html", "nq/index.html", "jarvis/index.html", "kalshi/index.html", "cities/index.html", "brain/index.html", "atlas/index.html",
         "business/mffu.html", "nq/brains.html", "nq/brain.html", "nq/live.html", "nq/accounts.html", "nq/orderflow.html", "nq/pchealth.html", "nq/market.html"]
LAST = [os.path.join(ROOT, "scratch", "perf_lag_after.json"), os.path.join(ROOT, "docs", "perf", "perf_lag_after.json")]
LIVE = ["business/mffu.html", "kalshi/"]      # the two pages that ran a 60/s loop while hidden on the base (re-measured live)


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


# the heavy loops this branch moved onto the shared loop (day-olyperf): each must keep using OlyPerf (frame / raf) when it is there
LOOPS = ["nq/cinema.js", "olympus/atmos3d.js", "olympus/stage3d.js", "olympus/dash3d-scenes.js", "olympus/homeworld.js", "trading/panelfx.js",
         "kalshi/kalshi.js", "cities/agoramap.js", "cities/athens-entry.js", "cities/hellas-entry.js", "jarvis/globe.js", "brain/brain-scene.js", "nq/brainmind.js"]


METER = os.path.join(WEB, "olympus", "meter.js")
METER_UI = os.path.join(WEB, "olympus", "meter-ui.js")
METER_PAGES = ["renaissance/home.html", "renaissance/trading.html", "renaissance/data.html", "renaissance/more.html", "nq/index.html", "jarvis/index.html"]


def test_static():
    m, mu = read(METER), read(METER_UI)
    for name, src, lim, guard in (("meter.js", m, 6_000, "if (w.OlyMeter) return;"), ("meter-ui.js", mu, 16_000, "if (w.OlyMeterUI) return;")):
        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", src, flags=re.S)
        check(f"a. {name} (day-1215-meter) is small (< {lim // 1000} kB), ES5 (no => / let / const / class / template), no import / CDN / fetch, guards a second load",
              len(src.encode()) < lim and not re.search(r"=>|\blet\s|\bconst\s|\bclass\s|`", code)
              and not re.search(r"\bimport\b|https?://|fetch\(", src) and guard in src, len(src.encode()))
    check("a. meter.js only switches (no loop, no box): the box is meter-ui.js, loaded once the meter is on",
          "requestAnimationFrame" not in m and "setInterval" not in m and "meter-ui.js" in m)
    check("a. meter: no serif display font, no violet (owner 12-15 look)", not re.search(r"Georgia|Palatino|Iowan|Cinzel|Cormorant|Trajan", mu) and "serif" not in mu.replace("sans-serif", ""))
    for rel in METER_PAGES:
        h = re.sub(r"<!--.*?-->", "", read(os.path.join(WEB, rel)), flags=re.S)
        check(f"a. {rel} loads olympus/meter.js (async tag, or after load on the heavy pages)",
              re.search(r'<script src="\.\./olympus/meter\.js[^"]*" async></script>', h) or re.search(r"addEventListener\('load'[^<]{0,80}s\.src='\.\./olympus/meter\.js", h), rel)
    more = read(os.path.join(WEB, "renaissance", "more.html"))
    check("a. More > Settings has the Phone meter switch (no URL needed in the Home Screen app)", "data-oly-meter-toggle" in more and "data-oly-meter-state" in more)
    for rel in LOOPS:
        t = read(os.path.join(WEB, rel))
        check(f"a. {rel} rides OlyPerf's shared loop when perf.js is there", "OlyPerf" in t and re.search(r"\.(frame|raf)\(", t), rel)
    hf = read(os.path.join(WEB, "olympus", "home-fx.js"))
    check("a. olympus/home-fx.js holds its hero still on OlyPerf lite", "OlyPerf.on" in hf and "hero.still('oly-'" in hf)
    src = read(PERF)
    check("a. perf.js is small (< 16 kB) and has no import / CDN / fetch", len(src.encode()) < 16_000 and not re.search(r"\bimport\b|https?://|fetch\(", src),
          len(src.encode()))
    check("a. perf.js guards a second load and exposes the contract",
          "if (w.OlyPerf) return;" in src and all(k in src for k in ("raf:", "visible:", "dpr:", "gl:", "on:", "'tier'")))
    for rel in WIRED:
        p = os.path.join(WEB, rel)
        if not os.path.isfile(p):
            continue
        h = re.sub(r"<!--.*?-->", "", read(p), flags=re.S)
        i = h.find("olympus/perf.js")
        # the light / dark switch (renaissance/theme.js, owner 12-17) runs before everything on purpose (no flash): not counted
        first_script = next((m for m in re.finditer(r"<script[^>]+src=\"([^\"]*)\"", h)
                             if not re.search(r"(^|/)theme\.js(\?|$)", m.group(1))), None)
        check(f"a. {rel} loads olympus/perf.js before its first external script", i > 0 and first_script and i <= first_script.end() + 40,
              (i, first_script.start() if first_script else None))


PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<style>.bf { backdrop-filter: blur(9px); } html[data-x] .bf2::before { content: ''; backdrop-filter: blur(5px); }
.b3d-spin { animation: spin 8s linear infinite; } @keyframes spin { to { rotate: y 360deg; } }</style>
<script src="/olympus/perf.js?v=t"></script><script src="/olympus/perf.js?v=t2"></script></head>
<body style="margin:0" data-x><div id="top" class="bf" style="height:200px"></div><div class="bf2"></div><div style="height:4000px"></div><div id="far" style="height:50px">far</div>
<canvas id="c1"></canvas><canvas id="c2"></canvas><canvas id="c3"></canvas><svg class="b3d-spin" width="10" height="10"></svg></body></html>"""


MPAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">%s
<script src="/olympus/meter.js" async></script><script src="/olympus/meter.js" async></script></head><body style="margin:0"><div style="height:2000px">page</div>
<button id="link" onclick="window.__clicked=(window.__clicked||0)+1" style="position:fixed;left:0;top:0;width:120px;height:120px">btn</button></body></html>"""


class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/t.html") or self.path.startswith("/m.html") or self.path.startswith("/n.html"):
            b = (PAGE if self.path.startswith("/t.html") else MPAGE % ('<script src="/olympus/perf.js?v=t"></script>' if self.path.startswith("/m.html") else "")).encode()
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(b))); self.end_headers()
            self.wfile.write(b)
            return
        return super().do_GET()


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_H, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


HIDE = """(on) => { if (!window.__hid) { window.__hid = { v: false };
  Object.defineProperty(Document.prototype, 'hidden', { configurable: true, get() { return window.__hid.v; } });
  Object.defineProperty(Document.prototype, 'visibilityState', { configurable: true, get() { return window.__hid.v ? 'hidden' : 'visible'; } }); }
  window.__hid.v = on; document.dispatchEvent(new Event('visibilitychange')); }"""


def test_browser():
    from playwright.sync_api import sync_playwright
    try:
        from tests import browser_kit as BK
    except Exception:  # noqa: BLE001
        BK = None
    srv, base = serve()
    with sync_playwright() as pw:
        br = BK.launch(pw, args=["--use-gl=angle", "--use-angle=swiftshader"]) if BK else pw.chromium.launch()

        def ctx_page(motion="no-preference", init=None, q=""):
            ctx = br.new_context(viewport={"width": 390, "height": 664}, device_scale_factor=3, is_mobile=True, has_touch=True, reduced_motion=motion)
            # a strong device unless the case says otherwise (the CI machine's own cores / memory must not decide the tier)
            ctx.add_init_script("Object.defineProperty(Navigator.prototype,'deviceMemory',{get:()=>8,configurable:true});"
                                "Object.defineProperty(Navigator.prototype,'hardwareConcurrency',{get:()=>8,configurable:true});")
            if init:
                ctx.add_init_script(init)
            pg = ctx.new_page()
            pg.goto(base + "/t.html" + q)
            pg.wait_for_function("!!window.OlyPerf")
            return ctx, pg

        ctx, pg = ctx_page()
        r = pg.evaluate("""() => ({ tier: OlyPerf.tier, html: document.documentElement.className, body: document.body.className, dpr: OlyPerf.dpr(),
            twice: document.querySelectorAll('#olyPerfCss').length, attr: document.documentElement.getAttribute('data-oly-tier'),
            bf: getComputedStyle(document.querySelector('.bf')).backdropFilter, coin: getComputedStyle(document.querySelector('.b3d-spin')).animationName })""")
        check("b. strong device, nothing stored: tier full, oly-full on html + body, dpr capped at 2, loaded twice = one OlyPerf; the coin spins",
              r["tier"] == "full" and "oly-full" in r["html"] and "oly-full" in r["body"] and r["dpr"] == 2 and r["twice"] <= 1 and r["attr"] == "full"
              and r["bf"] == "blur(9px)" and r["coin"] == "spin", r)
        r = pg.evaluate("""async () => { const seen = []; OlyPerf.on((t, why) => seen.push(t + ':' + why));
            localStorage.setItem('jfx', 'low'); OlyPerf.refresh(); const a = OlyPerf.tier, d = OlyPerf.dpr(), cls = document.body.className;
            localStorage.setItem('jfx', 'off'); OlyPerf.refresh(); const b = OlyPerf.tier;
            localStorage.removeItem('jfx'); localStorage.setItem('oly.fx', 'off'); OlyPerf.refresh(); const c = OlyPerf.tier;
            localStorage.removeItem('oly.fx'); OlyPerf.refresh();
            return { a, d, cls, b, c, e: OlyPerf.tier, seen }; }""")
        check("b. jfx low -> lite (dpr 1.5, body.oly-lite), jfx off / oly.fx off -> off, cleared -> full; on() told each change",
              r["a"] == "lite" and r["d"] == 1.5 and "oly-lite" in r["cls"] and r["b"] == "off" and r["c"] == "off" and r["e"] == "full"
              and r["seen"][:2] == ["lite:jfx-low", "off:jfx-off"] and r["seen"][-1] == "full:", r)

        # the shared loop: runs, sleeps while hidden (no frames at all), wakes on visibilitychange
        r = pg.evaluate("""async () => { const S = { n: 0, h: 0 }; window.__S = S;
            const w = (ms) => new Promise((r) => setTimeout(r, ms));
            const until = async (f, ms) => { const t0 = performance.now(); while (!f() && performance.now() - t0 < ms) await w(50); };   // a busy machine: wait for frames, not a fixed time
            const stop = OlyPerf.raf(() => { S.n++; if (document.hidden) S.h++; });
            OlyPerf.raf(() => { S.m = (S.m || 0) + 1; });
            await until(() => S.n > 10 && S.m > 10, 8000); const ran = S.n;
            (%s)(true); const base = S.n; await w(800); const hiddenFrames = S.n - base;
            (%s)(false); await until(() => S.n - base - hiddenFrames > 10, 8000); const back = S.n - base - hiddenFrames;
            stop(); const after = S.n; await w(300);
            return { ran, hiddenFrames, back, stopped: S.n - after, other: S.m > 10, subs: OlyPerf.stats().subs, sh: S.h }; }""" % (HIDE, HIDE))
        check("b. raf: one shared loop runs; NO frame while hidden; wakes on visibilitychange; stop() stops only that fn",
              r["ran"] > 10 and r["hiddenFrames"] == 0 and r["sh"] == 0 and r["back"] > 10 and r["stopped"] == 0 and r["other"] and r["subs"] == 1, r)
        r = pg.evaluate("""async () => { const w = (ms) => new Promise((r) => setTimeout(r, ms)); const far = document.getElementById('far');
            let n = 0, bad = 0; OlyPerf.raf(() => { n++; }, { el: far }); OlyPerf.raf(() => { bad++; throw new Error('boom'); });
            await w(500); const off = n; far.scrollIntoView(); await w(600); const on = n - off;
            return { off, on, bad, fps: OlyPerf.fps() }; }""")
        check("b. raf { el }: no frame while the element is off screen, frames once it is on; a throwing fn is dropped after 1 call",
              r["off"] <= 1 and r["on"] > 10 and r["bad"] == 1 and r["fps"] > 0, r)
        r = pg.evaluate("""async () => { const w = (ms) => new Promise((r) => setTimeout(r, ms)); window.scrollTo(0, 0); await w(200);
            const ts = []; const go = (t) => { ts.push(t); if (ts.length < 30) OlyPerf.frame(go); }; OlyPerf.frame(go);
            let far = 0; OlyPerf.frame(() => { far++; }, document.getElementById('far'));
            let gone = 0; const cancel = OlyPerf.frame(() => { gone++; }); cancel();
            await w(1200); return { n: ts.length, dup: ts.length - new Set(ts).size, far, gone, subs: OlyPerf.stats().subs }; }""")
        check("b. frame(): a re-armed one-shot runs once per frame (never twice in one frame), waits while its element is off screen, cancel() works",
              r["n"] >= 15 and r["dup"] == 0 and r["far"] == 0 and r["gone"] == 0, r)
        r = pg.evaluate("""() => { const a = OlyPerf.gl(document.getElementById('c1')), b = OlyPerf.gl(document.getElementById('c2'));
            const c = OlyPerf.gl(document.getElementById('c3')); const again = OlyPerf.gl(document.getElementById('c1')) === a;
            const n = OlyPerf.glCount(); a.getExtension('WEBGL_lose_context').loseContext();
            const d = OlyPerf.gl(document.getElementById('c3'));
            return { a: !!a, b: !!b, c: c === null, again, n, d: !!d }; }""")
        check("b. gl(): 2 contexts ok, the 3rd refused (null), its own canvas again ok; after one is lost the 3rd gets one",
              r["a"] and r["b"] and r["c"] and r["again"] and r["n"] == 2 and r["d"], r)
        ctx.close()

        ctx, pg = ctx_page(motion="reduce")
        r = pg.evaluate("async () => { let n = 0; OlyPerf.raf(() => { n++; }); let k = 0; OlyPerf.raf(() => { k++; }, { always: true });"
                        " await new Promise((r) => setTimeout(r, 500)); return { tier: OlyPerf.tier, why: OlyPerf.why, n, k, dpr: OlyPerf.dpr(),"
                        " cls: document.documentElement.className, bf: getComputedStyle(document.querySelector('.bf')).backdropFilter }; }")
        check("b. prefers-reduced-motion -> off (html.oly-off, dpr 1): raf fns do not run, { always } ones do; off strips the frosted glass",
              r["tier"] == "off" and r["why"] == "reduced-motion" and r["n"] == 0 and r["k"] > 5 and r["dpr"] == 1 and "oly-off" in r["cls"] and r["bf"] == "none", r)
        ctx.close()

        ctx, pg = ctx_page(init="Object.defineProperty(Navigator.prototype,'deviceMemory',{get:()=>4,configurable:true});")
        document_html = "document.documentElement.setAttribute('data-x', '')"
        r = pg.evaluate("() => { %s; return { tier: OlyPerf.tier, why: OlyPerf.why, bf: getComputedStyle(document.querySelector('.bf')).backdropFilter, "
                        "bf2: getComputedStyle(document.querySelector('.bf2'), '::before').backdropFilter, "
                        "coin: getComputedStyle(document.querySelector('.b3d-spin')).animationName, "
                        "uni: /\\*/.test((document.getElementById('olyPerfCss') || {}).textContent || '') }; }" % document_html)
        check("b. deviceMemory 4 GB -> lite (why memory); p4: lite KEEPS the page's frosted glass (::before + html[...] too), no universal * rule; btn3d's coin rests",
              r["tier"] == "lite" and r["why"] == "memory" and r["bf"] == "blur(9px)" and r["bf2"] == "blur(5px)" and not r["uni"] and r["coin"] == "none", r)
        ctx.close()
        ctx, pg = ctx_page(q="?oly-tier=lite")
        check("b. ?oly-tier=lite forces lite", pg.evaluate("OlyPerf.tier") == "lite")
        ctx.close()
        # p4: a display that hands out frames every N ms (a frame cap, or a GPU that can only manage N): headless Chromium's rAF stamps are
        # vsync-quantised, so busy work does not give steady intervals; a timer rAF (installed before perf.js) does, like a capped iPhone
        CAP = "window.requestAnimationFrame = function (f) { return setTimeout(function () { f(performance.now()); }, %d); };"
        ctx, pg = ctx_page(init=CAP % 45)
        r = pg.evaluate("""async () => { const stop = OlyPerf.raf(() => {});
            const t0 = performance.now(); while (OlyPerf.tier === 'full' && performance.now() - t0 < 7000) await new Promise((r) => setTimeout(r, 200));
            stop(); return { tier: OlyPerf.tier, why: OlyPerf.why }; }""")
        check("b. p4: a steady ~22 fps page (median 45 ms > 40) -> lite (why fps)", r["tier"] == "lite" and r["why"] == "fps", r)
        ctx.close()
        # a crawling page (frames 400 ms apart, e.g. a WebGL world on a weak phone) is slow, not paused: lite too
        ctx, pg = ctx_page()
        r = pg.evaluate("""async () => { const stop = OlyPerf.raf(() => { const t = performance.now(); while (performance.now() - t < 400) {} });
            const t0 = performance.now(); while (OlyPerf.tier === 'full' && performance.now() - t0 < 9000) await new Promise((r) => setTimeout(r, 200));
            stop(); return { tier: OlyPerf.tier, why: OlyPerf.why }; }""")
        check("b. a crawling page (400 ms frames) -> lite too (frames up to 1 s apart count)", r["tier"] == "lite" and r["why"] == "fps", r)
        ctx.close()
        # p4 (day-1215-meter): a steady ~30 fps (Low Power Mode / Limit Frame Rate: median ~33 ms, no long frames) is NOT slow.
        ctx, pg = ctx_page(init=CAP % 33)
        r = pg.evaluate("""async () => { const stop = OlyPerf.raf(() => {});
            await new Promise((r) => setTimeout(r, 6500)); const s = OlyPerf.stats(); stop(); return { tier: OlyPerf.tier, s }; }""")
        check("b. p4: a steady ~30 fps (median ~33 ms, few long frames) stays FULL; stats() has median / long / capped / dpr for the meter",
              r["tier"] == "full" and 30 <= r["s"]["median"] <= 40 and r["s"]["long"] < 0.15 and r["s"]["drops"] == 0 and r["s"]["dpr"] == 2
              and all(k in r["s"] for k in ("capped", "locked")), r)
        if r["s"]["long"] < 0.05 and r["s"]["median"] <= 37:
            check("b. p4: stats().capped labels the steady ~30 as 'lpm-30' (Low Power Mode / Limit Frame Rate)", r["s"]["capped"] == "lpm-30", r)
        ctx.close()
        # lead 12-15 (jvclean): ONE isolated stall (a first-composite ~900 ms frame among 60 fps frames) is a stall, not slowness
        STALL = ("window.__n = 0; window.requestAnimationFrame = function (f) { var g = ++window.__n === 150 ? 900 : 16;"
                 " return setTimeout(function () { f(performance.now()); }, g); };")
        ctx, pg = ctx_page(init=STALL)
        r = pg.evaluate("""async () => { const stop = OlyPerf.raf(() => {});
            await new Promise((r) => setTimeout(r, 9000)); const s = OlyPerf.stats(); stop(); return { tier: OlyPerf.tier, n: window.__n, s }; }""")
        check("b. p4: one isolated 900 ms frame among 60 fps frames does NOT drop the tier (stays full, drops 0)",
              r["tier"] == "full" and r["s"]["drops"] == 0 and r["n"] > 200, r)
        ctx.close()
        # real jank: a 70 ms freeze every 4th frame (25% long frames) at an otherwise fine median -> lite
        ctx, pg = ctx_page()
        r = pg.evaluate("""async () => { let k = 0; const stop = OlyPerf.raf(() => { if (k++ % 4) return; const t = performance.now(); while (performance.now() - t < 70) {} });
            const t0 = performance.now(); while (OlyPerf.tier === 'full' && performance.now() - t0 < 8000) await new Promise((r) => setTimeout(r, 200));
            const s = OlyPerf.stats(); stop(); return { tier: OlyPerf.tier, why: OlyPerf.why, s }; }""")
        check("b. p4: real jank (a 70 ms freeze every 4th frame, median fine) -> lite (why fps)", r["tier"] == "lite" and r["why"] == "fps", r)
        ctx.close()
        test_meter(br, base)
        br.close()
    srv.shutdown()


LINE = re.compile(r"^Olympus meter \| page /[mn]\.html \| \d+ fps typical \| worst \d+ ms \| [\d.]+% over 50 ms \| [^|]+ \| tier [^|]+ \| pixel ratio [^|]+ of [\d.]+ "
                  r"\| GPU [^|]+ \| [^|]+ \| [^|]+ \| (app|tab) \| screen \d+x\d+ view \d+x\d+ \| reduced motion (on|off) \| \d{4}-\d\d-\d\dT\d\d:\d\dZ$")


def test_meter(br, base):
    """the phone meter: off by default (no loop, no DOM), ?meter=1 on + remembered, ?meter=0 off, Copy line, two-finger hold, close, no 3rd GL context"""
    ctx = br.new_context(viewport={"width": 390, "height": 664}, device_scale_factor=3, is_mobile=True, has_touch=True)
    ctx.add_init_script("Object.defineProperty(Navigator.prototype,'deviceMemory',{get:()=>8,configurable:true});"
                        "Object.defineProperty(Navigator.prototype,'hardwareConcurrency',{get:()=>8,configurable:true});")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base + "/m.html")
    pg.wait_for_function("!!window.OlyMeter && !!window.OlyPerf")
    pg.wait_for_timeout(600)
    r = pg.evaluate("() => ({ box: !!document.getElementById('olyMeter'), css: !!document.getElementById('olyMeterCss'), subs: OlyPerf.stats().subs, ls: localStorage.getItem('oly.meter'), ui: !!window.OlyMeterUI })")
    check("m. meter off by default: no box, no style, no frame loop, the UI file not even loaded (costs nothing)", not r["box"] and not r["css"] and r["subs"] == 0 and r["ls"] is None and not r["ui"], r)
    pg.goto(base + "/m.html?meter=1")
    pg.wait_for_function("!!document.getElementById('olyMeter')")
    pg.wait_for_timeout(1800)
    r = pg.evaluate("() => ({ t: document.querySelector('#olyMeter .om-t').textContent, ls: localStorage.getItem('oly.meter'), subs: OlyPerf.stats().subs, n: document.querySelectorAll('#olyMeter').length })")
    check("m. ?meter=1: the box shows fps / worst / over 50 ms / tier / pixel ratio / GPU / screen / reduced motion, remembered in localStorage, ONE box, rides OlyPerf's loop",
          r["ls"] == "1" and r["n"] == 1 and r["subs"] == 1 and all(k in r["t"] for k in ("fps typical", "worst", "over 50 ms", "tier full", "pixel ratio 2 of 3", "GPU ", "screen ", "reduced motion off")), r)
    pg.click("#olyMeter .om-c")
    pg.wait_for_timeout(300)
    r = pg.evaluate("() => ({ last: window.__olyMeterLast || '', line: OlyMeter.line(), btn: document.querySelector('#olyMeter .om-c').textContent })")
    check("m. Copy: ONE line (page + every number), the documented format", LINE.match(r["last"]) and "\n" not in r["last"] and LINE.match(r["line"]), r)
    pg.goto(base + "/n.html")                                    # another tab / page, no query, no perf.js: still on
    pg.wait_for_function("!!document.getElementById('olyMeter')")
    pg.wait_for_timeout(1500)
    r = pg.evaluate("() => ({ line: OlyMeter.line(), gl: (OlyMeter.read().gpu || '') })")
    check("m. remembered: the next page (no ?meter, no perf.js) opens it too; tier 'none on this page', pixel ratio n/a",
          LINE.match(r["line"]) and "tier none on this page" in r["line"] and "pixel ratio n/a of 3" in r["line"] and r["gl"], r)
    pg.click("#olyMeter .om-x")
    r = pg.evaluate("() => ({ box: !!document.getElementById('olyMeter'), ls: localStorage.getItem('oly.meter') })")
    check("m. the close button turns it off (box gone, not remembered)", not r["box"] and r["ls"] is None, r)
    cdp = ctx.new_cdp_session(pg)

    def touch(kind, pts):
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
    two = [(200, 300), (260, 360)]
    touch("touchStart", two); pg.wait_for_timeout(600); touch("touchEnd", [])
    pg.wait_for_timeout(1300)
    short = pg.evaluate("!!document.getElementById('olyMeter')")
    touch("touchStart", [(60, 60)]); pg.wait_for_timeout(1800); touch("touchEnd", [])
    one = pg.evaluate("!!document.getElementById('olyMeter')")
    touch("touchStart", two); touch("touchMove", [(200, 300), (300, 420)]); pg.wait_for_timeout(1800); touch("touchEnd", [])
    moved = pg.evaluate("!!document.getElementById('olyMeter')")
    clicks0 = pg.evaluate("window.__clicked || 0")
    touch("touchStart", [(40, 40), (90, 90)]); pg.wait_for_timeout(1800); touch("touchEnd", [])
    pg.wait_for_timeout(300)
    r = pg.evaluate("() => ({ box: !!document.getElementById('olyMeter'), ls: localStorage.getItem('oly.meter'), clicks: window.__clicked || 0 })")
    check("m. two fingers held still 1.5 s toggle it on (even over a button, which is NOT clicked); a short hold, one finger or a moving pinch do nothing",
          not short and not one and not moved and r["box"] and r["ls"] == "1" and r["clicks"] == clicks0, (short, one, moved, r))
    touch("touchStart", two); pg.wait_for_timeout(1800); touch("touchEnd", [])
    r = pg.evaluate("() => ({ box: !!document.getElementById('olyMeter'), ls: localStorage.getItem('oly.meter') })")
    check("m. the same hold again turns it off", not r["box"] and r["ls"] is None, r)
    pg.goto(base + "/m.html?meter=1"); pg.wait_for_function("!!document.getElementById('olyMeter')")
    pg.goto(base + "/m.html?meter=0"); pg.wait_for_function("!!window.OlyMeter")
    pg.wait_for_timeout(300)
    r = pg.evaluate("() => ({ box: !!document.getElementById('olyMeter'), ls: localStorage.getItem('oly.meter') })")
    check("m. ?meter=0 turns it off and forgets it", not r["box"] and r["ls"] is None, r)
    # GPU name: never a 3rd WebGL context. Two live (via OlyPerf.gl), no cached name: the meter reads a live one's renderer, makes none
    pg.goto(base + "/m.html")
    pg.wait_for_function("!!window.OlyMeter && !!window.OlyPerf")
    r = pg.evaluate("""async () => { localStorage.removeItem('oly.meter.gpu'); const a = document.createElement('canvas'), b = document.createElement('canvas');
        document.body.append(a, b); OlyPerf.gl(a); OlyPerf.gl(b); let made = 0; const ce = document.createElement.bind(document);
        document.createElement = function (t) { if (String(t).toLowerCase() === 'canvas') made++; return ce(t); };
        OlyMeter.on(); const t0 = performance.now(); while (!window.OlyMeterUI && performance.now() - t0 < 5000) await new Promise((r) => setTimeout(r, 50));
        const g = OlyMeter.read().gpu; OlyMeter.off(); document.createElement = ce;
        return { g, made, n: OlyPerf.glCount() }; }""")
    check("m. GPU name from a live context (WEBGL_debug_renderer_info), no probe canvas when 2 contexts live (never a 3rd)", r["made"] == 0 and r["n"] == 2 and r["g"] not in ("", "n/a"), r)
    check("m. no page error from the meter", not errs, errs[:3])
    ctx.close()


def test_budget():
    """c. no measured page runs rAF while hidden: the last perf_lag sweep (json) + a live run of LIVE (tools/perf_lag.py, iPhone 13, CPU x4)"""
    p = next((x for x in LAST if os.path.isfile(x)), None)
    if p:
        rows = json.load(open(p, encoding="utf-8"))
        rows = rows.get("rows", rows) if isinstance(rows, dict) else rows
        # a LOOP while hidden is the fault; btn3d's one-off 40-frame probe (2.5 s after load) can land in the hidden window and is not a loop
        probe = lambda r: [s for s, _ in (r.get("loops") or {}).get("hidden", [])] == ["olympus/btn3d.js:46"] and (r.get("raf_hidden") or 0) <= 16
        bad = [(r.get("page"), r.get("raf_hidden")) for r in rows if (r.get("raf_hidden") or 0) > 2 and not probe(r)]
        check(f"c. the last sweep ({os.path.relpath(p, ROOT)}): no page runs a rAF loop while hidden", not bad and len(rows) >= 10, bad or len(rows))
    else:
        print("[SKIP] c. no perf_lag sweep json (python -X utf8 tools/perf_lag.py --json scratch/perf_lag_after.json)")
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import perf_lag as L  # noqa: E402
    import phone_budget as PB  # noqa: E402
    from playwright.sync_api import sync_playwright
    srv, base = PB.serve(WEB)
    try:
        with sync_playwright() as pw:
            br = PB.launch(pw)
            for page in LIVE:
                r = L.measure(br, base, page, 4)
                check(f"c. live: {page} runs no rAF loop while hidden and has no page error", not r.get("error") and (r.get("raf_hidden") or 0) <= 2
                      and not r.get("errors"), {k: r.get(k) for k in ("error", "raf_hidden", "errors", "loops")})
            br.close()
    finally:
        srv.shutdown()


def main(argv):
    test_static()
    if "--static" not in argv:
        test_budget()
        test_browser()
    n_fail = RES.count(False)
    print(f"\n{len(RES) - n_fail}/{len(RES)} passed")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
