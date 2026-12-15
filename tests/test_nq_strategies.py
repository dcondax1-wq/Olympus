"""STRATEGIES HUB (day-strathub 2026-12-02; owner: "strategy hubs ... learn our current strategies more"): tools/web_public/nq/strategies.html /
strategies.js / strategies.css + strategies_core.js (view()), reading nq/strategies.json (research-strategy-learn's export; a "sample": true
file ships first) and the PC's public post through NQ_FEED; reached from the NQ home's "Strategies" button (#stratDoor, right after #dolDoor).

  a. static: textContent only (no innerHTML / eval / sends), NQ Summit colours (no cyan / brown), reduced motion, nqfeed right after
     pc_feed, the home button (brainlink, after Draws, before Week), the sample follows the contract and says "sample": true, no account ids
  b. node (strategies_core.js): six cards in order; today's ATLAS MACD long (50K +$1,016, 25K #2 +$339, Rapid +$340, ATLAS funded $0 by hand)
     is ONE MACD trade on 4 accounts (+$1,695, +8.00R) matched by entry time; LIT week / month; an ATLAS row the post does not name stays
     "unnamed" (never guessed into a member); S/R paper rows; paper strategies show no live money; states (armed / paper / Sim / off / old
     report / no report); research numbers (win rate 0-1 or %, hours, regimes, streak, runners, breakeven-stop cost); account ids cleaned;
     junk never throws
  c. browser 390x844 + 1440x900: 6 cards, totals, MACD card +$1,695, SAMPLE banner, no file / no post honest, no sideways scroll, GET only,
     taps >= 44 px, black background, no page error, no NaN / undefined / account id; the home button >= 44 px opens strategies.html
Run: python -X utf8 -m tests.test_nq_strategies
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
import threading
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
SAMPLE = os.path.join(NQ, "strategies.json")


def real_text():
    """the sample file with sample:false: the shape a real export has (research tiles render only from a non-sample file, ASC-099)"""
    j = json.load(open(SAMPLE, encoding="utf-8"))
    j["sample"] = False
    return json.dumps(j)
RESULTS = []
ET = ZoneInfo("America/New_York")
NOW = 1796220000          # 2026-12-02 09:00 ET (a Wednesday)


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def et(y, mo, d, h, mi):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


def post(now):
    """a PC post shaped like the real one (at / board / ck / p4) holding today's case; times relative to `now` (2026-12-02 09:00 ET)"""
    sh = now - NOW
    T = lambda *a: et(*a) + sh   # noqa: E731
    macd = T(2026, 12, 2, 2, 30)
    lit = T(2026, 12, 1, 10, 5)
    return {
        "v": 1, "kind": "le-live", "lite": True, "t": now - 120, "reporter": {"t": now - 120},
        "at": {"t": now - 120, "a": [
            {"id": "mffu50k_eval", "l4": "7316", "tr": [
                [T(2026, 11, 26, 9, 40), T(2026, 11, 26, 10, 2), -1, 2, 26100.5, 26130.25, 25800.0, "STOP", -129.4, -1.01],
                [lit, lit + 5400, 1, 2, 25700.25, 25670.0, 25860.0, "TARGET", 662.0, 5.2],
                [macd, macd + 3 * 3600, 1, 2, 25600.0, 25588.0, 25696.0, "TARGET", 1016.0, 8.0]]},
            {"id": "b25k_2", "tr": [[lit + 20, lit + 5400, 1, 1, 25700.5, 25670.0, 25860.0, "TARGET", 333.0, 5.2],
                                    [macd + 15, macd + 3 * 3600, 1, 1, 25600.25, 25588.0, 25696.0, "TARGET", 339.0, 8.0]]},
            {"id": "rapid", "tr": [[macd + 10, macd + 3 * 3600, 1, 1, 25600.0, 25588.0, 25696.0, "TARGET", 340.0, 8.0]]},
            {"id": "atlas", "l4": "7350", "tr": [
                [T(2026, 11, 20, 3, 5), T(2026, 11, 20, 6, 30), -1, 1, 26380.75, 26419.5, 26122.75, "TARGET", 514.18, 6.63],
                [T(2026, 12, 1, 3, 0), T(2026, 12, 1, 3, 40), -1, 1, 25900.0, 25920.0, 25700.0, "STOP", -113.0, -1.0],
                [macd + 5, macd + 2 * 3600, 1, 2, 25600.0, 25600.0, 25696.0, "HAND", 0.0, 0.0]]},
            {"id": "blitz_paper", "tr": [[T(2026, 12, 1, 12, 0), T(2026, 12, 1, 12, 30), 1, 1, 1, 1, 1, "TRAIL", 999.0, 2.0]]},
        ]},
        "board": {"v": 1, "running": True, "trades": [
            {"acct": "atlas", "src": "live", "key": "ema_lon_vix", "member": "EMA", "entry_t": T(2026, 11, 20, 3, 5), "exit_t": T(2026, 11, 20, 6, 30), "side": "SHORT", "qty": 1, "exit": "TARGET", "r": 6.635, "usd": 514.18, "open": False},
            {"acct": "atlas", "src": "live", "key": "macd_sweep", "member": "MACD", "entry_t": macd + 5, "exit_t": macd + 2 * 3600, "side": "LONG", "qty": 2, "exit": "HAND", "r": 0, "usd": 0, "open": False},
            {"acct": "atlas", "src": "paper", "key": "sr_nyreclaim", "member": "S/R", "entry_t": T(2026, 12, 1, 9, 45), "exit_t": T(2026, 12, 1, 10, 30), "side": "LONG", "qty": 1, "exit": "TARGET", "r": 2.1, "usd": 120, "open": False},
            {"acct": "lit", "src": "live", "key": "lit", "entry_t": lit, "exit_t": lit + 5400, "side": "LONG", "qty": 2, "exit": "TARGET", "r": 5.2, "usd": 662.0, "open": False},
        ]},
        "ck": {"pl": [["LIT", "run", "running, armed (LIVE)"], ["ATLAS", "run", "running, armed (ATLAS MFFUSFBLDR…7350)"],
                      ["BLITZ", "off", "off (hidden, paper only)"], ["OF", "run", "recording ticks: 315 of 60 study days"]]},
        "p4": ["run", "run", "off", "run"],
    }


