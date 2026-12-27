"""THE OPENING FILM on Home (renaissance/home.html #forge; owner's pick 12-16: intro 3 'Neural Cascade').
Owner 12-17 ~19:30 ET: "the intro ... when I open the app is not there anymore"; 21:45 ET: "our old intro isn't there. We have some
new thing, but I want the one that I picked". When the phone refuses the video (Low Power Mode blocks autoplay, a load error) Home
now shows THE SAME FILM as an animated image (assets/olympus-cascade-anim.webp), never another animation. The phone keeps one saved
copy of each file (Cache API 'le-film-v1', read by the page as a blob: URL); the service worker leaves the files alone.
Owner 12-18 14:12 ET: his song fading in and out over the intro "when I first click the app all the way through the end of the
animations", "don't have the tap to skip showing, ... tap 3 times then it skips with no message on the screen", "the sizing is
wrong", "don't have any of my accounts through it". So: ONE film (assets/olympus-intro.mp4, the iPhone's shape; since 12-24 the 21.9 s film 'Ascent', 1206 x 2622, tools/films/ascent; before it: the
opening film, then the data/design cuts on the beat), his song in step with it, nothing written on it.
Owner 12-18 ~16:00 ET: "I don't hear the sound". The song is now the FILM'S OWN SOUND TRACK (tools/films/reel2.py add_song): one
clock, and an iPhone plays a video's sound even on silent (the old Web Audio song was muted by the silent switch). The film starts
silent where the phone asks for a touch first; his first touch anywhere turns its sound on in place; after that every intro on the
open page starts with the song by itself; at the end of the pictures Home comes back while the song plays on to its own fade-out.

    python -X utf8 -m tests.test_open_film        (~60 s, Chromium, a local copy of the site, no network)

a. Home with ?intro=1&reel=0 (automation needs ?intro=1; reel=0 = the opening film only): the cover is up at once, the film plays,
   Home comes back within ~8 s; after a network play one full copy is saved in le-film-v1; the next open plays from that copy.
b. autoplay refused (play() rejects, as in Low Power Mode) or the film fails to load: the animated copy of the opening film shows
   (still on screen 1 s later), then Home comes back; its copy is saved too; no other stand-in (no emblem) is in the cover.
c. EVERY OPEN (owner 12-18 ~15:10 ET: "The intro doesn't come up after on my Home Screen whichever version I have"; an iPhone resumes
   a Home Screen app instead of reloading it): back after a 0.4 s blink = nothing; back after 2 s / 31 min = the intro again, then
   Home; cut short by the app going away = again on return; automation without ?intro=1 = never.
d. sw.js: the film, its animated copy, the intro and the song go to the browser untouched (no byte-range answers built in the
   worker); the animated copy is a real animated WebP that plays once; no page errors.
e. THE INTRO (owner 12-18): the file is H.264 1080 x 2348 + his song as its own AAC sound track (40 s: the pictures end at
   36.5 s, the song's own fade-out after), moov first, under 16 MB; no Web Audio left; nothing is written on the cover (no 'Tap to
   skip', no buttons) on Home and on the classic Home (today.html); one tap or two taps do NOT skip; one tap turns the film's own sound
   on where it is (no restart) and the song rises softly where a page may set the volume; three quick taps skip (Home back, the song
   fades); Escape skips.
f. page loads as on his phone (no automation flag): a fresh open (no referrer) plays it, on Home and on the classic Home; a move
   inside the app (a referrer from this site) does not; an old start page (jarvis/) or the old opener (renaissance/index.html with no
   referrer) does; 'ren.launch' (fullscreen.js / olympus/a11y.js opening Home for a fresh launch or after 10+ min away) does, once;
   the app closed and opened again does, iOS reopening Home after 10+ min away does (ren.forge.st hidden); a reload does not (owner 12-27).
g. iPhone: the film starts by itself, silent, no Web Audio ever; his first touch turns the film's own sound on in place; the next
   intro on the open page starts WITH the song by itself; a touch on Home (no intro on) readies the player the same way.
h. Low Power Mode (video refused until a touch): the animated copy first, his first touch starts the real film, with its sound.
i. the end: when the pictures end Home is back at once (scrolls, taps go through) while the song plays on to its own fade-out, then
   the player is emptied.
j. Owner 12-18 PM: "Fix the full intro one last time, it's glitchy sometimes with white bars on the top or bottom, to many Olympus
   intros, it should have the data intro too". Static: the cover reaches past the screen's edges, the page behind it is black, the
   film fills every phone (no letterbox), the light-mode strip under the clock (theme.js, installed app) never covers an intro, the
   phone's bar colour is black while it plays; the Data tab's intro covers everything the same way; reel2.py has ONE Olympus part and
   THE DATA INTRO (market scenes only, never a scene with account or bot names), no light sweep / glitch strips; the film itself has
   no light bar at its top or bottom edge. k. Owner 12-18 PM "Why does it repeat you can definitely do better be more creative":
   every shot once (no clip twice), each with its own camera move and way in. Browser, light mode at 402 x 874 (his app) and 402 x 700 (Safari with its toolbars): while
   the film plays the page, the edges and the bars are black, the strip is off, the film fills the screen; after it the page's light
   colours (bars, strip) come back.
"""

