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
        # 'Hub n / N' with N nav dots: hubs 09 + 10 say '/ 10'; the first eight still say '/ 8' until the lead bumps them (day-1219-newhubs)
        nn = 10 if h in ("earnings", "rates") else (10 if "/ 10 ·" in html else 8)
        check("hubs/%s.html: 'Hub n / %d' and %d nav dots" % (h, nn, nn), ("/ %d ·" % nn) in html
              and len(re.findall(r'<span class="hub-dots"[^>]*>((?:<i[^>]*></i>){%d})</span>' % nn, html)) == 1)
    for js in ("gamma_build.py", "twin_days_build.py", "crawler_build.py", "earnings_build.py", "rates_build.py"):
        check("tools/hubs/%s: called by the nightly hubs build" % js, js in open(os.path.join(HERE, "tools", "hubs", "nightly.py"), encoding="utf-8").read())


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
                bad = ACCOUNT_WORDS.search(txt) or BOT_WORDS.search(txt)
                check("%s: no $ amount, account word or bot name on screen" % h, not bad, bad.group(0) if bad else "")
                pg.set_viewport_size({"width": 390, "height": 844})
                pg.wait_for_timeout(400)
                sw = pg.evaluate("() => document.documentElement.scrollWidth")
                check("%s: no sideways scroll at 390 px" % h, sw <= 391, "scrollWidth %s" % sw)
                check("%s: nothing cut with an ellipsis" % h, "…" not in txt)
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
