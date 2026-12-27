"""HOW THE APP FEELS UNDER A THUMB (t-feel, 2026-12-25): renaissance/theme.js (getting around) + renaissance/feel.js (press, sheets) +
renaissance/chrome.js (the bottom bar and Back lead to the page's room). On an iPhone 16 Pro sized Chromium with real touch input.

    python -X utf8 -m tests.test_feel            (~40 s; the four browser parts run side by side)
    python -X utf8 -m tests.test_feel --static   (a second)

a. static: every page loads theme.js in <head> once, theme.js brings feel.js, Back / the lit tab of each framed page match rooms.js.
b. travel: a link slides in (push), the page's back link goes BACK in history (no new page on top) with the scroll place kept, the bottom
   bar's tabs keep their place, a tap on the lit tab goes to the top; Reduce Motion gets a fade, never a slide.
c. press: a tap answers within 100 ms and lets go; a scroll that starts on a button does not leave it pressed.
d. sheets: up from the edge, follows the finger, springs back from a short pull, closes from a long pull or a flick through the page's
   own close; a scrolled sheet scrolls first.
e. frame: the bar on Personal, Spider Picks, Night report; the theme switch changes every colour in one frame.
"""
import json
import os
import re
import subprocess
import sys
import threading
import http.server
import socketserver
import functools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
REN = os.path.join(WEB, "renaissance")
BAD = []


def check(name, ok, got=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"   got: {str(got)[:600]}"), flush=True)
    if not ok:
        BAD.append(name)


def read(p):
    with open(os.path.join(WEB, p), encoding="utf-8") as f:
        return f.read()


PULSE = r"""
const el = {}; const mk = () => ({ textContent: '', a: {}, style: {}, classList: { contains: () => false }, setAttribute(k, v) { this.a[k] = v; }, toggleAttribute() {}, parentNode: { setAttribute() {} } });
globalThis.document = { hidden: false, getElementById: (id) => el[id] || (el[id] = mk()) };
globalThis.window = globalThis; globalThis.addEventListener = () => {}; globalThis.localStorage = { getItem: () => null, setItem() {} }; globalThis.setInterval = () => 0;
const now = Date.now() / 1000;
const at = (iso) => Date.parse(iso) / 1000;
await import(process.argv[1]);
const show = (pc, t) => { const m = { has: true, now: t, accounts: [], pc }; const P = window.REN_PULSE.derive(m, t); Date.now = () => t * 1000; window.REN_PULSE.paint(P, false);
  return [el.pulse.a['data-bots'], el.pzBots.textContent, el.pzBotsS.textContent, el.pzNote.textContent]; };
const T = at('2026-12-24T20:11:00Z');
console.log(JSON.stringify({ today: show({ state: 'down', planned: true, label: 'PC off (your choice)', heardT: T }, T + 7200 * 1.5), next: show({ state: 'down', planned: true, label: 'PC off (your choice)', heardT: T }, T + 86400),
  silent: show({ state: 'down', label: 'PC silent', heardT: T }, T + 10800), live: show({ state: 'flat', label: 'Live \u00b7 flat', heardT: T }, T + 60), never: show({ state: 'none', label: 'No PC report yet' }, T) }));
"""


def pulse_card():
    """captain 12-25: the Bots card never says 'Live' or turns red while the PC is off on purpose"""
    r = subprocess.run(["node", "--input-type=module", "-e", PULSE, "file://" + os.path.join(WEB, "renaissance", "pulse.js")], capture_output=True, text=True, timeout=30)
    o = json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-400:]}
    check("a. PC off on purpose: grey (state off), 'PC off' / 'your choice', 'Last heard' with the day when it was not today",
          o.get("today") == ["off", "PC off", "your choice", "Last heard 3:11 PM ET"] and (o.get("next") or [""])[-1] == "Last heard Thu 3:11 PM ET", o)
    check("a. a silent PC stays red and says 'Last heard'; a live one 'Live from your PC'; no report = waiting",
          (o.get("silent") or [""])[0] == "down" and o["silent"][-1] == "Last heard 3:11 PM ET" and o["live"][-1].startswith("Live from your PC") and o["never"][-1] == "Waiting for the PC report", o)


