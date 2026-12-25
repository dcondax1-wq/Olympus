"""Data hub 10, Rates & Fed page parts (day-1220-hubs-rates; renaissance/hubs/rates.html + s_rates.js, data nq/hubs/rates.json).

  static   s_rates.js: the smoother surface (5-day smoothing fading out at the front, a monotone cubic across maturities), the glowing
           'today' tube (core + halo, a light running along it), the TIPS curtain from rates.json real.rows, the live Fed countdown
           (fomc.next_at, one text node, paused while hidden), the Today line from rates.json story; rates.html: the six stats
  browser  402 x 874: the countdown ticks ('in 38d 03:41:12'), the six stats are filled (2s10s with its plain state, next Fed, NQ 2-4 PM
           on Fed days with the normal afternoon, 10-yr after inflation, inflation priced in, 3-month to 10-yr gap), Today = 'The curve
           says ...', a 'Real 10Y' label in the 3D view, no $ / account word / bot name, 0 page errors; with no next_at the label stays
           'Next Fed decision · in n d'

    python -X utf8 -m tests.test_rates_hub          # ~30 s
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
HUB = os.path.join(WEB, "renaissance", "hubs")
BANNED = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  -> " + str(why)[:300]))


def static():
    js = open(os.path.join(HUB, "s_rates.js"), encoding="utf-8").read()
    html = open(os.path.join(HUB, "rates.html"), encoding="utf-8").read()
    # team-1225: the surface became a rack of glass plates, each one a real day's curve (no smoothing over days), and the running light left
    check("s_rates.js: each plate is one real day's curve, a monotone cubic across maturities (never past a real yield)", "Fritsch-Carlson" in js)
    check("s_rates.js: film kit (studio light, polished floor, the grade pass) and a year slider", "from './film.js" in js and "studio(" in js and "Grade" in js and "scrub" in js)
    check("s_rates.js: TIPS curtain from rates.json real.rows", "(r.real || {}).rows" in js and "realT" in js and "0x3fe0c5" in js)
    check("s_rates.js: live Fed countdown (fomc.next_at, paused while hidden)", "function countdown" in js and "f.next_at" in js and "if (DOC.hidden) return;" in js)
    check("s_rates.js: Today line from rates.json story", "r.story" in js)
    for k in ("s210", "fed", "nqf", "r10", "be10", "s3m"):
        check("rates.html: stat %s" % k, ('data-k="%s"' % k) in html and ('data-k="%sK"' % k) in html)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    from playwright.sync_api import sync_playwright
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            ctx = b.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "renaissance/hubs/rates.html", wait_until="load")
            pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 20", timeout=45000)
            pg.wait_for_timeout(4200)
            g = lambda k: pg.evaluate("(k) => { const e = document.querySelector('[data-k=\"' + k + '\"]'); return e ? e.innerText : ''; }", k)
            c1 = g("fedK")
            pg.wait_for_timeout(1300)
            c2 = g("fedK")
            j = json.load(open(os.path.join(WEB, "nq", "hubs", "rates.json"), encoding="utf-8"))
            if (j.get("fomc") or {}).get("next_at"):
                check("countdown ticks to the next Fed statement", re.search(r"in (\d+d )?\d\d:\d\d:\d\d", c1, re.I) and c1 != c2, (c1, c2))
            st = (j.get("note") or {}).get("state", "")
            check("2s10s stat with its plain state", g("s210").endswith("bp") and st.upper() in g("s210K").upper(), (g("s210"), g("s210K")))
            check("NQ 2-4 PM on Fed days vs a normal afternoon", g("nqf").startswith("±") and "NORMAL" in g("nqfK").upper(), (g("nqf"), g("nqfK")))
            check("TIPS: 10-yr after inflation + inflation priced in", g("r10").endswith("%") and g("be10").endswith("%"), (g("r10"), g("be10")))
            check("3-month to 10-yr gap", g("s3m").endswith("bp"), g("s3m"))
            one = pg.evaluate("() => (document.querySelector('.hub-one') || {}).innerText || ''")
            check("the line under the title says what it means for NQ", "NQ" in one and len(one) > 40, one[:100])
            check("'the curve says ...' is kept in the longer text", "The curve says" in pg.evaluate("() => (document.querySelector('.hub-cap') || {}).textContent || ''"))
            tags = pg.evaluate("() => [...document.querySelectorAll('.hub-tag')].map(t => t.innerText).join(' | ')")
            check("3D labels: 'Real 10Y' and the 2s10s state", "REAL 10Y" in tags.upper() and ("2S10S" in tags.upper()), tags[:200])
            txt = pg.evaluate("() => document.body.innerText")
            bad = BANNED.search(txt)
            check("no $ amount, account word or bot name", not bad, bad.group(0) if bad else "")
            check("0 page errors", not errs, "; ".join(errs)[:300])
            pg.close()
            # an old file without next_at / real / note: the page still reads (plain label, dashes)
            old = {k: v for k, v in j.items() if k not in ("real", "note", "story", "headline", "data_day")}
            old["fomc"] = {k: v for k, v in j["fomc"].items() if k not in ("next_at", "upcoming")}
            body = json.dumps(old)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.route("**/nq/hubs/rates.json*", lambda rt, rq: rt.fulfill(status=200, content_type="application/json", body=body))
            pg.goto(base + "renaissance/hubs/rates.html", wait_until="load")
            pg.wait_for_function("window.HUB && window.HUB.ready", timeout=45000)
            pg.wait_for_timeout(1500)
            check("an older rates.json (no real / note / next_at): plain label, no errors", "NEXT FED DECISION" in g("fedK").upper() and g("r10") == "—" and not errs, (g("fedK"), g("r10"), errs))
            ctx.close()
            b.close()
    finally:
        srv.shutdown()


def main():
    static()
    if "--static" not in sys.argv:
        browser()
    print("%d/%d passed" % (sum(RES), len(RES)))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
