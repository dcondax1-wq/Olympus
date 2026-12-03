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

import json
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
    check("a. GET only, no outside URL", "method: 'POST'" not in JS and not re.search(r"https?://", JS.replace("import.meta.url", "")))
    check("a. OLYMPUS NIGHT: violet / gold / mint, no cyan, brown or olive", all(c in CSS for c in ("#9d59ee", "#f1c14b", "#77db89", "#000"))
          and not re.search(r"#0ff\b|#00ffff|cyan|#8b4513|olive|#a52a2a", CSS + JS, re.I))
    check("a. reduced motion handled (CSS + JS)", "prefers-reduced-motion" in CSS and "REDUCE" in JS)
    check("a. the notes say they stay on this phone", "Saved on this phone only" in JS)
    check("a. V5 budget: x-journal.js <= 60 KB, x-journal.css <= 20 KB", len(JS.encode()) <= 60000 and len(CSS.encode()) <= 20000, (len(JS.encode()), len(CSS.encode())))
    check("a. V5 budget: no 3D in the lane (no perspective / rotateX / WebGL)", not re.search(r"perspective|rotate[XY]|webgl|three", CSS + JS, re.I))
    check("a. livecore + sharecard load lazily (dynamic import)", "import('./livecore.js" in JS and "import('./sharecard.js" in JS
          and not re.search(r"^import .*(livecore|sharecard)", JS, re.M))
    check("a. hook window.NQX.journal.mount", "window.NQX.journal" in JS and "mount" in JS)


def fixture():
    """trades.json: 2 live trades (one on a replay day with bars, one without), a backtest row, a paper row and a BLITZ row"""
    base = json.load(open(os.path.join(AK.WEB, "trading", "trades.json"), encoding="utf-8"))
    live = [t for t in base["trades"] if t.get("src") == "live"]
    keep = [t for t in live if t["day"] in ("2026-11-17", "2026-10-28")]
    nobars = dict(keep[0], id="live.z50k.2026-09-02_0400_long", day="2026-09-02", t=1788336000, xt=1788339600, a4="6016")
    bt = dict(keep[0], src="backtest", id="backtest.x", t=keep[0]["t"] - 86400 * 3)
    pp = dict(keep[0], src="paper", id="paper.x", t=keep[0]["t"] - 86400 * 4)
    blitz = dict(keep[0], acct="acctc", ak="blitz", an="BLITZ 50K", id="live.blitz.x", t=keep[0]["t"] - 86400 * 5)
    d = dict(base, trades=keep + [nobars, bt, pp, blitz])
    return json.dumps(d), keep