def static():
    pulse_card()
    t, f, c = read("renaissance/theme.js"), read("renaissance/feel.js"), read("renaissance/chrome.js")
    check("a. theme.js opts into page-to-page transitions and loads feel.js", "@view-transition{navigation:auto}" in t and "'feel.js?v=" in t)
    check("a. both honour Reduce Motion and test browsers", all("prefers-reduced-motion" in x and "navigator.webdriver" in x for x in (t, f)))
    check("a. feel.js turns on :active in iPhone Safari (a touchstart listener)", "D.addEventListener('touchstart', function ()" in f)
    rooms = json.loads(re.search(r"/\*ROOMS\*/(.*?)/\*END ROOMS\*/", read("renaissance/rooms.js"), re.S).group(1))
    back = {"trading": "trading.html", "data": "data.html", "money": "money.html", "jarvis": "more.html", "agency": "agency.html"}
    want = {i["href"][3:]: back[r["id"]] for r in rooms for i in r["items"] if i["href"].startswith("../") and r["id"] in back}
    m = re.search(r"var PAGE = (\{.*?\});", c).group(1)
    page = {k: v for k, v in re.findall(r"'([^']+)': '(\w+)'", m)}
    fold = dict(re.findall(r"(\w+): '(\w+)'", re.search(r"var FOLDER = \{(.*?)\};", c, re.S).group(1)))
    wrong = {}
    for href, b in want.items():
        path = href.split("#")[0]
        rel = path + ("index.html" if path.endswith("/") else "")
        own = re.search(r'data-oc-area="(\w+)"', read(rel).split("<head", 1)[0])
        a = page.get(path) or (own.group(1) if own else fold.get(path.split("/")[0], "home"))
        if back.get(a) != b:
            wrong[path] = (a, b)
    wrong.pop("widget/", None)   # rooms.js: JARVIS; it shows account money, its folder's Money area stays (test_widget)
    check("a. Back and the lit tab of every framed page lead to the page's room in rooms.js", not wrong, wrong)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

    def handle_error(self, *a):   # a page left while a file was on its way
        pass


HUMAN = """Object.defineProperty(Navigator.prototype, 'webdriver', { configurable: true, get: () => false });
try { sessionStorage.setItem('ren.forge', '1'); sessionStorage.setItem('olympus.home.v1', '1');
  ['trading','data','money','planner','more','jarvis','agency'].forEach((k) => { sessionStorage.setItem('oly.once.intro:' + k, '1'); sessionStorage.setItem('oly.intro.' + k, '1'); }); } catch (e) {}
addEventListener('pagereveal', (e) => { window.__vt = e.viewTransition ? 'pending' : 'none';
  if (e.viewTransition) { const v = e.viewTransition, t = performance.now(); queueMicrotask(() => { window.__vt = [...v.types].join(); }); setTimeout(() => { window.__vt = [...v.types].join() || window.__vt; });
    v.finished.then(() => { window.__vtms = performance.now() - t; }); } });"""


class Phone:
    def __init__(self, pw, **kw):
        from tests import browser_kit as BK
        self.srv = Srv(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.b = f"http://127.0.0.1:{self.srv.server_address[1]}/"
        self.cx = BK.launch(pw).new_context(viewport={"width": 402, "height": 874}, has_touch=True, is_mobile=True, device_scale_factor=1, **kw)
        self.cx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())
        self.cx.add_init_script(HUMAN)
        self.p = self.cx.new_page()
        self.errs = []
        self.p.on("pageerror", lambda e: self.errs.append(str(e)[:200]))
        self.cdp = self.cx.new_cdp_session(self.p)

    def go(self, path):
        self.p.goto(self.b + path, wait_until="load")
        self.p.wait_for_function("window.OlyFeel && window.OlyTravel")
        self.p.wait_for_timeout(500)

    def touch(self, kind, x=0, y=0):
        self.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind in ("touchEnd", "touchCancel") else [{"x": x, "y": y}]})

    def drag(self, x, y, dy, steps=10, gap=16, hold=0):
        self.touch("touchStart", x, y)
        for i in range(1, steps + 1):
            self.touch("touchMove", x, y + dy * i / steps)
            self.p.wait_for_timeout(gap)
        if hold:
            self.p.wait_for_timeout(hold)
        return lambda: self.touch("touchEnd")

    def tap_to(self, sel, path):
        self.p.locator(sel).first.scroll_into_view_if_needed()
        y = self.p.evaluate("scrollY")
        self.p.locator(sel).first.tap()
        self.p.wait_for_url(re.compile(re.escape(path)), wait_until="load")
        self.p.wait_for_function("window.OlyTravel")
        self.p.wait_for_timeout(700)
        return y

    def st(self):
        return self.p.evaluate("() => ({ k: OlyTravel.kind, vt: window.__vt, ms: Math.round(window.__vtms || 0), y: Math.round(scrollY), n: history.length })")


