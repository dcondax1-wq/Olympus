"""PLAYBOOK (h7-playbook 2026-12-02): tools/web_public/nq/playbook.html / playbook.js / playbook.css, "What to do when...", reached from the
NQ home's More card (index.html #playbookDoor).

  a. static: the 8 cards (trade open / don't move the stop / NinjaTrader / PC restarted / eval passed / payout / buying / stale numbers),
     each with "By itself" (or "Why" / "Good to know") + ONE "Your one thing"; the Dec 2 numbers; the owner's real prices; no list price,
     no account id, no innerHTML / sends; OLYMPUS NIGHT colours + reduced motion; the facts still match the docs they come from
  b. browser 390x844 + 1440x900: the live line (fresh + ck.need -> "Today the PC asks for one thing", fresh -> "Nothing needs you", old ->
     quiet, none -> "No report"), #pb-stop opens from the address, no sideways scroll, no page error, GET only, taps >= 44 px, black
Run: python -X utf8 -m tests.test_nq_playbook
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
RESULTS = []
CARDS = ["pb-out", "pb-stop", "pb-nt", "pb-boot", "pb-pass", "pb-pay", "pb-buy", "pb-stale"]


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:700]))


def read(*p):
    return open(os.path.join(ROOT, *p), encoding="utf-8").read()


def static():
    h = read("tools", "web_public", "nq", "playbook.html")
    for f in ("playbook.html", "playbook.js", "playbook.css"):
        src = read("tools", "web_public", "nq", f)
        check(f"a. {f}: no innerHTML / eval / sends, no cyan / brown", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function|sendBeacon|method:\s*['\"]POST|XMLHttpRequest|command\.json", src)
              and not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|brown", src, re.I))
    css = read("tools", "web_public", "nq", "playbook.css")
    check("a. playbook.css: NQ Summit (#0f1012 page, #1a1b1e cards, gold, mint; no violet) + reduced motion",
          all(c in css for c in ("#0f1012", "#1a1b1e", "#4baff1", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and "prefers-reduced-motion" in css)
    check("a. nqfeed.js right after pc_feed.js in <head>; the way back to NQ", '<script src="../pc_feed.js"></script><script src="nqfeed.js?v=3"></script>' in h.split("</head>")[0] and 'href="index.html"' in h)
    blocks = re.findall(r'<details class="pb[^"]*" id="([^"]+)"[^>]*>(.*?)</details>', h, re.S)
    check("a. the 8 cards in order", [b[0] for b in blocks] == CARDS, [b[0] for b in blocks])
    for cid, body in blocks:
        txt = re.sub(r"<[^>]+>", "", body)
        check(f"a. {cid}: one question, one 'By itself / Why / Good to know', exactly ONE 'Your one thing', a source line",
              body.count("<summary>") == 1 and len(re.findall(r"<b>(By itself|Why|Good to know):</b>", body)) == 1
              and len(re.findall(r"Your one thing", body)) == 1 and 'class="src"' in body and len(txt) < 900, txt[:200])
    t = re.sub(r"<[^>]+>", "", h)
    check("a. Dec 2 stop card: +$1,016 / +$339 / +$340 and $0 = about $680 less", all(x in t for x in ("+$1,016", "+$339", "+$340", "$0", "$680 less")))
    check("a. owner's real prices ($91.80, $63, $43, $97.20), never the list prices ($153, $105, $162)", all(x in t for x in ("$91.80", "$63", "$43", "$97.20"))
          and not re.search(r"\$153\b|\$105\b|\$162\b", t))
    check("a. payout card: $1,000 at $2,100, you get $800, TRADE_HOME P, never payout #5; arming stays the owner's",
          "$1,000 request at $2,100" in t and "$800" in t and "TRADE_HOME" in t and "payout #5" in t and "Arming real money is always yours" in t)
    check("a. no account id / email", not re.search(r"MFFU[A-Z]*\d{3,}|(?<![#\d])\d{6,}|@[a-z0-9-]+\.(com|net|org)", h, re.I))
    # the facts still match their docs (a doc change that breaks a card fails here)
    rules, hf, rc, st = read("docs", "ACCOUNT_RULES.md"), read("docs", "HANDS_FREE.md"), read("docs", "REMOTE_CONTROL.md"), read("CLAUDE.md")
    check("a. docs agree: prices + payout ($1,000 at $2,100, 80%), flat 15:55 / 16:10, REQUEST PAYOUT TODAY wording",
          "$91.80" in rules and "$97.20" in rules and "**$1,000 at $2,100 MFFU profit**" in rules and "**80%**" in rules and "**16:10 ET**" in rules
          and "**15:55**" in rules and '"REQUEST PAYOUT TODAY: ATLAS 25K $1,000"' in rules and "$63 / $43" in st)
    check("a. docs agree: flatten any time; NinjaTrader reconnects + Connect on startup; reboot resumes ARMED; Add account held, never armed",
          re.search(r"`flatten` \| close the open position now", rc) and "NinjaTrader reconnects by itself" in hf and 'tick "Connect on startup"' in hf
          and "resumes ARMED" in hf and "Add account (held, never armed)" in hf)
    idx = read("tools", "web_public", "nq", "index.html")
    more = idx[idx.index('id="moreCard"'):]
    check("a. NQ home: ONE 'What to do when...' button in the More card", idx.count('href="playbook.html"') == 1 and 'id="playbookDoor" href="playbook.html"' in more[:1200])


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
    except Exception as e:  # noqa: BLE001
        print(f"SKIP b. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    pc_feed = open(os.path.join(WEB, "pc_feed.js"), encoding="utf-8").read()
    t = int(time.time())
    need = {"v": 1, "kind": "le-live", "lite": True, "t": t - 120, "ck": {"need": {"k": "nt_auto", "t": "NinjaTrader 'Connect on startup' is OFF: tick it once."}}}
    runs = [("need-390", 390, 844, need, ""), ("ok-390", 390, 844, {"v": 1, "kind": "le-live", "t": t - 60}, "#pb-stop"),
            ("old-390", 390, 844, {"v": 1, "kind": "le-live", "t": t - 5 * 3600}, ""), ("none-390", 390, 844, None, ""), ("need-1440", 1440, 900, need, "")]
    rd = """() => { const q = (s) => [...document.querySelectorAll(s)];
      const small = q('a,button,summary').filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).map((e) => e.textContent.trim().slice(0, 30));
      return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor,
        s: document.getElementById('now').dataset.s, say: document.getElementById('nowSay').textContent, meta: document.getElementById('nowMeta').textContent,
        open: q('details.pb[open]').map((d) => d.id), n: q('details.pb').length, small }; }"""
    out = {}
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            for name, w, h, lite, hash_ in runs:
                ctx = br.new_context(viewport={"width": w, "height": h})
                pg = ctx.new_page()
                errs, sends = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("request", lambda r, sends=sends: sends.append(r.method + " " + r.url) if (r.method != "GET" or not (r.url.startswith(base) or "ntfy.sh" in r.url)) else None)
                pg.add_init_script("window.__LITE__ = " + json.dumps(lite) + ";")
                pg.route("**/pc_feed.js", lambda route: route.fulfill(content_type="text/javascript",
                         body=pc_feed + "\n;window.PC_FEED.fetchLatest=function(){return Promise.resolve(window.__LITE__);};"))
                pg.goto(base + "/nq/playbook.html" + hash_, wait_until="domcontentloaded")
                pg.wait_for_function("document.getElementById('nowSay').textContent.indexOf('Checking') < 0", timeout=20000)
                pg.wait_for_timeout(300)
                o = pg.evaluate(rd)
                if name == "need-390":       # every card opened: still no sideways scroll, every link 44 px
                    pg.evaluate("() => document.querySelectorAll('details.pb').forEach((d) => { d.open = true; })")
                    pg.wait_for_timeout(200)
                    o["all"] = pg.evaluate(rd)
                o["errs"], o["sends"] = errs, sends
                out[name] = o
                ctx.close()
            ctx = br.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "/nq/index.html", wait_until="domcontentloaded")
            pg.wait_for_selector("#playbookDoor", state="attached", timeout=20000)
            out["home"] = pg.evaluate("() => { const b = document.getElementById('playbookDoor'); b.scrollIntoView(); const r = b.getBoundingClientRect(); return { h: r.height, w: r.width }; }")
            ctx.close()
    finally:
        srv.shutdown()
    for k in ("need-390", "ok-390", "old-390", "none-390", "need-1440"):
        v = out[k]
        check(f"b. {k}: 8 cards, no sideways scroll, no page error, GET only, taps >= 44 px, black background",
              v["n"] == 8 and v["side"] <= 0 and not v["errs"] and not v["sends"] and not v["small"] and "rgb(15, 16, 18)" in v["bg"], (v["n"], v["side"], v["errs"], v["sends"], v["small"], v["bg"]))
    a = out["need-390"]["all"]
    check("b. all 8 open at 390: no sideways scroll, every tap >= 44 px", len(a["open"]) == 8 and a["side"] <= 0 and not a["small"], (a["side"], a["small"]))
    n = out["need-390"]
    check("b. fresh post + ck.need -> gold 'Today the PC asks for one thing: ...' + 'PC reported 2 min ago'",
          n["s"] == "need" and n["say"].startswith("Today the PC asks for one thing: NinjaTrader 'Connect on startup' is OFF") and n["meta"] == "PC reported 2 min ago.", (n["s"], n["say"], n["meta"]))
    o = out["ok-390"]
    check("b. fresh post, nothing asked -> 'Nothing needs you right now'; #pb-stop opens from the address", o["s"] == "ok" and o["say"].startswith("Nothing needs you") and o["open"] == ["pb-stop"], (o["s"], o["say"], o["open"]))
    check("b. a 5-hour-old post -> 'quiet' (cards 4 and 8)", out["old-390"]["s"] == "old" and "cards 4 and 8" in out["old-390"]["say"] and out["old-390"]["meta"] == "PC reported 5 h ago.", out["old-390"])
    check("b. no post -> 'No report from the PC yet.'", out["none-390"]["s"] == "grey" and out["none-390"]["say"] == "No report from the PC yet.", out["none-390"])
    check("b. NQ home: the 'What to do when...' button is >= 44 px tall", out["home"]["h"] >= 44 and out["home"]["w"] > 0, out["home"])


def main():
    static()
    browser()
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
