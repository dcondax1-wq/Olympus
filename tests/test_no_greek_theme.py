"""No Greek theme, no purple backgrounds (owner 2026-12-15).

The owner: "some spots on our dashboards ... goes into like our old stuff with the purple background, our old like Greek themed stuff.
I want all that Greek themed removed ... the planner should have a planner theme, what we currently have. NQ should have an NQ theme".
The look is Renaissance (tools/web_public/renaissance/: base.css + each area's own theme); the AGORA / OLYMPUS NIGHT shell is retired.

Static, no browser, a few seconds. From renaissance/index.html and renaissance/home.html it follows the links (in the page and in the
page's own scripts) two levels deep among the owner's pages and fails on:
  - a serif display stack (Iowan / Palatino / Cinzel / Georgia / Cormorant / Trajan) in the page or a stylesheet it loads
  - an old purple (violet hue 250-300 deg, saturation >= .18) as a background, border or outline, or in a bg/line/card token
  - a Greek ornament (meander / laurel / marble / column class, the temple / amphora emoji)
  - a Greek app name (olympus/gate-catalog.js) as the page's visible title (<title> or the first <h1>)
It prints every page and why. Skipped: other sites (public client pages: agency f/, sites/, demos/, intake/, launch/, the client audits),
and pages that olympus/gate-nav.js sends back Home (folders outside its KEEP list: the owner never sees them).
It also checks that the theme engine's area map (olympus/themes.js AREA_OF) matches the catalog groups.

    python -m tests.test_no_greek_theme          # prints the pages it read and every failure
"""
import colorsys
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "web_public")
STARTS = ("renaissance/index.html", "renaissance/home.html")
DEPTH = 2
# other sites, not owner pages: the websites the agency sells and its public forms
PUBLIC = re.compile(r"^agency/(f|sites|demos|intake|launch)/|^agency/audit/[\w-]+-com\.html$|^demo/")
SERIF = re.compile(r"\b(Iowan|Palatino|Cinzel|Georgia|Cormorant|Trajan)\b", re.I)
ORNAMENT_CLASS = re.compile(r"""class\s*=\s*["'][^"']*\b(ag-meander|meander|greek-key|laurel|marble|ag-column|temple-col)\b""")
ORNAMENT_GLYPH = re.compile("[\U0001F3DB\U0001F3FA⚱]")   # classical building, amphora, funeral urn
# ALLOWLIST (each with its reason). Keys: (page or file, what) -> why
ALLOW = {
    # the planner's CURRENT theme (renaissance/plan.css, Weekly Command): Fraunces for the one vision quote, owner-approved look
    ("renaissance/plan.css", "serif"): "planner vision quote font (current Weekly Command theme)",
}
# NEON PURPLE (owner 2026-12-17, from the colorway picker: "I like neon purple as the main one"): the Home family keeps a BLACK page
# and black cards, with purple only as lines, glow and the lilac accent. These files may carry purple, except in a page / card
# surface token (SURFACE_TOKEN): the backgrounds stay black (white in light mode). tools/neon_skin.py writes them.
for _f in ("obsidian.css", "ob2.css", "home8.css", "pulse.css", "data.css", "money-hud.css", "night.html"):   # night.html: the JARVIS tab's Night report
    ALLOW[("renaissance/" + _f, "purple")] = "Neon purple lines / glow / accent on black (owner's 2026-12-17 pick)"
ALLOW[("renaissance/jarvis-reactor.css", "purple")] = "JARVIS, the reactor look (owner 2026-12-29: 'build jarvis ... what we used to have it look like'; his old JARVIS was violet, 'keep the color for sure'): page pure black, violet only as lines, glow, the core and small dark panes; the only JARVIS look since 12-30"
for _f in ("jarvis/rich/rich.css", "renaissance/jarvis-rich.css"):   # new 2027-01-01 (docs/os/brief/JARVIS_0101P.md, SCREEN): the answer inside the October 7 screen, so the same violet on the same black page
    ALLOW[(_f, "purple")] = "the answer on JARVIS's October 7 screen: page pure black, violet as lines, glow and small tints, near-black panes; same owner pick as jarvis-october.css"
