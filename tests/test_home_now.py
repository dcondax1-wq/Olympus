"""HOME'S TOP LINE + PLACE (renaissance/wallet.js + wallet.css; t-home 2026-12-25).

    python -X utf8 -m tests.test_home_now        (~20 s; node + a local copy of the site, no network)

a. nowLine (node): one line by priority: open trade > bot down (red) > payout ready > 7-day rule within 4 days > today's task > decision >
   draft expense > today's news > calm. A planned PC-off day is calm, never red. No line tells him to arm, start or type a phrase.
b. browser 402x874: the line is there and links to a real page; the card it is about is the lit one; no empty scroll under the stack;
   a press marks the card at once; Everything lists every rooms.js page; open card -> page -> Back = the same card open at the same scroll;
   the Everything list and a search survive Back too; 0 page errors.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tests.test_rooms_map import rooms  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
check = AK.check

HARNESS = r"""
const T = await import(process.argv[2]);
const now = Date.UTC(2026, 11, 25, 15) / 1000;
const M = (o) => ({ now, pc: { state: 'flat' }, ops: { armed: {} }, atlas: { toGo: 921 }, k7: null, trades: [], events: [], money: { drafts: { n: 0, total: 0 } }, decisions: { n: 0, top: [] }, ...o });
const news = [{ kind: 'news', title: 'CPI (Nov)', dayWord: 'Today', dayLc: 'today', at: '8:30 AM' }], dec = { n: 2, top: [{ id: 'x', q: 'Skip it?' }] }, dr = { drafts: { n: 1, total: 43 } };
const k = (hard, on) => ({ hard, n: 5, due: 3, on });
const out = {
  none: T.nowLine(null, []),
  trade: T.nowLine(M({ pc: { state: 'trade' }, trades: [{ open: true, bot: '', who: 'ATLAS', side: 'long' }], atlas: { toGo: 0 }, decisions: dec }), [{ text: 'Call' }]),
  down: T.nowLine(M({ pc: { state: 'down', code: 'DOWN', label: 'Bot down on the PC', sub: 'last heard 9 min ago' }, decisions: dec }), []),
  planned: T.nowLine(M({ pc: { state: 'down', planned: true, label: 'PC off (your choice)' } }), []),
  payout: T.nowLine(M({ atlas: { toGo: 0 }, k7: k('2026-12-28', true) }), []),
  k7: T.nowLine(M({ k7: k('2026-12-28', true), decisions: dec }), [{ text: 'Call' }]),
  k7far: T.nowLine(M({ k7: k('2027-01-04', true) }), []),
  task: T.nowLine(M({ decisions: dec }), [{ text: 'Call the bank' }, { text: 'b' }]),
  dec: T.nowLine(M({ decisions: dec, money: dr }), []), draft: T.nowLine(M({ money: dr, events: news }), []), news: T.nowLine(M({ events: news }), []),
  paused: T.nowLine(M({ ops: { armed: { paused: 'Tue Jan 5' } } }), []),
  tasks: T.todayTasks([{ text: 'a', due: '2026-12-25' }, { text: 'late', due: '2026-12-20' }, { text: 'done', done: true }, { text: 'sd', status: 'someday' }, { text: 'next', due: '2026-12-30' }], '2026-12-25').map((x) => x.text),
};
console.log(JSON.stringify(out));
"""


def pure():
    exe = shutil.which("node")
    if not exe:
        return check("a. node is here", False)
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(REN, "wallet.js"), encoding="utf-8") as f:
            block = f.read().split("/*NOW:", 1)[1].split("*/", 1)[1].split("/*END NOW*/", 1)[0]
        with open(os.path.join(tmp, "now.mjs"), "w", encoding="utf-8") as f:
            f.write("const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);\n" + block + "\nexport { nowLine, todayTasks };\n")
        with open(os.path.join(tmp, "h.mjs"), "w", encoding="utf-8") as f:
            f.write(HARNESS)
        r = subprocess.run([exe, os.path.join(tmp, "h.mjs"), "file://" + os.path.join(tmp, "now.mjs")], capture_output=True, text=True, timeout=60)
    if r.returncode:
        return check("a. node runs the NOW block of wallet.js", False, r.stderr[-600:])
    o = json.loads(r.stdout)
    t = {k: (v or {}).get("t") if isinstance(v, dict) else v for k, v in o.items()}
    check("a. an open trade beats everything", t["trade"] == "ATLAS is long now" and o["trade"]["area"] == "trading", o["trade"])
    check("a. bot down = the PC's own words, red, to PC health", t["down"] == "Bot down on the PC" and o["down"]["tone"] == "bad" and "pchealth" in o["down"]["href"], o["down"])
    check("a. a planned PC-off day is calm", o["planned"]["tone"] == "calm" and t["planned"] == "Nothing needs you right now" and "$921" in o["planned"]["s"], o["planned"])
    check("a. payout ready, then the 7-day rule (only within 4 days)", "first payout" in t["payout"] and t["k7"] == "3 accounts need a trade by Monday, Dec 28" and o["k7far"]["tone"] == "calm", (o["payout"], o["k7"], o["k7far"]))
    check("a. then today's task, a decision, a draft expense, today's news", t["task"] == "Call the bank" and o["dec"]["s"] == "Skip it?" and t["draft"] == "1 expense to confirm" and t["news"] == "CPI today at 8:30 AM", o)
    check("a. nothing waiting during the pause: says until when; no model and no task = no line invented", "Tue Jan 5" in o["paused"]["s"] and o["none"] is None, (o["paused"], o["none"]))
    check("a. tasks: late first; done, someday and later ones left out", o["tasks"] == ["late", "a"], o["tasks"])
    said = " ".join(str(v.get("t")) + " " + str(v.get("s")) for v in o.values() if isinstance(v, dict))
    check("a. no line tells him to arm, start the bot or type a phrase", not re.search(r"\barm\b|START|phrase|place an order", said, re.I), said)
    hrefs = [v["href"].split("#")[0] for v in o.values() if isinstance(v, dict)]
    miss = [h for h in hrefs if not os.path.exists(os.path.normpath(os.path.join(REN, h, "index.html" if h.endswith("/") else "")))]
    check("a. every line opens a real page", not miss, miss)


def browser():
    srv, origin = AK.serve(overrides={})
    url = f"{origin}/renaissance/home.html"
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=402, h=874)
            p.goto(url, wait_until="load")
            p.wait_for_function("window.WALLET && window.WALLET.ready()", timeout=30000)
            p.wait_for_timeout(300)
            L = p.evaluate("""() => { const a = document.getElementById('wnow'), r = a.getBoundingClientRect(); return { t: a.querySelector('.w-nt').textContent, area: a.dataset.area, h: r.height, top: r.top,
              lit: [...document.querySelectorAll('.w-card.is-lit')].map((c) => c.dataset.id), sh: document.documentElement.scrollHeight, foot: document.querySelector('.w-foot').getBoundingClientRect().bottom }; }""")
            check("b. the line is on the first screen, 44 px or more, and only its own card is lit", len(L["t"]) > 5 and L["h"] >= 44 and L["top"] < 200 and L["lit"] == ([L["area"]] if L["area"] else []), L)
            check("b. no empty scroll under the page (it was 400 px)", L["sh"] - L["foot"] < 60, L)
            b = p.locator("#card-data .w-face").bounding_box()
            p.mouse.move(b["x"] + 200, b["y"] + 25)
            p.mouse.down()
            on = p.evaluate("document.querySelector('#card-data .w-face').classList.contains('is-press')")
            p.mouse.up()
            p.wait_for_timeout(500)
            check("b. a press marks the card at once and lets go", on and not p.evaluate("!!document.querySelector('.is-press')") and p.evaluate("window.WALLET.state()") == "data", on)

            # open card -> scroll its list -> a page -> Back
            s0 = p.evaluate("() => { const d = document.getElementById('wd-data'); d.scrollTop = 180; return d.scrollTop; }")
            p.evaluate("document.querySelector('#wd-data .w-plist a[href=\"../nq/orderflow.html\"]').click()")
            p.wait_for_url(re.compile("orderflow"))
            p.go_back(wait_until="load")
            p.wait_for_function("window.WALLET && window.WALLET.state() === 'data'", timeout=15000)
            p.wait_for_timeout(400)
            s1 = p.evaluate("document.getElementById('wd-data').scrollTop")
            check("b. Back from a page = the same card open, its list where it was", s0 > 0 and abs(s1 - s0) < 3, (s0, s1))
            p.click("#wtuck")
            p.wait_for_timeout(450)

            # Everything
            p.click("#wallb")
            p.wait_for_timeout(700)
            want = [it["href"] for r in rooms() for it in r["items"]]
            got = p.evaluate("[...document.querySelectorAll('#wall a')].map((a) => a.getAttribute('href'))")
            check(f"b. Everything lists all {len(want)} pages of rooms.js, by area, taps 44 px or more", got == want and not AK.taps(p), (len(got), AK.taps(p)[:4]))
            p.evaluate("window.scrollTo(0, 1500)")
            y0 = p.evaluate("window.scrollY")
            p.evaluate("document.querySelector('#wall a[href=\"activity.html\"]').click()")
            p.wait_for_url(re.compile("activity"))
            p.go_back(wait_until="load")
            p.wait_for_function("!document.getElementById('wall').hidden", timeout=15000)
            p.wait_for_timeout(400)
            y1 = p.evaluate("window.scrollY")
            check("b. Back = Everything still open at the same place", abs(y1 - y0) < 80, (y0, y1))
            p.evaluate("window.scrollTo(0, 0)")
            p.fill("#wfind", "payout")
            p.click("#wres a")
            p.wait_for_url(re.compile("payouts"))
            p.go_back(wait_until="load")
            p.wait_for_timeout(500)
            check("b. Back = the search as he left it", p.input_value("#wfind") == "payout" and p.locator("#wres a").count() > 0, p.input_value("#wfind"))
            bad = [e for e in errs if "Failed to load" not in e and "ViewTransition opt-in" not in e]   # Chromium only: a page it goes to has no view transition
            check("b. 0 page errors", not bad, bad[:3])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    pure()
    browser()
    AK.finish()
