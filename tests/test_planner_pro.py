"""THE PLANNER, executive look + light / dark switch (night-planner 2026-12-13, owner: "the planner I want built to be more professional for me
to access. With a way to change between light and dark themes on that dashboard."): renaissance/planner.html + plan.css + planner.js + planui.js.

    python -X utf8 -m tests.test_planner_pro            (about 1 min; no network: every request off the local port is aborted)
    PLANNER_SHOTS=<dir> python -X utf8 -m tests.test_planner_pro      also saves Today in dark and light (top + scrolled), 390x844 @2x

a. static: the theme is set by an inline head script BEFORE the first paint (key ren.planner.theme, default dark, storage only inside try,
   the status-bar colour follows); a sun / moon toggle in the Planner header (44 px, aria-pressed); plan.css: OLYMPUS NIGHT is the default
   (black, #16131e cards, violet outlines, gold, mint) and a designed light theme on :root[data-theme="light"]; every text token of both
   themes >= 4.5:1 on the page, card and inset backgrounds; no text faded with opacity; only planui.js touches storage.
b. Chromium 390x844 (New York time, the clock pinned to noon, FIXTURE entries + a FIXTURE PC report): a new phone opens dark, the theme is
   on <html> before <body> exists and before the first frame (no flash); the toggle switches at once, is remembered across a reload and back;
   private mode (storage throws) still opens dark and the toggle still works for the visit; My day's Theme row follows; Today starts with the
   four glance tiles (due, next, the bots' hours in ET, the payout line) and a 7-day list; then in BOTH themes, on every view and the sheets:
   0 page errors, no sideways scroll, every tap >= 44 px, every visible text >= 4.5:1 on what is behind it (gradients: the worst stop).
"""
from __future__ import annotations

import datetime as D
import functools
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
REN = os.path.join(AK.WEB, "renaissance")
TZ = "America/New_York"
KEY = "ren.planner.theme"
BG = {"dark": (0, 0, 0), "light": (246, 244, 250)}


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------------------------------------ colours (WCAG 2.x)
def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def lum(c):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= .03928 else (((v / 255) + .055) / 1.055) ** 2.4  # noqa: E731
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])


def ratio(a, b):
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def tokens(block):
    return {k: v.strip() for k, v in re.findall(r"--([\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b", block)}


