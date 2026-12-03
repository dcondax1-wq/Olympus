"""READY BOARD (day-readyboard 2026-12-01; owner: "I want blitz and order flow ready"): tools/web_public/nq/ready.html / ready.js /
ready.css + ready_core.js (board()), reached from the NQ home's "Ready" button (index.html #readyDoor).

  a. static: textContent only (no innerHTML / eval / sends), OLYMPUS NIGHT colours (no cyan / brown), reduced motion, the home button
     (brainlink = 44 px), the page reads the shared NQ feed (nqfeed.js right after pc_feed.js, NQ_FEED.cached()/on())
  b. node (ready_core.js): BLITZ from "bzl" (day-blitz-sim's engine/blitz_lane.lane_tiny keys: f/need/pf/net/dd/slip/g), POSEIDON from
     "ck.og" (day-of-ready's engine/of_grad.tiny: n/need/pf/usd/dd/gap/st/y/td; ofl/ofp for today), the take-profit tally from "tpa" (engine/tp_alert.week_tiny: n/c/o/hyp/act):
     progress, PF vs gate, net $, trading days, status words (paper / Sim practice / ready for your yes / shelved), plain "what is left";
     every block missing -> "not reported yet", never a made-up number; no report -> "No report from the PC yet."
  c. browser 390x844 (+ 1440x900 full): full / blocks missing / no report / old; no sideways scroll, no page error, GET only to the page's
     own host, taps >= 44 px, black background
Run: python -X utf8 -m tests.test_nq_ready
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RESULTS = []
NOW = 1796320800          # 2026-12-03 13:00 ET (a Wednesday)


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def full_post(t, day="2026-12-03"):
    return {"v": 1, "kind": "le-live", "lite": True, "t": t, "reporter": {"t": t},
            "bzl": {"on": True, "account": "Sim101", "day": day, "n": 2, "usd": 140, "o": 0, "sk": 1, "f": 7, "need": 40,
                    "pf": 1.12, "net": 310, "dd": -420, "slip": 1.4, "g": "collecting"},
            "ofl": {"on": True, "account": "Sim102", "cap": 1, "used": 1, "day": day,
                    "trades": [{"t": "10:05", "dir": "long", "qty": 2, "status": "closed", "pnl": 96.5, "why": "target"}]},
            "ck": {"pc": 1, "og": {"on": 1, "a": "Sim102", "n": 3, "need": 30, "pf": 1.6, "usd": 212, "dd": 180, "gap": 0.8, "st": "w", "ss": "w", "y": "p",
                                   "last": "12-01", "run": 1}},
            "tpa": {"n": 3, "c": 2, "o": 1, "hyp": 820, "act": 1140}}


def static():
    for f in ("ready.html", "ready.js", "ready.css", "ready_core.js"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"]POST|XMLHttpRequest", src))
        check(f"a. {f}: no cyan / brown", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = open(os.path.join(NQ, "ready.css"), encoding="utf-8").read()
    check("a. ready.css: design system (black, violet #9d59ee, gold #f1c14b, mint #77db89) + reduced motion",
          all(c in css for c in ("#000", "#9d59ee", "#f1c14b", "#77db89")) and "prefers-reduced-motion" in css)
    h = open(os.path.join(NQ, "ready.html"), encoding="utf-8").read()
    head = h.split("</head>")[0]
    check("a. ready.html: nqfeed.js right after pc_feed.js in <head>, core before page script, nqnav dock",
          '<script src="../pc_feed.js"></script><script src="nqfeed.js?v=3"></script>' in head
          and h.index("ready_core.js") < h.index("ready.js?v=") and "nqnav.js" in h and 'href="index.html"' in h)
    js = open(os.path.join(NQ, "ready.js"), encoding="utf-8").read()
    check("a. ready.js uses NQ_FEED.cached()/on() when present, old 60 s read otherwise", "NQF.cached()" in js and "NQF.on(" in js and "setInterval(load, 60000)" in js)
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    m = re.search(r'<a class="btn brainlink" id="readyDoor" href="ready\.html"[^>]*>Ready</a>', idx)
    theme = open(os.path.join(NQ, "nqtheme.css"), encoding="utf-8").read()
    check("a. NQ home: a 'Ready' button next to the others (right after POSEIDON), brainlink >= 44 px",
          bool(m) and idx.index("POSEIDON</a>") < idx.index('id="readyDoor"') < idx.index('href="week.html"')
          and ".brainlink{min-height:44px" in theme)
    check("a. ready.html: no BLITZ room link (BLITZ hidden on the public site, fix-blitzpublic 2026-12-03)", "s=blitz" not in h)
    for f in ("orderflow.html", "pchealth.html", "index.html"):
        check(f"a. ready.html links a real page: {f}", f'href="{f}' in h and os.path.exists(os.path.join(NQ, f)))


NODE = r"""
const R = require(process.argv[1]), now = +process.argv[2], post = JSON.parse(process.argv[3]), out = {};
const cl = () => JSON.parse(JSON.stringify(post));
out.full = R.board(post, { now });
out.none = R.board(null, { now });
out.bare = R.board({ t: now - 60 }, { now });
out.old = R.board(post, { now: now + 2 * 86400 });
const g = cl(); g.bzl.g = 'graduated'; g.bzl.f = 41; g.bzl.pf = 1.42; g.bzl.ga = 'the ATLAS funded 25K'; g.bzl.gs = '$150 risk a trade'; out.grad = R.board(g, { now });
const sh = cl(); sh.bzl.g = 'shelved'; sh.ck.og.st = 'f'; sh.ck.og.y = 'n'; out.shelved = R.board(sh, { now });
const off = cl(); off.bzl.on = false; delete off.ck.og; off.ofl.on = false; out.off = R.board(off, { now });
const o2 = cl(); o2.ck.og.on = 0; o2.ck.og.td = 'skipped: news'; out.ogoff = R.board(o2, { now });
const ns = cl(); ns.bzl.account = 'not Sim'; out.notsim = R.board(ns, { now });
const pa = cl(); pa.ck.og.st = 'g'; pa.ck.og.y = 'y'; out.ofyes = R.board(pa, { now });
const tk = cl(); tk.tpa = { n: 2, c: 2, o: 0, hyp: 600, act: 350 }; out.take = R.board(tk, { now });
const op = cl(); op.tpa = { n: 1, c: 0, o: 1, hyp: 0, act: 0 }; out.open = R.board(op, { now });
const sl = cl(); sl.bzl.slip = 2.6; sl.bzl.dd = -1600; out.slip = R.board(sl, { now });
const nn = cl(); delete nn.ck; nn.og = { on: 1, a: 'Sim102', n: 4, need: 30, pf: 0.8, usd: -150, dd: 1300, gap: 2.6, st: 'w', y: 'p' }; out.alias = R.board(nn, { now });
const st = cl(); st.bzl.day = '2026-12-02'; st.ofl.day = '2026-12-02'; st.ck.og.td = 'won +2.0R'; st.t = now - 86400; st.reporter.t = now - 86400; out.stale = R.board(st, { now });   // yesterday's post
const z = cl(); z.bzl.pf = 99.0; z.ck.og.pf = 99.0; out.noloss = R.board(z, { now });
out.days = [R.tradingDays('2026-12-01', '2026-12-03'), R.tradingDays('2026-11-27', '2026-12-03'), R.tradingDays('2026-12-05', '2026-12-03'), R.tradingDays('x', 'y')];
out.et = R.etDay(now);
console.log(JSON.stringify(out));
"""


def node():
    if not shutil.which("node"):
        print("SKIP b. node part: no node here")
        return
    p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "ready_core.js"), str(NOW), json.dumps(full_post(NOW - 120))], capture_output=True, text=True)
    if p.returncode:
        check("b. ready_core runs under node", False, p.stderr[-600:])
        return
    o = json.loads(p.stdout)
    f = o["full"]
    bz, of = f["bots"]
    check("b. ET day + trading days (Dec 1-3 = 3, Nov 27-Dec 3 = 5, before the start 0, junk 0)", o["et"] == "2026-12-03" and o["days"] == [3, 5, 0, 0], (o["et"], o["days"]))
    check("b. full: report 2 min ago, neither ready, summary names both", f["ageText"] == "2 min ago" and not f["old"] and f["ready"] == 0
          and f["say"] == "Neither is ready yet: BLITZ 7 of 40, POSEIDON 3 of 30.", f["say"])
    bb = {b["id"]: b for b in bz["bars"]}
    check("b. BLITZ: Sim practice, 7 / 40 bar, PF 1.12 gold under the 1.30 gate mark, net +$310, DD -$420 of $1,500, slip 1.4 of 2, 3 days",
          bz["status"] == "sim" and bz["statusWord"] == "Sim practice" and bb["trades"]["text"] == "7 / 40" and abs(bb["trades"]["fill"] - 0.175) < 1e-9
          and bb["pf"]["text"] == "1.12" and bb["pf"]["tone"] == "gold" and bb["pf"]["mark"] == "gate 1.30" and bb["pf"]["fill"] < bb["pf"]["markAt"]
          and bz["netText"] == "+$310" and bb["dd"]["text"] == "-$420" and bb["slip"]["text"] == "1.4 ticks" and bz["days"] == 3, bz)
    check("b. BLITZ what is left in plain words: 33 more Sim trades, PF to 1.30, a pace line", bz["left"][0] == "33 more Sim trades (7 of 40)."
          and bz["left"][1] == "PF must reach 1.30 (now 1.12)." and "trading day" in bz["left"][2], bz["left"])
    check("b. BLITZ today from bzl: 2 closed +$140 Sim, 1 skipped", bz["today"] == {"n": 2, "usd": 140, "o": 0, "sk": 1, "day": "2026-12-03", "where": "Sim"}, bz["today"])
    ob = {b["id"]: b for b in of["bars"]}
    check("b. POSEIDON (ck.og): Sim practice, 3 / 30, PF 1.60 mint over the 1.20 gate, DD -$180 of $1,200, slip 0.8 of 2, net +$212 Sim, 4 trading days",
          of["status"] == "sim" and ob["trades"]["text"] == "3 / 30" and ob["pf"]["tone"] == "mint" and ob["pf"]["mark"] == "gate 1.20"
          and ob["dd"]["text"] == "-$180" and ob["dd"]["mark"] == "max $1,200" and ob["slip"]["text"] == "0.8 ticks" and of["netText"] == "+$212"
          and of["days"] == 4 and of["year"] == "pending", of)
    check("b. POSEIDON left: 27 more Sim trades (1 a day at most), full-year check pending, a pace line", of["left"][0] == "27 more Sim trades (3 of 30, 1 a day at most)."
          and of["left"][1].startswith("Full-year check: still pending") and "At about 0.8 a trading day" in of["left"][2], of["left"])
    check("b. POSEIDON today from ofl (Sim lane): 1 closed +$96.5", of["today"]["n"] == 1 and of["today"]["usd"] == 96.5 and of["today"]["where"] == "Sim", of["today"])
    t = f["tpa"]
    check("b. take-profit tally: 3 alerts, 2 closed, holding +$1,140 vs taking +$820 -> holding made $320 more", t["reported"] and t["hypText"] == "+$820"
          and t["actText"] == "+$1,140" and t["better"] == "hold" and "Holding to the bot's exit made $320 more" in t["say"] and "1 open" in t["say"], t)
    tk = o["take"]["tpa"]
    check("b. tally the other way: taking would have made $250 more", tk["better"] == "take" and "Taking at the alert would have made $250 more" in tk["say"], tk)
    check("b. tally with nothing closed yet: no $ verdict", o["open"]["tpa"]["better"] is None and "none closed yet" in o["open"]["tpa"]["say"], o["open"]["tpa"])
    n = o["none"]
    check("b. no report: 'No report from the PC yet.', both 'not reported yet', tally says so, nothing made up",
          n["say"] == "No report from the PC yet." and n["ageText"] == "no report" and n["old"] and all(not b["reported"] and b["f"] == 0 and b["netText"] == "not reported yet" for b in n["bots"])
          and not n["tpa"]["reported"] and "has not sent" in n["tpa"]["say"], n)
    ba = o["bare"]
    check("b. a post without the blocks: 'not reported yet' + block names (bzl / ck.og) in what is left, status paper, grey bars",
          [b["status"] for b in ba["bots"]] == ["paper", "paper"] and '"bzl"' in ba["bots"][0]["left"][0] and '"ck.og"' in ba["bots"][1]["left"][0]
          and all(x["tone"] == "grey" for b in ba["bots"] for x in b["bars"]) and ba["say"] == "Neither is ready yet: BLITZ not reported, POSEIDON not reported.", ba)
    check("b. a 2-day-old report is marked old", o["old"]["old"] and o["old"]["ageText"] == "2 days ago", o["old"]["ageText"])
    gr = o["grad"]
    check("b. BLITZ graduated -> 'ready for your yes', Decide card + typed phrase in plain words, summary 1 of 2",
          gr["bots"][0]["status"] == "yes" and gr["bots"][0]["statusWord"] == "ready for your yes" and "Decide card" in gr["bots"][0]["left"][0]
          and "the ATLAS funded 25K at $150 risk a trade" in gr["bots"][0]["left"][0] and "typed phrase" in gr["bots"][0]["left"][0] and gr["say"] == "1 of 2 ready for your yes.", gr["bots"][0])
    check("b. POSEIDON graduated (st g) -> ready for your yes + the Decide card words", o["ofyes"]["bots"][1]["status"] == "yes" and "Decide card" in o["ofyes"]["bots"][1]["left"][0], o["ofyes"]["bots"][1])
    s = o["shelved"]
    check("b. shelved / failed -> 'shelved', no ask, the reason", [b["status"] for b in s["bots"]] == ["shelved", "shelved"]
          and "full-year check failed" in s["bots"][1]["left"][0], s["bots"][1]["left"])
    of2 = o["off"]
    check("b. lanes OFF: BLITZ 'paper' + the one Sim-only switch line; POSEIDON without ck.og: paper, 'Sim practice lane is OFF', today still from ofl",
          of2["bots"][0]["status"] == "paper" and "Sim practice lane is OFF" in of2["bots"][0]["left"][0] and "--sim on" in of2["bots"][0]["left"][0]
          and of2["bots"][1]["status"] == "paper" and not of2["bots"][1]["reported"] and "The Sim practice lane is OFF." in of2["bots"][1]["left"]
          and of2["bots"][1]["today"]["n"] == 1, of2["bots"])
    check("b. a non-Sim account on the BLITZ lane -> never 'Sim practice', says it refuses", o["notsim"]["bots"][0]["status"] == "paper"
          and "refuses" in " ".join(o["notsim"]["bots"][0]["left"]) and o["notsim"]["bots"][0]["account"] is None, o["notsim"]["bots"][0])
    sl = {b["id"]: b for b in o["slip"]["bots"][0]["bars"]}
    check("b. slippage over budget + DD over $1,500 -> red bars + plain lines", sl["slip"]["tone"] == "red" and sl["dd"]["tone"] == "red"
          and any("within 2 ticks" in x for x in o["slip"]["bots"][0]["left"]) and any("Drawdown over $1,500" in x for x in o["slip"]["bots"][0]["left"]), o["slip"]["bots"][0]["left"])
    al = o["alias"]["bots"][1]
    ab = {b["id"]: b for b in al["bars"]}
    check("b. a top-level og (same keys) is read; PF 0.80, net -$150, DD $1,300, slip 2.6 -> gold/red bars + a plain line each",
          al["f"] == 4 and ab["pf"]["tone"] == "gold" and ab["dd"]["tone"] == "red" and ab["slip"]["tone"] == "red"
          and any("PF must be 1.20" in x for x in al["left"]) and any("Net must end above $0 (now -$150)" in x for x in al["left"])
          and any("Drawdown over $1,200" in x for x in al["left"]) and any("within 2 ticks" in x for x in al["left"]), al["left"])
    st = o["stale"]["bots"]
    check("b. red team: yesterday's bzl day / yesterday's post (og.td) never shows as 'Today'", st[0]["today"] is None and st[1]["today"] is None
          and o["old"]["bots"][0]["today"] is None and o["old"]["bots"][1]["today"] is None, (st[0]["today"], st[1]["today"]))
    zb = {x["id"]: x for x in o["noloss"]["bots"][0]["bars"]}
    zo = {x["id"]: x for x in o["noloss"]["bots"][1]["bars"]}
    check("b. red team: PF 99 (no loser yet) reads 'no loss yet' on both bots, never '99.00'", zb["pf"]["text"] == "no loss yet" and zo["pf"]["text"] == "no loss yet", (zb["pf"], zo["pf"]))
    og = o["ogoff"]["bots"][1]
    check("b. og lane OFF -> paper + '/oflane on (Sim only)'; today's words from og.td", og["status"] == "paper" and "/oflane on" in og["left"][0]
          and og["today"] == {"words": "skipped: news", "where": "Sim"}, og)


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
    from zoneinfo import ZoneInfo
    import datetime as dt
    day = dt.datetime.fromtimestamp(t, ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    runs = [("full-390", 390, 844, full_post(t - 120, day)), ("bare-390", 390, 844, {"v": 1, "kind": "le-live", "lite": True, "t": t - 300, "reporter": {"t": t - 300}}),
            ("none-390", 390, 844, None), ("old-390", 390, 844, full_post(t - 3 * 86400)), ("full-1440", 1440, 900, full_post(t - 120, day))]
    read = """() => { const q = (s) => [...document.querySelectorAll(s)];
      const small = q('a,button').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44 && !e.closest('.foot'); }).map((e) => e.textContent.trim().slice(0, 30));
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor,
        say: document.getElementById('say').textContent, meta: document.getElementById('meta').textContent,
        bots: q('.bot').map((b) => ({ id: b.dataset.id, st: b.dataset.status, word: b.querySelector('.st').textContent, bars: b.querySelectorAll('.bar').length,
          fills: [...b.querySelectorAll('.fill')].map((f) => f.style.width), marks: b.querySelectorAll('.mark').length,
          tiles: [...b.querySelectorAll('.tile b')].map((x) => x.textContent), left: [...b.querySelectorAll('ul.left li')].map((x) => x.textContent),
          today: (b.querySelector('.today') || {}).textContent })),
        tpa: document.getElementById('tpaSay').textContent, tpaRow: !document.getElementById('tpaRow').hidden,
        hyp: document.getElementById('tpaHyp').textContent, act: document.getElementById('tpaAct').textContent, small, text: document.body.innerText }; }"""
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, post in runs:
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
                pg.add_init_script("window.__LITE__ = " + json.dumps(post) + ";")
                pg.route("**/pc_feed.js", lambda route: route.fulfill(content_type="text/javascript",
                         body=pc_feed + "\n;window.PC_FEED.fetchLatest=function(){return Promise.resolve(window.__LITE__);};"))
                pg.goto(base + "/nq/ready.html", wait_until="domcontentloaded")
                pg.wait_for_function("document.getElementById('say').textContent.indexOf('Loading') < 0", timeout=20000)
                pg.wait_for_timeout(400)
                o = pg.evaluate(read)
                o["errs"], o["sends"] = errs, sends
                out[name] = o
                ctx.close()
            # the NQ home's button opens the board (the home page itself: the button is there, visible, >= 44 px tall)
            ctx = br.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
            pg.wait_for_selector("#readyDoor", timeout=20000)
            out["home"] = pg.evaluate("() => { const b = document.getElementById('readyDoor').getBoundingClientRect(); return { h: b.height, w: b.width, href: document.getElementById('readyDoor').getAttribute('href') }; }")
            ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        if k == "home":
            continue
        check(f"c. {k}: no sideways scroll, no page error, GET only, taps >= 44 px, black background",
              v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(0, 0, 0)" in v["bg"], (v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
        check(f"c. {k}: no full account id", not re.search(r"MFFU[A-Z]{2,}\d{5,}", v["text"]))
    f = out["full-390"]
    bz, of = f["bots"]
    check("c. full: two cards (BLITZ, POSEIDON), 'Sim practice', progress fills 18% / 30%, gate marks drawn, tiles net + days + trades",
          [b["id"] for b in f["bots"]] == ["bz", "of"] and bz["word"] == "Sim practice" and bz["fills"][0] == "18%" and of["fills"][0] == "10%"
          and bz["marks"] >= 2 and of["marks"] >= 2 and bz["tiles"][0] == "+$310" and bz["tiles"][2] == "7 / 40" and of["tiles"][2] == "3 / 30", f["bots"])
    check("c. full: what is left + today lines on screen", bz["left"][0] == "33 more Sim trades (7 of 40)." and bz["today"] == "Today (Sim): 2 closed, +$140, 1 skipped."
          and of["today"] == "Today (Sim): 1 closed, +$97.", (bz["left"], bz["today"], of["today"]))
    check("c. full: summary + 'PC reported 2 min ago', tally row shown (+$820 vs +$1,140)", f["say"].startswith("Neither is ready yet") and f["meta"] == "PC reported 2 min ago"
          and f["tpaRow"] and f["hyp"] == "+$820" and f["act"] == "+$1,140" and "$320 more" in f["tpa"], (f["say"], f["meta"], f["tpa"]))
    b = out["bare-390"]
    check("c. blocks missing: both cards 'not reported yet', tally row hidden, no NaN / undefined anywhere",
          all(x["tiles"][0] == "not reported yet" for x in b["bots"]) and not b["tpaRow"] and not re.search(r"NaN|undefined|null", b["text"]), (b["bots"], b["text"][-300:]))
    n = out["none-390"]
    check("c. no report: 'No report from the PC yet.' + 'No PC report'", n["say"] == "No report from the PC yet." and n["meta"] == "No PC report", (n["say"], n["meta"]))
    check("c. old report (3 days): meta says old", "old" in out["old-390"]["meta"] and "3 days ago" in out["old-390"]["meta"], out["old-390"]["meta"])
    hm = out["home"]
    check("c. NQ home: the Ready button is on screen 1 area, >= 44 px tall, opens ready.html", hm["h"] >= 44 and hm["w"] >= 44 and hm["href"] == "ready.html", hm)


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