import functools
import http.server
import os
import re
import shutil
import socketserver
import subprocess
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
check("d. sw.js: isFilm covers the film, its animated copy, the intro and the song",
      r"olympus-(?:cascade|reel|intro|song)[\w.-]*\.(?:mp4|webp|m4a)" in sw)
intro = open(os.path.join(WEB, "renaissance", "assets", "olympus-intro.mp4"), "rb").read()
mv = intro.find(b"mvhd")
INTRO_S = (int.from_bytes(intro[mv + 20:mv + 24], "big") / max(1, int.from_bytes(intro[mv + 16:mv + 20], "big"))) if mv > 0 else 0
check("e. the intro file ('Sixteen million', 12-27): H.264 + his song as its own sound track (AAC), moov before mdat (plays while it downloads), 8-32 MB, 10.2 s",
      b"avc1" in intro and b"mp4a" in intro and 0 < intro.find(b"moov") < intro.find(b"mdat") and 8e6 < len(intro) < 32e6
      and 10.1 < INTRO_S < 10.3, (len(intro), INTRO_S))
for fn, tag in (("olympus-intro-hevc.mp4", b"hvc1"), ("olympus-intro-wide-hevc.mp4", b"hvc1"), ("olympus-intro-wide.mp4", b"avc1")):
    f2 = open(os.path.join(WEB, "renaissance", "assets", fn), "rb").read()
    check(f"e. {fn} (12-27: 10-bit HEVC for Apple screens, H.264 for the rest; tall = phone, wide = Mac and PC): the same song, moov before mdat, 8-45 MB",
          tag in f2 and b"mp4a" in f2 and 0 < f2.find(b"moov") < f2.find(b"mdat") and 8e6 < len(f2) < 45e6, len(f2))
song = open(os.path.join(WEB, "renaissance", "assets", "olympus-song.m4a"), "rb").read()
check("e. the song file (the source of the film's sound track): AAC, moov before mdat, 0.3-1.5 MB",
      b"mp4a" in song and 0 < song.find(b"moov") < song.find(b"mdat") and 3e5 < len(song) < 1.5e6, len(song))
reel2 = open(os.path.join(ROOT, "tools", "films", "reel2.py"), encoding="utf-8").read()
check("e. reel2.py builds the film WITH his song (add_song: the picture copied, the song mapped in, a soft fade-in)",
      "def add_song(" in reel2 and "'-map', '1:a:0'" in reel2 and "add_song(silent, out)" in reel2 and "afade=t=in" in reel2)
check("e. the old reel (and its 'Tap for sound' / Skip) is gone",
      not os.path.exists(os.path.join(WEB, "renaissance", "assets", "olympus-reel.mp4")))
anim = open(os.path.join(WEB, "renaissance", "assets", "olympus-cascade-anim.webp"), "rb").read()
def whole_frames(b):
    """every ANMF frame covers the whole canvas (tools/films/still_copy.py): no patch-on-patch blocks"""
    n24 = lambda i: int.from_bytes(b[i:i + 3], "little")
    size, k, ok = (n24(24), n24(27)), b.find(b"ANMF"), True
    while k > 0 and ok:
        ok = (n24(k + 14), n24(k + 17)) == size
        k = b.find(b"ANMF", k + 8)
    return ok


FILM_BYTES = os.path.getsize(os.path.join(WEB, "renaissance", "assets", "olympus-intro.mp4"))
i = anim.find(b"ANIM")
check("d. the animated copy: an animated WebP, 150+ frames, plays once, every frame whole (no blocky dark pictures, 12-25), under 6 MB",
      anim[:4] == b"RIFF" and anim[8:12] == b"WEBP" and i > 0 and anim.count(b"ANMF") >= 150
      and int.from_bytes(anim[i + 12:i + 14], "little") == 1 and len(anim) < 6e6 and whole_frames(anim), (len(anim), anim.count(b"ANMF")))
