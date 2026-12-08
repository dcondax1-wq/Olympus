"""OLYMPUS HQ (tools/web_public/world/, day-olyworld 2026-12-07): the night city that is the Gateway into everything.

  a. static: the files exist, three.js only from ../jarvis/three.module.min.js, no CDN / http URL, no storage but the intro day, no rAF
     of its own outside the stand-in governor, BLITZ never named in what the page shows, the JS weight (printed)
  b. model (worlddata.js in the browser): the fixture -> each landmark's ONE number (Titan today's $, Aegis the tightest room, Prometheus the
     bots' thoughts, Athena ideas on file, Reactor ideas dated in 14 days); BLITZ's thought never counted or shown; no data -> waiting
  c. full tier with the fixture served as home.json / research/hub.json: the canvas draws a real picture (not one colour, not black or white),
     the tags show the fixture's numbers, no console error
  d. missing data (404): every number tag says "waiting for data", the status line says so, the city stays calm (activity low)
  e. taps: a tag (lite and full) -> its page; a tap on the canvas over a landmark -> its page; the Gateway -> the list of every place
  f. tiers: lite = fewer towers, no bloom; off = the poster (no WebGL context) + the list
  g. no frame while hidden (the shared loop sleeps), frames again when shown
  h. the intro: plays with ?intro=1, Skip ends it, once per New York day
  i. heroes: OlyWorld.hero(el, kind) draws each of the 6 kinds; no data -> its caption says waiting for data
  j. governor (needs olympus/perf.js): over 3 s of frames under 45 fps the page drops to lite by itself (SwiftShader here: always)
    python -X utf8 -m tests.test_olyworld            (--static: only a.)
Browser part under /tmp/olympus_browser.lock (tests/run_area.py takes it itself).
"""
from __future__ import annotations

import functools
import http.server
import io
import json
import os
import re
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
WORLD = os.path.join(WEB, "world")
FILES = ["index.html", "world.css", "world.js", "city.js", "post.js", "poster.js", "worlddata.js", "heroes.js", "hero.js", "heroes.html", "fixture.json", "icon.svg"]
RES: list = []
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
STRONG = ("Object.defineProperty(Navigator.prototype,'deviceMemory',{get:()=>8,configurable:true});"
          "Object.defineProperty(Navigator.prototype,'hardwareConcurrency',{get:()=>6,configurable:true});")
RAFN = "window.__rafN=0;(function(){var r0=window.requestAnimationFrame;window.requestAnimationFrame=function(f){window.__rafN++;return r0.call(window,f);};})();"
WANT = {"titan": "+$173", "aegis": "$1,025", "prometheus": "6", "athena": "199", "reactor": "4", "gateway": "11"}


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def test_static():
    missing = [f for f in FILES if not os.path.isfile(os.path.join(WORLD, f))]
    check("a. world/ has its files", not missing, missing)
    js = {f: read(os.path.join(WORLD, f)) for f in FILES if f.endswith(".js")}
    bad = [f for f, s in js.items() if re.search(r"https?://", re.sub(r"//[^\n]*", "", s))]
    check("a. no CDN / absolute URL in the world's JS", not bad, bad)
    imp = sorted({m for s in js.values() for m in re.findall(r"from '([^']*three[^']*)'", s)})
    check("a. three.js only from the vendored ../jarvis/three.module.min.js", imp == ["../jarvis/three.module.min.js"], imp)
    st = [f for f, s in js.items() if re.search(r"localStorage\.(setItem|getItem)\(", s) and f != "world.js"]
    sets = set(re.findall(r"lsSet\('([^']+)'", js["world.js"]))
    gets = set(re.findall(r"lsGet\('([^']+)'", js["world.js"]))
    check("a. storage: writes only the intro day ('oly.world.intro'), reads only that and the site's quality key jfx, only in world.js",
          not st and sets == {"oly.world.intro"} and gets <= {"oly.world.intro", "jfx"}, (st, sets, gets))
    raf = [f for f, s in js.items() if "requestAnimationFrame" in s and f not in ("world.js", "heroes.js")]
    stand = js["world.js"].count("requestAnimationFrame")
    check("a. no requestAnimationFrame of its own (OlyPerf.raf; only the stand-in governor when perf.js is missing)", not raf and stand <= 3, (raf, stand))
    wd = js["worlddata.js"]
    places = wd[wd.index("export const PLACES"):wd.index("const isObj")]
    check("a. BLITZ is never a place, a door or a label (worlddata only filters it out)", not re.search(r"blitz", places + read(os.path.join(WORLD, "index.html")), re.I), "")
    kb = {f: round(len(s.encode()) / 1024, 1) for f, s in js.items()}
    three = round(os.path.getsize(os.path.join(WEB, "jarvis", "three.module.min.js")) / 1024)
    print(f"      JS weight: world {sum(v for k, v in kb.items() if k not in ('heroes.js', 'hero.js')):.0f} KB own + three {three} KB (shared, cached) "
          f"| heroes {kb.get('heroes.js')} KB + hero.js {kb.get('hero.js')} KB (lazy)")
    check("a. the world's own JS stays small (< 110 KB unminified, before gzip)", sum(v for k, v in kb.items() if k not in ("heroes.js", "hero.js")) < 110, kb)
    # the perf proof script (by hand, browser): it loads, and its JS weight count agrees with the files
    import importlib.util
    spec = importlib.util.spec_from_file_location("olyworld_perf", os.path.join(ROOT, "tools/olyworld_perf.py"))
    pf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pf)
    js = pf.js_kb()
    check("a. tools/olyworld_perf.py loads and counts the world's JS (raw > gzip > 0)", js["world_raw_kb"] > js["world_gzip_kb"] > 0 and js["three_raw_kb"] > 500, js)


