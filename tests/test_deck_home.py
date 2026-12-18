"""THE DECK: the Olympus Home (renaissance/home.html + deck.css + deck.js; owner 2026-12-17 picked the "Deck" card stack in the
"Neon purple" colorway, prototype research/design/1217/_src/d5.src.html). The classic Home moved to renaissance/today.html.

    python -X utf8 -m tests.test_deck_home        (~1 min; a local copy of the site, the PC's report from a fixture, no network)
    DECK_SHOTS=<dir> ...                           also saves 390x844 screenshots (the deck + an open card, dark + light)

a. static: theme.js in <head> before the CSS + one [data-theme-slot]; one bot light + botlight.js; the phone meter; ren-live.js?v=d7;
   deck.css / deck.js ?v=1; no colour engine in the page (#cw= / postMessage / cw.js); no prototype numbers; the light twin; the
   reduced-motion block; sans only; today.html kept (its Home tab still points at home.html).
b. browser 390x844, the PC's report from a fixture: 0 errors; 5 cards whose edges show the fixture's live numbers (+$125 today, ATLAS
   $818 to go, 7 drafts, 3 priorities + 1 planner task); no "simulated" / prototype total; every link goes to a real file; the light /
   dark button flips html[data-scheme] and the page; no sideways scroll; a card opens under the bot light, flips (keys, the waiting
   card, a swipe) and goes back; reduced motion = no slides; smart start: bot down -> Trading with the chip, off -> the whole deck,
   the switch in the JARVIS card is kept; the hour rules.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
REN = os.path.join(WEB, "renaissance")
check = AK.check
NOW = int(time.time()) - 30
PROTO = ("2,745", "26,731", "Maple Falls", "Hollow Creek")


def rd(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def et_day(off=0):
    try:
        from zoneinfo import ZoneInfo
        d = dt.datetime.now(ZoneInfo("America/New_York"))
    except Exception:   # no tz data: UTC-5 is close enough for a fixture date
        d = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)
    return (d + dt.timedelta(days=off)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ static
def static():
    h, css, js = rd("home.html"), rd("deck.css"), rd("deck.js")
    head = h[:h.find("</head>")]
    th, css1 = head.find('<script src="theme.js?v='), head.find('rel="stylesheet"')
    check("a. home.html: theme.js in <head> before any stylesheet, one [data-theme-slot] in the top bar, lang + data-ren-early kept",
          0 < th < css1 and h.count("data-theme-slot") == 1 and re.search(r'<html[^>]*\blang="en"[^>]*\bdata-ren-early', h), (th, css1))
    check("a. home.html: exactly one bot light (min-height:44px) + one botlight.js, the phone meter, ren-live.js?v=d7, deck.css / deck.js ?v=1",
          h.count("<div data-botlight") == 1 and re.search(r'<div data-botlight style="[^"]*min-height:44px', h) and h.count('<script src="botlight.js?v=') == 1
          and '<script src="../olympus/meter.js" async></script>' in h and '<script type="module" src="ren-live.js?v=d7"></script>' in h
          and 'href="deck.css?v=1"' in h and '<script type="module" src="deck.js?v=1"></script>' in h)
    blob = h + css + js
    check("a. no colour engine in the live page (no #cw= / postMessage / loading cw.js / OLYCW), no prototype numbers or names",
          not re.search(r"#cw=|postMessage|OLYCW|simTotal|(src=|import\s*\(|from\s+)['\"][^'\"]*cw\.js", blob) and not [p for p in PROTO if p in blob],
          [p for p in PROTO if p in blob])
    check("a. deck.css: the dark tokens (black page + cards, #F7F2FF ink, #C084FC accent, #A855F7 lines), the LIGHT twin "
          "(html[data-scheme=\"light\"]: white, dark ink), the reduced-motion block, sans only (no serif)",
          "--canvas: #000000; --surface: #000000;" in css and "#C084FC" in css and "#A855F7" in css and 'html[data-scheme="light"] {' in css
          and "--canvas: #FFFFFF; --surface: #FFFFFF;" in css and "@media (prefers-reduced-motion: reduce)" in css
          and not re.search(r"(?<!sans-)serif", css + h.replace("sans-serif", "")))
    check("a. deck.js: data only from the live model / agency bot file / planner tasks, text escaped, smart start kept on this phone",
          "addEventListener('ren:data'" in js and "agency_bot.json" in js and "'ren.planner.tasks'" in js and "const esc = " in js
          and "SMART_KEY = 'ren.deck.smart'" in js and "localStorage.setItem(SMART_KEY" in js and "innerHTML = BODY[id]()" in js)
    t = rd("today.html")
    check("a. the classic Home lives on as today.html (its Home tab still goes to home.html), and the Deck links to it",
          'href="home.html"' in t and "home2.js" in t and "href=\"today.html\"" in js)


# ------------------------------------------------------------------------------------------------ fixtures
def ndjson(lite):
    return json.dumps({"event": "message", "time": lite["t"], "message": json.dumps(lite)}) + "\n"


def lite(down=False):
    L = {"v": 1, "kind": "le-live", "lite": 1, "t": NOW, "model_state": "Fixture: waiting for a sweep", "day_pnl": 125,
         "pc": {"running": not down},
         "pc_verdict": {"code": "DOWN" if down else "TRADING", "label": "BOT DOWN" if down else "FIXTURE TRADING", "level": "bad" if down else "good", "t": NOW},
         "reporter": {"t": NOW, "server": True, "nt": True, "nc": 1, "market_open": True, "problems": ["bot_down"] if down else []},
         "ar": {"lit": [1, 1], "atlas": [1, 1], "b25k_2": [1, 1]},
         "mf": {"t": NOW, "a": [{"id": "b25k_2", "nm": "Zlarior 25K #2", "eq": [100, 300, 444], "n": 2}]},
         "board": {"v": 1, "kind": "le-board", "t": NOW,
                   "lit": {"balance": 51234, "floor": 49300, "room": 1934, "mll": 2000, "dll": 1000, "today_pnl": 0, "status": "open"},
                   "atlas": {"balance": 25532, "floor": 24765, "room": 767, "mll": 1000, "dll": 600, "today_pnl": 125, "status": "funded"}}}
    return L


MONEY = {"v": 1, "kind": "olympus-money-truth", "built": NOW - 600, "stale_after_h": 36,
         "realized": {"state": "ok", "total": 0, "n": 0, "items": []},
         "spent": {"state": "ok", "total": 91.8, "confirmed_total": 91.8, "items": [{"date": et_day(-50), "what": "Fixture eval", "usd": 91.8, "status": "confirmed"}],
                   "draft_total": 43.0, "drafts": [{"date": et_day(-3), "what": "Fixture draft eval", "usd": 43.0}]},
         "net": {"state": "ok", "usd": -91.8}}
DECISIONS = {"v": 1, "items": [{"id": "fx-d1", "question": "Fixture decision one?", "status": "open"}, {"id": "fx-d2", "question": "Fixture decision two?", "status": "open"}]}
NEWS = {"v": 1, "events": [{"date": et_day(0), "time": "08:30", "title": "CPI (fixture)", "impact": "high"},
                           {"date": et_day(1), "time": "14:00", "title": "FOMC minutes (fixture)", "impact": "high"}]}
AGENCY = {"v": 1, "kind": "agency-bot", "made": dt.datetime.fromtimestamp(NOW - 3600, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
          "area": {"label": "Fixture town area"}, "money": {"collected": 0, "mrr": 0, "clients": 0, "source": "no payments recorded yet"}, "goal_month": 5000,
          "pipeline": {"stages": [{"id": "new", "n": 3}, {"id": "drafted", "n": 7}], "open": 10, "waiting": 7, "if_all_sign": {"setup": 10500, "monthly": 553}},
          "top": [{"id": "fx-1", "name": "Fixture Plumbing Co", "town": "Fixtureville", "trade": "Plumber", "site": "none", "score": 120, "stage": "drafted"}],
          "offers": [{"id": "starter", "name": "Starter site", "setup": 1500, "monthly": 79, "pitch": "A fixture pitch."}],
          "first_dollar": [{"id": "s1", "text": "Fixture step one", "who": "bot", "done": True}, {"id": "s2", "text": "Fixture step two", "who": "you"}]}
TASKS = json.dumps([{"id": "fx-t1", "text": "Fixture task: call the bank", "status": "today"}, {"id": "fx-t2", "text": "Fixture someday task", "status": "someday"}])

BANDS = """() => [...document.querySelectorAll('#stack .card')].map((c) => ({ id: c.dataset.id, sub: c.querySelector('.b-sub').textContent,
  n: (c.querySelector('.b-n') || {}).textContent || '', l: (c.querySelector('.b-l') || {}).textContent || '', ask: !!c.querySelector('.b-ask'),
  dot: (c.querySelector('.band .dot:not([hidden])') || {}).className || '' }))"""
LINKS = "() => [...document.querySelectorAll('#device a[href], #device form[action]')].map((a) => a.href || a.action)"
PILL = """() => { const b = document.querySelector('.bl-pill'); if (!b) return null; const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { h: r.height, top: r.top, bottom: r.bottom, left: r.left, right: r.right, hit: !!e && (e === b || b.contains(e)) }; }"""
OPENCARD = """() => { const s = window.DECK.state(), c = document.getElementById('c-' + s.cur).getBoundingClientRect(), p = document.querySelector('.bl-pill');
  const pr = p ? p.getBoundingClientRect() : null; return { cur: s.cur, mode: s.mode, top: c.top, bottom: c.bottom, pillBottom: pr ? pr.bottom : null }; }"""


def exists(url, origin):
    u = urllib.parse.urlparse(url)
    if not url.startswith(origin):
        return False
    path = urllib.parse.unquote(u.path)
    f = os.path.join(WEB, path.lstrip("/"))
    return os.path.isfile(os.path.join(f, "index.html")) if path.endswith("/") else os.path.isfile(f)


def wait_ready(p):
    p.wait_for_function("window.DECK && window.DECK.ready() && window.DECK.agency()", timeout=30000, polling=200)
    p.wait_for_timeout(500)


def settle(p, ms=600):
    p.wait_for_function("!window.DECK.state().busy", timeout=5000, polling=50)
    p.wait_for_timeout(ms)


# ------------------------------------------------------------------------------------------------ browser
def browser():
    from playwright.sync_api import sync_playwright  # noqa: F401
    with open(os.path.join(WEB, "status_feed.json"), encoding="utf-8") as f:
        topic = json.load(f)["topic"] + "/json"
    over = {"/home.json": json.dumps({"v": 1}), "/money/truth.json": json.dumps(MONEY), "/business/decisions.json": json.dumps(DECISIONS),
            "/nq/news_week.json": json.dumps(NEWS), "/renaissance/agency_bot.json": json.dumps(AGENCY)}
    srv, origin = AK.serve(overrides=over)
    shots = os.environ.get("DECK_SHOTS")
    if shots:
        os.makedirs(shots, exist_ok=True)
    url = f"{origin}/renaissance/home.html"
    fonts = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")

    def visit(br, smart="0", down=False, reduced=False, q="", storage=None):
        st = {"ren.planner.tasks": TASKS}
        if smart is not None:
            st["ren.deck.smart"] = smart
        st.update(storage or {})
        ctx, p, errs, seen, off = AK.page(br, origin, reduced=reduced, storage=st, mock={topic: ndjson(lite(down))})
        p.goto(url + q, wait_until="load")
        wait_ready(p)
        return ctx, p, errs, off

    try:
        with AK.browser() as br:
            # ---- the deck, smart start off
            ctx, p, errs, off = visit(br)
            settle(p)
            pe = [x for x in errs if "Failed to load" not in x]
            offs = [u for u in off if not u.startswith(fonts) and not AK.is_status_feed(u)]
            check("b. 390x844: 0 page errors, only local requests (+ Google Fonts + the PC's status feed), the fixture report used",
                  not pe and not offs and p.mocked, (pe[:3], offs[:3], bool(p.mocked)))
            B = {b["id"]: b for b in p.evaluate(BANDS)}
            check("b. 5 cards in order: trading, money, agency, planner, jarvis", list(B) == ["trading", "money", "agency", "planner", "jarvis"], list(B))
            check("b. Trading edge = today's $ from the PC (+$125) and the ops line (3 armed · flat)",
                  B["trading"]["n"] == "+$125" and B["trading"]["l"] == "today" and B["trading"]["sub"] == "3 armed \u00b7 flat", B["trading"])
            check("b. Money edge = ATLAS $818 to its first payout ($1,350 - $532 profit, MFFU counts from $0)",
                  B["money"]["n"] == "$818" and B["money"]["l"] == "to go" and "ATLAS first payout" in B["money"]["sub"], B["money"])
            check("b. Agency edge = the agency bot's 7 drafts to OK, pre-launch line", B["agency"]["n"] == "7" and B["agency"]["l"] == "drafts to OK"
                  and "Pre-launch" in B["agency"]["sub"], B["agency"])
            check("b. Planner edge = 3 priorities (1 draft expense + 2 decisions) + 1 planner task today = 4, next event CPI today",
                  B["planner"]["n"] == "4" and B["planner"]["sub"].startswith("Next: CPI today"), B["planner"])
            check("b. JARVIS edge = Ask", B["jarvis"]["ask"], B["jarvis"])
            body = p.evaluate("() => document.body.innerText")
            check("b. no 'simulated' placeholder total, no prototype number, no hidden bot, no account id, no paper total",
                  "simulated" not in body.lower() and not [x for x in PROTO if x in body] and "BLITZ" not in body and not re.search(r"acct[a-z_]*\d|b25k_2|mffu50k", body),
                  [x for x in PROTO if x in body])
            ins = p.evaluate("""() => ['trading','money','agency','planner'].map((id) => document.querySelector('#cb-' + id).innerText)""")
            check("b. card insides from the fixture: Zlarior 50K + ATLAS + Zlarior 25K #2 with room, paid / costs / net from the money file "
                  "(labels 'From your money file', 'entered by you', 'MFFU sim'), the fixture lead, this week's CPI + 'Needs you'",
                  all(x in ins[0] for x in ("Zlarior 50K", "ATLAS funded", "Zlarior 25K #2", "$1,934 drawdown room", "$818 to first payout"))
                  and all(x in ins[1] for x in ("$532 of $1,350", "Paid to you", "\u2212$91.80", "From your money file", "entered by you", "MFFU sim"))
                  and "Fixture Plumbing Co" in ins[2] and all(x in ins[3] for x in ("Needs you", "Fixture task: call the bank", "Fixture decision one?", "CPI (fixture)", "Today view"))
                  and "Fixture someday task" not in ins[3], [s[:160] for s in ins])
            prim = p.evaluate("() => [...document.querySelectorAll('.cbody')].map((b) => { const a = b.firstElementChild; return a && a.matches('a.primary') ? a.getAttribute('href') : null; })")
            check("b. every card's inside starts with one primary 'Open X' link (trading, money, agency, planner, ../jarvis/)",
                  prim == ["trading.html", "money.html", "agency.html", "planner.html", "../jarvis/"], prim)
            links = p.evaluate(LINKS)
            bad = sorted({u for u in links if not exists(u, origin)})
            check(f"b. every link and form on the Deck goes to a real file ({len(links)} links)", links and not bad, bad[:6])
            check("b. today.html (the classic Home) is linked from the Planner card", any(u.split("#")[0].endswith("/renaissance/today.html") for u in links))
            taps = AK.taps(p)
            check("b. every tap target >= 44 px, no sideways scroll at Home", not taps and AK.no_sideways(p), taps[:6])
            pill = p.evaluate(PILL)
            check("b. the bot light pill under the top bar: >= 44 px, fully on screen, hittable at Home (not under a card)",
                  pill and pill["h"] >= 43.5 and pill["top"] >= 0 and pill["left"] >= 0 and pill["right"] <= 390 and pill["hit"], pill)
            bg0 = p.evaluate("() => [document.documentElement.dataset.scheme, getComputedStyle(document.body).backgroundColor]")
            if shots:
                p.screenshot(path=os.path.join(shots, "deck_dark.png"))
            p.click("#thm-btn")
            p.wait_for_timeout(300)
            bg1 = p.evaluate("() => [document.documentElement.dataset.scheme, getComputedStyle(document.body).backgroundColor, localStorage.getItem('ren.theme')]")
            check("b. the light / dark button flips html[data-scheme] (dark -> light) and the page (black -> white), and is kept",
                  bg0 == ["dark", "rgb(0, 0, 0)"] and bg1[:2] == ["light", "rgb(255, 255, 255)"] and bg1[2] == "light", (bg0, bg1))
            pill = p.evaluate(PILL)
            check("b. light mode: the pill still hittable, no sideways scroll", pill and pill["hit"] and AK.no_sideways(p), pill)
            if shots:
                p.screenshot(path=os.path.join(shots, "deck_light.png"))
            # ---- open a card
            p.click("#c-money .band-hit", position={"x": 120, "y": 30})
            settle(p)
            o = p.evaluate(OPENCARD)
            pill = p.evaluate(PILL)
            check("b. tap the Money card: it rises full screen under the top bar + the bot light (never covering it), the pill still hittable",
                  o["mode"] == "open" and o["cur"] == "money" and o["pillBottom"] is not None and o["top"] >= o["pillBottom"] and o["bottom"] <= 844 and pill["hit"], (o, pill))
            check("b. an open card: no sideways scroll, every tap target >= 44 px", AK.no_sideways(p) and not AK.taps(p), AK.taps(p)[:6])
            if shots:
                p.screenshot(path=os.path.join(shots, "open_light.png"))
            p.click("#thm-btn")
            p.wait_for_timeout(300)
            if shots:
                p.screenshot(path=os.path.join(shots, "open_dark.png"))
            p.keyboard.press("ArrowRight")
            settle(p, 200)
            k1 = p.evaluate("window.DECK.state().cur")
            p.click("#deckhit")
            settle(p, 200)
            k2 = p.evaluate("window.DECK.state().cur")
            p.keyboard.press("ArrowLeft")
            settle(p, 200)
            k3 = p.evaluate("window.DECK.state().cur")
            check("b. flip: ArrowRight -> Agency, a tap on the waiting card -> Planner, ArrowLeft -> back to Agency", (k1, k2, k3) == ("agency", "planner", "agency"), (k1, k2, k3))
            p.mouse.move(330, 470)
            p.mouse.down()
            for i in range(1, 11):
                p.mouse.move(330 - i * 26, 472)
                p.wait_for_timeout(16)
            p.mouse.up()
            settle(p, 200)
            sw = p.evaluate("[window.DECK.state().cur, location.pathname]")
            check("b. a swipe to the left flips to the next card (Planner), no link opened by the drag", sw == ["planner", "/renaissance/home.html"], sw)
            p.click("#homebtn")
            settle(p)
            st = p.evaluate("window.DECK.state()")
            check("b. the emblem goes back to the whole deck", st["mode"] == "home", st)
            # ---- the smart switch in the JARVIS card
            p.evaluate("window.DECK.go('jarvis')")
            settle(p)
            p.click("#cb-jarvis [data-switch=smart]")
            p.wait_for_timeout(200)
            kept = p.evaluate("[localStorage.getItem('ren.deck.smart'), document.querySelector('#cb-jarvis [data-switch=smart]').getAttribute('aria-checked')]")
            check("b. the smart start switch in the JARVIS card turns it on and is kept on this phone (ren.deck.smart)", kept == ["1", "true"], kept)
            pick = p.evaluate("""() => [[2, 3, 0], [2, 7, 0], [3, 10, 0], [4, 17, 0], [2, 22, 0], [6, 12, 0], [0, 19, 0], [0, 21, 0], [5, 18, 0]]
                                 .map(([dow, h, m]) => window.DECK.pick({ dow, h, m }))""")
            check("b. smart start hour rules (New York time, no alert): Tue 3 AM London, 7 AM morning, Wed 10 AM session, Thu 5 PM close, "
                  "Tue 10 PM evening, Sat + Sun 7 PM weekend, Sun 9 PM evening, Fri 6 PM weekend",
                  pick == ["london", "morning", "session", "close", "evening", "weekend", "weekend", "evening", "weekend"], pick)
            p.click("#homebtn")
            settle(p, 200)
            p.click("#hss")
            p.wait_for_timeout(500)
            sh = p.evaluate("() => ({ open: !document.getElementById('sheet').hidden, rules: document.querySelectorAll('#rules li').length, picked: document.querySelectorAll('#rules li.now').length })")
            p.keyboard.press("Escape")
            p.wait_for_timeout(500)
            check("b. 'Smart start' opens the rules sheet (9 rules, one picked), Escape closes it",
                  sh == {"open": True, "rules": 9, "picked": 1} and p.evaluate("document.getElementById('sheet').hidden"), sh)
            pe = [x for x in errs if "Failed to load" not in x]
            check("b. still 0 page errors after the taps, flips, swipe and sheet", not pe, pe[:3])
            ctx.close()

            # ---- smart start: the bot is down -> Trading, with the chip
            ctx, p, errs, off = visit(br, smart=None, down=True)
            p.wait_for_function("window.DECK.state().mode === 'open' && !window.DECK.state().busy", timeout=8000, polling=100)
            p.wait_for_timeout(400)
            st = p.evaluate("window.DECK.state()")
            ban = p.evaluate("() => { const b = document.querySelector('#cb-trading .ban.critical'); return b ? b.innerText : ''; }")
            dot = p.evaluate("() => (document.querySelector('#c-trading .band .dot:not([hidden])') || {}).className || ''")
            check("b. smart start (default on) + a PC that says DOWN: Home opens on Trading, chip 'Bot needs you', a red banner first inside, red dot on its edge",
                  st["cur"] == "trading" and st["scene"] == "botdown" and st["chip"] == "Bot needs you" and "Bot down on the PC" in ban and "critical" in dot,
                  (st, ban[:120], dot))
            pill = p.evaluate(PILL)
            check("b. the bot light still on screen and hittable over the dealt card", pill and pill["hit"], pill)
            check("b. bot down: 0 page errors", not [x for x in errs if "Failed to load" not in x], errs[:3])
            ctx.close()

            # ---- smart start off -> the whole deck
            ctx, p, errs, off = visit(br, smart="0", down=True)
            p.wait_for_timeout(2500)
            st = p.evaluate("window.DECK.state()")
            check("b. smart start off: Home stays on the whole deck even with an alert (the alert shows at the top instead)",
                  st["mode"] == "home" and p.evaluate("!!document.querySelector('#halerts .al.critical')"), st)
            ctx.close()

            # ---- ?card= opens a card at once
            ctx, p, errs, off = visit(br, smart="0", q="?card=planner")
            st = p.evaluate("window.DECK.state()")
            check("b. home.html?card=planner opens the Planner card at once", st["mode"] == "open" and st["cur"] == "planner", st)
            ctx.close()

            # ---- reduced motion
            ctx, p, errs, off = visit(br, reduced=True)
            p.click("#c-trading .band-hit", position={"x": 120, "y": 30})
            r = p.evaluate("""() => { const c = document.getElementById('c-trading'), cs = getComputedStyle(c);
              return { mode: window.DECK.state().mode, cur: window.DECK.state().cur, tr: c.style.transition, dur: cs.transitionDuration }; }""")
            p.keyboard.press("ArrowRight")
            r2 = p.evaluate("() => [window.DECK.state().cur, document.getElementById('c-money').style.transition, getComputedStyle(document.getElementById('c-money')).transitionDuration]")
            check("b. reduced motion: a card opens and flips at once with no slide (transition none, 0s)",
                  r["mode"] == "open" and r["cur"] == "trading" and r["tr"] == "none" and r["dur"] == "0s" and r2[0] == "money" and r2[1] == "none" and r2[2] == "0s", (r, r2))
            check("b. reduced motion: 0 page errors, no sideways scroll", not [x for x in errs if "Failed to load" not in x] and AK.no_sideways(p), errs[:3])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    AK.finish()
