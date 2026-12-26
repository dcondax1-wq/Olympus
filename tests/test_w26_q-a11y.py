"""Accessibility guards from the 12-26 sweep of every page in rooms.js. No browser, no network, a few seconds.

    python -X utf8 tests/test_w26_q-a11y.py

The full check with a browser: tools/a11y/rooms_sweep.cjs (run it with --only a few pages at a time, the browser lock is shared).
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
FAILS = []


def read(p):
    with open(os.path.join(WEB, p), encoding="utf-8") as f:
        return f.read()


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{str(info)[:300]}]"))
    if not ok:
        FAILS.append(name)


def rgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def lum(c):
    r, g, b = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * r + .7152 * g + .0722 * b


def ratio(a, b):
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def negative(c):
    """what chrome.css shows in the other scheme: invert(1) hue-rotate(180deg)"""
    m = ((-.574, 1.43, .144), (.426, .43, .144), (.426, 1.43, -.856))
    i = [1 - v for v in c]
    return [min(1, max(0, sum(k * v for k, v in zip(row, i)))) for row in m]


def small_sizes(css):
    """(selector, px) of every HTML text size between 9 and 12.99 px"""
    out = []
    for sel, body in re.findall(r"([^{};]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
        if re.search(r"svg|\btext\b|kbd", sel):
            continue
        for n, u in re.findall(r"(?:font-size\s*:\s*|(?<![-\w])font\s*:\s*(?:[a-z0-9]+\s+)*?)(\d*\.?\d+)(px|rem)\b", body):
            px = float(n) * (16 if u == "rem" else 1)
            if 9 <= px < 12.95:
                out.append((sel.strip()[-50:], px))
    return out


def main():
    for f in ("deepfield/ui.css", "renaissance/graph.css", "renaissance/ob2.css", "nq/terminal.css", "nq/nqdesk.css"):
        s = small_sizes(read(f))
        check(f"{f}: no text under 13 px", not s, s[:5])
    chrome = read("renaissance/chrome.css")
    bar = re.search(r"nav\.oc-tabbar a \{[^}]*?font: 500 (\d+)px", chrome)
    check("tab bar labels are 13 px", bar and int(bar[1]) >= 13)

    # light mode of the dark pages is a negative: its accents must still read on the tinted cards
    card = negative(rgb("#1a1b1e"))
    for var in ("acc-ink", "neg-ink", "faint", "warn"):
        m = re.search(r"--%s: (#[0-9a-f]{6})" % var, chrome)
        r = ratio(negative(rgb(m[1])), card) if m else 0
        check(f"light mode --{var} reads on a card", r >= 4.5, r)
    check("the tab bar is solid under the negative", len(re.findall(r'data-scheme="(?:light|dark)"\] nav\.oc-tabbar \{ background: #', chrome)) == 2)

    ui = read("deepfield/ui.css")
    for scheme, block in (("dark", ui.split("html[data-scheme=light]")[0]), ("light", ui.split("html[data-scheme=light]")[1])):
        v = dict(re.findall(r"--([\w-]+):(#[0-9A-Fa-f]{6})", block.split("}")[0] if scheme == "light" else block))
        for k in ("mute", "faint", "up", "down"):
            r = ratio(rgb(v[k]), rgb(v["panel"]))
            check(f"Deep Field {scheme} --{k} on a panel", r >= 4.5, r)

    for f in ("nq/terminal.html", "nq/trainer.html"):
        h = read(f)
        check(f"{f}: one h1 inside one main", h.count("<h1") == 1 and h.count("<main") == 1 and h.count("</main>") == 1)
    check("pc/: a main landmark", read("pc/index.html").count("<main") == 1)
    check("the closed account sheet cannot take focus", re.search(r'id="cineSheet"[^>]*\binert\b', read("nq/index.html")) and "inert = false" in read("nq/cinema.js"))
    check("graph tabs: the tablist holds only tabs", '<div role="tablist"' in read("renaissance/graph.html"))
    bad = [os.path.relpath(p, WEB) for p in glob.glob(os.path.join(WEB, "renaissance", "*.html"))
           if re.search(r"user-scalable\s*=\s*no|maximum-scale\s*=\s*1\b", open(p, encoding="utf-8").read())]
    check("no page blocks pinch zoom", not bad, bad)
    print("all fine" if not FAILS else f"{len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
