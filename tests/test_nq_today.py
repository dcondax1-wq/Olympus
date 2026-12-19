"""TODAY command card on the NQ home (f2-command 2026-12-03; owner: "know at a glance what matters").
nq/todaycore.js (the rules), nq/todaycard.js + todaycard.css (the card, #todayCard at the top of nq/index.html).

  a. static: textContent only, GET only, OLYMPUS NIGHT colours, 44 px taps, reduced motion, one #todayCard above the hero, the scripts
     load after the page's load event (off the eager-JS budget), never control/command.json
  b. node (todaycore.build) on synthetic posts for Wed 2026-12-02: all live ("Nothing to do — bots are live", rooms green, windows, the
     Market Brain range / 2 likeliest levels / next news + band + hit rate), one account NOT armed inside its open window (the red
     "what to do"), a red room (< one stop) and an amber one, a stale PC report (> 15 min), hubs missing, a payout ready, an order
     problem, BLITZ never shows, the REAL PC post of 2026-11-27 (LIT from 2:00 AM · ATLAS MACD 2:00 AM), junk never throws
  c. browser 390x844 + 1440x900 (nq/index.html with window.TODAY_CARD_FIXTURE): the card renders at the top, no sideways scroll, no page
     error, GET only, taps >= 44 px, no NaN / undefined, the LIVE dot pulses (still with reduced motion), the bars fill
Run: python -X utf8 -m tests.test_nq_today          (--no-browser skips c)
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
sys.path.insert(0, ROOT)
from tests.test_brain_live import et, hubs  # noqa: E402  (the same synthetic Market Brain hubs for Wed 2026-12-02)

WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
REAL = os.path.join(ROOT, "tests", "fixtures", "nq_home", "real_post_2026-11-27.json")
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:900]))


def post(now, **kw):
    """a synthetic status post at 10:45 ET: Zlarior 50K eval, ATLAS 25K funded, Zlarior 25K #2, BLITZ (must stay hidden)"""
    bots = [{"id": "lit", "name": "Zlarior", "on": True, "armed": True, "mode": "LIVE", "room": 1800, "mll": 2000, "day": 0},
            {"id": "atlas", "name": "ATLAS", "on": True, "armed": True, "mode": "LIVE", "room": 1000, "mll": 1000, "day": 0,
             "wait": "MACD is in its hours."},
            {"id": "b25k_2", "name": "Zlarior 25K #2", "on": True, "armed": True, "mode": "LIVE", "mll": 1000, "day": 0},
            {"id": "blitz", "name": "BLITZ", "on": True, "armed": True, "room": 900, "mll": 1000}]
    board = {"lit": {"id": "lit", "name": "Zlarior", "status": "open", "room": 1800, "mll": 2000, "to_target": 2500, "src": "bot",
                     "window": {"open": True, "text": "entry window open 02:00-13:00 ET"}},
             "atlas": {"id": "atlas", "name": "ATLAS", "status": "funded", "room": 1000, "mll": 1000, "to_target": 900, "src": "nt",
                       "window": {"open": True, "text": "entry window open 02:00-11:00 ET"}}}
    pr = {"v": 1, "a": [{"nm": "Zlarior 50K", "s": "eval", "src": "bot", "rm": 1800, "ps": 2500, "lv": "ok", "ln": "x"},
                        {"nm": "ATLAS 25K funded", "s": "funded", "src": "nt", "rm": 1000, "nx": 900, "pa": 0, "pn": 0, "lv": "ok", "ln": "x"},
                        {"nm": "Zlarior 25K #2", "s": "eval", "src": "bot", "rm": 950, "ps": 1300, "lv": "ok", "ln": "x"}]}
    p = {"v": 1, "kind": "le-live", "lite": True, "t": now - 120, "every_s": 900, "price": 25780,
         "pc": {"running": True, "glance": {"v": 2, "t": now - 120, "bots": bots}}, "board": board, "pr": pr}
    for k, v in kw.items():
        p[k] = v
    return p


