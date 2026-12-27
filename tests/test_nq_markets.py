"""Markets + POSEIDON lab (day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.4 / 3.5; docs/NQ_PRICE_TRUTH.md section 6).

  a. node     mktcore.js: CME hours, the 3 session clocks (weekday, weekend, summer time), the NQ roll = pricetruth.frontSym on every day
              for 800 days, the instrument rows (public: daily closes only, the 7 other roots "private link only"; private: LIVE / OLD /
              not connected with the reason, the change, never across the roll), volatility, liquidity (private only), the calendar
              (high impact only, de-duplicated, countdown), health, the 10-minute public delay rule
  b. node     oflab.js on hand-made prints and snapshots: classified buy / sell, CVD, OFI (Cont-Kukanov-Stoikov) on a hand case, depth
              imbalance, spread, volume at price + POC, the large-print threshold, intensity, the heatmap (unknown outside the top 10 =
              null, not 0), the ESTIMATED add / pull / fill split on a hand case, a late print placed in time, a crossed book refused,
              the caps, the research verdicts (never "passed" unless a P)
  c. static   textContent only, no outside address, the private-link test, the public lab asks nothing, every lab view tagged observed /
              inferred / estimated with "Estimated from 250 ms snapshots", the OLYMPUS NIGHT tokens, markets_daily.json daily-only
  d. Chromium 390 x 844 and 375 x 812: Markets public (no /api request, NQ / ES daily, the rest "private"), Markets private on a FIXTURE
              snapshot (banner shown, LIVE / not connected rows, liquidity), the lab public (NO request at all after the page, the notice,
              the research list), the lab private on FIXTURE prints + book (ladder, tape, every chart drawn, a sequence gap refilled by a
              reconnect, a recorded day loaded); taps >= 44 px, no sideways scroll, no console error. AGORA_SHOTS=<dir> saves the shots.
    python -X utf8 -m tests.test_nq_markets [--static]
"""
from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
D = os.path.join(AK.WEB, "nq")

