"""DASH v5 lane "journal" (2026-12-03): the NQ TRADE JOURNAL module (nq/x-journal.js + x-journal.css, lab page nq/lab-journal.html).
  a. static   ES module on the replay engine (replaycore.js) + sharecard.js; text only (no innerHTML / eval / document.write); localStorage
              only inside try/catch and only for notes; GET only (no POST); no outside URL; OLYMPUS NIGHT colours (no cyan / brown / olive)
  b. demo     ?demo=1: 10 DEMO cards newest first, month separators, the filters (account / bot / result / month) and the search cut
              the list, tapping a card opens the full-screen replay that plays (frames drawn, playhead moves), the caption narrates the
              sweep -> the entry -> the exit, scrub + speed + close work, a note saves to this phone and is back after a reload, Share
              makes a PNG (download path) with no error
  c. real     the fixture trades.json: only src "live" rows (backtest / paper never), BLITZ never, no account digits on screen, every
              card says its source date; a day with bars = "5-min bars", a day without = "SKETCH" (never made-up mid-trade $)
  d. layout   390: no sideways scroll, taps >= 44 px; reduced motion: no autoplay (the end shown); 1440: two columns; no console error
    python -X utf8 -m tests.test_dash_journal [--static]
"""
from __future__ import annotations

import datetime as dt
import json
from zoneinfo import ZoneInfo
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
NQ = os.path.join(AK.WEB, "nq")
JS = AK.read(os.path.join(NQ, "x-journal.js"))
CSS = AK.read(os.path.join(NQ, "x-journal.css"))
LAB = AK.read(os.path.join(NQ, "lab-journal.html"))


