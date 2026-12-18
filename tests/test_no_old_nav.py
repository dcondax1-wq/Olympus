"""NO OLD SCREENS (owner 2026-12-18 ~12:25 ET, a screenshot of the old JARVIS orb switcher: "get rid of all this old stuff there's still
ways to get to it and I don't want anything with it"). From the current app (renaissance/home.html: the 5 cards + the Everything list, and
every page they open) a person never reaches an old screen: the old JARVIS shell (jarvis/), gate/, hub/, atlas/, omega/, world/, the old
Zenith root, a retired app. JARVIS is one page in the new look (renaissance/more.html: typed questions, the mic, ?ask=). The old pages stay
on disk for their own tests (automation: navigator.webdriver, or ?stay=1); a person typing an old address is forwarded to the new page.

    python -X utf8 -m tests.test_no_old_nav        (~2 min, Chromium, a local copy of the site, no network)

a. static: no current page (renaissance/) links to the old JARVIS shell; JARVIS's answers (jarvis/answers.js) open current pages only; the
   seal (olympus/olympus.js) goes to Home; every old shell forwards a person in its first script; More has the mic and reads ?ask=.
b. a person's crawl from Home (the installed app, 2 taps deep, links read after each page's scripts ran): no page ends on an old screen, no
   page loads the old switcher / doors / jfx scripts, no link points into an old screen, no old "HEADS UP / No signal from the PC" line.
c. a person at an old address (/jarvis/, /jarvis/?ask=hello, gate/, hub/doors.html, hub/zeus.html, atlas/, the root ...) ends on a new
   page; automation keeps the old JARVIS shell (its own suites).
d. more.html?ask=... answers on load (the address cleaned) and shows the mic; the mic hears a question and answers it; the seal goes to Home
   one and two folders deep.
e. no page errors.
"""
import os
import re
import sys
import time
from urllib.parse import urljoin, urlsplit, urlunsplit

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(detail)[:600]}"))


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as f:
        return f.read()


# the folders of the current app (olympus/gate-nav.js KEEP) and the old navigation shells
KEEP = re.compile(r"^(renaissance|nq|journal|ledger|planner|jarvis|business|oracle|settings|kalshi|agency|alerts|widget|pc|aether)$")
SHELLS = re.compile(r"^(gate|hub|atlas|omega|world)$")
OLD_JS = re.compile(r"/(jarvis/switcher\.js|olympus/doors\.js|jarvis/jfx\.js)$")


def old_screen(url, host):
    """why an address is an old screen ('' = it is not): the same rule as gate-nav.js oldTo()"""
    s = urlsplit(url)
    if s.scheme not in ("http", "https") or s.netloc != host:
        return ""
    p = s.path.lstrip("/")
    top, _, rest = p.partition("/")
    if p in ("", "index.html"):
        return "the old Zenith root"
    if top == "jarvis":
        return "the old JARVIS shell" if rest in ("", "index.html") else ""
    if "." in top:
        return ""                                   # a file at the site's root (status_feed.json, sw.js ...)
    if rest and not rest.endswith(".html") and not rest.endswith("/"):
        return ""                                   # a file in an old folder (json, js, a picture): not a screen
    if SHELLS.match(top):
        return f"an old launcher ({top}/)"
    if KEEP.match(top):
        return ""
    return f"a retired app ({top}/)"


# ------------------------------------------------------------------ a. static
SHELL_LINK = re.compile(r"""(?<![\w/.])(?:\.\./)+jarvis/(?:index\.html)?(?:[?#][^"'`\s]*)?["'`]""")
bad = []
for dp, _, fs in os.walk(os.path.join(WEB, "renaissance")):
    for fn in fs:
        if fn.endswith((".html", ".js")):
            rel = os.path.relpath(os.path.join(dp, fn), WEB).replace(os.sep, "/")
            for m in SHELL_LINK.finditer(read(rel)):
                bad.append(f"{rel}: {m.group(0)}")
check("a. no current page (renaissance/) links to the old JARVIS shell (../jarvis/)", not bad, bad[:8])