def static():
    h = read("planner.html")
    head = h[:h.find("</head>")]
    m = re.search(r"<script>(\(function \(\) \{.*?)</script>", head, re.S)
    js = m.group(1) if m else ""
    check("a. planner.html: an inline head script (not a module, not deferred) sets <html data-theme> before the first paint, from "
          "'ren.planner.theme' read inside try, default dark, 'auto' follows the phone, and sets the status-bar colour",
          m and "try { var s = localStorage.getItem('ren.planner.theme')" in js and "var p = 'dark'" in js and "setAttribute('data-theme', t)" in js
          and "prefers-color-scheme: light" in js and "theme-color" in js and head.find('name="theme-color"') < m.start() and '<meta name="theme-color" content="#000000">' in head,
          js[:300])
    btn = re.search(r'<button[^>]*id="themeBtn"[^>]*>.*?</button>', h, re.S)
    b = btn.group(0) if btn else ""
    check("a. the Planner header has the sun / moon toggle: a button with aria-label, aria-pressed, a title, both icons, next to My day",
          btn and h.find('<header class="top">') < btn.start() < h.find("</header>") and 'aria-label="Dark theme"' in b and 'aria-pressed="true"' in b
          and 'class="i-moon"' in b and 'class="i-sun"' in b and "title=" in b and 'id="setBtn"' in h[btn.end():h.find("</header>")], b[:200])
    css = read("plan.css")
    dark = re.search(r"\nbody\.pl \{(.*?)\n\}", css, re.S)
    light = re.search(r'\n:root\[data-theme="light"\] body\.pl \{(.*?)\n\}', css, re.S)
    dk, lt = tokens(dark.group(1) if dark else ""), tokens(light.group(1) if light else "")
    check("a. plan.css: OLYMPUS NIGHT is the default (body.pl): black page, #16131e cards, violet outlines #3e255e / #4d2e76, glow #9d59ee, gold #f1c14b, mint #77db89",
          dk.get("bg") == "#000000" and dk.get("surface") == "#16131e" and dk.get("line") == "#3e255e" and dk.get("line2") == "#4d2e76"
          and dk.get("glow") == "#9d59ee" and dk.get("gold") == "#f1c14b" and dk.get("mint") == "#77db89", dk)
    check("a. plan.css: a designed light theme on :root[data-theme=\"light\"] (lavender page #f6f4fa, white cards, #d9cfee outlines, ink #17131f, gold + mint darkened)",
          lt.get("bg") == "#f6f4fa" and lt.get("surface") == "#ffffff" and lt.get("line") == "#d9cfee" and lt.get("text") == "#17131f"
          and lt.get("gold") and ratio(hexrgb(lt["gold"]), (255, 255, 255)) >= 4.5 and lt.get("mint") and ratio(hexrgb(lt["mint"]), (255, 255, 255)) >= 4.5, lt)
    low = []
    for name, t in (("dark", dk), ("light", lt)):
        for ink in ("text", "muted", "faint", "accent", "p1", "p2", "p3", "ok", "violet", "tab-off", "tab-on"):
            for base in ("bg", "surface", "surface2", "sage-pale", "sage-soft"):
                if ink in t and base in t and ratio(hexrgb(t[ink]), hexrgb(t[base])) < 4.5:
                    low.append((name, ink, base, round(ratio(hexrgb(t[ink]), hexrgb(t[base])), 2)))
        for c in ("c-work", "c-business", "c-personal", "c-fitness", "c-trading", "c-economic", "c-deadlines"):
            if ratio(hexrgb(t[c]), hexrgb(t["surface"])) < 3:
                low.append((name, c, "surface (3:1 for a colour bar)", round(ratio(hexrgb(t[c]), hexrgb(t["surface"])), 2)))
        if ratio(hexrgb(t["on-deep"]), hexrgb(t["deep"])) < 4.5 or ratio(hexrgb(t["on-sage"]), hexrgb(t["sage"])) < 4.5:
            low.append((name, "on-deep / on-sage", "deep / sage"))
    check("a. plan.css: every text token of BOTH themes (text, muted, faint, gold accent, priorities, ok, tab bar) >= 4.5:1 on the page, card and inset backgrounds; "
          "the primary button ink >= 4.5:1; calendar colour bars >= 3:1", not low and len(dk) > 30 and len(lt) > 30, low[:6])
    check("a. plan.css: no text faded with opacity (past items, pill counts and calendar items use muted ink instead)",
          not re.search(r"\.(it\.past|pills button \.n|ev\.dim|ag\.dim)\s*\{[^}]*opacity", css) and "opacity = '.55'" not in read("plancal.js") and "opacity = '.6'" not in read("plancal.js"))
    ui, pj = read("planui.js"), read("planner.js")
    check("a. storage: the theme key lives in planui.js (THEME_KEY 'ren.planner.theme', read / written through the try-wrapped lsGet / lsSet, an in-memory "
          "fallback for private mode); planner.js never touches localStorage; the toggle and My day's Theme row both use it",
          "THEME_KEY = 'ren.planner.theme'" in ui and len(re.findall(r"localStorage\.", ui)) == 2 and "localStorage." not in pj and "themeMem" in ui
          and "toggleTheme" in pj and "$('themeBtn').addEventListener('click', toggleTheme)" in pj and "themePref(), (v) => { setThemePref(v)" in pj)


# ------------------------------------------------------------------------------------------------ browser
FIRST = """(() => { const out = { atBody: null, atFrame: null, bgFrame: null };
  const grab = () => { if (out.atBody === null && document.body) out.atBody = document.documentElement.getAttribute('data-theme'); };
  try { new MutationObserver(grab).observe(document, { childList: true, subtree: true }); } catch (e) {}
  requestAnimationFrame(() => { if (!document.documentElement) return; grab(); out.atFrame = document.documentElement.getAttribute('data-theme'); out.bgFrame = document.body ? getComputedStyle(document.body).backgroundColor : null; });
  window.__first = out; })();"""
