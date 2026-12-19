"""THE 6 MAIN DASHBOARDS (owner 2026-11-22: "when I open Olympus it goes to More with all the other dashboards. I want 6 main dashboards").

    python -X utf8 -m tests.test_home_six            (--static: no browser)
a. static: both Olympus manifests start at Home (gate/); the Jarvis page's launch guard is the first script in <head>; Home's 6 tiles are plain links
   in the owner's order (NQ Bot, Jarvis, Websites, Data City + Research, Money, Kalshi) to real pages, each with at most 2 short links; More hides the rest
b. browser 390 x 844 as the installed app (navigator.standalone): a fresh launch on the Jarvis page lands on Home; the JARVIS card then opens
   JARVIS (renaissance/more.html, no bounce); a #link or ?stay=1 stays; a normal browser tab never moves; Home opens on the 6 with More closed, an old #more address is dropped,
   More is never remembered after a reload; every tile and link is 44 px, no sideways scroll, no page error
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
W = os.path.join(ROOT, "tools", "web_public")
FAILS: list = []
N = [0]
# day-olyorg 2026-12-07 (owner: "very unorganized, I don't know where anything is"): the 6 dashboards became 8 plain groups, in this order
ORDER = ["nq", "money", "markets", "kalshi", "jarvis", "data", "agency", "else"]


def check(name, ok, info=""):
    N[0] += 1
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  [{str(info)[:400]}]"))
    if not ok:
        FAILS.append(name)


def text(p):
    with open(os.path.join(W, p), encoding="utf-8") as f:
        return f.read()


def static():
    jm, gm = json.loads(text("jarvis/manifest.webmanifest")), json.loads(text("gate/manifest.webmanifest"))
    # the Jarvis manifest keeps start_url ./ (its own folder: tests.test_homescreen / test_jarvis_hub), and an icon already on the phone keeps the address
    # it was saved with anyway: the launch guard below is what sends the installed app to Home
    # day-w1211-dash-entry 2026-12-11: Jarvis's manifest starts at the new Olympus Home (renaissance/home.html), whose own manifest is the app now
    rm = json.loads(text("renaissance/manifest.webmanifest"))
    check("a. the 'Olympus' apps: gate's manifest starts in gate; Jarvis's and the new Olympus's start at renaissance/home.html, scope = the whole site",
          gm["start_url"] == "./" and jm["start_url"] == "../renaissance/home.html" and jm.get("scope") == "../"
          and rm["start_url"] == "home.html" and rm["scope"] == "../" and rm["name"] == "Olympus" and rm["display"] == "standalone", (jm.get("start_url"), gm.get("start_url"), rm))
    j = text("jarvis/index.html")
    head = j.split("</head>")[0]
    g = head.find("olympus.home.v1"), head.find("<script")
    # 12-18 (owner: "get rid of all this old stuff ... I don't want anything with it"): a person never sees the old JARVIS screen: Home every time,
    # ?ask=X -> renaissance/more.html?ask=X; automation keeps the old shell for its suites (the installed-app launch still goes Home once per launch)
    check("a. Jarvis's launch guard: the first script in <head>; never in a frame, not with ?stay=1; a person always goes to the new pages (Home; ?ask= to More); automation: the installed app once per launch (not with a #link), location.replace to ../renaissance/home.html (Home)",
          g[0] > 0 and head.find("<script") == head.rfind("<script", 0, g[0]) and "display-mode: standalone" in head and "window.top !== window" in head
          and "location.hash" in head and "stay=1" in head and "location.replace('../renaissance/home.html')" in head and "if (!navigator.webdriver)" in head
          and "'../renaissance/more.html'" in head)
    h = text("gate/index.html")
    tiles = re.findall(r'<div class="g-arena" data-arena="([a-z]+)"[^>]*><a class="g-amain" data-to="([^"]+)"', h)
    check("a. Home: exactly 8 group cards in order (Trading, Money, Markets & Brain, Kalshi, Jarvis, Cities & Research, Websites, Settings & Help)", [t[0] for t in tiles] == ORDER, tiles)
    want = {"nq": "nq/index.html", "jarvis": "jarvis/index.html", "agency": "agency/index.html", "data": "cities/world/index.html", "money": "business/mffu.html", "kalshi": "kalshi/index.html",
            "markets": "nq/market.html", "else": "settings/index.html"}
    check("a. each tile opens its dashboard (Data City = the world city, Money = My MFFU Accounts) and the page exists",
          all(want[a] == u and os.path.isfile(os.path.join(W, u)) for a, u in tiles), tiles)
    subs = {}
    for m in re.finditer(r'data-arena="([a-z]+)".*?<span class="g-subs">(.*?)</span>', h):
        subs[m.group(1)] = re.findall(r'data-to="([^"#]+)(?:#[^"]*)?"', m.group(2))
    check("a. at most 2 short links per tile, each to a real page (trades + brain, brief + inbox, factory + portal, research + tests, Decide + pipeline, the desk)",
          len(subs) == 8 and all(0 < len(v) <= 2 for v in subs.values()) and all(os.path.isfile(os.path.join(W, u)) for v in subs.values() for u in v)
          and "agency/portal/index.html" in subs["agency"] and "business/pipeline.html" in subs["money"] and "clio/index.html" in subs["data"] and "nq/brain.html" in subs["nq"], subs)
    css, js = text("gate/gate.css"), text("gate/arenas.js")
    check("a. More: one button under the tiles; Right now / Everything else / pins / recent / look hidden until it is tapped; nothing stored about it; an old #more dropped",
          'id="moreBtn"' in h and "html:not(.g-more-open) #elseSec" in css and "html:not(.g-more-open) #now" in css and "g-more-open" in js
          and "localStorage" not in js.split("function more()")[1] and "replaceState" in js.split("function more()")[1])


ARENA_NODE = r"""
global.window = { setTimeout: () => 0, location: { hash: '', pathname: '/', search: '' } };
global.document = { readyState: 'complete', getElementById: () => null, addEventListener() {}, documentElement: { classList: { toggle() {}, contains: () => false } } };
global.fetch = () => Promise.reject(new Error('offline'));
const A = require(%s);
const cards = [{ key: 'lit', kind: 'eval', today: 0, room: 1024.58, armed: true }, { key: 'atlas', kind: 'funded', today: 186, room: 1073.2, toAsk: 1277, armed: true },
               { key: 'b25k_2', kind: 'eval', today: 0, room: 1000, armed: null }];
