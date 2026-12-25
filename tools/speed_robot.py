#!/usr/bin/env python3
"""SPEED ROBOT (team wave 12-25, lane t-speed): opens every page of renaissance/rooms.js like a slow iPhone and says how fast it is.

    python -X utf8 tools/speed_robot.py                                  every page once, table on screen
    python -X utf8 tools/speed_robot.py --pages home,nq/terminal.html    only these: an exact path, else every page containing the word
    python -X utf8 tools/speed_robot.py --why --json out.json --md out.md   pages over the budget get a second, traced visit: WHICH file:line costs it
    python -X utf8 tools/speed_robot.py --before DIR --rounds 3 --check  A/B against another site folder, same minute, median of 3; exit 1 = slower

The phone: 390 x 844 at 3x, touch, CPU 4x slower, a 4G line (60 ms round trip, 12 Mbit/s), empty cache, no service worker, ?intro=0
(the films are t-intros' job). Outside hosts (ntfy, fonts, prices) answer empty, so no run depends on the internet. Per page:
  fcp / lcp     first / largest paint, ms after the tap
  use           time until it can be used: first paint is done, the HTML is parsed, and from there on a tap waits under 100 ms (no main-thread
                task over 100 ms for the next 1 s)
  kb / req      bytes over the wire (gzip) and requests; js_kb = the script part
  lt_max / lt_n longest task and how many over 50 ms, whole visit
  fps_load / fps_idle / fps_scroll / fps_fx   frames per second in the 2 s after first paint / untouched / scrolling / dragging a finger over the main effect
  work_*        main-thread ms per frame in that phase (script + style + layout; not paint, which waits for the software GPU here); over 16.7 the
                phone's processor alone misses 60 fps
  cpu_*         for WebGL pages only: a second visit where the draw calls do nothing, so the graphics card is out of the sum
  cls, err, gl, cvs (largest canvas in Mpx, the sum of all), dpc (draw calls per frame)

What a machine without a graphics card CANNOT say: how fast an iPhone's GPU draws. WebGL, blur and big layers are drawn by the processor here
(SwiftShader), so fps_* on pages with gl > 0 is far too low and is never a verdict; judge() uses cpu_* / work_* there and the row is marked "GPU?".
The same goes for a 2D canvas over 1 Mpx: a trace blames whichever drawing call happened to wait (12-25: hubs/scout's drawWeb had 806 ms on it, and
taking the whole function out changed nothing). Prove a fix with --before on a copy of the site before asking anyone to make it.
Nor can it feel ProMotion 120 Hz, heat, Low Power Mode, Safari's own engine (this is Chromium), or video decoding on the phone.
The arithmetic is plain functions (tests/test_speed_robot.py). Read-only on the site; takes the shared browser lock unless --no-lock.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import phone_budget as PB  # noqa: E402

SITE = os.path.join(ROOT, "tools", "web_public")
QUERY = "?intro=0&welcome=0"
NET = {"offline": False, "latency": 60, "downloadThroughput": 12e6 / 8, "uploadThroughput": 4e6 / 8}
BUDGET = {"use": 2000, "lt_max": 200, "fps": 55}
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")
EXTRA = ["renaissance/home.html"]
# path (from the site root) -> owning lane; first match wins (docs/TEAM_WAVE_1225.md)
LANES = [
    (r"^renaissance/hubs/(terrain|vol|calendar|brain|liquidity)", "t-hubs-a"), (r"^renaissance/hubs/", "t-hubs-b"),
    (r"^renaissance/hubs/s_(terrain|vol|calendar|brain|liquidity)", "t-hubs-a"),
    (r"^renaissance/(trading|activity|chart|base|twowords|hud)|^nq/(index|nqdesk|$)", "t-trading"),
    (r"^renaissance/(bots|botlight)|^nq/(brains|live|alerts|pchealth)|^pc/|^kalshi/", "t-bots"),
    (r"^nq/(terminal|flow3d|replay|trainer|tqcore)", "t-terminal"),
    (r"^renaissance/(mffu|galaxy|hq)|^nq/(accounts|payouts|week|acctcore)|^journal/|^research/", "t-accounts"),
    (r"^renaissance/(money|fincore|wallet|portfolio|pfcard)|^ledger/|^business/", "t-money"),
    (r"^renaissance/(data|graph|brainview|kgraph)|^nq/(market|orderflow)", "t-dataroom"),
    (r"^renaissance/(more|night)|^jarvis/|^widget/", "t-jarvis"),
    (r"^renaissance/(planner|wc|plan)", "t-planner"), (r"^renaissance/(agency|modern)|^agency/", "t-agency"),
    (r"^renaissance/(personal|google-setup|ob2)", "t-personal"), (r"^renaissance/(intro|once)", "t-intros"),
    (r"^renaissance/(depth|chrome|fullscreen|pulse|theme|skin|polish)|^olympus/|^fx", "t-feel"),
    (r"^renaissance/(home|deck|today|obsidian|rooms)|^settings/|^index|^deckcore", "t-home"),
]


def lane_of(path):
    for rx, lane in LANES:
        if re.search(rx, path):
            return lane
    return "lead"


def rooms(site=SITE):
    """every page of rooms.js once, as paths from the site root (#sections of one page fold into one), Home first"""
    src = open(os.path.join(site, "renaissance", "rooms.js"), encoding="utf-8").read()
    data = json.loads(src.split("/*ROOMS*/", 1)[1].split("/*END ROOMS*/", 1)[0])
    out = list(EXTRA)
    for room in data:
        for it in room["items"]:
            p = os.path.normpath("renaissance/" + it["href"].split("#")[0].split("?")[0]).replace(os.sep, "/")
            if it["href"].split("#")[0].endswith("/"):
                p += "/"
            if p not in out:
                out.append(p)
    return out


# ------------------------------------------------------------------------------------------------ arithmetic
def usable(fcp, dcl, tasks, limit=100, quiet=1000):
    """tasks = [[start, dur]] in ms: the first moment after paint + parse from which no task over `limit` starts for `quiet` ms"""
    t = max(fcp or 0, dcl or 0)
    for s, d in sorted(tasks):
        if d <= limit or s + d <= t:
            continue
        if s - t >= quiet:
            break
        t = s + d
    return round(t)


def fps(ts):
    return round(1000.0 * (len(ts) - 1) / (ts[-1] - ts[0]), 1) if ts and len(ts) > 1 and ts[-1] > ts[0] else 0.0


def cap(work):
    """the frame rate the main thread alone allows"""
    return 60.0 if not work or work <= 1000 / 60 else round(1000.0 / work, 1)


def judge(r, budget=BUDGET):
    """what breaks the budget: [(what, value)], [] = fine. fps_* = the script alone misses it, true on any phone; paint_* = the script is light
    but this machine's software drawing was slow (big canvas, blur, large layers): likely, not proven, on a real GPU; never said of WebGL"""
    if r.get("error"):
        return [("does not open", r["error"])]
    out = []
    if r["use"] > budget["use"]:
        out.append(("use", r["use"]))
    lt = r.get("cpu_lt_max", r["lt_max"])
    if lt > budget["lt_max"]:
        out.append(("lt_max", lt))
    for ph in ("idle", "scroll", "fx"):
        v, seen = cap(r.get("cpu_work_" + ph, r.get("work_" + ph, 0))), r.get("fps_" + ph)
        big2d = not r.get("gl") and (r.get("mpx") or 0) >= 1      # script time on a big 2D canvas is mostly waiting for the software drawing
        if v < budget["fps"] and not big2d:
            out.append(("fps_" + ph, v))
        elif not r.get("gl") and seen is not None and seen < budget["fps"]:
            out.append(("paint_" + ph, seen))
    return out


def score(r):
    """bigger = worse, 1.0 = one budget used up; the sum of what is over"""
    if r.get("error"):
        return 99.0
    s = max(0, r["use"] / BUDGET["use"] - 1) + min(4, max(0, r.get("cpu_lt_max", r["lt_max"]) / BUDGET["lt_max"] - 1)) * .5
    for k, v in judge(r):
        if k.startswith(("fps_", "paint_")):
            s += (BUDGET["fps"] - v) / BUDGET["fps"] * (1 if k[0] == "f" else .3)
    return round(s, 2)


def median_row(rows):
    ok = [r for r in rows if not r.get("error")]
    if not ok:
        return rows[0]
    out = dict(ok[0])
    for k, v in ok[0].items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = round(statistics.median([r[k] for r in ok if isinstance(r.get(k), (int, float))]), 1)
    return out


# metric, how much worse is real (share, floor)
SLOWER = [("fcp", .20, 150), ("use", .20, 250), ("lt_max", .35, 80), ("kb", .10, 25), ("work_idle", .35, 3), ("work_scroll", .35, 3), ("work_fx", .35, 3)]


def slower(b, a):
    """[(metric, before, after)] where `a` is worse than `b` beyond the noise; WebGL pages compare the cpu_* visit"""
    if a.get("error"):
        return [] if b.get("error") else [("does not open", "ok", a["error"])]
    if b.get("error"):
        return []
    out = []
    for k, share, floor in SLOWER:
        kk = "cpu_" + k if "cpu_" + k in a and "cpu_" + k in b else k
        x, y = b.get(kk), a.get(kk)
        if x is None or y is None:
            continue
        if y > x * (1 + share) and y > x + floor:
            out.append((kk, x, y))
    if not a.get("gl"):                    # frames: only where the software drawing is not the judge
        for ph in ("idle", "scroll", "fx"):
            x, y = b.get("fps_" + ph), a.get("fps_" + ph)
            if x and y is not None and y < x * .8 and y < BUDGET["fps"]:
                out.append(("fps_" + ph, x, y))
    if (a.get("cls") or 0) > max(.1, (b.get("cls") or 0) + .1):
        out.append(("cls", b.get("cls"), a["cls"]))
    return out


COLS = [("page", "page"), ("fcp", "first paint"), ("use", "usable"), ("kb", "KB"), ("js_kb", "JS KB"), ("req", "files"), ("lt_max", "longest task"),
        ("lt_n", "tasks > 50"), ("fps_load", "fps load"), ("fps_idle", "fps idle"), ("fps_scroll", "fps scroll"), ("fps_fx", "fps effect"),
        ("work_idle", "work/frame idle"), ("work_scroll", "scroll"), ("work_fx", "effect"), ("gl", "WebGL"), ("mpx", "canvas Mpx"), ("dpc", "draws/frame"), ("cls", "shift"), ("err", "errors")]


def table(rows):
    out = ["| " + " | ".join(h for _, h in COLS) + " | over budget |", "|" + "---|" * (len(COLS) + 1)]
    for r in sorted(rows, key=score, reverse=True):
        if r.get("error"):
            out.append(f"| {r['page']} | does not open: {r['error']} |" + " |" * (len(COLS) - 1))
            continue
        cells = []
        for k, _ in COLS:
            v = str(r.get(k, ""))
            if "cpu_" + k in r and k != "page":
                v += f" (cpu {r['cpu_' + k]})"
            cells.append(v)
        out.append("| " + " | ".join(cells) + " | " + (", ".join(f"{k} {v}" for k, v in judge(r)) or "ok") + (" GPU?" if r.get("gl") else "") + " |")
    return out


# ------------------------------------------------------------------------------------------------ the visit
INIT = r"""(() => {
  if (window.__sp) return; const S = window.__sp = { lt: [], cls: 0, lcp: 0, gl: 0, draws: 0, fr: [], on: null };
  try { Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true }); } catch (e) {}
  try { performance.setResourceTimingBufferSize(4000); } catch (e) {}
  const ob = (type, f) => { try { new PerformanceObserver((l) => l.getEntries().forEach(f)).observe({ type, buffered: true }); } catch (e) {} };
  ob('longtask', (e) => S.lt.push([e.startTime, e.duration])); ob('largest-contentful-paint', (e) => { S.lcp = e.startTime; });
  ob('layout-shift', (e) => { if (!e.hadRecentInput) S.cls += e.value; });
  const raf = window.requestAnimationFrame.bind(window);
  S.go = () => { const me = S.on = {}; S.fr = []; S.d0 = S.draws; const f = (t) => { if (S.on !== me) return; S.fr.push(t); raf(f); }; raf(f); };
  S.stop = () => { S.on = null; return { ts: S.fr, draws: S.draws - (S.d0 || 0) }; };
  const g = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (k, ...a) { const had = this.__sg, c = g.call(this, k, ...a); if (c && /webgl/.test(String(k)) && !had) { this.__sg = 1; S.gl++; } return c; };
  for (const P of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) { if (!P) continue;
    for (const n of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced']) { const o = P.prototype[n]; if (!o) continue;
      P.prototype[n] = function (...a) { S.draws++; if (!window.__SP_NODRAW) return o.apply(this, a); }; } }
})();"""
NODRAW = "window.__SP_NODRAW = true;"
COLLECT = r"""() => { const S = window.__sp, n = performance.getEntriesByType('navigation')[0] || {}, p = performance.getEntriesByName('first-contentful-paint')[0];
  const res = performance.getEntriesByType('resource'); let b = n.transferSize || 0, js = 0; const top = [];
  for (const r of res) { const t = r.transferSize || 0; b += t; if (/\.m?js(\?|$)/.test(r.name)) js += t; top.push([Math.round(t / 1024), r.name.replace(location.origin + '/', '').split('?')[0]]); }
  let mpx = 0; document.querySelectorAll('canvas').forEach((c) => { mpx += c.width * c.height / 1e6; });
  return { fcp: p ? p.startTime : 0, dcl: n.domContentLoadedEventEnd || 0, load: n.loadEventEnd || 0, lcp: S.lcp, lt: S.lt, cls: S.cls, gl: S.gl, kb: b / 1024, js: js / 1024,
    req: res.length + 1, mpx, cvs: document.querySelectorAll('canvas').length, top: top.sort((x, y) => y[0] - x[0]).slice(0, 5), url: location.pathname,
    tall: Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0) - innerHeight,
    text: (document.body ? document.body.innerText : '').trim().length }; }"""
# the main effect = the biggest visible canvas, else the biggest svg / video / first big box; returns its middle inside the screen
FX = r"""() => { let best = null, a = 0; for (const e of document.querySelectorAll('canvas,video,svg,iframe')) { const r = e.getBoundingClientRect();
  const w = Math.min(r.right, innerWidth) - Math.max(r.left, 0), h = Math.min(r.bottom, innerHeight) - Math.max(r.top, 0); if (w < 120 || h < 80) continue;
  const s = w * h * (e.tagName === 'CANVAS' ? 3 : 1); if (s > a) { a = s; best = { x: Math.max(r.left, 0) + w / 2, y: Math.max(r.top, 0) + h / 2, w, h, t: e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') }; } }
  return best || { x: innerWidth / 2, y: innerHeight / 2, w: 300, h: 300, t: 'page' }; }"""


def context(br, nodraw=False):
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=UA, service_workers="block")
    ctx.add_init_script((NODRAW if nodraw else "") + INIT)
    ctx.route(lambda u: not u.startswith("http://127.0.0.1"), lambda r: r.fulfill(status=200, body="", headers={"access-control-allow-origin": "*"}))
    return ctx