for _f in ("jarvis-october.css", "jarvis-october-phone.css"):
    ALLOW[("renaissance/" + _f, "purple")] = "JARVIS's screen of October 7, 2026 (owner 2027-01-01, on the picture of that evening: 'I want this exact look for Jarvis', then 'Switch my phone too'): page pure black, violet as lines, glow and tints"
ALLOW[("renaissance/jarvis-home.css", "purple")] = "the JARVIS page's own layout, in the reactor's violet since 12-30 (the ice-blue room is gone): page pure black, violet as lines, glow and small tints"
ALLOW[("renaissance/jarvis-talk.js", "purple")] = "the live talk on the JARVIS page (12-30), in the same violet as jarvis-home.css: page pure black, violet as lines, buttons and small dark cards"
ALLOW[("renaissance/home5.css", "purple")] = "RETIRED 12-19 (nothing loads it; kept until the file goes): the 5-card Home (owner 2026-12-17 night: 'a home page with like 5 cards'): Neon purple lines / accent only; cards black / white"
ALLOW[("renaissance/portfolio.css", "purple")] = "the Portfolio page (owner 2026-12-21): neon purple lines / glow / accent on black cards (white in light mode)"
ALLOW[("renaissance/pfcard.css", "purple")] = "Home's Portfolio card (owner 2026-12-21): the wallet's card design in the Home / money neon purple"
ALLOW[("renaissance/money-wide.css", "purple")] = "Money on a big screen: the coin's violet glow on a black hero, lines and hover edge (same 2026-12-17 pick as money-hud.css); page black, cards near black / white"
SURFACE_TOKEN = re.compile(r"--(bg|page|surface|card|s1|pz-card)", re.I)
# words that are Greek but are a brand or a bot name, not an old app title
ALLOW_TITLES = {
    "Olympus",   # the site's brand word (the home screen icon name), kept
    "Olympus HQ",   # the home page's name on the phone (brand word), not the old 3D city app's title
    "ATLAS",     # the live 25K bot's name, not the old "Atlas" app
}
# page-specific titles that only look Greek: renaissance/agency.html shows the website agency's own working name (data-agency-name)
ALLOW_PAGE_TITLES = {("renaissance/agency.html", "Mercury")}
# 3D world content the lead keeps (cities/, datacity/, the Jarvis 3D scenes): their scene colours are not page chrome
WORLD_JS = re.compile(r"^(cities|datacity)/.*\.js$|^jarvis/(?!.*\.css$).*\.js$|^fx\.js$|three")

BG_DECL = re.compile(r"(background(?:-color|-image)?|border(?:-[a-z-]+)?|outline(?:-color)?)\s*:\s*([^;}\"'`]{1,400})", re.I)
TOKEN_DECL = re.compile(r"(--[\w-]*(?:bg|night|line|border|card|glass|panel|surface|page|base|edge)[\w-]*)\s*:\s*([^;}\"'`]{1,300})", re.I)
HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RGB = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")


