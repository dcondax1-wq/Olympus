"""MARKET BRAIN page (brain-page 2026-12-02, team "Market Brain"): tools/web_public/nq/market.html / market.js / market.css +
marketcore.js (view(), say()), reading nq/hubs/index.json + nq/hubs/<id>.json (the hub contract; fixtures in tests/fixtures/hubs/),
reached from the NQ home's "Market Brain" button (index.html #marketDoor).

  a. static: textContent only (no innerHTML / eval / sends), NQ Summit colours, reduced motion, fixtures follow the hub contract
     (all 7 ids, no account ids / emails), nq/hubs/index.json lists the 7 ids, the home door
  b. node (marketcore.js): headline + bias + range from the day plan, merged levels around price (nearest, deduped), the honest score
     (green only above the baseline by more than luck, too-few calls amber), stale > 30 h, missing -> "coming soon", junk never throws, say()
  c. browser 390x844 + 1440x900: 7 hub cards, bias chip, range chip, levels ladder, How sure is it?; one hub missing -> "coming soon";
     one hub 40 h old -> stale warning; no index / no hubs -> all coming soon; no sideways scroll, no page error, GET only, taps >= 44 px
Run: python -X utf8 -m tests.test_market_page
"""
from __future__ import annotations

import datetime as dt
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
FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "hubs")
IDS = ["dayplan", "news", "liquidity", "twins", "intermarket", "orderflow", "edge"]
NOW = 1796230800          # 2026-12-02 12:00 ET (fixtures are as of 08:05 ET)
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def fixture(i):
    return json.load(open(os.path.join(FIX, i + ".json"), encoding="utf-8"))


