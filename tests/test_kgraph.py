"""The Knowledge Universe (Data Port Infinity, dp-graph 2026-12-14; day-kgraph before it):
tools/kgraph_build.py -> tools/web_public/renaissance/kgraph.json -> renaissance/graph.html (+ graph.js, graph.css; WebGL via three r160).

    python -X utf8 -m tests.test_kgraph          (~3 min; browser part under the lock when run by tests/run_area.py)

a. data: kgraph_build --check is in step; the file's shape (cols, rows of 10, deduplicated links, degrees = the links, group counts,
   gdir, clusters), every node a real vault note with a stable slug id (nid) of its vault path, the hidden bot left out, < 350 KB
   gzipped; positions STABLE: a new note in a copy of the vault leaves every other note where it was and lands next to its links;
   tools/site_privacy.py --scan finds 0; the page links dp.css / graph.css / graph.js with ?v=, imports the vendored three and the shared
   motion setting (no CDN, no outside host), builds no markup from data, storage in try / catch, the embed contract documented, no
   invented "Verified" badge.
b. browser, phone 393 x 852: the JSON loads, counts = kgraph.json (and what the GPU draws), WebGL draws, labels never overlap, search ->
   select -> inspector (title, tabs = real neighbour counts per group, date only when known, Connected Intelligence filters the graph,
   Ask ORACLE = dp/oracle.html?q=<title>&focus=<nid>), depth 1-3 (+ through the index notes), compare, explore, domains, relationships,
   clusters open on a tap, saved views, playback (weekly bins = the dated notes, the cut hides later notes, play / pause), fullscreen,
   zoom +/- / recenter, pinch, the motion setting from the Display sheet, taps >= 44 px (closed, inspector open, each sheet), 0 errors.
   Embed: ?embed=1 hides the chrome; #focus= and postMessage kg-focus draw gold (non-links dropped); kg-ready / kg-focused reach the
   parent. Desktop 1200: the inspector is a side panel, legend + stats bar. 375 / 390 / 402 / 430 / 1200: no sideways scroll, taps,
   the chips above the graph and the playback above the tab bar. Reduced motion: no idle frames, the flight cuts; static: no playback;
   hidden: drawing and playback stop. ?gl=0 draws with Canvas 2D, ?id= / ?n= open on a note, ?q= pre-fills the search.
(The Data tab's own checks moved to dp-home's tests with data.html, 2026-12-14.)
"""
from __future__ import annotations

import collections
import datetime
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tests import agora_kit as AK  # noqa: E402

REN = os.path.join(AK.WEB, "renaissance")
VAULT = os.path.join(ROOT, "vault", "ZEUS Brain")
COLS = ["name", "title", "g", "deg", "x", "y", "summary", "date", "nid", "c"]
check = AK.check
NID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*(/[a-z0-9]+(-[a-z0-9]+)*)*")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def read(name):
    with open(os.path.join(REN, name), encoding="utf-8") as fh:
        return fh.read()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "note"


