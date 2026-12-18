"""THE OPENING FILM on Home (renaissance/home.html #forge; owner's pick 12-16: intro 3 'Neural Cascade').
Owner 12-17 ~19:30 ET: "the intro ... when I open the app is not there anymore"; 21:45 ET: "our old intro isn't there. We have some
new thing, but I want the one that I picked". When the phone refuses the video (Low Power Mode blocks autoplay, a load error) Home
now shows THE SAME FILM as an animated image (assets/olympus-cascade-anim.webp), never another animation. The phone keeps one saved
copy of each file (Cache API 'le-film-v1', read by the page as a blob: URL); the service worker leaves both files alone.

    python -X utf8 -m tests.test_open_film        (~40 s, Chromium, a local copy of the site, no network)

a. Home with ?intro=1 (automation needs it): the cover is up at once, the film plays, Home comes back within ~8 s; after a network
   play one full copy is saved in le-film-v1; the next open plays from that copy (blob: URL).
b. autoplay refused (play() rejects, as in Low Power Mode) or the film fails to load: the animated copy of the SAME film shows
   (still on screen 1 s later), then Home comes back; its copy is saved too; no other stand-in (no emblem) is in the cover.
c. back after 5 min away = nothing; back after 31 min = the intro again, then Home; automation without ?intro=1 = never.
d. sw.js: the two film files go to the browser untouched (no byte-range answers built in the worker); the animated copy is a
   real animated WebP that plays once; no page errors.
"""

import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# ------------------------------------------------------------------ d. static
sw = open(os.path.join(WEB, "sw.js"), encoding="utf-8").read()
check("d. sw.js: the film files go to the browser untouched (isFilm -> return, before any respondWith)",
      "if (isFilm(url)) return;" in sw and "filmAnswer" not in sw and "filmCut" not in sw and "status: 206" not in sw)
check("d. sw.js: isFilm covers the film and its animated copy", r"olympus-cascade[\w.-]*\.(?:mp4|webp)" in sw)
anim = open(os.path.join(WEB, "renaissance", "assets", "olympus-cascade-anim.webp"), "rb").read()
FILM_BYTES = os.path.getsize(os.path.join(WEB, "renaissance", "assets", "olympus-cascade.mp4"))
i = anim.find(b"ANIM")
check("d. the animated copy: an animated WebP, 150+ frames, plays once, under 3.5 MB",
      anim[:4] == b"RIFF" and anim[8:12] == b"WEBP" and i > 0 and anim.count(b"ANMF") >= 150
      and int.from_bytes(anim[i + 12:i + 14], "little") == 1 and len(anim) < 3.5e6, (len(anim), anim.count(b"ANMF")))
home = open(os.path.join(WEB, "renaissance", "home.html"), encoding="utf-8").read()
check("d. the cover holds the film and its animated copy only (no emblem stand-in)",
      'id="forge"' in home and "<img" in home.split('id="forge"', 1)[1].split("</div>", 1)[0]
      and "fg-mark" not in home and "olympus-cascade-anim.webp" in home)

srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
srv.daemon_threads = True
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}/"
FILM = base + "renaissance/assets/olympus-cascade.mp4?v=1"
ANIMU = base + "renaissance/assets/olympus-cascade-anim.webp?v=1"
gone = "document.getElementById('forge').hidden && !document.documentElement.classList.contains('forge-on')"
saved = "(u) => caches.open('le-film-v1').then(c => c.match(u)).then(r => r ? r.blob().then(b => b.size) : 0)"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    errs = []

    # ------------------------------------------------------------------ a. the film
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    p = ctx.new_page()
    p.on("pageerror", lambda e: errs.append(str(e)))
    codec = p.evaluate("document.createElement('video').canPlayType('video/mp4; codecs=\"avc1.640032\"')")
    print("chromium H.264 support:", repr(codec))
    p.goto(base + "renaissance/home.html?intro=1")
    check("a. the cover is up at once", p.evaluate("!document.getElementById('forge').hidden && document.documentElement.classList.contains('forge-on')"))
    if codec:
        try:
            p.wait_for_function("(() => { const v = document.querySelector('#forge video'); return v && !v.paused && v.currentTime > 0.2; })()", timeout=8000)
            check("a. the film plays (video, not the animated copy)", not p.evaluate("document.getElementById('forge').classList.contains('fb')"))
        except Exception as e:  # noqa: BLE001
            check("a. the film plays (video, not the animated copy)", False, e)
    p.wait_for_function(gone, timeout=11000)
    check("a. Home is given back after the film", True)
    p.wait_for_timeout(1500)
    n = p.evaluate(saved, FILM)
    check("a. after a network play, one full copy is saved (le-film-v1)", n == FILM_BYTES, (n, FILM_BYTES))
    if codec:
        q = ctx.new_page()
        q.on("pageerror", lambda e: errs.append(str(e)))
        q.goto(base + "renaissance/home.html?intro=1")
        try:
            q.wait_for_function("(() => { const v = document.querySelector('#forge video'); return v && v.currentSrc.startsWith('blob:') && v.currentTime > 0.2; })()", timeout=6000)
            check("a. the next open plays the saved copy (blob: URL)", True)
        except Exception as e:  # noqa: BLE001
            check("a. the next open plays the saved copy (blob: URL)", False, e)
        q.wait_for_function(gone, timeout=11000)
        q.close()
    ctx.close()

    # ------------------------------------------------------------------ b. video refused -> the animated copy of the same film
    for why, init, route in (("autoplay refused (Low Power Mode)",
                              "HTMLMediaElement.prototype.play = function () { return Promise.reject(new DOMException('no autoplay', 'NotAllowedError')); };",
                              False),
                             ("the film fails to load", "", True)):
        c2 = br.new_context(viewport={"width": 390, "height": 844})
        if init:
            c2.add_init_script(init)
        r = c2.new_page()
        r.on("pageerror", lambda e: errs.append(str(e)))
        if route:
            r.route("**/olympus-cascade.mp4*", lambda rt: rt.abort())
        r.goto(base + "renaissance/home.html?intro=1")
        try:
            r.wait_for_function("(() => { const f = document.getElementById('forge'), i = f.querySelector('img');"
                                " return f.classList.contains('fb') && i && i.complete && i.naturalWidth === 720; })()", timeout=7000)
            check(f"b. {why}: the animated copy of the same film shows", True)
            r.wait_for_timeout(1000)
            vis = r.evaluate("(() => { const f = document.getElementById('forge'); return !f.hidden && f.classList.contains('fb') && !f.classList.contains('out')"
                             " && getComputedStyle(f.querySelector('img')).display !== 'none'; })()")
            check(f"b. {why}: still on screen 1 s later", vis, vis)
        except Exception as e:  # noqa: BLE001
            check(f"b. {why}: the animated copy of the same film shows", False, e)
        r.wait_for_function(gone, timeout=11000)
        check(f"b. {why}: then Home comes back", True)
        if not route:
            r.wait_for_timeout(1200)
            n2 = r.evaluate(saved, ANIMU)
            check("b. the animated copy is saved for the next open", n2 == len(anim), n2)
        c2.close()

    # ------------------------------------------------------------------ c. away / automation
    ctx3 = br.new_context(viewport={"width": 390, "height": 844})
    ctx3.add_init_script("""(() => { const n = Date.now; window.__shift = 0; Date.now = () => n() + window.__shift; window.__hid = false;
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__hid }); })()""")
    r = ctx3.new_page()
    r.on("pageerror", lambda e: errs.append(str(e)))
    r.goto(base + "renaissance/home.html?intro=1")
    r.wait_for_function(gone, timeout=14000)
    away = """(min) => { window.__hid = true; document.dispatchEvent(new Event('visibilitychange'));
      window.__shift += min * 60e3; window.__hid = false; document.dispatchEvent(new Event('visibilitychange'));
      return !document.getElementById('forge').hidden; }"""
    check("c. back after 5 min: no intro", r.evaluate(away, 5) is False)
    check("c. back after 31 min: the intro plays again", r.evaluate(away, 31) is True)
    r.wait_for_function(gone, timeout=14000)
    check("c. and gives Home back after it", True)
    ctx3.close()

    ctx4 = br.new_context(viewport={"width": 390, "height": 844})
    s = ctx4.new_page()
    s.on("pageerror", lambda e: errs.append(str(e)))
    s.goto(base + "renaissance/home.html")
    s.wait_for_timeout(600)
    check("c. under automation without ?intro=1: no intro", s.evaluate("document.getElementById('forge').hidden"))
    ctx4.close()
    check("d. no page errors", not errs, errs)
    br.close()

srv.shutdown()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
sys.exit(1 if bad else 0)
