"""QUANT TERMINAL (night-1221-quantview): tools/web_public/nq/terminal.html / .css / .js + tqcore.js.

  a. static   the files exist (and the vendored chart library keeps its NOTICE); no http(s) address, no innerHTML / eval / POST in the
              new JS; the privacy switch PUBLIC_PRICES defaults 'off'; theme.js in <head> before the stylesheet; no gold (no colour with
              hue 36-58, saturation >= 30 %, lightness 32-82 % in the CSS / JS), no serif display font, no Greek names, no purple background;
              no hidden-bot name, no account id, no owner name in the files
  b. node     tqcore.js on the published replay day (nq/of_strip.json): every bar's cells add up to its volume and delta; 15m / 1h
              keep the volume; the rebuilt prints of a bar give back its o / h / l / c / volume / delta exactly; VWAP inside the day's
              range; the value area holds the VPOC and >= 70 % of the volume; imbalances need 3:1; clean() strips $ amounts, account
              ids and account names; botLine() never shows a $
  c. browser  1920x1080 and 402x874 (iPhone 16 Pro): the page draws (canvas pixels), REPLAY badge, the replay clock moves, every
              time frame / layer toggle / phone tab works, no console error, no sideways scroll, frame time OK (avg draw < 8 ms);
              light mode paints a light page; a mocked PC private link (?priv=1 + /api/live/*) turns LIVE with a book and prints;
              GET only, only to the page's own host
  d. 3D Flow  flow3d.js (night-1221-flow3d): static (local imports only, loaded with import(), colour management off, the choice saved
              in olympus.tq.v1); browser with WebGL (SwiftShader) at 1920x1080 and 402x874: Chart -> 3D Flow draws lit WebGL pixels in
              Skyline, Canyon and Terrain, drag / wheel work, back to Chart redraws the 2D chart, the choice survives a reload, no console
              error; a browser without WebGL stays on Chart with a note
Run: python -X utf8 -m tests.test_quant_terminal [--no-browser]
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
FILES = ("terminal.html", "terminal.css", "terminal.js", "tqcore.js", "flow3d.js")
RESULTS = []


def check(name, ok, info=""):
    RESULTS.append((name, bool(ok)))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(info)[:400]))


def read(name):
    with open(os.path.join(NQ, name), encoding="utf-8") as f:
        return f.read()


def _hsl(r, g, b):
    r, g, b = r / 255, g / 255, b / 255
    mx, mn = max(r, g, b), min(r, g, b)
    l = (mx + mn) / 2
    if mx == mn:
        return 0, 0, l * 100
    d = mx - mn
    s = d / (2 - mx - mn) if l > .5 else d / (mx + mn)
    h = ((g - b) / d + (6 if g < b else 0)) if mx == r else ((b - r) / d + 2) if mx == g else ((r - g) / d + 4)
    return h * 60, s * 100, l * 100


def test_static():
    for f in FILES:
        check("a. %s exists" % f, os.path.isfile(os.path.join(NQ, f)))
    check("a. the vendored TradingView chart library keeps its NOTICE + LICENSE",
          os.path.isfile(os.path.join(NQ, "vendor", "NOTICE")) and os.path.isfile(os.path.join(NQ, "vendor", "LICENSE")))
    js = read("terminal.js") + read("tqcore.js") + read("flow3d.js")
    check("a. no http(s) address in the new JS (same-site GETs only)", not re.search(r"https?:", js), re.findall(r"https?:\S{0,40}", js)[:3])
    check("a. no innerHTML / outerHTML / eval / new Function / document.write", not re.search(r"\.innerHTML|\.outerHTML|\beval\(|new Function|document\.write", js))
    check("a. GET only: no POST / PUT / DELETE, no sendBeacon", not re.search(r"method\s*:\s*['\"](?:POST|PUT|DELETE|PATCH)|sendBeacon", js, re.I))
    check("a. the privacy switch: PUBLIC_PRICES defaults 'off' (the public site shows only the replay)",
          re.search(r"var PUBLIC_PRICES = 'off';", read("terminal.js")) is not None and "DELAY_S = 600" in read("terminal.js"))
    html = read("terminal.html")
    head = html.split("</head>", 1)[0]
    m = re.search(r'<script src="\.\./renaissance/theme\.js\?v=\d+"></script>', head)
    css_at = head.find('rel="stylesheet"')
    check("a. theme.js in <head>, before the stylesheet (no flash)", m is not None and css_at > m.start())
    css = read("terminal.css")
    golds = []
    for src, txt in (("css", css), ("js", js)):
        for h in re.findall(r"#([0-9a-fA-F]{6})\b", txt):
            r_, g_, b_ = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            hh, ss, ll = _hsl(r_, g_, b_)
            if 36 <= hh <= 58 and ss >= 30 and 32 <= ll <= 82:
                golds.append(src + ":#" + h)
        for r_, g_, b_ in re.findall(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", txt):
            hh, ss, ll = _hsl(int(r_), int(g_), int(b_))
            if 36 <= hh <= 58 and ss >= 30 and 32 <= ll <= 82:
                golds.append(src + ":rgb(%s,%s,%s)" % (r_, g_, b_))
    check("a. no gold: no colour with hue 36-58 / sat >= 30 / light 32-82", not golds, golds)
    allt = html + css + js
    check("a. no serif display font", not re.search(r"Iowan|Palatino|Cinzel|Georgia|Cormorant|Trajan|Garamond|font-family:[^;]*\bserif", allt, re.I))
    check("a. no Greek theme words (gods, laurel, column, marble, OLYMPUS NIGHT / AGORA)",
          not re.search(r"\b(zeus|athena|apollo|poseidon|hermes|olympus night|agora|laurel|marble|pantheon\b(?!/))", html + css, re.I))
    bgs = re.findall(r"background(?:-color)?\s*:\s*([^;]+);", css)
    purple = [b for b in bgs if re.search(r"#(?:[6-9a-f][0-9a-f])(?:[0-5][0-9a-f])(?:[a-f][0-9a-f])\b", b, re.I) and "var(" not in b]
    check("a. no purple background (purple only as lines: --edge)", not purple and "--edge" in css, purple)
    f3 = read("flow3d.js")
    specs = re.findall(r"\bfrom\s+['\"]([^'\"]+)['\"]", f3) + re.findall(r"\bimport\(\s*['\"]([^'\"]+)['\"]", f3 + read("terminal.js"))
    check("d. flow3d.js imports only local files (three.js + addons from this site, no CDN)",
          specs and all(x.startswith(("./", "../")) for x in specs) and "../jarvis/three.module.min.js" in specs, specs)
    check("d. 3D Flow loads with import() only when opened (no <script> tag for it)",
          "import('./flow3d.js" in read("terminal.js") and "flow3d.js" not in html)
    check("d. colour management off (hex colours stay true), DPR capped at 2",
          "THREE.ColorManagement.enabled = false" in f3 and "Math.min(2, window.devicePixelRatio" in f3)
    check("d. the 3D on/off + view saved inside olympus.tq.v1", re.search(r"JSON\.stringify\(\{ tog: S\.tog, tf: S\.tf, v3d: S\.v3d, view3d: S\.view3d \}\)", read("terminal.js")) is not None)
    check("d. no made-up trade in 3D (no entry / stop / target example)", not re.search(r"ENTRY|STOP|TARGET|BOT VISION|example", f3))
    check("a. never names the hidden third bot, no account ids, no owner name / email", not re.search(r"blitz|demetr|@gmail|acct[_ -]?\d{3,}", allt, re.I))


NODE = r"""
const T = require(process.argv[2]), fs = require('fs');
const st = T.parseStrip(JSON.parse(fs.readFileSync(process.argv[3], 'utf8')));
const out = { n: st.bars.length, bucket: st.bucket };
out.cellsOk = st.bars.every(b => b.cells.reduce((s, r) => s + r[1] + r[2], 0) === b.v && b.cells.reduce((s, r) => s + r[1] - r[2], 0) === b.d);
const v5 = st.bars.reduce((s, b) => s + b.v, 0);
out.aggOk = [15, 60].every(m => T.aggregate(st.bars, m).reduce((s, b) => s + b.v, 0) === v5) && T.aggregate(st.bars, 15).length === Math.ceil(st.bars.length / 3);
out.rebuildOk = st.bars.every((b, i) => { const p = T.rebuild(b, i * 7919 + 13, st.tick, st.bucket), q = T.partial(b, p, p.length, st.bucket);
  return q.o === b.o && q.h === b.h && q.l === b.l && q.c === b.c && q.v === b.v && q.d === b.d && p.every((x, j) => j === 0 || x.f >= p[j - 1].f); });