def static():
    for f in ("strategies.html", "strategies.js", "strategies.css", "strategies_core.js"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = open(os.path.join(NQ, "strategies.css"), encoding="utf-8").read()
    check("a. strategies.css: NQ Summit (#0f1012, gold, mint; no violet), reduced motion, 44 px room links",
          all(c in css for c in ("#0f1012", "#f1c14b", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and "prefers-reduced-motion" in css and "min-height:44px" in css)
    h = open(os.path.join(NQ, "strategies.html"), encoding="utf-8").read()
    check("a. strategies.html: nqfeed right after pc_feed, core before page script, nqnav dock, SAMPLE banner, as-of, paper line",
          '<script src="../pc_feed.js"></script><script src="nqfeed.js?v=3"></script>' in h and h.index("strategies_core.js") < h.index("strategies.js?v=")
          and "nqnav.js" in h and 'id="sampleBan"' in h and 'id="asof"' in h and "Nothing here trades" in h)
    for f in ("index.html", "strat.html", "ready.html", "dol.html"):
        check(f"a. strategies.html links a real page: {f}", f'href="{f}"' in h and os.path.exists(os.path.join(NQ, f)))
    js = open(os.path.join(NQ, "strategies.js"), encoding="utf-8").read()
    check("a. strategies.js: one fetch (its own strategies.json), the shared feed (NQ_FEED cached/on)", js.count("fetch(") == 1 and "strategies.json" in js
          and "NQF.cached()" in js and "NQF.on(" in js)
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    theme = open(os.path.join(NQ, "nqtheme.css"), encoding="utf-8").read()
    m = re.search(r'<a class="btn brainlink" id="stratDoor" href="strategies\.html"[^>]*>Strategies</a>', idx)
    check("a. NQ home: a 'Strategies' button right after 'Draws', before 'Week', brainlink >= 44 px",
          bool(m) and idx.index('id="dolDoor"') < idx.index('id="stratDoor"') < idx.index('href="week.html"') and ".brainlink{min-height:44px" in theme)
    j = json.load(open(SAMPLE, encoding="utf-8"))
    keys = {"id", "name", "plain", "bt_pm", "win_rate", "avg_r", "best_hours", "regimes", "streak", "runner", "be_stop_cost_pm"}
    S = j.get("strategies") or []
    check("a. strategies.json: v 1, sample: true, asof, six strategies with every contract key",
          j.get("v") == 1 and j.get("sample") is True and j.get("asof") and [s["id"] for s in S] == ["lit", "atlas_ema", "atlas_macd", "atlas_sr", "blitz", "poseidon"]
          and all(keys <= set(s) for s in S) and all({"max_loss", "avg_recovery_days"} <= set(s["streak"]) and {"share_8r", "revisit_entry_pct"} <= set(s["runner"])
                                                  and all({"name", "pm"} <= set(r) for r in s["regimes"]) for s in S), [s.get("id") for s in S])
    raw = open(SAMPLE, encoding="utf-8").read()
    check("a. strategies.json: no account id / email", not re.search(r"MFFU[A-Z]{2,}\d{3,}|@[a-z0-9-]+\.[a-z]{2,}", raw, re.I))
    ra = open(os.path.join(ROOT, "tests", "run_area.py"), encoding="utf-8").read()
    check("a. registered in run_area nq", 'AREAS["nq"].append("nq_strategies")' in ra)


NODE = r"""
const S = require(process.argv[1]), now = +process.argv[2], file = JSON.parse(process.argv[3]), lite = JSON.parse(process.argv[4]), out = {};
const cl = (x) => JSON.parse(JSON.stringify(x));
out.v = S.view(file, lite, { now });
out.nofile = S.view(null, lite, { now });
out.sampled = S.view(Object.assign({}, file, { sample: true }), lite, { now });
out.nolite = S.view(file, null, { now });
out.empty = S.view({ v: 1 }, lite, { now });
const old = cl(lite); old.t = now - 3 * 86400; out.old = S.view(file, old, { now });
const p4 = cl(lite); delete p4.ck; out.p4 = S.view(file, p4, { now });
const un = cl(lite); un.ck.pl[1][2] = 'running, not armed'; out.unarmed = S.view(file, un, { now });
const srl = cl(lite); srl.board.trades.push({ acct: 'atlas', src: 'live', key: 'sr_nyreclaim', member: 'S/R', entry_t: now - 1800, exit_t: now - 600, side: 'SHORT', usd: 250, r: 2, exit: 'TARGET' });
out.srlive = S.view(file, srl, { now });
const op = cl(lite); op.at.a[0].tr.push([now - 600, null, -1, 2, 25700, 25720, 25500, null, null, null]); out.open = S.view(file, op, { now });
const pc = cl(file); pc.strategies.forEach((s) => { s.win_rate = Math.round(s.win_rate * 100); s.runner.share_8r = s.runner.share_8r * 100; }); out.pct = S.view(pc, lite, { now });
let junk = 'ok';
try { [1, 'x', [], { strategies: 'x' }, { strategies: [null, 4, { id: 'lit', regimes: [null, { pm: 'x' }], best_hours: 'x', streak: 3, recent: [null, { t: 'x' }] }] }]
  .forEach((j) => { [null, 3, 'x', { at: { a: [null, { id: 'x', tr: [null, [null], ['a']] }] }, board: { trades: [null, { entry_t: 'x' }] }, ck: { pl: [null, ['LIT']] }, p4: 'x' }]
    .forEach((l) => JSON.stringify(S.view(j, l, { now }))); }); } catch (e) { junk = String(e && e.stack || e); }
out.junk = junk;
out.fmt = [S.usd(1695, true), S.usd(-113, true), S.usd(0, true), S.pm(4100), S.pm(-40), S.pct(0.55), S.pct(55), S.pct(-1), S.rText(8), S.rText(-1.01),
  S.hourText(2), S.hourText(14), S.hourText(0), S.hourText('09:30-11:00'), S.hourText({ h: 3, pm: 310 }), S.hoursText([3, 9, 10]), S.hoursText([]),
  S.clean('armed (ATLAS MFFUSFBLDR…7350) a@b.com 1234567'), S.monday('2026-12-02'), S.monday('2026-11-30'), S.cmeDay(now), S.cmeDay(now + 9 * 3600)];
console.log(JSON.stringify(out));
"""


def node():
    if not shutil.which("node"):
        print("SKIP b. node part: no node here")
        return
    p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "strategies_core.js"), str(NOW), real_text(), json.dumps(post(NOW))],
                       capture_output=True, text=True)
    if p.returncode:
        check("b. strategies_core runs under node", False, p.stderr[-800:])
        return
    o = json.loads(p.stdout)
    check("b. formats: $ signs, $/mo, rates 0.55 = 55, R, ET hours, account ids + emails cleaned, Monday, CME day (18:00 ET = next day)",
          o["fmt"] == ["+$1,695", "-$113", "$0", "+$4,100/mo", "-$40/mo", "55%", "55%", "-", "+8.00R", "-1.01R", "2 AM", "2 PM", "12 AM", "09:30-11:00",
                       "3 AM (+$310/mo)", "3 AM, 9 AM, 10 AM ET", "-", "armed (ATLAS )", "2026-11-30", "2026-11-30", "2026-12-02", "2026-12-03"], o["fmt"])
    v = o["v"]
    C = {c["id"]: c for c in v["cards"]}
    check("b. six cards in order: LIT, ATLAS EMA, ATLAS MACD, ATLAS S/R, BLITZ, POSEIDON; room links", list(C) == ["lit", "atlas_ema", "atlas_macd", "atlas_sr", "blitz", "poseidon"]
          and [c["room"] for c in v["cards"]] == ["strat.html?s=lit", "strat.html?s=atlas", "strat.html?s=atlas", "strat.html?s=atlas", "strat.html?s=blitz", "strat.html?s=poseidon"])
    mc = C["atlas_macd"]
    check("b. today's MACD long = ONE trade on 4 accounts: +$1,695 this week and month, +8.00R, TARGET (the $0 hand close counted, not the R)",
          mc["week"]["text"] == "+$1,695" and mc["week"]["n"] == 1 and mc["month"]["text"] == "+$1,695" and mc["last"][0]["usd"] == "+$1,695"
          and mc["last"][0]["acct"] == "4 accounts" and "LONG · TARGET · +8.00R" in mc["last"][0]["when"] and mc["last"][0]["when"].startswith("Dec 2, 02:30"), (mc["week"], mc["last"]))
    lc = C["lit"]
    check("b. LIT: Dec 1 trade on 2 accounts (+$995) this week + month (the board copy merged, not doubled); Nov 26 stop in the last 5, not in the month",
          lc["week"]["text"] == "+$995" and lc["month"]["text"] == "+$995" and lc["month"]["n"] == 1 and [x["usd"] for x in lc["last"]] == ["+$995", "-$129"]
          and lc["last"][0]["acct"] == "2 accounts", (lc["week"], lc["last"]))
    ec = C["atlas_ema"]
    check("b. ATLAS EMA: nothing this week ($0, 'no trades yet'), the Nov 20 +$514 target in its last trades (tagged by the board)",
          ec["week"]["text"] == "$0" and ec["week"]["sub"] == "no trades yet" and ec["last"][0]["usd"] == "+$514" and ec["last"][0]["acct"] == "1 account", (ec["week"], ec["last"]))
    check("b. an ATLAS trade the post does not name a member for stays unnamed (1, -$113), never guessed into EMA / MACD",
          v["unnamed"] == "ATLAS trades the PC post does not name a member for this month: 1, -$113." and all(x["usd"] != "-$113" for c in v["cards"] for x in c["last"]), v["unnamed"])
    check("b. totals (real accounts only, BLITZ paper account left out): week +$2,577 (3), month +$2,577 (3)",
          v["live"]["week"]["text"] == "+$2,577" and v["live"]["week"]["n"] == 3 and v["live"]["month"]["text"] == "+$2,577"
          and v["live"]["say"] == "Live, real accounts: this week +$2,577 (3 trades), this month +$2,577 (3).", v["live"])
    sr, bz, po = C["atlas_sr"], C["blitz"], C["poseidon"]
    check("b. S/R paper: no live money, its board paper row in 'last' (+$120, paper)", sr["mode"] == "paper" and sr["week"] is None and sr["last"][0]["usd"] == "+$120"
          and sr["last"][0]["acct"] == "paper" and sr["state"]["word"] == "Paper", (sr["mode"], sr["last"], sr["state"]))
    check("b. BLITZ off (paper) + its research paper rows; POSEIDON Sim with 1 paper row", bz["state"]["word"] == "Off (paper)" and bz["week"] is None
          and [x["usd"] for x in bz["last"]] == ["+$210", "-$150"] and po["state"]["word"] == "Sim · paper" and po["modeText"] == "SIM" and len(po["last"]) == 1, (bz["state"], po["state"]))
    check("b. states: LIT + ATLAS 'Armed · live' (from the PC checklist words)", lc["state"] == {"word": "Armed · live", "cls": "live"} and mc["state"]["word"] == "Armed · live")
    check("b. research: LIT $4,100/mo, 55%, +0.82R, 3 AM, 9 AM, 10 AM ET; 4 regimes, the low-VIX loser red; streak, runner, breakeven-stop cost facts",
          lc["btPm"] == "+$4,100/mo" and lc["winRate"] == "55%" and lc["avgR"] == "+0.82R" and lc["hours"] == "3 AM, 9 AM, 10 AM ET" and len(lc["regimes"]) == 4
          and lc["regimes"][3]["tone"] == "down" and lc["regimes"][0]["fill"] == 1
          and [f["k"] for f in lc["facts"]] == ["streak", "runner", "be"]
          and lc["facts"][0]["text"] == "Worst losing streak: 5 in a row; back to even in about 6.5 trading days on average."
          and lc["facts"][1]["text"] == "14% of trades run all the way to 8R; 38% of those come back to the entry price first."
          and lc["facts"][2]["text"].startswith("Moving the stop to breakeven by hand costs about $1,350 a month") and lc["facts"][2]["tone"] == "down", (lc["btPm"], lc["facts"]))
    check("b. a breakeven stop that did not cost (BLITZ -$40/mo) says so plainly", C["blitz"]["facts"][2]["text"] == "A breakeven stop did not cost money in the backtest (-$40/mo).", C["blitz"]["facts"])
    check("b. real file: ok, not SAMPLE, as of 'Dec 1, 4:00 PM ET', 17 h old, not old", v["ok"] and not v["sample"] and v["asofText"] == "Dec 1, 4:00 PM ET" and v["ageText"] == "17 h ago" and not v["old"],
          (v["asofText"], v["ageText"]))
    sm = o["sampled"]
    check("b. ASC-099 a sample:true file shows NO research number (tiles '-', no regimes, no facts), says waiting for data, live $ still there",
          sm["sample"] and not sm["ok"] and "waiting for data" in sm["fileSay"] and all(c["btPm"] == "-" and c["winRate"] == "-" and c["avgR"] == "-" and c["hours"] == "-" and not c["regimes"] and not c["facts"] for c in sm["cards"])
          and {c["id"]: c for c in sm["cards"]}["atlas_macd"]["week"]["text"] == "+$1,695", (sm["fileSay"], [c["btPm"] for c in sm["cards"]]))
    pc = {c["id"]: c for c in o["pct"]["cards"]}
    check("b. win rate / runner share given as % read the same as 0-1", pc["lit"]["winRate"] == "55%" and pc["lit"]["facts"][1]["text"] == lc["facts"][1]["text"])
    nf = o["nofile"]
    check("b. no research file: says so, research tiles '-', live $ still shown", not nf["ok"] and nf["fileSay"].startswith("No strategy research on the site yet")
          and all(c["btPm"] == "-" and c["winRate"] == "-" and not c["facts"] for c in nf["cards"]) and {c["id"]: c for c in nf["cards"]}["atlas_macd"]["week"]["text"] == "+$1,695")
    nl = o["nolite"]
    check("b. no PC post: no live block, every state 'No PC report', research still shown", nl["live"] is None and nl["pcText"] == "No PC report yet"
          and all(c["state"]["word"] == "No PC report" for c in nl["cards"]) and nl["cards"][0]["btPm"] == "+$4,100/mo")
    check("b. a file without strategies: 'no strategies in it yet'", o["empty"]["fileSay"] == "The research file has no strategies in it yet." and o["empty"]["old"])
    od = {c["id"]: c for c in o["old"]["cards"]}
    check("b. a 3-day-old post: states say '(old report)', PC line old", od["lit"]["state"]["word"] == "Armed · live (old report)" and o["old"]["pcOld"]
          and o["old"]["pcText"] == "PC reported 3 days ago", (od["lit"]["state"], o["old"]["pcText"]))
    p4 = {c["id"]: c for c in o["p4"]["cards"]}
    check("b. only p4 (no checklist words): 'Running · live', BLITZ off", p4["lit"]["state"]["word"] == "Running · live" and p4["blitz"]["state"]["word"] == "Off (paper)", p4["lit"]["state"])
    ua = {c["id"]: c for c in o["unarmed"]["cards"]}
    check("b. ATLAS 'running, not armed' -> warn on the three ATLAS cards", all(ua[k]["state"] == {"word": "Running, not armed", "cls": "warn"} for k in ("atlas_ema", "atlas_macd")))
    sl = {c["id"]: c for c in o["srlive"]["cards"]}
    check("b. a live S/R trade in the post turns the S/R card live (+$250 this week)", sl["atlas_sr"]["mode"] == "live" and sl["atlas_sr"]["week"]["text"] == "+$250", sl["atlas_sr"]["week"])
    ol = {c["id"]: c for c in o["open"]["cards"]}["lit"]
    check("b. an open trade: first in 'last' as 'open now', not in the $", ol["last"][0]["usd"] == "open" and "open now" in ol["last"][0]["when"] and ol["week"]["text"] == "+$995", ol["last"][0])
    check("b. no account id anywhere in the view", not re.search(r"MFFU[A-Z]{2,}|6016|6018", json.dumps(o["v"])))
    check("b. red team: junk files / posts never throw", o["junk"] == "ok", o["junk"])


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"SKIP c. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    pc_feed = open(os.path.join(WEB, "pc_feed.js"), encoding="utf-8").read()
    t = NOW   # the page's clock is fixed at 2026-12-02 09:00 ET (Playwright clock): weeks / months never depend on the day the test runs
    read = """() => { const q = (s) => [...document.querySelectorAll(s)];
      const small = q('a,button,summary').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44 && !e.closest('.foot'); }).map((e) => e.textContent.trim().slice(0, 30));
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor,
        say: document.getElementById('say').textContent, asof: document.getElementById('asof').textContent, pc: document.getElementById('pc').textContent,
        week: document.getElementById('totWeek').textContent, sample: !document.getElementById('sampleBan').hidden && !document.getElementById('sampleTop').hidden,
        cards: q('.strat').map((c) => ({ id: c.dataset.id, state: c.querySelector('.state').textContent, tiles: [...c.querySelectorAll('.tile b')].map((b) => b.textContent),
          last: [...c.querySelectorAll('.tr b')].map((b) => b.textContent), regs: c.querySelectorAll('.reg').length, room: c.querySelector('.room').getAttribute('href') })),
        small, text: document.body.innerText }; }"""
    runs = [("full-390", 390, 844, post(t), True), ("full-1440", 1440, 900, post(t), True), ("nofile-390", 390, 844, post(t), False), ("nopost-390", 390, 844, None, True), ("sample-390", 390, 844, post(t), "sample")]
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, lite, has_file in runs:
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                pg.clock.set_fixed_time(dt.datetime.fromtimestamp(NOW, dt.timezone.utc))
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
                pg.add_init_script("window.__LITE__ = " + json.dumps(lite) + "; try { localStorage.clear(); } catch (e) {}")
                pg.route("**/pc_feed.js", lambda route: route.fulfill(content_type="text/javascript",
                         body=pc_feed + "\n;window.PC_FEED.fetchLatest=function(){return Promise.resolve(window.__LITE__);};"))
                if not has_file:
                    pg.route("**/strategies.json*", lambda route: route.fulfill(status=404, body="no"))
                elif has_file is True:
                    pg.route("**/strategies.json*", lambda route: route.fulfill(content_type="application/json", body=real_text()))
                pg.goto(base + "/nq/strategies.html", wait_until="domcontentloaded")
                pg.wait_for_function("document.getElementById('say').textContent.indexOf('Loading') < 0 && document.getElementById('asof').textContent.indexOf('Loading') < 0", timeout=20000)
                pg.wait_for_timeout(400)
                o = pg.evaluate(read)
                o["errs"], o["sends"] = errs, sends
                out[name] = o
                ctx.close()
            ctx = br.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
            pg.wait_for_selector("#stratDoor", timeout=20000)
            out["home"] = pg.evaluate("() => { const b = document.getElementById('stratDoor').getBoundingClientRect(); return { h: b.height, w: b.width, href: document.getElementById('stratDoor').getAttribute('href') }; }")
            ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        if k == "home":
            continue
        check(f"c. {k}: no sideways scroll, no page error, GET only, taps >= 44 px, NQ Summit background #0f1012, no NaN / undefined / null",
              v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(15, 16, 18)" in v["bg"] and not re.search(r"NaN|undefined|\bnull\b", v["text"]),
              (v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
        check(f"c. {k}: no account id", not re.search(r"MFFU[A-Z]{2,}|\b7316\b|\b7350\b", v["text"]))
    for k in ("full-390", "full-1440"):
        s = out[k]
        C = {c["id"]: c for c in s["cards"]}
        check(f"c. {k}: 5 cards (BLITZ hidden on the public page since publish 4), totals +$2,577, MACD +$1,695 week, LIT armed, regimes drawn, room links, no SAMPLE banner, as-of line",
              list(C) == ["lit", "atlas_ema", "atlas_macd", "atlas_sr", "poseidon"] and s["week"] == "+$2,577" and C["atlas_macd"]["tiles"][0] == "+$1,695"
              and C["atlas_macd"]["last"][0] == "+$1,695" and C["lit"]["state"] == "Armed · live" and "blitz" not in C and C["lit"]["regs"] == 4
              and C["poseidon"]["room"] == "strat.html?s=poseidon" and not s["sample"] and s["asof"].startswith("Research as of Dec 1, 4:00 PM ET") and s["pc"] == "PC reported 2 min ago",
              (s["week"], [c["tiles"][:1] for c in s["cards"]], s["asof"], s["pc"]))
    sp = out["sample-390"]
    check("c. ASC-099 the published sample file at 390: banner + 'waiting for data' chip, research tiles '-', no regimes, live $ still +$2,577, no sideways scroll, no error",
          sp["sample"] and sp["asof"].startswith("Research numbers: waiting for data") and sp["week"] == "+$2,577" and all(c["tiles"][2] == "-" and c["regs"] == 0 for c in sp["cards"])
          and sp["side"] <= 0 and not sp["errs"] and "4,100" not in sp["text"] and "55%" not in sp["text"], (sp["asof"], [c["tiles"] for c in sp["cards"]][:2], sp["errs"]))
    n = out["nofile-390"]
    check("c. no research file: footer says so, no SAMPLE, research tiles '-', live $ still there",
          n["asof"].startswith("No research file yet") and not n["sample"] and n["week"] == "+$2,577" and n["cards"][0]["tiles"][2] == "-", (n["asof"], n["cards"][0]["tiles"]))
    np_ = out["nopost-390"]
    check("c. no PC post: 'No report from the PC yet', states 'No PC report', research shown", np_["say"].startswith("No report from the PC yet") and np_["week"] == "-"
          and all(c["state"] == "No PC report" for c in np_["cards"]) and np_["cards"][0]["tiles"][2] == "+$4,100/mo", (np_["say"], np_["cards"][0]))
    hm = out["home"]
    check("c. NQ home: the Strategies button is >= 44 px tall and opens strategies.html", hm["h"] >= 44 and hm["w"] >= 44 and hm["href"] == "strategies.html", hm)


def main() -> int:
    static()
    node()
    if "--no-browser" not in sys.argv:
        browser()
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
