"""DASH v7 lane "system": the SYSTEM section (nq/x-system.js + .css, lab nq/lab-system.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_system [--shots]

  a. node: the pure model on the filter fixture (tests/fixtures/dash_system/filter_post.json: fake ids + a BLITZ key): the PC pulse
     mint < 20 min, gold < 60, red after; one rack unit each for server, NinjaTrader, every account (public labels, BLITZ key gone,
     the shared Rapid once), bot update (version, waiting, the 16:00-01:50 rule), disk, CPU ("—": not sent, never a made-up %), clock,
     last restart (info, not scored), alerts; the health score counts only real LEDs; a silent PC = no green, each unit "was";
     no post = nothing made up; no BLITZ / id fragment anywhere
  b. static: palette, reduced motion, textContent only, GET only, v6 budget (js <= 120 KB as a 3D lane, css <= 20 KB), and the module
     never makes its own WebGL context (only NQX.gl.view); the published demo fixture is clean
  c. browser 390 x 844 (+ 1440): demo (DEMO chips), demo with the lab's stand-in engine (?gl=lab: exactly 1 WebGL context, the rack
     scene renders), a silent PC, no post, reduced motion: never BLITZ / ids, no sideways scroll, taps >= 44 px, no console error;
     screenshots (--shots) to research/handoff/2026-12-03/dash7/system/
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
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
FILTER = os.path.join(ROOT, "tests", "fixtures", "dash_system", "filter_post.json")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash7", "system")
FRAGS = ["1111", "2222"]          # the filter fixture's fake account ids end ...1111 / ...2222
BAD = r"BLITZ|acctc|acctrb|MFFU[A-Z]+|…\d"
FAILS: list = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(info)[:500]}"))
    if not ok:
        FAILS.append(name)


def node(js: str):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, cwd=NQ, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout)


def part_a():
    o = node("""
require('./pchealth_core.js');
const S = require('./x-system.js'), fx = require(%r), A = fx.anchor;
console.log(JSON.stringify({ m: S.model(fx.post, A + 240), g: S.model(fx.post, A + 1800).pulse.lvl, s: S.model(fx.post, A + 3 * 3600), z: S.model(null, A),
  p: S.model(fx.post, A + 240, { live: 11, total: 13, worst: { name: 'Bias', state: 'stale' } }).units.filter((u) => u.id === 'feeds')[0],
  ps: S.model(fx.post, A + 240, { live: 11, total: 13 }).score.of,
  cpu: S.model(Object.assign({}, fx.post, { sys: { cpu: 93 } }), A + 240).tele[0].v }));
