"""The opening film + RIGHT NOW money line + Ops pill on the new Olympus (night-d-intro 2026-12-10): renaissance/index.html (the opener,
the first screen of every launch) and renaissance/home.html (Home), shared parts renaissance/pulse.js + pulse.css, ops() in ren-live.js.

    python -X utf8 -m tests.test_ren_intro            (about 1 min; no network: every request off the local port is aborted or mocked)

a. static: the film's script is the first script in <head> (once per launch = sessionStorage 'ren.intro', never with reduced motion, never
   for an automated browser unless ?intro=1, ?intro=0 = never, ends by 2.25 s, no "Tap to skip" hint (owner 12-18), three quick taps skip
   it and no tap's click during it opens anything); pulse.css has the
   OLYMPUS NIGHT tokens and a reduced-motion block; both pages load pulse.css + pulse.js and link Ops to Bots HQ (bots.html; 12-18: never
   the retired aegis/ops.html); text only.
b. node: ops() from the PC's live report (bot running / bars fresh / market closed / bars stale / NinjaTrader closed / armed n of m / old
   report / no report) and pulse derive() (today's $ from the report, the ATLAS first payout $1,350 line, nothing invented).
c. browser on a FIXTURE PC report (made-up numbers): the opener and Home at 390 and 375 (0 page errors, no sideways scroll, 44 px taps on the
   money line + Ops, layout shift < 0.05), the money line shows the fixture's $ and state, Ops says the fixture's health and goes red on a stale
   feed, the last numbers are kept on the phone and shown as "Last seen" when the report does not load; the film plays (?intro=1), is over by
   2.5 s, one tap leaves it playing (and opens nothing), three quick taps skip it without opening a door, and reduced motion never plays it.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
check = AK.check
REN = os.path.join(WEB, "renaissance")
NOW = int(time.time())
TOPIC = "fixture-intro-topic-0a1b2c3d"
FONTS = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")


def read(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def static():
    idx, home, css, js, rl = read("index.html"), read("today.html"), read("pulse.css"), read("pulse.js"), read("ren-live.js")
    head = idx[idx.find("<head>"):idx.find("</head>")]
    go = head[head.find("<script"):head.find("</script>")]
    f0 = head.find("<script", head.find("</script>"))
    first = head[f0:head.find("</script>", f0)]
    # day-w1211-dash-entry 2026-12-11 (owner: "when I open it, it should open on the home page"): the opener's first script sends every launch to Home
    # (home.html) before anything paints; ?stay=1 / ?intro=1 keep the opener, and the film never runs on the way to Home
    check("a. opener: the first script in <head> goes straight to Home (location.replace home.html), not with ?stay=1 / ?intro=1, never in a frame",
          "location.replace('home.html'" in go and "(stay|intro)=1" in go and "window.top !== window" in go and "window.__renHome = 1" in go)
    check("a. opener: the film's script is the next script in <head>, before any stylesheet (no flash of the plain page), and skips itself on the way to Home",
          f0 < head.find("<link") and "classList.add('ri')" in first and "if (window.__renHome) return;" in first)
    check("a. opener film: once per launch (sessionStorage 'ren.intro'), never with reduced motion or ?intro=0, an automated browser only with ?intro=1, over by 2.25 s",
          "S.getItem('ren.intro')" in first and "S.setItem('ren.intro', '1')" in first and "prefers-reduced-motion: reduce" in first and "intro=0" in first
          and "navigator.webdriver" in first and "intro=1" in first and "setTimeout(done, 2250)" in first)
    check("a. opener film: nothing on screen says skip (no 'Tap to skip' hint, owner 12-18); three quick taps or a key skip it; no tap's click during it opens anything",
          "addEventListener('pointerdown', tap, true)" in first and "addEventListener('keydown', skip, true)" in first and "e.preventDefault(); e.stopPropagation();" in first
          and "Tap to skip" not in idx and "ri-skip" not in idx and "ri-skip" not in css and "if (taps.length >= 3) skip(); else eatClick();" in first
          and "n - taps[taps.length - 1] > 450" in first and "n - taps[0] > 1000" in first)
    # owner 2026-12-17: neon purple on the obsidian Home pages (accent #C084FC, light #7E22CE) replaced the #4baff1 accent
    check("a. pulse.css: graphite (violet retired 2026-12-15) (#121518, #2f3235, #3b3e41, #7a7d80, neon purple #C084FC / #7E22CE (12-17), #77db89, black), film keyframes, a reduced-motion block",
          all(c in css.lower() for c in ("#121518", "#2f3235", "#3b3e41", "#7a7d80", "#c084fc", "#7e22ce", "#77db89", "#000")) and "@keyframes riArt" in css
          and "@media (prefers-reduced-motion: reduce)" in css and not re.search(r"#(8b5a2b|a0522d|6b8e23|808000|556b2f)", css, re.I))
    for name, h in (("index.html", idx), ("today.html", home)):   # today.html = the classic Home since the Deck became Home (12-17)
        check(f"a. {name}: pulse.css + pulse.js + ren-live (early draw), the money line slots, Ops -> Bots HQ (bots.html, not the retired aegis/ops.html)",
              'href="pulse.css?v=' in h and 'src="pulse.js?v=' in h and "data-ren-early" in h and 'id="pulse"' in h and 'id="pzToday"' in h
              and 'id="pzBots"' in h and 'id="pzPay"' in h and re.search(r'<a class="ops" id="ops" href="bots\.html"', h))
    check("a. Home (design 8, day-home8 2026-12-10): the timeline first screen, then the money line, then the briefing; the headline only shows when the bot is down",
          0 < home.find('id="h8Tl"') < home.find('id="pulse"') < home.find('id="hBrief"') and 'id="hHead"' in home and "hidden>" in home[home.find('id="hHead"'):home.find('id="hHead"') + 200])
    hosts = sorted(set(u for t in (js, css) for u in re.findall(r"https?://[^\s\"'`)<>]+", t)))
    check("a. pulse.js: text only (no innerHTML), storage in try / catch, no outside host", "innerHTML" not in js and "try { localStorage.setItem(KEY" in js and not hosts, hosts)
    bad = []
    for dp, _dn, fns in os.walk(WEB):
        for fn in fns:
            if fn.endswith(".html"):
                with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as fh:
                    if "this.media=\\'all\\'" in fh.read():
                        bad.append(os.path.relpath(os.path.join(dp, fn), WEB))
    check("a. no page writes the font onload as this.media=\\'all\\' (a JS syntax error: the font stays media=print, Inter never applies)", not bad, bad[:10])
    check("a. ren-live.js: ops() exported, early draw only on pages that ask (data-ren-early)", "export function ops(" in rl and "hasAttribute('data-ren-early')" in rl)

    # round 2 (2026-12-10): money first + "as of" on the CRONOS apps and Data City, OLYMPUS NIGHT only under the night look
    fc, fj, fi = read("../fates/fates.css"), read("../fates/fates.js"), read("../fates/index.html")
    check("a2. Fates: the LIVE line + the real $ gauge come right under the verdict (weak / hud order 1, caption / buttons 2; DOM untouched), wording 'the odds below'",
          "#weak, #hud { order: 1; }" in fc and "#cap, #ui > .bottom, #nogl { order: 2; }" in fc and "the odds below are for exactly this state" in fj
          and fi.find('id="live"') > fi.find('id="hud"'))
    night = lambda css: [b for b in re.findall(r'html\[data-oly-theme="night"\][^{]*\{([^}]*)\}', css)]
    check("a2. Fates / Pantheon / Odeon: a night block (black + violet, gold #4baff1, mint #77db89), no theme slot defined, no brown",
          all(any("#4baff1" in b for b in night(read("../" + f))) and any("#77db89" in b for b in night(read("../" + f))) and "--oly-th-" not in "".join(night(read("../" + f)))
              for f in ("fates/fates.css", "pantheon/pantheon.css", "odeon/odeon.css")))
    oi, oa = read("../odeon/index.html"), read("../odeon/app.js")
    check("a2. Odeon: the trade's $ chip beside the clock, from trades.json usd, hidden on the demo reel, text only",
          'id="usdBadge" class="badge usd" hidden' in oi and "ub.hidden = !ok || S.demo" in oa and "Math.round(tr.usd)" in oa)
    du = read("../datacity/ui.js")
    check("a2. Data City: the 'data to <day> · N days old' chip first (after DEMO), the age from the date only",
          "export function dataAge(" in du and du.find("dataAge(model.last_day)") < du.find("' tried'") and "T21:00:00Z" in du)


HARNESS = r"""
const [rl, pu, nowS] = process.argv.slice(2);
const R = await import(rl), P = await import(pu), now = +nowS;
const lite = (x) => ({ kind: 'le-live', t: now - 60, pc: { running: true }, pc_verdict: { code: 'TRADING', t: now - 60 },
  reporter: { t: now - 60, nt: true, market_open: true, problems: [] }, ar: { lit: [1, 1], atlas: [1, 1], rapid: [0, 0] }, ...x });