const pd = { rows: { H2: { accounts: { Z50: { name: 'Zlarior 50K (eval)', first_pay_med: '2027-01-21', first_pay_usd: 1600 }, A25: { name: 'ATLAS 25K (funded)', first_pay_med: '2026-12-23', first_pay_usd: 800 } } } } };
const on = A.lines({ N: { cards, running: true } }, null, null, '2026-11-19', pd), off = A.lines({ N: { cards, running: false } }, null, null, '2026-11-19', null);
const ready = A.lines({ N: { cards: [{ key: 'atlas', kind: 'funded', today: 0, room: 2000, toAsk: 0 }], running: true } }, null, null, '2026-11-19', pd);
// find-site-hometile 2026-12-02: 2+ eval accounts with names: the tightest one is named (the $ is not Zlarior's)
const named = A.lines({ N: { cards: [{ key: 'lit', name: 'Zlarior 50K', kind: 'eval', today: 0, room: 1009 }, { key: 'rapid', name: 'Rapid EOD 25K', kind: 'eval', today: 0, room: 995 },
  { key: 'atlas', name: 'ATLAS 25K', kind: 'funded', today: 0, room: 400, toAsk: 1699 }], running: true } }, null, null, '2026-12-02', null);
const one = A.lines({ N: { cards: [{ key: 'lit', name: 'Zlarior 50K', kind: 'eval', today: 0, room: 1009 }], running: true } }, null, null, '2026-12-02', null);
console.log(JSON.stringify({ named: named.nq.text, one: one.nq.text, on, off, ready, np: A.nextPay(pd), none: A.nextPay({}) }));
"""


def arena_lines():
    """night-seedata 2026-11-23 (owner: "seeing my data is hard"): Home's first screen is the 6 tiles (Right now sits behind More), so the NQ and
    Money tiles' live lines carry the money: today $, the tightest drawdown $, the bot ON/OFF + accounts armed, the payout progress + its likely date"""
    import subprocess
    p = subprocess.run(["node", "-e", ARENA_NODE % json.dumps(os.path.join(W, "gate", "arenas.js"))], capture_output=True, text=True, timeout=60)
    try:
        r = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        check("a. node ran gate/arenas.js lines()", False, (p.stdout[-300:], p.stderr[-300:]))
        return
    check("a. NQ tile: 'Today +$186 · $1,000 drawdown left · bot on, 2 armed' (badge LIVE = armed; unknown accounts not counted)",
          r["on"]["nq"]["text"] == "Today +$186 · $1,000 drawdown left · bot on, 2 armed", r["on"]["nq"])
    check("a. NQ tile with 2+ evals names the tightest one ('$995 drawdown left (Rapid EOD 25K)', a funded account's room not counted); one eval: no name",
          r["named"].startswith("Today $0 · $995 drawdown left (Rapid EOD 25K) · bot on") and r["one"].startswith("Today $0 · $1,009 drawdown left · bot on"), (r["named"], r["one"]))
    check("a. NQ tile with the bot stopped: '... · BOT OFF' in red", r["off"]["nq"]["text"].endswith(" · BOT OFF") and r["off"]["nq"]["cls"] == "down", r["off"]["nq"])
    check("a. Money tile: 'Payout: $823 of $2,100 · ~Dec 23' (the soonest first payout in business/payday.json); no plan = no date; ready = 'ask MFFU', no date",
          r["on"]["money"]["text"] == "Payout: $823 of $2,100 · ~Dec 23 (research)" and r["off"]["money"]["text"] == "Payout: $823 of $2,100" and r["np"] == "Dec 23" and r["none"] == ""
          and r["ready"]["money"]["text"] == "Payout ready: ask MFFU", (r["on"].get("money"), r["off"].get("money"), r["ready"].get("money")))
    g = text("gate/gate.js")
    check("a. gate.js passes each bot card's armed state (badge LIVE) to the tiles", "armed: obj(board[k]).badge ? String(obj(board[k]).badge).toUpperCase() === 'LIVE' : null" in g)


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("SKIP browser: no Python playwright")
        return
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import browser_kit as BK
    from tests import agora_kit as AK
    srv, origin = AK.serve()
    STANDALONE = "Object.defineProperty(navigator, 'standalone', { get: () => true })"     # the installed iPhone app
    TERMINAL = "try { localStorage.setItem('omega.mode', 'terminal'); } catch (e) {}"
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)

            def ctx(app=True):
                c = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
                c.route(re.compile(r"^(?!https?://127\.0\.0\.1)"), lambda r: r.abort())
                if app:
                    c.add_init_script(STANDALONE)
                c.add_init_script(TERMINAL)      # Omega 2026-12-08: Home opens Immersive by default; these checks are about today's home (Terminal)
                return c
            c = ctx()
            p = c.new_page()
            errs = []
            p.on("pageerror", lambda e: errs.append(str(e)[:120]))
            p.goto(f"{origin}/jarvis/", wait_until="load")
            p.wait_for_url(re.compile(r"/renaissance/home\.html"), timeout=15000)   # RENAISSANCE 2026-12-08 / w1211 dash-entry: Home is the app's first screen
            p.wait_for_selector("#pulse, [data-live]")   # night-d-intro 2026-12-10: the opener's RIGHT NOW strip replaced its [data-live] status pill
            check("b. the installed app opened on the Jarvis page (its saved address) lands on the new Olympus Home", "/renaissance/home.html" in p.url, p.url)
            # 12-18: the JARVIS card opens the one JARVIS page (renaissance/more.html); the old JARVIS screen has no way in from the app
            p.click("#card-jarvis .w-face", position={"x": 60, "y": 30})   # 12-19 Home = the Wallet: open the JARVIS card (its top strip),
            p.click("#wd-jarvis a.w-go")                                  # then its 'Open JARVIS' button
            p.wait_for_url(re.compile(r"/renaissance/more\.html"), timeout=15000)
            p.wait_for_timeout(1500)
            check("b. then the JARVIS card opens JARVIS (renaissance/more.html, no bounce back to Home in the same launch)", "/renaissance/more.html" in p.url, p.url)
            c.close()
            c = ctx()
            p = c.new_page()
            p.goto(f"{origin}/jarvis/?stay=1", wait_until="load")
            p.wait_for_timeout(1200)
            stay = "/jarvis/" in p.url
            c.close()
            c = ctx()
            p = c.new_page()
            p.goto(f"{origin}/jarvis/#nq", wait_until="load")
            p.wait_for_timeout(1200)
            check("b. ?stay=1 or a #app link (a notification) stays on Jarvis", stay and "/jarvis/" in p.url, p.url)
            c.close()
            c = ctx(app=False)
            p = c.new_page()
            p.goto(f"{origin}/jarvis/", wait_until="load")
            p.wait_for_timeout(1500)
            check("b. a normal browser tab never moves (only the installed app's launch)", "/jarvis/" in p.url, p.url)
            c.close()
            c = ctx()
            p = c.new_page()
            errs = []
            p.on("pageerror", lambda e: errs.append(str(e)[:120]))
            p.goto(f"{origin}/gate/?mode=terminal#more", wait_until="load")
            p.wait_for_selector(".g-arena")
            p.wait_for_timeout(800)
            r = p.evaluate("""() => ({ url: location.pathname + location.hash, open: document.documentElement.classList.contains('g-more-open'),
              now: getComputedStyle(document.getElementById('now')).display, tiles: [...document.querySelectorAll('.g-arena')].map((t) => [t.dataset.arena, Math.round(t.getBoundingClientRect().bottom)]),
              more: Math.round(document.getElementById('moreBtn').getBoundingClientRect().bottom), wide: document.documentElement.scrollWidth - innerWidth,
              q: Math.round(document.getElementById('q').getBoundingClientRect().top), rnow: Math.round(document.getElementById('rnow').getBoundingClientRect().bottom),
              top6: document.querySelectorAll('#top6 a').length, topY: Math.round(document.getElementById('top6').getBoundingClientRect().top),
              small: [...document.querySelectorAll('.g-arena a, #moreBtn')].map((e) => [e.textContent.trim().slice(0, 14), Math.round(e.getBoundingClientRect().height)]).filter((x) => x[1] < 43.5) })""")
            # day-olyorg 2026-12-07: the first screen = search, the Right now strip, the 6 shortcuts starting; the 8 group cards right below (one scroll)
            check("b. Home opens on search + Right now + Your shortcuts (an old #more address dropped, More closed, the details card hidden), then the 8 groups in order",
                  r["url"] == "/gate/" and not r["open"] and r["now"] == "none" and [t[0] for t in r["tiles"]] == ORDER and r["q"] < 300 and r["rnow"] <= 844 and r["top6"] == 6 and r["topY"] < 844, r)
            check("b. every tile, link and More >= 44 px; no sideways scroll; no page error", not r["small"] and r["wide"] <= 1 and not errs, (r["small"], r["wide"], errs))
            p.click("#moreBtn")
            p.wait_for_timeout(300)
            opened = p.evaluate("getComputedStyle(document.getElementById('elseSec')).display") != "none"
            p.reload(wait_until="load")
            p.wait_for_selector(".g-arena")
            p.wait_for_timeout(500)
            closed = p.evaluate("!document.documentElement.classList.contains('g-more-open') && getComputedStyle(document.getElementById('elseSec')).display === 'none'")
            check("b. More opens the rest; after a reload (a new launch) Home is back on the 6: More is never remembered", opened and closed, (opened, closed))
            c.close()
            br.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    arena_lines()
    if "--static" not in sys.argv:
        browser()
    print(f"\n{N[0] - len(FAILS)}/{N[0]} passed" + ("" if not FAILS else f"; FAILED: {FAILS}"))
    sys.exit(1 if FAILS else 0)