# links a page only builds on a tap or from data (Activity's research rows, the bot light's sheet, Data's cards): every relative address in
# the current pages and the modules More uses, resolved from its file, must not be an old screen (bare '../' = a base URL, not a link)
REL = re.compile(r"""["'`(]((?:\.\./)+[a-z][a-z0-9_-]*/(?:[a-z0-9_-]+/)*[a-z0-9_.-]*(?:[?#][^"'`\s)]*)?)["'`)]""")
scan = [os.path.relpath(os.path.join(dp, fn), WEB).replace(os.sep, "/") for dp, _, fs in os.walk(os.path.join(WEB, "renaissance"))
        for fn in fs if fn.endswith((".html", ".js"))] + ["jarvis/answers.js", "jarvis/ask.js", "jarvis/push-ui.js", "jarvis/hud.js", "olympus/olympus.js"]
bad = []
for rel in scan:
    txt = read(rel)
    for m in REL.finditer(txt):
        why = old_screen(urljoin("http://h/" + rel, m.group(1)), "h")
        if why:
            bad.append(f"{rel}:{txt[:m.start()].count(chr(10)) + 1} {m.group(1)} ({why})")
check(f"a. no address in the current pages and More's modules ({len(scan)} files) leads into an old screen (also links built on a tap or from data)",
      not bad, bad[:10])

home5 = read("renaissance/home5.js")
home = read("renaissance/home.html")
check("a. Home's JARVIS card and its Everything row open the new JARVIS page (more.html)",
      re.search(r"jarvis:\s*\{[^}]*href:\s*'more\.html'", home5) is not None and '<li><a href="more.html"><span class="h5-mt">JARVIS</span>' in home,
      re.findall(r"jarvis:\s*\{[^}]*", home5)[:1])

ans = read("jarvis/answers.js")
pages = dict(re.findall(r"(\w+):\s*\['([^']*)'", ans.split("const PAGES", 1)[1].split("};", 1)[0])) if "const PAGES" in ans else {}
olds = {k: v for k, v in pages.items() if old_screen("http://h/" + v, "h")}
check("a. JARVIS's answers open current pages only (answers.js PAGES)", pages and not olds and pages.get("jarvis") == "renaissance/more.html", olds or pages.get("jarvis"))
check("a. JARVIS's search hits open current pages only (answers.js hitLink: CURRENT folders)",
      re.search(r"const CURRENT = /\^\((?:[a-z]+\|)+[a-z]+\)\$/", ans) is not None and "CURRENT.test(" in ans)

oly = read("olympus/olympus.js")
check("a. the seal (olympus.js) goes back to Home from its own address, any folder depth",
      "new URL('../renaissance/home.html', me.src)" in oly and "'../jarvis/'" not in oly and '"../jarvis/"' not in oly)
ask = read("jarvis/ask.js")
check("a. the ask box's 'Open JARVIS' opens the new JARVIS page", "'../renaissance/more.html'" in ask and "'../jarvis/'" not in ask)

FIRST = re.compile(r"<script\b[^>]*>(.*?)</script>", re.S)
shells = ["index.html", "jarvis/index.html", "gate/index.html", "atlas/index.html"] + sorted(
    f"{d}/{f}" for d in ("hub", "omega", "world") for f in os.listdir(os.path.join(WEB, d)) if f.endswith(".html"))
weak = []
for rel in shells:
    m = FIRST.search(read(rel))
    js = m.group(1) if m else ""
    if not ("location.replace(" in js and "webdriver" in js and "stay=1" in js and "renaissance/" in js):
        weak.append(rel)
check(f"a. every old shell ({len(shells)} pages) forwards a person in its first script (automation and ?stay=1 keep it)", not weak, weak)
jv = read("jarvis/index.html")
g = FIRST.search(jv).group(1)
check("a. the old JARVIS shell: a person goes to Home, ?ask=X to more.html?ask=X (no old shell, every time)",
      "'../renaissance/more.html'" in g and "to = '../renaissance/home.html'" in g and g.index("!navigator.webdriver") < g.index("location.replace(to)"))

more = read("renaissance/more.html")
check("a. More (the one JARVIS page) has the mic (webkitSpeechRecognition) and reads ?ask= / ?q= once at load",
      'id="mic"' in more and "webkitSpeechRecognition" in more and 'searchParams.has("ask")' in more and "history.replaceState" in more)
check("a. More has no 'Full JARVIS' way into the old screen", 'href="../jarvis/"' not in more and "Full JARVIS" not in more)

