"""The dashboard intros (owner 2026-12-17: "I also want an intro specific to each dashboard ... a really well made one for planner,
Jarvis, and trading"; 12-18 "one of the dashboards doesn't have an intro": Money and Agency too): renaissance/intro.js plays one of
renaissance/intros/*.html full screen over Trading, Planner, the JARVIS tab (more.html), Money and Agency the first time the tab opens
after the app starts (Money + Agency share intros/dash-kit.js: raw WebGL, no three.js). Static checks only (about 1 s):

    python -X utf8 -m tests.test_dash_intros

Owner 2026-12-25: "Okay I love those new dashboard intros replace all of those": Trading, Data, JARVIS, Planner and Money now play the five
films (assets/olympus-intro-tab-<tab>.mp4 through intros/film.html); Agency keeps its own drawn intro. Part g checks them.
a. each tab page loads intro.js?v= right at the top of <body> (not deferred, so the cover is up before the first paint) with a
   data-intro that exists and its own data-intro-id; nothing else loads intro.js.
b. intro.js: listens only to its own frame on this origin, gives the page back (3.5 s no start, 9 s cap), plays once per launch
   (sessionStorage), and stays off for Reduce Motion, framed pages, test browsers, offline and ?intro=0.
c. every intro (intros/*.html + the kits): only local files (no outside host but the planner's Google font), says intro-start / intro-done to location.origin,
   never loads theme.js (the theme comes from the page as ?theme=), no hidden bot name, no account-like number, no secrets.
d. under a film the page's own endless motion holds still (renaissance/hud.js loops, the JARVIS HUD): one frame, then nothing till the end.
e. no account money in a film (owner 2026-12-18: "The effects should not show any of my live balances / to pass numbers. Only the dashboards
   itself should show it."): no intro or kit formats dollars, Trading draws no progress arc, Money no total / rows / payout beat,
   Agency no first-year beat, the JARVIS kit hands the film no account arcs.
f. the silent skip (owner 2026-12-18: "anywhere in intros don't have the tap to skip showing, have a thing if I tap 3 times then it skips
   with no message on the screen showing"): static, no kit or intro page makes a Skip button or says "tap to skip" (the frame titles too),
   each kit (and the opener, the Data room reel, the NQ deck film, the Home film) counts three quick taps (450 ms apart at most, all inside
   1 s) on pointerdown only; browser (390x844, touch), one intro per kit that plays in this checkout: nothing visible says skip, one tap
   and a double tap leave it playing, three quick taps end it at once.

    python -X utf8 -m tests.test_dash_intros [--static]      (the browser part about 1 min)
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
REN = os.path.join(AK.WEB, "renaissance")
WIRED = {"trading.html": "trading", "planner.html": "planner", "more.html": "jarvis", "money.html": "money"}      # not Agency: since 12-28 it opens on the page itself (owner: "forget all of those intros for now"); checked under e.
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")   # the planner's own font (Inter), as on the planner page
MATH = {"4294967296", "2147483000", "171217", "300000"}                 # 2^32 (the seeded random), a top z-index, a random seed, 5 min in ms: not account numbers


def read(*p):
    with open(os.path.join(REN, *p), encoding="utf-8") as f:
        return f.read()


def static():
    for page, iid in WIRED.items():
        h = read(page)
        m = re.search(r'<body[^>]*>\s*<script src="intro\.js\?v=\w+" data-intro="(intros/[\w-]+\.html)(\?[\w=&-]*)?" data-intro-id="([\w-]+)"></script>', h)
        check(f"a. {page}: intro.js?v= first thing in <body>, not deferred, data-intro = an intro that exists, id '{iid}', loaded once",
              m and os.path.isfile(os.path.join(REN, m.group(1))) and m.group(3) == iid and h.count('src="intro.js') == 1, m.groups() if m else None)
    others = [f for f in os.listdir(REN) if f.endswith(".html") and f not in WIRED and 'src="intro.js' in read(f)]
    check("a. no other page loads intro.js (the Data tab keeps its own film)", not others, others)

    js = read("intro.js")
    check("b. intro.js: only its own frame on this origin is heard; intro-start / intro-done; the page back after 3.5 s without a start, 9 s at most",
          "e.source !== fr.contentWindow" in js and "e.origin !== location.origin" in js and "'intro-start'" in js and "'intro-done'" in js
          and "3500" in js and "9000" in js and "innerHTML" not in js)
    check("b. intro.js: once per launch (sessionStorage 'oly.intro.<id>'), off for ?intro=0, Reduce Motion, framed, test browsers, offline, the still tier",
          "sessionStorage" in js and "'oly.intro.'" in js and "intro=([01])" in js and "prefers-reduced-motion: reduce" in js and "navigator.webdriver" in js
          and "navigator.onLine === false" in js and "framed" in js and "OlyPerf" in js)

    files = sorted(f for f in os.listdir(os.path.join(REN, "intros")) if f.endswith((".html", ".js")))
    bad = []
    for f in files:
        t = read("intros", f)
        hosts = sorted(u for u in set(re.findall(r"https?://[^\s\"'`)<>]+", t)) - {"http://www.w3.org/2000/svg"} if not u.startswith(FONTS))
        if hosts:
            bad.append((f, "host", hosts[:3]))
        if "theme.js" in t:
            bad.append((f, "theme.js"))
        long_numbers = set(re.findall(r"(?<![\w.#-])\d{6,}(?![\w-])", t)) - MATH
        if re.search(r"blitz", t, re.I) or long_numbers or re.search(r"(api[_-]?key|token|password)\s*[:=]\s*['\"]\w", t, re.I):
            bad.append((f, "private"))
    kits = [f for f in files if f.endswith("-kit.js")]
    says = all("location.origin" in read("intros", k) and "intro-done" in read("intros", k) for k in kits)
    check(f"c. the intros ({len(files)} files, {len(kits)} kits): local files only (+ the Google font), intro-start / intro-done to location.origin, no theme.js, nothing private",
          len(kits) == 4 and says and not bad, bad[:6])

    # 12-18: the page's own endless motion holds still under the film (one frame drawn, then nothing until the film ends), so the film
    # gets the phone's frames: the HUD kit's loops (Money's particle wave) and the JARVIS HUD on the JARVIS tab; the class going away wakes them
    hud = read("hud.js")
    with open(os.path.join(AK.WEB, "jarvis", "hud.js"), encoding="utf-8") as f:
        jh = f.read()
    check("d. under a film the page's loops hold (renaissance/hud.js: own loop + OlyPerf's; jarvis/hud.js): oly-intro-on read, one frame drawn, its end wakes them",
          "oly-intro-on" in hud and "s.drawn && held()" in hud and "if (drawn && held()) return;" in hud and "MutationObserver" in hud
          and "oly-intro-on" in jh and "H.frames && held()" in jh and "attributeFilter: ['data-scheme', 'class']" in jh)


def no_money():
    """e. the films show no account money: names and states only; the dashboards show the numbers."""
    files = sorted(f for f in os.listdir(os.path.join(REN, "intros")) if f.endswith((".html", ".js")))
    bad = []
    for f in files:
        t = read("intros", f)
        hits = re.findall(r"\b(?:usd|money)\s*\(|['\"`]\$['\"`]\s*\+|\$\{\s*(?:[\w.]+\.)?(?:profit|room|toGo|balance|total|firstYear|forecast)\b", t)
        if hits:
            bad.append((f, hits[:3]))
    tc, ma, ag, jk = read("intros", "trading-c.html"), read("intros", "money-a.html"), read("intros", "agency-a.html"), read("intros", "jarvis-kit.js")
    check(f"e. no account money in any film ({len(files)} files): nothing formats dollars or prints profit / room / to-go / balance / totals",
          not bad, bad[:6])
    check("e. Trading: each light says its state only (no profit / room words) and draws no progress arc",
          "fr = null" in tc and "const words = st.w;" in tc and "b.profit" not in tc and "b.room" not in tc)
    check("e. Money: no total, no per-account values, no payout beat; names only from the page's own file",
          "numA" not in ma and "payGL" not in ma and "F.money" not in ma and "fincore" not in ma and "return { items: items.slice(0, 6), n: items.length }" in ma)
    check("e. Agency: no first-year / forecast beat", "const tB4 = null;" in ag and "AG.money" not in ag)
    check("e. Agency: the one-trade page opens on itself, no intro (owner 12-28: \"forget all of those intros for now\")", "intro.js" not in read("agency.html"))
    check("e. JARVIS kit: no account arcs, balance or to-go handed to the film", "d.arcs" not in jk and "F.lit" not in jk and "F.atlas" not in jk)


TABS = ("trading", "data", "jarvis", "planner", "money")


def films():
    """g. the five dashboard films: every file there and right, every tab wired to its own, the player's rules (owner 12-25)."""
    fh, fg = read("intros", "film.html"), read("forge.js")
    for t in TABS:
        page = {"jarvis": "more.html"}.get(t, t + ".html")
        a = os.path.join(REN, "assets", f"olympus-intro-tab-{t}")
        mp4, webp = open(a + ".mp4", "rb").read(), open(a + ".webp", "rb").read()
        mv = mp4.find(b"mvhd")
        secs = int.from_bytes(mp4[mv + 20:mv + 24], "big") / max(1, int.from_bytes(mp4[mv + 16:mv + 20], "big"))
        said = float(re.search(rf"SECS = \{{[^}}]*\b{t}: ([\d.]+)", fh).group(1))
        check(f"g. {t}: {page} plays its own film; H.264, no sound track, starts while it downloads, 4-5 s, under 6 MB; the still-phone copy plays once, under 5 MB",
              f"intros/film.html?f={t}" in read(page) and b"avc1" in mp4 and b"mp4a" not in mp4 and 0 < mp4.find(b"moov") < mp4.find(b"mdat")
              and 4 <= secs <= 5 and abs(secs - said) < 0.06 and len(mp4) < 6e6 and webp[8:12] == b"WEBP" and webp.count(b"ANMF") >= 120
              and int.from_bytes(webp[webp.find(b"ANIM") + 12:webp.find(b"ANIM") + 14], "little") == 1 and len(webp) < 5e6,
              (round(secs, 2), said, len(mp4), len(webp), webp.count(b"ANMF")))
    vs = lambda t: re.search(r"\{ trading: (\d+), data: (\d+), jarvis: (\d+), planner: (\d+), money: (\d+) \}", t).groups()
    check("g. the player and Home's save-ahead (forge.js TABS) name the same cut of every film", vs(fh) == vs(fg), (vs(fh), vs(fg)))
    check("g. the player: only its own origin hears it, saved copy first, refused video = the animated image, a stall / leaving the app ends it, three quick taps, nothing says skip",
          fh.count("location.origin") >= 1 and "'le-film-v1'" in fh and "NotAllowedError" in fh and "visibilitychange" in fh and "end('stall')" in fh
          and "> 450" in fh and "> 1000" in fh and "taps.length >= 3" in fh and "isPrimary === false" in fh and "Tap to" not in fh)
    check("g. a film's cover is black from the tap to the fade, past the screen's edges (intro.js is-film)",
          "is-film" in read("intro.js") and "top:-160px;bottom:-160px" in read("intro.js"))