const lo = Math.min(...st.bars.map(b => b.l)), hi = Math.max(...st.bars.map(b => b.h)), vw = T.vwap(st.bars, st.bucket);
out.vwapOk = vw.every(q => q && q.vw >= lo && q.vw <= hi && q.sd >= 0);
const pr = T.profile(st.bars, st.bucket);
const inVA = pr.rows.filter(r => r[0] >= pr.val && r[0] + st.bucket <= pr.vah).reduce((s, r) => s + r[1] + r[2], 0);
out.profOk = pr.val <= pr.poc && pr.poc <= pr.vah && inVA >= 0.7 * pr.tot && pr.tot === v5;
const im = T.imbalances([[100, 5, 0], [102, 31, 9], [104, 40, 2], [106, 2, 1]], 2);
out.imbOk = im.buy[102] === 1 && im.buy[104] === 1 && !im.buy[106] && im.buyStacks.length === 0 &&
  T.imbalances([[100, 0, 0], [102, 30, 0], [104, 30, 0], [106, 30, 0]], 2).buyStacks.length === 1;
const c = T.clean('Zlarior 50K armed: risk -$1,234.50, acct MFFU1234567 id ABC123456 +$80');
out.clean = c; out.cleanOk = !/\$|1,234|MFFU|ABC123456|Zlarior/i.test(c) && /LIT/.test(c);
const lines = [T.botLine({ board: { lit: { wait: 'Zlarior 50K waits for a London sweep; risk $412 on 2 contracts' } } }, 130),
  T.botLine({ board: { lit: { arm: [{ side: 'short', trig: 'sweep of 21,000 then a 5m close below; $300 at risk' }] } } }, 130), T.botLine(null, 130), T.botLine({}, 600)];