const pc = { state: 'flat', heardT: now - 60 }, rep = (x) => ({ t: now - 60, nt: true, market_open: true, problems: [], ...x });
const o = {
  ok: R.ops(lite({}), pc, now),
  closed: R.ops(lite({ reporter: rep({ market_open: false }) }), pc, now),
  stale: R.ops(lite({ reporter: rep({ problems: ['feed_stale'] }) }), pc, now),
  nt: R.ops(lite({ reporter: rep({ nt: false, problems: ['nt_down'] }) }), pc, now),
  arm: R.ops(lite({ ar: { lit: [1, 1], atlas: [1, 0] } }), pc, now),
  old: R.ops(lite({}), { state: 'flat', heardT: now - 1800 }, now),
  down: R.ops(lite({ pc: { running: false }, reporter: rep({ problems: ['bot_down'] }) }), { state: 'down', heardT: now - 60 }, now),
  none: R.ops(null, pc, now),
};
const m = R.model({ lite: lite({ day_pnl: -42.4 }), home: null }, now);
o.derive = P.derive(m, now);
o.derivePay = P.derive({ ...m, atlas: { profit: 635, toGo: 715, goal: 1350 }, accounts: [{}, {}] }, now);
o.deriveReady = P.derive({ ...m, atlas: { profit: 1400, toGo: 0, goal: 1350 } }, now);
o.modelOps = m.ops;
const mNt = R.model({ lite: lite({ day_pnl: -42.4, nt: { t: now - 60, a: [['1111', 'mffu50k_eval', 'F', 0, 50100, 100, 0], ['2222', 'atlas', 'S1', -15, 600, 40, 0], ['3333', null, 'F', 0, 900, 999, 0], ['4444', 'blitz', 'F', 0, 500, 500, 0], ['5555', 'rapid1', 'F', 0, 25000, 70, 900], ['6666', 'fresh25', 'F', 0, null, null, null]] } }), home: null }, now);
o.deriveNt = P.derive(mNt, now).today;
const mOld = R.model({ lite: lite({ day_pnl: -42.4, nt: { t: now - 3600, a: [['2222', 'atlas', 'S1', 0, 600, 40, 0]] } }), home: null }, now);
o.deriveNtOld = P.derive(mOld, now).today;
console.log(JSON.stringify(o));
"""


def node_part():
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False)
        return
    tmp = tempfile.mkdtemp(prefix="renintro-")
    try:
        h = os.path.join(tmp, "h.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, "file://" + os.path.join(REN, "ren-live.js"), "file://" + os.path.join(REN, "pulse.js"), str(NOW)], capture_output=True, text=True, timeout=120)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node harness runs", False, r.stderr[-800:])
        return
    o = json.loads(r.stdout)
    check("b. ops: healthy report = ok 'Bot running · Bars fresh · 2 armed' (an account that is off is not counted)", o["ok"]["level"] == "ok" and o["ok"]["text"] == "Bot running · Bars fresh · 2 armed", o["ok"])
    check("b. ops: market closed is not a problem ('Market closed', still ok)", o["closed"]["level"] == "ok" and "Market closed" in o["closed"]["text"], o["closed"])
    check("b. ops: the PC's FEED STALE flag = red 'Bars stale'; NinjaTrader closed = red", o["stale"]["level"] == "bad" and "Bars stale" in o["stale"]["text"]
          and o["nt"]["level"] == "bad" and "NinjaTrader closed" in o["nt"]["text"], (o["stale"], o["nt"]))
    check("b. ops: an account on but not armed = warn '1 of 2 armed'; a 30-min-old report = warn with its age", o["arm"]["level"] == "warn" and "1 of 2 armed" in o["arm"]["text"]
          and o["old"]["level"] == "warn" and "30 min ago" in o["old"]["text"], (o["arm"], o["old"]))
    check("b. ops: bot down = red 'Bot down' (nothing else claimed); no report = no word, never green", o["down"]["level"] == "bad" and o["down"]["text"] == "Bot down"
          and o["none"]["has"] is False and o["none"]["level"] == "wait", (o["down"], o["none"]))
    d = o["derive"]
    check("b. derive: today's $ = the report's day P&L (-42.4), bots = the model's state, no ATLAS numbers = no payout claimed, ops carried",
          d["today"]["v"] == -42.4 and d["bots"]["state"] == "flat" and d["pay"]["has"] is False and d["ops"]["level"] == "ok" and o["modelOps"]["has"] is True, d)
    check("b. derive: today's $ = NinjaTrader's own realized + open over every account it reports ($100 + $40 - $15 open = $125, 2 accounts; rows with no id / paper / old / no $ are not counted)",
          o["deriveNt"] == {"v": 125, "open": -15, "n": 2, "src": "nt"}, o["deriveNt"])
    check("b. derive: NinjaTrader rows with no account id, a paper/BLITZ id, a row over 10 min old or a report over 30 min old are not counted (falls back to the bot's -$42.40)",
          o["deriveNtOld"]["src"] == "bot" and o["deriveNtOld"]["v"] == -42.4, o["deriveNtOld"])
    check("b. derive: ATLAS $635 of $1,350 -> $715 to go, 47%; at $1,400 -> ready (to go 0)", o["derivePay"]["pay"] == {"has": True, "toGo": 715, "pct": 47, "bal": 635}
          and o["deriveReady"]["pay"]["toGo"] == 0, (o["derivePay"]["pay"], o["deriveReady"]["pay"]))


def ndjson(lite):
    return "\n".join(json.dumps({"id": "x", "time": NOW - 60, "event": "message", "topic": TOPIC, "message": json.dumps(lite)}) for _ in (0,)) + "\n"


def fixture_lite(**x):
    base = {"v": 1, "kind": "le-live", "lite": True, "t": NOW - 120, "day_pnl": 123.4, "pc": {"running": True, "position": False, "model_state": "fixture: scanning"},
            "pc_verdict": {"code": "TRADING", "label": "FIXTURE", "level": "good", "t": NOW - 120},
            "reporter": {"t": NOW - 120, "server": True, "nt": True, "market_open": True, "problems": []}, "ar": {"lit": [1, 1], "atlas": [1, 1], "rapid": [1, 0]},
            "nt": {"t": NOW - 120, "a": [["1111", "mffu50k_eval", "F", 0, 50100, 100, 0], ["2222", "atlas", "S1", -15, 600, 40, 0], ["3333", None, "F", 0, 900, 999, 0]]}}
    base.update(x)
    return base


def browser():
    feed = json.dumps({"ntfy": "https://ntfy.sh", "topic": TOPIC})
    srv, origin = AK.serve(overrides={"/status_feed.json": feed, "/home.json": None, "/money/truth.json": None, "/board/board.json": None})   # 12-18: no board copy either (ren-live falls back on its PC last report)
    good, stale = ndjson(fixture_lite()), ndjson(fixture_lite(reporter={"t": NOW - 120, "nt": True, "market_open": True, "problems": ["feed_stale"]},
                                                               pc_verdict={"code": "FEED", "label": "FEED STALE", "level": "bad", "t": NOW - 120}))
    cls_js = """() => new Promise((res) => { let v = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) v += e.value; }).observe({ type: 'layout-shift', buffered: true }); setTimeout(() => res(v), 60); })"""
    taps_js = """() => [...document.querySelectorAll('#pulse a, #ops')].filter((e) => getComputedStyle(e).display !== 'none').map((e) => { const r = e.getBoundingClientRect();
      return r.width && r.height && (r.width < 43.5 || r.height < 43.5) ? (e.id || e.className) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) : ''; }).filter(Boolean)"""
    pulse_js = """() => ({ today: document.getElementById('pzToday').textContent, bots: document.getElementById('pzBots').textContent, pay: document.getElementById('pzPay').textContent,
      ops: document.getElementById('opsT').textContent, todayS: document.getElementById('pzTodayS').textContent, lvl: document.getElementById('ops').getAttribute('data-lvl'), state: document.getElementById('pulse').getAttribute('data-state'),
      note: (document.getElementById('pzNote') || {}).textContent || '', kept: (() => { try { return localStorage.getItem('ren.pulse.v1'); } catch (e) { return null; } })() })"""
    try:
        with AK.browser() as br:
            kept = None
            for w, h in ((390, 844), (375, 667)):
                for rel in ("index.html?stay=1", "today.html"):   # today.html = the classic Home with the money line (the Deck is Home since 12-17); ?stay=1: the opener itself (w1211 dash-entry: a plain launch goes on to Home)
                    ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={TOPIC: good})
                    p.goto(f"{origin}/renaissance/{rel}", wait_until="load")
                    p.wait_for_function("document.getElementById('ops').getAttribute('data-lvl') !== 'wait'", timeout=20000)
                    p.wait_for_timeout(600)
                    r = p.evaluate(pulse_js)
                    pe = [x for x in errs if "Failed to load" not in x]
                    offs = [u for u in off if not u.startswith(FONTS)]
                    cls = p.evaluate(cls_js)
                    check(f"c. {rel} {w}x{h}: 0 page errors, no sideways scroll, only local requests (+ fonts, the mocked PC feed), 44 px taps on the money line + Ops, layout shift < 0.05",
                          not pe and AK.no_sideways(p) and not offs and not p.evaluate(taps_js) and cls < 0.05, (pe[:3], offs[:3], p.evaluate(taps_js), round(cls, 3)))
                    check(f"c. {rel} {w}: the money line = the fixture report (NinjaTrader's +$125 today incl. -$15 open, Live · flat), no ATLAS numbers -> no payout claimed; Ops amber 'Bot running · Bars fresh · 2 of 3 armed' (one account on but not armed)",
                          r["today"] == "+$125" and "−$15 open" in r["todayS"] and r["bots"] == "Live · flat" and r["pay"] == "—" and r["lvl"] == "warn" and r["ops"].startswith("Bot running · Bars fresh · 2 of 3 armed")
                          and r["state"] == "live", r)
                    kept = r["kept"] or kept
                    ctx.close()
            check("c. the last real numbers are kept on this phone (ren.pulse.v1) after a fresh report", bool(kept) and json.loads(kept)["today"]["v"] == 125, kept)
            # a stale feed turns Ops red
            ctx, p, errs, seen, off = AK.page(br, origin, mock={TOPIC: stale})
            p.goto(f"{origin}/renaissance/today.html", wait_until="load")
            p.wait_for_function("document.getElementById('ops').getAttribute('data-lvl') !== 'wait'", timeout=20000)
            r = p.evaluate(pulse_js)
            check("c. Home: the PC's FEED STALE flag turns Ops red 'Bars stale'", r["lvl"] == "bad" and "Bars stale" in r["ops"], r)
            ctx.close()
            # no report at all: the kept numbers, marked "Last seen"
            ctx, p, errs, seen, off = AK.page(br, origin, storage={"ren.pulse.v1": kept})
            p.goto(f"{origin}/renaissance/today.html", wait_until="load")
            p.wait_for_timeout(2500)
            r = p.evaluate(pulse_js)
            check("c. Home without a report: the kept numbers, marked 'Last seen <time>' (never shown as live)", r["state"] == "cached" and r["today"] == "+$125" and r["note"].startswith("Last seen"), r)
            ctx.close()
            # the film
            ctx, p, errs, seen, off = AK.page(br, origin, mock={TOPIC: good})
            p.goto(f"{origin}/renaissance/index.html?intro=1", wait_until="commit")
            p.wait_for_selector("html.ri", timeout=3000, state="attached")
            t0 = time.time()
            p.wait_for_function("!document.documentElement.classList.contains('ri')", timeout=4000, polling=50)
            took = time.time() - t0
            check("c. opener ?intro=1: the film plays and is over within 2.5 s", took < 2.5, round(took, 2))
            p.goto(f"{origin}/renaissance/index.html?intro=1", wait_until="domcontentloaded")
            p.wait_for_timeout(300)
            box = p.evaluate("() => { const r = document.querySelector('.door').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }")
            says = p.evaluate("/skip/i.test(document.body.innerText)")
            p.mouse.click(box[0], box[1])
            p.wait_for_timeout(300)
            check("c. opener: nothing on screen says skip, and one tap on a door during the film leaves it playing and opens nothing",
                  not says and p.evaluate("document.documentElement.classList.contains('ri')") and "/renaissance/index.html" in p.url, (says, p.url))
            p.goto(f"{origin}/renaissance/index.html?intro=1", wait_until="domcontentloaded")
            p.wait_for_timeout(300)
            for _ in range(3):
                p.mouse.click(box[0], box[1])
            p.wait_for_timeout(400)
            check("c. opener: three quick taps on a door skip the film at once and open nothing (still on the opener)",
                  not p.evaluate("document.documentElement.classList.contains('ri')") and "/renaissance/index.html" in p.url, p.url)
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, reduced=True, mock={TOPIC: good})
            p.goto(f"{origin}/renaissance/index.html?intro=1", wait_until="domcontentloaded")
            check("c. opener with reduced motion: no film, even with ?intro=1", not p.evaluate("document.documentElement.classList.contains('ri')"))
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    node_part()
    browser()
    AK.finish()