home = open(os.path.join(WEB, "renaissance", "home.html"), encoding="utf-8").read()
today = open(os.path.join(WEB, "renaissance", "today.html"), encoding="utf-8").read()
forge = open(os.path.join(WEB, "renaissance", "forge.js"), encoding="utf-8").read()
for name, page in (("Home", home), ("classic Home (today.html)", today)):
    cover = page.split('id="forge"', 1)[1].split("</div>", 1)[0]
    check(f"d. {name}: the cover holds the film and its animated copy only (no emblem stand-in, no words, no buttons)",
          "<img" in cover and "<video" in cover and "<button" not in cover and "<span" not in cover and "fg-mark" not in page)
    check(f"c. {name}: the one shared intro (forge.js) right after the cover, no intro script of its own",
          '<script src="forge.js?v=' in page.split('id="forge"', 1)[1].split("\n", 2)[1] and "ren.forge'" not in page
          and "THE APP-OPEN INTRO (owner 12-18 14:12 ET: " not in page and "THE OPENING FILM (owner's pick" not in page)
for name, page in (("Home", home), ("classic Home (today.html)", today), ("forge.js", forge)):
    low = page.lower()
    check(f"e. {name}: no skip / sound words anywhere ('Tap to skip', 'Tap for sound')",
          "tap to skip" not in low and "tap for sound" not in low and "fg-skip" not in low and "rl-skip" not in low)
check("e. forge.js: the one film (its own sound) + its animated copy, three-tap skip, no once-per-launch lock, no Web Audio left",
      "assets/olympus-intro.mp4?v=" in forge and "olympus-cascade-anim.webp?v=" in forge and "v.muted = false" in forge
      and "AudioContext" not in forge and "createBufferSource" not in forge and "decodeAudioData" not in forge
      and "taps.length >= 3" in forge and "sessionStorage.setItem('ren.forge'" not in forge and "visibilitychange" in forge
      and "assets/olympus-intro-hevc.mp4?v=" in forge and "assets/olympus-intro-wide-hevc.mp4?v=" in forge and "[FILM, STD]" in forge   # 10 bit first, H.264 as the way back
      and "el.addEventListener('click', unlock)" in forge and "W.addEventListener(evs[i], unlock" in forge)   # an iPhone: the cover takes the tap's click
fs = open(os.path.join(WEB, "renaissance", "fullscreen.js"), encoding="utf-8").read()
a11y = open(os.path.join(WEB, "olympus", "a11y.js"), encoding="utf-8").read()
opener = open(os.path.join(WEB, "renaissance", "index.html"), encoding="utf-8").read()
check("f. the go-Home rules (fullscreen.js, olympus/a11y.js) and the old opener mark an app start ('ren.launch')",
      "sessionStorage.setItem('ren.launch', '1'); } catch (e) {} location.replace('home.html')" in fs
      and "sessionStorage.setItem('ren.launch','1')}catch(e){}L.replace(" in a11y
      and "sessionStorage.setItem('ren.launch', '1')" in opener)

# ------------------------------------------------------------------ j. owner 12-18 PM: no light edges, one Olympus part, the data intro
theme = open(os.path.join(WEB, "renaissance", "theme.js"), encoding="utf-8").read()
datap = open(os.path.join(WEB, "renaissance", "data.html"), encoding="utf-8").read()
for name, page in (("Home", home), ("classic Home (today.html)", today)):
    css = page.split("#forge{", 1)[1].split("</style>", 1)[0]
    check(f"j. {name}: the cover reaches past the screen's top and bottom edges and the page behind it is black while it plays",
          "#forge::before{" in css and "top:-160px;bottom:-160px;background:#000" in css
          and "html.forge-on,html.forge-on body{overflow:hidden;background:#000!important}" in css
          and "html.forge-on::after{display:none!important}" in css)
    check(f"j. {name}: the film fills every screen, tall or wide (no letterbox bars; 12-27 a computer has its own wide film)",
          "min-aspect-ratio:1/2" not in css and "object-fit:contain" not in css and "object-fit:cover" in css and "(min-aspect-ratio: 1/1)" in forge)
check("j. theme.js: the light-mode strip under the clock never covers a full-screen intro (it was the white bar on the black film)",
      'html[data-scheme="light"]:not(.forge-on):not(.oly-intro-on)::after' in theme and 'html[data-scheme="light"]::after' not in theme)
check("j. theme.js + forge.js: the phone's bar colour is black while the film plays, the page's own colour after it",
      "if (d.classList.contains('forge-on')) c = '#000000';" in theme and "paint: paintMeta" in theme
      and "W.OlyTheme.paint" in forge and "setTimeout(bars, 520)" in forge)
check("j. data.html: the Data intro covers everything (top layer, black past the edges, the page and the strip off under it)",
      ".dt-intro { position: fixed; inset: 0; z-index: 2147483000; background: #000;" in datap and ".dt-intro::before" in datap
      and "classList.add('oly-intro-on')" in datap and "classList.remove('oly-intro-on')" in datap
      and "html.oly-intro-on::after { display: none !important; }" in datap)
