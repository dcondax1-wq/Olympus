#!/usr/bin/env python3
"""LAG sweep (day-olyperf 2026-12-07, owner: "make sure it doesn't lag"): how smooth each main page is on an iPhone 13 with the CPU x4 slower.

    flock -w 2400 /tmp/olympus_browser.lock python -X utf8 tools/perf_lag.py [--pages gate,nq,...] [--json out.json] [--md out.md] [--cpu 4]

Per page (iPhone 13: 390 x 664 at 3x, touch, iPhone UA; CDP CPU throttle x4; no network throttle: this is about the phone's CPU / GPU,
service workers blocked; ?welcome=0&intro=0):
  fcp / tti        first contentful paint; "interactive" = the end of the last long task before a 2 s quiet window (from DOMContentLoaded)
  lt_load / lt_idle / lt_scroll   long-task milliseconds (sum of task time) while loading (to load + 3 s), in 5 s of idle, during a scroll
  fps_idle / fps_scroll           frames per second the main thread delivered in 5 s idle / during a 1500 px touch scroll down
  js_kb / css_kb / block_kb / block_n   decoded JS + CSS bytes; render-blocking bytes and files (Chromium's renderBlockingStatus)
  gl / canvas      WebGL contexts made / canvases in the page (all frames)
  raf_top / raf_bottom / raf_hidden  rAF callbacks per second idle at the top, scrolled to the bottom (hero off screen), and with the
                   page reported hidden (document.hidden = true + visibilitychange: what a loop that honours hidden sees)
  loops            the scripts behind those rAF callbacks (file:line, sampled stacks)
  timers           setInterval < 10 s and setTimeout chains re-armed >= 3 times in the idle window (file:line, ms)
  blur / anim      boxes (> 2000 px2) with backdrop-filter or a filter blur >= 10 px / CSS animations running at the end (CSS lag)
  heap_mb          JS heap after the run
Read-only. The page list: PAGES below (Home, Jarvis, NQ + its dock tabs, MFFU, Kalshi, Cities, the brains, Atlas).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import phone_budget as PB  # noqa: E402

SITE = os.path.join(ROOT, "tools", "web_public")
PAGES = ["gate/", "jarvis/", "nq/", "nq/live.html", "nq/index.html#chartCard", "nq/accounts.html", "nq/orderflow.html", "nq/brains.html",
         "nq/pchealth.html", "business/mffu.html", "kalshi/", "cities/", "brain/", "nq/brain.html", "atlas/"]
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")

INIT = r"""
(() => {
  if (window.__lag) return;
  const L = window.__lag = { lt: [], gl: 0, glc: [], track: 0, raf: 0, rafSites: {}, iv: [], to: {}, hid: false };
  try { performance.setResourceTimingBufferSize(5000); } catch (e) {}
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) L.lt.push([e.startTime, e.duration]); }).observe({ type: 'longtask', buffered: true }); } catch (e) {}
  const site = () => { const s = (new Error().stack || '').split('\n'); for (let i = 2; i < s.length; i++) { const m = /(https?:\/\/[^\s)]+):(\d+):\d+/.exec(s[i]);
      if (m && !/__lag/.test(s[i])) return m[1].replace(/^https?:\/\/[^\/]+\//, '').replace(/\?.*$/, '') + ':' + m[2]; } return '?'; };
  const raf0 = window.requestAnimationFrame;
  window.__raf0 = raf0.bind(window);
  window.requestAnimationFrame = function (cb) { L.raf++; if (L.track && (L.raf % 4 === 0)) { const k = site(); L.rafSites[k] = (L.rafSites[k] || 0) + 4; } return raf0.call(window, cb); };
  const si0 = window.setInterval, st0 = window.setTimeout;
  window.setInterval = function (f, ms, ...a) { const id = si0.call(window, f, ms, ...a); try { if ((+ms || 0) < 10000) L.iv.push([id, +ms || 0, site()]); } catch (e) {} return id; };
  const ci0 = window.clearInterval; window.clearInterval = function (id) { L.iv = L.iv.filter((x) => x[0] !== id); return ci0.call(window, id); };
  window.setTimeout = function (f, ms, ...a) { if (L.track) { const k = site(); const r = L.to[k] || (L.to[k] = [0, 1e9]); r[0]++; r[1] = Math.min(r[1], +ms || 0); } return st0.call(window, f, ms, ...a); };
  const g = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { const had = this.__laggl; const c = g.call(this, kind, ...rest);
    if (c && /webgl/.test(String(kind)) && !had) { this.__laggl = true; L.gl++; L.glc.push(site()); } return c; };
  const hd = Object.getOwnPropertyDescriptor(Document.prototype, 'hidden'), vs = Object.getOwnPropertyDescriptor(Document.prototype, 'visibilityState');
  try { Object.defineProperty(Document.prototype, 'hidden', { configurable: true, get() { return L.hid ? true : hd.get.call(this); } });
        Object.defineProperty(Document.prototype, 'visibilityState', { configurable: true, get() { return L.hid ? 'hidden' : vs.get.call(this); } }); } catch (e) {}
})();
"""

FRAMES = r"""(ms) => new Promise((res) => { const r = window.__raf0 || requestAnimationFrame; const ts = []; const t0 = performance.now();
  const f = (t) => { ts.push(t); if (performance.now() - t0 < ms) r(f); else res(ts); }; r(f); })"""
FRAMES_START = r"""() => { const r = window.__raf0 || requestAnimationFrame; window.__fr = []; window.__frOn = true;
  const f = (t) => { window.__fr.push(t); if (window.__frOn) r(f); }; r(f); }"""
FRAMES_STOP = r"""() => { window.__frOn = false; return window.__fr || []; }"""


def fps_of(ts):
    if not ts or len(ts) < 2:
        return 0.0
    span = ts[-1] - ts[0]
    return round(1000.0 * (len(ts) - 1) / span, 1) if span > 0 else 0.0


def lt_sum(lts, a, b):
    return round(sum(min(s + d, b) - max(s, a) for s, d in lts if s + d > a and s < b))


def tti(lts, dcl, quiet=2000):
    t = dcl
    for s, d in sorted(lts):
        if s + d <= t:
            continue
        if s - t >= quiet:
            break
        t = s + d
    return round(t)


def all_frames(pg, js, arg=None):
    out = []
    for fr in pg.frames:
        try:
            out.append(fr.evaluate(js) if arg is None else fr.evaluate(js, arg))
        except Exception:  # noqa: BLE001  a detached / cross-origin frame
            pass
    return out


def counters(pg):
    return all_frames(pg, "() => window.__lag ? { raf: window.__lag.raf, sites: window.__lag.rafSites, to: window.__lag.to } : null")


def set_track(pg, on):
    all_frames(pg, "(on) => { if (window.__lag) { window.__lag.track = on ? 1 : 0; if (on) { window.__lag.rafSites = {}; window.__lag.to = {}; } } }", on)


def raf_rate(pg, ms):
    a = sum((c or {}).get("raf", 0) for c in counters(pg))
    set_track(pg, True)
    pg.wait_for_timeout(ms)
    cs = counters(pg)
    set_track(pg, False)
    b = sum((c or {}).get("raf", 0) for c in cs)
    sites, to = {}, {}
    for c in cs:
        if not c:
            continue
        for k, v in (c.get("sites") or {}).items():
            sites[k] = sites.get(k, 0) + v
        for k, v in (c.get("to") or {}).items():
            r = to.setdefault(k, [0, 1e9])
            r[0] += v[0]
            r[1] = min(r[1], v[1])
    return round((b - a) * 1000.0 / ms, 1), sites, to


def scroll(cdp, dist):
    try:
        cdp.send("Input.synthesizeScrollGesture", {"x": 195, "y": 420, "yDistance": dist, "speed": 1200, "gestureSourceType": "touch"})
    except Exception:  # noqa: BLE001
        cdp.send("Input.synthesizeScrollGesture", {"x": 195, "y": 420, "yDistance": dist, "speed": 1200, "gestureSourceType": "mouse"})


def measure(br, base, page, cpu=4, query=PB.QUERY):
    path, _, frag = page.partition("#")
    url = base + "/" + path + query + ("#" + frag if frag else "")
    ctx = br.new_context(viewport={"width": 390, "height": 664}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=UA,
                         service_workers="block")
    ctx.add_init_script(INIT)
    ctx.route("**/ntfy.sh/**", lambda r: r.fulfill(status=200, body="{}"))
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
    row = {"page": page}
    try:
        cdp = ctx.new_cdp_session(pg)
        if cpu > 1:
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
        t0 = time.time()
        pg.goto(url, wait_until="load", timeout=120000)
        row["load_s"] = round(time.time() - t0, 1)
        pg.wait_for_timeout(3000)
        nav = pg.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0] || {}; const p = performance.getEntriesByName('first-contentful-paint')[0];
            return { dcl: n.domContentLoadedEventEnd || 0, load: n.loadEventEnd || 0, fcp: p ? p.startTime : 0, now: performance.now() }; }""")
        # idle 5 s at the top
        ts = pg.evaluate(FRAMES, 5000)
        row["fps_idle"] = fps_of(ts)
        row["jank_idle"] = sum(1 for a, b in zip(ts, ts[1:]) if b - a > 50)
        t_idle0, t_idle1 = (ts[0], ts[-1]) if ts else (0, 0)
        row["raf_top"], s_top, to_top = raf_rate(pg, 2000)
        # the scroll: down 1500 px and back, frames counted the whole time
        pg.evaluate(FRAMES_START)
        t_s0 = pg.evaluate("performance.now()")
        scroll(cdp, -1500)
        ts2 = pg.evaluate(FRAMES_STOP)
        t_s1 = pg.evaluate("performance.now()")
        row["fps_scroll"] = fps_of(ts2)
        row["jank_scroll"] = sum(1 for a, b in zip(ts2, ts2[1:]) if b - a > 50)
        pg.wait_for_timeout(300)
        row["raf_bottom"], s_bot, _ = raf_rate(pg, 2000)
        scroll(cdp, 1500)
        row["scrolled"] = pg.evaluate("Math.max(document.scrollingElement ? document.scrollingElement.scrollHeight : 0, document.body ? document.body.scrollHeight : 0) > innerHeight + 200")
        # hidden
        all_frames(pg, "() => { if (window.__lag) { window.__lag.hid = true; document.dispatchEvent(new Event('visibilitychange')); } }")
        pg.wait_for_timeout(500)
        row["raf_hidden"], s_hid, to_hid = raf_rate(pg, 2500)
        all_frames(pg, "() => { if (window.__lag) { window.__lag.hid = false; document.dispatchEvent(new Event('visibilitychange')); } }")
        data = pg.evaluate("""() => { const L = window.__lag || { lt: [] }; const res = performance.getEntriesByType('resource');
            let js = 0, css = 0, bk = 0, bn = 0;
            for (const r of res) { const n = r.name.split('?')[0]; const sz = r.decodedBodySize || 0;
              if (/\\.m?js$/.test(n)) js += sz; else if (/\\.css$/.test(n)) css += sz;
              if (r.renderBlockingStatus === 'blocking') { bk += sz; bn++; } }
            const nav = performance.getEntriesByType('navigation')[0]; if (nav) { bk += nav.decodedBodySize || 0; bn++; }
            return { lt: L.lt, gl: L.gl, glc: L.glc, iv: L.iv.map((x) => [x[1], x[2]]), js, css, bk, bn,
                     heap: performance.memory ? performance.memory.usedJSHeapSize : 0 }; }""")
        frames_data = all_frames(pg, "() => ({ canvas: document.querySelectorAll('canvas').length, gl: window.__lag ? window.__lag.gl : 0, "
                                     "iv: window.__lag ? window.__lag.iv.map((x) => [x[1], x[2]]) : [], tier: window.OlyPerf ? OlyPerf.tier : '', "
                                     "blur: (() => { let n = 0; for (const e of document.querySelectorAll('body *')) { const c = getComputedStyle(e); "
                                     "if ((c.backdropFilter && c.backdropFilter !== 'none') || /blur\\(([1-9]\\d)/.test(c.filter || '')) { const r = e.getBoundingClientRect(); if (r.width * r.height > 2000) n++; } } return n; })(), "
                                     "anim: document.getAnimations ? document.getAnimations().filter((a) => a.playState === 'running').length : 0 })")
        lts = data["lt"]
        end_load = nav["load"] + 3000
        row.update({
            "fcp": round(nav["fcp"]), "tti": tti(lts, nav["dcl"]),
            "lt_load": lt_sum(lts, 0, end_load), "lt_idle": lt_sum(lts, t_idle0, t_idle1), "lt_scroll": lt_sum(lts, t_s0, t_s1),
            "lt_total": round(sum(d for _, d in lts)), "lt_n": len(lts),
            "js_kb": round(data["js"] / 1024), "css_kb": round(data["css"] / 1024), "block_kb": round(data["bk"] / 1024), "block_n": data["bn"],
            "gl": sum(f["gl"] for f in frames_data), "canvas": sum(f["canvas"] for f in frames_data), "frames": len(frames_data),
            "heap_mb": round(data["heap"] / 1048576, 1), "tier": (frames_data[0] or {}).get("tier", "") if frames_data else "",
            "errors": len(errs), "blur": sum(f.get("blur", 0) for f in frames_data), "anim": sum(f.get("anim", 0) for f in frames_data),
        })
        top = lambda s: sorted(s.items(), key=lambda kv: -kv[1])[:4]
        row["loops"] = {"top": top(s_top), "bottom": top(s_bot), "hidden": top(s_hid)}
        ivs = {}
        for f in frames_data:
            for ms, st in f["iv"]:
                ivs[st] = min(ivs.get(st, 1e9), ms)
        row["timers"] = sorted([[k, v] for k, v in ivs.items()], key=lambda x: x[1])[:8]
        row["chains"] = sorted([[k, v[0], v[1]] for k, v in to_top.items() if v[0] >= 3], key=lambda x: -x[1])[:6]
        row["chains_hidden"] = sorted([[k, v[0], v[1]] for k, v in to_hid.items() if v[0] >= 2], key=lambda x: -x[1])[:6]
    except Exception as e:  # noqa: BLE001
        row["error"] = str(e).splitlines()[0][:200]
    finally:
        ctx.close()
    return row


