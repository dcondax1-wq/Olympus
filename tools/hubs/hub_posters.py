"""Data hub posters (day-1219-hubs): render each 3D hub itself and save its tile poster renaissance/hubs/poster-<id>.jpg (720 x 794:
twice the 360 x 397 data.html's tiles declare, so a phone at 3x and a big PC screen stay sharp; owner 12-19 PM "use the best quality
you can get"). Each hub renders at full quality (?tier=full, edge smoothing, full glow, no slow-frame step-down). The page chrome (top bar, sheet, hint, labels) is hidden, as on the first four posters.

    python -X utf8 tools/hubs/hub_posters.py liquidity,gamma,twins,scout        # needs Playwright (python) + Chromium
    python -X utf8 tools/hubs/hub_posters.py all --wait 7000
    python -X utf8 tools/hubs/hub_posters.py earnings,rates                     # hubs 09 + 10 (day-1219-newhubs)

Local only (a picture of the site's own market files); no account file is read.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import io
import os
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "tools", "web_public")
WAIT = {"scout": 15000, "earnings": 6500, "rates": 7500}                    # the scout poster: the crawler mid-table (boxed figures, the green row bar)
WIDE = {"scout"}                            # Scout 2.0, the Hive: four spiders on four pages at once
HUBS = sorted(f[2:-3] for f in os.listdir(os.path.join(WEB, "renaissance", "hubs")) if f.startswith("s_") and os.path.isfile(os.path.join(WEB, "renaissance", "hubs", f[2:-3] + ".html")))
HIDE = (".hub-top,.hub-sheet,.hub-hint,.hub-fallback,.hub-tags,.hub-scout,.hub-detail,.hub-sel,.cr-hud,.cr-say,.cr-sheet,.cr-fail{display:none!important}"
        ".hub-stage::after{display:none}")


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="render the Data hub posters")
    ap.add_argument("hubs", nargs="?", default="all")
    ap.add_argument("--wait", type=int, default=7000, help="ms after the hub is ready")
    a = ap.parse_args(argv)
    ids = HUBS if a.hubs == "all" else [h for h in a.hubs.split(",") if h in HUBS]
    from playwright.sync_api import sync_playwright
    from PIL import Image
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            ctx = b.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=2, color_scheme="dark")   # posters: dark
            for h in ids:
                pg = ctx.new_page()
                pg.goto(base + "renaissance/hubs/%s.html?tier=full&oly-tier=full&poster=1" % h, wait_until="load")
                # the Scout page itself wears .hub-scout (the other hubs' Scout strip): keep it on its own poster (day-1219-gold)
                pg.add_style_tag(content=HIDE.replace(".hub-scout,", "") if h == "scout" else HIDE)
                big = h in WIDE
                if big:                           # the hive: a 2x2 wall of pages, shot at twice the size (2x pixels), scaled down
                    pg.set_viewport_size({"width": 720, "height": 794})
                try:
                    pg.wait_for_function("window.HUB && window.HUB.ready && window.HUB.frames > 10", timeout=45000)
                except Exception:
                    pass
                pg.wait_for_timeout(WAIT.get(h, a.wait))
                png = pg.screenshot(clip={"x": 0, "y": 0, "width": 720, "height": 794} if big else {"x": 0, "y": 60, "width": 360, "height": 397})
                im = Image.open(io.BytesIO(png)).convert("RGB")
                if im.size != (720, 794):
                    im = im.resize((720, 794), Image.LANCZOS)
                out = os.path.join(WEB, "renaissance", "hubs", "poster-%s.jpg" % h)
                im.save(out, "JPEG", quality=68, subsampling=0, optimize=True, progressive=True)     # 4:4:4 keeps thin neon lines crisp
                print("poster", h, os.path.getsize(out), "bytes")
                pg.close()
            b.close()
    finally:
        srv.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
