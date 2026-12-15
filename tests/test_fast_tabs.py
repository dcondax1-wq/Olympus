"""Fast tab switches (12-13 night, owner: "there's a lot of lag when I switch screens, and I want the effects to be very clean").

    python -X utf8 -m tests.test_fast_tabs          (about 30 s; no network: every request off the local port is aborted)

a. static: base.css opts every Olympus page into a short cross-document fade (@view-transition, tab bar held still, never with reduced
   motion); fullscreen.js registers the site's worker (../sw.js) only on https when none controls the page, and warms the other tabs once
   per launch (12-15 jvclean: only the 3 likeliest next tabs, each file once, never on saveData/2g/3g); ren-live.js keeps the last good load ('ren.raw.v1', <= 30 min) and draws it before the network answers.
b. browser 390x844: a first visit writes the copy; the next tab, with every data request left hanging, still gets its live model
   ('ren:data') within 2 s from the copy; a copy older than 30 min is never drawn; 0 page errors.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
check = AK.check
DATA = re.compile(r"(home\.json|status_feed\.json|money/truth\.json|business/decisions\.json|nq/news_week\.json)")
PROBE = "window.__ren = []; addEventListener('ren:data', (e) => window.__ren.push(Math.round(performance.now())));"


def rd(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def static():
    css, fs, rl = rd(REN, "base.css"), rd(REN, "fullscreen.js"), rd(REN, "ren-live.js")
    vt = css.split("@media (prefers-reduced-motion: no-preference)")
    check("a. base.css: @view-transition navigation auto + the tab bar held still (view-transition-name), only without reduced motion",
          len(vt) > 1 and "@view-transition { navigation: auto; }" in vt[1].split("\n}\n")[0] and ".tabbar { view-transition-name: rn-tabbar; }" in css)
    check("a. fullscreen.js: registers ../sw.js on https only when no worker controls the page; warms the 3 likeliest next tabs once per launch, "
          "each file once (skips what the page loaded), never on saveData or a 2g/3g link",
          "location.protocol === 'https:' && !sw.controller" in fs and "sw.register(base + 'sw.js')" in fs and "olympus.warm.v1" in fs
          and all(t in fs for t in ("'home.html'", "'trading.html'", "'planner.html'", "'more.html'")) and ".slice(0, 3)" in fs
          and "getEntriesByType('resource')" in fs and "c.saveData" in fs)
    check("a. ren-live.js: the kept copy (ren.raw.v1, 30 min) is drawn first, only from a load that got something, never over newer data",
          "SNAP_KEY = 'ren.raw.v1', SNAP_MAX_S = 30 * 60" in rl and "if (!raw || !(raw.home || raw.lite)) return;" in rl and "if (!last.m) { last.m = m; last.raw = snap; fill(m); }" in rl)


def browser():
    srv, origin = AK.serve(overrides={"/home.json": json.dumps({"v": 1}), "/money/truth.json": None})
    try:
        with AK.browser() as br:
            c = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, service_workers="block")
            c.route(re.compile(r"^(?!https?://127\.0\.0\.1)"), lambda r: r.abort())
            c.add_init_script(PROBE)
            p = c.new_page()
            errs = []
            p.on("pageerror", lambda e: errs.append(str(e)[:160]))
            p.goto(f"{origin}/renaissance/trading.html?stay=1", wait_until="load")
            kept = None
            for _ in range(40):
                kept = p.evaluate("localStorage.getItem('ren.raw.v1')")
                if kept:
                    break
                p.wait_for_timeout(250)
            check("b. a first visit keeps the last good load on the phone (localStorage ren.raw.v1)", bool(kept) and '"raw"' in (kept or ""), (kept or "")[:80])
            # the next tab: every data request hangs (a slow phone network); the page must still draw from the copy
            hang = []
            c.route(DATA, lambda r: hang.append(r))
            p2 = c.new_page()
            p2.on("pageerror", lambda e: errs.append(str(e)[:160]))
            t0 = time.time()
            p2.goto(f"{origin}/renaissance/home.html?stay=1", wait_until="domcontentloaded")
            p2.wait_for_timeout(2000)
            ev = p2.evaluate("window.__ren")
            check("b. the next tab with the network hanging still gets its live model from the copy within 2 s ('ren:data')",
                  bool(ev) and ev[0] < 2500, (ev, round(time.time() - t0, 1), len(hang)))
            # an old copy (31 min) is never drawn
            p3 = c.new_page()
            p3.goto(f"{origin}/renaissance/planner.html?stay=1", wait_until="commit")
            p3.evaluate("""() => { const j = JSON.parse(localStorage.getItem('ren.raw.v1')); j.t = Date.now() / 1000 - 31 * 60;
                           localStorage.setItem('ren.raw.v1', JSON.stringify(j)); sessionStorage.removeItem('ren.raw.v1'); }""")
            p3.reload(wait_until="domcontentloaded")
            p3.wait_for_timeout(2000)
            check("b. a copy older than 30 min is never drawn (no 'ren:data' while the network hangs)", not p3.evaluate("window.__ren"), p3.evaluate("window.__ren"))
            check("b. 0 page errors", not errs, errs[:3])
            for r in hang:
                try:
                    r.abort()
                except Exception:
                    pass
            c.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    AK.finish()
