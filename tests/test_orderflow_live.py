"""ORDER FLOW LIVE (h8-ofpage 2026-12-02): tools/web_public/nq/orderflow-live.html / .js / .css + oflivecore.js, and its history file
nq/of_days.json from tools/build_of_days.py.

  a. static: textContent / createElementNS only (no innerHTML / eval / sends / storage in the new JS), GET only, OLYMPUS NIGHT colours
     (no cyan / brown), reduced motion, scripts in order (pc_feed -> nqfeed in <head>, ready_core -> oflivecore -> page script)
  b. build_of_days on synthetic days (engine.ofsum.synth_day -> write_day): one row per full day (the thin one skipped), delta = RTH
     buy - sell of the bars file, cvd = running sum, small, no account / name keys
  c. node (oflivecore.js): today's delta + intraday CVD, merged absorption levels, 2x imbalance levels (tail prints ignored), the last
     30 days + their CVD, PC states (none / stale / old / ok), POSEIDON's Sim lane from ck.og (n of 30, PF, $) through READY.poseidon,
     chart geometry
  d. browser 390x844 + 1440x900 with fixture files + a mocked PC post: full / PC offline / old post / no files; no sideways scroll,
     no page error, GET only to the page's host, taps >= 44 px, black background, key elements filled
Run: python -X utf8 -m tests.test_orderflow_live [--no-browser]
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
import tempfile
import threading
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
ET = ZoneInfo("America/New_York")
RESULTS = []
NOW = 1796320800          # 2026-12-03 13:00 ET (a Wednesday)
NEW_JS = ("oflivecore.js", "orderflow-live.js")


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def strip_fixture(day):
    """3 bars: a buyer push absorbed at the high, a seller bar, a quiet one; a 2x imbalance cell, a tiny tail cell."""
    return {"v": 1, "day": day, "tick": 0.25, "bucket": 2.0, "paper": True, "bars": [
        {"t": "09:30", "o": 100.0, "h": 110.0, "l": 98.0, "c": 108.0, "v": 1000, "d": 400, "big": 30,
         "cells": [[98.0, 50, 40], [100.0, 300, 100], [108.0, 120, 90]], "abs": [{"side": "high", "who": "sellers", "px": 110.0, "vz": 200, "dz": 60}]},
        {"t": "09:35", "o": 108.0, "h": 109.0, "l": 96.0, "c": 97.0, "v": 800, "d": -600, "big": 0,
         "cells": [[96.0, 40, 200], [100.0, 20, 60], [90.0, 0, 3]], "abs": [{"side": "low", "who": "buyers", "px": 96.0, "vz": 150, "dz": -50},
                                                                            {"side": "high", "who": "sellers", "px": 110.0, "vz": 80, "dz": 30}]},
        {"t": "09:40", "o": 97.0, "h": 99.0, "l": 96.5, "c": 98.5, "v": 300, "d": 50, "big": 0, "cells": [[96.0, 100, 90]], "abs": []}]}


def days_fixture(n=35):
    rows, cvd = [], 0
    base = dt.date(2026, 10, 1)
    for i in range(n):
        d = (base + dt.timedelta(days=i)).isoformat()
        delta = (1 if i % 3 else -1) * (500 + 37 * i)
        cvd += delta
        rows.append([d, delta, 300000 + i, 25000.0 + i, 25010.0 + i, cvd])
    return {"v": 1, "made": NOW, "cols": ["day", "d", "v", "o", "c", "cvd"], "days": rows, "paper": True}


def full_post(t, day):
    return {"v": 1, "kind": "le-live", "lite": True, "t": t, "reporter": {"t": t},
            "ofl": {"on": True, "account": "Sim102", "cap": 1, "used": 1, "day": day,
                    "trades": [{"t": "10:05", "dir": "long", "qty": 2, "status": "closed", "pnl": 96.5, "why": "target"}]},
            "ck": {"pc": 1, "og": {"on": 1, "a": "Sim102", "n": 7, "need": 30, "pf": 1.45, "usd": 412, "dd": 180, "gap": 0.8, "st": "w", "ss": "w", "y": "p",
                                   "last": "12-02", "run": 1}}}


# ------------------------------------------------------------------------------------------------ a. static
def static():
    for f in NEW_JS + ("orderflow-live.html",):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends / storage", not re.search(
            r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function|sendBeacon|method:\s*['\"]|XMLHttpRequest|localStorage|sessionStorage|body:", src))
        check(f"a. {f}: no cyan / brown, no outside URL", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I)
              and not re.search(r"https?://(?!www\.w3\.org)", src))
    page = open(os.path.join(NQ, "orderflow-live.js"), encoding="utf-8").read()
    check("a. page JS: GET only (fetch with no body), shared NQ feed when present", re.search(r"fetch\(url, \{ cache: 'no-cache' \}\)", page)
          and page.count("fetch(") == 1 and "NQF.cached()" in page and "NQF.on(" in page)
    css = open(os.path.join(NQ, "orderflow-live.css"), encoding="utf-8").read()
    sizes = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)px", css)]
    check("a. css: NQ Summit (#0f1012, #1a1b1e, #2a2d31, #4baff1, #77db89; no violet), text >= 12 px, reduced motion, no brown",
          all(c in css for c in ("#0f1012", "#1a1b1e", "#2a2d31", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and min(sizes) >= 12
          and "prefers-reduced-motion" in css and not re.search(r"cyan|olive|brown", css, re.I), sizes)
    h = open(os.path.join(NQ, "orderflow-live.html"), encoding="utf-8").read()
    head = h.split("</head>")[0]
    check("a. html: pc_feed.js -> nqfeed.js in <head>; ready_core -> oflivecore -> orderflow-live.js; nqnav dock; links real pages",
          '<script src="../pc_feed.js"></script><script src="nqfeed.js?v=3"></script>' in head
          and h.index('<script src="ready_core.js') < h.index('<script src="oflivecore.js') < h.index('<script src="orderflow-live.js?v=') and "nqnav.js" in h
          and all(os.path.exists(os.path.join(NQ, f)) for f in re.findall(r'href="([a-z_-]+\.html)"', h)))


# ------------------------------------------------------------------------------------------------ b. the history builder
def builder():
    try:
        import importlib.util
        import pandas as pd
        from engine import ofsum
    except Exception as e:  # noqa: BLE001
        print(f"SKIP b. builder: {e.__class__.__name__}")
        return
    sp = importlib.util.spec_from_file_location("bod", os.path.join(ROOT, "tools", "build_of_days.py"))
    BD = importlib.util.module_from_spec(sp); sp.loader.exec_module(BD)
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "data", "pc_days")
        for i, (d, n) in enumerate((("2026-11-02", 60_000), ("2026-11-03", 60_000), ("2026-11-04", 8_000), ("2026-11-05", 60_000))):
            r = ofsum.write_day(d, out, ofsum.synth_day(d, n=n, seed=i + 1), force=True)
            if not r.get("ok"):
                check("b. synthetic day written", False, r)
                return
        doc = BD.build(td, now=NOW)
        rows = doc["days"]
        check("b. one row per full day, the thin (8,000-row) day skipped, oldest first", [r[0] for r in rows] == ["2026-11-02", "2026-11-03", "2026-11-05"], [r[0] for r in rows])
        R = ofsum.read(os.path.join(out, "2026-11-03"))
        b = R["bars"]
        et = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert(ET)
        mod = et.dt.hour * 60 + et.dt.minute
        rth = b[(mod >= 570) & (mod < 960)]
        r1 = rows[1]
        check("b. delta / volume / open / close = the RTH bars of the bars file", r1[1] == int((rth.buy - rth.sell).sum()) and r1[2] == int(rth.vol.sum())
              and r1[3] == float(rth.o.iloc[0]) and r1[4] == float(rth.c.iloc[-1]), (r1, int((rth.buy - rth.sell).sum())))
        check("b. cvd = running sum of the daily deltas", [r[5] for r in rows] == [rows[0][1], rows[0][1] + rows[1][1], rows[0][1] + rows[1][1] + rows[2][1]], rows)
        raw = json.dumps(doc, separators=(",", ":"))
        check("b. small, only market keys (no account / name / id)", len(raw) < 12_000 and set(doc) == {"v", "made", "cols", "days", "paper", "what"}
              and not re.search(r"Sim\d|MFFU|account|acct|owner", raw, re.I), raw[:300])
        p = os.path.join(td, "of_days.json")
        n = BD.write(doc, p)
        check("b. write(): the file on disk = the doc", n == len(raw) and json.load(open(p, encoding="utf-8")) == json.loads(raw))
        check("b. no day here -> no rows (the CLI then leaves the file alone)", BD.build(os.path.join(td, "nothing"))["days"] == [])
    real = os.path.join(NQ, "of_days.json")
    if os.path.exists(real):
        j = json.load(open(real, encoding="utf-8"))
        check("b. committed nq/of_days.json: the builder's shape, < 12 KB, no account words", j.get("cols") == BD.COLS and os.path.getsize(real) < 12_000
              and not re.search(r"Sim\d|MFFU|account|acct", open(real, encoding="utf-8").read(), re.I))


# ------------------------------------------------------------------------------------------------ c. node
NODE = r"""
const O = require(process.argv[1]), now = +process.argv[2], A = JSON.parse(process.argv[3]), out = {};
out.full = O.page({ strip: A.stripToday, days: A.days, lite: A.post, now });
out.rec = O.page({ strip: A.stripOld, days: A.days, lite: null, now });
out.none = O.page({ strip: null, days: null, lite: null, now });
out.junk = O.page({ strip: { day: 'x', bars: [{ t: 1 }, null, 'a'] }, days: { cols: ['day'], days: [['nope']] }, lite: 'x', now });
out.stale = O.pc({ t: now - 3600 }, now); out.old = O.pc({ t: now - 3 * 86400 }, now); out.ok = O.pc({ reporter: { t: now - 60 } }, now);
const nr = JSON.parse(JSON.stringify(A.post)); delete nr.ck; out.noog = O.sim(nr, now);
const g = JSON.parse(JSON.stringify(A.post)); g.ck.og.st = 'g'; g.ck.og.y = 'y'; out.grad = O.sim(g, now);
const z = JSON.parse(JSON.stringify(A.post)); z.ck.og.pf = 99; z.ck.og.usd = -50; z.ck.og.run = 0; out.z = O.sim(z, now);
out.geo = O.lineGeom([0, 10, -10], 100, 50, 5); out.bars = O.barGeom([10, -5], 100, 40, 4); out.one = O.lineGeom([3], 100, 50, 5);
out.signed = [O.signed(1234), O.signed(-5), O.signed(0), O.signed(null)];
console.log(JSON.stringify(out));
"""


def node():
    if not shutil.which("node"):
        print("SKIP c. node part: no node here")
        return
    today = dt.datetime.fromtimestamp(NOW, ET).strftime("%Y-%m-%d")
    arg = {"stripToday": strip_fixture(today), "stripOld": strip_fixture("2026-11-26"), "days": days_fixture(), "post": full_post(NOW - 120, today)}
    p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "oflivecore.js"), str(NOW), json.dumps(arg)], capture_output=True, text=True, timeout=60)
    if p.returncode:
        check("c. oflivecore runs under node", False, p.stderr[-600:])
        return
    o = json.loads(p.stdout)
    F = o["full"]["flow"]
    check("c. today: delta -150 of 2,100 lots, 'Today', chip ok, sellers led, 46% bought", F["ok"] and F["isToday"] and F["delta"] == -150 and F["deltaText"] == "−150"
          and F["dayText"] == "Today" and o["full"]["chip"] == {"text": "today", "level": "ok"} and F["line"] == "Sellers led: delta −150 of 2,100 lots (46% bought).", F["line"])
    check("c. intraday CVD points 400 / -200 / -150, high 09:30, low 09:35", [x["v"] for x in F["pts"]] == [400, -200, -150] and F["hi"]["t"] == "09:30" and F["lo"]["t"] == "09:35"
          and F["first"] == "09:30" and F["last"] == "09:40", F["pts"])
    ab = F["absorb"]
    check("c. absorption merged per price (110.00 twice = 280 lots, last 09:35) first, then buyers at 96.00",
          [(a["px"], a["vz"], a["n"]) for a in ab] == [(110.0, 280, 2), (96.0, 150, 1)] and ab[0]["text"] == "sellers absorbed buying at 110.00"
          and ab[0]["sub"] == "280 contracts at the level, 2 times, last 09:35" and ab[1]["who"] == "buyers", ab)
    im = F["imbal"]
    check("c. imbalance: 2x+ cells by net, buyers 100.00 (320 v 160) and sellers 96.00 (140 v 290); balanced cells and the 3-lot tail ignored",
          [(x["px"], x["who"], x["net"]) for x in im] == [(100.0, "buyers", 160), (96.0, "sellers", -150)] and im[0]["text"] == "buyers 2x at 100.00 - 102.00"
          and im[0]["sub"] == "net +160 (320 bought, 160 sold)", im)
    H = o["full"]["hist"]
    check("c. history: the last 30 of 35 days, CVD restarts at 0 on the first shown day, up/down counted", H["ok"] and H["n"] == 30 and H["rows"][0]["cv"] == H["rows"][0]["d"]
          and H["rows"][-1]["cv"] == sum(r["d"] for r in H["rows"]) and H["up"] + H["down"] == 30 and H["line"].startswith("Last 30 recorded days: ") and H["first"] == "2026-10-06", (H["first"], H["line"]))
    S = o["full"]["sim"]
    check("c. Sim lane from ck.og: 7 of 30, PF 1.45 mint, +$412, Sim practice, runner alive, today's Sim trade +$97",
          S["reported"] and S["nText"] == "7 of 30" and S["pfText"] == "1.45" and S["pfTone"] == "mint" and S["netText"] == "+$412"
          and S["status"] == "sim" and S["statusWord"] == "Sim practice" and S["run"] == "runner alive" and S["today"] == "Today (Sim): 1 closed, +$97." and abs(S["fill"] - 7 / 30) < 1e-9, S)
    check("c. full PC post 2 min old -> 'PC live · 2 min ago' ok", o["full"]["pc"] == {"state": "ok", "age": 120, "text": "PC live · 2 min ago", "level": "ok"}, o["full"]["pc"])
    R = o["rec"]
    check("c. an older strip -> 'last recorded day · Nov 26' warn + the honest note; no post -> PC offline, Sim 'not reported'",
          R["chip"] == {"text": "last recorded day · Nov 26", "level": "warn"} and "last recorded day (Nov 26" in R["note"] and R["flow"]["dayText"] == "Nov 26"
          and R["pc"]["state"] == "none" and R["pc"]["level"] == "bad" and not R["sim"]["reported"] and R["sim"]["netText"] == "not reported" and "has not sent" in R["sim"]["line"], (R["chip"], R["note"], R["sim"]))
    N = o["none"]
    check("c. no files, no post: no day chip bad, flow ok false, history ok false, nothing made up", not N["flow"]["ok"] and not N["hist"]["ok"] and N["chip"]["level"] == "bad"
          and "No order-flow day" in N["note"] and N["pc"]["text"] == "PC offline: no report yet", N)
    J = o["junk"]
    check("c. junk inputs never throw and read as no data", not J["flow"]["ok"] and not J["hist"]["ok"] and J["pc"]["state"] == "none", J)
    check("c. PC states: 1 h = stale warn, 3 days = old bad, reporter.t 1 min = ok", o["stale"]["state"] == "stale" and o["stale"]["level"] == "warn"
          and o["old"]["state"] == "old" and "3 days ago" in o["old"]["text"] and o["ok"]["state"] == "ok", (o["stale"], o["old"], o["ok"]))
    check("c. post without ck.og -> not reported + says the PC has not sent it", not o["noog"]["reported"] and "has not sent" in o["noog"]["line"], o["noog"])
    check("c. graduated -> 'ready for your yes'; PF 99 -> 'no loss yet'; runner not seen; -$50", o["grad"]["status"] == "yes" and o["grad"]["statusWord"] == "ready for your yes"
          and o["z"]["pfText"] == "no loss yet" and o["z"]["run"] == "runner not seen" and o["z"]["netText"] == "-$50", (o["grad"], o["z"]))
    g = o["geo"]
    check("c. lineGeom: 3 points across the box, zero line in the middle; one point centred; barGeom around the middle",
          g["d"] == "M5 25L50 5L95 45" and g["zeroY"] == 25 and o["one"]["pts"][0]["x"] == 50
          and o["bars"][0]["up"] and o["bars"][0]["y"] + o["bars"][0]["h"] == 20 and not o["bars"][1]["up"] and o["bars"][1]["y"] == 20, (g, o["bars"]))
    check("c. signed numbers", o["signed"] == ["+1,234", "−5", "0", "-"], o["signed"])


# ------------------------------------------------------------------------------------------------ d. browser
class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


BROWSER = r"""
const { chromium } = require('playwright');
const fs = require('fs');
const [, , BASE, CFG] = process.argv; const C = JSON.parse(fs.readFileSync(CFG, 'utf8')); const out = {};
const READ = () => { const q = (s) => [...document.querySelectorAll(s)], tx = (id) => document.getElementById(id).textContent;
  const small = q('a,button,input').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).map((e) => (e.textContent || e.id).trim().slice(0, 30));
  const ln = document.querySelector('#cvdChart path.ln');
  return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor, small,
    delta: tx('delta'), line: tx('deltaLine'), day: tx('dayChip'), dayLvl: document.getElementById('dayChip').dataset.level, pc: tx('pcChip'),
    pcLvl: document.getElementById('pcChip').dataset.level, cvdPath: ln ? ln.getAttribute('d') : '',
    read: tx('cvdRead'), abs: q('#absList li.lv').map((x) => x.textContent), imb: q('#imbList li.lv').map((x) => x.textContent),
    none: q('.levels li.none').length, simN: tx('simN'), simPf: tx('simPf'), simUsd: tx('simUsd'), simChip: tx('simChip'), simToday: tx('simToday'),
    fill: document.getElementById('simFill').style.width, hbars: q('#histChart rect').length, hist: tx('histLine'), note: tx('note'),
    scrub: document.getElementById('cvdScrub').max, text: document.body.innerText }; };
