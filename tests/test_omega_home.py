"""Omega Home (gate/ Immersive), Gateway (omega/gateway.html) and the Development Center (omega/omega.html), night-omega-home 2026-12-08.

    python -X utf8 -m tests.test_omega_home            (about 1-2 min; no network: every request off the local port is aborted)

a. static: the Omega page skeleton (data-ag-nonav, theme-color #07060B, robots noindex, viewport-fit, kit.css + kit.js), Home keeps today's
   home whole (Terminal) and loads the kit only in Immersive; no 'BLITZ', no 6+ digit account-like numbers, no outside hosts in these files.
b. browser on fixtures: the pure parts (CME hours across DST, the four money boxes never added, the plan counted from its items: done =
   status done only), the three pages in both modes at 393 and 375 wide (0 page errors, no sideways scroll), the hidden things never on
   screen, the money boxes from money/truth.json, the 'waiting for data' states when a file is missing.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
check = AK.check
MINE = ["gate/omega-home.js", "gate/omega-home.css", "omega/gateway.html", "omega/gateway.js", "omega/gateway.css",
        "omega/omega.html", "omega/omega.js", "omega/omega.css"]
PAGES = ["omega/gateway.html", "omega/omega.html"]


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as f:
        return f.read()


def hx_block(html):
    """the Immersive part of gate/index.html: the head switch + the #hx markup and its loader"""
    a, b = html.find("OMEGA HOME (night-omega-home"), html.find("gate/omega-home.js?v=1")
    m = html.find('<div id="hx"')
    return html[a:a + 3000] + html[m:b + 200] if a >= 0 and m >= 0 and b >= 0 else ""


def static():
    for rel in PAGES:
        h = read(rel)
        js = read(rel.replace(".html", ".js"))
        check(f"a. {rel}: data-ag-nonav, charset, viewport-fit=cover, theme-color #07060B, robots noindex, perf.js first, kit.css, <main class=o-page>, module js",
              re.search(r"<html[^>]*data-ag-nonav", h) and '<meta charset="utf-8">' in h and "viewport-fit=cover" in h
              and '<meta name="theme-color" content="#07060B">' in h and '<meta name="robots" content="noindex">' in h
              and h.find("olympus/perf.js") < h.find("kit.css") and 'href="kit.css?v=2"' in h and '<main class="o-page' in h
              and re.search(r'<script type="module" src="%s\?v=1">' % re.escape(os.path.basename(rel).replace(".html", ".js")), h)
              and "from './kit.js?v=1'" in js)
    g = read("gate/index.html")
    blk = hx_block(g)
    check("a. gate/: Immersive is the default, ?mode= / 'omega.mode' switch it, Terminal = today's home (its #gate kept), the kit only in Immersive",
          blk and "var imm = m !== 'terminal'" in g and 'id="gate"' in g
          and re.search(r"if \(!window\.OMEGA_IMM\) return;[^\n]*\n[^\n]*\n\s*\['omega/kit\.css\?v=\d+', 'gate/omega-home\.css\?v=\d+'\]", g)
          and "from '../omega/kit.js?v=1'" in read("gate/omega-home.js"), "the mode switch / kit loader changed")
    check("a. gate/: the eight destinations (Trading, Money, Markets & Brain, Cities & Research, Kalshi, Jarvis AI, Plan, Settings) in order, each to its page",
          re.findall(r'data-hx="([^"]+)" data-k="(\w+)"', blk) == [("omega/titan.html", "trading"), ("omega/midas.html", "money"), ("omega/prometheus.html", "brain"),
                                                                ("omega/genesis.html", "cities"), ("kalshi/index.html", "kalshi"), ("jarvis/index.html", "jarvis"),
                                                                ("omega/omega.html", "plan"), ("settings/index.html", "settings")],
          re.findall(r'data-hx="([^"]+)" data-k="(\w+)"', blk))
    # titan / midas / prometheus / genesis are other helpers' pages tonight: the lead's map checks those links
    check("a. every target of Home and of the Development Center's links that is not an Omega world exists",
          all(os.path.exists(os.path.join(WEB, p)) for p in ["kalshi/index.html", "jarvis/index.html", "settings/index.html", "world/hq.html",
                                                            "omega/gateway.html", "omega/omega.html", "nq/index.html", "inbox/index.html", "business/plan.html"]))
    for rel in MINE:
        t = read(rel)
        bad = [w for w in ("BLITZ", "Blitz") if w in t]
        ids = re.findall(r"(?<![\w.#-])\d{6,}(?![\w-])", t)
        hosts = sorted(set(re.findall(r"https?://[^\s\"'`)<>]+", t)))
        check(f"a. {rel}: no 'BLITZ', no 6+ digit account-like number, no outside host", not bad and not ids and not hosts, (bad, ids[:5], hosts[:5]))
    check("a. the Immersive markup of gate/: no 'BLITZ', no 6+ digit number, no outside host, every image sized",
          "BLITZ" not in blk and not re.search(r"(?<![\w.#-])\d{6,}(?![\w-])", blk) and not re.search(r"https?://", blk)
          and all("width=" in i and "height=" in i for i in re.findall(r"<img[^>]*>", blk)))
    js = read("omega/omega.js")
    check("a. Development Center: done = status exactly 'done', hours labelled ESTIMATE, a missing file says 'Waiting for data'",
          "if (t === 'done') return { k: 'done'" in js and "Estimate" in js and "ESTIMATES" in read("omega/omega.html") and "Waiting for data" in js)


