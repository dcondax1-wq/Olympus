"""DASH v6 BRAIN lane (tools/web_public/nq/x-brain.js + x-brain.css + lab-brain.html + x-brain-demo.json; dash-brain 2026-12-03).
  a. static: ES module, textContent only (no innerHTML / eval), never its own WebGL context (getContext / WebGLRenderer: 3D only through
     NQX.gl.view), Safari-16 safe (no lookbehind / .at()), no BLITZ / account names in the demo post, OLYMPUS NIGHT CSS (no cyan / brown /
     olive), no font under 12 px, taps >= 44 px, lane js <= 120 KB
  b. model on the real 2026-11-27 post: LIT stage 4/10 lights "sweep", armed lit; ATLAS EMA armed = "waiting to confirm"; the stream has
     <= 8 rows, newest first, each with ET time + age; no balance / room in the sheet's numbers; VIX dial from brief; the window countdown
  c. no post = honest note, dark brain; junk never throws; a stale post caps the heat and says so
  d. browser 390: lab ?demo=1 draws (DEMO banner, two lobes, stream, watching), the lobe tag opens the sheet with the Accounts link,
     no sideways scroll, no console errors; without a post the page still draws (no stand-in $)
    python -X utf8 -m tests.test_dash_brain
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import http.server
import functools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:800]}"))


def read(p):
    return open(os.path.join(NQ, p), encoding="utf-8").read()


def static():
    js, css, lab, demo = read("x-brain.js"), read("x-brain.css"), read("lab-brain.html"), read("x-brain-demo.json")
    code = re.sub(r"//[^\n]*", "", js)
    check("a. ES module with mount + mini + model, registers NQX.brain", "export function mount(el, ctx)" in js and "export function mini(el, ctx)" in js and "export function model(" in js and "N.brain = { mount, mini" in js)
    check("a. design v6: x-root, design card / sechead / age / icons when present, own fallback otherwise", "'x-root'" in js and "D.card(" in js and "D.sechead(" in js and "D.age(" in js and "I.get(k" in js and "xb-own" in js)
    check("a. an estimated trade $ shows '~' (same source as Journal: board.trades)", js.count("t.est ? '~' : ''") >= 3)
    check("a. text only (no innerHTML / insertAdjacentHTML / eval)", not re.search(r"innerHTML|insertAdjacentHTML|\beval\(", code))
    check("a. never its own WebGL context (3D only through NQX.gl.view)", not re.search(r"getContext\(\s*['\"](?:experimental-)?webgl|WebGLRenderer\(", code) and "G.view(" in code)
    check("a. Safari 16 safe (no lookbehind, no .at())", not re.search(r"\(\?<[=!]|\.at\(", code))
    check("a. 3D through the shared engine: NQX.gl.view(el, setup, {poster}) -> {update, resize, dispose}; one stage kept across posts",
          "G.view(host, (ctx) =>" in code and "update(dt, t)" in code and "resize(w, h)" in code and "{ poster:" in code and "if (first)" in code)
    check("a. motion budget: still 3D view (renders only on news / a live pulse), NQX.motion.low() + 'nqx:motion' -> poster, SVGs sized before CSS (no CLS)",
          "still: true" in code and "invalidate(750)" in code and "'nqx:motion'" in code and "motionLow()" in code
          and "width: 400, height: 280" in code and "width: 120, height: 70" in code and "width: size || 18" in code)
    mini = read("x-brain-mini.js")
    mc = re.sub(r"//[^\n]*|/\*.*?\*/", "", mini, flags=re.S)
    check("a. x-brain-mini.js: <= 10 KB, classic ES5 (no arrow / let / const / template), NQX.brainMini only (never NQX.brain), text only, 2D canvas (no WebGL)",
          len(mini.encode()) <= 10 * 1024 and not re.search(r"=>|\blet\b|\bconst\b|`", mc) and "NQX.brainMini = {" in mc and "NQX.brain =" not in mc
          and not re.search(r"innerHTML|getContext\(\s*['\"](?:experimental-)?webgl", mc), len(mini.encode()))
    check("a. no text check / cross marks in the lane (design v7: icons or mint/red words)", not re.search("[\u2713\u2714\u2717\u2718]", js + css + mini))
    check("a. lane js <= 120 KB", len(js.encode()) <= 120 * 1024, len(js.encode()))
    low = demo.lower()
    check("a. demo post: labelled DEMO, no BLITZ / account names / ids", '"demo":true' in demo and "blitz" not in low and "acctc" not in low and "acctrb" not in low
          and "zlarior" not in low and "mffu" not in low)
    check("a. CSS: no cyan / brown / olive", not re.search(r"cyan|olive|brown|#0ff\b|#22d3ee", css + lab, re.I))
    small = [x for x in re.findall(r"font(?:-size)?:[^;]*?(\d+(?:\.\d+)?)px", css) if float(x) < 12]
    check("a. CSS: no font under 12 px", not small, small)
    check("a. CSS: taps >= 44 px (lobe tags, close, Accounts link)", "min-height: 44px" in css and "width: 44px; height: 44px" in css and "min-height: 48px" in css)


JS = r"""
const fs = require('fs');
import(process.argv[1]).then((B) => {
  const d = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), L = d.lite, now = L.t + 120, o = {};
  const M = B.model(L, null, d.brief, now);
  o.bots = M.bots.map((b) => ({ id: b.id, state: b.state, nowK: b.nowK, stageN: b.stageN, heat: b.heat, risk: b.risk.map((r) => r.k), trades: b.trades.length, skipped: b.skipped.length, gates: b.gates.length }));
  o.stream = M.stream.map((r) => ({ hm: r.hm, bot: r.bot, age: r.age, text: r.text }));
  o.plain = [B.plainState('LIT: done for today (STOP -1.02R, $-213); 1 trade a day', 'LIT'), B.plainState('LIT: waiting for London sweep (entries from 02:00 ET)', 'LIT')];
  const NB = JSON.parse(JSON.stringify(L)); delete NB.bx; o.setupsNoBx = B.model(NB, null, null, now).setups;
  o.dec = M.decisions.map((d) => [d.hm, d.bot, d.src, d.ok, d.verdict, d.path.length, d.failAt]);
  o.net = M.bots.map((b) => ({ n: b.net.nodes.map((x) => [x.k, x.pass, x.fail]), links: b.net.links.length, fires: b.net.fires.length, now: b.net.now }));
  o.areas = M.areas.map((a) => ({ k: a.k, state: a.state, heat: a.heat, live: a.live, n: a.thoughts.length, aged: a.thoughts.every((t) => t.age === null || t.age >= 0), why: a.thoughts.filter((t) => t.why).length, txt: a.thoughts.map((t) => t.text + ' ' + t.why).join(' | ') }));
  o.syn = M.synapses.map((x) => [x.path.join('>'), x.ok, x.text]);
  const BR = { market: d.brief.market, built_at: '2026-11-27T13:00:00Z', news: { today: [{ time: '08:30', event: 'CPI', tier: 1 }], tier1_today: true, next_tier1: { date: '2026-12-04', time: '08:30', event: 'Non-Farm Payrolls', in_days: 3 } } };
  o.news = B.model(L, null, BR, now).areas.find((a) => a.k === 'news');
  o.setups = M.setups; o.vix = M.vix; o.win = M.window; o.notes = M.notes; o.age = M.age;
  o.none = B.model(null, null, null, now);
  const S = JSON.parse(JSON.stringify(L)); o.stale = B.model(S, null, null, L.t + 5 * 3600);
  o.junk = [null, 1, 'x', [], {}, { glog: 5 }, { glog: { lit: [[1], ['zz', null]] }, pc: { glance: { bots: 3 } } }, { t: 'x', board: { trades: [1, null] } }]
    .map((j) => { try { B.model(j, j, j, now); return 'ok'; } catch (e) { return 'THROW ' + e.message; } });
  // the window: a Tuesday 10:00 ET is open; a Saturday points to Monday 02:00
  o.open = B.windowOf(Date.parse('2026-12-01T15:00:00Z') / 1000); o.sat = B.windowOf(Date.parse('2026-12-05T15:00:00Z') / 1000);
  o.ev = ['Swept PDH 26,435.75', 'stop moved to break-even', 'Target hit +2R', 'Stopped out -1R', 'waiting for the 5m CISD', 'news hold: CPI at 08:30', 'Done for today'].map(B.eventOf);
  console.log(JSON.stringify(o));
});
"""


def core():
    exe = shutil.which("node")
    if not exe:
        check("node tests skipped: no node", True)
        return
    r = subprocess.run([exe, "-e", JS, "file://" + os.path.join(NQ, "x-brain.js"), os.path.join(NQ, "x-brain-demo.json")], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("b. node runs the model", False, r.stderr)
        return
    o = json.loads(r.stdout.strip().splitlines()[-1])
    lit, atl = o["bots"]
    check("b. two lobes only: LIT then ATLAS", [b["id"] for b in o["bots"]] == ["lit", "atlas"])
    check("b. LIT stage 4/10 lights 'sweep' fully, armed glows", lit["stageN"] == 4 and lit["nowK"] == "sweep" and lit["heat"]["sweep"] == 1 and lit["heat"]["armed"] >= 0.5, lit)
    check("b. ATLAS EMA armed = waiting to confirm", atl["nowK"] == "cisd" and atl["state"] == "waiting to confirm", atl)
    check("b. the sheet never carries balance / room / loss limit (Accounts owns them)", not [k for b in o["bots"] for k in b["risk"] if re.search(r"room|balance|loss limit", k, re.I)], [b["risk"] for b in o["bots"]])
    st = o["stream"]
    check("b. stream: <= 8 rows, newest first, each with HH:MM + age", 0 < len(st) <= 8 and all(re.match(r"^\d\d:\d\d$", r["hm"]) and r["age"] is not None for r in st)
          and all(st[i]["age"] <= st[i + 1]["age"] for i in range(len(st) - 1)), st)
    check("b. stream: plain words (no ✓ / ✗, no account ids)", not [r for r in st if re.search(r"[✓✗]|MFFU|acct", r["text"])], st)
    check("b. 'Setups today' (Brain-only, no window countdown twin of Trade): 9 seen, 4 skipped, 0 blocked on the real post", o["setups"] == {"seen": 9, "blocked": 0, "skipped": 4, "atlasSkipped": 1}, o["setups"])
    dec = o["dec"]
    check("v7. decision log from the real post: 3 LIT setups + 3 logged sweeps + 2 ATLAS lobes, newest first, no BLITZ", len(dec) == 8 and all(d[1] in ("lit", "atlas") for d in dec)
          and sorted([d[2] for d in dec]) == ["lobe", "lobe", "setup", "setup", "setup", "sweep", "sweep", "sweep"], dec)
    stop = [d for d in dec if d[0] == "10:20"][0]
    check("v7. the 10:20 SHORT walks 7 checks and stops red at the stop size: 330.2 pts (8-80)", stop[3] is False and stop[6] == "stop" and stop[5] == 7 and "330.2 pts" in stop[4], stop)
    check("v7. a logged sweep is a depth check: 0.18 ATR = too shallow, 7.70 ATR = deep enough", any("0.18 ATR: too shallow" in d[4] and d[3] is False for d in dec) and any("7.70 ATR: deep enough" in d[4] and d[3] for d in dec), dec)
    check("v7. EMA lobe armed SHORT 26,380.75; S/R stops at its unswept day level", any(d[4] == "EMA armed SHORT 26,380.75" and d[3] for d in dec) and any(d[4].startswith("S/R:") and not d[3] for d in dec), dec)
    ln, an = o["net"]
    lk = {k: (p_, f_) for k, p_, f_ in ln["n"]}
    check("v7. LIT network: 9 nodes in pipeline order, today's real counts (sweep depth 3 pass / 2 fail, stop 0 / 1), the now node = displacement (4/10)",
          [k for k, _, _ in ln["n"]] == ["window", "depth", "idm", "disp", "cisd", "monday", "stop", "target", "entry"] and lk["depth"] == (3, 2) and lk["stop"] == (0, 1) and ln["now"] == 3 and ln["links"] == 8, ln)
    check("v7. ATLAS network: a branch per member joining at Armed -> Trade; fires = its decisions", any(k == "armed" for k, _, _ in an["n"]) and an["n"][-1][0] == "trade" and an["fires"] == 2, an)
    check("b. the PC's state line in plain words ('LIT · done · stop -$213 (-1.0R)')", o["plain"] == ["LIT · done · stop -$213 (-1.0R)", "LIT · waiting for London sweep"], o["plain"])
    check("b. no brain numbers in the post: Setups today is unknown (never '0 skipped' beside a '—')", o["setupsNoBx"] is None, o["setupsNoBx"])
    check("b. VIX dial 21.96 elevated from brief, LIT target move", o["vix"] and abs(o["vix"]["value"] - 21.96) < 1e-6 and o["vix"]["band"] == "elevated" and round(o["vix"]["move"]) == 370, o["vix"])
    check("b. window: Tue 10:00 ET open, Sat -> next London 02:00", o["open"]["open"] and not o["sat"]["open"] and o["sat"]["mins"] > 1440, [o["open"], o["sat"]])
    check("b. events read from plain log words", o["ev"] == ["sweep", "be", "target", "stop", "cisd", "news", "done"], o["ev"])
    ar = {a["k"]: a for a in o["areas"]}
    check("v8. one brain, five areas in order: LIT, ATLAS, Market, Risk, News", [a["k"] for a in o["areas"]] == ["lit", "atlas", "market", "risk", "news"], list(ar))
    check("v8. every area thought has an age (or none) and most a why; no BLITZ / ids", all(a["aged"] for a in o["areas"]) and all(a["why"] >= 1 for a in o["areas"] if a["k"] != "news")
          and not re.search(r"blitz|acct|zlarior|mffu", " ".join(a["txt"] for a in o["areas"]), re.I), {k: (a["n"], a["why"]) for k, a in ar.items()})
    check("v8. LIT + ATLAS live on the fresh demo post (LIT sweep 4/10, ATLAS waiting to confirm), Market says the window", ar["lit"]["live"] and ar["atlas"]["live"] and ar["market"]["state"] == "window closed", ar["market"]["state"])
    check("v8. Risk: the 10:20 stop size block and the ATLAS one-account skip are its held-back thoughts", ar["risk"]["state"] == "2 held back" and "330.2 pts" in ar["risk"]["txt"] and "never both on one account" in ar["risk"]["txt"], ar["risk"]["txt"][:300])
    check("v8. News: no calendar in the demo post = says so; a brief with CPI today = a tier-1 thought", ar["news"]["state"] == "no calendar" and o["news"]["state"] == "1 today" and "CPI" in " ".join(t["text"] for t in o["news"]["thoughts"]), o["news"]["state"])
    sy = o["syn"]
    check("v8. synapses = real events between areas, newest first: EMA armed market>atlas>risk, the MACD skip atlas>risk (held back), the stop-size block market>lit>risk",
          sy[0][0] == "market>atlas>risk" and sy[0][1] and ["atlas>risk", False] in [s_[:2] for s_ in sy] and any(s_[0] == "market>lit>risk" and not s_[1] and "stop size" in s_[2] for s_ in sy) and len(sy) <= 12, sy)
    n = o["none"]
    check("c. no post: an honest note, every neuron dark, no stream", n["notes"] and n["notes"][0] == "No PC report yet." and not n["stream"]
          and all(v == 0 for b in n["bots"] for v in b["heat"].values()), n["notes"])
    s = o["stale"]
    check("c. a 5 h old post: says so, heat capped", any("old" in x for x in s["notes"]) and all(v <= 0.35 for b in s["bots"] for v in b["heat"].values()), s["notes"])
    check("c. junk never throws", all(x == "ok" for x in o["junk"]), o["junk"])


BJS = r"""
const { chromium } = require('playwright');
(async () => {
  const base = process.argv[1], errs = [], o = {};
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 390, height: 844 } });
  pg.on('pageerror', (e) => errs.push(String(e))); pg.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await pg.goto(base + '?demo=1', { waitUntil: 'load' }); await pg.waitForSelector('.xb-dec', { timeout: 8000 });
  o.info = await pg.evaluate(() => ({ demo: !!document.querySelector('.xb-demo'), lobes: document.querySelectorAll('#nqx-brain .xb-reg').length,
    lit: document.querySelectorAll('#nqx-brain .xb-reg.xb-now').length, rows: document.querySelectorAll('.xb-dec').length,
    tags: [...document.querySelectorAll('.xb-tag')].map((t) => t.getBoundingClientRect().height), sw: document.documentElement.scrollWidth, txt: document.body.innerText }));
  await pg.click('.xb-tag.xb-violet'); await pg.waitForSelector('dialog.xb-sheet[open]', { timeout: 3000 });
  o.sheet = await pg.evaluate(() => { const d = document.querySelector('dialog.xb-sheet'), a = d.querySelector('a.xb-link'); return { t: d.innerText, href: a ? a.getAttribute('href') : '' }; });
  const p2 = await b.newPage({ viewport: { width: 390, height: 844 } }); p2.on('pageerror', (e) => errs.push(String(e)));
  await p2.route(/status_feed\.json|ntfy|home\.json/, (r) => r.abort()); await p2.addInitScript(() => { try { localStorage.clear(); } catch (e) {} });
  await p2.goto(base, { waitUntil: 'load' }); await p2.waitForSelector('.xb-card', { timeout: 8000 }); await p2.waitForTimeout(800);
  o.nopost = await p2.evaluate(() => document.getElementById('nqx-brain').innerText);
  o.mini = await pg.evaluate(() => { const m = document.querySelector('#miniBox .xbm'), r = m ? m.getBoundingClientRect() : null;
    return m ? { w: r.width, h: r.height, words: (m.querySelector('.xbm-w') || {}).textContent || '', chip: m.innerText, lobes: m.querySelectorAll('canvas').length ? 2 : 0 } : null; });
  // the fallback look: no design, no icons, no 3D engine on the page -> our own glass + the SVG poster, still no errors
  const p3 = await b.newPage({ viewport: { width: 390, height: 844 } }); p3.on('pageerror', (e) => errs.push(String(e)));
  await p3.route(/x-design|x-icons|x-gl/, (r) => r.abort());
  await p3.goto(base + '?demo=1', { waitUntil: 'load' }); await p3.waitForSelector('.xb-dec', { timeout: 8000 });
  o.bare = await p3.evaluate(() => ({ own: document.querySelectorAll('.xb-own').length, poster: !!document.querySelector('.xb-poster'), threeD: !!document.querySelector('.xb-3d'), demo: document.body.innerText.indexOf('DEMO') >= 0 }));
  o.errs = errs; await b.close(); console.log(JSON.stringify(o));
})().catch((e) => { console.log(JSON.stringify({ fatal: String(e) })); });
"""


def browser():
    exe = shutil.which("node")
    if not exe or subprocess.run([exe, "-e", "require('playwright')"], capture_output=True).returncode:
        check("browser tests skipped: no node playwright", True)
        return
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=WEB)
    H.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = subprocess.run([exe, "-e", BJS, f"http://127.0.0.1:{srv.server_address[1]}/nq/lab-brain.html"], capture_output=True, text=True, timeout=120)
    finally:
        srv.shutdown()
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        check("d. browser run", False, r.stdout[-400:] + r.stderr[-400:])
        return
    if "fatal" in o:
        check("d. browser run", False, o["fatal"])
        return
    info, sh, t2, mi, bare = o["info"], o["sheet"], o["nopost"], o["mini"], o["bare"]
    check("d. 390 demo: DEMO banner, 5 brain areas (LIT + ATLAS live), decision cards", info["demo"] and info["lobes"] == 5 and info["lit"] >= 2 and info["rows"] >= 3, {k: v for k, v in info.items() if k != "txt"})
    check("d. area tags (5) >= 44 px, no sideways scroll", all(h >= 44 for h in info["tags"]) and info["sw"] <= 390, info["tags"])
    check("d. no check / cross text marks on screen or in the sheet", not re.search("[\u2713\u2714\u2717\u2718]", info["txt"] + sh["t"]))
    check("d. no BLITZ / account names on screen", not re.search(r"blitz|zlarior|mffu|acct", info["txt"], re.I))
    check("d. LIT sheet: stage, gates, next trade $, Accounts link (no balance here)", "4/10" in sh["t"] and "$376" in sh["t"] and sh["href"] == "#accounts"
          and not re.search(r"balance\s*\$|room\s*\$", sh["t"], re.I), sh)
    check("d. no post on the page: still draws, no stand-in $", "BRAIN" in t2.upper() and "No PC report" in t2 and "$" not in t2.split("VIX")[0], t2[:300])
    check("d. x-brain-mini.js: ~160x120 tile, two lobes, <= 4 words, DEMO chip on the demo post", mi and 130 <= mi["w"] <= 200 and 100 <= mi["h"] <= 140 and mi["lobes"] == 2
          and 0 < len(mi["words"].split()) <= 4 and "DEMO" in mi["chip"], mi)
    check("d. without design / icons / 3D engine: own glass cards + SVG poster, DEMO still said", bare["own"] >= 3 and bare["poster"] and not bare["threeD"] and bare["demo"], bare)
    gl_here = os.path.exists(os.path.join(NQ, "x-gl.js"))   # dash-gl's engine: on the landed tree; a lone dash-brain checkout 404s it (the poster draws)
    errs = [e for e in o["errs"] if "Failed to load resource" not in e or (gl_here and "x-gl" in e)]   # the bare run aborts them on purpose
    check("d. no console errors", not errs, errs)


if __name__ == "__main__":
    static()
    core()
    browser()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)