(async () => {
  const b = await chromium.launch();
  try {
    for (const R of C.runs) {
      const ctx = await b.newContext({ viewport: { width: R.w, height: R.h } }); const p = await ctx.newPage();
      const errs = [], sends = [];
      p.on('pageerror', (e) => errs.push(String(e)));
      p.on('request', (r) => { if (r.method() !== 'GET' || !(r.url().startsWith(BASE) || r.url().includes('ntfy.sh'))) sends.push(r.method() + ' ' + r.url()); });
      await p.addInitScript((post) => { window.__LITE__ = post; try { localStorage.clear(); } catch (e) {} }, R.post);
      await p.route('**/ntfy.sh/**', (r) => r.fulfill({ status: 200, body: '' }));
      await p.route('**/pc_feed.js', (r) => r.fulfill({ contentType: 'text/javascript', body: C.pcFeed + '\n;window.PC_FEED.fetchLatest=function(){return Promise.resolve(window.__LITE__);};' }));
      for (const [f, doc] of [['of_strip.json', R.strip], ['of_days.json', R.days]])
        await p.route('**/nq/' + f + '*', (r) => (doc == null ? r.fulfill({ status: 404, body: '' }) : r.fulfill({ contentType: 'application/json', body: JSON.stringify(doc) })));
      await p.goto(BASE + '/nq/orderflow-live.html', { waitUntil: 'domcontentloaded' });
      await p.waitForFunction(() => document.getElementById('dayChip').textContent.indexOf('Loading') < 0 && document.getElementById('pcChip').textContent.indexOf('checking') < 0, null, { timeout: 20000 });
      await p.waitForTimeout(400);
      const o = await p.evaluate(READ); o.errs = errs; o.sends = sends; out[R.name] = o;
      if (R.name === 'full-390') {
        await p.evaluate(() => { const e = document.getElementById('cvdScrub'); e.value = '0'; e.dispatchEvent(new Event('input')); });
        out.scrub0 = await p.evaluate(() => document.getElementById('cvdRead').textContent);
        await p.screenshot({ path: C.shot, fullPage: true });
      }
      await ctx.close();
    }
  } catch (e) { out.fatal = String(e && e.stack || e).slice(0, 600); }
  await b.close(); console.log(JSON.stringify(out));
})();
"""


def browser():
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, timeout=30).stdout.strip()
    env = {**os.environ, "NODE_PATH": npm}
    if not shutil.which("node") or subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, env=env, timeout=30).returncode != 0:
        print("SKIP d. browser part: Node Playwright not installed here")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    t = int(time.time())
    day = dt.datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d")
    st, dy = strip_fixture(day), days_fixture()
    runs = [("full-390", 390, 844, full_post(t - 120, day), st, dy), ("offline-390", 390, 844, None, st, dy),
            ("old-390", 390, 844, full_post(t - 3 * 86400, day), strip_fixture("2026-11-26"), dy), ("nofiles-390", 390, 844, None, None, None),
            ("full-1440", 1440, 900, full_post(t - 120, day), st, dy)]
    cfg = {"shot": os.environ.get("OFL_SHOT") or os.path.join(tempfile.gettempdir(), "orderflow_live_390.png"), "pcFeed": open(os.path.join(WEB, "pc_feed.js"), encoding="utf-8").read(),
           "runs": [{"name": n, "w": w, "h": h, "post": p, "strip": s_, "days": d_} for n, w, h, p, s_, d_ in runs]}
    with tempfile.TemporaryDirectory() as td:
        js, cf = os.path.join(td, "b.cjs"), os.path.join(td, "cfg.json")
        open(js, "w", encoding="utf-8").write(BROWSER)
        json.dump(cfg, open(cf, "w", encoding="utf-8"))
        try:
            r = subprocess.run(["node", js, base, cf], capture_output=True, text=True, timeout=600, env=env)
        finally:
            srv.shutdown()
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        check("d. browser run", False, (r.stderr or r.stdout or str(e))[-800:])
        return
    check("d. browser: no fatal error", "fatal" not in out, out.get("fatal"))
    for k, v in out.items():
        if not isinstance(v, dict):
            continue
        check(f"d. {k}: no sideways scroll, no page error, GET only to this site, taps >= 44 px, black background",
              v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(15, 16, 18)" in v["bg"], (v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
        check(f"d. {k}: no NaN / undefined / null, no account id", not re.search(r"NaN|undefined|\bnull\b|Sim10\d|MFFU", v["text"]), v["text"][-400:])
    f = out["full-390"]
    check("d. full: delta -150 + 'Today' chip ok, CVD line drawn, scrub over 3 bars on the last one", f["delta"] == "−150" and f["day"] == "today" and f["dayLvl"] == "ok"
          and f["cvdPath"].startswith("M") and f["cvdPath"].count("L") == 2 and f["scrub"] == "2" and f["read"].startswith("09:40 ET · CVD −150"), (f["delta"], f["day"], f["cvdPath"], f["read"]))
    check("d. full: the scrub picks 09:30 (CVD +400)", out.get("scrub0", "").startswith("09:30 ET · CVD +400"), out.get("scrub0"))
    check("d. full: 2 absorption + 2 imbalance levels listed, biggest first", len(f["abs"]) == 2 and "110.00" in f["abs"][0] and "280 contracts" in f["abs"][0]
          and len(f["imb"]) == 2 and "buyers 2x at 100.00" in f["imb"][0], (f["abs"], f["imb"]))
    check("d. full: Sim lane 7 of 30, PF 1.45, +$412, fill 23%, 'Sim practice · runner alive', today +$97; PC live", f["simN"] == "7 of 30" and f["simPf"] == "1.45"
          and f["simUsd"] == "+$412" and f["fill"] == "23%" and f["simChip"] == "Sim practice · runner alive" and f["simToday"] == "Today (Sim): 1 closed, +$97."
          and f["pc"].startswith("PC live") and f["pcLvl"] == "ok", (f["simN"], f["simPf"], f["simUsd"], f["fill"], f["simChip"], f["simToday"], f["pc"]))
    check("d. full: 30 history bars + the line", f["hbars"] == 30 and f["hist"].startswith("Last 30 recorded days"), (f["hbars"], f["hist"]))
    off = out["offline-390"]
    check("d. PC offline: the day still shows, chip 'PC offline' bad, Sim 'not reported'", off["delta"] == "−150" and off["pc"] == "PC offline: no report yet"
          and off["pcLvl"] == "bad" and off["simN"] == "not reported", (off["pc"], off["simN"]))
    old = out["old-390"]
    check("d. old post + older strip: 'PC report old (3 days ago)', 'last recorded day · Nov 26' warn, the honest note", old["pc"].startswith("PC report old")
          and "3 days ago" in old["pc"] and old["day"] == "last recorded day · Nov 26" and old["dayLvl"] == "warn" and "last recorded day (Nov 26" in old["note"], (old["pc"], old["day"], old["note"]))
    nf = out["nofiles-390"]
    check("d. no files: 'no order-flow day yet', '-' delta, empty states (no chart, no bars), no error", nf["day"] == "no order-flow day yet" and nf["delta"] == "-"
          and not nf["cvdPath"] and nf["hbars"] == 0 and nf["none"] == 2 and "No recorded days" in nf["hist"], nf)
    wd = out["full-1440"]
    check("d. 1440: same numbers on the wide screen", wd["delta"] == "−150" and wd["simN"] == "7 of 30" and wd["hbars"] == 30, (wd["delta"], wd["simN"]))


def main() -> int:
    static()
    builder()
    node()
    if "--no-browser" not in sys.argv:
        browser()
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