# ------------------------------------------------------------------------------------------------ the browser part
class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_H, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def fixture_now():
    """the SAMPLE fixture with its times moved to now (the PC post 4 min old, the thoughts 5 min old)"""
    fx = json.loads(read(os.path.join(WORLD, "fixture.json")))
    now = int(time.time()); shift = now - fx["now"]
    pc = fx["home"]["live"]["pc"]; pc["t"] += shift; pc["glance"]["t"] += shift
    import datetime
    for i, it in enumerate(fx["hub"]["items"]):
        if i < 4:
            it["date"] = (datetime.date.today() - datetime.timedelta(days=[1, 3, 6, 13][i])).isoformat()
    return fx


def pixels(png: bytes, box=None):
    from PIL import Image, ImageStat
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if box:
        im = im.crop(box)
    st = ImageStat.Stat(im)
    small = im.resize((64, 64))
    return {"mean": round(sum(st.mean) / 3, 1), "std": round(sum(st.stddev) / 3, 1), "colors": len(set(small.getdata()))}


def test_browser():
    from playwright.sync_api import sync_playwright
    try:
        from tests import browser_kit as BK
    except Exception:  # noqa: BLE001
        BK = None
    srv, base = serve()
    has_perf = os.path.isfile(os.path.join(WEB, "olympus", "perf.js"))
    if not has_perf:
        print("      note: olympus/perf.js is not in this tree (day-olyperf lands it): the page runs on its stand-in governor; j. is skipped")
    fx = fixture_now()
    with sync_playwright() as pw:
        br = BK.launch(pw, args=["--use-gl=angle", "--use-angle=swiftshader"]) if BK else pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader"])

        def page(q="?intro=0", data="fixture", motion="no-preference", init="", w=390, h=844):
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=IPHONE, reduced_motion=motion)
            ctx.add_init_script(STRONG + RAFN + init)
            errs = []
            if data == "fixture":
                ctx.route("**/home.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(fx["home"])))
                ctx.route("**/research/hub.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(fx["hub"])))
            elif data == "none":
                ctx.route("**/home.json*", lambda r: r.fulfill(status=404, body="not here"))
                ctx.route("**/research/hub.json*", lambda r: r.fulfill(status=404, body="not here"))
            ctx.route("**/ntfy.sh/**", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
            pg = ctx.new_page()
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
            pg.goto(base + "/world/" + q)
            return ctx, pg, errs

        def frame(pg, t=90000):
            pg.wait_for_function("document.documentElement.getAttribute('data-wd-frame')==='1'", timeout=t)

        def tags(pg):
            return pg.evaluate("Object.fromEntries([...document.querySelectorAll('.wd-tag')].map(b => [b.dataset.place, b.querySelector('.wd-tag-v').textContent]))")

        # b. the model, straight from the module
        ctx, pg, errs = page("?intro=0&oly-tier=off")
        pg.wait_for_function("document.documentElement.getAttribute('data-wd-data')==='ready'", timeout=60000)
        m = pg.evaluate("""async (fx) => { const W = await import('/world/worlddata.js?v=2');
            const M = W.model({ home: fx.home, hub: fx.hub, now: fx.now }), E = W.model({});
            return { v: Object.fromEntries(Object.entries(M.places).map(([k, p]) => [k, p.wait ? 'WAIT' : p.v])), act: M.activity, json: JSON.stringify(M),
                     wait: Object.entries(E.places).filter(([k, p]) => k !== 'gateway' && !p.wait).length, eact: E.activity, status: E.status, accts: M.accounts.length, akeys: Object.keys(M.accounts[0] || {}).sort() }; }""",
                        json.loads(read(os.path.join(WORLD, "fixture.json"))))
        check("b. the fixture -> one real number per landmark (Titan +$173, Aegis $1,025, Prometheus 6, Athena 199, Reactor 4)", m["v"] == WANT, m["v"])
        check("b. BLITZ's thought is never counted or carried (Prometheus 6 = Zlarior 4 + ATLAS 2)", "SAMPLE-HIDDEN-BOT" not in m["json"] and "BLITZ" not in m["json"], m["json"][:300])
        check("b. the screens' accounts: the 2 real ones, by name only (no id field)", m["accts"] == 2 and m["akeys"] == ["name", "room", "today", "tone"], (m["accts"], m["akeys"]))
        check("b. no data -> every number waits, the city is calm, the status says so", m["wait"] == 0 and m["eact"] <= 0.1 and "Waiting for data" in m["status"], m)
        ctx.close()

        # c. full tier with the fixture (forced: SwiftShader here is slow enough for the stall guard to drop it, j. checks that)
        ctx, pg, errs = page("?intro=0&oly-tier=full")
        frame(pg)
        pg.wait_for_function("document.documentElement.getAttribute('data-wd-data')==='ready'", timeout=60000)
        pg.wait_for_function("OlyWorld.state.frames >= 3", timeout=90000)
        st = pg.evaluate("OlyWorld.stats()")
        shot = pg.screenshot()
        px = pixels(shot, (0, 120, 390, 780))
        check("c. full tier on a strong phone: the scene runs with bloom", st["tier"] == "full" and st["mode"] == "scene" and st["bloom"] is True and st["buildings"] > 2500, st)
        check("c. the canvas draws a real picture (not one colour, not black, not white)", px["std"] > 12 and px["colors"] > 200 and 6 < px["mean"] < 200, px)
        t = tags(pg)
        check("c. the landmark tags show the fixture's numbers", t == WANT, t)
        body = pg.evaluate("document.body.innerText")
        check("c. BLITZ is not on the page", "BLITZ" not in body and "SAMPLE-HIDDEN-BOT" not in body, "")
        # the tags never sit on each other, the top bar or the bottom hint, all the way round the city, on a short phone too
        # (coordinator 2026-12-07: 01_hq_city had GATEWAY under PROMETHEUS on an iPhone 15 Pro, 393 x 659)
        pg.set_viewport_size({"width": 393, "height": 659})
        bad = []
        for yaw in (0.32, 1.1, 1.9, 2.7, 3.5, 4.3, 5.1, 5.9):
            pg.evaluate("(y)=>{const S=OlyWorld.state;S.lastInput=Date.now()+1e6;S.vel.yaw=0;S.vel.pitch=0;Object.assign(S.rig,{tx:0,ty:40,tz:-430,yaw:y,pitch:0.78,dist:1150})}", yaw)
            f0 = pg.evaluate("OlyWorld.state.frames")
            pg.wait_for_function("(f)=>OlyWorld.state.frames >= f + 2", arg=f0, timeout=90000)
            r = pg.evaluate("""() => { const hb = document.getElementById('wdHud').getBoundingClientRect().bottom, lt = document.getElementById('wdLegend').getBoundingClientRect().top;
              const rs = [...document.querySelectorAll('.wd-tag[data-on="1"]')].map((b) => b.getBoundingClientRect()), bad = [];
              rs.forEach((a, i) => { if (a.top < hb - 0.5 || a.bottom > lt + 0.5) bad.push('band' + i);
                rs.slice(i + 1).forEach((b, j) => { if (!(a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom)) bad.push('overlap' + i + '/' + (i + j + 1)); }); });
              return { n: rs.length, bad }; }""")
            if r["bad"] or r["n"] < 2:
                bad.append((yaw, r))
        check("c. tags never overlap each other, the top bar or the bottom hint (8 headings round the city, 393 x 659)", not bad, bad)
        check("c. no console error", not errs, errs[:4])
        ctx.close()

        # d. missing data
        ctx, pg, errs = page("?intro=0", data="none")
        frame(pg)
        pg.wait_for_function("OlyWorld.model && OlyWorld.state.dataAt > 0", timeout=60000)
        t = tags(pg)
        stt = pg.evaluate("[document.getElementById('wdStatus').textContent, document.documentElement.getAttribute('data-wd-data'), OlyWorld.model.activity]")
        check("d. no data: every number tag says waiting for data (the Gateway keeps its count of places)",
              all(v == "waiting for data" for k, v in t.items() if k != "gateway") and t.get("gateway") == "11", t)
        check("d. the status line says waiting, the city stays calm", "Waiting for data" in stt[0] and stt[1] == "waiting" and stt[2] <= 0.1, stt)
        check("d. no error but the 404s it was given", not [e for e in errs if "404" not in e and "Failed to load resource" not in e], errs[:4])
        ctx.close()

        # e. taps
        ctx, pg, errs = page("?intro=0&oly-tier=lite")
        frame(pg)
        pg.wait_for_function("document.documentElement.getAttribute('data-wd-data')==='ready'", timeout=60000)
        pg.click('.wd-tag[data-place="titan"]')
        try:
            pg.wait_for_url("**/nq/**", timeout=60000); ok = True
        except Exception:  # noqa: BLE001
            ok = False
        check("e. lite: tap the Titan tag -> the portal -> nq/", ok, pg.url)
        pg.goto(base + "/world/?intro=0&oly-tier=lite")
        frame(pg)
        pg.wait_for_function("OlyWorld.state.frames >= 2", timeout=60000)
        xy = pg.evaluate("OlyWorld.screenOf('aegis')")
        pg.touchscreen.tap(xy[0], xy[1])
        try:
            pg.wait_for_url("**/aegis/**", timeout=60000); ok = True
        except Exception:  # noqa: BLE001
            ok = False
        check("e. lite: a tap on the canvas over the vault -> aegis/", ok, (pg.url, xy))
        pg.goto(base + "/world/?intro=0&oly-tier=lite")
        frame(pg)
        pg.click('.wd-tag[data-place="gateway"]')
        pg.wait_for_function("!document.getElementById('wdList').hidden", timeout=30000)
        links = pg.evaluate("[...document.querySelectorAll('#wdList a')].map(a => a.getAttribute('href'))")
        check("e. the Gateway opens the list of every place (real pages)", len(links) >= 10 and "../nq/" in links and "../gate/" in links, links)
        ctx.close()
        ctx, pg, errs = page("?intro=0&oly-tier=full")
        frame(pg)
        pg.click('.wd-tag[data-place="athena"]')
        try:
            pg.wait_for_url("**/archive/**", timeout=180000); ok = True
        except Exception:  # noqa: BLE001
            ok = False
        check("e. full: tap the Athena tag -> the camera glides in -> the portal -> archive/", ok, pg.url)
        ctx.close()

        # f. tiers
        ctx, pg, errs = page("?intro=0&oly-tier=lite")
        frame(pg)
        pg.wait_for_function("OlyWorld.state.frames >= 2", timeout=60000)
        st = pg.evaluate("OlyWorld.stats()")
        px = pixels(pg.screenshot(), (0, 120, 390, 780))
        check("f. lite: fewer towers (under half), no bloom, a real picture", st["tier"] == "lite" and not st["bloom"] and 500 < st["buildings"] < 1800 and px["std"] > 12, (st, px))
        ctx.close()
        for how, q, motion in (("?oly-tier=off", "?intro=0&oly-tier=off", "no-preference"), ("reduced motion", "?intro=0", "reduce")):
            ctx, pg, errs = page(q, motion=motion)
            frame(pg)
            pg.wait_for_function("document.documentElement.getAttribute('data-wd-data')==='ready'", timeout=60000)
            r = pg.evaluate("({ mode: OlyWorld.state.mode, poster: !!document.getElementById('wdPoster'), list: !document.getElementById('wdList').hidden, gl: window.OlyPerf && OlyPerf.glCount ? OlyPerf.glCount() : 0, n: document.querySelectorAll('#wdPlaces a').length })")
            px = pixels(pg.screenshot(), (0, 60, 390, 380))
            check(f"f. off ({how}): the poster painted once + the list, no WebGL context", r["mode"] == "poster" and r["poster"] and r["list"] and r["gl"] == 0 and r["n"] == 5 and px["std"] > 10, (r, px))
            ctx.close()

        # g. hidden = no frames
        hide = """(on) => { if (!window.__hid) { window.__hid = { v: false };
          Object.defineProperty(Document.prototype, 'hidden', { configurable: true, get() { return window.__hid.v; } });
          Object.defineProperty(Document.prototype, 'visibilityState', { configurable: true, get() { return window.__hid.v ? 'hidden' : 'visible'; } }); }
          window.__hid.v = on; document.dispatchEvent(new Event('visibilitychange')); }"""
        ctx, pg, errs = page("?intro=0&oly-tier=lite")
        frame(pg)
        pg.wait_for_function("OlyWorld.state.frames >= 2", timeout=60000)
        pg.evaluate(hide, True)
        time.sleep(1.2)
        a = pg.evaluate("[window.__rafN, OlyWorld.state.frames]")
        time.sleep(2.0)
        b = pg.evaluate("[window.__rafN, OlyWorld.state.frames]")
        pg.evaluate(hide, False)
        try:
            pg.wait_for_function(f"OlyWorld.state.frames > {b[1]}", timeout=60000); back = True
        except Exception:  # noqa: BLE001
            back = False
        check("g. hidden: no requestAnimationFrame and no frame for 2 s", a == b, (a, b))
        check("g. shown again: the frames come back", back, b)
        ctx.close()

        # h. the intro
        ctx, pg, errs = page("?intro=1&oly-tier=full", init="Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false,configurable:true});")
        frame(pg)
        r = pg.evaluate("({ on: document.documentElement.classList.contains('wd-intro-on'), skip: !document.getElementById('wdSkip').hidden, day: localStorage.getItem('oly.world.intro') })")
        pg.click("#wdSkip")
        try:
            pg.wait_for_function("!OlyWorld.introRunning", timeout=90000); done = True
        except Exception:  # noqa: BLE001
            done = False
        check("h. ?intro=1: the fly-in plays (title, Skip), the New York day is kept", r["on"] and r["skip"] and bool(re.match(r"\d{4}-\d{2}-\d{2}$", r["day"] or "")), r)
        check("h. Skip ends it", done, "")
        pg.goto(base + "/world/?oly-tier=full")
        frame(pg)
        again = pg.evaluate("!!OlyWorld.introRunning")
        check("h. once per day: the next visit opens straight on the city", not again, again)
        ctx.close()

        # i. heroes
        ctx = br.new_context(viewport={"width": 390, "height": 600}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=IPHONE)
        ctx.add_init_script(STRONG)
        herrs = []
        for kind in ["prometheus", "reactor", "aegis", "gateway", "titan", "athena"]:
            hp = ctx.new_page()
            hp.on("console", lambda m: herrs.append(m.text) if m.type == "error" else None)
            hp.on("pageerror", lambda e: herrs.append("pageerror: " + str(e)))
            hp.goto(base + "/world/heroes.html?demo=1&k=" + kind)
            try:
                hp.wait_for_function("document.getElementById('hero').getAttribute('data-hero-frame')==='1' && window.__hero && window.__hero.M", timeout=90000); ok = True
            except Exception:  # noqa: BLE001
                ok = False
            cap = hp.evaluate("document.querySelector('.oly-hero-cap') ? document.querySelector('.oly-hero-cap').innerText : ''")
            box = hp.evaluate("(() => { const r = document.getElementById('hero').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); })()")
            px = pixels(hp.screenshot(), tuple(box))
            want = WANT[kind]
            check(f"i. hero '{kind}': draws (a real picture) and its caption shows the SAMPLE number", ok and px["std"] > 8 and want in cap, (ok, px, cap))
            hp.close()
        check("i. heroes: no console error", not herrs, herrs[:4])
        hp = ctx.new_page()
        hp.route("**/home.json*", lambda r: r.fulfill(status=404, body="x"))
        hp.route("**/research/hub.json*", lambda r: r.fulfill(status=404, body="x"))
        hp.goto(base + "/world/heroes.html?k=aegis")
        hp.wait_for_function("window.__hero && window.__hero.M", timeout=90000)
        cap = hp.evaluate("document.querySelector('.oly-hero-cap').innerText")
        check("i. a hero without data says waiting for data", "waiting for data" in cap, cap)
        # the caption sits on a dark backing (no geometry behind its text): the scrim covers the caption box and is opaque at the bottom
        sc = hp.evaluate("""() => { const c = document.querySelector('.oly-hero-cap').getBoundingClientRect(), s = document.querySelector('.oly-hero-scrim');
          if (!s) return null; const r = s.getBoundingClientRect(), bg = getComputedStyle(s).backgroundImage;
          return { covers: r.top <= c.top && r.bottom >= c.bottom && r.left <= c.left && r.right >= c.right, bg, z: getComputedStyle(s).zIndex }; }""")
        check("i. the hero caption has its own dark backing under the text (scrim from the bottom edge)",
              bool(sc) and sc["covers"] and "0.97" in sc["bg"] and sc["z"] == "1", sc)
        hp.close()
        ctx.close()
        if has_perf:
            # lite / off = the still, no WebGL; one live 3D per page (a second hero or dash3d -> the still; a context that appears later
            # makes a running hero give its own back)
            ctx = br.new_context(viewport={"width": 390, "height": 600}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=IPHONE)
            ctx.add_init_script(STRONG)
            for t in ("lite", "off"):
                hp = ctx.new_page()
                hp.goto(base + "/world/heroes.html?demo=1&k=aegis&oly-tier=" + t)
                hp.wait_for_function("window.__hero && window.__hero.M", timeout=90000)
                r = hp.evaluate("({ s: window.__hero.stats(), still: !!document.querySelector('#hero canvas.oly-hero-still'), gl: OlyPerf.glCount() })")
                check(f"i. tier {t}: the hero is a still picture with no WebGL context", r["s"]["still"] and r["s"]["why"] == t and r["still"] and r["gl"] == 0, r)
                hp.close()
            hp = ctx.new_page()
            hp.goto(base + "/world/heroes.html?demo=1&k=aegis&oly-tier=full")
            hp.wait_for_function("document.getElementById('hero').getAttribute('data-hero-frame')==='1'", timeout=90000)
            r = hp.evaluate("""async () => {
              const a = window.__hero, d2 = document.createElement('div'); d2.style.height = '200px'; document.body.appendChild(d2);
              const before = OlyPerf.glCount(), b = await OlyWorld.hero(d2, 'reactor', { lazy: false, demo: true });
              const c = document.createElement('canvas'); c.width = c.height = 64; document.body.appendChild(c); OlyPerf.gl(c, {});
              const t0 = performance.now(); while (!a.still && performance.now() - t0 < 90000) await new Promise((ok) => setTimeout(ok, 250));
              return { before, second: b.stats(), first: a.stats(), after: OlyPerf.glCount() }; }""")
            check("i. one live 3D per page: a second hero beside a live one is a still; a 3D that appears later (dash3d) makes the hero give its context back",
                  r["before"] == 1 and r["second"]["still"] and r["second"]["why"] == "another 3D on the page" and r["first"]["still"]
                  and r["first"]["why"] == "another 3D on the page" and r["after"] == 1, r)
            ctx.close()

        # j. the governor: frames too slow -> lite by itself
        if has_perf:
            ctx, pg, errs = page("?intro=0")
            frame(pg)
            cdp = ctx.new_cdp_session(pg)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            try:
                pg.wait_for_function("OlyWorld.state.tier === 'lite' || (window.OlyPerf && OlyPerf.fps() >= 45 && OlyWorld.state.frames > 200)", timeout=120000, polling=500)
            except Exception:  # noqa: BLE001
                pass
            r = pg.evaluate("({ tier: OlyWorld.state.tier, changes: OlyWorld.tierChanges || [], fps: OlyPerf.fps(), st: OlyWorld.stats() })")
            check("j. under 45 fps the governor (or, under 4 fps, the world's own stall guard) drops the world to lite (fewer towers, no bloom) by itself; at 45+ it stays full",
                  (r["tier"] == "lite" and any(c.startswith("full>lite") for c in r["changes"]) and not r["st"]["bloom"]) or (r["tier"] == "full" and r["fps"] >= 45), r)
            ctx.close()
    srv.shutdown()


def main():
    test_static()
    if "--static" not in sys.argv:
        test_browser()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
