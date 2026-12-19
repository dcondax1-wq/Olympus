"""No gold anywhere (owner 2026-12-19: "make sure that nothing is that gold stuff we used to have. I want all of that eliminated").

    python -m tests.test_no_gold              static checks + every reachable page in a browser (playwright, ~10 min; under the lock:
                                              flock -w 2400 /tmp/olympus_browser.lock python -m tests.test_no_gold)
    python -m tests.test_no_gold --static     the static checks only (seconds)
    python -m tests.test_no_gold nq/live.html renaissance/home.html     the browser part on these pages only

Static: no gold colour literal is left in the site's CSS / HTML / JS (tools/degold.py finds none; client sites under agency/f, launch,
demos, audit are other people's sites), the retired lab pages send a person on, the 10 data hub colours are distinct and none is gold.
Browser (tools/gold_scan.py): every page reachable from Home (tools/gold_reach.py) at 402 x 874, dark AND light, as a person sees it
(an old page that sends a person on is judged at its target): no computed colour, background, border, outline, shadow, SVG fill /
stroke or gradient stop is gold (hue 36-58, sat >= 30 %, light 32-82 %). A small amber warning mark (warn / amber / pending ...) may stay.
"""
from __future__ import annotations

import colorsys
import io
import os
import re
import sys
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
sys.path.insert(0, os.path.join(ROOT, "tools"))

PASSED, FAILED = [], []


def check(name, ok, detail=""):
    (PASSED if ok else FAILED).append(name)
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok or not detail else "\n    - " + str(detail)[:900]))


def gold(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return 34 <= h * 360 <= 60 and s >= .22 and .12 <= l <= .94


def static():
    import degold
    buf = io.StringIO()
    with redirect_stdout(buf):
        degold.main(write=False)
    left = [ln.strip() for ln in buf.getvalue().splitlines() if ln[:5].strip().isdigit()]
    check("no gold colour literal left in tools/web_public (tools/degold.py)", not left, left[:15])

    d = open(os.path.join(WEB, "renaissance/data.html"), encoding="utf-8").read()
    cols = re.findall(r'href="hubs/(\w+)\.html" style="--hub-c:(#[0-9A-Fa-f]{6});--hub-cl:(#[0-9A-Fa-f]{6})', d)
    check("data.html: 10 hub colours, all different", len(cols) == 10 and len({c for _, c, _ in cols}) == 10, cols)
    check("data.html: no hub colour is gold (03 Event clock, 07 Twins were)", not [h for h, c, cl in cols if gold(c) or gold(cl)], cols)
    hue = {h: colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))) for h, c, _ in cols}
    for h in ("calendar", "twins"):
        hh, ll, ss = hue.get(h, (0, 0, 0))
        others = [o for o in hue if o != h and hue[o][2] > .3]
        near = [o for o in others if ss > .3 and min(abs(hue[o][0] - hh), 1 - abs(hue[o][0] - hh)) * 360 < 20]
        check("hub %s: a hue at least 20 deg from every other hub (or a neutral)" % h, not near, (h, near))
    sc = open(os.path.join(WEB, "renaissance/hubs/crawler.css"), encoding="utf-8").read()
    check("Scout's Weaver spider: not gold (crawler.css --cr-gold)", all(not gold(c) for c in re.findall(r"--cr-gold:\s*(#[0-9A-Fa-f]{6})", sc)))

    lab = sorted(f for f in os.listdir(os.path.join(WEB, "nq")) if f.startswith("lab-") and f.endswith(".html"))
    bad = [f for f in lab if "RETIRED (owner 2026-12-19" not in open(os.path.join(WEB, "nq", f), encoding="utf-8").read()[:3000]]
    check("the %d old nq/lab-*.html pages send a person on" % len(lab), not bad, bad)
    # pictures the pages show: the Home emblem, the app icons, the data hub posters (canvas / image pixels the browser part cannot read)
    import glob
    try:
        from PIL import Image
        pics = (glob.glob(os.path.join(WEB, "renaissance/assets/*.webp")) + glob.glob(os.path.join(WEB, "renaissance/assets/*.png"))
                + glob.glob(os.path.join(WEB, "renaissance/hubs/poster-*.jpg")) + glob.glob(os.path.join(WEB, "*/apple-touch-icon.png")))
        heavy = []
        for f in pics:
            if os.sep + "agency" + os.sep in f:
                continue
            im = Image.open(f).convert("RGBA")
            im.thumbnail((96, 96))
            px = [q for q in im.getdata() if q[3] > 40]
            g = sum(1 for r, gg, b, a in px if (lambda h, l, s_: 36 <= h * 360 <= 58 and s_ >= .3 and .32 <= l <= .82)(*colorsys.rgb_to_hls(r / 255, gg / 255, b / 255)))
            if px and g / len(px) > .03:
                heavy.append("%s %d%%" % (os.path.relpath(f, WEB), round(100 * g / len(px))))
        check("pictures: the emblem, app icons and hub posters are not gold (<= 3 %% gold pixels; %d read)" % len(pics), not heavy, heavy)
    except ImportError:
        print("SKIP pictures: pip install pillow")
    rule = open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    check("CLAUDE.md: the no-gold rule is in the Olympus look rule", "No gold anywhere (owner 2026-12-19)" in rule)


def browser(pages=None):
    try:
        import playwright  # noqa: F401  (the browser part needs python playwright)
    except ImportError:
        print("SKIP browser part: pip install playwright==1.63.0")
        return
    import gold_scan
    pages = pages or gold_scan.reachable()
    check("reachable pages found from Home (tools/gold_reach.py)", len(pages) > 100 or bool(sys.argv[1:]), len(pages))
    res = gold_scan.scan(pages)
    for p in sorted(res):
        for theme, r in res[p].items():
            where = p if r["final"] == p else "%s -> %s" % (p, r["final"])
            seen = []
            for h in r["hits"]:
                k = "%s %s %s" % (h["color"], h["prop"], h["el"][:90])
                if k not in seen:
                    seen.append(k)
            check("no gold: %s (%s)" % (where, theme), not r["hits"], "; ".join(seen[:6]))


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser([a for a in sys.argv[1:] if not a.startswith("--")] or None)
    print("%d/%d passed" % (len(PASSED), len(PASSED) + len(FAILED)))
    sys.exit(1 if FAILED else 0)
