"""ART (day-art 2026-12-07, owner: "it looks like play-doh"): the painted pages stay light and honest.
The look is real pictures (tools/web_public/olympus/art/*.webp) with live HTML numbers on top: Home (gate/art.css + gate/art.js),
Olympus HQ City (world/hq.html + hq.css + hq.js: the painting, 6 live labels, 6 rooms) and the Money Truth skin (business/truth-art.css).

  a. static  every picture <= 180 KB and all of them <= 1.5 MB; every picture a page names exists; every <img> on those pages has
             width + height; no number is baked into the HQ labels (they start as '…'); gate/art.js is ES5; hq.js / art.js keep no
             storage, run no requestAnimationFrame of their own (OlyPerf), write text only through textContent; no absolute URL.
  b. HQ      (390 x 844, tier lite, the world/fixture.json SAMPLE served as home.json + research/hub.json, its times moved to now)
             the 6 labels = the world model (Wall +$173, Vault $1,025, Brain 6, Archive 199, Reactor 4, Portal 11), every label
             >= 44 px, no sideways scroll; the Wall room: each real account's $ on its own screen (+$213, -$40), back = out (#hash);
             the Brain room: the bots' own thoughts, never the hidden bot's; the Vault: paid / spent / net from money/truth.json;
             with no data at all every number says "waiting for data" (never a made-up one).
  c. MONEY   business/truth.html wears the hall (truth-art.css): the four boxes each show a vault from olympus/art/money_hall.webp.
  d. HOME    the hero opens HQ City; the status pill says what it knows ("waiting for data" with no PC report); the 8 group
             pictures load.

    python -X utf8 -m tests.test_art_pages            (--static: only a.)
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
ART = os.path.join(WEB, "olympus", "art")
PAGES = {"gate/index.html": "gate/", "world/hq.html": "world/", "business/truth.html": "business/"}
CODE = ["gate/art.js", "world/hq.js"]
STYLES = ["gate/art.css", "world/hq.css", "business/truth-art.css"]
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
WANT = {"titan": "+$173", "aegis": "$1,025", "prometheus": "6", "athena": "199", "reactor": "4", "gateway": "11"}
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as fh:
        return fh.read()


def test_static():
    pics = sorted(f for f in os.listdir(ART) if f.endswith(".webp"))
    sizes = {f: os.path.getsize(os.path.join(ART, f)) for f in pics}
    big = {f: s // 1024 for f, s in sizes.items() if s > 180 * 1024}
    check(f"a. {len(pics)} pictures in olympus/art, each <= 180 KB, all {sum(sizes.values()) // 1024} KB <= 1.5 MB",
          pics and not big and sum(sizes.values()) <= 1536 * 1024, (big, sum(sizes.values()) // 1024))
    named, missing, nosize = set(), [], []
    for page in PAGES:
        if not os.path.isfile(os.path.join(WEB, page)):
            continue
        html = read(page)
        names = set(re.findall(r'data-art="([^"]+\.webp)"', html)) | set(re.findall(r"olympus/art/([A-Za-z0-9_]+\.webp)", html))
        named |= names
        missing += [(page, n) for n in names if n not in sizes]
        nosize += [(page, t[:80]) for t in re.findall(r"<img\b[^>]*>", html) if not (re.search(r"\swidth=\"\d+\"", t) and re.search(r"\sheight=\"\d+\"", t))]
    for rel in CODE + STYLES:
        if os.path.isfile(os.path.join(WEB, rel)):
            names = set(re.findall(r"(?:art/|ART \+ '|room_)([A-Za-z0-9_]+\.webp)", read(rel)))
            named |= {n for n in names if n in sizes}
            missing += [(rel, n) for n in names if n not in sizes and not n.startswith("room_")]
    rooms = [f"room_{k}.webp" for k in ("brain", "vault", "portal", "archive", "reactor", "screens")]
    check("a. every picture a page names exists (Home, HQ City + its 6 rooms, Money Truth)", not missing and all(r in sizes for r in rooms), (missing, [r for r in rooms if r not in sizes]))
    check("a. every <img> on those pages has width + height (no layout jump)", not nosize, nosize[:5])
    hq = read("world/hq.html")
    vals = re.findall(r'<span class="hq-v"[^>]*>([^<]*)</span>', hq)
    check("a. HQ City: 6 live labels, none with a number baked in (they start as '…')", len(vals) == 6 and all(v == "…" for v in vals), vals)
    check("a. HQ City: no hidden bot named in the page or its code", not re.search(r"blitz", hq + read("world/hq.js") + read("world/hq.css"), re.I))
    art = read("gate/art.js")
    es6 = [m for m in (r"=>", r"\blet\s", r"\bconst\s", r"`", r"\bclass\s+\w+\s*\{") if re.search(m, re.sub(r"/\*.*?\*/|//[^\n]*", "", art, flags=re.S))]
    check("a. gate/art.js is ES5 (Home runs on old iPhones too)", not es6, es6)
    for rel in CODE:
        src = re.sub(r"/\*.*?\*/|//[^\n]*", "", read(rel), flags=re.S)
        bad = [k for k, rx in (("storage", r"localStorage|sessionStorage|indexedDB"), ("rAF", r"requestAnimationFrame"), ("innerHTML", r"innerHTML|insertAdjacentHTML|document\.write"),
                               ("absolute URL", r"https?://")) if re.search(rx, src)]
        check(f"a. {rel}: no storage, no requestAnimationFrame of its own, text through textContent, no absolute URL", not bad, bad)


# ------------------------------------------------------------------------------------------------ the browser part
class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_H, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def fixture_now():
    """world/fixture.json (SAMPLE) with its times moved to now: the PC post 4 min old, the thoughts 5 min old, 4 research items this fortnight"""
    import datetime
    with open(os.path.join(WEB, "world", "fixture.json"), encoding="utf-8") as fh:
        fx = json.load(fh)
    now = int(time.time()); shift = now - fx["now"]
    pc = fx["home"]["live"]["pc"]; pc["t"] += shift; pc["glance"]["t"] += shift
    for i, it in enumerate(fx["hub"]["items"]):
        if i < 4:
            it["date"] = (datetime.date.today() - datetime.timedelta(days=[1, 3, 6, 13][i])).isoformat()
    return fx


TRUTH = {"v": 1, "kind": "olympus-money-truth", "built": None, "stale_after_h": 36,
         "realized": {"state": "ok", "total": 0, "n": 0, "items": []}, "spent": {"state": "ok", "total": 91.8, "confirmed_total": 91.8, "n": 1, "items": []},
         "net": {"state": "ok", "usd": -91.8}, "open": {"state": "ok", "total": 3896, "items": []}, "projections": {"state": "ok", "items": []}}

LABELS = "() => Object.fromEntries([...document.querySelectorAll('.hq-tag')].map((b) => [b.dataset.place, b.querySelector('.hq-v').textContent]))"


def test_browser():
    from playwright.sync_api import sync_playwright
    try:
        from tests import browser_kit as BK
    except Exception:  # noqa: BLE001
        BK = None
    srv, base = serve()
    fx = fixture_now()
    truth = dict(TRUTH, built=int(time.time()) - 600)
    with sync_playwright() as pw:
        br = BK.launch(pw) if BK else pw.chromium.launch()

        def page(path, data="fixture", w=390, h=844):
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=IPHONE, service_workers="block")
            ctx.add_init_script("try { localStorage.setItem('olympus.installhint.v1', '1'); } catch (e) {}")
            if data == "fixture":
                ctx.route("**/home.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(fx["home"])))
                ctx.route("**/research/hub.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(fx["hub"])))
                ctx.route("**/money/truth.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(truth)))
            else:
                for pat in ("**/home.json*", "**/research/hub.json*", "**/money/truth.json*"):
                    ctx.route(pat, lambda r: r.fulfill(status=404, body="not here"))
            ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
            pg.goto(base + "/" + path)
            return ctx, pg, errs

        # b. HQ City with the SAMPLE numbers (tier lite: no glide, no Ken Burns)
        ctx, pg, errs = page("world/hq.html?oly-tier=lite")
        pg.wait_for_function("() => window.OlyHQ && window.OlyHQ.ready", timeout=20000)
        lab = pg.evaluate(LABELS)
        check("b. HQ City: the 6 labels are the world model's numbers (Wall +$173, Vault $1,025, Brain 6, Archive 199, Reactor 4, Portal 11)",
              all(lab.get(k, "").startswith(v) for k, v in WANT.items()), lab)
        geo = pg.evaluate("() => [[...document.querySelectorAll('.hq-tag, .hq-btn, .hq-stat')].filter((b) => { const r = b.getBoundingClientRect(); return r.width && (r.width < 43.5 || r.height < 43.5); }).map((b) => b.className + ' ' + (b.dataset.place || '')),"
                          " document.documentElement.scrollWidth <= innerWidth + 1, document.querySelector('#hqStatus').textContent]")
        check("b. HQ City: every label / button >= 44 px, no sideways scroll, the status line from the PC report", not geo[0] and geo[1] and geo[2].startswith("Bots"), geo)
        pg.click('.hq-tag[data-place="titan"]')
        pg.wait_for_selector("#hqRoom:not([hidden])", timeout=5000)
        wall = pg.evaluate("() => [location.hash, [...document.querySelectorAll('.hq-scr b')].map((b) => b.textContent), document.querySelector('#hqRoomH').textContent, document.querySelector('.hq-enter').getAttribute('href')]")
        check("b. the Wall room: each real account's $ today on its own screen (+$213, -$40), the bots + the market on the big ones, its door = the trading floor (#screens)",
              wall[0] == "#screens" and "+$213" in wall[1] and "-$40" in wall[1] and len(wall[1]) == 8 and wall[3] == "../nq/", wall)
        pg.keyboard.press("Escape")
        pg.wait_for_selector("#hqRoom", state="hidden", timeout=5000)
        check("b. Escape / back leaves the room (no #hash left)", pg.evaluate("location.hash") == "", pg.evaluate("location.hash"))
        pg.click('.hq-tag[data-place="prometheus"]')
        pg.wait_for_selector("#hqRoom:not([hidden])", timeout=5000)
        br_ = pg.evaluate("() => [document.querySelectorAll('#hqRPanel .hq-feed li').length, document.querySelector('#hqRoom').textContent]")
        check("b. the Brain room: the bots' own thoughts (5 newest of 6), never the hidden bot's", br_[0] == 5 and "SAMPLE-HIDDEN-BOT" not in br_[1], br_[0])
        pg.keyboard.press("Escape"); pg.wait_for_selector("#hqRoom", state="hidden", timeout=5000)
        pg.click('.hq-tag[data-place="aegis"]')
        pg.wait_for_selector("#hqRoom:not([hidden])", timeout=5000)
        pg.wait_for_timeout(300)
        vault = pg.evaluate("() => [...document.querySelectorAll('#hqRPanel .hq-cell b, #hqRPanel .hq-big')].map((b) => b.textContent)")
        check("b. the Vault: paid / spent / net from money/truth.json ($0, $91.80, -$91.80) + the room left ($1,025)", vault[:4] == ["$0", "$91.80", "-$91.80", "$1,025"], vault)
        check("b. no page error on HQ City", not errs, errs[:3])
        ctx.close()

        # b. no data at all: every number waits
        ctx, pg, errs = page("world/hq.html?oly-tier=lite", data="none")
        pg.wait_for_function("() => window.OlyHQ && window.OlyHQ.ready", timeout=20000)
        lab = pg.evaluate("() => [...document.querySelectorAll('.hq-tag .hq-v')].map((v) => [v.textContent, v.hasAttribute('data-wait')])")
        dock = pg.evaluate("() => [...document.querySelectorAll('.hq-stat b')].map((b) => b.textContent)")
        check("b. no data: every label says it waits (no number), the dock too; the Portal still counts its doors",
              sum(1 for t, wt in lab if wt) == 5 and all(re.search(r"waiting|no fresh", t) for t, wt in lab if wt) and dock[:2] == ["waiting for data", "waiting for data"], (lab, dock))
        ctx.close()

        # c. Money Truth wears the hall
        if os.path.isfile(os.path.join(WEB, "business", "truth.html")) and "truth-art.css" in read("business/truth.html"):
            ctx, pg, errs = page("business/truth.html")
            pg.wait_for_timeout(1200)
            mt = pg.evaluate("() => [[...document.querySelectorAll('.mt-card')].map((c) => getComputedStyle(c, '::before').backgroundImage.includes('money_hall.webp')), getComputedStyle(document.body, '::before').backgroundImage.includes('money_hall.webp'), document.documentElement.scrollWidth <= innerWidth + 1]")
            check("c. Money Truth: the hall behind the page, each of the four boxes with its vault, no sideways scroll", len(mt[0]) == 4 and all(mt[0]) and mt[1] and mt[2], mt)
            ctx.close()
        else:
            check("c. Money Truth page (helper B's business/truth.html) carries truth-art.css", False, "business/truth.html missing or not skinned")

        # d. Home: the hero opens HQ City, the pill says what it knows, the group pictures load
        ctx, pg, errs = page("gate/index.html?oly-tier=lite&mode=terminal", data="none")
        pg.wait_for_function("() => window.GATE_ART && window.GATE_ART.ready", timeout=30000)
        pg.evaluate("async () => { for (let y = 0; y < document.documentElement.scrollHeight; y += 500) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 40)); } scrollTo(0, 0); }")
        pg.wait_for_timeout(800)
        home = pg.evaluate("() => [(document.querySelector('a.ga-herolink') || {}).href && document.querySelector('a.ga-herolink').href.replace(location.origin, ''), document.querySelector('#gaPillT').textContent,"
                           " [...document.querySelectorAll('img.ga-tile')].map((i) => i.complete && i.naturalWidth > 0)]")
        check("d. Home: the hero opens HQ City (world/hq.html), the pill waits for data with no PC report, the 8 group pictures load",
              home[0] == "/world/hq.html" and home[1].startswith("Bots: waiting for data") and len(home[2]) == 8 and all(home[2]), home)
        ctx.close()
        br.close()
    srv.shutdown()


def main():
    test_static()
    if "--static" not in sys.argv:
        test_browser()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