def metrics(cdp):
    m = {x["name"]: x["value"] for x in cdp.send("Performance.getMetrics")["metrics"]}
    return 1000 * sum(m.get(k, 0) for k in ("ScriptDuration", "LayoutDuration", "RecalcStyleDuration"))


def phase(pg, cdp, act):
    w0 = metrics(cdp)
    pg.evaluate("window.__sp.go()")
    act()
    s = pg.evaluate("window.__sp.stop()")
    n = max(1, len(s["ts"]))
    return {"fps": fps(s["ts"]), "work": round((metrics(cdp) - w0) / n, 1), "dpc": round(s["draws"] / n, 1)}


def drag(cdp, fx, ms=1500):
    """a finger moving over the main effect, side to side, at 60 events a second"""
    x, y, half = fx["x"], fx["y"], min(110, fx["w"] / 3)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    t0, i = time.time(), 0
    while (time.time() - t0) * 1000 < ms:
        i += 1
        dx = half * (1 - abs((i % 80) / 20 - 2)) if i else 0
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx, "y": y + dx / 6}]})
        time.sleep(1 / 60)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def scroll(cdp, dist):
    for d in (-dist, dist):
        cdp.send("Input.synthesizeScrollGesture", {"x": 195, "y": 700, "yDistance": d, "speed": 1400, "gestureSourceType": "mouse"})


