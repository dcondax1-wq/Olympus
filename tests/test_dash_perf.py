"""THE PERFORMANCE ROOM (DASH v5 lane "perf", 2026-12-03): tools/web_public/nq/x-perf.js / x-perf.css / lab-perf.html (+ x-perf.fixture.json).

  a. static: textContent only (no innerHTML / eval / sends), OLYMPUS NIGHT colours (no cyan / brown / olive), reduced motion, no account id
     field (a4) or BLITZ read into the view, the fixture says demo: true
  b. node (window.NQX.perf.core): merge of the live feeds (week_review + trades.json + the PC's fills) with no double count, paper / backtest /
     BLITZ never live, the stats (PF, max DD, expectancy, $/month, trades/week), equity + drawdown, Mon-Fri calendar, splits, R histogram,
     the verdict (judged in R, the < 30 trades warning), junk never throws
  c. browser 390x844 + 1440x900, lab-perf.html ?demo=1 and the real feeds: DEMO banner only in demo, every section, scrub + calendar tap,
     account tabs, no sideways scroll, no page error, GET only, taps >= 44 px, black background, no NaN / undefined, no account id;
     no data at all -> the DEMO fallback says the live files did not load
Screenshots (390 px, dsf 2): python -X utf8 -m tests.test_dash_perf --shots  -> research/handoff/2026-12-03/dash/perf/
Run: python -X utf8 -m tests.test_dash_perf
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
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash6", "perf")
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def static():
    for f in ("x-perf.js", "x-perf.css", "lab-perf.html"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest|localStorage", src))
        check(f"a. {f}: no cyan / brown / olive", not re.search(r"#0ff\b|#00ffff|\bcyan\b|#8b4513|olive|brown", src, re.I))
    js = open(os.path.join(NQ, "x-perf.js"), encoding="utf-8").read()
    check("a. x-perf.js: Safari 16 safe (no ?. / ?? / class fields)", not re.search(r"\?\.[a-zA-Z_(\[]|\?\?", js))
    check("a. x-perf.js: never reads the account-id field (a4) or names BLITZ in the view", ".a4" not in js and "'a4'" not in js and "BLITZ" not in js.split("/* ===")[0].split("HIDE")[0])
    check("a. x-perf.js: exposes NQX.perf.mount + core", "NQX.perf = { mount: mount, core: core }" in js)
    css = open(os.path.join(NQ, "x-perf.css"), encoding="utf-8").read()
    check("a. x-perf.css: the palette (#000, #9d59ee, #4baff1, #77db89) + reduced motion + 44 px taps",
          all(c in css for c in ("#000", "#9d59ee", "#4baff1", "#77db89")) and "prefers-reduced-motion" in css and "min-height: 44px" in css)
    check("a. v7 budget: x-perf.js <= 140 KB (3D lane), x-perf.css <= 32 KB, never its own WebGL context (only NQX.gl.view)",
          os.path.getsize(os.path.join(NQ, "x-perf.js")) <= 140000 and os.path.getsize(os.path.join(NQ, "x-perf.css")) <= 32000
          and not re.search(r"getContext|WebGLRenderer|new THREE", js) and "G.view(" in js)
    fx = json.load(open(os.path.join(NQ, "x-perf.fixture.json"), encoding="utf-8"))
    check("a. fixture: demo: true + EXAMPLE note", fx.get("demo") is True and "EXAMPLE" in fx.get("note", ""))
    raw = open(os.path.join(NQ, "x-perf.fixture.json"), encoding="utf-8").read()
    check("a. fixture: no account id / email / BLITZ", not re.search(r"MFFU[A-Z]{2,}\d{3,}|@[a-z0-9-]+\.[a-z]{2,}|blitz|\"a4\"", raw, re.I))


NODE = r"""
const C = require(process.argv[1]), out = {};
const T = (o) => Object.assign({ src: 'live', acct: 'zlarior', ak: 'z50k', bot: 'LIT', side: 'LONG', k: 'STOP', q: 1 }, o);
const ts = (d, hm) => Math.floor(Date.parse(d + 'T' + hm + ':00-05:00') / 1000);
const tj = { trades: [
  T({ day: '2026-11-02', hm: '03:00', t: ts('2026-11-02', '03:00'), xt: ts('2026-11-02', '03:30'), usd: -400, r: -1 }),
  T({ day: '2026-11-03', hm: '09:00', t: ts('2026-11-03', '09:00'), xt: ts('2026-11-03', '10:00'), usd: 1200, r: 3 }),
  T({ acct: 'atlas', ak: 'atlas25f', a4: '9999', bot: 'ATLAS', day: '2026-11-04', hm: '04:00', t: ts('2026-11-04', '04:00'), xt: ts('2026-11-04', '04:10'), usd: -200, r: -1 }),
  T({ src: 'paper', day: '2026-11-05', t: ts('2026-11-05', '03:00'), usd: 5000, r: 8 }),
  T({ src: 'live', acct: 'blitz', ak: 'acctc', day: '2026-11-05', t: ts('2026-11-05', '03:00'), usd: 9000, r: 8 }),
  T({ src: 'backtest', day: '2026-06-01', t: ts('2026-06-01', '03:00'), usd: -800, r: -1 }),
  T({ src: 'backtest', day: '2026-06-02', t: ts('2026-06-02', '03:00'), usd: 1600, r: 2 }),
  T({ src: 'backtest', bot: 'ATLAS', acct: 'atlas', day: '2026-06-02', t: ts('2026-06-02', '04:00'), usd: 900, r: 2 })] };