def static():
    check("a. module imports the replay engine + sharecard (reuse, no rewrite)", "./replaycore.js" in JS and "./sharecard.js" in JS and "C.frame(" in JS)
    check("a. text only: no innerHTML / outerHTML / insertAdjacentHTML / eval / document.write",
          not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|\beval\(|document\.write|new Function", JS + LAB))
    code = "\n".join(ln for ln in JS.splitlines() if not ln.lstrip().startswith("//"))
    uses = [ln for ln in code.splitlines() if "localStorage" in ln]
    check("a. localStorage only for the notes, each use inside try", len(uses) >= 2 and all("try {" in ln.split("localStorage")[0] and "NOTE_KEY" in ln for ln in uses), uses)
    check("a. GET only, no outside URL", "method: 'POST'" not in JS and not re.search(r"https?://", JS.replace("import.meta.url", "").replace("http://www.w3.org/2000/svg", "")))
    check("a. OLYMPUS NIGHT: violet / gold / mint, no cyan, brown or olive", all(c in CSS for c in ("#9d59ee", "#f1c14b", "#77db89", "#000"))
          and not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|#a52a2a", CSS + JS, re.I))
    check("a. reduced motion handled (CSS + JS)", "prefers-reduced-motion" in CSS and "REDUCE" in JS)
    check("a. the notes say they stay on this phone", "Saved on this phone only" in JS)
    TUN = AK.read(os.path.join(NQ, "x-journal-tunnel.js"))
    check("a. v7 budget (3D lane): x-journal.js + x-journal-tunnel.js <= 140 KB, the tunnel lazy (dynamic import), css <= 32 KB",
          len(JS.encode()) + len(TUN.encode()) <= 140000 and "import('./x-journal-tunnel.js" in JS and len(CSS.encode()) <= 32000, (len(JS.encode()), len(TUN.encode()), len(CSS.encode())))
    check("a. v7 tunnel: 3D only through NQX.gl.view, text only, no own context", "G.view(" in TUN and not re.search(r"innerHTML|getContext\(['\"]webgl", TUN))
    check("a. v6: 3D only through CSS (the flip / tilt / plane); no own WebGL context, no three.js", "preserve-3d" in CSS and "rotateY(180deg)" in CSS
          and not re.search(r"getContext\(['\"](webgl|experimental-webgl)|three\.module|three\.js|from 'three", JS, re.I))
    check("a. v6: no emoji (SVG line icons)", not re.search("[\U0001F300-\U0001FAFF]", JS))
    check("a. livecore + sharecard load lazily (dynamic import)", "import('./livecore.js" in JS and "import('./sharecard.js" in JS
          and not re.search(r"^import .*(livecore|sharecard)", JS, re.M))
    check("a. hook window.NQX.journal.mount", "window.NQX.journal" in JS and "mount" in JS)


def fixture():
    """trades.json: 2 live trades (one on a replay day with bars, one without), a backtest row, a paper row and a BLITZ row"""
    base = json.load(open(os.path.join(AK.WEB, "trading", "trades.json"), encoding="utf-8"))
    live = [t for t in base["trades"] if t.get("src") == "live"]
    keep = [t for t in live if t["day"] in ("2026-11-17", "2026-10-28", "2026-11-06", "2026-11-18")]
    nobars = dict(keep[0], id="live.z50k.2026-09-02_0400_long", day="2026-09-02", t=1788336000, xt=1788339600, a4="7316")
    bt = dict(keep[0], src="backtest", id="backtest.x", t=keep[0]["t"] - 86400 * 3)
    pp = dict(keep[0], src="paper", id="paper.x", t=keep[0]["t"] - 86400 * 4)
    blitz = dict(keep[0], acct="acctc", ak="blitz", an="BLITZ 50K", id="live.blitz.x", t=keep[0]["t"] - 86400 * 5)
    d = dict(base, trades=keep + [nobars, bt, pp, blitz])
    return json.dumps(d), keep


def feed_fixture():
    """a PC status post + chart post: one LIT long on 11-27 on the 50K (the bot's fill 26,210.50 in the chart post) and the 25K #2 (no fill
    = an estimate), ATLAS 25K funded since 11-17 (mf sd), the evals' stages (life); l4 digits that must never show"""
    et = ZoneInfo("America/New_York")
    t = int(dt.datetime(2026, 11, 27, 10, 10, tzinfo=et).timestamp())
    xt = t + 1800
    lite = {"t": int(dt.datetime.now().timestamp()) - 120,
            "at": {"t": t, "a": [{"id": "mffu50k_eval", "l4": "9991", "tr": [[t, xt, 1, 2, 26287.25, 26210.75, 26440.25, "STOP", -307.0, -1.0]]},
                                  {"id": "b25k_2", "l4": "9992", "tr": [[t, xt, 1, 1, 26287.25, 26210.75, 26440.25, "STOP", -153.5, None]]}]},
            "life": {"acc": {"atlas": {"stage": "funded"}, "lit": {"stage": "eval"}, "x:b25k_2": {"stage": "eval"}}},
            "mf": {"a": [{"id": "atlas", "nm": "ATLAS 25K funded", "sd": "2026-11-17", "l4": "9993"}, {"id": "mffu50k_eval", "nm": "Zlarior 50K", "sd": "2026-10-19"}]}}
    bars = {"closed": [{"k": "z50k", "s": 1, "q": 2, "t": t, "e": 26287.25, "xt": xt, "x": 26210.5, "usd": -307.0, "r": -1.0, "why": "STOP"}]}
    return lite, bars


def browser():
    body, keep = fixture()
    srv, origin = AK.serve({"/trading/trades.json": body, "/nq/week_review.json": None})   # the review gets its own section (f)
    lab = f"{origin}/nq/lab-journal.html"
    ready = "window.NQX && NQX.journal.last && NQX.journal.last.ready()"
    try:
        with AK.browser() as br:
            # ---------------------------------------------------------------- b. demo
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.route(re.compile(r"x-gl\.(js|css)"), lambda r: r.abort())   # the shared 3D engine's own start-up is the gl lane's budget, not this module's
            p.goto(lab + "?demo=1")
            p.wait_for_function(ready, timeout=60000)
            p.wait_for_timeout(600)
            lt = p.evaluate("""new Promise((res) => { const out = []; try { new PerformanceObserver((l) => l.getEntries().forEach((e) => out.push(e.duration))).observe({ type: 'longtask', buffered: true }); } catch (e) {} setTimeout(() => res(out), 300); })""")
            check("d. no task > 120 ms on load", all(x <= 120 for x in lt), lt)
            n = p.eval_on_selector_all(".xj-card", "a => a.length")
            check("b. demo: 10 cards, stamped DEMO", n == 10 and "DEMO" in p.inner_text(".xj-badge"), n)
            ts = p.evaluate("NQX.journal.last.S.view.map(t => t.t)")
            check("b. newest first", ts == sorted(ts, reverse=True), ts[:4])
            check("b. month separators", p.eval_on_selector_all(".xj-month", "a => a.length") >= 2)
            p.evaluate("document.querySelector('.xj-card').scrollIntoView()")
            p.wait_for_function("[...document.querySelectorAll('.xj-thumb canvas')].slice(0, 2).every(c => c.dataset.kind)", timeout=10000)
            p.evaluate("window.scrollTo(0, 0)")
            check("b. thumbnails drawn from bars", p.evaluate("[...document.querySelectorAll('.xj-thumb canvas')].slice(0, 2).every(c => c.dataset.kind === 'bars')"))
            p.click(".xj-chip[data-k=bot][data-v=ATLAS]")
            bots = p.evaluate("NQX.journal.last.S.view.map(t => t.bot)")
            check("b. bot filter: ATLAS only", bots and set(bots) == {"ATLAS"}, bots)
            p.click(".xj-chip[data-k=res][data-v=win]")
            check("b. result filter: wins only", set(p.evaluate("NQX.journal.last.S.view.map(t => t.res)")) == {"win"})
            p.click(".xj-chip[data-k=bot][data-v=ATLAS]")
            check("b. tapping a pressed chip clears it", p.evaluate("NQX.journal.last.S.f.bot") == "all")
            p.click(".xj-chip[data-k=res][data-v=all]")
            p.click(".xj-tlbtn[data-k=month][data-v='2026-11']")
            check("b. timeline month tap: Nov only", set(p.evaluate("NQX.journal.last.S.view.map(t => t.month)")) == {"2026-11"})
            p.click(".xj-tlbtn[data-k=month][data-v='2026-11']")
            check("b. tap again: all months", p.evaluate("NQX.journal.last.S.f.month") == "all")
            bars = p.evaluate("[...document.querySelectorAll('.xj-tld')].map(e => e.className)")
            check("b. timeline: a bar a day, wins / losses coloured, the demo gap hatched", any("up" in b for b in bars) and any("dn" in b for b in bars)
                  and sum("gap" in b for b in bars) == 5, bars[:10])
            # the 3D flip
            cid = p.evaluate("NQX.journal.last.S.view[0].id")
            p.click(f".xj-card[data-id='{cid}'] .xj-thumb")
            p.wait_for_timeout(700)
            fl = p.evaluate(f"(() => {{ const a = document.querySelector('.xj-card[data-id=\"{cid}\"]'); return [a.classList.contains('is-flipped'), getComputedStyle(a.querySelector('.xj-flip')).transform, a.querySelector('.xj-back').textContent]; }})()")
            check("b. tap a card: it flips (3D) to the back: why / rule / time", fl[0] and fl[1] not in ("none", "") and "Closed by" in fl[2] and "In trade" in fl[2], fl)
            p.click(f".xj-card[data-id='{cid}'] .xj-flipb")
            check("b. the flip button turns it back", not p.evaluate(f"document.querySelector('.xj-card[data-id=\"{cid}\"]').classList.contains('is-flipped')"))
            p.click(".xj-filters .xj-ico")
            check("b. the search icon opens the search box", p.is_visible(".xj-search"))
            p.fill(".xj-search", "macd")
            p.wait_for_timeout(400)
            v = p.evaluate("NQX.journal.last.S.view.map(t => t.member)")
            check("b. search 'macd' finds the MACD trades only", v and set(v) == {"MACD"}, v)
            p.fill(".xj-search", "zzzz")
            p.wait_for_timeout(400)
            check("b. no match says so", "No trade matches" in p.inner_text(".xj-list"))
            p.fill(".xj-search", "")
            p.wait_for_timeout(400)
            p.wait_for_timeout(500)   # v7: numbers decode in (~300 ms)
            check("b. hero in $ first, R second", re.search(r"^[+-]\$[\d,]+$", p.inner_text(".xj-herov")) is not None and p.inner_text(".xj-heror").endswith("R"))
            # the replay
            first = p.evaluate("NQX.journal.last.S.view[3].id")
            p.click(f".xj-card[data-id='{first}'] .xj-play")
            p.wait_for_selector(".xj-ov", timeout=5000)
            p.wait_for_timeout(1200)
            f1 = p.evaluate("NQX.journal.last.S.R.frames")
            pos = p.evaluate("NQX.journal.last.S.R.p")
            check("b. replay opens full-screen and plays (frames drawn, playhead moves)", f1 > 5 and pos > 0, (f1, pos))
            box = p.eval_on_selector(".xj-ov", "e => { const r = e.getBoundingClientRect(); return [r.width, r.height]; }")
            check("b. the overlay covers the screen", box[0] >= 389 and box[1] >= 843, box)
            p.evaluate("NQX.journal.last.pause(); NQX.journal.last.seek(0)")
            c0 = p.inner_text(".xj-cap")
            p.evaluate("const R = NQX.journal.last.S.R; NQX.journal.last.seek(R.F.entryI + 1.5)")
            c1 = p.inner_text(".xj-cap")
            p.evaluate("NQX.journal.last.seek(NQX.journal.last.S.R.n - 1)")
            c2 = p.inner_text(".xj-cap")
            check("b. caption narrates: setup -> in the trade -> out", ("swept" in c0.lower() or "watching" in c0.lower()) and "In the trade" in c1 and c2.startswith("Out at"), (c0, c1, c2))
            check("b. LIT entry line mentions the sweep + stop 1 tick beyond", p.evaluate(
                "(() => { const t = NQX.journal.last.S.R.t; return NQX.journal.caption(t, t.t, null); })()").count("tick") == 1)
            p.click(".xj-speed button[data-v='8']")
            check("b. speed 8x", p.evaluate("NQX.journal.last.S.R.speed") == 8)
            p.click(".xj-notes > summary")
            p.fill(".xj-ta", "Clean sweep, would take again")
            p.wait_for_timeout(600)
            p.keyboard.press("Escape")
            check("b. Escape closes the replay", p.query_selector(".xj-ov") is None)
            check("b. the card shows it has a note", p.query_selector(f".xj-card[data-id='{first}'] .xj-hasnote") is not None)
            p.reload()
            p.wait_for_function(ready, timeout=60000)
            p.click(f".xj-card[data-id='{first}'] .xj-play")
            p.wait_for_selector(".xj-ta")
            check("b. the note is back after a reload (this phone only)", p.input_value(".xj-ta") == "Clean sweep, would take again")
            with p.expect_download(timeout=15000) as dl:
                p.click(".xj-share")
            check("b. Share makes a PNG", dl.value.suggested_filename.endswith(".png"), dl.value.suggested_filename)
            p.keyboard.press("Escape")
            check("d. 390 demo: no sideways scroll", AK.no_sideways(p))
            bad = p.evaluate("""() => [...document.querySelectorAll('#journal button, #journal input, #journal textarea')].filter(e => {
              const r = e.getBoundingClientRect(); return r.width && (r.width < 43.5 || r.height < 43.5); }).map(e => e.className)""")
            check("d. taps >= 44 px", not bad, bad)
            check("b/d. no console error, nothing off the origin (Google Fonts allowed by the brief)", not errs and not [u for u in off if not u.startswith("https://fonts.g")], (errs, off))
            ctx.close()
            # ---------------------------------------------------------------- c. real
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(lab)
            p.wait_for_function(ready, timeout=60000)
            p.wait_for_timeout(1500)
            cls = p.evaluate("""new Promise((res) => { let v = 0; try { new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) v += e.value; })).observe({ type: 'layout-shift', buffered: true }); } catch (e) {} setTimeout(() => res(v), 300); })""")
            check("d. CLS < 0.05 (placeholders hold the final heights)", cls < 0.05, cls)
            S = p.evaluate("NQX.journal.last.S.all.map(t => ({src: t.src, acct: t.acct, day: t.etDay, id: t.id}))")
            check("c. real: the live rows only (no backtest / paper / BLITZ)", len(S) == 5 and all(x["src"] == "upload" for x in S), S)
            txt = p.inner_text("#journal")
            check("c. BLITZ never on screen", "blitz" not in txt.lower())
            check("c. no account digits on screen", not re.search(r"\b60(16|17|18)\b", txt) and "a4" not in txt, re.findall(r"\b\d{4}\b", txt)[:20])
            chip = p.inner_text(".xj-chipbox").strip()
            ds = p.evaluate("!!document.querySelector('.xj-chipbox .x-age:not(.xj-badge)')")   # x-design's shared age chip (when loaded)
            check("c. the chip + every card says its source date", (ds or "REAL" in chip)
                  and p.eval_on_selector_all(".xj-card .xj-srcd", "a => a.every(e => /upload to 20\\d\\d-\\d\\d-\\d\\d/.test(e.textContent))"))
            age = p.evaluate("(() => { const e = document.querySelector('.xj-chipbox > *'); return [e.textContent, e.className, e.getAttribute('data-age')]; })()")
            check("c. one chip: the data age, red/stale when only an old upload (to Nov 18)",
                  (re.fullmatch(r"REAL · to Nov 18 · \d+ d old", age[0]) and "old" in age[1]) or (age[0] == "STALE Nov 18" and age[2] == "stale"), age)
            p.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            p.wait_for_timeout(1500)
            kinds = p.evaluate("Object.fromEntries([...document.querySelectorAll('.xj-thumb canvas')].map(c => [NQX.journal.last.S.byId[c.dataset.id].etDay, c.dataset.kind]))")
            check("c. a day with replay bars = bars, a day without = SKETCH", kinds.get("2026-11-17") == "bars" and kinds.get("2026-09-02") == "sketch", kinds)
            sk = p.evaluate("NQX.journal.last.S.all.find(t => t.etDay === '2026-09-02').id")
            p.click(f".xj-card[data-id='{sk}'] .xj-play")
            p.wait_for_selector(".xj-ov")
            p.wait_for_timeout(300)
            p.evaluate("NQX.journal.last.pause(); NQX.journal.last.seek(NQX.journal.last.S.R.n * 0.5)")
            hud, cap, kind = p.inner_text(".xj-hud span"), p.inner_text(".xj-cap"), p.inner_text(".xj-kind")
            check("c. sketch replay: labelled, no made-up mid-trade $", "SKETCH" in kind and hud.strip() == "" and "not published" in cap, (kind, hud, cap))
            p.keyboard.press("Escape")
            # ---- the PC feed arrives (the page's update path): gap row, partial month, stage at trade time, fill over estimate
            lite, bars = feed_fixture()
            p.evaluate("([lite, bars]) => NQX.journal.last.update({ lite, bars })", [lite, bars])
            p.wait_for_function("NQX.journal.last.S.all.some(t => t.src === 'feed')", timeout=20000)
            p.wait_for_timeout(400)
            gap = p.eval_on_selector_all(".xj-gap", "a => a.map(e => e.textContent)")
            check("c. gap row from the data: the upload stopped 11-18, the feed starts 11-27 -> no record Nov 19 - Nov 26",
                  len(gap) == 1 and "No trade record Nov 19 – Nov 26" in gap[0] and "2026-11-18" in gap[0], gap)
            order = p.evaluate("[...document.querySelectorAll('.xj-list > *')].map(e => e.classList.contains('xj-gap') ? 'GAP' : (e.dataset.id ? NQX.journal.last.S.byId[e.dataset.id].etDay : ''))")
            gi = order.index("GAP")
            check("c. the gap row sits between the 11-27 trade and the 11-17 one", "2026-11-27" in order[:gi] and "2026-11-17" in order[gi:], order)
            months = p.eval_on_selector_all(".xj-month", "a => a.map(e => e.textContent)")
            check("c. the month with the gap says partial (Nov), the others do not", any("Nov 2026" in m and "partial" in m for m in months)
                  and not any("Oct 2026" in m and "partial" in m for m in months), months)
            cov = p.inner_text(".xj-cov")
            check("c. headline: the range + a partial tag (the gap row says the rest), net of N listed (not the account P&L)", cov.replace("\n", " ").strip().lower() == "sep 2 – nov 27 partial"
                  and re.fullmatch(r"net of \d+ trades listed", p.inner_text(".xj-herok")) and "full record" in p.inner_text(".xj-rec").lower()
                  and p.eval_on_selector(".xj-tlbtn[data-v='2026-11']", "e => /partial/i.test(e.textContent)"), cov)
            age = p.evaluate("(() => { const e = document.querySelector('.xj-chipbox > *'); return [e.textContent, e.className, e.getAttribute('data-age')]; })()")
            check("c. with a fresh feed the chip shows minutes / LIVE (not red)", (re.fullmatch(r"REAL · \d+ min", age[0]) and "old" not in age[1])
                  or (age[2] in ("live", "min") and age[0] in ("LIVE",) or re.fullmatch(r"\d+ min", age[0] or "")), age)
            hatched = p.evaluate("[...document.querySelectorAll('.xj-tld.gap')].length")
            check("c. timeline: the 8 gap days (Nov 19-26) hatched", hatched == 8, hatched)
            names = p.evaluate("Object.fromEntries(NQX.journal.last.S.all.map(t => [t.etDay + ' ' + t.bot + ' ' + t.k, t.acct]))")
            check("c. stage at trade time: ATLAS 11-06 = eval, 11-17 (the funded day: the trade that passed) = eval, the 50K = eval",
                  names.get("2026-11-06 ATLAS atlas") == "ATLAS 25K eval" and names.get("2026-11-17 ATLAS atlas") == "ATLAS 25K eval"
                  and names.get("2026-11-27 LIT 50k") == "50K eval", names)
            check("c. funded = strictly after the funded day: ATLAS 11-18 = funded", names.get("2026-11-18 ATLAS atlas") == "ATLAS 25K funded", names)
            st = p.evaluate("[NQX.journal.stageAt({stage: 'funded', funded: '2026-11-17'}, '2026-11-17'), NQX.journal.stageAt({stage: 'funded', funded: '2026-11-17'}, '2026-11-18'), NQX.journal.stageAt({stage: 'funded', fundedT: 1000}, '2026-11-17', 999), NQX.journal.stageAt({stage: 'funded', fundedT: 1000}, '2026-11-17', 1001), NQX.journal.stageAt(null, '2026-11-17')]")
            check("c. stageAt: on the funded day = eval, after = funded, a funded-start time wins, unknown = no stage", st == ["eval", "funded", "eval", "funded", ""], st)
            fills = p.evaluate("NQX.journal.last.S.all.filter(t => t.etDay === '2026-11-27').map(t => [t.k, t.exit, !!t.exitEst])")
            check("c. fill over estimate: the 50K exit = the bot's fill 26,210.50 (no ~); the 25K #2 with no fill = ~ estimate",
                  ["50k", 26210.5, False] in fills and any(f[0] == "25k2" and f[2] for f in fills), fills)
            est = p.evaluate("(() => { const t = NQX.journal.last.S.all.find(x => x.k === '25k2'); return NQX.journal.caption(t, null, null); })()")
            check("c. the estimate says '~ estimate' in the caption", "~ estimate" in est, est)
            bs = p.evaluate("""(() => { const J = NQX.journal, b0 = Date.UTC(2026, 10, 26, 14, 0) / 1000;
              const base = { bot: 'LIT', side: 'long', dir: 1, t: b0, etDay: '2026-11-26', entry: 25000, stop: 24950, target: 25200, pts: 50, risk: 250, r: 2, usd: 500, open: false, steps: [], src: 'upload', srcDay: '2026-11-26' };
              const a = J.botSaw(base, [['2026-11-24', 19.9], ['2026-11-25', 25.6], ['2026-11-26', 30.1]]), old = J.botSaw({ ...base, etDay: '2026-11-10' }, [['2026-11-25', 25.6]]);
              const none = J.botSaw({ bot: 'ATLAS', side: 'short', dir: -1, t: b0, etDay: '2026-11-26', entry: null, stop: null, target: null, pts: 0, risk: null, r: null, usd: null, open: false, steps: [] }, null);
              return { a: a.map(r => r.k + '=' + r.v), old: old[2].v, none: none.map(r => r.v), age: J.sawAge(base, base.t + 86400 * 3) }; })()""")
            check("c. [v8] bot card: LIT sweep extreme = 1 tick inside the stop", any(x.startswith("SWEEP=") and "24,950.25" in x for x in bs["a"]), bs)
            check("c. [v8] bot card: the VIX band = the dated close the day before (band named, its date)", "VIX BAND=VIX 25+ \u00b7 25.60 (close Nov 25)" in bs["a"], bs)
            check("c. [v8] bot card: no VIX for a trade the published close does not cover (never a guess)", bs["old"] == "\u2014", bs)
            check("c. [v8] bot card: R row = stop pts, $ risk, target R, result", "R=stop 50.00 pts \u00b7 $250 risk \u00b7 target 4.0R \u00b7 result +2.00R" in bs["a"], bs)
            check("c. [v8] bot card: missing fields are \u2014, never made up", bs["none"] == ["\u2014", "\u2014", "\u2014", "\u2014"], bs)
            check("c. [v8] bot card: the source + its age", bs["age"] == "upload 2026-11-26 · trade 3 d ago", bs)
            # QA 2026-12-03: the upload's "acct" is only the bot family; the row id names the account, so same-minute fills never merge
            mk = p.evaluate("""(() => { const J = NQX.journal, t = 1796196600, row = (id, acct, bot, q, usd) => ({ id, t, acct, bot, e: 27257.25, q, usd, src: 'live', side: 'LONG', k: 'TARGET' });
              const up = J.fromTradesJson({ trades: [row('live.atlas25f.d', 'atlas', 'ATLAS', 2, 676.2), row('live.rapid25.d', 'atlas', 'ATLAS', 1, 338.1),
                row('live.acctb25k_2x.d', 'zlarior', 'LIT', 1, 338.1), row('live.z50k.d', 'zlarior', 'LIT', 3, 1014.3)] });
              const m = J.merge(up); return { keys: up.map(r => r.k), n: m.length, sum: Math.round(m.reduce((a, r) => a + r.usd, 0) * 10) / 10 }; })()""")
            check("c. [v8] upload rows keyed by their id's account: 4 same-minute fills stay 4 ($2,366.70)", mk == {"keys": ["atlas", "rapid", "25k2", "50k"], "n": 4, "sum": 2366.7}, mk)
            txt = p.inner_text("#journal")
            check("c. still no account digits after the feed (l4 never shown)", not re.search(r"\b(999[123]|60(16|17|18))\b", txt))
            check("c. no console error", not errs, errs)
            ctx.close()
            # ---------------------------------------------------------------- d. reduced motion + 1440
            ctx, p, errs, seen, off = AK.page(br, origin, reduced=True)
            p.goto(lab + "?demo=1")
            p.wait_for_function(ready, timeout=60000)
            p.click(".xj-card .xj-play")
            p.wait_for_selector(".xj-ov")
            p.wait_for_timeout(800)
            st = p.evaluate("[NQX.journal.last.S.R.playing, NQX.journal.last.S.R.p, NQX.journal.last.S.R.n]")
            check("d. reduced motion: no autoplay, the end shown", st[0] is False and st[1] == st[2] - 1, st)
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin)
            ctx.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = 'body{display:grid;grid-template-columns:auto}'; document.head.appendChild(s); })")
            p.goto(lab)
            p.wait_for_function(ready, timeout=60000)
            p.wait_for_timeout(500)
            wd = p.evaluate("[document.querySelector('.xj-head').getBoundingClientRect().right, innerWidth, document.documentElement.scrollWidth]")
            check("d. inside an auto-sized grid (the frame's panel) at 390: nothing wider than the screen", wd[0] <= wd[1] and wd[2] <= wd[1], wd)
            mic = p.inner_text(".xj-micro")
            check("d. ONE mono SRC line names the real sources (no wall of text); details hidden", mic.upper().startswith("SRC") and "\n" not in mic.strip()
                  and not p.is_visible(".xj-srcd"), mic)
            p.click(".xj-srci")
            check("d. (i) opens the why line + each source's age, (i) >= 44 px", "weekly review" in p.inner_text(".xj-whyn").lower() and p.is_visible(".xj-whyn")
                  and p.evaluate("Math.min(...['width','height'].map(k => document.querySelector('.xj-srci').getBoundingClientRect()[k]))") >= 44
                  and p.evaluate("document.querySelector('.xj-whyn').getBoundingClientRect().height") < 22, p.inner_text(".xj-whyn"))
            ctx.close()
            # [v8 perf] a hidden tab (the frame shows PERF) parses only: no cards, no tunnel until the panel shows
            ctx, p, errs, seen, off = AK.page(br, origin)
            ctx.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.id = 'hid'; s.textContent = '#journal{display:none}'; document.head.appendChild(s); })")
            p.goto(lab)
            p.wait_for_function("window.NQX && NQX.journal.last", timeout=60000)
            p.wait_for_timeout(2500)
            hid = p.evaluate("[NQX.journal.last.ready(), document.querySelectorAll('#journal .xj-card:not(.xj-skel)').length, !!NQX.journal.last.tunnel()]")
            p.evaluate("document.getElementById('hid').remove(); dispatchEvent(new CustomEvent('nqx:tab', { detail: { tab: 'journal' } }))")
            p.wait_for_function(ready, timeout=15000)
            shown = p.evaluate("document.querySelectorAll('#journal .xj-card:not(.xj-skel)').length")
            check("d. [v8] hidden tab: no build until shown, then the cards build", hid == [False, 0, False] and shown > 0, [hid, shown])
            check("d. [v8] hidden tab: no console error", not errs, errs)
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, w=1440, h=900)
            p.goto(lab + "?demo=1")
            p.wait_for_function(ready, timeout=60000)
            p.wait_for_timeout(500)
            cols = p.evaluate("getComputedStyle(document.querySelector('.xj-list')).gridTemplateColumns.split(' ').length")
            check("d. 1440: two columns, no sideways scroll", cols == 2 and AK.no_sideways(p), cols)
            check("d. 1440: no console error", not errs, errs)
            ctx.close()
            # ---------------------------------------------------------------- e. the 3D replay through x-gl (only when the gl lane's files are here)
            if os.path.exists(os.path.join(NQ, "x-gl.js")):
                ctx, p, errs, seen, off = AK.page(br, origin)
                p.goto(lab + "?demo=1&gl=high&glmode=blit")
                p.wait_for_function(ready, timeout=60000)
                p.wait_for_timeout(1500)
                v0 = p.evaluate("NQX.gl.stats().views")
                p.evaluate("NQX.journal.last.open(NQX.journal.last.S.view[3].id)")
                try:
                    p.wait_for_function("NQX.journal.last.S.R && NQX.journal.last.S.R.on3d", timeout=30000)
                except Exception:
                    pass
                st = p.evaluate("(() => { const R = NQX.journal.last.S.R; return { v3: !!R.v3, frames: R.v3 ? R.v3.frames : 0, q: R.v3 ? R.v3.quality : '', on3d: !!R.on3d, cls: R.stage.className, gl: (NQX.gl.stats().rendering || []).join(',') }; })()")
                check("e. 3D replay: one x-gl view (no own context), drawing, the stage switches to 3D", st["v3"] and st["frames"] > 0 and st["on3d"] and "is-3d" in st["cls"] and "xj-gl" in st["gl"], st)
                # v8: the replay is a sheet ABOVE the page: never a direct (see-through) view; the walls, comet, sweep are in the scene
                check("e. [v8] the 3D replay draws in blit mode (a direct view would show the journal through the sheet)",
                      p.evaluate("(() => { const b = document.querySelector('.xj-gl'); return b && b.__nqgl ? b.__nqgl.cur : null; })()") == "blit")
                wl = p.evaluate("(NQX.journal.last.S.R.walls || []).map(w => !!(w.lab && w.lab.parent === w.g && w.lab.visible && w.lab.material.map))")
                check("e. [v8] the entry / stop / target walls each carry their price label in the scene", len(wl) == 3 and all(wl), wl)
                saw = p.evaluate("[...document.querySelectorAll('.xj-saw .xj-sawr dt')].map(e => e.textContent)")
                check("e. [v8] the 'what the bot saw' card: model state, sweep, VIX band, R", len(saw) == 4 and saw == ["MODEL STATE", "SWEEP", "VIX BAND", "R"], saw)
                check("e. [v8] the bot card names its source + age", bool(p.evaluate("(document.querySelector('.xj-sawage') || {}).textContent || ''")))
                p.keyboard.press("Escape")
                p.wait_for_timeout(300)
                check("e. closing the replay frees its 3D view (the tunnel's stays)", p.evaluate("NQX.gl.stats().views") == v0, (v0, p.evaluate("NQX.gl.stats().views")))
                check("e. no console error", not errs, errs)
                ctx.close()
                ctx, p, errs, seen, off = AK.page(br, origin, reduced=True)
                p.goto(lab + "?demo=1")
                p.wait_for_function(ready, timeout=60000)
                p.evaluate("NQX.journal.last.open(NQX.journal.last.S.view[3].id)")
                p.wait_for_timeout(2500)
                st = p.evaluate("(() => { const R = NQX.journal.last.S.R; return [!!R.on3d, getComputedStyle(R.cv).visibility]; })()")
                check("e. reduced motion: 3D off, the 2D replay shows (the poster)", st == [False, "visible"], st)
                ctx.close()
            else:
                print("[SKIP] e. 3D replay: x-gl.js not in this checkout (dash-gl lands it)")
    finally:
        srv.shutdown()
    review_section(body)
    tunnel_section()


