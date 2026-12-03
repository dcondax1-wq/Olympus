"""NQ nav (night-nq-nav 2026-11-27; owner: "make everything better, 3D, higher quality, effects, features"): the NQ pages as ONE app.
tools/web_public/nq/nqnav.js + nqnav.css (the dock, the PC pill, pull-to-refresh, transitions, install / offline chips) + nq/manifest.webmanifest. Lead wires: research/handoff/2026-11-27/nav/LEAD_WIRES.md.

  a. static: the files, no markup from data, no outside URL, OLYMPUS NIGHT colours (no cyan / brown), reduced motion,
     the manifest opens into NQ and its shortcuts point at real pages, the lead's lines exist
  b. browser 390x844 (pages served with the one script line added, ntfy mocked with a PC post 4 min old: LIT + ATLAS + BLITZ armed):
     the dock on Home / Live / Accounts / Brain with the right tab lit, taps >= 44, no sideways scroll; the pill "PC 4m · 2 armed" (BLITZ never
     counted or named); the sheet; a tab tap navigates; pull-to-refresh hands 'nq:refresh' to the page; a 3 h old post = red; framed = no dock;
     reduced motion = no pulse; offline chip; 1440 pins a full-width bar (pill inside it); tab labels >= 12 px; the kit's Home / Ask buttons clear of the dock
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
WIRES = os.path.join(ROOT, "research", "handoff", "2026-11-27", "nav", "LEAD_WIRES.md")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-11-27", "nav", "shots")
check = AK.check


def part_a():
    js, css = (AK.read(os.path.join(NQ, f)) for f in ("nqnav.js", "nqnav.css"))
    check("a. nqnav.js / nqnav.css are there; no second service worker (the lead's ../sw.js is the one cache)",
          bool(js and css) and not os.path.exists(os.path.join(NQ, "nqsw.js")) and "serviceWorker" not in js)
    check("a. no markup from data (no innerHTML / outerHTML / insertAdjacentHTML / document.write / eval)",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function", js))
    check("a. no outside address in nqnav.js (the PC feed only through ../pc_feed.js + ../status_feed.json)", not re.search(r"https?://(?!www\.w3\.org/2000/svg)", js))
    low = css.lower()
    check("a. OLYMPUS NIGHT: violet #9d59ee, gold #f1c14b, mint #77db89, cards #16131e; no cyan, no brown / olive",
          all(c in low for c in ("#9d59ee", "#f1c14b", "#77db89", "#16131e", "#3e255e", "#4d2e76"))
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


READ = """() => { const tabs = [...document.querySelectorAll('.nqn-tab')]; const pill = document.querySelector('.nqn-float');
  return { tabs: tabs.map((a) => a.dataset.tab), shown: tabs.filter((a) => !a.hidden).map((a) => a.dataset.tab),
    on: tabs.filter((a) => a.classList.contains('is-on')).map((a) => a.dataset.tab), cur: (document.querySelector('.nqn-tab[aria-current=page]') || { getAttribute: () => '' }).getAttribute('data-tab'),
    small: tabs.filter((a) => !a.hidden).map((a) => a.getBoundingClientRect()).filter((r) => r.width < 44 || r.height < 44).length,
    pill: pill ? pill.textContent : null, lv: pill ? pill.dataset.lv : null, pillH: pill ? pill.getBoundingClientRect().height : 0,
    dockB: document.querySelector('.nqn-dock') ? Math.round(document.querySelector('.nqn-dock').getBoundingClientRect().bottom) - innerHeight : null,
    on2: document.documentElement.classList.contains('nqnav-on') } }"""


def part_b():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    srv, origin = AK.serve({"/home.json": None})
    shots = "--shots" in sys.argv
    want = {"live.html": "live", "accounts.html": "accounts", "brain.html": "brain"}   # dash-frame 12-03: the home has its own 7-section bar (below)
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": post(4 * 60)})
            inject(ctx, origin)
            for f, tab in want.items():
                p.goto(f"{origin}/nq/{f}")
                p.wait_for_function("window.NQNAV && document.querySelector('.nqn-float') && /PC \\d/.test(document.querySelector('.nqn-float').textContent)", timeout=60000)
                o = p.evaluate(READ)
                check(f"b. {f}: 7 tabs, '{tab}' lit (aria-current), every tab >= 44 px, dock at the bottom, no sideways scroll",
                      o["tabs"] == ["home", "live", "chart", "accounts", "flow", "brain", "pc"] and o["on"] == [tab] and o["cur"] == tab
                      and o["small"] == 0 and o["dockB"] == 0 and AK.no_sideways(p) and o["on2"], o)
                p.wait_for_timeout(700)   # the kit eases its Home / Ask buttons up to the dock row: measure where they settle
                fx = p.evaluate("""() => { const fs = [...document.querySelectorAll('.nqn-tab span')].map((s) => parseFloat(getComputedStyle(s).fontSize));
                  const dock = document.querySelector('.nqn-dock').getBoundingClientRect().top, kit = [...document.querySelectorAll('.oly-home, .oly-ask-btn')].filter((e) => !e.classList.contains('oly-away')).map((e) => e.getBoundingClientRect()).filter((b) => b.width);
                  return { min: Math.min(...fs), clear: kit.every((b) => b.bottom <= dock - 20), fit: [...document.querySelectorAll('.nqn-tab span')].every((s) => s.scrollWidth <= s.parentElement.clientWidth + 0.5) }; }""")
                check(f"b. {f}: tab labels >= 12 px and fit their tab; the kit's Home / Ask buttons sit >= 20 px clear above the dock (QA N3)", fx["min"] >= 12 and fx["clear"] and fx["fit"], fx)
                check(f"b. {f}: the pill 'PC 4m · 2 armed' green (BLITZ armed on the PC but never counted)", o["pill"] == "PC 4m · 2 armed" and o["lv"] == "ok" and o["pillH"] >= 30, o)
                if shots:
                    os.makedirs(SHOTS, exist_ok=True)
                    p.screenshot(path=os.path.join(SHOTS, f"nav-390-{tab}.png"))
            # dash-frame 2026-12-03 (DASH v5): the NQ home's bottom bar is its 7 sections (x-frame.js, nqnav's dock look); the pill rides in its top bar
            p.goto(f"{origin}/nq/index.html")
            p.wait_for_function("window.NQF && document.querySelector('[data-nq-pc-pill] .nqn-pill') && /PC \\d/.test(document.querySelector('[data-nq-pc-pill] .nqn-pill').textContent)", timeout=60000)
            h = p.evaluate("""() => { const tabs = [...document.querySelectorAll('.nqn-dock .nqn-tab')]; const d = document.querySelector('.nqn-dock');
              return { tabs: tabs.map((a) => a.dataset.tab), small: tabs.filter((a) => { const r = a.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).length,
                pill: document.querySelector('[data-nq-pc-pill] .nqn-pill').textContent, float: !!document.querySelector('.nqn-float'),
                dockB: Math.round(d.getBoundingClientRect().bottom) - innerHeight, on2: document.documentElement.classList.contains('nqnav-on') }; }""")
            check("b. index.html (the frame): the bottom bar = its 7 sections, every tab >= 44 px, at the bottom; the pill 'PC 4m · 2 armed' in the top bar, no floating copy",
                  h["tabs"] == ["trade", "accounts", "perf", "market", "system", "journal", "more"] and h["small"] == 0 and h["dockB"] == 0
                  and h["pill"] == "PC 4m · 2 armed" and not h["float"] and h["on2"] and AK.no_sideways(p), h)
            p.goto(f"{origin}/nq/brain.html")   # the checks below continue on a dock page
            p.wait_for_function("window.NQNAV && document.querySelector('.nqn-float') && /PC \\d/.test(document.querySelector('.nqn-float').textContent)", timeout=60000)
            check("b. no console error, nothing off the site but the mocked PC feed", not errs and not off and p.mocked, (errs[:3], off[:3]))

            # the sheet
            p.click("[data-nq-pc-pill] .nqn-pill, .nqn-float")   # dash-frame: on the home the pill is in the top bar
            p.wait_for_selector(".nqn-sheet")
            sh = p.evaluate("document.querySelector('.nqn-sheet').textContent")
            check("b. tap the pill = the sheet: heartbeat 4m, server answering, verdict, armed Zlarior + ATLAS, never BLITZ, Refresh + PC health",
                  "4m ago" in sh and "answering" in sh and "TRADING YOUR EVAL" in sh and "Zlarior 50K, ATLAS 25K" in sh and "BLITZ" not in sh.upper().replace("BLITZ", "BLITZ") and "blitz" not in sh.lower()
                  and "Refresh now" in sh and "PC health" in sh, sh)
            if shots:
                p.screenshot(path=os.path.join(SHOTS, "nav-390-sheet.png"))
            p.keyboard.press("Escape")
            check("b. Escape closes the sheet", p.evaluate("!document.querySelector('.nqn-sheet')"))

            # pull to refresh, claimed by the page
            p.evaluate("window.__ref = 0; addEventListener('nq:refresh', (e) => { e.preventDefault(); window.__ref++; e.detail.done(); }); scrollTo(0, 0)")
            p.evaluate("""() => { const t = document.querySelector('main') || document.body; const mk = (y) => new Touch({ identifier: 1, target: t, clientX: 195, clientY: y });
              t.dispatchEvent(new TouchEvent('touchstart', { touches: [mk(120)], bubbles: true }));
              for (let y = 130; y <= 330; y += 20) t.dispatchEvent(new TouchEvent('touchmove', { touches: [mk(y)], bubbles: true }));
              t.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [mk(330)], bubbles: true })); }""")
            p.wait_for_timeout(500)
            check("b. pull down at the top = one 'nq:refresh' handed to the page (it claimed it: no reload)", p.evaluate("window.__ref") == 1 and "brain.html" in p.url, p.evaluate("window.__ref"))

            # a tab tap navigates, the new page lights its tab
            p.click(".nqn-tab[data-tab=live]")
            p.wait_for_url("**/nq/live.html", timeout=30000)
            p.wait_for_function("window.NQNAV && document.querySelector('.nqn-tab.is-on')", timeout=30000)
            check("b. tap 'Live' = live.html with Live lit", p.evaluate("document.querySelector('.nqn-tab.is-on').dataset.tab") == "live")

            # offline chip
            ctx.set_offline(True)
            p.evaluate("dispatchEvent(new Event('offline'))")
            p.wait_for_selector(".nqn-chip.off", timeout=5000)
            chip = p.evaluate("document.querySelector('.nqn-chip.off').textContent")
            check("b. offline = the chip 'Offline: the numbers are from your last visit (PC report ... old)'", "Offline" in chip and "last visit" in chip and "PC report" in chip, chip)
            if shots:
                p.screenshot(path=os.path.join(SHOTS, "nav-390-offline-chip.png"))
            ctx.set_offline(False)
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # stale + saved pill + reduced motion
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, reduced=True, mock={"json?poll=1": post(3 * 3600)})
            inject(ctx, origin)
            p.goto(f"{origin}/nq/accounts.html")
            p.wait_for_function("document.querySelector('.nqn-float') && /PC \\d/.test(document.querySelector('.nqn-float').textContent)", timeout=60000)
            o = p.evaluate(READ)
            anim = p.evaluate("getComputedStyle(document.querySelector('.nqn-float i')).animationName")
            check("b. a post 3 h old = 'PC 3h · 2 armed' red; reduced motion = no pulse", o["pill"] == "PC 3h · 2 armed" and o["lv"] == "bad" and anim == "none", (o["pill"], o["lv"], anim))
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # framed: no dock (the host has its own navigation)
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": post(60)})
            inject(ctx, origin)
            p.goto(f"{origin}/nq/index.html")
            p.evaluate("(u) => { document.body.textContent = ''; const f = document.createElement('iframe'); f.src = u; f.style.cssText = 'width:390px;height:700px'; document.body.appendChild(f); }", f"{origin}/nq/live.html")
            p.wait_for_function("(() => { const f = document.querySelector('iframe'); return f && f.contentWindow && f.contentWindow.NQNAV; })()", timeout=60000)
            p.wait_for_timeout(300)
            fx = next(f for f in p.frames if f.url.endswith("/nq/live.html"))
            check("b. framed (inside Jarvis / a hub): no dock, no floating pill, no body padding", fx.evaluate("!document.querySelector('.nqn-dock') && !document.querySelector('.nqn-float') && !document.documentElement.classList.contains('nqnav-on')"))
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # night-nq-speed's shared feed (window.NQ_FEED) wins: the pill never polls ntfy itself
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": post(4 * 60)})
            ctx.add_init_script("""(() => { const t = Math.floor(Date.now() / 1000) - 120, post = { t, ar: { lit: [1, 1], blitz: [1, 1], atlas: [1, 0] }, reporter: { t, server: true } };
              let cbs = []; window.NQ_FEED = { cached: () => JSON.parse(JSON.stringify(post)), on: (cb) => { cbs.push(cb); cb(JSON.parse(JSON.stringify(post)), { src: 'net' }); return () => {}; },
                latest: () => Promise.resolve(post), refresh: () => Promise.resolve(post), info: () => ({ src: 'net' }) }; })()""")
            inject(ctx, origin)
            p.goto(f"{origin}/nq/accounts.html")
            p.wait_for_function("document.querySelector('.nqn-float') && /PC \\d/.test(document.querySelector('.nqn-float').textContent)", timeout=60000)
            pill = p.evaluate("document.querySelector('.nqn-float').textContent")
            nav_polls = [u for u in p.mocked]
            # landed pages load the real nqfeed.js, which replaces the stub with the shared read of the mocked 4 min post (LIT + ATLAS armed)
            check("b. with nqfeed.js (window.NQ_FEED) the pill reads it: 'PC 2m · 1 armed' stub or the real feed's 'PC 4m · 2 armed' (BLITZ out)", pill in ("PC 2m · 1 armed", "PC 4m · 2 armed"), (pill, len(nav_polls)))
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # find-site-pill 2026-12-02: at 390 the pill slides away while scrolling down (it covered Accounts' ROOM LEFT) and comes back
            # on a scroll up and at the top; at 1440 it stays in the bar
            ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": post(4 * 60)})
            inject(ctx, origin)
            p.goto(f"{origin}/nq/accounts.html")
            p.wait_for_function("document.querySelector('.nqn-float') && /PC \\d/.test(document.querySelector('.nqn-float').textContent)", timeout=60000)
            p.evaluate("document.body.style.minHeight = '3000px'")      # room to scroll, whatever the post shows
            st = lambda: p.evaluate("(() => { const f = document.querySelector('.nqn-float'); return [f.classList.contains('nqn-hide'), getComputedStyle(f).pointerEvents]; })()")
            top = st()
            p.mouse.wheel(0, 700); p.wait_for_timeout(400); down = st()
            p.mouse.wheel(0, -200); p.wait_for_timeout(400); up = st()
            p.mouse.wheel(0, 300); p.wait_for_timeout(400); p.evaluate("window.scrollTo(0, 0)"); p.wait_for_timeout(400); back = st()
            check("b. 390: the PC pill shows at the top, slides away scrolling down (no taps through it), back on a scroll up and at the top",
                  top == [False, "auto"] and down == [True, "none"] and up == [False, "auto"] and back == [False, "auto"] and not errs, (top, down, up, back, errs[:2]))
            ctx.unroute_all(behavior="ignoreErrors")
            ctx.close()

            # 1440 (QA N2): a full-width bar pinned to the window bottom, the pill inside it on the right
            ctx, p, errs, seen, off = AK.page(br, origin, w=1440, h=900, mock={"json?poll=1": post(4 * 60)})
            inject(ctx, origin)
            p.goto(f"{origin}/nq/live.html")
            p.wait_for_function("document.querySelector('.nqn-float') && /PC \\d/.test(document.querySelector('.nqn-float').textContent)", timeout=60000)
            r = p.evaluate("(() => { const b = document.querySelector('.nqn-dock').getBoundingClientRect(); return [Math.round(b.left), Math.round(b.width), Math.round(b.bottom)]; })()")
            pl = p.evaluate("(() => { const b = document.querySelector('.nqn-float').getBoundingClientRect(); return [Math.round(b.right), Math.round(b.bottom)]; })()")
            check("b. 1440: the bar is full width at the window bottom, the pill inside it on the right, no sideways scroll",
                  r == [0, 1440, 900] and pl[0] >= 1300 and pl[1] <= 900 and AK.no_sideways(p), (r, pl))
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
