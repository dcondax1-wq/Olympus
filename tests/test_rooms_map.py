"""THE ONE MAP (renaissance/rooms.js; owner 2026-12-19: "it's going to get a lot very quick on this dashboard ... I need like 3 things
that's really going to help us stay organized, whether it's table contents"). Every main page of the Olympus app has exactly ONE home,
in one of 6 areas, in the order of Home's 6 cards (Trading, Data, JARVIS, Planner, Money, Agency); Home, "Find anything" and later
menus read that one list. Its plain-words copy for the owner is docs/WHERE_EVERYTHING_IS.md.

    python -X utf8 -m tests.test_rooms_map        (static, < 1 s, no browser)

a. rooms.js: strict JSON between /*ROOMS*/ and /*END ROOMS*/; the 6 areas in order (Trading, Data, JARVIS, Planner, Money, Agency);
   each page has a name (<= 22 chars), one plain line (<= 48 chars) and a link; an area's first page is the area itself;
   a classic script (no import).
b. no dead link: every page in the map is a real file, and none is a redirect stub (a body that only bounces elsewhere).
c. one home each: no file sits in two areas; no link twice.
d. no page without a home: every app page (renaissance/*.html, renaissance/hubs/*.html) is in the map, or in KNOWN_DETAIL (a page
   its parent links to, listed with the reason) or NOT_PAGES; every page the app's pages link to is in the map, KNOWN_DETAIL or
   NOT_PAGES. A new main page = one line in rooms.js (and one in docs/WHERE_EVERYTHING_IS.md).
e. Home loads rooms.js (nothing more about Home's layout: Home is drawn elsewhere).
f. docs/WHERE_EVERYTHING_IS.md names every page path of the map, in the same 6 sections.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
REN = os.path.join(WEB, "renaissance")
check = AK.check
ORDER = ["trading", "data", "jarvis", "planner", "money", "agency", "personal"]   # Personal: owner 12-19, the 7th card
NAMES = ["Trading", "Data", "JARVIS", "Planner", "Money", "Agency", "Personal"]
FIRST = {"trading": "trading.html", "money": "money.html", "data": "data.html", "planner": "planner.html", "agency": "agency.html", "jarvis": "more.html", "personal": "personal.html"}
NOT_PAGES = {"hub.html", "home.html", "index.html", "_tabbar.html",   # hub.html = the shell of the ~80 Data hubs (intel/registry.json lists them)
               # Home itself (the 6 cards), the app's redirect, a shared snippet
             "super.html",                 # the old full-screen JARVIS: since 12-30 only a door to more.html
             "personal_google_dev.html"}   # the Google sign-in test bench (tests/test_personal_google.py), not a page he opens
# Detail pages (paths under the site, like the map's files): reached from their parent page, so they need no row of their own.
KNOWN_DETAIL = {
    "renaissance/today.html": "the previous Home, replaced by home.html: opened from Home's last line ('Classic view')",
    # Add "renaissance/x.html": "why" here when a page is only ever opened from its parent (the parent must link to it).
    "renaissance/google-setup.html": "the Google setup guide: opened from the Personal page's Google card ('Setup guide', personal_google.js)",
    "agency/melt.html": "their old site melts into the new one: opened from the Agency tab, shown to a client on the phone",
    "agency/demos/storm/index.html": "the sample he shows a roofer: opened from the Agency tab",
    "agency/demos/roofer/index.html": "a demo shop site: opened from the Agency tab's pictures and from Demo sites",
    "agency/demos/detailer/index.html": "a demo shop site, same as above",
    "agency/demos/restaurant/index.html": "a demo shop site, same as above",
}
DOC = os.path.join(ROOT, "docs", "WHERE_EVERYTHING_IS.md")


def is_stub(path):
    """A redirect stub: the page bounces elsewhere (meta refresh / location.replace) and its body has almost no words of its own."""
    h = open(path, encoding="utf-8", errors="ignore").read()
    if not (re.search(r'http-equiv=["\']?refresh', h, re.I) or "location.replace" in h):
        return False
    body = re.sub(r"<head\b.*?</head>|<script\b.*?</script>|<style\b.*?</style>", "", h, flags=re.S | re.I)
    return len(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()) < 300


def rooms():
    s = open(os.path.join(REN, "rooms.js"), encoding="utf-8").read()
    m = re.search(r"/\*ROOMS\*/(.*?)/\*END ROOMS\*/", s, re.S)
    return json.loads(m.group(1)) if m else []


def file_of(href, base=REN):
    """The file a link opens (no #hash / ?query; a folder = its index.html), as a path under the site."""
    u = href.split("#")[0].split("?")[0]
    path = os.path.normpath(os.path.join(base, u))
    if u.endswith("/") or u == "" or os.path.isdir(path):
        path = os.path.join(path, "index.html")
    return path


def app_pages():
    out = [os.path.join(REN, f) for f in sorted(os.listdir(REN)) if f.endswith(".html") and f not in NOT_PAGES]
    hubs = os.path.join(REN, "hubs")
    out += [os.path.join(hubs, f) for f in sorted(os.listdir(hubs)) if f.endswith(".html")]
    return out


def page_links(path):
    """Every link from one app page to another page of the site (no assets, no outside sites, no in-page #anchors)."""
    h = open(path, encoding="utf-8").read()
    h = re.sub(r"<!--.*?-->", "", h, flags=re.S)
    out = []
    for u in re.findall(r'<a\b[^>]*\bhref="([^"]+)"', h):
        if u.startswith(("#", "http:", "https:", "mailto:", "tel:", "javascript:", "data:")):
            continue
        if re.search(r"\.(json|css|js|png|jpe?g|svg|webp|mp4|m4a|ico|webmanifest|pdf|csv|txt|md)(\?|#|$)", u):
            continue
        out.append(u)
    return out


def static():
    s = open(os.path.join(REN, "rooms.js"), encoding="utf-8").read()
    R = rooms()
    items = [(r["id"], it) for r in R for it in r.get("items", [])]
    check("a. rooms.js: the 7 areas in order (Trading, Data, JARVIS, Planner, Money, Agency, Personal), strict JSON between the markers",
          [r.get("id") for r in R] == ORDER and [r.get("name") for r in R] == NAMES, [r.get("id") for r in R])
    bad = [it for _, it in items if not (it.get("t") and it.get("d") and it.get("href")) or len(it.get("d", "")) > 48 or len(it.get("t", "")) > 22]
    check(f"a. every page ({len(items)}) has a name (<= 22 chars), one plain line (<= 48 chars) and a link", items and not bad, bad[:4])
    # a big area is sorted: more than 12 rows = every row in a group ("g"), the rows of a group stand together, no group over 12, no lonely row
    unsorted = []
    for r in R:
        gs = [it.get("g") for it in r["items"]]; runs = [g for i, g in enumerate(gs) if i == 0 or gs[i - 1] != g]
        if (len(gs) > 12 and not all(gs)) or (any(gs) and (len(runs) != len(set(runs)) or any(not 2 <= gs.count(g) <= 12 for g in runs))):
            unsorted.append((r["id"], runs))
    check("a. an area with more than 12 pages is sorted in groups of 2 to 12, each group in one piece", not unsorted, unsorted)
    wall = json.load(open(os.path.join(WEB, "nq", "hubs", "wall.json"), encoding="utf-8")); shelf = {x["id"]: x["name"] for x in wall["shelves"]}
    want = {h["href"].split("/")[-1]: shelf[h["shelf"]] for h in wall["hubs"]}
    off = [it["t"] for rid, it in items if rid == "data" and it["href"].startswith("hubs/") and it.get("g") != want.get(it["href"].split("/")[-1])]
    check("a. a hub's group in the menu = its shelf on the Data page", not off, off)
    firsts = {r["id"]: r["items"][0]["href"].split("#")[0] for r in R if r.get("items")}
    check("a. a room's first page is the room itself (Trading = trading.html ... JARVIS = more.html)", firsts == FIRST, firsts)
    check("a. a plain classic script: window.OLY_ROOMS, no import / export, no network, text set as text (no innerHTML)",
          "window.OLY_ROOMS" in s and not re.search(r"^\s*(import|export)\b", s, re.M) and "fetch(" not in s and "innerHTML" not in s)
    dead = [it["href"] for _, it in items if not os.path.isfile(file_of(it["href"]))]
    check("b. no dead link: every page in the map is a real file", not dead, dead)
    stubs = [it["href"] for _, it in items if os.path.isfile(file_of(it["href"])) and is_stub(file_of(it["href"]))]
    check("b. no redirect stub in the map (a retired page that only bounces elsewhere)", not stubs, stubs)
    rids = [rid for rid, _ in items]
    check("c. every row sits in one of the 7 areas", items and all(r in ORDER for r in rids), sorted(set(rids) - set(ORDER)))
    where = {}
    for rid, it in items:
        where.setdefault(file_of(it["href"]), set()).add(rid)
    two = {os.path.relpath(f, WEB): sorted(r) for f, r in where.items() if len(r) > 1}
    hrefs = [it["href"] for _, it in items]
    check("c. one home each: no file in two rooms, no link twice", not two and len(hrefs) == len(set(hrefs)), (two, [u for u in hrefs if hrefs.count(u) > 1]))
    mapped = set(where)
    detail = {os.path.join(WEB, p) for p in KNOWN_DETAIL}
    bad_detail = [p for p in KNOWN_DETAIL if not os.path.isfile(os.path.join(WEB, p)) or os.path.join(WEB, p) in mapped]
    check("d. KNOWN_DETAIL pages are real files and have no row of their own", not bad_detail, bad_detail)
    homeless = [os.path.relpath(p, REN) for p in app_pages() if p not in mapped and p not in detail]
    check(f"d. every app page ({len(app_pages())}) has a home in the map", not homeless, homeless)
    okay = mapped | detail | {os.path.join(REN, f) for f in NOT_PAGES}
    stray = sorted({f"{os.path.relpath(p, REN)} -> {u}" for p in app_pages() for u in page_links(p)
                    if file_of(u, os.path.dirname(p)) not in okay})
    check("d. every page the app's pages link to is in the map or a known detail page (a new page = one line in rooms.js)", not stray, stray[:8])
    h = open(os.path.join(REN, "home.html"), encoding="utf-8").read()
    check("e. Home loads rooms.js", re.search(r'<script src="rooms\.js\?v=', h))
    doc = open(DOC, encoding="utf-8").read() if os.path.isfile(DOC) else ""
    heads = re.findall(r"^## (.+)$", doc, re.M)
    check("f. docs/WHERE_EVERYTHING_IS.md: one section per area, in the map's order", [x.strip() for x in heads] == NAMES, heads)
    missing = [it["href"] for _, it in items if it["href"].split("#")[0] not in doc]
    check("f. docs/WHERE_EVERYTHING_IS.md names every page of the map (its path)", doc and not missing, missing[:6])


if __name__ == "__main__":
    static()
    AK.finish()
