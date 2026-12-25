"""HOME = THE WALLET (renaissance/home.html + wallet.css + wallet.js; owner 2026-12-19: "you know how the Apple Wallet has like cards
lined up? ... one for trading specific, one for data specific, one for Jarvis, one for planner, and one for whatever else we have ... I'm
really getting confused where everything is"). Six cards stacked like a wallet (Trading, Data, JARVIS, Planner, Money, Agency); a tap
opens one (an 'Open <area>' button + every page of that area from rooms.js, THE ONE MAP). Replaces the five-card Home (home5.*, retired
12-19; files left on disk, nothing loads them). The classic Home lives on as renaissance/today.html ('Classic view' at the bottom).

    python -X utf8 -m tests.test_home_cards        (~1 min; a local copy of the site, the PC's report from a fixture, no network)
    HOME_SHOTS=<dir> ...                            also saves 402x874 screenshots (dark, open card, search, light, bot down)

a. static: theme.js in <head> before the CSS + one [data-theme-slot]; one bot light + botlight.js; the phone meter; ren-live.js?v=d16;
   wallet.css?v= / wallet.js?v= (module); the forge intro kept; rooms.js loaded; no home5 / Deck loaded (deck.js = the retired stub);
   the 7 area colours in wallet.css; no gold (no hue 34-60); reduced motion; transitions only on transform / opacity / visibility;
   sans only; today.html kept and linked; rooms.js = the 7 areas in the wallet's order.
b. browser 402x874, the PC's report from a fixture: 0 errors; 7 cards in order with their names; the fixture's live lines and numbers;
   the closed stack fits one screen, every strip >= 56 px showing and hittable; a tap on each card opens it (state, 'Open <area>' to its
   tab, its rooms.js pages, #<id> in the address) and a tap on the stack below closes it; Esc closes; home.html#money opens Money on
   load; 'Find anything' finds Payouts and clearing it brings the stack back; every tap target >= 44 px; no sideways scroll; the light /
   dark button flips the page and is kept; bot down = a red dot + the PC's words on Trading; no hidden bot / account id / sample number;
   reduced motion = 0 errors and an instant open.
"""
from __future__ import annotations

import colorsys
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
IDS = ["trading", "data", "jarvis", "planner", "money", "agency", "personal"]   # Personal: the 7th card (owner 12-19)
NAMES = ["Trading", "Data", "JARVIS", "Planner", "Money", "Agency", "Personal"]
HREFS = {"trading": "trading.html", "data": "data.html", "jarvis": "more.html", "planner": "planner.html", "money": "money.html", "agency": "agency.html", "personal": "personal.html"}
RGB = {"trading": "75 175 241", "data": "61 220 151", "jarvis": "124 140 255", "planner": "255 138 76", "money": "177 140 255", "agency": "255 111 174", "personal": "230 57 70"}   # Personal deep red (owner 12-19: "I don't like light colors like that": lime -> red)
VW, VH = 402, 874   # iPhone 16 Pro / 17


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


def room_rows():
    """rooms.js rows per area as the wallet lists them: every row but the area's main page (a #section of it stays)"""
    from tests.test_rooms_map import rooms as _rooms
    R = {r["id"]: r for r in _rooms()}
    return R, {i: [it for it in R[i]["items"] if it["href"].split("#")[0] != HREFS[i] or "#" in it["href"]] for i in IDS if i in R}


def hues(text):
    """(colour, hue in degrees) for every saturated hex / rgb colour in the text (greys and near-greys skipped)"""
    out = []
    for m in re.finditer(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", text):
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        out.append((m.group(0), tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))))
    for m in re.finditer(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)", text):
        out.append((m.group(0), tuple(int(x) for x in m.groups())))
    for m in re.finditer(r"--rgb:\s*(\d+) (\d+) (\d+)", text):
        out.append((m.group(0), tuple(int(x) for x in m.groups())))
    res = []
    for name, (r, g, b) in out:
        hh, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if ss > 0.25 and 0.12 < ll < 0.92 and max(r, g, b) - min(r, g, b) > 30:
            res.append((name, round(hh * 360, 1)))
    return res