PRIVATE = """(() => { try { Object.defineProperty(window, 'localStorage', { configurable: true, get() { throw new DOMException('The operation is insecure.', 'SecurityError'); } }); } catch (e) {} })();"""

CONTRAST = r"""() => {
  const parse = (s) => {
    if (!s) return null; s = s.trim(); if (s === 'transparent') return [0, 0, 0, 0];
    const al = (x) => (x == null ? 1 : x.endsWith('%') ? parseFloat(x) / 100 : parseFloat(x));
    let m = s.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/); if (m) return [+m[1], +m[2], +m[3], al(m[4])];
    m = s.match(/^color\(srgb\s+([-\d.e]+)\s+([-\d.e]+)\s+([-\d.e]+)(?:\s*\/\s*([\d.]+%?))?\s*\)$/); if (m) return [m[1] * 255, m[2] * 255, m[3] * 255, al(m[4])];
    return null;
  };
  const stops = (img) => (img.match(/rgba?\([^)]*\)|color\(srgb[^)]*\)|\btransparent\b/g) || []).map(parse).filter(Boolean);
  const over = (f, b) => [0, 1, 2].map((i) => f[i] * f[3] + b[i] * (1 - f[3])).concat(1);
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const cr = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const memo = new Map();
  function backs(e) {
    if (memo.has(e)) return memo.get(e);
    const layers = [];
    for (let n = e; n && n.nodeType === 1; n = n.parentElement) {
      const cs = getComputedStyle(n), c = parse(cs.backgroundColor), g = cs.backgroundImage && cs.backgroundImage !== 'none' ? stops(cs.backgroundImage) : [];
      if ((c && c[3] > 0) || g.length) layers.push({ c: c && c[3] > 0 ? c : null, g });
      if (c && c[3] >= 0.999) break;
    }
    let cands = [[255, 255, 255, 1]];
    for (let i = layers.length - 1; i >= 0; i--) {
      const L = layers[i]; let nx = L.c ? cands.map((b) => over(L.c, b)) : cands;
      if (L.g.length) { const o = []; for (const b of nx) for (const s of L.g) o.push(over(s, b)); nx = o; }
      cands = nx.slice(0, 32);
    }
    memo.set(e, cands); return cands;
  }
  const bad = []; let n = 0;
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, { acceptNode: (t) => (t.nodeValue.trim() ? 1 : 3) });
  for (let t = tw.nextNode(); t; t = tw.nextNode()) {
    const e = t.parentElement; if (!e || e.closest('script, style, noscript, option')) continue;
    const r = document.createRange(); r.selectNodeContents(t); const R = r.getBoundingClientRect(); if (R.width < 1 || R.height < 1) continue;
    const cs = getComputedStyle(e); if (cs.visibility === 'hidden') continue;
    if (e.closest(':disabled, [disabled], [aria-disabled="true"]')) continue;          // WCAG 1.4.3: inactive controls are exempt
    let op = 1; for (let x = e; x && x.nodeType === 1; x = x.parentElement) op *= parseFloat(getComputedStyle(x).opacity);
    const f0 = parse(cs.color); if (!f0) continue;
    const fg = [f0[0], f0[1], f0[2], f0[3] * op];
    let worst = 99, on = null;
    for (const b of backs(e)) { const k = cr(over(fg, b), b); if (k < worst) { worst = k; on = b; } }
    n++;
    if (worst < 4.5) bad.push(`${t.nodeValue.trim().slice(0, 30)} [${(e.className && e.className.baseVal == null ? e.className : e.tagName) || e.tagName}] ${worst.toFixed(2)} ${cs.color} on rgb(${on.slice(0, 3).map(Math.round).join(',')})`);
  }
  return { n, bad };
}"""


def ny_noon():
    return D.datetime.combine(D.datetime.now(ZoneInfo(TZ)).date(), D.time(12, 0), tzinfo=ZoneInfo(TZ))


