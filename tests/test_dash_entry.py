"""Every way in lands on Home + full screen on the iPhone (day-w1211-dash-entry 2026-12-11).

Owner 2026-12-10: "When I open it, it should open on the home page, and then I can go ... get that full screen mode in, because I see the
dcondax github one. I don't want to see that."

    python -X utf8 -m tests.test_dash_entry          (about 1 min; no network: every request off the local port is aborted)

a. static: the new Olympus manifest (renaissance/manifest.webmanifest: Olympus, start_url home.html, scope ../ = the whole site, standalone,
   the j6 icons that exist); every renaissance page links it and has apple-mobile-web-app-capable, black-translucent, title Olympus, the
   180 px touch icon, viewport-fit=cover and fullscreen.js; the root and Jarvis manifests start at Home; the redirects say home.html.
b. browser at 390x844: the site root, jarvis/ (a browser tab and the installed app), renaissance/index.html and an old Zenith icon's
   ./#/today all end on renaissance/home.html; ?stay=1 keeps the opener and the root page; after Home, the JARVIS card opens renaissance/more.html (no bounce);
   the iPhone hint "Full screen: tap Share, then Add to Home Screen" shows in Safari's browser only, sits above the tab bar, its x hides it for
   good (localStorage), never in the installed app, never on a desktop browser; 0 page errors, no sideways scroll.
c. (12-13) the installed app always opens on Home: a fresh launch on a tab or an old app page goes Home, pages opened from Home stay put,
   back after 10+ min away goes Home (2 min stays); Safari tabs, ?stay=1 and Kalshi keep their page.
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
REN = os.path.join(WEB, "renaissance")
check = AK.check
PAGES = ("home", "trading", "planner", "agency", "more", "activity", "bots", "mffu", "money", "index")
IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")
STANDALONE = "Object.defineProperty(navigator, 'standalone', { get: () => true })"
HUMAN = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false })"   # the owner's Safari (the root and Jarvis keep their page for test robots)
SHOTS = os.environ.get("DASH_SHOTS")


def rd(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def static():
    m = json.loads(rd(REN, "manifest.webmanifest"))
    icons_ok = all(os.path.isfile(os.path.normpath(os.path.join(REN, i["src"].split("?")[0]))) for i in m["icons"])
    check("a. renaissance/manifest.webmanifest: Olympus, start_url home.html, scope ../ (the whole site: kalshi/ etc. stay full screen), standalone, black, 192/512/maskable icons that exist",
          m["name"] == "Olympus" and m["short_name"] == "Olympus" and m["start_url"] == "home.html" and m["scope"] == "../" and m["display"] == "standalone"
          and m["background_color"] == "#000000" and icons_ok and {(i["sizes"], i["purpose"]) for i in m["icons"]} == {("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")}, m)
    bad = {}
    for n in PAGES:
        h = rd(REN, n + ".html")
        head = h.split("</head>")[0]
        need = ('rel="manifest" href="manifest.webmanifest', 'name="apple-mobile-web-app-capable" content="yes"', 'name="mobile-web-app-capable" content="yes"',
                'name="apple-mobile-web-app-status-bar-style" content="black-translucent"', 'name="apple-mobile-web-app-title" content="Olympus"',
                'rel="apple-touch-icon" href="../jarvis/apple-touch-icon.png', "viewport-fit=cover", 'src="fullscreen.js')
        miss = [x for x in need if x not in head]
        if miss:
            bad[n] = miss
    check(f"a. all {len(PAGES)} renaissance pages: manifest link, apple-mobile-web-app-capable, black-translucent, title Olympus, touch icon, viewport-fit=cover, fullscreen.js", not bad, bad)
    fs = rd(REN, "fullscreen.js")
    check("a. fullscreen.js: Home marks the launch (olympus.home.v1), the hint only on iOS outside standalone, the words, the dismiss kept in localStorage inside try/catch",
          "sessionStorage.setItem('olympus.home.v1', '1')" in fs and "navigator" in fs and "standalone" in fs and "Add to Home Screen" in fs and "tap Share" in fs
          and "localStorage.setItem('olympus.a2hs.off2', '1')" in fs and fs.count("try {") >= 3)
    a11 = rd(WEB, "olympus", "a11y.js")
    check("a. always opens on Home (12-13): fullscreen.js and olympus/a11y.js send a fresh launch / a 10+ min return in the installed app to Home, never in a frame, ?stay=1 or Kalshi",
          "olympus.away.at" in fs and "10 * 60 * 1000" in fs and "location.replace('home.html')" in fs and "window.top === window" in fs
          and "olympus.away.at" in a11 and "../renaissance/home.html" in a11 and "kalshi|renaissance" in a11 and "window.top !== window" in a11 and "stay=1" in a11)
    rm, jm = json.loads(rd(WEB, "manifest.webmanifest")), json.loads(rd(WEB, "jarvis", "manifest.webmanifest"))
    check("a. the root manifest (an old Zenith icon) is Olympus and starts at Home; Jarvis's manifest starts at Home",
          rm["name"] == "Olympus" and rm["start_url"] == "./renaissance/home.html" and jm["start_url"] == "../renaissance/home.html", (rm.get("start_url"), jm.get("start_url")))
    root, jv, op = rd(WEB, "index.html"), rd(WEB, "jarvis", "index.html"), rd(REN, "index.html")
    check("a. the redirects say home.html: the root page, Jarvis's guard, the opener (none still sends to renaissance/index.html)",
          '"renaissance/home.html"' in root and "location.replace('../renaissance/home.html')" in jv and "location.replace('home.html'" in op
          and "renaissance/index.html\");" not in root and "'../renaissance/index.html'" not in jv)
    check("a. ob2.css: the sticky sub-nav sticks below the notch (top: var(--safe-t)), base.css pads the page and the tab bar with the safe areas",
          "position: sticky; top: var(--safe-t);" in rd(REN, "ob2.css") and "calc(var(--safe-t) + 12px)" in rd(REN, "base.css") and "calc(var(--safe-b) + 6px)" in rd(REN, "base.css"))


def browser():
    srv, origin = AK.serve(overrides={"/home.json": None})
    hint_js = """() => { const e = document.getElementById('a2hs'); if (!e) return null; const r = e.getBoundingClientRect(), t = document.querySelector('.tabbar');
      const tb = t ? t.getBoundingClientRect() : null; return { text: e.textContent, top: r.top, bottom: r.bottom, h: r.height, tab: tb ? tb.top : null, w: r.width,
      btn: (() => { const b = e.querySelector('button').getBoundingClientRect(); return [b.width, b.height]; })(), vh: innerHeight,
      onTop: (() => { const x = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!(x && e.contains(x)); })() }; }"""

    def ctx(br, ua=None, app=False, w=390, h=844, human=False):
        kw = dict(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
        if ua:
            kw["user_agent"] = ua
        c = br.new_context(**kw)
        c.route(re.compile(r"^(?!https?://127\.0\.0\.1)"), lambda r: r.abort())
        if app:
            c.add_init_script(STANDALONE)
        if human:
            c.add_init_script(HUMAN)
        p = c.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)[:160]))
        return c, p, errs

    def land(p, url, want=r"/renaissance/home\.html"):
        p.goto(url, wait_until="commit")
        try:
            p.wait_for_url(re.compile(want), timeout=15000)
            p.wait_for_load_state("load")
        except Exception:
            pass
        return p.url

    try:
        with AK.browser() as br:
            # every way in -> Home (an iPhone in Safari's browser: the real case)
            for name, path in (("the site root", "/"), ("an old Zenith icon (./#/today)", "/#/today"), ("the opener renaissance/index.html", "/renaissance/index.html"),
                               ("jarvis/ in a browser tab", "/jarvis/")):
                c, p, errs = ctx(br, ua=IPHONE, human=True)
                u = land(p, origin + path)
                p.wait_for_timeout(400)
                check(f"b. {name} lands on Home (renaissance/home.html), 0 page errors, no sideways scroll at 390", "/renaissance/home.html" in u and not errs and AK.no_sideways(p), (u, errs[:2]))
                c.close()
            c, p, errs = ctx(br, app=True)
            u = land(p, origin + "/jarvis/")
            check("b. the installed app on Jarvis's saved address lands on Home", "/renaissance/home.html" in u, u)
            # 12-18 (owner: no old screens): the JARVIS card opens the one JARVIS page (renaissance/more.html); the old screen has no way in
            p.click("#card-jarvis .w-face", position={"x": 60, "y": 30})   # 12-19 Home = the Wallet: open the JARVIS card (its top strip),
            p.click("#wd-jarvis a.w-go")                                  # then its 'Open JARVIS' button
            p.wait_for_url(re.compile(r"/renaissance/more\.html"), timeout=15000)
            p.wait_for_timeout(1500)
            check("b. after Home, the JARVIS card opens JARVIS (renaissance/more.html, no bounce back to Home in the same launch)", "/renaissance/more.html" in p.url, p.url)
            c.close()
            for path, keep in (("/renaissance/index.html?stay=1", "/renaissance/index.html"), ("/?stay=1", "/?stay=1"), ("/jarvis/?stay=1", "/jarvis/")):
                c, p, errs = ctx(br, ua=IPHONE, human=True)
                p.goto(origin + path, wait_until="load")
                p.wait_for_timeout(900)
                check(f"b. {path} keeps its page (the escape tests rely on)", keep in p.url and "home.html" not in p.url, p.url)
                c.close()
            # always opens on Home in the installed app (owner 12-13: "open on the main page and not the wrong one")
            for name, path in (("a fresh launch on the MFFU tab", "/renaissance/mffu.html"), ("a fresh launch on an old app page (nq/)", "/nq/"),
                               ("a fresh launch on the opener", "/renaissance/")):
                c, p, errs = ctx(br, ua=IPHONE, app=True)
                u = land(p, origin + path)
                check(f"b. the installed app: {name} lands on Home", "/renaissance/home.html" in u, u)
                c.close()
            c, p, errs = ctx(br, ua=IPHONE, app=True)
            land(p, origin + "/renaissance/home.html")
            p.goto(f"{origin}/renaissance/mffu.html", wait_until="load")
            p.wait_for_timeout(600)
            stay_tab = "/renaissance/mffu.html" in p.url
            p.goto(f"{origin}/nq/", wait_until="load")
            p.wait_for_timeout(900)
            stay_app = "/nq/" in p.url
            check("b. the installed app, after Home: the MFFU tab and an app page (nq/) opened in the same launch stay put", stay_tab and stay_app, p.url)
            away = """(m) => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
              sessionStorage.setItem('olympus.away.at', String(Date.now() - m * 60000)); document.dispatchEvent(new Event('visibilitychange')); }"""
            p.goto(f"{origin}/renaissance/mffu.html", wait_until="load")
            p.evaluate(away, 2)
            p.wait_for_timeout(700)
            short = "/renaissance/mffu.html" in p.url
            p.evaluate(away, 11)
            try:
                p.wait_for_url(re.compile(r"/renaissance/home\.html"), timeout=8000)
            except Exception:
                pass
            check("b. the installed app: back after 2 min stays on the MFFU tab, back after 11 min goes to Home", short and "/renaissance/home.html" in p.url, p.url)
            p.goto(f"{origin}/nq/", wait_until="load")
            p.wait_for_timeout(600)
            p.evaluate(away, 11)
            try:
                p.wait_for_url(re.compile(r"/renaissance/home\.html"), timeout=8000)
            except Exception:
                pass
            check("b. the installed app: back after 11 min on an app page (nq/) goes to Home", "/renaissance/home.html" in p.url, p.url)
            c.close()
            for name, path, app, keep in (("Safari's browser tab, fresh on the MFFU tab", "/renaissance/mffu.html", False, "/renaissance/mffu.html"),
                                          ("the installed app with ?stay=1", "/renaissance/mffu.html?stay=1", True, "/renaissance/mffu.html"),
                                          ("Kalshi (its own app), fresh", "/kalshi/", True, "/kalshi/")):
                c, p, errs = ctx(br, ua=IPHONE, app=app, human=not app)
                p.goto(origin + path, wait_until="load")
                p.wait_for_timeout(1200)
                check(f"b. {name} keeps its page", keep in p.url and "home.html" not in p.url, p.url)
                c.close()
            # the full screen hint
            c, p, errs = ctx(br, ua=IPHONE)
            p.goto(f"{origin}/renaissance/home.html", wait_until="load")
            p.wait_for_selector("#a2hs", timeout=5000)
            r = p.evaluate(hint_js)
            if SHOTS:
                os.makedirs(SHOTS, exist_ok=True)
                p.screenshot(path=os.path.join(SHOTS, "home-hint-390.png"))
            # owner 2026-12-17 night: Home is 5 plain cards (no tab bar): the hint sits on top, inside the screen; pages with a tab bar keep it above the bar
            check("b. iPhone Safari (browser, not installed): the hint 'Full screen: tap Share, then Add to Home Screen' shows on top inside the screen (above the tab bar where there is one), x button >= 32 px",
                  r and "Full screen: tap Share, then Add to Home Screen" in r["text"] and r["onTop"] and r["bottom"] <= r["vh"] + 1
                  and (r["tab"] is None or r["bottom"] <= r["tab"] + 1) and r["w"] <= 390 and min(r["btn"]) >= 32, r)
            p.click("#a2hs button")
            p.wait_for_timeout(200)
            gone = p.evaluate("!document.getElementById('a2hs')")
            p.goto(f"{origin}/renaissance/trading.html", wait_until="load")
            p.wait_for_timeout(500)
            check("b. its x hides it, and it stays hidden on the next page (localStorage olympus.a2hs.off2)", gone and p.evaluate("!document.getElementById('a2hs')"))
            c.close()
            c, p, errs = ctx(br, ua=IPHONE, app=True)
            p.goto(f"{origin}/renaissance/home.html", wait_until="load")
            p.wait_for_timeout(600)
            if SHOTS:
                p.screenshot(path=os.path.join(SHOTS, "home-app-390.png"))
            check("b. the installed app (full screen): no hint", p.evaluate("!document.getElementById('a2hs')"))
            c.close()
            c, p, errs = ctx(br)
            p.goto(f"{origin}/renaissance/home.html", wait_until="load")
            p.wait_for_timeout(600)
            check("b. a non-Apple browser: no hint", p.evaluate("!document.getElementById('a2hs')"))
            c.close()
            # every renaissance page with the hint on: no page errors, no sideways scroll
            bad = {}
            for n in PAGES[:-1]:
                c, p, errs = ctx(br, ua=IPHONE)
                p.goto(f"{origin}/renaissance/{n}.html", wait_until="load")
                p.wait_for_timeout(500)
                pe = [e for e in errs if "Failed to load" not in e]
                if pe or not AK.no_sideways(p) or not p.evaluate("!!document.getElementById('a2hs')"):
                    bad[n] = (pe[:2], AK.no_sideways(p))
                c.close()
            check(f"b. the {len(PAGES) - 1} tab pages at 390x844 on an iPhone: the hint shows, 0 page errors, no sideways scroll", not bad, bad)
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    AK.finish()
