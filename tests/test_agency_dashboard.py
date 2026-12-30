"""The Agency tab on REAL data (night-1217-agency, owner: "dashboard changes ... and then get the data"; "not too techy or too dark ...
very easily read and accessible"): renaissance/agency-all.html + agencybot.js / agencybotcore.js / agencybot.css read agency_bot.json, the
PUBLIC file the nightly agency bot writes (agency/bot.py). No sample numbers, nothing private, Approve / Skip stay on the device.

    python -X utf8 -m tests.test_agency_dashboard            (about 1 minute; no network)
    python -X utf8 -m tests.test_agency_dashboard --static   (parts a and b only)

a. static: the sample chart / donut / Fort Collins numbers are gone; the page loads agencybot.css / agencybot.js (module) with ?v=; text
   only (no innerHTML), one fetch (./agency_bot.json), storage in try / catch, the core has no DOM / network / storage; the AI box, the
   bot light, the tab bar and the agency name stay; agencybot.css has no motion and no text under 12 px
b. node: agencybotcore.js builds the model from a fixture (stage totals, bars, https-only links, junk rows dropped, stale after 36 h,
   the first unfinished step is 'now') and keeps the local decisions (approve / skip / undo, counts, the export the bot imports)
c. Chromium 390x844 and 1280x900 on the real agency_bot.json: the numbers match the file, 0 page errors, 0 animations, no sideways scroll,
   every tap target >= 44 px, no visible text under 12 px, Approve survives a reload, Undo, Export downloads the right JSON; a missing,
   a broken and a 3-day-old file: the honest empty / stale states, never a number
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
DATA = os.path.join(REN, "agency_bot.json")
check = AK.check


def money(v):
    return "$" + format(int(round(v)), ",")


def static():
    html = AK.read(os.path.join(REN, "agency-all.html"))
    js = AK.read(os.path.join(REN, "agencybot.js"))
    core = AK.read(os.path.join(REN, "agencybotcore.js"))
    css = AK.read(os.path.join(REN, "agencybot.css"))
    body = re.sub(r"<script.*?</script>", "", html, flags=re.S)
    check("a. no sample numbers or sample charts left (Fort Collins list, $30,000, the donut, the hard-coded columns)",
          not re.search(r"Fort Collins|sample list|20 sample|\$30,000|\$48,960|\$1,580|pipe-chart|id=\"donut\"|m-donut|COLS = \[|Prospects by type", html), "")
    check("a. the page loads agencybot.css?v= and agencybot.js?v= (a module) and keeps base.css + modern.css",
          re.search(r'href="agencybot\.css\?v=\d+"', html) and re.search(r'<script type="module" src="agencybot\.js\?v=\d+"></script>', html)
          and 'href="base.css"' in html and 'href="modern.css"' in html)
    check("a. the AI box still asks JARVIS: a form to more.html (method get), input #ask name q, the two chips",
          'action="more.html" method="get"' in html and 'id="ask" name="q"' in html and html.count('class="m-chip"') == 2 and "Who should I write to first?" in html)
    check("a. the bot light (one 44 px placeholder + botlight.js), names.js, the agency name in one place (data-agency + [data-agency-name])",
          html.count("<div data-botlight") == 1 and 'style="min-height:44px"' in html and html.count('<script src="botlight.js?v=') == 1
          and '<script src="names.js"></script>' in html and 'data-agency="Your agency"' in html and "data-agency-name" in html)
    nav = html[html.index('<nav class="tabbar"'):html.index("</nav>", html.index('<nav class="tabbar"'))]
    check("a. the tab bar: 6 tabs, Agency current", re.findall(r'<li><a href="([^"]+)"', nav) == ["home.html", "trading.html", "planner.html", "agency.html", "more.html", "data.html"]
          and '<a href="agency.html" aria-current="page">' in nav)
    check("a. calm: no rise-in cards, no orb, no fake controls (bell with '1 new', search box, avatar)",
          " rise" not in body and "m-orb" not in html and "m-bell" not in html and "m-search" not in html and "m-avatar" not in html)
    check("a. agencybot.js is text only (no innerHTML / outerHTML / insertAdjacentHTML / document.write) and fetches only ./agency_bot.json",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js) and re.findall(r"fetch\(([^,)]+)", js) == ["'./agency_bot.json'"]
          and not re.search(r"https?://", js) and "XMLHttpRequest" not in js and "sendBeacon" not in js)
    check("a. the device-only decisions: localStorage read and write inside try / catch, key agency.bot.v1, the core imported with ?v=",
          "try { return C.parseStore(localStorage.getItem(C.STORE_KEY)); }" in js and "try { localStorage.setItem(C.STORE_KEY" in js
          and "STORE_KEY = 'agency.bot.v1'" in core and re.search(r"from './agencybotcore\.js\?v=\d+'", js))
    check("a. agencybotcore.js is pure: no DOM, network, storage or timers",
          not re.search(r"\bdocument\.|\bwindow\.|fetch\(|localStorage|sessionStorage|XMLHttpRequest|setTimeout|https?://", core))
    sizes = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)px", css)] + [float(x) for x in re.findall(r"font:\s*\d{3}\s+([\d.]+)px", css)]
    check("a. agencybot.css: no motion (no @keyframes / animation / transition) and no text under 12 px",
          "@keyframes" not in css and not re.search(r"\banimation\s*:|\btransition\s*:", css) and sizes and min(sizes) >= 12, sorted(set(sizes)))


HARNESS = r"""
import(process.argv[2]).then((C) => {
  const now = new Date('2026-12-17T12:00:00Z'), o = {};
  const doc = { v: 1, kind: 'agency-bot', made: '2026-12-17T08:00:00Z', day: '2026-12-17', area: { label: 'Frederick, MD area', about: 'x' },
    sources: [{ id: 'towns', label: 'OSM', rows: 10, as_of: '2026-11-21' }, 'junk', { label: '' }],
    pool: { found: 100, businesses: 80, duplicates: 20, excluded: { chain: 3, 'do not contact': 0 }, eligible: 77, site: { none: 50, down: 2, weak: 5, dated: 1, ok: 10, unknown: 9 },
            checked_tonight: { tried: 6, up: 4, down: 1, unclear: 1 } },
    pipeline: { stages: [{ id: 'new', n: 2, usd: 4896 }, { id: 'drafted', n: 4, usd: 9792 }, { id: 'won', n: 1, usd: 2448 }, { id: 'bogus', n: 9 }, { id: 'drafted', n: 99 }, 'x'],
                open: 6, waiting: 4, if_all_sign: { setup: 9000, monthly: 474, first_year: 14688 }, forecast_first_year: 391.6, forecast_note: 'a forecast, not money' },
    money: { collected: 0, mrr: 0, clients: 0, this_month: 0, source: 'no payments recorded yet' }, goal_month: 5000,
    top: [{ id: 'osm-w1', name: 'Roof Co', town: 'Frederick', trade: 'roofing', site: 'none', website: '', score: 150, why: ['No website', 5, ''], package: 'Starter site', setup: 1500, monthly: 79, stage: 'drafted', channel: 'call', next: 'Read the draft.' },
          { id: 'osm-w2', name: 'Slow Site', town: 'Urbana', trade: 'HVAC', site: 'weak', website: 'https://www.slow-site.com/home', score: 120, why: [], package: 'Starter site', setup: 1500, monthly: 79, stage: 'pool', channel: 'email' },
          { id: 'osm-w3', name: 'Plain Http', site: 'down', website: 'http://plain-http.com', score: 110, stage: 'weird', channel: 'fax' },
          { id: 'osm-w1', name: 'Duplicate', score: 1 }, { id: '<b>bad</b>', name: 'Bad id' }, { id: 'ok-1', name: '' }, null, 7],
    queue: [{ id: 'osm-w1', name: 'Roof Co', town: 'Frederick', trade: 'roofing', site: 'none', score: 150, stage: 'drafted', channel: 'call', made: '2026-12-17', ready: false, package: 'Starter site', next: 'Read the draft.' },
            { id: 'ovt-2', name: 'Plumb Co', stage: 'approved', made: 'yesterday', ready: true, why: ['Site down', '', 'Good trade', 'x', 'y'], website: 'https://plumb.example.com/' }],
    offers: [{ id: 'starter', name: 'Starter site', setup: 1500, monthly: 79, min_months: 0, from: false, pitch: 'p', best_for: 'b' }, { id: 'x', name: 'No price' }],
    first_dollar: [{ id: 'a', text: 'Settings', done: true }, { id: 'b', text: 'Approve' }, { id: 'c', text: 'Send' }, { text: '' }],
    sender_ready: false, never: 'never sends', private_sheet: 'data/agency_bot/today.html (on the machine that ran the bot)', credit: 'OSM' };
  const m = C.buildModel(doc, now);
  o.model = { ok: m.ok, status: m.status, stages: m.stages.map((s) => s.id + ':' + s.n + ':' + s.usd), pct: m.main.map((s) => s.pct), open: m.pipeline.open,
    fy: m.pipeline.firstYear, fc: m.pipeline.forecast, top: m.top.map((t) => t.id), why: m.top[0].why, href: m.top.map((t) => t.href), dom: m.top.map((t) => t.domain),
    stage3: m.top[2].stage + '|' + m.top[2].stageWord + '|' + m.top[2].channel, site: m.top.map((t) => t.siteWord), queue: m.queue.map((q) => q.id + ':' + q.made + ':' + q.ready), qwhy: m.queue.map((q) => q.why), qweb: m.queue.map((q) => q.href + '|' + q.domain),
    offers: m.offers.map((x) => x.name), steps: m.steps.map((s) => s.id + (s.done ? '+' : '') + (s.now ? '*' : '')), done: m.stepsDone, sources: m.sources.length,
    excluded: m.pool.excluded, sites: m.pool.site.map((s) => s.n), skipped: m.skipped, dnc: m.dnc, age: m.ageText };
  o.stale = C.buildModel({ ...doc, made: '2026-12-14T08:00:00Z' }, now).status;
  o.bad = [C.buildModel(null, now).ok, C.buildModel('x', now).ok, C.buildModel({}, now).ok, C.buildModel({ kind: 'agency-bot' }, now).ok, C.buildModel({ kind: 'other', pipeline: { stages: [] } }, now).ok];
  o.emptyWhy = C.buildModel(null, now).why;
  o.money = [C.money(1500), C.money(48960.4), C.money(null), C.money('x'), C.money(-5), C.money('1,234')];
  let st = C.parseStore('{"v":1,"decisions":{"osm-w1":{"s":"approve","t":"t1"},"<x>":{"s":"approve"},"ovt-2":{"s":"send"},"ok-2":"skip"}}');
  o.parsed = Object.keys(st.decisions);
  st = C.decide(st, 'ovt-2', 'skip', 't2');
  st = C.decide(st, 'osm-w9', 'approve', 't3');
  st = C.decide(st, 'osm-w1', 'delete', 't4');
  o.decided = st.decisions;
  o.counts = C.decisionCounts(st, m.queue);
  st = C.undo(st, 'osm-w9');
  o.afterUndo = Object.keys(st.decisions);
  o.export = C.exportDoc(st, now);
  o.name = [C.exportName('2026-12-17', now), C.exportName('nope', now)];
  o.junkStore = [C.parseStore(null), C.parseStore('{'), C.parseStore(7)].map((x) => Object.keys(x.decisions).length);
  console.log(JSON.stringify(o));
});
"""


def node_part():
    exe = shutil.which("node")
    if not exe:
        print("[SKIP] node is not installed: the page model checks were skipped")
        return
    tmp = tempfile.mkdtemp(prefix="agencybot-")
    try:
        shutil.copy(os.path.join(REN, "agencybotcore.js"), os.path.join(tmp, "agencybotcore.mjs"))
        with open(os.path.join(tmp, "h.cjs"), "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, os.path.join(tmp, "h.cjs"), os.path.join(tmp, "agencybotcore.mjs")], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node: the harness ran", False, r.stderr[-800:])
        return
    o = json.loads(r.stdout)
    m = o["model"]
    check("b. node: stages in pipeline order, the first copy of a stage wins, junk stages dropped, missing ones are 0",
          m["stages"] == ["new:2:4896", "drafted:4:9792", "approved:0:0", "sent:0:0", "replied:0:0", "call:0:0", "won:1:2448", "lost:0:0", "skipped:0:0", "dnc:0:0"], m["stages"])
    check("b. node: the bars are relative to the biggest stage (a zero stage has no bar)", m["pct"] == [50, 100, 0, 0, 0, 0, 25, 0], m["pct"])
    check("b. node: totals as given (never recomputed or invented): 6 open, $14,688 first year, forecast 391.6",
          m["open"] == 6 and m["fy"] == 14688 and m["fc"] == 391.6 and m["ok"] and m["status"] == "ok", m)
    check("b. node: top leads: duplicates, bad ids and nameless rows dropped; the why list cleaned",
          m["top"] == ["osm-w1", "osm-w2", "osm-w3"] and m["why"] == ["No website", "5"], (m["top"], m["why"]))
    check("b. node: only an https website becomes a link; the domain is shown without www", m["href"] == ["", "https://www.slow-site.com/home", ""]
          and m["dom"] == ["", "slow-site.com", "plain-http.com"], (m["href"], m["dom"]))
    check("b. node: unknown stage / channel words are made safe; site words in plain English",
          m["stage3"] == "pool|Not in the pipeline yet|none" and m["site"] == ["No website", "Weak site", "Site down"], (m["stage3"], m["site"]))
    check("b. node: the queue keeps a valid day only; 'ready' only when true; up to 3 reasons and an https website per draft",
          m["queue"] == ["osm-w1:2026-12-17:false", "ovt-2::true"] and m["qwhy"] == [[], ["Site down", "Good trade", "x"]]
          and m["qweb"] == ["|", "https://plumb.example.com/|plumb.example.com"], (m["queue"], m["qwhy"], m["qweb"]))
    check("b. node: offers without a price are dropped; steps without text dropped; the first unfinished step is 'now'",
          m["offers"] == ["Starter site"] and m["steps"] == ["a+", "b*", "c"] and m["done"] == 1 and m["sources"] == 1, (m["offers"], m["steps"]))
    check("b. node: pool numbers: excluded reasons with 0 are hidden, site counts in order",
          m["excluded"] == [{"why": "chain", "n": 3}] and m["sites"] == [50, 2, 5, 1, 10, 9] and m["skipped"] == 0 and m["dnc"] == 0, (m["excluded"], m["sites"]))
    check("b. node: older than 36 hours = stale; anything that is not the bot's file = the empty state (never a number)",
          o["stale"] == "stale" and o["bad"] == [False] * 5 and "has not published" in o["emptyWhy"], (o["stale"], o["bad"]))
    check("b. node: money words", o["money"] == ["$1,500", "$48,960", "\u2014", "\u2014", "-$5", "$1,234"], o["money"])
    check("b. node: stored decisions are junk-safe (bad ids / words dropped); decide / undo; counts only for drafts in the queue",
          o["parsed"] == ["osm-w1"] and o["decided"] == {"osm-w1": {"s": "approve", "t": "t1"}, "ovt-2": {"s": "skip", "t": "t2"}, "osm-w9": {"s": "approve", "t": "t3"}}
          and o["counts"] == {"approve": 1, "skip": 1, "open": 0} and o["afterUndo"] == ["osm-w1", "ovt-2"] and o["junkStore"] == [0, 0, 0], o)
    ex = o["export"]
    check("b. node: the export is what `python -m agency.bot import` reads (kind agency-bot-decisions, v 1, decisions {id: {s, t}})",
          ex["kind"] == "agency-bot-decisions" and ex["v"] == 1 and ex["made"] == "2026-12-17T12:00:00.000Z" and ex["decisions"] == {"osm-w1": {"s": "approve", "t": "t1"}, "ovt-2": {"s": "skip", "t": "t2"}}
          and o["name"] == ["agency-decisions-2026-12-17.json", "agency-decisions-2026-12-17.json"], ex)


SMALL_TEXT = """() => { const bad = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode; if (!n.textContent.trim()) continue; const e = n.parentElement; if (!e || e.closest('.sr-only, noscript')) continue;
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') continue; const r = e.getBoundingClientRect(); if (!r.width || !r.height) continue;
    if (parseFloat(cs.fontSize) < 12) bad.push((e.id || e.className || e.tagName) + ' ' + cs.fontSize); }
  return bad; }"""
CONTRAST = r"""() => { const bad = [];
  const parse = (c) => { const m = /rgba?\(([^)]+)\)/.exec(c || ''); if (!m) return null; const p = m[1].split(',').map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const lum = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
  const bgOf = (e) => { for (let x = e; x; x = x.parentElement) { const c = parse(getComputedStyle(x).backgroundColor); if (c && c.a > 0.5) return c; } return { r: 246, g: 247, b: 251, a: 1 }; };
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode; if (!n.textContent.trim()) continue; const e = n.parentElement;
    if (!e || e.closest('.sr-only, noscript, button:disabled')) continue; const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !e.getBoundingClientRect().width) continue;
    const fg = parse(cs.color), bg = bgOf(e); if (!fg) continue;
    const a = lum(fg), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const size = parseFloat(cs.fontSize), large = size >= 24 || (size >= 18.6 && Number(cs.fontWeight) >= 700);
    if (ratio < (large ? 3 : 4.5)) bad.push((e.id || e.className || e.tagName) + ' ' + ratio.toFixed(2) + ' "' + n.textContent.trim().slice(0, 24) + '"'); }
  return bad; }"""
ANIMS = "document.getAnimations().filter((a) => { const t = a.effect && a.effect.target; return !(t && t.closest && t.closest('.tabbar')); }).length"


def _open(p, origin):
    p.goto(f"{origin}/renaissance/agency-all.html", wait_until="load")
    p.wait_for_function("window.AGENCYBOT && window.AGENCYBOT.ready()", timeout=30000)
    p.wait_for_timeout(300)


TOP = "(document.querySelector('#ab-cards .ab-card:not([inert]):not(.end)') || { getAttribute: () => null }).getAttribute('data-id')"
STORE = "JSON.parse(localStorage.getItem('agency.bot.v1') || '{\"decisions\":{}}').decisions"
LIT = """(() => { const c = document.querySelector('#ab-view canvas'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0;
  for (let i = 3; i < d.length; i += 64) if (d[i] > 8) n++; return n; })()"""      # painted light on the hero's canvas
READY = "[...document.querySelectorAll('#ab-ready li')].map((e) => e.classList.contains('done'))"


def _drag(p, dx, dy=0, steps=8):
    b = p.evaluate("(() => { document.getElementById('ab-cards').scrollIntoView({ block: 'center' }); const r = document.getElementById('ab-cards').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    p.mouse.move(*b)
    p.mouse.down()
    for i in range(1, steps + 1):
        p.mouse.move(b[0] + dx * i / steps, b[1] + dy * i / steps)
        p.wait_for_timeout(16)
    p.mouse.up()
    p.wait_for_timeout(500)


def deck(p, origin, q):
    """the swipe deck (home wave 12-25): one shop at a time, saved in the same format, undo, the ready list, the finished state"""
    ids = [x["id"] for x in q]
    check("d. the deck starts on the first draft, Undo off, 0 of 4 ready", p.evaluate(TOP) == ids[0] and p.evaluate("document.getElementById('deck-undo').disabled")
          and p.evaluate(READY) == [False] * 4 and p.evaluate(f"Object.keys({STORE}).length") == 0)
    up = "({ ready: document.getElementById('ab-ready-sec').offsetParent !== null, hint: document.getElementById('deck-hint').offsetParent !== null })"
    check("d. before the first choice: how to swipe is said, Ready to send waits for a yes", p.evaluate(up) == {"ready": False, "hint": True}, p.evaluate(up))
    dark = p.evaluate(LIT)
    _drag(p, 24)
    a = p.evaluate(f"Object.keys({STORE}).length")
    _drag(p, 20, 150)
    check("d. a small nudge or a scroll decides nothing", a == 0 and p.evaluate(f"Object.keys({STORE}).length") == 0 and p.evaluate(TOP) == ids[0])
    _drag(p, 170)
    d1 = p.evaluate(STORE)
    _drag(p, -170)
    d2 = p.evaluate(STORE)
    check("d. right = approve, left = skip, one shop at a time, in the bot's import shape ({id: {s, t}})",
          d1.get(ids[0], {}).get("s") == "approve" and len(d1) == 1 and d2.get(ids[1], {}).get("s") == "skip" and len(d2) == 2 and re.match(r"\d{4}-\d\d-\d\dT", d2[ids[1]]["t"])
          and p.evaluate(TOP) == ids[2], (d1, d2))
    check("d. after the first yes: Ready to send is there, the swipe hint is gone", p.evaluate(up) == {"ready": True, "hint": False}, p.evaluate(up))
    if q[0].get("channel") == "call":
        row = f"#ab-calls li[data-id='{ids[0]}']"
        a = p.evaluate(f"(() => {{ const a = document.querySelector(\"{row} a\"); return [a.href, a.target, a.rel, document.getElementById('calls-n').textContent, document.querySelectorAll('#ab-calls li').length]; }})()")
        check("d. an approved phone lead lands in To call: Find number searches its public name and town, no number is in the page",
              a[0].startswith("https://www.google.com/search?q=") and q[0]["name"].split()[0] in a[0] and a[1:] == ["_blank", "noopener noreferrer", "0 of 1 called", 1]
              and not re.search(r"tel:|\(\d{3}\) ?\d{3}-\d{4}", p.content()), a)
        p.click(f"{row} button[data-res=yes]")
        c1 = p.evaluate("[localStorage.getItem('agency.bot.calls'), document.getElementById('calls-n').textContent, (document.querySelector('.ab-call-next') || {}).textContent]")
        check("d. the call's result stays on this phone in its own key; a yes says what comes next; the bot's file is unchanged",
              json.loads(c1[0]) == {ids[0]: "yes"} and c1[1] == "1 of 1 called" and "deposit" in (c1[2] or "") and p.evaluate(STORE) == d2, c1)
        p.click(f"{row} button[data-res=yes]")
        check("d. a second tap takes the result back", p.evaluate("localStorage.getItem('agency.bot.calls')") == "{}")
    p.wait_for_timeout(900)
    lit = p.evaluate(LIT)
    check("d. no choice = no window lit; every choice lights the street up more", dark == 0 and lit > 0, (dark, lit))
    check("d. the hero counts along", p.evaluate("document.getElementById('ab-line').textContent") == f"{len(ids) - 2} shops to decide" and p.evaluate(READY)[0] is True,
          p.evaluate("document.getElementById('ab-line').textContent"))
    p.click("#deck-undo")
    p.wait_for_timeout(500)
    check("d. Undo brings the last shop back on top", p.evaluate(TOP) == ids[1] and list(p.evaluate(STORE)) == [ids[0]])
    for _ in ids[1:]:
        p.click("#deck-skip")
        p.wait_for_timeout(340)
    e = p.evaluate("({ line: document.getElementById('ab-line').textContent, exp: document.getElementById('deck-export').offsetParent !== null, skip: document.getElementById('deck-skip').offsetParent !== null })")
    check("d. after the last one: every window lit, Export is the one button", p.evaluate(f"Object.keys({STORE}).length") == len(ids) and e == {"line": "Every window is lit", "exp": True, "skip": False}, e)
    with p.expect_download():
        p.click("#deck-export")
    p.wait_for_timeout(100)
    check("d. exporting ticks its line in Ready to send; sending and the start stay his", p.evaluate(READY) == [True, True, False, False], p.evaluate(READY))
    p.evaluate("localStorage.removeItem('agency.bot.v1'); localStorage.removeItem('agency.bot.exported'); localStorage.removeItem('agency.bot.calls')")
    _open(p, origin)


def browser():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("[SKIP] playwright is not installed: part c skipped")
        return
    doc = json.load(open(DATA, encoding="utf-8"))
    pipe = doc["pipeline"]
    q = doc.get("queue") or []
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for w, hgt in ((390, 844), (1280, 900)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=hgt)
                _open(p, origin)
                d = p.evaluate("""() => ({ status: document.getElementById('ab-status-main').textContent, pipe: document.getElementById('k-pipe').textContent,
                  collected: document.getElementById('k-collected').textContent, stages: document.querySelectorAll('#ab-stages li').length,
                  queue: document.querySelectorAll('#ab-queue > li').length, top: document.querySelectorAll('#ab-top > li').length,
                  offers: document.querySelectorAll('#ab-offers .m-offer').length, steps: document.querySelectorAll('#ab-steps li').length,
                  hidden: [...document.querySelectorAll('.ab-data')].filter((e) => e.hidden).length, bg: getComputedStyle(document.body).backgroundColor,
                  font: getComputedStyle(document.querySelector('h1')).fontFamily })""")
                check(f"c. {w}px: the real file's numbers (pipeline {money(pipe['if_all_sign']['first_year'])}, collected {money(doc['money']['collected'])}, 8 stages, "
                      f"{min(5, len(q))} of {len(q)} drafts shown, {len(doc['offers'])} offers, {len(doc['first_dollar'])} steps), the last-run line",
                      d["pipe"] == money(pipe["if_all_sign"]["first_year"]) and d["collected"] == money(doc["money"]["collected"]) and d["stages"] == 8
                      and d["queue"] == min(3, len(q)) and d["top"] == min(3, len(doc["top"])) and d["offers"] == len(doc["offers"]) and d["steps"] == len(doc["first_dollar"])
                      and d["hidden"] == 0 and (d["status"].startswith("Updated") or d["status"].startswith("Last run")), d)
                check(f"c. {w}px: the home-screen kit's dark page (black by default since 12-25, no serif)", d["bg"] == "rgb(0, 0, 0)" and "Inter" in d["font"] and "serif," not in d["font"].replace("sans-serif", ""), d)
                p.evaluate("document.querySelectorAll('details').forEach((x) => { x.open = true; })")      # the folded parts too
                p.wait_for_timeout(600)                     # the folds' own 0.2 s arrows have settled: nothing may loop
                n = p.evaluate(ANIMS)
                taps, small, low = AK.taps(p), p.evaluate(SMALL_TEXT), p.evaluate(CONTRAST)
                check(f"c. {w}px: 0 page errors, 0 running animations, no sideways scroll, every tap target >= 44 px, no visible text under 12 px",
                      not errs and n == 0 and AK.no_sideways(p) and not taps and not small, (errs[:2], n, taps[:5], small[:5]))
                check(f"c. {w}px: every visible text passes WCAG AA contrast (4.5:1, large text 3:1) on its background", not low, low[:6])
                own = [u for u in seen if "/renaissance/" in u and u.split("?")[0].endswith(".json")]
                check(f"c. {w}px: the page's own data request is agency_bot.json only (once); nothing private asked for",
                      sum(1 for u in own if u.split("?")[0].endswith("/agency_bot.json")) == 1 and not [u for u in own if not u.split("?")[0].endswith(("/agency_bot.json", "/manifest.webmanifest"))]
                      and not any(re.search(r"today\.html|drafts\.json|state\.json|my_", u) for u in seen), own)
                if w == 390 and q:
                    deck(p, origin, q)
                    p.evaluate("document.querySelectorAll('details').forEach((x) => { x.open = true; })")
                    first = q[0]["id"]
                    if len(q) > 5:
                        p.click("#queue-more")
                        check("c. 'Show all' opens every draft, 'Show fewer' closes", p.evaluate("document.querySelectorAll('#ab-queue > li').length") == len(q)
                              and p.evaluate("document.getElementById('queue-more').getAttribute('aria-expanded')") == "true")
                        p.click("#queue-more")
                    p.click(f"#ab-queue li[data-id='{first}'] button[data-act=approve]")
                    p.wait_for_timeout(150)
                    store = json.loads(p.evaluate("localStorage.getItem('agency.bot.v1')") or "{}")
                    _open(p, origin)
                    p.evaluate("document.querySelectorAll('details').forEach((x) => { x.open = true; })")
                    row = p.evaluate(f"(() => {{ const r = document.querySelector(\"#ab-queue li[data-id='{first}']\"); return r && {{ cls: r.className, done: (r.querySelector('.ab-done') || {{}}).textContent }}; }})()")
                    check("c. Approve is saved on the device and still shown after a reload (the row says Approved, with Undo)",
                          store.get("decisions", {}).get(first, {}).get("s") == "approve" and row and "decided" in row["cls"] and row["done"] == "Approved", (store, row))
                    with p.expect_download() as dl:
                        p.click("#ab-export")
                    path = dl.value.path()
                    ex = json.load(open(path, encoding="utf-8"))
                    check("c. Export my decisions downloads agency-decisions-<day>.json in the bot's import shape",
                          dl.value.suggested_filename == f"agency-decisions-{doc['day']}.json" and ex.get("kind") == "agency-bot-decisions" and ex.get("v") == 1
                          and ex.get("decisions", {}).get(first, {}).get("s") == "approve", (dl.value.suggested_filename, ex))
                    p.click(f"#ab-queue li[data-id='{first}'] button[data-act=undo]")
                    p.wait_for_timeout(150)
                    store = json.loads(p.evaluate("localStorage.getItem('agency.bot.v1')") or "{}")
                    check("c. Undo removes the decision (Approve and Skip are back)", first not in store.get("decisions", {})
                          and p.evaluate(f"!!document.querySelector(\"#ab-queue li[data-id='{first}'] button[data-act=approve]\")"), store)
                    AK.shot(p, "agency-dashboard-390")
                ctx.close()
        stale_doc = dict(doc, made=(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        for label, body in (("missing", None), ("broken", "{ not json"), ("foreign", json.dumps({"kind": "something-else"})), ("3 days old", json.dumps(stale_doc))):
            srv2, origin2 = AK.serve({"/renaissance/agency_bot.json": body})
            try:
                with AK.browser() as br:
                    ctx, p, errs, seen, off = AK.page(br, origin2)
                    _open(p, origin2)
                    d = p.evaluate("""() => ({ main: document.getElementById('ab-status-main').textContent, cls: document.getElementById('ab-status').className,
                      shown: [...document.querySelectorAll('.ab-data')].filter((e) => !e.hidden).length, ai: !!document.querySelector('#ask-form[action="more.html"]'),
                      dollars: [...document.querySelectorAll('.m-kpi-num')].filter((e) => e.offsetParent).map((e) => e.textContent) })""")
                    if label == "3 days old":
                        check("c. a 3-day-old file: the numbers show with a visible 'Last run' warning", d["cls"] == "ab-status stale" and d["main"].startswith("Last run:") and d["shown"] > 0, d)
                    else:
                        check(f"c. a {label} file (not the bot's): 'The agency bot has not published data yet', every data section hidden (no number at all), the AI box still there, 0 errors"
                              if label == "foreign" else f"c. a {label} file: 'The agency bot has not published data yet', every data section hidden (no number at all), the AI box still there, 0 errors",
                              d["main"] == "The agency bot has not published data yet." and d["cls"] == "ab-status empty" and d["shown"] == 0 and not d["dollars"] and d["ai"] and not errs, (d, errs[:2]))
                    ctx.close()
            finally:
                srv2.shutdown()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    node_part()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
