"""THE PLANNER, Executive Monochrome (Weekly Command, day-wcmd 2026-12-14; it replaced the OLYMPUS NIGHT / light switch of
night-planner 2026-12-13; night 12-17: one theme block at the top of wc.css, the plan.css names are aliases of it): renaissance/planner.html + wc.css + plan.css + planner.js + planui.js.

    python -X utf8 -m tests.test_planner_pro            (about 1 min; no network: every request off the local port is aborted)
    PLANNER_SHOTS=<dir> python -X utf8 -m tests.test_planner_pro      also saves Weekly, Daily and Focus Day, 390x844 @2x

a. static: dark by default (12-25, his approved picture; light until then) with the ONE app-wide light / dark switch
   (theme.js in <head> before the CSS, its button in the header; owner 2026-12-17), no planner-only theme script / key / button; wc.css
   re-points every plan.css token to the monochrome palette; every text token >= 4.5:1 on the page, card and inset backgrounds; the
   primary button ink >= 4.5:1; calendar colour bars >= 3:1; no text faded with opacity; only planui.js touches storage.
b. Chromium 390x844 (New York time, the clock pinned to noon, FIXTURE entries + a FIXTURE PC report): a light AND a dark phone both
   open the dark page at the first frame (no flash), an old planner-only 'dark' key is ignored; the app-wide 'dark' choice opens the
   night page at the first frame (no flash); private mode (storage throws) still draws;
   on Week, Today, the day blocks and 4 sheets (search, quick create = the Add button, a task, the plan): 0 page errors, no sideways scroll, every tap >= 44 px,
   every visible text >= 4.5:1 on what is behind it (gradients: the worst stop) and >= 12 px (row names >= 16 px; night 12-17); the
   departments (Later, Goals, More) the same.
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
BG = (255, 255, 255)   # the home-screen kit (hs.css 12-25): white by day, black by night, on every page that wears it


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
    """every --token of the block as a hex colour; night 12-17: the theme block defines each colour once and the plan.css names are
    aliases (--bg: var(--wc-bg)), so an alias is followed to its colour"""
    raw = {k: v.strip() for k, v in re.findall(r"--([\w-]+)\s*:\s*([^;{}]+);", block)}

    def res(k, seen=()):
        v = raw.get(k)
        if v is None or k in seen:
            return None
        m = re.fullmatch(r"var\(--([\w-]+)\)", v)
        if m:
            return res(m.group(1), seen + (k,))
        m = re.match(r"(#[0-9a-fA-F]{6})\b", v)
        return m.group(1) if m else None
    return {k: x for k in raw for x in [res(k)] if x}


def static():
    h = read("planner.html")
    head = h[:h.find("</head>")]
    check("a. planner.html: dark by default like every page (12-25, his approved picture; status bar #000000), light only through the ONE app-wide switch (theme.js?v= in <head>, its button in the header slot); no planner-only theme script, key or button",
          'data-theme-default' not in h and '<meta name="theme-color" content="#000000">' in head and "ren.planner.theme" not in h and 'id="themeBtn"' not in h
          and not re.search(r"<script>\(function", head) and re.search(r'<script src="theme\.js\?v=\w+"></script>', head) and h.count("data-theme-slot") == 1)
    css, wc = read("plan.css"), read("wc.css")
    m = re.search(r"\n:root\[data-theme\] body\.pl\.wc, body\.pl\.wc \{(.*?)\n\}", wc, re.S)
    t = tokens(m.group(1) if m else "")
    missing = [k for k in ("bg", "surface", "surface2", "text", "muted", "faint", "line", "accent", "p1", "p2", "p3", "ok", "sage", "deep", "on-deep", "on-sage") if k not in t]
    check("a. wc.css re-points the plan.css tokens to Executive Monochrome on body.pl.wc (page #FAFAFA, cards #FFFFFF, ink #111111, muted #60656C, accent blue #326D98)",
          m and not missing and t.get("bg", "").upper() == "#FAFAFA" and t.get("surface", "").upper() == "#FFFFFF" and t.get("text") == "#111111" and t.get("muted", "").upper() == "#60656C", (missing, t))
    low = []
    for ink in ("text", "muted", "faint", "accent", "p1", "p2", "p3", "ok", "tab-off", "tab-on", "wc-text", "wc-text2", "wc-blue", "wc-green-t", "wc-amber-t", "wc-red-t"):
        for bg in ("bg", "surface", "surface2", "sage-pale", "sage-soft", "wc-bg", "wc-surface", "wc-surface2"):
            if ink in t and bg in t and ratio(hexrgb(t[ink]), hexrgb(t[bg])) < 4.5:
                low.append((ink, bg, round(ratio(hexrgb(t[ink]), hexrgb(t[bg])), 2)))
    for c in ("c-work", "c-business", "c-personal", "c-fitness", "c-trading", "c-economic", "c-deadlines"):
        if c in t and ratio(hexrgb(t[c]), hexrgb(t["surface"])) < 3:
            low.append((c, "surface (3:1 for a colour bar)", round(ratio(hexrgb(t[c]), hexrgb(t["surface"])), 2)))
    if ratio(hexrgb(t["on-deep"]), hexrgb(t["deep"])) < 4.5 or ratio(hexrgb(t["on-sage"]), hexrgb(t["sage"])) < 4.5:
        low.append(("on-deep / on-sage", "deep / sage"))
    check("a. every text token (plan.css names and wc names) >= 4.5:1 on the page, card and inset backgrounds; the primary button ink >= 4.5:1; calendar colour bars >= 3:1",
          not low and len(t) > 40, low[:6])
    check("a. no text faded with opacity (past items, pill counts and calendar items use muted ink instead)",
          not re.search(r"\.(it\.past|pills button \.n|ev\.dim|ag\.dim)\s*\{[^}]*opacity", css) and "opacity = '.55'" not in read("plancal.js") and "opacity = '.6'" not in read("plancal.js")
          and not re.search(r"\.(wc-row|wc-appt|blk)[^{]*\{[^}]*opacity:\s*0?\.\d", wc))
    ui, pj = read("planui.js"), read("planner.js")
    check("a. storage: only planui.js touches it (2 try-wrapped uses, an in-memory fallback for private mode); planner.js, wcweek.js, wcday.js never",
          len(re.findall(r"localStorage\.", ui)) == 2 and "localStorage" not in pj and "localStorage" not in read("wcweek.js") and "localStorage" not in read("wcday.js") and "themeMem" in ui)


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
    /* Today's header, places and Add lie over the horizon picture, not over the page (the real pixels: tests/test_planner_ribbon.py f.) */
    const sky = document.documentElement.dataset.pl === 'today' && e.closest('.wc-head, .wc-dnav, html.dw-top .wc-fab');
    const layers = [];
    for (let n = e; n && n.nodeType === 1 && !(sky && n.id === 'main'); n = n.parentElement) {
      const cs = getComputedStyle(n), c = parse(cs.backgroundColor), g = cs.backgroundImage && cs.backgroundImage !== 'none' ? stops(cs.backgroundImage) : [];
      if ((c && c[3] > 0) || g.length) layers.push({ c: c && c[3] > 0 ? c : null, g });
      if (c && c[3] >= 0.999) break;
    }
    let cands = [sky ? [0, 0, 0, 1] : [255, 255, 255, 1]];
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


SIZES = r"""() => {   // night 12-17 (owner: "everything very easily read"; house rules research/design/1217/BRIEF.md): every visible text >= 13 px
  // (12 px only in the site's own chrome: the tab bar labels, the bot pill); a row's name (.wc-row .t) >= 17 px
  const small = [], rows = []; let n = 0;
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, { acceptNode: (t) => (t.nodeValue.trim() ? 1 : 3) });
  for (let t = tw.nextNode(); t; t = tw.nextNode()) {
    const e = t.parentElement; if (!e || e.closest('script, style, noscript, option, .vh')) continue;
    const r = document.createRange(); r.selectNodeContents(t); const R = r.getBoundingClientRect(); if (R.width < 1 || R.height < 1) continue;
    const cs = getComputedStyle(e); if (cs.visibility === 'hidden') continue;
    const fs = parseFloat(cs.fontSize); n++;
    if (fs < (e.closest('.tabbar, [data-botlight]') ? 11.95 : 12.95)) small.push(`${t.nodeValue.trim().slice(0, 24)} [${(e.className && e.className.baseVal == null ? e.className : e.tagName) || e.tagName}] ${fs}px`);
    if (e.closest('.wc-row .t') && fs < 16.95) rows.push(`${t.nodeValue.trim().slice(0, 24)} ${fs}px`);
  }
  return { n, small, rows };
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

            def opened(p, view="weekly", reload=False):
                if reload:
                    p.reload(wait_until="load")
                else:
                    p.goto(f"{origin}/renaissance/planner.html#{view}", wait_until="load")
                p.wait_for_function("window.PLANNER && window.PLANNER.ready()", timeout=30000)
                p.wait_for_timeout(1200)
                p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")

            state = "() => ({ t: document.documentElement.getAttribute('data-theme'), bg: getComputedStyle(document.body).backgroundColor, " \
                    "meta: document.querySelector('meta[name=theme-color]').content, first: window.__first })"
            rgb = lambda s: tuple(int(float(x)) for x in re.findall(r"[\d.]+", s)[:3])  # noqa: E731

            # 1. light at the first frame on a light phone, a dark phone, and with an old saved 'dark' choice
            res = []
            for scheme, store in (("light", S), ("dark", S), ("dark", {**S, KEY: "dark"})):
                ctx, p, errs, off = page(storage=store, first=True)
                p.emulate_media(color_scheme=scheme)
                opened(p)
                st = p.evaluate(state)
                res.append((scheme, KEY in store, st["t"], st["first"]["atBody"], st["first"]["atFrame"], rgb(st["first"]["bgFrame"] or ""), rgb(st["bg"]), st["meta"], errs[:2]))
                ctx.close()
            check("b. 12-25: a light phone, a dark phone and an old planner-only 'dark' key all open the DARK page (his approved picture): data-theme dark on <html> before <body> and at the first frame, the first frame already black (no flash), status bar #000000, 0 errors",
                  all(r[2] == r[3] == r[4] == "dark" and r[5] == r[6] == (0, 0, 0) and r[7] == "#000000" and not r[8] for r in res), res)
            ctx, p, errs, off = page(storage={**S, "ren.theme": "dark"}, first=True)
            p.emulate_media(color_scheme="light")
            opened(p)
            st = p.evaluate(state)
            night = (st["t"], st["first"]["atBody"], st["first"]["atFrame"], rgb(st["first"]["bgFrame"] or ""), rgb(st["bg"]), st["meta"], errs[:2])
            ctx.close()
            check("b. the app-wide 'dark' choice (theme.js, even on a light phone) opens the night page: data-theme dark before <body> and at the first frame, the first frame already black (no flash), status bar #000000, 0 errors",
                  night == ("dark", "dark", "dark", (0, 0, 0), (0, 0, 0), "#000000", []), night)

            # 2. private mode: storage throws -> the page still draws
            ctx, p, errs, off = page(init=PRIVATE)
            opened(p)
            v = p.inner_text("#view")
            check("b. private mode (every storage call throws): the week still draws with its empty states, 0 page errors", "Review the week" in v and "Priorities" in v and not errs, (v[:200], errs[:3]))
            ctx.close()

            # 3. every view and 4 sheets: errors, sideways, taps, contrast
            ctx, p, errs, off = page(storage=S)
            bad_all, n_all, issues = [], 0, []
            small_all, n_sz = [], 0
            for v in ("weekly", "daily", "daily/focus"):
                opened(p, v)
                r = p.evaluate(CONTRAST)
                n_all += r["n"]
                bad_all += [f"{v}: {x}" for x in r["bad"]]
                z = p.evaluate(SIZES)
                n_sz += z["n"]
                small_all += [f"{v}: {x}" for x in z["small"] + z["rows"]]
                tp, side = AK.taps(p), AK.no_sideways(p)
                if tp or not side:
                    issues.append((v, tp[:4], side))
                if shots:
                    os.makedirs(shots, exist_ok=True)
                    p.screenshot(path=os.path.join(shots, f"planner-{v.replace('/', '_')}.png"), full_page=True)
            opened(p, "daily")
            for name, sel in (("search", "#wcSearch"), ("create", "#wcAdd"), ("task", "#wcChecklist .wc-row .main"), ("plan", "#wcSched >> text=Plan my day")):
                p.click(sel)
                p.wait_for_timeout(450)
                p.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (e) {} })")
                r = p.evaluate(CONTRAST)
                n_all += r["n"]
                bad_all += [f"sheet {name}: {x}" for x in r["bad"]]
                z = p.evaluate(SIZES)
                n_sz += z["n"]
                small_all += [f"sheet {name}: {x}" for x in z["small"] + z["rows"]]
                tp = AK.taps(p)
                if tp:
                    issues.append(("sheet", name, tp[:4]))
                p.keyboard.press("Escape")
                p.wait_for_timeout(250)
            pe = [x for x in errs if "Failed to load" not in x]
            check("b. Weekly, Daily, Focus Day and 4 sheets (search, quick create, a task, the plan): 0 page errors, no sideways scroll, every tap >= 44 px", not pe and not issues, (pe[:3], issues[:4]))
            check(f"b. Weekly, Daily, Focus Day and the sheets: every visible text >= 4.5:1 on what is behind it, the tab bar included ({n_all} texts measured)", n_all > 300 and not bad_all, bad_all[:8])
            check(f"b. Week, Today, the day blocks and the sheets: every visible text >= 13 px (12 in the tab bar / bot pill) and every row name >= 17 px ({n_sz} texts measured; night 12-17)", n_sz > 300 and not small_all, small_all[:8])
            bad_d, n_d, small_d = [], 0, []
            for v in ("tasks", "goals", "more", "more/calendar", "more/settings"):
                opened(p, v)
                r = p.evaluate(CONTRAST)
                n_d += r["n"]
                bad_d += [f"{v}: {x}" for x in r["bad"]]
                small_d += [f"{v}: {x}" for x in p.evaluate(SIZES)["small"]]
            check(f"b. the departments (Later, Goals, More, Calendar, Settings): every visible text >= 4.5:1 ({n_d} texts measured)", n_d > 100 and not bad_d, bad_d[:8])
            check("b. the departments (Later, Goals, More, Calendar, Settings): every visible text >= 13 px (12 in the tab bar / bot pill; night 12-17)", not small_d, small_d[:8])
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
