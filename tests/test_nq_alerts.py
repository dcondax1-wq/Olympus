"""ALERTS CENTER (h7-alertlog 2026-12-02): tools/web_public/nq/alerts.html / alerts.js / alerts.css + alerts_core.js, reached from the NQ
home's More card (index.html #alertsDoor).

  a. static: textContent only (no innerHTML / eval / sends), OLYMPUS NIGHT colours, reduced motion, nqfeed.js right after pc_feed.js,
     signed lines only (PC_FEED.keepSigned), the More-card button
  b. node (alerts_core.js): a real-shaped post -> trades opened / closed with $ and R, NinjaTrader's different day on the same sentence,
     board events in the right chip, combo_trade "opened" folded into the trade row, the PC's to-do + version; ntfy ndjson (core + ext
     parts); merge keeps each notice once, max 200, nothing older than 14 days; view = the last 50 + counts; no broker id ever shown
  c. browser 390x844 + 1440x900: rows + chips (tap Problems), no report, no sideways scroll, no page error, GET only, taps >= 44 px, black
Run: python -X utf8 -m tests.test_nq_alerts
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RESULTS = []
NOW = 1796220000          # 2026-12-02 09:00 ET


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def post(t):
    """the 2026-12-02 morning, shaped like the PC's real post (feed_trades "at", board "brd", checks "ck", NinjaTrader "nt")"""
    return {"v": 1, "kind": "le-live", "lite": True, "t": t, "reporter": {"t": t},
            "at": {"t": t, "a": [
                {"id": "mffu50k_eval", "tr": [[1796022600, 1796061240, -1, 3, 27126.25, 27166.75, 26809.0, "STOP", -245.7, -1.01],
                                              [1796196600, 1796214120, 1, 3, 27257.25, 27236.25, 27427.5, "TARGET", 1014.3, 8.05]], "l4": "7316"},
                {"id": "atlas", "tr": [[1796196600, 1796214303, 1, 2, 27257.5, 27236.25, 27427.5, "TARGET", 676.2, 7.96]], "l4": "7350"},
                {"id": "MFFUSFBLDR1234567350", "tr": [[1796196600, None, 1, 1, 27257.5, 27236.25, 27427.5, None, None, None]]}]},
            "nt": {"t": t, "a": [["7316", "mffu50k_eval", "F", 0, 52079, 1016, 30], ["7350", "atlas", "F", 0, 883, -1, 30]]},
            "brd": {"t": t, "ac": [], "on": 0, "ev": [
                [1796214607, "brief", "", "Yesterday: Zlarior 50K -$102 · Rapid EOD 25K -$102 · "],
                [1796196603, "combo_trade", "zlarior", "ATLAS on Zlarior 50K: LONG opened (3 MNQ, MACD)"],
                [1796172560, "bot_started", "", "Bot running (PC server started)"],
                [1796100000, "eval_passed", "atlas", "ATLAS passed its 25K eval"],
                [1796090000, "order_rejected", "zlarior", "Order rejected on MFFUSFBLDR1234567316: limit 0 > max"]]},
            "ck": {"pc": 1, "up": {"v": "e838d81"}, "need": {"k": "nt_auto", "t": "NinjaTrader 'Connect on startup' is OFF: Connections > Configure"}}}