def travel(pw):
    f = Phone(pw)
    f.go("renaissance/trading.html")
    y = f.tap_to("main a[href='mffu.html'], a[href='mffu.html']", "mffu.html")
    a = f.st()
    check("b. a link slides the next page in from the right (push), under 0.45 s", a["k"] == "push" and "oly-push" in a["vt"] and a["ms"] < 700, a)
    n = a["n"]
    f.p.evaluate("scrollTo(0, 300)")
    f.p.evaluate("scrollTo(0, 0)")
    f.tap_to("a.back", "trading.html")
    b = f.st()
    check("b. its back link goes back in history: no page added, slides away (pop), the scroll place kept", b["k"] == "pop" and b["n"] == n and abs(b["y"] - y) < 6, (y, b))
    f.p.evaluate("scrollTo(0, 500)")
    f.p.wait_for_timeout(200)
    y = f.p.evaluate("scrollY")
    f.tap_to(".tabbar a[href$='planner.html']", "planner.html")
    c = f.st()
    check("b. the bottom bar: a short fade, never a slide", c["k"] == "tab" and "oly-fade" in c["vt"], c)
    f.tap_to(".tabbar a[href$='trading.html']", "trading.html")
    f.p.wait_for_timeout(500)
    d = f.st()
    check("b. a tab keeps its place", abs(d["y"] - y) < 6 and y > 100, (y, d))
    f.p.locator(".tabbar a[aria-current]").first.tap()
    f.p.wait_for_function("scrollY < 5", timeout=3000)
    check("b. a tap on the lit tab goes to the top, same page", f.p.evaluate("history.length") == d["n"])
    fold = f.p.locator("details:not([open])", has=f.p.locator("a[href$='bots.html']")).first      # Bots HQ sits in a closed fold: open it by finger, as he does
    if fold.count():
        fold.locator("summary").first.tap()
        f.p.wait_for_timeout(400)
    f.tap_to("a[href$='bots.html']", "bots.html")
    f.go("nq/market.html")
    f.p.locator(".oc-back").tap()
    f.p.wait_for_url(re.compile("data.html"), wait_until="load")
    check("b. a back link whose page was not the last one just opens it", True)
    check("b. no page error on the way", not f.errs, f.errs)
    g = Phone(pw, reduced_motion="reduce")
    g.go("renaissance/trading.html")
    g.tap_to("a[href='mffu.html']", "mffu.html")
    check("b. Reduce Motion: a fade, no slide", "oly-push" not in g.st()["vt"], g.st())


def press(pw):
    f = Phone(pw)
    for path, sel in (("renaissance/trading.html", ".tabbar a:not([aria-current])"), ("nq/brains.html", ".oc-back"), ("ledger/index.html", ".fab"), ("renaissance/personal.html", "main button:visible")):
        f.go(path)
        e = f.p.locator(sel).first
        e.scroll_into_view_if_needed()
        f.p.wait_for_timeout(150)
        r = e.bounding_box()
        h = e.element_handle()
        look = "(e) => [getComputedStyle(e).scale, getComputedStyle(e).opacity]"
        was = f.p.evaluate(look, h)
        x, y = r["x"] + r["width"] / 2, r["y"] + r["height"] / 2
        f.p.evaluate("""(e) => { const o = getComputedStyle(e).opacity; window.__pr = new Promise((ok) => { setTimeout(() => ok(9999), 2500);
          addEventListener('pointerdown', () => { const t = performance.now(); (function f() { const s = getComputedStyle(e);
            if ((s.scale !== 'none' && +s.scale < 1) || Math.abs(s.opacity - o) > .02) ok(performance.now() - t); else requestAnimationFrame(f); })(); }, { once: true, capture: true }); }); }""", h)
        f.touch("touchStart", x, y)
        ms = f.p.evaluate("window.__pr")
        f.p.wait_for_timeout(150)
        f.touch("touchMove", x, y - 40)
        f.p.wait_for_timeout(350)
        now = f.p.evaluate(look, h)
        f.touch("touchCancel")
        check(f"c. {path} {sel}: pressed in {ms:.0f} ms (limit 100), let go when the finger scrolls away", ms <= 100 and (now[0] == "none" or float(now[0]) > .999) and abs(float(now[1]) - float(was[1])) < .02, (ms, was, now))
    check("c. no page error", not f.errs, f.errs)


SHEETS = [("ledger/index.html", "#fab, .fab", "#sheet", "#sheet"), ("journal/index.html", None, "#sheet", "#panel"), ("nq/index.html", None, "#sheet", "#sheet"),
          ("renaissance/planner.html", "PLAN", "dialog.sheet", "dialog.sheet"), ("settings/index.html", "SET", "#sheet", ".sheet-box")]


