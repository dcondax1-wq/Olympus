#!/usr/bin/env python3
"""Link robot (tools/button_robot.py is the older robot that taps every control): follows every link and presses every button of the phone site, and says plainly what is dead (wave 12-26, lane q-links).

    python -X utf8 tools/link_robot.py                         the paper check (no browser, ~20 s): every link, script, picture, import and
                                                                 service-worker list on every page he can reach -> does the file exist?
    python -X utf8 tools/link_robot.py --live-tree <folder>    also use a clone of the Pages repo: the files only the publish makes
                                                                 (data.json, icons/, ...) count as there, and what is NOT published is named
    flock -w 900 /tmp/olympus_browser.lock python -X utf8 tools/link_robot.py --press [--pages a.html,b.html] [--json out.json]
                                                                 a real browser (iPhone 16 Pro size): opens each page, presses every button once,
                                                                 lists errors, missing files, buttons that do nothing
    flock ... python -X utf8 tools/link_robot.py --offline     opens each page once with signal, cuts it, opens it again

Read only: serves the files from this folder on a private local port, blocks every other address and every POST, never touches the PC, the bot,
an account or the real site. Exit 1 when something is dead. The analysis is plain functions: tests/test_w26_q_links.py checks them without a browser.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import posixpath
import re
import ssl
import subprocess
import sys
import tempfile
import threading
from urllib.parse import unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
# made by the site build (tools/build_web_dashboard.py) or by the PC, so not in the repo folder: there on the site, not a dead link
BUILT = re.compile(r"^(data\.json|home\.json|intel\.json|live\.json|lab/|study/|money/|icons/|runs/|charts/|replays/|writeups/|datacity/|props/|api/|kalshi/(?:kit\.json|\w+\.py|\w+\.md)$|pc/move_bot\.ps1$)")
NOT_PUBLISHED = ("charts/", "replays/", "writeups/", "mind/", "fx/")          # tools/pc_publish.LITE_EXCLUDE + the space.html source folder
# asked for only on the PC's own link (or answered calmly when missing): read by hand 12-26, each line says who asks
OPTIONAL = {"business/lab_pc.json": "the PC's own nightly file; the page then reads lab.json",
            "agency/my_leads.json": "agency.js skips it on github.io", "business/business.json": "business.js asks on the PC link only",
            "day/day.json": "planner.js asks on the PC link only", "day/inbox.json": "planner.js asks on the PC link only",
            "money/household.json": "household.js asks on the PC link only", "inbox/board": "a POST to the PC's own link",
            "kalshi.json": "the PC publishes it when the Kalshi server is linked; asked once",
            "money/scoreboard.json": "PC link only; ledger.js remembers a miss", "writeups/index.json": "PC only; Clio falls back to its own hub.json",
            "alerts.json": "PC only; stoa.js takes a miss as none",
            "push_key.json": "the PC serves it; main.js takes a miss as 'no key'"}
# a page kept only as text to look at (its broken links are the point): fetched by the named script, never opened. The test holds both halves
SAMPLES = {"agency/seo/sample.html": "agency/seo/seostore.js"}     # the made-up "before" page the SEO check is shown on
START = ("index.html", "jarvis/index.html", "renaissance/home.html")
SKIP_SCHEME = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#|$)", re.I)
FILEISH = re.compile(r"\.(?:html?|js|mjs|css|json|png|jpe?g|webp|svg|gif|ico|mp4|webm|m4a|mp3|wav|woff2?|wasm|glb|bin|csv|txt|md|pdf|webmanifest|ics|zip|xml)$", re.I)

ATTR = re.compile(r"""<(\w+)\b([^>]*?)\s(href|src|poster|data-href|data-src|action)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", re.I | re.S)
TAG = re.compile(r"<(a|link|script|img|source|video|audio|iframe|form|area|use|image|button)\b((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>", re.I)
ATTRS = re.compile(r"""([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""")
COMMENT_HTML = re.compile(r"<!--.*?-->", re.S)
SCRIPT = re.compile(r"<script\b((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>(.*?)</script>", re.I | re.S)
IMPORT = re.compile(r"""(?:\bimport\s*\(\s*|\bfrom\s*|\bimport\s+)(['"])((?:\.{1,2}/|/)[^'"`$\s]+)\1""")
META_URL = re.compile(r"""new\s+URL\(\s*(['"`])([^'"`$]+)\1\s*,\s*(?:import\.meta\.url|document\.currentScript\.src)""")
JS_LINK = re.compile(r"""(?:\bhref\s*=\s*\\?["']|\b(?:href|url|link|to|page|src)["']?\s*:\s*["'`]|location(?:\.href)?\s*=\s*["'`]|\.(?:href|src)\s*=\s*["'`]|\b(?:location\.(?:assign|replace)|window\.open|open|fetch|getJSON|loadJSON|getJson|J)\(\s*["'`])((?:\.{0,2}/)?[\w@.%~/-]+(?:\?[^"'`<>\s$\\{]*)?(?:#[^"'`<>\s$\\{]*)?)(?=\\?["'`](?!\s*\+))""")
CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)""")


def strip_js(text):
    """Comments out, strings kept (a small scanner: a regex would eat 'https://')."""
    out, i, n, q = [], 0, len(text), ""
    prev = ""
    while i < n:
        c = text[i]
        if q:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == q or (c == "\n" and q != "`"):
                q = ""
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/" and prev != "\\":
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and prev in "(,=:[!&|?{};\n" or (c == "/" and not prev):          # a regex literal: copy it whole
            j, cls = i + 1, False
            while j < n and text[j] != "\n":
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "[":
                    cls = True
                elif text[j] == "]":
                    cls = False
                elif text[j] == "/" and not cls:
                    break
                j += 1
            out.append(text[i:j + 1])
            i, prev = j + 1, "/"
            continue
        if c in "'\"`":
            q = c
        out.append(c)
        if not c.isspace() or c == "\n":
            prev = c
        i += 1
    return "".join(out)


def keep_of(tree):
    """The app folders a person may open; olympus/gate-nav.js sends every other page that loads it to Home."""
    m = re.search(r"KEEP = /\^\(([\w|]+)\)\$/", tree.text("olympus/gate-nav.js"))
    return set(m.group(1).split("|")) if m else None


class Tree:
    """The site's files: this folder first, then (optional) a clone of the published site for the files only the build makes."""

    def __init__(self, web=WEB, live=None):
        self.web, self.live, self._txt = web, live, {}
        self.files, self.live_files = self._walk(web), self._walk(live) if live else set()

    @staticmethod
    def _walk(top):
        got = set()
        for base, dirs, files in os.walk(top):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
            rel = os.path.relpath(base, top).replace(os.sep, "/")
            got.update(f if rel == "." else f"{rel}/{f}" for f in files)
        return got

    def find(self, rel):
        """site path -> the file GitHub Pages answers with, or None. Case matters there (and not on Windows)."""
        rel = rel.lstrip("/")
        for have in (self.files, self.live_files):
            for cand in ((rel + "index.html",) if rel == "" or rel.endswith("/") else (rel, rel + "/index.html", rel + ".html")):
                if cand in have:
                    return cand
        return None

    def published(self, rel):
        return not rel.startswith(NOT_PUBLISHED)

    def text(self, rel):
        if rel not in self._txt:
            top = self.web if rel in self.files else self.live
            try:
                with open(os.path.join(top, *rel.split("/")), encoding="utf-8") as fh:
                    self._txt[rel] = fh.read()
            except (OSError, UnicodeDecodeError, TypeError):
                self._txt[rel] = ""
        return self._txt[rel]