# ------------------------------------------------------------------------------------------------ static
def static():
    h, css, js = rd("home.html"), rd("wallet.css"), rd("wallet.js")
    head = h[:h.find("</head>")]
    th, css1 = head.find('<script src="theme.js?v='), head.find('rel="stylesheet"')
    check("a. home.html: theme.js in <head> before any stylesheet, one [data-theme-slot] in the header, lang + data-ren-early kept",
          0 < th < css1 and h.count("data-theme-slot") == 1 and re.search(r'<html[^>]*\blang="en"[^>]*\bdata-ren-early', h), (th, css1))
    check("a. home.html: one bot light + one botlight.js, the phone meter, ren-live.js?v=d16, wallet.css?v= / wallet.js?v= (module), the emblem",
          h.count("data-botlight") == 1 and h.count('<script src="botlight.js?v=') == 1 and '<script src="../olympus/meter.js" async></script>' in h
          and '<script type="module" src="ren-live.js?v=d16"></script>' in h and re.search(r'href="wallet\.css\?v=\d+"', h)
          and re.search(r'<script type="module" src="wallet\.js\?v=\d+"></script>', h) and "data-emblem" in h)
    check("a. home.html: the app-open intro kept (#forge cover + forge.js right after it), rooms.js (THE ONE MAP) loaded, the wallet box + its close stack",
          'id="forge"' in h and re.search(r'<script src="forge\.js\?v=\d+"></script>', h) and re.search(r'<script src="rooms\.js\?v=\d+" defer></script>', h)
          and 'id="wstack"' in h and 'id="wtuck"' in h and 'id="wfind"' in h and 'id="wres"' in h)
    stub = rd("deck.js") if os.path.exists(os.path.join(REN, "deck.js")) else ""
    check("a. the five-card Home and the Deck are retired: Home loads no home5.* / deck.* (deck.css gone, deck.js only the retired stub)",
          not re.search(r'(src|href)="(home5|deck)\.(js|css)', h) and "h5list" not in h and "HOME5" not in h
          and not os.path.exists(os.path.join(REN, "deck.css")) and len(stub) < 1500 and "RETIRED" in stub and "location.replace('home.html?t='" in stub)
    got = {i: (re.search(r'\.w-card\[data-id="%s"\]\s*\{\s*--rgb:\s*(\d+ \d+ \d+);' % i, css) or [None, None])[1] for i in IDS}
    check("a. wallet.css: the 7 area colours (Trading ice blue, Data mint, JARVIS periwinkle, Planner orange, Money neon purple, Agency coral pink, Personal deep red)",
          got == RGB, got)
    gold = [x for x in hues(css + head) if 34 <= x[1] <= 60]
    check("a. no gold: no colour with a hue of 34-60 in wallet.css / Home's head", not gold, gold[:6])
    trans = re.findall(r"transition:\s*([^;}]+)", css)
    badt = [t for t in trans for part in t.split(",") if part.strip().split()[0] not in ("transform", "opacity", "visibility", "none")]
    check("a. wallet.css: transitions only on transform / opacity / visibility; a reduced-motion block (no sheen, no slide)",
          trans and not badt and "@media (prefers-reduced-motion: reduce)" in css
          and "transition: none !important" in css.split("@media (prefers-reduced-motion: reduce)")[-1], badt)
    check("a. sans only (Inter / system), no serif anywhere on Home", not re.search(r"(?<!sans-)serif", css + h.replace("sans-serif", "")))
    check("a. wallet.js: data from the live model / agency bot file / planner tasks on this phone, text only (no innerHTML), the seven ids in order, window.WALLET",
          "addEventListener('ren:data'" in js and "agency_bot.json" in js and "'ren.planner.tasks'" in js and "innerHTML" not in js
          and "const IDS = ['trading', 'data', 'jarvis', 'planner', 'money', 'agency', 'personal'];" in js and "W.WALLET = {" in js)
    t = rd("today.html")
    check("a. the classic Home lives on as today.html (its Home tab goes to home.html), and Home links to it",
          'href="home.html"' in t and 'href="today.html"' in h)
    R, rows = room_rows()
    real = lambda u: os.path.exists(os.path.normpath(os.path.join(REN, u.split("#")[0], "index.html" if u.split("#")[0].endswith("/") else "")))
    hrefs = [it["href"] for r in R.values() for it in r["items"]]
    check(f"a. rooms.js = the wallet's 7 areas in the same order, each opening on its main page ({len(hrefs)} pages, each a real file)",
          list(R) == IDS and [R[i]["name"] for i in IDS] == NAMES and all(R[i]["items"][0]["href"].split("#")[0] == HREFS[i] for i in IDS)
          and all(real(u) for u in hrefs), (list(R), [u for u in hrefs if not real(u)]))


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

