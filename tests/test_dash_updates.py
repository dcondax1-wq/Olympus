"""DASH v8 lane "system": UPDATES (nq/x-updates.js + .css, lab nq/lab-updates.html). Paper only, no network.

    python -X utf8 -m tests.test_dash_updates [--shots]

  a. node: the merge on the filter fixture (fake ids + a BLITZ key): PC `upd` items, cloud updates.json items (src claude), pushed items,
     and items derived from the post (PC silent / late, NinjaTrader, accounts armed, the 7-day clocks, the PC's need line, pchealth checks
     with a fix); newest first, de-duped by key and by words; "All good" only with no warn / bad; never an id piece or BLITZ; no post = nothing
  b. static: textContent only, GET only, no regex lookbehind (Safari 16.0-16.3), size budget, palette, reduced motion
  c. browser 390 + 1440 (lab ?demo=1): the Command card (status dot, headline, <= 3 items, links to #system), the feed (Problems / All
     switch, fixes behind a tap), DEMO shown, no sideways scroll, taps >= 44 px, CLS < 0.05, no console error; System shows the feed
     instead of the old Needs-you card. Shots (--shots) to research/handoff/2026-12-03/dash8/system/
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
NQ = os.path.join(WEB, "nq")
FILTER = os.path.join(ROOT, "tests", "fixtures", "dash_system", "filter_post.json")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash8", "system")
BAD = r"BLITZ|acctc|acctrb|MFFU[A-Z]+|…\d|1111|2222"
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
const U = require('./x-updates.js'), fx = require(%r), A = fx.anchor;
const post = Object.assign({}, fx.post, { upd: [
  { t: A - 60, lvl: 'info', k: 'entry1', txt: 'ATLAS entered short at 26,745.25 on MFFUSFBLDR…2222' },
  { t: A - 120, lvl: 'warn', k: 'bz', txt: 'BLITZ paper lane paused' },
  { t: A - 90, lvl: 'bad', k: 'acctc_x', txt: 'hidden key' },
  { t: A - 30, lvl: 'warn', k: 'nt', txt: 'NinjaTrader will not log in by itself after a restart.' } ] });
const cloud = { v: 1, t: A, items: [{ t: A - 1800, lvl: 'warn', k: 'bias_old', txt: 'The bias file is 3 days old.', src: 'claude' }] };
const pushed = [{ t: A - 10, lvl: 'bad', k: 'ports_bars', txt: 'Chart bars stopped 40 min ago.', src: 'ports' }];
const m = U.model(post, cloud, pushed, A + 240);
const good = U.model(Object.assign({}, fx.post, { ck: Object.assign({}, fx.post.ck, { need: null, nt: [1, 1, 1] }), sh: null, rd: null, rc: null }), null, [], A + 240);
console.log(JSON.stringify({ m, silent: U.model(fx.post, null, [], A + 3 * 3600), late: U.model(fx.post, null, [], A + 1800).items.filter((x) => x.k === 'pc_late')[0] || null,
  good: { say: good.say, worst: good.worst, n: good.items.length, probs: good.problems.map((x) => x.txt) }, none: U.model(null, null, [], A) }));
""" % FILTER)
    m = o["m"]
    ks = [x["k"] for x in m["items"]]
    srcs = {x["src"] for x in m["items"]}
    check("a. merged: PC upd + cloud (claude) + pushed + derived", {"pc", "claude", "ports", "dashboard"} <= srcs, srcs)
    check("a. newest first", [x["t"] for x in m["items"]] == sorted([x["t"] for x in m["items"]], reverse=True), [(x["k"], x["t"]) for x in m["items"]][:6])
    check("a. BLITZ / hidden-key items dropped, ids masked ('account'), no id piece anywhere", "bz" not in ks and "acctc_x" not in ks
          and not re.search(BAD, json.dumps(m, ensure_ascii=False)) and any("account" in x["txt"] for x in m["items"] if x["k"] == "entry1"), [x["txt"] for x in m["items"]][:5])
    check("a. de-dup: the PC's NinjaTrader item replaces the derived one (one 'nt' line)", ks.count("nt") == 1 and [x for x in m["items"] if x["k"] == "nt"][0]["src"] == "pc", [x for x in m["items"] if x["k"] == "nt"])
    check("a. derived: the PC need line (bad) with its fix, accounts armed (ok), pchealth checks with a short line", any(x["k"].startswith("need_") and x["lvl"] == "bad" and x["fix"] for x in m["items"])
          and "armed" in ks and any(x["k"] == "chk_backup" and len(x["txt"]) <= 80 for x in m["items"]), ks)
    check("a. headline counts the problems", m["say"].endswith("need a look") and m["worst"] == "bad", m["say"])
    S = o["silent"]
    check("a. PC silent 3 h = a bad item first, 'has not reported for 3 h', with the fix", S["items"][0]["k"] == "pc_silent" and "3 h" in S["items"][0]["txt"] and S["items"][0]["fix"], S["items"][:1])
    check("a. PC 30 min late = a warn item", o["late"] and o["late"]["lvl"] == "warn", o["late"])
    G = o["good"]
    check("a. nothing wrong = 'All good' (ok items only)", G["say"] == "All good" and G["worst"] == "ok" and not G["probs"], G)
    check("a. no post, nothing pushed = no item, never a made-up 'All good'", o["none"]["none"] and o["none"]["say"] == "No update yet", o["none"])