def resolve(base, ref):
    """page or script path + a reference -> (site path, query, hash); None = leaves the site or is not a path. '../' above the top is '!up'."""
    ref = ref.strip().replace("&amp;", "&")
    if SKIP_SCHEME.match(ref):
        return None
    u = urlsplit(ref)
    path = unquote(u.path)
    if not path:
        return base, u.query, u.fragment
    p = path.lstrip("/") if path.startswith("/") else posixpath.join(posixpath.dirname(base), path)
    tail = "/" if path.endswith(("/", "/.", "/..")) or path in (".", "..") else ""
    p = posixpath.normpath(p)
    if p.startswith(".."):
        return "!up/" + p, u.query, u.fragment
    return ("" if p == "." else p + tail), u.query, u.fragment


def html_refs(text):
    """[(tag, attribute, value, attributes)] of a page, comments and inline scripts left out."""
    text = SCRIPT.sub(lambda m: f"<script{m.group(1)}></script>", COMMENT_HTML.sub("", text))
    out = []
    for m in TAG.finditer(text):
        at = {a.group(1).lower(): (a.group(2) or a.group(3) or a.group(4) or "") for a in ATTRS.finditer(m.group(2))}
        for k in ("href", "src", "poster", "data-href", "data-src", "xlink:href"):
            if k in at:
                out.append((m.group(1).lower(), k, at[k], at))
        for part in at.get("srcset", "").split(","):
            if part.strip():
                out.append((m.group(1).lower(), "srcset", part.split()[0], at))
    return out


