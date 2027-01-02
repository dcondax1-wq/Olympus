"""Re-skin away the old gold (owner 2026-12-19: "make sure that nothing is that gold stuff we used to have").

Rewrites every gold colour literal (#rgb / #rrggbb / #rrggbbaa, rgb()/rgba() and bare 'R, G, B' triples after a -rgb var, 0xrrggbb in
JS) in tools/web_public's CSS / HTML / JS to the area's CURRENT accent, keeping its saturation and lightness (so contrast stays):
  - trading / NQ Summit / accounts / everything else : ice blue (hue 204)
  - the Home / money obsidian files the no-Greek guard lets wear neon purple (obsidian, ob2, home8, pulse, data.css, money-hud,
    night.html) : neon purple (hue 276)
  - a line that names a warning (warn / amber / caution / pending / late / stale / hold / attention) keeps its meaning as an ORANGE amber
    (hue 28), which no longer reads as gold
Gold = hue 34-60, saturation >= 22 %, lightness 12-94 % (wider than the detector, tools/gold_scan.py, so pale cream and deep antique gold
go too). Client sites (agency/f, agency/launch, agency/demos) and data files are left alone.
    python tools/degold.py            dry run: files and counts
    python tools/degold.py --write    rewrite
"""
from __future__ import annotations

import colorsys
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web_public")
SKIP = ("agency/f/", "agency/launch/", "agency/demos/", "agency/audit/",
        "jarvis/studio/ai/look.js", "jarvis/studio/site/dress.js", "jarvis/studio/site/color.js")     # the colours of the websites he has made for other people (2027-01-02): client sites too, never a page of Olympus
# neon purple only where the owner allows it (tests/test_no_greek_theme.py NEON list: the Home / money obsidian files); ice blue elsewhere
PURPLE = ("renaissance/obsidian", "renaissance/ob2", "renaissance/home8", "renaissance/pulse", "renaissance/data.css",
          "renaissance/money-hud", "renaissance/night.html")
WARN = re.compile(r"warn|amber|caution|pending|\blate\b|stale|\bhold\b|attention", re.I)
H_ICE, H_PURPLE, H_WARN = 204, 276, 28

HEX = re.compile(r"(?<![\w&])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F\w-])")
RGB = re.compile(r"(rgba?\(\s*)(\d{1,3})(\s*,\s*|\s+)(\d{1,3})(\s*,\s*|\s+)(\d{1,3})(?=\s*[,)/])")
TRIP = re.compile(r"(-rgb\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(?=\s*\))")
TRIP2 = re.compile(r"(-rgb\s*:\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(?=\s*[;}\"'!])")
OX = re.compile(r"\b0x([0-9a-fA-F]{6})\b")
VEC = re.compile(r"vec3\(\s*(\d*\.\d+|[01]\.?)\s*,\s*(\d*\.\d+|[01]\.?)\s*,\s*(\d*\.\d+|[01]\.?)\s*\)")   # GLSL colours