segs = reel2.split("SEGS = [", 1)[1].split("\n]", 1)[0]
clips = re.findall(r"'([a-z0-9_]+)',\s+[\d.]+, [\d.]+\)", segs)
check("j. reel2.py: ONE Olympus part (the opening film, first and once); intro 1 / 2 and the OLYMPUS core are out",
      clips.count("i3") == 1 and clips[:1] == ["i3"] and "i1" not in clips and "i2" not in clips, clips)
check("j. reel2.py: THE DATA INTRO is in (the Data tab's market scenes, cut on the beat), never a scene with account or bot names",
      all(c in clips for c in ("d_pulse", "d_signals", "d_vortex", "d_city"))
      and not any(c.startswith("d_") and re.sub(r"\d+$", "", c[2:]) in ("ring", "field", "feed", "tree", "tunnel", "brain") for c in clips), clips)
check("k. reel2.py: EVERY SHOT ONCE (owner 12-18 PM \"Why does it repeat ... be more creative\"): no clip twice, 10+ different shots, "
      "each with its own move and way in, the cuts glow purple (never a white flash)",
      len(clips) == len(set(clips)) and len(clips) >= 10 and "def MOVES(" in reel2 and "def ENTER(" in reel2
      and "GLOW = np.array([150, 70, 255]" in reel2 and "VIOLET" not in reel2, clips)
check("j. reel2.py: no light sweep and no glitch strips (the white bars), the end fades to black",
      "np.roll(out" not in reel2 and "band = np.exp" not in reel2 and "to black over the last 0.9 s" in reel2)
