"""The Data Port home + Source Health (day-dp-a 2026-12-14, docs/DATAPORT.md; owner's reference 07 + ideas from 04):
renaissance/data.html + data.js / data.css, dp/sources.html + sources.js / sources.css, dp/sourcecore.js (pure), dp/dpshell.js +
dp/envs.js (the frozen shell API), tools/data_brain_build.py -> renaissance/databrain.json.

    python -X utf8 -m tests.test_dp_home              static + node + browser (browser part ~1-2 min; run it under the browser lock)
    python -X utf8 -m tests.test_dp_home --no-browser

a. data: data_brain_build --check in step; the count strip (notes, links, trades, research, decisions, strategies) = kgraph.json, a
   missing count is null (never 0); every source states observed / processed / its schedule (tools/freshness.py limits); every card's
   page and its source files exist on disk; privacy 0.
b. static: the home links dp.css / data.css / data.js with ?v=, preloads its modules, search submits to dp/oracle.html?q=, Ask ORACLE,
   Source Health, Learning Journal, the graph; the global 6-tab bar with Data current; no outside host, no markup from data
   (no innerHTML in data.js / sources.js / sourcecore.js); the shell API (dpshell + envs exports) still has every frozen name;
   no hidden bot named anywhere in these files; every Renaissance page with a tab bar (and _tabbar.html) has the same 6 tabs, Data right
   after JARVIS, Data current only on data.html; base.css lays out 6.
c. node: sourcecore.js: times, weekday ages over a weekend, states (fault / stale / current / on change / no date), the health line,
   rows from databrain.json, the Learning Journal digest (missing = null).
d. browser at 393 x 852 (and 375 / 390 / 402 / 430 / 1200): 0 console errors, no sideways scroll, taps >= 44 px, nothing under the tab
   bar, the real numbers shown (strip = databrain, preview = kgraph and it draws, a row per source in databrain order with its page),
   the 4 groups x 3 workspaces linking dp/<id>.html (Knowledge Universe -> graph.html), "No learning report yet" when journal.json is
   missing and its line when it is there, search -> dp/oracle.html?q=, the motion setting (static = nothing animates);
   the 6 tabs at 375 / 390 / 430 (and home.html at 390): each >= 44 px wide, its label inside (not clipped); a tap on the preview really
   opens graph.html and the graph loads with kgraph.json's notes / links;
   dp/sources.html: a card per source, the freshness chart, the vault row, 0 errors, taps, no sideways scroll.
"""
from __future__ import annotations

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
DP = os.path.join(REN, "dp")
check = AK.check
MINE = ["data.html", "data.js", "data.css", "databrain.json", "dp/dp.css", "dp/dpshell.js", "dp/envs.js", "dp/sourcecore.js",
        "dp/sources.html", "dp/sources.js", "dp/sources.css"]


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as fh:
        return fh.read()