def is_gold(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return 34 <= h * 360 <= 60 and s >= .22 and .12 <= l <= .94


def turn(r, g, b, hue):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if hue == SILVER:                       # silver: the same lightness, almost no colour (a cool tint)
        hue, s = 214, min(s, 1) * .16
    if hue == H_WARN:
        s = max(s, .7)
    elif hue == H_PURPLE and l > .5:
        s = min(1, s * 1.05)
    rr, gg, bb = colorsys.hls_to_rgb(hue / 360, l, s)
    return round(rr * 255), round(gg * 255), round(bb * 255)


# the data hubs keep their own distinct hues (owner 2026-12-19): 03 Event clock green, 07 Twins silver, the Scout's Weaver silver silk
H_HUB03, SILVER = 142, -1
OVERRIDE = {"renaissance/hubs/s_calendar.js": H_HUB03, "renaissance/hubs/calendar.html": H_HUB03, "renaissance/hubs/calendar.css": H_HUB03,
            "renaissance/hubs/s_twins.js": SILVER, "renaissance/hubs/twins.html": SILVER, "renaissance/hubs/twins.css": SILVER,
            "renaissance/hubs/crawler.css": SILVER, "renaissance/hubs/s_scout.js": SILVER}


def hue_for(path):
    if path in OVERRIDE:
        return OVERRIDE[path]
    return H_PURPLE if path.startswith(PURPLE) else H_ICE


def fix_text(txt, hue, is_js=False):
    n = 0
    out = []
    for line in txt.split("\n"):
        hh = H_WARN if WARN.search(line) else hue

        def hx(m):
            nonlocal n
            v = m.group(1)
            full = "".join(c * 2 for c in v) if len(v) == 3 else v[:6]
            r, g, b = (int(full[i:i + 2], 16) for i in (0, 2, 4))
            if not is_gold(r, g, b):
                return m.group(0)
            n += 1
            nr = "%02x%02x%02x" % turn(r, g, b, hh)
            if v[:1].isupper() or (v.upper() == v and any(c.isalpha() for c in v)):
                nr = nr.upper()
            return "#" + nr + (v[6:] if len(v) == 8 else "")

        def rg(m):
            nonlocal n
            r, g, b = int(m.group(2)), int(m.group(4)), int(m.group(6))
            if max(r, g, b) > 255 or not is_gold(r, g, b):
                return m.group(0)
            n += 1
            a, b2, c = turn(r, g, b, hh)
            return "%s%d%s%d%s%d" % (m.group(1), a, m.group(3), b2, m.group(5), c)

        def ox(m):
            nonlocal n
            v = m.group(1)
            r, g, b = (int(v[i:i + 2], 16) for i in (0, 2, 4))
            if not is_gold(r, g, b):
                return m.group(0)
            n += 1
            return "0x%02x%02x%02x" % turn(r, g, b, hh)

        line = HEX.sub(hx, line)
        line = RGB.sub(rg, line)
        line = TRIP.sub(rg, line)
        line = TRIP2.sub(rg, line)
        def vec(m):
            nonlocal n
            if "." not in m.group(0)[5:]:
                return m.group(0)                      # vec3(1, 1, 0): maths, not a colour
            v = [float(x) for x in m.groups()]
            if max(v) > 1 or not is_gold(*(x * 255 for x in v)):
                return m.group(0)
            h, l, s = colorsys.rgb_to_hls(*v)
            if s < .3 or l > .86:                       # warm white light, not gold
                return m.group(0)
            n += 1
            return "vec3(%s)" % ", ".join("%.2f" % (x / 255) for x in turn(*(x * 255 for x in v), hh))

        if is_js:
            line = OX.sub(ox, line)
            line = VEC.sub(vec, line)
        out.append(line)
    return "\n".join(out), n


def files():
    for dp, dn, fn in os.walk(ROOT):
        rel = os.path.relpath(dp, ROOT).replace("\\", "/")
        rel = "" if rel == "." else rel + "/"
        if rel.startswith(SKIP) or "/vendor" in "/" + rel or "node_modules" in rel:
            continue
        for f in fn:
            if not f.endswith((".css", ".html", ".js", ".svg", ".mjs")) or ".min." in f or f in ("sw.js",):
                continue
            p = rel + f
            if p.startswith(SKIP):
                continue
            if os.path.getsize(os.path.join(ROOT, p)) > 900_000:
                continue
            yield p


# the owner-pinned shared files a helper never edits (CLAUDE.md); the lead changes those
NEVER = {"sw.js", "jarvis/apps.js", "olympus/olympus.js", "olympus/apps-list.js"}   # apps-list.js is built from the two


def main(write=False, only=None):
    total = 0
    for p in files():
        if p in NEVER or (only and not p.startswith(tuple(only))):
            continue
        fp = os.path.join(ROOT, p)
        txt = open(fp, encoding="utf-8", errors="surrogateescape").read()
        new, n = fix_text(txt, hue_for(p), p.endswith((".js", ".mjs", ".html")))
        if n:
            total += n
            print("%5d  %s" % (n, p))
            if write:
                open(fp, "w", encoding="utf-8", errors="surrogateescape", newline="").write(new)
    print("%d gold literals %s" % (total, "rewritten" if write else "found (dry run, --write to rewrite)"))


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    main("--write" in sys.argv, only or None)


def degold_image(path, hue=H_ICE, lo=30):
    """the same rule on a picture's pixels (the old app icons: gold candles / rims): gold hue -> hue, saturation and lightness kept"""
    import numpy as np
    from PIL import Image
    im = Image.open(path)
    mode = im.mode
    rgba = np.asarray(im.convert("RGBA")).astype(np.float32) / 255
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    mx, mn = rgba[..., :3].max(-1), rgba[..., :3].min(-1)
    l, d = (mx + mn) / 2, mx - mn
    s = np.where(d == 0, 0, d / np.maximum(1e-6, 1 - np.abs(2 * l - 1)))
    h = np.zeros_like(l)
    m = d > 0
    rc = np.where(m & (mx == r), ((g - b) / np.maximum(d, 1e-6)) % 6, 0)
    gc = np.where(m & (mx == g) & (mx != r), (b - r) / np.maximum(d, 1e-6) + 2, 0)
    bc = np.where(m & (mx == b) & (mx != r) & (mx != g), (r - g) / np.maximum(d, 1e-6) + 4, 0)
    h = (rc + gc + bc) * 60
    sel = (h >= lo) & (h <= 62) & (s >= .2) & (l >= .08) & (l <= .95)
    if not sel.any():
        return 0
    c = (1 - np.abs(2 * l - 1)) * s
    hp = hue / 60
    x = c * (1 - abs(hp % 2 - 1))
    k = int(hp)
    rgb1 = [(c, x, 0 * c), (x, c, 0 * c), (0 * c, c, x), (0 * c, x, c), (x, 0 * c, c), (c, 0 * c, x)][k]
    mm = l - c / 2
    out = rgba.copy()
    for i in range(3):
        out[..., i] = np.where(sel, rgb1[i] + mm, rgba[..., i])
    res = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype("uint8"), "RGBA")
    if mode != "RGBA":
        res = res.convert(mode if mode in ("RGB", "L", "P") else "RGB")
    res.save(path)
    return int(sel.sum())
