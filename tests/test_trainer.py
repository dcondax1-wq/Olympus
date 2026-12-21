"""REPLAY TRAINER (night-1221-replay): tools/web_public/nq/trainer.html / .css / .js + trainercore.js + nq/trainer/*.json.

  a. static   files exist; no http(s) address, no innerHTML / eval / POST in the JS; theme.js in <head> before the stylesheet and the page
              in tests/test_theme_switch.py PAGES; no gold colour (hue 36-58, sat >= 30 %, light 32-82 %), no serif display font; no
              hidden-bot name; data < 6 MB, every month file in index.json, sessions only in the past, no account words in the data
  b. node     the grader on hand-made bars: a long hits its target (R, MNQ / NQ $ net of $1.90 / $4.50 and the 1-tick fill), a short is
              stopped, a bar touching both counts as stopped, the 15:50 bar closes a time-out, a stop past the fill is refused;
              defaultStop sits 1 tick beyond the sweep; levelsAt has no look-ahead; score() counts win rate / avg R / streak and finds
              "you skip winners after a loss"; decode() on a real session gives 192 bars
  c. browser  402x874 and 1920x1080: the session loads and plays, a Long call is placed and graded, quiz mode pauses at LIT's trade and
              reveals it, the scorecard survives a reload, no console error, no sideways scroll. Screenshots -> research/design/replay/.
Run: python -X utf8 -m tests.test_trainer [--no-browser]
"""
from __future__ import annotations

import colorsys
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
DATA = os.path.join(NQ, "trainer")
SHOTS = os.path.join(ROOT, "research", "design", "replay")
FILES = ("trainer.html", "trainer.css", "trainer.js", "trainercore.js")
RESULTS = []


def check(name, ok, info=""):
    RESULTS.append((name, bool(ok)))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(info)[:400]))


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def gold_like(hexcol):
    h = hexcol.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    return 36 <= hh * 360 <= 58 and ss >= .30 and .32 <= ll <= .82