def films_browser():
    """g. browser: each tab opens on its film, the film reaches its end, the page is back; one tap leaves it playing, three end it."""
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for t in TABS:
                page = {"jarvis": "more.html"}.get(t, t + ".html")
                ctx, p, errs, _seen, _off = AK.page(br, origin)
                p.goto(f"{origin}/renaissance/{page}?intro=1", wait_until="commit")
                on = "document.documentElement.classList.contains('oly-intro-on')"
                fr = None
                for _ in range(200):
                    fr = next((f for f in p.frames if "intros/film.html" in f.url), None)
                    if fr:
                        break
                    p.wait_for_timeout(50)
                try:
                    fr.wait_for_function("window.__intro", timeout=6000, polling=30)
                    by = fr.evaluate("window.__intro.by")
                    p.touchscreen.tap(195, 422)
                    p.wait_for_timeout(700)
                    still = p.evaluate(on)
                    if t in ("data", "money"):                       # two of them skipped with three quick taps, the others to the end
                        for _ in range(3):
                            p.touchscreen.tap(195, 422)
                        p.wait_for_function(f"!({on})", timeout=1500, polling=30)
                    else:
                        p.wait_for_function(f"!({on})", timeout=9000, polling=30)
                    try:
                        p.wait_for_function("!document.querySelector('.oly-intro, .dt-intro')", timeout=5000, polling=30)      # gone by itself; how fast depends on the machine (no graphics card here: 1-2 s)
                    except Exception:
                        pass
                    left = p.evaluate("document.querySelectorAll('.oly-intro, .dt-intro').length")
                    check(f"g. {t}: the film plays ({by}), one tap leaves it on, it ends and the page is back with nothing left over", still and left == 0, (still, left))
                except Exception as e:
                    check(f"g. {t}: the film plays and gives the page back", False, str(e)[:200])
                ctx.close()
    finally:
        srv.shutdown()


