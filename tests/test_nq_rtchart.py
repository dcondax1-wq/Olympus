"""NQ ticks (day-ascend-chart 2026-12-09, docs/NQ_PRICE_TRUTH.md): the tick aggregator, the price truth, the real-time chart page.

  a. node     tickagg.js: duplicates skipped, a late (out-of-order) trade lands in its own bar and never moves the close back in time,
              a seq GAP stops at the hole (the page reconnects and the PC replays), 1s..1h / 4h (from 18:00 ET) / D (CME day) / W buckets
              across the DST change, the tick chart (one bar per trade), market hours, the freshness badge never says LIVE on an old trade
  b. node     pricetruth.js + nqbars.freshness on the owner's REAL 12-08 numbers (chart 26,734.00 at 15:45 ET, PC 26,431.25 at 23:14
              ET, both MNQ 12-26): one contract, both times, -302.75; across the Dec 10 roll (chart MNQ 12-26, PC MNQ 03-27) never a
              difference and no "now" line; the roll rule = engine/tickrec.front_names
  c. static   the page: the vendored chart library (no CDN), text through textContent only, no market address, the public page asks
              nothing, the attribution link, the NQ look (OLYMPUS NIGHT tokens)
  d. Chromium 390 x 844: public = the "private link only" panel and NO request to /api or a market source; private (?priv=1, the
              PC's history + SSE served by the test): candles drawn, the last trade / bid / ask / spread with its time + contract, only
              the timeframes the PC offers, a sequence gap refilled by a reconnect (every trade once), the reset on a roll, the
              diagnostics panel, taps >= 44 px, no sideways scroll, no console error. AGORA_SHOTS=<dir> saves the phone shots.
    python -X utf8 -m tests.test_nq_rtchart [--static]
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
D = os.path.join(AK.WEB, "nq")

NODE = r"""
const A = require(process.argv[2]);
(async () => {
const P = await import(process.argv[3]), B = await import(process.argv[4]);
const out = {};
const T0 = Date.UTC(2026, 11, 9, 15, 0, 0);       // 10:00:00 ET Wed Dec 9 2026
// ---- a. aggregator
let g = A.create('1m'); g.reset('e1', 0, 'NQ 12-26');
const r1 = g.push(1, [[T0, 26430, 1, 26429.75, 26430, 1], [T0 + 10000, 26431, 2, 26430.75, 26431, 1], [T0 + 70000, 26432, 1, 0, 0, 0]]);
const r2 = g.push(2, [[T0 + 10000, 26431, 2, 0, 0, 1], [T0 + 70000, 26432, 1, 0, 0, 0], [T0 + 80000, 26433, 1, 0, 0, 0]]);   // 2,3 again + 4
out.dup = { applied: r2.applied, dups: r2.dups, seq: g.seq, bars: g.bars.length };
const r3 = g.push(5, [[T0 + 30000, 26420, 5, 0, 0, -1]]);                                      // late: 10:00:30 after 10:01:20
out.late = { late: r3.late, bar0: g.bars[0], close1: g.bars[1].close, quote: g.quote.px };
const r4 = g.push(8, [[T0 + 90000, 26440, 1, 0, 0, 1]]);                                       // 6, 7 missing
out.gap = { gap: r4.gap, applied: r4.applied, seq: g.seq };
const r5 = g.push(6, [[T0 + 85000, 26434, 1, 0, 0, 1], [T0 + 86000, 26435, 1, 0, 0, 1], [T0 + 90000, 26440, 1, 0, 0, 1]]);   // the replay
out.refill = { applied: r5.applied, seq: g.seq, close: g.last().close, vol: g.last().volume };
out.bad = g.push(9, [[null, 1], [T0 + 91000, -3]]).applied;
// buckets (wall clock = ET): 10:00 ET = wall 10:00
const t = T0 / 1000;
out.b = { m1: A.bucket(t + 59, '1m') - A.wall(t), m5: (A.wall(t) % 300), h4: new Date(A.bucket(t, '4h') * 1000).toISOString(),
  d: new Date(A.bucket(t, 'D') * 1000).toISOString(), dEve: new Date(A.bucket(Date.UTC(2026, 11, 9, 23, 30) / 1000, 'D') * 1000).toISOString(),
  w: new Date(A.bucket(t, 'W') * 1000).toISOString(), wSun: new Date(A.bucket(Date.UTC(2026, 11, 13, 23, 30) / 1000, 'W') * 1000).toISOString(),
  summer: new Date(A.bucket(Date.UTC(2026, 6, 1, 14, 0) / 1000, '1h') * 1000).toISOString() };
const tk = A.create('tick'); tk.reset('e', 0); tk.push(1, [[T0, 1, 1, 0, 0, 0], [T0, 2, 1, 0, 0, 0]]);
out.tick = { bars: tk.bars.map((x) => x.time), real: tk.timeOf(2) };
const h = A.create('5m'); h.reset('e', 100); out.hist = h.loadBars([[t, 1, 2, 0.5, 1.5, 10], [t + 60, 1.5, 3, 1, 2, 5], [t + 300, 2, 2, 2, 2, 1], ['x']], 60);
out.histBars = h.bars.map((x) => [x.open, x.high, x.low, x.close, x.volume]);
out.ms = { wed: A.marketState(t), halt: A.marketState(Date.UTC(2026, 11, 9, 22, 30) / 1000), sat: A.marketState(Date.UTC(2026, 11, 12, 15) / 1000),
  sunEve: A.marketState(Date.UTC(2026, 11, 13, 23, 30) / 1000), rth: A.isRTH(t), eth: A.isRTH(Date.UTC(2026, 11, 9, 8, 0) / 1000) };
const now = T0 + 60000;
out.fr = { live: A.freshness({ connected: true, nowMs: now, lastTickMs: now - 3000, lastHbMs: now - 1000 }).level,
  quiet: A.freshness({ connected: true, nowMs: now, lastTickMs: now - 400000, lastHbMs: now - 1000 }),
  stale: A.freshness({ connected: true, nowMs: now, lastTickMs: now - 3000, lastHbMs: now - 30000 }).level,
  off: A.freshness({ connected: false, nowMs: now, lastTickMs: now - 3000 }).level,
  skew: A.freshness({ connected: true, nowMs: now, skewMs: 60000, lastTickMs: now - 3000, lastHbMs: now - 1000 }).level,
  halt: A.freshness({ connected: true, nowMs: Date.UTC(2026, 11, 9, 22, 30), lastTickMs: Date.UTC(2026, 11, 9, 22, 0), lastHbMs: Date.UTC(2026, 11, 9, 22, 30) }).level };
// ---- b. price truth on the REAL 12-08 posts
const chart = { px: 26734.0, t: 1796762700, sym: 'MNQ 12-26', src: 'chart' }, pc = { px: 26431.25, t: 1796789640, sym: '', src: 'pc' };
out.c1 = P.compare(chart, pc, 1796790000);
out.c2 = P.compare(chart, { ...pc, sym: 'MNQ 03-27' }, 1796790000);
out.c3 = P.compare(chart, { ...pc, t: Date.UTC(2026, 11, 10, 15) / 1000 }, Date.UTC(2026, 11, 10, 15) / 1000);   // no psym, after the roll date: inferred Mar
out.sym = [P.parseSym('MNQ 03-27'), P.parseSym('NQH7'), P.parseSym('junk')];
out.front = [P.frontSym('NQ', Date.UTC(2026, 11, 10, 4, 59) / 1000), P.frontSym('NQ', Date.UTC(2026, 11, 10, 5, 1) / 1000), P.frontSym('MNQ', Date.UTC(2027, 2, 11, 15) / 1000)];
out.badge = [P.badge(3).level, P.badge(600).level, P.badge(4000).text];
const m = { state: 'old', dataT: 1796762700, last: 26734.0, sym: 'MNQ 12-26' };
out.f1 = B.freshness(m, B.pcNow({ price: 26431.25, t: 1796789640, psym: 'MNQ 12-26' }), 1796790000, P.compare);
out.f2 = B.freshness(m, B.pcNow({ price: 26731.25, t: 1796789640, psym: 'MNQ 03-27' }), 1796790000, P.compare);
out.f3 = B.freshness(m, B.pcNow({ price: 26431.25, t: 1796789640 }), 1796790000, P.compare);      // older PC code: no psym
out.days = [];
for (let i = 0; i < 800; i += 7) out.days.push(P.frontSym('NQ', Date.UTC(2026, 0, 1, 17) / 1000 + i * 86400));
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def node_run():
    exe = shutil.which("node")
    if not exe:
        return None
    tmp = tempfile.mkdtemp(prefix="rtchart-")
    try:
        shutil.copy(os.path.join(D, "tickagg.js"), os.path.join(tmp, "tickagg.cjs"))
        shutil.copy(os.path.join(D, "pricetruth.js"), os.path.join(tmp, "pricetruth.mjs"))
        src = open(os.path.join(D, "nqbars.js"), encoding="utf-8").read()
        open(os.path.join(tmp, "nqbars.mjs"), "w", encoding="utf-8").write(src)
        h = os.path.join(tmp, "h.cjs")
        open(h, "w", encoding="utf-8").write(NODE)
        r = subprocess.run([exe, h, os.path.join(tmp, "tickagg.cjs"), "file://" + os.path.join(tmp, "pricetruth.mjs"), "file://" + os.path.join(tmp, "nqbars.mjs")],
                           capture_output=True, text=True, timeout=120, env={**os.environ, "TZ": "UTC"})
        if r.returncode:
            print(r.stderr[-1500:])
            return {"_error": r.stderr[-600:]}
        return json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def node_checks():
    o = node_run()
    if o is None:
        check("node: present", False, "no node")
        return
    if "_error" in o:
        check("node: harness ran", False, o["_error"])
        return
    check("a1 duplicates skipped (seq 2, 3 again): only seq 4 applied", o["dup"] == {"applied": 1, "dups": 2, "seq": 4, "bars": 2}, str(o["dup"]))
    lt = o["late"]
    check("a2 a late trade lands in ITS bar (10:00:30 is that bar's newest trade: low + close 26,420, vol +5) and never moves the newer bar's close or the quote back",
          lt["late"] and lt["bar0"]["low"] == 26420 and lt["bar0"]["volume"] == 8 and lt["bar0"]["close"] == 26420 and lt["close1"] == 26433 and lt["quote"] == 26433, str(lt))
    check("a3 a seq gap stops at the hole (6..7 missing): nothing applied past it", o["gap"] == {"gap": {"from": 6, "to": 7}, "applied": 0, "seq": 5}, str(o["gap"]))
    check("a4 the replay fills the hole: 6, 7, 8 once each, the bar's close = the newest trade", o["refill"] == {"applied": 3, "seq": 8, "close": 26440, "vol": 5}, str(o["refill"]))
    check("a5 junk rows never become a price", o["bad"] == 0)
    b = o["b"]
    A_ok = True
    check("a6 buckets: 1m / 5m on the minute, 4h from 18:00 ET (18 22 02 06 10 14: 10:00 opens a bar), D = the CME day (Wed 18:00 ET -> Thu), W = its Monday, summer EDT",
          b["m1"] == 0 and b["m5"] == 0 and b["h4"] == "2026-12-09T10:00:00.000Z" and A_ok and b["d"] == "2026-12-09T00:00:00.000Z" and b["dEve"] == "2026-12-10T00:00:00.000Z"
          and b["w"] == "2026-12-07T00:00:00.000Z" and b["wSun"] == "2026-12-14T00:00:00.000Z" and b["summer"] == "2026-07-01T10:00:00.000Z", json.dumps(b))
    check("a7 the tick chart: one bar per trade (x = seq), its real time kept", o["tick"]["bars"] == [1, 2] and abs(o["tick"]["real"] - 1796828400) < 1, str(o["tick"]))
    check("a8 history 1m -> 5m: re-bucketed (O first, H max, L min, C last, V sum), junk row skipped", o["hist"] == 3 and o["histBars"] == [[1, 3, 0.5, 2, 15], [2, 2, 2, 2, 1]], str(o["histBars"]))
    check("a9 CME hours: Wed open, 17:30 ET halt, Saturday weekend, Sunday 18:30 ET open; RTH 10:00 yes, 03:00 no",
          o["ms"] == {"wed": "open", "halt": "halt", "sat": "weekend", "sunEve": "open", "rth": True, "eth": False}, str(o["ms"]))
    f = o["fr"]
    check("a10 freshness: LIVE only with a trade <= 10 s; quiet says how long (holiday?); stale without a heartbeat; offline; the PC's clock skew counts; the halt says so",
          f["live"] == "live" and f["quiet"]["level"] == "quiet" and "6 min" in f["quiet"]["text"] and "holiday" in f["quiet"]["text"] and f["stale"] == "stale"
          and f["off"] == "offline" and f["skew"] == "quiet" and f["halt"] == "closed", json.dumps(f))
    c1, c2, c3 = o["c1"], o["c2"], o["c3"]
    check("b1 the owner's 12-08 numbers: one contract (MNQ 12-26 · Dec), chart 15:45 ET, PC 23:14 ET, -302.75",
          c1["same"] and c1["gap"] == -302.75 and "MNQ 12-26 · Dec" in c1["text"] and "15:45 ET" in c1["text"] and "23:14 ET" in c1["text"] and "-302.75" in c1["text"], c1["text"])
    check("b2 across the roll (chart MNQ 12-26, PC MNQ 03-27): 'Different contracts', no number", c2["mixed"] and c2["gap"] is None and "Not compared" in c2["text"] and "-" not in c2["text"].split("Not")[1], c2["text"])
    check("b3 an older PC (no psym) after the Dec 10 roll: the contract is read off the roll date and the figures are not compared", c3["mixed"] and "by the roll date" in c3["text"], c3["text"])
    s = o["sym"]
    check("b4 contract names: 'MNQ 03-27' -> MNQH7 · Mar; 'NQH7' -> NQ 03-27; junk -> null",
          s[0]["code"] == "MNQH7" and s[0]["label"] == "MNQ 03-27 · Mar" and s[1]["label"] == "NQ 03-27 · Mar" and s[2] is None, json.dumps(s))
    check("b5 the roll: Dec 9 23:59 ET NQ 12-26, Dec 10 00:01 ET NQ 03-27, Mar 11 2027 MNQ 06-27", o["front"] == ["NQ 12-26", "NQ 03-27", "MNQ 06-27"], str(o["front"]))
    try:
        import datetime as dt
        from engine import tickrec
        want = [tickrec.front_names(["NQ"], dt.date(2026, 1, 1) + dt.timedelta(days=i))[0] for i in range(0, 800, 7)]
        check("b6 the page's roll rule = engine/tickrec.front_names (800 days)", o["days"] == want, str([(a, b) for a, b in zip(o["days"], want) if a != b][:3]))
    except Exception as e:  # noqa: BLE001
        check("b6 the page's roll rule = engine/tickrec.front_names (800 days)", False, str(e))
    check("b7 badge: 3 s live, 10 min recent, 67 min STALE", o["badge"][:2] == ["live", "recent"] and o["badge"][2].startswith("STALE"), str(o["badge"]))
    f1, f2, f3 = o["f1"], o["f2"], o["f3"]
    check("b8 the chart card (nqbars.freshness): 'Chart stopped 15:45 ET at 26,734.00 · PC price 23:14 ET 26,431.25 (-302.75) · MNQ 12-26 · Dec' + the PC line",
          f1["stopped"] and f1["pc"] and "15:45 ET at 26,734.00" in f1["text"] and "23:14 ET 26,431.25 (-302.75)" in f1["text"] and "MNQ 12-26 · Dec" in f1["text"], f1["text"])
    check("b9 the chart card across the roll: two contracts named, no difference, no 'now' line", f2.get("mixed") and f2["pc"] is None and "Different contracts" in f2["text"], f2["text"])
    check("b10 the chart card with an older PC (no psym), same month by the roll date: still compared, labelled", f3["pc"] and "MNQ 12-26 · Dec" in f3["text"], f3["text"])


def static_checks():
    html = AK.read(os.path.join(D, "rtchart.html"))
    js = AK.read(os.path.join(D, "rtchart.js"))
    css = AK.read(os.path.join(D, "rtchart.css"))
    agg = AK.read(os.path.join(D, "tickagg.js"))
    pt = AK.read(os.path.join(D, "pricetruth.js"))
    check("c1 the files", all((html, js, css, agg, pt)))
    check("c2 the vendored chart library (no CDN), the attribution link", "vendor/lightweight-charts.standalone.production.js?v=5.2.1" in js and "tradingview.com" in html
          and not re.search(r"https?://(?!www\.tradingview\.com)", html + js + css + agg + pt))
    check("c3 text through textContent only (no innerHTML / insertAdjacentHTML / eval)", not re.search(r"innerHTML|insertAdjacentHTML|\beval\(|new Function", js + agg + pt))
    check("c4 the stream only on the private link (same origin /api/next/ticks/, /site/ or ?priv=1)", "const API = '/api/next/ticks/'" in js and "/^\\/site\\//.test(location.pathname)" in js)
    check("c5 NQ Summit tokens (#0f1012 page, #1a1b1e cards, #2a2d31 lines, gold #f1c14b, mint #77db89; no violet), no brown/olive",
          all(x in css for x in ("#0f1012", "#1a1b1e", "#2a2d31", "#f1c14b", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and not re.search(r"olive|brown|#8b4513|#808000", css, re.I))
    check("c6 paints in requestAnimationFrame, series.update per touched bar (setData only on history / a big late batch)",
          "requestAnimationFrame(flush)" in js and "S.series.update(candle(b), hist)" in js and js.count("S.series.setData(") == 1)
    check("c7 a gap reconnects from the last seq (the PC replays), reset / roll reload history, a heartbeat watchdog",
          "if (gap) { S.diag.gaps++; S.diag.backfills++; connect(); }" in js and "on('reset'" in js and "Date.now() - S.lastMsg > 15000" in js)
    check("c8 the page says the contract + time of the last trade, and never 'LIVE' without a fresh trade", "P.parseSym(S.sym)" in js and "A.freshness(" in js)
    check("c9 drawing tools + alerts sit in a closed Tools panel, not on the default view", '<details class="rt-tools"' in html and "open" not in re.search(r'<details class="rt-tools"[^>]*>', html).group(0))
    sv = AK.read(os.path.join(AK.ROOT, "engine", "tickstream.py"))
    check("c10 the PC side is GET-only and read-only (tests.test_tickstream red-teams it)", "@router.post" not in sv and "STREAM_LIFE_S" in sv and "MAX_STREAMS" in sv)
    nb = AK.read(os.path.join(D, "nqbars.js"))
    ch = AK.read(os.path.join(D, "nqchart.js"))
    check("c11 the chart view passes pricetruth.compare (off the eager budget); every page module loads nqbars b4", "import * as PT from './pricetruth.js?v=1'" in ch
          and "B.freshness(m, S.pc, Date.now() / 1000, PT.compare)" in ch and "pricetruth" not in nb.split("export const KIND")[0] and not any(
        "nqbars.js?v=b3" in AK.read(os.path.join(dp, f)) for dp, _, fs in os.walk(AK.WEB) for f in fs if f.endswith((".js", ".html")) and f != "sw.js"))   # sw.js: the lead's row


def sse(events):
    return "".join(f"event: {k}\ndata: {json.dumps(v)}\n\n" for k, v in events)


def browser_checks():
    import time as _t
    now = _t.time()
    t0 = int((now - 1800) // 60 * 60)
    bars = []
    p = 26430.0
    for i in range(30):
        o = p; c = round((o + ((i * 7) % 5 - 2) * 0.75) * 4) / 4
        bars.append([t0 + i * 60, o, max(o, c) + 1, min(o, c) - 1, c, 100 + i])
        p = c
    hist = {"ok": True, "epoch": "ep1", "seq": 100, "sym": "NQ 12-26", "sym_src": "recorder", "base": "1m", "server_ms": int(now * 1000), "last_tick_ms": int(now * 1000) - 2000,
            "catching_up": False, "bars": bars, "tfs": ["tick", "1s", "5s", "15s", "30s", "1m", "2m", "3m", "5m", "15m", "30m", "1h", "4h"]}
    tick = lambda s, dt_ms, px: [int(now * 1000) - 1500 + dt_ms, px, 2, px - 0.25, px, 1]   # noqa: E731
    first = sse([("hello", {"epoch": "ep1", "seq": 100, "sym": "NQ 12-26"}),
                 ("t", {"s": 101, "a": [tick(101, 0, p + 0.25), tick(102, 10, p + 0.5)]}),
                 ("t", {"s": 105, "a": [tick(105, 40, p + 1.25)]}),                     # 103, 104 missing: a gap
                 ("hb", {"seq": 105, "server_ms": int(now * 1000), "last_tick_ms": int(now * 1000) - 1400, "sym": "NQ 12-26"})])
    replay = sse([("hello", {"epoch": "ep1", "seq": 102, "sym": "NQ 12-26"}),
                  ("t", {"s": 103, "a": [tick(103, 20, p + 0.75), tick(104, 30, p + 1.0), tick(105, 40, p + 1.25)]}),
                  ("hb", {"seq": 105, "server_ms": int(now * 1000), "last_tick_ms": int(now * 1000) - 1400, "sym": "NQ 12-26"})])
    srv, origin = AK.serve()
    calls = {"hist": 0, "stream": []}
    try:
        with AK.browser() as br:
            # public: nothing asked
            ctx, pg, errs, seen, off = AK.page(br, origin)
            pg.goto(f"{origin}/nq/rtchart.html")
            pg.wait_for_function("window.RTCHART && window.RTCHART.ready()", timeout=60000)
            pg.wait_for_timeout(800)
            api = [u for u in seen if "/api/" in u]
            check("d1 public: the 'private link only' panel, no price, no /api request, no market source",
                  pg.is_visible("#rtOff") and not pg.is_visible("#rtBox") and not api and not [u for u in off if "ntfy" not in u], f"api={api} off={off[:3]}")
            check("d2 public: no sideways scroll, taps >= 44 px", AK.no_sideways(pg) and not AK.taps(pg), str(AK.taps(pg)))
            AK.shot(pg, "rtchart-public")
            ctx.close()
            # private: the PC's history + stream
            ctx, pg, errs, seen, off = AK.page(br, origin)

            def route_api(r):
                u = r.request.url
                if "/api/next/ticks/history" in u:
                    calls["hist"] += 1
                    return r.fulfill(status=200, content_type="application/json", body=json.dumps(hist))
                if "/api/next/ticks/stream" in u:
                    calls["stream"].append(u)
                    body = first if len(calls["stream"]) == 1 else replay if len(calls["stream"]) == 2 else sse([("hb", {"seq": 105, "server_ms": int(_t.time() * 1000), "last_tick_ms": int(now * 1000) - 1400})])
                    return r.fulfill(status=200, content_type="text/event-stream", headers={"Cache-Control": "no-store"}, body=body)
                return r.fallback()
            pg.route("**/api/next/ticks/**", route_api)
            pg.goto(f"{origin}/nq/rtchart.html?priv=1")
            pg.wait_for_function("window.RTCHART && window.RTCHART.ready() && window.RTCHART.state().seq >= 105", timeout=60000)
            pg.wait_for_timeout(1500)
            st = pg.evaluate("window.RTCHART.state()")
            check("d3 private: history + stream: 30 1m bars, the gap (103-104) refilled by a reconnect from seq 102, every trade once",
                  st["bars"] >= 30 and st["seq"] == 105 and st["stats"]["gaps"] == 1 and st["stats"]["ticks"] == 5
                  and "since=102" in calls["stream"][1], f"{st} {calls['stream'][:3]}")
            q = pg.evaluate("[document.getElementById('rtLast').textContent, document.getElementById('rtLastT').textContent, document.getElementById('rtBid').textContent, document.getElementById('rtSpread').textContent, document.getElementById('rtSym').textContent]")
            check("d4 the last trade with its time + contract, bid, spread in ticks, the contract chip", q[0] == f"{p + 1.25:,.2f}" and " ET · NQ 12-26 · Dec" in q[1] and q[2] == f"{p + 1.0:,.2f}" and q[3] == "1 tick" and q[4].startswith("NQ 12-26 · Dec"), str(q))
            tfs = pg.evaluate("[...document.querySelectorAll('#rtTfs button')].map((b) => b.textContent)")
            check("d5 only the timeframes the PC offers (no D / W with one day of ticks)", tfs == hist["tfs"], str(tfs))
            cnv = pg.evaluate("document.querySelectorAll('#rtChart canvas').length")
            check("d6 the chart drew (canvases), the legend reads the last bar", cnv >= 2 and "O " in pg.text_content("#rtLeg"), str(cnv))
            pg.click("#rtTools summary"); pg.click("#rtDiagBtn"); pg.wait_for_timeout(1200)
            dg = pg.text_content("#rtDiag")
            check("d7 diagnostics: link, contract, epoch, last seq, gaps refilled, reconnects", all(k in dg for k in ("private", "NQ 12-26", "ep1", "105", "gaps refilled")), dg[:200])
            check("d8 no sideways scroll, taps >= 44 px, no console error", AK.no_sideways(pg) and not AK.taps(pg) and not errs, f"{AK.taps(pg)} {errs[:3]}")
            AK.shot(pg, "rtchart-private")
            pg.click("#rtFs"); pg.wait_for_timeout(500)
            box = pg.evaluate("(() => { const r = document.getElementById('rtBox').getBoundingClientRect(); return [r.width, r.height]; })()")
            check("d9 full screen: the chart fills the phone", box[0] >= 389 and box[1] >= 840, str(box))
            AK.shot(pg, "rtchart-fullscreen")
            ctx.close()
    finally:
        srv.shutdown()


def main():
    static_checks()
    node_checks()
    if "--static" not in sys.argv:
        browser_checks()
    return AK.finish()


if __name__ == "__main__":
    raise SystemExit(main())
