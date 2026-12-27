"""DRAWS HUB (day-dolhub 2026-12-01; owner: "a massive engine/hub for draw on liquidity"): tools/web_public/nq/dol.html / dol.js /
dol.css + dol_core.js (view()), reading nq/dol_hub.json (a "sample": true file ships until the lead copies the research in), reached
from the NQ home's "Draws" button (index.html #dolDoor, right after #readyDoor).

  a. static: textContent only (no innerHTML / eval / sends), NQ Summit colours (no cyan / brown), reduced motion, the home button
     (brainlink = 44 px, right after Ready), the sample file follows the contract and says "sample": true, no account ids
  b. node (dol_core.js): the ladder (buy-side above / sell-side below the middle price line, rows >= 44 px apart, the gold star on the
     highest-chance pool that is not swept, clear / swept / weak flags, lean), chance as 0-1 or %, NQ prices with quarter ticks, the
     per-bot verdict (draw exit vs live in Jan-Jun / Jul-Nov / 2021-25: all / mixed / none), PASS / NO (bool or per period),
     hit rate + avg R (+ $ at risk_usd) sorted, missing parts -> plain "not in the file", junk never throws
  c. browser 390x844 + 1440x900: renders the sample (ladder, star, 3 bots, 3 stat groups, SAMPLE banner, as-of line), tap a pool ->
     its type / price / distance / chance, no file -> "No draw research on the site yet.", no sideways scroll, no page error, GET only,
     taps >= 44 px, black background
Run: python -X utf8 -m tests.test_nq_dol
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "dol_hub_sample.json")   # the page's logic is checked on this fixed sample; the shipped nq/dol_hub.json is the real research export
RESULTS = []
NOW = 1796220000          # 2026-12-02 09:20 ET


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def static():
    for f in ("dol.html", "dol.js", "dol.css", "dol_core.js"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = open(os.path.join(NQ, "dol.css"), encoding="utf-8").read()
    check("a. dol.css: NQ Summit (#0f1012, gold, mint; no violet) + reduced motion + 44 px pool rows",
          all(c in css for c in ("#0f1012", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and "prefers-reduced-motion" in css and "height:44px" in css)
    h = open(os.path.join(NQ, "dol.html"), encoding="utf-8").read()
    check("a. dol.html: core before page script, nqnav dock, the four sections, footer paper line + SAMPLE banner",
          h.index("dol_core.js") < h.index("dol.js?v=") and "nqnav.js" in h and all(s in h for s in ("Where NQ wants to go", "Do draws work?", "What gets hit",
          "nothing here trades", 'id="sampleBan"', 'id="asof"')))
    for f in ("index.html", "ready.html", "strat.html"):
        check(f"a. dol.html links a real page: {f}", f'href="{f}"' in h and os.path.exists(os.path.join(NQ, f)))
    js = open(os.path.join(NQ, "dol.js"), encoding="utf-8").read()
    check("a. dol.js reads only its own dol_hub.json (one fetch, GET)", js.count("fetch(") == 1 and "dol_hub.json" in js)
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    theme = open(os.path.join(NQ, "nqtheme.css"), encoding="utf-8").read()
    m = re.search(r'<a class="btn brainlink" id="dolDoor" href="dol\.html"[^>]*>Draws</a>', idx)
    check("a. NQ home: a 'Draws' button right after 'Ready', brainlink >= 44 px",
          bool(m) and idx.index('id="readyDoor"') < idx.index('id="dolDoor"') < idx.index('href="week.html"') and ".brainlink{min-height:44px" in theme)
    hub = json.load(open(os.path.join(NQ, "dol_hub.json"), encoding="utf-8"))
    v = hub.get("variants") or []
    keys = {"id", "name", "bot", "plain", "h1_pm", "h2_pm", "y5_pm", "pf", "dd", "tpw", "pass_25k", "verdict"}
    pools = (hub.get("latest_map") or {}).get("pools") or []
    sm = json.load(open(SAMPLE, encoding="utf-8"))
    check("a. the test sample is marked sample: true", sm.get("sample") is True)
    check("a. dol_hub.json: v 1, every variant has the contract keys, live_vs_best per bot, the three stat lists, a pool map",
          hub.get("v") == 1 and v and all(keys <= set(x) for x in v) and set(hub["live_vs_best"]) >= {"LIT", "ATLAS"}
          and all(hub["draw_stats"].get(k) for k in ("by_pool_type", "by_clear", "by_tier")) and len(pools) >= 6
          and all({"type", "side", "price", "dist_pts", "prob", "tier", "clear"} <= set(p) for p in pools), sorted(hub))
    raw = open(os.path.join(NQ, "dol_hub.json"), encoding="utf-8").read()
    check("a. dol_hub.json: no account id / email", not re.search(r"MFFU[A-Z]{2,}\d{3,}|@[a-z0-9-]+\.[a-z]{2,}", raw, re.I))


NODE = r"""
const D = require(process.argv[1]), now = +process.argv[2], hub = JSON.parse(process.argv[3]), out = {};
const cl = () => JSON.parse(JSON.stringify(hub));
out.v = D.view(hub, { now });
out.none = D.view(null, { now });
out.empty = D.view({ v: 1 }, { now });
const pc = cl(); pc.latest_map.pools.forEach((p) => { p.prob = Math.round(p.prob * 100); }); out.pct = D.view(pc, { now });
const sw = cl(); sw.latest_map.pools.forEach((p) => { if (p.type === 'pdh') p.swept = true; }); out.swept = D.view(sw, { now });
const np = cl(); delete np.latest_map.price; np.latest_map.pools.forEach((p) => { delete p.dist_pts; }); out.noprice = D.view(np, { now });
const ns = cl(); ns.latest_map.pools.forEach((p) => { delete p.side; delete p.dist_pts; }); out.noside = D.view(ns, { now });
const many = cl(); many.latest_map.pools = Array.from({ length: 14 }, (_, i) => ({ type: 'eqh', side: 'buy', price: 25813 + i * 0.25, prob: 0.3 })); out.many = D.view(many, { now });
const ob = cl(); ob.variants.forEach((x) => { if (x.id === 'atlas_draw_clear') x.pass_25k = { h1: true, h2: false, y5: true }; }); out.obj = D.view(ob, { now });
const nl = cl(); nl.variants = nl.variants.filter((x) => !/_live$/.test(x.id)); out.nolive = D.view(nl, { now });
out.old = D.view(hub, { now: now + 5 * 86400 });
let junk = 'ok';
try { [1, 'x', [], { variants: 'x', live_vs_best: 3, draw_stats: { by_tier: [null, 4] }, latest_map: { price: 'a', pools: [null, { price: 'x' }, { price: 1, prob: -3 }] } }]
  .forEach((j) => { const v = D.view(j, { now }); JSON.stringify(v); D.poolText(v.ladder.pools[0]); }); } catch (e) { junk = String(e); }