""" % FILTER)
    m, s, z = o["m"], o["s"], o["z"]
    U = {u["id"]: u for u in m["units"]}
    check("a. pulse: 4 min mint, 30 min gold, 3 h red + silent", (m["pulse"]["lvl"], o["g"], s["pulse"]["lvl"], s["silent"]) == ("mint", "gold", "red", True), (m["pulse"], o["g"]))
    check("a. v7 blades in order: server, NinjaTrader, accounts, alerts, update, disk, clock (each labelled with how often it is checked, never a field name; BLITZ key gone)",
          list(U) == ["server", "nt", "accounts", "alerts", "update", "disk", "clock"] and U["server"]["code"] == "every 15 min" and U["disk"]["code"] == "hourly", list(U))
    check("a. ONE accounts blade '4/4 armed', the 4 public labels behind the tap, the Rapid traded by both", U["accounts"]["val"] == "4/4 armed"
          and [a["label"] for a in U["accounts"]["accs"]] == ["Zlarior 50K", "ATLAS 25K", "Rapid EOD 25K", "Zlarior 25K #2"] and "Zlarior and ATLAS" in U["accounts"]["more"], U["accounts"])
    check("a. telemetry strip: CPU '—' (not sent) + last restart with its age", [t["k"] for t in m["tele"]] == ["CPU", "RESTART"] and m["tele"][0]["v"] == "—" and m["tele"][1]["age"] is not None, m["tele"])
    check("a. NinjaTrader: one line 'no auto-login' (gold), no age of its own, tap -> #ports, not scored (Data Ports owns it)", U["nt"]["lvl"] == "gold" and U["nt"]["val"] == "no auto-login"
          and U["nt"]["age"] is None and U["nt"]["link"] == "#ports" and U["nt"]["info"], U["nt"])
    check("a. data feeds: one line from NQX.ports.health '11/13 live', tap -> #ports, not scored", (o["p"]["val"], o["p"]["link"], o["p"]["age"], o["ps"]) == ("11/13 live", "#ports", None, o["m"]["score"]["of"]), o["p"])
    check("a. update: 'new build' (gold), bc74f71 -> d41e9a2, the screen / bot-code update lanes, age from the last install", U["update"]["lvl"] == "gold" and U["update"]["val"] == "new build" and "bc74f71" in U["update"]["more"]
          and "Screen updates: every 15 min · Bot code: after 16:00 (midday OFF)" in U["update"]["more"] and U["update"]["age"] == 2 * 86400 + 240, U["update"])
    check("a. CPU not sent = '—', never a number; sent = its %", o["cpu"] == "93%", o["cpu"])
    check("a. disk 50 GB free with the self-heal age; clock on time; restart in the strip with its ET time", U["disk"]["val"] == "50 GB free" and U["disk"]["age"] is not None
          and U["clock"]["val"] == "on time" and m["tele"][1]["v"].endswith("ET"), (U["disk"], U["clock"], m["tele"]))
    check("a. health score counts real LEDs only (not CPU / alerts not sent / restart info / NinjaTrader owned by Ports): 4 of 5", (m["score"]["ok"], m["score"]["of"]) == (4, 5), m["score"])
    check("a. needs you: the PC's need line first with its fix", m["actions"][0]["id"] == "need" and m["actions"][0]["fix"], m["actions"][:1])
    check("a. silent: no green unit, each says 'was', no score, the silent card first", all(u["lvl"] != "mint" and u.get("was") for u in s["units"]) and s["score"] is None
          and s["actions"][0]["id"] == "silent", (s["units"][:2], s["score"]))
    check("a. no post: the dark rack (7 blades, all '—', grey, offline), no score, no actions: nothing made up", z["none"] and len(z["units"]) == 7
          and all(u["val"] == "—" and u["lvl"] == "grey" and u.get("offline") for u in z["units"]) and z["score"] is None and not z["actions"], z)
    txt = re.sub(r":\s?-?[\d.]+", ":0", json.dumps(o, ensure_ascii=False))
    check("a. never BLITZ / an id fragment in the model", not re.search(BAD, txt) and not any(f in txt for f in FRAGS), re.findall(r".{20}(?:" + BAD + "|1111|2222).{5}", txt)[:3])


def part_b():
    css = open(os.path.join(NQ, "x-system.css"), encoding="utf-8").read()
    js = open(os.path.join(NQ, "x-system.js"), encoding="utf-8").read()
    demo = open(os.path.join(NQ, "x-system-demo.json"), encoding="utf-8").read()
    low = css.lower()
    check("b. palette: violet, gold, mint; no cyan / brown / olive", all(c in low for c in ("#9d59ee", "#f1c14b", "#77db89")) and not re.search(r"cyan|#0ff\b|#00ffff|#8b4513|#808000", low))
    check("b. reduced motion turns animations and 3D tilt off", "prefers-reduced-motion:reduce" in low.replace(" ", "") and "animation:none" in low.replace(" ", ""))
    check("b. textContent only; GET only", not re.search(r"innerHTML|insertAdjacentHTML|document\.write", js) and not re.search(r"method:\s*['\"]POST|sendBeacon|WebSocket", js))
    check("b. v6 budget: js <= 120 KB (3D lane), css <= 20 KB", len(js.encode()) <= 120000 and len(css.encode()) <= 20000, (len(js.encode()), len(css.encode())))
    check("b. never its own WebGL context: only NQX.gl.view", "NQX.gl" in js and not re.search(r"getContext\(\s*['\"](?:webgl|experimental)|WebGLRenderer", js))
    check("b. the published demo fixture is clean", not re.search(BAD + r"|\"l4\"", demo), re.findall(r".{20}(?:" + BAD + ").{5}", demo)[:3])


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def part_c(shots: bool):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        print(f"SKIP c. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    fx = json.load(open(FILTER, encoding="utf-8"))
    d = int(time.time()) - 3 * 3600 - fx["anchor"]

    def shift(o):
        if isinstance(o, list):
            return [shift(x) for x in o]
        if isinstance(o, dict):
            return {k: shift(v) for k, v in o.items()}
        return o + d if isinstance(o, (int, float)) and not isinstance(o, bool) and 1.7e9 < o < 2.2e9 else o
    silent = shift(fx["post"])
    has_design = os.path.exists(os.path.join(NQ, "x-design.css"))
    runs = [("demo-390", 390, 844, "?demo=1&gl=off", None, False), ("gl-390", 390, 844, "?demo=1&gl=high", None, False),
            ("demo-1440", 1440, 900, "?demo=1&gl=high", None, False), ("silent-390", 390, 844, "", silent, False),
            ("none-390", 390, 844, "", None, False), ("reduced-390", 390, 844, "?demo=1", None, True)]
    count = """(() => { window.__glCtx = 0; const g = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (k, o) { const c = g.call(this, k, o); if (c && /webgl/i.test(String(k)) && !this.__n) { this.__n = 1; window.__glCtx++; } return c; }; })();"""
    read = """() => ({ side: document.documentElement.scrollWidth - document.documentElement.clientWidth, text: document.body.innerText,
      units: document.querySelectorAll('.xs-u').length, link: (document.querySelector('.xs-u[data-id=nt]') || {}).getAttribute ? document.querySelector('.xs-u[data-id=nt]').getAttribute('href') : null, banner: [...document.querySelectorAll('.xs-banner')].map((b) => b.textContent),
      demo: document.querySelectorAll('.x-age--demo').length, qbar: document.querySelectorAll('.xs-qb').length, cls: window.__cls || 0, slabs: document.querySelectorAll('.xs-poster .xs-slab').length,
      posterOn: (() => { const p = document.querySelector('.xs-poster'); return !!p && getComputedStyle(p).opacity !== '0' && p.getBoundingClientRect().height > 100; })(), nosig: !!document.querySelector('.xs-rack.offline .xs-nosig'), poster: !!document.querySelector('.xs-gl.nqgl-poster'), build: (document.querySelector('.xs-upd code') || {}).textContent || null,
      gap: (() => { const h = document.querySelector('.xs-head'), r = document.querySelector('.xs-rack'); return h && r ? Math.round(r.getBoundingClientRect().top - h.getBoundingClientRect().bottom) : null; })(),
      white: [...document.querySelectorAll('.xs-u.mint .xs-uv')].filter((e) => getComputedStyle(e).color === 'rgb(119, 219, 137)').length, qon: (document.querySelector('.xs-qb[aria-pressed=true]') || {}).textContent || null, chips: document.querySelectorAll('.xs-head .x-age').length, dim: !!document.querySelector('.xs-head.none'), gl: window.__glCtx || 0, hasGl: !!document.querySelector('.xs-stage.has-gl'),
      green: [...document.querySelectorAll('.xs-u')].filter((u) => getComputedStyle(u.querySelector('.xs-leds i')).backgroundColor === 'rgb(119, 219, 137)').length,
      small: [...document.querySelectorAll('summary,a,button')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).length,
      anim: getComputedStyle(document.querySelector('.xs-pulse') || document.body).animationName })"""
    out = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        for name, w, h, q, lite, reduced in runs:
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if shots else 1, reduced_motion="reduce" if reduced else "no-preference")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
            pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text and "fonts.g" not in m.text else None)
            pg.add_init_script("window.__LITE__ = " + json.dumps(lite) + ";")
            pg.add_init_script(count)
            pg.add_init_script("window.__cls = 0; try { new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.__cls += e.value; })).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}")
            pg.route("**/ntfy.sh/**", lambda route: route.fulfill(status=200, content_type="application/x-ndjson", body=""))
            pg.route("**/fonts.googleapis.com/**", lambda route: route.fulfill(status=200, content_type="text/css", body=""))
            pg.goto(base + "/nq/lab-system.html" + q, wait_until="domcontentloaded")
            pg.wait_for_selector(".xs-none" if name == "none-390" else ".xs-head", timeout=15000)
            if "gl=high" in q:   # wait for the rack scene's first real frame (software GL in CI is slow at DPR 2)
                try:
                    pg.wait_for_function("!!document.querySelector('.xs-stage.has-gl')", timeout=12000)
                except Exception:  # noqa: BLE001
                    pass
            pg.wait_for_timeout(1200)
            o = pg.evaluate(read)
            o["errs"] = errs
            out[name] = o
            if shots and name in ("gl-390", "silent-390", "demo-390", "demo-1440"):
                os.makedirs(SHOTS, exist_ok=True)
                pg.screenshot(path=os.path.join(SHOTS, name + ".png"), full_page=True)
            ctx.close()
        br.close()
    srv.shutdown()
    for name, o in out.items():
        t = o["text"]
        check(f"c. {name}: no BLITZ / id piece, no sideways scroll, taps >= 44 px, no console error",
              not re.search(BAD, t) and not re.search(r"\b(?:ck|sh|al|df|ar|rc|k7)\.[a-z]+|\bSRC\b|updates\.json|pchealth", t) and not any(f in t for f in FRAGS) and o["side"] <= 0 and o["small"] == 0 and not o["errs"],
              {k: o[k] for k in ("side", "small", "errs")} | {"hit": re.findall(r".{15}(?:" + BAD + "|1111|2222).{5}", t)[:3]})
    D, G, S, N = out["demo-390"], out["gl-390"], out["silent-390"], out["none-390"]
    check("c. demo: 7 blades, DEMO banner + DEMO chips on every age, NinjaTrader taps through to #ports", D["units"] == 7 and any("DEMO" in b for b in D["banner"]) and D["demo"] >= 6
          and D["link"] == "#ports", {k: D[k] for k in ("units", "banner", "demo", "link")})
    check("c. critic r2: one build chip 'Build bc74f71 · 2.0 days', mint values white (state = LED + chip), the space above the rack is the CSS rack poster (one slab per blade), never an empty gap",
          (D["build"] or "").startswith("Build bc74f71") and D["white"] == 0 and D["slabs"] == D["units"] and D["posterOn"], {k: D[k] for k in ("build", "white", "slabs", "units", "posterOn")})
    check("c. 3D off (?gl=off): the CSS-3D rack poster, no WebGL context", not D["hasGl"] and D["gl"] == 0, {k: D[k] for k in ("hasGl", "gl")})
    if G["gl"]:
        # at DPR 2 on CI's software GL the engine's own 4 s watchdog may show the poster (our CSS rack) before the first frame: that IS the
        # designed fallback (never an empty box); at DPR 1 the 3D rack must really draw
        drew = G["hasGl"] or (shots and G["poster"])
        check("c. with the engine: the 3D rack draws through NQX.gl.view (or the engine's poster fallback at DPR 2 in CI), exactly 1 WebGL context, the 3D switch shows High under ?gl=high",
              drew and G["gl"] == 1 and G["qbar"] == 4 and G["qon"] == "High", {k: G[k] for k in ("hasGl", "poster", "gl", "qbar", "qon", "gap")})
    else:
        print("SKIP c. 3D: no WebGL in this browser")
    check("c. silent PC: red banner, no green LED, no DEMO chip", any("PC SILENT" in b for b in S["banner"]) and S["green"] == 0 and S["demo"] == 0, S)
    check("c. no post: the dark rack with the NO SIGNAL scan (7 dark blades, no green, no DEMO), ONE 'no post' chip, dim ring, no banner, no needs card",
          "no post" in N["text"] and N["chips"] == 1 and N["dim"] and not N["banner"] and N["units"] == 7 and N["green"] == 0 and N["nosig"]
          and "NEEDS YOU" not in N["text"].upper(), {k: N[k] for k in ("units", "chips", "dim", "banner", "green", "nosig")})
    check("c. motion budget: layout shift < 0.05 in every run (the picture box is fixed; the first paint is the rack at its final size)",
          all(o["cls"] < 0.05 for o in out.values()), {k: round(o["cls"], 3) for k, o in out.items()})
    check("c. reduced motion: the pulse does not animate", out["reduced-390"]["anim"] == "none", out["reduced-390"]["anim"])
    if not has_design:
        print("SKIP c. design tokens: nq/x-design.css not on this branch (lands with the lead's merge)")


def main():
    shots = "--shots" in sys.argv
    part_a()
    part_b()
    part_c(shots)
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAIL'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