const wr = { today: '2026-11-07', built_t: ts('2026-11-07', '16:00'), weeks: [{ accounts: [
  { id: 'z50k', trades: [{ day: '2026-11-03', in_t: ts('2026-11-03', '09:00'), in_hm: '09:00', out_hm: '10:00', usd: 1200, r: 3, mode: 'live' },
                         { day: '2026-11-06', in_t: ts('2026-11-06', '10:00'), in_hm: '10:00', out_hm: '10:20', usd: -300, r: -1, mode: 'live' },
                         { day: '2026-11-06', in_t: ts('2026-11-06', '11:00'), in_hm: '11:00', out_hm: '11:20', usd: 777, r: 2, mode: 'paper' }] },
  { id: 'acctrb1', trades: [{ day: '2026-11-06', in_t: ts('2026-11-06', '09:00'), usd: 4444, r: 4, mode: 'live' }] }] }] };
const lite = { at: { t: ts('2026-11-07', '12:00'), a: [{ id: 'atlas', tr: [[ts('2026-11-04', '04:00'), ts('2026-11-04', '04:10'), -1, 1, 0, 0, 0, 'STOP', -200, -1],
  [ts('2026-11-07', '09:30'), ts('2026-11-07', '09:35'), 1, 1, 0, 0, 0, 'x', 0, 0], [ts('2026-11-05', '10:00'), ts('2026-11-05', '11:00'), 1, 2, 0, 0, 0, 'TARGET', 600, 2.5], [ts('2026-11-08', '18:30'), ts('2026-11-08', '18:40'), 1, 1, 0, 0, 0, 'STOP', -50, -1]] }] } };
