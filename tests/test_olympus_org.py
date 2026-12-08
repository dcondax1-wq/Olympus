"""OLYORG (day-olyorg 2026-12-07, owner: "Olympus as a whole is very unorganized, I don't know where anything is"; docs/OLYMPUS_MAP.md).

    python -X utf8 -m tests.test_olympus_org            (--static: no browser)
a. node (olympus/gate-catalog.js): 8 groups with plain names in Home's order; every live app in exactly one group; every SPOT (a page inside an
   app: NQ chart, Market Brain, My MFFU Accounts...) is a real file in a real group; the owner's TOP 10 are all known places
b. browser 390 x 844 (iPhone): Home shows the search first, the Right now strip (bots, today $, next payout), the 6 shortcuts and the 8 group
   cards (.m3-card, each with a one-line 'what is inside' and an 'All N in <group>' link); every TOP-10 place is <= 2 taps from Home (tap 1 =
   a link on Home, tap 2 = a link on the page it opens) and one path is tapped for real; every live app is <= 2 taps (Home > group page > app);
   'Where is everything?' (hub/map.html) is one tap from Home and from Go to, lists every live app and every spot as islands + A to Z, its
   search finds 'market brain' and '> payouts'; no page error, no console error (the PC's JSON feeds are not in the repo: their 404s are ignored)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
W = os.path.join(ROOT, "tools", "web_public")
FAILS: list = []
N = [0]
ORDER = ["nq", "money", "markets", "kalshi", "jarvis", "data", "agency", "else"]
NAMES = ["Trading", "Money", "Markets & Brain", "Kalshi", "Jarvis", "Cities & Research", "Websites", "Settings & Help"]


def check(name, ok, info=""):
    N[0] += 1
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  [{str(info)[:500]}]"))
    if not ok:
        FAILS.append(name)


NODE = r"""
const C = require(process.argv[1]);
const live = C.apps.filter((a) => !C.hidden(a.id));
const M = C.mapOf();
const where = {}; M.forEach((g) => g.apps.forEach((a) => { where[a.id] = (where[a.id] || []).concat(g.arena.id); }));
console.log(JSON.stringify({ groups: C.arenas.map((x) => [x.id, x.name, x.line, x.front]), live: live.map((a) => [a.id, a.path]),
  twice: Object.keys(where).filter((k) => where[k].length !== 1), lost: live.filter((a) => !where[a.id]).map((a) => a.id),
  spots: C.spots.map((s) => [s.id, s.path, s.arena]), top: C.top.map((t) => { const p = C.place(t[0]); return [t[0], t[1], p ? p.path : null, p ? (p.kind === 'spot' ? p.arena : C.arenaOf(p.id).id) : null]; }),
  mkt: C.findPlaces('market brain', 3).map((p) => p.id), chart: C.findPlaces('chart', 3).map((p) => p.id) }));