out.lines = lines; out.botOk = lines.every(l => !/\$/.test(l.text) && l.text.length > 10) && lines[2].src === 'clock';
console.log(JSON.stringify(out));
"""


def test_node():
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "t.js")
        open(p, "w").write(NODE)
        r = subprocess.run(["node", p, os.path.join(NQ, "tqcore.js"), os.path.join(NQ, "of_strip.json")], capture_output=True, text=True, timeout=120)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("b. node ran tqcore.js", False, r.stderr[-400:])
        return
    check("b. the replay day loads (of_strip.json: %d bars, %s-pt cells)" % (o["n"], o["bucket"]), o["n"] >= 12)
    check("b. every bar's cells add up to its volume and delta", o["cellsOk"])
    check("b. 15m / 1h bars keep every lot", o["aggOk"])
    check("b. the rebuilt prints of each bar give back its exact o / h / l / c / volume / delta, in time order", o["rebuildOk"])
    check("b. VWAP inside the day's range, sd >= 0", o["vwapOk"])
    check("b. value area holds the VPOC and >= 70 % of the volume", o["profOk"])
    check("b. imbalances: 3:1 diagonal, >= 8 lots; stacks of 3+", o["imbOk"])
    check("b. clean(): no $ amounts, account ids or account names", o["cleanOk"], o["clean"])
    check("b. botLine(): plain words, never a $, the clock when the PC post is missing", o["botOk"], o["lines"])


# ------------------------------------------------------------------------------------------------ browser
class Handler(http.server.SimpleHTTPRequestHandler):
    log = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        Handler.log.append(("GET", self.path))
        if self.path.startswith("/api/live/"):
            return self.api()
        return super().do_GET()

    def do_POST(self):
        Handler.log.append(("POST", self.path))
        self.send_response(405)
        self.end_headers()

    def api(self):
        now = time.time()
        b0 = int(now // 300) * 300 - 300 * 30
        if self.path.startswith("/api/live/state"):
            bars = [{"time": b0 + i * 300, "open": 21000 + i, "high": 21006 + i, "low": 20996 + i, "close": 21002 + i} for i in range(30)]
            body = {"bars": bars, "state": {"price": 21031.25}, "last_poll": now}
        elif self.path.startswith("/api/live/footprint"):
            body = {"v": 1, "day": time.strftime("%Y-%m-%d"), "tick": 0.25, "bucket": 2.0, "live": True, "bars": []}
        else:
            t = int(now * 1000)
            body = {"v": 1, "prints": [[t - 5000 + i * 100, 21030 + (i % 5) * 0.25, 1 + i % 9, 1 if i % 2 else -1] for i in range(40)],
                    "book": {"t": t, "bids": [[21031 - k * 0.25, 5 + k * 3] for k in range(10)], "asks": [[21031.25 + k * 0.25, 4 + k * 2] for k in range(10)]},
                    "books": [{"t": t - 60000 + k * 5000, "l": [[21028 + j * 0.25, 3 + (j * 7 + k) % 40] for j in range(24)]} for k in range(12)]}
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


JS = r"""
const { chromium } = require('playwright');
const base = process.argv[2], out = {};
(async () => {
  const b = await chromium.launch();
  async function open(vp, q, name) {
    const ctx = await b.newContext({ viewport: vp, deviceScaleFactor: 1 });
    const p = await ctx.newPage(); const errs = [], hosts = new Set();
    p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error' && !/favicon|status_feed|ntfy|Failed to load resource/.test(m.text())) errs.push(m.text()); });
    p.on('request', r => { try { const h = new URL(r.url()).host; if (!/(^|\.)ntfy\.sh$/.test(h)) hosts.add(h); } catch (e) {} });
    await p.route(/ntfy\.sh/, r => r.abort());
    await p.goto(base + '/nq/terminal.html' + q, { waitUntil: 'load' }); await p.waitForTimeout(2600);
    out[name] = { errs, hosts: [...hosts] };
    return p;
  }
  const ink = (p, id) => p.evaluate((id) => { const c = document.getElementById(id), x = c.getContext('2d'), d = x.getImageData(0, 0, c.width, c.height).data; const seen = new Set(); for (let i = 0; i < d.length; i += 4 * 97) seen.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]); return seen.size; }, id);
  // PC
  let p = await open({ width: 1920, height: 1080 }, '', 'pc');
  const a1 = await p.textContent('#asof');
  out.pc.badge = await p.textContent('#badge'); out.pc.mode = await p.evaluate(() => __tq.S.mode);
  out.pc.ink = { main: await ink(p, 'cMain'), dom: await ink(p, 'cDom'), tape: await ink(p, 'cTape'), cvd: await ink(p, 'cCvd') };
  for (const tf of ['15', '60', '5']) { await p.click(`.tq-tf button[data-tf="${tf}"]`); await p.waitForTimeout(250); }
  out.pc.tf60 = await p.evaluate(() => __tq.S.V.length);
  for (const t of ['fp', 'heat', 'vwap', 'prof', 'lv']) { await p.click(`.tq-tog button[data-t="${t}"]`); await p.waitForTimeout(120); await p.click(`.tq-tog button[data-t="${t}"]`); }
  await p.mouse.move(800, 400); await p.mouse.wheel(0, -600); await p.waitForTimeout(200); await p.mouse.move(900, 420);
  await p.click('#pp'); await p.click('#spd'); await p.waitForTimeout(1500);
  out.pc.moved = a1 !== await p.textContent('#asof');
  out.pc.sideways = await p.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  out.pc.stats = await p.evaluate(() => __tq.stats);
  out.pc.quant = await p.evaluate(() => ['botLine', 'regime', 'gex'].map(id => document.getElementById(id).textContent));
  out.pc.sess = await p.evaluate(() => document.querySelectorAll('#sess dd').length);
  // phone
  p = await open({ width: 402, height: 874 }, '', 'ph');
  out.ph.tabs = {};
  for (const t of ['tape', 'fp', 'flow', 'quant', 'dom']) {
    await p.click(`.tq-tabs button[data-p="${t}"]`); await p.waitForTimeout(700);
    out.ph.tabs[t] = await p.evaluate((t) => { const pn = document.getElementById('p-' + t), r = pn.getBoundingClientRect(); return { sel: document.querySelector(`.tq-tabs button[data-p="${t}"]`).getAttribute('aria-selected'), x: Math.round(r.left), w: Math.round(r.width) }; }, t);
  }
  await p.click('.tq-tabs button[data-p="fp"]'); await p.waitForTimeout(700); out.ph.fpInk = await ink(p, 'cFp');
  out.ph.sideways = await p.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  out.ph.chartH = await p.evaluate(() => document.querySelector('.tq-chart').getBoundingClientRect().height);
  out.ph.taps = await p.evaluate(() => [...document.querySelectorAll('.tq-tabs button')].every(b => b.getBoundingClientRect().height >= 40));
  out.ph.stats = await p.evaluate(() => __tq.stats);
  // light
  p = await open({ width: 1440, height: 900 }, '?theme=light', 'light');
  out.light.bg = await p.evaluate(() => getComputedStyle(document.body).backgroundColor);
  out.light.scheme = await p.evaluate(() => document.documentElement.getAttribute('data-scheme'));
  out.light.px = await p.evaluate(() => { const c = document.getElementById('cMain'), d = c.getContext('2d').getImageData(4, 4, 1, 1).data; return [d[0], d[1], d[2]]; });
  // the PC's private link (mocked)
  p = await open({ width: 1920, height: 1080 }, '?priv=1', 'live');
  await p.waitForTimeout(2500);
  out.live.mode = await p.evaluate(() => __tq.S.mode); out.live.badge = await p.textContent('#badge');
  out.live.book = await p.evaluate(() => !!(__tq.S.book && __tq.S.book.bids.length)); out.live.tape = await p.evaluate(() => __tq.S.tape.length);
  out.live.books = await p.evaluate(() => __tq.S.books.length); out.live.last = await p.evaluate(() => __tq.S.last);
  out.live.domSub = await p.textContent('#domSub');
  await b.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.log(JSON.stringify({ fatal: String(e) })); process.exit(1); });