def visit(br, base, page, cpu=4, nodraw=False, trace=False):
    ctx = context(br, nodraw)
    pg = ctx.new_page()
    errs, row = [], {"page": page}
    pg.on("pageerror", lambda e: errs.append(str(e).splitlines()[0][:140]))
    try:
        cdp = ctx.new_cdp_session(pg)
        for m in ("Performance.enable", "Network.enable"):
            cdp.send(m)
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
        cdp.send("Network.emulateNetworkConditions", NET)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
        tr = Tracer(br) if trace else None
        pg.goto(base + "/" + page + QUERY, wait_until="commit", timeout=60000)
        pg.wait_for_function("performance.getEntriesByName('first-contentful-paint').length > 0", timeout=30000)
        lo = phase(pg, cdp, lambda: pg.wait_for_timeout(2000))
        pg.wait_for_load_state("load", timeout=60000)
        pg.wait_for_function("performance.now() > 4000", timeout=30000)
        idle = phase(pg, cdp, lambda: pg.wait_for_timeout(1500))
        c0 = pg.evaluate(COLLECT)
        fxb = pg.evaluate(FX)
        fx = phase(pg, cdp, lambda: drag(cdp, fxb))
        sc = phase(pg, cdp, lambda: scroll(cdp, min(1400, c0["tall"]))) if c0["tall"] > 150 else None
        if tr:
            row["trace"] = tr.stop()
        c = pg.evaluate(COLLECT)
        row.update(fcp=round(c["fcp"]), lcp=round(c["lcp"]), use=usable(c["fcp"], c["dcl"], c["lt"]), kb=round(c0["kb"]), js_kb=round(c0["js"]), req=c0["req"],
                   lt_max=round(max([d for _, d in c["lt"]] or [0])), lt_n=len(c["lt"]), gl=c["gl"], mpx=round(c["mpx"], 1), cls=round(c["cls"], 3), err=len(errs),
                   fps_load=lo["fps"], fps_idle=idle["fps"], fps_fx=fx["fps"], work_load=lo["work"], work_idle=idle["work"], work_fx=fx["work"], dpc=idle["dpc"],
                   fx=fxb["t"], top=c0["top"], text=c0["text"], errors=errs[:3], at=c["url"])
        if sc:
            row.update(fps_scroll=sc["fps"], work_scroll=sc["work"])
        t = max(c["lt"], key=lambda x: x[1], default=None)
        row["lt_at"] = round(t[0]) if t else None
    except Exception as e:  # noqa: BLE001   a page that never opens is a row, not a crash
        row["error"] = str(e).splitlines()[0][:160]
    finally:
        ctx.close()
    return row