def static():
    for f in ("market.html", "market.js", "market.css", "marketcore.js"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = open(os.path.join(NQ, "market.css"), encoding="utf-8").read()
    check("a. market.css: NQ Summit (#0f1012, gold, mint; no violet), reduced motion, 44 px rows",
          all(c in css for c in ("#0f1012", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and "prefers-reduced-motion" in css and "min-height:44px" in css)
    h = open(os.path.join(NQ, "market.html"), encoding="utf-8").read()
    check("a. market.html: core before page script, nqnav dock, the four sections, paper line",
          h.index("marketcore.js") < h.index("market.js?v=") and "nqnav.js" in h and all(s in h for s in ("What to expect today", "The hubs", "Levels around price", "How sure is it?", "nothing here trades")))
    for f in re.findall(r'href="([a-z_]+\.html)"', h):
        check(f"a. market.html links a real page: {f}", os.path.exists(os.path.join(NQ, f)))
    js = open(os.path.join(NQ, "market.js"), encoding="utf-8").read()
    check("a. market.js fetches only hubs/*.json (one fetch call, GET)", js.count("fetch(") == 1 and "'hubs/' + name + '.json'" in js)
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    check("a. NQ home: a 'Market Brain' button (brainlink) after Draws", bool(re.search(r'<a class="btn brainlink" id="marketDoor" href="market\.html"[^>]*>Market Brain</a>', idx))
          and idx.index('id="dolDoor"') < idx.index('id="marketDoor"'))
    ix = json.load(open(os.path.join(NQ, "hubs", "index.json"), encoding="utf-8"))
    check("a. nq/hubs/index.json lists the 7 hub ids + asof", ix.get("hubs") == IDS and ix.get("asof"), ix)
    keys = {"id", "title", "asof", "headline", "today", "stats", "score", "src", "method"}
    bad = []
    for i in IDS:
        d = fixture(i)
        raw = open(os.path.join(FIX, i + ".json"), encoding="utf-8").read()
        if not (keys <= set(d) and d["id"] == i and d["src"] == f"tools/hubs/build_{i}.py" and {"hits", "tries", "what"} <= set(d["score"])
                and all({"k", "v", "why"} <= set(x) for x in d["today"]) and all({"k", "v", "n"} <= set(x) for x in d["stats"])
                and all({"price", "name", "kind"} <= set(x) for x in d.get("levels", []))):
            bad.append(i)
        if re.search(r"MFFU[A-Z]{2,}\d{3,}|@[a-z0-9-]+\.[a-z]{2,}", raw, re.I):
            bad.append(i + " (private)")
    check("a. fixtures: all 7 follow the hub contract, no account ids / emails", not bad, bad)


NODE = r"""
const M = require(process.argv[1]), now = +process.argv[2], H = JSON.parse(process.argv[3]), ix = JSON.parse(process.argv[4]), out = {};
const cl = () => JSON.parse(JSON.stringify(H));
out.v = M.view(ix, H, { now }); out.say = M.say(out.v);
const miss = cl(); delete miss.orderflow; out.miss = M.view(ix, miss, { now });
const old = cl(); old.dayplan.asof = '2026-11-30T20:00:00-05:00'; out.old = M.view(ix, old, { now });
out.none = M.view(null, {}, { now }); out.noneSay = M.say(out.none);
const bad = cl(); Object.keys(bad).forEach((k) => { bad[k].score = { hits: 50, tries: 100, what: 'x' }; }); out.bad = M.view(ix, bad, { now }); out.badSay = M.say(out.bad);
out.sc = [M.score({ hits: 61, tries: 100 }), M.score({ hits: 6, tries: 8 }), M.score({ hits: 90, tries: 140, base: 0.6 }), M.score({ hits: 120, tries: 100 }), M.score(null)].map((s) => [s.tone, s.text]);
out.when = [M.when('2026-12-02T08:05:00-05:00'), M.when('2026-12-02T08:05:00'), M.when('x'), M.when(1796230800000)];
let junk = 'ok';
try { [1, 'x', [], { hubs: 'x' }].forEach((j) => { const v = M.view(j, { dayplan: 'x', news: [1], liquidity: { asof: 3, today: 'x', levels: [null, { price: 'a' }, { price: 1, p_touch: 9 }], score: { hits: 'a' } } }, { now }); JSON.stringify(v); M.say(v); }); } catch (e) { junk = String(e); }
out.junk = junk;
console.log(JSON.stringify(out));
"""


def node():
    if not shutil.which("node"):
        print("SKIP b. node part: no node here")
        return
    hubs = {i: fixture(i) for i in IDS}
    ix = json.load(open(os.path.join(FIX, "index.json"), encoding="utf-8"))
    p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "marketcore.js"), str(NOW), json.dumps(hubs), json.dumps(ix)], capture_output=True, text=True)
    if p.returncode:
        check("b. marketcore runs under node", False, p.stderr[-600:])
        return
    o = json.loads(p.stdout)
    v = o["v"]
    check("b. headline = the day plan's, bias up (from the day plan), range 25,700 - 25,940, 7 of 7 fresh",
          v["headline"].startswith("Expect a two-way London open") and v["bias"]["word"] == "up" and v["range"]["text"] == "25,700 - 25,940"
          and v["stateText"] == "7 of 7 hubs fresh", (v["headline"], v["bias"], v["stateText"]))
    L = v["levels"]
    above, below = [x["name"] for x in L["above"]], [x["name"] for x in L["below"]]
    check("b. levels: around NQ 25,812.50, high -> low, nearest kept, above / below split right",
          L["priceText"] == "25,812.50" and all(x["price"] >= 25812.5 for x in L["above"]) and all(x["price"] < 25812.5 for x in L["below"])
          and [x["price"] for x in L["above"] + L["below"]] == sorted([x["price"] for x in L["above"] + L["below"]], reverse=True)
          and above[-1] == "Overnight POC" and below[0] == "18:00 open", (above, below))
    by = {x["name"]: x for x in L["above"] + L["below"]}
    check("b. levels: p_touch as %, kind colours (pdh liq, poc magnet, range stats)", by["Previous day high"]["pText"] == "64%" and by["Previous day high"]["cls"] == "liq"
          and by["Overnight POC"]["cls"] == "magnet" and by["Range top"]["cls"] == "stat", by["Previous day high"])
    tones = {r["id"]: r["score"]["tone"] for r in v["honest"]["rows"]}
    check("b. honest: green only above baseline by more than luck (day plan 61% of 140, liquidity 58% of 400, news 68% of 60); twins 55% of 130 not green; "
          "other markets 14 calls = too few", tones == {"dayplan": "good", "news": "good", "liquidity": "good", "twins": "meh", "intermarket": "few", "orderflow": "meh", "edge": "meh"}, tones)
    c0 = v["cards"][0]
    check("b. score badge text 'right 61% of 140 past calls'", c0["score"]["text"] == "right 61% of 140 past calls", c0["score"]["text"])
    check("b. say(): 2-3 sentences, headline + bias + range + most trusted", o["say"].count(".") >= 3 and "Bias up, expected range 25,700 - 25,940." in o["say"] and "Most trusted: " in o["say"], o["say"])
    m = {c["id"]: c for c in o["miss"]["cards"]}
    check("b. a missing hub -> 'coming soon', the rest still draw", m["orderflow"]["state"] == "missing" and m["orderflow"]["headline"].startswith("Coming soon")
          and o["miss"]["stateText"] == "6 of 7 hubs fresh, 1 coming soon" and m["dayplan"]["state"] == "ok", o["miss"]["stateText"])
    od = {c["id"]: c for c in o["old"]["cards"]}
    check("b. a hub 40 h old -> stale; headline falls to the next fresh hub; bias from the fresh hubs' votes",
          od["dayplan"]["state"] == "stale" and od["dayplan"]["stale"] and o["old"]["headline"].startswith("One big release") and o["old"]["bias"]["word"] == "up",
          (od["dayplan"]["ageText"], o["old"]["headline"]))
    n = o["none"]
    check("b. no index, no hubs: all 7 coming soon, no made-up bias / levels", n["have"] == 0 and all(c["state"] == "missing" for c in n["cards"]) and len(n["cards"]) == 7
          and n["bias"]["word"] is None and not n["levels"]["ok"] and "nothing yet" in o["noneSay"], n["stateText"])
    check("b. coin-flip scores: nothing green, say() calls it context", not o["bad"]["honest"]["trusted"] and "context" in o["badSay"] and "None of the 7" in o["bad"]["honest"]["say"], o["badSay"])
    check("b. score(): tones + texts (incl. base 60%, impossible hits, none)", o["sc"] == [["good", "right 61% of 100 past calls"], ["few", "right 75% of 8 past calls"],
          ["meh", "right 64% of 140 past calls"], ["none", "no track record yet"], ["none", "no track record yet"]], o["sc"])
    check("b. when(): ISO with zone, ISO without zone = ET, junk null, ms", o["when"] == [1796216700, 1796216700, None, 1796230800], o["when"])
    check("b. red team: junk files never throw", o["junk"] == "ok", o["junk"])