def browser():
    from tests import test_ascend_planner as TP   # the FIXTURE plan (tasks, events, goals, habits) and news
    from tests import test_ascend_bots as TB      # a FIXTURE PC report (Zlarior 50K + ATLAS funded, their entry windows)
    noon = ny_noon()
    lite = TB.fixtures(int(noon.timestamp()) - 60)[0]
    home = {"board": lite["board"], "live": {"pc": {"t": lite["t"]}}}
    srv, origin = AK.serve(overrides={"/home.json": json.dumps(home), "/nq/news_week.json": TP.news(), "/money/truth.json": None, "/business/decisions.json": None})
    feed = TB.ndjson(lite)
    shots = os.environ.get("PLANNER_SHOTS")
    S = TP.seed()
    try:
        with AK.browser() as br:
            _ctx = functools.partial(br.new_context, timezone_id=TZ, locale="en-US")
            pin = {"on": True}

            def _pinned(*a, **k):
                c = _ctx(*a, **k)
                if pin["on"]:          # the views: noon New York, so the schedule means the same whenever the suite runs
                    c.clock.install(time=noon)
                return c
            br.new_context = _pinned

            def page(storage=None, init=None, first=False):
                pin["on"] = not first  # the first-frame checks need the real requestAnimationFrame (the fake clock replaces it)
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, storage=storage, mock={TB.TOPIC: feed})
                if init:
                    ctx.add_init_script(init)
                if first:
                    ctx.add_init_script(FIRST)
                return ctx, p, errs, off

            def opened(p, view="today", reload=False):
                if reload:
                    p.reload(wait_until="load")
                else:
                    p.goto(f"{origin}/renaissance/planner.html#{view}", wait_until="load")
                p.wait_for_function("window.PLANNER && window.PLANNER.ready()", timeout=30000)
                p.wait_for_timeout(1200)
                p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")

            state = "() => ({ t: document.documentElement.getAttribute('data-theme'), pressed: document.getElementById('themeBtn').getAttribute('aria-pressed'), " \
                    "bg: getComputedStyle(document.body).backgroundColor, meta: document.querySelector('meta[name=theme-color]').content, first: window.__first, " \
                    "key: (() => { try { return localStorage.getItem('ren.planner.theme'); } catch (e) { return 'THROWS'; } })() })"
            rgb = lambda s: tuple(int(float(x)) for x in re.findall(r"[\d.]+", s)[:3])  # noqa: E731

            # 1. a new phone: dark before the first paint; the toggle; a reload keeps it; back to dark
            ctx, p, errs, off = page(storage=S, first=True)
            p.emulate_media(color_scheme="light")         # even a light iPhone opens the Planner dark (the owner's default)
            opened(p)
            s0 = p.evaluate(state)
            check("b. a new phone opens DARK (OLYMPUS NIGHT, black page) even with the phone in light mode; data-theme is on <html> before <body> exists and at the first frame (no flash); status bar #000; the toggle says dark (aria-pressed true)",
                  s0["t"] == "dark" and s0["first"]["atBody"] == "dark" and s0["first"]["atFrame"] == "dark" and rgb(s0["first"]["bgFrame"] or "") == BG["dark"]
                  and rgb(s0["bg"]) == BG["dark"] and s0["meta"] == "#000000" and s0["pressed"] == "true" and s0["key"] is None, s0)
            box = p.evaluate("() => { const r = document.getElementById('themeBtn').getBoundingClientRect(); return [r.width, r.height, r.top]; }")
            p.click("#themeBtn")
            p.wait_for_timeout(500)
            s1 = p.evaluate(state)
            check("b. tapping the sun / moon switches to LIGHT at once (lavender page, aria-pressed false, status bar #f6f4fa) and remembers it on this phone; the button is 44 x 44 in the header",
                  s1["t"] == "light" and rgb(s1["bg"]) == BG["light"] and s1["pressed"] == "false" and s1["meta"] == "#f6f4fa" and s1["key"] == "light"
                  and box[0] >= 44 and box[1] >= 44 and box[2] < 80, (s1, box))
            opened(p, reload=True)
            s2 = p.evaluate(state)
            check("b. a reload opens LIGHT straight away: the theme is on <html> before <body> and at the first frame, the first frame is already lavender (no dark flash)",
                  s2["t"] == "light" and s2["first"]["atBody"] == "light" and s2["first"]["atFrame"] == "light" and rgb(s2["first"]["bgFrame"] or "") == BG["light"] and s2["pressed"] == "false", s2)
            opened(p, "settings")
            seg = p.evaluate("() => [...document.querySelectorAll('[aria-label=Theme] button')].map((b) => b.textContent + ':' + b.getAttribute('aria-pressed'))")
            p.click("[aria-label=Theme] >> text=Like the phone")
            p.wait_for_timeout(400)
            s3 = p.evaluate(state)
            p.emulate_media(color_scheme="dark")
            p.wait_for_timeout(500)
            s4 = p.evaluate(state)
            p.click("[aria-label=Theme] >> text=Dark")
            p.wait_for_timeout(400)
            s5 = p.evaluate(state)
            check("b. My day's Theme row shows the same choice (Dark / Light / Like the phone); 'Like the phone' follows the phone live (light, then dark when the phone turns dark); 'Dark' stores dark",
                  seg == ["Dark:false", "Light:true", "Like the phone:false"] and s3["key"] == "auto" and s3["t"] == "light" and s4["t"] == "dark" and s5["key"] == "dark" and s5["t"] == "dark",
                  (seg, s3["t"], s4["t"], s5["key"]))
            pe = [x for x in errs if "Failed to load" not in x]
            check("b. switching themes: 0 page errors, only local requests (+ Google Fonts)", not pe and not [u for u in off if "fonts.g" not in u], (pe[:3], off[:3]))
            ctx.close()

            # 2. private mode: storage throws -> dark, and the toggle still works for this visit
            ctx, p, errs, off = page(init=PRIVATE, first=True)
            opened(p)
            a = p.evaluate(state)
            p.click("#themeBtn")
            p.wait_for_timeout(400)
            b = p.evaluate(state)
            pe = [x for x in errs if "Failed to load" not in x]
            check("b. private mode (every storage call throws): the Planner still opens dark, draws Today, and the toggle switches to light for this visit, 0 page errors",
                  a["key"] == "THROWS" and a["t"] == "dark" and b["t"] == "light" and b["pressed"] == "false" and not pe and "DUE TODAY" in p.inner_text("#view").upper(), (a, b, pe[:3]))
            ctx.close()

            # 3. Today at a glance + every view in both themes
            ctx, p, errs, off = page(storage=S)
            opened(p)
            g = p.evaluate("""() => [...document.querySelectorAll('.glance .kpi')].map((k) => ({ k: k.dataset.k, tag: k.tagName, href: k.getAttribute('href'), t: k.innerText.replace(/\\s+/g, ' '),
                h: Math.round(k.getBoundingClientRect().height), top: Math.round(k.getBoundingClientRect().top) }))""")
            first = p.evaluate("() => { const v = document.getElementById('view').firstElementChild; return v && v.className; }")
            txt = {x["k"]: x["t"] for x in g}
            check("b. Today opens with the glance: four tiles in a 2 x 2 grid above the fold (Due today with the overdue count, Next, the bots' hours in ET, the payout line), first in the view",
                  first == "glance" and [x["k"] for x in g] == ["due", "next", "bots", "money"] and all(x["h"] >= 44 and x["top"] < 844 for x in g)
                  and "DUE TODAY" in txt["due"].upper() and "overdue" in txt["due"] and "NEXT" in txt["next"].upper(), g)
            check("b. the bots tile reads the PC report: the entry windows in 12-hour ET ('Zlarior: next Thu 2:00 AM–3:30 PM', ATLAS's too) and opens Trading; the money tile: ATLAS $573 to its first payout, Zlarior $1,766 to pass, opens MFFU",
                  "BOTS · ET" in txt["bots"].upper() and "2:00 AM–3:30 PM" in txt["bots"] and "ATLAS: next Thu 9:30 AM–11:00 AM" in txt["bots"] and g[2]["href"] == "trading.html"
                  and "$573" in txt["money"] and "$1,766 to pass" in txt["money"] and g[3]["href"] == "mffu.html", (txt.get("bots"), txt.get("money")))
            up = p.evaluate("() => { const c = [...document.querySelectorAll('#view .card')].find((x) => /Next 7 days/.test(x.querySelector('h2') ? x.querySelector('h2').textContent : '')); return c ? c.innerText : ''; }")
            check("b. 'Next 7 days' lists what is coming (the FIXTURE jobs report as high-impact news, the FIXTURE gym task) with a Calendar button",
                  "FIXTURE jobs report" in up and "high-impact news" in up and "Calendar" in up, up[:300])
            p.click(".glance [data-k=due]")
            p.wait_for_timeout(700)
            check("b. tapping 'Due today' opens Tasks on the overdue list", p.evaluate("() => location.hash") == "#tasks" and "Overdue" in p.inner_text("#view"), p.evaluate("() => location.hash"))
            views = ["today", "tasks", "cal", "goals", "projects", "focus", "habits", "review", "settings"]
            for theme in ("dark", "light"):
                if p.evaluate("() => document.documentElement.getAttribute('data-theme')") != theme:
                    p.click("#themeBtn")
                    p.wait_for_timeout(600)
                bad_all, n_all, issues = [], 0, []
                for v in views:
                    for cv in (["day", "week", "month", "agenda"] if v == "cal" else [None]):
                        opened(p, v)
                        if cv:
                            p.evaluate("(cv) => { const b = [...document.querySelectorAll('.seg button')].find((x) => x.textContent === ({ day: 'Day', week: 'Week', month: 'Month', agenda: 'Agenda' })[cv]); b.click(); }", cv)
                            p.wait_for_timeout(300)
                        p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
                        r = p.evaluate(CONTRAST)
                        n_all += r["n"]
                        bad_all += [f"{v}{'/' + cv if cv else ''}: {x}" for x in r["bad"]]
                        tp, side = AK.taps(p), AK.no_sideways(p)
                        if tp or not side:
                            issues.append((v, cv, tp[:4], side))
                # the sheets: More, Add, a task, the Plan proposal
                opened(p, "today")
                for name, sel in (("more", ".tabs .more"), ("add", "#addBtn"), ("task", ".task .t-main"), ("plan", "text=Plan my day")):
                    p.click(sel)
                    p.wait_for_timeout(450)
                    p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
                    r = p.evaluate(CONTRAST)
                    n_all += r["n"]
                    bad_all += [f"sheet {name}: {x}" for x in r["bad"]]
                    tp = AK.taps(p)
                    if tp:
                        issues.append(("sheet", name, tp[:4], True))
                    p.keyboard.press("Escape")
                    p.wait_for_timeout(250)
                pe = [x for x in errs if "Failed to load" not in x]
                check(f"b. {theme.upper()}: every view (Today, Tasks, Calendar day / week / month / agenda, Goals, Projects, Focus, Habits, Reviews, My day) and 4 sheets: "
                      f"0 page errors, no sideways scroll, every tap >= 44 px", not pe and not issues, (pe[:3], issues[:4]))
                check(f"b. {theme.upper()}: every visible text >= 4.5:1 on what is behind it, the tab bar included ({n_all} texts measured)", n_all > 400 and not bad_all, bad_all[:8])
                if shots:
                    os.makedirs(shots, exist_ok=True)
                    opened(p, "today")
                    p.evaluate("window.scrollTo(0, 0)")
                    p.screenshot(path=os.path.join(shots, f"planner-{theme}-top.png"))
                    p.evaluate("window.scrollTo(0, 980)")
                    p.wait_for_timeout(300)
                    p.screenshot(path=os.path.join(shots, f"planner-{theme}-scrolled.png"))
                    opened(p, "cal")
                    p.screenshot(path=os.path.join(shots, f"planner-{theme}-calendar.png"))
            off2 = [u for u in off if "fonts.g" not in u]
            check("b. only local requests (+ Google Fonts) the whole run", not off2, off2[:3])
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