def measure(br, base, page, cpu=4):
    r = visit(br, base, page, cpu)
    if r.get("gl"):                       # WebGL: again without the draws = what the phone's processor has to do
        q = visit(br, base, page, cpu, nodraw=True)
        if not q.get("error"):
            r.update({"cpu_" + k: q[k] for k in ("use", "lt_max", "fps_idle", "fps_scroll", "fps_fx", "work_idle", "work_scroll", "work_fx") if k in q})
            r["use_soft"], r["use"] = r["use"], min(r["use"], q["use"])
    return r


# ------------------------------------------------------------------------------------------------ WHY: a traced visit
class Tracer:
    """one Chromium trace over the visit: every task over 50 ms, what ran in it, and the script lines with the most time"""
    CATS = "devtools.timeline,disabled-by-default-devtools.timeline,disabled-by-default-v8.cpu_profiler,toplevel"

    def __init__(self, br):
        self.br = br
        import tempfile
        self.path = tempfile.mktemp(suffix=".json")
        br.start_tracing(path=self.path, categories=self.CATS.split(","))

    def stop(self):
        self.br.stop_tracing()
        with open(self.path, encoding="utf-8", errors="replace") as fh:
            ev = json.load(fh)
        os.remove(self.path)
        return explain(ev["traceEvents"] if isinstance(ev, dict) else ev)