CARDS = """() => [...document.querySelectorAll('#wstack > section.w-card')].map((c) => { const f = c.querySelector('.w-face'), r = f.getBoundingClientRect(),
  q = (s) => c.querySelector(s), t = (s) => (q(s) || {}).textContent || '', go = q('a.w-go');
  return { id: c.dataset.id, name: t('.w-t'), live: t('.w-live span'), n: t('.w-num'), l: t('.w-lab'), sub: t('.w-sub'),
           dot: ((q('.w-dot') || {}).className || '').replace('w-dot', '').trim(), aria: f.getAttribute('aria-label') || '', exp: f.getAttribute('aria-expanded'),
           href: go ? go.getAttribute('href') : null, top: r.top, bottom: r.bottom, h: r.height, w: r.width,
           hit: (() => { const e = document.elementFromPoint(r.left + 60, r.top + 30); return !!e && f.contains(e); })() }; })"""
OPENED = """(id) => { const c = document.getElementById('card-' + id), go = c && c.querySelector('#wd-' + id + ' a.w-go'), r = go ? go.getBoundingClientRect() : null,
  cs = go ? getComputedStyle(go.closest('.w-detail')) : null, hit = r ? document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) : null;
  return { state: window.WALLET.state(), hash: location.hash, open: c.classList.contains('is-open'), exp: c.querySelector('.w-face').getAttribute('aria-expanded'),
           lock: document.documentElement.classList.contains('w-lock'), stack: document.getElementById('wstack').classList.contains('is-open'),
           href: go ? go.getAttribute('href') : null, go: go ? go.textContent : '', vis: !!cs && cs.visibility === 'visible' && +cs.opacity > 0.9,
           top: r ? r.top : -1, bottom: r ? r.bottom : 99999, hit: !!hit && go.contains(hit),
           rows: [...c.querySelectorAll('.w-plist > li > a')].map((a) => a.getAttribute('href')) }; }"""
CLOSED = """() => ({ state: window.WALLET.state(), hash: location.hash, lock: document.documentElement.classList.contains('w-lock'),
  stack: document.getElementById('wstack').classList.contains('is-open'), open: document.querySelectorAll('.w-card.is-open').length })"""
