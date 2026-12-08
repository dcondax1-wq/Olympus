"""OMEGA brain screens (night-omega-brain 2026-12-08): Prometheus (the 3D brain), Genesis (the discovery lab), Poseidon (the liquidity
ocean), Reactor (the research engine). tools/web_public/omega/{prometheus,genesis,poseidon,reactor}.* + cortex.js (data) + prometheus-gl.js.

  a. static   each page: data-ag-nonav, kit.css + kit.js (module), theme-color #07060B, robots noindex, perf.js before kit.css;
              no hidden bot's name outside the filters that hide it, no 6+ digit number (account ids), no unbought #3 outside the
              filter, no absolute URL (SVG namespace aside), nothing that posts or orders.
  b. model    (in the browser, SAMPLE data, no network) date-only stamps, the private filter + "left out" count, every brain region
              "waiting" with no file, Poseidon's bar words.
  c. pages    393 x 852 and 375 x 667 with every JSON missing and the PC feed silent: 0 page errors, no sideways scroll, says
              "waiting"; then SAMPLE files: Poseidon draws the day (footprint rows, no "waiting" on the ocean), Reactor shows a CRONOS
              task as failed only because its file says so, Genesis never shows the hidden bot.

    python -X utf8 -m tests.test_omega_brain            (--static: only a.)
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
OM = os.path.join(WEB, "omega")
PAGES = ["prometheus", "genesis", "poseidon", "reactor"]
CODE = ["cortex.js", "prometheus-gl.js"] + [f"{p}.{x}" for p in PAGES for x in ("html", "css", "js")]
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def read(name):
    with open(os.path.join(OM, name), encoding="utf-8") as fh:
        return fh.read()


# ------------------------------------------------------------------------------------------------ a. static
def test_static():
    for p in PAGES:
        h = read(p + ".html")
        check(f"a. {p}.html: data-ag-nonav, kit.css + its module, theme-color #07060B, robots noindex, perf.js before kit.css",
              "data-ag-nonav" in h and 'href="kit.css' in h and re.search(r'<script type="module" src="' + p + r'\.js', h)
              and re.search(r'name="theme-color" content="#07060B"', h, re.I) and 'name="robots" content="noindex"' in h
              and 0 <= h.find("perf.js") < h.find("kit.css") and 'class="o-page' in h and "viewport-fit=cover" in h, p)
        js = read(p + ".js")
        check(f"a. {p}.js imports ./kit.js and boots with its art", "from './kit.js'" in js and re.search(r"boot\(\{\s*art:", js))
    bad = {}
    for f in CODE:
        s = read(f)
        # the filters that HIDE the hidden bot and the unbought slot have to name them; nothing else may
        s2 = "\n".join(ln for ln in s.splitlines() if not re.search(r"\b(?:HIDDEN_RE|PRIVATE_RE)\s*=", ln))
        hits = [w for w, rx in (("hidden bot", r"blitz"), ("6+ digit number", r"(?<![.\dxX#])\d{6,}"), ("rapid #3", r"rapid ?eod ?50k ?#?3|rapid3"),
                                ("absolute URL", r"https?://(?!www\.w3\.org/)"),
                                ("an order call", r"\b(?:place_?order|submitOrder|/order\b|method:\s*'(?:POST|PUT|DELETE)')"))
                if re.search(rx, s2, re.I)]
        if hits:
            bad[f] = hits
    check(f"a. {len(CODE)} files: no hidden bot's name, no 6+ digit id, no rapid #3, no absolute URL, nothing that posts or orders", not bad, bad)
    check("a. the kit is used, not forked (no page CSS redefines the kit's tokens on :root)",
          not any(re.search(r":root\s*\{", read(p + ".css")) for p in PAGES))
    g = read("prometheus.js")
    check("a. prometheus: the 3D view has a 2D fallback (?gl=0, no WebGL, a lost context) and Terminal pauses it",
          "?gl=0" in g.replace("[?&]gl=0", "?gl=0") and "fallback(" in g and "onLost" in g and "pause" in g)


# ------------------------------------------------------------------------------------------------ the browser part
class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_H, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def sample():
    """SAMPLE files made up for the test (no real account, no id, no real research)"""
    now = int(time.time())
    cells = lambda base: [[base, 12, 4], [base + 2, 30, 31], [base + 4, 3, 22]]   # noqa: E731
    bars = [{"t": "09:30", "o": 100.0, "h": 106.0, "l": 100.0, "c": 104.0, "v": 102, "d": 12, "big": 0, "cells": cells(100.0), "abs": []},
            {"t": "09:35", "o": 104.0, "h": 108.0, "l": 102.0, "c": 103.0, "v": 102, "d": -6, "big": 0, "cells": cells(102.0),
             "abs": [{"side": "high", "who": "sellers", "px": 108.0, "vz": 40, "dz": 18}]},
            {"t": "09:40", "o": 103.0, "h": 104.0, "l": 98.0, "c": 99.0, "v": 102, "d": -20, "big": -21, "cells": cells(98.0), "abs": []}]
    strip = {"v": 1, "day": "2026-12-04", "tick": 0.25, "bucket": 2.0, "paper": True, "bars": bars}
    days = {"v": 1, "made": now - 3600, "cols": ["day", "d", "v", "o", "c", "cvd"],
            "days": [["2026-12-03", -400, 600000, 100.0, 98.0, -400], ["2026-12-04", 300, 650000, 98.0, 99.0, -100]]}
    hub = {"v": 1, "built": time.strftime("%Y-%m-%d"), "counts": {}, "items": [
        {"id": "s1", "title": "SAMPLE lead idea", "status": "lead", "date": time.strftime("%Y-%m-%d"), "summary": "SAMPLE"},
        {"id": "s2", "title": "SAMPLE " + "BL" + "ITZ paper bot", "status": "lead", "date": time.strftime("%Y-%m-%d"), "summary": "hidden"},
        {"id": "s3", "title": "SAMPLE rejected idea", "status": "rejected", "date": "2026-10-01", "summary": "SAMPLE"}]}
    cronos = {"v": 1, "published": True, "t": now - 1800, "built": "SAMPLE", "tasks": {
        "fates": {"task": "fates", "ok": False, "error": "SAMPLE failure", "last_run_t": now - 1900, "seconds": 3, "cadence": "nightly"},
        "odeon": {"task": "odeon", "ok": True, "last_run_t": now - 1900, "seconds": 2, "cadence": "nightly"}}}
    return {"nq/of_strip.json": strip, "nq/of_days.json": days, "research/hub.json": hub, "cronos/status.json": cronos}


MODEL = r"""async () => {
  const C = await import('./cortex.js?v=1'), out = {};
  const t = C.when('2026-11-26'), p = C.etParts(t);
  out.dateOnly = p ? p.hm : null;
  const h = C.normHub({ built: '2026-12-01', items: [{ id: 'a', title: 'x', status: 'lead' }, { id: 'b', title: 'BL' + 'ITZ y', status: 'lead' }, { id: 'c', title: 'z', status: 'rejected' }] });
  out.hub = [h.items.length, h.left, C.hubCounts(h).total];
  out.hidden = ['BL' + 'ITZ lab', 'Rapid EOD 50K #3', 'Rapid EOD 25K', 'ATLAS 25K'].map((s) => C.HIDDEN_RE.test(s));
  const R = C.brainRegions({});
  out.regions = [R.length, R.filter((r) => r.state !== 'waiting').map((r) => r.id).join(','), R.filter((r) => /\$\s?\d/.test(String(r.value || ''))).length];
  return out;
}"""


def test_browser():
    from playwright.sync_api import sync_playwright
    try:
        from tests import browser_kit as BK
    except Exception:  # noqa: BLE001
        BK = None
    srv, base = serve()
    fx = sample()
    with sync_playwright() as pw:
        br = BK.launch(pw) if BK else pw.chromium.launch()

        def page(path, data, w, h, wait=900):
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=IPHONE, service_workers="block")
            ctx.add_init_script("try { localStorage.setItem('olympus.installhint.v1', '1'); } catch (e) {}")
            # nothing leaves the machine: the PC feed answers nothing, every data file is missing unless SAMPLE gives it
            ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))

            def js(r):
                rel = r.request.url.split("?")[0].split(base + "/", 1)[-1]
                if rel in data:
                    return r.fulfill(status=200, content_type="application/json", body=json.dumps(data[rel]))
                return r.fulfill(status=404, body="not here")
            ctx.route(re.compile(r"^http://127\.0\.0\.1:\d+/.*\.json(\?.*)?$"), js)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{base}/omega/{path}", wait_until="load", timeout=45000)
            pg.wait_for_timeout(wait)
            return ctx, pg, errs

        # b. the model
        ctx, pg, errs = page("prometheus.html?gl=0", {}, 393, 852)
        m = pg.evaluate(MODEL)
        ctx.close()
        check("b. a date-only stamp counts as the end of that New York day (23:59), never as midnight before it", m["dateOnly"] == "23:59", m["dateOnly"])
        check("b. Research Hub: the hidden bot's item is left out and counted as left out (2 shown, 1 left, 2 counted)", m["hub"] == [2, 1, 2], m["hub"])
        check("b. the hidden bot and the unbought #3 are hidden, the real accounts are not", m["hidden"] == [True, True, False, False], m["hidden"])
        check("b. no files: 9 of 10 brain regions say waiting (only the Temporal Lobe runs on the device clock), none shows a $ number",
          m["regions"] == [10, "temporal", 0], m["regions"])

        # c. every page, no data at all, two phone sizes
        for w, h in ((393, 852), (375, 667)):
            for p in PAGES:
                ctx, pg, errs = page(p + ".html" + ("?gl=0" if p == "prometheus" else ""), {}, w, h)
                r = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, t: document.body.innerText })")
                nums = re.findall(r"\$\s?\d[\d,]*", r["t"])
                check(f"c. {p} {w}x{h}, no data: 0 page errors, no sideways scroll, says waiting, no $ number invented",
                      not errs and r["sw"] <= r["iw"] and "waiting" in r["t"].lower() and not nums, (errs[:2], r["sw"], r["iw"], nums[:4]))
                ctx.close()
            ctx, pg, errs = page("reactor.html?mode=terminal", {}, w, h)
            r = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth })")
            check(f"c. reactor Terminal {w}x{h}: 0 page errors, no sideways scroll", not errs and r["sw"] <= r["iw"], (errs[:2], r))
            ctx.close()

        # c. SAMPLE files
        ctx, pg, errs = page("poseidon.html", fx, 393, 852, 1500)
        r = pg.evaluate("""() => ({ ocean: !document.getElementById('ocean').hidden, empty: !document.getElementById('oceanEmpty').hidden,
            fp: document.querySelectorAll('#fp tbody tr').length, info: document.getElementById('info').textContent,
            delta: document.getElementById('sDelta').textContent, days: document.getElementById('sDays').textContent,
            sw: document.documentElement.scrollWidth, iw: innerWidth })""")
        check("c. poseidon SAMPLE: the ocean is drawn, footprint rows, the strongest absorption bar picked and described, day delta and days counted",
              r["ocean"] and not r["empty"] and r["fp"] >= 4 and "sellers absorbed the buying" in r["info"] and r["delta"] == "−14" and r["days"] == "2"
              and not errs and r["sw"] <= r["iw"], (r, errs[:2]))
        ctx.close()
        ctx, pg, errs = page("reactor.html", fx, 393, 852, 1500)
        t = pg.evaluate("() => document.getElementById('cronos').innerText + ' || ' + document.getElementById('flow').innerText")
        check("c. reactor SAMPLE: a CRONOS task shows failed + its reason and another completed, only because the file says so; hub counts shown",
              "failed: SAMPLE failure" in t and "completed" in t and "1 private item" in t and not errs, (t[:300], errs[:2]))
        ctx.close()
        ctx, pg, errs = page("genesis.html", fx, 393, 852, 1500)
        t = pg.evaluate("() => document.body.innerText")
        check("c. genesis SAMPLE: the hidden bot's item is never shown, the shown items are", not re.search(r"blitz", t, re.I) and "SAMPLE lead idea" in t and not errs, errs[:2])
        ctx.close()
        br.close()
    srv.shutdown()


def main():
    test_static()
    if "--static" not in sys.argv:
        try:
            from tests import pw_skip
        except Exception:  # noqa: BLE001
            pw_skip = None
        if not (pw_skip and pw_skip.missing("the browser part (b. model, c. pages)")):
            test_browser()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