def base_of(page, text):
    m = re.search(r"<base\b[^>]*href=[\"']([^\"']+)", text, re.I)
    if m:
        r = resolve(page, m.group(1))
        return (r[0] if r else page) or "index.html"
    return page


def js_refs(text):
    """(module references: relative to the script, page references: relative to the page) of one script."""
    s = strip_js(text)
    mods = [m.group(2) for m in IMPORT.finditer(s)] + [m.group(2) for m in META_URL.finditer(s) if FILEISH.search(m.group(2).split("?")[0])]
    return mods, [m.group(1) for m in JS_LINK.finditer(s) if "/" in m.group(1) or FILEISH.search(m.group(1).split("?")[0].split("#")[0])]


def redirect_of(text):
    """Where a stub page sends him, or None. An old page kept only for its tests ("never for an automated browser") counts as a stub."""
    m = re.search(r"navigator\.webdriver[^\n]*\) return;\s*(?:var [^\n]*\n\s*)?location\.replace\(([^;\n]*)\);", text)
    if m:
        lits = [x for _, x in re.findall(r"(['\"])(.*?)\1", m.group(1)) if ".html" in x]
        if lits:
            return ("../" if "'../'" in m.group(1) and not lits[-1].startswith("../") else "") + lits[-1]
    m = re.search(r"<meta[^>]+http-equiv=[\"']?refresh[\"']?[^>]*content=[\"'][^\"']*url=([^\"'>]+)", text, re.I)
    if m:
        return m.group(1).strip()
    if len(text) < 4000:
        m = re.search(r"location\.replace\(\s*['\"]([^'\"]+)", text)
        if m:
            return m.group(1)
    return None