# ------------------------------------------------------------------------------------------------ fixtures (made up, clearly not real)
NOW = int(time.time())
MONEY = {"kind": "olympus-money-truth", "built": NOW - 600, "stale_after_h": 36,
         "realized": {"state": "ok", "total": 1234.5, "n": 2}, "spent": {"state": "ok", "confirmed_total": 400, "draft_total": 300.4, "drafts": [{"what": "x"}]},
         "net": {"state": "ok", "usd": 834.5},
         "open": {"state": "ok", "total": 186, "items": [{"name": "Zlarior"}, {"name": "ATLAS"}, {"name": "Rapid EOD 50K (#3)"}, {"name": "BLITZ"}]}}
BACKLOG = {"v": 1, "departments": {"EDGE": {"name": "Edge discovery", "count": 99, "hours": 9999, "planning_hours": 50, "done": 40},
                                    "GFX": {"name": "Graphics / HUD / interface", "count": 2, "planning_hours": 20, "done": 2}},
           "items": [{"id": "EDGE-001", "dept": "EDGE", "title": "Sweep study", "value": "H: the stop", "effort_h": 10, "status": "done", "next": "a", "accept": "b"},
                     {"id": "EDGE-002", "dept": "EDGE", "title": "Done-ish but not done", "value": "M: x", "effort_h": 5, "status": "done: mostly", "next": "a", "accept": "b"},
                     {"id": "EDGE-003", "dept": "EDGE", "title": "Waits on ticks", "value": "L: y", "effort_h": 7, "status": "blocked: needs tick days", "next": "a", "accept": "b"},
                     {"id": "GFX-001", "dept": "GFX", "title": "Home page", "value": "H: first screen", "effort_h": 3, "status": "in_progress", "next": "a", "accept": "b"},
                     {"id": "GFX-002", "dept": "GFX", "title": "BLITZ paper panel", "value": "L: z", "effort_h": 4, "status": "done", "next": "a", "accept": "b"}]}
SHIPPED = {"items": [{"what": "The new Home", "where": "gate/", "when": "2026-12-08T09:00:00Z"}]}
EDGE = {"bots": {}}


