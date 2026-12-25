"""MOTION3D on the NQ home (day-olymp3d 2026-12-07; owner: "3D numbers, moving effects, moving activity").
nq/motion3d.js + motion3d.css (loaded after the page's load event), with the Today card (todaycard.js / todaycore.js).

  a. static: no CDN / external URL, textContent only (no innerHTML), reduced motion handled in the css and the js, loops pause
     off-screen (IntersectionObserver) and while hidden (visibilitychange), no BLITZ / account-id words, index.html loads it after load
  b. node: Motion3D.activity is not node-loadable (DOM module), so the privacy scrub is checked in the browser (c)
  c. browser 390x844 (iPhone size, scale 2) with window.TODAY_CARD_FIXTURE (the screenshot's shape: the core "ar" bots only, the
     accounts block trimmed, payout rows cut to their plain line):
       - the count-up ends at the right number ($1,073 to pass) and the element's own text is final the whole time
       - the rows that used to say "room unknown" / "no target in the report" show the numbers from the post's own lines
       - the activity strip shows the PC's events, never BLITZ / an account id
       - the price tag shows "NQ 25,780.25"
       - reduced motion: html.m3-still, no running animation on the strip / sheen / scan, the number shown at once
       - no page error, no sideways scroll
     M3_SHOTS=<dir> saves screenshots (M3_ROOT=<a repo root> serves another tree, e.g. the base, for a before picture).
Run: python -X utf8 -m tests.test_motion3d          (--no-browser skips c)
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
SRC = os.environ.get("M3_ROOT") or ROOT
WEB = os.path.join(SRC, "tools", "web_public")
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:900]))


def lite(now):
    """the 12-07 screenshot's shape: bots from the core 'ar' only (the glance not in), the accounts block trimmed, pr rows cut to their line"""
    return {"v": 1, "kind": "le-live", "lite": True, "t": now - 90, "every_s": 900, "price": 25780.25, "trimmed": True,
            "ar": {"lit": [1, 1], "atlas": [1, 1], "rapid": [1, 1], "rapid2": [1, 1], "rapid3": [1, 1], "b25k_2": [1, 1], "blitz": [1, 1]},
            "mf": {"a": [{"id": "mffu50k_eval", "nm": "Zlarior 50K"}, {"id": "atlas", "nm": "ATLAS 25K funded"}, {"id": "rapid", "nm": "Rapid EOD 25K"},
                         {"id": "rapid2", "nm": "Rapid EOD 25K #2"}, {"id": "rapid3", "nm": "Rapid EOD 25K #3"}, {"id": "b25k_2", "nm": "Zlarior 25K #2"}]},
            "pr": {"v": 1, "a": [{"nm": "Zlarior 50K", "s": "eval", "lv": "ok", "rm": 1409, "ps": 1073},
                                 {"nm": "ATLAS 25K funded", "s": "funded", "lv": "ok", "rm": 1000, "nx": 520, "pa": 0, "pn": 0},
                                 {"nm": "Rapid EOD 25K", "s": "eval", "lv": "ok", "rm": 990, "ps": 1400},
                                 {"nm": "Rapid EOD 25K #2", "s": "eval", "lv": "ok", "ln": "Rapid EOD 25K #2: $1,500 to pass | floor $1,000 away | max 20 micros"},
                                 {"nm": "Zlarior 25K #2", "s": "eval", "lv": "ok", "ln": "Zlarior 25K #2: $1,481 to pass | floor $996 away | max 20 micros"}]},
            "brd": {"t": now - 100, "ev": [[now - 600, "bot_started", "", "Bot running (PC server started)"],
                                           [now - 1500, "blitz_paper", "", "BLITZ paper trade opened"],
                                           [now - 1600, "note", "", "BLITZ is on hold"],
                                           [now - 2400, "fill", "", "Filled on MFFUSFBLDR12345678 at 25,770"]]},
            "ck": {"pl": [["LIT", "run", "running, armed (LIVE)"], ["BLITZ", "off", "off (hidden, paper only)"]]},
            "glog": {"lit": [["10:40", "Now: Sweep - waiting for price to sweep a level by >= 0.5 ATR"], ["10:20", "Swept PDH 25,801.5 (0.7 ATR deep; deep enough: ✓)"]],
                     "blitz": [["10:30", "BLITZ thought"]]},
            "board": {"trades": [{"acct": "atlas", "member": "EMA", "day": "2026-12-04", "entry_t": now - 260000, "exit_t": now - 250000, "side": "SHORT",
                                  "exit": "TARGET", "usd": 514.18, "open": False},
                                 {"acct": "blitz", "member": "X", "day": "2026-12-04", "exit_t": now - 200000, "side": "LONG", "exit": "TARGET", "usd": 99, "open": False}]}}


