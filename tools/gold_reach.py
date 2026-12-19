"""Which Olympus pages can the owner reach? (owner 2026-12-19 gold sweep)

Static crawl from renaissance/home.html, index.html, renaissance/data.html and every href in renaissance/rooms.js:
follows href/src attributes and any 'something.html' string inside the HTML and the JS it loads, up to depth 4.
python tools/gold_reach.py            -> prints reachable pages and legacy pages nobody links to
python tools/gold_reach.py --json     -> machine form (used by tests/test_no_gold.py)
"""
import json, os, re, sys
from urllib.parse import urlsplit

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web_public")
SEEDS = ["renaissance/home.html", "index.html", "renaissance/data.html"]
REF = re.compile(r"""(?:href|src|data-href|action)\s*=\s*["']([^"'#?]+)|["'`]([\w./%-]+\.(?:html|js|json))(?:[?#][^"'`]*)?["'`]""")
SKIP_DIRS = ("agency/demos/", "agency/audit/", "agency/sites/")   # generated client demo sites, not Olympus pages


def _norm(base, ref):
    ref = ref.strip()
    if not ref or ref.startswith(("http:", "https:", "data:", "mailto:", "tel:", "javascript:", "//", "blob:")):
        return None
    ref = urlsplit(ref).path
    p = os.path.normpath(os.path.join(os.path.dirname(base), ref)).replace("\\", "/")
    if p.startswith(".."):
        return None
    full = os.path.join(ROOT, p)
    if os.path.isdir(full):
        p = (p.rstrip("/") + "/index.html").lstrip("./")
        full = os.path.join(ROOT, p)
    return p if os.path.isfile(full) else None


def _try_all(base, ref):
    """A string in a JS file may be relative to the page or to the script; take every candidate that exists."""
    out = []
    for b in base:
        q = _norm(b, ref)
        if q:
            out.append(q)
    return out


def crawl(depth=4):
    seeds = list(SEEDS)
    rooms = open(os.path.join(ROOT, "renaissance/rooms.js"), encoding="utf-8").read()
    for h in re.findall(r'"href":\s*"([^"]+)"', rooms):
        q = _norm("renaissance/rooms.js", h)
        if q:
            seeds.append(q)
    pages = {}
    frontier = [(s, 0) for s in seeds]
    while frontier:
        page, d = frontier.pop(0)
        if page in pages or any(page.startswith(s) for s in SKIP_DIRS):
            continue
        pages[page] = d
        # the page plus the scripts / json it loads (one hop), read for more .html strings
        files, i = [page], 0
        while i < len(files):
            f = files[i]; i += 1
            try:
                txt = open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for m in REF.finditer(txt):
                ref = m.group(1) or m.group(2)
                for q in _try_all([f, page], ref):
                    if q.endswith(".html"):
                        if d < depth and q not in pages:
                            frontier.append((q, d + 1))
                    elif q.endswith((".js", ".json")) and q not in files and len(files) < 400:
                        files.append(q)
    return pages


def all_pages():
    out = []
    for dp, dn, fn in os.walk(ROOT):
        for f in fn:
            if f.endswith(".html"):
                p = os.path.relpath(os.path.join(dp, f), ROOT).replace("\\", "/")
                if not any(p.startswith(s) for s in SKIP_DIRS):
                    out.append(p)
    return sorted(out)


if __name__ == "__main__":
    reach = crawl()
    legacy = [p for p in all_pages() if p not in reach]
    if "--json" in sys.argv:
        print(json.dumps({"reachable": sorted(reach), "legacy": legacy}, indent=1))
    else:
        print("REACHABLE (%d)" % len(reach))
        for p in sorted(reach):
            print("  ", reach[p], p)
        print("LEGACY, nobody links (%d)" % len(legacy))
        for p in legacy:
            print("   ", p)