def browser():
    body, keep = fixture()
    srv, origin = AK.serve({"/trading/trades.json": body})
    lab = f"{origin}/nq/lab-journal.html"
    ready = "window.NQX && NQX.journal.last && NQX.journal.last.ready()"
    try:
        with AK.browser() as br:
            # ---------------------------------------------------------------- b. demo
            ctx, p, errs, seen, off = AK.page(br, origin)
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
            check("b. thumbnails drawn from bars", p.evaluate("[...document.querySelectorAll('.xj-thumb canvas')].slice(0, 2).every(c => c.dataset.kind === 'bars')"))
            p.click(".xj-chip[data-k=bot][data-v=ATLAS]")
            bots = p.evaluate("NQX.journal.last.S.view.map(t => t.bot)")
            check("b. bot filter: ATLAS only", bots and set(bots) == {"ATLAS"}, bots)
            p.click(".xj-chip[data-k=res][data-v=win]")
            check("b. result filter: wins only", set(p.evaluate("NQX.journal.last.S.view.map(t => t.res)")) == {"win"})
            p.click(".xj-chip[data-k=bot][data-v=all]")
            p.click(".xj-chip[data-k=res][data-v=all]")
            p.click(".xj-chip[data-k=month][data-v='2026-11']")
            check("b. month filter: Nov only", set(p.evaluate("NQX.journal.last.S.view.map(t => t.month)")) == {"2026-11"})
            p.click(".xj-chip[data-k=month][data-v=all]")
            p.fill(".xj-search", "macd")
            p.wait_for_timeout(400)
            v = p.evaluate("NQX.journal.last.S.view.map(t => t.member)")
            check("b. search 'macd' finds the MACD trades only", v and set(v) == {"MACD"}, v)
            p.fill(".xj-search", "zzzz")
            p.wait_for_timeout(400)
            check("b. no match says so", "No trade matches" in p.inner_text(".xj-list"))
            p.fill(".xj-search", "")
            p.wait_for_timeout(400)
            check("b. summary in $ first", re.search(r"[+-]\$[\d,]+", p.inner_text(".xj-sum")) is not None)
            # the replay
            first = p.evaluate("NQX.journal.last.S.view[3].id")
            p.click(f".xj-card[data-id='{first}']")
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
            p.fill(".xj-ta", "Clean sweep, would take again")
            p.wait_for_timeout(600)
            p.keyboard.press("Escape")
            check("b. Escape closes the replay", p.query_selector(".xj-ov") is None)
            check("b. the card shows it has a note", p.query_selector(f".xj-card[data-id='{first}'] .xj-hasnote") is not None)
            p.reload()
            p.wait_for_function(ready, timeout=60000)
            p.click(f".xj-card[data-id='{first}']")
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
            check("b/d. no console error, nothing off the origin", not errs and not off, (errs, off))
            ctx.close()
            # ---------------------------------------------------------------- c. real
            ctx, p, errs, seen, off = AK.page(br, origin)
            p.goto(lab)
            p.wait_for_function(ready, timeout=60000)
            p.wait_for_timeout(1500)
            cls = p.evaluate("""new Promise((res) => { let v = 0; try { new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) v += e.value; })).observe({ type: 'layout-shift', buffered: true }); } catch (e) {} setTimeout(() => res(v), 300); })""")
            check("d. CLS < 0.05 (placeholders hold the final heights)", cls < 0.05, cls)
            S = p.evaluate("NQX.journal.last.S.all.map(t => ({src: t.src, acct: t.acct, day: t.etDay, id: t.id}))")
            check("c. real: the live rows only (no backtest / paper / BLITZ)", len(S) == 3 and all(x["src"] == "upload" for x in S), S)
            txt = p.inner_text("#journal")
            check("c. BLITZ never on screen", "blitz" not in txt.lower())
            check("c. no account digits on screen", not re.search(r"\b60(16|17|18)\b", txt) and "a4" not in txt, re.findall(r"\b\d{4}\b", txt)[:20])
            check("c. REAL badge + every card says its source date", "REAL" in p.inner_text(".xj-badge")
                  and p.eval_on_selector_all(".xj-card .xj-srcd", "a => a.every(e => /source: daily upload to 20\\d\\d-\\d\\d-\\d\\d/.test(e.textContent))"))
            check("c. the source line says the upload date", "daily upload to" in p.inner_text(".xj-src"))
            p.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            p.wait_for_timeout(1500)
            kinds = p.evaluate("Object.fromEntries([...document.querySelectorAll('.xj-thumb canvas')].map(c => [NQX.journal.last.S.byId[c.dataset.id].etDay, c.dataset.kind]))")
            check("c. a day with replay bars = bars, a day without = SKETCH", kinds.get("2026-11-17") == "bars" and kinds.get("2026-09-02") == "sketch", kinds)
            sk = p.evaluate("NQX.journal.last.S.all.find(t => t.etDay === '2026-09-02').id")
            p.click(f".xj-card[data-id='{sk}']")
            p.wait_for_selector(".xj-ov")
            p.wait_for_timeout(300)
            p.evaluate("NQX.journal.last.pause(); NQX.journal.last.seek(NQX.journal.last.S.R.n * 0.5)")
            hud, cap, kind = p.inner_text(".xj-hud span"), p.inner_text(".xj-cap"), p.inner_text(".xj-kind")
            check("c. sketch replay: labelled, no made-up mid-trade $", "SKETCH" in kind and hud.strip() == "" and "not published" in cap, (kind, hud, cap))
            p.keyboard.press("Escape")
            check("c. no console error", not errs, errs)
            ctx.close()
            # ---------------------------------------------------------------- d. reduced motion + 1440
            ctx, p, errs, seen, off = AK.page(br, origin, reduced=True)
            p.goto(lab + "?demo=1")
            p.wait_for_function(ready, timeout=60000)
            p.click(".xj-card")
            p.wait_for_selector(".xj-ov")
            p.wait_for_timeout(800)
            st = p.evaluate("[NQX.journal.last.S.R.playing, NQX.journal.last.S.R.p, NQX.journal.last.S.R.n]")
            check("d. reduced motion: no autoplay, the end shown", st[0] is False and st[1] == st[2] - 1, st)
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, w=1440, h=900)
            p.goto(lab + "?demo=1")
            p.wait_for_function(ready, timeout=60000)
            p.wait_for_timeout(500)
            cols = p.evaluate("getComputedStyle(document.querySelector('.xj-list')).gridTemplateColumns.split(' ').length")
            check("d. 1440: two columns, no sideways scroll", cols == 2 and AK.no_sideways(p), cols)
            check("d. 1440: no console error", not errs, errs)
            ctx.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