# ------------------------------------------------------------------ the browser parts
HUMAN = "Object.defineProperty(Navigator.prototype, 'webdriver', { configurable: true, get: () => false });"
STANDALONE = "Object.defineProperty(navigator, 'standalone', { configurable: true, get: () => true });"
NO_INTRO = "try { sessionStorage.setItem('ren.forge', '1'); sessionStorage.setItem('olympus.home.v1', '1'); } catch (e) {}"
LINKS = r"""() => {
  const out = [];
  for (const a of document.querySelectorAll('a[href], area[href]')) out.push(a.href);
  for (const e of document.querySelectorAll('[data-href], [data-to]')) { try { out.push(new URL(e.getAttribute('data-href') || e.getAttribute('data-to'), location.href).href); } catch (x) {} }
  for (const f of document.querySelectorAll('form[action]')) out.push(f.action);
  const t = (document.body && document.body.innerText) || '';
  return { links: [...new Set(out)], banner: /HEADS UP|No signal from the PC/.test(t) };
}"""
MEDIA = re.compile(r".*\.(png|jpe?g|webp|gif|avif|mp4|webm|mov|woff2?|ttf|otf|glb|gltf|mp3|wav|ogg|m4a)(\?.*)?$", re.I)

srv, origin = AK.serve()
srv.handle_error = lambda request, client_address: None      # a page closed mid-file (the crawl moves on): no traceback
HOST = urlsplit(origin).netloc
errs = []


def new_ctx(br, person=True):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
    ctx.route(re.compile(r"^(?!" + re.escape(origin) + r")"), lambda r: r.abort())
    ctx.route(MEDIA, lambda r: r.abort())
    if person:
        ctx.add_init_script(HUMAN)
        ctx.add_init_script(STANDALONE)
    ctx.add_init_script(NO_INTRO)
    return ctx


# service_workers="block" is Playwright's own shim: it reads navigator.serviceWorker in every frame, and the Site factory's previews are
# sandboxed frames where that read throws. Not the site's code (with workers allowed the page has no error), so that one line is skipped.
PW_SW = "Service worker is disabled because the context is sandboxed"


def watch(p, where):
    p.on("pageerror", lambda e: None if PW_SW in str(e) else errs.append(f"{where()}: {str(e)[:200]}"))


def norm(u):
    s = urlsplit(u)
    path = s.path[:-10] if s.path.endswith("/index.html") else s.path
    return urlunsplit((s.scheme, s.netloc, path, s.query, ""))


def is_page(u):
    s = urlsplit(u)
    return u.startswith(origin + "/") and (s.path.endswith("/") or s.path.endswith(".html"))


def short(u):
    return u.replace(origin, "")