# ------------------------------------------------------------------------------------------------ a. data
def data_checks():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "data_brain_build.py"), "--check"], capture_output=True, text=True, timeout=120)
    check("a. data_brain_build.py --check: databrain.json in step with the site's files", r.returncode == 0 and "in step" in r.stdout, r.stdout + r.stderr)
    db = json.loads(read("databrain.json"))
    kg = json.loads(read("kgraph.json"))
    grp = {g[0]: g[2] for g in kg["g"]}
    want = {"notes": len(kg["n"]), "links": len(kg["e"]) // 2, "trade": grp.get("trade"), "research": grp.get("research"),
            "decide": grp.get("decide"), "strategy": grp.get("strategy")}
    got = {c["id"]: c["n"] for c in db.get("counts", [])}
    check("a. the count strip = kgraph.json (notes, links, trades, research, decisions, strategies)", got == want, [got, want])
    check("a. every count is a whole number or null (missing), never a made-up 0, and names its file",
          all((c["n"] is None or (isinstance(c["n"], int) and c["n"] > 0)) and c["src"] and c["label"] for c in db["counts"]), db["counts"])
    cards = db["cards"]
    ok_time = lambda v: v == "" or re.fullmatch(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}Z)?", v)  # noqa: E731
    check("a. every source states observed / processed (date, UTC time or empty) and its schedule (max hours or none)",
          all(ok_time(c.get("observed", "x")) and ok_time(c.get("processed", "x")) and "max_h" in c and "weekday" in c and c.get("sched") for c in cards)
          and all(c["max_h"] is None or c["max_h"] > 0 for c in cards), [(c["id"], c.get("observed"), c.get("processed"), c.get("max_h")) for c in cards])
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from tools import freshness as FR
    t = FR.table()
    check("a. a source's limit is the site's own freshness limit for its file (tools/freshness.py)",
          all(c["max_h"] is None or any(f in t and round(t[f]["max_h"], 1) == c["max_h"] for f in c["src"]) or c["id"] == "hubs" for c in cards),
          [(c["id"], c["max_h"]) for c in cards])
    def target(href):
        path = os.path.normpath(os.path.join(REN, href.split("?")[0].split("#")[0]))
        return os.path.join(path, "index.html") if href.endswith("/") else path
    missing = [(c["id"], c["href"]) for c in cards if not os.path.isfile(target(c["href"]))] \
        + [(c["id"], f) for c in cards for f in c.get("src", []) if not os.path.isfile(os.path.join(AK.WEB, f))]
    check("a. every source card's page (its link) and its source files exist on disk",
          cards and all(c.get("href") and c.get("src") for c in cards) and not missing, missing)
    check("a. databrain.json carries v / asof / src", db.get("v") == 1 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", db.get("asof", "")) and "renaissance/kgraph.json" in db.get("src", []))
    tmp = tempfile.mkdtemp(prefix="dphome-privacy-")
    try:
        for f in MINE:
            dst = os.path.join(tmp, f)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(os.path.join(REN, f), dst)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "site_privacy.py"), "--scan", tmp], capture_output=True, text=True, timeout=120)
        check("a. site_privacy --scan of the home, Source Health, the shell and databrain.json: 0 findings", r.returncode == 0 and "0 findings" in r.stdout, r.stdout[-600:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return db, kg


# ------------------------------------------------------------------------------------------------ b. static
def static_checks():
    html, js, css = read("data.html"), read("data.js"), read("data.css")
    src_h, src_js, core = read("dp/sources.html"), read("dp/sources.js"), read("dp/sourcecore.js")
    check("b. data.html: dp.css / data.css / data.js (module) with ?v=, its modules preloaded, the home-screen meta",
          re.search(r'href="dp/dp\.css\?v=\d+"', html) and re.search(r'href="data\.css\?v=\d+"', html) and re.search(r'<script type="module" src="data\.js\?v=\d+"', html)
          and all(f'href="dp/{m}.js?v=' in html for m in ("dpshell", "envs", "sourcecore")) and "apple-mobile-web-app-capable" in html and "viewport-fit=cover" in html)
    check("b. data.html: search form -> dp/oracle.html (q), Ask ORACLE, Source Health, Knowledge Base / preview -> graph.html, Latest Discoveries -> journal",
          re.search(r'<form class="dh-search" action="dp/oracle\.html" method="get"', html) and 'name="q"' in html and 'class="dh-oracle" href="dp/oracle.html"' in html
          and 'href="dp/sources.html"' in html and 'id="dtHero" href="graph.html"' in html and 'id="dhDisc" href="dp/journal.html"' in html)
    nav = html[html.index('<nav class="tabbar"'):html.index("</nav>")]
    check("b. data.html: the global 6-tab bar, Data current, the old Data tab's links kept (HQ, Ask JARVIS)",
          re.findall(r'<li><a href="([^"]+)"', nav) == ["home.html", "trading.html", "planner.html", "agency.html", "more.html", "data.html"]
          and '<a href="data.html" aria-current="page">' in nav and 'href="home.html" aria-label="Back to Olympus HQ"' in html and 'href="more.html"' in html)
    files = html + js + css + src_h + src_js + core + read("dp/sources.css")
    check("b. no outside host, no markup from data (no innerHTML in data.js / sources.js / sourcecore.js)",
          not re.search(r"https?://", re.sub(r"http://www\.w3\.org/2000/svg", "", files))
          and not any(x in t for t in (js, src_js, core) for x in ("innerHTML", "insertAdjacentHTML", "document.write"))
          and not any(re.search(r"outerHTML\s*=[^=]", t) for t in (js, src_js, core)))
    check("b. dp/sources.html: dp.css / sources.css / sources.js with ?v=, noindex, the shell (mountShell)",
          'href="dp.css?v=' in src_h and 'href="sources.css?v=' in src_h and re.search(r'<script type="module" src="sources\.js\?v=\d+"', src_h)
          and 'name="robots" content="noindex"' in src_h and "mountShell({ id: 'sources'" in src_js)
    shell, envs = read("dp/dpshell.js"), read("dp/envs.js")
    frozen = ["mountShell", "load", "esc", "fmt", "usd", "ago", "icon", "h", "motion", "whileVisible", "sourceLine", "mountTabbar", "motionControl"]
    check("b. the frozen shell API: every dpshell export and the envs re-exports are still there (add only)",
          all(re.search(r"export (?:async )?(?:function|const) " + n + r"\b", shell) for n in frozen)
          and re.search(r"export \{ ENVS, GROUPS, ALWAYS, ICONS, (?:[A-Z_, ]+, )?byId \}", shell)
          and all(re.search(r"export const " + n + r"\b", envs) for n in ("ICONS", "ENVS", "GROUPS", "ALWAYS", "byId")))
    tabs, bars, badbars = ["home.html", "trading.html", "planner.html", "agency.html", "more.html", "data.html"], [], []
    for f in sorted(os.listdir(REN)):
        if not f.endswith(".html"):
            continue
        t = read(f)
        if '<nav class="tabbar"' not in t:
            continue
        i = t.index('<nav class="tabbar"')
        nav = t[i:t.index("</nav>", i)]
        bars.append(f)
        hrefs, labels = re.findall(r'<li><a href="([^"]+)"', nav), re.findall(r"<span>([^<]+)</span>", nav)
        if hrefs != tabs or labels != ["Home", "Trading", "Planner", "Agency", "JARVIS", "Data"] \
                or (f == "data.html") != ('<a href="data.html" aria-current="page">' in nav):
            badbars.append([f, hrefs, labels])
    check(f"b. every Renaissance tab bar ({len(bars)} files with _tabbar.html) = the same 6 tabs, Data right after JARVIS (current only on data.html); "
          "base.css lays out 6", "_tabbar.html" in bars and "data.html" in bars and "home.html" in bars and len(bars) >= 10 and not badbars
          and "grid-template-columns: repeat(6, minmax(0, 1fr))" in read("base.css"), badbars or bars)
    try:
        from engine import hidden_bots as HB
        hide = HB.hidden() or ("blitz",)
        bad = [f for f in MINE if HB.mentions(read(f), hide)]
    except Exception as e:  # noqa: BLE001
        bad = [f"hidden_bots: {e}"]
    check("b. no hidden bot named in any of these files", not bad, bad)


# ------------------------------------------------------------------------------------------------ c. node (sourcecore.js)
HARNESS = r"""
const m = await import(process.argv[2]);
const fs = await import('fs');
const db = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = {};
out.day = m.parseTime('2026-12-11');
out.utc = m.parseTime('2026-12-12T02:03Z');
out.et = m.parseTime('2026-12-11 21:03 ET');
out.off = m.parseTime('2026-12-13T21:43:37-05:00');
out.bad = m.parseTime('soon');
// Friday 21:00 New York -> Monday 09:00 New York: 3 + 9 weekday hours (the weekend does not age a nightly job)
out.wk = m.ageHours(Date.parse('2026-12-12T02:00Z'), Date.parse('2026-12-14T14:00Z'), true);
out.cal = m.ageHours(Date.parse('2026-12-12T02:00Z'), Date.parse('2026-12-14T14:00Z'), false);
const now = Date.parse('2026-12-14T16:00:00Z');
const mk = (o) => m.judge(m.rows({ cards: [{ id: 'x', title: 'X', big: [1, 'u'], href: '../x/', src: ['x.json'], ...o }] }, '')[0], now);
out.st = {
  fault: mk({ state: 'bad', processed: '2026-12-14T01:00Z', max_h: 36, weekday: true }).state,
  stale: mk({ processed: '2026-11-10T15:15Z', max_h: 36, weekday: true }).state,
  current: mk({ processed: '2026-12-14T02:43Z', max_h: 36, weekday: true }).state,
  unscheduled: mk({ processed: '2026-11-20', max_h: null }).state,
  undated: mk({}).state,
};
const rs = m.rows(db, '../').map((r) => m.judge(r, now));
out.n = rs.length; out.ids = rs.map((r) => r.id); out.hrefs = rs.map((r) => r.href);
out.sum = m.summary(rs); out.line = m.healthLine(out.sum);
out.zero = m.healthLine(m.summary([]));
out.clean = m.healthLine({ n: 3, current: 3, stale: 0, fault: 0 });
out.j0 = m.journalDigest(null); out.j1 = m.journalDigest({});
out.j2 = m.journalDigest({ asof: '2026-12-14', entries: [{ date: '2026-12-14', kind: 'new link', title: 'A' }, { date: '2026-12-13', kind: 'research', title: 'B' }] });
out.j3 = m.journalDigest({ line: '4 new connections', asof: '2026-12-14' });
out.words = [m.ageWords(null), m.ageWords(0.5), m.ageWords(14), m.ageWords(240), m.ageWords(2000)];
console.log(JSON.stringify(out));
"""


def node_checks(db):
    exe = shutil.which("node")
    if not exe:
        check("c. node is installed (the sourcecore checks need it)", False)
        return
    tmp = tempfile.mkdtemp(prefix="dphome-node-")
    try:
        core = os.path.join(tmp, "sourcecore.mjs")
        shutil.copy(os.path.join(DP, "sourcecore.js"), core)
        h = os.path.join(tmp, "harness.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, core, os.path.join(REN, "databrain.json")], capture_output=True, text=True, timeout=60)
        if r.returncode:
            check("c. sourcecore harness runs", False, r.stderr[-800:])
            return
        o = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    import datetime as dt
    U = lambda s: int(dt.datetime.fromisoformat(s).timestamp() * 1000)  # noqa: E731
    check("c. parseTime: a date = the end of that New York day; UTC, ET and offset times exact; junk = null",
          o["day"] == U("2026-12-12T04:59:00+00:00") and o["utc"] == U("2026-12-12T02:03:00+00:00") and o["et"] == U("2026-12-12T02:03:00+00:00")
          and o["off"] == U("2026-12-14T02:43:37+00:00") and o["bad"] is None, o)
    check("c. ageHours: Friday night to Monday morning = 12 weekday hours (60 calendar)", abs(o["wk"] - 12) < 0.01 and abs(o["cal"] - 60) < 0.01, [o["wk"], o["cal"]])
    check("c. judge: fault / stale / current / on change / no date", o["st"] == {"fault": "fault", "stale": "stale", "current": "current", "unscheduled": "unscheduled", "undated": "undated"}, o["st"])
    cards = db["cards"]
    check("c. rows(databrain): one per source, same order, links made relative to dp/", o["n"] == len(cards) and o["ids"] == [c["id"] for c in cards]
          and all(hr == ("../" + c["href"] if not c["href"].startswith("/") else c["href"]) for hr, c in zip(o["hrefs"], cards)), o["hrefs"])
    s = o["sum"]
    check("c. summary adds up; the health line never says 'live' and leaves zeros out", s["n"] == sum(s[k] for k in ("current", "stale", "fault", "unscheduled", "undated"))
          and o["line"].startswith(f"{len(cards)} sources") and "live" not in o["line"].lower() and o["zero"] == "No source list published"
          and o["clean"] == "3 sources · none overdue", [s, o["line"], o["clean"]])
    check("c. journalDigest: none / empty = null (the home says 'No learning report yet'); a list = the newest day's kinds; a line kept",
          o["j0"] is None and o["j1"] is None and o["j2"]["line"] == "1 new link on 2026-12-14" and [i["title"] for i in o["j2"]["items"]] == ["A", "B"]
          and o["j3"]["line"] == "4 new connections", [o["j2"], o["j3"]])
    check("c. ageWords", o["words"] == ["", "under 1 h", "14 h", "10 d", "12 w"], o["words"])


# ------------------------------------------------------------------------------------------------ d. browser
TABS = """() => [...document.querySelectorAll('nav.tabbar a')].map((a) => { const r = a.getBoundingClientRect(), s = a.querySelector('span'), q = s.getBoundingClientRect();
  return {t: s.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height), sw: s.scrollWidth, cw: s.clientWidth,
    fits: s.clientWidth > 0 && s.scrollWidth <= s.clientWidth && q.left >= r.left - 0.5 && q.right <= r.right + 0.5}; })"""
TAB_LABELS = ["Home", "Trading", "Planner", "Agency", "JARVIS", "Data"]
UNDER = """() => { const nav = document.querySelector('nav.tabbar'); if (!nav) return 'no tab bar';
  window.scrollTo(0, document.documentElement.scrollHeight); const top = nav.getBoundingClientRect().top; const bad = [];
  for (const e of document.querySelectorAll('main a[href], main button, main input, main p, main h2, main li')) {
    const r = e.getBoundingClientRect(); if (!r.height || r.bottom <= 0) continue; if (r.bottom > top + 0.5) bad.push((e.id || e.className || e.tagName) + ' ' + Math.round(r.bottom) + '>' + Math.round(top)); }
  window.scrollTo(0, 0); return bad; }"""


def browser_checks(db, kg):
    srv, origin = AK.serve()
    jr = {"v": 1, "asof": "2026-12-14", "line": "4 new connections · 2 research updates", "entries": []}
    try:
        with AK.browser() as br:
            for w, hgt in ((393, 852), (375, 812), (390, 844), (402, 874), (430, 932), (1200, 900)):
                ctx, p, errs, _seen, off = AK.page(br, origin, w=w, h=hgt)
                p.goto(f"{origin}/renaissance/data.html")
                p.wait_for_function("window.DATAPAGE && DATAPAGE.ready()", timeout=60000, polling=200)
                p.wait_for_timeout(300)
                if w == 393:
                    strip = p.evaluate("[...document.querySelectorAll('#dhStrip li b')].map((b) => b.textContent)")
                    want = [f"{c['n']:,}" if c["n"] is not None else "—" for c in db["counts"]]
                    check("d. 393: the count strip shows databrain.json's numbers (missing = —)", strip == want, [strip, want])
                    g = p.evaluate("DATAPAGE.graph()")
                    check("d. 393: the Knowledge Universe preview = kgraph.json and it draws (lit pixels)", g and g["notes"] == len(kg["n"]) and g["links"] == len(kg["e"]) // 2
                          and p.evaluate("DATAPAGE.heroLit()") > 0.05, [g, p.evaluate("DATAPAGE.heroLit()")])
                    hrefs = p.evaluate("[...document.querySelectorAll('.dt-card')].map((a) => a.getAttribute('href'))")
                    check("d. 393: a row per source, databrain order, each opening its own page", hrefs == [c["href"] for c in db["cards"]], hrefs)
                    grp = p.evaluate("[...document.querySelectorAll('.dh-grp')].map((s) => [s.dataset.g, [...s.querySelectorAll('a')].map((a) => a.getAttribute('href'))])")
                    check("d. 393: EXPLORE / ANALYZE / OPERATE / STRATEGIZE, 3 workspaces each, -> dp/<id>.html (Knowledge Universe -> graph.html)",
                          [x[0] for x in grp] == ["explore", "analyze", "operate", "strategize"] and all(len(x[1]) == 3 for x in grp)
                          and grp[0][1][0] == "graph.html" and all(re.fullmatch(r"dp/[a-z]+\.html", u) for x in grp for u in x[1][(1 if x[0] == "explore" else 0):]), grp)
                    check("d. 393: Latest Discoveries says so honestly when there is no learning report", p.text_content("#dhDiscT") == "No learning report yet", p.text_content("#dhDiscT"))
                    hl = p.text_content("#dhHealthT").replace("\xa0", " ")
                    s = p.evaluate("DATAPAGE.sources().summary")
                    check("d. 393: the Source Health card = the states computed now", hl.startswith(f"{len(db['cards'])} sources") and (f"{s['stale']} stale" in hl if s["stale"] else True), [hl, s])
                    check("d. 393: the Knowledge Base card shows the vault's real as-of", db["graph"]["asof"] in p.text_content("#dhKbT"), p.text_content("#dhKbT"))
                    ui = p.evaluate("""() => { const r = (s) => document.querySelector(s).getBoundingClientRect(), H = (s) => Math.round(r(s).height);
                        const rows = [...document.querySelectorAll('.dh-grp li')].map((e) => Math.round(e.getBoundingClientRect().height));
                        return {uni: r('#dtHero').top, strip: r('#dhStrip').top, grp: r('#dhGroups').top, grpEnd: r('#dhGroups').bottom, disc: r('#dhDisc').top,
                          src: r('#dtCards').top, tab: r('nav.tabbar').top, h: innerHeight, title: Math.abs(r('.dh-title h1').top - r('.dh-tag').top) < 14,
                          search: H('.dh-search'), strip_h: H('#dhStrip'), card: H('#dhHealth'), uni_h: H('#dtHero'), rows: [Math.min(...rows), Math.max(...rows)]}; }""")
                    check("d. 393: first screen (ref 07 density) = heading and tagline on one row, search, counts, the 2 cards, the preview, "
                          "all 4 groups and Latest Discoveries above the tab bar; the source list below it",
                          ui["strip"] < ui["uni"] < ui["grp"] < ui["disc"] < ui["src"] and ui["title"] and ui["grpEnd"] <= ui["tab"] and ui["disc"] < ui["tab"] - 24
                          and ui["src"] > ui["tab"], ui)
                    check("d. 393: the density scale (search 38, strip <= 48, cards <= 50, preview 200 - 236, group rows 30 - 34 visual)",
                          ui["search"] <= 40 and ui["strip_h"] <= 48 and ui["card"] <= 50 and 200 <= ui["uni_h"] <= 236 and ui["rows"][0] >= 30 and ui["rows"][1] <= 34, ui)
                    pf = p.evaluate("DATAPAGE.perf()")
                    check("d. 393: the preview is drawn once, fast (< 250 ms here)", 0 < pf.get("drawMs", 0) < 250, pf)
                check(f"d. {w}: no sideways scroll", AK.no_sideways(p), p.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
                bad = AK.taps(p)
                check(f"d. {w}: every tap >= 44 px", not bad, bad)
                under = p.evaluate(UNDER)
                check(f"d. {w}: nothing ends under the tab bar", under == [], under)
                if w in (375, 390, 430):
                    tb = p.evaluate(TABS)
                    check(f"d. {w}: the 6 tabs, each >= 44 px wide, every label fits (not clipped), Data the current one",
                          [t["t"] for t in tb] == TAB_LABELS and all(t["w"] >= 44 and t["h"] >= 44 and t["fits"] for t in tb)
                          and p.evaluate("document.querySelector('nav.tabbar a[aria-current=page]').getAttribute('href')") == "data.html", tb)
                check(f"d. {w}: 0 console errors, nothing fetched off the site", not errs and not off, errs[:3] + off[:3])
                if w == 390:
                    p.click("#dtHero")
                    p.wait_for_url("**/renaissance/graph.html", timeout=15000)
                    p.wait_for_function("window.KGRAPH && KGRAPH.ready()", timeout=120000, polling=200)
                    c = p.evaluate("KGRAPH.counts()")
                    check("d. 390: a tap on the preview opens graph.html and the full graph loads with kgraph.json's notes / links",
                          p.url.endswith("/renaissance/graph.html") and c["nodes"] == len(kg["n"]) and c["edges"] == len(kg["e"]) // 2, [p.url, c])
                if w == 393:
                    p.fill(".dh-q input", "liquidity sweep")
                    p.press(".dh-q input", "Enter")
                    p.wait_for_url("**/dp/oracle.html?q=*", timeout=15000)
                    check("d. search submits to dp/oracle.html?q=<words>", "dp/oracle.html?q=liquidity+sweep" in p.url, p.url)
                ctx.close()
            # the Home tab's bar: the same 6 tabs fit there too
            ctx, p, errs, _s, _o = AK.page(br, origin, w=390, h=844)
            p.goto(f"{origin}/renaissance/home.html")
            p.wait_for_selector("nav.tabbar a", timeout=30000)
            p.wait_for_timeout(800)
            tb = p.evaluate(TABS)
            check("d. home.html 390: the same 6 tabs, each >= 44 px wide, every label fits (not clipped)",
                  [t["t"] for t in tb] == TAB_LABELS and all(t["w"] >= 44 and t["h"] >= 44 and t["fits"] for t in tb), tb)
            ctx.close()
            # with a Learning Journal report published
            ctx, p, errs, _s, _o = AK.page(br, origin, w=393, h=852, mock={"/dp/data/journal.json": json.dumps(jr)})
            p.goto(f"{origin}/renaissance/data.html")
            p.wait_for_function("window.DATAPAGE && DATAPAGE.ready() && DATAPAGE.journal() !== undefined", timeout=60000, polling=200)
            p.wait_for_function("document.querySelector('#dhDiscT').textContent.indexOf('4 new') === 0", timeout=10000)
            check("d. Latest Discoveries shows the journal's own line and date", p.text_content("#dhDiscT") == "4 new connections · 2 research updates · 2026-12-14", p.text_content("#dhDiscT"))
            # motion: static = nothing animates (the setting is kept per phone)
            p.click(".dp-motion button[data-m='static']")
            check("d. motion setting: Static is saved and nothing animates", p.evaluate("document.documentElement.dataset.dpMotion") == "static"
                  and p.evaluate("localStorage.getItem('dp.motion')") == "static" and p.evaluate("document.getAnimations().length") == 0)
            p.reload()
            p.wait_for_function("window.DATAPAGE && DATAPAGE.ready()", timeout=60000, polling=200)
            check("d. motion static after a reload: no fade on the preview", p.evaluate("document.querySelector('#dtGraph').getAnimations().length") == 0
                  and p.evaluate("document.querySelector('.dp-motion button[aria-pressed=true]').dataset.m") == "static")
            check("d. 0 console errors with a journal report", not errs, errs[:3])
            ctx.close()
            # Source Health
            for w, hgt in ((393, 852), (375, 812), (430, 932), (1200, 900)):
                ctx, p, errs, _s, off = AK.page(br, origin, w=w, h=hgt)
                p.goto(f"{origin}/renaissance/dp/sources.html")
                p.wait_for_function("window.SRCPAGE && SRCPAGE.ready()", timeout=60000, polling=200)
                p.wait_for_timeout(300)
                if w == 393:
                    ids = p.evaluate("[...document.querySelectorAll('.src-card')].map((a) => a.dataset.id)")
                    check("d. sources 393: a card per source, databrain order (databrain wins even when dp/data/sources.json is published)",
                          p.evaluate("SRCPAGE.from()") == "databrain.json" and ids == [c["id"] for c in db["cards"]], ids)
                    hrefs = p.evaluate("[...document.querySelectorAll('a.src-card')].map((a) => a.getAttribute('href'))")
                    check("d. sources 393: each card opens its source's page (from dp/)", hrefs == ["../" + c["href"] for c in db["cards"]], hrefs)
                    lanes = p.evaluate("document.querySelectorAll('.src-lanes .src-rail').length")
                    check("d. sources 393: the freshness chart has a lane per source", lanes == len(db["cards"]), lanes)
                    check("d. sources 393: the vault row (notes, links, as-of) -> graph.html",
                          p.evaluate("SRCPAGE.vault()")["notes"] == len(kg["n"]) and p.locator(".src-vault a[href='../graph.html']").count() == 1)
                    check("d. sources 393: the global tab bar, Data current", p.evaluate("document.querySelector('.tabbar a[aria-current=page]') && document.querySelector('.tabbar a[aria-current=page]').getAttribute('href')") == "../data.html")
                check(f"d. sources {w}: no sideways scroll", AK.no_sideways(p), p.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
                bad = AK.taps(p)
                check(f"d. sources {w}: every tap >= 44 px", not bad, bad)
                under = p.evaluate(UNDER)
                check(f"d. sources {w}: nothing ends under the tab bar", under == [], under)
                check(f"d. sources {w}: 0 console errors, nothing off the site", not errs and not off, errs[:3] + off[:3])
                ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    dbrain, kgraph = data_checks()
    static_checks()
    node_checks(dbrain)
    if "--no-browser" not in sys.argv:
        browser_checks(dbrain, kgraph)
    AK.finish()