def browser():
    from playwright.sync_api import sync_playwright  # noqa: F401
    srv, origin = AK.serve(overrides={"/money/truth.json": json.dumps(MONEY), "/omega/data/backlog.json": json.dumps(BACKLOG),
                                      "/omega/data/shipped.json": json.dumps(SHIPPED)})
    srv404, origin404 = AK.serve(overrides={"/money/truth.json": None, "/omega/data/backlog.json": None, "/omega/data/shipped.json": None})
    try:
        with AK.browser() as br:
            # the pure parts, in the page (they need Intl with time zones)
            ctx, p, errs, seen, off = AK.page(br, origin, w=393, h=852, storage={"omega.mode": "immersive"})
            p.goto(f"{origin}/gate/", wait_until="load")
            p.wait_for_function("window.OMEGA_HOME && window.OMEGA_HOME.ready", timeout=45000, polling=200)
            r = p.evaluate("""() => { const H = window.OMEGA_HOME, at = (s) => H.market(new Date(s));
              return { sunBefore: at('2026-12-06T22:59:00Z').open, sunAfter: at('2026-12-06T23:01:00Z').open, wedBreak: at('2026-12-09T22:30:00Z').open,
                wedNight: at('2026-12-10T00:30:00Z').open, friLate: at('2026-12-11T22:01:00Z').open, sat: at('2026-12-12T15:00:00Z').open,
                julBreak: at('2026-07-15T21:30:00Z').open, julOpen: at('2026-07-15T22:30:00Z').open, julClosedEst: at('2026-07-15T21:59:00Z').open,
                julDay: at('2026-07-15T20:59:00Z').open,
                m: H.moneyOf(%s, Date.now()), cents: [H.cents(300.4), H.cents(300), H.cents(-12.5)] }; }""" % json.dumps(MONEY))
            check("b. CME hours, New York time across DST: Sun opens 18:00, the daily 17-18 break, Fri closes 17:00, Saturday shut (EST and EDT)",
                  (r["sunBefore"], r["sunAfter"], r["wedBreak"], r["wedNight"], r["friLate"], r["sat"], r["julBreak"], r["julOpen"], r["julClosedEst"], r["julDay"])
                  == (False, True, False, True, False, False, False, True, False, True), r)
            m = r["m"]
            check("b. money: four separate boxes from money/truth.json (paid, spent, net realized, open sim), never added; the unbought slot and the hidden bot not counted",
                  (m["paid"], m["spent"], m["net"], m["open"], m["draft"], m["nAcc"]) == (1234.5, 400, 834.5, 186, 300.4, 2) and r["cents"] == ["$300.40", "$300", "−$12.50"], m)
            p.wait_for_timeout(600)
            t = p.evaluate("() => { const $ = (i) => document.getElementById(i).textContent; return { paid: $('hxPaid'), spent: $('hxSpent'), net: $('hxNet'), open: $('hxOpen'), draft: $('hxDraft'),"
                           " plan: document.getElementById('hxL-plan').textContent, body: document.getElementById('hx').innerText,"
                           " theme: document.querySelector('meta[name=theme-color]').content, nonav: document.documentElement.hasAttribute('data-ag-nonav') }; }")
            check("b. Home money row: '$1,234.50' paid, '$400' spent, '$834.50' net, '+$186' open sim (not money), '+$300.40 waiting for your OK'",
                  (t["paid"], t["spent"], t["net"], t["open"]) == ("$1,234.50", "$400", "$834.50", "+$186") and "+$300.40 waiting for your OK" in t["draft"], t)
            check("b. Home Plan tile counts the plan the Development Center's way: 4 items (the hidden one skipped), 25 h (estimate), 1 done",
                  t["plan"] == "4 items · 25 h (estimate) · 1 done", t["plan"])
            check("b. Home: no 'BLITZ', no 'Rapid EOD 50K', no 6+ digit number on screen; Omega theme colour; no second nav injected",
                  not re.search(r"blitz|rapid eod 50k", t["body"], re.I) and not re.search(r"\d{6,}", t["body"]) and t["theme"].lower() == "#07060b" and t["nonav"], t)
            ctx.close()

            # every page, both modes, 393 and 375: no page error, no sideways scroll, nothing off the local port but the sanctioned PC feed
            for w, h in ((393, 852), (375, 667)):
                for mode in ("immersive", "terminal"):
                    for rel, ready in (("gate/", "window.OMEGA_IMM === false ? !!(window.GATE && window.GATE.ready && window.GATE.ready()) : !!(window.OMEGA_HOME && window.OMEGA_HOME.ready)"),
                                       ("omega/gateway.html", "window.OMEGA_GATEWAY && window.OMEGA_GATEWAY.ready"),
                                       ("omega/omega.html", "window.OMEGA_DEV && window.OMEGA_DEV.ready")):
                        ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, storage={"omega.mode": mode})
                        p.goto(f"{origin}/{rel}", wait_until="load")
                        ok = True
                        try:
                            p.wait_for_function(ready, timeout=60000, polling=250)
                        except Exception as e:   # noqa: BLE001
                            ok = str(e)[:120]
                        p.wait_for_timeout(500)
                        sw = p.evaluate("() => [document.documentElement.scrollWidth, innerWidth, document.documentElement.getAttribute('data-mode')]")
                        pe = [x for x in errs if "Failed to load" not in x]
                        check(f"b. {rel} {mode} {w}x{h}: ready, 0 page errors, no sideways scroll, only local requests",
                              ok is True and not pe and sw[0] <= sw[1] and sw[2] == mode and not off, (ok, pe[:3], sw, off[:3]))
                        if rel == "omega/omega.html" and w == 393:
                            d = p.evaluate("""() => ({ n: [...document.querySelectorAll('.dc-st b')].map((b) => b.textContent), depts: document.querySelectorAll('.dc-dept').length,
                                items: document.querySelectorAll('.dc-item').length, ship: document.getElementById('dcShip').innerText, body: document.body.innerText,
                                est: document.getElementById('dcDeptH').textContent, sum: document.getElementById('dcSum').innerText })""")
                            check(f"b. Development Center ({mode}): counted from the items (4 planned, 1 moving, 1 blocked, 1 done: 'done: mostly' is not done, the file's own 'done: 40' ignored), 2 departments, 4 rows",
                                  d["n"] == ["4", "1", "1", "1"] and d["depts"] == 2 and d["items"] == 4, d["n"])
                            check(f"b. Development Center ({mode}): hours labelled ESTIMATE, shipped tonight listed, no 'BLITZ' item",
                                  "ESTIMATES" in d["est"] and "estimate" in d["sum"].lower() and "The new Home" in d["ship"] and "BLITZ" not in d["body"], d["sum"][:200])
                            if mode == "immersive":
                                p.evaluate("() => document.querySelector('.dc-item').click()")
                                p.wait_for_selector(".o-sheet.on", timeout=5000)
                                s = p.evaluate("() => document.querySelector('.o-sheet').innerText")
                                check("b. Development Center: a row opens its dossier (status, value, effort ESTIMATE, next step, done when)",
                                      "next step" in s.lower() and "done when" in s.lower() and "estimate" in s.lower(), s[:200])
                                p.evaluate("() => document.querySelector(\".dc-chip[data-st='blocked']\").click()")
                                p.wait_for_timeout(200)
                                check("b. Development Center: the Blocked filter shows only the blocked item",
                                      p.evaluate("() => [...document.querySelectorAll('.dc-item')].map((x) => x.dataset.id)") == ["EDGE-003"])
                        ctx.close()

            # files missing: 'waiting for data', never a number
            for rel, sel, word in (("gate/", "#hxMoney", "waiting"), ("omega/omega.html", "#dcSum", "Waiting for data")):
                ctx, p, errs, seen, off = AK.page(br, origin404, w=393, h=852, storage={"omega.mode": "immersive"})
                p.goto(f"{origin404}/{rel}", wait_until="load")
                p.wait_for_function("(window.OMEGA_HOME && window.OMEGA_HOME.ready) || (window.OMEGA_DEV && window.OMEGA_DEV.ready)", timeout=60000, polling=250)
                p.wait_for_timeout(400)
                txt = p.evaluate(f"() => document.querySelector('{sel}').innerText")
                check(f"b. {rel} with its file missing: '{word}', no number", word in txt and not re.search(r"\$\d|\b\d+ items", txt), txt[:200])
                ctx.close()
    finally:
        srv.shutdown()
        srv404.shutdown()


if __name__ == "__main__":
    static()
    browser()
    AK.finish()