def silent_skip():
    """f. static: no Skip anywhere in the intros, three quick taps in every player."""
    kits = {k: read("intros", k) for k in ("dash-kit.js", "trading-kit.js", "planner-kit.js", "jarvis-kit.js")}
    pages = sorted(f for f in os.listdir(os.path.join(REN, "intros")) if f.endswith(".html"))
    code = lambda t: re.sub(r"(?m)^\s*//.*$", "", re.sub(r"/\*.*?\*/|<!--.*?-->", "", t, flags=re.S))   # what runs / shows, not the notes
    shows = [f for f in pages + list(kits) if re.search(r"textContent\s*=\s*['\"]Skip|tap to skip|>\s*Skip\s*<|aria-label', 'Skip", code(read("intros", f)), re.I)]
    check(f"f. no Skip button and no 'tap to skip' in any intro or kit ({len(pages)} pages, {len(kits)} kits)", not shows, shows)
    three = [k for k, t in kits.items() if not ("> 450" in t and "> 1000" in t and ("taps.length >= 3" in t or "taps.length < 3" in t)
                                                and "'pointerdown'" in t and "isPrimary === false" in t)]
    check("f. every kit skips on three quick taps (pointerdown, 450 ms apart at most, all inside 1 s, a second finger is no tap)", not three, three)
    clicks = [k for k, t in kits.items() if re.search(r"(?:root|UI\.root)\.addEventListener\('(?:click|pointerdown)', (?:onSkip|\(\) => (?:finish|end)\(true\))\)", t)]
    check("f. no kit skips on a single tap any more", not clicks, clicks)
    touch = all(x in kits["dash-kit.js"] + kits["trading-kit.js"] for x in ("#di { position: fixed; inset: 0; overflow: hidden; will-change: opacity; touch-action: manipulation;",
                                                                             "transition: opacity .25s ease-out; touch-action: manipulation; }"))
    check("f. the tap surfaces never zoom on a double tap (touch-action manipulation / none)",
          touch and "touch-action:manipulation" in kits["planner-kit.js"] and "touch-action: none" in kits["jarvis-kit.js"])
    js, dh, idx = read("intro.js"), read("data.html"), read("index.html")
    check("f. the frames say no skip: intro.js titles its frame 'Intro', data.html 'Data intro', and both frame boxes take no double-tap zoom",
          "fr.title = 'Intro';" in js and "fr.title = 'Data intro';" in dh and "skip" not in (js + dh).lower().replace("olyintro = { skip: end }", "")
          .replace("nothing on screen says skip", "").replace("three quick taps skip silently", "") and "touch-action:manipulation" in js and "touch-action: manipulation" in dh)
    core, css = read("dataroom", "core.js"), read("dataroom", "dataroom.css")
    check("f. the Data room reel: no Skip on its button (hidden while it plays), a touch / swipe never ends it, three quick taps do; the feed holds still under it",
          "'Skip'" not in core and "rb.textContent = 'Reel';" in core and "if (!S.reel && S.playing) stopPlay();" in core and "taps.length >= 3) { taps = []; endReel(); }" in core
          and ".dr-reeling .dr-play, .dr-reeling .dr-reel { visibility: hidden; }" in css and ".dr-reeling .dr-scroll { overflow-y: hidden; touch-action: none; }" in css)
    check("f. the opener (renaissance/index.html): no 'Tap to skip' hint, three quick taps or a key end it, no tap's click opens a door",
          "Tap to skip" not in idx and "ri-skip" not in idx and "ri-skip" not in read("pulse.css") and "addEventListener('pointerdown', tap, true)" in idx
          and "if (taps.length >= 3) skip(); else eatClick();" in idx)
    with open(os.path.join(AK.WEB, "nq", "x-film.js"), encoding="utf-8") as f:
        xf = f.read()
    with open(os.path.join(AK.WEB, "olympus", "supercore.js"), encoding="utf-8") as f:
        sc = f.read()
    check("f. the NQ deck film and the Home film draw no 'TAP TO SKIP'; three quick taps skip them (pointerdown only, no click)",
          all("TAP TO SKIP'" not in t and "el.addEventListener('pointerdown', tap);" in t and "addEventListener('click', skip)" not in t
              and "if (taps.length >= 3) { taps = []; skip(e); }" in t for t in (xf, sc)))