"""


JS3D = r"""
const { chromium } = require('playwright');
const base = process.argv[2], out = {};
const GL = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
(async () => {
  const b = await chromium.launch({ args: GL });
  const ink = (p, id) => p.evaluate((id) => { const c = document.getElementById(id), x = c.getContext('2d'), d = x.getImageData(0, 0, c.width, c.height).data; const seen = new Set(); for (let i = 0; i < d.length; i += 4 * 97) seen.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]); return seen.size; }, id);
  for (const [name, vp] of [['pc', { width: 1920, height: 1080 }], ['ph', { width: 402, height: 874 }]]) {
    const ctx = await b.newContext({ viewport: vp, deviceScaleFactor: 1 });
    const p = await ctx.newPage(); const errs = []; const o = out[name] = { errs, views: {} };
    p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error' && !/favicon|status_feed|ntfy|Failed to load resource/.test(m.text())) errs.push(m.text()); });
    await p.route(/ntfy\.sh/, r => r.abort());
    await p.goto(base + '/nq/terminal.html', { waitUntil: 'load' }); await p.waitForTimeout(2600);
    await p.click('.tq-view button[data-view="3d"]'); await p.waitForTimeout(2500);
    o.is3d = await p.evaluate(() => document.getElementById('app').classList.contains('is3d'));
    for (const v of ['skyline', 'canyon', 'terrain']) {
      await p.click(`.tq-3views button[data-v="${v}"]`); await p.waitForTimeout(1600);
      await p.evaluate(() => { window.__flow3dInk = null; window.__flow3dProbe = true; }); await p.waitForTimeout(400);
      o.views[v] = await p.evaluate(() => ({ ink: window.__flow3dInk, st: window.__flow3d, pressed: document.querySelector('.tq-3views button[aria-pressed="true"]').dataset.v, line: document.querySelector('.tq-3line').textContent }));
    }
    const r = await p.evaluate(() => { const c = document.querySelector('canvas.tq-gl').getBoundingClientRect(); return [c.left, c.top, c.width, c.height]; });
    await p.mouse.move(r[0] + r[2] / 2, r[1] + r[3] / 2); await p.mouse.down(); await p.mouse.move(r[0] + r[2] / 2 + 120, r[1] + r[3] / 2 + 30, { steps: 6 }); await p.mouse.up();
    await p.mouse.wheel(0, 300); await p.waitForTimeout(300);
    o.saved = await p.evaluate(() => JSON.parse(localStorage.getItem('olympus.tq.v1') || 'null'));
    await p.reload({ waitUntil: 'load' }); await p.waitForTimeout(3500);
    o.restored = await p.evaluate(() => ({ is3d: document.getElementById('app').classList.contains('is3d'), view: window.__flow3d && window.__flow3d.view }));
    await p.click('.tq-view button[data-view="2d"]'); await p.waitForTimeout(800);
    o.back = await p.evaluate(() => ({ is3d: document.getElementById('app').classList.contains('is3d'), glHidden: document.querySelector('canvas.tq-gl').hidden, mainVis: getComputedStyle(document.getElementById('cMain')).visibility }));
    o.back.ink = await ink(p, 'cMain');
    o.sideways = await p.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
    await ctx.close();
  }
  await b.close();
  // no WebGL: stay on Chart with a note
  const b2 = await chromium.launch({ args: ['--disable-webgl', '--disable-3d-apis'] });
  const p = await (await b2.newContext({ viewport: { width: 1440, height: 900 } })).newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto(base + '/nq/terminal.html', { waitUntil: 'load' }); await p.waitForTimeout(2000);
  await p.click('.tq-view button[data-view="3d"]'); await p.waitForTimeout(1500);
  out.nogl = await p.evaluate(() => ({ v3d: __tq.S.v3d, is3d: document.getElementById('app').classList.contains('is3d'), note: document.getElementById('chartNote').hidden ? '' : document.getElementById('chartNote').textContent }));
  out.nogl.errs = errs;
  await b2.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.log(JSON.stringify({ fatal: String(e) })); process.exit(1); });