COLS = [("page", "page"), ("fps_idle", "fps idle"), ("fps_scroll", "fps scroll"), ("lt_idle", "LT idle ms"), ("lt_load", "LT load ms"),
        ("fcp", "first paint ms"), ("tti", "interactive ms"), ("block_kb", "blocking kB"), ("block_n", "blocking files"), ("js_kb", "JS kB"),
        ("css_kb", "CSS kB"), ("gl", "WebGL"), ("canvas", "canvas"), ("raf_top", "rAF/s top"), ("raf_bottom", "rAF/s bottom"),
        ("raf_hidden", "rAF/s hidden"), ("blur", "blur boxes"), ("anim", "CSS anims"), ("heap_mb", "heap MB")]


def badness(r):
    if r.get("error"):
        return 1e9
    return (60 - min(60, r.get("fps_idle", 0))) * 3 + (60 - min(60, r.get("fps_scroll", 0))) * 2 + r.get("lt_idle", 0) / 50 + r.get("lt_load", 0) / 500


def table(rows):
    rows = sorted(rows, key=badness, reverse=True)
    out = ["| " + " | ".join(h for _, h in COLS) + " |", "|" + "---|" * len(COLS)]
    for r in rows:
        if r.get("error"):
            out.append(f"| {r['page']} | error: {r['error']} |")
            continue
        out.append("| " + " | ".join(str(r.get(k, "")) for k, _ in COLS) + " |")
    return out