def static():
    for f in ("alerts.html", "alerts.js", "alerts.css", "alerts_core.js"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"]POST|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = open(os.path.join(NQ, "alerts.css"), encoding="utf-8").read()
    check("a. alerts.css: NQ Summit (#0f1012 page, #1a1b1e cards, gold, mint; no violet) + reduced motion",
          all(c in css for c in ("#0f1012", "#1a1b1e", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and "prefers-reduced-motion" in css)
    h = open(os.path.join(NQ, "alerts.html"), encoding="utf-8").read()
    check("a. alerts.html: nqfeed.js right after pc_feed.js in <head>, core before the page script, way back to NQ",
          '<script src="../pc_feed.js"></script><script src="nqfeed.js?v=3"></script>' in h.split("</head>")[0]
          and h.index("alerts_core.js") < h.index("alerts.js?v=") and 'href="index.html"' in h)
    js = open(os.path.join(NQ, "alerts.js"), encoding="utf-8").read()
    check("a. alerts.js: signed lines only (keepSigned + feedKeys), the shared feed (NQ_FEED.cached / on), 12 h window",
          "keepSigned" in js and "feedKeys" in js and "NQF.cached()" in js and "NQF.on(" in js and "since=12h" in js)
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    more = idx[idx.index('id="moreCard"'):]
    check("a. NQ home: ONE 'Alerts center' button in the More card", idx.count('href="alerts.html"') == 1 and 'id="alertsDoor" href="alerts.html"' in more[:900])


NODE = r"""
const C = require(process.argv[1]), now = +process.argv[2], p = JSON.parse(process.argv[3]), out = {};
out.items = C.extract(p);
out.view = C.view(C.merge([], out.items, now), 'all', now);
out.money = C.view(C.merge([], out.items, now), 'money', now);
out.prob = C.view(C.merge([], out.items, now), 'problems', now);
// ntfy ndjson: a core post + an ext part (brd only) + junk lines
const core = Object.assign({}, p); delete core.brd;
const nd = [JSON.stringify({ event: 'open' }), 'not json', JSON.stringify({ event: 'message', time: now - 100, message: JSON.stringify(core) }),
  JSON.stringify({ event: 'message', time: now - 120, message: JSON.stringify({ kind: 'le-live-ext', part: 1, rt: now - 120, x: { brd: p.brd } }) })].join('\n');
out.posts = C.posts(nd).map((x) => ({ ext: !!x.ext, t: x.t, brd: !!x.brd, at: !!x.at }));
out.nd = C.view(C.merge([], [].concat(...C.posts(nd).map(C.extract)), now), 'all', now).rows.length;
// merge: twice the same = once; the PC's to-do keeps its first time; 300 -> 200; 15 days old dropped; a future one dropped
const a = C.merge([], out.items, now), b = C.merge(a, C.extract(Object.assign({}, p, { t: p.t + 900 })), now);
out.twice = [a.length, b.length, b.find((x) => x.key.indexOf('need|') === 0).t];
const many = []; for (let i = 0; i < 300; i++) many.push({ t: now - i * 60, cat: 'trades', text: 'x ' + i, key: 'k' + i });
out.cap = [C.merge([], many, now).length, C.view(C.merge([], many, now), 'all', now).rows.length];
out.old = C.merge([], [{ t: now - 15 * 86400, cat: 'money', text: 'old', key: 'o' }, { t: now + 7200, cat: 'money', text: 'future', key: 'f' }, { t: now, cat: 'nope', text: 'x', key: 'n' }], now).length;
out.empty = [C.extract(null).length, C.extract({ t: now }).length, C.view([], 'trades', now).rows.length, C.posts('').length];
out.when = [C.when(now - 3600, now), C.when(now - 86400 * 2, now), C.when(now - 86400 * 10, now)];
const mk = (t, cat, text, key) => ({ t, cat, text, key });
const DOWN = mk(now - 3200, 'problems', 'Needs you at the PC: Bot server is down: double-click BOTS_BACK.bat', 'p1'), NT = mk(now - 9000, 'problems', 'Needs you at the PC: NinjaTrader is closed: open it', 'p2'), UP = mk(now - 3000, 'updates', 'Bot started.', 'u1'), OLDUP = mk(now - 4000, 'updates', 'Bot started.', 'u2');
out.op = [C.openProblem([DOWN, UP], now), C.openProblem([DOWN, NT, UP], now), C.openProblem([DOWN, OLDUP], now), C.openProblem([DOWN], now), C.openProblem([mk(now - 90000, 'problems', 'Needs you at the PC: x', 'p3')], now), C.openProblem([], now)];
out.names = [C.nameOf('b25k_2'), C.nameOf('MFFUSFBLDR1234567350'), C.nameOf('rapid3'), C.nameOf('')];
console.log(JSON.stringify(out));
"""


def node():
    if not shutil.which("node"):
        print("SKIP b. node part: no node here")
        return
    p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "alerts_core.js"), str(NOW), json.dumps(post(NOW - 300))], capture_output=True, text=True)
    if p.returncode:
        check("b. alerts_core runs under node", False, p.stderr[-600:])
        return
    o = json.loads(p.stdout)
    rows = o["view"]["rows"]
    txt = [r["text"] for r in rows]
    check("b. trade closed with $ and R: 'Zlarior 50K: LONG closed at the target, +$1,014 (+8.1R).' (no NinjaTrader note: it agrees within $25)",
          "Zlarior 50K: LONG closed at the target, +$1,014 (+8.1R)." in txt, txt)
    check("b. the 12-02 case: ATLAS +$676 by the bot, NinjaTrader -$1 -> said in the same sentence",
          "ATLAS 25K funded: LONG closed at the target, +$676 (+8.0R). NinjaTrader shows -$1 for the day on this account." in txt, txt)
    check("b. trade opened with size, entry, stop, target", "Zlarior 50K: LONG opened, size 3 at 27,257.25, stop 27,236.25, target 27,427.50." in txt, txt)
    check("b. the combo_trade 'opened' notice folds into the trade row (no double)", not any("ATLAS on Zlarior 50K" in t for t in txt), txt)
    check("b. a stop-out: 'SHORT closed at the stop, -$246 (-1.0R)'", "Zlarior 50K: SHORT closed at the stop, -$246 (-1.0R)." in txt, txt)
    m = [r["text"] for r in o["money"]["rows"]]
    check("b. Money chip: the pass + the 07:30 brief (trailing ' · ' trimmed)", m == ["Yesterday: Zlarior 50K -$102 · Rapid EOD 25K -$102.", "ATLAS passed its 25K eval."], m)
    pr = [r["text"] for r in o["prob"]["rows"]]
    check("b. Problems chip: the PC's to-do ('>' kept as '›') + the rejected order", len(pr) == 2 and pr[0].startswith("Needs you at the PC: NinjaTrader 'Connect on startup' is OFF: Connections › Configure")
          and pr[1].startswith("Order rejected on"), pr)
    check("b. Updates: bot started + the version the PC runs", "Bot running (PC server started)." in txt and "The PC runs version e838d81." in txt, txt)
    allt = json.dumps(o)
    check("b. no broker id anywhere (MFFU name / 6+ digit run)", not re.search(r"MFFU[A-Z]*\d{3,}|\b\d{6,}\b(?!,)", " ".join(txt)) and "An account: LONG opened" in " ".join(txt), txt)
    check("b. counts per chip + newest first", o["view"]["counts"] == {"all": 13, "trades": 7, "money": 2, "problems": 2, "updates": 2}
          and all(rows[i]["t"] >= rows[i + 1]["t"] for i in range(len(rows) - 1)), o["view"]["counts"])
    check("b. good / bad flags: a +$ close and money good, a -$ close and problems bad", any(r["good"] and "+$1,014" in r["text"] for r in rows)
          and any(r["bad"] and "-$246" in r["text"] for r in rows) and all(r["bad"] for r in o["prob"]["rows"]), rows[:3])
    check("b. ntfy answer: core + ext part read, junk skipped, the same 13 notices", [x["ext"] for x in o["posts"]] == [False, True] and o["posts"][1]["brd"] and o["nd"] == 13, o["posts"])
    check("b. merge: the same post twice = once; a later post keeps the to-do's first time", o["twice"][0] == o["twice"][1] == 13 and o["twice"][2] == NOW - 300, o["twice"])
    check("b. cap: 300 kept as 200, the view shows 50", o["cap"] == [200, 50], o["cap"])
    check("b. 15-day-old, future and unknown-chip notices dropped", o["old"] == 0, o["old"])
    op = o["op"]
    check("b. headline problem: a later 'Bot started' answers a 'bot server is down' problem (fixed, not open); another problem stays open; a recovery BEFORE the problem answers nothing; >24 h = none",
          op[0]["open"] is None and op[0]["fixed"]["t"] == NOW - 3200 and op[0]["fixed"]["by"] == NOW - 3000
          and op[1]["open"]["key"] == "p2" and op[2]["open"]["key"] == "p1" and op[3]["open"]["key"] == "p1" and op[4] == {"open": None, "fixed": None} and op[5] == {"open": None, "fixed": None}, op)
    check("b. nothing in -> nothing out (no made-up notice)", o["empty"] == [0, 0, 0, 0], o["empty"])
    check("b. times: '8:00 ET' today, weekday 2 days ago, m/d 10 days ago", o["when"][0] == "8:00 ET" and re.match(r"^[A-Z][a-z]{2} \d", o["when"][1]) and o["when"][2].startswith("11/22"), o["when"])
    check("b. names: Zlarior 25K #2, a broker id -> 'An account', rapid3 -> 'Rapid EOD 25K #3' (e6-rapid23: the 3rd Rapid slot), none -> 'The PC'", o["names"] == ["Zlarior 25K #2", "An account", "Rapid EOD 25K #3", "The PC"], o["names"])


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
    t = int(time.time())
    p = post(t - 120)
    shift = t - NOW                                     # the post's times moved to now, so "today" is today
    for a in p["at"]["a"]:
        a["tr"] = [[x + shift if isinstance(x, int) and x > 10 ** 9 else x for x in r] for r in a["tr"]]
    p["brd"]["ev"] = [[e[0] + shift] + e[1:] for e in p["brd"]["ev"]]
    runs = [("full-390", 390, 844, p), ("none-390", 390, 844, None), ("rest-390", 390, 844, None), ("full-1440", 1440, 900, p)]
    read = """() => { const q = (s) => [...document.querySelectorAll(s)];
      const small = q('a,button').filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.height < 44 || r.width < 44); }).map((e) => e.textContent.trim().slice(0, 30));   // find-site-taps 2026-12-02: the footer links too (were 16 px tall)
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor,
        say: document.getElementById('say').textContent, meta: document.getElementById('meta').textContent,
        rows: q('#log li').map((l) => ({ cls: l.className, tm: l.querySelector('.tm').textContent, tx: l.querySelector('.tx').textContent })),
        chips: q('#chips .chip').map((c) => [c.dataset.f, c.getAttribute('aria-pressed'), c.querySelector('span').textContent]),
        empty: !document.getElementById('empty').hidden, small, text: document.body.innerText }; }"""
    out = {}
    OFF = [time.strftime("%Y-%m-%d", time.gmtime(t + d * 86400)) for d in (-1, 0, 1)]
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, lite in runs:
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
                pg.add_init_script("window.__LITE__ = " + json.dumps(lite) + ";")
                pg.route("**/pc_feed.js", lambda route: route.fulfill(content_type="text/javascript",
                         body=pc_feed + "\n;window.PC_FEED.fetchLatest=function(){return Promise.resolve(window.__LITE__);};"))
                # the days he switched the PC off are a file: here only rest-390 has today in it, so the answer does not depend on the date of the run
                pg.route("**/pc_off.json*", lambda route: route.fulfill(content_type="application/json", body=json.dumps({"v": 1, "days": OFF if name.startswith("rest") else []})))
                pg.route("**/ntfy.sh/**", lambda route: route.fulfill(status=200, content_type="application/x-ndjson", body=""))   # no history: the post alone
                pg.goto(base + "/nq/alerts.html", wait_until="domcontentloaded")
                pg.wait_for_function("document.getElementById('say').textContent.indexOf('Loading') < 0", timeout=20000)
                pg.wait_for_timeout(500)
                o = pg.evaluate(read)
                if name == "full-390":
                    pg.click('#chips .chip[data-f="problems"]')
                    pg.wait_for_timeout(200)
                    o["prob"] = pg.evaluate(read)
                    pg.reload(wait_until="domcontentloaded")
                    pg.wait_for_timeout(800)
                    o["again"] = pg.evaluate(read)
                o["errs"], o["sends"] = errs, sends
                out[name] = o
                ctx.close()
            ctx = br.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
            pg.wait_for_selector("#alertsDoor", state="attached", timeout=20000)
            out["home"] = pg.evaluate("() => { const b = document.getElementById('alertsDoor'); b.scrollIntoView(); const r = b.getBoundingClientRect(); return { h: r.height, w: r.width }; }")
            ctx.close()
    finally:
        srv.shutdown()
    for k in ("full-390", "none-390", "rest-390", "full-1440"):
        v = out[k]
        check(f"c. {k}: no sideways scroll, no page error, GET only, taps >= 44 px, NQ Summit background #0f1012",
              v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(15, 16, 18)" in v["bg"], (v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
        check(f"c. {k}: no broker id, no NaN / undefined", not re.search(r"MFFU[A-Z]*\d{3,}|NaN|undefined", v["text"]), v["text"][-300:])
    f = out["full-390"]
    tx = [r["tx"] for r in f["rows"]]
    check("c. full: 13 rows, time ET + chip on each, the ATLAS row with NinjaTrader's -$1, chip counts",
          len(f["rows"]) == 13 and all(r["tm"].endswith((" · trades", " · money", " · problems", " · updates")) and " ET · " in r["tm"] for r in f["rows"])
          and any("NinjaTrader shows -$1" in x for x in tx) and ["problems", "false", "2"] in f["chips"] and ["all", "true", "13"] in f["chips"], (f["rows"][:3], f["chips"]))
    check("c. full: summary + newest post time", f["say"].startswith("13 notices") and f["meta"].startswith("Newest PC post "), (f["say"], f["meta"]))
    pr = f["prob"]
    check("c. tap Problems: 2 rows, both red-edged, the chip pressed", len(pr["rows"]) == 2 and all("bad" in r["cls"] for r in pr["rows"])
          and ["problems", "true", "2"] in pr["chips"], pr["rows"])
    check("c. reload: the filter + the notices kept on the phone", ["problems", "true", "2"] in f["again"]["chips"] and len(f["again"]["rows"]) == 2, f["again"]["chips"])
    n = out["none-390"]
    check("c. no report: 'No notices from the PC yet.', empty note, no rows", n["say"] == "No notices from the PC yet." and n["empty"] and not n["rows"], (n["say"], n["empty"]))
    n = out["rest-390"]
    check("c. no report on a day he switched the PC off: 'Quiet: the PC is off today, your choice.', no rows", n["say"] == "Quiet: the PC is off today, your choice." and n["empty"] and not n["rows"], (n["say"], n["empty"]))
    check("c. NQ home: the Alerts center button is >= 44 px tall", out["home"]["h"] >= 44 and out["home"]["w"] > 0, out["home"])


def main():
    static()
    node()
    browser()
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