const R = C.room({ trades: tj, wr, lite, edge: { built: '2026-11-07T12:00:00Z', bots: { lit: { sessions: 40, tpw: 2, win: 50, pf: 3, usd_month: 3000 } } } }, { now: ts('2026-11-08', '12:00') });
out.days = R.all.map((t) => t.acct + ' ' + t.day + ' ' + t.usd);
out.s = R.stats; out.eq = R.equity.map((p) => [p.day, p.cum, p.dd]);
out.months = R.months.map((m) => [m.label, m.usd, m.n, m.weeks.length, m.weeks[0].filter(Boolean)[0].day]);
out.bot = R.splits.acct; out.botTag = R.splits.bot.map((x) => [x.key, x.n]);
const lite2 = { board: { trades: [{ acct: 'lit', entry_t: ts('2026-11-05', '03:00'), usd: 100, src: 'live' }] }, at: { t: 1, a: [{ id: 'mffu50k_eval', tr: [[ts('2026-11-05', '03:00'), ts('2026-11-05', '03:20'), 1, 1, 0, 0, 0, 'TARGET', 100, 1]] },
  { id: 'b25k_2', tr: [[ts('2026-11-05', '03:00'), ts('2026-11-05', '03:20'), 1, 1, 0, 0, 0, 'TARGET', 100, 1]] }] } };
out.tag2 = C.room({ lite: lite2 }).all.map((t) => t.acct + ':' + t.bot); out.dow = R.splits.dow.map((x) => [x.key, x.n, x.usd]); out.hour = R.splits.hour.map((x) => [x.key, x.n]);
out.hist = R.hist.live.bins.map((b) => b.n); out.bth = R.hist.bt.n;
out.bots = R.bots.map((b) => [b.bot, b.live.n, b.bt.n, b.verdict.word, b.verdict.early, !!b.verdict.warn, b.ref.map((r) => r.label)]);
out.src = R.sources.map((s) => [s.name, s.n, s.to, s.age, s.built]);
out.filt = C.room({ trades: tj, wr, lite }, { acct: 'atlas25' }).stats;
out.mins = R.stats.avgMins;
out.money = [C.money(1234.5, true), C.money(-12.5), C.money(0), C.money(NaN), C.fmtR(-1.034), C.fmtR(6.6)];
out.v = [C.verdict({ n: 40, avgR: 0.9, nR: 40 }, { n: 100, avgR: 0.8, sdR: 2 }).word, C.verdict({ n: 40, avgR: 2, nR: 40 }, { n: 100, avgR: 0.8, sdR: 2 }).word,
  C.verdict({ n: 40, avgR: -0.5, nR: 40 }, { n: 100, avgR: 0.8, sdR: 2 }).word, C.verdict({ n: 0 }, {}).word, C.verdict({ n: 40, avgR: 0.9, nR: 40 }, { n: 100, avgR: 0.8, sdR: 2 }).early];
let junk = 'ok';
try { for (const j of [null, 1, 'x', [], {}, { trades: 5 }, { trades: { trades: [null, 1, { src: 'live' }] }, wr: { weeks: [null, { accounts: 7 }] }, lite: { at: { a: [{ id: 'z50k', tr: [null, [1]] }] } } }])
  { const r = C.room(j); if (!r || !Array.isArray(r.all)) junk = 'bad'; } } catch (e) { junk = String(e); }
out.junk = junk;
const tsE = (d, hm) => Math.floor(Date.parse(d + 'T' + hm + ':00-05:00') / 1000);
const gapSrc = { trades: { upto: { live_lit: '2026-11-18' }, trades: [T({ day: '2026-11-17', t: tsE('2026-11-17', '03:00'), usd: 100, r: 1 })] },
  lite: { at: { t: tsE('2026-11-30', '12:00'), a: [{ id: 'atlas', tr: [[tsE('2026-11-27', '10:00'), tsE('2026-11-27', '10:30'), 1, 1, 0, 0, 0, 'TARGET', 200, 2]] }] } } };