# one wired intro per kit that plays in this checkout (money-a needs money/truth.json, which only the PC publishes: it ends at once here)
PLAY = ()      # 12-25: the kits' own pages are retired (the films took their place); 12-28: Agency has no intro either (owner: "forget all of those intros for now")
ENDED = """() => { const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === 'Play again');
  if (!b) return false; const cs = getComputedStyle(b); return !b.hidden && cs.display !== 'none' && cs.visibility !== 'hidden'; }"""
SAYS_SKIP = """() => [...document.querySelectorAll('body *')].filter((e) => { const cs = getComputedStyle(e);
    return cs.display !== 'none' && cs.visibility !== 'hidden' && e.getClientRects().length; })
  .filter((e) => /skip/i.test([...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ') + ' '
    + (e.getAttribute('aria-label') || '') + ' ' + (e.getAttribute('title') || ''))).map((e) => e.tagName + '#' + e.id + '.' + e.className)"""


def silent_skip_browser():
    """f. browser: per kit, nothing on screen says skip, one tap leaves the film playing, three quick taps end it at once."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        check("f. browser part skipped: no Playwright", True)
        return
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for iid in PLAY:
                ctx, p, errs, _seen, _off = AK.page(br, origin)
                p.goto(f"{origin}/renaissance/intros/{iid}.html?theme=dark")
                try:
                    p.wait_for_function("window.__intro && window.__intro.t0 > 0", timeout=30000, polling=50)
                except Exception:
                    check(f"f. {iid}: the film starts in this browser", False, p.evaluate("document.documentElement.getAttribute('data-intro-end')"))
                    ctx.close()
                    continue
                says = p.evaluate(SAYS_SKIP)
                p.touchscreen.tap(195, 422)                     # one tap ...
                p.wait_for_timeout(600)
                one = p.evaluate(ENDED)
                p.touchscreen.tap(195, 422)                     # ... then a double tap (600 ms later: a new count)
                p.touchscreen.tap(195, 422)
                p.wait_for_timeout(600)
                one = one or p.evaluate(ENDED)
                at = p.evaluate("(performance.now() - window.__intro.t0) / 1000")
                t0 = time.time()
                for _ in range(3):
                    p.touchscreen.tap(195, 422)
                try:
                    p.wait_for_function(ENDED, timeout=3000, polling=30)
                    took, ended = time.time() - t0, True
                except Exception:
                    took, ended = time.time() - t0, False
                film = p.evaluate("(performance.now() - window.__intro.t0) / 1000")
                why = p.evaluate("document.documentElement.getAttribute('data-intro-end')")
                check(f"f. {iid}: nothing on screen says skip, one tap and a double tap leave it playing, three quick taps end it at once (film at {film:.1f} s of 4.2+)",
                      not says and not one and ended and took < 1.6 and film < 3.9 and why in (None, "skip"), (says, one, round(at, 2), ended, round(took, 2), round(film, 2), why))
                real = [e for e in errs if "404" not in e and "Failed to load resource" not in e]
                check(f"f. {iid}: 0 page errors", not real, real[:3])
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    no_money()
    silent_skip()
    films()
    if "--static" not in sys.argv:
        silent_skip_browser()
        films_browser()
    AK.finish()