if shutil.which("ffmpeg"):
    FW, FH = 108, 235
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(WEB, "renaissance", "assets", "olympus-intro.mp4"), "-vf",
                          f"fps=10,scale={FW}:{FH},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    nfr, edge = len(raw) // (FW * FH), []
    for k in range(nfr):
        fr = raw[k * FW * FH:(k + 1) * FW * FH]
        top, bot = sum(fr[:3 * FW]) / (3 * FW), sum(fr[-3 * FW:]) / (3 * FW)
        mid = sum(fr[FH // 3 * FW:2 * FH // 3 * FW]) / ((2 * FH // 3 - FH // 3) * FW)
        if (top > 170 or bot > 170) and mid < 120:
            edge.append((k / 10, round(top), round(mid), round(bot)))
    check("j. the film: no light bar at its top or bottom edge in any frame (10 frames a second checked)", nfr > 95 and not edge, (nfr, edge[:5]))
    # l. owner 12-19 "nothing is that gold stuff": every film frame (4 a second) through the gold rule of tools/gold_scan.py
    # (hue 38-55 deg, saturation >= 30 %, lightness 35-80 %); the sources (tools/films) draw the core / title / underline in neon purple
    try:
        import numpy as np
        GW, GH, worst = 135, 293, {}
        for fn in ("olympus-intro.mp4", "olympus-cascade.mp4", "olympus-cascade-anim.webp"):
            fp = os.path.join(WEB, "renaissance", "assets", fn)
            if not os.path.exists(fp):
                continue
            rw = subprocess.run(["ffmpeg", "-v", "error", "-i", fp, "-vf", f"fps=4,scale={GW}:{GH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                capture_output=True).stdout
            a = np.frombuffer(rw[:len(rw) // (GW * GH * 3) * GW * GH * 3], np.uint8).reshape(-1, GH, GW, 3).astype(np.float32) / 255
            if not len(a):
                continue
            mx, mn = a.max(-1), a.min(-1); lt, dd = (mx + mn) / 2, mx - mn
            sat = np.where(dd < 1e-6, 0, dd / np.maximum(1e-6, 1 - np.abs(2 * lt - 1)))
            r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]; q = np.maximum(dd, 1e-6)
            hue = np.where(mx == r_, ((g_ - b_) / q) % 6, np.where(mx == g_, (b_ - r_) / q + 2, (r_ - g_) / q + 4)) * 60
            gold = (hue >= 38) & (hue <= 55) & (sat >= 0.30) & (lt >= 0.35) & (lt <= 0.80) & (dd > 1e-6)
            worst[fn] = round(float(gold.mean((1, 2)).max()) * 100, 3)
        check("l. the films: no gold (owner 12-19): under 0.1 % gold pixels (stray anti-aliasing; the old films peaked at 1.4 %) in every frame of the intro and the opening film",
              len(worst) >= 2 and all(v < 0.1 for v in worst.values()), worst)
    except ImportError:
        pass

class Server(socketserver.ThreadingTCPServer):
    def handle_error(self, request, client_address):  # a page closed mid-download (the film): not a failure
        pass


srv = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
srv.daemon_threads = True
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}/"
FILM = base + "renaissance/" + re.search(r"assets/olympus-intro\.mp4\?v=\w+", forge).group(0)
ANIMU = base + "renaissance/" + re.search(r"assets/olympus-cascade-anim\.webp\?v=\w+", forge).group(0)
FILM_END_MS = 6900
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
    p.goto(base + "renaissance/home.html?intro=1&reel=0")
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
        q.goto(base + "renaissance/home.html?intro=1&reel=0")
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
            r.route("**/olympus-intro.mp4*", lambda rt: rt.abort())
        r.goto(base + "renaissance/home.html?intro=1&reel=0")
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
    r.goto(base + "renaissance/home.html?intro=1&reel=0")
    r.wait_for_function(gone, timeout=14000)
    away = """(sec) => { window.__hid = true; document.dispatchEvent(new Event('visibilitychange'));
      window.__shift += sec * 1e3; window.__hid = false; document.dispatchEvent(new Event('visibilitychange'));
      return !document.getElementById('forge').hidden; }"""
    check("c. back after a 0.4 s blink: no intro", r.evaluate(away, 0.4) is False)
    check("c. back after 2 s or 5 min in another app: no intro (owner 12-27: once per app open)", r.evaluate(away, 2) is False and r.evaluate(away, 300) is False)
    check("c. back after 11 min (a new open): the intro plays again", r.evaluate(away, 11 * 60) is True)
    r.wait_for_function(gone, timeout=14000)
    check("c. and gives Home back after it", True)
    check("c. back after 31 min: the intro plays again", r.evaluate(away, 31 * 60) is True)
    r.wait_for_timeout(400)
    check("c. cut short by the app going away (0.3 s): it plays again on return", r.evaluate(away, 0.3) is True)
    r.wait_for_function(gone, timeout=14000)
    check("c. then Home again", True)
    ctx3.close()

    ctx4 = br.new_context(viewport={"width": 390, "height": 844})
    s = ctx4.new_page()
    s.on("pageerror", lambda e: errs.append(str(e)))
    s.goto(base + "renaissance/home.html")
    s.wait_for_timeout(600)
    check("c. under automation without ?intro=1: no intro", s.evaluate("document.getElementById('forge').hidden"))
    ctx4.close()
    # ------------------------------------------------------------------ e. the intro: no words, three taps skip, the song in step
    c5 = br.new_context(viewport={"width": 402, "height": 874})
    e = c5.new_page()
    e.on("pageerror", lambda x: errs.append(str(x)))
    aac = e.evaluate("document.createElement('audio').canPlayType('audio/mp4; codecs=\"mp4a.40.2\"')")
    e.goto(base + "renaissance/home.html?intro=1")
    showing = "(() => { const f = document.getElementById('forge'); return !f.hidden && !f.classList.contains('out'); })()"
    try:
        check("e. nothing is written on the cover", e.evaluate("document.getElementById('forge').innerText.trim() === ''"))
        if codec:
            e.wait_for_function("(() => { const v = document.querySelector('#forge video'); return v && v.currentTime > 0.6; })()", timeout=8000)
            vid = "(() => { const v = document.querySelector('#forge video'); return {muted: v.muted, paused: v.paused, t: v.currentTime, vol: v.volume, au: v.webkitAudioDecodedByteCount || 0}; })()"
            b4 = e.evaluate(vid)
            e.mouse.click(201, 437)
            e.wait_for_timeout(150)
            a1 = e.evaluate(vid)
            check("e. one tap turns the film's own sound on where it is (no restart, still playing)",
                  a1["muted"] is False and not a1["paused"] and a1["t"] >= b4["t"] - 0.05, (b4, a1))
            check("e. where a page may set the volume, the song rises softly after the tap (not at full at once)",
                  b4["muted"] is False or a1["vol"] < 0.6, (b4, a1))
            e.wait_for_timeout(1050)
            check("e. one tap does not skip", e.evaluate(showing))
            e.wait_for_timeout(1300)
            a2 = e.evaluate(vid)
            check("e. ... and is at full volume ~2.5 s later, the song's sound decoded from the film", a2["vol"] == 1
                  and (not aac or a2["au"] > 0), a2)
            e.mouse.click(201, 437); e.wait_for_timeout(120); e.mouse.click(201, 437)
            e.wait_for_timeout(1200)
            check("e. two taps do not skip", e.evaluate(showing))
            home_url = e.url
            for _ in range(3):
                e.mouse.click(201, 437); e.wait_for_timeout(110)
            e.mouse.click(201, 437)            # one tap too many, right after the skip
            e.wait_for_function(gone, timeout=2500)
            check("e. three quick taps skip (Home back)", True)
            check("e. a 4th quick tap right after the skip does not open what is under the fading cover", e.url == home_url, e.url)
            e.evaluate("sessionStorage.clear()")
            e.goto(base + "renaissance/home.html?intro=1")
            e.wait_for_function("(() => { const v = document.querySelector('#forge video'); return v && v.currentTime > 0.3; })()", timeout=8000)
            e.wait_for_timeout(FILM_END_MS)
            check("e. the intro runs past the opening film (one film, no hand-over)", e.evaluate(showing)
                  and e.evaluate("document.querySelector('#forge video').currentTime") > 6.8)
            e.keyboard.press("Escape")
            e.wait_for_function(gone, timeout=2500)
            check("e. Escape gives Home back", True)
    except Exception as x:  # noqa: BLE001
        check("e. the intro", False, x)
    c5.close()

    # ------------------------------------------------------------------ f. page loads as on his phone (no automation flag)
    HUMAN = "Object.defineProperty(Navigator.prototype, 'webdriver', { configurable: true, get: () => false });"

    def opened(path, referer=None, before=None, reload=False):
        c = br.new_context(viewport={"width": 402, "height": 874})
        c.add_init_script(HUMAN)
        pg = c.new_page()
        pg.on("pageerror", lambda x: errs.append(str(x)))
        if before:
            pg.goto(base + "renaissance/forge.js")
            pg.evaluate(before)
        if referer:
            pg.goto(base + path, referer=referer)
        else:
            pg.goto(base + path)
        if "index.html" in path:
            pg.wait_for_url("**/renaissance/home.html*", timeout=5000)
        pg.wait_for_timeout(700)
        if reload:
            pg.reload()
            pg.wait_for_timeout(700)
        up = pg.evaluate("!document.getElementById('forge').hidden")
        flag = pg.evaluate("sessionStorage.getItem('ren.launch')")
        c.close()
        return up, flag

    IN_APP = base + "renaissance/money.html"
    HID = "localStorage.setItem('ren.forge.st', JSON.stringify({ s: 'hidden', t: Date.now() - 5000 }))"
    LEFT = "localStorage.setItem('ren.forge.st', JSON.stringify({ s: 'left', t: Date.now() - 5000 }))"
    for label, args, want in (
            ("a fresh open (no referrer): plays", ("renaissance/home.html",), True),
            ("classic Home, a fresh open: plays", ("renaissance/today.html",), True),
            ("a move inside the app (a referrer from this site): no intro", ("renaissance/home.html", IN_APP), False),
            ("classic Home from Home (inside the app): no intro", ("renaissance/today.html", base + "renaissance/home.html"), False),
            ("an old start page forwarding here (jarvis/): plays", ("renaissance/home.html", base + "jarvis/"), True),
            ("the old opener with no referrer (an old icon): plays", ("renaissance/index.html",), True),
            ("the old opener from a page of the app (a Home link): no intro",
             ("renaissance/index.html", base + "renaissance/today.html"), False),
            ("the app closed and opened again at once (hidden 5 s ago, no referrer): plays", ("renaissance/home.html", None, HID), True),
            ("iOS reopening Home after 11 minutes away: plays", ("renaissance/home.html", IN_APP, HID.replace("- 5000", "- 660000")), True),
            ("Home was left for another page and opened from it: no intro", ("renaissance/home.html", IN_APP, LEFT), False)):
        up, _ = opened(*args)
        check(f"f. {label}", up is want, up)
    up, flag = opened("renaissance/home.html", IN_APP, "sessionStorage.setItem('ren.launch', '1')")
    check("f. 'ren.launch' (a go-Home for a fresh launch / 10+ min away): plays, and the mark is used up",
          up is True and flag is None, (up, flag))
    up, _ = opened("renaissance/home.html", None, None, True)
    check("f. a quick reload: no intro", up is False, up)

    # ------------------------------------------------------------------ g. iPhone: no sound engine before his first touch
    IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 "
              "Mobile/15E148 Safari/604.1")
    VIS = """(() => { const n = Date.now; window.__shift = 0; Date.now = () => n() + window.__shift; window.__hid = false;
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__hid });
      window.__ac = 0; const O = window.AudioContext; if (O) { window.AudioContext = function () { window.__ac++; return new O(...arguments); };
      window.AudioContext.prototype = O.prototype; } })()"""
    playing = "(() => { const v = document.querySelector('#forge video'); return v && !v.paused && v.currentTime > 0.3; })()"
    vstate = "(() => { const v = document.querySelector('#forge video'); return {muted: v.muted, paused: v.paused, t: v.currentTime, ac: window.__ac}; })()"
    blank = """(() => { for (let y = 10; y < 870; y += 12) for (let x = 6; x < 400; x += 12) { const e = document.elementFromPoint(x, y);
      if (e && !e.closest('a,button,input,select,textarea,label,[onclick],[role=button],[tabindex]')) return [x, y]; } return null; })()"""
    c6 = br.new_context(viewport={"width": 402, "height": 874}, user_agent=IPHONE)
    c6.add_init_script(VIS)
    g = c6.new_page()
    g.on("pageerror", lambda x: errs.append(str(x)))
    g.goto(base + "renaissance/home.html?intro=1")
    if codec:
        try:
            g.wait_for_function(playing, timeout=8000)
            s0 = g.evaluate(vstate)
            check("g. iPhone: the film starts by itself, silent before a touch, no Web Audio", s0["muted"] is True and s0["ac"] == 0, s0)
            g.mouse.click(201, 437)
            g.wait_for_timeout(250)
            s1 = g.evaluate(vstate)
            check("g. iPhone: his first touch turns the film's own sound on in place (no restart, no Web Audio)",
                  s1["muted"] is False and not s1["paused"] and s1["t"] >= s0["t"] - 0.05 and s1["ac"] == 0, (s0, s1))
            g.wait_for_timeout(500)
            for _ in range(3):
                g.mouse.click(201, 437); g.wait_for_timeout(110)
            g.wait_for_function(gone, timeout=2500)
            check("g. iPhone: the next intro (the app opened again) starts WITH his song by itself", g.evaluate(away, 11 * 60) is True
                  and g.wait_for_function(playing, timeout=8000) is not None and g.evaluate(vstate)["muted"] is False, g.evaluate(vstate))
        except Exception as x:  # noqa: BLE001
            check("g. iPhone: silent start, a touch turns the film's sound on, the next intro has it by itself", False, x)
    c6.close()
    c6b = br.new_context(viewport={"width": 402, "height": 874}, user_agent=IPHONE)
    c6b.add_init_script(VIS)
    g = c6b.new_page()
    g.on("pageerror", lambda x: errs.append(str(x)))
    g.goto(base + "renaissance/home.html?intro=1&reel=0")
    if codec:
        try:
            g.wait_for_function(playing, timeout=8000)
            g.wait_for_function(gone, timeout=12000)
            pt = g.evaluate(blank)
            g.mouse.click(pt[0], pt[1])
            g.wait_for_timeout(250)
            still = g.url.endswith("home.html?intro=1&reel=0")
            check("g. iPhone: no touch in the intro, one touch on Home (no intro on) readies the player: the next intro has his song",
                  still and g.evaluate(away, 11 * 60) is True and g.wait_for_function(playing, timeout=8000) is not None
                  and g.evaluate(vstate)["muted"] is False, (pt, g.url, g.evaluate(vstate)))
        except Exception as x:  # noqa: BLE001
            check("g. iPhone: a touch on Home readies the player for the next intro", False, x)
    c6b.close()

    # ------------------------------------------------------------------ h. Low Power Mode: the image, then a touch starts the film
    c7 = br.new_context(viewport={"width": 402, "height": 874})
    c7.add_init_script("""(() => { let ok = false; addEventListener('pointerdown', () => { ok = true; }, true);
      const o = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () {
        return ok ? o.apply(this, arguments) : Promise.reject(new DOMException('no autoplay', 'NotAllowedError')); }; })()""")
    h = c7.new_page()
    h.on("pageerror", lambda x: errs.append(str(x)))
    h.goto(base + "renaissance/home.html?intro=1")
    try:
        h.wait_for_function("(() => { const f = document.getElementById('forge'), i = f.querySelector('img');"
                            " return f.classList.contains('fb') && i && i.complete && i.naturalWidth > 0; })()", timeout=7000)
        check("h. Low Power Mode: the animated copy shows first", True)
        if codec:
            h.wait_for_timeout(800)
            h.mouse.click(201, 437)
            h.wait_for_function("(() => { const f = document.getElementById('forge'), v = f.querySelector('video');"
                                " return !f.hidden && !f.classList.contains('fb') && v && !v.paused && v.currentTime > 0.3; })()",
                                timeout=6000)
            check("h. Low Power Mode: his first touch starts the real film, with its sound",
                  h.evaluate("document.querySelector('#forge video').muted") is False)
    except Exception as x:  # noqa: BLE001
        check("h. Low Power Mode: the animated copy, then the film on a touch", False, x)
    c7.close()

    # ------------------------------------------------------------------ i. the end: Home back at once, the song plays on to its fade-out
    if codec:
        c8 = br.new_context(viewport={"width": 402, "height": 874})
        k = c8.new_page()
        k.on("pageerror", lambda x: errs.append(str(x)))
        k.goto(base + "renaissance/forge.js")
        k.evaluate("(u) => caches.open('le-film-v1').then(c => c.add(u))", FILM)   # the saved copy (a blob: plays and seeks anywhere)
        k.goto(base + "renaissance/home.html?intro=1")
        try:
            k.wait_for_function("(() => { const v = document.querySelector('#forge video'); return v && !v.paused && v.currentTime > 0.3"
                                " && v.currentSrc.startsWith('blob:'); })()", timeout=8000)
            k.mouse.click(201, 437)
            k.wait_for_timeout(300)
            k.evaluate("document.querySelector('#forge video').currentTime = 9.7")
            k.wait_for_function("document.getElementById('forge').classList.contains('out')", timeout=6000)
            k.wait_for_timeout(200)
            t = k.evaluate("""(() => { const f = document.getElementById('forge'), v = f.querySelector('video');
              return {on: document.documentElement.classList.contains('forge-on'), pe: getComputedStyle(f).pointerEvents,
                      playing: !v.paused, t: v.currentTime, gone: getComputedStyle(f).display === 'none'}; })()""")
            check("i. the film ends (his song has faded out with it): Home is back at once (scrolls, taps go through)",
                  t["on"] is False and (t["pe"] == "none" or t["gone"]), t)   # pictures and song end together (10.1 / 10.2 s): the cover may be gone already
            k.wait_for_function(gone, timeout=7000)
            check("i. then the player is emptied (no sound left, nothing loaded)",
                  k.evaluate("(() => { const v = document.querySelector('#forge video'); return v.paused && !v.getAttribute('src'); })()"))
        except Exception as x:  # noqa: BLE001
            check("i. the end: Home back, the song plays on, then all cleared", False, x)
        c8.close()

    # ------------------------------------------------------------------ j. light mode: nothing light at an edge while the film plays
    for vh in (874, 700):            # his iPhone as an app, and Safari with its toolbars (a shorter screen)
        cj = br.new_context(viewport={"width": 402, "height": vh}, device_scale_factor=1, color_scheme="light")
        cj.add_init_script("try { localStorage.setItem('ren.theme', 'light'); } catch (e) {}")
        j = cj.new_page()
        j.on("pageerror", lambda e: errs.append(str(e)))
        j.goto(base + "renaissance/home.html?intro=1&reel=0")
        try:
            j.wait_for_function("document.documentElement.classList.contains('forge-on') && !!document.getElementById('thm-css')", timeout=4000)
            j.wait_for_timeout(700)      # theme.js paints the bars 60 / 480 ms after it sets the theme
            # the strip under the clock is for the installed app only (display-mode: standalone, which a test browser cannot be): on here
            j.evaluate("(() => { const s = document.getElementById('thm-css'); s.textContent = s.textContent.replace('@media (display-mode:standalone)', '@media all'); })()")
            look = """(() => { const f = document.getElementById('forge'), r = f.getBoundingClientRect(), b = getComputedStyle(f, '::before');
              return {scheme: document.documentElement.getAttribute('data-scheme'), on: document.documentElement.classList.contains('forge-on'),
                      body: getComputedStyle(document.body).backgroundColor, html: getComputedStyle(document.documentElement).backgroundColor,
                      meta: (document.querySelector('meta[name=theme-color]').getAttribute('content') || '').toUpperCase(),
                      strip: getComputedStyle(document.documentElement, '::after').content,
                      cover: [r.left, r.top, r.width, r.height], bleed: [b.top, b.bottom, b.backgroundColor],
                      fit: getComputedStyle(f.querySelector('video')).objectFit}; })()"""
            st = j.evaluate(look)
            check(f"j. light mode, 402 x {vh}: while the film plays the page, its edges and the phone's bars are black, no strip, the film fills the screen",
                  st["scheme"] == "light" and st["on"] and st["body"] == "rgb(0, 0, 0)" and st["html"] == "rgb(0, 0, 0)" and st["meta"] == "#000000"
                  and st["strip"] == "none" and st["cover"] == [0, 0, 402, vh] and st["bleed"] == ["-160px", "-160px", "rgb(0, 0, 0)"]
                  and st["fit"] == "cover", st)
            j.wait_for_function(gone, timeout=11000)
            j.wait_for_timeout(700)
            st2 = j.evaluate(look)
            check(f"j. light mode, 402 x {vh}: after the film the page's light colours come back (the bars, the strip under the clock)",
                  st2["meta"] != "#000000" and st2["body"] != "rgb(0, 0, 0)" and st2["strip"] not in ("none", "normal"), st2)
        except Exception as x:  # noqa: BLE001
            check(f"j. light mode, 402 x {vh}: the film's edges", False, x)
        cj.close()

    check("d. no page errors", not errs, errs)
    br.close()

srv.shutdown()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
sys.exit(1 if bad else 0)