def part_b():
    js = open(os.path.join(NQ, "x-updates.js"), encoding="utf-8").read()
    css = open(os.path.join(NQ, "x-updates.css"), encoding="utf-8").read().lower()
    check("b. textContent only; GET only", not re.search(r"innerHTML|insertAdjacentHTML|document\.write", js) and not re.search(r"method:\s*['\"]POST|sendBeacon|WebSocket", js))
    check("b. Safari 16.0: no regex lookbehind, no optional chaining / ?? / private fields", not re.search(r"\(\?<[=!]|\?\.\w|\?\?|#\w+\s*=", js))
    check("b. budget: js <= 40 KB, css <= 12 KB", len(js.encode()) <= 40000 and len(css.encode()) <= 12000, (len(js.encode()), len(css.encode())))
    check("b. palette (violet / gold / mint, a red); no cyan / brown / olive", all(c in css for c in ("#9d59ee", "#f1c14b", "#77db89")) and not re.search(r"cyan|#00ffff|#8b4513|#808000", css))
    check("b. reduced motion stops the breathing dot", "prefers-reduced-motion:reduce" in css.replace(" ", "") and "animation:none" in css.replace(" ", ""))
    check("b. API for frame + other lanes: mount (= card), push, clear, and the 'nqx-updates-ready' event", all(x in js for x in ("mount: card", "push: push", "clear: clear", "nqx-updates-ready")))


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
    read = """() => ({ side: document.documentElement.scrollWidth - document.documentElement.clientWidth, text: document.body.innerText, cls: window.__cls || 0,
      card: !!document.querySelector('a.xu-card[href="#system"]'), cardItems: document.querySelectorAll('.xu-card .xu-it').length,
      say: (document.querySelector('.xu-say') || {}).textContent, row0: (() => { const r = document.querySelector('a.xu-row0'); return r ? Math.round(r.getBoundingClientRect().height) : null; })(), okChips: document.querySelectorAll('.xu-card .xu-ok').length, feedItems: document.querySelectorAll('.xu-feed .xu-it').length,
      seg: [...document.querySelectorAll('.xu-sb')].map((b) => [b.textContent, b.getAttribute('aria-pressed')]),
      small: [...document.querySelectorAll('summary,a,button')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).map((e) => e.className + ':' + Math.round(e.getBoundingClientRect().height)) })"""
    out = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for name, w, h, page in [("upd-390", 390, 844, "lab-updates.html?demo=1"), ("good-390", 390, 844, "lab-updates.html?demo=1&good=1"), ("upd-1440", 1440, 900, "lab-updates.html?demo=1"), ("sys-390", 390, 844, "lab-system.html?demo=1&gl=off"), ("nopost-390", 390, 844, "lab-updates.html")]:
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if shots else 1)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
            pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
            pg.add_init_script("window.__cls = 0; try { new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.__cls += e.value; })).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}")
            pg.route("**/ntfy.sh/**", lambda r: r.fulfill(status=200, content_type="application/x-ndjson", body=""))
            pg.route("**/fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body=""))
            pg.goto(base + "/nq/" + page, wait_until="domcontentloaded")
            pg.wait_for_selector({"good-390": ".xu-card .xu-ok", "nopost-390": ".xu-row0"}.get(name, ".xu-feed .xu-it"), timeout=15000)
            pg.wait_for_timeout(1200)
            o = pg.evaluate(read)
            if name == "upd-390":
                pg.click(".xu-sb:nth-child(2)")
                pg.wait_for_timeout(200)
                o["all"] = pg.evaluate(read)
                pg.click(".xu-feed details.xu-it summary")
                pg.wait_for_timeout(200)
                o["fixOpen"] = pg.evaluate("() => !!document.querySelector('.xu-feed details[open] .xu-fix')")
                pg.click(".xu-sb:nth-child(1)")
            o["errs"] = errs
            out[name] = o
            if shots:
                os.makedirs(SHOTS, exist_ok=True)
                pg.screenshot(path=os.path.join(SHOTS, name + ".png"), full_page=True)
            ctx.close()
        br.close()
    srv.shutdown()
    for name, o in out.items():
        t = o["text"]
        check(f"c. {name}: no id piece / BLITZ, no sideways scroll, taps >= 44 px, CLS < 0.05, no console error",
              not re.search(BAD, t) and not re.search(r"\b(?:ck|sh|al|df|ar|rc|k7)\.[a-z]+|\bSRC\b|updates\.json|pchealth", t) and o["side"] <= 0 and not o["small"] and (o["cls"] < 0.05 or name == "nopost-390") and not o["errs"],
              {k: o[k] for k in ("side", "small", "cls", "errs")} | {"hit": re.findall(r".{15}(?:" + BAD + ").{5}", t)[:3]})
    U = out["upd-390"]
    check("c. Command card: links to #system, a headline, at most 3 items, DEMO shown", U["card"] and U["say"] and 1 <= U["cardItems"] <= 3 and "DEMO" in U["text"], {k: U[k] for k in ("card", "say", "cardItems")})
    check("c. feed: Problems / All switch (Problems first), All shows more, a fix opens on tap", U["seg"][0][1] == "true" and U["all"]["feedItems"] > U["feedItems"] and U["fixOpen"], (U["seg"], U["feedItems"], U["all"]["feedItems"], U.get("fixOpen")))
    G = out["good-390"]
    check("c. ALL GOOD state: 'All good' + mint check chips of what was verified + 'Checked with the PC report' age", G["say"] == "All good" and G["okChips"] >= 2 and "Checked with the PC report" in G["text"], {k: G[k] for k in ("say", "okChips")})
    # nopost-390 = a first visit with NO PC post reachable at all (rare: the feed keeps the last post on the phone): the card holds its full
    # size while loading (so the usual case, a post arriving, never jumps), then settles to the one quiet row; that one shrink is accepted
    N = out["nopost-390"]
    check("c. no post: the Command card is ONE quiet row (<= 60 px, 'waiting for the PC', -> #system), not a big empty card", N["row0"] is not None and N["row0"] <= 60 and "waiting for the PC" in N["text"], N["row0"])
    S = out["sys-390"]
    check("c. System shows the Updates feed instead of the old Needs-you card", S["feedItems"] >= 1 and "NEEDS YOU" not in S["text"].upper(), S["feedItems"])


def main():
    shots = "--shots" in sys.argv
    part_a()
    part_b()
    part_c(shots)
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAIL'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
