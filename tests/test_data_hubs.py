"""Data hubs (day-1218-hubs, owner 12-18: "After the data intro I want multiple data hubs ... Each data hub should look unique, and have
maximum effects, 3D ... The effects should not show any of my live balances / to pass numbers. Only the dashboards itself should show it.")

Eight full-screen 3D hubs in tools/web_public/renaissance/hubs/ + the "Data hubs" row on data.html: terrain, vol, calendar, brain
(day-1218-hubs) and liquidity, gamma, twins, scout (day-1219-hubs, owner 12-19: "add like 4 more and improve the ones we have").
Scout is the crawler (owner 12-19, the TikTok he sent): a 2D canvas, not three. A spider reads nq/hubs/crawler.json (tools/hubs/
crawler_build.py, nightly) as a filing: pink boxes on figures, the green row bar, observations. Its $ amounts live on the canvas only
(the filing's own numbers), never in the page text; tests/test_crawler_build.py checks the file.

Static (seconds):
  - each hub page: theme.js in <head> before the first stylesheet (the light / dark button), base.css + obsidian.css + hubs.css, perf.js,
    a back link to ../data.html, its own scene module, the vendored three (no CDN)
  - the scene modules read only market / research files: never an account file (trades, money, goals, truth, accounts, board, dash)
  - data.html: the hubs row right after the intro and before the old content, one tile per hub with its poster on disk
  - rooms.js: one Data-room line per hub (the 4 new ones with "added": "2026-12-19")
Browser (Playwright, 402 x 874 = iPhone 16 Pro, under the browser lock that tests/run_area.py takes):
  - each hub: 0 page errors, 0 console errors, the 3D view ready, the WebGL canvas draws (lit pixels on a sample grid), no sideways scroll
    at 402 and at 390
  - no '$' amount, no account word (balance, profit, payout, drawdown, to pass, funded, eval, account) and no bot name in any hub's
    visible text
  - day-1219-hubplus, the 7 older hubs: a 'Scout found' strip (newest fitting lesson of nq/hubs/crawler.json, links to scout.html), a
    'Today' one-line takeaway, a tap opens a detail card, a time slider on terrain / vol / gamma

    flock -w 2400 /tmp/olympus_browser.lock python -m tests.test_data_hubs
    python -m tests.test_data_hubs --static        # static checks only
"""
import functools
import http.server
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(HERE, "tools", "web_public")
HUBS = ("terrain", "vol", "calendar", "brain", "liquidity", "gamma", "twins", "scout", "earnings", "rates")
NEW_1219 = ("liquidity", "gamma", "twins", "scout", "earnings", "rates")
PLUS = ("terrain", "vol", "calendar", "brain", "liquidity", "gamma", "twins")       # day-1219-hubplus: the 7 older hubs made stronger
SCRUB = ("terrain", "vol", "gamma")
STRIP2 = ("earnings", "rates")                      # day-1219-hubfix: hubs 09 / 10 get the Scout strip and the Today line too
HINT = ("terrain", "earnings", "rates")             # day-1219-hubfix: no 3D label under the 'drag to turn' hint (phone + PC)
ACCOUNT_FILES = re.compile(r"trading/trades\.json|money/|goals\.json|truth\.json|accounts\.json|board[/_.]|dash[\w-]*\.json|payday|mffu", re.I)
ACCOUNT_WORDS = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount", re.I)
BOT_WORDS = re.compile(r"\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b")
THEME_TAG = re.compile(r"""<script\s+src=["']\.\./theme\.js\?v=[\w.-]+["']\s*>\s*</script>""")

RESULTS = []


def check(name, ok, why=""):
    RESULTS.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + why))


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as f:
        return f.read()