def violet(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return 250 <= h * 360 <= 300 and s >= 0.18 and 0.04 < l < 0.97


def violets(text):
    out = []
    for m in HEX.finditer(text):
        x = m.group(1)
        if len(x) == 3:
            x = "".join(c * 2 for c in x)
        if violet(int(x[0:2], 16), int(x[2:4], 16), int(x[4:6], 16)):
            out.append("#" + m.group(1))
    for m in RGB.finditer(text):
        if violet(*(int(v) for v in m.groups())):
            out.append("rgb(%s)" % ",".join(m.groups()))
    return out


def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def norm(base, href):
    """a link as a path under tools/web_public, or None for another site / an anchor / a script url"""
    href = href.strip().split("#")[0].split("?")[0]
    if not href or re.match(r"^[a-z]+:", href, re.I) or href.startswith("//") or "${" in href or "+" in href:
        return None
    if href.startswith("/"):
        return None
    p = os.path.normpath(os.path.join(os.path.dirname(base), href)).replace("\\", "/")
    if p.startswith(".."):
        return None
    if href.endswith("/") or os.path.isdir(os.path.join(ROOT, p)):
        p = os.path.normpath(os.path.join(p, "index.html")).replace("\\", "/")
    return p


def keep_re():
    m = re.search(r"var KEEP = /\^\(([^)]*)\)\$/", read("olympus/gate-nav.js") or "")
    return re.compile(r"^(%s)$" % m.group(1)) if m else re.compile(r".")


def assets(page, html):
    """(stylesheets, scripts) the page loads from this site, with @imports"""
    css, js = [], []
    for m in re.finditer(r"<link\b[^>]*>", html, re.I):
        t = m.group(0)
        if re.search(r"rel\s*=\s*[\"']?stylesheet", t, re.I):
            h = re.search(r"href\s*=\s*[\"']([^\"']+)", t)
            p = h and norm(page, h.group(1))
            if p and p.endswith(".css"):
                css.append(p)
    for m in re.finditer(r"<script\b[^>]*\bsrc\s*=\s*[\"']([^\"']+)", html, re.I):
        p = norm(page, m.group(1))
        if p and p.endswith(".js"):
            js.append(p)
    seen, i = set(css), 0
    while i < len(css):
        for m in re.finditer(r"@import\s+(?:url\()?[\"']?([^\"')\s;]+)", read(css[i]) or ""):
            p = norm(css[i], m.group(1))
            if p and p not in seen:
                seen.add(p)
                css.append(p)
        i += 1
    return css, js


def links(page, html, js):
    out = []
    for m in re.finditer(r"\bhref\s*=\s*[\"']([^\"']+)", html, re.I):
        out.append(norm(page, m.group(1)))
    texts = [(page, html)] + [(s, read(s) or "") for s in js if not WORLD_JS.search(s)]
    for src, t in texts:
        for m in re.finditer(r"[\"'`]((?:\.\./|\./)[\w./-]*?(?:\.html|/))(?:[?#][^\"'`]*)?[\"'`]", t):
            out.append(norm(page if src == page else src, m.group(1)))
    return [p for p in out if p and p.endswith(".html")]


def strip_comments(text, kind):
    if kind == "css":
        return re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    if kind == "html":
        return re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def greek_names():
    node = shutil.which("node")
    if not node:
        return {}
    code = "const C=require(%s);process.stdout.write(JSON.stringify(C.apps.map(a=>[a.id,a.name,a.label])))" % json.dumps(
        os.path.join(ROOT, "olympus", "gate-catalog.js"))
    try:
        rows = json.loads(subprocess.run([node, "-e", code], capture_output=True, text=True, timeout=60).stdout or "[]")
    except (subprocess.SubprocessError, ValueError):
        return {}
    # the Greek names are the ones olympus/gate-nav.js swaps for the plain label (its GREEK list); "Agency", "Ledger", "Kalshi" are plain words
    m = re.search(r"var GREEK = /\^\((.*)\)\$/;", read("olympus/gate-nav.js") or "")
    greek = re.compile(r"^(%s)$" % m.group(1)) if m else re.compile(r"$^")
    return {name: label for _id, name, label in rows if name and name != label and greek.match(name)}


def check_file(rel, text, kind, why, checked):
    if rel in checked:
        why.extend(checked[rel])
        return
    bad = []
    body = strip_comments(text, kind)
    if kind != "js" and SERIF.search(body) and (rel, "serif") not in ALLOW:
        bad.append("%s: serif display font (%s)" % (rel, SERIF.search(body).group(1)))
    if not WORLD_JS.search(rel):
        purple_ok = (rel, "purple") in ALLOW          # Neon purple: lines and accents may be purple, page / card surfaces may not
        for m in BG_DECL.finditer(body):
            v = [] if purple_ok else violets(m.group(2))
            if v:
                bad.append("%s: purple %s %s" % (rel, m.group(1).lower(), v[0]))
                break
        for m in TOKEN_DECL.finditer(body):
            v = violets(m.group(2)) if not purple_ok or SURFACE_TOKEN.fullmatch(m.group(1)) else []
            if v:
                bad.append("%s: purple token %s %s" % (rel, m.group(1), v[0]))
                break
    if kind != "js" and ORNAMENT_CLASS.search(body):
        bad.append("%s: Greek ornament class .%s" % (rel, ORNAMENT_CLASS.search(body).group(1)))
    if kind != "js" and ORNAMENT_GLYPH.search(body):
        bad.append("%s: Greek ornament glyph" % rel)
    checked[rel] = bad
    why.extend(bad)


def title_of(html):
    t = re.search(r"<title>([^<]*)</title>", html, re.I)
    h = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, re.I | re.S)
    out = []
    if t:
        out.append(("title", re.sub(r"\s+", " ", t.group(1)).strip()))
    if h:
        out.append(("h1", re.sub(r"<[^>]+>", "", re.sub(r"\s+", " ", h.group(1))).strip()))
    return out


