"""Data room (night-1217-dataroom; the owner's 12-14 reference edit: "all the data, the cool shit together ... look real, how it's moving"):
renaissance/dataroom.html + dataroom/core.js + one module per scene (dataroom/s_*.js), fed by nq/dataroom.json (tools/dataroom_build.py),
the site's own JSON and the PC's live report (ren-live.js). Opens from Trading and the Data tab.

    python -X utf8 -m tests.test_dataroom          (static ~1 s; the browser part ~1-2 min under the lock when run by tests/run_area.py)

a. static: the builder writes bars / sessions / levels from data/ (futures only); the page loads hud.css + dataroom.css + main.js and has the
   back link, the play button (aria-pressed) and the scene dots; every scene in main.js ORDER exists, exports default {id = its file name,
   title, kicker, hud, build}; no scene uses Math.random / Date.now / performance.now / new Date (the film is frame-exact); no hidden bot
   name, no CDN; Trading and the Data tab link the room.
b. browser 390 x 844 (?rec=1, software GL): window.F renders every scene with 0 page errors, each scene draws light (not a black frame),
   its caption is filled (not "waiting for data" when its data file exists) and the numbers row never overflows the screen.
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
DR = os.path.join(REN, "dataroom")
check = AK.check


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


def order():
    m = re.search(r"const ORDER = \[([^\]]*)\]", read(DR, "main.js"))
    return re.findall(r"'(s_\w+)'", m.group(1)) if m else []


def static_checks():
    r = subprocess.run([sys.executable, "tools/dataroom_build.py"], cwd=ROOT, capture_output=True, text=True)
    check("a. tools/dataroom_build.py runs", r.returncode == 0, r.stderr[-300:])
    d = json.load(open(os.path.join(AK.WEB, "nq", "dataroom.json"), encoding="utf-8"))
    check("a. dataroom.json: 1-minute + 5-minute bars, 20 sessions, levels", len(d["nq1"]["t"]) >= 500 and len(d["nq5"]["t"]) >= 200
          and 5 <= len(d["sessions"]) <= 20 and len(d["levels"]) >= 6, [len(d["nq1"]["t"]), len(d["nq5"]["t"]), len(d["sessions"])])
    s = d["sessions"][-2]
    check("a. a session's value area sits inside its range (POC between VAL and VAH)", s["l"] <= s["val"] <= s["poc"] <= s["vah"] <= s["h"] + 5, s)
    check("a. futures only (data/ NQ / ES csv, no Yahoo, no CFD)", "yahoo" not in json.dumps(d).lower() and "dukascopy" not in json.dumps(d).lower())
    r2 = subprocess.run([sys.executable, "tools/dataroom_build.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    check("a. --check says ok right after a build", r2.returncode == 0 and "ok" in r2.stdout, r2.stdout)

    html, css, core, main = read(REN, "dataroom.html"), read(DR, "dataroom.css"), read(DR, "core.js"), read(DR, "main.js")
    check("a. the page loads hud.css, dataroom.css and main.js", all(x in html for x in ("hud.css", "dataroom/dataroom.css", "dataroom/main.js")))
    check("a. back to Data (its room in rooms.js), play button with aria-pressed, scene dots", 'class="dr-back" href="data.html"' in html and 'aria-pressed' in html and 'id="drDots"' in html)
    check("a. only the vendored three.js + addons (no CDN)", not re.search(r"https?://", core + main) and "three.module.min.js" in core)
    names = order()
    check("a. main.js lists the scenes in the edit's order (pulse first)", len(names) >= 8 and names[0] == "s_pulse", names)
    bad = []
    for n in names:
        p = os.path.join(DR, n + ".js")
        if not os.path.exists(p):
            bad.append(n + ": missing")
            continue
        js = read(p)
        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)
        if not re.search(r"export default \{", js) or not re.search(r"id: '%s'" % n[2:], js):
            bad.append(n + ": no export default {id}")
        for k in ("hud(", "build(", "title:", "kicker:"):
            if k not in js:
                bad.append(n + ": no " + k)
        for k in ("Math.random", "Date.now", "performance.now", "new Date("):
            if k in code:
                bad.append(n + ": uses " + k)
        if re.search(r"blitz", js, re.I):
            bad.append(n + ": names a hidden bot")
        if re.search(r"https?://", code):
            bad.append(n + ": outside host")
    check("a. every scene module keeps the contract (deterministic, no hidden bot, no outside host)", not bad, bad)
    check("a. reduced motion: one still per scene in the JS, no flash in the CSS", "S.off" in core and "prefers-reduced-motion" in css)
    check("a. Trading links the room (first screen + Everything list)", read(REN, "trading.html").count('href="dataroom.html"') >= 2)
    check("a. the Data tab links the room", 'href="dataroom.html"' in read(REN, "data.html"))
    # owner 12-18 "The effects should not show any of my balances / to pass numbers. Only the dashboards itself should show it": the room
    # (the Data intro) loads no account money; trades read in R; the scenes' import tag moves with them (bump_versions misses the template)
    sc = {f: read(DR, f) for f in ("s_ring.js", "s_field.js", "s_tree.js", "s_feed.js", "s_tunnel.js", "s_pulse.js")}
    check("a. no account money in the room: no account rows loaded, no $ start / to pass card, no live $ total, the last call in R",
          "D.accounts = [];" in core and "accounts: [] })" in core and "D.accounts = (m.accounts" not in core and "D.accounts.push(" not in core
          and "H.usd(main.start" not in sc["s_field.js"] and "live booked" not in sc["s_tree.js"] and "H.usd(lv.usd" not in sc["s_tree.js"] and "liveUsd" not in sc["s_tree.js"]
          and "usd2(" not in sc["s_feed.js"] and "H.usd(usd, true)" not in sc["s_tunnel.js"] and "Account balances" not in sc["s_ring.js"])
    check("a. the scenes' own import tag is past v2 (the money-free scenes reach phones that cached the old ones)",
          (m := re.search(r"import\(`\./\$\{f\}\.js\?v=(\d+)`\)", main)) is not None and int(m.group(1)) >= 3, m and m.group(0))
    check("a. ship.py rebuilds dataroom.json", "tools/dataroom_build.py" in read(ROOT, "tools", "ship.py"))
    check("a. the Reel is the intro: plays by itself on the first open of the app, ONCE (owner 12-22 'one time only': renaissance/once.js "
          "'reel:dataroom', never again on a Back or a back/forward return); three quick taps skip it, "
          "a touch or swipe does not, and nothing on screen says skip (owner 12-18: the Reel button hides while it plays, never 'Skip')",
          'id="drReel"' in html and ".dr-reeling" in css and "'dr.reel'" not in core and not re.search(r"pageshow[^\n]*startReel", core)
          and all(k in core for k in ("function startReel", "function endReel", "S.reel) endReel()", "W.OlyOnce.first('reel:dataroom')",
                                      "if (rq === '1' || INTRO || (rq !== '0' && !want && !rm && !S.off && fresh())) startReel();",
                                      "if (!S.reel && S.playing) stopPlay();", "taps.length >= 3) { taps = []; endReel(); }", "rb.textContent = 'Reel';"))
          and "'Skip'" not in core and ".dr-reeling .dr-play, .dr-reeling .dr-reel { visibility: hidden; }" in css)
    check("a. quality: every scene draws into a multisampled half-float target (MSAA 4x); a GPU without it, lite or ?msaa=0 go without",
          all(k in core for k in ("getInternalformatParameter", "samples: S.lite ? 0 : S.msaa", "new EffectComposer(r, rt)", "antialias: false",
                                  "function setMsaa")))
    check("a. projected labels never run off the screen (flip to the other side of the dot, else slide in)",
          "function fitLabel" in core and "fitLabel(l, x)" in core)
    dh = read(os.path.dirname(DR), "data.html") if os.path.exists(os.path.join(os.path.dirname(DR), "data.html")) else ""
    # 12-25 (owner "I love those new dashboard intros replace all of those"): the Data tab opens with its film; the room keeps its reel
    check("a. the dashboard's Data tab opens with its film: a full-screen frame of intros/film.html?f=data, told when it is done, never stuck; the room keeps its intro mode",
          all(k in dh for k in ("intros/film.html?f=data", "class=\"t-obsidian dt hud\"", "'intro-done'", "e.origin !== location.origin",
                                "navigator.webdriver", "setTimeout(end, 9000)"))
          and all(k in core for k in ("const INTRO = Q.get('intro') === '1'", "introSay('intro-start')", "introSay('intro-done')",
                                      "if (INTRO && !S.reel) introSay('intro-done')")))
    check("a. the intro fills a phone screen: while the reel plays each portrait scene is lifted to the middle and pushed in, then eases back",
          all(k in core for k in ("const REEL_FILL", "function fillCam", "fillCam(b, i,", "b._fill = S.reel || LOOK ? 1",
                                  "cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert()")))
    check("a. 'vs close' = the session right before the price's own (never a 2-day jump)",
          "function refClose" in core and "prevWeekday" in core and "D.priceRef" in read(DR, "s_pulse.js"))
    pw = read(DR, "panels.js") if os.path.exists(os.path.join(DR, "panels.js")) else ""
    check("a. the cards wall draws only what a scene passes in (no fetch, no made-up numbers)",
          pw and "fetch(" not in pw and not re.search(r"https?://|Math.random|Date.now", re.sub(r"/\*.*?\*/|//[^\n]*", "", pw, flags=re.S)))
    return names


def lit(png_bytes):
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes)).convert("L").resize((130, 280))
    px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
    return sum(1 for v in px[:170 * 130 // 1] if v > 40) / (170 * 130)      # the upper 60 % (the HUD text lives below)


def browser_checks(names):
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844)
            p.goto(origin + "/renaissance/dataroom.html?rec=1&seg=2")
            p.wait_for_function("window.READY === true", timeout=90000)
            film = p.evaluate("window.FILM")
            check("b. the film lists every scene", film and len(film["seq"]) == len(names), film)
            low, empty, wide, offscreen = [], [], [], []
            for k, sid in enumerate(film["seq"] if film else []):
                p.evaluate("(t) => window.F(t)", k * film["seg"] + 1.2)
                shot = p.screenshot()
                v = lit(shot)
                if v < 0.02:
                    low.append([sid, round(v, 3)])
                cap = p.evaluate("(id) => (document.querySelector('#dr-' + id + ' [data-cap]') || {}).textContent || ''", sid)
                if not cap or cap == "waiting for data":
                    empty.append(sid)
                w = p.evaluate("(id) => Math.max(...[...document.querySelectorAll('#dr-' + id + ' .dr-num')].map((e) => e.getBoundingClientRect().right), 0)", sid)
                if w > 390.5:
                    wide.append([sid, w])
                cut = p.evaluate("""(id) => [...document.querySelectorAll('#dr-' + id + ' .dr-tag')].filter((t) => getComputedStyle(t).opacity !== '0')
                    .map((t) => t.querySelector('span').getBoundingClientRect()).filter((r) => r.width && (r.left < -0.5 || r.right > 390.5))
                    .map((r) => [Math.round(r.left), Math.round(r.right)])""", sid)
                if cut:
                    offscreen.append([sid, cut])
            check("b. every scene draws light in the upper screen (no black frame)", not low, low)
            check("b. every caption is filled from real data", not empty, empty)
            check("b. the numbers row stays inside 390 px", not wide, wide)
            check("b. every projected label stays inside the 390 px screen", not offscreen, offscreen)
            room = json.load(open(os.path.join(AK.WEB, "nq", "dataroom.json"), encoding="utf-8"))
            ref = p.evaluate("[window.DR.D.priceLive, window.DR.D.priceRef]")
            prev = [x for x in room["sessions"] if x["d"] < room["sessions"][-1]["d"]]
            want = prev[-1]["c"] if prev and prev[-1]["n"] >= 200 else None
            check("b. 'vs close' compares with the session right before (repo price) or the PC's own prior bar (live)",
                  ref[0] or ref[1] == want or (want is None and ref[1] is None), [ref, want])
            real = [e for e in errs if "404" not in e and "Failed to load resource" not in e]
            check("b. 0 page errors across the film", not real, real[:4])
            p.goto(origin + "/renaissance/dataroom.html?rec=1&reel=1")
            p.wait_for_function("window.READY === true", timeout=90000)
            rf = p.evaluate("window.FILM")
            check("b. the reel film: every scene on the clip's rhythm, about 8 s", rf and len(rf["seq"]) == len(names) and 5 <= rf["secs"] <= 11, rf)
            p.goto(origin + "/renaissance/dataroom.html?reel=1")
            p.wait_for_function("window.DR && window.DR.S.reel && window.DR.S.reel.seq", timeout=90000)
            n_reel = p.evaluate("window.DR.S.reel.seq.length")
            p.wait_for_function("window.DR && !window.DR.S.reel", timeout=90000)
            after = p.evaluate("[document.documentElement.classList.contains('dr-reeling'), document.getElementById('drReel').textContent]")
            check("b. the live reel plays every scene, then hands back to the feed", n_reel == len(names) and after == [False, "Reel"], [n_reel, after])
            # fix wave 12-22 (owner: "one time only"): the reel plays on the FIRST plain open of an app open, not when he comes back to
            # the room in the same app open; a new app open (renaissance/once.js = sessionStorage, cleared here) plays it again
            opened = []
            p.evaluate("sessionStorage.clear()")
            p.goto(origin + "/renaissance/dataroom.html")
            p.wait_for_function("window.DR && window.DR.S.reel", timeout=90000)
            opened.append(p.evaluate("[!!window.DR.S.reel, document.documentElement.classList.contains('dr-reeling'), window.DR.S.msaa]"))
            p.goto(origin + "/renaissance/dataroom.html")
            p.wait_for_function("window.DR && window.DR.S", timeout=90000)
            p.wait_for_timeout(1500)
            again = p.evaluate("[!!window.DR.S.reel, document.documentElement.classList.contains('dr-reeling')]")
            p.evaluate("sessionStorage.clear()")
            p.goto(origin + "/renaissance/dataroom.html")
            p.wait_for_function("window.DR && window.DR.S.reel", timeout=90000)
            opened.append(p.evaluate("[!!window.DR.S.reel, document.documentElement.classList.contains('dr-reeling'), window.DR.S.msaa]"))
            check("b. the intro plays on the first open of an app open, not again in the same app open, and again on a new app open",
                  all(o[0] and o[1] for o in opened) and again == [False, False], [opened, again])
            # owner 12-18 "don't have the tap to skip showing ... if I tap 3 times then it skips": no Skip on screen, a tap or a double tap
            # leave the reel playing (this open), three quick taps end it (a fresh open: tapped on the first scene, the lightest here, so this
            # machine's software GL still delivers the taps well under 450 ms apart), and the feed scrolls as before once it is over
            p.wait_for_function("window.DR && window.DR.S.reel && window.DR.S.reel.t0", timeout=90000)
            shown = p.evaluate("""() => [getComputedStyle(document.getElementById('drReel')).visibility,
              [...document.querySelectorAll('body *')].filter((e) => { const cs = getComputedStyle(e); return cs.visibility !== 'hidden' && cs.display !== 'none'
                && /skip/i.test([...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ') + (e.getAttribute('aria-label') || '')); }).length]""")
            p.touchscreen.tap(195, 500)
            p.wait_for_timeout(600)
            p.touchscreen.tap(195, 500)
            p.touchscreen.tap(195, 500)
            p.wait_for_timeout(600)
            still = p.evaluate("!!window.DR.S.reel")
            p.evaluate("sessionStorage.clear()")             # a new app open: the reel plays again (once.js)
            p.goto(origin + "/renaissance/dataroom.html")
            p.wait_for_function("window.DR && window.DR.S.reel && window.DR.S.reel.t0", timeout=90000)
            p.evaluate("window.__pd = []; document.addEventListener('pointerdown', (e) => window.__pd.push(Math.round(e.timeStamp)), true)")
            t0 = time.time()
            for _ in range(3):
                p.touchscreen.tap(195, 500)
            try:
                p.wait_for_function("!window.DR.S.reel", timeout=3000, polling=30)
                gone = time.time() - t0
            except Exception:
                gone = None
            pd = p.evaluate("window.__pd")
            p.wait_for_timeout(500)
            before = p.evaluate("document.getElementById('drScroll').scrollTop")
            p.evaluate("document.getElementById('drScroll').scrollBy(0, innerHeight)")
            p.wait_for_timeout(900)
            after2 = p.evaluate("[document.getElementById('drScroll').scrollTop, getComputedStyle(document.getElementById('drScroll')).overflowY, document.getElementById('drReel').textContent, getComputedStyle(document.getElementById('drReel')).visibility]")
            check("b. the reel shows no Skip (its button hidden), a tap and a double tap leave it playing, three quick taps end it, then the feed scrolls and the button says Reel",
                  shown == ["hidden", 0] and still and gone is not None and gone < 1.6 and after2[0] > before and after2[1] == "auto" and after2[2] == "Reel" and after2[3] == "visible",
                  (shown, still, gone and round(gone, 2), [b - a for a, b in zip(pd, pd[1:])], before, after2))
            # the dashboard's Data tab (owner 12-17 "the data doesn't have it still when I open data"; 12-25 the new film): over data.html, then gone
            p.goto(origin + "/renaissance/data.html?intro=1")
            p.wait_for_function("(() => { const f = document.querySelector('#dtIntro iframe'); try { return !!(f && f.contentWindow.__intro"
                                " && f.contentWindow.__intro.t0); } catch (e) { return false; } })()", timeout=90000)
            p.wait_for_function("!document.getElementById('dtIntro')", timeout=60000)
            back = p.evaluate("!!document.querySelector('.dt-room') && !!document.querySelector('.tabbar')")
            check("b. the Data tab plays its film full screen, then hands the Data page back", back, back)
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    scenes = static_checks()
    if "--static" not in sys.argv:
        browser_checks(scenes)
    AK.finish()