def crawl(tree, start=START, skip=(), stay=False):
    """Follow every link from the start pages. -> (pages he can see {path: parent}, dead [{page, ref, to, how, via}], stubs {old page: where it goes})"""
    pages, dead, queue, cache, stubs, keep = {}, [], [], {}, {}, keep_of(tree)

    def push(p, parent):
        if p not in pages and p not in SAMPLES and not p.startswith(tuple(skip) or ("\0",)):
            pages[p] = parent
            queue.append(p)
    for s in [*start, *(p for _, p, _ in rooms(tree))]:
        s = tree.find(s)
        if s:
            push(s, "")

    def check(page, base, ref, how, via=""):
        r = resolve(base, ref)
        if r is None or r[0] in OPTIONAL or not r[0].strip("/"):
            return "index.html" if r and not r[0].strip("/") else None
        to = r[0]
        hit = None if to.startswith("!up") else tree.find(to)
        if hit is None and how == "js":                       # a list of doors keeps paths from the top of the site (or from its own folder)
            if ref.startswith(("research/writeups/", "docs/", "handoff/")):
                return None                                   # the name of a file in the repo, shown as a source
            if not FILEISH.search(ref.split("?")[0].split("#")[0]) and not ref.split("?")[0].split("#")[0].endswith("/"):
                return None                                   # a word with a slash in it, not a link
            for other in ("index.html", via):
                r2 = resolve(other, ref) if other else None
                if r2 and not tree.live and BUILT.match(r2[0]):
                    return None
                hit = hit or (tree.find(r2[0]) if r2 and not r2[0].startswith("!up") else None)
        if hit is None:
            if not BUILT.match(to) or (tree.live and not to.startswith(("live.json", "api/"))):
                dead.append({"page": page, "ref": ref, "to": to, "how": how, "via": via})
            return None
        if not tree.published(hit):
            dead.append({"page": page, "ref": ref, "to": to, "how": how + " (in the repo, never published)", "via": via})
        return hit

    def script(page, rel, seen):
        if rel in seen:
            return
        seen.add(rel)
        if rel not in cache:
            cache[rel] = js_refs(tree.text(rel))
        mods, links = cache[rel]
        for m in mods:
            if not FILEISH.search(m.split("?")[0]):
                continue
            hit = check(rel, rel, m, "import", rel)
            if hit and hit.endswith((".js", ".mjs")):
                script(page, hit, seen)
        for ln in links:
            to = check(page, base, ln, "js", rel)
            if to and to.endswith(".html"):
                push(to, page)

    while queue:
        page = queue.pop(0)
        text = tree.text(page)
        base, seen = base_of(page, text), set()
        go = redirect_of(text)
        if keep and "/" in page and page.split("/")[0] not in keep and re.search(r"gate-nav\.js|olympus/olympus\.js", text) and not stay:
            stubs[page] = "renaissance/home.html"
            push("renaissance/home.html", page)
            continue
        if go and "navigator.webdriver" in text and not stay:                          # he never sees the old page: only where it sends him counts
            hit = check(page, base, go, "redirect")
            stubs[page] = hit
            if hit:
                push(hit, page)
            continue
        for tag, attr, val, at in html_refs(text):
            if "${" in val or "' +" in val or "{{" in val:
                continue
            hit = check(page, base, val, tag)
            if hit and hit.endswith(".html") and tag in ("a", "area", "iframe", "button"):
                push(hit, page)
            if hit and tag == "script" and hit.endswith((".js", ".mjs")):
                script(page, hit, seen)
            if hit and hit.endswith(".css") and hit not in cache:
                cache[hit] = 1
                for u in CSS_URL.findall(re.sub(r"/\*.*?\*/", "", tree.text(hit), flags=re.S)):
                    u.startswith(("#", "%23")) or check(hit, hit, u, "css")
        if go:
            hit = check(page, base, go, "redirect")
            if hit and hit.endswith(".html"):
                push(hit, page)
        for m in SCRIPT.finditer(COMMENT_HTML.sub("", text)):
            if m.group(2).strip() and "json" not in m.group(1):
                mods, links = js_refs(m.group(2))
                for x in mods:
                    hit = check(page, base, x, "import")
                    if hit and hit.endswith((".js", ".mjs")):
                        script(page, hit, seen)
                for x in links:
                    hit = check(page, base, x, "js")
                    if hit and hit.endswith(".html"):
                        push(hit, page)
    uniq = {(d["page"], d["to"], d["via"], d["how"]): d for d in dead}
    return {p: v for p, v in pages.items() if p not in stubs}, list(uniq.values()), stubs


