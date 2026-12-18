"""THE OPENING FILM on Home (renaissance/home.html #forge + sw.js FILM_CACHE; owner 2026-12-17: "the intro ... when I open the app
is not there anymore"). A resumed iPhone app is not a new launch, and on a slow line the 2.2 MB film missed its old 2.5 s start window
(the worker could not keep it: an iPhone asks for byte ranges and a 206 cannot be stored), so it was skipped without a trace.

    python -X utf8 -m tests.test_open_film        (~30 s, Chromium, a local copy of the site, no network)

a. the worker keeps ONE full copy (le-film-v1) after the first ask and cuts every byte range from it (206 + Content-Range), also offline;
   a plain ask gets the whole film (200).
b. Home with ?intro=1 (automation needs it): the cover is up at once, the film (or the emblem when the film cannot play) plays, then
   Home comes back; a blocked film = the Olympus emblem for ~1.9 s (still on screen after 1 s), never a skip.
c. back after 5 min away = nothing; back after 31 min = the intro again, then Home; automation without ?intro=1 = never; no page errors.
"""

import functools
import http.server
import os
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "web_public")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
srv.daemon_threads = True
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}/"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    p = ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(base + "renaissance/home.html?intro=0")
    p.evaluate("navigator.serviceWorker.register('/sw.js').then(() => navigator.serviceWorker.ready)")
    p.reload()
    p.wait_for_function("!!navigator.serviceWorker.controller", timeout=15000)
    check("worker controls Home", True)
    codec = p.evaluate("document.createElement('video').canPlayType('video/mp4; codecs=\"avc1.640028\"')")
    print("chromium H.264 support:", repr(codec))

    film = base + "renaissance/assets/olympus-cascade.mp4?v=1"
    r1 = p.evaluate("""(u) => fetch(u, {headers: {Range: 'bytes=0-1'}}).then(r => [r.status, r.headers.get('content-range')])""", film)
    print("first range fetch (network):", r1)
    p.wait_for_function("caches.open('le-film-v1').then(c => c.keys()).then(k => window.__k = k.length)", timeout=5000)
    for _ in range(40):
        n = p.evaluate("caches.open('le-film-v1').then(c => c.keys()).then(k => k.length)")
        if n:
            break
        time.sleep(0.25)
    check("the film's full copy is saved in le-film-v1 after the first ask", n == 1, n)
    r2 = p.evaluate("""(u) => fetch(u, {headers: {Range: 'bytes=0-1'}}).then(r => r.arrayBuffer().then(b => [r.status, r.headers.get('content-range'), b.byteLength]))""", film)
    check("a range is cut from the saved copy (206, 2 bytes)", r2[0] == 206 and r2[2] == 2 and r2[1] == "bytes 0-1/2213085", r2)
    ctx.set_offline(True)
    r3 = p.evaluate("""(u) => fetch(u, {headers: {Range: 'bytes=1000-1999'}}).then(r => r.arrayBuffer().then(b => [r.status, r.headers.get('content-range'), b.byteLength]), e => String(e))""", film)
    check("offline: the film still answers from the phone (206, 1000 bytes)", isinstance(r3, list) and r3[0] == 206 and r3[2] == 1000, r3)
    r4 = p.evaluate("""(u) => fetch(u).then(r => r.arrayBuffer().then(b => [r.status, b.byteLength]), e => String(e))""", film)
    check("offline: a plain ask gets the whole film (200)", isinstance(r4, list) and r4[0] == 200 and r4[1] == 2213085, r4)
    ctx.set_offline(False)

    # the overlay: ?intro=1 plays under automation; this Chromium cannot decode H.264 -> the emblem must play instead, then Home
    t0 = time.time()
    p.goto(base + "renaissance/home.html?intro=1")
    p.wait_for_function("!document.getElementById('forge').hidden", timeout=3000)
    check("the cover is up at once", True)
    state = None
    try:
        p.wait_for_function("document.getElementById('forge').classList.contains('fb') || (function(v){return v && v.currentTime > 0.3})(document.querySelector('#forge video'))", timeout=6000)
        state = p.evaluate("document.getElementById('forge').classList.contains('fb') ? 'emblem' : 'film'")
    except Exception as e:  # noqa: BLE001
        state = f"neither ({e})"
    print("what played:", state, f"after {time.time() - t0:.1f}s")
    check("an intro plays (the film, or the emblem when the film cannot play)", state in ("film", "emblem"), state)
    if state == "emblem":
        imgs = p.evaluate("Array.from(document.querySelectorAll('#forge .fg-mark img')).map(i => [i.className, i.complete && i.naturalWidth > 0])")
        check("the emblem's 4 layers loaded", len(imgs) == 4 and all(x[1] for x in imgs), imgs)
        anim = p.evaluate("getComputedStyle(document.querySelector('#forge .fg-mark .oe-core')).animationName")
        check("the emblem's entrance runs (oe-in)", "oeIgnite" in anim, anim)
    p.wait_for_function("document.getElementById('forge').hidden && !document.documentElement.classList.contains('forge-on')", timeout=12000)
    took = time.time() - t0
    check("Home is given back (cover gone, forge-on off)", True)
    print(f"intro to Home: {took:.1f}s")
    check("never holds Home long (emblem path < 4 s)", state != "emblem" or took < 4.5, took)

    # blocked film (network error) -> emblem too
    p.route("**/olympus-cascade.mp4*", lambda r: r.abort())
    ctx2 = br.new_context(viewport={"width": 390, "height": 844})
    q = ctx2.new_page()
    q.route("**/olympus-cascade.mp4*", lambda r: r.abort())
    q.goto(base + "renaissance/home.html?intro=1")
    try:
        q.wait_for_function("document.getElementById('forge').classList.contains('fb')", timeout=6000)
        check("film blocked -> the emblem plays", True)
        q.wait_for_timeout(1000)
        vis = q.evaluate("!document.getElementById('forge').hidden && document.getElementById('forge').classList.contains('fb') && !document.getElementById('forge').classList.contains('out')")
        check("... and is still on screen 1 s later (not closed at once)", vis, vis)
    except Exception as e:  # noqa: BLE001
        check("film blocked -> the emblem plays", False, e)
    q.wait_for_function("document.getElementById('forge').hidden", timeout=8000)
    ctx2.close()

    # back after 30+ min away = the intro again; back after 5 min = nothing
    ctx3 = br.new_context(viewport={"width": 390, "height": 844})
    ctx3.add_init_script("""(() => { const n = Date.now; window.__shift = 0; Date.now = () => n() + window.__shift; window.__hid = false;
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__hid }); })()""")
    r = ctx3.new_page()
    r.goto(base + "renaissance/home.html?intro=1")
    r.wait_for_function("document.getElementById('forge').hidden && !document.documentElement.classList.contains('forge-on')", timeout=14000)
    away = """(min) => { window.__hid = true; document.dispatchEvent(new Event('visibilitychange'));
      window.__shift += min * 60e3; window.__hid = false; document.dispatchEvent(new Event('visibilitychange'));
      return !document.getElementById('forge').hidden; }"""
    check("back after 5 min: no intro", r.evaluate(away, 5) is False)
    check("back after 31 min: the intro plays again", r.evaluate(away, 31) is True)
    r.wait_for_function("document.getElementById('forge').hidden && !document.documentElement.classList.contains('forge-on')", timeout=14000)
    check("and gives Home back after it", True)
    ctx3.close()

    # automation without ?intro=1: never plays (tests stay clean)
    ctx4 = br.new_context(viewport={"width": 390, "height": 844})
    s = ctx4.new_page()
    s.goto(base + "renaissance/home.html")
    s.wait_for_timeout(600)
    check("under automation without ?intro=1: no intro", s.evaluate("document.getElementById('forge').hidden"))
    ctx4.close()
    check("no page errors", not errs, errs)
    br.close()

srv.shutdown()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
sys.exit(1 if bad else 0)
