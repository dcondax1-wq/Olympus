"""The dashboard intros (owner 2026-12-17: "I also want an intro specific to each dashboard ... a really well made one for planner,
Jarvis, and trading"; 12-18 "one of the dashboards doesn't have an intro": Money and Agency too): renaissance/intro.js plays one of
renaissance/intros/*.html full screen over Trading, Planner, the JARVIS tab (more.html), Money and Agency the first time the tab opens
after the app starts (Money + Agency share intros/dash-kit.js: raw WebGL, no three.js). Static checks only (about 1 s):

    python -X utf8 -m tests.test_dash_intros

a. each tab page loads intro.js?v= right at the top of <body> (not deferred, so the cover is up before the first paint) with a
   data-intro that exists and its own data-intro-id; nothing else loads intro.js.
b. intro.js: listens only to its own frame on this origin, gives the page back (3.5 s no start, 9 s cap), plays once per launch
   (sessionStorage), and stays off for Reduce Motion, framed pages, test browsers, offline and ?intro=0.
c. every intro (intros/*.html + the kits): only local files (no outside host but the planner's Google font), says intro-start / intro-done to location.origin,
   never loads theme.js (the theme comes from the page as ?theme=), no hidden bot name, no account-like number, no secrets.
d. under a film the page's own endless motion holds still (renaissance/hud.js loops, the JARVIS HUD): one frame, then nothing till the end.
e. no account money in a film (owner 2026-12-18: "The effects should not show any of my live balances / to pass numbers. Only the dashboards
   itself should show it."): no intro or kit formats dollars, Trading draws no progress arc, Money no total / rows / payout beat,
   Agency no first-year beat, the JARVIS kit hands the film no account arcs.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
REN = os.path.join(AK.WEB, "renaissance")
WIRED = {"trading.html": "trading", "planner.html": "planner", "more.html": "jarvis", "money.html": "money", "agency.html": "agency"}
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")   # the planner's own font (Inter), as on the planner page
MATH = {"4294967296", "2147483000", "171217", "300000"}                 # 2^32 (the seeded random), a top z-index, a random seed, 5 min in ms: not account numbers


def read(*p):
    with open(os.path.join(REN, *p), encoding="utf-8") as f:
        return f.read()


def static():
    for page, iid in WIRED.items():
        h = read(page)
        m = re.search(r'<body[^>]*>\s*<script src="intro\.js\?v=\w+" data-intro="(intros/[\w-]+\.html)(\?[\w=&-]*)?" data-intro-id="([\w-]+)"></script>', h)
        check(f"a. {page}: intro.js?v= first thing in <body>, not deferred, data-intro = an intro that exists, id '{iid}', loaded once",
              m and os.path.isfile(os.path.join(REN, m.group(1))) and m.group(3) == iid and h.count('src="intro.js') == 1, m.groups() if m else None)
    others = [f for f in os.listdir(REN) if f.endswith(".html") and f not in WIRED and 'src="intro.js' in read(f)]
    check("a. no other page loads intro.js (the Data tab keeps its own film)", not others, others)

    js = read("intro.js")
    check("b. intro.js: only its own frame on this origin is heard; intro-start / intro-done; the page back after 3.5 s without a start, 9 s at most",
          "e.source !== fr.contentWindow" in js and "e.origin !== location.origin" in js and "'intro-start'" in js and "'intro-done'" in js
          and "3500" in js and "9000" in js and "innerHTML" not in js)
    check("b. intro.js: once per launch (sessionStorage 'oly.intro.<id>'), off for ?intro=0, Reduce Motion, framed, test browsers, offline, the still tier",
          "sessionStorage" in js and "'oly.intro.'" in js and "intro=([01])" in js and "prefers-reduced-motion: reduce" in js and "navigator.webdriver" in js
          and "navigator.onLine === false" in js and "framed" in js and "OlyPerf" in js)

    files = sorted(f for f in os.listdir(os.path.join(REN, "intros")) if f.endswith((".html", ".js")))
    bad = []
    for f in files:
        t = read("intros", f)
        hosts = sorted(u for u in set(re.findall(r"https?://[^\s\"'`)<>]+", t)) - {"http://www.w3.org/2000/svg"} if not u.startswith(FONTS))
        if hosts:
            bad.append((f, "host", hosts[:3]))
        if "theme.js" in t:
            bad.append((f, "theme.js"))
        long_numbers = set(re.findall(r"(?<![\w.#-])\d{6,}(?![\w-])", t)) - MATH
        if re.search(r"blitz", t, re.I) or long_numbers or re.search(r"(api[_-]?key|token|password)\s*[:=]\s*['\"]\w", t, re.I):
            bad.append((f, "private"))
    kits = [f for f in files if f.endswith("-kit.js")]
    says = all("location.origin" in read("intros", k) and "intro-done" in read("intros", k) for k in kits)
    check(f"c. the intros ({len(files)} files, {len(kits)} kits): local files only (+ the Google font), intro-start / intro-done to location.origin, no theme.js, nothing private",
          len(kits) == 4 and says and not bad, bad[:6])

    # 12-18: the page's own endless motion holds still under the film (one frame drawn, then nothing until the film ends), so the film
    # gets the phone's frames: the HUD kit's loops (Money's particle wave) and the JARVIS HUD on the JARVIS tab; the class going away wakes them
    hud = read("hud.js")
    with open(os.path.join(AK.WEB, "jarvis", "hud.js"), encoding="utf-8") as f:
        jh = f.read()
    check("d. under a film the page's loops hold (renaissance/hud.js: own loop + OlyPerf's; jarvis/hud.js): oly-intro-on read, one frame drawn, its end wakes them",
          "oly-intro-on" in hud and "s.drawn && held()" in hud and "if (drawn && held()) return;" in hud and "MutationObserver" in hud
          and "oly-intro-on" in jh and "H.frames && held()" in jh and "attributeFilter: ['data-scheme', 'class']" in jh)


def no_money():
    """e. the films show no account money: names and states only; the dashboards show the numbers."""
    files = sorted(f for f in os.listdir(os.path.join(REN, "intros")) if f.endswith((".html", ".js")))
    bad = []
    for f in files:
        t = read("intros", f)
        hits = re.findall(r"\b(?:usd|money)\s*\(|['\"`]\$['\"`]\s*\+|\$\{\s*(?:[\w.]+\.)?(?:profit|room|toGo|balance|total|firstYear|forecast)\b", t)
        if hits:
            bad.append((f, hits[:3]))
    tc, ma, ag, jk = read("intros", "trading-c.html"), read("intros", "money-a.html"), read("intros", "agency-a.html"), read("intros", "jarvis-kit.js")
    check(f"e. no account money in any film ({len(files)} files): nothing formats dollars or prints profit / room / to-go / balance / totals",
          not bad, bad[:6])
    check("e. Trading: each light says its state only (no profit / room words) and draws no progress arc",
          "fr = null" in tc and "const words = st.w;" in tc and "b.profit" not in tc and "b.room" not in tc)
    check("e. Money: no total, no per-account values, no payout beat; names only from the page's own file",
          "numA" not in ma and "payGL" not in ma and "F.money" not in ma and "fincore" not in ma and "return { items: items.slice(0, 6), n: items.length }" in ma)
    check("e. Agency: no first-year / forecast beat", "const tB4 = null;" in ag and "AG.money" not in ag)
    check("e. JARVIS kit: no account arcs, balance or to-go handed to the film", "d.arcs" not in jk and "F.lit" not in jk and "F.atlas" not in jk)


if __name__ == "__main__":
    static()
    no_money()
    AK.finish()
