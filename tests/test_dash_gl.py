"""DASH v6 gl lane (dash-gl 2026-12-03): the ONE shared 3D engine nq/x-gl.js + x-gl.css and its lab nq/lab-gl.html.

a. static: ES5-safe (no let/const/arrow/class/template strings; one dynamic import() inside new Function), textContent only, three.js from the
   vendored ../jarvis/three.module.min.js (no CDN), size <= 120 KB, the API names lanes use
b. lab (390, ?gl=high): exactly 1 WebGL context with 5 views mounted; views off screen do not render, they start when scrolled to; the ambient
   draws; still views stop after their tween; context lost -> restored -> drawing again; 0 page errors
c. WebGL disabled: quality 'off', every view shows its poster (the lane's own or the default glow), the CSS background shows, 0 page errors
d. prefers-reduced-motion: 'off' (posters), three.js never downloaded
Run: python -X utf8 -m tests.test_dash_gl          (--no-browser skips b-d)
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RES: list[bool] = []
ARGS = ["--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]
COUNT = """(() => { const seen = new Set(); window.__glctx = () => seen.size; const o = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (k, a) { const c = o.call(this, k, a); if (c && /webgl/i.test(k)) seen.add(this); return c; }; })();"""
NOGL = """(() => { const o = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (k, a) { return /webgl/i.test(k) ? null : o.call(this, k, a); }; })();"""


def check(name: str, ok, detail=None) -> None:
    RES.append(bool(ok))
    print(("[ok] " if ok else "[FAIL] ") + name + ("" if ok or detail is None else f"  -> {str(detail)[:600]}"))


def read(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def static() -> None:
    js, css, lab = read(os.path.join(NQ, "x-gl.js")), read(os.path.join(NQ, "x-gl.css")), read(os.path.join(NQ, "lab-gl.html"))
    code = re.sub(r"'(?:[^'\\\n]|\\.)*'", "''", re.sub(r"/\*.*?\*/", "", js, flags=re.S))
    check("a. x-gl.js ES5-safe: no let / const / arrow / class / template string",
          not re.search(r"\b(let|const|class)\s|=>|`", code), re.findall(r"\b(?:let|const|class)\s|=>|`", code)[:5])
    check("a. one dynamic import() and only inside new Function (Safari 16 / old parsers)", re.sub(r"/\*.*?\*/", "", js, flags=re.S).count("import(") == 1 and "new Function('u', 'return import(u)')" in js)
    check("a. textContent only (no innerHTML / outerHTML / insertAdjacentHTML / document.write)",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js + lab))
    check("a. three.js is the vendored copy (../jarvis/three.module.min.js), no CDN", "../jarvis/three.module.min.js" in js
          and not re.search(r"https?://", code) and os.path.exists(os.path.join(WEB, "jarvis", "three.module.min.js")))
    check("a. x-gl.js <= 120 KB, x-gl.css <= 8 KB", len(js.encode()) <= 120_000 and len(css.encode()) <= 8_000, (len(js), len(css)))
    check("a. the API: ready, view, ambient.setPrice / setPrices, h.glowMat / glowSprite / textSprite / ringGauge / burst / ribbon, stats",
          all(k in js for k in ("ready: ready", "view: view", "ambient: ambient", "setPrice:", "setPrices:", "glowMat: glowMat", "glowSprite: glowSprite",
                                "textSprite: textSprite", "ringGauge: ringGauge", "burst: burst", "ribbon: ribbon", "stats: function")))
    check("a. DPR capped at 2; context loss handled; views watched (IntersectionObserver) and the hidden tab stops the loop",
          "Math.min(dp, 2)" in js and "webglcontextlost" in js and "webglcontextrestored" in js and "IntersectionObserver" in js and "visibilitychange" in js)
    check("a. palette only: violet / gold / mint / red, no cyan", "#9d59ee" in js and "#f1c14b" in js and "#77db89" in js
          and not re.search(r"cyan|#0ff\b|#00ffff|#22d3ee", js + css, re.I))
    check("a. the lab says DEMO", lab.count("DEMO") >= 4)


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):  # quiet
            pass
    h = functools.partial(Q, directory=WEB)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def browser() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print(f"SKIP b-d. browser part: {e.__class__.__name__}")
        return
    s = serve()
    url = f"http://127.0.0.1:{s.server_address[1]}/nq/lab-gl.html"
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(args=ARGS)
        except Exception:  # noqa: BLE001  (pip playwright newer than the pre-installed browser)
            b = pw.chromium.launch(args=ARGS, executable_path=next(os.path.join(r, f) for r, _, fs in os.walk("/opt/pw-browsers") for f in fs if f in ("chrome", "headless_shell")))
        # b. live
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        ctx.add_init_script(COUNT)
        p = ctx.new_page()
        errs: list[str] = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.add_init_script("window.__glev = []; ['nqx-gl-ready', 'nqx-gl-live'].forEach(n => addEventListener(n, () => window.__glev.push(n)));")
        p.goto(url + "?gl=high")
        p.wait_for_function("NQX.gl.stats().live && NQX.gl.stats().frames > 5", timeout=20000)
        check("b. events: 'nqx-gl-ready' (API there) then 'nqx-gl-live' (3D up); stats().forced = the ?gl= value",
              p.evaluate("window.__glev") == ["nqx-gl-ready", "nqx-gl-live"] and p.evaluate("NQX.gl.stats().forced") == "high", p.evaluate("window.__glev"))
        p.click("#more")
        p.wait_for_timeout(1200)
        st = p.evaluate("NQX.gl.stats()")
        check("b. 5 views mounted on ONE WebGL context (the page's only one)", st["views"] >= 5 and p.evaluate("window.__glctx()") == 1,
              (st, p.evaluate("window.__glctx()")))
        check("b. the ambient draws, quality high, DPR <= 2", st["ambient"] and st["quality"] == "high" and st["dpr"] <= 2, st)
        far0 = p.evaluate("document.getElementById('vFar').__nqgl.frames")
        check("b. the view below the fold has not rendered", far0 == 0 and "vFar" not in st["rendering"], (far0, st["rendering"]))
        check("b. on-screen views render; each has its 2D copy canvas", "vCore" in st["rendering"]
              and p.evaluate("document.querySelectorAll('.nqgl-view .nqgl-cv').length") >= 5, st)
        p.evaluate("document.getElementById('vRing').scrollIntoView({block: 'center'})")
        p.wait_for_function("document.getElementById('vRing').__nqgl.frames > 0", timeout=15000)
        p.wait_for_timeout(1500)
        ring_a = p.evaluate("document.getElementById('vRing').__nqgl.frames")
        p.wait_for_timeout(800)
        ring_b = p.evaluate("document.getElementById('vRing').__nqgl.frames")
        check("b. a still view (the ring) stops once its tween is done", ring_a > 0 and ring_b == ring_a, (ring_a, ring_b))
        p.evaluate("document.getElementById('vFar').scrollIntoView()")
        p.wait_for_timeout(1000)
        st2 = p.evaluate("NQX.gl.stats()")
        far1 = p.evaluate("document.getElementById('vFar').__nqgl.frames")
        orb_a = p.evaluate("document.getElementById('vOrb').__nqgl.frames")
        p.wait_for_timeout(500)
        orb_b = p.evaluate("document.getElementById('vOrb').__nqgl.frames")
        check("b. scrolled to: the far view renders, the ones now off screen stop", far1 > 0 and "vFar" in st2["rendering"] and orb_a == orb_b,
              (far1, st2["rendering"], orb_a, orb_b))
        mem0 = p.evaluate("NQX.gl.stats().mem")
        p.evaluate("""(async () => { const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;width:200px;height:160px';
          document.body.appendChild(host);
          for (let i = 0; i < 40; i++) { const v = NQX.gl.view(host, c => { const g = new c.THREE.Mesh(new c.THREE.TorusKnotGeometry(0.6, 0.2, 64, 8), c.h.glowMat('gold'));
              c.scene.add(g, c.h.textSprite('$' + i), c.h.ringGauge({ value: 0.5 }), c.h.ribbon([[0, 0, 0], [1, 1, 0], [2, 0, 0]])); c.h.burst(c.scene, {});
              return { update: () => { g.rotation.y += 0.1; } }; });
            await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); v.remove(); }
          host.remove(); })()""")
        p.wait_for_timeout(300)
        mem1 = p.evaluate("NQX.gl.stats().mem")
        print("   mem", mem0, mem1); check("b. 40 views mounted + removed: GPU geometries / textures back to where they were (no leak), views count back",
              mem1["geometries"] <= mem0["geometries"] and mem1["textures"] <= mem0["textures"] + 1 and p.evaluate("NQX.gl.stats().views") == st2["views"], (mem0, mem1))
        p.evaluate("""(() => { const g = document.querySelector('.nqgl-canvas').getContext('webgl2'); window.__lc = g.getExtension('WEBGL_lose_context'); window.__lc.loseContext(); })()""")
        p.wait_for_function("NQX.gl.stats().lost", timeout=5000)
        p.evaluate("window.__lc.restoreContext()")
        p.wait_for_function("!NQX.gl.stats().lost", timeout=5000)
        f_a = p.evaluate("document.getElementById('vFar').__nqgl.frames")
        p.wait_for_timeout(700)
        f_b = p.evaluate("document.getElementById('vFar').__nqgl.frames")
        check("b. context lost -> restored -> the view draws again, still 1 context", f_b > f_a and p.evaluate("window.__glctx()") == 1, (f_a, f_b))
        p.evaluate("window.dispatchEvent(new CustomEvent('nqx:motion', {detail: {low: true}}))")
        p.wait_for_timeout(200)
        low = p.evaluate("[NQX.gl.quality, document.querySelectorAll('.nqgl-view.nqgl-poster').length, document.querySelectorAll('.nqgl-view').length]")
        p.evaluate("window.dispatchEvent(new CustomEvent('nqx:motion', {detail: {low: false}}))")
        p.wait_for_function("NQX.gl.quality === 'high' && document.querySelectorAll('.nqgl-view.nqgl-poster').length === 0", timeout=8000)
        check("b. the page's motion switch ('nqx:motion' low) -> posters; back -> 3D again", low[0] == "off" and low[1] == low[2] > 0, low)
        check("b. 0 page errors", not errs, errs)
        ctx.close()
        # b7. v7: station flight, world content, FX material views, no console errors (shader compile errors land there)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        p = ctx.new_page()
        errs, cerr = [], []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: cerr.append(m.text) if m.type == "error" else None)
        p.add_init_script("window.__st = []; addEventListener('nqx-gl-station', e => window.__st.push(e.detail.name));")
        p.goto(url + "?gl=high")
        p.wait_for_function("NQX.gl.world.ready && document.getElementById('vCore').__nqgl.frames > 2", timeout=25000)
        fl = p.evaluate("""(async () => { const pr = NQX.gl.station('accounts', {ms: 400}); await new Promise(r => setTimeout(r, 120));
          const mid = NQX.gl.stats().flying; const name = await pr; return [mid, name, NQX.gl.stats().flying, NQX.gl.world.current, window.__st]; })()""")
        check("b7. NQX.gl.station('accounts'): flies (flying mid-way), resolves with the name, event fired, current station set",
              fl[0] is True and fl[1] == "accounts" and fl[2] is False and fl[3] == "accounts" and fl[4] == ["accounts"], fl)
        wc = p.evaluate("""(async () => { const m0 = NQX.gl.stats().mem, w0 = NQX.gl.stats().world; const hnd = NQX.gl.world.add(c => { const t = c.h.fiber([[0,0,-10],[5,2,-12],[10,0,-14]], {}); c.scene.add(t);
            return { update: () => {} }; }); await new Promise(r => setTimeout(r, 600)); const n1 = NQX.gl.stats().world; hnd.remove();
            await new Promise(r => setTimeout(r, 300)); return [n1 - w0, NQX.gl.stats().world - w0, m0.geometries, NQX.gl.stats().mem.geometries]; })()""")
        check("b7. NQX.gl.world.add() mounts world content; remove() takes it out and frees its geometry", wc[0] == 1 and wc[1] == 0 and wc[3] <= wc[2] + 1, wc)
        p.evaluate("document.getElementById('vFiber').scrollIntoView({block: 'center'})")
        p.wait_for_function("document.getElementById('vFiber').__nqgl.frames > 1", timeout=15000)
        p.evaluate("document.getElementById('vHolo').scrollIntoView({block: 'center'})")
        p.wait_for_function("document.getElementById('vHolo').__nqgl.frames > 1", timeout=15000)
        vis = p.evaluate("""(async () => { const el = document.createElement('div'); el.style.cssText = 'position:fixed;left:0;top:0;width:200px;height:150px'; document.body.appendChild(el);
          let mesh, child; const h = NQX.gl.view(el, c => { mesh = new c.THREE.Mesh(new c.THREE.BoxGeometry(1, 1, 1), new c.THREE.MeshBasicMaterial({ color: 0x9d59ee }));
            child = new c.THREE.LineSegments(new c.THREE.EdgesGeometry(mesh.geometry), new c.THREE.LineBasicMaterial({ color: 0xf1c14b })); mesh.add(child);
            const sp = c.h.glowSprite('gold', 0.5); mesh.add(sp); c.scene.add(mesh); return {}; });
          for (let i = 0; i < 80 && !(el.__nqgl && el.__nqgl.frames > 0); i++) await new Promise(r => setTimeout(r, 100));
          const out = [el.__nqgl.frames, mesh.visible, child.visible]; h.remove(); el.remove(); return out; })()""")
        check("b7. warm-up leaves a mesh with renderable children visible (cockpit's bug)", vis[0] > 0 and vis[1] is True and vis[2] is True, vis)
        # v8: particles, world emitter, spline flight, tilt, tier
        p.evaluate("document.getElementById('vParts').scrollIntoView({block: 'center'})")
        p.wait_for_function("document.getElementById('vParts').__nqgl.frames > 1", timeout=15000)
        pb = p.evaluate("""(async () => { const f0 = document.getElementById('vParts').__nqgl.frames; document.getElementById('pMoney').click(); document.getElementById('pOrders').click();
          document.getElementById('pWorld').click(); await new Promise(r => setTimeout(r, 700)); return [document.getElementById('vParts').__nqgl.frames - f0, NQX.gl.tier]; })()""")
        check("v8. GPU emitters: money / orders bursts + a world emitter burst draw; tier named", pb[0] > 0 and pb[1] in ("high", "mid", "low"), pb)
        sp = p.evaluate("""(async () => { NQX.gl.tilt.enabled = false; await NQX.gl.station('command', {ms: 0}); const ys = []; const pr = NQX.gl.station('system', {ms: 600});
          for (let i = 0; i < 12; i++) { await new Promise(r => setTimeout(r, 45)); ys.push(NQX.gl.stats().flying); } await pr;
          return ys.filter(Boolean).length; })()""")
        check("v8. station flight to a far station runs as a spline flight (flying through the trip)", sp >= 6, sp)
        tl = p.evaluate("""(async () => { NQX.gl.tilt.enabled = true; NQX.gl.tilt.set(0.8, -0.5); await new Promise(r => setTimeout(r, 1200));
          const cs = getComputedStyle(document.documentElement); return [+cs.getPropertyValue('--nqgl-tx'), +cs.getPropertyValue('--nqgl-ty'), NQX.gl.tilt.x]; })()""")
        check("v8. tilt: values ease toward the target, html gets --nqgl-tx / --nqgl-ty", tl[0] > 0.3 and tl[1] < -0.2 and tl[2] > 0.3, tl)
        check("b7. plasma core, fiber and holo views (with post-FX) all draw; 0 page errors, 0 console errors",
              not errs and not cerr, (errs, cerr[:3]))
        ctx.close()
        # b2. both draw modes, forced: blit (2D copy in the DOM) and direct (scissor into the shared canvas, host card lets it through)
        for mode in ("blit", "direct"):
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            ctx.add_init_script(COUNT)
            p = ctx.new_page()
            errs = []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto(url + "?gl=high&glmode=" + mode)
            p.evaluate("document.getElementById('vOrb').scrollIntoView({block: 'center'})")
            p.wait_for_function("NQX.gl.stats().frames > 8 && document.getElementById('vOrb').__nqgl.frames > 0", timeout=8000)
            st = p.evaluate("NQX.gl.stats()")
            orb = p.evaluate("(() => { const v = document.getElementById('vOrb').__nqgl; return [v.frames, v.cur, v.el.classList.contains('nqgl-direct'), v.host.classList.contains('nqgl-hole'), v.handle.mode, v.handle.draw]; })()")
            want = [True, mode, mode == "direct", mode == "direct", "3d", mode]
            check(f"b2. glmode={mode}: the orb draws in {mode} mode (host card hole only in direct), 1 context, 0 errors",
                  [orb[0] > 0] + orb[1:] == want and p.evaluate("window.__glctx()") == 1 and not errs, (orb, st, errs))
            ctx.close()
        # b3. a page that forgot x-gl.css + a view mounted while its panel is hidden (frame tabs) starts drawing when shown
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.route("**/x-gl.css*", lambda r: r.fulfill(status=404, body=""))
        p = ctx.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(url + "?gl=high")
        p.wait_for_function("NQX.gl.stats().frames > 3", timeout=20000)
        lay = p.evaluate("""[getComputedStyle(document.querySelector('.nqgl-canvas')).position, document.querySelector('main').getBoundingClientRect().top,
          getComputedStyle(document.querySelector('#vRing .nqgl-cv')).position, getComputedStyle(document.body).backgroundColor]""")
        check("b3. no x-gl.css: the canvas is still fixed behind (page not shoved), view canvases absolute, body transparent",
              lay[0] == "fixed" and lay[1] < 5 and lay[2] == "absolute" and lay[3] in ("rgba(0, 0, 0, 0)", "transparent"), lay)
        p.evaluate("""(() => { const pan = document.createElement('div'); pan.id = 'pan'; pan.hidden = true; pan.style.cssText = 'position:fixed;left:0;top:200px;width:390px';
          const el = document.createElement('div'); el.id = 'vHid'; el.style.height = '200px'; pan.appendChild(el); document.body.appendChild(pan);
          NQX.gl.view(el, c => { const m = new c.THREE.Mesh(new c.THREE.IcosahedronGeometry(1, 2), c.h.glowMat('mint')); c.scene.add(m); return { update: dt => { m.rotation.y += dt; } }; }); })()""")
        p.wait_for_timeout(800)
        h0 = p.evaluate("document.getElementById('vHid').__nqgl.frames")
        p.evaluate("document.getElementById('pan').hidden = false")
        p.wait_for_timeout(1200)
        h1 = p.evaluate("document.getElementById('vHid').__nqgl.frames")
        check("b3. a view mounted in a hidden panel draws nothing, then draws once the panel is shown", h0 == 0 and h1 > 0, (h0, h1))
        p.evaluate("document.getElementById('vRing').scrollIntoView({block: 'center'})")
        p.wait_for_function("document.getElementById('vRing').__nqgl.frames > 0", timeout=15000)
        dr = p.evaluate("[document.getElementById('vHid').classList.contains('nqgl-drawn'), document.getElementById('vRing').classList.contains('nqgl-drawn')]")
        check("b3. a view that drew gets .nqgl-drawn (lanes keep their poster until then)", all(dr), dr)
        p.evaluate("""(() => { const card = document.createElement('section'); card.id = 'autoCard'; card.style.cssText = 'position:fixed;left:0;top:300px;width:300px;border-radius:20px;background:rgba(22,19,30,.8)';
          const el = document.createElement('div'); el.style.height = '150px'; card.appendChild(el); document.body.appendChild(card);
          NQX.gl.view(el, c => { c.scene.add(c.h.glowSprite('gold', 1)); return { update: () => {} }; }, { mode: 'direct' }); })()""")
        p.wait_for_timeout(800)
        check("b3. direct view without opts.host: its painted card is found and let through (.nqgl-hole)", p.evaluate("document.getElementById('autoCard').classList.contains('nqgl-hole')"))
        check("b3. 0 page errors", not errs, errs)
        ctx.close()
        # b5. scrolling redraws no blit view (their 2D copies scroll with the page); an ambient-only page loads three.js >= 3 s after load
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        p = ctx.new_page()
        p.goto(url + "?gl=high&glmode=blit")
        p.evaluate("document.getElementById('vRibbon').scrollIntoView({block: 'center'})")
        p.wait_for_function("NQX.gl.stats().frames > 8 && document.getElementById('vRibbon').__nqgl.frames > 3", timeout=20000)
        p.evaluate("window.scrollBy(0, 4)")
        p.wait_for_timeout(100)
        r0 = p.evaluate("document.getElementById('vRibbon').__nqgl.frames")
        p.evaluate("new Promise(r => { let i = 0; const t = setInterval(() => { scrollBy(0, (i % 2) ? 2 : -2); if (++i > 20) { clearInterval(t); r(); } }, 50); })")
        r1 = p.evaluate("document.getElementById('vRibbon').__nqgl.frames")
        p.wait_for_timeout(600)
        r2 = p.evaluate("document.getElementById('vRibbon').__nqgl.frames")
        check("b5. while the page scrolls, an animated blit view is not redrawn; it resumes after", r1 - r0 <= 2 and r2 > r1, (r0, r1, r2))
        ctx.close()
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.route("**/_ambient_only.html*", lambda r: r.fulfill(status=200, content_type="text/html",
                  body='<!doctype html><html><head><link rel="stylesheet" href="x-gl.css?v=1"></head><body><h1>x</h1><script src="x-gl.js?v=1"></script></body></html>'))
        p = ctx.new_page()
        t3: list[float] = []
        p.on("request", lambda r: t3.append(time.monotonic()) if "three.module" in r.url else None)
        p.goto(url.replace("lab-gl.html", "_ambient_only.html") + "?gl=high", wait_until="load")
        tl = time.monotonic()
        p.wait_for_function("NQX.gl.stats().frames > 0", timeout=20000)
        check("b5. ambient-only page: three.js requested >= 3 s after load (off the first screen), then the ambient draws", bool(t3) and t3[0] - tl >= 2.8, [round(x - tl, 2) for x in t3])
        ctx.close()
        # b6. layout stability: no shift while the 3D / posters / status arrive (budget CLS < 0.05)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("window.__cls = 0; new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) window.__cls += e.value; })).observe({type: 'layout-shift', buffered: true});")
        p = ctx.new_page()
        p.goto(url + "?gl=high")
        p.wait_for_timeout(3500)
        cls = p.evaluate("window.__cls")
        check("b6. lab at 390: CLS < 0.05 while the 3D, posters and status chips arrive", cls < 0.05, cls)
        ctx.close()
        # b8. phones: at DPR 2 (the iPhone cap) and DPR 3 + isMobile + hasTouch, an on-screen view counts as visible and draws
        for name, opt in (("DPR 2", {"device_scale_factor": 2}), ("iPhone-like (DPR 3, mobile, touch)", {"device_scale_factor": 3, "is_mobile": True, "has_touch": True})):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, **opt)
            p = ctx.new_page()
            p.goto(url + "?gl=high")
            p.evaluate("document.getElementById('vRing').scrollIntoView({block: 'center'})")
            ok8 = True
            try:
                p.wait_for_function("document.getElementById('vRing').__nqgl.vis && document.getElementById('vRing').__nqgl.frames > 0 && NQX.gl.stats().visible >= 1", timeout=20000)
            except Exception:  # noqa: BLE001
                ok8 = False
            st8 = p.evaluate("[NQX.gl.stats().visible, NQX.gl.stats().dpr, document.getElementById('vRing').__nqgl.frames]")
            check(f"b8. {name}: the on-screen view is visible and draws; DPR capped at 2", ok8 and st8[1] <= 2, st8)
            ctx.close()
        # v8. frame owns tilt: with NQX.tilt on the page, x-gl consumes it (no deviceorientation listener of its own)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("""(() => { window.__or = 0; const ae = window.addEventListener; window.addEventListener = function (t, f, o) { if (t === 'deviceorientation') window.__or++; return ae.call(this, t, f, o); };
          const subs = []; window.__tv = {x: 0, y: 0, sy: 0}; window.NQX = window.NQX || {};
          window.NQX.tilt = { get: () => window.__tv, on: (fn) => { subs.push(fn); return () => {}; }, push: (v) => { window.__tv = v; subs.forEach(f => f(v)); } }; })()""")
        p = ctx.new_page()
        p.goto(url + "?gl=high")
        p.wait_for_function("NQX.gl.world.ready && NQX.gl.stats().frames > 3", timeout=20000)
        p.evaluate("NQX.tilt.push({x: 0.7, y: -0.4, sy: 0})")
        p.wait_for_timeout(1500)
        ft = p.evaluate("[NQX.gl.stats().tilt, window.__or, document.documentElement.style.getPropertyValue('--nqgl-tx')]")
        check("v8. tilt: x-gl follows frame's NQX.tilt (source 'frame'), adds no deviceorientation listener, writes no CSS vars of its own",
              ft[0][2] == "frame" and ft[0][0] > 0.3 and ft[0][1] < -0.15 and ft[1] == 0 and ft[2] == "", ft)
        ctx.close()
        # v8. render on demand: an idle ambient page renders nothing on software GL
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.route("**/_amb_idle.html*", lambda r: r.fulfill(status=200, content_type="text/html",
                  body='<!doctype html><html><head><link rel="stylesheet" href="x-gl.css?v=1"></head><body><h1>x</h1><script src="x-gl.js?v=1"></script></body></html>'))
        p = ctx.new_page()
        p.goto(url.replace("lab-gl.html", "_amb_idle.html") + "?gl=high")
        p.wait_for_function("NQX.gl.world.ready && NQX.gl.stats().frames > 0", timeout=25000)
        p.wait_for_timeout(2500)
        f0 = p.evaluate("NQX.gl.stats().frames")
        p.wait_for_timeout(4000)
        f1 = p.evaluate("NQX.gl.stats().frames")
        check("v8. render on demand: an idle page (nothing moving) draws no frames for 4 s on software GL", f1 - f0 == 0, (f0, f1))
        ctx.close()
        # v8. backdrop: a lane stage can hide the world behind it (brain / city / vaults), in both draw modes
        for mode in ("blit", "direct"):
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            p = ctx.new_page()
            p.goto(url + "?gl=high&glmode=" + mode)
            p.wait_for_function("NQX.gl.world.ready", timeout=25000)
            p.evaluate("""(() => { document.querySelector('main').style.visibility = 'hidden'; NQX.gl.tilt.enabled = false;
              const el = document.createElement('div'); el.id = 'bd'; el.style.cssText = 'position:fixed;left:40px;top:260px;width:300px;height:200px'; document.body.appendChild(el);
              NQX.gl.view(el, c => { const s2 = c.h.glowSprite('gold', 0.4); s2.position.set(2.5, 1.2, 0); c.scene.add(s2); return {}; }, { backdrop: 'opaque' }); })()""")
            p.wait_for_function("document.getElementById('bd').__nqgl.frames > 0", timeout=20000)
            p.wait_for_timeout(500)
            try:
                import io
                from PIL import Image
                px = Image.open(io.BytesIO(p.screenshot(clip={"x": 150, "y": 330, "width": 2, "height": 2}))).convert("RGB").getpixel((0, 0))
                check(f"v8. backdrop 'opaque' ({mode}): the world is hidden behind the stage (pixel dark: {px})", max(px) <= 20, px)
            except ImportError:
                print("SKIP backdrop pixel (no PIL)")
            ctx.close()
        # v8. no per-frame writes to <html> classes (each real flip restyles the whole page): motion's finding
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        p = ctx.new_page()
        p.goto(url + "?gl=high&glmode=direct")
        p.wait_for_function("NQX.gl.world.ready && NQX.gl.stats().frames > 5", timeout=25000)
        n_html = p.evaluate("""(async () => { const cl = document.documentElement.classList; let n = 0;
          ['add', 'remove', 'toggle'].forEach(k => { const o = cl[k].bind(cl); cl[k] = function () { n++; return o.apply(null, arguments); }; });
          const f0 = NQX.gl.stats().frames; for (let i = 0; i < 6; i++) { scrollBy(0, 30); await new Promise(r => setTimeout(r, 300)); }
          return [n, NQX.gl.stats().frames - f0]; })()""")
        check("v8. <html> classList untouched while drawing and scrolling (frames ran, <= 2 class writes)", n_html[1] > 0 and n_html[0] <= 2, n_html)
        ctx.close()
        # b4. the world at DPR 2 lines up with the screen like at DPR 1 (not zoomed / flipped): same brightest-row position
        try:
            import io
            from PIL import Image
            fr = []
            for dsf in (1, 2):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=dsf)
                p = ctx.new_page()
                p.goto(url + "?gl=high")
                p.wait_for_function("NQX.gl.stats().frames > 5 && NQX.gl.world.ready", timeout=20000)
                p.evaluate("NQX.gl.tilt.enabled = false")   # a stray pointer must not lean the camera between the two shots
                p.add_style_tag(content="main{visibility:hidden}")
                p.wait_for_timeout(1500)
                im = Image.open(io.BytesIO(p.screenshot())).convert("L").resize((60, 200))
                prof = [sum(im.getpixel((x, y)) for x in range(60)) for y in range(140)]   # brightness per row, top 70 % (above the views)
                fr.append(prof)
                ctx.close()
            def shift(a_, b_):   # the row offset (in % of height) that best lines the two profiles up
                best = min(range(-30, 31), key=lambda k: sum(abs(a_[i] - b_[i + k]) for i in range(30, 110)))
                return best / 2.0
            off = shift(fr[0], fr[1])
            check("b4. world at DPR 2 = DPR 1 framing (brightness profiles line up within 6 %: not zoomed / flipped)", abs(off) < 6, off)
        except ImportError:
            print("SKIP b4 (no PIL)")
        # c. no WebGL
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script(NOGL)
        p = ctx.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(url)
        p.wait_for_function("NQX.gl.quality === 'off'", timeout=20000)
        p.wait_for_timeout(300)
        n_view = p.evaluate("document.querySelectorAll('.nqgl-view').length")
        n_post = p.evaluate("document.querySelectorAll('.nqgl-view.nqgl-poster').length")
        check("c. WebGL disabled: quality off, every view is a poster (never blank)", n_view >= 4 and n_post == n_view, (n_view, n_post))
        check("c. the lane's own poster draws (the ring's 2D number)", p.evaluate("!!document.querySelector('#vRing .poster-num')"))
        check("c. the CSS background shows (no WebGL canvas visible)", p.evaluate(
            "getComputedStyle(document.querySelector('.nqgl-bg')).visibility === 'visible' && !document.querySelector('.nqgl-canvas')"))
        check("c. 0 page errors", not errs, errs)
        ctx.close()
        # d. reduced motion
        ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        p = ctx.new_page()
        got: list[str] = []
        p.on("request", lambda r: got.append(r.url))
        p.goto(url)
        p.wait_for_timeout(1500)
        check("d. reduced motion: off, posters, three.js never downloaded", p.evaluate("NQX.gl.quality") == "off"
              and p.evaluate("document.querySelectorAll('.nqgl-poster').length") >= 4 and not any("three.module" in u for u in got))
        ctx.close()
        b.close()
    s.shutdown()


def main() -> int:
    static()
    if "--no-browser" not in sys.argv:
        browser()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
