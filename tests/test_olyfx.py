"""OLYFX: the shared MOTION3D kit (olympus/motion3d.js + .css, day-olyfx 2026-12-07; owner: "everything 3D, moving ... it must not lag";
PROJECT ASCENSION: never fabricate activity, real data or calm).

  a. static: no CDN / external URL, textContent only, what moves is transform / opacity only (@keyframes), reduced motion + tiers in
     the css and the js, one loop (OlyPerf.raf when present), every page loads the kit after its load event, the held slots carry a height
  b. browser 390x844 (iPhone size, scale 2), the PC post fixture of tests/test_motion3d.py kept where NQ_FEED keeps it (localStorage):
       - every enhanced number ends on its own final text (data-ox-show == textContent, data-ox-done, data-ox-to = the number)
       - the system log shows the PC's real events / thoughts / last trade, never BLITZ or an account id
       - the EKG says PC ALIVE with a fresh post, PC SILENT with none; the clock reads ET; the neural net is CALM with no post
       - the market globe reads only a market's own move (never a ratio / comparison)
       - a milestone burst fires once per real event (an eval passed), never again for the same one
       - reduced motion: html.ox-off, no kit animation runs, the numbers are final at once
       - OlyPerf lite: no header stream, numbers static
       - hidden page: the shared loop stops (no frame while hidden)
       - no page error, no sideways scroll
       - the vault box: gone when no goal bar has a number (no placeholder), dials from nq/accounts' --w bars when they do
       - a link tile (<a>) gets no node inside (the Me hub reads its parts); no floater over any text on nq index / live / market /
         accounts (every screen); the one armed rule (NQNAV.armedOf on the post's "ar"); brain/index layout shift < 0.05
Run: python -X utf8 -m tests.test_olyfx          (--no-browser skips b)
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
OLY = os.path.join(WEB, "olympus")
RESULTS = []
PAGES = {"nq/live.html": "nq-live", "nq/orderflow.html": "nq-flow", "nq/brains.html": "nq-brains",
         "nq/brain.html": "nq-brain", "nq/pchealth.html": "nq-pc", "nq/market.html": "nq-market", "business/mffu.html": "mffu",
         "jarvis/index.html": "jarvis", "kalshi/index.html": "kalshi", "atlas/index.html": "atlas", "cities/index.html": "cities",
         "brain/index.html": "brain", "settings/index.html": "settings"}   # 12-25 (team wave): nq/index.html keeps ONE effect, the cinema; no motion3d there


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:900]))


def static():
    js = open(os.path.join(OLY, "motion3d.js"), encoding="utf-8").read()
    css = open(os.path.join(OLY, "motion3d.css"), encoding="utf-8").read()
    check("a. no CDN / external URL in the kit", not re.search(r"https?://(?!www\.w3\.org/2000/svg)", js + css), re.findall(r"https?://\S+", js + css)[:3])
    check("a. textContent only (no innerHTML / insertAdjacentHTML / document.write / eval)", not re.search(r"innerHTML|insertAdjacentHTML|document\.write|\beval\(", js))
    kf = re.findall(r"@keyframes\s+[\w-]+\s*\{((?:[^{}]*\{[^}]*\})*)\s*\}", css)
    bad = [k for k in kf if re.search(r"\b(?:width|height|left|top|right|bottom|margin|padding|background-position|box-shadow|filter)\s*:", k)]
    check("a. every @keyframes moves transform / opacity only", kf and not bad, bad[:2])
    check("a. tiers + reduced motion: js reads OlyPerf.tier / prefers-reduced-motion / oly.fx; css has ox-lite, ox-off, @media reduce, ox-hidden",
          all(x in js for x in ("OlyPerf", "prefers-reduced-motion: reduce", "oly.fx", "visibilitychange", "IntersectionObserver"))
          and all(x in css for x in ("html.ox-lite", "html.ox-off", "@media (prefers-reduced-motion: reduce)", "html.ox-hidden")))
    check("a. one shared loop: OlyPerf.raf when the page has it, else ONE requestAnimationFrame chain", "P.raf(tick)" in js and js.count("requestAnimationFrame(") <= 3)
    # lag hotfix 2026-12-07 (PERF: Market globe 42 / 31 fps, map scroll 14-24 fps, Live 47): every widget loop rides OlyPerf.raf(fn, {el: host}),
    # else IO-gated timer-paced rAF; no loop at all with nothing real to move; no hologram / lean / press on a card taller than 0.6 x the screen
    check("a. lag: widget loops on OlyPerf.raf(fn, {el: host, fps}) (IO + rAF fallback, lite <= 30 fps); the globe turns 3 s on its first read / 8 s on a change, a calm net runs no loop",
          "{ el: host, fps: cap }" in js and "T === 'full' ? 60 : 30" in js and "return nRead > 0 && Date.now() < spinTo;" in js and "if (!B.live && !pulses.length) { draw(); return; }" in js
          and js.count("= job(") <= 2)
    check("a. lag: tall cards (> 0.6 screen) get no hologram / lean / press; a touch leans only when held (a scroll never moves a card); "
          "the svg dot breathes 4 times on view, not forever", "function tall(c, h)" in js and "ev.pointerType !== 'touch'" in js and "if (big && tall(t)) return;" in js
          and "html.ox-full .ox-in .ox-dot .ox-dotp { animation: ox-dotp 2.2s ease-in-out 4; }" in css)
    check("a. ASCENSION: no random thinking (no Math.random fire in the brain loop; the header stream needs a PC post)",
          "Math.random() < 0.02" not in js and "var L = post(); if (!L) return;" in js)
    miss = []
    for p, page in PAGES.items():
        s = open(os.path.join(WEB, p), encoding="utf-8").read()
        if not re.search(r"addEventListener\('load',function\(\)\{setTimeout\(function\(\)\{var s=document\.createElement\('script'\);s\.src='\.\./olympus/motion3d\.js\?v=\d+';s\.dataset\.page='" + re.escape(page) + "'", s):
            miss.append(p)
        for m in re.finditer(r"<div data-ox-(?:tick|ekg|clock|globe|brain)\b[^>]*>", s):
            if "height:" not in m.group(0):
                miss.append(p + " slot without height")
    pfx = open(os.path.join(WEB, "trading", "panelfx.js"), encoding="utf-8").read()
    biz = open(os.path.join(WEB, "business", "index.html"), encoding="utf-8").read()
    check("a. every page loads the kit after its load event (one line), every held slot has its height; trading/ through panelfx.js, business/ its own line (2026-12-15)",
          not miss and "olympus/motion3d.js?v=" in pfx and "s.src='../olympus/motion3d.js?v=" in biz and "panelfx.js" not in biz, miss)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# t-bots 12-25: on Live and Brains the log sits in a fold, closed by default (innerText is empty there): its textContent is read, same lines asked
READ = """() => { const q = (s) => [...document.querySelectorAll(s)], O = window.OlyM3;
  const anims = document.getAnimations ? document.getAnimations().filter((a) => { const t = a.effect && a.effect.target; return t && ((t.className && String(t.className.baseVal != null ? t.className.baseVal : t.className).match(/(^|\\s)ox-/)) || (t.closest && t.closest('.ox-tick,.ox-card,.ox-fill,.ox-live,.ox-chart'))) && a.playState === 'running'; }).length : -1;
  return { kit: !!O, tier: O && O.tier(), st: O && O.stats(), off: document.documentElement.classList.contains('ox-off'),
    nums: q('.ox-cnt').map((e) => [e.textContent, e.getAttribute('data-ox-show'), e.getAttribute('data-ox-done'), e.getAttribute('data-ox-to')]),
    tick: ((e) => (e ? e.innerText || e.textContent : ''))(document.querySelector('[data-ox-tick]')), ekg: (document.querySelector('.ox-eklab') || {}).textContent || '',
    clock: (document.querySelector('.ox-cklab') || {}).textContent || '', brain: (document.querySelector('.ox-brain') || { getAttribute: () => null }).getAttribute('data-state'),
    brcap: (document.querySelector('.ox-brcap') || {}).textContent || '', amb: q('.ox-amb').length, burst: q('.ox-burst,.ox-btag').length,
    anims, side: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }"""


def num_of(txt):
    m = re.search(r"[+\-−]?\$(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?", txt) or re.search(r"(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?", txt)
    return float(m.group(1).replace(",", "") + (m.group(2) or "")) if m else None


# t-accounts 12-25: Accounts shows the real gauges (nq/accounts_gauge.js) in place of the kit's vault dials and system log, so the page no longer
# loads the kit; its two boxes and the script are put back here only, to keep testing the kit on that page's own markup.
KIT_ON_ACCOUNTS = """() => { if (window.OlyM3 || document.querySelector('[data-ox-vault]')) return; const m = document.querySelector('main') || document.body;
      for (const k of ['data-ox-tick', 'data-ox-vault']) { const d = document.createElement('div'); d.setAttribute(k, ''); d.style.cssText = 'height:112px;margin:0 0 12px'; m.prepend(d); }
      const s = document.createElement('script'); s.src = '../olympus/motion3d.js?v=5'; s.dataset.page = 'nq-accounts'; document.body.appendChild(s); }"""


def browser():
    try:
        from playwright.sync_api import sync_playwright
        from tests import browser_kit as BK
        from tests.test_motion3d import lite
    except Exception as e:  # noqa: BLE001
        print(f"SKIP b. browser part: {e.__class__.__name__}")
        return
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    now = int(time.time())
    post = lite(now)

    def run(pw_br, page, fix=True, reduced=False, perf=None, extra="", wait=2600, act=None):
        ctx = pw_br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                reduced_motion="reduce" if reduced else "no-preference")
        init = "try{localStorage.setItem('nq.intro','1')}catch(e){};"
        if fix:
            init += "try{localStorage.setItem('olympus.nqfeed.v1'," + json.dumps(json.dumps({"v": 1, "at": now * 1000, "lite": fix if isinstance(fix, dict) else post})) + ")}catch(e){};"
        if perf:
            init += "window.OlyPerf={tier:'" + perf + "',raf:function(f){var on=1;(function g(t){if(!on)return;requestAnimationFrame(g);if(f(t,16)===false)on=0;})();return function(){on=0;};},on:function(){return function(){};}};"
        ctx.add_init_script(init + extra)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)[:200]))
        pg.route("**/ntfy.sh/**", lambda route: route.abort())
        if not fix:   # no PC numbers at all: not the last real report either (board/board.json, t-accounts 12-25)
            pg.route("**/board/board.json*", lambda route: route.abort())
        pg.goto(base + page + ("" if (reduced or perf) else "?oly-tier=full"), wait_until="load", timeout=40000)   # a loaded test machine must not drop OlyPerf to lite
        if page == "nq/accounts.html":
            pg.evaluate(KIT_ON_ACCOUNTS)
        # the NQ desk no longer loads this kit (t-trading 12-25: one effect on that page, half the freeze); its check below reads the cinema only
        pg.wait_for_function("() => document.querySelector('.cine-tag')" if page == "nq/index.html" else "() => window.OlyM3", timeout=20000)
        pg.wait_for_timeout(wait)
        o = pg.evaluate(READ)
        if act:
            o["act"] = act(pg)
        o["errs"] = errs
        ctx.close()
        return o

    try:
        with sync_playwright() as pw:
            br = BK.launch(pw)
            # numbers + ticker on the money pages
            for p in ("nq/accounts.html", "business/index.html", "nq/live.html"):
                o = run(br, p, wait=3200)
                bad = [n for n in o["nums"] if not (n[1] == n[0] and n[2] == "1" and n[3] is not None and num_of(n[0]) == float(n[3]))]
                check(f"b. {p}: every enhanced number ends on its own final text and value ({len(o['nums'])} numbers)", o["kit"] and not bad, bad[:3])
                check(f"b. {p}: no page error, no sideways scroll", not o["errs"] and o["side"] <= 0, (o["errs"][:2], o["side"]))
                if p != "business/index.html":
                    check(f"b. {p}: the system log shows the PC's real lines, never BLITZ / an account id",
                          "Bot running" in o["tick"] and "ATLAS EMA short target +$514" in o["tick"] and not re.search(r"blitz|MFFU|\d{6,}", o["tick"], re.I), o["tick"][:300])
            o = run(br, "nq/live.html", wait=1500)
            check("b. live: the EKG says PC ALIVE for a 90 s old post; the clock reads ET with the sessions",
                  "PC ALIVE" in o["ekg"] and " ET" in o["clock"] and "New York 9:30a-4p" in o["clock"], (o["ekg"], o["clock"]))
            o = run(br, "nq/pchealth.html", fix=False, wait=1500)
            check("b. pc: no post = PC SILENT (flat red), the log waits calmly", "PC SILENT" in o["ekg"] and "waiting" in o["tick"], (o["ekg"], o["tick"]))
            o = run(br, "nq/brains.html", fix=False, wait=1500)
            check("b. brains, no post: the neural net is CALM (no made-up thinking), no header stream", o["brain"] == "calm" and o["amb"] == 0, (o["brain"], o["brcap"], o["amb"]))
            o = run(br, "nq/brains.html", wait=1500)
            check("b. brains, a post: THINKING with the bot's own latest thought", o["brain"] == "live" and "Zlarior 10:40" in o["brcap"], (o["brain"], o["brcap"]))
            dirs = run(br, "nq/market.html", wait=800, act=lambda pg: pg.evaluate(
                "() => [OlyM3.marketDirs('NQ/ES ratio 20-day falling; NQ lagged ES by 0.46%'), OlyM3.marketDirs('VIX 19.26 (15-20), +0.0% today'), OlyM3.marketDirs('the dollar higher, oil falls 2%, bonds bid')]"))["act"]
            check("b. market globe: a ratio / comparison is never read as a move; flat / up / down from a market's own words",
                  dirs[0].get("ES") is None and dirs[1].get("VIX") == "flat" and dirs[2].get("Dollar") == "up" and dirs[2].get("Oil") == "dn" and dirs[2].get("Bonds") == "up", dirs)
            vd = run(br, "business/mffu.html", wait=1500, act=lambda pg: pg.evaluate("""() => {
                const a = document.createElement('article'); a.className = 'ag-card card'; a.id = 'oxTestAcct';
                a.innerHTML = '<h3>Zlarior 50K #9</h3><div class="mf-goal"><p class="mf-goal-h">To pass: make $3,000</p><div class="bar"><i style="width:62%"></i></div></div>'
                  + '<h3>BLITZ</h3><div class="mf-goal"><p>To payout</p><div class="bar"><i style="width:40%"></i></div></div>'
                  + '<h3>Zlarior 25K #8</h3><div class="mf-goal"><p>To payoutNeeds the PC balance</p><div class="bar"><i style="width:0%"></i></div></div>'
                  + '<div class="mf-goal"><p>To payout: plan</p><div class="bar"><i style="width:30%"></i></div></div>';
                document.querySelector('main').prepend(a); OlyM3.scan();
                const v = document.querySelector('[data-ox-vault]'); return { goals: OlyM3.goals(), text: v ? v.innerText : '', state: v && v.getAttribute('data-state') }; }"""))["act"]
            check("b. vault dials: one ring per goal bar the page drew (its own width = the %), named from its card, never a hidden bot, none where the page says it needs the PC",
                  any(g["name"] == "Zlarior 50K #9" and g["lab"] == "to pass" and abs(g["frac"] - 0.62) < 1e-6 for g in vd["goals"]) and "62%" in vd["text"]
                  and "BLITZ" not in vd["text"] and vd["state"] == "live" and not any(g["name"] == "Zlarior 25K #8" for g in vd["goals"]), vd)
            cn = run(br, "nq/index.html", fix=False, wait=3000, act=lambda pg: pg.evaluate("""() => {
                const c = document.querySelector('#cineTrade').getBoundingClientRect();
                const T = [...document.querySelectorAll('.cine-tag')].filter(t => +getComputedStyle(t).opacity > 0.05 && t.getBoundingClientRect().left > -100)
                  .map(t => [t.textContent.slice(0, 16), t.getBoundingClientRect()]);
                const hit = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top, ov = [];
                for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) if (hit(T[i][1], T[j][1])) ov.push([T[i][0], T[j][0]]);
                // 12-18: the new frame (renaissance/chrome.js) has no round zoom-nav button (the old dock's rail is gone; a pinch opens the
                // overview); the card then ends above the tab bar. A page still showing the button: the card ends above it.
                const vis = (e) => e && getComputedStyle(e).display !== 'none' && e.getClientRects().length > 0;
                const z = document.querySelector('.zn-fab'), tb = document.querySelector('nav.oc-tabbar');
                const lim = vis(z) ? z.getBoundingClientRect().top : vis(tb) ? tb.getBoundingClientRect().top : innerHeight - 224;
                return { n: T.length, on: T.filter(x => hit(x[1], c)).map(x => x[0]), ov, bottom: Math.round(c.bottom), fab: Math.round(lim), zn: !!vis(z), bar: !!vis(tb) }; }"""))["act"]
            check("b. NQ Today (cinema, DEMO trade, 390 px): no price chip sits on the trade card or on another chip; the card ends above the zoom-nav button (or the new tab bar)",
                  cn["n"] >= 3 and not cn["on"] and not cn["ov"] and cn["bottom"] <= cn["fab"], cn)
            # milestone: an eval that passed fires once
            won = json.loads(json.dumps(post)); won["pr"]["a"][0]["ps"] = 0
            ctx = br.new_context(viewport={"width": 390, "height": 844})
            ctx.add_init_script("try{localStorage.setItem('olympus.nqfeed.v1'," + json.dumps(json.dumps({"v": 1, "at": now * 1000, "lite": won})) + ")}catch(e){};")
            pg = ctx.new_page(); pg.route("**/ntfy.sh/**", lambda route: route.abort())
            seen = []
            for i in range(2):
                pg.goto(base + "nq/accounts.html?oly-tier=full", wait_until="load"); pg.evaluate(KIT_ON_ACCOUNTS); pg.wait_for_function("() => window.OlyM3", timeout=20000)
                if i == 0:   # wait for the burst itself (a loaded machine is slow), not a fixed time
                    try:
                        pg.wait_for_function("() => document.querySelector('.ox-btag')", timeout=8000)
                    except Exception:  # noqa: BLE001
                        pass
                else:
                    pg.wait_for_timeout(2500)
                seen.append(pg.evaluate("() => [document.querySelectorAll('.ox-burst,.ox-btag').length, (document.querySelector('.ox-btag') || {}).textContent || '', OlyM3.tier()]"))
            ctx.close()
            check("b. milestone: an eval passed (to pass $0) = one gold burst, named; the next visit does not repeat it",
                  seen[0][0] >= 1 and "Eval passed: Zlarior 50K" in seen[0][1] and seen[1][0] == 0, seen)
            # reduced motion / lite / hidden
            o = run(br, "nq/accounts.html", reduced=True, wait=2500)
            check("b. reduced motion: html.ox-off, no kit animation running, numbers final at once, no header stream",
                  o["off"] and o["anims"] == 0 and all(n[2] == "1" and n[1] == n[0] for n in o["nums"]) and o["amb"] == 0 and not o["errs"], (o["off"], o["anims"], o["nums"][:3], o["amb"]))
            o = run(br, "nq/accounts.html", perf="lite", wait=2500)
            check("b. OlyPerf lite: tier lite, no header stream, numbers static (final at once)",
                  o["tier"] == "lite" and o["amb"] == 0 and all(n[2] == "1" for n in o["nums"]), (o["tier"], o["amb"], o["nums"][:3]))
            hid = run(br, "nq/live.html", wait=1500, act=lambda pg: pg.evaluate("""async () => {
                Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange'));
                const a = OlyM3.stats().rafs; await new Promise((r) => setTimeout(r, 1200)); const b = OlyM3.stats();
                return { loop: b.loop, frames: b.rafs - a, hidden: document.documentElement.classList.contains('ox-hidden') }; }"""))["act"]
            check("b. hidden page: the shared loop stops, no frame while hidden (html.ox-hidden pauses the css)", not hid["loop"] and hid["frames"] <= 1 and hid["hidden"], hid)
            # lag hotfix: the globe turns on screen (it has a read), asks no frame once scrolled off; a tall card gets no hologram
            gl = run(br, "nq/market.html", wait=300, act=lambda pg: pg.evaluate("""async () => {
                const w = (ms) => new Promise((r) => setTimeout(r, ms)); for (let i = 0; i < 200 && !(window.OlyM3 && document.querySelector('.ox-globe')); i++) await w(50);
                const g = document.querySelector('.ox-globe');   // the first read turns it 3 s, then it holds still
                // 12-25: the globe now sits low on the page: bring it into view for 'on', then leave to the page top for 'off'
                g.scrollIntoView({ block: 'center', behavior: 'instant' }); await w(150);
                const a = OlyM3.stats().hostFrames; await w(1200); const on = OlyM3.stats().hostFrames - a;
                window.scrollTo({ top: 0, behavior: 'instant' }); await w(700); const b = OlyM3.stats().hostFrames; await w(1500);
                return { on, off: OlyM3.stats().hostFrames - b, read: g && g.getAttribute('data-state'), inview: g && g.classList.contains('ox-in') }; }"""))["act"]
            check("b. lag: the market globe turns on screen right after its read, no frame once it is off screen", gl["off"] == 0 and (gl["on"] >= 3 or gl["read"] != "live") and not gl["inview"], gl)
            ho = run(br, "nq/live.html", wait=1500, act=lambda pg: pg.evaluate("""async () => {
                const m = document.querySelector('main') || document.body, big = document.createElement('section'), small = document.createElement('div');
                big.className = 'm3-card'; big.style.cssText = 'height:1400px;border-radius:12px;background:#111'; small.className = 'm3-card'; small.style.cssText = 'height:120px;border-radius:12px;background:#111';
                m.appendChild(small); m.appendChild(big); OlyM3.scan(); await new Promise((r) => setTimeout(r, 300));
                return { big: big.classList.contains('ox-holo'), small: small.classList.contains('ox-holo'), bigCard: big.classList.contains('ox-card') }; }"""))["act"]
            check("b. lag: a card taller than 0.6 screen is a card but no hologram (no lean layer on a scroll); a small one keeps it", ho["bigCard"] and not ho["big"] and ho["small"], ho)
            # the vault box: no goal bar with a number = no box at all (no placeholder); nq/accounts' own --w goal bars (.ac-bar .fl) = dials
            VB = """() => { const v = document.querySelector('[data-ox-vault]'); if (!v) return null;
                const bars = [...document.querySelectorAll('.ac-bar.goal')].map((b) => [b.querySelector('.lab').textContent, b.querySelector('.fl').style.getPropertyValue('--w')]);
                return { disp: getComputedStyle(v).display, h: Math.round(v.getBoundingClientRect().height), text: v.textContent, dials: v.querySelectorAll('.ox-vd').length,
                  state: v.getAttribute('data-state'), numbered: bars.filter((b) => !/-$/.test(b[0].trim())).length, bars }; }"""
            vb = run(br, "nq/accounts.html", fix=False, wait=2600, act=lambda pg: pg.evaluate(VB))["act"]
            check("b. vault, no PC numbers: no goal bar has a number = the box is gone (display none, 0 px, no 'dials fill...' placeholder)",
                  vb and vb["numbered"] == 0 and vb["disp"] == "none" and vb["h"] == 0 and not vb["text"].strip() and vb["dials"] == 0, vb)
            vb = run(br, "nq/accounts.html", wait=2600, act=lambda pg: pg.evaluate("""async () => {   // two cards the way accounts.js bar() draws them
                const card = (nm, val, w) => '<div class="ac-card" style="border-radius:12px;background:#111"><div class="ac-head"><div class="ac-name"><h2>' + nm + '</h2></div></div>'
                  + '<div class="ac-bar goal"><div class="lab"><span>To pass (target +$3,000)</span><b>' + val + '</b></div><div class="tr"><div class="fl" style="--w:' + w + '"></div></div></div></div>';
                const box = document.createElement('div'); box.innerHTML = card('Zlarior 50K #9', '$1,073', '64%') + card('Zlarior 25K #8', '-', '0%');
                (document.querySelector('main') || document.body).appendChild(box); OlyM3.scan(); await new Promise((r) => setTimeout(r, 300));
                const v = document.querySelector('[data-ox-vault]');
                return { disp: getComputedStyle(v).display, state: v.getAttribute('data-state'), text: v.textContent, goals: OlyM3.goals() }; }"""))["act"]
            check("b. vault, nq/accounts' --w goal bars: a dial for a bar with a number (64%, named from its card), none for a '-' bar, the box shows",
                  vb["disp"] != "none" and vb["state"] == "live" and "64%" in vb["text"] and "Zlarior 50K #9" in vb["text"] and "Zlarior 25K #8" not in vb["text"], vb)
            # a link tile keeps its own children (the Me hub reads a tile's parts): the class, never a node inside it
            lk = run(br, "nq/live.html", wait=1200, act=lambda pg: pg.evaluate("""async () => {
                const m = document.querySelector('main') || document.body, a = document.createElement('a'); a.href = '#'; a.className = 'me-tile test-tile';
                a.style.cssText = 'display:block;width:300px;height:90px;border-radius:12px;background:#111;margin:8px'; a.innerHTML = '<b>Money</b><span>Not connected</span><small>x</small><em>How to connect</em>';
                m.prepend(a); OlyM3.scan(); await new Promise((r) => setTimeout(r, 1500)); return { card: a.classList.contains('ox-card'), kids: a.children.length }; }"""))["act"]
            check("b. a link tile (<a>) becomes a card (press) but gets no node inside: its 4 parts stay 4", lk["kids"] == 4, lk)
            # floaters never lie over text at 390x844 (owner 12-18: the PC pill, the Ask ring and the seal are gone from these pages; the new
            # frame's tab bar is the one thing pinned, and at the end of the page the last line clears it)
            FLOAT = '.nqn-float,.oly-ask-btn,.zn-fab,.oly-home'
            COVER = """(F) => { const STOP = '.nqn-rail,.nqn-dock,nav.oc-tabbar', out = [];
              const textAt = (e, x, y) => { const r = document.createRange(); for (let n = e.firstChild; n; n = n.nextSibling) { if (n.nodeType !== 3 || !n.nodeValue.trim()) continue;
                  r.selectNodeContents(n); for (const b of r.getClientRects()) if (x >= b.left - 1 && x <= b.right + 1 && y >= b.top - 1 && y <= b.bottom + 1) return n.nodeValue.trim().slice(0, 24); } return null; };
              let n = 0;
              for (const f of document.querySelectorAll(F)) {
                const cs = getComputedStyle(f), b = f.getBoundingClientRect(); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0 || !b.width || b.bottom < 0 || b.top > innerHeight) continue;
                n++;
                for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) { const x = b.left + b.width * (i + 0.5) / 6, y = b.top + b.height * (j + 0.5) / 4;
                  for (const e of document.elementsFromPoint(x, y)) { if (f.contains(e) || e === document.documentElement || e === document.body) continue; if (!f.matches(STOP) && e.closest(STOP)) break;
                    const t = textAt(e, x, y); if (t) { out.push(f.className.split(' ')[0] + ' over "' + t + '"'); break; } } }
              }
              return { n, covered: [...new Set(out)] }; }"""
            for pgn in ("nq/index.html", "nq/live.html", "nq/market.html", "nq/accounts.html"):
                cv, end = [], []
                def walk(pg, cv=cv, end=end):
                    H = pg.evaluate("document.scrollingElement.scrollHeight")
                    for y in range(0, max(1, H), 420):   # every screen of the page, top to bottom
                        pg.evaluate(f"window.scrollTo(0, {y})"); pg.wait_for_timeout(120); cv.append(pg.evaluate(COVER, FLOAT))
                    pg.evaluate("window.scrollTo(0, document.scrollingElement.scrollHeight)"); pg.wait_for_timeout(200)
                    end.append(pg.evaluate(COVER, "nav.oc-tabbar"))
                    return cv
                run(br, pgn, wait=2200, act=walk)
                check(f"b. {pgn} at 390x844: no floater (the old PC pill, Ask, grid, home) lies over any text on any screen; at the end of the page the tab bar covers no text",
                      not any(c["covered"] for c in cv) and end and end[0]["n"] == 1 and not end[0]["covered"], [c for c in cv if c["covered"]][:2] or end[:1])
            # one armed rule: the post's "ar" [on, armed]; a stopped PC bot = 0 armed, enabled-only = not armed, the hidden bot never
            ao = run(br, "nq/live.html", wait=600, act=lambda pg: pg.evaluate("""() => { const A = window.NQNAV.armedOf;
                return [A({ ar: { lit: [1, 1], atlas: [1, 0], rapid: [0, 1], blitz: [1, 1] } }).length, A({ ar: { lit: [1, 1] }, pc: { running: false } }).length, A({}) === null]; }"""))["act"]
            check("b. one armed rule (NQNAV.armedOf): ar [on, armed] both 1 = armed; [1, 0] = enabled only; a stopped PC = 0; the hidden bot never",
                  ao == [1, 0, True], ao)
            # brain/: the 3D region tags move with a transform (a moving left / top is a layout shift every frame)
            cl = run(br, "brain/index.html", fix=False, wait=300, extra="""window.__cls = 0; window.__clsSrc = {}; try { new PerformanceObserver((l) => { for (const e of l.getEntries()) { if (e.hadRecentInput) continue; window.__cls += e.value;
                       for (const s of e.sources || []) { const n = s.node, k = n && n.nodeType === 1 ? n.tagName + '.' + (typeof n.className === 'string' ? n.className : '') + '#' + n.id : String(n && n.nodeName); window.__clsSrc[k] = (window.__clsSrc[k] || 0) + e.value; } } }).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}""",
                     act=lambda pg: (pg.wait_for_timeout(4000), pg.evaluate("() => [Math.round(window.__cls * 1000) / 1000, window.__clsSrc, document.documentElement.dataset.mode || '']"))[1])
            check("b. brain/index: layout shift on load < 0.05 (the region tags move with a transform, not left / top)", cl["act"][0] < 0.05, cl["act"])
    finally:
        srv.shutdown()


def main() -> int:
    static()
    if "--no-browser" not in sys.argv:
        browser()
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if RESULTS and all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
