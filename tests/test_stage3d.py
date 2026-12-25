"""DASH 3D (night-dash3dA 2026-12-07, owner: "tons of stuff 3D, every dashboard, things spinning, moving, all the effects"): the 3D scenes on
Home (gate/temple3d.js), Money (business/vault3d.js on index.html + mffu.html), Kalshi (kalshi/k8orb3d.js) and NQ (nq/deck3d.js), all on the one
engine room olympus/stage3d.js (+ stage3d.css).

  a. static: lazy (each page adds the kit after its load event, never an eager tag), three only from ../jarvis/, no network / storage writes / markup
     from data in the scenes, the kit's rules (LITE / 3D Off / ?3d=off / no WebGL -> 2D, reduced motion -> still, off screen / hidden tab -> stop,
     low FPS -> step down, lost context -> 2D), the data hooks the scenes read (mffu:load, money:accounts, kalshi:k8), NQ: a new file + one line only
  b. Chromium 390 x 844: each scene builds (3D), draws the page's own numbers (never invented), LITE = the 2D picture with the same numbers,
     reduced motion = a few frames then still, no console error
    python -X utf8 -m tests.test_stage3d            (--static: part a only)
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
W = AK.WEB
SCENES = {"gate": "gate/temple3d.js", "money": "business/vault3d.js", "kalshi": "kalshi/k8orb3d.js", "nq": "nq/deck3d.js"}
PAGES = {"gate/index.html": "gate/temple3d.js", "business/mffu.html": "vault3d.js",
         "kalshi/index.html": "kalshi/k8orb3d.js"}   # 12-25 (team wave): nq/index.html keeps ONE effect, the cinema; its deck3d strip is no longer loaded


def strip(js):
    return re.sub(r"/\*.*?\*/", "", re.sub(r"(?m)^\s*//.*$", "", js), flags=re.S)


def test_static():
    kit, css = AK.read(os.path.join(W, "olympus", "stage3d.js")), AK.read(os.path.join(W, "olympus", "stage3d.css"))
    check("a. the files: olympus/stage3d.js + stage3d.css and the 4 scenes", kit and css and all(os.path.exists(os.path.join(W, p)) for p in SCENES.values()))
    k = strip(kit)
    check("a. the kit: three only from ../jarvis/three.module.min.js (dynamic import, only when the box is near: IntersectionObserver), on idle",
          re.findall(r"import\(([^)]*)\)", k) == ["THREE_URL"] and "'../jarvis/three.module.min.js'" in k and "IntersectionObserver" in k and "requestIdleCallback" in k)
    check("a. the kit: LITE / 3D Off / ?3d=off / no WebGL = the 2D fallback; reduced motion = still; hidden tab / off screen = no frame; lost context = 2D",
          "O.fx() === 'off'" in k and "O.lite()" in k and "j === 'off'" in k and "j === 'low'" in k and "q('3d') === 'off'" in k and "fallback('nowebgl')" in k
          and "prefers-reduced-motion: reduce" in k and "D.hidden" in k and "webglcontextlost" in k and "fallback('lost')" in k)
    check("a. the kit: auto step-down on low FPS (pixel ratio 1 under 40 fps, a 30 fps cap under 24, a still frame under 15), never before 2 s",
          "S.fps < 40 && S.dpr > 1" in k and "S.cap = 30" in k and "'still:fps'" in k and "t > 2" in k)
    check("a. the kit: the phone's tilt only when the browser already sends it (no permission prompt), else the pointer",
          "deviceorientation" in k and "requestPermission" not in k and "pointermove" in k)
    bad = {}
    for name, p in list(SCENES.items()) + [("kit", "olympus/stage3d.js")]:
        js = strip(AK.read(os.path.join(W, p)))
        hits = [x for x in (r"\bfetch\(", r"XMLHttpRequest", r"WebSocket", r"sendBeacon", r"https?://", r"\.innerHTML", r"insertAdjacentHTML", r"document\.write",
                            r"\beval\(", r"new Function", r"localStorage\.setItem", r"sessionStorage", r"\bimport\(") if re.search(x, js)]
        if name == "kit":
            hits = [h for h in hits if h != r"\bimport\("]
        if hits:
            bad[name] = hits
    check("a. the scenes: no network, no storage writes, no markup from data (textContent only), three only through the kit", not bad, bad)
    lazy = {}
    for page, scene in PAGES.items():
        html = AK.read(os.path.join(W, page))
        m = re.search(r"<script>addEventListener\('load',\s?function[^\n]*night-dash3dA[^\n]*</script>", html)
        lazy[page] = bool(m) and "stage3d.js?v=" in m.group(0) and scene in m.group(0) and "stage3d.css?v=" in m.group(0) and not re.search(r"<script[^>]+src=\"[^\"]*(stage3d|temple3d|vault3d|k8orb3d|deck3d)", html)
    check("a. lazy: each page adds the kit + its scene after its load event (one inline line), never an eager tag", all(lazy.values()), lazy)
    bj = AK.read(os.path.join(W, "business", "business.js"))
    lazy["business/index.html (business.js)"] = "addEventListener('load', vault3d)" in bj and "'vault3d.js?v=" in bj and "'../olympus/stage3d.js?v=" in bj
    check("a. lazy (Money home): business.js adds the kit + the vault after the load event (the page's block budget has no room for an inline line)", lazy["business/index.html (business.js)"])
    nq = AK.read(os.path.join(W, "nq", "index.html"))
    check("a. NQ: the desk no longer loads the strip (one effect: the cinema); it is still built by nq/deck3d.js (before #tradesCard), never edits the cinema / todaycore",
          "night-dash3dA" not in nq and "deck3d.js" not in nq and "deck3d" not in AK.read(os.path.join(W, "nq", "cinema.js")) and "insertBefore(sec, before)" in AK.read(os.path.join(W, "nq", "deck3d.js")))
    biz = AK.read(os.path.join(W, "business", "index.html")) + AK.read(os.path.join(W, "business", "mffu.html"))
    check("a. Money: the vault's box has its height from the first paint (no jump), on both pages",
          biz.count('id="vault3d"') == 2 and biz.count('class="mv3d-stage"') == 2 and biz.count("height:230px") == 2)
    check("a. the data hooks: mffu.js 'mffu:load' (MFFU_PAGE.last), dashkit.js 'money:accounts' (MONEY_DASH.last), kalshi.js 'kalshi:k8' (KALSHI_K8, legs with the price p)",
          "new CustomEvent('mffu:load')" in AK.read(os.path.join(W, "business", "mffu.js"))
          and "window.MONEY_DASH.last = m ||" in AK.read(os.path.join(W, "business", "dashkit.js"))
          and "new CustomEvent('kalshi:k8')" in AK.read(os.path.join(W, "kalshi", "kalshi.js")) and "p: b ? num(b[3]) : null" in AK.read(os.path.join(W, "kalshi", "kalshi.js")))
    check("a. OLYMPUS NIGHT colours in the scenes (violet 9d59ee, gold f1c14b, mint 77db89), the Gate's scene in ES5",
          all("9d59ee" in AK.read(os.path.join(W, p)) and "f1c14b" in AK.read(os.path.join(W, p)) for p in SCENES.values())
          and not [x for x in (r"=>", r"\blet\s", r"\bconst\s", r"`") if re.search(x, strip(AK.read(os.path.join(W, SCENES["gate"]))))])


def state(p, hook):
    return p.evaluate(f"() => window['{hook}'] ? window['{hook}'].state() : null")


def wait_mode(p, hook, ms=40000):
    try:
        p.wait_for_function(f"() => window['{hook}'] && !/^(wait|loading)$/.test(window['{hook}'].state().mode)", timeout=ms, polling=300)
    except Exception:
        pass
    return state(p, hook)


def scroll(p, sel):
    p.evaluate("(s) => { const e = document.querySelector(s); if (e) e.scrollIntoView({ block: 'center' }); }", sel)


def test_page():
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            # Money (My MFFU Accounts): the vault draws MFFU_PAGE.last's accounts, the same names and balances
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(f"{origin}/business/mffu.html", wait_until="load")
            p.wait_for_function("window.MFFU_PAGE && window.MFFU_PAGE.ready", timeout=30000)
            p.wait_for_timeout(1500); p.evaluate("document.getElementById('vault3d').open = true"); scroll(p, "#vault3d")
            st = wait_mode(p, "MONEY_VAULT3D")
            m = p.evaluate("() => ({ v: MONEY_VAULT3D.model().list.map((a) => [a.name, a.bal]), c: MFFU_PAGE.last.accounts.filter((a) => a.chip.cls !== 'plan').slice(0, 6).map((a) => [a.name, a.money.balance]) })")
            check("b. Money vault (mffu.html): 3D built, the towers = the page's own accounts (names + balances), no console error",
                  st and st["mode"] in ("3d", "still:fps") and m["v"] == m["c"] and not errs, (st, m, errs[:2]))
            scroll(p, "#vault3d"); p.wait_for_timeout(1200)
            AK.shot(p, "dash3d_mffu")
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, lite=True)
            p.goto(f"{origin}/business/mffu.html", wait_until="load")
            p.wait_for_function("window.MFFU_PAGE && window.MFFU_PAGE.ready", timeout=30000)
            p.wait_for_timeout(1500); p.evaluate("document.getElementById('vault3d').open = true"); scroll(p, "#vault3d")
            st = wait_mode(p, "MONEY_VAULT3D")
            n = p.evaluate("() => [document.querySelectorAll('#vault3d .mv3d-bar').length, MONEY_VAULT3D.model().list.length, !document.querySelector('#vault3d canvas')]")
            check("b. Money vault LITE: the 2D bars (one per account, the same model), no WebGL canvas", st and st["mode"].startswith("2d") and n[0] == n[1] and n[2], (st, n))
            ctx.close()
            # Kalshi: the orb draws kalshi.js's K8 legs
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(f"{origin}/kalshi/", wait_until="load")
            p.wait_for_timeout(2500); scroll(p, "#k8fx")
            st = wait_mode(p, "KALSHI_ORB3D")
            legs = p.evaluate("() => [KALSHI_ORB3D.legs().length, (window.KALSHI_K8 && KALSHI_K8.legs || []).length, document.querySelector('#k8fx').getAttribute('data-s3d')]")
            check("b. Kalshi orb: 3D built over the 2D orb, one bar per K8 leg kalshi.js drew, no console error",
                  st and st["mode"] in ("3d", "still:fps") and legs[0] == legs[1] and legs[2] == "3d" and not errs, (st, legs, errs[:2]))
            AK.shot(p, "dash3d_kalshi")
            ctx.close()
            # NQ: the strip reads NQ_DECK's accounts and the drawn trade rows
            ctx, p, errs, seen, off = AK.page(br, origin, reduced=True)
            p.goto(f"{origin}/nq/", wait_until="load")
            p.wait_for_timeout(3000)
            p.evaluate("() => { document.getElementById('tradesMore').open = true; }")   # 12-25: the desk no longer loads the strip itself: add it here, in its open fold
            p.add_style_tag(url=f"{origin}/olympus/stage3d.css"); p.add_script_tag(url=f"{origin}/olympus/stage3d.js"); p.add_script_tag(url=f"{origin}/nq/deck3d.js")
            scroll(p, "#deck3d")
            st = wait_mode(p, "NQ_DECK3D")
            m = p.evaluate("() => [NQ_DECK3D.model().trades.length, Math.min(10, document.querySelectorAll('#trades li.trade').length), NQ_DECK3D.model().accts.length]")
            check("b. NQ deck, reduced motion: a still 3D frame (a few frames, then nothing moves), one bar per drawn trade row, no console error",
                  st and st["still"] and st["frames"] <= 6 and m[0] == m[1] and not errs, (st, m, errs[:2]))
            ctx.close()
            # Home: one temple per tile, its glow = the tile's live line
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(f"{origin}/gate/?intro=0&mode=terminal", wait_until="load")
            p.wait_for_timeout(2500); scroll(p, "#arenas")
            st = wait_mode(p, "GATE_TEMPLES")
            if st and st.get("mode") == "art":
                # day-art 2026-12-07 (owner: "looks like play-doh"): the painted Home (gate/art.css) stands the 3D temples down: a painted
                # picture per group instead (olympus/art/tile_*.webp), no overlay over the links
                t = p.evaluate("() => [document.querySelectorAll('.gt3d').length, document.querySelectorAll('#arenas img.ga-tile').length]")
                check("b. Home temples: the painted look stands them down (no 3D overlay), one painted picture per group instead, no console error",
                      t[0] == 0 and t[1] == 8 and not errs, (st, t, errs[:2]))
            else:
                t = p.evaluate("() => [GATE_TEMPLES.tones(), [...document.querySelectorAll('#arenas .g-arena')].map((a) => { const l = document.getElementById('arena-' + a.dataset.arena); const c = l ? l.className : ''; return /\\bup\\b/.test(c) ? 'up' : /\\bdown\\b/.test(c) ? 'down' : /\\bwarn\\b/.test(c) ? 'warn' : ''; }), getComputedStyle(document.querySelector('.gt3d')).pointerEvents]")
                check("b. Home temples: 3D built, one block per tile, each glow = the tile's live line, the overlay takes no taps (tiles stay links)",
                      st and st["mode"] in ("3d", "still:fps") and len(t[0]) == 6 and t[0] == t[1] and t[2] == "none" and not errs, (st, t, errs[:2]))

            AK.shot(p, "dash3d_gate")
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    test_static()
    if "--static" not in sys.argv:
        test_page()
    AK.finish()
