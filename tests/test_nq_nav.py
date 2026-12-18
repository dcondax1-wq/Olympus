"""NQ nav (night-nq-nav 2026-11-27; day-1218-oldlook 2026-12-18): the NQ pages as ONE app, in the new frame.
tools/web_public/nq/nqnav.js + nqnav.css (pull-to-refresh, the offline chip, haptics; it loads the new frame, renaissance/chrome.js) +
nq/manifest.webmanifest. Lead wires: research/handoff/2026-11-27/nav/LEAD_WIRES.md. Owner 2026-12-18 ("getting rid of all this old stuff
... I don't want anything with it"): the old NQ dock and the floating "PC ..." pill (and its sheet) are gone; the PC's state lives on Home
and Trading.

  a. static: the files, no markup from data, no outside URL, NQ Summit colours (no cyan / brown), reduced motion, the manifest opens into
     NQ and its shortcuts point at real pages, the lead's lines exist; nqnav.js builds no dock / pill / rail / PC sheet and loads
     renaissance/chrome.js; the pure helpers (ago, armedOf: BLITZ never counted) stay for the pages that read them
  b. browser 390x844 (pages served with the one script line added, ntfy mocked with a PC post 4 min old: LIT + ATLAS + BLITZ armed):
     on Home / Live / Accounts / Brain the new frame: "‹ Trading" back to renaissance/trading.html with the light / dark button, the NQ
     pages' row (Bots live, Live, Chart, Accounts, Order flow, Brains, PC health) with the page lit, every chip >= 44 px, the Renaissance
     tab bar at the bottom with Trading lit (labels fit); no dock, no PC pill, no sideways scroll; a chip tap navigates; pull-to-refresh
     hands 'nq:refresh' to the page; offline chip (no PC age); framed = no frame and no body padding; 1440: the tab bar is the centred
     pill of the Renaissance pages
Run: python -X utf8 -m tests.test_nq_nav [--shots]
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

NQ = os.path.join(ROOT, "tools", "web_public", "nq")
REN = os.path.join(ROOT, "tools", "web_public", "renaissance")
WIRES = os.path.join(ROOT, "research", "handoff", "2026-11-27", "nav", "LEAD_WIRES.md")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-11-27", "nav", "shots")
check = AK.check


def part_a():
    js, css = (AK.read(os.path.join(NQ, f)) for f in ("nqnav.js", "nqnav.css"))
    check("a. nqnav.js / nqnav.css are there; no second service worker (the lead's ../sw.js is the one cache)",
          bool(js and css) and not os.path.exists(os.path.join(NQ, "nqsw.js")) and "serviceWorker" not in js)
    check("a. no markup from data (no innerHTML / outerHTML / insertAdjacentHTML / document.write / eval)",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function", js))
    check("a. no outside address in nqnav.js", not re.search(r"https?://(?!www\.w3\.org/2000/svg)", js))
    low = css.lower()
    check("a. NQ Summit (2026-12-15): page #0f1012, cards #1a1b1e, lines #2a2d31, gold #f1c14b, mint #77db89; no violet, no cyan, no brown / olive",
          all(c in low for c in ("#0f1012", "#1a1b1e", "#2a2d31", "#f1c14b", "#77db89")) and not any(v in low for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e"))
          and not re.search(r"cyan|#0ff\b|#00ffff|#22d3ee|#06b6d4|#67e8f9|brown|olive|#8b4513|#a0522d", low))
    check("a. motion only under prefers-reduced-motion: no-preference (transitions, pulse, sheet, chips, spinner)",
          low.count("prefers-reduced-motion: no-preference") >= 4 and "@view-transition" in low and "view-transition-name: nqnav-ink" in low)
    m = json.loads(AK.read(os.path.join(NQ, "manifest.webmanifest")))
    shortcuts = [s["url"] for s in m.get("shortcuts") or []]
    check("a. the manifest opens straight into NQ (start_url ./, scope ./, standalone, black) with real icons + shortcuts",
          m.get("start_url") == "./" and m.get("scope") == "./" and m.get("display") == "standalone" and m.get("background_color") == "#000000"
          and all(os.path.exists(os.path.join(NQ, i["src"])) for i in m["icons"]) and len(shortcuts) >= 3
          and all(os.path.exists(os.path.join(NQ, u.split("?")[0].lstrip("./"))) for u in shortcuts), (m.get("start_url"), shortcuts))
    w = AK.read(WIRES) if os.path.exists(WIRES) else ""
    check("a. LEAD_WIRES.md gives the one line per page", w.count('<script src="nqnav.js?v=1" defer></script>') >= 1 and "live.html" in w and "accounts.html" in w)
    code = js.split("*/", 1)[1]
    old = re.findall(r"""['"]nqn-(?:dock|float|pill|rail|sheet|tab|scrim)\b""", code)
    check("a. owner 12-18: nqnav.js builds no NQ dock, no floating PC pill, no rail, no PC sheet; it loads the new frame (../renaissance/chrome.js)",
          not old and "data-nq-pc-pill" not in code and "'../renaissance/chrome.js?v=" in code and os.path.exists(os.path.join(REN, "chrome.js"))
          and os.path.exists(os.path.join(REN, "chrome.css")), old)
    check("a. the pure helpers stay (window.NQNAV: ago, armedOf, state, refresh) and the hidden paper bot is never counted",
          "w.NQNAV = { v: 2, ago: ago, armedOf: armedOf, state: state, refresh: doRefresh };" in code and "blitz" in code.lower())


def post(age_s, now=None):
    now = now or time.time()
    t = int(now - age_s)
    lite = {"v": 1, "kind": "le-live", "lite": True, "src": "pc_report", "t": t, "every_s": 300,
            "pc_verdict": {"code": "TRADING", "label": "TRADING YOUR EVAL", "level": "ok"},
            "reporter": {"t": t + 20, "server": True, "nt": True, "market_open": True},
            "ar": {"lit": [1, 1], "atlas": [1, 1], "blitz": [1, 1], "rapid": [1, 0]},
            "board": {}, "accounts": []}
    return json.dumps({"event": "message", "time": t + 20, "message": json.dumps(lite)}) + "\n"


TAG = '<script src="nqnav.js?v=1" defer></script>'


def inject(ctx, origin):
    """the lead's one line, added on the fly until the pages carry it (a page that already has it is left as it is)"""
    def route(r):
        try:
            serve_one(r)
        except Exception:      # the context closed while a probe was in flight
            pass

    def serve_one(r):
        res = r.fetch()
        if res.status != 200 or r.request.method != "GET":
            r.fulfill(response=res)
            return
        body = res.text()
        if "nqnav.js" not in body:
            body = body.replace("</body>", TAG + "</body>")
        r.fulfill(response=res, body=body)
    ctx.route(re.compile(re.escape(origin) + r"/nq/[a-z_]+\.html(\?.*)?$"), route)


READY = "window.NQNAV && window.OlyChrome && document.querySelector('nav.oc-tabbar') && document.querySelector('[data-oc=sub]')"
READ = """() => { const sub = [...document.querySelectorAll('[data-oc=sub] a')], tabs = [...document.querySelectorAll('nav.oc-tabbar a')];
  const vis = (s) => [...document.querySelectorAll(s)].some((e) => e.getClientRects().length && getComputedStyle(e).display !== 'none');
  const bar = document.querySelector('nav.oc-tabbar').getBoundingClientRect(), back = document.querySelector('[data-oc=back]');
  return { chips: sub.map((a) => a.textContent), cur: sub.filter((a) => a.getAttribute('aria-current') === 'page').map((a) => a.textContent),
    small: sub.map((a) => a.getBoundingClientRect()).filter((r) => r.height < 43.5 || r.width < 43.5).length,
    tabs: tabs.map((a) => a.textContent.trim()), tabOn: tabs.filter((a) => a.getAttribute('aria-current') === 'page').map((a) => a.textContent.trim()),
    tabFit: tabs.every((a) => { const s = a.querySelector('span'); return s && s.scrollWidth <= a.clientWidth + 0.5 && parseFloat(getComputedStyle(s).fontSize) >= 11; }),
    tabH: Math.min(...tabs.map((a) => a.getBoundingClientRect().height)), barB: Math.round(bar.bottom) - innerHeight,
    back: back ? back.href : '', backText: back ? back.textContent.trim() : '', thm: !!document.querySelector('[data-oc=top] #thm-btn'),
    dock: vis('.nqn-dock'), pill: vis('.nqn-float, .nqn-pill, .nqn-rail'), ptr: document.documentElement.classList.contains('nqnav-ptr') } }"""
CHIPS = ["Bots live", "Live", "Chart", "Accounts", "Order flow", "Brains", "PC health"]
TABS = ["Home", "Trading", "Planner", "Agency", "JARVIS", "Data"]


def part_b():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    srv, origin = AK.serve({"/home.json": None})
    shots = "--shots" in sys.argv
    want = {"index.html": "Bots live", "live.html": "Live", "accounts.html": "Accounts", "brain.html": "Brains"}
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": post(4 * 60)})
            inject(ctx, origin)
            for f, chip in want.items():
                p.goto(f"{origin}/nq/{f}")
                p.wait_for_function(READY, timeout=60000)
                p.wait_for_timeout(700)
                o = p.evaluate(READ)
                check(f"b. {f}: the new frame: '‹ Trading' back to renaissance/trading.html with the light / dark button; the NQ pages' row, '{chip}' lit, every chip >= 44 px",
                      o["back"] == f"{origin}/renaissance/trading.html" and o["backText"] == "Trading" and o["thm"] and o["chips"] == CHIPS and o["cur"] == [chip]
                      and o["small"] == 0, o)
                check(f"b. {f}: the Renaissance tab bar at the bottom (6 tabs, Trading lit, labels fit, taps >= 44 px); no dock, no PC pill; no sideways scroll",
                      o["tabs"] == TABS and o["tabOn"] == ["Trading"] and o["tabFit"] and o["tabH"] >= 44 and o["barB"] == 0 and not o["dock"] and not o["pill"]
                      and o["ptr"] and AK.no_sideways(p), o)
                if shots:
                    os.makedirs(SHOTS, exist_ok=True)
                    p.screenshot(path=os.path.join(SHOTS, f"nav-390-{f.split('.')[0]}.png"))
            check("b. no console error, nothing off the site but the mocked PC feed", not errs and not off, (errs[:3], off[:3]))
            body = p.evaluate("document.body.innerText")
            check("b. no floating 'PC ... ago' / 'PC hasn't reported' line anywhere in the frame (owner 12-18: the PC's state lives on Home and Trading)",
                  not p.evaluate("[...document.querySelectorAll('[data-oc]')].some((e) => /\\bPC \\d|hasn.t reported/i.test(e.textContent))"), body[:200])

            # pull to refresh, claimed by the page
            p.evaluate("window.__ref = 0; addEventListener('nq:refresh', (e) => { e.preventDefault(); window.__ref++; e.detail.done(); }); scrollTo(0, 0)")
            p.evaluate("""() => { const t = document.querySelector('main') || document.body; const mk = (y) => new Touch({ identifier: 1, target: t, clientX: 195, clientY: y });
              t.dispatchEvent(new TouchEvent('touchstart', { touches: [mk(160)], bubbles: true }));
              for (let y = 170; y <= 370; y += 20) t.dispatchEvent(new TouchEvent('touchmove', { touches: [mk(y)], bubbles: true }));
              t.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [mk(370)], bubbles: true })); }""")
            p.wait_for_timeout(500)
            check("b. pull down at the top = one 'nq:refresh' handed to the page (it claimed it: no reload)", p.evaluate("window.__ref") == 1 and "brain.html" in p.url, p.evaluate("window.__ref"))

            # a chip tap navigates, the new page lights its chip
            p.click("[data-oc=sub] a:text-is('Live')")
            p.wait_for_url("**/nq/live.html", timeout=30000)
            p.wait_for_function(READY, timeout=30000)
            check("b. tap 'Live' in the NQ row = live.html with Live lit", p.evaluate("document.querySelector('[data-oc=sub] a[aria-current=page]').textContent") == "Live")

            # offline chip
            ctx.set_offline(True)
            p.evaluate("dispatchEvent(new Event('offline'))")
            p.wait_for_selector(".nqn-chip.off", timeout=5000)
            chip = p.evaluate("document.querySelector('.nqn-chip.off').textContent")
            check("b. offline = the chip 'Offline: the numbers are from your last visit' (no PC age on it)", "Offline" in chip and "last visit" in chip and "PC" not in chip, chip)
            if shots:
                p.screenshot(path=os.path.join(SHOTS, "nav-390-offline-chip.png"))
            ctx.set_offline(False)
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # a 3 h old post: still no pill, no red PC line in the frame (the bot light on Home / Trading says it)
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, reduced=True, mock={"json?poll=1": post(3 * 3600)})
            inject(ctx, origin)
            p.goto(f"{origin}/nq/accounts.html")
            p.wait_for_function(READY, timeout=60000)
            p.wait_for_timeout(1500)
            o = p.evaluate(READ)
            check("b. a post 3 h old: no PC pill, no dock (the frame never shows the PC's age)", not o["pill"] and not o["dock"] and o["cur"] == ["Accounts"], o)
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # framed: no frame (the host has its own navigation)
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": post(60)})
            inject(ctx, origin)
            p.goto(f"{origin}/nq/index.html")
            p.evaluate("(u) => { document.body.textContent = ''; const f = document.createElement('iframe'); f.src = u; f.style.cssText = 'width:390px;height:700px'; document.body.appendChild(f); }", f"{origin}/nq/live.html")
            p.wait_for_function("(() => { const f = document.querySelector('iframe'); return f && f.contentWindow && f.contentWindow.NQNAV && f.contentWindow.document.readyState === 'complete'; })()", timeout=60000)
            p.wait_for_timeout(600)
            fx = next(f for f in p.frames if f.url.endswith("/nq/live.html"))
            check("b. framed (inside Jarvis / a hub): no top row, no NQ row, no tab bar, no dock, no pill, no body padding",
                  fx.evaluate("""!document.querySelector('[data-oc=top], [data-oc=sub], nav.oc-tabbar, .nqn-dock, .nqn-float')
                    && !document.documentElement.classList.contains('nqnav-on') && parseFloat(getComputedStyle(document.body).paddingBottom) < 60"""))
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # 1440: the tab bar floats as the Renaissance pages' centred pill, the page stays inside the window
            ctx, p, errs, seen, off = AK.page(br, origin, w=1440, h=900, mock={"json?poll=1": post(4 * 60)})
            inject(ctx, origin)
            p.goto(f"{origin}/nq/live.html")
            p.wait_for_function(READY, timeout=60000)
            r = p.evaluate("(() => { const b = document.querySelector('nav.oc-tabbar').getBoundingClientRect(); return [Math.round(b.left + b.width / 2), Math.round(b.width), Math.round(b.bottom)]; })()")
            check("b. 1440: the tab bar is the centred pill (<= 560 px) 16 px above the window bottom, no dock, no sideways scroll",
                  abs(r[0] - 720) <= 2 and r[1] <= 560 and r[2] == 900 - 16 and not p.evaluate(READ)["dock"] and AK.no_sideways(p), r)
            if shots:
                p.screenshot(path=os.path.join(SHOTS, "nav-1440-live.png"))
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

    finally:
        srv.shutdown()


def main():
    part_a()
    part_b()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
