"""THE ONE MAP (renaissance/rooms.js; owner 2026-12-19: "it's going to get a lot very quick on this dashboard ... I need like 3 things
that's really going to help us stay organized, whether it's table contents"). Every page of the Olympus app has exactly ONE home, in
one of 6 rooms; Home's "Everything" (home.html#map) is drawn from that one list, and search / later menus read it too.

    python -X utf8 -m tests.test_rooms_map        (static, < 1 s, no browser; the drawn list is checked in tests.test_home_cards)

a. rooms.js: strict JSON between /*ROOMS*/ and /*END ROOMS*/; the 6 rooms in order (Trading, Money, Data, Planner, Agency, JARVIS);
   each page has a name, one plain line (<= 48 chars) and a link; a room's first page is the room itself; a classic script (no import).
b. no dead link: every page in the map is a real file.
c. one home each: no file sits in two rooms; no link twice.
d. no page without a home: every app page (renaissance/*.html, renaissance/hubs/*.html) is in the map, and every page the app's pages
   link to is in the map too (Home itself and the app's own redirect are the only exceptions). A new page = one line in rooms.js.
e. Home loads rooms.js and gives it the [data-rooms] box inside #map.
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
ORDER = ["trading", "money", "data", "planner", "agency", "jarvis"]
NAMES = ["Trading", "Money", "Data", "Planner", "Agency", "JARVIS"]
FIRST = {"trading": "trading.html", "money": "money.html", "data": "data.html", "planner": "planner.html", "agency": "agency.html", "jarvis": "more.html"}
NOT_PAGES = {"home.html", "index.html", "_tabbar.html"}   # Home itself (the map lives on it), the app's redirect, a shared snippet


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
    check("a. rooms.js: the 6 rooms in order (Trading, Money, Data, Planner, Agency, JARVIS), strict JSON between the markers",
          [r.get("id") for r in R] == ORDER and [r.get("name") for r in R] == NAMES, [r.get("id") for r in R])
    bad = [it for _, it in items if not (it.get("t") and it.get("d") and it.get("href")) or len(it.get("d", "")) > 48 or len(it.get("t", "")) > 22]
    check(f"a. every page ({len(items)}) has a name (<= 22 chars), one plain line (<= 48 chars) and a link", items and not bad, bad[:4])
    firsts = {r["id"]: r["items"][0]["href"].split("#")[0] for r in R if r.get("items")}
    check("a. a room's first page is the room itself (Trading = trading.html ... JARVIS = more.html)", firsts == FIRST, firsts)
    check("a. a plain classic script: window.OLY_ROOMS, no import / export, no network, text set as text (no innerHTML)",
          "window.OLY_ROOMS" in s and not re.search(r"^\s*(import|export)\b", s, re.M) and "fetch(" not in s and "innerHTML" not in s)
    dead = [it["href"] for _, it in items if not os.path.isfile(file_of(it["href"]))]
    check("b. no dead link: every page in the map is a real file", not dead, dead)
    where = {}
    for rid, it in items:
        where.setdefault(file_of(it["href"]), set()).add(rid)
    two = {os.path.relpath(f, WEB): sorted(r) for f, r in where.items() if len(r) > 1}
    hrefs = [it["href"] for _, it in items]
    check("c. one home each: no file in two rooms, no link twice", not two and len(hrefs) == len(set(hrefs)), (two, [u for u in hrefs if hrefs.count(u) > 1]))
    mapped = set(where)
    homeless = [os.path.relpath(p, REN) for p in app_pages() if p not in mapped]
    check(f"d. every app page ({len(app_pages())}) has a home in the map", not homeless, homeless)
    okay = mapped | {os.path.join(REN, f) for f in NOT_PAGES}
    stray = sorted({f"{os.path.relpath(p, REN)} -> {u}" for p in app_pages() for u in page_links(p)
                    if file_of(u, os.path.dirname(p)) not in okay})
    check("d. every page the app's pages link to is in the map (a new page = one line in rooms.js)", not stray, stray[:8])
    h = open(os.path.join(REN, "home.html"), encoding="utf-8").read()
    m = h.split('<section class="h5-map" id="map"', 1)[1].split("</section>", 1)[0] if '<section class="h5-map" id="map"' in h else ""
    check("e. Home loads rooms.js and gives it the [data-rooms] box inside #map", "data-rooms" in m and re.search(r'<script src="rooms\.js\?v=\w+"', h))


if __name__ == "__main__":
    static()
    AK.finish()