NODE = r"""
const T = require(process.argv[1]), M = require(process.argv[2]);
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = {};
for (const [k, c] of Object.entries(cases)) {
  try { out[k] = T.build({ lite: c.lite, ix: c.ix, hubs: c.hubs, M: c.noM ? null : M, now: c.now }); } catch (e) { out[k] = { threw: String(e && e.stack || e) }; }
}
out.junk = [null, 5, 'x', { lite: { pc: { glance: { bots: [null, 3, { id: 'x' }] } }, pr: 'no', op: [1], board: 7 } }, { lite: { t: 'soon', board: { lit: { window: 5 } } } }]
  .map((x) => { try { const v = T.build(x); return v && typeof v.todo.text === 'string'; } catch (e) { return String(e); } });
out.narx = ['NOT armed: account 87654321', 'NOT armed: Sim101', 'NOT armed: the live phrase was not typed', 'NOT armed: MFFU-123456'].map(T.plainNar);
out.ampm = [T.ampm('02:00'), T.ampm('13:30'), T.ampm('00:05'), T.ampm('x')];
process.stdout.write(JSON.stringify(out));
"""


def node():
    now = et("10:45")
    H = hubs()
    ix, hb = H["index"], {k: v for k, v in H.items() if k != "index"}
    base = post(now)
    unarmed = post(now)
    unarmed["pc"]["glance"]["bots"][1].update({"armed": False, "nar": "NOT armed: the live phrase was not typed"})
    red = post(now)
    red["pc"]["glance"]["bots"][0]["room"] = 700
    red["board"]["lit"]["room"] = 700
    red["pr"]["a"][0]["rm"] = 700                  # < 0.4 x 2000 = $800: red
    red["pr"]["a"][2]["rm"] = 450                  # 25K #2: 450 of 1000 -> amber (< 50%, >= one $400 stop)
    stale = post(now)
    stale["t"] = now - 40 * 60
    pay = post(now)
    pay["pr"]["a"][1].update({"pa": 1000, "nx": 0})
    opp = post(now, op={"ATLAS": [now - 1800, "entry rejected: order price outside the limit band"], "old": [now - 3 * 86400, "old one"]})
    pre = post(et("00:30"))                         # before the windows: LIT window from 02:00, ATLAS names its next member
    pre["board"]["lit"]["window"] = {"open": False, "text": "next entry window Wed 02:00-13:00 ET"}
    pre["board"]["atlas"]["window"] = {"open": False, "text": "next entry window Wed 02:00-11:00 ET"}
    pre["pc"]["glance"]["bots"][1]["wait"] = "All 3 members are outside their hours. Next: MACD at Wed 02:00 ET."
    pre["pc"]["glance"]["bots"][1]["armed"] = False          # NOT armed but its window is closed: no action
    # D7 red team (2026-12-03): the holes of ddb01168
    nowin = post(now)                               # ATLAS unarmed inside its hours, board.atlas has NO window block
    del nowin["board"]["atlas"]["window"]
    nowin["ar"] = {"lit": [1, 1], "atlas": [1, 0], "b25k_2": [1, 1]}
    nowin["pc"]["glance"]["bots"][1]["armed"] = False
    rapidw = post(et("14:00"))                      # Rapid unarmed: LIT's window is over, ATLAS's (it trades both) still open
    rapidw["board"]["lit"]["window"] = {"open": False, "text": "next entry window Thu 02:00-13:00 ET"}
    rapidw["board"]["atlas"]["window"] = {"open": True, "text": "entry window open 02:00-15:00 ET"}
    rapidw["pc"]["glance"]["bots"].append({"id": "rapid", "name": "Rapid EOD", "on": True, "armed": False, "mll": 1000})
    arwin = post(now)                               # the core's "ar" wins over an older glance, both ways
    arwin["ar"] = {"lit": [1, 0], "atlas": [1, 1], "b25k_2": [1, 1]}
    arwin["pc"]["glance"]["bots"][1]["armed"] = False
    extold = post(now)
    extold["ext_t"] = now - 3 * 3600                # the glance / payout rows came 3 h ago
    nar = post(now)
    nar["board"]["atlas"]["window"] = {"open": True, "text": "entry window open 02:00-11:00 ET"}
    nar["pc"]["glance"]["bots"][1].update({"armed": False, "nar": "NOT armed: ATLAS MFFUSFBLDR…2222 not in the allowlist (Sim101 / 12345678)"})
    sat = post(et("12:00", "2026-12-05"))           # Saturday: the market is shut, an unarmed bot with no window block is no action
    del sat["board"]["atlas"]["window"]
    sat["pc"]["glance"]["bots"][1]["armed"] = False
    real = json.load(open(REAL, encoding="utf-8"))
    cases = {"live": {"lite": base, "ix": ix, "hubs": hb, "now": now},
             "unarmed": {"lite": unarmed, "ix": ix, "hubs": hb, "now": now},
             "red": {"lite": red, "ix": ix, "hubs": hb, "now": now},
             "stale": {"lite": stale, "ix": ix, "hubs": hb, "now": now},
             "nohubs": {"lite": base, "ix": None, "hubs": None, "now": now},
             "noM": {"lite": base, "ix": ix, "hubs": hb, "now": now, "noM": True},
             "pay": {"lite": pay, "ix": ix, "hubs": hb, "now": now},
             "op": {"lite": opp, "ix": ix, "hubs": hb, "now": now},
             "pre": {"lite": pre, "ix": ix, "hubs": hb, "now": et("00:30")},
             "real": {"lite": real, "ix": None, "hubs": None, "now": real["t"] + 300},
             "nopost": {"lite": None, "ix": ix, "hubs": hb, "now": now},
             "nowin": {"lite": nowin, "ix": None, "hubs": None, "now": now},
             "rapidw": {"lite": rapidw, "ix": None, "hubs": None, "now": et("14:00")},
             "arwin": {"lite": arwin, "ix": None, "hubs": None, "now": now},
             "extold": {"lite": extold, "ix": None, "hubs": None, "now": now},
             "nar": {"lite": nar, "ix": None, "hubs": None, "now": now},
             "sat": {"lite": sat, "ix": None, "hubs": None, "now": et("12:00", "2026-12-05")}}
    p = subprocess.run(["node", "-e", NODE, os.path.join(NQ, "todaycore.js"), os.path.join(NQ, "marketcore.js")],
                       input=json.dumps(cases), capture_output=True, text=True, encoding="utf-8", timeout=60)
    if p.returncode:
        check("b. node ran", False, p.stderr[-800:])
        return
    o = json.loads(p.stdout)
    for k in cases:
        check(f"b. {k}: never throws", "threw" not in o[k], o[k].get("threw", "")[:300] if isinstance(o[k], dict) else o[k])
    if any("threw" in o[k] for k in cases):
        return
    v = o["live"]
    names = [a["name"] for a in v["accounts"]]
    check("b. all live: 3 accounts (BLITZ hidden), each LIVE, goals in $ (to pass / to the first payout), rooms green, 'Nothing to do — bots are live'",
          names == ["Zlarior", "ATLAS", "Zlarior 25K #2"] and all(a["state"] == "live" and a["level"] == "green" for a in v["accounts"])
          and v["accounts"][0]["goal"] == "$2,500 to pass" and v["accounts"][1]["goal"] == "$900 to the first payout" and v["accounts"][2]["goal"] == "$1,300 to pass"
          and v["todo"]["lvl"] == "ok" and v["todo"]["text"] == "Nothing to do — bots are live.", (names, [(a["goal"], a["level"]) for a in v["accounts"]], v["todo"]))
    check("b. all live: rooms from the right source (ATLAS = NinjaTrader's 'nt' card, the 25K #2 from payout readiness), $ of $ max loss",
          v["accounts"][1]["nt"] is True and v["accounts"][1]["roomText"] == "$1,000 room of $1,000" and v["accounts"][2]["roomText"] == "$950 room of $1,000"
          and v["accounts"][0]["roomText"] == "$1,800 room of $2,000", [a["roomText"] for a in v["accounts"]])
    check("b. all live: windows open now (LIT till 1:00 PM · ATLAS till 11:00 AM)", v["windowText"] == "LIT open now till 1:00 PM · ATLAS open now till 11:00 AM", v["windowText"])
    mk = v["market"]
    check("b. all live: market = NY range ~480 pts (380-600) = $960/MNQ, the 2 likeliest open levels by P, next news + band, honest hit rates",
          mk["ok"] and mk["range"]["text"] == "~480 pts (380-600)" and mk["range"]["usd"] == "$960/MNQ"
          and [x["name"] for x in mk["levels"]] == ["Overnight low", "Gap fill (prior close)"] and mk["levels"][0]["pText"] == "70%"
          and mk["news"]["name"] == "Jobless claims" and mk["news"]["inText"] == "in 2 h 15 min" and mk["news"]["band"] == "90-150 pts in 60 min"
          and "Day plan right 69% of 100 past calls" in mk["honest"] and "news band held 80% of 100" in mk["honest"] and "coin flip" in mk["honest"],
          mk)
    v = o["unarmed"]
    check("b. one NOT armed in its open window: ATLAS 'NOT ARMED', the red what-to-do names it + the gate's reason, links to Ready",
          v["accounts"][1]["state"] == "unarmed" and v["todo"]["lvl"] == "red"
          and v["todo"]["text"] == "ATLAS is NOT armed and its window is open (the live phrase was not typed): arm it on the PC." and v["todo"]["href"] == "ready.html", v["todo"])
    v = o["red"]
    check("b. red room: Zlarior $700 of $2,000 (< one $800 stop) red, 25K #2 $450 of $1,000 amber, the what-to-do warns (amber), bars at 35% / 45%",
          v["accounts"][0]["level"] == "red" and v["accounts"][2]["level"] == "amber" and abs(v["accounts"][0]["frac"] - 0.35) < 1e-9
          and abs(v["accounts"][2]["frac"] - 0.45) < 1e-9 and v["todo"]["lvl"] == "amber" and v["todo"]["text"].startswith("Zlarior has less than one stop ($800)"),
          ([(a["level"], a["frac"]) for a in v["accounts"]], v["todo"]))
    v = o["stale"]
    check("b. stale PC (40 min): the report is stale, the red what-to-do says so and links PC health",
          v["report"]["stale"] and v["todo"]["lvl"] == "red" and v["todo"]["text"].startswith("PC report is 40 min old") and v["todo"]["href"] == "pchealth.html", v["todo"])
    check("b. a 14-min-old report is not stale (the PC posts every 15 min)", not o["live"]["report"]["stale"])
    for k in ("nohubs", "noM"):
        v = o[k]
        check(f"b. {k}: market says the hubs are not in yet, the accounts + what-to-do still work",
              not v["market"]["ok"] and v["market"]["text"].startswith("Market Brain hubs not in yet") and len(v["accounts"]) == 3 and v["todo"]["lvl"] == "ok", v["market"])
    v = o["pay"]
    check("b. a payout ready: ATLAS '$1,000 payout ready', the gold what-to-do points to Payouts",
          v["accounts"][1]["goal"] == "$1,000 payout ready" and v["todo"]["lvl"] == "gold" and v["todo"]["href"] == "payouts.html", v["todo"])
    v = o["op"]
    check("b. a fresh order problem is red (the 3-day-old one is ignored), +0 more",
          v["todo"]["lvl"] == "red" and v["todo"]["text"].startswith("Order problem on ATLAS: entry rejected") and v["todo"]["more"] == 0, v["todo"])
    v = o["pre"]
    check("b. before the windows (00:30): 'LIT from 2:00 AM · ATLAS MACD 2:00 AM'; NOT armed outside its window is no action",
          v["windowText"] == "LIT from 2:00 AM · ATLAS MACD 2:00 AM" and v["todo"]["lvl"] == "ok" and v["todo"]["text"] == "Nothing to do — bots are live.", (v["windowText"], v["todo"]))
    v = o["real"]
    check("b. the REAL PC post (2026-11-27): 4 accounts LIVE, Zlarior $3,822 to pass, ATLAS $949 to the first payout, LIT from 2:00 AM · ATLAS MACD 2:00 AM",
          [a["name"] for a in v["accounts"]] == ["Zlarior", "ATLAS", "Rapid EOD", "Zlarior 25K #2"] and v["accounts"][0]["goal"] == "$3,822 to pass"
          and v["accounts"][1]["goal"] == "$949 to the first payout" and v["windowText"] == "LIT from 2:00 AM · ATLAS MACD 2:00 AM", ([a["goal"] for a in v["accounts"]], v["windowText"]))
    check("b. the real post: no account id fragment reaches the card (the glance 'mode' is never shown)", "2222" not in json.dumps(v), "")
    v = o["nopost"]
    check("b. no post at all: 'No report from the PC yet' (red), no accounts", v["todo"]["lvl"] == "red" and v["todo"]["text"].startswith("No report from the PC yet") and not v["accounts"], v["todo"])
    v = o["nowin"]
    check("b. D7-1: ATLAS NOT armed (core ar) with no window block, the market open (Wed 10:45): a red what-to-do, never 'Nothing to do'",
          v["accounts"][1]["state"] == "unarmed" and v["todo"]["lvl"] == "red" and v["todo"]["text"].startswith("ATLAS is NOT armed") and "Nothing to do" not in v["todo"]["text"], v["todo"])
    v = o["rapidw"]
    check("b. D7-1: Rapid (trades LIT + ATLAS) NOT armed while only ATLAS's window is open: red, names Rapid EOD",
          any(a["name"] == "Rapid EOD" and a["state"] == "unarmed" for a in v["accounts"]) and v["todo"]["lvl"] == "red" and v["todo"]["text"].startswith("Rapid EOD is NOT armed"), v["todo"])
    v = o["sat"]
    check("b. D7-1: Saturday (market shut), unarmed with no window block: no action", v["todo"]["lvl"] == "ok", v["todo"])
    v = o["arwin"]
    check("b. D7-2: on / armed from the core 'ar' first (every post), the glance only as a fallback: Zlarior NOT ARMED, ATLAS LIVE",
          v["accounts"][0]["state"] == "unarmed" and v["accounts"][1]["state"] == "live" and v["accounts"][2]["state"] == "live", [a["state"] for a in v["accounts"]])
    v = o["extold"]
    check("b. D7-2: the ext's own age: the rooms / goals say 'as of 3 h ago' when the account details are old (> 45 min)",
          v["report"]["extStale"] and all("as of 3 h ago" in a["roomText"] for a in v["accounts"]) and not o["live"]["report"]["extStale"],
          [a["roomText"] for a in v["accounts"]])
    v = o["nar"]
    txt = json.dumps(v["todo"]) + json.dumps([a["nar"] for a in v["accounts"]])
    check("b. D7-3: the gate's reason never shows an id fragment (MFFU…, Sim…, digit runs, …2222)",
          v["todo"]["lvl"] == "red" and not re.search(r"MFFU|Sim\d|\d{3,}|…", txt) and "allowlist" in txt, txt)
    check("b. D7-3: a reason that is only an id becomes 'the live gate is closed'; a plain one stays as it is",
          o["narx"] == ["the live gate is closed", "the live gate is closed", "the live phrase was not typed", "the live gate is closed"], o["narx"])
    check("b. junk never throws", o["junk"] == [True] * 5, o["junk"])
    check("b. clock words: 2:00 AM / 1:30 PM / 12:05 AM", o["ampm"] == ["2:00 AM", "1:30 PM", "12:05 AM", ""], o["ampm"])