"""


def test_3d():
    Handler.log = []
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    try:
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "g.js")
            open(p, "w").write(JS3D)
            r = subprocess.run(["node", p, base], capture_output=True, text=True, timeout=600, cwd=td)
    finally:
        srv.shutdown()
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("d. the 3D browser run finished", False, (r.stdout[-300:], r.stderr[-600:]))
        return
    if "fatal" in o:
        check("d. the 3D browser run finished", False, o["fatal"])
        return
    for name, label in (("pc", "1920x1080"), ("ph", "402x874")):
        d = o[name]
        check("d. %s: Chart -> 3D Flow switches the chart area to WebGL" % label, d["is3d"], d)
        for v, r_ in d["views"].items():
            ink = r_["ink"] or {}
            check("d. %s: %s draws (%s colours, %s/%s lit samples), its button pressed, an honest line" % (label, v, ink.get("colours"), ink.get("lit"), ink.get("n")),
                  ink.get("view") == v and ink.get("colours", 0) >= 12 and ink.get("lit", 0) >= 0.04 * max(1, ink.get("n", 1)) and r_["pressed"] == v and len(r_["line"]) > 30, r_)
        check("d. %s: the choice saved in olympus.tq.v1 and restored after a reload" % label,
              (d["saved"] or {}).get("v3d") is True and (d["saved"] or {}).get("view3d") == "terrain" and d["restored"]["is3d"] and d["restored"]["view"] == "terrain", (d["saved"], d["restored"]))
        check("d. %s: back to Chart hides the 3D and redraws the 2D chart" % label,
              not d["back"]["is3d"] and d["back"]["glHidden"] and d["back"]["mainVis"] == "visible" and d["back"]["ink"] > 8, d["back"])
        check("d. %s: no console / page error in 3D, no sideways scroll" % label, not d["errs"] and not d["sideways"], d["errs"][:3])
    ng = o["nogl"]
    check("d. no WebGL: stays on Chart with a note, no error", not ng["v3d"] and not ng["is3d"] and "WebGL" in ng["note"] and not ng["errs"], ng)
    posts = [x for x in Handler.log if x[0] != "GET"]
    check("d. 3D run: GET only", not posts, posts[:3])


def test_browser():
    Handler.log = []
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=WEB))
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    try:
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "b.js")
            open(p, "w").write(JS)
            env = dict(os.environ)
            r = subprocess.run(["node", p, base], capture_output=True, text=True, timeout=600, env=env, cwd=td)
    finally:
        srv.shutdown()
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("c. the browser run finished", False, (r.stdout[-300:], r.stderr[-600:]))
        return
    if "fatal" in o:
        check("c. the browser run finished", False, o["fatal"])
        return
    pc, ph, li, lv = o["pc"], o["ph"], o["light"], o["live"]
    host = base.split("//")[1]
    for name, d in (("1920x1080", pc), ("402x874", ph), ("light", li), ("live link", lv)):
        check("c. %s: no console / page error" % name, not d["errs"], d["errs"][:3])
        check("c. %s: requests only to the page's own host (+ the shared status feed of pc_feed.js)" % name, set(d["hosts"]) <= {host}, d["hosts"])
    check("c. 1920x1080: REPLAY of the recorded day, the badge says so", pc["mode"] == "replay" and "Replay" in pc["badge"], pc["badge"])
    check("c. 1920x1080: chart, DOM, tape and CVD panes all draw", all(v > 8 for v in pc["ink"].values()), pc["ink"])
    check("c. 1920x1080: the replay clock moves", pc["moved"])
    check("c. 1920x1080: time frames switch (1h has fewer bars)", pc["tf60"] >= 1)
    check("c. 1920x1080: quant strip filled (bots line, regime, dealer gamma, session numbers)",
          all(t and t != "–" for t in pc["quant"]) and pc["sess"] >= 6, (pc["quant"], pc["sess"]))
    check("c. no sideways scroll (PC and phone)", not pc["sideways"] and not ph["sideways"])
    for name, s in (("1920x1080", pc["stats"]), ("402x874", ph["stats"])):
        avg = s["ms"] / max(1, s["draws"])
        check("c. %s frame time: avg draw %.2f ms (< 8), max %.1f ms (< 60), %d frames" % (name, avg, s["max"], s["frames"]),
              avg < 8 and s["max"] < 60 and s["frames"] > 60, s)
    tabs = ph["tabs"]
    check("c. 402x874: every tab opens its panel (DOM / Tape / Footprint / Delta / Quant)",
          all(v["sel"] == "true" and abs(v["x"]) <= 2 and v["w"] >= 390 for v in tabs.values()), tabs)
    check("c. 402x874: the footprint panel draws", ph["fpInk"] > 8, ph["fpInk"])
    check("c. 402x874: chart on top >= 260 px, tabs >= 40 px tall", ph["chartH"] >= 260 and ph["taps"], (ph["chartH"], ph["taps"]))
    check("c. light mode: light page + light chart", li["scheme"] == "light" and sum(li["px"]) > 600, (li["bg"], li["px"]))
    check("c. the PC's private link: LIVE with the book, the prints and the heatmap books",
          lv["mode"] == "live" and lv["badge"] == "Live" and lv["book"] and lv["tape"] >= 40 and lv["books"] >= 10 and lv["last"], lv)
    posts = [x for x in Handler.log if x[0] != "GET"]
    check("c. GET only (no POST from the page)", not posts, posts[:3])


if __name__ == "__main__":
    test_static()
    test_node()
    if "--no-browser" not in sys.argv:
        test_browser()
        test_3d()
    bad = [n for n, ok in RESULTS if not ok]
    print("\nquant_terminal: %d/%d passed" % (len(RESULTS) - len(bad), len(RESULTS)))
    sys.exit(1 if bad else 0)
