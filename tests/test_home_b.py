"""HOME, VERSION B: WORLDS (renaissance/home-b.html/css/js; home wave 2026-12-25, docs/HOME_WAVE_1225.md).

    python -X utf8 -m tests.test_home_b        (~30 s; node + a local copy of the site, no network)

a. pure (node, the NOW block of home-b.js): Today's line keeps wallet.js's priorities; every world has one number or one sentence and one
   action that opens a real page; no wall of zeros; nothing tells him to arm, start or type a phrase; old numbers carry their day.
b. browser 402 x 874: eight worlds in order; the phone's own scroll-snap (no touch handler); one video at most, only in the world on
   screen, none with Reduce Motion; the address follows the world and Back returns to it, its sheet where it was; every rooms.js page is
   in its world and in Everything; Find anything; taps 44 px; no sideways scroll; light and dark; 0 page errors.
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
STILL = ("data", "planner", "agency")
IDS = ["today", "trading", "data", "jarvis", "planner", "money", "agency", "personal"]

HARNESS = r"""
const T = await import(process.argv[2]);
const now = Date.UTC(2026, 11, 25, 15) / 1000, dec = { n: 2, top: [{ id: 'x', q: 'Skip it?' }] };
const atlas = { name: 'ATLAS funded', profit: 429, goal: 1350, toGo: 921, asOf: 'Dec 23' }, lit = { name: 'Zlarior 50K', toGo: 1762, room: 1158.9, asOf: 'Dec 23' };
const M = (o) => ({ now, pc: { state: 'flat' }, ops: { armed: {} }, atlas, lit, k7: null, trades: [], events: [], money: { drafts: { n: 0, total: 0 } }, decisions: { n: 0, top: [] }, today: { v: 0 }, ...o });
const news = [{ kind: 'news', title: 'FOMC minutes (Dec)', dayWord: 'Today', dayLc: 'today', at: '8:30 AM' }], k = (hard) => ({ hard, n: 5, due: 3, on: true });
const ag = (w, c) => ({ ok: true, pipeline: { waiting: w }, money: { clients: c, mrr: c * 200 } }), ms = now * 1000;
const C = (o) => ({ m: M(), tasks: [], ag: ag(30, 0), mkt: { last: 28074.75, day: 'Wed, Dec 23', chg: 191.75, vix: 14.82, vixWord: 'calm' }, personal: null, bot: 'Zlarior', botBy: 'before 3:15 PM ET', slow: false, now: ms, ...o });
const cases = {
  usual: C(), nothing: C({ m: null, ag: null, mkt: null }), noagency: C({ ag: { ok: false } }), slow: C({ m: null, ag: null, mkt: null, slow: true }), tasks: C({ tasks: [{ text: 'Call the bank' }, { text: 'b' }] }),
  paused: C({ m: M({ ops: { armed: { paused: 'Tue Jan 5' } }, k7: k('2026-12-28'), decisions: dec }) }), trade: C({ m: M({ pc: { state: 'trade' }, trades: [{ open: true, who: 'ATLAS', side: 'long' }], today: { v: 212 } }) }),
  lastday: C({ m: M({ k7: k('2026-12-25') }) }), eve: C({ m: M({ k7: k('2026-12-26') }) }), keep: C({ m: M({ events: [{ kind: 'own', title: '7-day keep-alive: 5 accounts trade 1 micro if still quiet', date: '2026-12-28', dayWord: 'Mon 28', at: '3:33 PM' }] }) }),
  down: C({ m: M({ pc: { state: 'down', label: 'Bot down on the PC', sub: 'last heard 9 min ago' } }) }), payout: C({ m: M({ atlas: { ...atlas, profit: 1400, toGo: 0 }, today: { v: -96 } }), ag: ag(0, 2) }),
  news: C({ m: M({ events: news, money: { drafts: { n: 2, total: 80 } } }) }), work: C({ personal: { any: true, shifts: [{ s: ms + 72e5, e: ms + 36e6 }], bills7: 2, sum7: 140 } }), clear: C({ personal: { any: true, shifts: [] } }), bills: C({ personal: { any: true, bills7: 1, sum7: 90, late: 1 } }),
};
const out = {}; for (const c in cases) { out[c] = {}; for (const id of T.IDS_) out[c][id] = T.faceOf(id, cases[c]); }
console.log(JSON.stringify(out));
"""


def pure():
    exe = shutil.which("node")
    if not exe:
        return check("a. node is here", False)
    src = AK.read(os.path.join(REN, "home-b.js"))
    block = src.split("/*NOW:", 1)[1].split("*/", 1)[1].split("/*END NOW*/", 1)[0]
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "now.mjs"), "w", encoding="utf-8") as f:
            f.write("const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);\n" + block + f"\nexport const IDS_ = {json.dumps(IDS)};\nexport {{ faceOf }};\n")
        with open(os.path.join(tmp, "h.mjs"), "w", encoding="utf-8") as f:
            f.write(HARNESS)
        r = subprocess.run([exe, os.path.join(tmp, "h.mjs"), "file://" + os.path.join(tmp, "now.mjs")], capture_output=True, text=True, timeout=60)
    if r.returncode:
        return check("a. node runs the NOW block of home-b.js", False, r.stderr[-600:])
    o = json.loads(r.stdout)
    t = lambda c, i: o[c][i].get("n") or o[c][i].get("line")  # noqa: E731
    faces = [(c, i, f) for c, w in o.items() for i, f in w.items()]
    check("a. Today's line: the trade, the PC down (red), the payout, the 7-day rule, the task, the news, calm",
          t("trade", "today") == "ATLAS is long now" and o["down"]["today"]["due"] == "bad" and "first payout" in t("payout", "today") and t("eve", "today") == "3 accounts need a trade by Sat Dec 26" and t("lastday", "today") == "3 accounts need a trade today"
          and t("tasks", "today") == "Call the bank" and t("news", "today") == "2 expenses to confirm" and t("usual", "today") == "Nothing needs you right now", {c: t(c, "today") for c in o})
    p3, pt = o["paused"]["today"], o["paused"]["trading"]
    check("a. a 7-day deadline days away: Trading counts the days, Today is his day with the deadline as its button", pt["n"] == "3 days" and "aused" not in pt["k"] and pt["s"] == "3 accounts need a trade by Mon Dec 28. Needs the bot on before 3:15 PM ET."
          and p3["line"] == "Nothing planned today" and p3["act"]["t"] == "3 accounts need a trade by Mon Dec 28" and p3["act"]["s"] == "Needs the bot on before 3:15 PM ET." and p3["open"] == "planner.html#daily", (p3, pt))
    dots = {c: sorted(i for i in IDS if o[c][i]["due"]) for c in o}
    check("a. a dot only for what is due today (or a PC that is down)", dots["usual"] == [] and dots["paused"] == [] and dots["lastday"] == ["trading"] and dots["tasks"] == ["planner"] and "trading" in dots["down"], dots)
    check("a. the keep-alive always says it needs the bot", "Needs the bot on" in o["keep"]["planner"]["s"] and not re.search(r"keep-alive is on|if still quiet|FOMC", json.dumps(o), re.I), o["keep"]["planner"])
    bad = [(c, i) for c, i, f in faces if bool(f.get("n")) == bool(f.get("line")) or not f["act"]["t"] or not f["act"]["href"]]
    check(f"a. every world in {len(o)} situations: ONE number or ONE sentence, and one action", not bad, bad)
    check("a. no zero as the big number", not [(c, i) for c, i, f in faces if re.fullmatch(r"[+\u2212]?\$?0", f.get("n") or "")], None)
    check("a. nothing reads undefined / NaN / null", not [(c, i, f) for c, i, f in faces if re.search(r"undefined|NaN|null", json.dumps({k: v for k, v in f.items() if k != "ring"}))], None)
    check("a. an old account number carries its day; the ring is the share of the first payout made", "Dec 23 report" in o["usual"]["money"]["s"] and "Dec 23 report" in o["usual"]["trading"]["s"] and abs(o["usual"]["money"]["ring"] - 429 / 1350) < 1e-9, o["usual"]["money"])
    said = " ".join(f"{f.get('k')} {f.get('n')} {f.get('line')} {f['s']} {f['act']['t']} {f['act']['s']}" for _, _, f in faces)
    check("a. nothing tells him to arm, start the bot, type a phrase or place an order", not re.search(r"\barm\b|start_bot|start (the|your) bot|phrase|place an order", said, re.I), said[:300])
    miss = sorted({f["act"]["href"] for _, _, f in faces if not os.path.exists(os.path.normpath(os.path.join(REN, re.split(r"[?#]", f["act"]["href"])[0], "index.html" if f["act"]["href"].endswith("/") else "")))})
    check("a. every action opens a real page", not miss, miss)
    css, h = AK.read(os.path.join(REN, "home-b.css")), AK.read(os.path.join(REN, "home-b.html"))
    check("a. static: theme.js before the styles, the slot, the opening film (cover + forge.js), rooms.js, the live model, the bot light, Spider Picks",
          h.index("theme.js") < h.index("hs.css") < h.index("home-b.css") and h.count("data-theme-slot") == 1 and h.index('id="forge"') < h.index("forge.js?v=") and all(x in h for x in ("rooms.js?v=", "ren-live.js?v=d16", "data-botlight", 'id="pfcard"', 'id="wfind"', 'id="wchart"')))
    check("a. swiping is the browser's own: scroll-snap, and the script never steers a finger", "scroll-snap-type: x mandatory" in css and not re.search(r"touch(start|move|end)|pointermove|passive: false", src))
    pics = src.split("const PICS = ", 1)[1].split("\n", 1)[0]
    names = sorted({f"{n}.webp" for n in re.findall(r"'(hs-[a-z-]+)'", pics) if not n.endswith("-loop")} | {f"hs-planner-{h:02d}.webp" for h in range(25)} | {f"{n}.mp4" for n in re.findall(r"'(hs-[a-z-]+)', 1\]", pics)} | {"hs-jarvis-loop.mp4"})
    size = {f: os.path.getsize(p) if os.path.isfile(p := os.path.join(REN, "assets", f)) else 0 for f in names}
    check(f"a. {len(size)} pictures are here: stills under 250 KB, loops under 3.5 MB", len(size) == 37 and all(0 < n < (250e3 if f.endswith("webp") else 3.5e6) for f, n in size.items()), {f: n for f, n in size.items() if not 0 < n < (250e3 if f.endswith("webp") else 3.5e6)} or len(size))


def browser():
    srv, origin = AK.serve(overrides={})
    url = f"{origin}/renaissance/home-b.html"
    at = "window.WORLDS && window.WORLDS.at() === '%s'"
    vids = "[...document.querySelectorAll('.wb-track video')].map((v) => v.closest('.wb-world').dataset.world)"
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=402, h=874)
            p.goto(url, wait_until="load")
            p.wait_for_function("window.WORLDS && window.WORLDS.ready()", timeout=30000)
            got = p.evaluate("[...document.querySelectorAll('.wb-world')].map((w) => w.dataset.world)")
            check("b. eight worlds in the owner's order, Today first", got == IDS and p.evaluate("window.WORLDS.at()") == "today", got)
            p.wait_for_function("[...document.querySelectorAll('.wb-pic img')].every((i) => i.naturalWidth >= 1080)", timeout=15000)
            geo, vid = [], []
            for i in IDS:
                p.click(f'#wbdots button[data-world="{i}"]')
                p.wait_for_function(at % i, timeout=5000)
                p.wait_for_timeout(420)
                vid.append(p.evaluate(vids) == ([] if i in STILL else [i]))
                g = p.evaluate("""(i) => { const w = document.getElementById('world-' + i), r = (s) => w.querySelector(s).getBoundingClientRect(), t = r('.hs-say'), a = r('.hs-next'), u = r('.wb-pull'), d = document.getElementById('wbdots').getBoundingClientRect();
                  return { x: Math.round(w.getBoundingClientRect().left), top: t.top, a: a.height, aIn: a.left >= 0 && a.right <= 402, order: t.bottom <= a.top && a.bottom <= u.top + 1 && u.bottom <= d.top + 1, clip: [...w.querySelectorAll('.wb-low *')].some((n) => n.scrollWidth > n.clientWidth + 1 && getComputedStyle(n).display !== 'inline'), hash: location.hash }; }""", i)
                geo.append((i, g))
            check("b. each dot brings its world exactly on screen, words under the picture, button, pull-up and dots in order, nothing cut", all(g["x"] == 0 and g["top"] > 400 and g["a"] >= 44 and g["aIn"] and g["order"] and not g["clip"] for _, g in geo), geo)
            check("b. one video at a time, only in the world on screen (none where the picture is a still)", all(vid), vid)
            check("b. the address follows the world", [g["hash"] for _, g in geo] == [""] + ["#" + i for i in IDS[1:]], [g["hash"] for _, g in geo])
            want = {r["id"]: [it["href"] for it in r["items"]] for r in rooms()}
            have = p.evaluate("Object.fromEntries([...document.querySelectorAll('.wb-world')].slice(1).map((w) => [w.dataset.world, [...w.querySelectorAll('.wb-pages a')].map((a) => a.getAttribute('href'))]))")
            check("b. every page of an area is in its world", have == want, {k: (len(v), len(have.get(k, []))) for k, v in want.items()})

            # pull up, open a page, Back
            p.click('#wbdots button[data-world="data"]')
            p.wait_for_function(at % "data")
            p.wait_for_timeout(300)
            p.click("#world-data .wb-pull")
            p.wait_for_timeout(900)
            check("b. pulling up shows the sheet and the top line takes its colours", p.evaluate("document.documentElement.classList.contains('wb-up') && document.getElementById('sheet-data').getBoundingClientRect().top < 80"))
            p.evaluate("document.querySelector('#world-data .wb-scroll').scrollTop += 220")
            y0 = p.evaluate("document.querySelector('#world-data .wb-scroll').scrollTop")
            p.evaluate("document.querySelector('#world-data .wb-pages a[href=\"../nq/orderflow.html\"]').click()")
            p.wait_for_url(re.compile("orderflow"))
            p.go_back(wait_until="load")
            p.wait_for_function(at % "data", timeout=15000)
            p.wait_for_timeout(500)
            y1 = p.evaluate("document.querySelector('#world-data .wb-scroll').scrollTop")
            check("b. Back = the same world, its sheet where it was", y0 > 300 and abs(y1 - y0) < 6, (y0, y1))
            p.goto(url + "#money", wait_until="load")
            p.wait_for_function(at % "money", timeout=15000)
            check("b. home-b.html#money opens on Money", p.evaluate("Math.round(document.getElementById('world-money').getBoundingClientRect().left)") == 0 and p.inner_text("#wname") == "Money")

            # Everything, Find anything, taps, themes
            p.click('#wbdots button[data-world="today"]')
            p.wait_for_function(at % "today")
            p.evaluate("document.getElementById('wallb').open = true")
            p.wait_for_function("document.querySelectorAll('#wall a').length > 0")
            allp = p.evaluate("[...document.querySelectorAll('#wall a')].map((a) => a.getAttribute('href'))")
            check(f"b. Everything lists all {sum(len(v) for v in want.values())} pages; Classic view stays", allp == [h for v in want.values() for h in v] and p.locator('a[href="today.html"]').count() > 0, len(allp))
            p.click("#wsearch")
            p.fill("#wfind", "payout")
            check("b. Find anything finds Payouts first; Escape closes it", p.locator("#wres a").first.get_attribute("href") == "../nq/payouts.html")
            p.keyboard.press("Escape")
            small = p.evaluate("[...document.querySelectorAll('.wb-main a, .wb-main button, .wb-main summary')].map((n) => [n.className || n.id, n.getBoundingClientRect()]).filter(([, r]) => r.width && r.height && (r.width < 43.5 || r.height < 43.5)).map(([c, r]) => [c, r.width, r.height])")
            check("b. every tap is 44 px or more", p.evaluate("document.getElementById('wbfind').hidden") and not small, small[:5])
            tiny = p.evaluate("[...document.querySelectorAll('.wb-main *')].filter((n) => n.offsetParent && [...n.childNodes].some((c) => c.nodeType === 3 && c.data.trim()) && parseFloat(getComputedStyle(n).fontSize) < 13).map((n) => n.textContent.slice(0, 40))")
            check("b. no text under 13 px, the page itself never scrolls", not tiny and p.evaluate("document.scrollingElement.scrollWidth <= 402 && document.scrollingElement.scrollHeight <= 874"), tiny[:5])
            p.click("#thm-btn")
            p.wait_for_timeout(500)
            check("b. light: the sheet is white, the picture stays", p.evaluate("document.documentElement.dataset.scheme === 'light' && getComputedStyle(document.getElementById('sheet-today')).backgroundColor === 'rgb(255, 255, 255)'"))
            bad = [e for e in errs if "Failed to load" not in e and "ViewTransition" not in e]
            check("b. 0 page errors", not bad, bad[:3])
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, w=402, h=874, reduced=True)
            p.goto(url, wait_until="load")
            p.wait_for_function("window.WORLDS && window.WORLDS.ready()", timeout=30000)
            p.wait_for_timeout(500)
            check("b. Reduce Motion: pictures only, no video", p.evaluate("document.querySelectorAll('.wb-track video').length") == 0)
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    pure()
    browser()
    AK.finish()
