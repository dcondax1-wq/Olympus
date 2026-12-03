"""DASH v5 lane "chart" (2026-12-03): the pro NQ chart (tools/web_public/nq/x-chart.js + x-chart.css + lab-chart.html, demo fixture x-chart-demo.js).

  a. static   the module is display only (no innerHTML, no storage, no outside URL, no account id, no BLITZ, no cyan), the demo lives in
              its own file and the lab labels it
  b. demo     lab-chart.html?demo=1 at 390 x 844: candles, the feed gap, sessions, levels + sweeps, news, the open trade's lines, DEMO in the
              age badge; 1m is honest (the PC sends 5m only), 15m aggregates (1/3 the bars); long-press = crosshair readout; drag = pan +
              the Live button, which snaps back; pinch = zoom; idle = no animation frames (CPU); taps >= 44 px, no sideways scroll; 1440 too
  c. real     lab-chart.html (no demo) with the chart topic mocked by the REAL packer's post (tests/test_nq_chart.fixture): every bar, the open
              signal's lines once (50K + 25K #2), the closed trades' $; then an empty feed = the honest "has not sent chart bars yet"
Run: python tests/test_dash_chart.py [--shots]   (--shots writes research/handoff/2026-12-03/dash/chart/*.png)
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
D = os.path.join(AK.WEB, "nq")
SHOTS = os.path.join(AK.ROOT, "research", "handoff", "2026-12-03", "dash8", "chart")
SNAP = """(() => { const r = document.getElementById('xchart'), a = r.__xchart, s = a && a.state; if (!s) return null;
  return { bars: s.bars.length, src: s.src.length, tf: s.tf, gaps: s.gaps.filter((g) => !g.closed).length, news: s.news.length, lv: s.lv.levels.length, sw: s.lv.sweeps.length,
    open: s.tr.open.length, groups: s.tr.groups.length, closed: s.tr.closed.length, follow: s.follow, bw: s.bw, right: s.right, cross: !!s.cross,
    age: document.querySelector('.xch-age').textContent, ageCls: document.querySelector('.xch-age').className, live: !document.querySelector('.xch-live').hidden,
    msg: document.querySelector('.xch-msg').hidden ? '' : document.querySelector('.xch-msg').textContent, leg: document.querySelector('.xch-leg').textContent,
    legOn: document.querySelector('.xch-leg').classList.contains('on'), foot: document.querySelector('.xch-foot').textContent,
    tf1: document.querySelector('.xch-tf[data-tf="60"]').className, tip: document.querySelector('.xch-tip').hidden ? '' : document.querySelector('.xch-tip').textContent,
    cw: document.querySelector('.xch-cv').width, cssw: document.querySelector('.xch-cv').getBoundingClientRect().width, raf: window.__raf || 0 }; })()"""
RAF = "window.__raf = 0; (function () { var f = window.requestAnimationFrame; window.requestAnimationFrame = function (cb) { window.__raf += 1; return f.call(window, cb); }; })();"
TOUCH = """([kind, pts]) => { const cv = document.querySelector('.xch-cv'), r = cv.getBoundingClientRect();
  const ts = pts.map((p, i) => new Touch({ identifier: i + 1, target: cv, clientX: r.left + p[0], clientY: r.top + p[1] }));
  cv.dispatchEvent(new TouchEvent(kind, { touches: kind === 'touchend' ? [] : ts, targetTouches: kind === 'touchend' ? [] : ts, changedTouches: ts, bubbles: true, cancelable: true })); }"""


def test_static():
    js = AK.read(os.path.join(D, "x-chart.js"))
    css = AK.read(os.path.join(D, "x-chart.css"))
    demo = AK.read(os.path.join(D, "x-chart-demo.js"))
    lab = AK.read(os.path.join(D, "lab-chart.html"))
    check("a. the lane's files exist: x-chart.js / .css, x-chart-demo.js, lab-chart.html", all([js, css, demo, lab]))
    check("a. display only: no innerHTML / insertAdjacentHTML / eval, no storage, no outside URL in the module",
          not re.search(r"innerHTML|insertAdjacentHTML|\beval\(|localStorage|sessionStorage|indexedDB|https?://", js), re.findall(r"innerHTML|https?://\S+", js)[:3])
    check("a. public: no account id, no BLITZ / acctc / acctrb, no names; OLYMPUS NIGHT colours (no cyan, no brown / olive)",
          not re.search(r"BLITZ|acctc|acctrb|mffu50k_eval|\w@\w|cyan|#0ff\b|#00ffff|#22d3ee|olive|brown", js + css + demo, re.I))
    check("a. the module draws fixture data only in demo mode (NS.chartDemo read behind st.demo); the demo post says src 'demo' and the badge says DEMO",
          js.count("NS.chartDemo") == 4 and "st.demo ? 'DEMO" in js and "src: 'demo'" in demo and "sym: 'NQ DEMO'" in demo)
    check("a. the module mounts as window.NQX.chart.mount(el, ctx) and reuses nqbars.js (the real feed rules: parse, unpack, levels) and shows ONE age (the newest bar), source in small text",
          "NS.chart = { mount" in js and "from './nqbars.js?v=b2'" in js and "B.parseVerified" in js and "B.levels" in js and js.count("ageT.textContent") == 2)
    check("a. CPU: frames only on demand (no setInterval drawing), polls skip a hidden tab, ResizeObserver; reduced motion = no pulse, no momentum",
          "document.hidden" in js and "ResizeObserver" in js and "prefers-reduced-motion" in js and js.count("requestAnimationFrame(frame)") == 1 and "!RM" in js)


def open_lab(p, origin, q):
    p.goto(origin + "/nq/lab-chart.html" + q)
    p.wait_for_function("() => { const r = document.getElementById('xchart'); return r && r.__xchart && (r.__xchart.state.bars.length > 0 || !document.querySelector('.xch-msg').hidden && r.__xchart.state.fetchedAt > 0); }", timeout=15000)
    p.wait_for_timeout(1800)                                  # v8: past the scan line + the 'taken' animation


def shot(p, name, on):
    if on:
        os.makedirs(SHOTS, exist_ok=True)
        p.screenshot(path=os.path.join(SHOTS, name + ".png"))


def test_demo(br, origin, shots):
    ctx, p, errs, seen, off = AK.page(br, origin)
    ctx.add_init_script(RAF)
    open_lab(p, origin, "?demo=1")
    s = p.evaluate(SNAP)
    check("b. demo: ~340 5m candles, a red feed gap, news bands, levels + sweeps, one open trade + 2 closed, DEMO in the age badge, no error",
          s["bars"] > 300 and s["tf"] == 300 and s["gaps"] >= 1 and s["news"] >= 2 and s["lv"] >= 4 and s["sw"] >= 1 and s["open"] == 1 and s["closed"] == 2
          and s["age"].startswith("DEMO") and "demo" in s["ageCls"] and not errs, (s, errs[:3]))
    par = p.evaluate("""async () => { const B = await import('./nqbars.js?v=b2'), post = NQX.chartDemo.post(Date.now() / 1000), raw = B.unpack(post);
      const a = B.levels(raw, post, 0.25), b = NQX.chart.pure.levelsFast(raw, post, 0.25); return JSON.stringify(a) === JSON.stringify(b) ? 'same' : JSON.stringify([a, b]).slice(0, 300); }""")
    check("b. levelsFast (cached ET parts) gives exactly nqbars.levels' levels + sweeps", par == "same", par)
    eq = p.evaluate("""() => { const P = NQX.chart.pure, mk = (hs) => hs.map((h, i) => [i * 300, h - 2, h, h - 4, h - 1]);
      const hs = [100, 101, 103, 110, 104, 102, 101, 100, 99, 101, 103, 110.5, 104, 102, 101, 100, 112, 108];   // swing highs 110 (i3) + 110.5 (i11), then 112 sweeps, closes back
      const bs = mk(hs); bs[16] = [16 * 300, 109, 112, 108, 109.5];   // trades above, closes back under: a sweep
      const a = P.eqLevels(bs, 0.25, 1.5), h = a.levels.filter((x) => x.side > 0), w = a.sweeps.filter((x) => x.side > 0); return JSON.stringify({ n: h.length, p: h[0] && h[0].price, side: h[0] && h[0].side, sw: w.length ? w[0].i : -1 }); }""")
    check("b. v8 equal highs: two swing highs 0.5 pt apart, 8 bars apart = one EQH at the higher one (110.5), swept by the bar that trades 112 and closes back",
          eq == '{"n":1,"p":110.5,"side":1,"sw":16}', eq)
    v8 = p.evaluate("(() => { const s = document.getElementById('xchart').__xchart.state; return { eq: s.lv.levels.filter((x) => x.src === 'eq').length, anim: (s.anim || []).length, seen: s.seenSw ? s.seenSw.size : 0 }; })()")
    check("b. v8 on the demo: equal highs/lows found, every sweep tracked (seen once: the 'taken' animation plays only for new ones)", v8["eq"] >= 1 and v8["seen"] >= 1, v8)
    check("b. drawn at devicePixelRatio 2 (canvas px = 2 x css px), the readout shows NQ 5m + O H L C + V",
          abs(s["cw"] - 2 * s["cssw"]) <= 2 and "NQ 5m" in s["leg"] and all(k in s["leg"] for k in "OHLCV"), (s["cw"], s["cssw"], s["leg"]))
    check("b. taps >= 44 px, no sideways scroll at 390", not AK.taps(p) and AK.no_sideways(p), AK.taps(p)[:4])
    shot(p, "1-demo-5m", shots)
    # idle = no frames (the tab does nothing between data changes)
    p.wait_for_timeout(1200)
    FR = "document.getElementById('xchart').__xchart.state.frames"
    r0 = p.evaluate(FR)
    p.wait_for_timeout(1500)
    check("b. idle: the chart draws no frame while nothing changes (CPU low; the shared engine's ambient is gl's)", p.evaluate(FR) == r0, (r0, p.evaluate(FR)))
    # 1m honest, 15m aggregates
    p.wait_for_timeout(150)
    s1 = p.evaluate(SNAP)
    check("b. 1m: hidden (the PC sends 5-minute bars only, said in the footer); the chart stays on 5m", "na" in s1["tf1"] and p.evaluate("document.querySelector('.xch-tf[data-tf=\\'60\\']').hidden") and "PC sends 5m bars" in s1["foot"] and s1["tf"] == 300, s1)
    p.locator('.xch-tf[data-tf="900"]').click()
    p.wait_for_timeout(250)
    s15 = p.evaluate(SNAP)
    check("b. 15m: the same bars in 15-minute candles (about a third as many), the readout says NQ 15m", s15["tf"] == 900 and s["bars"] / 3.4 <= s15["bars"] <= s["bars"] / 2.6 and "NQ 15m" in s15["leg"], (s15["bars"], s["bars"]))
    shot(p, "3-demo-15m", shots)
    p.locator('.xch-tf[data-tf="300"]').click()
    p.wait_for_timeout(200)
    # long-press = crosshair
    p.evaluate(TOUCH, ["touchstart", [[150, 200]]])
    p.wait_for_timeout(550)
    p.evaluate(TOUCH, ["touchmove", [[120, 220]]])
    p.wait_for_timeout(120)
    sc = p.evaluate(SNAP)
    check("b. long-press: the crosshair with its readout (ET time + O H L C of the bar under the finger)", sc["cross"] and sc["legOn"] and " ET" in sc["leg"], sc)
    shot(p, "2-demo-crosshair", shots)
    p.evaluate(TOUCH, ["touchend", [[120, 220]]])
    p.wait_for_timeout(1900)
    check("b. release: the crosshair goes after a moment", not p.evaluate(SNAP)["cross"])
    # drag = pan back, Live snaps back
    p.evaluate(TOUCH, ["touchstart", [[100, 250]]])
    for x in (115, 150, 200, 260):
        p.evaluate(TOUCH, ["touchmove", [[x, 252]]])
        p.wait_for_timeout(16)
    p.evaluate(TOUCH, ["touchend", [[260, 252]]])
    p.wait_for_timeout(700)
    sp = p.evaluate(SNAP)
    check("b. drag right: the chart scrolls back (not following) and the gold Live button shows", not sp["follow"] and sp["live"] and sp["right"] < s["right"] - 5, (sp["right"], s["right"]))
    p.locator(".xch-live").click()
    p.wait_for_timeout(900)                                   # v6: a smooth glide back (~0.5 s)
    sl = p.evaluate(SNAP)
    check("b. Live: back on the newest bar, the button hides", sl["follow"] and not sl["live"], sl)
    # pinch = zoom
    bw0 = sl["bw"]
    p.evaluate(TOUCH, ["touchstart", [[120, 200], [180, 200]]])
    p.evaluate(TOUCH, ["touchmove", [[90, 200], [210, 200]]])
    p.evaluate(TOUCH, ["touchend", [[90, 200], [210, 200]]])
    p.wait_for_timeout(200)
    check("b. pinch out: the candles grow (zoom in)", p.evaluate(SNAP)["bw"] > bw0 * 1.6, (bw0, p.evaluate(SNAP)["bw"]))
    # v6: the 3D depth toggle = CSS 3D on two canvas layers (no WebGL context of its own); the crosshair says $ / pts
    p.locator(".xch-3d").click()
    p.wait_for_timeout(500)
    p.wait_for_timeout(400)
    d = p.evaluate("""() => ({ on: document.querySelector('.xch-box').classList.contains('d3') || document.querySelector('.xch-box').classList.contains('gl3d'), pressed: document.querySelector('.xch-3d').getAttribute('aria-pressed'),
      tf: getComputedStyle(document.querySelector('.xch-cv')).transform, layers: document.querySelectorAll('.xch-stage canvas').length,
      gl: [...document.querySelectorAll('canvas')].some((c) => { try { return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; } }) })""")
    check("b. 3D depth: pressed; the gl view, or (3D off / software GL) the CSS tilt of the two canvas layers", d["on"] and d["pressed"] == "true" and d["layers"] == 2, d)
    shot(p, "6-v6-3d-depth", shots)
    p.locator(".xch-3d").click()
    p.wait_for_timeout(400)
    p.evaluate(TOUCH, ["touchstart", [[150, 170]]])
    p.wait_for_timeout(550)
    p.evaluate(TOUCH, ["touchmove", [[140, 180]]])
    p.wait_for_timeout(150)
    shot(p, "7-v6-crosshair-usd", shots)
    p.evaluate(TOUCH, ["touchend", [[140, 180]]])
    off = [u for u in off if not re.match(r"https://fonts\.(googleapis|gstatic)\.com/", u)]   # Google Fonts (design v6 Space Grotesk) is allowed
    check("b. no console error after the gestures; nothing off the site but Google Fonts", not errs and not off, (errs[:3], off[:3]))
    ctx.close()
    # v7: the 3D depth view through the shared engine (NQX.gl.view, forced on with ?gl=high; the container's GL is software)
    ctx, p, errs, seen, off = AK.page(br, origin)
    open_lab(p, origin, "?demo=1&gl=high")
    p.locator(".xch-3d").click()
    try:
        p.wait_for_function("() => !!document.querySelector('.xch-gl.nqgl-drawn')", timeout=15000)
    except Exception:
        pass
    g3 = p.evaluate("""() => ({ drawn: !!document.querySelector('.xch-gl.nqgl-drawn'), cls: document.querySelector('.xch-box').className,
      ctx: (window.NQX && NQX.gl && NQX.gl.stats) ? NQX.gl.stats().views : -1, cvs: document.querySelectorAll('.xch-stage canvas').length })""")
    check("b. 3D depth (v7): a view on the page's ONE shared WebGL engine (NQX.gl.view), drawn, the 2D layers hidden behind it, no error",
          g3["drawn"] and "gl3d" in g3["cls"] and g3["ctx"] >= 1 and not errs, (g3, errs[:3]))
    p.wait_for_timeout(500)
    shot(p, "9-v7-3d-gl", shots)
    p.locator(".xch-3d").click()
    p.wait_for_timeout(300)
    check("b. 3D off again: back to the 2D chart (the gl view removed)", not p.evaluate("!!document.querySelector('.xch-gl')") and "gl3d" not in p.evaluate("document.querySelector('.xch-box').className"))
    ctx.close()
    # 1440
    ctx, p, errs, seen, off = AK.page(br, origin, w=1440, h=900)
    open_lab(p, origin, "?demo=1")
    s = p.evaluate(SNAP)
    check("b. 1440: a 560 px chart, more bars in view, no sideways scroll, no error", s["bars"] > 300 and AK.no_sideways(p) and not errs and p.evaluate("document.querySelector('.xch-box').getBoundingClientRect().height") >= 540, errs[:3])
    shot(p, "4-demo-1440", shots)
    ctx.close()


def test_real(br, shots):
    from tests import test_nq_chart as NC
    import datetime as dt
    from zoneinfo import ZoneInfo
    now = int(dt.datetime(2026, 11, 18, 13, 12, tzinfo=ZoneInfo("America/New_York")).timestamp())
    post, info = NC.fixture(now)
    srv, origin = AK.serve({"/status_feed.json": NC.FEED, "/nq/news_week.json": '{"events":[{"date":"2026-11-18","time":"10:00","title":"Test release","impact":"high"}]}', "/nq/econ_calendar.json": '{"events":[]}'})
    try:
        ctx, p, errs, seen, off = AK.page(br, origin, mock={f"/{NC.TOPIC}-bars/json": NC.ndjson(post)})
        p.clock.set_fixed_time(dt.datetime.fromtimestamp(now, dt.timezone.utc))
        open_lab(p, origin, "")
        s = p.evaluate(SNAP)
        check("c. real packer post: all 180 bars, the open SHORT signal of the 50K + 25K #2 = one set of lines, 3 closed trades, LIVE from the PC (not DEMO)",
              s["src"] == 180 and s["open"] == 2 and s["groups"] == 1 and s["closed"] == 3 and "LIVE" in s["age"] and "DEMO" not in s["age"] and not s["msg"] and not errs, (s, errs[:3]))
        check("c. the news time of the day (10:00 ET) is read from news_week.json; volume is said missing in words (the PC does not send it)",
              s["news"] == 1 and "No volume from the PC yet" in s["foot"], (s["news"], s["foot"]))
        src = p.evaluate("(() => { const m = document.querySelector('.xch-card .x-micro'); if (m && m.textContent) return m.textContent.indexOf('HOURLY') >= 0 ? 'bars hourly' : m.textContent; const e = document.querySelector('.xch-src'); return e ? e.textContent : (window.NQX && NQX.design ? 'MISSING' : 'no design'); })()")
        check("c. the source tag next to the age chip says the PC sends bars hourly (when design v6 is on the page)", src in ("PC · bars hourly", "bars hourly", "no design"), src)
        shot(p, "5-real-fixture", shots)
        ctx.close()
        # ONE shared bars reader (motion 12-03): a page with NQ_EARLY (the NQ page) -> the chart never fetches the bars topic itself
        ctx, p, errs, seen, off = AK.page(br, origin, mock={f"/{NC.TOPIC}-bars/json": NC.ndjson(post)})
        ctx.add_init_script("window.NQ_EARLY = { text: { 'https://ntfy.sh/%s-bars/json?poll=1&since=latest': Promise.resolve(%s) } };" % (NC.TOPIC, json.dumps(NC.ndjson(post))))
        p.clock.set_fixed_time(dt.datetime.fromtimestamp(now, dt.timezone.utc))
        open_lab(p, origin, "")
        sh = p.evaluate(SNAP)
        check("c. shared reader: on a page with NQ_EARLY the chart takes the head's early bars (180) and makes NO bars-topic request of its own",
              sh["src"] == 180 and not [u for u in p.mocked if "-bars/json" in u] and not errs, (sh["src"], p.mocked[:3], errs[:3]))
        ctx.close()
        ctx, p, errs, seen, off = AK.page(br, origin, mock={f"/{NC.TOPIC}-bars/json": ""})
        open_lab(p, origin, "")
        s = p.evaluate(SNAP)
        shot(p, "8-v6-empty", shots)
        check("c. an empty feed: never blank, never fake: 'No bars yet', no candle, the box keeps its full height (no layout shift)", s["bars"] == 0 and "No bars yet" in s["msg"] and p.evaluate("document.querySelector('.xch-box').getBoundingClientRect().height") >= 390 and not errs, (s, errs[:3]))
        ctx.close()
    finally:
        srv.shutdown()


def test_pages(shots=False):
    try:
        import playwright  # noqa: F401
    except ImportError:
        check("b. page tests skipped: no Playwright", True)
        return
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            t0 = time.time()
            test_demo(br, origin, shots)
            test_real(br, shots)
            check("b. the browser part ran in under 90 s", time.time() - t0 < 90, time.time() - t0)
    finally:
        srv.shutdown()


if __name__ == "__main__":
    test_static()
    if "--static" not in sys.argv:
        test_pages(shots="--shots" in sys.argv)
    AK.finish()