out.gaps = C.room(gapSrc).gaps;
out.short = C.room({ trades: gapSrc.trades, lite: { at: { t: tsE('2026-11-30', '12:00'), a: [gapSrc.lite.at.a[0], { id: 'mffu50k_eval', tr: [] }, { id: 'rapid', tr: [[tsE('2026-11-27', '10:00'), tsE('2026-11-27', '10:30'), 1, 1, 0, 0, 0, 'x', 5, 1]] }] } } }).gaps;
out.merge = C.collect({ wr: { today: '2026-11-27', weeks: [{ accounts: [{ id: 'z50k', trades: [{ day: '2026-11-27', in_t: tsE('2026-11-27', '10:10'), in_hm: '10:10', usd: 304.1, r: 1.93, side: 'LONG', bot: 'ATLAS', mode: 'live' }] }] }] },
  lite: { at: { t: 1, a: [{ id: 'rapid', tr: [[tsE('2026-11-27', '10:10'), tsE('2026-11-27', '10:25'), 1, 1, 0, 0, 0, 'TARGET', 304.1, null]] }] } } }).live.map((t) => [t.acct, t.bot, t.r, t.usd]);
out.nogap = C.room({ trades: gapSrc.trades, wr: { today: '2026-11-30', weeks: [{ key: '2026-11-16', accounts: [] }] }, lite: gapSrc.lite }).gaps;
console.log(JSON.stringify(out));
"""


def node():
    try:
        p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "x-perf.js")], capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        print("SKIP b. node not installed")
        return
    if p.returncode:
        check("b. node runs", False, p.stderr[-600:])
        return
    o = json.loads(p.stdout)
    check("b. merge: 6 live trades (a Sunday 18:30 fill = Monday's CME day), no double count (book + ledger + PC fills), paper / backtest / BLITZ / keep-alive out",
          o["days"] == ["z50k 2026-11-02 -400", "z50k 2026-11-03 1200", "atlas25 2026-11-04 -200", "atlas25 2026-11-05 600", "z50k 2026-11-06 -300", "atlas25 2026-11-09 -50"], o["days"])
    s = o["s"]
    check("b. stats: net, wins, PF, avg win / loss, expectancy, max DD, best / worst day",
          s["n"] == 6 and s["net"] == 850 and s["wins"] == 2 and s["losses"] == 4 and s["pf"] == 1.89 and s["avgWin"] == 900 and s["avgLoss"] == -237.5
          and s["exp"] == 141.67 and s["maxDD"] == -400 and s["best"] == {"day": "2026-11-03", "usd": 1200} and s["worst"] == {"day": "2026-11-02", "usd": -400}, s)
    check("b. stats: span first to last day (Nov 2-9 = 8 days), trades/week, $/month, avg R, avg time in trade",
          s["spanDays"] == 8 and s["perWeek"] == 5.25 and s["perMonth"] == round(850 / (8 / 30.4375)) and s["avgR"] == 0.25 and o["mins"] == round((30 + 60 + 10 + 60 + 20 + 10) / 6), s)
    check("b. equity: cumulative $ + drawdown per day", o["eq"] == [["2026-11-02", -400, -400], ["2026-11-03", 800, 0], ["2026-11-04", 600, -200], ["2026-11-05", 1200, 0], ["2026-11-06", 900, -300], ["2026-11-09", 850, -350]], o["eq"])
    check("b. calendar: Nov 2026 Mon-Fri grid, month total", o["months"] == [["Nov 2026", 850, 6, 5, "2026-11-02"]], o["months"])
    check("b. splits: by account, weekday (Mon-Fri), hour (ET)",
          [x["key"] for x in o["bot"]] == ["atlas25", "z50k"] and o["dow"] == [["Mon", 2, -450], ["Tue", 1, 1200], ["Wed", 1, -200], ["Thu", 1, 600], ["Fri", 1, -300]]
          and o["hour"] == [[3, 1], [4, 1], [9, 1], [10, 2], [18, 1]], (o["bot"], o["dow"], o["hour"]))
    check("b. bot split by the trade's own tag (combo accounts untagged without one); PC fill tagged by the board's lit book on the 50K only",
          o["botTag"] == [["LIT", 2], ["ATLAS", 3], ["?", 1]] and o["tag2"] == ["z50k:LIT", "z25k2:?"], (o["botTag"], o["tag2"]))
    check("b. R histogram: -1R x4, 3R bucket x2 (2.5R + 3R); backtest kept apart", o["hist"] == [4, 0, 0, 0, 2, 0, 0, 0, 0, 0] and o["bth"] == 3, o["hist"])
    check("b. live vs backtest per bot: LIT 3 live / 2 bt, ATLAS 2 / 1, early read + warning under 30, published refs (edge check)",
          o["bots"][0][:3] == ["LIT", 2, 2] and o["bots"][1][:3] == ["ATLAS", 3, 1] and o["bots"][0][4] is True and o["bots"][0][5] is True
          and o["bots"][0][6] == ["Edge check, last 40 sessions"] and o["bots"][1][6] == ["Backtest 2026 (research)"], o["bots"])
    check("b. verdict in R: on track / above / below / no trades; 40 trades = not early", o["v"] == ["on track", "above", "below", "no trades", False], o["v"])
    check("b. sources with counts + age", [x[1] for x in o["src"]] == [2, 3, 3, None] and o["src"][0][3] == "20 h old" and o["src"][0][4] == "updated Nov 7" and o["src"][3][4] == "updated Nov 7", o["src"])
    check("b. account filter: ATLAS only", o["filt"]["n"] == 3 and o["filt"]["net"] == 350, o["filt"])
    check("b. money / R words", o["money"] == ["+$1,235", "−$12.50", "$0", "–", "−1.03R", "+6.60R"], o["money"])
    check("b. coverage: a stretch no source covers is a gap (ledger to Nov 18, PC fills from Nov 27 = Nov 19-26); the weekly book closes it",
          o["gaps"] == [["2026-11-19", "2026-11-26"]] and o["nogap"] == [] and o["short"] == [["2026-11-19", "2026-11-26"]], (o["gaps"], o["nogap"]))
    check("b. one list with Journal: a book row with the same minute + side + $ as a PC fill on another account = one trade, on the fill's account, keeping the book's bot tag and R",
          o["merge"] == [["rapid", "ATLAS", 1.93, 304.1]], o["merge"])
    check("b. red team: junk feeds never throw", o["junk"] == "ok", o["junk"])


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


READ = r"""() => { const q = (s) => [...document.querySelectorAll(s)];
  const small = q('a,button,summary').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).map((e) => e.className + ':' + e.textContent.trim().slice(0, 20));
  return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor,
    demo: q('.xp-demo').map((e) => e.textContent), parts: ['.xp-terr', '.xp-beaconcard', '.xp-streamcard', '.xp-heatcard', '.xp-gauges', '.xp-more', '.xp-foot'].filter((s) => document.querySelector(s)),
    big: document.querySelector('.xp-terr .xp-odo') ? document.querySelector('.xp-terr .xp-odo').getAttribute('aria-label') : (document.querySelector('.xp-terr .x-big__usd') || {}).textContent || null, kit: !!document.querySelector('.xp-terr.xp-kit'),
    tiles: q('.xp-gauge .xp-gk').map((e) => e.textContent.trim()), gv: q('.xp-gauge .xp-gv').map((e) => e.getAttribute('data-v')), huds: q('.xp-holo .xp-brk, .x-holo, .x-card .x-hud').length, rings: q('.xp-stream').length, pills: q('.xp-hc.up, .xp-hc.dn').length, beam: !!document.querySelector('.xp-beam'),
    months: q('.xp-tpil, .xp-tstage.xp-3d').length, ages: q('.xp-age, .x-age').length, early: q('.xp-early').length, poster: !!document.querySelector('.xp-poster'),
    tabs: q('.xp-tab').map((e) => e.textContent), webgl: q('.xp canvas').filter((c) => !c.closest('.nqgl-view')).length, glview: !!document.querySelector('.xp-stage.nqgl-view'), foot: (document.querySelector('.xp-foot') || {}).textContent,
    words: (() => { const c = (document.querySelector('.xp') || document.body).cloneNode(true); c.querySelectorAll('.xp-odo').forEach((o) => { o.textContent = o.getAttribute('aria-label'); }); c.querySelectorAll('.xp-micro, .x-micro, [aria-hidden=true]').forEach((o) => o.remove()); document.body.appendChild(c); const n = c.innerText.split(/\s+/).filter(Boolean).length; c.remove(); return n; })(), small, text: document.body.innerText }; }"""


def browser(shots=False):
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"SKIP c. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    out = {}
    if shots:
        os.makedirs(SHOTS, exist_ok=True)
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, hgt, qs, kill in (("demo-390", 390, 844, "?demo=1", False), ("demo-1440", 1440, 900, "?demo=1", False),
                                           ("real-390", 390, 844, "", False), ("nodata-390", 390, 844, "", True)):
                ctx = br.new_context(viewport={"width": w, "height": hgt}, device_scale_factor=2 if shots and w == 390 else 1)
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("console", lambda m, errs=errs, kill=kill: errs.append("console: " + m.text) if m.type == "error" and "ntfy" not in m.text and not (kill and "404" in m.text) else None)
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url or "fonts.googleapis.com" in r.url or "fonts.gstatic.com" in r.url)) else None)
                for dz in ("x-design.css", "x-design.js", "x-icons.js", "x-gl.css", "x-gl.js"):      # the design lane's kit is not on this branch: an empty stand-in when absent
                    if not os.path.exists(os.path.join(NQ, dz)):
                        pg.route("**/" + dz + "*", lambda route, req=None, ct=("text/css" if dz.endswith("css") else "text/javascript"): route.fulfill(status=200, body="", content_type=ct))
                if kill:
                    for pat in ("**/trades.json", "**/week_review.json", "**/edge.json"):
                        pg.route(pat, lambda route: route.fulfill(status=404, body="no"))
                pg.goto(base + "/nq/lab-perf.html" + qs, wait_until="domcontentloaded")
                H = "[...document.querySelectorAll('.xp > [data-xp]')].reduce((a, e) => a + e.getBoundingClientRect().height, 0)"
                h0 = pg.evaluate(H)
                pg.wait_for_selector(".xp-foot", timeout=20000)
                pg.wait_for_timeout(1200)
                o = pg.evaluate(READ)
                o["h0"], o["h1"] = h0, pg.evaluate(H)
                if shots and w == 390 and name.startswith("demo"):
                    pg.screenshot(path=os.path.join(SHOTS, "demo-top.png"))
                if not kill:
                    box = pg.locator(".xp-tstage").bounding_box()
                    pg.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.6)
                    o["scrub"] = pg.evaluate("document.querySelector('.xp-terr .xp-read').textContent")
                    hb = pg.locator(".xp-heat").bounding_box()
                    pg.mouse.click(hb["x"] + hb["width"] * 0.2, hb["y"] + hb["height"] * 0.3)
                    o["heatread"] = pg.evaluate("document.querySelector('.xp-heatcard .xp-read').textContent")
                    pg.click(".xp-moresum")
                    pg.wait_for_selector(".xp-morebox .xp-cal", timeout=5000)
                    pg.locator(".xp-cc.up, .xp-cc.dn").first.click()
                    o["cal"] = pg.evaluate("document.querySelector('.xp-morebox .xp-card .xp-read').textContent")
                    o["moreParts"] = pg.evaluate("[...document.querySelectorAll('.xp-morebox .xp-h')].map((e) => e.textContent)")
                    if shots and w == 390 and name.startswith("demo"):
                        pg.screenshot(path=os.path.join(SHOTS, "demo-full.png"), full_page=True)
                    if len(o["tabs"]) > 1:
                        pg.locator(".xp-tab").nth(2).click()
                        pg.wait_for_timeout(100)
                        o["tabbed"] = pg.evaluate("[(document.querySelector('.xp-tab.on')||{}).textContent, (document.querySelector('.xp-big-l')||{}).textContent]")
                    o["side2"] = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                o["errs"], o["sends"] = errs, sends
                out[name] = o
                ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        check(f"c. {k}: no sideways scroll (also with Details open), no page / console error, GET only, taps >= 44 px, black background, no NaN / undefined / account id",
              v["side"] <= 0 and v.get("side2", 0) <= 0 and not v["errs"] and not v["sends"] and not v["small"] and ("rgb(0, 0, 0)" in v["bg"] or (v["glview"] and v["bg"] == "rgba(0, 0, 0, 0)"))
              and not re.search(r"NaN|undefined|Infinity", v["text"]) and not re.search(r"MFFU[A-Z]{2,}\d{3,}|601[6-9]\b|6020\b|BLITZ", v["text"]),
              (v["side"], v.get("side2"), v["errs"], v["sends"], v["small"], v["bg"]))
        check(f"c. {k}: no canvas of its own: the shared x-gl view draws the ribbon, else the 2D poster", v["webgl"] == 0 and (v["poster"] or v["glview"]), (v["webgl"], v["poster"], v["glview"]))
    parts = [".xp-terr", ".xp-beaconcard", ".xp-streamcard", ".xp-heatcard", ".xp-gauges", ".xp-more", ".xp-foot"]
    for k in ("demo-390", "demo-1440"):
        d = out[k]
        check(f"c. {k}: DEMO chip, terrain (net $ hero, pillars) + month beacon + bot streams + win/loss heat + 5 gauges + Details, 4 accounts + All tabs, age chip, scrub + calendar tap read out",
              d["demo"] and "DEMO" in d["demo"][0] and d["parts"] == parts and d["tiles"] == ["PF", "Win", "Avg $", "Max DD", "$ / month"] and all(d["gv"]) and d["huds"] >= 4
              and d["rings"] >= 2 and d["pills"] >= 3 and d["beam"] and d["months"] >= 1 and d["ages"] >= 1
              and d["tabs"] == ["All", "Zlarior 50K", "ATLAS 25K", "Rapid EOD 25K", "Zlarior 25K #2"] and d["scrub"] and "$" in d["scrub"] and "ET" in d["scrub"] and "ET" in d["heatread"] and "ET" in d["cal"]
              and d["moreParts"] == ["Daily P&L calendar", "Where the money comes from", "R-multiple spread", "Live vs backtest"] and d["tabbed"][0] == "ATLAS 25K", d)
    check("c. v8: the first view stays short (<= 180 words before Details across 5 cards, HUD micro-labels excluded)", out["demo-390"]["words"] <= 180, out["demo-390"]["words"])
    rr = out["real-390"]
    check("c. no big layout jump: the placeholders at mount hold about the final height (here no PC feed / kit: within 300 px; the real page with kit + PC feed measured 5 px)", rr["h0"] > 1000 and abs(rr["h1"] - rr["h0"]) <= 300, (rr["h0"], rr["h1"]))
    r = out["real-390"]
    with open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8") as f:   # 'small sample' shows under 30 closed live trades (x-perf.js MIN_N), not after
        live_n = sum(t.get("src") == "live" for t in json.load(f)["trades"])
    check("c. real feeds: no DEMO chip, a real net $, every part, the early-read line, sources with age",
          not r["demo"] and re.match(r"^[+\u2212]?\$[\d,.]+$", r["big"] or "") and r["parts"] == parts and r["early"] == (1 if live_n < 30 else 0) and ("small sample" in r["text"]) == (live_n < 30) and "updated " in r["foot"], (r["demo"], r["big"], r["parts"], r["foot"]))
    n = out["nodata-390"]
    check("c. no live files: falls back to the fixture and says the live files did not load", n["demo"] and "did not load" in n["demo"][0], n["demo"])


def main() -> int:
    static()
    node()
    if "--no-browser" not in sys.argv:
        browser(shots="--shots" in sys.argv)
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
