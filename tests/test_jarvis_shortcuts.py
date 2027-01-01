"""Siri + Shortcuts pack (tools/web_public/jarvis/shortcuts.html + shortcuts.js, team JARVIS 2026-11-20, owner: "Olympus should work like a real
app from the home screen") and Jarvis's one-time "Add to Home Screen" hint. Chromium at 390 x 844 on a local copy of the site:
  a. the files: a classic script, text through textContent only, no account ids anywhere on the page
  b. the page (2027-01-01): "Hey Siri, JARVIS" in three steps, twelve ready sentences whose links ask renaissance/more.html, the house table
     from anywhere-house.js, what an iPhone page cannot do; no sideways scroll at 402 and 320; the status link from status_feed.json.
     The recipes and their sentences: tests/test_p0101_phone_siri.cjs
  c. Jarvis on an iPhone in Safari: the "Make it an app" hint once (Siri shortcuts button); not again after it was seen; never on a
     computer and never when opened from the Home Screen
    python -X utf8 -m tests.test_jarvis_shortcuts      (temp server; ~60 s)
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import shutil
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
RESULTS = []
IPHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"


def check(name, ok, info=None):
    RESULTS.append((name, bool(ok)))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k):
        pass


def serve(root):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    from playwright.sync_api import sync_playwright
    js = open(os.path.join(WEB, "jarvis", "shortcuts.js"), encoding="utf-8").read()
    check("a. shortcuts.js: a classic script, textContent only (no innerHTML)", "innerHTML" not in js and not re.search(r"^\s*(import|export)\s", js, re.M), None)
    topic = json.load(open(os.path.join(WEB, "status_feed.json"), encoding="utf-8"))["topic"]
    srv = serve(WEB)
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    tmp = tempfile.mkdtemp(prefix="jsc_")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
            ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())
            p = ctx.new_page()
            errs = []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto(base + "jarvis/shortcuts.html", wait_until="load")
            p.wait_for_function("window.SHORTCUTS && window.SHORTCUTS.ready", timeout=15000)
            heads = p.locator(".sc-card summary").evaluate_all("(l) => l.map((e) => e.textContent)")
            check("b. one main shortcut and twelve ready sentences", p.locator("#h-main").inner_text() == "Hey Siri, JARVIS" and len(heads) == 12 and heads[0] == "How are my accounts" and "Open NQ" in heads, heads)
            links = p.locator(".sc-card").evaluate_all("(l) => l.map((e) => e.dataset.link)")
            ask = p.evaluate("SHORTCUTS.ask")              # ...more.html#k=<his code>&say=  (what stands behind # never reaches a server)
            check("b. one address: this site, his words behind the #", ask.startswith(base + "renaissance/more.html#") and re.search(r"#(k=[\w-]{6,40}&)?say=$", ask), ask)
            check("b. every sentence asks JARVIS on this site, or opens a page of it", sum(u.startswith(ask) and len(u) > len(ask) for u in links) == 11 and base + "nq/" in links and len(set(links)) == 12, links)
            check("b. the main link is the ask address, and it asks in words he already answers", p.locator("#main .url").text_content() == ask and ask + "How%20did%20we%20do%20today%3F" in links, None)
            check("b. the main one: three steps with a picture each, New shortcut and Try it use Apple's own addresses", p.locator("#main ol li").count() == 3 and p.locator("#main ol li > svg.pic").count() == 3 and p.locator("#main a").evaluate_all("(l) => l.map((a) => a.getAttribute('href')).join()") == "shortcuts://create-shortcut,shortcuts://run-shortcut?name=JARVIS", None)
            house = p.locator("#house .rows li").evaluate_all("(l) => l.map((e) => e.textContent)")
            check("b. the house table comes from the code that runs it", len(house) >= 9 and any("Lights Off" in x and "Control Home" in x for x in house), house[:3])
            check("b. it says what an iPhone page cannot do", all(w in p.locator("#truth").inner_text() for w in ("Safari", "tap once", "locked", "closed")), None)
            p.evaluate("document.querySelectorAll('details').forEach((d) => { d.open = true; })")
            feed = f"https://ntfy.sh/{topic}/json?poll=1&since=latest"
            check("b. the status link comes from status_feed.json (the PC's latest public post)", p.locator("#sc-quiet .url").inner_text() == feed, None)
            for w in (402, 320):
                p.set_viewport_size({"width": w, "height": 844})
                m = p.evaluate("""() => ({ sw: document.documentElement.scrollWidth, small: [...document.querySelectorAll('main button, main a, summary')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).length,
                  tiny: [...document.querySelectorAll('main p, main li, h2, summary')].filter((e) => e.getClientRects().length && parseFloat(getComputedStyle(e).fontSize) < 17).length, text: document.querySelector('main').innerText })""")
                check(f"b. no sideways scroll at {w} px, 44 px+ targets, 17 px+ text", m["sw"] <= w and m["small"] == 0 and m["tiny"] == 0, {k: m[k] for k in ("sw", "small", "tiny")})
            _ids = re.findall(r"mffu|b25k|eval_|\b\d{4,}\b", re.sub(r"https?://\S+", " ", m["text"].lower()))
            check("a. no account ids on the page (names and dollars only)", not _ids, _ids[:5])
            btn = p.locator("#main button").first
            btn.click()
            try:                                            # the clipboard answers a moment later
                p.wait_for_function("/^(Copied|Hold the link to copy)$/.test(document.querySelector('#main button').textContent)", timeout=5000)
            except Exception:                               # noqa: BLE001 - reported below
                pass
            check("b. Copy works (or selects the link when the clipboard is not allowed)", btn.inner_text() in ("Copied", "Hold the link to copy"), btn.inner_text())
            check("b. no page errors", not errs, errs[:3])
            ctx.close()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
            ctx.route(re.compile(r".*/status_feed\.json.*"), lambda r: r.fulfill(status=404, body=""))
            p = ctx.new_page()
            p.goto(base + "jarvis/shortcuts.html", wait_until="load")
            p.wait_for_function("window.SHORTCUTS && window.SHORTCUTS.ready", timeout=15000)
            check("b. no status_feed.json: it says so, the twelve stay", "not available on this copy" in p.locator("#sc-quiet").text_content() and p.locator(".sc-card").count() == 12, None)
            ctx.close()
            # c. the hint on Jarvis
            def jarvis(ua, standalone=False, seen=False, fresh=False):
                c = b.new_context(viewport={"width": 390, "height": 844}, user_agent=ua, is_mobile=True, has_touch=True, service_workers="block")
                c.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())
                c.add_init_script("try { localStorage.setItem('jarvis.seen', JSON.stringify('j9')); localStorage.setItem('jarvis.tour.seen', '1'); localStorage.setItem('olympus.tour.done', '1');"
                                  " localStorage.setItem('jarvis.intro', 'off'); localStorage.setItem('jarvis.speak', 'off'); localStorage.setItem('jarvis.alerts.v1', JSON.stringify({ speak: false, brief: false }));"
                                  + (" localStorage.setItem('jarvis.pinHint', '1');" if seen else "")
                                  # HOME FIRST (2026-11-22): an installed-app launch goes to Home (gate/) once per launch; Jarvis is then
                                  # opened from Home's tile in the same session, which is how a Home Screen user reaches this page
                                  + (" sessionStorage.setItem('olympus.home.v1', '1');" if standalone and not fresh else "") + " } catch (e) {}"
                                  + (" Object.defineProperty(navigator, 'standalone', { get: () => true });" if standalone else ""))
                pg = c.new_page()
                pg.goto(base + "jarvis/", wait_until="load")
                if fresh:
                    return c, pg
                pg.wait_for_function("document.documentElement.dataset.ready", timeout=60000)
                return c, pg
            hint = "(() => { const b = document.getElementById('wnb'); return !!b && !b.hidden && /Add to Home Screen/.test(b.textContent); })()"
            c, pg = jarvis(IPHONE_UA)
            try:
                pg.wait_for_function(hint, timeout=40000)
                shown = True
            except Exception:                               # noqa: BLE001 - reported
                shown = False
            btn = pg.locator("#wnbA").inner_text() if shown else ""
            check("c. iPhone Safari: 'Make it an app' once, with a Siri shortcuts button", shown and btn == "Siri shortcuts" and pg.evaluate("localStorage.getItem('jarvis.pinHint')") == "1", btn)
            if shown:
                pg.click("#wnbA")
                pg.wait_for_url(re.compile(r".*/jarvis/shortcuts\.html$"), timeout=10000)
                check("c. the button opens the Siri shortcuts page", pg.url.endswith("/jarvis/shortcuts.html"), pg.url)
            c.close()
            c, pg = jarvis(IPHONE_UA, True, fresh=True)             # a fresh Home Screen launch lands on Home, not on Jarvis
            try:
                pg.wait_for_url(re.compile(r".*/renaissance/home\.html$"), timeout=15000)   # w1211 dash-entry: Home = renaissance/home.html (was gate/)
            except Exception:                               # noqa: BLE001 - reported
                pass
            check("c. a fresh Home Screen launch goes to Home (renaissance/home.html) first, as HOME FIRST says", pg.url.endswith("/renaissance/home.html"), pg.url)
            c.close()
            for label, ua, standalone, seen in (("seen before", IPHONE_UA, False, True), ("opened from the Home Screen", IPHONE_UA, True, False), ("a computer", None, False, False)):
                c, pg = jarvis(ua or "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", standalone, seen)
                pg.wait_for_timeout(16000)
                check(f"c. no hint when {label}", not pg.evaluate(hint), None)
                c.close()
            b.close()
    finally:
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, ok in RESULTS if not ok]
    print(f"\njarvis shortcuts: {len(RESULTS) - len(bad)}/{len(RESULTS)} {'ALL PASS' if not bad else 'FAILED'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
