"""Data hubs (day-1218-hubs, owner 12-18: "After the data intro I want multiple data hubs ... Each data hub should look unique, and have
maximum effects, 3D ... The effects should not show any of my live balances / to pass numbers. Only the dashboards itself should show it.")

Four full-screen 3D hubs in tools/web_public/renaissance/hubs/ (terrain, vol, calendar, brain) + the "Data hubs" row on data.html.

Static (seconds):
  - each hub page: theme.js in <head> before the first stylesheet (the light / dark button), base.css + obsidian.css + hubs.css, perf.js,
    a back link to ../data.html, its own scene module, the vendored three (no CDN)
  - the scene modules read only market / research files: never an account file (trades, money, goals, truth, accounts, board, dash)
  - data.html: the hubs row right after the intro and before the old content, one tile per hub with its poster on disk
Browser (Playwright, 390 x 844, under the browser lock that tests/run_area.py takes):
  - each hub: 0 page errors, the 3D view ready, the WebGL canvas draws (lit pixels on a sample grid), no sideways scroll
  - no '$' amount and no account word (balance, profit, payout, drawdown, to pass, funded, eval, account) in any hub's visible text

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
HUBS = ("terrain", "vol", "calendar", "brain")
ACCOUNT_FILES = re.compile(r"trading/trades\.json|money/|goals\.json|truth\.json|accounts\.json|board[/_.]|dash[\w-]*\.json|payday|mffu", re.I)
ACCOUNT_WORDS = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount", re.I)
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
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            for h in HUBS:
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.goto(base + "renaissance/hubs/%s.html" % h, wait_until="load")
                try:
                    pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 20", timeout=45000)
                except Exception:
                    pass
                pg.wait_for_timeout(3500)                         # the labels arrive after the opening moves
                hub = pg.evaluate("() => window.HUB ? {ready: HUB.ready, frames: HUB.frames, error: HUB.error, probe: HUB.probe()} : null") or {}
                check("%s: 0 page errors" % h, not errs, "; ".join(errs)[:300])
                check("%s: the 3D view is ready" % h, hub.get("ready") and not hub.get("error"), str(hub)[:200])
                pr = hub.get("probe") or {}
                check("%s: the WebGL canvas draws (lit pixels)" % h, pr.get("n") and pr.get("lit", 0) >= pr["n"] * 0.15, str(pr))
                sw = pg.evaluate("() => document.documentElement.scrollWidth")
                check("%s: no sideways scroll at 390 px" % h, sw <= 391, "scrollWidth %s" % sw)
                txt = pg.evaluate("() => document.body.innerText")
                bad = ACCOUNT_WORDS.search(txt)
                check("%s: no $ amount or account word on screen" % h, not bad, bad.group(0) if bad else "")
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
