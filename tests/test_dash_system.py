"""DASH v5 lane "system": THE MACHINE ROOM (nq/x-system.js + .css, lab nq/lab-system.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_system [--shots]

  a. node: the pure model on the real Nov 27 post (tests/fixtures/dash_system/filter_post.json, fake ids + a BLITZ key): heartbeat mint < 20 min, gold < 60, red after (and then no
     green lane row), version + waiting version, the 2 lanes (on / armed, feed age, last decision, keep-alive days, update window),
     "Accounts: 4 of 4 armed" (the BLITZ key acctc is NOT counted), the ONE need line first, alerts of the last 24 h only with repeats folded,
     data rows (NQ / ES bars, roll, calendar) each with an age; no post = an honest line, never a made-up number
  b. static: OLYMPUS NIGHT colours only (no cyan / brown / olive), reduced motion turns every animation off, no innerHTML
  c. browser 390 x 844 + 1440 x 900: the lab with ?demo=1, a silent PC (post 3 h old) and no post at all: never BLITZ / acctc /
     a 6+ digit id on screen, no sideways scroll, no console error, only GETs; screenshots (--shots) to research/handoff/2026-12-03/dash/system/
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
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash", "system")
FAILS: list = []
FILTER = os.path.join(ROOT, "tests", "fixtures", "dash_system", "filter_post.json")
FRAGS = ["1111", "2222", "111", "222"]   # the fixture's account ids end ...1111 / ...2222: no 3+ digit piece of them may show


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(info)[:400]}"))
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
const S = require('./x-system.js'), fx = require('../../../tests/fixtures/dash_system/filter_post.json'), A = fx.anchor;
const ex = { dh: fx.dh, cal: fx.cal, dec: fx.dec, alerts: fx.alerts };
const m4 = S.model(fx.post, ex, A + 240), m30 = S.model(fx.post, ex, A + 1800), m3h = S.model(fx.post, ex, A + 3 * 3600), m0 = S.model(null, {}, A);
console.log(JSON.stringify({ m4, b30: m30.beat.lvl, m3h, m0 }));
""")
    m, s, z = o["m4"], o["m3h"], o["m0"]
    check("a. heartbeat: 4 min = mint, 30 min = gold, 3 h = red + SILENT", (m["beat"]["lvl"], o["b30"], s["beat"]["lvl"], s["silent"]) == ("mint", "gold", "red", True), (m["beat"], o["b30"], s["beat"]))
    check("a. version bc74f71 + d41e9a2 waiting + hourly report age", m["version"]["v"] == "bc74f71" and m["version"]["pend"] == "d41e9a2" and m["ext"]["age"] is not None, m["version"])
    L = {x["id"]: x for x in m["lanes"]}
    check("a. exactly the 2 lanes Zlarior + ATLAS", list(L) == ["lit", "atlas"], list(L))
    lit = L.get("lit", {})
    check("a. Zlarior: on, armed, feed mint read 4 min ago, last decision 23:30 ET, 5 days on the 7-day clock",
          lit.get("on") and lit.get("armed") and lit["feed"]["lvl"] == "mint" and "4 min ago" in lit["feed"]["say"] and lit["last"]["at"] == "23:30 ET"
          and "5 days left" in lit["ka"]["say"], lit)
    check("a. lanes vs accounts (QA): Zlarior LIT 3 of 3 armed, ATLAS 2 of 2, the Rapid marked shared",
          (lit["acc"]["n"], lit["acc"]["of"], L["atlas"]["acc"]["n"], L["atlas"]["acc"]["of"]) == (3, 3, 2, 2) and "Rapid EOD 25K (shared)" in L["atlas"]["acc"]["say"], [lit["acc"], L["atlas"]["acc"]])
    check("a. room in $: Zlarior $1,009 of $2,000", (lit.get("room"), lit.get("mll")) == (1009, 2000), lit)
    check("a. update window has a state", all(x["win"]["say"].startswith("Update") for x in m["lanes"]), [x["win"] for x in m["lanes"]])
    check("a. right-now line: what each bot does + 'Accounts: 4 of 4 armed' (acctc not counted, Rapid once)", "Accounts: 4 of 4 armed (1 shared" in m["line"] and m["line"].startswith("Zlarior: displacement"), m["line"])
    check("a. the ONE need line first, with its fix", m["actions"][0]["id"] == "need" and m["actions"][0]["fix"] == "KEEPALIVE_ON.bat on the PC", m["actions"][:1])
    check("a. every action card has a fix (or is red)", all(a["fix"] or a["lvl"] == "red" for a in m["actions"]), m["actions"])
    al = m["alerts"]
    check("a. alerts: last 24 h only (the 30 h one gone), newest first, the 2 'held back' folded x2",
          al["total"] == 6 and all("Too old" not in r["say"] for r in al["rows"]) and [r["t"] for r in al["rows"]] == sorted([r["t"] for r in al["rows"]], reverse=True)
          and any(r["n"] == 2 for r in al["rows"]), al)
    ids = [d["id"] for d in m["data"]]
    check("a. data rows: NQ + ES bars, roll, calendar, ticks; each with an age (ticks ride the post)", all(k in ids for k in ("barsNQ", "barsES", "roll", "cal", "ticks"))
          and all(d["age"] is not None or d.get("post") for d in m["data"] if d["id"] in ("barsNQ", "barsES", "roll", "cal", "ticks")), m["data"])
    check("a. silent: no mint on a lane, a red 'PC is silent' card first, the line says nobody can tell", all(x["feed"]["lvl"] != "mint" and x["ka"]["lvl"] != "mint" and x["win"]["lvl"] != "mint" for x in s["lanes"])
          and s["actions"][0]["id"] == "silent" and "silent" in s["line"], (s["lanes"], s["actions"][:1], s["line"]))
    check("a. no post: honest line, no lanes, no number", z["none"] and not z["lanes"] and "nothing made up" in z["line"], z)
    txt = json.dumps(o)
    txt = re.sub(r":\s?-?[\d.]+", ":0", json.dumps(o, ensure_ascii=False))
    check("a. no 3+ digit fragment of a fixture account id in the model", not any(f in txt for f in ("1111", "2222")) and not re.search(r"…\d", txt), re.findall(r".{20}(?:1111|2222|…\d).{5}", txt)[:3])   # numbers (times, ages, $) are fine; ids hide in text
    check("a. never BLITZ / acctc / a 6+ digit id in the model", not re.search(r"BLITZ|acctc|acctrb|MFFU[A-Z]*\d", txt) and not re.search(r"\d{6,}", txt), re.findall(r".{20}(?:BLITZ|acctc|MFFU|\d{6,}).{5}", txt)[:4])