def tunnel_section():
    """g. v7 the time tunnel (x-journal-tunnel.js): lazy after the first render; the gates = the trades in view (filters too); fly (slider /
    buttons / api) -> the HUD names the gate with its real $; tap -> the holo card -> the 3D replay; 3D off (reduced motion) = the drawn poster,
    still usable; with x-gl (when here): ONE engine view, drawing"""
    srv, origin = AK.serve({"/nq/week_review.json": None})
    lab = f"{origin}/nq/lab-journal.html"
    try:
        with AK.browser() as br:
            for mode in ("poster", "3d"):
                if mode == "3d" and not os.path.exists(os.path.join(NQ, "x-gl.js")):
                    print("[SKIP] g. 3D tunnel: x-gl.js not in this checkout")
                    continue
                ctx, p, errs, seen, off = AK.page(br, origin, reduced=(mode == "poster"))
                p.goto(lab + ("?demo=1" if mode == "poster" else "?demo=1&gl=high"))
                p.wait_for_function("window.NQX && NQX.journal.last && NQX.journal.last.ready() && NQX.journal.last.tunnel()", timeout=60000)
                p.evaluate("document.querySelector('.xj-tunhost').scrollIntoView()")
                p.wait_for_timeout(600)
                if mode == "3d":
                    try:   # the engine's warm-up can be slow in a software-GL headless run: wait for the first 3D frame (then back from the poster)
                        p.wait_for_function("(() => { const s = NQX.journal.last.tunnel().state(); return s.live && s.view && s.view.frames > 0; })()", timeout=20000)
                    except Exception:
                        pass
                st = p.evaluate("NQX.journal.last.tunnel().state()")
                n = p.evaluate("NQX.journal.last.S.view.length")
                check(f"g. [{mode}] the tunnel holds one gate per trade in view", st["n"] == n == 10, (st, n))
                if mode == "poster":
                    check("g. [poster] reduced motion: the drawn 2D tunnel, no engine view", not st["live"] and st["frames"] > 0 and "is-poster" in p.get_attribute(".xjt-stage", "class"), st)
                else:
                    drawing = st["live"] and st["view"] and st["view"]["frames"] > 0
                    fell = (not st["live"]) and st["frames"] > 0 and "is-poster" in p.get_attribute(".xjt-stage", "class")
                    if not drawing:
                        print(f"[WARN] g. [3d] the x-gl view did not draw here (engine watchdog -> poster): {st}")
                    check("g. [3d] ONE x-gl view drawing, or the engine's watchdog poster (never blank)", (drawing and p.evaluate("NQX.gl.stats().views") >= 1) or fell, st)
                p.evaluate("NQX.journal.last.tunnel().focus(3)")
                p.wait_for_timeout(1500)
                st = p.evaluate("NQX.journal.last.tunnel().state()")
                t3 = p.evaluate("(() => { const t = NQX.journal.last.S.view[3]; return { usd: t.usd, acct: t.acct }; })()")
                hud = p.inner_text(".xjt-hud")
                money = ("+" if t3["usd"] > 0 else "-" if t3["usd"] < 0 else "") + "$" + f"{abs(round(t3['usd'])):,}"
                check(f"g. [{mode}] flying to gate 4: the HUD names it with its real $ + account", st["focus"] == 3 and "GATE 4/10" in hud and money in hud and t3["acct"] in hud, (st, hud, money))
                if mode == "3d" and st["live"]:
                    check("g. [3d] one gate's labels at rest ($ + day line), no ghosted second gate", st.get("labels", 0) <= 2, st)
                p.click(".xjt-btn >> text=Older")
                try:   # a software-GL headless frame can take > 1 s: wait for the flight (up to 6 s), then read
                    p.wait_for_function("NQX.journal.last.tunnel().state().focus == 4", timeout=6000)
                except Exception:
                    pass
                _fo = p.evaluate("NQX.journal.last.tunnel().state()"); check(f"g. [{mode}] the Older button flies one gate deeper", _fo["focus"] == 4, {k: _fo.get(k) for k in ("focus", "live", "n", "frames")})
                p.click(".xjt-hud")
                p.wait_for_timeout(500)
                card = p.inner_text(".xjt-card")
                check(f"g. [{mode}] tap the HUD -> the holo card with the trade's $ and rule", p.is_visible(".xjt-card") and "RULE" in card.upper() and "3D REPLAY" in card.upper(), card)
                p.click(".xjt-go")
                p.wait_for_selector(".xj-ov", timeout=5000)
                check(f"g. [{mode}] the holo card's 3D replay opens the replay of that trade", p.evaluate("NQX.journal.last.S.R.t.id === NQX.journal.last.S.view[4].id"))
                p.keyboard.press("Escape")
                p.click(".xj-chip[data-k=res][data-v=win]")
                p.wait_for_timeout(600)
                check(f"g. [{mode}] a filter rebuilds the tunnel (wins only)", p.evaluate("NQX.journal.last.tunnel().state().n") == p.evaluate("NQX.journal.last.S.view.length") < 10)
                bad = p.evaluate("""() => [...document.querySelectorAll('.xjt button, .xjt input')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.width < 43.5 || r.height < 43.5); }).map(e => e.className)""")
                check(f"g. [{mode}] tunnel taps >= 44 px, no sideways scroll, no console error", not bad and AK.no_sideways(p) and not errs, (bad, errs))
                ctx.close()
    finally:
        srv.shutdown()