KIND = {"Layout": "layout", "UpdateLayoutTree": "style", "Paint": "paint", "PrePaint": "paint", "Layerize": "paint", "Commit": "paint", "ParseHTML": "html", "ParseAuthorStyleSheet": "css"}


def short(url):
    return re.sub(r"^https?://[^/]+/", "", url or "").split("?")[0]


def explain(events, limit=100):
    """trace events -> {tasks: [{at, ms, kinds, lines}] (the 6 longest), lines: [[ms, "file:line fn"]] self time over the visit, own: the same by calling file}"""
    prof, kinds, mains = {}, [], {}
    for e in events:
        if e.get("name") == "thread_name" and e.get("args", {}).get("name") == "CrRendererMain":
            mains[(e["pid"], e["tid"])] = 0
    for e in events:
        if e.get("name") == "FunctionCall" or e.get("name") == "EvaluateScript":
            k = (e["pid"], e["tid"])
            if k in mains:
                mains[k] += e.get("dur", 0)
    if not mains:
        return {}
    pid, tid = max(mains, key=mains.get)
    t0 = min((e["ts"] for e in events if e.get("name") == "navigationStart" and e["pid"] == pid and "127.0.0.1" in json.dumps(e.get("args", {}))), default=None)
    tasks = []
    for e in events:
        if e.get("pid") != pid:
            continue
        n = e.get("name")
        if n in ("Profile", "ProfileChunk"):
            prof.setdefault(e["id"], []).append(e)
        elif e.get("tid") == tid and e.get("ph") == "X":
            if n in ("RunTask", "ThreadControllerImpl::RunTask") and e.get("dur", 0) > 50000:
                tasks.append(e)
            elif n in KIND:
                kinds.append(e)
    nodes, samples = {}, []
    for _, chunk in prof.items():
        t = None
        loc = {}
        for e in sorted(chunk, key=lambda x: x["ts"]):
            d = e["args"].get("data", {})
            if e["name"] == "Profile":
                t = d.get("startTime")
                continue
            cp = d.get("cpuProfile", {})
            for nd in cp.get("nodes", []):
                f = nd["callFrame"]
                loc[nd["id"]] = (f.get("functionName") or "(anonymous)", short(f.get("url")), f.get("lineNumber", -1) + 1, nd.get("parent"))
            for s, dt in zip(cp.get("samples", []), d.get("timeDeltas", [])):
                t = (t or 0) + dt
                samples.append((t, dt, s, loc))
    if t0 is None:
        t0 = min((s[0] for s in samples), default=0)

    def name(n, loc):
        fn, url, line, _ = loc.get(n, ("?", "", 0, None))
        return f"{url}:{line} {fn}" if url else fn

    def owner(n, loc):                    # the nearest page script above a native / library frame
        while n is not None and n in loc:
            fn, url, line, par = loc[n]
            if url and "vendor" not in url and ".min." not in url:
                return f"{url}:{line} {fn}"
            n = par
        return None

    def tally(a, b):
        own, self_ = {}, {}
        for t, dt, s, loc in samples:
            if a <= t <= b:
                k = name(s, loc)
                if k in ("(idle)", "(root)"):
                    continue
                self_[k] = self_.get(k, 0) + dt / 1000
                o = owner(s, loc)
                if o:
                    own[o] = own.get(o, 0) + dt / 1000
        top = lambda d, n: [[round(v), k] for k, v in sorted(d.items(), key=lambda kv: -kv[1])[:n] if v >= 5]
        return top(own, 6), top(self_, 6)

    out, seen = [], []
    for e in sorted(tasks, key=lambda x: -x["dur"]):
        a, b = e["ts"], e["ts"] + e["dur"]
        if len(out) >= 6 or any(a < y and b > x for x, y in seen):      # the same task under its second name
            continue
        seen.append((a, b))
        ks = {}
        for k in kinds:
            if a <= k["ts"] < b:
                ks[KIND[k["name"]]] = ks.get(KIND[k["name"]], 0) + k.get("dur", 0) / 1000
        own, self_ = tally(a, b)
        out.append({"at": round((a - t0) / 1000), "ms": round(e["dur"] / 1000), "kinds": {k: round(v) for k, v in ks.items() if v >= 3}, "own": own, "self": self_})
    own, self_ = tally(0, 1e18)
    ks = {}
    for k in kinds:
        ks[KIND[k["name"]]] = ks.get(KIND[k["name"]], 0) + k.get("dur", 0) / 1000
    return {"tasks": out, "own": own, "self": self_, "kinds": {k: round(v) for k, v in ks.items()}}


