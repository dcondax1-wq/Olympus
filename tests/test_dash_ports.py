"""DASH v6 lane "ports": the DATA PORTS section (nq/x-ports.js core + x-ports-view.js + .css, lab nq/lab-ports.html). No network: the PC post is handed in.

    python -X utf8 -m tests.test_dash_ports [--shots]

  a. truth on the site's REAL files with the clock pinned to Thu 2026-12-03 10:00 ET: trades.json STALE with its date (Nov 18),
     the brief + liquidity map STALE (Dec 1), the VIX / regime / bias port STALE with the regime part dated Nov 27, nothing green
     without a date; the header score counts only LIVE ports
  b. the stream ports: a PC post 5 min old = LIVE, 2 h = LATE, 5 h = STALE, none = DOWN; NinjaTrader closed = DOWN,
     connect-on-startup off = CHECK (as pchealth_core); trading-day maths over a weekend + the Thanksgiving closure
  c. browser 390 x 844 (+ 1440): no BLITZ / acctc / 6+ digit id on screen even when the post carries them, no sideways scroll,
     no console error, GET only; reduced motion = no SVG pulses; tap opens "what it feeds / why"
  d. static: no innerHTML, OLYMPUS NIGHT colours only (no cyan / brown / olive)
  --shots: research/handoff/2026-12-03/dash6/ports/*.png (deviceScaleFactor 2)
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
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash6", "ports")
HOME_FX = os.path.join(ROOT, "tests", "fixtures", "truth", "site", "home.json")
NOW = 1796310000000          # Thu 2026-12-03 10:00 ET (15:00 UTC)
FAILS: list = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(info)[:500]}"))
    if not ok:
        FAILS.append(name)


def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Q, directory=WEB)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


JS = r"""
const { chromium } = require('playwright');
const [base, now, homeFx, shots] = process.argv.slice(1);
const out = {};
(async () => {
  const b = await chromium.launch();
  async function page(vw, vh, opts) {
    const ctx = await b.newContext({ viewport: { width: vw, height: vh }, deviceScaleFactor: shots ? 2 : 1, reducedMotion: (opts && opts.reduced) ? 'reduce' : 'no-preference' });
    const p = await ctx.newPage(), errs = [], methods = [];
    p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('pageerror', (e) => errs.push(String(e)));
    p.on('request', (r) => methods.push(r.method()));
    await p.route('**/home.json', (r) => r.fulfill({ path: homeFx, contentType: 'application/json' }));
    await p.route(/ntfy\.sh/, (r) => r.fulfill({ status: 200, contentType: 'application/x-ndjson', body: '' }));
    return { p, errs, methods };
  }
  const fresh = (age, extra) => Object.assign({ kind: 'le-live', t: +now / 1000 - age, reporter: { t: +now / 1000 - age }, ck: { srv: 1, nt: [1, 1, 1] } }, extra || {});
  // a: real files, pinned clock
  {
    const { p, errs, methods } = await page(390, 844);
    await p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now, { waitUntil: 'load' });
    await p.waitForSelector('.xp-port');
    await p.waitForTimeout(500);
    out.a = await p.evaluate(() => window.__ports.ports().map((x) => ({ id: x.id, state: x.state, label: x.label, value: x.value, parts: x.parts || null })));
    out.a_head = await p.evaluate(() => { const h = document.querySelector('.xp-head').cloneNode(true), n = h.querySelector('.xp-score-n'); n.textContent = n.getAttribute('data-n'); return h.textContent; });
    out.a_errs = errs; out.a_methods = [...new Set(methods)];
    out.a_scroll = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    // tap: the trades port opens what it feeds + why
    await p.click('.xp-port[data-port="trades"] .xp-port-btn');
    out.a_more = await p.textContent('.xp-port[data-port="trades"] .xp-more');
    out.a_more_hidden = await p.evaluate(() => document.querySelector('.xp-port[data-port="trades"] .xp-more').hidden);
    out.a_pulses = await p.evaluate(() => document.querySelectorAll('animateMotion').length);
    await p.waitForFunction(() => !(window.NQX.gl && window.NQX.gl.view) || document.querySelector('.xp-gl'), null, { timeout: 6000 }).catch(() => null);
    out.a_gl = await p.evaluate(() => ({ gl: !!(window.NQX.gl && window.NQX.gl.view), views: window.NQX.gl && window.NQX.gl.stats ? window.NQX.gl.stats().views : null,
      box: document.querySelectorAll('.xp-gl').length, q: window.NQX.gl && window.NQX.gl.stats ? window.NQX.gl.stats().quality : null,
      svgShown: getComputedStyle(document.querySelector('.xp-bay-svg')).opacity !== '0', canvases: document.querySelectorAll('canvas').length }));
    // v7: tapping a fiber jack opens the holo detail; the fiber light follows the real age
    await p.click('.xp-port[data-port="trades"] .xp-port-btn');
    await p.waitForSelector('.xp-jack[data-port="trades"]');
    await p.dispatchEvent('.xp-jack[data-port="trades"]', 'click');
    out.a_holo = await p.evaluate(() => { const h = document.querySelector('.xp-holo'); return h ? h.innerText : null; });
    out.a_fiber = await p.evaluate(() => { const f = window.NQX.ports._view.fiber;
      return { fresh: f({ id: 'pc', state: 'live', age: 60 }), old: f({ id: 'pc', state: 'live', age: 1900 }), late: f({ id: 'pc', state: 'late', age: 5000 }),
        stale: f({ id: 'brief', state: 'stale' }), down: f({ id: 'home', state: 'down' }), paused: f({ id: 'trades', state: 'paused' }) }; });
    if (shots) { await p.evaluate(() => document.querySelector('.xp-bay-card, .xp-bay').scrollIntoView({ block: 'start' })); await p.waitForTimeout(400); await p.screenshot({ path: shots.replace('dash6', 'dash7') + '/02-ports-390-holo.png' }); }
    await p.click('.xp-holo-x');
    out.a_holo_closed = await p.evaluate(() => !document.querySelector('.xp-holo'));
    if (shots) { await p.click('.xp-port[data-port="trades"] .xp-port-btn'); await p.screenshot({ path: shots + '/01-ports-390-nopc.png', fullPage: true }); }
  }
  // demo: a fixture, never the real files, DEMO on screen
  {
    const { p, errs } = await page(390, 844), got = [];
    p.on('request', (r) => { if (/\.json(\?|$)/.test(r.url()) || /ntfy/.test(r.url())) got.push(r.url()); });
    await p.goto(base + 'nq/lab-ports.html?demo=1&now=' + now, { waitUntil: 'load' });
    await p.waitForFunction(() => document.querySelectorAll('.xp-port').length >= 15, null, { timeout: 8000 }).catch(() => null);
    out.demo = await p.evaluate(() => ({ text: document.getElementById('ports').innerText, n: document.querySelectorAll('.xp-port').length,
      score: (document.querySelector('.xp-score-n') || {}).textContent }));
    out.demo_fetch = got; out.demo_errs = errs;
  }
  // shared readers: on a page with NQ_EARLY the chart post + status history come from it, never our own ntfy fetch (motion)
  {
    const { p } = await page(390, 844), hits = [];
    p.on('request', (r) => { if (/ntfy/.test(r.url())) hits.push(r.url()); });
    await p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now, { waitUntil: 'load' });
    await p.waitForSelector('.xp-port');
    hits.length = 0;
    out.shared = await p.evaluate(async (now) => {
      const t = now / 1000, msg = (j, tm) => JSON.stringify({ event: 'message', time: tm, message: JSON.stringify(j) });
      window.NQ_EARLY = { json: {}, text: {
        'https://ntfy.sh/abc-bars/json?poll=1&since=latest': Promise.resolve(msg({ kind: 'le-bars', t: t - 300, b: [1, 2, 3] }, t - 300)),
        'https://ntfy.sh/abc/json?poll=1&since=70m': Promise.resolve([msg({ kind: 'le-live', t: t - 3000 }, t - 3000), msg({ kind: 'le-live', t: t - 600 }, t - 600)].join('\n')) } };
      const h = await window.NQX.ports.health({ now, feed: { json: (u) => fetch(u).then((r) => r.ok ? r.json() : null).catch(() => null), pc: { cached: () => null, latest: () => Promise.resolve(null) } } });
      const bars = h.ports.find((x) => x.id === 'bars');
      return { bars: bars.state, value: bars.value };
    }, +now);
    out.shared_hits = hits.slice();
  }
  // CLS: a live-PC redraw builds off screen and swaps whole; the footer lands last (motion)
  {
    const { p } = await page(390, 844);
    await p.addInitScript(() => { window.__cls = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); });
    await p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now, { waitUntil: 'load' });
    await p.waitForFunction(() => document.querySelector('.xp-foot'), null, { timeout: 8000 }).catch(() => null);
    await p.evaluate(() => window.__ports.refresh());
    await p.waitForTimeout(1500);
    out.cls = await p.evaluate(() => window.__cls);
  }
  // v8: the Updates spot gets one plain item per stale / down port; a fetch sends a packet down its fiber
  {
    const { p, errs } = await page(390, 844);
    await p.goto(base + 'nq/lab-ports.html?nopc=1&nogl=1&now=' + now, { waitUntil: 'load' });
    await p.waitForSelector('.xp-port');
    out.v8 = await p.evaluate(async (now) => {
      const items = []; window.NQX.updates = { push: (x) => items.push(x) };
      const host = document.createElement('div'); document.body.appendChild(host);
      const t = now / 1000;
      const api = window.NQX.ports.mount(host, { now, raw: { lite: null, brief: { day: '2026-12-01', built_at: '2026-12-01T11:00:00Z' }, trades: { upto: { live_lit: '2026-11-18' } },
        health: { built_t: t - 600, status: 'green', say: 'clean' }, home: null } });
      await new Promise((r) => setTimeout(r, 1200));
      api.fire(['brief', 'health']);
      await new Promise((r) => setTimeout(r, 250));
      const packets = host.querySelectorAll('.xp-packet').length, bad = host.querySelectorAll('.xp-packet.is-bad').length;
      host.remove(); delete window.NQX.updates;
      return { items, packets, bad };
    }, +now);
    out.v8_errs = errs;
  }
  // b: the stream ports + privacy, through the core and a mounted raw set
  {
    const { p, errs } = await page(390, 844);
    await p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now, { waitUntil: 'load' });
    await p.waitForSelector('.xp-port');
    out.b = await p.evaluate(([now, f5, f2h, f5h, ntOff, ntAuto]) => {
      const C = window.NQX.ports.core, st = (raw, id) => C.evaluate(raw, now).find((x) => x.id === id);
      return {
        pc5: st({ lite: f5 }, 'pc').state, pc2h: st({ lite: f2h }, 'pc').state, pc5h: st({ lite: f5h }, 'pc').state, pcNone: st({ lite: null }, 'pc').state,
        ntLive: st({ lite: f5 }, 'nt').state, ntOff: st({ lite: ntOff }, 'nt').state, ntAuto: st({ lite: ntAuto }, 'nt').state, ntStale: st({ lite: f5h }, 'nt').state,
        barsNone: st({ bars: null }, 'bars').state, bars10: st({ bars: { rt: now / 1000 - 600, b: [1, 2] } }, 'bars').state,
        // Thanksgiving (Thu 11-26) is closed: Wed 11-25 -> Fri 11-27 = 1 trading day
        thx: C.behind('2026-11-25', '2026-11-27'), wkend: C.behind('2026-12-04', '2026-12-07'),
        satDue: C.dueToday(Date.UTC(2026, 11, 5, 16), 8), satClose: C.lastClose(Date.UTC(2026, 11, 5, 16)),
        ticksOk: st({ lite: Object.assign({}, f5, { tr: { on: true, d: 312, l: '2026-12-02', h: 0, e: 0 } }) }, 'ticks').state,
        ticksOff: st({ lite: Object.assign({}, f5, { tr: { on: false, d: 312, l: '2026-12-02' } }) }, 'ticks').state,
        ticksOld: st({ lite: Object.assign({}, f5, { tr: { on: true, d: 300, l: '2026-11-24' } }) }, 'ticks'),
        roll7: st({ dec: { summary: { roll_day: '2026-12-10' } } }, 'roll'), roll2: st({ dec: { summary: { roll_day: '2026-12-05' } } }, 'roll').state,
        brief1: st({ brief: { day: '2026-12-01', built_at: '2026-12-01T11:25:59Z' } }, 'brief').label, liq1: st({ liq: { for_session: '2026-12-01', asof: '2026-11-30T17:00:00-0500' } }, 'liq').label,
        volOld: st({ regime: { asof: '2026-11-27', regime: 'busy' }, bias: { day: '2026-11-30', bias: 'NEUTRAL' } }, 'vol').parts.map((x) => x.state),
        notAsked: st({}, 'brief').state, failed: st({ brief: null }, 'brief').state, nodate: st({ brief: {} }, 'brief').state,
      };
    }, [+now, fresh(300), fresh(7200), fresh(18000), fresh(300, { ck: { srv: 1, nt: [0, 0, 1] } }), fresh(300, { ck: { srv: 1, nt: [1, 1, 0] } })]);
    // privacy: a post carrying a BLITZ name, a hidden key and long ids never reaches the screen
    await p.evaluate(([now, lite]) => {
      const el = document.getElementById('ports');
      window.__ports2 = window.NQX.ports.mount(el, { now, raw: { lite, health: { built_t: now / 1000 - 600, status: 'amber', say: 'BLITZ acctc MFFU1234567 behind' } } });
    }, [+now, fresh(300, { pc_verdict: { say: 'BLITZ armed on MFFUEVAL123456789' }, ck: { srv: 1, nt: [1, 1, 1], acc: [['acctc', 1], ['MFFU987651234', 1]] } })]);
    // a 3D engine that throws, or says quality high but never draws: the SVG poster must stay (never a blank box)
    out.b_poster = await p.evaluate(async (now) => {
      const real = window.NQX.gl, res = {};
      for (const kind of ['throws', 'nodraw']) {
        window.NQX.gl = kind === 'throws' ? { view: () => { throw new Error('no webgl'); } }
          : { view: () => ({ frames: 0, quality: 'high', mode: 'blit', remove() {} }), ready: Promise.resolve({ quality: 'high' }) };
        const host = document.createElement('div'); host.style.width = '360px'; document.body.appendChild(host);
        window.NQX.ports.mount(host, { now, raw: { health: { built_t: now / 1000 - 600, status: 'green', say: 'ok' } } });
        await new Promise((r) => setTimeout(r, 1500));
        const bay = host.querySelector('.xp-bay'), svg = host.querySelector('.xp-bay-svg');
        res[kind] = { bay: !!bay, is3d: bay ? bay.classList.contains('is-3d') : null, svgVisible: svg ? getComputedStyle(svg).opacity !== '0' && svg.getBoundingClientRect().height > 100 : false };
        host.remove();
      }
      window.NQX.gl = real; return res;
    }, +now);
    out.b_text = await p.evaluate(() => { const c = document.getElementById('ports').cloneNode(true); c.querySelectorAll('.x-odo').forEach((x) => { x.textContent = x.getAttribute('data-n') || ''; }); return c.textContent; });
    out.b_health = await p.evaluate((now) => window.NQX.ports.health({ now, noStreams: true, feed: { json: (u) => fetch(u).then((r) => r.ok ? r.json() : null).catch(() => null), pc: { cached: () => null, latest: () => Promise.resolve(null) } } }), +now);
    out.b_errs = errs;
  }
  // c: reduced motion + desktop
  {
    const { p, errs } = await page(390, 844, { reduced: true });
    await p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now, { waitUntil: 'load' });
    await p.waitForSelector('.xp-port');
    out.c_pulses = await p.evaluate(() => document.querySelectorAll('animateMotion').length);
    out.c_errs = errs;
    const d = await page(1440, 900);
    await d.p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now, { waitUntil: 'load' });
    await d.p.waitForSelector('.xp-port');
    out.c_scroll = await d.p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    // without x-design v6 (the lane's own look): still every port, no sideways scroll
    const k = await page(390, 844);
    await k.p.goto(base + 'nq/lab-ports.html?nopc=1&nokit=1&now=' + now, { waitUntil: 'load' });
    await k.p.waitForFunction(() => document.querySelectorAll('.xp-port').length >= 15, null, { timeout: 8000 }).catch(() => null);
    out.c_nokit = await k.p.evaluate(() => [document.querySelectorAll('.xp-port').length, document.documentElement.scrollWidth - innerWidth, !!document.querySelector('.xp-nokit')]);
    out.c_kit = await page(390, 844).then(async (q) => { await q.p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now); await q.p.waitForFunction(() => document.querySelectorAll('.xp-port').length >= 15, null, { timeout: 8000 }).catch(() => null);
      return q.p.evaluate(() => ({ kit: !!(window.NQX.design && window.NQX.design.card), pills: document.querySelectorAll('.xp-port .x-pill').length, notLiveStale: document.querySelectorAll('.xp-port:not(.is-live):not(.is-stale)').length, downUnknown: document.querySelectorAll('.xp-port.is-down, .xp-port.is-unknown').length, ages: document.querySelectorAll('.xp-port .x-age').length,
        staleChip: [...document.querySelectorAll('.xp-port[data-port="trades"] .x-age')].map((x) => x.textContent)[0] || null })); });
    if (shots) await d.p.screenshot({ path: shots + '/03-ports-1440.png', fullPage: true });
  }
  // shots: a live PC (post 4 min old, NT connect-on-startup off) on the real files
  if (shots) {
    const { p } = await page(390, 844);
    await p.goto(base + 'nq/lab-ports.html?nopc=1&now=' + now, { waitUntil: 'load' });
    await p.waitForSelector('.xp-port');
    await p.evaluate(([now, lite]) => {
      const C = window.NQX.ports.core, T = [];
      for (let i = 0; i < 48; i++) T.push(now / 1000 - 43200 + i * 900 + 40);
      Promise.all(['brief.json', 'econ_calendar.json', 'weekahead.json', 'hubs/liquidity.json', 'ports.json', 'lit_regime.json', 'bias.json', '../trading/trades.json', 'week_review.json', 'data_health.json', '../home.json', 'december.json']
        .map((u) => fetch(u).then((r) => r.json()))).then((v) => {
        const [brief, econ, week, liq, vol, regime, bias, trades, review, health, home, dec] = v;
        window.NQX.ports.mount(document.getElementById('ports'), { now, raw: { lite, bars: { rt: now / 1000 - 400, b: new Array(720) }, brief, econ, week, liq, vol, regime, bias, trades, review, health, home, dec,
          site: { ver: 'v243', ms: now - 3600e3 }, arrivals: { pc: T, nt: T, bars: T.slice(8) } } });
      });
    }, [+now, fresh(240, { ck: { srv: 1, nt: [1, 1, 0] }, tr: { on: true, d: 312, of: 60, l: '2026-12-02', h: 0, e: 0 } })]);
    await p.waitForTimeout(800);
    await p.screenshot({ path: shots + '/02-ports-390-live-pc.png', fullPage: true });
    await p.screenshot({ path: shots + '/00-ports-390-first-screen.png' });
  }
  console.log(JSON.stringify(out));
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
"""


def main():
    shots = "--shots" in sys.argv
    if shots:
        os.makedirs(SHOTS, exist_ok=True)
    srv = serve()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    r = subprocess.run(["node", "-e", JS, base, str(NOW), HOME_FX, SHOTS if shots else ""], capture_output=True, text=True, timeout=180)
    srv.shutdown()
    if r.returncode:
        check("browser run", False, r.stderr[-1500:])
        return finish()
    o = json.loads(r.stdout.strip().splitlines()[-1])
    a = {x["id"]: x for x in o["a"]}
    check("a 15 ports", len(a) == 15, list(a))
    check("a trades.json PAUSED · Nov 18 (data push off on purpose until the private repo)", a["trades"]["state"] == "paused" and a["trades"]["label"] == "PAUSED · Nov 18" and "private repo" in a["trades"]["value"], a["trades"])
    bday = json.load(open(os.path.join(NQ, "brief.json"), encoding="utf-8")).get("day")
    lday = json.load(open(os.path.join(NQ, "hubs", "liquidity.json"), encoding="utf-8")).get("for_session")
    check("a brief: LIVE only when it is for today (Dec 3)", (a["brief"]["state"] == "live") == (bday == "2026-12-03"), (bday, a["brief"]))
    check("a liquidity map: LIVE only when it is for today", (a["liq"]["state"] == "live") == (lday == "2026-12-03"), (lday, a["liq"]))
    check("b a Dec 1 brief / map on Dec 3 = STALE · Dec 1", o["b"]["brief1"] == "STALE · Dec 1" and o["b"]["liq1"] == "STALE · Dec 1", o["b"])
    parts = {p["k"]: p for p in a["vol"]["parts"] or []}
    worst_part = max([p["state"] for p in parts.values()], key=lambda x: {"down": 4, "stale": 3, "late": 2, "warn": 2, "unknown": 1, "paused": 1, "live": 0}[x])
    check("a VIX/regime/bias: the port = its worst part, every part dated", a["vol"]["state"] == worst_part and all(p["date"] for p in parts.values()), a["vol"])
    check("b old regime (Nov 27) / bias (Nov 30) on Dec 3 = STALE parts", o["b"]["volOld"] == ["stale", "stale"], o["b"].get("volOld"))
    bv = (json.load(open(os.path.join(NQ, "brief.json"), encoding="utf-8")).get("market") or {}).get("vix") or {}
    vb = parts.get("VIX (brief)", {})
    check("a VIX part comes from brief.json (LIT's source) with its own date", vb.get("date") and bv.get("date") and vb["date"].split()[-1] == str(int(bv["date"][-2:])), (vb, bv))
    check("a ports.json VIX shown as its own file + date, never as LIT's band", "ports.json VIX" in parts and "LIT" not in (a["vol"]["value"] or ""), a["vol"])
    check("a no PC = PC / NT / bars not live", all(a[k]["state"] in ("down", "unknown") for k in ("pc", "nt", "bars")), [a[k] for k in ("pc", "nt", "bars")])
    live = sum(1 for x in a.values() if x["state"] == "live")
    check("a header score counts LIVE only", re.search(rf"(?<!\d){live}\s*of 15", o["a_head"] or "") is not None, (live, o["a_head"]))
    check("a every non-live port says when", all(x["label"] != "LIVE" or x["state"] == "live" for x in a.values()))
    check("a tap opens feeds + why", not o["a_more_hidden"] and "Feeds" in o["a_more"] and "Why" in o["a_more"], o["a_more"])
    check("a GET only", set(o["a_methods"]) <= {"GET"}, o["a_methods"])
    check("a no console error", not o["a_errs"], o["a_errs"])
    check("a no sideways scroll at 390", o["a_scroll"] <= 0, o["a_scroll"])
    nlit = sum(1 for x in a.values() if x["state"] in ("live", "late", "warn"))
    check("a light pulses only on live / late fibers (2-3 per live, 1 per late)", nlit <= o["a_pulses"] <= 3 * nlit, (o["a_pulses"], nlit))
    g = o["a_gl"]
    if g["gl"]:
        check("a 3D through NQX.gl.view only: one view, one box", g["views"] == 1 and g["box"] == 1, g)
        check("a 3D off (headless = software GL) -> the SVG poster shows", g["q"] != "off" or g["svgShown"], g)
    else:
        print("SKIP a x-gl checks (x-gl not on this checkout)")
    dm = o["demo"]
    check("demo: no real file / ntfy fetched", not o["demo_fetch"], o["demo_fetch"])
    check("demo: DEMO visible, 15 ports", "DEMO" in dm["text"] and dm["n"] == 15, dm["text"][:200])
    check("demo: no console error", not o["demo_errs"], o["demo_errs"])
    check("score text is the plain number (no 0-9 odometer strip)", (dm["score"] or "").strip().isdigit() and len(dm["score"].strip()) <= 2, dm["score"])
    hl = o.get("a_holo") or ""
    check("v7 tap a fiber -> holo detail (name, state, light, why)", "trades.json" in hl and "PAUSED" in hl and "LIGHT" in hl and "WHY" in hl, hl[:300])
    check("v7 holo closes", o.get("a_holo_closed"), o.get("a_holo_closed"))
    fb = o["a_fiber"]
    check("v7 fiber: live = mint pulses, fresher = faster + brighter", fb["fresh"]["mode"] == "pulse" and fb["fresh"]["color"] == "#77db89" and fb["fresh"]["speed"] > fb["old"]["speed"] and fb["fresh"]["bright"] > fb["old"]["bright"], fb)
    check("v7 fiber: late = slow gold, stale = red flicker, down = dark, paused = grey breath", fb["late"]["color"] == "#f1c14b" and fb["late"]["speed"] < fb["old"]["speed"]
          and fb["stale"]["mode"] == "flicker" and fb["down"]["mode"] == "dark" and fb["paused"]["mode"] == "breath", fb)
    check("shared readers: chart post from NQ_EARLY (LIVE, 3 bars), no own ntfy fetch", o["shared"]["bars"] == "live" and "3 bars" in o["shared"]["value"] and not o["shared_hits"], (o["shared"], o["shared_hits"]))
    check("CLS < 0.05 incl. a full redraw", o["cls"] < 0.05, o["cls"])
    v8 = o["v8"]; ks = {x["k"]: x for x in v8["items"]}
    check("v8 Updates: one item per stale / down port (+ paused as info), stable keys", "ports:brief" in ks and "ports:home" in ks and "ports:pc" in ks
          and ks["ports:brief"]["lvl"] == "bad" and ks["ports:trades"]["lvl"] == "info" and all(x.get("src") == "ports" and len(x["txt"]) <= 120 for x in v8["items"]) and "ports:health" not in ks and len(ks) == len(v8["items"]), v8["items"])
    check("v8 Updates: plain words with the date, never ids / BLITZ", all(re.search(r"\d{6,}|blitz|acct", x["txt"], re.I) is None for x in v8["items"]) and "Dec 1" in ks["ports:brief"]["txt"], v8["items"])
    check("v8 fetch -> a packet down each fiber (red when the data is stale)", v8["packets"] == 2 and v8["bad"] == 1, v8)
    check("v8 no console error", not o["v8_errs"], o["v8_errs"])
    b = o["b"]
    check("b PC 5 min LIVE / 2 h LATE / 5 h STALE / none DOWN", (b["pc5"], b["pc2h"], b["pc5h"], b["pcNone"]) == ("live", "late", "stale", "down"), b)
    check("b NT live / closed DOWN / auto-off CHECK / old post STALE", (b["ntLive"], b["ntOff"], b["ntAuto"], b["ntStale"]) == ("live", "down", "warn", "stale"), b)
    check("b bars none DOWN, 10 min LIVE", (b["barsNone"], b["bars10"]) == ("down", "live"), b)
    check("b Thanksgiving + weekend trading days", b["thx"] == 1 and b["wkend"] == 1, b)
    check("b Saturday: brief due Fri, last close Fri", b["satDue"] == "2026-12-04" and b["satClose"] == "2026-12-04", b)
    check("b ticks live / off DOWN / old STALE with date", b["ticksOk"] == "live" and b["ticksOff"] == "down" and b["ticksOld"]["label"] == "STALE · Nov 24", b)
    check("b roll in 7 days LIVE, in 2 days CHECK", b["roll7"]["state"] == "live" and "in 7 days" in b["roll7"]["value"] and b["roll2"] == "warn", b)
    h = o["b_health"] or {}
    check("b health(): same model, worst named", h.get("total") == 15 and isinstance(h.get("live"), int) and h.get("worst", {}).get("name") and any(x["id"] == "nt" and x["state"] == "down" for x in h.get("ports", [])), h)
    check("b health(): matches the section's count", h.get("live") == sum(1 for x in a.values() if x["state"] == "live"), (h, [x["state"] for x in a.values()]))
    check("b not asked = NO DATE, failed = DOWN, no date = NO DATE", (b["notAsked"], b["failed"], b["nodate"]) == ("unknown", "down", "unknown"), b)
    for k, v in (o.get("b_poster") or {}).items():
        check(f"b 3D {k}: SVG poster shows, no empty box", v["bay"] and not v["is3d"] and v["svgVisible"], v)
    t = o["b_text"] or ""
    check("b privacy: no BLITZ / acctc / long id on screen", not re.search(r"blitz|acctc|acctrb|\d{6,}", t, re.I), re.findall(r"blitz|acctc|\d{6,}", t, re.I))
    check("b no console error", not o["b_errs"], o["b_errs"])
    check("c reduced motion: no SVG pulses", o["c_pulses"] == 0, o["c_pulses"])
    check("c no console error (reduced)", not o["c_errs"], o["c_errs"])
    check("c fallback look (no x-design): 15 ports, no sideways scroll", o["c_nokit"][0] == 15 and o["c_nokit"][1] <= 0 and o["c_nokit"][2], o["c_nokit"])
    kit = o["c_kit"]
    if kit["kit"]:
        check("c v6 kit: one mark per state: age chip (not on DOWN / NO DATE), a pill only on LATE/CHECK/DOWN/NO DATE/PAUSED", kit["ages"] == 15 - kit["downUnknown"] and kit["pills"] == kit["notLiveStale"], kit)
        check("c v6 kit: stale chip carries the date", kit["staleChip"] == "since Nov 18", kit)
    else:
        print("SKIP c v6 kit checks (x-design v6 not on this checkout)")
    check("c no sideways scroll at 1440", o["c_scroll"] <= 0, o["c_scroll"])
    core = open(os.path.join(NQ, "x-ports.js"), encoding="utf-8").read()
    js = core + open(os.path.join(NQ, "x-ports-view.js"), encoding="utf-8").read()
    check("d core (first screen, health) has no DOM view code", "function render(" not in core and "function bay(" not in core)
    css = open(os.path.join(NQ, "x-ports.css"), encoding="utf-8").read()
    check("d no innerHTML / outerHTML / insertAdjacentHTML", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML", js))
    check("d no cyan / brown / olive", not re.search(r"cyan|#0ff\b|#00ffff|#22d3ee|#06b6d4|brown|olive|#8b4513|#808000", css + js, re.I))
    check("d no own WebGL context", "getContext(" not in js)
    check("d lane js <= 80 KB (core + view)", len(js.encode()) <= 80 * 1024, len(js.encode()))
    return finish()


def finish():
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