def static():
    js = open(os.path.join(NQ, "motion3d.js"), encoding="utf-8").read()
    css = open(os.path.join(NQ, "motion3d.css"), encoding="utf-8").read()
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    check("a. no CDN / external URL in motion3d.js / .css", not re.search(r"https?://", js + css), re.findall(r"https?://\S+", js + css)[:3])
    check("a. textContent only (no innerHTML / insertAdjacentHTML / document.write)", not re.search(r"innerHTML|insertAdjacentHTML|document\.write", js))
    check("a. reduced motion: the js reads prefers-reduced-motion + 3D Off, the css has its @media block and html.m3-still",
          "prefers-reduced-motion: reduce" in js and "oly.fx" in js and "@media (prefers-reduced-motion: reduce)" in css and "html.m3-still" in css)
    check("a. loops pause: IntersectionObserver (.m3-in) + visibilitychange (html.m3-hidden)", "IntersectionObserver" in js and "visibilitychange" in js
          and "m3-hidden" in css and ".m3-in" in css)
    check("a. what moves is transform / opacity only (no width / left / top / height in a @keyframes)",
          not re.search(r"@keyframes[^{]*\{(?:[^{}]*\{[^}]*\b(?:width|left|top|height|margin)\s*:[^}]*\})", css), "")
    check("a. 12-25 (team wave): the desk keeps one effect, the cinema: index.html loads no motion3d (the module stays; the browser part adds it itself)",
          "motion3d.js" not in idx and 'id="m3Tick"' not in idx)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


READ = """() => { const q = (s) => [...document.querySelectorAll(s)], g = document.querySelector('#todayCard .tdc-a[data-acct="lit"] .tdc-goal');
  const anim = (s) => q(s).map((e) => getComputedStyle(e).animationName).filter((n) => n && n !== 'none');
  return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, still: document.documentElement.classList.contains('m3-still'),
    loaded: !!window.Motion3D, goalText: g ? g.textContent : null, goalShow: g ? g.getAttribute('data-m3-show') : null, goalDone: g ? g.getAttribute('data-m3-done') : null,
    goalTo: g ? g.getAttribute('data-m3-to') : null, card: document.getElementById('todayCard').innerText,
    tick: (document.getElementById('m3Tick') || {}).innerText || '', px: (document.getElementById('m3Px') || {}).textContent || '',
    moving: anim('.m3-tt').concat(anim('.m3-sheen > i'), anim('.m3-scan')) }; }"""


