"""Data's intelligence core (lane d-core 2026-12-25): python -X utf8 -m tests.test_d_core
a. registry.json: every hub of the brief once, honest states, links and numbers that exist, pages that exist
b. events.json / sources.json: typed, newest first, dated, nothing private in them; the builder's own rules
c. core.js + metrics.js in node on the real files, with an empty phone: numbers carry source, kind and time; an absent one says what it needs;
   private ones stay private; ranges, compare, search, prefs
d. data.html: the briefing before the bar before the hall; the ten hubs, the room and the graph stay plain links
e. --browser: a phone: the rooms, the views, search, fold, favorite, move, pin a number, the hub shell; taps, fit, no errors
No network, no browser without --browser, under 60 s.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
WEB = os.path.join(ROOT, "tools", "web_public")
REN, INTEL = os.path.join(WEB, "renaissance"), os.path.join(WEB, "renaissance", "intel")
BAD = []


def check(name, ok, got=""):
    print(("[ok] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(got)[:400]}"))
    if not ok:
        BAD.append(name)


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


NODE = r"""
import { readFileSync } from 'node:fs';
const phone = {}; globalThis.localStorage = { getItem: (k) => phone[k] ?? null, setItem: (k, v) => { phone[k] = String(v); } };
const core = (await import(process.argv[2])).default, web = process.argv[3], NOW = Date.parse('2026-12-25T23:30:00Z');
core.io = { json: async (p) => JSON.parse(readFileSync(web + '/' + p, 'utf8')), store: (k) => phone[k] ?? null, now: () => NOW };
core.range = core.makeRange('30d');
const o = { metrics: [] }; o.undef = (await core.registry()).hubs.flatMap((x) => x.metrics).filter((m) => !core.has(m) && !/^revenue\./.test(m));   // revenue.* comes with the business hubs
for (const d of core.defs()) { const m = await core.metric(d.id); o.metrics.push({ id: d.id, value: m.value, text: m.text, kind: m.kind, need: m.need, at: m.at, src: m.source && m.source.name, how: m.how, priv: m.private, bad: m.series.filter((p) => !Number.isFinite(p[1])).length }); }
o.none = await core.metric('no.such'); o.r7 = core.makeRange('7d'); o.y = core.makeRange('yesterday');
const s = []; for (let i = 0; i < 14; i++) s.push([core.addDays('2026-12-12', i), i < 7 ? 10 : 20]);
o.cmp = core.compare({ id: 'x', series: s }, o.r7); o.nocmp = core.compare({ id: 'x', series: s.slice(9) }, o.r7);
o.iso = [core.iso('2026-12-24T21:44 ET'), core.iso('2026-07-01T09:30 ET'), core.iso('2026-12-25 01:57 UTC'), core.iso('soon')];
o.find = (await core.search('risk')).slice(0, 3).map((x) => [x.type, x.id]); o.nofind = await core.search('zzzqqq');
const ev = await core.events({ limit: 400 }); o.sorted = ev.every((e, i) => !i || ev[i - 1].t >= e.t); o.ahead = ev.some((e) => core.dayOf(e.t) > '2026-12-25');
o.src = (await core.sources()).filter((x) => x.main).map((x) => x.state);
core.prefs.fav('risk'); core.prefs.pin({ type: 'metric', id: 'nq.range' }); core.prefs.note('risk', ' look '); core.prefs.reload();
o.prefs = [core.prefs.isFav('risk'), core.prefs.isPinned('metric', 'nq.range'), core.prefs.notes('risk')[0].text, Object.keys(phone)];
core.prefs.fav('risk'); core.prefs.pin({ type: 'metric', id: 'nq.range' }); o.off = [core.prefs.isFav('risk'), core.prefs.isPinned('metric', 'nq.range')];
phone['ren.planner.tasks'] = JSON.stringify([{ id: 1, text: 'SECRET TASK', done: true, doneAt: NOW - 36e5 }]); core.refresh();
const mine = (await core.events({ q: 'secret' }))[0]; o.mine = mine && [mine.private, mine.title];
console.log(JSON.stringify(o));
"""


def registry():
    r = json.loads(read(INTEL, "registry.json"))
    cats, hubs = {c["id"] for c in r["categories"]}, r["hubs"]
    ids = [h["id"] for h in hubs]
    check("a. 84 hubs or more (every new data hub adds a row), each once, the brief's 70 numbered 1 to 70", len(ids) == len(set(ids)) >= 84 and set(range(1, 71)) <= {h["n"] for h in hubs}, len(ids))
    check("a. every hub has a category, a name, one plain line and an honest state", all(h["cat"] in cats and h["name"] and h["line"] and h["state"] in ("live", "partial", "needs", "planned") for h in hubs))
    check("a. a hub that waits says for what", not [h["id"] for h in hubs if h["state"] in ("needs", "partial") and not h.get("needs")], [h["id"] for h in hubs if h["state"] == "needs" and not h.get("needs")])
    check("a. links go to hubs that exist", not [(h["id"], x) for h in hubs for x in h["links"] if x not in ids])
    gone = [h["href"] for h in hubs if h.get("href") and not os.path.exists(os.path.join(WEB, h["href"]))]
    check("a. pages and pictures exist (the Observatory and Deep Field land with their own lanes)", set(gone) <= {"renaissance/observatory.html", "deepfield/"} and not [h["img"] for h in hubs if h.get("img") and not os.path.isfile(os.path.join(WEB, h["img"]))], gone)
    return r


def built():
    import intel_build as IB
    e, s = json.loads(read(INTEL, "events.json")), json.loads(read(INTEL, "sources.json"))
    ev, days = e["events"], [d[0] for d in e["days"]]
    check("b. events: newest first, each id once, dated, with a source", len(ev) > 500 and [x[1] for x in ev] == sorted((x[1] for x in ev), reverse=True) and len({x[0] for x in ev}) == len(ev)
          and all(re.match(r"\d{4}-\d\d-\d\d(T\d\d:\d\dZ)?$", x[1]) and x[5] and 0 <= x[6] < len(e["src"]) for x in ev))
    check("b. a day is counted once and the total is their sum", days == sorted(set(days)) and e["total"] == sum(d[1] for d in e["days"]))
    text = json.dumps([e, s])
    check("b. no hidden bot, address, e-mail, key or phone number in the public files", not re.search(r"blitz|scalp|[\w.]+@[\w-]+\.\w+|sk-[A-Za-z0-9]{8}|ghp_|\b\d{3}[-.]\d{3}[-.]\d{4}\b", text, re.I), re.findall(r"[\w.]+@[\w-]+\.\w+|\b\d{3}[-.]\d{3}[-.]\d{4}\b", text)[:3])
    check("b. sources: 150+ files, each with a path, a name and an area", len(s["sources"]) > 150 and all(x["path"] and x["name"] and x["area"] for x in s["sources"]))
    check("b. the builder cleans marks and long lines", IB.clean("**A** `b`  c") == "A b c" and len(IB.clean("word " * 90)) <= 151)


def core():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.mjs")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(NODE)
        r = subprocess.run(["node", p, "file://" + os.path.join(INTEL, "core.js") + "?v=1", WEB], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        check("c. core.js runs in node", False, r.stderr[-400:])
        return
    o = json.loads(r.stdout)
    M = o["metrics"]
    check("c. 45+ numbers, each with a kind, a source and how it is worked out", len(M) >= 45 and not [m["id"] for m in M if m["kind"] not in ("live", "recorded", "tested", "simulated", "estimate", "yours") or not m["src"] or not m["how"]], [m["id"] for m in M if not m["src"] or not m["how"]])
    check("c. every number a hub names is defined", o["undef"] == [], o["undef"][:5])
    check("c. a number that is not there says what it needs, one that is there has words", not [m["id"] for m in M if (m["value"] is None) != bool(m["need"]) or (m["value"] is not None and not m["text"])])
    check("c. an empty phone: every private number is empty, never 0", not [m["id"] for m in M if m["priv"] and m["value"] is not None], [m["id"] for m in M if m["priv"] and m["value"] is not None])
    check("c. at least 30 public numbers are really there and dated", sum(1 for m in M if m["value"] is not None and m["at"]) >= 30 and not sum(m["bad"] for m in M))
    check("c. an unknown number is not invented", o["none"]["value"] is None and o["none"]["need"])
    check("c. ranges: 7 days and the 7 before; yesterday", [o["r7"][k] for k in ("from", "to", "days")] == ["2026-12-19", "2026-12-25", 7] and o["r7"]["prev"] == {"from": "2026-12-12", "to": "2026-12-18"} and o["y"]["from"] == "2026-12-24", o["r7"])
    check("c. compare: 20 against 10 is +100%; no history before = no comparison", o["cmp"]["now"] == 20 and o["cmp"]["was"] == 10 and o["cmp"]["pct"] == 100 and o["nocmp"] is None, o["cmp"])
    check("c. times: ET in winter and summer, UTC, nonsense", o["iso"] == ["2026-12-25T02:44:00.000Z", "2026-07-01T13:30:00.000Z", "2026-12-25T01:57:00.000Z", ""], o["iso"])
    check("c. search finds the hub first, and nothing for nonsense", o["find"][0] == ["hub", "risk"] and o["nofind"] == [], o["find"])
    check("c. events newest first, what is ahead only when asked; sources carry a state", o["sorted"] and not o["ahead"] and len(o["src"]) > 40 and set(o["src"]) <= {"fresh", "aging", "old", "none"})
    check("c. favorites, pins, notes: kept in intel.v1 only, and undone", o["prefs"] == [True, True, "look", ["intel.v1"]] and o["off"] == [False, False], o["prefs"])
    check("c. what this phone did shows as private", o["mine"] == [True, "Done: SECRET TASK"], o["mine"])


def page():
    html, hub = read(REN, "data.html"), read(REN, "hub.html")
    order = [html.find(x) for x in ('id="dtView"', 'id="dtNews"', 'id="lxBrief"', 'id="lxBar"', 'id="lxHall"', 'class="dt-hubs"', 'id="dtHero"', 'id="dtHold"')]
    check("d. the briefing, then the bar, then the hall", -1 not in order and order == sorted(order), order)
    js = {f: read(REN, *f.split("/")) for f in ("hub.js", "intel/core.js", "intel/metrics.js", "intel/landing.js")}
    check("d. text only, never markup from data; no outside host; no fetch but the site's own files", not [f for f, t in js.items() if re.search(r"innerHTML|insertAdjacentHTML|outerHTML|document\.write|eval\(|XMLHttpRequest|sendBeacon", t) or re.search(r"https?://(?!www\.w3\.org)[\w.-]+\.\w", t)])
    check("d. private stores are read, never written", not [f for f, t in js.items() for k in re.findall(r"localStorage\.setItem\(([^,]+),", t) if k.strip() != "PKEY"])
    css = "".join(read(REN, "intel", f) for f in ("core.css", "hub.css", "landing.css"))
    check("d. text 13 px or larger", not [x for x in re.findall(r"font(?:-size)?:[^;}]*?\b([\d.]+)px(?:/|;| |\})", css) if float(x) < 13], [x for x in re.findall(r"font(?:-size)?:[^;}]*?\b([\d.]+)px(?:/|;| |\})", css) if float(x) < 13])
    check("d. both pages: theme first, no old nav", all('<script src="theme.js?v=22"></script>' in x and "data-ag-nonav" in x for x in (html, hub)))


def phone():
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import agora_kit as AK
    srv, origin = AK.serve()
    ready = "window.LANDING && LANDING.ready && LANDING.view"
    try:
        with AK.browser() as br:
            ctx, p, errs, _s, off = AK.page(br, origin, w=402, h=874)
            url = origin + "/renaissance/data.html?intro=0"
            p.goto(url)
            p.wait_for_function(ready, timeout=60000)
            check("e. nine rooms, 84 hubs, a briefing with 3 or more answers", p.evaluate("(async () => [document.querySelectorAll('.lx-cat').length, LANDING.hubs === (await (await fetch('intel/registry.json')).json()).hubs.length && LANDING.hubs >= 84, LANDING.brief >= 3, LANDING.err])()") == [9, True, True, ""], p.evaluate("LANDING"))
            check("e. every hub has a way in", p.evaluate("(async () => { const r = await (await fetch('intel/registry.json')).json(), l = new Set([...document.querySelectorAll('main a')].map((a) => a.href)); return r.hubs.filter((h) => !l.has(new URL(h.href ? '../' + h.href : 'hub.html?id=' + h.id, location.href).href)).map((h) => h.id); })()") == [])
            p.click("#cat-trading .lx-head")
            check("e. a room is one line until he opens it (d-wall 12-26), then it says its numbers", p.evaluate("document.querySelector('#cat-trading .lx-body').getClientRects().length") == 1 and p.wait_for_selector("#cat-trading .lx-lead") is not None)
            p.click("#cat-trading .lx-head")
            check("e. a room folds", p.evaluate("document.querySelector('#cat-trading .lx-body').getClientRects().length") == 0)
            bad = []
            for v in ("mine", "executive", "compact", "activity", "map", "arrange", "gallery"):
                p.click(f'[data-v="{v}"]')
                p.wait_for_function(f"LANDING.view === '{v}'", timeout=20000)
                t = [x for x in AK.taps(p) if "SVGAnimated" not in str(x)]   # the map: the whole picture takes the tap, the nearest light answers
                if t or not AK.no_sideways(p) or p.evaluate("LANDING.err"):
                    bad.append([v, t[:4] if t else "", p.evaluate("LANDING.err")])
            check("e. all seven views draw, fit and have 44 px taps", not bad, bad)
            p.click('[data-v="map"]')
            p.wait_for_function("LANDING.view === 'map'")
            b = p.locator('[data-hub="risk"] circle').last.bounding_box()
            p.mouse.click(b["x"] + b["width"] / 2 + 5, b["y"] + b["height"] / 2)
            p.wait_for_function("/Risk/.test(document.querySelector('.lx-map-a').textContent)", timeout=5000)
            check("e. the map: a tap beside a light picks it", True)
            p.click('[data-v="arrange"]')
            p.wait_for_function("LANDING.view === 'arrange'")
            p.click('[aria-label="Favorite: Risk"]')
            p.click('[aria-label="Move JARVIS up"]')
            p.click('[data-v="mine"]')
            p.wait_for_function("LANDING.view === 'mine'")
            p.click("text=+ Changes to Olympus")
            check("e. a pinned number shows on his page", p.locator('.lx-pin [data-metric="olympus.changes"]').count() == 1)
            p.reload()
            p.wait_for_function(ready, timeout=60000)
            check("e. after a reload: the view, the order, the fold and the favorite are still his", p.evaluate("[LANDING.view, (document.querySelector('#cat-jarvis').compareDocumentPosition(document.querySelector('#cat-olympus')) & 4) ? 'jarvis first' : '', document.querySelector('#cat-trading').hasAttribute('data-shut'), document.querySelector('.lx-fav').textContent]") == ["mine", "jarvis first", True, "Risk"])
            p.fill("#lxQ", "leads")
            p.wait_for_selector("#lxFound .ix-row")
            check("e. search opens the hub", "id=lead-intelligence" in p.locator("#lxFound").inner_html())
            check("e. 0 errors, nothing off the site", not errs and not off, errs[:3] + off[:3])
            p.goto(origin + "/renaissance/hub.html?id=risk&range=90d")   # a hub with date buttons (nq-market has none, on purpose)
            p.wait_for_function("window.HUBPAGE && HUBPAGE.ready", timeout=30000)
            check("e. the shell: name, range from the link, fits, 44 px taps", p.inner_text("#hbName") == "Risk" and p.locator('.ix-chip[data-k="90d"][aria-pressed="true"]').count() == 1 and AK.no_sideways(p) and not AK.taps(p), AK.taps(p))
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    registry(), built(), core(), page()
    if "--browser" in sys.argv:
        phone()
    print(f"{len(BAD)} failed" if BAD else "all ok")
    sys.exit(1 if BAD else 0)