def details(rows):
    out = []
    for r in sorted(rows, key=badness, reverse=True):
        if r.get("error"):
            continue
        lp = r.get("loops", {})
        fmt = lambda xs: ", ".join(f"{k} ({v})" for k, v in xs) or "none"
        out.append(f"- **{r['page']}**: loops at top: {fmt(lp.get('top', []))}; scrolled down: {fmt(lp.get('bottom', []))}; hidden: {fmt(lp.get('hidden', []))}")
        if r.get("timers"):
            out.append("  - intervals < 10 s: " + ", ".join(f"{k} every {v} ms" for k, v in r["timers"]))
        if r.get("chains"):
            out.append("  - timeout chains (2 s idle): " + ", ".join(f"{k} x{n} (min {m} ms)" for k, n, m in r["chains"]))
        if r.get("chains_hidden"):
            out.append("  - timeout chains while hidden (2.5 s): " + ", ".join(f"{k} x{n} (min {m} ms)" for k, n, m in r["chains_hidden"]))
    return out


CMP = [("fps_idle", "fps idle"), ("fps_scroll", "fps scroll"), ("lt_idle", "LT idle ms"), ("lt_load", "LT load ms"), ("tti", "interactive ms"),
       ("block_kb", "blocking kB"), ("block_n", "blocking files"), ("gl", "WebGL"), ("raf_bottom", "rAF/s bottom"), ("raf_hidden", "rAF/s hidden")]


