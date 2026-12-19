"""HOME = FIVE PLAIN CARDS (renaissance/home.html + home5.css + home5.js; owner 2026-12-17 21:45 ET: "give me a home page with like 5
cards I can click on. Everything looks too bubbly, too big, just too confusing for me, unorganized. I have no idea where anything is").
Replaces the Deck card stack (retired 12-18). The classic Home lives on as renaissance/today.html (link at the bottom).

    python -X utf8 -m tests.test_home_cards        (~1 min; a local copy of the site, the PC's report from a fixture, no network)
    HOME_SHOTS=<dir> ...                            also saves 390x844 screenshots (dark + light + bot down)

a. static: theme.js in <head> before the CSS + one [data-theme-slot]; one bot light + botlight.js; the phone meter; ren-live.js?v=d11;
   home5.css / home5.js ?v=1; no Deck left (deck.css gone; deck.js = a stub that sends an old saved Home to this one; neither loaded); plain cards (radius <= 16 px, no blur, no bounce);
   black cards / white in light mode, purple only as lines + accent; reduced motion; sans only; today.html kept and linked.
b. browser 390x844, the PC's report from a fixture: 0 errors; 5 cards in order (Trading, Money, Agency, Planner, JARVIS), each one
   link to its tab; the fixture's live numbers (+$125 today, ATLAS $818 to go + 1 expense to OK, 7 drafts, 4 need you); a dot only with
   its reason on the card; all five fit one screen with no scrolling; readable sizes (name >= 16 px, lines >= 13 px), nothing cut off;
   every tap target >= 44 px; no sideways scroll; a tap opens the tab; the light / dark button flips the page and is kept; bot down =
   a red dot + the PC's words on Trading; no hidden bot / account id / sample number; reduced motion = 0 errors.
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
IDS = ["trading", "money", "agency", "planner", "jarvis"]
HREFS = ["trading.html", "money.html", "agency.html", "planner.html", "more.html"]   # 12-18: JARVIS = the one JARVIS page, never the old screen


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
    h, css, js = rd("home.html"), rd("home5.css"), rd("home5.js")
    head = h[:h.find("</head>")]
    th, css1 = head.find('<script src="theme.js?v='), head.find('rel="stylesheet"')
    check("a. home.html: theme.js in <head> before any stylesheet, one [data-theme-slot] in the header, lang + data-ren-early kept",
          0 < th < css1 and h.count("data-theme-slot") == 1 and re.search(r'<html[^>]*\blang="en"[^>]*\bdata-ren-early', h), (th, css1))
    check("a. home.html: one bot light + one botlight.js, the phone meter, ren-live.js?v=d11, home5.css?v= / home5.js ?v=1, the emblem",
          h.count("data-botlight") == 1 and h.count('<script src="botlight.js?v=') == 1 and '<script src="../olympus/meter.js" async></script>' in h
          and '<script type="module" src="ren-live.js?v=d11"></script>' in h and re.search(r'href="home5\.css\?v=\d+"', h)
          and '<script type="module" src="home5.js?v=4"></script>' in h and "data-emblem" in h)
    stub = open(os.path.join(REN, "deck.js"), encoding="utf-8").read() if os.path.exists(os.path.join(REN, "deck.js")) else ""
    check("a. the Deck is gone: deck.css removed, deck.js only the retired stub (an old saved Home goes once to the current one), Home loads neither",
          not os.path.exists(os.path.join(REN, "deck.css")) and len(stub) < 1500 and "RETIRED" in stub and "location.replace('home.html?t='" in stub
          and "getElementById('h5list')" in stub and "ren.deck.gone" in stub
          and not re.search(r'(src|href)="deck\.(js|css)', h))
    radii = [int(x) for x in re.findall(r"border-radius:\s*(\d+)px", css)]
    check("a. plain cards, not bubbly: every corner <= 16 px, no blur / backdrop glass, no bounce or spring easing",
          radii and max(radii) <= 16 and "backdrop-filter" not in css and "blur(" not in css and not re.search(r"cubic-bezier\([^)]*1\.[0-9]", css), radii)
    block = lambda sel: css.split(sel + " {", 1)[1].split("}", 1)[0] if sel + " {" in css else ""
    toks = dict(re.findall(r"(--[\w-]+):\s*([^;]+);", block(":root")))
    light = dict(re.findall(r"(--[\w-]+):\s*([^;]+);", block('html[data-scheme="light"]')))
    check("a. home5.css: black page + black cards (dark), white cards (light), purple only as lines / accent, reduced motion, sans only",
          toks.get("--canvas", "").upper() in ("#000", "#000000") and toks.get("--card", "").upper() == "#08080A" and light.get("--card", "").upper() in ("#FFF", "#FFFFFF")
          and "168,85,247" in toks.get("--line", "").replace(" ", "") and "@media (prefers-reduced-motion: reduce)" in css
          and not re.search(r"(?<!sans-)serif", css + h.replace("sans-serif", "")), (toks.get("--canvas"), toks.get("--card"), light.get("--card")))
    check("a. home5.js: data only from the live model / agency bot file / planner tasks on this phone, text escaped, the five ids in order",
          "addEventListener('ren:data'" in js and "agency_bot.json" in js and "'ren.planner.tasks'" in js and "const esc = " in js
          and "const IDS = ['trading', 'money', 'agency', 'planner', 'jarvis'];" in js and "W.HOME5 = {" in js)
    t = rd("today.html")
    check("a. the classic Home lives on as today.html (its Home tab goes to home.html), and Home links to it",
          'href="home.html"' in t and 'href="today.html"' in h)
    # owner 12-18 "Organization throughout so I know where everything is" + 12-19 "table contents": one map of every page, under the
    # five cards, drawn from rooms.js (THE ONE MAP; tests.test_rooms_map checks the list itself: every app page one home, no dead link)
    m = h.split('<section class="h5-map" id="map"', 1)[1].split("</section>", 1)[0] if '<section class="h5-map" id="map"' in h else ""
    from tests.test_rooms_map import rooms as _rooms
    R = _rooms()
    groups = [r["name"] for r in R]
    hrefs = [it["href"] for r in R for it in r["items"]]
    real = lambda u: os.path.exists(os.path.normpath(os.path.join(REN, u.split("#")[0], "index.html" if u.split("#")[0].endswith("/") else "")))
    need = {"trading.html", "mffu.html", "bots.html", "activity.html", "data.html", "money.html", "agency.html", "planner.html#daily", "more.html", "today.html",
            "hubs/terrain.html", "hubs/vol.html", "hubs/calendar.html", "hubs/brain.html",   # the 4 Data hubs (12-18)
            "../journal/", "../kalshi/", "../ledger/", "../settings/"}   # and every More tool (one map of everything); oracle/ retired 12-18 (Archived)
    check(f"a. Everything (home.html#map): drawn from rooms.js ({len(hrefs)} pages in {len(groups)} rooms), each a real file, every tab and sub-page there",
          'data-rooms' in m and '<script src="rooms.js?v=' in h and groups == ["Trading", "Money", "Data", "Planner", "Agency", "JARVIS"]
          and hrefs and all(real(u) for u in hrefs) and need <= set(hrefs)
          and len(hrefs) == len(set(hrefs)) and "../oracle/" not in hrefs, (groups, [u for u in hrefs if not real(u)], "../oracle/" in hrefs))


# ------------------------------------------------------------------------------------------------ fixtures
def ndjson(lite):
    return json.dumps({"event": "message", "time": lite["t"], "message": json.dumps(lite)}) + "\n"


def lite(down=False):
    return {"v": 1, "kind": "le-live", "lite": 1, "t": NOW, "model_state": "Fixture: waiting for a sweep", "day_pnl": 125,
            "pc": {"running": not down},
            "pc_verdict": {"code": "DOWN" if down else "TRADING", "label": "BOT DOWN" if down else "FIXTURE TRADING", "level": "bad" if down else "good", "t": NOW},
            "reporter": {"t": NOW, "server": True, "nt": True, "nc": 1, "market_open": True, "problems": ["bot_down"] if down else []},
            "ar": {"lit": [1, 1], "atlas": [1, 1], "b25k_2": [1, 1]},
            "mf": {"t": NOW, "a": [{"id": "b25k_2", "nm": "Zlarior 25K #2", "eq": [100, 300, 444], "n": 2}]},
            "board": {"v": 1, "kind": "le-board", "t": NOW,
                      "lit": {"balance": 51234, "floor": 49300, "room": 1934, "mll": 2000, "dll": 1000, "today_pnl": 0, "status": "open"},
                      "atlas": {"balance": 25532, "floor": 24765, "room": 767, "mll": 1000, "dll": 600, "today_pnl": 125, "status": "funded"}}}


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

CARDS = """() => [...document.querySelectorAll('#h5list > li > a.h5-card')].map((a) => { const r = a.getBoundingClientRect(),
  q = (s) => a.querySelector(s), t = (s) => (q(s) || {}).textContent || '', cut = (s) => { const e = q(s); return !!e && e.scrollWidth > e.clientWidth + 1; },
  fs = (s) => { const e = q(s); return e ? parseFloat(getComputedStyle(e).fontSize) : 0; };
  return { id: a.dataset.id, href: a.getAttribute('href'), name: t('.h5-t'), sub: t('.h5-s'), n: t('.h5-num'), l: t('.h5-lab'),
           dot: ((q('.h5-dot') || {}).className || '').replace('h5-dot', '').trim(), aria: a.getAttribute('aria-label') || '',
           top: r.top, bottom: r.bottom, h: r.height, w: r.width, cut: cut('.h5-t') || cut('.h5-num') || cut('.h5-lab'),
           fName: fs('.h5-t'), fSub: fs('.h5-s'), fIn: fs('.h5-in') }; })"""
LINKS = "() => [...document.querySelectorAll('a[href]')].map((a) => a.href)"
PILL = """() => { const b = document.querySelector('.bl-pill'); if (!b) return null; const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { h: r.height, top: r.top, bottom: r.bottom, left: r.left, right: r.right, hit: !!e && (e === b || b.contains(e)) }; }"""
SCHEME = """() => { const c = document.querySelector('a.h5-card'); return [document.documentElement.dataset.scheme, getComputedStyle(document.body).backgroundColor,
  c ? getComputedStyle(c).backgroundColor : null, localStorage.getItem('ren.theme')]; }"""


def exists(url, origin):
    u = urllib.parse.urlparse(url)
    if not url.startswith(origin):
        return False
    path = urllib.parse.unquote(u.path)
    f = os.path.join(WEB, path.lstrip("/"))
    return os.path.isfile(os.path.join(f, "index.html")) if path.endswith("/") else os.path.isfile(f)


def rgb_sum(c):
    v = [int(x) for x in re.findall(r"\d+", c or "")[:3]]
    return sum(v) if len(v) == 3 else -1


# ------------------------------------------------------------------------------------------------ browser
def browser():
    with open(os.path.join(WEB, "status_feed.json"), encoding="utf-8") as f:
        topic = json.load(f)["topic"] + "/json"
    over = {"/home.json": json.dumps({"v": 1}), "/money/truth.json": json.dumps(MONEY), "/business/decisions.json": json.dumps(DECISIONS),
            "/nq/news_week.json": json.dumps(NEWS), "/renaissance/agency_bot.json": json.dumps(AGENCY)}
    srv, origin = AK.serve(overrides=over)
    shots = os.environ.get("HOME_SHOTS")
    if shots:
        os.makedirs(shots, exist_ok=True)
    url = f"{origin}/renaissance/home.html"
    fonts = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")

    def visit(br, down=False, reduced=False):
        ctx, p, errs, seen, off = AK.page(br, origin, reduced=reduced, storage={"ren.planner.tasks": TASKS}, mock={topic: ndjson(lite(down))})
        p.goto(url, wait_until="load")
        p.wait_for_function("window.HOME5 && window.HOME5.ready() && document.querySelector('a.h5-card[data-id=agency] .h5-num')", timeout=30000, polling=200)
        p.wait_for_timeout(500)
        return ctx, p, errs, off

    try:
        with AK.browser() as br:
            ctx, p, errs, off = visit(br)
            pe = [x for x in errs if "Failed to load" not in x]
            offs = [u for u in off if not u.startswith(fonts) and not AK.is_status_feed(u)]
            check("b. 390x844: 0 page errors, only local requests (+ Google Fonts + the PC's status feed), the fixture report used",
                  not pe and not offs and p.mocked, (pe[:3], offs[:3], bool(p.mocked)))
            C = p.evaluate(CARDS)
            B = {c["id"]: c for c in C}
            check("b. 5 cards in order (Trading, Money, Agency, Planner, JARVIS), each one link to its tab",
                  [c["id"] for c in C] == IDS and [c["href"] for c in C] == HREFS and [c["name"] for c in C] == ["Trading", "Money", "Agency", "Planner", "JARVIS"],
                  [(c["id"], c["href"]) for c in C])
            check("b. Trading = today's $ from the PC (+$125 today), '3 armed \u00b7 flat', green dot",
                  B["trading"]["n"] == "+$125" and B["trading"]["l"] == "today" and B["trading"]["sub"] == "3 armed \u00b7 flat" and B["trading"]["dot"] == "good", B["trading"])
            check("b. Money = ATLAS $818 to its first payout ($1,350 - $532, MFFU counts from $0) + the draft expense that the amber dot is about",
                  B["money"]["n"] == "$818" and B["money"]["l"] == "to go" and B["money"]["sub"] == "to the ATLAS first payout \u00b7 1 expense to OK"
                  and B["money"]["dot"] == "attention", B["money"])
            check("b. Agency = the agency bot's 7 drafts to OK, 'No clients yet', amber dot",
                  B["agency"]["n"] == "7" and B["agency"]["l"] == "drafts to OK" and B["agency"]["sub"] == "No clients yet" and B["agency"]["dot"] == "attention", B["agency"])
            check("b. Planner = 4 need you (1 draft expense + 2 decisions + 1 planner task today), next event CPI today, amber dot",
                  B["planner"]["n"] == "4" and B["planner"]["l"] == "need you" and B["planner"]["sub"].startswith("Next: CPI today") and B["planner"]["dot"] == "attention", B["planner"])
            check("b. JARVIS = 'Ask about trades or money', no number, no dot",
                  B["jarvis"]["sub"] == "Ask about trades or money" and not B["jarvis"]["n"] and B["jarvis"]["dot"] == "none", B["jarvis"])
            check("b. each card says what is inside it (screen readers too: the label has the line, the number and 'Inside:')",
                  all(c["aria"].startswith(c["name"] + ": ") and "Inside:" in c["aria"] for c in C) and "+$125 today" in B["trading"]["aria"], [c["aria"][:80] for c in C])
            last = max(c["bottom"] for c in C)
            check("b. all five cards fit one 390x844 screen (no scrolling to find anything), full width, 64-110 px tall, all the same height",
                  last <= 844 and all(64 <= c["h"] <= 110 and c["w"] >= 340 for c in C) and max(c["h"] for c in C) - min(c["h"] for c in C) <= 1,
                  (round(last), [(c["id"], round(c["h"]), round(c["w"])) for c in C]))
            check("b. nothing on a card is cut off: the 'inside' line shows whole (no ...)",
                  p.evaluate("() => [...document.querySelectorAll('.h5-in')].every((e) => e.scrollWidth <= e.clientWidth + 1)"))
            check("b. readable: card name >= 16 px, status line >= 13 px, 'inside' line >= 12 px; no name / number cut off",
                  all(c["fName"] >= 16 and c["fSub"] >= 13 and c["fIn"] >= 12 and not c["cut"] for c in C), [(c["id"], c["fName"], c["fSub"], c["fIn"], c["cut"]) for c in C])
            body = p.evaluate("() => document.body.innerText")
            check("b. no 'simulated' placeholder, no sample number, no hidden bot, no account id",
                  "simulated" not in body.lower() and not [x for x in PROTO if x in body] and "BLITZ" not in body and not re.search(r"acct[a-z_]*\d|b25k_2|mffu50k", body),
                  [x for x in PROTO if x in body])
            links = p.evaluate(LINKS)
            bad = sorted({u for u in links if not exists(u, origin)})
            check(f"b. every link on Home goes to a real file ({len(links)} links), the classic view (today.html) among them",
                  links and not bad and any(u.split("#")[0].endswith("/renaissance/today.html") for u in links), bad[:6])
            mp = p.evaluate("""() => [...document.querySelectorAll('#map .h5-grp')].map(g => ({ name: g.querySelector('.h5-gt').textContent,
                shown: [...g.querySelectorAll('.h5-mlist > li:not(.h5-more-li)')].filter(li => li.getClientRects().length > 0).length,
                all: g.querySelectorAll('.h5-mlist > li:not(.h5-more-li)').length, more: (g.querySelector('.h5-more') || {}).textContent || '' }))""")
            check("b. Everything is drawn from the one map: 6 rooms in order, each shows its first 5 pages, the rest under 'More (n)'",
                  [g["name"] for g in mp] == ["Trading", "Money", "Data", "Planner", "Agency", "JARVIS"]
                  and all(g["shown"] == min(5, g["all"]) and (g["more"] == f"More ({g['all'] - 5})" if g["all"] > 5 else not g["more"]) for g in mp), mp)
            p.click("#room-trading .h5-more")
            opened = p.evaluate("() => [...document.querySelectorAll('#room-trading .h5-mlist > li:not(.h5-more-li)')].every(li => li.getClientRects().length > 0)")
            check("b. a tap on More shows the rest of that room and says 'Show less'",
                  opened and p.evaluate("document.querySelector('#room-trading .h5-more').textContent") == "Show less", opened)
            p.click("#room-trading .h5-more")
            p.evaluate("window.scrollTo(0, 0)")   # the More taps scrolled down to the map: back to the top for the checks below
            p.wait_for_timeout(150)
            taps = AK.taps(p)
            check("b. every tap target >= 44 px, no sideways scroll", not taps and AK.no_sideways(p), taps[:6])
            pill = p.evaluate(PILL)
            check("b. the bot light pill: >= 44 px, on screen, hittable", pill and pill["h"] >= 43.5 and pill["top"] >= 0 and pill["right"] <= 390 and pill["hit"], pill)
            s0 = p.evaluate(SCHEME)
            if shots:
                p.screenshot(path=os.path.join(shots, "home_dark.png"))
            p.click("#thm-btn")
            p.wait_for_timeout(350)
            s1 = p.evaluate(SCHEME)
            check("b. the light / dark button: dark (black page, black cards) -> light (light page, white cards), kept on this phone",
                  s0[0] == "dark" and s0[1] == "rgb(0, 0, 0)" and rgb_sum(s0[2]) < 60 and s1[0] == "light" and rgb_sum(s1[1]) > 700
                  and s1[2] == "rgb(255, 255, 255)" and s1[3] == "light", (s0, s1))
            check("b. light mode: no sideways scroll, every tap target >= 44 px", AK.no_sideways(p) and not AK.taps(p), AK.taps(p)[:6])
            if shots:
                p.screenshot(path=os.path.join(shots, "home_light.png"))
            p.click("a.h5-card[data-id=money]")
            p.wait_for_url(re.compile(r".*/renaissance/money\.html.*"), timeout=15000)
            check("b. a tap on the Money card opens the Money tab", "/renaissance/money.html" in p.url, p.url)
            ctx.close()

            # ---- the bot is down: the Trading card says so in red
            ctx, p, errs, off = visit(br, down=True)
            T = p.evaluate("window.HOME5.card('trading')")
            dot = p.evaluate("document.querySelector('a.h5-card[data-id=trading] .h5-dot').className")
            check("b. PC says DOWN: Trading shows the PC's own words and a red dot ('needs you now' for screen readers)",
                  T["dot"] == "critical" and "critical" in dot and "down" in T["sub"].lower()
                  and "(needs you now)" in p.evaluate("document.querySelector('a.h5-card[data-id=trading]').getAttribute('aria-label')"), (T, dot))
            check("b. bot down: 0 page errors", not [x for x in errs if "Failed to load" not in x], errs[:3])
            if shots:
                p.screenshot(path=os.path.join(shots, "home_botdown.png"))
            ctx.close()

            # ---- reduced motion
            ctx, p, errs, off = visit(br, reduced=True)
            check("b. reduced motion: 0 page errors, 5 cards, no sideways scroll",
                  not [x for x in errs if "Failed to load" not in x] and len(p.evaluate(CARDS)) == 5 and AK.no_sideways(p), errs[:3])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    AK.finish()