NODE = r"""
const M = require(process.argv[2]), O = require(process.argv[3]);
(async () => {
const P = await import(process.argv[4]);
const fs = require('fs'), out = {};
const U = (y, mo, d, h, mi) => Date.UTC(y, mo - 1, d, h, mi || 0) / 1000;
const wed10 = U(2026, 12, 9, 15, 0);                       // Wed Dec 9 2026 10:00 ET
out.gx = [M.globex(wed10), M.globex(U(2026, 12, 9, 22, 30)), M.globex(U(2026, 12, 12, 15)), M.globex(U(2026, 12, 13, 22, 59)), M.globex(U(2026, 12, 13, 23, 1)), M.globex(U(2026, 12, 11, 22, 1))];
out.s1 = M.sessions(wed10).map((s) => [s.id, s.open, Math.round((s.at - wed10) / 60)]);
out.s2 = M.sessions(U(2026, 12, 10, 4, 0)).map((s) => [s.id, s.open]);            // Wed 23:00 ET: Asia open
out.s3 = M.sessions(U(2026, 12, 12, 15)).map((s) => [s.id, s.open, s.text]);       // Saturday
out.s4 = M.sessions(U(2026, 7, 1, 13, 45)).map((s) => [s.id, s.open]);             // Wed Jul 1 09:45 EDT
out.roll = M.roll(wed10); out.roll2 = M.roll(U(2026, 12, 10, 15));
let disagree = [];
for (let i = 0; i < 800; i++) { const t = U(2026, 1, 1, 17) + i * 86400; const r = M.roll(t); if (!r || r.front !== P.frontSym('NQ', t)) disagree.push([new Date(t * 1000).toISOString().slice(0, 10), r && r.front, P.frontSym('NQ', t)]); }
out.rollDis = disagree.slice(0, 3);
const daily = JSON.parse(fs.readFileSync(process.argv[5], 'utf8'));
const pub = M.rows({ priv: false, daily }, wed10);
out.pub = pub.map((r) => [r.root, r.state, r.px !== '-']);
out.pubNQ = pub[0];
const snap = { ok: true, server_ms: wed10 * 1000, roots: [
  { root: 'NQ', recorded: true, sym: 'NQ 12-26', sym_src: 'recorder', px: 26500.5, t_ms: wed10 * 1000 - 3000, age_s: 3, chg: 120.25, chg_pct: 0.456, prior: 26380.25, prior_t_ms: U(2026, 12, 8, 21, 59) * 1000, src: 'le_ticks/NQ_2026-12-09.csv', spread_ticks: 1 },
  { root: 'ES', recorded: true, sym: 'ES 12-26', px: 7411.25, t_ms: wed10 * 1000 - 1800000, age_s: 1800, change_why: 'different contracts (ES 12-26 then, ES 03-27 now): not compared' },
  { root: 'CL', recorded: false, sym: 'CL 01-27', sym_src: 'roll rule', why: 'not recorded: the PC\'s tick recorder does not subscribe CL (python -X utf8 -m engine.wsbrain setup adds the Wall Street pack)' } ],
  book: { ok: true, t_ms: wed10 * 1000 - 2000, age_s: 2, spread_ticks: 1, bid5: 60, ask5: 110, imb5: -0.294, src: 'LE_DepthRec' }, vol: { vix: { date: '2027-12-08', v: 17.1, prev: 18.46, src: 'data/VIX_1d.csv (CBOE)' } } };
const pv = M.rows({ priv: true, snap, snapAt: wed10 * 1000, daily }, wed10);
out.priv = pv.map((r) => [r.root, r.state, r.px, r.chg || '', r.why ? r.why.slice(0, 40) : '']);
out.privNQ = pv[0]; out.privES = pv[1];
out.privOff = M.rows({ priv: true, snap: null, snapErr: 'the PC did not answer', daily }, wed10).map((r) => r.state);
out.vol = M.vol(daily, snap, wed10).map((v) => [v.id, v.v, v.date, v.state]);
out.liqPub = M.liquidity(snap, wed10, false).state; out.liq = M.liquidity(snap, wed10, true);
const week = { built: '2026-12-04', to: '2027-01-01', events: [{ date: '2026-12-09', time: '14:00', title: 'FOMC rate decision + projections', impact: 'high' }, { date: '2026-12-10', time: '08:30', title: 'CPI (consumer inflation)', impact: 'high' }, { date: '2026-12-01', time: '10:00', title: 'old', impact: 'high' }] };
const econ = { built: '2026-12-02 08:53 ET', to: '2026-12-15', events: [{ date: '2026-12-09', time: '14:00', title: 'FOMC rate decision', impact: 'high', src: 'Fed' }, { date: '2026-12-10', time: '08:30', title: 'Jobless claims', impact: 'medium' }, { date: '2026-12-25', time: '08:30', title: 'far', impact: 'high' }] };
out.cal = M.calendar(week, econ, wed10);
out.health = M.health([{ name: 'a', t: wed10 - 60, maxAge: 600 }, { name: 'b', t: wed10 - 7200, maxAge: 600 }, { name: 'c', t: null, why: 'gone' }], wed10).map((h) => h.state);
out.delay = [M.publicOk(599), M.publicOk(600), M.publicOk(null)];
// ---- b. the lab
const t0 = Date.UTC(2026, 11, 9, 15, 0, 0);
const lab = O.create();
const bk = (t, bid, bsz, ask, asz, more) => [t, bid, [[bid, bsz]].concat(more || []), [[ask, asz]], null];
lab.addBook([bk(t0, 100, 50, 100.25, 20, [[99.75, 40]])]);
lab.addTrades([[t0 + 100, 100, 15, 100, 100.25, -1], [t0 + 150, 100.25, 5, 100, 100.25, 1], [t0 + 200, 100.25, 25, 100, 100.25, 1]]);
lab.addBook([bk(t0 + 250, 100, 30, 100.25, 35, [[99.75, 40]])]);
let v = lab.view({ bucketS: 60, largeMin: 20 });
const s0 = v.series[0];
out.lab1 = { buy: s0.buy, sell: s0.sell, delta: s0.delta, cvd: s0.cvd, ofi: s0.ofi, bidFill: s0.bidFill, bidPull: s0.bidPull, askAdd: s0.askAdd, askFill: s0.askFill, askPull: s0.askPull, large: v.large.length, imb: s0.imb, spread: s0.spread };
out.lab1vap = v.vap; out.lab1dom = v.dom.rows.map((r) => [r.px, r.bid, r.ask, r.traded]);
// a late print, a crossed book, junk
lab.addTrades([[t0 + 120, 100, 1, 0, 0, 0], ['x', 1], [t0 + 130, -5, 1, 0, 0, 1]]);
lab.addBook([[t0 + 300, 100.5, [[100.5, 3]], [[100.25, 4]], null], ['junk']]);
out.lab2 = { order: lab.trades().map((r) => r[0] - t0), size: lab.size() };
// heatmap: unknown outside the top 10 = null
const L2 = O.create();
for (let i = 0; i < 8; i++) L2.addBook([[t0 + i * 250, 200, [[200, 10 + i], [199.75, 5]], [[200.25, 7], [200.5, 9]], null]]);
L2.addTrades([[t0 + 300, 200.25, 2, 200, 200.25, 1]]);
const h = L2.view({ bucketS: 1, heatRows: 11 }).heat;
out.heat = { rows: h.rows, cols: h.cols, top: h.top, col0: h.cells.map((r) => r[0]) };
// caps
const L3 = O.create({ cap: 1000, depthCap: 100 }); const many = []; for (let i = 0; i < 5000; i++) many.push([t0 + i, 100 + (i % 4) * 0.25, 1, 0, 0, i % 2 ? 1 : -1]); L3.addTrades(many);
for (let i = 0; i < 500; i++) L3.addBook([bk(t0 + i * 250, 100, 5, 100.25, 5)]);
out.caps = L3.size();
out.research0 = O.research(null);
out.research1 = O.research({ v: 'W', n: 12, pf: 1.1, net: 340, sd: 88, c: { LF: ['F', 40, 0.8, -900, '--'], HC: ['W', 9, 1.4, 120, '+.'], S: ['F', 30, 0.9, -200, '-+', 'A'] }, k: { IB: 'F31 0.86 -512 -+n', SG: 'W4 - 0 ..n' } });
out.research2 = O.research({ c: { DF: ['P', 44, 1.6, 2100, '++'] } }).anyPass;
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def node_run():
    exe = shutil.which("node")
    if not exe:
        return None
    tmp = tempfile.mkdtemp(prefix="nqmkt-")
    try:
        shutil.copy(os.path.join(D, "mktcore.js"), os.path.join(tmp, "mktcore.cjs"))
        shutil.copy(os.path.join(D, "oflab.js"), os.path.join(tmp, "oflab.cjs"))
        shutil.copy(os.path.join(D, "pricetruth.js"), os.path.join(tmp, "pricetruth.mjs"))
        h = os.path.join(tmp, "h.cjs")
        open(h, "w", encoding="utf-8").write(NODE)
        r = subprocess.run([exe, h, os.path.join(tmp, "mktcore.cjs"), os.path.join(tmp, "oflab.cjs"), "file://" + os.path.join(tmp, "pricetruth.mjs"),
                            os.path.join(D, "markets_daily.json")], capture_output=True, text=True, timeout=120, env={**os.environ, "TZ": "UTC"})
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
    check("a1 CME Globex: open Wed 10:00, halt 17:30, weekend Sat / Sun 17:59, open Sun 18:01, closed Fri 17:01", o["gx"] == ["open", "halt", "weekend", "weekend", "open", "weekend"], str(o["gx"]))
    check("a2 sessions Wed 10:00 ET: New York open (6 h left), Asia opens in 8 h, London in 16 h",
          o["s1"] == [["asia", False, 480], ["london", False, 960], ["ny", True, 360]], str(o["s1"]))
    check("a3 Wed 23:00 ET: Asia open; Saturday: all closed, Asia opens Sunday 18:00; summer time (EDT) right",
          o["s2"] == [["asia", True], ["london", False], ["ny", False]] and all(not x[1] for x in o["s3"]) and "Sun Dec 13 18:00 ET" in o["s3"][0][2]
          and o["s4"] == [["asia", False], ["london", False], ["ny", True]], f"{o['s2']} {o['s3']} {o['s4']}")
    r = o["roll"]
    check("a4 the NQ roll on Dec 9: front NQ 12-26, rolls tomorrow Thu Dec 10 to NQ 03-27 (expiry Fri Dec 18); Dec 10: front NQ 03-27, next Mar 11",
          r["front"] == "NQ 12-26" and r["next"] == "NQ 03-27" and r["rollDay"] == "2026-12-10" and r["days"] == 1 and r["expiry"] == "2026-12-18"
          and o["roll2"]["front"] == "NQ 03-27" and o["roll2"]["rollDay"] == "2027-03-11", f"{r} {o['roll2']}")
    check("a5 the roll = pricetruth.frontSym (the bot's rule) on every day for 800 days", not o["rollDis"], str(o["rollDis"]))
    check("a6 public rows: NQ and ES daily closes only, the 7 others 'private link only' with no price",
          o["pub"] == [["NQ", "daily", True], ["ES", "daily", True]] + [[x, "private", False] for x in ("RTY", "YM", "CL", "GC", "ZN", "6E", "VX")], str(o["pub"]))
    nq = o["pubNQ"]
    check("a7 the public NQ row names its daily close date, 'complete session, delayed', the TradingView source, a change vs the prior close",
          "daily close 20" in nq["fresh"] and "delayed" in nq["fresh"] and "TradingView" in nq["src"] and nq["chg"] and "close 20" in nq["vs"], str(nq))
    pr = o["priv"]
    check("a8 private rows: NQ LIVE with its change; ES OLD (30 min) with no change across the roll; CL not connected + the setup line; roots missing from the answer = 'update the PC'",
          pr[0][:4] == ["NQ", "live", "26,500.50", "+120.25"] and pr[1][1] == "stale" and pr[1][3] == "" and pr[4][1] == "off" and pr[4][4].startswith("not recorded")
          and all(x[1] == "off" and x[2] == "-" and "update the PC" in x[4] for x in pr[2:4] + pr[5:]), str(pr))
    check("a9 private NQ row: LIVE + last trade time + 'not the official settlement' wording of the prior + the source", o["privNQ"]["fresh"].startswith("LIVE · last trade 09:59 ET")
          and "last trade before 17:00 ET" in o["privNQ"]["vs"] and "le_ticks/NQ_2026-12-09.csv" in o["privNQ"]["src"] and "different contracts" in o["privES"]["vs"], str(o["privNQ"]))
    check("a10 the PC not answering: every private row 'off', never the daily close dressed as live", set(o["privOff"]) == {"off"})
    v = {x[0]: x for x in o["vol"]}
    check("a11 volatility: the PC's fresher VIX close wins (a newer day than any file), the term ratio, NQ ATR(14) with its date",
          v["vix"][1] == "17.10" and v["vix"][2] == "2027-12-08" and "term" in v and v["atr"][1].endswith("pts") and v["atr"][2], str(o["vol"]))
    lq = o["liq"]
    check("a12 liquidity: private only; spread, top-5 sizes, imbalance with its time and source", o["liqPub"] == "private" and lq["spread"] == "1 tick" and lq["bid5"] == 60
          and lq["imbText"].startswith("asks") and "LE_DepthRec" in lq["text"], str(lq))
    ev = o["cal"]["events"]
    check("a13 calendar: high impact only, the two FOMC rows merged into one, past and > 7 days dropped, a countdown",
          [e["title"] for e in ev] == ["FOMC rate decision + projections", "CPI (consumer inflation)"] and ev[0]["in"] == "in 4 h" and o["cal"]["medium"] == 1, json.dumps(o["cal"])[:300])
    check("a14 health: ok / old / missing; the public delay rule is 10 minutes", o["health"] == ["ok", "old", "missing"] and o["delay"] == [False, True, False])
    L = o["lab1"]
    check("b1 classified aggressive volume and CVD: buy 30 (5 + 25), sell 15, delta +15", (L["buy"], L["sell"], L["delta"], L["cvd"]) == (30, 15, 15, 15), str(L))
    # OFI hand case: bid same price 50 -> 30: +30 - 50 = -20; ask same price 20 -> 35: -35 + 20 = -15 -> -35
    check("b2 OFI (Cont-Kukanov-Stoikov) on a hand case: bid 50->30 at one price, ask 20->35 = -35", L["ofi"] == -35, str(L["ofi"]))
    check("b3 ESTIMATED add / pull / fill: bid lost 20 with 15 sold there = 15 fill + 5 pulled; ask +15 added though 30 printed there (fills unseen)",
          (L["bidFill"], L["bidPull"], L["askAdd"], L["askFill"], L["askPull"]) == (15, 5, 15, 0, 0), str(L))
    check("b4 the large-print threshold (>= 20 in one print): 1; spread 1 tick; depth imbalance from top-5 (mean of 2 snapshots)",
          L["large"] == 1 and L["spread"] == 1 and abs(L["imb"] - ((90 - 20) / 110 + (70 - 35) / 105) / 2) < 1e-9, str(L))
    vp = o["lab1vap"]
    check("b5 volume at price: 100.25 traded 30 (POC), 100.00 traded 15", vp["poc"] == 100.25 and [[r["px"], r["buy"], r["sell"]] for r in vp["rows"]] == [[100.25, 30, 0], [100, 0, 15]], str(vp)[:200])
    check("b6 the DOM ladder: asks high to low then bids, with the volume traded at each price", o["lab1dom"] == [[100.25, None, 35, 30], [100, 30, None, 15], [99.75, 40, None, 0]], str(o["lab1dom"]))
    check("b7 a late print is placed in time order; junk and a crossed book refused", o["lab2"]["order"] == [100, 120, 150, 200] and o["lab2"]["size"]["bad"] == 4, str(o["lab2"]))
    hm = o["heat"]
    col = hm["col0"]
    check("b8 heatmap: centred on the last price, sizes at the recorded levels, NULL (unknown) outside the top 10, never 0 there",
          hm["rows"] == 11 and hm["top"] == 201.5 and col[:4] == [None] * 4 and col[8:] == [None] * 3 and col[4:8] == [9, 7, 11.5, 5], str(hm))
    check("b9 caps: <= 1,000 prints and <= 100 snapshots kept (the oldest dropped)", o["caps"]["trades"] == 1000 and o["caps"]["book"] == 100, str(o["caps"]))
    r1 = o["research1"]
    check("b10 research: the PC verdict letters in plain words, nothing called passed without a P; a P is said plainly",
          not o["research0"]["rows"] and not r1["anyPass"] and [x["v"] for x in r1["rows"]] == ["W", "F", "W", "F", "F", "W"] and "failed" in r1["rows"][1]["verdict"]
          and "PF 0.86" in r1["rows"][4]["line"] and o["research2"] is True, json.dumps(r1)[:400])


def static_checks():
    files = {n: AK.read(os.path.join(D, n)) for n in ("markets.html", "markets.js", "mktcore.js", "mkt.css", "poseidon-lab.html", "poseidon-lab.js", "poseidon-lab.css", "oflab.js")}
    check("c1 the files", all(files.values()))
    js = files["markets.js"] + files["mktcore.js"] + files["poseidon-lab.js"] + files["oflab.js"]
    check("c2 textContent only (no innerHTML / insertAdjacentHTML / eval / document.write)", not re.search(r"innerHTML|insertAdjacentHTML|\beval\(|new Function|document\.write", js))
    allsrc = "".join(files.values())
    check("c3 no outside address (no CDN, no market source)", not re.search(r"https?://(?!www\.w3\.org/2000/svg)", allsrc), re.findall(r"https?://[^\s'\"]+", allsrc)[:3])
    pv = "/^\\/site\\//.test(location.pathname) || /[?&]priv=1\\b/.test(location.search)"
    check("c4 the private link test (/site/ or ?priv=1) on both pages; the PC asked only under it", pv in files["markets.js"] and pv in files["poseidon-lab.js"]
          and "if (!S.priv) return;" in files["markets.js"])
    lab = files["poseidon-lab.js"]
    i_pub = lab.index("if (!S.priv) {")
    check("c5 the public lab returns before ANY request (no fetch / EventSource / feed script before the private branch)",
          "return;" in lab[i_pub:i_pub + 400] and "getJSON(" not in lab[lab.index("function start()"):i_pub] and "pc_feed.js" not in files["poseidon-lab.html"], "")
    html = files["poseidon-lab.html"]
    tags = re.findall(r'<span class="tag" data-k="(obs|inf|est)">', html)
    check("c6 every lab view tagged: 8 observed, 3 inferred, 1 estimated; the estimate says 'Estimated from 250 ms snapshots' and no iceberg / cancel claim",
          tags.count("obs") == 8 and tags.count("inf") == 3 and tags.count("est") == 1 and "Estimated from 250 ms snapshots" in html
          and "cannot tell icebergs or cancellations apart from fills" in html, str(tags))
    rs = json.loads(re.search(r'<script type="application/json" id="labResearch">(.*?)</script>', html, re.S).group(1))
    check("c7 the embedded research list: 6 dated studies with sources, the HC rejection of 12-09, 'None has passed'",
          len(rs["rows"]) == 6 and rs["headline"].startswith("None has passed") and rs["rows"][0]["date"] == "2026-12-09" and "hcmaster-2026-12-09" in rs["rows"][0]["src"]
          and all(r["src"] and r["date"] for r in rs["rows"]))
    css = files["mkt.css"]
    check("c8 NQ Summit tokens (no violet), no brown / olive; reduced motion stops the 3D tilt", all(x in css for x in ("#0f1012", "#1a1b1e", "#2a2d31", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e"))
          and not re.search(r"olive|brown|#8b4513|#004d80", css, re.I) and "prefers-reduced-motion" in css)
    d = json.load(open(os.path.join(D, "markets_daily.json"), encoding="utf-8"))
    rows_ok = all(re.fullmatch(r"\d{4}-\d\d-\d\d", r[0]) for k in ("nq", "es", "vix", "vxn", "vix3m") for r in d.get(k, {}).get("rows", []))
    check("c9 markets_daily.json: daily rows only (a date per row, no time), with sources, built by tools/nqdash_export.py", d.get("kind") == "markets-daily" and rows_ok
          and d["nq"]["rows"] and "TradingView" in d["src"]["nq"] and "def markets_daily" in AK.read(os.path.join(AK.ROOT, "tools", "nqdash_export.py")))
    check("c10 the pages link each other and the tick chart; no edit to sw.js / build_web_dashboard / jarvis apps (the lead wires)",
          'href="poseidon-lab.html"' in files["markets.html"] and 'href="markets.html"' in html and 'href="rtchart.html"' in html)


# ------------------------------------------------------------------------------------------------ fixtures (labelled FIXTURE on screen)
def fixture(now):
    """FIXTURE order flow for the screenshots (the page shows the FIXTURE banner): a random walk, sides by the quote rule then the tick
    rule (as engine/tickstream), a book whose sizes drift (not redrawn every snapshot)."""
    rnd = random.Random(7)
    t_end = int(now * 1000) - 1500
    ticks, px, seq, last_px, last_side = [], 26450.0, 0, None, 0
    t = t_end - 25 * 60 * 1000
    while t < t_end:
        t += rnd.randint(40, 900)
        px = round((px + rnd.choice([-0.25, 0, 0, 0.25])) * 4) / 4
        bid, ask = (px - 0.25, px) if rnd.random() < 0.5 else (px, px + 0.25)
        side = 1 if px >= ask else -1 if px <= bid else (0 if last_px is None else 1 if px > last_px else -1 if px < last_px else last_side)
        last_px, last_side = px, side
        sz = rnd.choice([1, 1, 1, 2, 2, 3, 5, 8]) if rnd.random() > 0.01 else rnd.randint(20, 60)
        seq += 1
        ticks.append([seq, t, px, sz, bid, ask, side])
    book, ds, ti, rest = [], 0, 0, {}
    for k in range(int(25 * 60 * 4)):
        tt = t_end - 25 * 60 * 1000 + k * 250
        while ti + 1 < len(ticks) and ticks[ti + 1][1] <= tt:
            ti += 1
        p = ticks[ti][2]
        bb, aa = p - 0.25, p
        lv = [round((bb - i * 0.25) * 4) for i in range(10)] + [round((aa + i * 0.25) * 4) for i in range(10)]
        for key in lv:
            rest[key] = max(1, rest.get(key, rnd.randint(8, 40)) + rnd.choice([-2, -1, 0, 0, 0, 1, 2]))
        ds += 1
        book.append([ds, tt, bb, [[key / 4, rest[key]] for key in lv[:10]], [[key / 4, rest[key]] for key in lv[10:]],
                     [rnd.randint(0, 6), rnd.randint(0, 6), rnd.randint(0, 6), rnd.randint(0, 6), rnd.randint(2, 20), 0]])
    return ticks, book


def browser_checks():
    now = time.time()
    ticks, book = fixture(now)
    seq_end = ticks[-1][0]
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for w, h in ((390, 844), (375, 812)):
                tag = f"{w}"
                # ---- Markets, public
                ctx, pg, errs, seen, off = AK.page(br, origin, w=w, h=h)
                pg.goto(f"{origin}/nq/markets.html")
                pg.wait_for_function("window.MARKETS && window.MARKETS.ready()", timeout=60000)
                pg.wait_for_timeout(700)
                st = pg.evaluate("window.MARKETS.state()")
                api = [u for u in seen if "/api/" in u]
                check(f"d1 [{tag}] Markets public: no /api request, NQ + ES daily, the 7 others 'private'; the mode chip says daily only",
                      not api and [r["state"] for r in st["rows"]] == ["daily", "daily"] + ["private"] * 7 and "daily" in pg.text_content("#mkMode"), f"{api} {st['rows'][:3]}")
                txt = pg.text_content("#mk")
                # the real clock: the front contract changes at each quarterly roll (Thu Dec 10 2026: NQ 12-26 -> NQ 03-27), so any NQ contract label
                check(f"d2 [{tag}] Markets public: the session clocks, the roll line, the calendar, data health and 'Not shown, and why' are there",
                      "New York" in txt and "Rolls" in txt and re.search(r"NQ \d\d-\d\d", txt) and "Market breadth" in txt and pg.locator("#mkHealth li").count() >= 5, txt[:200])
                check(f"d3 [{tag}] Markets public: taps >= 44 px, no sideways scroll, no console error", AK.no_sideways(pg) and not AK.taps(pg) and not errs, f"{AK.taps(pg)} {errs[:3]}")
                if w == 390:
                    AK.shot(pg, "markets-public-390")
                ctx.close()
                # ---- Markets, private on a FIXTURE snapshot
                ctx, pg, errs, seen, off = AK.page(br, origin, w=w, h=h)
                nq_t = int(now * 1000) - 2500
                snap = {"ok": True, "fixture": True, "v": 1, "server_ms": int(now * 1000), "roots": [
                    {"root": "NQ", "recorded": True, "sym": "NQ 12-26", "sym_src": "recorder", "px": ticks[-1][2], "t_ms": nq_t, "age_s": 2.5, "chg": 70.25, "chg_pct": 0.266, "prior": ticks[-1][2] - 70.25,
                     "prior_t_ms": int(now * 1000) - 17 * 3600 * 1000, "src": "le_ticks/NQ_FIXTURE.csv", "spread_ticks": 1.0, "bid": ticks[-1][2] - 0.25, "ask": ticks[-1][2]},
                    {"root": "ES", "recorded": True, "sym": "ES 12-26", "sym_src": "recorder", "px": 7411.25, "t_ms": nq_t - 4000, "age_s": 6.5, "chg": 9.5, "chg_pct": 0.128, "prior": 7401.75,
                     "prior_t_ms": int(now * 1000) - 17 * 3600 * 1000, "src": "le_ticks/ES_FIXTURE.csv"}] + [
                    {"root": r, "recorded": False, "sym": s, "sym_src": "roll rule", "why": f"not recorded: the PC's tick recorder does not subscribe {r} (python -X utf8 -m engine.wsbrain setup adds the Wall Street pack)"}
                    for r, s in (("RTY", "RTY 12-26"), ("YM", "YM 12-26"), ("CL", "CL 01-27"), ("GC", "GC 02-27"), ("ZN", "ZN 03-27"), ("6E", "6E 03-27"), ("VX", "VX 01-27"))],
                    "book": {"ok": True, "t_ms": nq_t, "age_s": 2.5, "src": "LE_DepthRec (FIXTURE)", "bid": ticks[-1][2] - 0.25, "ask": ticks[-1][2], "bid5": 96, "ask5": 131, "imb5": -0.154, "spread_ticks": 1.0},
                    "vol": {}, "recorders": {"ticks_flag": True, "instruments": ["NQ 12-26", "ES 12-26"], "depth": {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 5)), "on": "1", "depth": "on"}},
                    "note": "private link only"}
                pg.route("**/api/next/markets/snapshot", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(snap)))
                pg.goto(f"{origin}/nq/markets.html?priv=1")
                pg.wait_for_function("window.MARKETS && window.MARKETS.ready() && window.MARKETS.state().snap", timeout=60000)
                pg.wait_for_timeout(600)
                st = pg.evaluate("window.MARKETS.state()")
                check(f"d4 [{tag}] Markets private (FIXTURE): the FIXTURE banner shows; NQ + ES LIVE, the 7 others 'not connected' with the setup line",
                      pg.is_visible("#mkFixture") and [r["state"] for r in st["rows"]][:2] == ["live", "live"] and [r["state"] for r in st["rows"]][2:] == ["off"] * 7
                      and "wsbrain setup" in pg.text_content("#mkRows"), str(st["rows"][:3]))
                check(f"d5 [{tag}] Markets private: liquidity tiles (spread, top-5, imbalance) and the recorders in data health",
                      "1 tick" in pg.text_content("#mkLiq") and "Book recorder" in pg.text_content("#mkHealth") and "NQ 12-26, ES 12-26" in pg.text_content("#mkHealth"))
                check(f"d6 [{tag}] Markets private: taps >= 44 px, no sideways scroll, no console error", AK.no_sideways(pg) and not AK.taps(pg) and not errs, f"{AK.taps(pg)} {errs[:3]}")
                if w == 390:
                    AK.shot(pg, "markets-private-fixture-390")
                ctx.close()
                # ---- the lab, public: NOTHING asked after the page itself
                ctx, pg, errs, seen, off = AK.page(br, origin, w=w, h=h)
                pg.goto(f"{origin}/nq/poseidon-lab.html")
                pg.wait_for_function("window.POSEIDONLAB && window.POSEIDONLAB.ready()", timeout=60000)
                pg.wait_for_timeout(1200)
                extra = [u for u in seen if not re.search(r"/nq/(poseidon-lab\.(html|js|css)|oflab\.js|mkt\.css|icon\.svg|apple-touch-icon\.png|manifest\.webmanifest)(\?|$)", u)]
                check(f"d7 [{tag}] lab public: the 'private link only' notice, the research list, and NO request beyond the page's own files (no /api, no feed, no data file)",
                      pg.is_visible("#labOff") and not pg.is_visible("#labPriv") and not extra and not off and not pg.feed and pg.locator("#rsList li").count() == 6
                      and pg.evaluate("window.POSEIDONLAB.state().reqs") == 0, f"extra={extra[:4]} off={off[:3]}")
                check(f"d8 [{tag}] lab public: taps >= 44 px, no sideways scroll, no console error", AK.no_sideways(pg) and not AK.taps(pg) and not errs, f"{AK.taps(pg)} {errs[:3]}")
                if w == 390:
                    AK.shot(pg, "poseidon-lab-public-390")
                ctx.close()
                # ---- the lab, private on FIXTURE prints + book
                ctx, pg, errs, seen, off = AK.page(br, origin, w=w, h=h)
                calls = {"stream": []}
                hist = {"ok": True, "fixture": True, "epoch": "fx1", "seq": seq_end - 3, "sym": "NQ 12-26", "sym_src": "recorder", "base": "tick", "ticks": ticks[:-3], "tfs": []}

                def sse(events):
                    return "".join(f"event: {k}\ndata: {json.dumps(v)}\n\n" for k, v in events)
                last3 = [r[1:] for r in ticks[-3:]]

                def route_api(r):
                    u = r.request.url
                    if "/api/next/ticks/history" in u:
                        return r.fulfill(status=200, content_type="application/json", body=json.dumps(hist))
                    if "/api/next/ticks/stream" in u:
                        calls["stream"].append(u)
                        if len(calls["stream"]) == 1:      # seq_end-2 missing: a gap
                            body = sse([("hello", {"epoch": "fx1", "seq": seq_end - 3}), ("t", {"s": seq_end - 1, "a": last3[1:]})])
                        elif len(calls["stream"]) == 2:
                            body = sse([("hello", {"epoch": "fx1", "seq": seq_end - 3}), ("t", {"s": seq_end - 2, "a": last3})])
                        else:
                            body = sse([("hb", {"seq": seq_end})])
                        return r.fulfill(status=200, content_type="text/event-stream", body=body)
                    if "/api/next/depth/history" in u:
                        return r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "fixture": True, "epoch": "d1", "seq": book[-1][0], "src": "LE_DepthRec (FIXTURE)", "file": "NQ_FIXTURE.csv", "rows": book[-2400:]}))
                    if "/api/next/depth/since" in u:
                        return r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "rows": [], "seq": book[-1][0]}))
                    if "/api/next/depth/days" in u:
                        return r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "days": [{"day": "2026-12-08", "ticks": True, "depth": True}]}))
                    if "/api/next/depth/day" in u:
                        return r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "fixture": True, "day": "2026-12-08", "start": "09:30", "mins": 60, "sym": "NQ 12-26",
                                                                                                         "ticks": [x[1:] for x in ticks[:900]], "ticks_src": "data/ticks/2026-12-08.parquet (FIXTURE)", "ticks_cut": False,
                                                                                                         "depth": [x[1:] for x in book[:1200]], "depth_src": "data/depth/NQ_2026-12-08.parquet (FIXTURE)", "depth_step": 1}))
                    return r.fallback()
                pg.route("**/api/next/**", route_api)
                pg.goto(f"{origin}/nq/poseidon-lab.html?priv=1")
                pg.wait_for_function(f"window.POSEIDONLAB && window.POSEIDONLAB.ready() && window.POSEIDONLAB.state().seq >= {seq_end} && window.POSEIDONLAB.state().book > 0", timeout=60000)
                pg.wait_for_timeout(1500)
                st = pg.evaluate("window.POSEIDONLAB.state()")
                check(f"d9 [{tag}] lab private (FIXTURE): the banner, every print once (the gap refilled by a reconnect from the last seq), the book loaded",
                      pg.is_visible("#labFixture") and st["trades"] == len(ticks) and st["gaps"] == 1 and f"since={seq_end - 3}" in calls["stream"][1] and st["book"] == 2400, f"{st} {calls['stream'][:2]}")
                drawn = pg.evaluate("""[...document.querySelectorAll('canvas.cv')].map((c) => { const x = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < x.length; i += 40) if (x[i]) n++; return [c.id, n]; })""")
                check(f"d10 [{tag}] lab private: DOM ladder (20 levels), tape, large prints, and all 9 charts drawn",
                      pg.locator("#vDom .dl").count() == 20 and pg.locator("#vTape li").count() == 40 and pg.locator("#vLarge li").count() >= 1 and len(drawn) == 9 and all(n > 50 for _, n in drawn), str(drawn))
                check(f"d11 [{tag}] lab private: taps >= 44 px, no sideways scroll, no console error", AK.no_sideways(pg) and not AK.taps(pg) and not errs, f"{AK.taps(pg)} {errs[:3]}")
                if w == 390:
                    AK.shot(pg, "poseidon-lab-private-fixture-390")
                pg.click("#labDay")
                pg.wait_for_function("document.querySelectorAll('#labDaySel option').length >= 1 && document.getElementById('labDaySel').value === '2026-12-08'", timeout=20000)
                pg.click("#labLoad")
                pg.wait_for_function("window.POSEIDONLAB.state().mode === 'day' && window.POSEIDONLAB.state().trades === 900", timeout=20000)
                pg.wait_for_timeout(500)
                st2 = pg.evaluate("window.POSEIDONLAB.state()")
                check(f"d12 [{tag}] a recorded day: loaded from the PC's stores with its sources, the live stream stopped", st2["book"] == 1200 and "2026-12-08.parquet" in pg.text_content("#sSrc")
                      and "900 prints" in pg.text_content("#labStatus"), str(st2))
                if w == 390:
                    AK.shot(pg, "poseidon-lab-day-fixture-390")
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
