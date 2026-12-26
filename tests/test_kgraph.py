"""The Knowledge Graph page (day-kgraph 2026-12-14, owner: "a knowledge graph like my picture, to the tee"):
tools/kgraph_build.py -> tools/web_public/renaissance/kgraph.json -> renaissance/graph.html (+ graph.js, graph.css; WebGL via three r160).

    python -X utf8 -m tests.test_kgraph          (~1-2 min; browser part under the lock when run by tests/run_area.py)

a. data: kgraph_build --check is in step; the file's shape (rows, deduplicated links, degrees = the links, group counts), every node a
   real vault note, < 350 KB gzipped; tools/site_privacy.py --scan of the data + page finds 0; the page links graph.css / graph.js with
   ?v=, imports the vendored three (no CDN, no outside host), builds no markup from data (no innerHTML), storage in try / catch.
b. browser, desktop 1280 x 800 and phone 390 x 844: 0 console errors, the JSON loads, node / edge counts = kgraph.json (and what the GPU
   draws), the WebGL canvas draws non-black pixels, search finds and selects a note, the details panel opens (title, summary, linked notes
   that jump, Ask JARVIS = more.html?q=<title>), a tap on a dot selects it, double click / wheel / drag move the view, the tabs and the
   group checkboxes change what is shown, no sideways scroll at 375 / 390 / 430 / 1280, phone taps >= 44 px (closed, details open,
   groups open), reduced motion = no motion and no idle frame loop, ?gl=0 draws with Canvas 2D, ?n=<note> opens on that note.
c. the Data tab (renaissance/data.html + data.js / data.css, databrain.json from tools/data_brain_build.py): --check in step, every card's
   count is a number and its link and source files exist, privacy 0; every Renaissance tab bar has 6 tabs with Data after JARVIS; in the
   browser 0 errors, the hero graph draws (kgraph.json counts) and opens graph.html, a card per source, 6 tabs >= 44 px wide with their
   labels inside at 375 / 390 / 430, taps >= 44 px, no sideways scroll at 375 / 390 / 430 / 1280, reduced motion = a still hero.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
VAULT = os.path.join(ROOT, "vault", "ZEUS Brain")
check = AK.check


def read(name):
    with open(os.path.join(REN, name), encoding="utf-8") as fh:
        return fh.read()


def data_checks():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "kgraph_build.py"), "--check"], capture_output=True, text=True, timeout=300)
    check("a. kgraph_build.py --check: kgraph.json is in step with the vault", r.returncode == 0 and "in step" in r.stdout, r.stdout + r.stderr)
    raw = read("kgraph.json")
    d = json.loads(raw)
    n, e, g = d["n"], d["e"], d["g"]
    check("a. the shape: v 1, kind olympus-kgraph, rows [id, title, group, degree, x, y, summary, date], links flat pairs",
          d.get("v") == 1 and d.get("kind") == "olympus-kgraph" and all(len(r) == 8 for r in n) and len(e) % 2 == 0 and len(n) > 1000)
    pairs = [(e[2 * k], e[2 * k + 1]) for k in range(len(e) // 2)]
    check("a. links: deduplicated, undirected (a < b), no self link, every end a real node",
          len(set(pairs)) == len(pairs) and all(0 <= a < b < len(n) for a, b in pairs))
    deg = [0] * len(n)
    for a, b in pairs:
        deg[a] += 1
        deg[b] += 1
    check("a. each node's degree = its links", all(r[3] == deg[i] for i, r in enumerate(n)))
    from engine import hidden_bots as HB
    hide = HB.hidden() or ("blitz",)
    check("a. the hidden bot is left out by the builder itself: ship's hidden-bot pass changes nothing (else it drops a row's "
          "id / title and shifts its fields: the live graph did not load, 2026-12-14)",
          HB.scrub(d, hide) == d and HB.scrub_public(d, hide) == d and all(isinstance(r[0], str) and isinstance(r[1], str) and isinstance(r[2], int) for r in n))
    check("a. the groups' counts add up to the nodes; positions are integers within +-2000",
          sum(x[2] for x in g) == len(n) and all(isinstance(r[4], int) and isinstance(r[5], int) and abs(r[4]) < 2000 and abs(r[5]) < 2000 for r in n))
    notes = set()
    for dp, _dn, fns in os.walk(VAULT):
        notes.update(f[:-3] for f in fns if f.endswith(".md"))
    check("a. every node is a real vault note (no invented nodes)", all(r[0] in notes for r in n), [r[0] for r in n if r[0] not in notes][:5])
    check("a. summaries: 1-2 lines (<= 190 characters), most notes have one",
          all(len(r[6]) <= 190 for r in n) and sum(1 for r in n if r[6]) > 0.9 * len(n))
    gz = len(gzip.compress(raw.encode("utf-8"), 9))
    check(f"a. small: {len(raw) // 1024} KB, {gz // 1024} KB gzipped (< 350 KB)", gz < 350 * 1024)
    tmp = tempfile.mkdtemp(prefix="kgraph-privacy-")
    try:
        for f in ("kgraph.json", "graph.html", "graph.js", "graph.css"):
            shutil.copy(os.path.join(REN, f), tmp)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "site_privacy.py"), "--scan", tmp], capture_output=True, text=True, timeout=120)
        check("a. site_privacy --scan of the data + the page: 0 findings", r.returncode == 0 and "0 findings" in r.stdout, r.stdout[-600:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    html, js, css = read("graph.html"), read("graph.js"), read("graph.css")
    check("a. graph.html: graph.css?v= and graph.js?v= (module), the home-screen meta, a back link to data.html (its room)",
          re.search(r'href="graph\.css\?v=\d+"', html) and re.search(r'<script type="module" src="graph\.js\?v=\d+"', html)
          and 'apple-mobile-web-app-capable' in html and 'viewport-fit=cover' in html and 'class="kg-back" href="data.html"' in html)
    check("a. graph.js imports the vendored three (no CDN), no outside host in the page",
          "from '../jarvis/three.module.min.js'" in js and not re.search(r"https?://", re.sub(r"http://www\.w3\.org/2000/svg", "", js + css + html)))
    check("a. no markup built from data (no innerHTML / insertAdjacentHTML); storage only in try / catch",
          "innerHTML" not in js and "insertAdjacentHTML" not in js and all("try" in ln for ln in js.splitlines() if "localStorage." in ln))
    check("a. reduced motion honoured in the code (matchMedia + the CSS block)",
          "prefers-reduced-motion: reduce" in js and "@media (prefers-reduced-motion: reduce)" in css)
    return d


def data_tab_checks():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "data_brain_build.py"), "--check"], capture_output=True, text=True, timeout=120)
    check("c. data_brain_build.py --check: databrain.json is in step with the site's files", r.returncode == 0 and "in step" in r.stdout, r.stdout + r.stderr)
    db = json.loads(read("databrain.json"))
    cards = db.get("cards", [])

    def target(href):
        path = os.path.normpath(os.path.join(REN, href.split("?")[0]))
        return os.path.join(path, "index.html") if href.endswith("/") else path
    check("c. databrain.json: 8+ sources, each with a numeric count, a real as-of date (or none), its page and its source files on the site",
          db.get("kind") == "olympus-databrain" and len(cards) >= 8 and len({c["id"] for c in cards}) == len(cards)
          and all(isinstance(c["big"][0], int) and c["big"][0] > 0 for c in cards)
          and all(re.fullmatch(r"(\d{4}-\d{2}-\d{2})?", c.get("asof", "")) for c in cards)
          and all(os.path.isfile(target(c["href"])) for c in cards)
          and all(os.path.isfile(os.path.join(AK.WEB, f)) for c in cards for f in c["src"]),
          [(c["id"], c["href"], c["big"]) for c in cards if not (os.path.isfile(target(c["href"])) and isinstance(c["big"][0], int))])
    kg = json.loads(read("kgraph.json"))
    check("c. the hero's numbers = kgraph.json", db["graph"]["notes"] == len(kg["n"]) and db["graph"]["links"] == len(kg["e"]) // 2, db["graph"])
    tmp = tempfile.mkdtemp(prefix="databrain-privacy-")
    try:
        for f in ("databrain.json", "data.html", "data.js", "data.css"):
            shutil.copy(os.path.join(REN, f), tmp)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "site_privacy.py"), "--scan", tmp], capture_output=True, text=True, timeout=120)
        check("c. site_privacy --scan of the Data tab + its index: 0 findings", r.returncode == 0 and "0 findings" in r.stdout, r.stdout[-600:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    html, js, css = read("data.html"), read("data.js"), read("data.css")
    check("c. data.html: data.css?v= and data.js?v= (module), the home-screen meta, no outside host, no markup from data",
          re.search(r'href="data\.css\?v=\d+"', html) and re.search(r'<script type="module" src="data\.js\?v=\d+"', html)
          and "apple-mobile-web-app-capable" in html and "viewport-fit=cover" in html
          and not re.search(r"https?://", re.sub(r"http://www\.w3\.org/2000/svg", "", js + css + html))
          and "innerHTML" not in js and "insertAdjacentHTML" not in js)
    bars, bad = 0, []
    for f in sorted(os.listdir(REN)):
        if not f.endswith(".html"):
            continue
        t = read(f)
        if '<nav class="tabbar"' not in t:
            continue
        nav = t[t.index('<nav class="tabbar"'):t.index("</nav>", t.index('<nav class="tabbar"'))]
        hrefs = re.findall(r'<li><a href="([^"]+)"', nav)
        labels = re.findall(r"<span>([^<]+)</span>", nav)
        bars += 1
        if hrefs != ["home.html", "trading.html", "planner.html", "agency.html", "more.html", "data.html"] or labels[-2:] != ["JARVIS", "Data"] \
                or (f == "data.html") != ('<a href="data.html" aria-current="page">' in nav):
            bad.append(f)
    check(f"c. every Renaissance tab bar ({bars} files, the shared snippet too) has 6 tabs, Data right after JARVIS; base.css lays out 6",
          bars >= 10 and not bad and "grid-template-columns: repeat(6, minmax(0, 1fr))" in read("base.css"), bad)
    return db


def data_tab_browser(db, kg_n):
    srv, origin = AK.serve()
    tabs_js = """() => [...document.querySelectorAll('.tabbar a')].map((a) => { const r = a.getBoundingClientRect(), s = a.querySelector('span');
        return {t: s.textContent, w: Math.round(r.width), h: Math.round(r.height), fits: s.scrollWidth <= s.clientWidth + 1 && s.getBoundingClientRect().right <= r.right + 1}; })"""
    try:
        with AK.browser() as br:
            for w in (375, 390, 430, 1280):
                ctx, p, errs, _seen, off = AK.page(br, origin, w=w, h=844 if w < 1000 else 800)
                p.goto(f"{origin}/renaissance/data.html")
                p.wait_for_function("window.DATAPAGE && DATAPAGE.ready()", timeout=60000, polling=200)
                p.wait_for_timeout(400)
                if w == 390:
                    p.wait_for_function("window.LANDING && LANDING.ready", timeout=60000, polling=200)
                    p.click("#cat-knowledge .lx-head")          # d-wall 12-26: the graph is read when its room opens, not on the way in
                    p.wait_for_function("DATAPAGE.graph() && DATAPAGE.heroLit()", timeout=60000, polling=200)
                    g = p.evaluate("DATAPAGE.graph()")
                    check("c. phone: the Data tab loads: a card per source, the hero graph = kgraph.json and it draws",
                          p.evaluate("DATAPAGE.cards()") == len(db["cards"]) == p.locator(".dt-card").count() and g and g["notes"] == kg_n
                          and p.evaluate("DATAPAGE.heroLit()") > 0.05, [p.evaluate("DATAPAGE.cards()"), g, p.evaluate("DATAPAGE.heroLit()")])
                    hrefs = p.evaluate("[...document.querySelectorAll('.dt-card')].map((a) => a.getAttribute('href'))")
                    check("c. phone: each card links to its own page", hrefs == [c["href"] for c in db["cards"]], hrefs)
                    bad = AK.taps(p)
                    check("c. phone: taps >= 44 px", not bad, bad)
                if w < 1000:
                    tb = p.evaluate(tabs_js)
                    check(f"c. {w} px: 6 tabs, each >= 44 px wide and tall, the labels inside, Data the current one",
                          [t["t"] for t in tb] == ["Home", "Trading", "Planner", "Agency", "JARVIS", "Data"] and all(t["w"] >= 44 and t["h"] >= 44 and t["fits"] for t in tb)
                          and p.evaluate("document.querySelector('.tabbar a[aria-current=page]').getAttribute('href')") == "data.html", tb)
                check(f"c. {w} px: no sideways scroll", AK.no_sideways(p), p.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
                check(f"c. {w} px: 0 console errors, nothing fetched off the site", not errs and not off, errs[:3] + off[:3])
                if w == 390:
                    p.click("#dtHero")
                    p.wait_for_url("**/renaissance/graph.html", timeout=15000)
                    p.wait_for_function("window.KGRAPH && KGRAPH.ready()", timeout=120000, polling=200)
                    check("c. phone: tapping the hero opens the full Knowledge Graph", p.evaluate("KGRAPH.counts().nodes") == kg_n)
                ctx.close()
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844)
            p.goto(f"{origin}/renaissance/today.html")   # the classic Home keeps the tab bar (the Deck Home, 12-17, is its own switcher)
            p.wait_for_timeout(1200)
            tb = p.evaluate(tabs_js)
            check("c. today.html (390 px): the same 6 tabs, each >= 44 px, labels inside", [t["t"] for t in tb][-2:] == ["JARVIS", "Data"] and len(tb) == 6
                  and all(t["w"] >= 44 and t["fits"] for t in tb), tb)
            ctx.close()
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844, reduced=True)
            p.goto(f"{origin}/renaissance/data.html")
            p.wait_for_function("window.DATAPAGE && DATAPAGE.ready()", timeout=60000, polling=200)
            p.wait_for_timeout(300)
            check("c. reduced motion: the hero graph stands still", p.evaluate("document.querySelector('#dtGraph').getAnimations().length") == 0
                  and not p.evaluate("document.querySelector('#dtHero').classList.contains('drift')"))
            check("c. reduced motion: 0 console errors", not errs, errs[:3])
            ctx.close()
    finally:
        srv.shutdown()


def open_page(p, origin, q=""):
    p.goto(f"{origin}/renaissance/graph.html{q}")
    p.wait_for_function("window.KGRAPH && KGRAPH.ready()", timeout=120000, polling=200)
    p.wait_for_timeout(500)


def browser_checks(d):
    n = d["n"]
    srv, origin = AK.serve()
    best = max(range(len(n)), key=lambda i: n[i][3])
    title = lambda i: n[i][1] or n[i][0]  # noqa: E731
    try:
        with AK.browser() as br:
            for w, h, name in ((1280, 800, "desktop"), (390, 844, "phone")):
                ctx, p, errs, _seen, off = AK.page(br, origin, w=w, h=h)
                open_page(p, origin)
                c = p.evaluate("KGRAPH.counts()")
                check(f"b. {name}: the JSON loads; nodes / links = kgraph.json ({len(n)} / {len(d['e']) // 2}), and the GPU draws them all",
                      c["nodes"] == len(n) and c["edges"] == len(d["e"]) // 2 and c["drawnNodes"] == len(n) and c["drawnEdges"] == len(d["e"]) // 2, c)
                check(f"b. {name}: WebGL", p.evaluate("KGRAPH.mode") == "webgl", p.evaluate("KGRAPH.mode"))
                pr = p.evaluate("KGRAPH.probe()")
                check(f"b. {name}: the WebGL canvas draws non-black pixels", pr["lit"] >= 8 and pr["rowSum"] > 2000, pr)
                check(f"b. {name}: labels drawn", c["labels"] >= 10, c)
                lap = """() => { const b = KGRAPH.labelBoxes(); let n = 0;
                    for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) {
                      const p = b[i], q = b[j]; if (p[1] < q[3] + 2 && q[1] < p[3] + 2 && p[2] < q[4] + 2 && q[2] < p[4] + 2) n++; }
                    return [b.length, n]; }"""
                nb, over = p.evaluate(lap)
                check(f"b. {name}: names never pile up: {nb} on screen, none within 2 px of another" + (" (about 250 on desktop)" if name == "desktop" else ""),
                      over == 0 and (nb >= 180 if name == "desktop" else 40 <= nb <= 220), (nb, over))
                check(f"b. {name}: the top 25 hubs are star hubs", len(p.evaluate("KGRAPH.stars()")) == 25 and p.evaluate("KGRAPH.stars()")[0] == n[best][0])
                box = p.locator("#kgGL").bounding_box()
                p.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                p.mouse.down()
                for k in range(8):
                    p.mouse.move(box["x"] + box["width"] / 2 + 12 * k, box["y"] + box["height"] / 2 + 5 * k)
                    p.wait_for_timeout(30)
                p.mouse.up()
                p.wait_for_timeout(600)
                nb2, over2 = p.evaluate(lap)
                check(f"b. {name}: after a pan the names are placed again (still none within 2 px)", over2 == 0 and nb2 >= 10, (nb2, over2))
                # search -> select -> details
                if name == "phone":
                    p.click("#kgSearchBtn")
                p.fill("#kgQ", title(best)[:6])
                p.wait_for_selector("#kgResults li[role=option]", timeout=10000)
                first = p.locator("#kgResults li[role=option]").first.inner_text()
                check(f"b. {name}: search lists matches (top: the biggest hub for its own name)", title(best) in first, first)
                p.locator("#kgResults li[role=option]").first.click()
                p.wait_for_timeout(900)
                check(f"b. {name}: picking a match selects that note", p.evaluate("KGRAPH.selected()") == n[best][0], p.evaluate("KGRAPH.selected()"))
                st = p.locator("#kgSelTitle")
                vis_panel = p.evaluate("""() => { const r = document.querySelector('#kgRight').getBoundingClientRect();
                    return r.height > 100 && r.top < innerHeight - 100 && getComputedStyle(document.querySelector('#kgRight')).visibility === 'visible'; }""")
                check(f"b. {name}: the details panel opens: title, group, summary, Ask JARVIS = more.html?q=<title>",
                      vis_panel and st.inner_text() == title(best) and p.locator(".kg-sum").inner_text().strip() != ""
                      and p.get_attribute(".kg-btn.primary", "href") == "more.html?q=" + __import__("urllib.parse").parse.quote(title(best), safe="-_.!~*'()"),
                      [vis_panel, st.inner_text(), p.get_attribute(".kg-btn.primary", "href")])
                rows = p.locator("#kgRightBody .kg-list .kg-row")
                check(f"b. {name}: linked notes listed", rows.count() >= 10, rows.count())
                jump = rows.nth(1)
                jt = jump.locator(".t").inner_text()
                jump.click()
                p.wait_for_timeout(900)
                check(f"b. {name}: a linked note jumps (selects it)", p.locator("#kgSelTitle").inner_text() == jt and p.evaluate("KGRAPH.selected()") != n[best][0], jt)
                if name == "phone":
                    check("b. phone: details = a bottom sheet", p.evaluate("document.querySelector('#kg').classList.contains('sheet-open')"))
                    bad = AK.taps(p)
                    check("b. phone: taps >= 44 px with the details sheet open", not bad, bad)
                    p.click(".kg-close")
                    p.wait_for_timeout(500)
                    check("b. phone: the sheet closes and the selection clears", p.evaluate("KGRAPH.selected()") is None
                          and not p.evaluate("document.querySelector('#kg').classList.contains('sheet-open')"))
                else:
                    p.click("[data-act=clear]")
                    p.wait_for_timeout(300)
                # a tap on a dot
                p.evaluate("KGRAPH.select(%s)" % json.dumps(n[best][0]))
                p.wait_for_timeout(1000)
                if name == "phone":
                    p.click(".kg-close")
                    p.wait_for_timeout(300)
                # a big dot the finger can reach: inside the canvas and not under the top bar / buttons (wave-1220: the bigger brain
                # put the 4th-largest dot under the phone's header, where a real tap hits the header, as it should)
                box = p.locator("#kgGL").bounding_box()
                target, pos = None, None
                for i in sorted(range(len(n)), key=lambda i: -n[i][3])[3:60]:
                    q = p.evaluate("KGRAPH.screenOf(%s)" % json.dumps(n[i][0]))
                    if q and 8 < q["x"] < box["width"] - 8 and 8 < q["y"] < box["height"] - 8 and p.evaluate(
                            "([x, y]) => { const e = document.elementFromPoint(x, y); return !!e && e.id === 'kgGL'; }",
                            [box["x"] + q["x"], box["y"] + q["y"]]):
                        target, pos = i, q
                        break
                target = sorted(range(len(n)), key=lambda i: -n[i][3])[3] if target is None else target
                hit = None
                if pos and 0 < pos["x"] < box["width"] and 0 < pos["y"] < box["height"]:
                    p.mouse.click(box["x"] + pos["x"], box["y"] + pos["y"])
                    p.wait_for_timeout(700)
                    hit = p.evaluate("KGRAPH.selected()")
                check(f"b. {name}: a tap on a dot selects that note", hit == n[target][0], [hit, n[target][0], pos])
                if name == "phone":
                    p.click(".kg-close")
                else:
                    p.click("[data-act=clear]")
                p.wait_for_timeout(500)
                # view moves: wheel, drag, double click
                v0 = p.evaluate("KGRAPH.view()")
                cx, cy = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.62
                p.mouse.move(cx, cy)
                p.mouse.wheel(0, -300)
                p.wait_for_timeout(300)
                v1 = p.evaluate("KGRAPH.view()")
                p.mouse.move(cx, cy)
                p.mouse.down()
                p.mouse.move(cx + 60, cy + 40, steps=6)
                p.mouse.up()
                p.wait_for_timeout(200)
                v2 = p.evaluate("KGRAPH.view()")
                p.mouse.dblclick(cx, cy)
                p.wait_for_timeout(900)
                v3 = p.evaluate("KGRAPH.view()")
                check(f"b. {name}: wheel zooms in, drag pans, double click zooms in",
                      v1["s"] > v0["s"] * 1.2 and abs(v2["cx"] - v1["cx"]) > 20 / v1["s"] and v3["s"] > v2["s"] * 1.8, [v0["s"], v1["s"], v2["cx"] - v1["cx"], v3["s"]])
                # tabs and group checkboxes
                p.click("#kgTabs [data-view=hubs]")
                p.wait_for_timeout(300)
                hubs = sum(1 for r in n if r[3] >= 20)
                check(f"b. {name}: the Hubs tab shows the {hubs} notes with 20+ links", p.evaluate("KGRAPH.counts().shown[0]") == hubs, p.evaluate("KGRAPH.counts().shown"))
                p.click("#kgTabs [data-view=all]")
                p.wait_for_timeout(300)
                gi = next(k for k, x in enumerate(d["g"]) if x[0] == "trade")
                if name == "phone":
                    p.click("#kgTreeBtn")
                    p.wait_for_timeout(500)
                    bad = AK.taps(p)
                    check("b. phone: the groups sheet opens; taps >= 44 px in it", p.evaluate("document.querySelector('#kg').classList.contains('tree-open')") and not bad, bad)
                p.locator(f"#kgTree input[data-g='{gi}']").click()
                p.wait_for_timeout(300)
                shown = p.evaluate("KGRAPH.counts().shown")
                check(f"b. {name}: unticking Trades hides the {d['g'][gi][2]} trades and their links",
                      shown[0] == len(n) - d["g"][gi][2] and shown[1] < len(d["e"]) // 2, shown)
                p.locator(f"#kgTree input[data-g='{gi}']").click()
                p.wait_for_timeout(200)
                if name == "phone":
                    p.click("#kgTreeClose")
                    p.wait_for_timeout(400)
                    bad = AK.taps(p)
                    check("b. phone: taps >= 44 px (graph screen)", not bad, bad)
                check(f"b. {name}: 0 console errors, nothing fetched off the site", not errs and not off, errs[:3] + off[:3])
                ctx.close()
            # no sideways scroll
            for w in (375, 390, 430, 1280):
                ctx, p, errs, _s, _o = AK.page(br, origin, w=w, h=844 if w < 1000 else 800)
                open_page(p, origin)
                p.evaluate("KGRAPH.select(%s)" % json.dumps(n[best][0]))
                p.wait_for_timeout(700)
                check(f"b. {w} px: no sideways scroll (details open too)", AK.no_sideways(p), p.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
                ctx.close()
            # reduced motion
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844, reduced=True)
            open_page(p, origin)
            p.evaluate("KGRAPH.resetFrames()")
            p.wait_for_timeout(1200)
            idle = len(p.evaluate("KGRAPH.frames()"))
            v = p.evaluate("KGRAPH.view()")
            p.evaluate("KGRAPH.select(%s)" % json.dumps(n[best][0]))
            moved = p.evaluate("KGRAPH.view()")
            check("b. reduced motion: no drift / twinkle, no idle frame loop, the flight to a note is instant",
                  v["motion"] is False and idle <= 2 and moved["s"] != v["s"], [v["motion"], idle, v["s"], moved["s"]])
            check("b. reduced motion: 0 console errors", not errs, errs[:3])
            ctx.close()
            # Canvas 2D fallback + a deep link
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844)
            open_page(p, origin, "?gl=0&n=" + __import__("urllib.parse").parse.quote(n[best][0]))
            pr = p.evaluate("KGRAPH.probe()")
            check("b. ?gl=0: the Canvas 2D fallback draws the graph", p.evaluate("KGRAPH.mode") == "2d" and pr["lit"] >= 5, [p.evaluate("KGRAPH.mode"), pr])
            check("b. ?n=<note>: opens on that note", p.evaluate("KGRAPH.selected()") == n[best][0], p.evaluate("KGRAPH.selected()"))
            check("b. 2D fallback: 0 console errors", not errs, errs[:3])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    data = data_checks()
    dbrain = data_tab_checks()
    browser_checks(data)
    data_tab_browser(dbrain, len(data["n"]))
    AK.finish()
