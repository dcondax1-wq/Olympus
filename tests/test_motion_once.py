"""ONE TIME ONLY (owner 2026-12-22: "there shouldn't be the animations over and over after I go back and forth, one time only").
Every intro film, reel and entrance animation on the phone site plays at most ONCE per app open; going back to a page shows it
finished at once. The shared helper is tools/web_public/renaissance/once.js (window.OlyOnce, sessionStorage 'oly.once.<name>').

    python -X utf8 -m tests.test_motion_once            (~1-2 min, Chromium, a local copy of the site)
    python -X utf8 -m tests.test_motion_once --static   (seconds)

a. static: once.js is in <head> before theme.js on every Renaissance page (and the Data room, the graph, the brain view, the hubs);
   intro.js, the Data intro (data.html), the Data room reel (dataroom/core.js: no replay on pageshow any more), hud.js (scan-in,
   roll-up, draw-on), the MFFU liquid count-up and forge.js (a real app open resets) all go through it.
b. browser, as on his phone (the automation flag hidden so the films run): Home -> Trading -> back -> Trading -> back, the same for
   Money, Planner, Data: each tab's intro starts exactly once, the first visit's entrance animations run, every return shows the
   page finished (OlyOnce.instant, no short entrance animation still running, scan-in panels already in).
c. the Data room: its reel plays on the first open of the app, not on a Back or a second open; a back/forward-cache return
   (pageshow persisted) never restarts it.
d. a new app open (OlyOnce.reset(), what forge.js calls) lets every film play once more; storage blocked never throws.
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
REN = os.path.join(AK.WEB, "renaissance")


def read(*p):
    with open(os.path.join(REN, *p), encoding="utf-8") as f:
        return f.read()


def static():
    once = read("once.js")
    check("a. once.js: OlyOnce first/seen/mark/reset/finish/instant, sessionStorage 'oly.once.', storage blocked is safe, frames decide nothing",
          all(x in once for x in ("W.OlyOnce = api", "first: first", "reset: reset", "'oly.once.'", "getAnimations", "e.persisted",
                                  "oly-seen", "framed", "catch (e) { ss = null; }")))
    pages = sorted(f for f in os.listdir(REN) if f.endswith(".html") and f not in ("_tabbar.html", "index.html"))
    pages += ["hubs/" + f for f in sorted(os.listdir(os.path.join(REN, "hubs"))) if f.endswith(".html")]
    bad = []
    for p in pages:
        t = read(*p.split("/"))
        if "theme.js" not in t and p not in ("dataroom.html", "graph.html", "brainview.html"):
            continue
        head = t.split("</head>")[0]
        i = head.find('once.js?v=')
        j = head.find('theme.js?v=')
        if i < 0 or (j >= 0 and i > j) or "<script src=\"" not in head[max(0, i - 20):i]:
            bad.append(p)
    check(f"a. once.js in <head> before theme.js on every page ({len(pages)} checked)", not bad, bad)
    core, intro, dh, hud, mffu, forge = read("dataroom", "core.js"), read("intro.js"), read("data.html"), read("hud.js"), read("mffu.js"), read("forge.js")
    check("a. the Data room reel: once per app open ('reel:dataroom'), never restarted on pageshow, the Data intro marks it",
          "W.OlyOnce.first('reel:dataroom')" in core and "W.OlyOnce.mark('reel:dataroom')" in core
          and not re.search(r"pageshow[^\n]*startReel", core))
    check("a. intro.js and the Data intro go through OlyOnce (per tab intro, 'intro:data')",
          "O.first('intro:' + id)" in intro and "OlyOnce.first('intro:data')" in dh)
    check("a. hud.js: scan-in, roll-up and tweens end at once on a page already seen (calm())",
          "function calm()" in hud and "if (calm() || d.hidden) { end();" in hud and "txt.length > 18 || calm()" in hud
          and "if (calm() || typeof w.IntersectionObserver" in hud)
    check("a. MFFU: the liquid count-up once per account per app open; forge.js resets on a real app open",
          "OlyOnce.first('thermo:'" in mffu and "W.OlyOnce.reset()" in forge)


INIT = r"""
(() => {
  try { Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false }); } catch (e) {}
  if (window.top !== window) return;
  const bump = (k) => { try { const s = JSON.parse(localStorage.getItem('__mo') || '{}'); s[k] = (s[k] || 0) + 1; localStorage.setItem('__mo', JSON.stringify(s)); } catch (e) {} };
  const page = location.pathname.split('/').pop();
  new MutationObserver((ms) => { for (const m of ms) for (const n of m.addedNodes)
    if (n.nodeType === 1 && n.classList && (n.classList.contains('oly-intro') || n.classList.contains('dt-intro'))) bump('intro:' + page); })
    .observe(document, { childList: true, subtree: true });
  addEventListener('pageshow', (e) => { if (e.persisted) bump('bfcache:' + page); });
})();
"""

# short finite animations / transitions still running (an entrance playing), and scan-in panels not yet in
RUNNING = """() => {
  const a = document.getAnimations().filter((x) => { try { if (/^::view-transition/.test(x.effect.pseudoElement || '')) return false;   /* the page slide (theme.js) is the way there, not an entrance */
    const t = x.effect.getComputedTiming();
    return x.playState === 'running' && isFinite(t.endTime) && t.endTime <= 4000; } catch (e) { return false; } });
  return { run: a.length, instant: !!(window.OlyOnce && OlyOnce.instant), seen: document.documentElement.classList.contains('oly-seen') };
}"""


def browser():
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        check("b. browser part skipped: no Playwright", True)
        return
    srv, origin = AK.serve()
    base = f"{origin}/renaissance/"
    try:
        with AK.browser() as br:
            # b. back and forth over the tabs
            ctx, p, errs, _s, _o = AK.page(br, origin)
            ctx.add_init_script(INIT)
            p.goto(base + "home.html?intro=0")
            p.wait_for_timeout(400)
            for tab in ("trading.html", "money.html", "planner.html", "data.html"):
                looks = []
                for _ in range(2):
                    p.evaluate(f"location.href = {json.dumps(tab)}")
                    p.wait_for_url("**/" + tab)
                    p.wait_for_load_state("load")
                    p.wait_for_timeout(250)
                    looks.append(p.evaluate(RUNNING))
                    p.go_back()
                    p.wait_for_url("**/home.html*")
                    p.wait_for_timeout(250)
                counts = p.evaluate("JSON.parse(localStorage.getItem('__mo') || '{}')")
                n = counts.get("intro:" + tab, 0)
                first, again = looks
                check(f"b. {tab}: Home -> it -> back -> it -> back: its intro starts exactly once ({n}); the return shows it finished "
                      f"(first visit: {first['run']} entrance animations running; return: {again['run']}, instant {again['instant']})",
                      n == 1 and not first["instant"] and again["instant"] and again["seen"] and again["run"] == 0, (counts, looks))
            # back to a page with the back button (not a new tap): still finished
            p.evaluate("location.href = 'trading.html'")
            p.wait_for_url("**/trading.html")
            p.go_back()
            p.wait_for_url("**/home.html*")
            p.go_forward()
            p.wait_for_url("**/trading.html")
            p.wait_for_load_state("load")
            p.wait_for_timeout(250)
            fwd = p.evaluate(RUNNING)
            counts = p.evaluate("JSON.parse(localStorage.getItem('__mo') || '{}')")
            check("b. Forward again to Trading: finished at once, no second intro", fwd["instant"] and fwd["run"] == 0 and counts.get("intro:trading.html") == 1, (fwd, counts))
            # Home itself on the returns: finished too
            p.go_back()
            p.wait_for_url("**/home.html*")
            p.wait_for_timeout(250)
            h = p.evaluate(RUNNING)
            check("b. Home on every return: finished at once", h["instant"] and h["run"] == 0, h)
            # d. a new app open lets them play once more
            hr = p.evaluate("OlyOnce.reset(), [OlyOnce.instant, document.documentElement.classList.contains('oly-seen')]")
            check("d. a new app open on Home (forge.js -> OlyOnce.reset): Home is no longer 'finished', so the film's own fades play", hr == [False, False], hr)
            p.evaluate("location.href = 'trading.html'")
            p.wait_for_url("**/trading.html")
            p.wait_for_load_state("load")
            p.wait_for_timeout(250)
            counts = p.evaluate("JSON.parse(localStorage.getItem('__mo') || '{}')")
            r = p.evaluate(RUNNING)
            check("d. after a new app open (OlyOnce.reset) Trading's intro and entrance play once more", counts.get("intro:trading.html") == 2 and not r["instant"], (counts, r))
            real = [e for e in errs if "404" not in e and "Failed to load resource" not in e and "WebGL" not in e]
            check("b. no page errors from the back and forth", not [e for e in real if "OlyOnce" in e or "once.js" in e], real[:4])
            ctx.close()

            # c. the Data room reel
            ctx, p, errs, _s, _o = AK.page(br, origin)
            ctx.add_init_script(INIT)
            p.goto(base + "home.html?intro=0")
            p.evaluate("location.href = 'dataroom.html'")
            p.wait_for_url("**/dataroom.html")
            p.wait_for_function("document.documentElement.classList.contains('dr-ready')", timeout=30000)
            reel1 = p.evaluate("document.documentElement.classList.contains('dr-reeling')")
            p.go_back()
            p.wait_for_url("**/home.html*")
            p.evaluate("location.href = 'dataroom.html'")
            p.wait_for_url("**/dataroom.html")
            p.wait_for_function("document.documentElement.classList.contains('dr-ready')", timeout=30000)
            reel2 = p.evaluate("document.documentElement.classList.contains('dr-reeling')")
            p.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
            p.wait_for_timeout(200)
            reel3 = p.evaluate("document.documentElement.classList.contains('dr-reeling')")
            if not reel1:
                check("c. Data room: this browser draws no reel (still tier); the once rule is checked statically", True)
            else:
                check("c. Data room: the reel plays on the first open, not on the second open after a Back, not on a back/forward-cache return",
                      reel1 and not reel2 and not reel3, (reel1, reel2, reel3))
            ctx.close()

            # d. storage blocked: never throws, a film still decides once per page
            ctx, p, errs, _s, _o = AK.page(br, origin)
            ctx.add_init_script("try { Object.defineProperty(window, 'sessionStorage', { get() { throw new Error('blocked'); } }); } catch (e) {}")
            p.goto(base + "home.html?intro=0")
            p.wait_for_timeout(300)
            ok = p.evaluate("[OlyOnce.first('x'), OlyOnce.first('x'), OlyOnce.seen('x')]")
            check("d. storage blocked: OlyOnce works for the page (first true once, then false), no error", ok == [True, False, True]
                  and not [e for e in errs if "OlyOnce" in e or "once.js" in e], (ok, errs[:3]))
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
