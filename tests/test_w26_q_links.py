"""Wave 12-26, lane q-links: no dead links on the site, and the button robot itself (no browser, no network, a few seconds).

    python -X utf8 -m tests.test_w26_q_links

a. the paper check of tools/button_robot.py over the real site: every link, script, picture and import on every page he can reach has a file,
   every entry of the site's map (renaissance/rooms.js) opens, every file the service workers save for offline exists
b. the robot on a made-up site with one of each fault: it must find them (a robot that finds nothing proves nothing)
c. what q-links fixed stays fixed: the site's own 404 page, JARVIS reading his files from any folder depth, research answers that open a page
"""
from __future__ import annotations

import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import button_robot as B  # noqa: E402

RES = []


def check(name, cond, detail=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(detail)[:500]})" if detail and not cond else ""))


def site():
    t = B.Tree()
    pages, dead, stubs = B.crawl(t, skip=("agency/demos/",))
    check(f"a. {len(pages)} pages reached, no dead link, script, picture or import", len(pages) + len(stubs) > 120 and not dead,
          [(d["page"], d["to"], d["via"]) for d in dead[:6]])
    check("a. every old page sends him to a page that exists", stubs and all(stubs.values()), stubs)
    gone = [(n, p) for n, p, _ in B.rooms(t) if not t.find(p)]
    check("a. every entry of the site's map opens", len(B.rooms(t)) > 50 and not gone, gone)
    miss = [w for w in B.worker_lists(t) if w["kind"] != "folder not on OTHER_APPS"]
    check("a. every file the workers save for offline exists", not miss, miss)


def fake():
    d = tempfile.mkdtemp(prefix="le_robot_")
    os.makedirs(os.path.join(d, "app"))
    w = lambda p, s: open(os.path.join(d, p), "w", encoding="utf-8").write(s)      # noqa: E731
    w("index.html", '<a href="app/">ok</a><a href="gone.html">x</a><!-- <a href="hidden.html"> --><a href="old.html">o</a><script src="app/a.js?v=1"></script><img src="no.png">')
    w("old.html", "<script>(function () { if (navigator.webdriver) return;\n location.replace('' + \"app/index.html\"); })();</script><a href='never.html'>n</a>")
    w("app/index.html", '<a href="../index.html#x">up</a><a href="https://example.com/z.html">out</a><script>location.href = "nowhere.html";</script>')
    w("app/a.js", "import './b.js'; // import './comment.js'\nconst u = 'https://x.y/z'; fetch('app/missing.json'); const h = { \"href\": 'app/index.html' };")
    w("sw.js", "const SHELL = ['./', './lost.css'];\nconst OTHER_APPS = ['deleted/'];")
    t = B.Tree(d)
    pages, dead, stubs = B.crawl(t, start=("index.html",))
    got = {x["to"] for x in dead}
    check("b. finds the dead link, picture, import, fetch and inline link; nothing else", got == {"gone.html", "no.png", "app/b.js", "app/missing.json", "app/nowhere.html"}, got)
    check("b. an old page that sends him on is not read as a page", stubs == {"old.html": "app/index.html"} and "old.html" not in pages, (stubs, pages))
    kinds = {(x["kind"], x["ref"]) for x in B.worker_lists(t)}
    check("b. finds the worker's missing file, the unlisted folder and the deleted one",
          kinds == {("missing file", "./lost.css"), ("folder not on OTHER_APPS", "app/"), ("OTHER_APPS names a folder that is gone", "deleted/")}, kinds)
    check("b. strings survive the comment stripper", "https://x.y/z" in B.strip_js("a = 'https://x.y/z'; /* no */ // no") and "no" not in B.strip_js("a = 1; /* no */ // no"))


def kept():
    t = B.Tree()
    p = t.text("404.html")
    check("c. 404.html: paths from the top of the site (it is shown at any depth), a way Home, the light / dark switch",
          p and not re.findall(r"""(?:href|src)=["'](?!/|https?:|#)[^"']+""", p) and "/renaissance/home.html" in p and "/renaissance/theme.js" in p and "data-theme-slot" in p)
    old = re.search(r"var OLD = \{(.*?)\};", p, re.S)
    tos = re.findall(r"'(/[^']+)'", old.group(1)) if old else []
    check("c. every old name it forwards opens a page", len(tos) >= 6 and all(t.find(x) for x in tos), tos)
    check("c. JARVIS counts his files from the jarvis/ folder, not from the page he stands on",
          all("import.meta.url" in t.text(f"jarvis/{f}") for f in ("data.js", "jdata.js", "brain.js")) and "fetchFn(siteUrl(url)" in t.text("jarvis/jdata.js")
          and "fetch(siteUrl(url)" in t.text("jarvis/data.js"))
    bad = [f for f in ("judge", "briefs", "ask") if re.search(r"'\.\./research/'", t.text(f"renaissance/intel/{f}.js"))]
    check("c. a research answer opens its own note, not the research/ folder (it has no page)", not bad, bad)
    empty = [f for f in t.files if f.endswith((".json", ".js", ".html", ".css")) and os.path.getsize(os.path.join(B.WEB, *f.split("/"))) == 0]
    check("c. no empty file on the site", not empty, empty)


if __name__ == "__main__":
    site()
    fake()
    kept()
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if all(RES) else "  FAILURES"))
    sys.exit(0 if all(RES) else 1)
