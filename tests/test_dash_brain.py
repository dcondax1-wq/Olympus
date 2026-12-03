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
    check("a. ES module with mount + model, registers NQX.brain", "export function mount(el, ctx)" in js and "export function model(" in js and "N.brain = { mount" in js)
    check("a. text only (no innerHTML / insertAdjacentHTML / eval)", not re.search(r"innerHTML|insertAdjacentHTML|\beval\(", code))
    check("a. never its own WebGL context (3D only through NQX.gl.view)", not re.search(r"getContext\(\s*['\"](?:experimental-)?webgl|WebGLRenderer\(", code) and "G.view(" in code)
    check("a. Safari 16 safe (no lookbehind, no .at())", not re.search(r"\(\?<[=!]|\.at\(", code))
    check("a. 3D through the shared engine: NQX.gl.view(el, setup, {poster}) -> {update, resize, dispose}; one stage kept across posts",
          "G.view(host, (ctx) =>" in code and "update(dt, t)" in code and "resize(w, h)" in code and "{ poster:" in code and "if (first)" in code)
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
  o.vix = M.vix; o.win = M.window; o.notes = M.notes; o.age = M.age;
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
    check("b. VIX dial 21.96 elevated from brief, LIT target move", o["vix"] and abs(o["vix"]["value"] - 21.96) < 1e-6 and o["vix"]["band"] == "elevated" and round(o["vix"]["move"]) == 370, o["vix"])
    check("b. window: Tue 10:00 ET open, Sat -> next London 02:00", o["open"]["open"] and not o["sat"]["open"] and o["sat"]["mins"] > 1440, [o["open"], o["sat"]])
    check("b. events read from plain log words", o["ev"] == ["sweep", "be", "target", "stop", "cisd", "news", "done"], o["ev"])
    n = o["none"]
    check("c. no post: an honest note, every neuron dark, no stream", n["notes"] and "nothing made up" in n["notes"][0] and not n["stream"]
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
  await pg.goto(base + '?demo=1', { waitUntil: 'load' }); await pg.waitForSelector('.xb-row', { timeout: 8000 });
  o.info = await pg.evaluate(() => ({ demo: !!document.querySelector('.xb-demo'), lobes: document.querySelectorAll('.xb-lobe').length,
    lit: document.querySelectorAll('.xb-n.xb-now').length, rows: document.querySelectorAll('.xb-row').length,
    tags: [...document.querySelectorAll('.xb-tag')].map((t) => t.getBoundingClientRect().height), sw: document.documentElement.scrollWidth, txt: document.body.innerText }));
  await pg.click('.xb-tag.xb-violet'); await pg.waitForSelector('dialog.xb-sheet[open]', { timeout: 3000 });
  o.sheet = await pg.evaluate(() => { const d = document.querySelector('dialog.xb-sheet'), a = d.querySelector('a.xb-link'); return { t: d.innerText, href: a ? a.getAttribute('href') : '' }; });
  const p2 = await b.newPage({ viewport: { width: 390, height: 844 } }); p2.on('pageerror', (e) => errs.push(String(e)));
  await p2.route(/status_feed\.json|ntfy|home\.json/, (r) => r.abort()); await p2.addInitScript(() => { try { localStorage.clear(); } catch (e) {} });
  await p2.goto(base, { waitUntil: 'load' }); await p2.waitForSelector('.xb-card', { timeout: 8000 }); await p2.waitForTimeout(800);
  o.nopost = await p2.evaluate(() => document.querySelector('.xb-card').innerText);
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
    info, sh, t2 = o["info"], o["sheet"], o["nopost"]
    check("d. 390 demo: DEMO banner, 2 lobes, live neurons, stream rows", info["demo"] and info["lobes"] == 2 and info["lit"] >= 2 and info["rows"] >= 3, {k: v for k, v in info.items() if k != "txt"})
    check("d. lobe tags >= 44 px, no sideways scroll", all(h >= 44 for h in info["tags"]) and info["sw"] <= 390, info["tags"])
    check("d. no BLITZ / account names on screen", not re.search(r"blitz|zlarior|mffu|acct", info["txt"], re.I))
    check("d. LIT sheet: stage, gates, next trade $, Accounts link (no balance here)", "4/10" in sh["t"] and "$376" in sh["t"] and sh["href"] == "#accounts"
          and not re.search(r"balance\s*\$|room\s*\$", sh["t"], re.I), sh)
    check("d. no post on the page: still draws, no stand-in $", "BRAIN" in t2.upper() and "$" not in t2.split("VIX")[0], t2[:300])
    gl_here = os.path.exists(os.path.join(NQ, "x-gl.js"))   # dash-gl's engine: on the landed tree; a lone dash-brain checkout 404s it (the poster draws)
    errs = [e for e in o["errs"] if gl_here or "Failed to load resource" not in e]
    check("d. no console errors", not errs, errs)


if __name__ == "__main__":
    static()
    core()
    browser()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)