def wrong_doors(tree, pages, stubs):
    """Links written on a page he can see that open an old page, so he lands on Home (or its new page) instead of what the link says.
    Pages that load gate-nav.js are left out: it points such links at the new page by itself."""
    out = []
    for page in pages:
        text = tree.text(page)
        if re.search(r"gate-nav\.js|olympus/olympus\.js", text) or page.startswith("agency/demos/"):
            continue
        base, todo, seen = base_of(page, text), [(page, val) for tag, _, val, _ in html_refs(text) if tag == "a"], set()
        queue = [r[0] for tag, _, val, _ in html_refs(text) if tag == "script" for r in [resolve(base, val)] if r]
        for m in SCRIPT.finditer(COMMENT_HTML.sub("", text)):
            mods, links = js_refs(m.group(2)) if m.group(2).strip() and "json" not in m.group(1) else ([], [])
            todo += [(page, x) for x in links]
            queue += [r[0] for x in mods for r in [resolve(base, x)] if r]
        while queue:
            hit = tree.find(queue.pop())
            if hit and hit not in seen and hit.endswith((".js", ".mjs")):
                seen.add(hit)
                mods, links = js_refs(tree.text(hit))
                todo += [(hit, x) for x in links]
                queue += [r[0] for x in mods for r in [resolve(hit, x)] if r]
        for via, ref in todo:
            r = resolve(base, ref)
            hit = tree.find(r[0]) if r and not r[0].startswith("!up") else None
            if hit in stubs:
                out.append((page, via, ref, stubs[hit]))
    return sorted(set(out))


def rooms(tree):
    """Every entry of the site's one map (renaissance/rooms.js) -> [(name, page path, hash)]"""
    m = re.search(r"/\*ROOMS\*/(.*?)/\*END ROOMS\*/", tree.text("renaissance/rooms.js"), re.S)
    out = []
    for room in json.loads(m.group(1)) if m else []:
        for it in room["items"]:
            r = resolve("renaissance/rooms.js", it["href"])
            out.append((it["t"], r[0], r[2]))
    return out


def worker_lists(tree):
    """Files a service worker saves for offline that do not exist, app folders missing from its list, and names on the list with no folder."""
    out = []
    for sw in ("sw.js", "jarvis/sw.js", "kalshi/sw.js"):
        s = strip_js(tree.text(sw))
        for m in re.finditer(r"const (SHELL|CORE|FILES|ASSETS|PRECACHE)\s*=\s*\[(.*?)\];", s, re.S):
            for ref in re.findall(r"['\"]([^'\"]+)['\"]", m.group(2)):
                r = resolve(sw, ref)
                if r and not tree.find(r[0]) and not (BUILT.match(r[0]) and not tree.live):
                    out.append({"sw": sw, "kind": "missing file", "ref": ref})
        for ref in re.findall(r"importScripts\(\s*['\"]([^'\"]+)", s):
            r = resolve(sw, ref)
            if r and not tree.find(r[0]):
                out.append({"sw": sw, "kind": "missing file", "ref": ref})
    m = re.search(r"const OTHER_APPS = \[(.*?)\]", tree.text("sw.js"), re.S)
    names = set(re.findall(r"'([\w-]+)/'", m.group(1))) if m else set()
    tops = {f.split("/")[0] for f in tree.files | tree.live_files if f.count("/") == 1 and f.endswith("/index.html")}
    soft = "SOFT_WAIT_MS" in tree.text("sw.js")                  # the 12-26 rule: files without a ?v= ask the site first, listed folder or not
    for n in [] if soft else sorted(tops - names - {"renaissance", "runs"}):
        out.append({"sw": "sw.js", "kind": "folder not on OTHER_APPS", "ref": n + "/"})
    alltops = {f.split("/")[0] for f in tree.files | tree.live_files if "/" in f}
    for n in sorted(names - alltops):
        out.append({"sw": "sw.js", "kind": "OTHER_APPS names a folder that is gone", "ref": n + "/"})
    return out


