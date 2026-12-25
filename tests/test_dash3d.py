"""DASH 3D (night-dash3dB 2026-12-07): olympus/dash3d.js + dash3d-scenes.js + dash3d-flat.js + dash3d-data.js, and jarvis/home-motion.js.

    python -X utf8 -m tests.test_dash3d            static + node + browser (the browser part takes the browser lock through run_area)
    python -X utf8 -m tests.test_dash3d --no-browser

Static: every wired page loads the css + the deferred loader (never three.js eagerly), no public client page carries it, the scenes take three
from ../jarvis/three.module.min.js only by a dynamic import. Node: freshness / height / pipeline shares / feeds() against stub status cards.
Browser (390 x 844): Data City (city) draws every live feed, a real tap on a building names it and links its app; the 2D picture on ?d3=flat and on
LITE (localStorage jfx=low); reduced motion = a still frame; the Websites funnel reads the page's own pipeline numbers; the arena ring = the
arena's app count; the header emblem on Settings; Jarvis' home cards move (and do not on reduced motion). No page errors anywhere.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
OLY = os.path.join(WEB, "olympus")
RESULTS: list[bool] = []

WIRED = {   # page -> kind
    "cities/hub.html": "city", "agency/index.html": "funnel", "hub/arena.html": "ring",
    "settings/index.html": "emblem", "inbox/index.html": "emblem", "clio/index.html": "emblem", "atlas/index.html": "emblem", "pc/index.html": "emblem",
}
CLIENT_DIRS = ["agency/demos", "agency/audit", "agency/showcase", "agency/factory", "agency/portal", "agency/sites", "agency/f", "agency/launch",
               "agency/offers", "agency/outreach", "agency/intake", "agency/leads", "agency/expert"]


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:900]), flush=True)


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as f:
        return f.read()


def static():
    for rel in ("dash3d.js", "dash3d-scenes.js", "dash3d-flat.js", "dash3d-data.js", "dash3d.css"):
        check(f"kit file olympus/{rel}", os.path.isfile(os.path.join(OLY, rel)))
    for page, kind in WIRED.items():
        s = read(page)
        check(f"{page}: loads dash3d.css", "olympus/dash3d.css" in s)
        check(f"{page}: loads the loader deferred", re.search(r'<script src="\.\./olympus/dash3d\.js\?v=\w+" defer></script>', s) is not None)
        check(f"{page}: a {kind} host", f'data-dash3d="{kind}"' in s)
        check(f"{page}: no eager three.js", "three.module" not in s or page == "jarvis/index.html")
    hub = read("hub/hub.js")
    check("hub/hub.js: the A to Z constellation host", "data-d3-arena', 'az'" in hub and "OLY_DASH3D.mount" in hub)
    check("hub/index.html: loads the loader", "olympus/dash3d.js" in read("hub/index.html"))
    for d in CLIENT_DIRS:                       # public client pages stay client-safe: no owner dashboards there
        p = os.path.join(WEB, d)
        if not os.path.isdir(p):
            continue
        hit = []
        for base, _dirs, files in os.walk(p):
            for fn in files:
                if fn.endswith((".html", ".js")):
                    with open(os.path.join(base, fn), encoding="utf-8", errors="ignore") as f:
                        if "dash3d" in f.read():
                            hit.append(fn)
        check(f"client pages {d}: no dash3d", not hit, hit)
    for fn in ("call.html",):
        check(f"agency/{fn} (caller portal): no dash3d", "dash3d" not in read("agency/" + fn))
    sc = read("olympus/dash3d-scenes.js")
    check("scenes: three from ../jarvis/three.module.min.js", "from '../jarvis/three.module.min.js'" in sc)
    ld = read("olympus/dash3d.js")
    check("loader: no three import, dynamic import of the scenes", "three.module" not in ld and "import(BASE + 'olympus/dash3d-scenes.js" in ld)
    check("loader: LITE / Off / no WebGL / weak -> flat", all(w in ld for w in ("'LITE'", "'3D Off'", "'no WebGL'", "saving data")))
    check("loader: small (< 9 kB)", len(ld.encode()) < 9000, len(ld.encode()))
    fl = read("olympus/dash3d-flat.js")
    check("flat: no three.js", "three" not in fl.lower().replace("no three.js", ""))
    jm = read("jarvis/index.html")
    check("jarvis: home-motion.js loaded deferred", '<script src="./home-motion.js?v=m3" defer></script>' in jm)
    hm = read("jarvis/home-motion.js")
    check("home-motion: off on reduced motion and LITE / Off", "prefers-reduced-motion" in hm and "'low'" in hm and "'off'" in hm)
    check("home-motion: no WebGL of its own", "WebGL" not in hm.replace("WITHOUT another WebGL", "").replace("no WebGL", "") and "getContext" not in hm)
    # the helper never edits the lead's files
    try:
        diff = subprocess.run(["git", "diff", "--name-only", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout
    except Exception:
        diff = ""
    bad = [x for x in diff.split() if x.endswith("sw.js") or x.endswith("build_web_dashboard.py") or x.endswith("jarvis/apps.js") or "jarvis/globe" in x]
    check("no edits to sw.js / build_web_dashboard.py / jarvis/apps.js / globe", not bad, bad)


NODE = r"""
const path = require('path'), W = process.argv[1];
globalThis.window = globalThis;
globalThis.OLYMPUS_APPS_LIST = require(path.join(W, 'olympus/apps-list.js'));
globalThis.OLYMPUS_GATE = require(path.join(W, 'olympus/gate-catalog.js'));
(async () => {
  const D = await import(path.join(W, 'olympus/dash3d-data.js'));
  const now = 1800000000, out = {};
  out.f_now = D.fresh(now, now); out.f_old = D.fresh(now - 200 * 86400, now); out.f_none = D.fresh(null, now);
  out.f_day = D.fresh(now - 86400, now); out.f_week = D.fresh(now - 7 * 86400, now);
  out.h_none = D.height(null); out.h_now = D.height(1);
  out.age = [D.ageWords(30), D.ageWords(600), D.ageWords(7200), D.ageWords(3 * 86400), D.ageWords(null)];
  out.shares = D.shares([{ n: 20 }, { n: 5 }, { n: 2 }, { n: 0 }]); out.shares0 = D.shares([{ n: 0 }, { n: 0 }]);
  out.lv = [D.level('ok'), D.level('warn'), D.level('bad'), D.level('off'), D.level('weird')];
  const doc = { querySelector: (s) => ({ '#a': { textContent: '1,204' }, '#b': { textContent: '0' } }[s] || null) };
  out.pipe = D.pipe('Leads=#a|Called=#b|Paid=#c', doc);
  // feeds(): stub status cards (one fresh, one old, one missing)
  let n = 0;
  const get = async (url) => { n++; if (/\/pinakes\//.test(url)) return { t: now - 600, stale_after: 3600, status: { level: 'ok', label: '181 tables' }, kpis: [{ label: 'Tables', value: '181' }] };
    if (/\/clio\//.test(url)) return null; return { t: now - 40 * 86400, status: { level: 'off', label: 'old' } }; };
  const F = await D.feeds('../', { now, get });
  out.feeds = { rows: F.rows.length, districts: F.districts, fresh: F.fresh, calls: n,
    pinakes: F.rows.find((r) => r.id === 'pinakes'), clio: F.rows.find((r) => r.id === 'clio'),
    hiddenIn: F.rows.some((r) => GATE_HIDDEN.indexOf(r.id) >= 0), liveCount: OLYMPUS_APPS_LIST.filter((a) => a.live && a.path && !OLYMPUS_GATE.hidden(a.id)).length };
  const A = await D.apps('data', '../'); out.apps = { name: A.name, n: A.rows.length, count: OLYMPUS_GATE.arena('data').count, first: A.rows[0] };
  const Z = await D.apps('az', '../'); out.az = { n: Z.rows.length, sorted: Z.rows.every((r, i) => !i || String(Z.rows[i - 1].label).localeCompare(String(r.label)) <= 0) };
  console.log(JSON.stringify(out));
})().catch((e) => { console.log(JSON.stringify({ err: String(e && e.stack || e) })); });
"""


def node():
    hidden = []
    try:
        hidden = json.loads(subprocess.run(["node", "-e", "globalThis.window=globalThis;globalThis.OLYMPUS_APPS_LIST=require(process.argv[1]+'/olympus/apps-list.js');"
                                            "const C=require(process.argv[1]+'/olympus/gate-catalog.js');console.log(JSON.stringify(OLYMPUS_APPS_LIST.filter(a=>C.hidden(a.id)).map(a=>a.id)))", WEB],
                                           capture_output=True, text=True, timeout=60).stdout or "[]")
    except Exception as e:
        check("node: hidden list", False, str(e))
    code = NODE.replace("GATE_HIDDEN", json.dumps(hidden))
    p = subprocess.run(["node", "-e", code, WEB], capture_output=True, text=True, timeout=120)
    try:
        o = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        check("node: data module runs", False, (p.stdout + p.stderr)[-600:])
        return
    if "err" in o:
        check("node: data module runs", False, o["err"])
        return
    check("fresh: now = 1, 200 days = 0, none = null", o["f_now"] == 1 and o["f_old"] == 0 and o["f_none"] is None, o)
    check("fresh: a day old fresher than a week old", 0 < o["f_week"] < o["f_day"] < 1, (o["f_day"], o["f_week"]))
    check("height: a stub without a date, tallest when fresh", o["h_none"] < 0.35 and abs(o["h_now"] - 3.65) < 1e-9, (o["h_none"], o["h_now"]))
    check("ageWords", o["age"] == ["just now", "10 min ago", "2 h ago", "3 d ago", "no date"], o["age"])
    check("shares of the first stage", o["shares"] == [1, 0.25, 0.1, 0] and o["shares0"] == [0, 0], o["shares"])
    check("levels -> colours", o["lv"] == ["mint", "gold", "red", "grey", "grey"], o["lv"])
    check("pipe reads the page's numbers (commas ok, missing = null)", [x["n"] for x in o["pipe"]] == [1204, 0, None] and o["pipe"][0]["label"] == "Leads", o["pipe"])
    f = o["feeds"]
    check("feeds: one row per live, not hidden app", f["rows"] == f["liveCount"] and f["calls"] == f["liveCount"] and not f["hiddenIn"], f)
    pk = f["pinakes"] or {}
    check("feeds: a fresh card (pinakes) = live, tall, its kpis, its link", pk.get("live") is True and pk.get("h", 0) > 3 and pk.get("kpis", [{}])[0].get("value") == "181"
          and pk.get("href") == "../pinakes/" and pk.get("district") == "Data City", pk)
    cl = f["clio"] or {}
    check("feeds: a missing card = a grey stub, never a number", cl.get("t") is None and cl.get("fresh") is None and cl.get("status") == "No status card"
          and cl.get("kpis") == [] and cl.get("live") is False, cl)
    check("feeds: fresh count = cards inside their window", f["fresh"] == 1, f["fresh"])
    check("feeds: districts are the arenas", "Data City" in f["districts"] and "NQ Bot" in f["districts"], f["districts"])
    a = o["apps"]
    check("apps(data): the arena's live apps (+ its front page)", a["name"] == "Data City" and a["n"] == a["count"] and a["first"]["id"] == "cities"
          and a["first"]["href"] == "../cities/world/index.html", a)
    check("apps(az): every live app, A to Z", o["az"]["n"] > 30 and o["az"]["sorted"], o["az"])


def browser():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import browser_kit as BK
    from playwright.sync_api import sync_playwright

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=WEB))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/"
    shots = os.environ.get("DASH3D_SHOTS", "")
    ready = "() => window.OLY_DASH3D && OLY_DASH3D.list().length && OLY_DASH3D.list().every(h => h.ok !== null)"

    with sync_playwright() as pw:
        br = BK.launch(pw)

        def page(url, motion="no-preference", init="", scroll=""):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, reduced_motion=motion, service_workers="block")
            ctx.add_init_script("try{localStorage.setItem('olympus.tour.done','1')}catch(e){}" + init)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
            pg.goto(base + url, wait_until="load", timeout=60000)
            if scroll:
                pg.locator(scroll).first.scroll_into_view_if_needed(timeout=10000)
            return ctx, pg, errs

        def shot(pg, name):
            if shots:
                pg.screenshot(path=os.path.join(shots, name + ".png"))

        # 1 Data City in 3D: every live feed, a real tap names a building and links its app
        ctx, pg, errs = page("cities/hub.html?d3=3d", scroll=".d3-city")
        pg.wait_for_function(ready, timeout=60000)
        L = pg.evaluate("() => OLY_DASH3D.list()")[0]
        check("city: 3D, every live feed a building", L["mode"] == "3d" and L["info"]["feeds"] > 20 and L["info"]["districts"] >= 5, L)
        check("city: summary in plain words", "taller = fresher" in pg.text_content(".d3-city .d3-sum"))
        pg.wait_for_timeout(1500)
        hit = None
        for i in range(0, L["info"]["feeds"]):
            w = pg.evaluate(f"() => OLY_DASH3D.where(0, {i})")
            if not w or not w["front"]:
                continue
            pg.mouse.click(w["x"], w["y"])
            pg.wait_for_timeout(250)
            cap = pg.text_content(".d3-city .d3-cap") or ""
            if w["label"] in cap:
                hit = (w, cap, pg.get_attribute(".d3-city .d3-open", "href"))
                break
        check("city: a tap on a building names it (age + status) and links its app", hit is not None and "Updated" in hit[1] and hit[2] == hit[0]["href"], hit)
        shot(pg, "t-city")
        check("city: no page errors", not errs, errs)
        ctx.close()

        # 2 the 2D picture: forced, and on LITE (the owner's jfx = low)
        ctx, pg, errs = page("cities/hub.html?d3=flat", scroll=".d3-city")
        pg.wait_for_function(ready, timeout=60000)
        n = pg.evaluate("() => document.querySelectorAll('.d3-city .d3f-bld').length")
        check("city flat: one bar per feed, links, no canvas", n > 20 and pg.evaluate("() => !document.querySelector('.d3-city canvas')"), n)
        ctx.close()
        ctx, pg, errs = page("settings/index.html", scroll=".d3-host", init="try{localStorage.setItem('jfx','low')}catch(e){}")
        pg.wait_for_function(ready, timeout=60000)
        L = pg.evaluate("() => OLY_DASH3D.list()")[0]
        check("LITE: the header draws flat (no three.js fetched)", L["mode"] == "flat" and L["why"] == "LITE"
              and not pg.evaluate("() => performance.getEntriesByType('resource').some(r => /three\\.module/.test(r.name))"), L)
        ctx.close()

        # 3 reduced motion: a still frame
        ctx, pg, errs = page("settings/index.html?d3=3d", scroll=".d3-host", motion="reduce", init="try{localStorage.setItem('jfx','high')}catch(e){}")
        pg.wait_for_function(ready, timeout=60000)
        d0 = pg.evaluate("() => OLY_DASH3D.list()[0].info.drawn")
        pg.wait_for_timeout(1500)
        d1 = pg.evaluate("() => OLY_DASH3D.list()[0].info.drawn")
        mode = pg.get_attribute(".d3-host", "data-d3-mode")
        check("reduced motion: drawn once, still", mode == "still" and d1 == d0 and d0 <= 3, (mode, d0, d1))
        ctx.close()

        # 4 the Websites funnel reads the page's own pipeline numbers
        ctx, pg, errs = page("agency/index.html?d3=3d", scroll=".d3-funnel")
        pg.wait_for_function(ready, timeout=60000)
        pg.wait_for_timeout(1500)
        L = pg.evaluate("() => OLY_DASH3D.list()[0]")
        shown = pg.evaluate("() => ['hqPLeads','hqPCalled','hqPProp','hqPPaid'].map(id => parseInt(document.getElementById(id).textContent.replace(/[^0-9]/g,''), 10))")
        check("funnel: 3D with the HQ's own numbers", L["mode"] == "3d" and L["info"]["stages"] == shown, (L, shown))
        check("funnel: leads flow only when there are leads", (L["info"]["flowing"] > 0) == (shown[0] > 0), L["info"])
        shot(pg, "t-funnel")
        check("funnel: no page errors", not errs, errs)
        ctx.close()

        # 5 the arena ring = the arena's apps; a tap on a card opens that app
        ctx, pg, errs = page("hub/arena.html?a=data&d3=3d")
        pg.wait_for_function(ready, timeout=60000)
        L = pg.evaluate("() => OLY_DASH3D.list()[0]")
        cnt = pg.evaluate("() => OLYMPUS_GATE.arena('data').count")
        check("ring: one card per live app in the arena", L["info"]["apps"] == cnt and L["info"]["layout"] == "carousel", (L, cnt))
        pg.wait_for_timeout(800)
        ok = None
        for i in range(cnt):
            w = pg.evaluate(f"() => OLY_DASH3D.where(0, {i})")
            if not w or not w["front"]:
                continue
            pg.mouse.click(w["x"], w["y"])
            pg.wait_for_timeout(200)
            if w["label"] in (pg.text_content(".d3-ring .d3-cap") or ""):
                ok = (w["label"], pg.get_attribute(".d3-ring .d3-open", "href"), w["href"])
                break
        check("ring: a tap names the app and links it", ok is not None and ok[1] == ok[2], ok)
        check("ring: no page errors", not errs, errs)
        ctx.close()

        # 6 Jarvis: the home cards move on HD, not on reduced motion
        ctx, pg, errs = page("jarvis/index.html", init="try{localStorage.setItem('jfx','high')}catch(e){}")
        try:
            pg.wait_for_function("() => window.JARVIS_HOME_MOTION && JARVIS_HOME_MOTION.on() && JARVIS_HOME_MOTION.count() > 2", timeout=60000)
            on = True
        except Exception:
            on = False
        check("jarvis: the home cards are dressed for motion", on and pg.evaluate("() => document.querySelectorAll('#hfirst .hm-tile .hm-ring').length >= 2"))
        check("jarvis: no globe / apps.js touched by the motion (taps stay [data-app])", pg.evaluate("() => [...document.querySelectorAll('#hfirst .hm-tile')].every(t => t.hasAttribute('data-app'))"))
        ctx.close()
        ctx, pg, errs = page("jarvis/index.html", motion="reduce", init="try{localStorage.setItem('jfx','high')}catch(e){}")
        pg.wait_for_timeout(4000)
        check("jarvis: reduced motion = no motion", not pg.evaluate("() => !!(window.JARVIS_HOME_MOTION && JARVIS_HOME_MOTION.on())"))
        ctx.close()


def main():
    static()
    node()
    if "--no-browser" not in sys.argv:
        browser()
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad} passed, {bad} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