def browser():
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"SKIP c. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    now = int(time.time())
    shots = os.environ.get("M3_SHOTS")
    tag = os.environ.get("M3_TAG", "after")
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for still in (False, True):
                ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                     reduced_motion="reduce" if still else "no-preference")
                ctx.add_init_script(f"window.TODAY_CARD_FIXTURE = {json.dumps({'lite': lite(now), 'now': now, 'ix': None, 'hubs': None})};"
                                    "try { localStorage.setItem('nq.intro', '1'); } catch (e) {}")
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.route("**/ntfy.sh/**", lambda route: route.abort())
                pg.goto(base + "/nq/index.html?intro=0", wait_until="domcontentloaded")
                pg.wait_for_function("() => document.querySelector('#todayCard #tdcDo')", timeout=25000)
                if tag == "after":
                    pg.evaluate("() => { const t = document.createElement('div'); t.id = 'm3Tick'; t.className = 'm3-tick'; t.style.cssText = 'height:36px;overflow:hidden'; document.getElementById('todayCard').after(t); }")
                    pg.add_style_tag(url=base + "/nq/motion3d.css"); pg.add_script_tag(url=base + "/nq/motion3d.js")
                    pg.evaluate("() => window.Motion3D.today(document.getElementById('todayCard'))")
                    pg.wait_for_function("() => window.Motion3D && document.querySelector('#todayCard .tdc-goal.m3-cnt')", timeout=25000)
                    early = pg.evaluate(READ)
                    pg.wait_for_function("() => { const g = document.querySelector('#todayCard .tdc-a[data-acct=\"lit\"] .tdc-goal'); return g && g.getAttribute('data-m3-done') === '1'; }", timeout=15000)
                else:
                    pg.wait_for_timeout(2500)
                    early = None
                pg.evaluate("() => document.getElementById('todayCard').scrollIntoView({ block: 'start' })")   # the loops run only on screen
                pg.wait_for_timeout(700)
                o = pg.evaluate(READ)
                o["early"], o["errs"] = early, errs
                if shots and not still:
                    os.makedirs(shots, exist_ok=True)
                    pg.evaluate("() => { const b = document.getElementById('todayCard'); window.scrollTo(0, b.getBoundingClientRect().top + scrollY - 8); }")
                    pg.wait_for_timeout(1800)
                    pg.screenshot(path=os.path.join(shots, f"{tag}-1-today.png"))
                    pg.evaluate("() => { const b = document.getElementById('chartCard'); if (b) window.scrollTo(0, b.getBoundingClientRect().top + scrollY - 8); }")
                    pg.wait_for_timeout(1500)
                    pg.screenshot(path=os.path.join(shots, f"{tag}-2-chart.png"))
                out["still" if still else "motion"] = o
                ctx.close()
    finally:
        srv.shutdown()
    if tag != "after":
        print("shots only (M3_TAG=%s)" % tag)
        return
    v = out["motion"]
    e = v["early"] or {}
    check("c. motion: Motion3D loaded after load; no page error; no sideways scroll at 390 px", v["loaded"] and not v["errs"] and v["side"] <= 0, (v["errs"][:2], v["side"]))
    check("c. count-up: the element's own text is final from the start ($1,073 to pass); the rolling layer ends at exactly that",
          e.get("goalText") == "$1,073 to pass" and v["goalText"] == "$1,073 to pass" and v["goalShow"] == "$1,073 to pass" and v["goalDone"] == "1" and v["goalTo"] == "1073",
          (e.get("goalText"), e.get("goalShow"), v["goalText"], v["goalShow"], v["goalDone"], v["goalTo"]))
    check("c. the rows of the screenshot: no 'room unknown' / 'no target in the report'; Rapid EOD 25K #2 + Zlarior 25K #2 show $ from the post's own lines",
          "room unknown" not in v["card"] and "no target in the report" not in v["card"] and "$1,500 to pass" in v["card"] and "$1,481 to pass" in v["card"]
          and "$996 room of $1,000" in v["card"] and "Rapid EOD 25K #2" in v["card"], v["card"][:600])
    check("c. the activity strip: the PC's events + the bots' thoughts + the last trade; never BLITZ or an account id",
          "Bot running" in v["tick"] and "Zlarior" in v["tick"] and "ATLAS EMA short target +$514" in v["tick"]
          and not re.search(r"blitz|MFFU|\d{5,}", v["tick"], re.I) and "BLITZ" not in v["card"], v["tick"][:400])
    check("c. motion: the strip / glass sweep / scan line animate", len(v["moving"]) >= 2, v["moving"])
    check("c. the breathing price tag holds NQ 25,780.25 (it steps aside while the chart shows its own message)", "NQ 25,780.25" in v["px"], v["px"])
    s = out["still"]
    check("c. reduced motion: html.m3-still, nothing loops (strip / sweep / scan), the number is shown at once and final",
          s["still"] and not s["moving"] and s["goalText"] == "$1,073 to pass" and s["goalDone"] == "1" and not s["errs"] and s["side"] <= 0,
          (s["still"], s["moving"], s["goalText"], s["goalDone"], s["errs"][:2]))


def main() -> int:
    static()
    if "--no-browser" not in sys.argv:
        browser()
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if RESULTS and all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