# ------------------------------------------------------------------------------------------------ the local site for the browser runs
class Handler(http.server.SimpleHTTPRequestHandler):
    tree = None

    def translate_path(self, path):
        rel = unquote(urlsplit(path).path).lstrip("/")
        hit = self.tree.find(rel)
        if hit is None or not self.tree.published(hit):
            return os.path.join(self.tree.web, "__missing__")
        return os.path.join(self.tree.web if hit in self.tree.files else self.tree.live, *hit.split("/"))

    def do_GET(self):
        rel = unquote(urlsplit(self.path).path).lstrip("/")
        if rel and not rel.endswith("/") and self.tree.find(rel) == rel + "/index.html":          # Pages answers /nq with /nq/
            self.send_response(301)
            self.send_header("Location", "/" + rel + "/")
            self.end_headers()
            return
        if rel and not (self.tree.find(rel) and self.tree.published(self.tree.find(rel))) and "404.html" in self.tree.files and "text/html" in self.headers.get("Accept", ""):
            body = self.tree.text("404.html").encode("utf-8")                                       # Pages shows the site's own 404 page
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_POST(self):
        self.send_error(405)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *a):
        pass


def serve(tree, tls=False):
    h = type("H", (Handler,), {"tree": tree})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    srv.daemon_threads = True
    srv.handle_error = lambda *a: None                    # a page closed while a file was on its way: not a fault
    if tls:                                               # the pages save themselves for offline only over https, as on the real site
        d = tempfile.mkdtemp(prefix="le_robotcert_")
        key, crt = os.path.join(d, "k.pem"), os.path.join(d, "c.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", crt, "-days", "1", "-subj", "/CN=127.0.0.1"],
                       capture_output=True, check=True, timeout=60)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(crt, key)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http{'s' if tls else ''}://127.0.0.1:{srv.server_address[1]}"


def browser(tree, pages, mode, extra=()):
    srv, origin = serve(tree, tls=mode == "offline")
    try:
        env = dict(os.environ)
        env["NODE_PATH"] = os.pathsep.join(x for x in (env.get("NODE_PATH"), "/opt/node22/lib/node_modules") if x)
        p = subprocess.run(["node", os.path.join(ROOT, "tools", "link_robot.cjs"), mode, origin, *extra],
                           input="\n".join(pages), text=True, stdout=subprocess.PIPE, env=env)
        return [json.loads(x) for x in p.stdout.splitlines() if x.startswith("{")]
    finally:
        srv.shutdown()


OUT = re.compile(r"""(?:href\s*[=:]\s*|url\s*:\s*|open\()\s*["'`](https?://[^"'`\s<>\\$]+)["'`]""")