def why_lines(r):
    t = r.get("why") or {}
    out = [f"### {r['page']} ({lane_of(r['page'])}): " + ", ".join(f"{k} {v}" for k, v in judge(r))]
    out.append(f"- biggest files (KB): " + ", ".join(f"{n} {k}" for k, n in r.get("top", [])))
    for x in t.get("tasks", [])[:4]:
        out.append(f"- task {x['ms']} ms at {x['at']} ms {x['kinds']}: " + "; ".join(f"{m} ms {n}" for m, n in x["own"][:4]))
    out.append("- whole visit: " + "; ".join(f"{m} ms {n}" for m, n in t.get("own", [])) + f" | {t.get('kinds')}")
    out.append("- self time: " + "; ".join(f"{m} ms {n}" for m, n in t.get("self", [])))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--before", help="another site folder (e.g. pc's tools/web_public): each page measured in both, alternating")
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--pages", help="comma list: exact paths (nq/, nq/terminal.html), or words a path contains")
    ap.add_argument("--cpu", type=float, default=4)
    ap.add_argument("--jobs", type=int, default=1, help="pages at once (each its own browser); 1 = cleanest numbers; with more, every page over the budget is measured again alone")
    ap.add_argument("--why", action="store_true")
    ap.add_argument("--json")
    ap.add_argument("--md")
    ap.add_argument("--check", action="store_true", help="exit 1: with --before when a page got slower, else when a page is over the budget")
    ap.add_argument("--no-lock", action="store_true")
    a = ap.parse_args(argv)
    pages = rooms(a.site)
    if a.pages:
        w = [x.strip() for x in a.pages.split(",") if x.strip()]
        exact = [x for x in w if x in pages or os.path.exists(os.path.join(a.site, x))]
        pages = exact + [p for p in pages if p not in exact and any(x in p for x in w if x not in exact)]
    if not pages:
        print("no page matches " + str(a.pages))
        return 2
    import browser_lock
    import contextlib
    with contextlib.nullcontext() if a.no_lock else browser_lock.hold(browser_lock.DEFAULT, 2400):
        if a.jobs > 1:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(a.jobs) as ex:
                res = list(ex.map(work, [(a.site, a.before, [p], a.rounds, a.cpu, False) for p in pages]))
            rows, rows0 = [r for x in res for r in x[0]], [r for x in res for r in x[1]]
            b = {r["page"]: r for r in rows0}
            again = [r["page"] for r in rows if (slower(b[r["page"]], r) if rows0 else judge(r))]
            if again:
                print(f"{len(again)} page(s) again, alone", file=sys.stderr, flush=True)
                r2, r20 = work((a.site, a.before, again, a.rounds, a.cpu, a.why))
                new, new0 = {r["page"]: r for r in r2}, {r["page"]: r for r in r20}
                rows, rows0 = [new.get(r["page"], r) for r in rows], [new0.get(r["page"], r) for r in rows0]
        else:
            rows, rows0 = work((a.site, a.before, pages, a.rounds, a.cpu, a.why))
    lines = table(rows)
    bad = [r["page"] for r in rows if judge(r)]
    if rows0:
        b = {r["page"]: r for r in rows0}
        worse = {r["page"]: slower(b[r["page"]], r) for r in rows}
        bad = [p for p, w in worse.items() if w]
        lines += ["", "## slower than before", ""] + ([f"- {p} ({lane_of(p)}): " + ", ".join(f"{k} {x} -> {y}" for k, x, y in w) for p, w in worse.items() if w] or ["none"])
    if a.why:
        lines += ["", "## why", ""] + [ln for r in sorted(rows, key=score, reverse=True) if r.get("why") for ln in why_lines(r) + [""]]
    lines += ["", f"{len(rows)} pages, {len(bad)} {'slower' if rows0 else 'over budget'}"]
    for path, txt in ((a.md, "\n".join(lines) + "\n"), (a.json, json.dumps({"when": time.strftime("%Y-%m-%d %H:%M"), "rows": rows, "before": rows0}, indent=1))):
        if path:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(txt)
    print("\n".join(lines))
    return 1 if a.check and bad else 0


def work(job):
    site, before, pages, rounds, cpu, why = job
    from playwright.sync_api import sync_playwright
    srv, base = PB.serve(site)
    srv0, base0 = PB.serve(before) if before else (None, None)
    rows, rows0 = [], []
    with sync_playwright() as pw:
        br = PB.launch(pw)
        for p in pages:
            A, B = [], []
            for _ in range(max(1, rounds)):
                if base0:
                    B.append(measure(br, base0, p, cpu))
                A.append(measure(br, base, p, cpu))
            r = median_row(A)
            if base0:
                rows0.append(median_row(B))
            if why and judge(r) and not r.get("error"):
                r["why"] = visit(br, base, p, cpu, nodraw=bool(r["gl"]), trace=True).get("trace")
            rows.append(r)
            print(json.dumps({k: v for k, v in r.items() if k not in ("why", "top", "errors")}), file=sys.stderr, flush=True)
        br.close()
    for s in (srv, srv0):
        if s:
            s.shutdown()
    return rows, rows0


if __name__ == "__main__":
    sys.exit(main())