def crawl():
    keep, names = keep_re(), greek_names()
    pages, skipped, frontier = {}, {}, [(p, 0) for p in STARTS]
    while frontier:
        page, depth = frontier.pop(0)
        if page in pages or page in skipped:
            continue
        if PUBLIC.search(page):
            skipped[page] = "public client page"
            continue
        html = read(page)
        if html is None:
            skipped[page] = "missing"
            continue
        top = page.split("/")[0]
        # gate-nav.js (loaded by the page, or by olympus/a11y.js / agora-ui.js unless data-ag-nonav) sends a folder outside KEEP Home
        navved = "gate-nav.js" in html or (("olympus/a11y.js" in html or "agora-ui.js" in html) and "data-ag-nonav" not in html)
        if "/" in page and not keep.match(top) and navved:
            skipped[page] = "gate-nav sends it Home"
            continue
        if page == "index.html" and re.search(r"location\.replace\([^)]*renaissance/home\.html", html):
            skipped[page] = "the old opener: it opens renaissance/home.html"
            continue
        css, js = assets(page, html)
        pages[page] = (html, css, js)
        if depth < DEPTH:
            frontier.extend((p, depth + 1) for p in links(page, html, js))
    return pages, skipped, names


def lane(page):
    top = page.split("/")[0]
    if top in ("nq", "aegis", "journal", "oracle"):
        return "trading pages (nq/aegis/journal/oracle)"
    if top in ("business", "ledger", "planner", "settings", "world", "aether", "kalshi", "agency"):
        return "business/plan/settings pages"
    if top == "renaissance":
        return "renaissance"
    return "shell + other apps"


def failures():
    pages, skipped, names = crawl()
    checked, out = {}, {}
    for page, (html, css, js) in sorted(pages.items()):
        why = []
        check_file(page, html, "html", why, checked)
        for c in css:
            t = read(c)
            if t is not None:
                check_file(c, t, "css", why, checked)
        for s in js:
            t = read(s)
            if t is not None and not WORLD_JS.search(s):
                check_file(s, t, "js", why, checked)
        for where, text in title_of(html):
            for name in names:
                if name in ALLOW_TITLES or (page, name) in ALLOW_PAGE_TITLES:
                    continue
                if re.fullmatch(r"(The )?%s( \W.*| [:|-] .*)?" % re.escape(name), text) and text not in ALLOW_TITLES:
                    why.append("%s: Greek app name as the %s (%r; plain label: %r)" % (page, where, text, names[name]))
        if why:
            out[page] = sorted(set(why))
    return pages, skipped, out