"""


def exists(path: str) -> bool:
    f = os.path.join(W, (path or "index.html").split("#")[0].split("?")[0])
    return os.path.isfile(f) or os.path.isfile(os.path.join(f, "index.html"))


def catalog():
    node = shutil.which("node")
    if not node:
        print("SKIP node")
        return None
    r = subprocess.run([node, "-e", NODE, os.path.join(W, "olympus", "gate-catalog.js")], capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("a. the catalog loads in node", False, r.stderr[-300:])
        return None
    o = json.loads(r.stdout)
    check("a. 8 groups with plain names, in Home's order (Trading, Money, Markets & Brain, Kalshi, Jarvis, Cities & Research, Websites, Settings & Help), each with one line",
          [g[0] for g in o["groups"]] == ORDER and [g[1] for g in o["groups"]] == NAMES and all(len(g[2]) > 10 for g in o["groups"]), o["groups"])
    check("a. every live app sits in exactly one group", not o["twice"] and not o["lost"], (o["twice"], o["lost"]))
    bad = [s for s in o["spots"] if not exists(s[1]) or s[2] not in ORDER]
    check(f"a. every spot ({len(o['spots'])} pages inside apps) is a real file in a real group", not bad and len(o["spots"]) >= 20, bad)
    bad = [t for t in o["top"] if not t[2] or not exists(t[2]) or t[3] not in ORDER]
    check("a. the owner's 10 most-used places are known places on real pages", len(o["top"]) == 10 and not bad, bad or o["top"])
    check("a. search knows the pages inside apps: 'market brain' -> Market Brain, 'chart' -> the NQ chart", o["mkt"][:1] == ["spot-market"] and "spot-chart" in o["chart"], (o["mkt"], o["chart"]))
    return o


def norm_url(u: str, origin: str) -> str:
    """a link as a path from the site root, without the query (but keeping ?a= for the group pages) and without the hash"""
    u = u.replace(origin, "")
    u = re.sub(r"#.*$", "", u)
    if "arena.html" not in u:
        u = re.sub(r"\?.*$", "", u)
    u = u.lstrip("/")
    return re.sub(r"(^|/)index\.html$", r"\1", u)


def browser(o):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("SKIP browser: no Python playwright")
        return
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import browser_kit as BK
    from tests import agora_kit as AK
    srv, origin = AK.serve()
    links_js = "() => [...document.querySelectorAll('a[href]')].filter((a) => { const r = a.getBoundingClientRect(), s = getComputedStyle(a); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden'; }).map((a) => a.href)"
    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
            ctx.route(re.compile(r"^(?!https?://127\.0\.0\.1)"), lambda r: r.abort())

            def open_(u, wait=None):
                p = ctx.new_page()
                errs = []
                p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:160]))
                p.on("console", lambda m: errs.append("console: " + m.text[:160]) if m.type == "error" and "Failed to load resource" not in m.text else None)
                p.goto(f"{origin}/{u}", wait_until="load")
                if wait:
                    try:
                        p.wait_for_selector(wait, timeout=15000)
                    except Exception:  # noqa: BLE001
                        pass
                p.wait_for_timeout(900)
                return p, errs

            # ---- Home
            p, herr = open_("gate/?intro=0&mode=terminal", "#arenas .g-arena")
            try:
                p.wait_for_function("window.GATE_HOME3 && GATE_HOME3.ready", timeout=20000)
            except Exception:  # noqa: BLE001
                pass
            h = p.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); return e ? e.getBoundingClientRect() : null; };
              return { q: r('#q').top, rnow: r('#rnow').top, rnowB: r('#rnow').bottom, tiles: [...document.querySelectorAll('#rnow .g-rn')].map((t) => [t.id, t.querySelector('b').textContent.trim()]),
                top6: [...document.querySelectorAll('#top6 a')].map((a) => a.dataset.top), top6Y: r('#top6').top, groups: [...document.querySelectorAll('#arenas .g-arena')].map((g) => [g.dataset.arena,
                g.classList.contains('m3-card'), (g.querySelector('.g-amain b') || {}).textContent, (g.querySelector('.g-aline') || {}).textContent, (g.querySelector('.g-all') || {}).textContent]),
                groupsY: r('#arenas').top, map: !!document.querySelector('#mapBtn[href$="hub/map.html"]') && !!document.querySelector('#mapWide[href$="hub/map.html"]'),
                wide: document.documentElement.scrollWidth - innerWidth, num: document.querySelector('#rnDayV.m3-num') !== null, bar: document.querySelector('#rnPay .m3-bar') !== null } }""")
            check("b. Home at 390 x 844: the search first, then the Right now strip (Bots, Today, Next payout) on the first screen, then the 6 shortcuts, then the groups",
                  h["q"] < h["rnow"] < h["top6Y"] < h["groupsY"] and h["q"] < 300 and h["rnowB"] <= 844 and [t[0] for t in h["tiles"]] == ["rnBots", "rnDay", "rnPay"]
                  and all(t[1] for t in h["tiles"]) and len(h["top6"]) == 6, h)
            check("b. the 8 group cards in order, plain names, each a depth card (.m3-card) with its one line and an 'All N in <group>' link; FX hooks .m3-num / .m3-bar",
                  [g[0] for g in h["groups"]] == ORDER and all(g[1] and g[3] and g[4].startswith("All ") for g in h["groups"]) and [g[2] for g in h["groups"]] == NAMES and h["num"] and h["bar"], h["groups"])
            check("b. 'Where is everything?' is one tap from Home (the header button + the button under the groups); no sideways scroll", h["map"] and h["wide"] <= 1, h)
            home = {norm_url(u, origin) for u in p.evaluate(links_js)}
            sr = {}
            for qq in ("market brain", "> chart", "kalshi"):
                p.fill("#q", qq)
                p.wait_for_timeout(150)
                sr[qq] = p.evaluate("[...document.querySelectorAll('#results a.g-row')].map((a) => a.dataset.spot || a.dataset.act || a.dataset.hub || a.dataset.app || '')")
            p.fill("#q", "")
            check("b. Home's search knows the pages inside apps: 'market brain' -> Market Brain first, '> chart' finds the NQ chart, 'kalshi' -> the Kalshi app still first",
                  sr["market brain"][:1] == ["spot-market"] and "spot-chart" in sr["> chart"] and sr["kalshi"][:1] == ["kalshi"], sr)
            p.close()

            # ---- tap 2: every page Home links to that is a group page or the map; plus the top-level pages themselves
            second = set()
            for u in sorted(x for x in home if x.startswith("hub/arena.html?a=") or x == "hub/map.html"):
                q, _ = open_(u, ".ar-item, .mp-island")
                second |= {norm_url(v, origin) for v in q.evaluate(links_js)}
                q.close()
            reach = home | second
            far = [(t[0], t[2]) for t in (o["top"] if o else []) if re.sub(r"(^|/)index\.html$", r"\1", re.sub(r"[#?].*$", "", t[2])) not in reach]
            check("b. the owner's 10 most-used places (bots, NQ chart, trades, accounts & payouts, Market Brain, Kalshi, Jarvis, brains, cities, settings) are <= 2 taps from Home", not far, far)
            one = [t[0] for t in (o["top"] if o else []) if re.sub(r"(^|/)index\.html$", r"\1", re.sub(r"[#?].*$", "", t[2])) in home]
            check("b. ... and each of the 10 is ONE tap from Home (a shortcut, a group card or its link)", len(one) == 10, one)
            far = [a for a, path in (o["live"] if o else []) if re.sub(r"(^|/)index\.html$", r"\1", path or "") not in reach]
            check("b. every live app is <= 2 taps from Home (Home > its group page > the app)", not far, far)

            # ---- a real path: Home > Markets & Brain (All ...) > Bot brains
            p, _ = open_("gate/?intro=0&mode=terminal", "#arenas .g-arena")
            p.click(".g-arena[data-arena='markets'] .g-all")
            p.wait_for_url(re.compile(r"arena\.html\?a=markets"), timeout=15000)
            p.wait_for_selector("[data-spot='spot-brains']", timeout=15000)
            p.click("[data-spot='spot-brains']")
            p.wait_for_url(re.compile(r"/nq/brains\.html"), timeout=15000)
            check("b. tapped for real: Home > Markets & Brain > Bot brains (2 taps)", "/nq/brains.html" in p.url, p.url)
            p.close()

            # ---- the map
            p, merr = open_("hub/map.html", ".mp-island")
            m = p.evaluate("""() => ({ islands: [...document.querySelectorAll('.mp-island')].map((s) => [s.dataset.group, s.classList.contains('m3-card')]),
              az: [...document.querySelectorAll('#mpAz [data-app]')].map((a) => a.dataset.app), azs: [...document.querySelectorAll('#mpAz [data-spot]')].map((a) => a.dataset.spot),
              crumb: !!document.querySelector('[data-gn=gate]'), wide: document.documentElement.scrollWidth - innerWidth })""")
            live = {a for a, _ in (o["live"] if o else [])}
            spots = {s[0] for s in (o["spots"] if o else [])}
            check("b. the map: 8 islands (depth cards) in Home's order, every live app and every spot in the A to Z, the way Home on top, no sideways scroll",
                  [i[0] for i in m["islands"]] == ORDER and all(i[1] for i in m["islands"]) and set(m["az"]) == live and set(m["azs"]) == spots and m["crumb"] and m["wide"] <= 1,
                  (m["islands"], sorted(live - set(m["az"])), sorted(set(m["az"]) - live), sorted(spots - set(m["azs"]))))
            p.fill("#mpQ", "market brain")
            first = p.get_attribute("#mpHits a", "data-spot")
            p.fill("#mpQ", "> payouts")
            pay = p.evaluate("[...document.querySelectorAll('#mpHits a')].map((a) => a.dataset.spot || a.dataset.app || a.dataset.act)")
            check("b. the map's search: 'market brain' -> Market Brain first; '> payouts' (command style) finds My MFFU Accounts / the payout pages",
                  first == "spot-market" and any(x in pay for x in ("spot-mffu", "spot-payouts", "act-payout")), (first, pay))
            p.close()

            # ---- Go to (gate-nav) on an app: the map is one tap, the groups are the same 8, '> chart' finds the NQ chart
            p, gerr = open_("fates/", "[data-gn=go]")
            p.click("[data-gn=go]")
            p.wait_for_selector(".gn-sheet:not([hidden])", timeout=8000)
            g = p.evaluate("() => ({ map: !!document.querySelector('.gn-sheet [data-gn=map]'), groups: [...document.querySelectorAll('.gn-sheet [data-arena]')].map((a) => a.dataset.arena) })")
            p.fill("#gnQ", "> chart")
            p.wait_for_timeout(200)
            chart = p.evaluate("[...document.querySelectorAll('.gn-sheet .gn-body a')].map((a) => a.dataset.spot || a.dataset.app || a.dataset.act || '')")
            check("b. Go to on any app: 'Where is everything?' first, the 8 groups in Home's order, '> chart' finds the NQ chart", g["map"] and g["groups"] == ORDER and "spot-chart" in chart, (g, chart[:6]))
            p.close()
            errs = herr + merr + gerr
            check("b. no page error and no console error on Home, the map and an app with Go to (feed 404s aside)", not errs, errs[:6])
            ctx.close()
            br.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    o = catalog()
    if "--static" not in sys.argv:
        browser(o)
    print(f"\n{N[0] - len(FAILS)}/{N[0]} passed" + ("" if not FAILS else f"; FAILED: {FAILS}"))
    sys.exit(1 if FAILS else 0)