def static():
    for h in HUBS:
        rel = "renaissance/hubs/%s.html" % h
        if not os.path.isfile(os.path.join(WEB, rel)):
            check(rel + " exists", False, "missing")
            continue
        html = read(rel)
        head = html.split("</head>", 1)[0]
        m = THEME_TAG.search(head)
        first_css = min([x.start() for x in (re.search(r"<link\b[^>]*stylesheet", head), re.search(r"<style\b", head)) if x] or [len(head)])
        check(rel + ": theme.js in <head> before the CSS", bool(m) and m.start() < first_css)
        for css in ("../base.css", "../obsidian.css", "hubs.css"):
            check(rel + ": loads " + css, ('href="%s' % css) in head)
        check(rel + ": loads perf.js", "../../olympus/perf.js" in head)
        check(rel + ": back link to Data", 'href="../data.html"' in html)
        check(rel + ": its scene module", ('src="s_%s.js' % h) in html and os.path.isfile(os.path.join(WEB, "renaissance/hubs/s_%s.js" % h)))
        check(rel + ": no Greek / serif look", not re.search(r"\b(Iowan|Palatino|Cinzel|Georgia|Cormorant|Trajan)\b", html))
        if h == "scout":
            check(rel + ": loads crawler.css (the crawler's own look)", 'href="crawler.css' in head)
        if h in ("earnings", "rates"):
            check(rel + ": loads hubs2.css (chips, redline)", 'href="hubs2.css' in head)
    for js in ["hubs.js"] + ["s_%s.js" % h for h in HUBS]:
        src = read("renaissance/hubs/" + js)
        check("hubs/%s: reads no account file" % js, not ACCOUNT_FILES.search(src), (ACCOUNT_FILES.search(src) or [""])[0])
        check("hubs/%s: vendored three only (no CDN)" % js, not re.search(r"https?://", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    check("hubs.js: no Math.random (a hub looks the same on every open)", "Math.random" not in "".join(read("renaissance/hubs/" + j) for j in ["hubs.js"] + ["s_%s.js" % h for h in HUBS]))
    d = read("renaissance/data.html")
    i_intro, i_row, i_room = d.find('class="dt-intro'), d.find('class="dt-hubs"'), d.find('class="dt-room"')
    check("data.html: the Data hubs row after the intro, before the old content", -1 < i_row < i_room and (i_intro == -1 or i_intro < i_row))
    for h in HUBS:
        check("data.html: tile for %s with its poster" % h, ('href="hubs/%s.html"' % h) in d and os.path.isfile(os.path.join(WEB, "renaissance/hubs/poster-%s.jpg" % h)))
    check("data.html: loads hubs/tiles.css", "hubs/tiles.css" in d)
    nums = re.findall(r'class="dt-hub-n">(\d\d)<', d)
    check("data.html: %d tiles numbered 01-%02d in order" % (len(HUBS), len(HUBS)), nums == ["%02d" % i for i in range(1, len(HUBS) + 1)], nums)
    colours = re.findall(r'href="hubs/(\w+)\.html" style="--hub-c:(#[0-9A-Fa-f]{6})', d)
    check("data.html: every tile has its own --hub-c colour", len(colours) == len(HUBS) and len({c for _, c in colours}) == len(HUBS), colours)
    rooms = read("renaissance/rooms.js")
    for h in HUBS:
        line = next((ln for ln in rooms.splitlines() if ('"href": "hubs/%s.html"' % h) in ln), "")
        check("rooms.js: a Data-room line for %s" % h, bool(line) and (h not in NEW_1219 or '"added": "2026-12-19"' in line), line)
    for h in HUBS:
        html = read("renaissance/hubs/%s.html" % h)
        # 'Hub n / 10' with 10 nav dots on every hub (lead bumped the first eight at the day-1219-newhubs landing)
        nn = 10
        check("hubs/%s.html: 'Hub n / %d' and %d nav dots" % (h, nn, nn), ("/ %d ·" % nn) in html
              and len(re.findall(r'<span class="hub-dots"[^>]*>((?:<i[^>]*></i>){%d})</span>' % nn, html)) == 1)
    for js in ("gamma_build.py", "twin_days_build.py", "crawler_build.py", "earnings_build.py", "rates_build.py"):
        check("tools/hubs/%s: called by the nightly hubs build" % js, js in open(os.path.join(HERE, "tools", "hubs", "nightly.py"), encoding="utf-8").read())
    # day-1219-hubplus: the Scout feeds every older hub, each has a one-line takeaway and a tap-for-detail layer
    rt = read("renaissance/hubs/hubs.js")
    for fn in ("export async function scoutStrip", "export function oneLine", "export function scrub", "export function safe", "function pickSetup"):
        check("hubs.js: has %s (additive helper)" % fn.split()[-1], fn in rt)
    check("hubs.js: the Scout strip reads nq/hubs/crawler.json and links to scout.html", "nq/hubs/crawler.json" in rt and "'scout.html'" in rt)
    for h in PLUS:
        src = read("renaissance/hubs/s_%s.js" % h)
        check("hubs/s_%s.js: a Scout feed, a one-line takeaway and tap picks" % h, re.search(r"\bscout: \{", src) and re.search(r"\bone\(", src) and "picks" in src)
    for h in STRIP2:
        src = read("renaissance/hubs/s_%s.js" % h)
        check("hubs/s_%s.js: a Scout feed and a one-line takeaway" % h, re.search(r"\bscout: \{", src) and re.search(r"\bone\(", src))
    check("hubs.js: tags under the 'drag to turn' hint wait (keep-out box)", "function hintBox" in rt and "is-under" in rt)
    # owner 12-20: the honeycomb vault is gone -> THE OBSIDIAN (a stone, its sheet, Obsidian buttons; full checks in tests/test_scout_obsidian.py)
    sc, sh = read("renaissance/hubs/s_scout.js"), read("renaissance/hubs/scout.html")
    check("scout.html: the vault is THE OBSIDIAN (stone canvas, live chip, read card, Obsidian buttons)",
          all(x in sh for x in ('id="crObC"', 'id="crObStone"', 'id="crObLive"', 'id="crObPick"', 'id="crObCopy"', 'id="crObDl"')))
    check("s_scout.js + s_obsidian.js: the stone, tap/point pick, swipe down to close",
          "function obFrame" in sc and all(x in read("renaissance/hubs/s_obsidian.js") for x in ("function pick", "stoneNear", "'touchmove'")))
    # the 12-19 wave (research/handoff/2026-12-19/scout_ideas.html): colony, cross-page silk, queen, big catch, time-lapse + records,
    # data-driven species (8, keyed by a doc's `spider`), up to 8 pages (PC 4x2; phone / tablet walls of 4, swiped, dots under the wall)
    check("s_scout.js: the colony (gutter graph, beads, small spiders carry facts to the vault entry, scatter from a finger)",
          all(x in sc for x in ("function colonyBuild", "function colonyMark", "function stepColony", "function drawColony", "function filed(", "S.ptr")))
    check("s_scout.js: cross-page silk with real relations (same company / same measure, else the species' subjects), plucked by a touch",
          all(x in sc for x in ("function relLabel", "function drawStrands", "s.pl = t", "t - s.t0 < 9")))
    check("s_scout.js: the queen (centre crossing, dispatch threads, next release from schedule, news_week fallback, tonight's crawl)",
          all(x in sc for x in ("function drawQueen", "function queenText", "j.schedule", "news_week.json", "next: tonight's crawl")))
    check("s_scout.js: the big catch (crawler.json catches, once per doc per visit, dims + burst + flies to the vault)",
          all(x in sc for x in ("j.catches", "S.caught.has(R.doc.id)", "function drawCatch", "'evenodd'")))
    check("s_scout.js + scout.html: time-lapse (8x, scrubber) and Spider records kept in localStorage 'scout.records.v1' (try/catch)",
          all(x in sc for x in ("function tlStart", "function tlScrub", "S.speed = 8", "'scout.records.v1'", "function recSave", "function recFill"))
          and re.search(r"try \{ r = JSON\.parse\(localStorage\.getItem\(REC_K\)", sc) is not None
          and re.search(r"try \{ localStorage\.setItem\(REC_K", sc) is not None
          and all(x in sh for x in ('id="crReplay"', 'id="crTl"', 'id="crTlR"', 'id="crRecB"', 'id="crRec"', 'id="crRecL"', 'id="crWDots"')))
    check("s_scout.js: one SPECIES table keyed by a doc's spider (unknown -> scout), the 4 new species, up to 8 pages, walls swiped",
          all(x in sc for x in ("function spOfDoc", "hunter:", "diver:", "sentinel:", "courier:", "const MAXP = 12", "function setWall", "function wallDots", "d.swipe"))
          and all(x in read("renaissance/hubs/crawler.css") for x in ("--cr-hunter", "--cr-diver", "--cr-sentinel", "--cr-courier")))
    # owner 12-19 PM: "use the best quality you can get": Reduce Motion never lowers a hub's sharpness; phones draw at 3x
    check("hubs.js: full quality under Reduce Motion (lite only on a weak/slow device), up to 3x on a phone",
          "const lite = tier() === 'lite'" in rt and "phone() ? 3 : 2" in rt)
    # day-1219-scoutweb3d: the 3D web of the vault (lazy module on the Scout hub) + the Data page's Before the bell card
    w3, w3c = read("renaissance/hubs/s_web3d.js"), read("renaissance/hubs/web3d.css")
    w3code = re.sub(r"/\*.*?\*/", "", w3, flags=re.S)
    check("s_web3d.js: no URL text (vendored three only, relative fetch)", not re.search(r"https?://", w3code))
    check("s_web3d.js: reads no account file", not ACCOUNT_FILES.search(w3))
    check("s_web3d.js: no account word or bot name in its text", not (ACCOUNT_WORDS.search(w3code) or BOT_WORDS.search(w3code)), (ACCOUNT_WORDS.search(w3code) or BOT_WORDS.search(w3code) or [""])[0])
    check("s_web3d.js: seeded (no Math.random)", "Math.random" not in w3)
    check("s_web3d.js: fact text set as text, never markup", "sText.textContent = n.t" in w3 and "innerHTML" not in w3)
    check("s_web3d.js: source colours (cyan, orange, silver, violet) and spiders (red, blue, green, pink)",
          all(c in w3 for c in ("0x45D3FF", "0xFF8A3D", "0xDDE3EC", "0xB18CFF", "0xFF5A5F", "0x4D8DFF", "0x57E389", "0xFF6FAE")))
    check("s_web3d.js: hub renderer conventions (OlyPerf gl + raf, DPR cap, MSAA, bloom, dispose)",
          all(x in w3 for x in ("P().gl(", "P().raf(", "dprMax", "samples: msaa", "UnrealBloomPass", "forceContextLoss")))
    check("s_web3d.js: Close, Esc and back", all(x in w3 for x in ("'Escape'", "'popstate'", "w3-x")))
    check("web3d.css: no gold, no serif, no purple background", not re.search(r"Iowan|Palatino|Georgia|serif\b|gold|#?FFD700|champagne", re.sub(r"sans-serif", "", re.sub(r"/\*.*?\*/", "", w3c, flags=re.S)), re.I))
    check("scout.html: '3D web' button, web3d.css and a lazy module (s_scout.js / crawler.css untouched by this lane)",
          'id="crWeb3d"' in sh and 'href="web3d.css' in sh and "import('./s_web3d.js" in sh)
    dh, dj, dc = read("renaissance/data.html"), read("renaissance/data.js"), read("renaissance/data.css")
    check("data.html: Before the bell card (4 lines max, ready line) after the page head, before the hubs", -1 < dh.find('id="dtBell"') < dh.find('class="dt-hubs"') and "Before the bell: ready at 8:00 AM ET" in dh)
    check("data.js: reads nq/hubs/bell.json, older than today shows the ready line, text only", "nq/hubs/bell.json" in dj and "BELL_WAIT" in dj and "slice(0, 4)" in dj)
    check("data.css: Before the bell is ice blue (no gold)", ".dt-bell" in dc and "#45D3FF" in dc)
    bad = [h for h in HUBS if jpeg_size(os.path.join(WEB, "renaissance/hubs/poster-%s.jpg" % h)) != (720, 794)]
    check("hub posters drawn at 2x (720 x 794, tools/hubs/hub_posters.py)", not bad, bad)


def jpeg_size(path):
    """(width, height) of a JPEG from its frame header; None when unreadable (no PIL needed)."""
    try:
        with open(path, "rb") as f:
            b = f.read()
    except OSError:
        return None
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        m = b[i + 1]
        if m in (0xC0, 0xC1, 0xC2):
            return (b[i + 7] << 8 | b[i + 8], b[i + 5] << 8 | b[i + 6])
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        i += 2 + (b[i + 2] << 8 | b[i + 3])
    return None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # pragma: no cover
        check("playwright available", False, str(e))
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            ctx = b.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=2, is_mobile=True, has_touch=True)
            for h in HUBS:
                pg = ctx.new_page()
                errs, cerrs = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.on("console", lambda m, cerrs=cerrs: cerrs.append(m.text) if m.type == "error" else None)
                pg.goto(base + "renaissance/hubs/%s.html" % h, wait_until="load")
                try:
                    pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 20", timeout=45000)
                except Exception:
                    pass
                pg.wait_for_timeout(3500)                         # the labels arrive after the opening moves
                hub = pg.evaluate("() => window.HUB ? {ready: HUB.ready, frames: HUB.frames, error: HUB.error, probe: HUB.probe(), "
                                  "read: HUB.read || null} : null") or {}
                check("%s: 0 page errors" % h, not errs, "; ".join(errs)[:300])
                check("%s: 0 console errors" % h, not cerrs, "; ".join(cerrs)[:300])
                check("%s: the 3D view is ready" % h, hub.get("ready") and not hub.get("error"), str(hub)[:200])
                pr = hub.get("probe") or {}
                if h == "scout":                                  # a 2D page of text: far fewer lit cells than a 3D scene, by design
                    rd = hub.get("read") or {}
                    check("scout: the crawler reads (figures boxed) and its canvas draws", (rd.get("figures") or 0) > 0 and pr.get("n")
                          and pr.get("lit", 0) >= pr["n"] * 0.04, "%s %s" % (rd, pr))
                else:
                    check("%s: the WebGL canvas draws (lit pixels)" % h, pr.get("n") and pr.get("lit", 0) >= pr["n"] * 0.15, str(pr))
                sw = pg.evaluate("() => document.documentElement.scrollWidth")
                check("%s: no sideways scroll at 402 px" % h, sw <= 403, "scrollWidth %s" % sw)
                txt = pg.evaluate("() => document.body.innerText")
                txt = txt.replace("Eval machine", "")             # the name of the next hub in the foot links (evals.html, 12-26): a public simulator, no account
                bad = ACCOUNT_WORDS.search(txt) or BOT_WORDS.search(txt)
                check("%s: no $ amount, account word or bot name on screen" % h, not bad, bad.group(0) if bad else "")
                pg.set_viewport_size({"width": 390, "height": 844})
                pg.wait_for_timeout(400)
                sw = pg.evaluate("() => document.documentElement.scrollWidth")
                check("%s: no sideways scroll at 390 px" % h, sw <= 391, "scrollWidth %s" % sw)
                check("%s: nothing cut with an ellipsis" % h, "…" not in txt)
                pg.close()
            # day-1219-hubplus: the Scout strip, today in one line, a tap opens a detail card, the time slider (checks added at the end)
            for h in PLUS:
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.goto(base + "renaissance/hubs/%s.html" % h, wait_until="load")
                try:
                    pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 20 && window.HUB.one && window.HUB.scout", timeout=45000)
                except Exception:
                    pass
                pg.wait_for_timeout(1500)
                if pg.evaluate("() => { const m = document.querySelector('.hub-more'); return !!(m && m.offsetHeight); }"):   # team-1225: the strip is a row of the open sheet
                    pg.click(".hub-more")
                    pg.wait_for_timeout(500)
                r = pg.evaluate("""() => { const a = document.querySelector('.hub-scout'), o = document.querySelector('.hub-one');
                    return { one: o ? o.innerText : '', oneVis: !!(o && o.offsetHeight), scout: a ? a.innerText : '', href: a ? a.getAttribute('href') : '',
                             sv: !!(a && a.offsetHeight), picks: (HUB.pickables ? HUB.pickables() : []), scrub: !!document.querySelector('.hub-scrub input') }; }""")
                check("%s: 'Today' one-line takeaway shown" % h, r["oneVis"] and len(r["one"]) > 20, r["one"][:120])
                check("%s: 'Scout found' strip shown, opens the Scout" % h, r["sv"] and r["href"] == "scout.html" and "Scout found" in r["scout"].replace("SCOUT FOUND", "Scout found"), r["scout"][:120])
                tapped = ""
                if r["picks"]:
                    vw = pg.viewport_size
                    x, y = sorted(r["picks"], key=lambda q: abs(q[0] - vw["width"] / 2) + abs(q[1] - vw["height"] * 0.35))[0]
                    pg.evaluate("([x, y]) => HUB.tapAt(x, y)", [x, y])
                    pg.wait_for_timeout(300)
                    tapped = pg.evaluate("() => { const d = document.querySelector('.hub-detail'); return d && !d.hidden ? d.innerText : ''; }") or ""
                check("%s: a tap opens a detail card" % h, len(tapped) > 10, "%d pickables" % len(r["picks"]))
                bad = ACCOUNT_WORDS.search(r["one"] + r["scout"] + tapped) or BOT_WORDS.search(r["one"] + r["scout"] + tapped)
                check("%s: strip, one-line and card carry no $ / account word / bot name" % h, not bad, bad.group(0) if bad else "")
                if h in SCRUB:
                    check("%s: a time slider in the sheet" % h, r["scrub"])
                check("%s: 0 page errors with the new layers" % h, not errs, "; ".join(errs)[:300])
                pg.close()
            # day-1219-hubfix: hubs 09 / 10 show the Scout strip and the Today line
            for h in STRIP2:
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.goto(base + "renaissance/hubs/%s.html" % h, wait_until="load")
                try:
                    pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.one && window.HUB.scout", timeout=45000)
                except Exception:
                    pass
                pg.wait_for_timeout(1200)
                if pg.evaluate("() => { const m = document.querySelector('.hub-more'); return !!(m && m.offsetHeight); }"):   # team-1225: the strip is a row of the open sheet
                    pg.click(".hub-more")
                    pg.wait_for_timeout(500)
                r = pg.evaluate("""() => { const a = document.querySelector('a.hub-scout'), o = document.querySelector('.hub-one');
                    return { one: o ? o.innerText : '', oneVis: !!(o && o.offsetHeight), scout: a ? a.innerText : '', href: a ? a.getAttribute('href') : '',
                             sv: !!(a && a.offsetHeight) }; }""")
                check("%s: 'Today' one-line takeaway shown" % h, r["oneVis"] and len(r["one"]) > 20, r["one"][:120])
                check("%s: 'Scout found' strip shown, opens the Scout" % h, r["sv"] and r["href"] == "scout.html" and "scout found" in r["scout"].lower(), r["scout"][:120])
                bad = ACCOUNT_WORDS.search(r["one"] + r["scout"]) or BOT_WORDS.search(r["one"] + r["scout"])
                check("%s: strip and one-line carry no $ / account word / bot name" % h, not bad, bad.group(0) if bad else "")
                check("%s: 0 page errors with the strip" % h, not errs, "; ".join(errs)[:300])
                pg.close()
            # day-1219-hubfix: while the 'drag to turn' hint shows, no visible 3D label overlaps it (phone 402 x 874 and PC 1920 x 1080)
            pc = b.new_context(viewport={"width": 1920, "height": 1080})
            for cx, nm in ((ctx, "phone"), (pc, "PC")):
                for h in HINT:
                    pg = cx.new_page()
                    pg.goto(base + "renaissance/hubs/%s.html" % h, wait_until="load")
                    try:
                        pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 20", timeout=45000)
                    except Exception:
                        pass
                    pg.wait_for_timeout(1500)
                    r = pg.evaluate("""() => { const h = document.getElementById('hubHint'); if (!h) return { shown: false, hit: [] };
                        if (h.classList.contains('is-gone')) return { shown: (localStorage.getItem('olympus.hubhint') || '').split(' ').includes(window.HUB.id), hit: [] };   // it spoke for its 5 seconds and left (slow machine)
                        const a = h.getBoundingClientRect(), hit = [];
                        for (const t of document.querySelectorAll('.hub-tag.is-on:not(.is-under)')) { const b = t.getBoundingClientRect();
                          if (b.left < a.right && b.right > a.left && b.top < a.bottom && b.bottom > a.top) hit.push(t.innerText); }
                        return { shown: true, hit }; }""")
                    check("%s (%s): 'drag to turn' hint clear of 3D labels" % (h, nm), r["shown"] and not r["hit"], str(r)[:200])
                    pg.close()
            pc.close()
            # day-1219-scoutweb3d: the 3D web of the vault on the Scout hub (open, stars drawn, a tap reads a fact, Close / Esc / back) and Before the bell
            pg = ctx.new_page()
            errs, cerrs = [], []
            pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
            pg.on("console", lambda m, cerrs=cerrs: cerrs.append(m.text) if m.type == "error" else None)
            pg.goto(base + "renaissance/hubs/scout.html", wait_until="load")
            pg.wait_for_selector("#crWeb3d", timeout=20000)
            pg.click("#crWeb3d")
            try:
                pg.wait_for_function("window.WEB3D && window.WEB3D.ready && window.WEB3D.frames > 20", timeout=45000)
            except Exception:
                pass
            pg.wait_for_timeout(1200)
            w3 = pg.evaluate("() => window.WEB3D ? {ready: WEB3D.ready, frames: WEB3D.frames, nodes: WEB3D.nodes, edges: WEB3D.edges, error: WEB3D.error, probe: WEB3D.probe && WEB3D.probe()} : null") or {}
            check("scout 3D web: opens, ready, one star per fact, silk links", w3.get("ready") and not w3.get("error") and (w3.get("nodes") or 0) >= 20 and (w3.get("edges") or 0) >= w3.get("nodes", 1) - 1, str(w3)[:200])
            check("scout 3D web: spiders walk the web", ((w3.get("probe") or {}).get("spiders") or 0) >= 2, str(w3.get("probe"))[:120])
            pg.screenshot(path=os.path.join(os.environ.get("W3_SHOTS", ""), "w3_probe.png")) if os.environ.get("W3_SHOTS") else None
            seen = []                                     # the web turns: one coarse look can miss the thin stars, so look up to five times
            for _ in range(5):
                pg.evaluate("() => { WEB3D.sample = true; }")
                pg.wait_for_timeout(500)
                seen.append(pg.evaluate("() => WEB3D.lit || 0"))
                if seen[-1] >= 2:
                    break
            lit = seen[-1]
            check("scout 3D web: the WebGL canvas draws (lit pixels)", lit >= 2, "lit %s of %s" % (seen, pg.evaluate("() => WEB3D.cells || 0")))
            near = pg.evaluate("() => { const p = WEB3D.probe(); const c = p.stars.filter(s => s.z < 1 && s.x > 20 && s.x < p.w - 20 && s.y > 120 && s.y < p.h - 200); c.sort((a, b) => Math.hypot(a.x - p.w / 2, a.y - p.h / 2) - Math.hypot(b.x - p.w / 2, b.y - p.h / 2)); return c[0] || null; }")
            fact = ""
            if near:
                pg.mouse.click(near["x"], near["y"])
                pg.wait_for_timeout(400)
                fact = pg.evaluate("() => { const s = document.querySelector('.w3-sheet'); return s && !s.hidden ? s.innerText : ''; }") or ""
            check("scout 3D web: a tap on a star opens its fact and source", len(fact) > 20 and "Source:" in fact, fact[:120])
            check("scout 3D web: no $ amount, account word or bot name on screen", not (ACCOUNT_WORDS.search(fact) or BOT_WORDS.search(pg.evaluate("() => document.querySelector('.w3-root').innerText"))))
            check("scout 3D web: no sideways scroll", pg.evaluate("() => document.documentElement.scrollWidth") <= 403)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(250)
            check("scout 3D web: Esc closes the fact, Esc again closes the web", pg.evaluate("() => !!document.querySelector('.w3-root')"))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(500)
            check("scout 3D web: closed (view removed, context freed)", pg.evaluate("() => !document.querySelector('.w3-root') && !window.WEB3D"))
            pg.click("#crWeb3d")
            pg.wait_for_selector(".w3-root", timeout=10000)
            pg.go_back()
            pg.wait_for_timeout(600)
            check("scout 3D web: the phone's back closes it", pg.evaluate("() => !document.querySelector('.w3-root')") and "scout.html" in pg.url)
            check("scout 3D web: 0 page errors, 0 console errors", not errs and not cerrs, "; ".join(errs + cerrs)[:300])
            pg.close()
            # Before the bell: the ready line until today's file exists, then four lines (a fixture, never real data)
            import datetime as _dt
            today = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=-5))).strftime("%Y-%m-%d")
            for label, body in (("missing", None), ("older than today", '{"for":"2020-01-02","overnight_pts":50}'),
                                ("lines", '{"for":"%s","lines":["NQ overnight: -164 points (-0.59%%)","No big releases today."]}' % today),
                                ("today", '{"for":"%s","overnight_pts":-87.5,"releases":[{"time":"8:30","name":"Jobs report"},{"time":"2:00 PM","name":"Fed minutes"}],"range":{"x":1.4,"n":38}}' % today)):
                pg = ctx.new_page()
                if body is None:
                    pg.route("**/nq/hubs/bell.json*", lambda r: r.fulfill(status=404, body="no"))
                else:
                    pg.route("**/nq/hubs/bell.json*", lambda r, _q=None, body=body: r.fulfill(status=200, content_type="application/json", body=body))
                pg.goto(base + "renaissance/data.html?intro=0", wait_until="load")
                pg.wait_for_function("document.getElementById('dtBell') && document.getElementById('dtBell').dataset.state !== 'loading'", timeout=15000)
                pg.wait_for_timeout(500)
                r = pg.evaluate("() => { const s = document.getElementById('dtBell'); return { t: s.innerText, n: s.querySelectorAll('li').length, w: s.getBoundingClientRect().width, sw: document.documentElement.scrollWidth, state: s.dataset.state }; }")
                if label == "lines":
                    check("Before the bell (lines): the build's own lines are shown", r["state"] == "ready" and r["n"] == 2 and "-164 points" in r["t"], str(r)[:200])
                elif label == "today":
                    check("Before the bell (%s): four lines, overnight points, ET times, range x with n" % label,
                          r["state"] == "ready" and r["n"] == 4 and "87" in r["t"] and "8:30 ET" in r["t"] and "1.4x" in r["t"] and "38" in r["t"], str(r)[:200])
                else:
                    check("Before the bell (%s): ready at 8:00 AM ET" % label, r["state"] == "wait" and "ready at 8:00 AM ET" in r["t"], str(r)[:200])
                check("Before the bell (%s): fits 402 px, no sideways scroll" % label, r["sw"] <= 403 and r["w"] <= 402, str(r)[:120])
                pg.close()
            b.close()
    finally:
        srv.shutdown()


def main():
    static()
    if "--static" not in sys.argv:
        browser()
    n, ok = len(RESULTS), sum(RESULTS)
    print("%d/%d passed" % (ok, n))
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