def compare(before, after):
    b = {r["page"]: r for r in before}
    out = ["| page | " + " | ".join(h for _, h in CMP) + " |", "|" + "---|" * (len(CMP) + 1)]
    for r in sorted(after, key=lambda x: badness(b.get(x["page"], x)), reverse=True):
        r0 = b.get(r["page"], {})
        if r.get("error") or r0.get("error"):
            out.append(f"| {r['page']} | error: {r.get('error') or r0.get('error')} |")
            continue
        out.append(f"| {r['page']} | " + " | ".join(f"{r0.get(k, '')} -> {r.get(k, '')}" for k, _ in CMP) + " |")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--pages", default=",".join(PAGES))
    ap.add_argument("--json")
    ap.add_argument("--md")
    ap.add_argument("--cpu", type=float, default=4)
    ap.add_argument("--before", help="A/B: a second site folder (e.g. the base commit's tools/web_public) measured right before each page "
                                     "of --site, so machine load hits both the same; writes --before-json too")
    ap.add_argument("--before-json")
    ap.add_argument("--rounds", type=int, default=1, help="measure each page N times (A/B alternating) and keep each side's best idle-fps row: "
                                                         "the machine's other load only ever makes a run slower")
    a = ap.parse_args(argv)
    from playwright.sync_api import sync_playwright
    srv, base = PB.serve(a.site)
    srv0, base0 = PB.serve(a.before) if a.before else (None, None)
    rows, rows0 = [], []
    with sync_playwright() as pw:
        br = PB.launch(pw)
        best = lambda x, y: y if (x is None or x.get("error") or (not y.get("error") and y.get("fps_idle", 0) > x.get("fps_idle", 0))) else x
        for p in [x for x in a.pages.split(",") if x]:
            r0 = r = None
            for _ in range(max(1, a.rounds)):
                if base0:
                    r0 = best(r0, measure(br, base0, p, a.cpu))
                r = best(r, measure(br, base, p, a.cpu))
            if base0:
                rows0.append(r0)
                print("before " + json.dumps({k: v for k, v in r0.items() if k not in ("loops", "timers", "chains", "chains_hidden")}), flush=True)
            rows.append(r)
            print(("after " if base0 else "") + json.dumps({k: v for k, v in r.items() if k not in ("loops", "timers", "chains", "chains_hidden")}), flush=True)
        br.close()
    srv.shutdown()
    if srv0:
        srv0.shutdown()
    load = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0
    for path, rs in ((a.json, rows), (a.before_json, rows0)):
        if path and rs:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            json.dump({"when": time.strftime("%Y-%m-%d %H:%M"), "cpu": a.cpu, "load1": load, "rows": rs}, open(path, "w"), indent=1)
    lines = table(rows) + [""] + details(rows)
    if rows0:
        lines += ["", "## before -> after (A/B, same minute per page)", ""] + compare(rows0, rows)
    if a.md:
        open(a.md, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