def review_section(body):
    """f. week_review.json (the weekly book; Perf reads it too): a trade inside the upload->feed hole is listed, the days it covers close the
    gap, and the same trade under another account name (review 50K vs the PC fill on the Rapid) is ONE trade with the fill's account"""
    et = ZoneInfo("America/New_York")
    t20 = int(dt.datetime(2026, 11, 20, 3, 45, tzinfo=et).timestamp())
    lite, bars = feed_fixture()
    t27 = lite["at"]["a"][0]["tr"][0][0]
    lite["at"]["a"].append({"id": "rapid", "tr": [[t27, t27 + 1800, 1, 1, 26287.25, 26210.75, 26440.25, "TARGET", 304.1, 2.0]]})
    days = [{"d": d, "state": "past"} for d in ("2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27")]
    wr = {"today": "2026-11-27", "built_t": t27, "weeks": [{"days": days, "accounts": [
        {"id": "atlas25", "name": "ATLAS 25K", "trades": [{"day": "2026-11-20", "bot": "ATLAS", "side": "SHORT", "qty": 1, "in_hm": "03:45", "out_hm": "05:10", "entry": 26380.75, "stop": 26419.5,
                                                          "target": 26123.75, "usd": 514.18, "r": 6.63, "exit": "TARGET", "mode": "live", "in_t": t20}]},
        {"id": "z50k", "name": "Zlarior 50K", "trades": [{"day": "2026-11-27", "bot": "ATLAS", "side": "LONG", "qty": 1, "in_hm": "10:10", "out_hm": "10:40", "usd": 304.1, "r": 1.93, "exit": "TARGET", "mode": "live", "in_t": t27},
                                                         {"day": "2026-11-27", "bot": "LIT", "side": "LONG", "qty": 1, "usd": 1.0, "mode": "paper", "in_t": t27 + 99}]},
        {"id": "z25k2", "name": "Zlarior 25K #2", "trades": [{"day": "2026-11-20", "bot": "ATLAS", "side": "SHORT", "qty": 1, "in_hm": "03:45", "usd": 514.18, "mode": "live", "in_t": t20}]},
        {"id": "acctc", "name": "BLITZ", "trades": [{"day": "2026-11-20", "usd": 999.0, "mode": "live", "in_t": t20 + 60, "side": "LONG"}]}]}]}
    srv, origin = AK.serve({"/trading/trades.json": body, "/nq/week_review.json": json.dumps(wr)})
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(f"{origin}/nq/lab-journal.html")
            p.wait_for_function("window.NQX && NQX.journal.last && NQX.journal.last.ready()", timeout=60000)
            p.wait_for_timeout(400)
            chip = p.evaluate("document.querySelector('.xj-chipbox > *').textContent")
            check("f. no feed: the hero chip ages the NEWEST source (the review, Nov 27), not the old upload", "Nov 27" in chip and "Nov 18" not in chip, chip)
            p.evaluate("([lite, bars]) => NQX.journal.last.update({ lite, bars })", [lite, bars])
            p.wait_for_function("NQX.journal.last.S.all.some(t => t.src === 'feed')", timeout=20000)
            p.wait_for_timeout(500)
            rows = p.evaluate("NQX.journal.last.S.all.map(t => [t.etDay, t.k, t.bot, Math.round(t.usd * 100) / 100, t.src, t.acct])")
            n20 = sorted([r for r in rows if r[0] == "2026-11-20"])
            check("f. the weekly review's 11-20 trades are listed, and two book rows with the same minute + $ (combo copies) stay two accounts",
                  n20 == [["2026-11-20", "25k2", "ATLAS", 514.18, "review", "25K #2 eval"], ["2026-11-20", "atlas", "ATLAS", 514.18, "review", "ATLAS 25K funded"]], n20)
            n27 = [r for r in rows if r[0] == "2026-11-27" and abs(r[3] - 304.1) < 1]
            check("f. the same 11-27 trade (review: 50K, PC fill: Rapid) is ONE row with the fill's account and the review's bot", len(n27) == 1 and n27[0][1] == "rapid" and n27[0][2] == "ATLAS", n27)
            check("f. paper rows and BLITZ from the review never show", not any(abs(r[3] - 1.0) < 0.01 or abs(r[3] - 999) < 0.01 for r in rows), rows)
            check("f. the review covers Nov 19-26 (weekends are not trading days): no gap row, no partial", p.evaluate("document.querySelectorAll('.xj-gap').length") == 0
                  and "partial" not in p.inner_text(".xj-cov").lower(), p.inner_text(".xj-cov"))
            p.evaluate("(() => { const J = NQX.journal.last; J.open(J.S.all.find(t => t.k === '25k2' && t.etDay === '2026-11-20').id); })()")
            p.wait_for_timeout(1200)
            check("f. a booked trade with no prices: listed, its replay opens and draws no made-up path", p.evaluate("!!document.querySelector('.xj-ov') && NQX.journal.last.S.R.F === null"))
            p.keyboard.press("Escape")
            src = p.text_content(".xj-srcl"); mic = p.inner_text(".xj-micro")
            check("f. the sources line ages each source; the old upload says (stale) there", "upload Nov 18 (stale)" in src and "review Nov 27" in src and "feed" in src, src)
            check("f. the one SRC line still flags the stale source", re.search(r"\d stale", mic.lower()) and "upload" in mic.lower(), mic)
            check("f. no console error", not errs, errs)
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