with AK.browser() as br:
    # ------------------------------------------------------------------ b. a person's crawl from Home, 2 taps deep
    t0 = time.time()
    ctx = new_ctx(br)
    start = origin + "/renaissance/home.html"
    queue, depth, parent, seen_paths = [start], {start: 0}, {start: ""}, {urlsplit(start).path}
    reached, wrong_end, old_js, old_links, banner = [], [], [], [], []
    while queue and len(reached) < 160:
        u = queue.pop(0)
        p = ctx.new_page()
        scripts = []
        p.on("request", lambda r, s=scripts: s.append(r.url) if r.resource_type == "script" else None)
        watch(p, lambda u=u: short(u))
        try:
            p.goto(u, wait_until="domcontentloaded", timeout=20000)
            p.wait_for_timeout(1100)
            got = p.evaluate(LINKS)
            fin = p.url
        except Exception as e:  # noqa: BLE001
            errs.append(f"{short(u)}: did not open ({str(e)[:120]})")
            p.close()
            continue
        p.close()
        reached.append(short(norm(fin)))
        why = old_screen(fin, HOST)
        if why:
            wrong_end.append(f"{short(u)} (from {short(parent[u])}) ends on {short(fin)}: {why}")
        for s in scripts:
            if OLD_JS.search(urlsplit(s).path):
                old_js.append(f"{short(u)} loads {short(s)}")
        if got["banner"]:
            banner.append(short(u))
        for link in got["links"]:
            why = old_screen(link, HOST)
            if why:
                old_links.append(f"{short(fin)} -> {short(link)}: {why}")
                continue
            n = norm(link)
            if depth[u] < 2 and is_page(n) and urlsplit(n).path not in seen_paths:
                seen_paths.add(urlsplit(n).path)
                depth[n], parent[n] = depth[u] + 1, fin
                queue.append(n)
    ctx.close()
    print(f"   crawled {len(reached)} pages from Home in {time.time() - t0:.0f} s (2 taps deep)")
    print("   depth 1:", " ".join(sorted({short(norm(k)) for k, v in depth.items() if v == 1})))
    check("b. the crawl from Home reaches the current app (25+ pages)", len(reached) >= 25, len(reached))
    check("b. no page a person reaches from Home ends on an old screen", not wrong_end, wrong_end[:8])
    check("b. no reachable page loads the old switcher / doors / jfx scripts", not old_js, old_js[:8])
    check("b. no link on a reachable page points into an old screen (after its scripts ran)", not old_links, sorted(set(old_links))[:12])
    check("b. no reachable page shows the old 'HEADS UP / No signal from the PC' line", not banner, banner[:8])

    # ------------------------------------------------------------------ c. a person at an old address
    ctx = new_ctx(br)
    p = ctx.new_page()
    watch(p, lambda: short(p.url))
    for old, want in (("/jarvis/", "/renaissance/home.html"), ("/jarvis/index.html", "/renaissance/home.html"),
                      ("/jarvis/#push", "/renaissance/more.html#alerts"), ("/gate/", "/renaissance/home.html"),
                      ("/hub/doors.html", "/renaissance/home.html"), ("/hub/zeus.html", "/renaissance/trading.html"),
                      ("/hub/", "/renaissance/home.html"), ("/hub/arena.html?a=money", "/renaissance/money.html"),
                      ("/atlas/", "/renaissance/home.html"), ("/omega/omega.html", "/renaissance/home.html"), ("/world/", "/renaissance/home.html"),
                      ("/", "/renaissance/home.html")):
        try:
            p.goto(origin + old, wait_until="domcontentloaded", timeout=20000)
            p.wait_for_url(re.compile(re.escape(origin) + r"/renaissance/"), timeout=8000)
            p.wait_for_timeout(250)
            fin = short(p.url)
            path_ok = urlsplit(fin).path == urlsplit(want).path and (not urlsplit(want).fragment or urlsplit(fin).fragment == urlsplit(want).fragment)
            check(f"c. a person at {old} ends on {want}", path_ok and not old_screen(p.url, HOST), fin)
        except Exception as e:  # noqa: BLE001
            check(f"c. a person at {old} ends on {want}", False, f"{short(p.url)} {str(e)[:120]}")
    try:
        p.goto(origin + "/jarvis/?ask=hello", wait_until="domcontentloaded", timeout=20000)
        p.wait_for_url(re.compile(re.escape(origin) + r"/renaissance/more\.html"), timeout=8000)
        p.wait_for_function("+(document.getElementById('ans').dataset.n || 0) >= 1", timeout=12000)
        st = p.evaluate("""() => ({ q: document.getElementById('ansq').textContent, a: document.getElementById('ansa').textContent.trim(),
          s: location.search, mic: (() => { const m = document.getElementById('mic'); const r = m && m.getBoundingClientRect(); return !!(r && r.width > 20 && r.height > 20); })() })""")
        check("c. a person at /jarvis/?ask=hello ends on More, which answers 'hello' (address cleaned) and shows the mic",
              st["q"] == "hello" and st["a"] and st["a"] != "Thinking…" and "ask=" not in st["s"] and st["mic"], st)
    except Exception as e:  # noqa: BLE001
        check("c. a person at /jarvis/?ask=hello ends on More, which answers 'hello' (address cleaned) and shows the mic", False, f"{short(p.url)} {e}")
    p.goto(origin + "/jarvis/?stay=1", wait_until="domcontentloaded")
    p.wait_for_timeout(700)
    check("c. ?stay=1 keeps the old JARVIS shell (kept for its own suites only)", urlsplit(p.url).path == "/jarvis/", short(p.url))
    ctx.close()
    ctx = new_ctx(br, person=False)
    p = ctx.new_page()
    p.goto(origin + "/jarvis/", wait_until="domcontentloaded")
    p.wait_for_timeout(700)
    check("c. automation (navigator.webdriver) keeps the old JARVIS shell for its suites", urlsplit(p.url).path == "/jarvis/", short(p.url))
    ctx.close()

    # ------------------------------------------------------------------ d. More: ?ask= on load, the mic; the seal
    ctx = new_ctx(br)
    p = ctx.new_page()
    watch(p, lambda: short(p.url))
    q = "how much money did I make"
    p.goto(origin + "/renaissance/more.html?ask=" + q.replace(" ", "%20"), wait_until="domcontentloaded")
    try:
        p.wait_for_function("+(document.getElementById('ans').dataset.n || 0) >= 1", timeout=12000)
        st = p.evaluate("() => ({ q: document.getElementById('ansq').textContent, a: document.getElementById('ansa').textContent.trim(), s: location.search, box: document.getElementById('q').value })")
        check("d. more.html?ask=... answers on load and cleans the address", st["q"] == q and st["a"] and st["a"] != "Thinking…" and "ask=" not in st["s"], st)
    except Exception as e:  # noqa: BLE001
        check("d. more.html?ask=... answers on load and cleans the address", False, e)
    mic = p.evaluate("""() => { const m = document.getElementById('mic'); if (!m) return null; const r = m.getBoundingClientRect(), cs = getComputedStyle(m);
      return { w: r.width, h: r.height, vis: cs.visibility, disp: cs.display, label: m.getAttribute('aria-label'), tag: m.tagName }; }""")
    check("d. More shows the mic (a real button, 'Talk to JARVIS')",
          mic and mic["tag"] == "BUTTON" and mic["w"] >= 24 and mic["h"] >= 24 and mic["vis"] == "visible" and mic["disp"] != "none" and mic["label"] == "Talk to JARVIS", mic)
    ctx.close()

    ctx = new_ctx(br)
    ctx.add_init_script("""(() => {
      window.__sr = 0;
      class FakeSR {
        start() { window.__sr++; setTimeout(() => { const r = [[{ transcript: 'is the bot running' }]]; r[0].isFinal = true;
          if (this.onresult) this.onresult({ results: r }); setTimeout(() => { if (this.onend) this.onend(); }, 30); }, 80); }
        stop() {} abort() {}
      }
      window.SpeechRecognition = FakeSR; window.webkitSpeechRecognition = FakeSR;
      try { localStorage.setItem('jarvis.speak', 'off'); } catch (e) {}
    })()""")
    p = ctx.new_page()
    watch(p, lambda: short(p.url))
    p.goto(origin + "/renaissance/more.html", wait_until="domcontentloaded")
    try:
        p.wait_for_function("document.getElementById('ans').dataset.ready === '1'", timeout=9000)
        p.click("#mic")
        p.wait_for_function("+(document.getElementById('ans').dataset.n || 0) >= 1", timeout=12000)
        st = p.evaluate("() => ({ n: window.__sr, q: document.getElementById('ansq').textContent, a: document.getElementById('ansa').textContent.trim(), box: document.getElementById('q').value, pressed: document.getElementById('mic').getAttribute('aria-pressed') })")
        check("d. the mic hears a question and answers it like a typed one (no jump to another screen)",
              st["n"] == 1 and st["q"] == "is the bot running" and st["box"] == "is the bot running" and st["a"] and st["a"] != "Thinking…"
              and st["pressed"] == "false" and urlsplit(p.url).path == "/renaissance/more.html", st)
    except Exception as e:  # noqa: BLE001
        check("d. the mic hears a question and answers it like a typed one (no jump to another screen)", False, e)
    ctx.close()

    ctx = new_ctx(br)
    p = ctx.new_page()
    watch(p, lambda: short(p.url))
    for page in ("/journal/", "/agency/offers/"):
        try:
            p.goto(origin + page, wait_until="domcontentloaded")
            p.wait_for_selector("a.oly-home", state="attached", timeout=9000)
            href = p.evaluate("document.querySelector('a.oly-home').href")
            check(f"d. the seal on {page} goes to Home", href == origin + "/renaissance/home.html", href)
        except Exception as e:  # noqa: BLE001
            check(f"d. the seal on {page} goes to Home", False, e)
    ctx.close()

check("e. no page errors", not errs, errs[:10])
srv.shutdown()
bad = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
sys.exit(1 if bad else 0)