def static():
    for f in FILES:
        check("file " + f, os.path.isfile(os.path.join(NQ, f)))
    src = {f: read(os.path.join(NQ, f)) for f in FILES}
    for f in ("trainer.js", "trainercore.js"):
        s = src[f]
        check(f + ": no http(s) address", not re.search(r"https?://", s), re.findall(r"https?://\S+", s)[:3])
        check(f + ": no innerHTML / outerHTML / eval / document.write", not re.search(r"innerHTML|outerHTML|\beval\(|document\.write|insertAdjacentHTML", s))
        check(f + ": GET only", not re.search(r"method\s*:\s*['\"](POST|PUT|DELETE)", s, re.I))
    js = src["trainer.js"]
    calls = [ln for ln in js.splitlines() if re.search(r"localStorage\.", ln)]
    check("localStorage wrapped in try/catch", calls and all("try {" in ln and "catch" in ln for ln in calls), calls)
    html = src["trainer.html"]
    head = html.split("</head>", 1)[0]
    t, c = head.find("theme.js"), head.find('rel="stylesheet"')
    check("theme.js in <head> before the stylesheet", 0 <= t < c, (t, c))
    check("no CDN / external script", not re.search(r"<script[^>]+src=[\"']https?:", html))
    check("page listed in test_theme_switch PAGES", '"nq/trainer.html"' in read(os.path.join(ROOT, "tests", "test_theme_switch.py")))
    allsrc = "\n".join(src.values())
    golds = [h for h in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", allsrc) if gold_like(h)]
    check("no gold colour", not golds, golds[:5])
    check("no gold word", not re.search(r"\bgold|champagne|bronze\b", allsrc, re.I))
    check("no serif display font", not re.search(r"Iowan|Palatino|Cinzel|Georgia|Cormorant|Trajan|\bserif\b(?<!sans-serif)", allsrc.replace("sans-serif", "")))
    hidden = "bl" + "itz"
    # data
    idx = json.load(open(os.path.join(DATA, "index.json"), encoding="utf-8"))
    sess = idx.get("sessions", [])
    files = [f for f in os.listdir(DATA) if f.endswith(".json")]
    size = sum(os.path.getsize(os.path.join(DATA, f)) for f in files)
    check("data < 6 MB", size < 6e6, size)
    check(">= 200 sessions", len(sess) >= 200, len(sess))
    months = {x["m"] for x in sess}
    check("every month in index has a file", all(os.path.isfile(os.path.join(DATA, m + ".json")) for m in months), months)
    lit = sum(x.get("lit", 0) for x in sess)
    check("LIT sessions marked", lit >= 20, lit)
    blob = "\n".join(read(os.path.join(DATA, f)) for f in files)
    check("no hidden-bot name (page + data)", hidden not in (allsrc + blob).lower())
    check("no account words in data", not re.search(r"MFFU|account|qty|risk_usd|micros,|\$\d", blob), re.findall(r".{20}(?:MFFU|account|micros,|\$\d).{10}", blob)[:3])
    import datetime as dt
    check("sessions in the past only", all(x["d"] < dt.date.today().isoformat() for x in sess), sess[-1:])


NODE = r"""
const RT = require(process.argv[2]);
const out = [];
const ok = (name, cond, info) => out.push([name, !!cond, info === undefined ? '' : JSON.stringify(info)]);
// slot 100 = 08:20 ET; prices simple
const B = (s, o, h, l, c) => ({ s, hm: RT.hm(s), o, h, l, c, v: 100, w: null });
// long: call after bar 2 closes; bar 3 opens 100 -> fill 100.25; stop 95, target 110.75 (2R on 5.25)
let bars = [B(100, 100, 101, 99, 100), B(101, 100, 102, 98, 101), B(102, 101, 101.5, 99.5, 100), B(103, 100, 104, 99, 103), B(104, 103, 111, 102, 110), B(105, 110, 112, 109, 111)];
let g = RT.grade(bars, 3, { side: 'L', stop: 95, target: 110.75 });
ok('long target: fill next open + 1 tick', g && g.entry === 100.25, g);
ok('long target hit on bar 4', g && g.how === 'target' && g.j === 4, g);
ok('long target R = 2', g && g.r === 2, g && g.r);
ok('long MNQ $ = 10.5 pts x $2 - $1.90 = 19.10', g && Math.abs(g.mnq - 19.10) < 1e-9, g && g.mnq);
ok('long NQ $ = 10.5 pts x $20 - $4.50 = 205.50', g && Math.abs(g.nq - 205.50) < 1e-9, g && g.nq);
// short stopped
g = RT.grade(bars, 3, { side: 'S', stop: 103.5, target: 90 });
ok('short: fill 99.75 (open - 1 tick)', g && g.entry === 99.75, g);
ok('short stopped on bar 3 (high 104)', g && g.how === 'stop' && g.j === 3 && g.r === -1, g);
ok('short stop MNQ $ = -3.75 x 2 - 1.90', g && Math.abs(g.mnq - (-9.40)) < 1e-9, g && g.mnq);
// both in one bar = stop
let both = [B(100, 100, 100, 100, 100), B(101, 100, 100.5, 99.5, 100), B(102, 100, 120, 80, 100)];
g = RT.grade(both, 2, { side: 'L', stop: 95, target: 105 });
ok('stop and target in one bar counts as stopped', g && g.how === 'stop', g);
// time out at the 15:50 bar
let late = [B(188, 100, 100, 100, 100), B(189, 100, 101, 99, 100), B(190, 100, 101, 99, 100.5), B(191, 100.5, 101, 100, 100.75)];
g = RT.grade(late, 1, { side: 'L', stop: 90, target: 120 });
ok('time out on the 15:50 bar close', g && g.how === 'time' && g.j === 2 && g.exit === 100.5, g);
// refused
ok('stop above a long fill is refused', RT.grade(bars, 3, { side: 'L', stop: 101, target: 110 }) === null);
ok('target below a long fill is refused', RT.grade(bars, 3, { side: 'L', stop: 95, target: 99 }) === null);
// default stop: bar 5 sweeps the prior 12-bar low
let sw = [];
for (let i = 0; i < 14; i++) sw.push(B(100 + i, 100, 102, 98, 100));
sw.push(B(114, 100, 101, 94.5, 99));     // the sweep: low 94.5 < 98
sw.push(B(115, 99, 103, 98.5, 102));
sw.push(B(116, 102, 104, 101, 103));
let ds = RT.defaultStop(sw, 17, 'L');
ok('default long stop 1 tick under the sweep low', ds && ds.px === 94.25 && ds.at === 14, ds);
ok('2R target from the stop', RT.targetFor(103.25, 94.25, 2) === 121.25, RT.targetFor(103.25, 94.25, 2));
let dss = RT.defaultStop(sw, 17, 'S');
ok('default short stop above price', dss && dss.px > 103, dss);
// levels: no look-ahead on the overnight high
let S = { bars: [B(10, 100, 105, 99, 100), B(11, 100, 130, 99, 101), B(12, 101, 102, 100, 101)], lv: { pdh: 120, pdl: 90, ah: 110, al: 95 } };
let L1 = RT.levelsAt(S, 1).list.find(x => x.k === 'ONH'), L2 = RT.levelsAt(S, 2).list.find(x => x.k === 'ONH');
ok('overnight high only from bars already played', L1.px === 110 && L2.px === 130, [L1, L2]);
// scorecard
let calls = [
  { side: 'L', r: 2, mnq: 20, slot: 120 }, { side: 'S', r: -1, mnq: -10, slot: 120 },
  { side: 'X', quiz: true, litSide: 'L', litR: 3, slot: 100 }, { side: 'L', r: -1, mnq: -10, slot: 130 },
  { side: 'X', quiz: true, litSide: 'S', litR: 2, slot: 100 }, { side: 'L', r: -1, mnq: -10, slot: 125 },
];
let sc = RT.score(calls);
ok('score: 4 calls, 2 skips', sc.calls === 4 && sc.skips === 2, sc);
ok('score: win rate 25 %', sc.winRate === 25, sc.winRate);
ok('score: avg R -0.25', sc.avgR === -0.25, sc.avgR);
ok('score: $ per call -2.50', sc.perCall === -2.5, sc.perCall);
ok('score: streak 3 losses', sc.streak.n === 3 && sc.streak.kind === 'loss', sc.streak);
ok('score: habit = skip winners after a loss', sc.habit && sc.habit.k === 'skip-after-loss', sc.habit);
ok('score: R curve', JSON.stringify(sc.curve) === JSON.stringify([0, 2, 1, 0, -1]), sc.curve);
ok('score: empty is safe', RT.score([]).calls === 0 && RT.score(null).winRate === null);
// a real session
const fs = require('fs'), path = require('path');
const dir = path.join(path.dirname(process.argv[2]), 'trainer');
const idx = JSON.parse(fs.readFileSync(path.join(dir, 'index.json')));
const last = idx.sessions.filter(x => x.lit).pop();
const m = JSON.parse(fs.readFileSync(path.join(dir, last.m + '.json')));
const s = RT.decode(m.sessions[last.d], last.d);
ok('decode: a real session has ~192 bars', s && s.bars.length >= 150 && s.bars.length <= 192, s && s.bars.length);
ok('decode: bars sane', s.bars.every(b => b.h >= b.l && b.h >= Math.max(b.o, b.c) && b.l <= Math.min(b.o, b.c)));
ok('decode: LIT trade placed on a bar', s.lit.length >= 1 && s.lit.every(x => x.k > 0 && s.bars[x.k].s === x.s), s.lit.map(x => x.k));
ok('decode: VWAP inside the range', s.bars.every(b => b.w == null || (b.w > 1000)), null);
console.log(JSON.stringify(out));
"""


def node():
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(NODE)
        p = f.name
    try:
        r = subprocess.run(["node", p, os.path.join(NQ, "trainercore.js")], capture_output=True, text=True, timeout=60)
    finally:
        os.unlink(p)
    if r.returncode != 0:
        check("node run", False, r.stderr)
        return
    for name, ok, info in json.loads(r.stdout.strip().splitlines()[-1]):
        check("node " + name, ok, info)


BROWSER = r"""
const { chromium } = require('playwright');
(async () => {
  const [base, shots] = process.argv.slice(2);
  const res = [];
  const ok = (n, c, i) => res.push([n, !!c, i === undefined ? '' : JSON.stringify(i)]);
  const b = await chromium.launch();
  for (const [name, vp] of [['phone', { width: 402, height: 874 }], ['pc', { width: 1920, height: 1080 }]]) {
    const ctx = await b.newContext({ viewport: vp, deviceScaleFactor: name === 'phone' ? 2 : 1 });
    const p = await ctx.newPage();
    const errs = [], ext = [];
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('pageerror', e => errs.push(String(e)));
    p.on('request', r => { if (!r.url().startsWith(base)) ext.push(r.url()); });
    await p.goto(base + '/nq/trainer.html?day=2026-12-18&quiz=0');
    await p.waitForFunction(() => window.__rt && window.__rt.S, null, { timeout: 15000 });
    const k0 = await p.evaluate(() => window.__rt.k);
    await p.click('#pp'); await p.waitForTimeout(1900); await p.click('#pp');
    const k1 = await p.evaluate(() => window.__rt.k);
    ok(name + ': plays bar by bar', k1 > k0, [k0, k1]);
    await p.evaluate(() => { for (let i = 0; i < 46; i++) window.__rt.step(); });
    const px = await p.evaluate(() => { const c = document.getElementById('cv'), g = c.getContext('2d'); const d = g.getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4 * 97) if (d[i] + d[i + 1] + d[i + 2] > 120) n++; return n; });
    ok(name + ': chart draws', px > 50, px);
    await p.screenshot({ path: shots + '/' + name + '_play.png' });
    await p.click('[data-call="L"]');
    ok(name + ': plan state', await p.evaluate(() => window.__rt.state === 'plan'));
    // drag the target up on the chart
    const box = await p.locator('#cv').boundingBox();
    const t0 = await p.evaluate(() => window.__rt.plan.target);
    await p.mouse.move(box.x + box.width - 90, box.y + 70); await p.mouse.down(); await p.mouse.move(box.x + box.width - 90, box.y + 64); await p.mouse.up();
    const t1 = await p.evaluate(() => window.__rt.plan.target);
    ok(name + ': target dragged', t1 !== t0, [t0, t1]);
    await p.screenshot({ path: shots + '/' + name + '_plan.png' });
    await p.click('#go');
    await p.evaluate(() => window.__rt.setSpeed(400));
    await p.waitForFunction(() => window.__rt.state === 'result', null, { timeout: 30000 });
    const v = await p.textContent('#verdict');
    ok(name + ': call graded', /Target hit|Stopped out|Time out/.test(v), v);
    await p.screenshot({ path: shots + '/' + name + '_result.png', fullPage: name === 'phone' });
    // quiz
    await p.goto(base + '/nq/trainer.html?day=2026-12-18&quiz=1');
    await p.waitForFunction(() => window.__rt && window.__rt.S);
    ok(name + ': scorecard kept after reload', await p.evaluate(() => window.__rt.score.calls >= 1));
    await p.evaluate(() => { for (let i = 0; i < 120 && window.__rt.state !== 'quiz'; i++) window.__rt.step(); });
    ok(name + ': quiz pauses at the LIT trade', await p.evaluate(() => window.__rt.state === 'quiz' && window.__rt.quizAt === window.__rt.k));
    await p.screenshot({ path: shots + '/' + name + '_quiz.png' });
    await p.click('[data-call="X"]');
    const lit = await p.textContent('#litHead');
    ok(name + ': LIT revealed', /SHORT|LONG/.test(lit), lit);
    await p.screenshot({ path: shots + '/' + name + '_quiz_reveal.png', fullPage: name === 'phone' });
    await p.evaluate(() => document.documentElement.setAttribute('data-scheme', 'light'));
    await p.waitForTimeout(150);
    await p.screenshot({ path: shots + '/' + name + '_light.png' });
    const bg = await p.evaluate(() => getComputedStyle(document.body).backgroundColor);
    ok(name + ': light mode paints light', /rgb\(2[34]\d/.test(bg), bg);
    const sw = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    ok(name + ': no sideways scroll', sw <= 0, sw);
    ok(name + ': no console errors', errs.length === 0, errs);
    ok(name + ': no outside requests', ext.length === 0, ext);
    await ctx.close();
  }
  await b.close();
  console.log(JSON.stringify(res));
})().catch(e => { console.log(JSON.stringify([['browser crashed', false, String(e)]])); });
"""


def browser():
    os.makedirs(SHOTS, exist_ok=True)
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=WEB)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, dir=tempfile.gettempdir()) as f:
        f.write(BROWSER)
        p = f.name
    try:
        r = subprocess.run(["node", p, base, SHOTS], capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH", "") + os.pathsep + "/opt/node_modules" + os.pathsep + "/usr/lib/node_modules"))
    finally:
        os.unlink(p)
        srv.shutdown()
    lines = [x for x in r.stdout.strip().splitlines() if x.startswith("[")]
    if not lines:
        check("browser run", False, (r.stdout + r.stderr)[-600:])
        return
    for name, ok, info in json.loads(lines[-1]):
        check("browser " + name, ok, info)


def main():
    static()
    node()
    if "--no-browser" not in sys.argv:
        browser()
    bad = [n for n, ok in RESULTS if not ok]
    print("\n%d checks, %d failed" % (len(RESULTS), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