def area_map_ok():
    """olympus/themes.js AREA_OF equals the catalog groups (Trading + Markets -> trading, Money, Plan & Day / Me -> plan, Kalshi, Websites)"""
    node = shutil.which("node")
    if not node:
        return []
    code = ("const C=require(%s);process.stdout.write(JSON.stringify(C.apps.map(a=>[a.id,(C.arenaOf(a.id)||{}).id||'',a.hub||''])))"
            % json.dumps(os.path.join(ROOT, "olympus", "gate-catalog.js")))
    rows = json.loads(subprocess.run([node, "-e", code], capture_output=True, text=True, timeout=60).stdout or "[]")
    src = read("olympus/themes.js") or ""
    block = re.search(r"var AREA_OF = .*?\}\)\(\{(.*?)\}\);", src, re.S)
    assert block, "themes.js: AREA_OF not found"
    area = {}
    for a, ids in re.findall(r"(\w+): '([^']*)'", block.group(1)):
        for i in ids.split():
            area[i] = a
    bad = []
    for app, arena, hub in rows:
        want = ("web" if arena == "agency" else "plan" if hub in ("plan", "me") else "trading" if arena in ("nq", "markets")
                else "money" if arena == "money" else "kalshi" if arena == "kalshi" else "neutral")
        got = area.get(app, "neutral")
        if got != want:
            bad.append("%s: themes.js says %s, the catalog group says %s" % (app, got, want))
    return bad


def test_no_greek_theme():
    pages, skipped, out = failures()
    assert len(pages) >= 10, "the crawl found only %d pages" % len(pages)
    if out:
        by = {}
        for p, why in out.items():
            by.setdefault(lane(p), []).append((p, why))
        msg = []
        for ln, rows in sorted(by.items()):
            msg.append("[%s] %d page(s)" % (ln, len(rows)))
            for p, why in rows:
                msg.append("  " + p)
                msg.extend("    - " + w for w in why[:6])
        raise AssertionError("old Greek / purple look on %d page(s):\n%s" % (len(out), "\n".join(msg)))


def test_area_map():
    bad = area_map_ok()
    assert not bad, "\n".join(bad)


def test_detector():
    """the checks catch the old look and pass the new one"""
    assert violet(0x9d, 0x59, 0xee) and violet(0x16, 0x13, 0x1e) and violet(0x3e, 0x25, 0x5e)
    # Renaissance graphite, gold, and the Websites indigo (modern.css #6259d9, hue 244) are not the old violet
    assert not violet(0x0e, 0x0f, 0x11) and not violet(0xf1, 0xc1, 0x4b) and not violet(0x62, 0x59, 0xd9)
    assert not violet(0x2a, 0x2d, 0x31) and not violet(0xd6, 0xda, 0xe0)
    why = []
    check_file("x.css", ".a{background:#16131e;font-family:'Iowan Old Style',serif}", "css", why, {})
    assert len(why) == 2, why
    why = []
    check_file("y.css", ".a{background:#0e0f11;border:1px solid #2a2d31;font-family:Inter,sans-serif}", "css", why, {})
    assert not why, why


if __name__ == "__main__":
    ps, sk, bad = failures()
    print("pages read: %d, skipped: %d" % (len(ps), len(sk)))
    for p in sorted(ps):
        if p not in bad:
            print("  ok   %s" % p)
    for p, why in sorted(sk.items()):
        print("  skip %s (%s)" % (p, why))
    for p in sorted(bad, key=lambda x: (lane(x), x)):        # one [FAIL] line per page (tests/run_area.py counts them), its reasons below
        print("[FAIL] %s (%s)" % (p, lane(p)))
        for w in bad[p][:8]:
            print("    - " + w)
    if not bad:
        print("[PASS] no Greek serif, ornament, title or purple on the %d owner pages" % len(ps))
    rc = 1 if bad else 0
    for name, fn in (("area_map: themes.js AREA_OF = the catalog groups", test_area_map), ("detector: the checks catch the old look", test_detector)):
        try:
            fn()
            print("[PASS] " + name)
        except AssertionError as e:
            rc = 1
            print("[FAIL] %s  -> %s" % (name, str(e)[:600]))
    sys.exit(rc)