def static():
    for f in ("todaycore.js", "todaycard.js", "todaycard.css"):
        src = open(os.path.join(NQ, f), encoding="utf-8").read()
        check(f"a. {f}: no innerHTML / eval / sends / command.json", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"](POST|PUT|DELETE)|XMLHttpRequest|command\.json", src))
        check(f"a. {f}: no cyan / brown / olive", not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = open(os.path.join(NQ, "todaycard.css"), encoding="utf-8").read()
    check("a. todaycard.css: NQ Summit #4baff1 + #77db89, no violet, 44 px taps, the LIVE pulse + smooth bar, reduced motion stills both",
          all(c in css for c in ("#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and css.count("min-height: 44px") >= 3 and "@keyframes tdc-pulse" in css
          and "transition: transform" in css and re.search(r"prefers-reduced-motion: reduce\)\s*\{[^}]*tdc-dot\.live \{ animation: none", css))
    idx = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    check("a. NQ home: ONE #todayCard above the hero, its css, todaycore + todaycard loaded after load (not in <head>, no eager <script src>)",
          idx.count('id="todayCard"') == 1 and idx.index('id="todayCard"') < idx.index('id="hero"') and "todaycard.css?v=" in idx
          and "c.src = 'todaycore.js?v=" in idx and "d.src = 'todaycard.js?v=" in idx and '<script src="todaycard' not in idx and 'src="todaycore' not in idx)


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
    now = et("10:45")
    H = hubs()
    ix, hb = H["index"], {k: v for k, v in H.items() if k != "index"}
    red = post(now)
    red["pc"]["glance"]["bots"][1].update({"armed": False, "nar": "NOT armed: the live phrase was not typed"})
    red["pr"]["a"][0]["rm"] = 700
    red["t"] = now - 40 * 60
    read = """() => { const q = (s) => [...document.querySelectorAll(s)], b = document.getElementById('todayCard'), h = document.getElementById('hero');
      const small = q('#todayCard a, #todayCard button, #todayCard summary').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height && r.height < 44; }).map((e) => e.textContent.trim().slice(0, 30));
      const dot = b.querySelector('.tdc-dot.live'), fill = b.querySelector('.tdc-fill');
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, shown: !b.hidden && b.getBoundingClientRect().height > 80,
        above: b.getBoundingClientRect().top < h.getBoundingClientRect().top, todo: b.dataset.todo, text: b.innerText,
        rows: q('#todayCard .tdc-a').map((x) => x.dataset.level + ':' + x.dataset.state), anim: dot ? getComputedStyle(dot).animationName : null,
        fill: fill ? getComputedStyle(fill).transform : null, small }; }"""
    modes = [("live", 390, False), ("live", 1440, False), ("alarm", 390, False), ("nohubs", 390, False), ("live", 390, True)]
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for mode, w, still in modes:
                ctx = br.new_context(viewport={"width": w, "height": 844 if w < 500 else 900}, reduced_motion="reduce" if still else "no-preference")
                fx = {"lite": red if mode == "alarm" else post(now), "now": now, "ix": None if mode == "nohubs" else ix, "hubs": None if mode == "nohubs" else hb}
                ctx.add_init_script(f"window.TODAY_CARD_FIXTURE = {json.dumps(fx)};")
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
                pg.route("**/ntfy.sh/**", lambda route: route.abort())
                pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
                pg.wait_for_function("() => { const b = document.getElementById('todayCard'); return b && b.querySelector('#tdcDo') }", timeout=25000)
                pg.wait_for_timeout(1500)
                o = pg.evaluate(read)
                o["errs"], o["sends"] = errs, sends
                if os.environ.get("TODAY_SHOTS"):
                    pg.locator("#todayCard").screenshot(path=os.path.join(os.environ["TODAY_SHOTS"], f"{mode}-{w}{'-still' if still else ''}.png"))
                out[f"{mode}-{w}{'-still' if still else ''}"] = o
                ctx.close()
    finally:
        srv.shutdown()
    for k, v in out.items():
        check(f"c. {k}: card shown above the hero, no sideways scroll, no page error, GET only, taps >= 44 px, no NaN / undefined",
              v["shown"] and v["above"] and v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and not re.search(r"NaN|undefined|\[object", v["text"]),
              (v["shown"], v["above"], v["side"], v["errs"][:2], v["sends"][:3], v["small"]))
    for k in ("live-390", "live-1440"):
        v = out[k]
        check(f"c. {k}: 'Nothing to do — bots are live', 3 green LIVE rows, the windows, range + levels + news, the LIVE dot pulses, the bars filled",
              v["todo"] == "ok" and "Nothing to do — bots are live" in v["text"] and v["rows"] == ["green:live"] * 3 and "LIT open now till 1:00 PM" in v["text"]
              and "Range ~480 pts" in v["text"] and "Overnight low" in v["text"] and "Jobless claims" in v["text"] and v["anim"] == "tdc-pulse"
              and v["fill"] not in (None, "none", "matrix(0, 0, 0, 1, 0, 0)"), (v["todo"], v["rows"], v["anim"], v["fill"], v["text"][:400]))
    v = out["alarm-390"]
    check("c. alarm: stale PC first (red), +more lists the unarmed ATLAS + the red room, rows red / NOT ARMED",
          v["todo"] == "red" and "PC report is 40 min old" in v["text"] and "+2 more" in v["text"] and v["rows"][0] == "red:live" and v["rows"][1].endswith(":unarmed"),
          (v["todo"], v["rows"], v["text"][:300]))
    v = out["nohubs-390"]
    check("c. hubs missing: 'Market Brain hubs not in yet', accounts still shown", "Market Brain hubs not in yet" in v["text"] and len(v["rows"]) == 3, v["text"][:300])
    v = out["live-390-still"]
    check("c. reduced motion: the LIVE dot does not animate, the bars are at their final width", v["anim"] in ("none", None) and v["fill"] not in (None, "none", "matrix(0, 0, 0, 1, 0, 0)"), (v["anim"], v["fill"]))


def main() -> int:
    static()
    node()
    if "--no-browser" not in sys.argv:
        browser()
    n, bad = len(RESULTS), RESULTS.count(False)
    print(f"\n{n - bad}/{n} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
