"""DASH v5/v6 lane "design" (v6 = OLYMPUS DECK: glass, depth, tilt, odometer, x-icons.js, nq/lab-style.html) (tools/web_public/nq/x-design.css + x-design.js + lab-design.html, 2026-12-03): the v5 design system.
  a. static: files exist; OLYMPUS NIGHT tokens (no cyan / brown / olive); tokens at zero specificity; ES5-ish JS (no arrow functions,
     no template strings, no let/const, no innerHTML); reduced motion turns every animation off; motion is transform / opacity only
  b. Chromium 390 x 844 (dsf 2) and 1440 x 900 on nq/lab-design.html?demo=1 (DASH_NO_BROWSER=1 skips): draws with no error, no
     horizontal scroll, every component present, count-up ends on the exact text, seg + arrow keys, sheet opens / Esc closes,
     toast shows, ticker has a hidden copy, age chip levels, empty state "No data since HH:MM ET", reduced motion: no running animation
    python -X utf8 -m tests.test_dash_design
"""
from __future__ import annotations

import functools
import http.server
import os
import re
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NQ = ROOT / "tools" / "web_public" / "nq"
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def static():
    css_p, js_p, lab_p = NQ / "x-design.css", NQ / "x-design.js", NQ / "lab-design.html"
    check("a. x-design.css, x-design.js, x-icons.js, lab-design.html and lab-style.html exist", css_p.exists() and js_p.exists() and lab_p.exists() and (NQ / "x-icons.js").exists() and (NQ / "lab-style.html").exists())
    core, js = css_p.read_text(encoding="utf-8"), js_p.read_text(encoding="utf-8")
    more_p = NQ / "x-design-more.css"
    check("a. lazy half x-design-more.css exists and the JS links it by itself", more_p.exists() and "x-design-more.css?v=" in js and "function more()" in js)
    more = more_p.read_text(encoding="utf-8") if more_p.exists() else ""
    css = core + more
    icons_p = NQ / "x-icons.js"
    icons = icons_p.read_text(encoding="utf-8") if icons_p.exists() else ""
    check("a. v8 budget: x-design.css <= 50 KB (design allowance, v8 layer), x-design.js + x-icons.js <= 80 KB",
          len(core.encode()) <= 50000 and len(js.encode()) + len(icons.encode()) <= 80000, [len(core.encode()), len(js.encode()), len(icons.encode())])
    check("a. fonts: Google Fonts only (Space Grotesk + JetBrains Mono via the page's <link>); @font-face only for size-matched local() fallbacks (CLS); no @import / Cinzel",
          "@import" not in css and all("src: local(" in f for f in re.findall(r"@font-face \{[^}]*\}", css)) and "Cinzel" not in css and '"Space Grotesk"' in core and '"JetBrains Mono"' in core and "JetBrains+Mono" in (NQ / "lab-style.html").read_text(encoding="utf-8"))
    dock = ["command", "trade", "accounts", "worlds", "brain", "core", "market", "ports", "journal", "perf", "system"]
    check("a. x-icons.js: the 9 dock icons + common ones, drawn with setAttribute (no innerHTML), no emoji",
          all(f"    {n}: [[" in icons for n in dock) and icons.count(": [[") >= 40 and "innerHTML" not in re.sub(r"/\*.*?\*/", "", icons, flags=re.S)
          and not re.search("[\U0001F300-\U0001FAFF]", icons + js))
    v6 = ["x-sechead", "x-hero", "x-tile", "x-tilt", "x-odo", "x-glass", "x-expand", "x-ibtn", "x-demo", "x-ico", "x-hair"]
    check("a. v6 components are in the CSS (section header, hero, tile, tilt, odometer, glass, expand, icon button, DEMO badge, icon, hairline)",
          all("." + c in css for c in v6), [c for c in v6 if "." + c not in css])
    check("a. glass: cards are translucent with no per-card blur (gl: re-blurs every frame); real blur only on .x-glass--blur / dock / sheet; solid under low power",
          "@supports ((-webkit-backdrop-filter" in core and ".x-glass--blur {" in core and "html.x-lowpower" in core and "prefers-reduced-transparency" in core
          and "backdrop-filter" not in re.search(r"\n\.x-card \{[^}]*\}", core).group(0))
    check("a. motion: no drop-shadow() filters except the one static hero-numeral edge (repaints only on a value change); loops pause off screen (.x-off)",
          re.sub(r"\.x-hero \.x-big__usd \{ filter: drop-shadow[^}]*\}", "", css).count("drop-shadow") == 0 and ".x-off *" in core and "function offscreen(" in js)
    check("a. 5 type roles + 2 radii tokens (critic round 0)", all(t in core for t in ("--x-t-caption: 11px", "--x-t-body: 14px", "--x-t-title: 18px", "--x-t-stat: 24px", "--x-t-hero:", "--x-r-card: 20px", "--x-r-tile: 14px")))
    toks = {"--x-bg0": "#000000", "--x-card-a": "#16131e", "--x-line": "#3e255e", "--x-line-2": "#4d2e76", "--x-violet": "#9d59ee",
            "--x-gold": "#f1c14b", "--x-up": "#77db89", "--x-dn": "#ff6b81", "--x-dn-line": "#ff4d6a"}
    miss = [k for k, v in toks.items() if f"{k}: {v};" not in css]
    check("a. OLYMPUS NIGHT tokens (black, violet line/glow, gold accent, mint up, red down)", not miss, miss)
    check("a. tokens sit at zero specificity (:where(:root))", ":where(:root) {" in core)
    low = re.sub(r"/\*.*?\*/|//[^\n]*", "", css + js, flags=re.S).lower()
    bad = [c for c in ("#00ffff", "#22d3ee", "#06b6d4", "cyan", "#231d16", "brown", "olive", "#8b5a2b") if c in low]
    check("a. no cyan / brown / olive anywhere", not bad, bad)
    check("a. tabular numbers token on $ classes", "tabular-nums" in css and ".x-big__usd" in css and ".x-metric__v" in css)
    classes = ["x-card", "x-card__head", "x-age", "x-skel", "x-big", "x-ring", "x-bar", "x-pill", "x-spark", "x-seg", "x-tabbar", "x-sheet",
               "x-toast", "x-empty", "x-grid", "x-metric", "x-ticker", "x-live", "x-flip", "x-flash", "x-enter", "x-btn", "x-chip"]
    miss = [c for c in classes if "." + c + " " not in css and "." + c + "{" not in css and "." + c + "," not in css and "." + c + "." not in css]
    check("a. every component class is in the CSS", not miss, miss)
    keys = re.findall(r"@keyframes (\w+) \{(.*?)\}\s*\}", css, re.S) + re.findall(r"@keyframes (\w+) \{([^{}]*\{[^{}]*\})\s*\}", css)
    props = set()
    for _, body in re.findall(r"@keyframes (\w+) \{((?:[^{}]*\{[^{}]*\})+)\s*\}", css):
        props |= set(re.findall(r"([a-z-]+)\s*:", body))
    check("a. keyframes animate transform / opacity only", props and props <= {"transform", "opacity"}, props)
    trans = set(re.findall(r"transition:\s*([a-z-]+)", css)) - {"none"}
    check("a. transitions are transform / opacity / colour only", trans <= {"transform", "opacity", "color"}, trans)
    rm = core[core.index("@media (prefers-reduced-motion: reduce)"):]
    rm2 = more[more.index("@media (prefers-reduced-motion: reduce)"):] if "prefers-reduced-motion" in more else ""
    check("a. reduced motion (both files): animations + transitions off, enter shows at once, ticker becomes a swipe strip",
          "animation: none !important" in rm and "transition: none !important" in rm and ".x-enter" in rm and "overflow-x: auto" in rm2 and "transition: none !important" in rm2)
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)
    es6 = [k for k, rx in (("arrow", r"=>"), ("template", r"`"), ("let/const", r"\b(let|const)\s"), ("class", r"\bclass\s+\w+\s*\{")) if re.search(rx, code)]
    check("a. ES5-safe script (no arrow, template string, let/const, class)", not es6, es6)
    check("a. text only via textContent (no innerHTML / insertAdjacentHTML / document.write)",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", code))
    check("a. no network calls in the design module", not re.search(r"fetch\(|XMLHttpRequest|import\(", code))
    check("a. exposes window.NQX.design.mount + helpers", "NQX.design = {" in js and all(k in js for k in ("mount: mount", "card: card", "big: big", "ring: ring", "bar: bar", "pill: pill", "spark: spark", "seg: seg", "sheet: sheet", "toast: toast", "empty: empty", "grid: grid", "ticker: ticker", "enter: enter", "age: age")))
    pub = (js + lab_p.read_text(encoding="utf-8") + (NQ / "lab-style.html").read_text(encoding="utf-8") + (NQ / "x-icons.js").read_text(encoding="utf-8")).lower()
    check("a. public-safe: no BLITZ / acctc / acctrb / emails", not re.search(r"blitz|acctc|acctrb|@gmail|@[a-z]+\.com", pub))
    check("a. handoff docs: v5 README + v6 HOW_TO_USE_V6.md", (ROOT / "research/handoff/2026-12-03/dash/design/README.md").exists() and (ROOT / "research/handoff/2026-12-03/dash6/design/HOW_TO_USE_V6.md").exists())


def type_lint():
    """critic round 0: every lane's x-<lane>.css uses the 5 type roles (--x-t-caption 11, body 14, title 18, stat 24, hero) or another --x-* token.
    Warn-only (prints the offenders); DASH_TYPE_LINT=strict makes it a FAIL."""
    ok_px = {"11px", "14px", "18px", "24px"}
    bad = {}
    for f in sorted(NQ.glob("x-*.css")):
        if f.name.startswith("x-design"):
            continue
        for m in re.finditer(r"font(?:-size)?\s*:\s*([^;}]+)", re.sub(r"/\*.*?\*/", "", f.read_text(encoding="utf-8"), flags=re.S)):
            for v in re.findall(r"(?<![\w-])(\d+(?:\.\d+)?(?:px|rem|em))", m.group(1)):
                if v not in ok_px and "var(--x-" not in m.group(1):
                    bad.setdefault(f.name, set()).add(v)
    rows = {k: sorted(v) for k, v in bad.items()}
    if os.environ.get("DASH_TYPE_LINT") == "strict":
        check("lint. lanes use only the 5 type roles (--x-t-*) or 11/14/18/24 px", not rows, rows)
    else:
        print("[INFO] type lint (warn-only; DASH_TYPE_LINT=strict to enforce):", rows or "every lane on the 5 roles")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def browser():
    if os.environ.get("DASH_NO_BROWSER") == "1":
        print("[SKIP] browser part (DASH_NO_BROWSER=1)")
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:  # noqa: BLE001
        check("b. playwright is available", False, e)
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "tools" / "web_public")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/nq/lab-style.html?demo=1"
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:  # noqa: BLE001  (cloud box: the pre-installed Chromium)
            b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        for w, h, dsf in ((390, 844, 2), (1440, 900, 1)):
            errs = []
            p = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dsf)
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.on("console", lambda m: m.type == "error" and "fonts.g" not in (m.location or {}).get("url", "") and errs.append(m.text))
            p.goto(url)
            p.wait_for_function("document.documentElement.dataset.xReady", timeout=8000)
            p.wait_for_timeout(1200)
            tag = f"b{w}."
            check(tag + " lab draws (data-x-ready=1), no page / console error", p.evaluate("document.documentElement.dataset.xReady") == "1" and not errs, errs)
            check(tag + " the lazy half was linked once by the JS", p.evaluate("document.querySelectorAll('link[href*=\"x-design-more.css\"]').length") == 1)
            check(tag + " no void (critic): every card is visible without scrolling (enter only animates when the observer fires)",
                  p.evaluate("[...document.querySelectorAll('.x-card')].filter(c => getComputedStyle(c).opacity === '0').length") == 0)
            check(tag + " no horizontal scroll", p.evaluate("document.documentElement.scrollWidth") <= w)
            counts = p.evaluate("""() => { const q = s => document.querySelectorAll(s).length;
              return {card: q('.x-card'), age: q('.x-age'), skel: q('.x-skel'), big: q('.x-big'), ring: q('.x-ring'), bar: q('.x-bar'), pill: q('.x-pill'),
                      spark: q('svg.x-spark'), seg: q('.x-seg'), tab: q('.x-tabbar'), empty: q('.x-empty'), grid: q('.x-grid'), ticker: q('.x-ticker')}; }""")
            check(tag + " every component is drawn", all(v > 0 for v in counts.values()), counts)
            levels = p.evaluate("[...document.querySelectorAll('.x-age')].map(a => a.dataset.age + ':' + a.textContent)")
            lv = {x.split(":")[0] for x in levels}
            check(tag + " age chips v6: live (LIVE) / min ('7 min') / stale (red 'STALE hh:mm') / none / demo", {"live", "min", "stale", "none", "demo"} <= lv
                  and "live:LIVE" in levels and "min:7 min" in levels and any(re.match(r"stale:STALE \d\d:\d\d$", x) for x in levels), levels)
            check(tag + " STALE chip is red", p.evaluate("getComputedStyle(document.querySelector('.x-age[data-age=stale]')).borderTopColor") == "rgba(255, 77, 106, 0.7)")
            ic = p.evaluate("[...document.querySelectorAll('.xl-icons--dock svg.x-ico')].map(s => s.dataset.icon)")
            check(tag + " the dock icon set draws 9 SVG icons in order", ic == ["command", "trade", "accounts", "worlds", "brain", "core", "market", "ports", "journal", "perf", "system"], ic)
            check(tag + " every icon has drawn strokes (a real bounding box)", p.evaluate("[...document.querySelectorAll('.xl-icon svg')].every(s => s.getBBox().width > 4)"))
            check(tag + " the stale state says 'No data since HH:MM ET'",
                  p.evaluate("[...document.querySelectorAll('.x-empty__t')].some(t => /^No data since \\d\\d:\\d\\d ET$/.test(t.textContent))"))
            p.wait_for_timeout(600)
            hero = p.evaluate("document.querySelector('.x-big--hero .x-big__usd').textContent")
            check(tag + " count-up ends on the exact text ($ first, R second)", hero == "+$643" and
                  p.evaluate("document.querySelector('.x-big--hero .x-big__r').textContent") == "+1.6R", hero)
            check(tag + " loss is red, win is mint", p.evaluate("""() => { const c = s => getComputedStyle(document.querySelector(s)).color;
                  return [c('.x-big.is-up .x-big__usd'), c('.x-big.is-dn .x-big__usd')]; }""") == ["rgb(119, 219, 137)", "rgb(255, 107, 129)"])
            p.click("[data-xl=tick]")
            p.wait_for_timeout(900)
            dec = p.evaluate("""() => { const u = document.querySelector('.x-hero .x-big__usd'); return [u.classList.contains('x-dec'), u.classList.contains('is-decoding'), u.textContent, u.getAttribute('aria-label')]; }""")
            check(tag + " v7 decode: a tick decodes the hero to the exact new text (glyphs lock, no aria-label left, not stuck decoding)",
                  dec[0] and not dec[1] and re.match(r"^[+-]?\$[\d,]+$", dec[2] or "") and dec[3] is None, dec)
            frames = p.evaluate("""() => new Promise(res => { const n = document.createElement('b'); document.body.appendChild(n); const out = [];
                  NQX.design.decode(n, '-$1,234.56'); const t0 = performance.now();
                  (function f() { out.push(n.textContent); if (performance.now() - t0 < 420) requestAnimationFrame(f); else { n.remove(); res(out); } })(); })""")
            sync = p.evaluate("""() => { const n = document.createElement('b'); document.body.appendChild(n); NQX.design.decode(n, '+$643'); const t = n.textContent; n.remove(); return t; }""")
            check(tag + " v7 decode: the first frame is written at once, same length as the value (no empty box, no layout shift)", len(sync) == len("+$643") and sync[:2] == "+$", sync)
            fin = "-$1,234.56"
            liar = [f for f in frames if len(f) == len(fin) and any(c.isdigit() and c != fin[i] for i, c in enumerate(f))]
            check(tag + " v7 decode truth (qa): no frame ever shows a wrong digit (unlocked digits are block glyphs); ends exact", not liar and frames[-1] == fin, (liar[:3], frames[-1]))
            rl = p.evaluate("""() => { const n = document.createElement('b'); document.body.appendChild(n); NQX.design.roll(n, '-$2,405'); const r = [n.textContent, !!n.querySelector('.x-roll'), [...n.querySelectorAll('.x-roll > span')].map(s => s.textContent).join('')]; n.remove(); return r; }""")
            check(tag + " v8 roll: holographic numerals roll in only the new real glyphs; textContent exact at once", rl == ["-$2,405", True, "-$2,405"], rl)
            v8 = p.evaluate("""() => { const c = document.querySelector('.x-hero'); return [!!c.querySelector(':scope > .x-spec'), getComputedStyle(c.querySelector('.x-edge'), '::after').backgroundImage.startsWith('conic-gradient'),
                  /drop-shadow/.test(getComputedStyle(c.querySelector('.x-big__usd')).filter) && /rgba[(]157, 89, 238/.test(getComputedStyle(document.querySelector('.x-tile__v')).textShadow)]; }""")
            check(tag + " v8: specular glass layer, gradient ring on the rim, chromatic edge on the numerals", v8 == [True, True, True], v8)
            tl = p.evaluate("""() => { const h = document.documentElement, c = document.querySelector('.x-hero'), xy = () => getComputedStyle(c).translate.split(' ').map(parseFloat);
                  const a = xy(); h.style.setProperty('--nq-tx', '1'); h.style.setProperty('--nq-ty', '-0.5'); const b = xy();
                  h.style.removeProperty('--nq-tx'); h.style.removeProperty('--nq-ty'); return [+(b[0] - (a[0] || 0)).toFixed(2), +(b[1] - (a[1] || 0)).toFixed(2)]; }""")
            check(tag + " v8 page tilt: frame's --nq-tx/--nq-ty float a z3 panel by depth (7 px at full tilt), on top of its scroll depth", tl == [7, -3.5], tl)
            pv = p.evaluate("""() => { let reads = 0; const g = Element.prototype.getBoundingClientRect; Element.prototype.getBoundingClientRect = function () { reads++; return g.call(this); };
                  return new Promise(res => { scrollBy(0, 120); requestAnimationFrame(() => requestAnimationFrame(() => { Element.prototype.getBoundingClientRect = g; res(reads); })); }); }""")
            check(tag + " v8 parallax: a scroll frame does no layout reads (positions cached; motion)", pv == 0, pv)
            hol = p.evaluate("""() => { const c = document.querySelector('.x-hero');
                  return [!!c.querySelector(':scope > .x-edge.is-live'), !!c.querySelector(':scope > .x-hud'), !!c.querySelector(':scope > .x-scan'), c.dataset.z,
                          [...document.querySelectorAll('.x-card')].every(k => k.querySelector(':scope > .x-edge') && k.querySelector(':scope > .x-hud') && k.querySelector(':scope > .x-ruler')),
                          getComputedStyle(c.querySelector('.x-big__usd')).fontFamily.split(',')[0]]; }""")
            check(tag + " v7 holo: every card has the edge light + HUD brackets + ruler + scan line; the hero is z3 with a live edge; data in the mono font",
                  hol[:4] == [True, True, True, "3"] and hol[4] and "JetBrains Mono" in hol[5], hol)
            st = p.evaluate("""() => new Promise(res => { document.querySelectorAll('.x-scan.is-run').forEach(s => s.classList.remove('is-run'));
                  dispatchEvent(new CustomEvent('nqx-gl-station', {detail: {name: 'command'}}));
                  setTimeout(() => res(document.querySelectorAll('.x-scan.is-run').length), 420); })""")
            check(tag + " v7 station: a gl 'nqx-gl-station' flight re-runs the scan on the panels on screen after 340 ms", st >= 1, st)
            p.click("[data-xl=scan]")
            p.wait_for_timeout(80)
            sc = p.evaluate("[...document.querySelectorAll('.x-scan.is-run')].length")
            check(tag + " v7 scan: 'Refresh data' runs the scan line on the refreshed panels", sc >= 3, sc)
            td = p.evaluate("""() => { const A = (ts, now, o) => { const a = NQX.design.age(ts, Object.assign({now: now, tradingDay: true}, o || {})); return a.level + ':' + a.text; };
                  return [A('2026-11-27T17:00:00Z', '2026-11-30T14:00:00Z'), A('2026-12-01T12:00:00Z', '2026-12-01T20:00:00Z'), A('2026-11-18T17:00:00Z', '2026-12-01T14:00:00Z'),
                          A('2026-11-18T17:00:00Z', '2026-12-01T14:00:00Z', {label: 'no PC report'}),
                          A('2026-11-25T17:00:00Z', '2026-11-27T14:00:00Z', {lag: 1}), A('2026-11-25T17:00:00Z', '2026-11-27T14:00:00Z', {lag: 1, holidays: ['2026-11-26']})]; }""")
            hr = p.evaluate("""() => { const h = NQX.design.hero({usd: 120, r: null, ts: '2026-11-27T17:00:00Z', ageOpts: {tradingDay: true, lag: 1, now: '2026-11-30T14:00:00Z'}});
                  return [h.el.querySelector('.x-big__r').hidden, h.age.level + ':' + h.age.text]; }""")
            check(tag + " hero: passes ageOpts (tradingDay) to its chip; no R = no empty R pill", hr == [True, "min:Nov 27"], hr)
            ser = p.evaluate("""async () => { const xd = document.querySelector('link[href^="x-design.css"]');   /* the page's order: the site kit first, x-design after */
                  for (const h of ['../olympus/olympus.css', '../olympus/agora.css']) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = h;
                    await new Promise(r => { l.onload = l.onerror = r; document.head.insertBefore(l, xd); }); }
                  document.documentElement.setAttribute('data-nqf', ''); const probe = document.createElement('h3'); probe.textContent = 'probe'; document.body.appendChild(probe);
                  const bad = [...document.querySelectorAll('.x-card__title, .x-sechead h2, .x-h1, .x-h2, .x-empty__t, .x-tile__k, .x-big__usd, body > h3')]
                    .map(e => [e.className || e.tagName, getComputedStyle(e).fontFamily]).filter(x => /Iowan|Palatino|Georgia|serif\b/.test(x[1]) && !/sans-serif/.test(x[1].split(',').slice(-1)[0]));
                  const ct = getComputedStyle(document.querySelector('.x-card__title')).fontFamily; probe.remove();
                  if (/Space Grotesk/.test(ct)) bad.push(['card title should be the UI font', ct]); return bad.slice(0, 5); }""")
            check(tag + " fonts: with the site kit (olympus.css + agora.css) loaded first, no deck title renders serif (critic round 2)", ser == [], ser)
            check(tag + " age tradingDay: Friday's daily file on Monday is fine, same day = 'today', old = red 'STALE Nov 18'; label overrides the words only",
                  td == ["min:Nov 27", "min:today", "stale:STALE Nov 18", "stale:no PC report", "stale:STALE Nov 25", "min:Nov 25"], td)
            # segmented: click + arrow keys
            p.click(".x-seg__btn:nth-of-type(3)")
            p.keyboard.press("ArrowRight")
            sel = p.evaluate("[...document.querySelectorAll('.x-seg__btn')].filter(b => b.getAttribute('aria-selected')==='true').map(b => b.textContent)")
            check(tag + " segmented control: click + arrow key move the selection", sel == ["All"] and p.evaluate("document.querySelector('.xl-out').textContent") == "Showing: All", sel)
            # sheet
            p.click("[data-xl=sheet]")
            p.wait_for_timeout(450)
            op = p.evaluate("(() => { const s = document.querySelector('.x-sheet'); const r = s.getBoundingClientRect(); return [s.classList.contains('is-open'), r.bottom <= innerHeight + 1, r.top < innerHeight]; })()")
            p.keyboard.press("Escape")
            p.wait_for_timeout(450)
            check(tag + " bottom sheet opens on screen and Esc closes it", op == [True, True, True] and p.evaluate("document.querySelector('.x-sheet').hidden"), op)
            p.click("[data-xl=toast2]")
            p.wait_for_timeout(400)
            check(tag + " toast appears (aria-live region)", p.evaluate("!!document.querySelector('.x-toasts[aria-live] .x-toast.x-toast--dn.is-in')"))
            check(tag + " ticker has one real copy + one aria-hidden copy", p.evaluate("document.querySelectorAll('.x-ticker__group').length === 2 && document.querySelectorAll('.x-ticker__group[aria-hidden=true]').length === 1"))
            tap = p.evaluate("[...document.querySelectorAll('.x-btn, .x-tab, .x-seg__btn, .x-sheet__close')].filter(b => b.offsetParent).every(b => b.offsetHeight >= 44)")
            check(tag + " buttons, tabs and segment buttons are >= 44 px tall", tap)
            box = p.evaluate("(() => { const c = document.querySelector('.x-hero'); c.scrollIntoView({block: 'center'}); const r = c.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
            p.mouse.move(box[0] + box[2] * .9, box[1] + box[3] * .2)
            p.wait_for_timeout(200)
            rx = p.evaluate("[getComputedStyle(document.querySelector('.x-hero')).getPropertyValue('--x-ry'), document.querySelector('.x-hero').classList.contains('is-tilting')]")
            check(tag + " 3D tilt follows the pointer (--x-ry set, is-tilting)", rx[1] and rx[0].strip() not in ("", "0deg", "0.00deg"), rx)
            p.close()
        # reduced motion
        ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        p = ctx.new_page()
        p.goto(url)
        p.wait_for_function("document.documentElement.dataset.xReady", timeout=8000)
        running = p.evaluate("document.getAnimations().filter(a => a.playState === 'running').length")
        hero = p.evaluate("document.querySelector('.x-big--hero .x-big__usd').textContent")
        hidden = p.evaluate("[...document.querySelectorAll('.x-card')].filter(c => getComputedStyle(c).opacity !== '1').length")
        tilted = p.evaluate("[...document.querySelectorAll('.x-tilt')].filter(c => getComputedStyle(c).transform !== 'none').length")
        pv = p.evaluate("[...document.querySelectorAll('.x-par')].length")
        check("b. reduced motion: no animation running, final numbers at once, every card visible, no tilt, no parallax", pv == 0 and running == 0 and hero == "+$643" and hidden == 0 and tilted == 0, [running, hero, hidden, tilted])
        ctx.close()
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    static()
    type_lint()
    browser()
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    sys.exit(0 if ok == n else 1)
