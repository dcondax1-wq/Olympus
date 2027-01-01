"""EVERY PAGE OF HIS MOVES (owner 2027-01-01: "Move every page"): puts renaissance/motion.js as the FIRST script of every page that is his.

    python3 tools/motion_tag.py --check [DIR]     which pages miss it, or load it too late (exit 1)
    python3 tools/motion_tag.py --apply [DIR]     writes it in (a second run changes nothing); gh_publish.py runs this on what it publishes, so a page a builder wrote again never loses it

Not his, left alone: the customers' sample sites (each visitor's own setting counts there), pages that only send you on, and parts without a <head>.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "tools", "web_public")
# in agency/ only his own screens carry the light / dark button (renaissance/theme.js); everything else there is a customer's page or a sample of one
HIS_SCREEN = re.compile(r"renaissance/theme\.js")
TAG = re.compile(r'<script\b[^>]*\brenaissance/motion\.js[^>]*></script>|<script\b[^>]*src="(?:\./)?motion\.js[^>]*></script>')
SCRIPT = re.compile(r"<script\b(?![^>]*type=[\"']application/(?:ld\+)?json)[^>]*>", re.I)
COMMENT = re.compile(r"<!--.*?-->", re.S)


def version(site: str = SITE) -> str:
    """the ?v= the JARVIS page uses: bump_versions.py keeps that one right"""
    try:
        with open(os.path.join(site, "renaissance", "more.html"), encoding="utf-8") as f:
            return re.search(r"motion\.js\?v=(\w+)", f.read()).group(1)
    except (OSError, AttributeError):
        return "2"


def his(rel: str, html: str) -> bool:
    rel = rel.replace(os.sep, "/")
    if rel.startswith("agency/") and not HIS_SCREEN.search(html):
        return False
    if not re.search(r"<head\b", html, re.I):
        return False
    return not (re.search(r'http-equiv=["\']?refresh', html, re.I) or ("location.replace" in html and len(html) < 3000))


def first(html: str) -> bool:
    """is it there, and before every other script?"""
    bare = COMMENT.sub(lambda m: " " * len(m.group(0)), html)
    t, s = TAG.search(bare), SCRIPT.search(bare)
    return bool(t and s and t.start() == s.start())


def put(rel: str, html: str, v: str) -> str:
    if first(html):
        return html
    html = re.sub(r"[ \t]*(?:" + TAG.pattern + r")\n?", "", html)
    up = "/" if rel == "404.html" else "../" * rel.replace(os.sep, "/").count("/")
    tag = f'<script src="{up}renaissance/motion.js?v={v}"></script>'
    bare = COMMENT.sub(lambda m: " " * len(m.group(0)), html)
    s, head, end = SCRIPT.search(bare), re.search(r"<head\b[^>]*>", bare, re.I), re.search(r"</head>", bare, re.I)
    if s and end and s.start() < end.start():
        line = html.rfind("\n", 0, s.start()) + 1
        pad = html[line:s.start()]
        return html[:s.start()] + tag + ("\n" + pad if not pad.strip() else "") + html[s.start():]
    m = re.search(r"<meta\b[^>]*charset[^>]*>", bare, re.I)          # no script in the head: right after the charset, before the styles
    at = m.end() if m and end and m.end() < end.start() else head.end()
    return html[:at] + "\n" + tag + html[at:]


def pages(site: str = SITE):
    for base, dirs, files in os.walk(site):
        rel = os.path.relpath(base, site).replace(os.sep, "/")
        if rel == "agency/f":
            dirs[:] = []
            continue
        for f in files:
            if f.endswith(".html"):
                p = os.path.join(base, f)
                with open(p, encoding="utf-8", errors="surrogateescape", newline="") as fh:
                    yield os.path.relpath(p, site).replace(os.sep, "/"), p, fh.read()


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    dirs = [x for x in a if not x.startswith("-")]
    site = os.path.abspath(dirs[0]) if dirs else SITE
    v, n, miss = version(site), 0, []
    for rel, p, html in pages(site):
        if not his(rel, html):
            continue
        n += 1
        if first(html):
            continue
        miss.append(rel)
        if "--apply" in a:
            with open(p, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
                fh.write(put(rel, html, v))
    if "--apply" in a:
        print(f"[OK] motion: {n} pages are his, {len(miss)} written now")
        return 0
    print(f"{'[FIX]' if miss else '[OK]'} motion: {n} pages are his, {len(miss)} without it" + "".join("\n  " + m for m in miss[:40]))
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