JARVIS = r"""
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const [root, fix] = process.argv.slice(1), B = await import(pathToFileURL(path.join(root, 'tools/web_public/jarvis/biz.js')).href);
const mk = (miss) => async (u) => { const m = /nq\/hubs\/([a-z]+)\.json/.exec(u), f = m && !miss ? path.join(fix, m[1] + '.json') : null;
  return f && fs.existsSync(f) ? { ok: true, json: async () => JSON.parse(fs.readFileSync(f, 'utf8')) } : { ok: false }; };
const now = () => new Date('2026-12-02T17:00:00Z');
const qs = ['What should I expect today?', "what's the bias", 'whats the day bias today', 'expected range', 'market brain', 'any news today', 'what should i do'];
const n = await B.answer('market', { fetch: mk(true), now, storage: null });       // first: biz.js keeps a fetched file 5 min in memory
const a = await B.ask('What should I expect today?', { fetch: mk(false), now, storage: null });
console.log(JSON.stringify({ m: qs.map((q) => B.match(q)), a, n }));
"""


def jarvis():
    if not shutil.which("node"):
        print("SKIP b. jarvis part: no node here")
        return
    p = subprocess.run(["node", "--input-type=module", "-e", JARVIS, ROOT, FIX], capture_output=True, text=True)
    if p.returncode:
        check("b. jarvis biz.js 'market' runs under node", False, p.stderr[-600:])
        return
    o = json.loads(p.stdout)
    check("b. jarvis: 'what should I expect today' / 'what's the bias' / 'expected range' / 'market brain' -> market; news + to-do keep theirs",
          o["m"] == ["market"] * 5 + ["news", "steps"], o["m"])
    a = o["a"]
    check("b. jarvis: answer = 2-3 sentences from the hubs (headline, bias + range, most trusted) + a source line, intent biz_market",
          a["intent"] == "biz_market" and a["speak"].startswith("Expect a two-way") and "Bias up, expected range 25,700 - 25,940." in a["speak"]
          and "Most trusted:" in a["speak"] and 3 <= a["speak"].count(".") <= 6 and "7 of 7 hubs" in a["src"], a)
    check("b. jarvis: no hub files -> says so plainly, no made-up bias", "nothing yet" in o["n"]["speak"] and "Bias" not in o["n"]["speak"], o["n"])


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _iso(hours_ago):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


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
        say: document.getElementById('say').textContent, bias: document.getElementById('bias').textContent, biasCls: document.getElementById('bias').className,
        range: document.getElementById('range').hidden ? null : document.getElementById('range').textContent, asof: document.getElementById('asof').textContent,
        hubs: q('.hub').map((h) => h.dataset.hub + ':' + h.dataset.state), soon: q('.hub .soon').length, stale: q('.hub .stale').map((s) => s.textContent),
        badges: q('.hub .score').map((b) => b.textContent), levels: q('.lv').length, now: (document.querySelector('.now') || {}).textContent,
        sure: q('.sr').map((s) => s.dataset.hub + ':' + s.className.replace('sr ', '')), small, text: document.body.innerText }; }"""
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, mode in (("full-390", 390, 844, "full"), ("full-1440", 1440, 900, "full"), ("gaps-390", 390, 844, "gaps"), ("none-390", 390, 844, "none")):
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)

                def serve(route, _req=None, mode=mode):
                    nm = route.request.url.split("/hubs/")[1].split(".json")[0]
                    if mode == "none" or (mode == "gaps" and nm == "orderflow") or not os.path.exists(os.path.join(FIX, nm + ".json")):
                        return route.fulfill(status=404, body="no")
                    d = json.load(open(os.path.join(FIX, nm + ".json"), encoding="utf-8"))
                    if nm != "index":
                        d["asof"] = _iso(40 if (mode == "gaps" and nm == "news") else 1)
                    return route.fulfill(status=200, content_type="application/json", body=json.dumps(d))
                pg.route("**/nq/hubs/*.json*", serve)
                pg.goto(base + "/nq/market.html", wait_until="domcontentloaded")
                pg.wait_for_function("document.getElementById('asof').textContent.indexOf('Loading') < 0", timeout=20000)
                pg.wait_for_timeout(300)
                o = pg.evaluate(read)
                o["errs"], o["sends"] = errs, sends
                if os.environ.get("MARKET_SHOTS"):
                    pg.screenshot(path=os.path.join(os.environ["MARKET_SHOTS"], name + ".png"), full_page=True)
                out[name] = o
                ctx.close()
            ctx = br.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
            pg.wait_for_selector("#marketDoor", timeout=20000)
            out["home"] = pg.evaluate("() => { const e = document.getElementById('marketDoor'), b = e.getBoundingClientRect(); return { h: b.height, w: b.width, href: e.getAttribute('href') }; }")
            ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        if k == "home":
            continue
        check(f"c. {k}: no sideways scroll, no page error, GET only, taps >= 44 px, NQ Summit background #0f1012, no NaN / undefined",
              v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(15, 16, 18)" in v["bg"] and not re.search(r"NaN|undefined|\[object", v["text"]),
              (v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
    for k in ("full-390", "full-1440"):
        s = out[k]
        check(f"c. {k}: headline, bias chip up, range chip, 7 fresh hub cards with score badges, ladder around NQ, 7 How-sure rows",
              s["say"].startswith("Expect a two-way") and s["bias"] == "Bias: up" and "up" in s["biasCls"] and s["range"] == "Range 25,700 - 25,940"
              and s["hubs"] == [i + ":ok" for i in IDS] and len(s["badges"]) == 7 and s["badges"][0] == "right 61% of 140 past calls"
              and s["levels"] == 12 and s["now"] == "NQ 25,812.50" and len(s["sure"]) == 7 and "dayplan:good" in s["sure"] and "twins:meh" in s["sure"],
              (s["say"][:40], s["bias"], s["range"], s["hubs"], s["levels"], s["now"], s["sure"]))
    g = out["gaps-390"]
    check("c. gaps: order flow missing -> 'coming soon', news 40 h old -> stale warning, the rest fine",
          "orderflow:missing" in g["hubs"] and "news:stale" in g["hubs"] and g["soon"] == 1 and len(g["stale"]) == 1 and g["stale"][0].startswith("Old: last update 1 day ago")
          and "orderflow:missing" in g["sure"], (g["hubs"], g["stale"]))
    n = out["none-390"]
    check("c. no hub files at all: 7 coming soon, plain headline, no ladder rows, footer says so",
          n["soon"] == 7 and n["say"] == "The Market Brain has no hub reports yet." and n["levels"] == 0 and n["asof"].startswith("No hub files") and n["bias"] == "Bias: not in yet",
          (n["say"], n["asof"], n["soon"]))
    hm = out["home"]
    check("c. NQ home: the Market Brain button is >= 44 px tall and opens market.html", hm["h"] >= 44 and hm["w"] >= 44 and hm["href"] == "market.html", hm)


def main() -> int:
    static()
    node()
    jarvis()
    if "--no-browser" not in sys.argv:
        browser()
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