def pairs_of(d):
    e = d["e"]
    return [(e[2 * k], e[2 * k + 1]) for k in range(len(e) // 2)]


def data_checks():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "kgraph_build.py"), "--check"], capture_output=True, text=True, timeout=300)
    check("a. kgraph_build.py --check: kgraph.json is in step with the vault", r.returncode == 0 and "in step" in r.stdout, r.stdout + r.stderr)
    raw = read("kgraph.json")
    d = json.loads(raw)
    n, g = d["n"], d["g"]
    check("a. the shape: v 1, kind olympus-kgraph, cols = [name, title, g, deg, x, y, summary, date, nid, c], rows of 10, links flat pairs",
          d.get("v") == 1 and d.get("kind") == "olympus-kgraph" and d.get("cols") == COLS and all(len(r) == 10 for r in n)
          and len(d["e"]) % 2 == 0 and len(n) > 1000 and str(d.get("layout", "")).startswith("kg-"), [d.get("cols"), d.get("layout")])
    pairs = pairs_of(d)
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
    notes, paths = set(), set()
    for dp, _dn, fns in os.walk(VAULT):
        for f in fns:
            if f.endswith(".md"):
                notes.add(f[:-3])
                rel = os.path.relpath(os.path.join(dp, f[:-3]), VAULT).replace(os.sep, "/")
                paths.add("/".join(slug(p) for p in rel.split("/")))
    check("a. every node is a real vault note (no invented nodes)", all(r[0] in notes for r in n), [r[0] for r in n if r[0] not in notes][:5])
    nids = [r[8] for r in n]
    base = [re.sub(r"-\d+$", "", x) if x not in paths else x for x in nids]
    check("a. nid: every note has a unique, slug-shaped id = the slug of its vault path (e.g. strategies/atlas)",
          len(set(nids)) == len(nids) and all(NID.fullmatch(x) for x in nids) and all(b in paths for b in base)
          and all(x.split("/")[-1].startswith(slug(r[0])) for x, r in zip(nids, n)), [x for x, b in zip(nids, base) if b not in paths][:5])
    gdir = d.get("gdir", [])
    check("a. gdir: each group's vault folder (\"\" = the vault's top), each one real",
          len(gdir) == len(g) and all(f == "" or os.path.isdir(os.path.join(VAULT, f)) for f in gdir), gdir)
    cl = d.get("c", [])
    cnt = collections.Counter(r[9] for r in n)
    check(f"a. clusters ({len(cl)}): [label, top note, count, cx, cy, r], counts = the rows, 4+ notes each, the top note inside",
          8 <= len(cl) <= 40 and all(len(c) == 6 and isinstance(c[0], str) and c[0] and c[2] == cnt[k] >= 4 and n[c[1]][9] == k for k, c in enumerate(cl))
          and all(-1 <= r[9] < len(cl) for r in n), [c[:3] for c in cl][:5])
    check("a. dates: \"\" or YYYY-MM-DD (never invented), most notes dated",
          all(r[7] == "" or DATE.fullmatch(r[7]) for r in n) and sum(1 for r in n if r[7]) > 0.5 * len(n))
    check("a. summaries: 1-2 lines (<= 190 characters), most notes have one",
          all(len(r[6]) <= 190 for r in n) and sum(1 for r in n if r[6]) > 0.9 * len(n))
    gz = len(gzip.compress(raw.encode("utf-8"), 9))
    check(f"a. small: {len(raw) // 1024} KB, {gz // 1024} KB gzipped (< 350 KB)", gz < 350 * 1024)
    stability(d)
    tmp = tempfile.mkdtemp(prefix="kgraph-privacy-")
    try:
        for f in ("kgraph.json", "graph.html", "graph.js", "graph.css"):
            shutil.copy(os.path.join(REN, f), tmp)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "site_privacy.py"), "--scan", tmp], capture_output=True, text=True, timeout=120)
        check("a. site_privacy --scan of the data + the page: 0 findings", r.returncode == 0 and "0 findings" in r.stdout, r.stdout[-600:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    html, js, css = read("graph.html"), read("graph.js"), read("graph.css")
    check("a. graph.html: dp/dp.css?v=, graph.css?v= and graph.js?v= (module), the home-screen meta, a back link to the Data tab",
          re.search(r'href="dp/dp\.css\?v=\d+"', html) and re.search(r'href="graph\.css\?v=\d+"', html)
          and re.search(r'<script type="module" src="graph\.js\?v=\d+"', html)
          and 'apple-mobile-web-app-capable' in html and 'viewport-fit=cover' in html and 'href="data.html"' in html)
    check("a. graph.js imports the vendored three and the shared motion setting (no CDN), no outside host in the page",
          "from '../jarvis/three.module.min.js'" in js and re.search(r"import \{ motion \} from '\./dp/dpshell\.js\?v=\d+'", js)
          and not re.search(r"https?://", re.sub(r"http://www\.w3\.org/2000/svg", "", js + css + html)))
    check("a. no markup built from data (no innerHTML / insertAdjacentHTML); storage only in try / catch",
          "innerHTML" not in js and "insertAdjacentHTML" not in js and all("try" in ln for ln in js.splitlines() if "localStorage." in ln))
    check("a. motion honoured in the code: Reduce Motion (matchMedia), the dp.motion setting, the CSS blocks",
          "prefers-reduced-motion: reduce" in js and "motion.get()" in js and "@media (prefers-reduced-motion: reduce)" in css
          and 'html[data-dp-motion="static"]' in css)
    check("a. the embed contract is written down in graph.js (embed=1, #focus=, kg-focus, kg-ready, kg-focused, the file's cols)",
          all(k in js[:6000] for k in ("embed=1", "#focus=", "'kg-focus'", "'kg-ready'", "'kg-focused'", "nid")))
    check("a. no invented trust badges (no 'Verified' anywhere on the page)", "erified" not in js + html + css)
    return d


def stability(d):
    """a new note in a copy of the vault: every note already drawn keeps its exact place, the new one lands by its links"""
    import kgraph_build as KB
    tmp = tempfile.mkdtemp(prefix="kgraph-stable-")
    try:
        vault = os.path.join(tmp, "ZEUS Brain")
        shutil.copytree(VAULT, vault)
        tdir = os.path.join(vault, "Trades")
        src = sorted(f for f in os.listdir(tdir) if f.endswith(".md"))[-1]
        with open(os.path.join(tdir, src), encoding="utf-8") as fh:
            body = fh.read()
        new = "Trade 2026-12-31 0300 test note"
        with open(os.path.join(tdir, new + ".md"), "w", encoding="utf-8") as fh:
            fh.write(body)
        out = KB.build(vault=vault, out=os.path.join(REN, "kgraph.json"))     # reads the published file as the previous layout; writes nothing
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    old = {r[8]: (r[4], r[5]) for r in d["n"]}
    now = {r[8]: (r[4], r[5]) for r in out["n"]}
    moved = [k for k in old if k in now and now[k] != old[k]]
    nid = "trades/" + slug(new)
    i = next((k for k, r in enumerate(out["n"]) if r[8] == nid), -1)
    near = None
    if i >= 0:
        nb = [b if a == i else a for a, b in pairs_of(out) if i in (a, b)]
        x, y = out["n"][i][4], out["n"][i][5]
        near = min((((out["n"][j][4] - x) ** 2 + (out["n"][j][5] - y) ** 2) ** 0.5 for j in nb if out["n"][j][2] != 0), default=None)
    check(f"a. stable positions: a new note leaves all {len(old)} drawn notes in place (moved: {len(moved)}) and lands next to its links "
          f"({near and round(near)} units from the nearest, < 160)", not moved and i >= 0 and near is not None and near < 160 and out["layout"] == d["layout"],
          [moved[:5], i, near])


def open_page(p, origin, q=""):
    p.goto(f"{origin}/renaissance/graph.html{q}")
    p.wait_for_function("window.KGRAPH && KGRAPH.ready()", timeout=120000, polling=200)
    p.wait_for_timeout(500)


DENSITY = """() => { const r = (s) => document.querySelector(s).getBoundingClientRect(), chips = [...document.querySelectorAll('#kgChips .ku-chip')].filter((c) => c.offsetParent);
  const cb = r('#kgChips'), ins = r('#kgInsp'), acts = r('.ku-acts'), cards = [...document.querySelectorAll('.ku-cards > .ku-card')].map((c) => c.getBoundingClientRect());
  return { head: Math.round(r('.ku-head').height), tools: Math.round(r('.ku-tools').height), chips: chips.map((c) => c.id),
    chipsFit: chips.length === 3 && chips.every((c) => c.getBoundingClientRect().right <= cb.right + 0.5) && r('#kgFullBtn').left >= cb.right - 1,
    fade: document.querySelector('#kgChips').classList.contains('more'), sheetBot: Math.round(ins.bottom), playTop: Math.round(r('#kgPlay').top),
    sideBySide: cards.length === 2 && Math.abs(cards[0].top - cards[1].top) < 1 && cards[1].left > cards[0].right,
    ciSeen: [...document.querySelectorAll('.ku-ci')].filter((c) => { const b = c.getBoundingClientRect(), m = (b.top + b.bottom) / 2; return m > ins.top && m < acts.top - 8; }).length,
    actsIn: acts.top >= ins.top && acts.bottom <= ins.bottom + 0.5 && acts.height <= 52, actsTop: Math.round(acts.top), sumTop: Math.round(cards[0] ? cards[0].top : 9999),
    mapH: Math.round(ins.top - r('#kgStage').top) }; }"""
LAP = """() => { const b = KGRAPH.labelBoxes(); let n = 0;
  for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) {
    const p = b[i], q = b[j]; if (p[1] < q[3] + 2 && q[1] < p[3] + 2 && p[2] < q[4] + 2 && q[2] < p[4] + 2) n++; }
  return [b.length, n]; }"""
VISIBLE = "(s) => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(), c = getComputedStyle(e); " \
          "return !e.hidden && c.display !== 'none' && c.visibility !== 'hidden' && r.width > 0 && r.height > 0; }"


def vis(p, sel):
    return p.evaluate(VISIBLE, sel)


def wait_still(p, ms=900):
    p.wait_for_timeout(ms)


def neighbours(d, i):
    return [b if a == i else a for a, b in pairs_of(d) if i in (a, b)]


def phone_checks(br, origin, d):
    n, g = d["n"], d["g"]
    by = {r[8]: k for k, r in enumerate(n)}
    atlas, home = by["strategies/atlas"], max(range(len(n)), key=lambda i: n[i][3])
    title = lambda i: n[i][1] or n[i][0]  # noqa: E731
    ctx, p, errs, _seen, off = AK.page(br, origin, w=393, h=852)
    open_page(p, origin)
    c = p.evaluate("KGRAPH.counts()")
    check(f"b. phone: the JSON loads; nodes / links = kgraph.json ({len(n)} / {len(d['e']) // 2}), and the GPU draws them all",
          c["nodes"] == len(n) and c["edges"] == len(d["e"]) // 2 and c["drawnNodes"] == len(n) and c["drawnEdges"] == len(d["e"]) // 2, c)
    check("b. phone: WebGL, and the canvas draws (non-black pixels)", p.evaluate("KGRAPH.mode") == "webgl" and p.evaluate("KGRAPH.probe()")["lit"] >= 8,
          [p.evaluate("KGRAPH.mode"), p.evaluate("KGRAPH.probe()")])
    t = p.evaluate("KGRAPH.timings()")
    print(f"     timings at 393 x 852 (software GL): fetch {t.get('fetch', 0):.0f} ms, parse {t.get('parse', 0):.0f} ms, setup {t.get('setup', 0):.0f} ms, "
          f"first draw {t.get('firstDraw', 0):.0f} ms, total {t.get('total', 0):.0f} ms")
    nb, over = p.evaluate(LAP)
    check(f"b. phone: names never pile up: {nb} on screen, none within 2 px of another", over == 0 and nb >= 25, (nb, over))
    stars = p.evaluate("KGRAPH.stars()")
    check("b. phone: the top 25 hubs are star hubs, ZEUS Home first", len(stars) == 25 and stars[0] == n[home][0], stars[:3])
    bad = AK.taps(p)
    check("b. phone: taps >= 44 px (graph screen)", not bad, bad)
    check("b. phone: 0 console errors at full quality", not errs and not off, errs[:3] + off[:3])
    open_page(p, origin, "?gq=1")                                          # the flows at quality 1: software GL is slow (the GPU part is above)
    # search -> select -> inspector
    p.fill("#kgQ", "ATLAS")
    p.wait_for_selector("#kgResults li[role=option]", timeout=10000)
    opts = p.locator("#kgResults li[role=option]")
    k = next((j for j in range(opts.count()) if opts.nth(j).inner_text().split("\n")[0].strip() == title(atlas)), 0)
    opts.nth(k).click()
    wait_still(p)
    check("b. phone: search lists matches; picking one selects that note", p.evaluate("KGRAPH.selectedNid()") == "strategies/atlas", p.evaluate("KGRAPH.selectedNid()"))
    want = collections.Counter(g[n[j][2]][1] for j in neighbours(d, atlas))
    tabs = p.evaluate("[...document.querySelectorAll('#kgInspBody [role=tab]')].map((b) => b.textContent.trim())")
    check("b. phone: the inspector opens: title, Overview + a tab per group with the REAL neighbour count",
          vis(p, "#kgInsp") and p.inner_text("#kgSelTitle") == title(atlas) and tabs[0] == "Overview"
          and sorted(tabs[1:]) == sorted(f"{lab} ({cnt:,})" for lab, cnt in want.items()), [tabs, dict(want)])
    ask = p.get_attribute("#kgAsk", "href")
    check("b. phone: Ask ORACLE = dp/oracle.html?q=<title>&focus=<nid> (the one gold action); Explore and Compare there",
          ask == "dp/oracle.html?q=" + urllib.parse.quote(title(atlas), safe="-_.!~*'()") + "&focus=" + urllib.parse.quote("strategies/atlas", safe="-_.!~*'()")
          and vis(p, "#kgExplore") and vis(p, "#kgCompare"), ask)
    body = p.inner_text("#kgInspBody")
    check("b. phone: the summary card: links, domain, the record path; the date only when the note has one",
          ("Date:" in body) == bool(n[atlas][7]) and f"{n[atlas][3]:,} linked notes" in body and "ZEUS Brain/" in body, body[:300])
    bad = AK.taps(p)
    check("b. phone: taps >= 44 px with the inspector open", not bad, bad)
    dn = p.evaluate(DENSITY)
    check("b. 393 px density (reference 08): header <= 46 px, tools <= 92 px, the 3 filter chips + full screen on one row (none hidden), "
          "the sheet above the playback bar, Summary and Connected Intelligence side by side, 3+ of its rows and the action row in the first view",
          dn["head"] <= 46 and dn["tools"] <= 92 and dn["chipsFit"] and not dn["fade"] and dn["sheetBot"] <= dn["playTop"] + 1 and dn["sideBySide"]
          and dn["ciSeen"] >= 3 and dn["actsIn"] and dn["sumTop"] < dn["actsTop"] - 60 and dn["mapH"] >= 180, dn)
    p.click("#kgGrab")
    p.wait_for_timeout(400)
    check("b. phone: the handle pulls the sheet up", p.evaluate("document.querySelector('#kgInsp').classList.contains('full')"))
    p.click("#kgGrab")
    gi = next(j for j, x in enumerate(g) if x[0] == "trade")
    p.click(f"#kgInspBody .ku-ci >> nth=0")
    wait_still(p)
    st = p.evaluate("KGRAPH.state()")
    fg = st["focusG"]
    lit = p.evaluate("KGRAPH.counts().lit")
    check("b. phone: a Connected Intelligence row lights just that group's linked notes",
          fg >= 0 and lit == 1 + sum(1 for j in neighbours(d, atlas) if n[j][2] == fg), [fg, lit])
    p.click("#kgInspBody [role=tab] >> nth=0")
    # depth
    p.evaluate("KGRAPH.select(%s)" % json.dumps(next(r[8] for r in n if r[2] == gi)))
    wait_still(p)
    l1 = p.evaluate("KGRAPH.state().lvl")
    p.click("#kgDepthBtn")
    p.wait_for_selector("#kgPop:not([hidden])")
    bad = AK.taps(p)
    p.click("#kgPop button:has-text('2 hops')")
    p.wait_for_timeout(300)
    l2 = p.evaluate("KGRAPH.state().lvl")
    p.click("#kgPop button:has-text('3 hops')")
    p.wait_for_timeout(300)
    l3 = p.evaluate("KGRAPH.state().lvl")
    p.click("#kgPop .ku-opt")                                             # pass through the index notes
    p.wait_for_timeout(300)
    l3h = p.evaluate("KGRAPH.state().lvl")
    check("b. phone: depth 1 / 2 / 3 hops light more notes each time; through the index notes reaches more; taps in the sheet",
          l1[2] == 0 and l2[2] > 0 and l3[3] > 0 and sum(l3) > sum(l2) > sum(l1) and sum(l3h) > sum(l3) and not bad, [l1, l2, l3, l3h, bad])
    p.click("#kgPop .ku-opt")
    p.click("#kgPop button:has-text('1 hop')")
    p.click("#kgPopX")
    # compare
    p.evaluate("KGRAPH.select('strategies/atlas')")
    wait_still(p, 600)
    p.click("#kgCompare")
    p.evaluate("KGRAPH.select('zeus-home')")
    wait_still(p, 600)
    st = p.evaluate("KGRAPH.state()")
    check("b. phone: Compare: tap Compare, then another note: the two side by side, shared links lit",
          st["cmp"] == n[home][0] and vis(p, "#kgCmpTitle") and p.locator(".ku-cmp .ku-card").count() == 2, st["cmp"])
    p.click("[aria-label='Close the comparison']")
    wait_still(p, 500)
    # explore
    p.click("#kgExplore")
    wait_still(p)
    st, sh = p.evaluate("KGRAPH.state()"), p.evaluate("KGRAPH.counts().shown")
    check("b. phone: Explore connections keeps only the selection's neighbourhood, with a banner",
          st["explore"] and sh[0] == 1 + len(set(neighbours(d, atlas))) and vis(p, "#kgBanner"), [st["explore"], sh])
    p.click("#kgBannerX")
    wait_still(p, 600)
    check("b. phone: the banner's x shows everything again", p.evaluate("KGRAPH.counts().shown")[0] == len(n) and not p.evaluate("KGRAPH.state().explore"))
    p.click("[aria-label='Close the inspector']")
    wait_still(p, 500)
    # domains
    p.click("#kgDomBtn")
    p.wait_for_selector("#kgPop:not([hidden])")
    bad = AK.taps(p)
    p.click(f"#kgPop .ku-opt:has-text('Trades')")
    p.wait_for_timeout(300)
    shown = p.evaluate("KGRAPH.counts().shown")
    check(f"b. phone: Domains: unticking Trades hides the {g[gi][2]} trades and their links; taps in the sheet",
          shown[0] == len(n) - g[gi][2] and shown[1] < len(d["e"]) // 2 and not bad, [shown, bad])
    p.click("#kgPop button:has-text('All')")
    p.click("#kgPopX")
    # relationships
    p.click("#kgRelBtn")
    p.wait_for_selector("#kgPop:not([hidden])")
    bad = AK.taps(p)
    st = p.evaluate("KGRAPH.state()")
    p.click("#kgPop button:has-text('None')")
    p.wait_for_timeout(300)
    s0 = p.evaluate("KGRAPH.counts().shown")
    p.click("#kgPop button:has-text('Hide index links')")
    p.wait_for_timeout(300)
    s1 = p.evaluate("KGRAPH.counts().shown")
    p.click("#kgPop button:has-text('All')")
    p.wait_for_timeout(300)
    s2 = p.evaluate("KGRAPH.counts().shown")
    kinds = {tuple(sorted((n[a][2], n[b][2]))) for a, b in pairs_of(d)}
    check(f"b. phone: Relationships: {st['kinds']} kinds (= the domain pairs the links join); None hides every link, not the notes",
          st["kinds"] == len(kinds) and s0 == [len(n), 0] and 0 < s1[1] < s2[1] == len(d["e"]) // 2 and not bad, [st["kinds"], len(kinds), s0, s1, s2, bad])
    p.click("#kgPopX")
    # clusters
    p.click("#kgClusterIc")                                               # on a phone: the map's right rail (the chip from 900 px)
    wait_still(p)
    st = p.evaluate("KGRAPH.state()")
    check(f"b. phone: clusters: {len(d['c'])} closed clusters", st["clusterMode"] and st["collapsed"] == len(d["c"]) and p.evaluate("KGRAPH.counts().clusters") == len(d["c"]), st)
    box = p.locator("#kgGL").bounding_box()
    ck = None
    for k in range(len(d["c"])):
        at = p.evaluate(f"KGRAPH.clusterAt({k})")
        if at and 70 < at["x"] < box["width"] - 20 and 20 < at["y"] < box["height"] - 120:
            ck = k
            p.mouse.click(box["x"] + at["x"], box["y"] + at["y"])
            break
    wait_still(p)
    check("b. phone: a tap on a cluster opens it", ck is not None and p.evaluate("KGRAPH.state().collapsed") == len(d["c"]) - 1, [ck, p.evaluate("KGRAPH.state().collapsed")])
    p.click("#kgClusterIc")
    wait_still(p, 400)
    # saved views
    p.evaluate("KGRAPH.select('strategies/atlas')")
    wait_still(p, 700)
    p.click("#kgViewsIc")
    p.wait_for_selector("#kgPop:not([hidden])")
    p.click("#kgPop button:has-text('Save this view')")
    p.wait_for_timeout(300)
    saved = p.evaluate("(() => { try { return JSON.parse(localStorage.getItem('kg.views') || '[]'); } catch (e) { return null; } })()")
    bad = AK.taps(p)
    p.click("#kgPopX")
    p.click("[aria-label='Close the inspector']")
    wait_still(p, 500)
    p.click("#kgViewsIc")
    p.wait_for_selector("#kgPop .ku-view")
    p.click("#kgPop .ku-view .ku-row")
    wait_still(p)
    check("b. phone: saved views: saved on this phone (localStorage kg.views) and opened again (the selection comes back)",
          saved and saved[0]["sel"] == "strategies/atlas" and p.evaluate("KGRAPH.selectedNid()") == "strategies/atlas" and not bad, [saved and saved[0], bad])
    p.click("[aria-label='Close the inspector']")
    wait_still(p, 500)
    # playback
    st = p.evaluate("KGRAPH.state()")
    dated = [r for r in n if r[7]]
    day = lambda s: (datetime.date.fromisoformat(s) - datetime.date(1970, 1, 1)).days  # noqa: E731
    check(f"b. phone: playback shown (real dates): {len(dated)} dated notes, weekly bins add up to them, first to last date",
          not st["playHidden"] and st["dated"] == len(dated) and sum(st["bins"]) == len(dated)
          and st["d0"] == min(day(r[7]) for r in dated) and st["d1"] == max(day(r[7]) for r in dated), [st["dated"], st["bins"] and sum(st["bins"]), st["d0"], st["d1"]])
    mid = (st["d0"] + st["d1"]) // 2
    p.evaluate(f"KGRAPH.setCut({mid})")
    p.wait_for_timeout(400)
    at = p.evaluate("KGRAPH.shownAt()")
    check("b. phone: the time cut shows the undated notes + those dated up to it", at == len(n) - len(dated) + sum(1 for r in dated if day(r[7]) <= mid), [at, mid])
    p.evaluate("KGRAPH.setCut(null)")
    p.click("#kgPlayBtn")
    p.wait_for_timeout(1500)
    s1 = p.evaluate("KGRAPH.state()")
    p.click("#kgPlayBtn")
    p.wait_for_timeout(300)
    s2 = p.evaluate("KGRAPH.state()")
    check("b. phone: play runs the year forward from the first date, pause stops it",
          s1["playing"] and s1["cut"] is not None and st["d0"] <= s1["cut"] < st["d1"] and not s2["playing"], [s1["playing"], s1["cut"], s2["playing"]])
    p.evaluate("KGRAPH.setCut(null)")
    # zoom, recenter, pinch
    v0 = p.evaluate("KGRAPH.view()")
    p.click("[data-act=zin]")
    wait_still(p)
    v1 = p.evaluate("KGRAPH.view()")
    p.click("[data-act=zout]")
    p.click("[data-act=zout]")
    wait_still(p)
    v2 = p.evaluate("KGRAPH.view()")
    p.click("[data-act=fit]")
    wait_still(p)
    v3 = p.evaluate("KGRAPH.view()")
    pinch = """() => { const c = document.querySelector('#kgGL'), r = c.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      const ev = (t, id, dx) => c.dispatchEvent(new PointerEvent(t, { pointerId: id, pointerType: 'touch', isPrimary: id === 11, clientX: x + dx, clientY: y, bubbles: true }));
      ev('pointerdown', 11, -30); ev('pointerdown', 12, 30);
      for (let k = 1; k <= 6; k++) { ev('pointermove', 11, -30 - 10 * k); ev('pointermove', 12, 30 + 10 * k); }
      ev('pointerup', 11, -90); ev('pointerup', 12, 90); return KGRAPH.view().s; }"""
    s4 = p.evaluate(pinch)
    check("b. phone: + zooms in, - zooms out, recenter fits the whole graph again, a two-finger pinch zooms",
          v1["s"] > v0["s"] * 1.3 and v2["s"] < v1["s"] and abs(v3["s"] - v3["fit"]) < 0.02 * v3["fit"] and s4 > v3["s"] * 2.5, [v0["s"], v1["s"], v2["s"], v3["s"], v3["fit"], s4])
    p.click("[data-act=fit]")
    wait_still(p, 700)
    # fullscreen
    p.click("#kgFullBtn")
    p.wait_for_timeout(500)
    full = [p.evaluate("KGRAPH.state().full"), vis(p, ".ku-head"), vis(p, "#kgExitFull"), vis(p, "nav.tabbar")]
    p.click("#kgExitFull")
    p.wait_for_timeout(500)
    check("b. phone: fullscreen hides the header, tools and tab bar; its x brings them back",
          full == [True, False, True, False] and not p.evaluate("KGRAPH.state().full") and vis(p, ".ku-head"), full)
    # the motion setting (shared with the rest of Data Port)
    p.click("#kgDisplayBtn")
    p.wait_for_selector("#kgPop:not([hidden])")
    bad = AK.taps(p)
    p.click("#kgPop button:has-text('Static')")
    p.wait_for_timeout(300)
    mo = [p.evaluate("(() => { try { return localStorage.getItem('dp.motion'); } catch (e) { return null; } })()"),
          p.evaluate("document.documentElement.dataset.dpMotion"), p.evaluate("KGRAPH.view().motion")]
    p.click("#kgPop button:has-text('Full')")
    p.click("#kgPopX")
    check("b. phone: Display: the motion setting is the shared dp.motion (html[data-dp-motion]); taps in the sheet",
          mo == ["static", "static", "static"] and not bad, [mo, bad])
    check("b. phone: no sideways scroll; 0 console errors, nothing fetched off the site", AK.no_sideways(p) and not errs and not off, errs[:3] + off[:3])
    ctx.close()


def embed_checks(br, origin, d):
    ids = ["strategies/atlas", "zeus-home", "accounts/account-atlas"]
    ctx, p, errs, _s, off = AK.page(br, origin, w=393, h=700)
    open_page(p, origin, "?embed=1#focus=" + ",".join(ids))
    c = p.evaluate("KGRAPH.counts()")
    check("b. embed: ?embed=1 hides the header, tools, playback, inspector and tab bar (zoom / recenter stay)",
          not vis(p, ".ku-head") and not vis(p, ".ku-tools") and not vis(p, "#kgPlay") and not vis(p, "nav.tabbar") and vis(p, "[data-act=fit]"))
    check("b. embed: #focus=<nid>,<nid> draws those notes in gold and dims the rest", c["gold"] == 3 and p.evaluate("KGRAPH.view().dim") > 0.3, c)
    ctx.close()
    # a parent page frames it: the messages both ways
    ctx, p, errs, _s, off = AK.page(br, origin, w=430, h=760)
    p.goto(f"{origin}/kg_parent_test.html")                              # any same-origin page, then the frame put in it
    p.evaluate("""() => { window.msgs = []; addEventListener('message', (e) => { if (e.origin === location.origin) msgs.push(e.data); });
        const f = document.createElement('iframe'); f.id = 'f'; f.style.cssText = 'width:430px;height:700px;border:0';
        f.src = '/renaissance/graph.html?embed=1&gq=1#focus=strategies/atlas'; document.body.append(f); }""")
    p.wait_for_function("window.msgs && msgs.some((m) => m && m.type === 'kg-ready')", timeout=120000, polling=200)
    ready = p.evaluate("msgs.find((m) => m.type === 'kg-ready')")
    p.wait_for_function("msgs.some((m) => m && m.type === 'kg-focused')", timeout=20000, polling=100)   # the #focus= hash's answer first
    hashed = p.evaluate("msgs.filter((m) => m.type === 'kg-focused')")
    p.evaluate("""() => document.querySelector('#f').contentWindow.postMessage({ type: 'kg-focus', ids: ['strategies/atlas', 'zeus-home', 'nope/nope'],
        edges: [['strategies/atlas', 'zeus-home'], ['strategies/atlas', 'nope/nope'], ['zeus-home', 'accounts/account-atlas']] }, location.origin)""")
    p.wait_for_function("msgs.filter((m) => m && m.type === 'kg-focused').length >= 2", timeout=20000, polling=100)
    got = p.evaluate("msgs.filter((m) => m.type === 'kg-focused').pop()")
    gold = p.frames[1].evaluate("KGRAPH.counts()") if len(p.frames) > 1 else {}
    by = {r[8]: k for k, r in enumerate(d["n"])}
    links = set(pairs_of(d))
    sent = [["strategies/atlas", "zeus-home"], ["strategies/atlas", "nope/nope"], ["zeus-home", "accounts/account-atlas"]]
    ok = [e for e in sent if e[0] in by and e[1] in by and tuple(sorted((by[e[0]], by[e[1]]))) in links]
    lit = {"strategies/atlas", "zeus-home"} | {x for e in ok for x in e}
    real = got and sorted(got["found"]) == ["strategies/atlas", "zeus-home"] and got["missing"] == ["nope/nope"] and got["edges"] == len(ok) >= 1 \
        and ["strategies/atlas", "nope/nope"] in got["dropped"] and len(got["dropped"]) == len(sent) - len(ok)
    check("b. embed: kg-ready reaches the parent with the counts; kg-focus draws only real notes and links in gold, the rest reported",
          len(hashed) == 1 and hashed[0]["found"] == ["strategies/atlas"] and ready and ready["notes"] > 1000 and ready["links"] > 5000 and real and gold.get("gold") == len(lit) and gold.get("goldEdges") == got["edges"], [ready, got, gold])
    p.evaluate("() => document.querySelector('#f').contentWindow.postMessage({ type: 'kg-focus', ids: [] }, location.origin)")
    p.wait_for_timeout(500)
    check("b. embed: ids [] clears the gold; 0 console errors in the frame and the page", p.frames[1].evaluate("KGRAPH.counts().gold") == 0 and not errs and not off, errs[:3] + off[:3])
    ctx.close()


def width_checks(br, origin, d):
    for w in (375, 390, 402, 430, 1200):
        h = 800 if w > 1000 else 852
        ctx, p, errs, _s, off = AK.page(br, origin, w=w, h=h)
        open_page(p, origin, "?gq=1")
        lay = p.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); return e ? e.getBoundingClientRect() : null; };
            const st = r('#kgStage'), ch = r('.ku-tools'), pl = r('#kgPlay'), tb = r('nav.tabbar');
            return { chips: ch && st ? ch.bottom <= st.top + 1 : null, play: pl && tb ? pl.bottom <= tb.top + 1 : null }; }""")
        nb, over = p.evaluate(LAP)
        bad = AK.taps(p) if w < 1000 else []
        check(f"b. {w} px: no sideways scroll, the tools above the graph, the playback above the tab bar, names apart ({nb}), taps >= 44",
              AK.no_sideways(p) and lay["chips"] and lay["play"] and over == 0 and nb >= 20 and not bad, [lay, nb, over, bad])
        if w < 1000:
            ch = p.evaluate("(() => { const c = document.querySelector('#kgChips'); return [c.scrollWidth > c.clientWidth + 1, c.classList.contains('more')]; })()")
            check(f"b. {w} px: the filter chips either fit or scroll with a fade at the edge (never clipped silently)", ch[0] == ch[1], ch)
        p.evaluate("KGRAPH.select('strategies/atlas')")
        wait_still(p, 900)
        if w > 1000:
            ib = p.locator("#kgInsp").bounding_box()
            check("b. 1200 px: the inspector is a side panel (right, ~392 px), the legend and the stats bar show the real counts",
                  ib and ib["x"] > w - 420 and 360 <= ib["width"] <= 420 and vis(p, "#kgLegendBox") and f"{len(d['n']):,}" in p.inner_text("#kgStats"), [ib, p.inner_text("#kgStats")[:120]])
        else:
            bad = AK.taps(p)
            check(f"b. {w} px: the inspector sheet: no sideways scroll, taps >= 44", AK.no_sideways(p) and not bad, bad)
        check(f"b. {w} px: 0 console errors", not errs and not off, errs[:3] + off[:3])
        ctx.close()


def motion_checks(br, origin, d):
    n = d["n"]
    ctx, p, errs, _s, _o = AK.page(br, origin, w=393, h=852, reduced=True)
    open_page(p, origin, "?gq=1")
    p.evaluate("KGRAPH.resetFrames()")
    p.wait_for_timeout(1200)
    idle = len(p.evaluate("KGRAPH.frames()"))
    v = p.evaluate("KGRAPH.view()")
    moved = p.evaluate("KGRAPH.select('strategies/atlas'), KGRAPH.view()")
    check("b. Reduce Motion: the setting follows it (reduced), no idle frame loop, the flight to a note cuts (instant)",
          v["motion"] == "reduced" and idle <= 2 and moved["s"] != v["s"], [v["motion"], idle, v["s"], moved["s"]])
    check("b. Reduce Motion: 0 console errors", not errs, errs[:3])
    ctx.close()
    ctx, p, errs, _s, _o = AK.page(br, origin, w=393, h=852, storage={"dp.motion": "static"})
    open_page(p, origin, "?gq=1")
    p.click("#kgPlayBtn")
    p.wait_for_timeout(600)
    st = p.evaluate("KGRAPH.state()")
    check("b. static motion: no playback animation (a note says so), no CSS animation running",
          p.evaluate("KGRAPH.view().motion") == "static" and not st["playing"] and p.evaluate("document.getAnimations().filter((a) => a.playState === 'running').length") == 0,
          [st["playing"], p.evaluate("document.getAnimations().length")])
    ctx.close()
    ctx, p, errs, _s, _o = AK.page(br, origin, w=393, h=852)
    open_page(p, origin, "?gq=1")
    p.click("#kgPlayBtn")
    p.wait_for_timeout(500)
    was = p.evaluate("KGRAPH.state().playing")
    p.evaluate("Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange'))")
    p.evaluate("KGRAPH.resetFrames()")
    p.wait_for_timeout(800)
    check("b. hidden page: playback pauses and no frame is drawn", was and not p.evaluate("KGRAPH.state().playing") and len(p.evaluate("KGRAPH.frames()")) == 0,
          [was, p.evaluate("KGRAPH.state().playing"), len(p.evaluate("KGRAPH.frames()"))])
    ctx.close()
    # Canvas 2D fallback + deep links
    best = max(range(len(n)), key=lambda i: n[i][3])
    ctx, p, errs, _s, _o = AK.page(br, origin, w=393, h=852)
    open_page(p, origin, "?gl=0&n=" + urllib.parse.quote(n[best][0]))
    pr = p.evaluate("KGRAPH.probe()")
    check("b. ?gl=0: the Canvas 2D fallback draws the graph; ?n=<note> opens on that note",
          p.evaluate("KGRAPH.mode") == "2d" and pr["lit"] >= 5 and p.evaluate("KGRAPH.selected()") == n[best][0], [p.evaluate("KGRAPH.mode"), pr])
    check("b. 2D fallback: 0 console errors", not errs, errs[:3])
    open_page(p, origin, "?gq=1&id=strategies/atlas")
    a = p.evaluate("KGRAPH.selectedNid()")
    open_page(p, origin, "?gq=1&q=ATLAS")
    check("b. ?id=<nid> opens on that note; ?q=<words> pre-fills the search with its matches",
          a == "strategies/atlas" and p.input_value("#kgQ") == "ATLAS" and p.locator("#kgResults li[role=option]").count() > 0, a)
    ctx.close()


PARENT = "<!doctype html><title>parent</title>"


def browser_checks(d):
    srv, origin = AK.serve({"/kg_parent_test.html": PARENT})
    try:
        with AK.browser() as br:
            phone_checks(br, origin, d)
            embed_checks(br, origin, d)
            width_checks(br, origin, d)
            motion_checks(br, origin, d)
    finally:
        srv.shutdown()


if __name__ == "__main__":
    data = data_checks()
    browser_checks(data)
    AK.finish()