out.junk = junk;
out.fmt = [D.px(25868.25), D.px(25904), D.px(25812.5), D.px('x'), D.prob(62), D.prob(0.62), D.prob(-1), D.rText(1.4), D.rText(-0.3), D.usd(-240, true), D.usd(120, true), D.pts(55.75), D.typeName('asia_high'), D.typeName('ny_lunch_low')];
out.pick = D.poolText(out.v.ladder.star);
console.log(JSON.stringify(out));
"""


def node():
    if not shutil.which("node"):
        print("SKIP b. node part: no node here")
        return
    hub = open(SAMPLE, encoding="utf-8").read()
    p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "dol_core.js"), str(NOW), hub], capture_output=True, text=True)
    if p.returncode:
        check("b. dol_core runs under node", False, p.stderr[-600:])
        return
    o = json.loads(p.stdout)
    v, L = o["v"], o["v"]["ladder"]
    check("b. formats: NQ quarter ticks, chance 62 = 0.62, R signs, $ signs, points, pool names",
          o["fmt"] == ["25,868.25", "25,904", "25,812.50", "-", 0.62, 0.62, None, "+1.40R", "-0.30R", "-$240", "+$120", "55.75 pts", "Asia high", "Ny lunch low"], o["fmt"])
    check("b. sample: ok, SAMPLE, as of 'Dec 1, 4:15 PM ET', age 16 h, not old", v["ok"] and v["sample"] and v["asofText"] == "Dec 1, 4:15 PM ET"
          and v["ageText"] == "16 h ago" and not v["old"], (v["asofText"], v["ageText"]))
    pools = L["pools"]
    check("b. ladder: price 25,812.50 in the middle, every buy-side pool above it, every sell-side below, ordered by price",
          L["ok"] and L["priceText"] == "25,812.50" and L["mid"] * 2 == L["height"]
          and all(p["y"] < L["mid"] for p in pools if p["side"] == "buy") and all(p["y"] > L["mid"] for p in pools if p["side"] == "sell")
          and [p["price"] for p in pools] == sorted([p["price"] for p in pools], reverse=True), [(p["type"], p["y"]) for p in pools])
    ys = sorted(p["y"] for p in pools)
    check("b. ladder: rows >= 44 px apart and inside the ladder (taps never overlap)", all(b - a >= 44 for a, b in zip(ys, ys[1:]))
          and ys[0] >= 22 and ys[-1] <= L["height"] - 22, ys)
    st = [p for p in pools if p["star"]]
    check("b. the gold star: one pool, the highest chance (Previous day high 64%), headline names it in plain words",
          len(st) == 1 and st[0]["type"] == "pdh" and v["say"] == "Most likely draw: Previous day high at 25,868.25 (64%), 55.75 pts above.", v["say"])
    by = {p["type"]: p for p in pools}
    check("b. flags: clear pools clear, swept / under 15% dim, the rest bright", by["pdh"]["clear"] and not by["eqh"]["clear"] and by["asia_high"]["dim"]
          and by["asia_high"]["swept"] and by["pwl"]["dim"] and by["pwl"]["weak"] and not by["pdl"]["dim"], by["asia_high"])
    check("b. lean: two-sided on the sample (swept pools left out)", L["lean"]["word"] == "two-sided" and abs(L["lean"]["up"] - 1.52) < 1e-9, L["lean"])
    check("b. tapped pool words: type + side, price + distance, chance, tags", o["pick"][0] == "Previous day high · buy-side (above)"
          and o["pick"][1] == "Price 25,868.25 · 55.75 pts above" and o["pick"][2] == "Chance it gets hit: 64%" and "clear path" in o["pick"][3]
          and "the most likely draw" in o["pick"][3], o["pick"])
    check("b. chance given as % (64) reads the same as 0.64", o["pct"]["ladder"]["star"]["probText"] == "64%" and o["pct"]["say"] == v["say"])
    check("b. the star never sits on a swept pool (pdh swept -> Asia low 52%)", o["swept"]["ladder"]["star"]["type"] == "asia_low", o["swept"]["ladder"]["star"])
    npL = o["noprice"]["ladder"]
    check("b. no price in the file: still a ladder, says so, no made-up distance", npL["ok"] and npL["priceText"] == "price not in the file"
          and all(p["distText"] == "-" for p in npL["pools"]), npL["priceText"])
    nsL = o["noside"]["ladder"]
    check("b. no side: taken from price vs NQ, distance computed", all((p["side"] == "buy") == (p["price"] >= 25812.5) for p in nsL["pools"])
          and {p["type"]: p["distText"] for p in nsL["pools"]}["pdh"] == "55.75 pts above")
    mL = o["many"]["ladder"]
    my = sorted(p["y"] for p in mL["pools"])
    check("b. 14 pools a quarter apart: the ladder grows, still >= 44 px a row", mL["height"] > 640 and all(b - a >= 44 for a, b in zip(my, my[1:]))
          and my[-1] < mL["mid"], (mL["height"], my[:3]))
    R = {r["bot"]: r for r in v["results"]}
    check("b. results: LIT, ATLAS, BLITZ in file order", list(R) == ["LIT", "ATLAS", "BLITZ"], list(R))
    lit, at, bz = R["LIT"], R["ATLAS"], R["BLITZ"]
    check("b. LIT: live +$2,140/mo vs best draw +$2,260/mo (+$120/mo), draw won 1 of 3 -> 'Mixed ... live stays'",
          lit["livePmText"] == "+$2,140/mo" and lit["bestPmText"] == "+$2,260/mo" and lit["deltaText"] == "+$120/mo"
          and [p["better"] for p in lit["periods"]] == ["draw", "live", "live"] and lit["say"] == "Mixed: the draw exit won 1 of 3 periods. Not proof; live stays."
          and lit["best"]["id"] == "lit_partial" and len(lit["variants"]) == 3, lit["say"])
    check("b. ATLAS: draw won all 3 -> 'worth a full proof test' (never 'change it')", at["wins"] == 3 and at["say"].startswith("Draw exit beat live in all 3 periods")
          and "proof test" in at["say"], at["say"])
    check("b. BLITZ: live won every period, -$240/mo, NO badge", bz["wins"] == 0 and bz["say"].startswith("No: the live exit") and bz["deltaText"] == "-$240/mo"
          and bz["best"]["badge"] == "NO" and all(p["pass"] is False for p in bz["periods"]), (bz["say"], bz["deltaText"]))
    check("b. period labels + PASS per period from a bool", [p["label"] for p in lit["periods"]] == ["Jan-Jun 2026", "Jul-Nov 2026", "2021-25"]
          and all(p["pass"] is True for p in lit["periods"]) and lit["periods"][0]["bestText"] == "+$2,260")
    oa = {r["bot"]: r for r in o["obj"]["results"]}["ATLAS"]
    check("b. pass_25k per period ({h1, h2, y5}) -> per-row badges, overall NO", [p["pass"] for p in oa["periods"]] == [True, False, True] and oa["best"]["badge"] == "NO", oa["periods"])
    nl = {r["bot"]: r for r in o["nolive"]["results"]}["LIT"]
    check("b. no live variant: compares live_pm vs best_pm only (Jan-Jun), 'not proof yet'", nl["known"] == 1 and nl["periods"][1]["liveText"] == "-"
          and "not proof yet" in nl["say"], nl["say"])
    g = {x["id"]: x for x in v["stats"]["groups"]}
    tp = g["type"]["rows"]
    check("b. what gets hit: by type sorted by hit rate (Previous day high 71% first), avg R + $ at $250 risk, pool counts",
          tp[0]["label"] == "Previous day high" and tp[0]["hitText"] == "71%" and tp[0]["avgRText"] == "+1.60R" and tp[0]["usdText"] == "+$400 a trade at $250 risk"
          and tp[0]["nText"] == "412 pools" and [r["hit"] for r in tp] == sorted([r["hit"] for r in tp], reverse=True), tp[0])
    check("b. clear vs not + tiers in plain words, a losing tier red", [r["label"] for r in g["clear"]["rows"]] == ["Clear path", "Something in the way"]
          and [r["label"] for r in g["tier"]["rows"]] == ["High draw", "Mid draw", "Low draw"] and g["tier"]["rows"][2]["tone"] == "red", g["tier"]["rows"])
    n, e = o["none"], o["empty"]
    check("b. no file: 'No draw research on the site yet.', nothing made up", not n["ok"] and n["say"] == "No draw research on the site yet." and not n["results"]
          and not n["ladder"]["ok"] and all(not x["rows"] for x in n["stats"]["groups"]), n["say"])
    check("b. a file without parts: 'No pool map in the file yet.', no bots, 'Not in the file yet.' per stat group, age unknown -> old",
          e["ok"] and e["say"] == "No pool map in the file yet." and not e["results"] and all(x["say"] == "Not in the file yet." for x in e["stats"]["groups"]) and e["old"], e["say"])
    check("b. a 5-day-old file is old", o["old"]["old"] and o["old"]["ageText"] == "5 days ago", o["old"]["ageText"])
    check("b. red team: junk files never throw", o["junk"] == "ok", o["junk"])


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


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
    read = """() => { const q = (s) => [...document.querySelectorAll(s)];
      const small = q('a,button,summary').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).map((e) => e.textContent.trim().slice(0, 30));
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor,
        say: document.getElementById('say').textContent, asof: document.getElementById('asof').textContent,
        sample: !document.getElementById('sampleBan').hidden && !document.getElementById('sampleTop').hidden,
        pools: q('.pool').length, stars: q('.pool.star').length, clear: q('.pool.clear').length, dim: q('.pool.dim').length, now: (document.querySelector('.nowtag') || {}).textContent,
        pick: [...document.querySelectorAll('#pick p')].map((p) => p.textContent), bots: q('.bot').map((b) => b.dataset.bot),
        calls: q('.bot .call').map((x) => x.textContent), badges: q('.bot .badge').map((x) => x.textContent), groups: q('.grp').length, rows: q('.sr').length,
        fills: q('.sr .fill').map((f) => f.style.width), small, text: document.body.innerText }; }"""
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, missing in (("sample-390", 390, 844, False), ("sample-1440", 1440, 900, False), ("nofile-390", 390, 844, True)):
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
                if missing:
                    pg.route("**/dol_hub.json", lambda route: route.fulfill(status=404, body="no"))
                else:
                    pg.route("**/dol_hub.json", lambda route: route.fulfill(status=200, content_type="application/json",
                                                                         body=open(SAMPLE, encoding="utf-8").read()))
                pg.goto(base + "/nq/dol.html", wait_until="domcontentloaded")
                pg.wait_for_function("document.getElementById('asof').textContent.indexOf('Loading') < 0", timeout=20000)
                pg.wait_for_timeout(300)
                # the cards slide in: a 44 px button measured in mid-slide reads 43.99, so the sizes are taken once the slide has ended
                pg.wait_for_function("() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect.getComputedTiming().endTime === Infinity)", timeout=20000)
                o = pg.evaluate(read)
                if not missing:
                    pg.click(".pool.sell:not(.dim) >> nth=0")
                    o["tapped"] = pg.evaluate("[...document.querySelectorAll('#pick p')].map((p) => p.textContent)")
                    o["pressed"] = pg.evaluate("document.querySelectorAll('.pool[aria-pressed=true]').length")
                o["errs"], o["sends"] = errs, sends
                out[name] = o
                ctx.close()
            ctx = br.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
            pg.wait_for_selector("#dolDoor", timeout=20000)
            out["home"] = pg.evaluate("() => { const b = document.getElementById('dolDoor').getBoundingClientRect(); return { h: b.height, w: b.width, href: document.getElementById('dolDoor').getAttribute('href') }; }")
            ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        if k == "home":
            continue
        check(f"c. {k}: no sideways scroll, no page error, GET only, taps >= 44 px, NQ Summit background #0f1012, no NaN / undefined",
              v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(15, 16, 18)" in v["bg"] and not re.search(r"NaN|undefined", v["text"]),
              (v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
        check(f"c. {k}: no full account id", not re.search(r"MFFU[A-Z]{2,}\d{5,}", v["text"]))
    for k in ("sample-390", "sample-1440"):
        s = out[k]
        check(f"c. {k}: ladder 10 pools, 1 gold star, clear outlined, swept/weak dim, NQ price tag; star picked at load",
              s["pools"] == 10 and s["stars"] == 1 and s["clear"] == 4 and s["dim"] == 4 and s["now"] == "NQ 25,812.50" and s["pick"][0] == "Previous day high · buy-side (above)",
              (s["pools"], s["stars"], s["clear"], s["dim"], s["now"], s["pick"]))
        check(f"c. {k}: 3 bots with verdicts + PASS / NO badges, 3 stat groups (15 rows, bars drawn), SAMPLE banner, as-of line",
              s["bots"] == ["LIT", "ATLAS", "BLITZ"] and s["calls"][1].startswith("Draw exit beat live in all 3") and "PASS" in s["badges"] and "NO" in s["badges"]
              and s["groups"] == 3 and s["rows"] == 15 and s["fills"][0] == "71%" and s["sample"] and s["asof"].startswith("Research as of Dec 1, 4:15 PM ET"), (s["bots"], s["calls"], s["asof"]))
        check(f"c. {k}: tap a sell-side pool -> its type, price, distance, chance; one row pressed",
              s["tapped"][0] == "Asia low · sell-side (below)" and s["tapped"][1] == "Price 25,779.25 · 33.25 pts below" and s["tapped"][2] == "Chance it gets hit: 52%"
              and s["pressed"] == 1, s["tapped"])
    n = out["nofile-390"]
    check("c. no file: 'No draw research on the site yet.', footer says so, no SAMPLE banner, no ladder rows",
          n["say"] == "No draw research on the site yet." and n["asof"].startswith("No research file yet") and not n["sample"] and n["pools"] == 0, (n["say"], n["asof"]))
    hm = out["home"]
    check("c. NQ home: the Draws button is >= 44 px tall and opens dol.html", hm["h"] >= 44 and hm["w"] >= 44 and hm["href"] == "dol.html", hm)


def main() -> int:
    static()
    node()
    if "--no-browser" not in sys.argv:
        browser()
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