def outside(tree, pages):
    """Every link to another site, opened once (a plain GET, nothing sent). 404, 410 or no such site = dead; 403 is a site that keeps robots out."""
    import concurrent.futures
    import urllib.error
    import urllib.request
    found = {}
    for page in pages:
        text = COMMENT_HTML.sub("", tree.text(page))
        text = re.sub(r"<link\b[^>]*preconnect[^>]*>", "", text)
        parts = [(page, text)]
        for tag, _, val, _ in html_refs(text):
            r = resolve(page, val) if tag == "script" else None
            hit = tree.find(r[0]) if r else None
            if hit:
                parts.append((hit, strip_js(tree.text(hit))))
        for via, body in parts:
            for u in OUT.findall(body):
                if not re.search(r"//[^/]*(example\.|schema\.org|w3\.org|localhost|127\.)", u):
                    found.setdefault(u, via)

    def ask(u):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; link-check)"})
            with urllib.request.urlopen(req, timeout=12) as r:
                return u, r.status
        except urllib.error.HTTPError as e:
            return u, e.code
        except Exception as e:  # noqa: BLE001 - no answer is the finding
            return u, str(e)[:80]
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        return [(u, st, found[u]) for u, st in ex.map(ask, sorted(found))]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", default=WEB)
    ap.add_argument("--live-tree", default=os.environ.get("LE_GH_SITE_DIR"))
    ap.add_argument("--press", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--pages", help="comma list; default = the pages of the site's map (rooms.js); 'all' = every page the crawl reaches")
    ap.add_argument("--json")
    ap.add_argument("--more", default="", help='passed to the browser half, e.g. "--jobs=3 --secs=90 --wide --light --shots=folder"')
    ap.add_argument("--stay", action="store_true", help="also read the old pages that send him on to the new ones")
    ap.add_argument("--all-demos", action="store_true", help="also crawl the thousands of agency demo sites")
    ap.add_argument("--outside", action="store_true", help="open every link to another site once and name the dead ones")
    a = ap.parse_args(argv)
    live = a.live_tree if a.live_tree and os.path.isdir(a.live_tree) else None
    tree = Tree(a.site, live)
    rec = {}
    if a.outside:
        rows = outside(tree, crawl(tree, skip=("agency/demos/",))[0])
        dead = [r for r in rows if r[1] in (404, 410) or not isinstance(r[1], int)]
        for u, st, via in rows:
            if st != 200:
                print(f"{'DEAD ' if (u, st, via) in dead else 'note '} {st}  {u}   [in {via}]")
        print(f"{len(rows)} links to other sites, {len(dead)} dead")
        return 1 if dead else 0
    if a.press or a.offline:
        if a.pages == "all":
            pages = list(crawl(tree, skip=("agency/demos/",))[0])
        elif a.pages:
            pages = [p.strip() for p in a.pages.split(",") if p.strip()]
        else:
            pages = list(dict.fromkeys(["index.html"] + [tree.find(p) or p for _, p, _ in rooms(tree)]))
        res = browser(tree, pages, "press" if a.press else "offline", a.more.split())
        bad = 0
        for r in res:
            r["problems"] = [x for x in r["problems"] if not (x.startswith("missing file") and x.split('": /')[-1].split("?")[0].split(" ")[0] in OPTIONAL)]
        for r in res:                                            # the links the page drew itself (from data): does each one exist?
            for h in [*r.get("hrefs", []), *r.get("links", [])]:
                to = resolve(r.get("landed") or r["page"], h)
                if to and not tree.find(to[0]) and to[0] not in OPTIONAL:
                    r["problems"].append(f"dead link on the page: {h}")
        for r in res:
            probs = r.get("problems", [])
            bad += bool(probs)
            print(f"{'FAIL' if probs else 'ok  '} {r['page']:<42} {r.get('note', '')}")
            for x in probs:
                print("       " + x[:260])
        print(f"\n{len(res) - bad} of {len(res)} pages fine" + (f", {sum(r.get('pressed', 0) for r in res)} buttons pressed" if a.press else ""))
        rec = {"mode": "press" if a.press else "offline", "pages": res}
    else:
        pages, dead, stubs = crawl(tree, skip=() if a.all_demos else ("agency/demos/",), stay=a.stay)
        sw = worker_lists(tree)
        for d in sorted(dead, key=lambda d: (d["to"], d["page"])):
            print(f"DEAD  {d['page']}  ->  {d['to']}   [{d['how']}{' in ' + d['via'] if d['via'] else ''}]")
        for w in sw:
            print(f"SW    {w['sw']}: {w['kind']}: {w['ref']}")
        doors = wrong_doors(tree, pages, stubs)
        for pg, via, ref, to in doors:
            print(f"DOOR  {pg}  ->  {ref}   opens {to}" + (f"   [in {via}]" if via != pg else ""))
        missing = [(t, p) for t, p, _ in rooms(tree) if not tree.find(p)]
        for t, p in missing:
            print(f"MAP   rooms.js '{t}' -> {p} does not exist")
        print(f"\n{len(pages)} pages reached (and {len(stubs)} old ones that send him on), {len(dead)} dead references, {len(sw)} service-worker notes, {len(doors)} links into old pages, {len(missing)} dead map entries")
        bad = len(dead) + len(sw) + len(missing)
        rec = {"mode": "paper", "pages": pages, "dead": dead, "sw": sw, "stubs": stubs}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