def part_b():
    css = open(os.path.join(NQ, "x-system.css"), encoding="utf-8").read().lower()
    js = open(os.path.join(NQ, "x-system.js"), encoding="utf-8").read()
    bad = [h for h in re.findall(r"#[0-9a-f]{6}\b", css) if h in ("#00ffff", "#22d3ee", "#06b6d4", "#8b4513", "#a0522d", "#808000", "#6b8e23")]
    check("b. OLYMPUS NIGHT colours (violet #9d59ee, gold #f1c14b, mint #77db89; no cyan / brown / olive)", all(c in css for c in ("#9d59ee", "#f1c14b", "#77db89")) and not bad and "cyan" not in css, bad)
    check("b. prefers-reduced-motion turns animations off", "prefers-reduced-motion:reduce" in css.replace(" ", "") and "animation:none" in css.replace(" ", ""))
    check("b. text through textContent only (no innerHTML / insertAdjacentHTML / document.write)", not re.search(r"innerHTML|insertAdjacentHTML|document\.write", js))
    check("b. V5 budget: x-system.js <= 60 KB, x-system.css <= 20 KB, no 3D (no perspective / WebGL)", len(js.encode()) <= 60000 and len(css.encode()) <= 20000
          and "perspective" not in css and not re.search(r"webgl|three", js, re.I), (len(js.encode()), len(css.encode())))
    demo = open(os.path.join(NQ, "x-system-demo.json"), encoding="utf-8").read()
    check("b. the published demo fixture is clean: no hidden lane, no id-looking piece", not re.search(r"MFFU[A-Z]+|…\d|BLITZ|acctc|acctrb|\"l4\"", demo), re.findall(r".{20}(?:MFFU[A-Z]+|…\d|BLITZ|acctc|l4).{5}", demo)[:3])
    check("b. no POST / sendBeacon / WebSocket", not re.search(r"method:\s*['\"]POST|sendBeacon|WebSocket", js))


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
    fx = json.load(open(FILTER, encoding="utf-8"))   # the silent run uses the filter fixture: its BLITZ key + fake ids must not show
    old = json.loads(json.dumps(fx["post"]))
    d = int(time.time()) - 3 * 3600 - fx["anchor"]

    def shift(o):
        if isinstance(o, list):
            return [shift(x) for x in o]
        if isinstance(o, dict):
            return {k: shift(v) for k, v in o.items()}
        return o + d if isinstance(o, (int, float)) and not isinstance(o, bool) and 1.7e9 < o < 2.2e9 else o
    old = shift(old)
    runs = [("demo-390", 390, 844, "?demo=1", None, False), ("demo-1440", 1440, 900, "?demo=1", None, False),
            ("silent-390", 390, 844, "", old, False), ("none-390", 390, 844, "", None, False), ("demo-reduced", 390, 844, "?demo=1", None, True)]
    read = """() => ({ side: document.documentElement.scrollWidth - document.documentElement.clientWidth, text: document.body.innerText,
      beat: (document.querySelector('.xs-beat') || {}).className, lanes: document.querySelectorAll('.xs-lane').length,
      banner: [...document.querySelectorAll('.xs-banner')].map((b) => b.textContent), acts: document.querySelectorAll('.xs-act').length,
      tl: document.querySelectorAll('.xs-tl li').length, data: document.querySelectorAll('.xs-data li').length,
      greenPill: [...document.querySelectorAll('.xs-lane .x-pill[data-state="go"]')].length,
      mintPills: [...document.querySelectorAll('.xs-lane .xs-rows li')].filter((l) => getComputedStyle(l.querySelector('.xs-dot')).backgroundColor === 'rgb(119, 219, 137)').length,
      demoBadge: [...document.querySelectorAll('.x-age--demo')].filter((e) => e.offsetParent && /DEMO/.test(e.textContent)).length,
      design: { root: !!document.querySelector('.x-root.x-on'), cards: document.querySelectorAll('.x-card').length, pills: document.querySelectorAll('.x-pill[data-state]').length, ages: document.querySelectorAll('.x-age').length },
      anim: getComputedStyle(document.querySelector('.xs-pulse') || document.body).animationName })"""
    out = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for name, w, h, q, lite, reduced in runs:
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if shots else 1, reduced_motion="reduce" if reduced else "no-preference")
            pg = ctx.new_page()
            errs, sends = [], []
            pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
            pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" and "ntfy" not in m.text and "Failed to load resource" not in m.text else None)
            pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
            pg.add_init_script("window.__LITE__ = " + json.dumps(lite) + ";")
            pg.route("**/ntfy.sh/**", lambda route: route.fulfill(status=200, content_type="application/x-ndjson", body=""))
            pg.goto(base + "/nq/lab-system.html" + q, wait_until="domcontentloaded")
            if name == "none-390":
                pg.wait_for_selector(".xs-banner", timeout=15000)
            else:
                pg.wait_for_selector(".xs-beat", timeout=15000)
            pg.wait_for_timeout(1200)
            o = pg.evaluate(read)
            o["errs"], o["sends"] = errs, sends
            if shots and name in ("demo-390", "silent-390", "none-390"):
                os.makedirs(SHOTS, exist_ok=True)
                pg.screenshot(path=os.path.join(SHOTS, name + "-top.png"))
                if name == "demo-390":
                    pg.screenshot(path=os.path.join(SHOTS, name + "-full.png"), full_page=True)
            if shots and name == "demo-1440":
                os.makedirs(SHOTS, exist_ok=True)
                pg.screenshot(path=os.path.join(SHOTS, "demo-1440.png"), full_page=True)
            out[name] = o
            ctx.close()
        br.close()
    srv.shutdown()
    for name, o in out.items():
        t = o["text"]
        check(f"c. {name}: no BLITZ / acctc / long id, no sideways scroll, no error, GET only",
              not re.search(r"BLITZ|acctc|acctrb|MFFU[A-Z]+|MFFU[A-Z]*\d|…\d", t) and not re.search(r"\d{6,}", t) and o["side"] <= 0 and not o["errs"] and not o["sends"],
              {k: o[k] for k in ("side", "errs", "sends")} | {"hit": re.findall(r".{15}(?:BLITZ|acctc|MFFU|\d{6,}).{5}", t)[:3]})
    D = out["demo-390"]
    D = out["demo-390"]
    check("c. no 3+ digit fragment of a fixture account id on screen (lead: not even the last 4)", not any(f in o["text"] for o in out.values() for f in FRAGS) and not any(re.search(r"…\d", o["text"]) for o in out.values()),
          [re.findall(r".{20}(?:" + "|".join(FRAGS) + r").{5}", o["text"])[:2] for o in out.values()])
    if not os.path.exists(os.path.join(NQ, "x-design.css")):   # the design lane's files land with the lead's merge (branch dash-design)
        print("SKIP c. design system: nq/x-design.css not on this branch yet")
    else:
      check("c. design system on: x-root + x-card + x-pill[data-state] + x-age chips", D["design"]["root"] and D["design"]["cards"] >= 5 and D["design"]["pills"] >= 4 and D["design"]["ages"] >= 5, D["design"])
    check("c. demo: mint heartbeat, 2 lanes, sample banner, action cards, alerts timeline, data rows",
          "mint" in (D["beat"] or "") and D["lanes"] == 2 and any("SAMPLE" in b for b in D["banner"]) and D["acts"] >= 2 and D["tl"] >= 4 and D["data"] >= 5, D)
    check("c. demo: a visible DEMO badge (x-age--demo) on the heartbeat and every age chip; none outside demo", D["demoBadge"] >= 5 and out["silent-390"]["demoBadge"] == 0, (D["demoBadge"], out["silent-390"]["demoBadge"]))
    check("c. demo: '4 of 4 armed' + 'The fix:' + '$1,009' on screen", "4 of 4 armed" in D["text"] and "The fix:" in D["text"] and "$1,009" in D["text"], D["text"][:600])
    S = out["silent-390"]
    check("c. silent PC: red heartbeat, the SILENT banner, no mint dot or green pill on a lane", "red" in (S["beat"] or "") and any("PC SILENT" in b for b in S["banner"]) and S["mintPills"] == 0 and S["greenPill"] == 0, S)
    N = out["none-390"]
    check("c. no post: the honest 'No PC post' banner, no lane", any("No PC post" in b for b in N["banner"]) and N["lanes"] == 0, N)
    check("c. reduced motion: the pulse does not animate", out["demo-reduced"]["anim"] == "none", out["demo-reduced"]["anim"])


def main():
    shots = "--shots" in sys.argv
    part_a()
    part_b()
    part_c(shots)
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAIL'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