LINKS = "() => [...document.querySelectorAll('a[href]')].map((a) => a.href)"
PILL = """() => { const b = document.querySelector('.bl-pill'); if (!b) return null; const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { h: r.height, top: r.top, bottom: r.bottom, left: r.left, right: r.right, hit: !!e && (e === b || b.contains(e)) }; }"""
SCHEME = """() => [document.documentElement.dataset.scheme, getComputedStyle(document.body).backgroundColor, localStorage.getItem('ren.theme')]"""
FACE = "#card-%s .w-face"
TOP = {"x": 60, "y": 30}   # the card's top strip: the only part of a closed card not under the next one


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
            "/nq/news_week.json": json.dumps(NEWS), "/renaissance/agency_bot.json": json.dumps(AGENCY), "/nq/week_review.json": json.dumps({"weeks": []})}   # no real 7-day clocks in this fixture
    srv, origin = AK.serve(overrides=over)
    shots = os.environ.get("HOME_SHOTS")
    if shots:
        os.makedirs(shots, exist_ok=True)
    url = f"{origin}/renaissance/home.html"
    fonts = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")
    _, rows = room_rows()
    settle = 480   # the slide is ~330 ms

    def visit(br, down=False, reduced=False, hash_=""):
        ctx, p, errs, seen, off = AK.page(br, origin, w=VW, h=VH, reduced=reduced, storage={"ren.planner.tasks": TASKS}, mock={topic: ndjson(lite(down))})
        p.goto(url + hash_, wait_until="load")
        p.wait_for_function("window.WALLET && window.WALLET.ready() && window.WALLET.card('agency').n !== '-' && document.querySelector('#card-agency .w-num').textContent",
                            timeout=30000, polling=200)
        p.wait_for_timeout(500)
        return ctx, p, errs, off

    def shot(p, name):
        if shots:
            p.screenshot(path=os.path.join(shots, name + ".png"))

    try:
        with AK.browser() as br:
            ctx, p, errs, off = visit(br)
            pe = [x for x in errs if "Failed to load" not in x]
            offs = [u for u in off if not u.startswith(fonts) and not AK.is_status_feed(u)]
            check(f"b. {VW}x{VH}: 0 page errors, only local requests (+ Google Fonts + the PC's status feed), the fixture report used",
                  not pe and not offs and p.mocked, (pe[:3], offs[:3], bool(p.mocked)))
            C = p.evaluate(CARDS)
            B = {c["id"]: c for c in C}
            check("b. 7 cards in order (Trading, Data, JARVIS, Planner, Money, Agency, Personal), each with its name, all closed",
                  [c["id"] for c in C] == IDS and [c["name"] for c in C] == NAMES and all(c["exp"] == "false" for c in C), [(c["id"], c["name"]) for c in C])
            check("b. each card's 'Open <area>' goes to its tab", all(B[i]["href"] == HREFS[i] for i in IDS if i in B), [(c["id"], c["href"]) for c in C])
            check("b. Trading = '3 armed \u00b7 flat', today's $ from the PC (+$125 today), green dot",
                  B["trading"]["live"] == "3 armed \u00b7 flat" and B["trading"]["n"] == "+$125" and B["trading"]["l"] == "today" and B["trading"]["dot"] == "good", B["trading"])
            nh = len([r for r in rows["data"] if r["href"].startswith("hubs/")])
            check(f"b. Data = '{nh} data hubs' (the hubs/ pages in rooms.js), the number {nh}",
                  nh and B["data"]["live"] == f"{nh} data hubs" and B["data"]["n"] == str(nh) and B["data"]["l"] == "data hubs", (nh, B["data"]))
            check("b. JARVIS = 'Ask anything', no number, no dot", B["jarvis"]["live"] == "Ask anything" and not B["jarvis"]["n"] and B["jarvis"]["dot"] == "none", B["jarvis"])
            check("b. Planner = 4 need you (1 draft expense + 2 decisions + 1 planner task today), next event CPI today, amber dot",
                  B["planner"]["live"] == "4 need you" and B["planner"]["n"] == "4" and B["planner"]["sub"].startswith("Next: CPI today")
                  and B["planner"]["dot"] == "attention", B["planner"])
            check("b. Money = '1 expense to OK' (the amber dot's reason) + ATLAS $818 to its first payout ($1,350 - $532, MFFU counts from $0)",
                  B["money"]["live"] == "1 expense to OK" and B["money"]["n"] == "$818" and B["money"]["l"] == "to go" and B["money"]["dot"] == "attention", B["money"])
            check("b. Agency = the agency bot's 7 drafts to OK, 'No clients yet', amber dot",
                  B["agency"]["live"] == "7 drafts to OK" and B["agency"]["n"] == "7" and B["agency"]["sub"] == "No clients yet" and B["agency"]["dot"] == "attention", B["agency"])
            check("b. screen readers: each card's label = '<Name>: <live line>...' and says it opens; Trading's has '+$125 today'",
                  all(c["aria"].startswith(c["name"] + ": " + c["live"]) and c["aria"].endswith("Tap to open.") for c in C) and "+$125 today" in B["trading"]["aria"],
                  [c["aria"][:90] for c in C])
            gaps = [round(C[k + 1]["top"] - C[k]["top"], 1) for k in range(len(C) - 1)]
            check(f"b. the closed wallet fits one {VW}x{VH} screen (last card bottom <= {VH}), every strip >= 56 px showing and hittable at its top",
                  C and C[-1]["bottom"] <= VH and gaps and min(gaps) >= 56 and all(c["hit"] for c in C), (round(C[-1]["bottom"]), gaps, [c["id"] for c in C if not c["hit"]]))
            body = p.evaluate("() => document.body.innerText + ' ' + document.getElementById('wstack').textContent")
            check("b. no 'simulated' placeholder, no sample number, no hidden bot, no account id",
                  "simulated" not in body.lower() and not [x for x in PROTO if x in body] and "BLITZ" not in body and not re.search(r"acct[a-z_]*\d|b25k_2|mffu50k", body),
                  [x for x in PROTO if x in body])
            links = p.evaluate(LINKS)
            bad = sorted({u for u in links if not exists(u, origin)})
            check(f"b. every link on Home goes to a real file ({len(links)} links), the classic view (today.html) among them",
                  links and not bad and any(u.split("#")[0].endswith("/renaissance/today.html") for u in links), bad[:6])
            taps = AK.taps(p)
            check("b. closed: every tap target >= 44 px, no sideways scroll", not taps and AK.no_sideways(p), taps[:6])
            pill = p.evaluate(PILL)
            check("b. the bot light pill: >= 44 px, on screen, hittable", pill and pill["h"] >= 43.5 and pill["top"] >= 0 and pill["right"] <= VW and pill["hit"], pill)
            shot(p, "home_dark")

            # ---- tap each card: it opens (slides to the top), then a tap on the stack below closes it
            for i in IDS:
                p.click(FACE % i, position=TOP)
                p.wait_for_timeout(settle)
                o = p.evaluate(OPENED, i)
                want = [r["href"] for r in rows[i]]
                check(f"b. tap {i}: it opens (state, is-open, aria-expanded, page locked, #{i} in the address), 'Open {NAMES[IDS.index(i)]}' -> {HREFS[i]} on screen, "
                      f"{len(want)} pages from rooms.js",
                      o["state"] == i and o["open"] and o["exp"] == "true" and o["lock"] and o["stack"] and o["hash"] == "#" + i
                      and o["href"] == HREFS[i] and o["go"].strip() == "Open " + NAMES[IDS.index(i)] and o["vis"] and 0 <= o["top"] and o["bottom"] <= VH and o["hit"]
                      and o["rows"] == want, {k: v for k, v in o.items() if k != "rows"} | {"rows": len(o["rows"]), "want": len(want)})
                if i == "money":
                    shot(p, "home_open_money")
                p.click("#wtuck")
                p.wait_for_timeout(settle)
                c = p.evaluate(CLOSED)
                check(f"b. tap the stack below: {i} closes (no card open, page unlocked, address back to home.html)",
                      c["state"] is None and not c["lock"] and not c["stack"] and c["open"] == 0 and c["hash"] == "", c)
            p.click(FACE % "planner", position=TOP)
            p.wait_for_timeout(settle)
            p.keyboard.press("Escape")
            p.wait_for_timeout(settle)
            c = p.evaluate(CLOSED)
            check("b. Esc closes an open card", c["state"] is None and c["open"] == 0 and not c["lock"], c)
            check("b. after opening and closing, the wallet is back in place (same tops) and no sideways scroll",
                  [round(x["top"]) for x in p.evaluate(CARDS)] == [round(x["top"]) for x in C] and AK.no_sideways(p),
                  ([round(x["top"]) for x in p.evaluate(CARDS)], [round(x["top"]) for x in C]))

            # ---- Find anything
            p.fill("#wfind", "pay")
            p.wait_for_timeout(250)
            fr = p.evaluate("""() => ({ hidden: document.getElementById('wres').hidden, stack: getComputedStyle(document.getElementById('wstack')).display,
                rows: [...document.querySelectorAll('#wres li[data-id] > a')].map((a) => ({ id: a.parentNode.dataset.id, t: a.querySelector('.w-rt').textContent,
                d: a.querySelector('.w-rd').textContent, href: a.getAttribute('href') })) })""")
            pay = [r for r in fr["rows"] if r["t"] == "Payouts"]
            check("b. 'Find anything': 'pay' lists matching pages from every area (Payouts among them, 'Money \u00b7 ...'), the stack steps aside",
                  not fr["hidden"] and fr["stack"] == "none" and pay and pay[0]["id"] == "money" and pay[0]["d"].startswith("Money \u00b7 ")
                  and pay[0]["href"] == "../nq/payouts.html", fr)
            shot(p, "home_search")
            p.fill("#wfind", "")
            p.wait_for_timeout(250)
            fr2 = p.evaluate("() => [document.getElementById('wres').hidden, getComputedStyle(document.getElementById('wstack')).display, document.querySelectorAll('#wres li').length]")
            check("b. clearing the search brings the wallet back", fr2[0] is True and fr2[1] != "none" and fr2[2] == 0, fr2)

            # ---- light / dark
            s0 = p.evaluate(SCHEME)
            p.click("#thm-btn")
            p.wait_for_timeout(350)
            s1 = p.evaluate(SCHEME)
            check("b. the light / dark button: dark (black page) -> light (light page), kept on this phone",
                  s0[0] == "dark" and s0[1] == "rgb(0, 0, 0)" and s1[0] == "light" and rgb_sum(s1[1]) > 700 and s1[2] == "light", (s0, s1))
            check("b. light mode: no sideways scroll, every tap target >= 44 px", AK.no_sideways(p) and not AK.taps(p), AK.taps(p)[:6])
            shot(p, "home_light")
            ctx.close()

            # ---- home.html#money opens that card on load
            ctx, p, errs, off = visit(br, hash_="#money")
            o = p.evaluate(OPENED, "money")
            check("b. home.html#money: Money opens on load ('Open Money' on screen, its pages listed), 0 page errors",
                  o["state"] == "money" and o["open"] and o["vis"] and o["href"] == "money.html" and o["bottom"] <= VH and o["rows"] == [r["href"] for r in rows["money"]]
                  and not [x for x in errs if "Failed to load" not in x], ({k: v for k, v in o.items() if k != "rows"}, errs[:3]))
            p.click("#wd-money a.w-go")
            p.wait_for_url(re.compile(r".*/renaissance/money\.html.*"), timeout=15000)
            check("b. a tap on 'Open Money' opens the Money tab", "/renaissance/money.html" in p.url, p.url)
            ctx.close()

            # ---- the bot is down: the Trading card says so in red
            ctx, p, errs, off = visit(br, down=True)
            T = p.evaluate("window.WALLET.card('trading')")
            dot = p.evaluate("document.querySelector('#card-trading .w-dot').className")
            aria = p.evaluate("document.querySelector('#card-trading .w-face').getAttribute('aria-label')")
            line = p.evaluate("document.querySelector('#card-trading .w-live span').textContent")
            check("b. PC says DOWN: Trading's line is the PC's own words, a red dot ('needs you now' for screen readers)",
                  T["dot"] == "critical" and "critical" in dot and "down" in T["live"].lower() and line == T["live"] and "(needs you now)" in aria, (T, dot, aria))
            check("b. bot down: 0 page errors", not [x for x in errs if "Failed to load" not in x], errs[:3])
            shot(p, "home_botdown")
            ctx.close()

            # ---- reduced motion: the open is instant
            ctx, p, errs, off = visit(br, reduced=True)
            td = p.evaluate("getComputedStyle(document.getElementById('card-agency')).transitionDuration")
            p.click(FACE % "agency", position=TOP)
            y0 = p.evaluate("document.querySelector('#card-agency .w-face').getBoundingClientRect().top")
            p.wait_for_timeout(settle)
            y1 = p.evaluate("document.querySelector('#card-agency .w-face').getBoundingClientRect().top")
            check("b. reduced motion: 0 page errors, 7 cards, no sideways scroll, no slide (an open is instant)",
                  not [x for x in errs if "Failed to load" not in x] and len(p.evaluate(CARDS)) == len(IDS) and AK.no_sideways(p)
                  and td.split(",")[0].strip() == "0s" and abs(y0 - y1) < 1 and p.evaluate("window.WALLET.state()") == "agency", (errs[:3], td, y0, y1))
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    browser()
    AK.finish()