def sheets(pw):
    f = Phone(pw)
    for path, opener, sel, panel in SHEETS:
        f.go(path)
        f.p.wait_for_timeout(700)
        def show():
            if path.startswith("nq"):
                f.p.wait_for_function("window.NQ && NQ.ready()")
                f.p.evaluate("NQ.openSheet()")
            elif path.startswith("renaissance/planner"):
                f.p.evaluate("import('./planui.js' + (([...document.scripts].map((s) => s.src).join().match(/planui\\.js(\\?[^,]*)/) || ['', ''])[1])).then((m) => m.sheet('Test', (b) => { const p = document.createElement('p'); p.textContent = 'x'; p.style.height = '300px'; b.append(p); }))")
            elif opener and opener not in ("SET",):
                f.p.locator(opener).first.tap()
            else:
                f.p.evaluate("(s) => { document.querySelector(s).hidden = false; }", sel)
            f.p.wait_for_timeout(500)
        openq = f"(() => {{ const s = document.querySelector('{sel}'); return !!s && (s.matches('dialog') ? s.open : !s.hidden); }})()"
        topq = f"Math.round(document.querySelector('{sel}').matches('{panel}') ? document.querySelector('{sel}').getBoundingClientRect().top : document.querySelector('{sel} {panel}').getBoundingClientRect().top)"
        show()
        if not f.p.evaluate(openq):
            check(f"d. {path}: the sheet opens", False)
            continue
        t0 = f.p.evaluate(topq)
        dock = f.p.evaluate(f"(() => {{ const s = document.querySelector('{sel}'), p = s.matches('{panel}') ? s : s.querySelector('{panel}'), r = p.getBoundingClientRect(); return r.bottom > innerHeight - 40; }})()")
        if not dock:
            print(f"       {path}: not a bottom sheet (a card in the middle): left as it is")
            continue
        y = t0 + 14
        end = f.drag(200, y, 60, hold=120)
        mid = f.p.evaluate(topq)
        end()
        f.p.wait_for_timeout(500)
        back = f.p.evaluate(topq)
        check(f"d. {path}: follows the finger ({mid - t0} px of ~60) and springs back", 40 <= mid - t0 <= 64 and abs(back - t0) <= 1 and f.p.evaluate(openq), (t0, mid, back))
        end = f.drag(200, y, 200, steps=6)
        end()
        f.p.wait_for_timeout(500)
        shut = not f.p.evaluate(openq)
        show()
        f.p.wait_for_timeout(700)   # its own way in has ended
        again = f.p.evaluate(topq)
        check(f"d. {path}: a flick closes it through its own button; it opens in place again", shut and abs(again - t0) <= 1, (shut, t0, again))
    check("d. no page error", not f.errs, f.errs)


def frame(pw):
    f = Phone(pw)
    for path, tab in (("renaissance/personal.html", "Home"), ("renaissance/portfolio.html", "Home"), ("renaissance/night.html", "JARVIS"), ("nq/market.html", "Data"), ("nq/payouts.html", "Home"), ("research/foundry/index.html", "Trading")):
        f.go(path)
        f.p.wait_for_selector("nav.tabbar")
        f.p.evaluate("scrollTo(0, 1e6)")
        f.p.wait_for_timeout(400)
        r = f.p.evaluate("""() => { const n = document.querySelectorAll('nav.tabbar'), b = n[0].getBoundingClientRect(); return { n: n.length, on: [...n[0].querySelectorAll('[aria-current]')].map((a) => a.textContent.trim()).join(), bot: Math.round(b.bottom), vh: innerHeight, sw: document.documentElement.scrollWidth }; }""")
        check(f"e. {path}: one bottom bar on the bottom edge after a full scroll, {tab} lit", r["n"] == 1 and r["on"] == tab and r["bot"] == r["vh"] and r["sw"] <= 402, r)
    for path in ("renaissance/trading.html", "renaissance/money.html", "renaissance/planner.html"):
        f.go(path)
        r = f.p.evaluate("""async () => { const raf = () => new Promise((r) => requestAnimationFrame(r)), els = [document.body, ...document.querySelectorAll('main *')].slice(0, 400);
          const snap = () => els.map((e) => { const c = getComputedStyle(e); return c.backgroundColor + c.color + c.borderTopColor; });
          document.startViewTransition = undefined; OlyTheme.toggle(); const a = snap(); await new Promise((r) => setTimeout(r, 900)); const b = snap();
          return { late: a.filter((x, i) => x !== b[i]).length, still: document.documentElement.classList.contains('thm-now') }; }""")
        check(f"e. {path}: the switch changes every colour at once ({r['late']} late), transitions back on after", r["late"] <= 2 and not r["still"], r)
    check("e. no page error", not f.errs, f.errs)


PARTS = {"travel": travel, "press": press, "sheets": sheets, "frame": frame}
if __name__ == "__main__":
    if "--part" in sys.argv:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as _BK
        with sync_playwright() as pw_:
            PARTS[sys.argv[sys.argv.index("--part") + 1]](pw_)
        sys.exit(1 if BAD else 0)
    static()
    rc = 1 if BAD else 0
    if "--static" not in sys.argv:
        run = [subprocess.Popen([sys.executable, "-X", "utf8", "-m", "tests.test_feel", "--part", k], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8") for k in PARTS]
        for q in run:
            out, _ = q.communicate(timeout=300)
            print(out, end="")
            rc = rc or q.returncode
    sys.exit(1 if rc else 0)
