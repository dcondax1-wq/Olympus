"""DASH v6 budget harness (dash-motion 2026-12-03): nq/v5.html as an iPhone sees it, with every lane, and a table per section / lane.

iPhone 390 x 844, DPR 3, Safari UA, touch; CDP CPU throttle 4x (Emulation.setCPUThrottlingRate) + a phone 4G line (40 ms, 10 Mbit/s);
the real-shape fixture (fixture.json's home as ../home.json), outside hosts answered empty, no service worker, empty cache.
Measured: first screen KB (on the wire) + requests asked for before the load event (idle loads after it: reported apart), LCP, CLS, long tasks > 120 ms, WebGL contexts (must be 1 or 0),
JS heap; per section: what opening it costs (KB, requests, long tasks), scroll fps + p95 frame during a scripted scroll top -> bottom;
per lane: its own x-<lane>.* raw KB (js <= 80, 3D lanes <= 120, shared three.js not counted).
BUDGET v6: first screen <= 600 KB and <= 40 requests; LCP < 2.0 s; scroll >= 55 fps; no long task > 120 ms; CLS < 0.05; 1 WebGL context;
lane js <= 80 KB (3D <= 120); 0 console errors.

  python -X utf8 -m tests.test_dash_v6_budget                 the working tree as it is
  python -X utf8 -m tests.test_dash_v6_budget --heads         origin/dash-frame's page + every origin/dash-<lane> head's own files on top
  python -X utf8 -m tests.test_dash_v6_budget --heads --base origin/pc --v7   v7: pc's web tree, then every lane head (dash7-<lane> wins over dash-<lane>)
  python -X utf8 -m tests.test_dash_v6_budget --url https://dcondax1-wq.github.io/nq/v5.html   the published page (real Pages gzip, real data)
  ... --q "?glmode=blit"  (default: x-gl picks its mode itself, as on a phone)   --no-throttle   --net none   --json out.json   --strict (exit 1 on any budget miss; default: report only, exit 1 only if it breaks)
"""
from __future__ import annotations

import functools
import gzip
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
NQREL = "tools/web_public/nq/"
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")
BUDGET = {"first_kb": 600, "first_req": 40, "lcp_ms": 2000, "fps": 55, "long_ms": 120, "cls": 0.05, "gl": 1, "lane_kb": 80, "lane3d_kb": 120}
LANES_3D = {"gl", "brain", "ports", "chart", "perf", "worlds", "core", "film", "market", "journal", "system", "accounts"}   # v7: every 3D lane   # lanes allowed 120 KB (they draw 3D through x-gl)
EXTRA = {"design": ["icons", "style"], "system": ["updates"], "worlds": ["city"]}   # files a lane ships under another x- name
SHARED = {"frame", "design", "gl", "motion"}            # whole-page layers: their files load on every section


def git(*a: str) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=False).stdout


BASE_FILES: set = set()   # with --base: the web files on the base ref; a lane's NEW data file (not on base) rides with the lane


def overlay_heads(tmp: str) -> dict:
    """origin/dash-frame's v5.html + x-frame.*, then each origin/dash-<lane>'s own nq/x-<lane>* / lab-<lane>.html / vendor files on top"""
    git("fetch", "-q", "origin", "+refs/heads/dash-*:refs/remotes/origin/dash-*", "+refs/heads/dash7-*:refs/remotes/origin/dash7-*",
        "+refs/heads/dash8-*:refs/remotes/origin/dash8-*")
    pick: dict = {}   # lane -> branch: dash8-<lane> (v8) wins over dash7-<lane> (v7) over dash-<lane>
    for pre in ("dash-", "dash7-") if "--v7" in sys.argv else ("dash-", "dash7-", "dash8-"):   # --v7 = the frozen v7 heads only
        for r in git("branch", "-r", "--list", f"origin/{pre}*").split():
            br = r.strip().split("/", 1)[1]
            pick[br[len(pre):]] = br
    for u in [sys.argv[i + 1] for i, x in enumerate(sys.argv[:-1]) if x == "--use"]:   # --use cockpit=dash7-cockpit-cls: the head the lead will land
        lane, br = u.split("=", 1); pick.pop(br.split("-", 1)[1], None); pick[lane] = br
    got: dict = {}
    for lane, br in sorted(pick.items()):
        names = "|".join(re.escape(n) for n in [lane] + EXTRA.get(lane, []))
        own = re.compile(rf"^{re.escape(NQREL)}(x-(?:{names})[.-][^/]*|lab-{re.escape(lane)}\.html|{re.escape(lane)}/.*|{re.escape(lane)}(?:_[a-z0-9_]+)?\.json)$")
        frame_page = re.compile(rf"^{re.escape(NQREL)}(v5\.html|fixture\.json)$")
        vendor = re.compile(rf"^{re.escape(NQREL)}vendor/")
        sha = git("rev-parse", "--short", "origin/" + br).strip()
        files = [f for f in git("ls-tree", "-r", "--name-only", "origin/" + br, "--", NQREL).splitlines()
                 if own.match(f) or (lane == "frame" and frame_page.match(f)) or (lane == "gl" and vendor.match(f))
                 or (BASE_FILES and f.endswith(".json") and f not in BASE_FILES)]
        for f in files:
            blob = subprocess.run(["git", "show", f"origin/{br}:{f}"], cwd=ROOT, capture_output=True, check=False).stdout
            dst = os.path.join(tmp, f[len("tools/web_public/"):])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as fh:
                fh.write(blob)
        got[lane if br.startswith("dash-") else lane + "(v7)"] = (sha, len(files))
    return got


class _H(http.server.SimpleHTTPRequestHandler):
    over = ""

    def log_message(self, *a):  # noqa: D401
        pass

    def translate_path(self, path):
        p = super().translate_path(path)
        if self.over:
            rel = os.path.relpath(p, self.directory)
            o = os.path.join(self.over, rel)
            if not rel.startswith("..") and os.path.isfile(o):
                return o
        return p

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass

    GZ: dict = {}
    TEXT = (".js", ".mjs", ".css", ".html", ".json", ".svg", ".txt", ".webmanifest")

    def do_GET(self):   # gzip text like GitHub Pages does, so "KB on the wire" is what the phone downloads
        p = self.translate_path(self.path)
        if "gzip" not in self.headers.get("Accept-Encoding", "") or not os.path.isfile(p) or not p.lower().endswith(self.TEXT):
            return super().do_GET()
        st = os.stat(p)
        if self.headers.get("If-Modified-Since") == self.date_time_string(int(st.st_mtime)):
            self.send_response(304)
            self.end_headers()
            return
        key = (p, st.st_mtime)
        if key not in self.GZ:
            with open(p, "rb") as f:
                self.GZ[key] = gzip.compress(f.read(), 6)
        body = self.GZ[key]
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(p))
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Last-Modified", self.date_time_string(int(st.st_mtime)))
        self.send_header("Cache-Control", "max-age=600")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass


def base_tree(ref: str, dst: str) -> str:
    """tools/web_public as it is on `ref` (e.g. origin/pc), unpacked into dst; returns the web root"""
    git("fetch", "-q", "origin", ref.split("/", 1)[-1])
    os.makedirs(dst, exist_ok=True)
    a = subprocess.run(["git", "archive", ref, "tools/web_public"], cwd=ROOT, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", dst], input=a, check=True)
    return os.path.join(dst, "tools", "web_public")


ROOTWEB = [WEB]   # the web root served under the overlay (--base REF swaps it)


def serve(over: str = ""):
    h = functools.partial(type("H", (_H,), {"over": over}), directory=ROOTWEB[0])
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


# data files the lead creates at landing (lead decision 12-03): a 404 for these is reported apart, not as a page error
LANDING_FILES = ("/nq/worlds_bars.json", "/nq/core.json")


def lane_of(url: str) -> str | None:
    m = re.search(r"/nq/x-([a-z0-9]+)[.-]", url)
    return m.group(1) if m else None


def lane_files(over: str) -> dict:
    """raw KB of each lane's own js / css (overlay first, then the working tree)"""
    out: dict = {}
    for base in (os.path.join(ROOTWEB[0], "nq"), os.path.join(over, "nq") if over else None):
        if not base or not os.path.isdir(base):
            continue
        for f in os.listdir(base):
            m = re.match(r"^x-([a-z0-9]+)(?:-[^./]*)?\.(js|css)$", f)
            if m:
                out.setdefault(m.group(1), {})[f] = os.path.getsize(os.path.join(base, f))
    return out


INIT = r"""(() => {
  const B = window.__bud = { lcp: 0, cls: 0, long: [], gl: 0, glCanvases: 0, errs: [] };
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) { B.lcp = e.renderTime || e.loadTime || e.startTime; const n = e.element; (B.lcpEls = B.lcpEls || []).push([Math.round(B.lcp), e.size, n ? n.tagName + (n.id ? '#' + n.id : '') + (typeof n.className === 'string' && n.className ? '.' + n.className.trim().split(/\s+/).slice(0, 2).join('.') : '') : '?', (e.url || '').slice(-30)]); } }).observe({ type: 'largest-contentful-paint', buffered: true }); } catch (e) {}
  B.shifts = [];
  const nm = n => !n ? '?' : (n.id ? '#' + n.id : (n.closest && n.closest('[id]') ? '#' + n.closest('[id]').id + ' ' : '') + (n.className && n.className.baseVal === undefined ? '.' + String(n.className).trim().split(/\s+/)[0] : n.nodeName.toLowerCase()));
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) { B.cls += e.value; B.shifts.push([(function (t) { var L = window.__secT || [], n = 'first'; for (var i = 0; i < L.length; i++) if (L[i][0] <= t) n = L[i][1]; return n; })(e.startTime), Math.round(e.value * 1000) / 1000, (e.sources || []).slice(0, 3).map(x => nm(x.node) + ' ' + [x.previousRect.x, x.previousRect.y, x.previousRect.width, x.previousRect.height, '>', x.currentRect.x, x.currentRect.y, x.currentRect.width, x.currentRect.height].map(v => typeof v === 'number' ? Math.round(v) : v).join(',')).join(' | ')]); } }).observe({ type: 'layout-shift', buffered: true }); } catch (e) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) B.long.push([Math.round(e.startTime), Math.round(e.duration), window.__sec || 'first']); }).observe({ type: 'longtask', buffered: true }); } catch (e) {}
  B.loaf = [];
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) { if (e.duration < 50) continue; const sc = (e.scripts || []).slice().sort((a, b) => b.duration - a.duration)[0];
    B.loaf.push([window.__sec || 'first', Math.round(e.duration), Math.round(e.blockingDuration || 0), sc ? (String(sc.sourceURL || '').replace(/^https?:\/\/[^/]+/, '').replace(/\?.*/, '') + ' ' + (sc.sourceFunctionName || sc.invoker || '')).trim() + ' [fl ' + Math.round(sc.forcedStyleAndLayoutDuration || 0) + '] ' + Math.round(sc.duration) + 'ms' : 'style/layout/paint ' + Math.round(e.renderStart ? e.startTime + e.duration - e.renderStart : 0) + 'ms']); } }).observe({ type: 'long-animation-frame', buffered: true }); } catch (e) {}
  const o = HTMLCanvasElement.prototype.getContext, seen = new WeakSet();
  HTMLCanvasElement.prototype.getContext = function (t, ...a) { const c = o.call(this, t, ...a); if (c && /webgl/.test(t) && !seen.has(this)) { seen.add(this); B.gl++; (B.glBy = B.glBy || []).push([window.__sec || 'first', ((new Error().stack || '').match(/https?:[^\s)]+/g) || []).map(u => u.replace(/^https?:\/\/[^/]+/, '').replace(/\?[^:]*/, '')).filter(u => !/^:/.test(u)).slice(1, 4).join(' < ')]); } return c; };
  if (window.OffscreenCanvas) { const oo = OffscreenCanvas.prototype.getContext; OffscreenCanvas.prototype.getContext = function (t, ...a) { const c = oo.call(this, t, ...a); if (c && /webgl/.test(t) && !seen.has(this)) { seen.add(this); B.gl++; } return c; }; }
})()"""

SCROLL = r"""async () => {
  const H = () => Math.max(document.documentElement.scrollHeight, document.body.scrollHeight) - innerHeight;
  window.scrollTo(0, 0); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const total = H(); if (total < 40) return { fps: null, p95: null, frames: 0, px: total };
  const ms = Math.min(3000, Math.max(1200, total * 1.2)), t0 = performance.now(), dts = []; let last = t0;
  await new Promise(done => { function f(t) { dts.push(t - last); last = t; const p = Math.min(1, (t - t0) / ms); window.scrollTo(0, total * p); if (p < 1) requestAnimationFrame(f); else done(); } requestAnimationFrame(f); });
  const T = performance.now() - t0, s = dts.slice(1).sort((a, b) => a - b);
  return { fps: Math.round(10 * (dts.length - 1) * 1000 / T) / 10, p95: Math.round(s[Math.floor(s.length * .95)] || 0), frames: dts.length, px: total };
}"""


def run(over: str, throttle: bool, net: str, q: str = "", live: str = "") -> dict:
    from playwright.sync_api import sync_playwright
    if live:
        return run_live(live, throttle, net)
    fx = os.path.join(over, "nq", "fixture.json") if over and os.path.isfile(os.path.join(over, "nq", "fixture.json")) else os.path.join(ROOTWEB[0], "nq", "fixture.json")
    home = json.loads(open(fx if os.path.isfile(fx) else os.path.join(NQ, "fixture.json"), encoding="utf-8").read())["home"]
    srv, base = serve(over)
    return _browse(base, base + "/nq/v5.html" + q, home, srv, throttle, net)


def _browse(base: str, page_url: str, home, srv, throttle: bool, net: str) -> dict:
    from playwright.sync_api import sync_playwright
    R: dict = {"sections": [], "errors": []}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                                user_agent=UA, service_workers="block")
            pg = ctx.new_page()
            cdp = ctx.new_cdp_session(pg)
            reqs: dict = {}
            cdp.send("Network.enable")
            def who(e):   # the script that asked: first frame of the initiator stack with a URL
                st, urls = (e.get("initiator") or {}).get("stack") or {}, []
                while st:   # frame's page-level fetch memo (inline in v5.html) wraps every fetch: name the caller under it
                    urls += [re.sub(r"^https?://[^/]+", "", f["url"]).split("?")[0] for f in st.get("callFrames", []) if f.get("url")]
                    st = st.get("parent")
                inner = [u for u in urls if not u.endswith("/v5.html")]
                return (inner or urls or [(e.get("initiator") or {}).get("url", "")[-40:]])[0]
            cdp.on("Network.requestWillBeSent", lambda e: reqs.__setitem__(e["requestId"], {"url": e["request"]["url"], "kb": 0.0, "t": time.time(), "by": who(e), "m": e["request"].get("method", ""), "rt": e.get("type", ""), "redir": bool(e.get("redirectResponse"))}))
            if os.environ.get("BUDGET_DEBUG_URL"):
                cdp.on("Network.responseReceived", lambda e: os.environ["BUDGET_DEBUG_URL"] in e["response"]["url"] and print("DBGRESP", round(time.time() % 1000, 1), e["response"]["status"], e["response"].get("headers", {}).get("content-length"), e["response"].get("fromServiceWorker"), e["response"].get("fromDiskCache"), e["response"]["url"][-30:], flush=True))
            cdp.on("Network.loadingFinished", lambda e: reqs.get(e["requestId"]) is not None and reqs[e["requestId"]].__setitem__("kb", e.get("encodedDataLength", 0) / 1024))
            if throttle:
                cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            if net == "4g":
                cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 40, "downloadThroughput": 10e6 / 8, "uploadThroughput": 3e6 / 8})
            cdp.send("Performance.enable")

            def con(m):
                if m.type == "error":
                    u = (m.location or {}).get("url", "")
                    if "404" in m.text and any(f in u.split("?")[0] for f in LANDING_FILES):
                        R.setdefault("landing", []).append(u.split("?")[0][-40:])
                        return
                    R["errors"].append(m.text[:140] + (" @ " + u[-50:] if u else ""))
            pg.on("console", con)
            pg.on("pageerror", lambda e: R["errors"].append("page: " + str(e)[:160]))
            if home is not None:   # local: the fixture's home, outside hosts answered empty; live: everything real
                REAL = ("https://fonts.googleapis.com/", "https://fonts.gstatic.com/")   # real web fonts: their swap is a real layout shift
                pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(REAL) else r.fulfill(status=200, body="", content_type="text/plain") if not r.request.url.startswith(base)
                         else (r.fulfill(status=200, body=json.dumps(home), content_type="application/json")
                               if r.request.url.split("?")[0].endswith("/home.json") else r.continue_()))
            pg.add_init_script(INIT)
            if os.environ.get("BUDGET_INIT"):
                pg.add_init_script(os.environ["BUDGET_INIT"])
            t0 = time.time()
            pg.goto(page_url, wait_until="load", timeout=90000)
            t_load = time.time()    # first screen = what was asked for before the load event; later idle loads are reported apart
            quiet(pg, reqs)
            allr = [r for r in reqs.values() if not r["url"].startswith("data:")]
            first = [r for r in allr if r["t"] <= t_load]
            idle = [r for r in allr if r["t"] > t_load]
            R["idle"] = {"kb": round(sum(r["kb"] for r in idle), 1), "req": len(idle),
                         "top": sorted(([round(r["kb"], 1), r["url"].split(base, 1)[-1].split("?")[0]] for r in idle), key=lambda x: -x[0])[:6]}
            B = pg.evaluate("window.__bud")
            R["lcp_els"] = B.get("lcpEls", [])
            R["first"] = {"kb": round(sum(r["kb"] for r in first), 1), "req": len(first), "lcp": round(B["lcp"]), "cls": round(B["cls"], 3),
                          "long": [x for x in B["long"] if x[1] > BUDGET["long_ms"]], "load_s": round(time.time() - t0, 1),
                          "by_lane": by_lane(first)}
            tabs = pg.evaluate("window.NQF ? NQF.TABS.map(t => t[0]) : []")
            for tab in tabs:
                n0, l0 = len(reqs), len(pg.evaluate("window.__bud.long"))
                pg.evaluate("t => { window.__sec = t; (window.__secT = window.__secT || []).push([performance.now(), t]); }", tab)
                btn = pg.locator(f".nqf-bar [data-tab={tab}]")
                if btn.count() and btn.first.is_visible():
                    btn.first.click()    # a real tap: shifts in the next 500 ms are the tap's, not counted (as on the phone)
                else:
                    pg.evaluate("t => NQF.show(t)", tab)
                quiet(pg, reqs, settle=1.2)
                new = list(reqs.values())[n0:]
                lanes = pg.evaluate("t => { const p = document.querySelector('[data-nqf-panel=\"' + t + '\"]'); return p ? [...p.querySelectorAll('[data-nqx]')].map(s => s.dataset.nqx + (s.classList.contains('nqx-coming') ? '(coming)' : '')) : []; }", tab)
                sc = pg.evaluate(SCROLL)
                lng = pg.evaluate("window.__bud.long")[l0:]
                top = sorted(([round(r["kb"], 1), r["url"].split(base, 1)[-1].split("?")[0]] for r in new), key=lambda x: -x[0])[:6]
                R["sections"].append({"top": top, "tab": tab, "lanes": lanes, "kb": round(sum(r["kb"] for r in new), 1), "req": len(new),
                                      "long": [x for x in lng if x[1] > BUDGET["long_ms"]], "long_max": max([x[1] for x in lng] or [0]), **sc})
            m = {x["name"]: x["value"] for x in cdp.send("Performance.getMetrics")["metrics"]}
            B = pg.evaluate("window.__bud")
            R["gl"] = B["gl"]
            R["gl_by"] = B.get("glBy", [])
            R["loaf"] = B.get("loaf", [])
            if os.environ.get("BUDGET_EVAL"):
                print("EVAL", pg.evaluate(os.environ["BUDGET_EVAL"]), flush=True)
            R["renderer"] = pg.evaluate("""(() => { try { const c = document.createElement('canvas'), g = c.getContext('webgl'); const x = g && g.getExtension('WEBGL_debug_renderer_info');
              const r = x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''; const k = g && g.getExtension('WEBGL_lose_context'); if (k) k.loseContext(); return r; } catch (e) { return ''; } })()""")
            R["heap_mb"] = round(m.get("JSHeapUsedSize", 0) / 1048576, 1)
            R["cls_all"] = round(B["cls"], 3)
            R["all_by_lane"] = by_lane(list(reqs.values()))
            R["shifts"] = sorted(B.get("shifts", []), key=lambda x: -x[1])[:12]
            grp: dict = {}
            for r in first:
                u = r["url"].split(base, 1)[-1].split("?")[0]
                k = "/".join(u.split("/")[:2]) + "/" + ("x-*" if "/x-" in u else "*." + u.rsplit(".", 1)[-1] if "." in u.rsplit("/", 1)[-1] else "")
                g = grp.setdefault(k, [0, 0.0])
                g[0] += 1
                g[1] += r["kb"]
            R["first_groups"] = sorted(([v[0], round(v[1], 1), k] for k, v in grp.items()), key=lambda x: -x[0])[:14]
            def dups(rs):   # the same path (query ignored) fetched more than once: a shared read that isn't shared
                c: dict = {}
                by: dict = {}
                for r in rs:
                    k = r["url"].split(base, 1)[-1].split("?")[0] if r["url"].startswith(base) else re.sub(r"\?.*", "", r["url"])[:70]
                    c[k] = c.get(k, 0) + 1
                    b = by.setdefault(k, {})
                    w = (r.get("by") or "?").split("/")[-1]
                    b[w] = b.get(w, 0) + 1
                return sorted(([n, k + " <- " + ", ".join(f"{w} {m}" for w, m in sorted(by[k].items(), key=lambda x: -x[1]))] for k, n in c.items() if n > 1), key=lambda x: -x[0])
            R["dup_first"] = dups(first)
            R["dup_all"] = dups(allr + [r for r in reqs.values() if r not in allr])
            if os.environ.get("BUDGET_DEBUG_URL"):
                print("DBG NQ_FEED", pg.evaluate("window.NQ_FEED && NQ_FEED.info ? NQ_FEED.info() : null"),
                      pg.evaluate("(async () => { try { const r = await fetch('https://ntfy.sh/olympus-nq-status-dec434bd8a54f135/json?poll=1&since=70m', {cache: 'no-store'}); const t = await r.text(); return [r.status, t.length, t.slice(0, 120)]; } catch (e) { return String(e); } })()"))
                for rid, r in reqs.items():
                    if os.environ["BUDGET_DEBUG_URL"] in r["url"]:
                        print("DBG", rid, round(r["t"] - t_load, 1), r.get("m"), r.get("rt"), r.get("redir"), r["url"][-45:], r.get("by"))
            R["top_first"] = sorted(([round(r["kb"], 1), r["url"].split(base, 1)[-1].split("?")[0]] for r in first), key=lambda x: -x[0])[:15]
            b.close()
    finally:
        srv.shutdown()
    return R


def run_live(url: str, throttle: bool, net: str) -> dict:
    """the published page as is: real Pages gzip + cache headers, real data, real outside hosts (cold cache)"""
    srv = type("S", (), {"shutdown": lambda self: None})()
    base = re.match(r"^https?://[^/]+", url).group(0)
    return _browse(base, url, None, srv, throttle, net)


def quiet(pg, reqs: dict, settle: float = 2.5, cap: float = 25.0) -> None:
    """wait until no new request for `settle` s (cap `cap` s)"""
    t0, n, tn = time.time(), len(reqs), time.time()
    while time.time() - t0 < cap:
        pg.wait_for_timeout(250)
        if len(reqs) != n:
            n, tn = len(reqs), time.time()
        elif time.time() - tn >= settle:
            return


def by_lane(rs: list) -> dict:
    out: dict = {}
    for r in rs:
        ln = lane_of(r["url"])
        if ln:
            o = out.setdefault(ln, [0.0, 0])
            o[0] += r["kb"]
            o[1] += 1
    return {k: [round(v[0], 1), v[1]] for k, v in out.items()}


def sw_compile(R: dict, x) -> bool:
    """an x-gl idle warm-up slice on a software renderer (SwiftShader/llvmpipe have no KHR_parallel_shader_compile, so one program
    compiles synchronously there; on a phone GPU it compiles off-thread). Reported on its own line, not hidden."""
    return bool(re.search(r"swiftshader|llvmpipe", R.get("renderer", ""), re.I)) and x[3].startswith("/nq/x-gl.js IdleRequestCallback")


def js_long(R: dict) -> int:
    """Long Animation Frames whose longest script ran > 120 ms (our JS); frames with no script on top are native raster/compositing"""
    n = 0
    for x in R.get("loaf", []):
        if sw_compile(R, x):
            continue
        m = re.search(r"(\d+)ms$", x[3])
        if m and not x[3].startswith("style/layout/paint") and int(m.group(1)) > BUDGET["long_ms"]:
            n += 1
    return n


def mark(ok: bool) -> str:
    return "ok " if ok else "OVER"


def report(R: dict, files: dict, heads: dict | None) -> list[str]:
    miss: list[str] = []
    F = R["first"]
    print(f"\n=== DASH v6 budget: v5.html{R.get('query', '')}, iPhone 390 DPR 3, CPU 4x, 4G ===")
    if heads:
        print("heads: " + ", ".join(f"{k}@{v[0]}({v[1]} files)" for k, v in sorted(heads.items())))
    rows = [("first screen KB", F["kb"], f"<= {BUDGET['first_kb']}", F["kb"] <= BUDGET["first_kb"]),
            ("first screen requests", F["req"], f"<= {BUDGET['first_req']}", F["req"] <= BUDGET["first_req"]),
            ("after load, idle KB / req (info)", f"{R['idle']['kb']} / {R['idle']['req']}", "info", True),
            ("LCP ms", F["lcp"], f"< {BUDGET['lcp_ms']}", 0 < F["lcp"] < BUDGET["lcp_ms"]),
            ("CLS (first screen / whole run)", f"{F['cls']} / {R['cls_all']}", f"< {BUDGET['cls']}", R["cls_all"] < BUDGET["cls"]),
            ("long tasks > 120 ms on load", len(F["long"]), "0", not F["long"]),
            ("our-JS frames > 120 ms (LoAF script time)", js_long(R), "0", js_long(R) == 0),
            ("x-gl shader compile slices, software GL only (info)", sum(1 for x in R.get("loaf", []) if x[1] > 120 and sw_compile(R, x)), "info", True),
            ("native-only slow frames > 120 ms (info)", sum(1 for x in R.get("loaf", []) if x[1] > 120 and not sw_compile(R, x)) - js_long(R), "info", True),
            ("WebGL contexts (whole run)", R["gl"], f"<= {BUDGET['gl']}", R["gl"] <= BUDGET["gl"]),
            ("JS heap MB (end)", R["heap_mb"], "info", True),
            ("console / page errors", len(R["errors"]), "0", not R["errors"]),
            ("first-screen duplicate fetches", sum(n - 1 for n, _ in R.get("dup_first", [])), "0", not R.get("dup_first")),
            ("404 on files made at landing (info)", len(R.get("landing", [])), "info", True)]
    print(f"{'what':34} {'value':>14}  {'budget':>8}")
    for name, v, bud, ok in rows:
        print(f"{name:34} {str(v):>14}  {bud:>8}  {mark(ok)}")
        if not ok:
            miss.append(f"{name}: {v} (budget {bud})")
    print("\n(fps: this container rasterises on the CPU at DPR 3, so fps is a relative number; the slow-frame list below names the scripts)")
    print(f"{'section':10} {'lanes':28} {'open KB':>8} {'req':>4} {'long>120':>8} {'max ms':>6} {'fps':>6} {'p95ms':>6}")
    for s in R["sections"]:
        okf = s["fps"] is None or s["fps"] >= BUDGET["fps"]
        okl = not s["long"]
        print(f"{s['tab']:10} {','.join(s['lanes'])[:28]:28} {s['kb']:>8} {s['req']:>4} {len(s['long']):>8} {s['long_max']:>6} "
              f"{str(s['fps']):>6} {str(s['p95']):>6}  {mark(okf and okl)}")
        if not okf:
            miss.append(f"{s['tab']}: scroll {s['fps']} fps (p95 frame {s['p95']} ms)")
        if not okl:
            miss.append(f"{s['tab']}: long tasks {[x[1] for x in s['long']]} ms on open/scroll")
    print(f"\n{'lane':10} {'js KB':>7} {'css KB':>7} {'budget':>7} {'1st-screen KB/req':>18} {'whole-run KB/req':>17}")
    for ln in sorted(set(files) | set(R["all_by_lane"])):
        fs = files.get(ln, {})
        js = round(sum(v for k, v in fs.items() if k.endswith(".js")) / 1024, 1)
        css = round(sum(v for k, v in fs.items() if k.endswith(".css")) / 1024, 1)
        lim = BUDGET["lane3d_kb"] if ln in LANES_3D else BUDGET["lane_kb"]
        f1, fa = F["by_lane"].get(ln, [0, 0]), R["all_by_lane"].get(ln, [0, 0])
        print(f"{ln:10} {js:>7} {css:>7} {lim:>7} {str(f1[0]) + ' / ' + str(f1[1]):>18} {str(fa[0]) + ' / ' + str(fa[1]):>17}  {mark(js <= lim)}")
        if js > lim:
            miss.append(f"lane {ln}: js {js} KB (budget {lim})")
    print("\nfirst screen, biggest files (KB on the wire):")
    for kb, u in R.get("top_first", []):
        print(f"  {kb:>7}  {u}")
    print("after load (idle): " + ", ".join(f"{u.split('/')[-1]} {kb}" for kb, u in R["idle"]["top"]))
    if R.get("dup_first"):
        print("SAME FILE TWICE on the first screen (count, path): " + ", ".join(f"{n}x {k}" for n, k in R["dup_first"]))
    if R.get("dup_all"):
        print("same file fetched more than once (whole run): " + ", ".join(f"{n}x {k}" for n, k in R["dup_all"][:12]))
    print("first screen requests by folder (count, KB):")
    print("  " + ", ".join(f"{k} {n}/{kb}" for n, kb, k in R.get("first_groups", [])))
    for sx in R["sections"]:
        if sx.get("top"):
            print(f"  open {sx['tab']:9} " + ", ".join(f"{u.split('/')[-1]} {kb}" for kb, u in sx["top"] if kb >= 5))
    jank: dict = {}
    for sec, dur, blk, who in R.get("loaf", []):
        fl = re.search(r" \[fl (\d+)\] \d+ms$", who)
        k = (sec, re.sub(r"( \[fl \d+\])? \d+ms$", "", who))
        j = jank.setdefault(k, [0, 0, 0])
        j[0] += 1
        j[1] = max(j[1], dur)
        j[2] = max(j[2], int(fl.group(1)) if fl else 0)
    if jank:
        print("slow frames > 50 ms (Long Animation Frames: section, top script, count, worst ms, worst forced style+layout ms):")
        for (sec, who), (n, mx, fl) in sorted(jank.items(), key=lambda x: -x[1][1])[:16]:
            print(f"  {sec:9} {who[:70]:70} x{n:<3} {mx:4}  fl {fl}")
    for g in R.get("gl_by", []):
        print(f"WebGL context: section {g[0]}  from {g[1]}")
    if R.get("lcp_els"):
        print("LCP candidates (ms, size px2, element): " + " | ".join(f"{t} {sz} {el} {u}".strip() for t, sz, el, u in R["lcp_els"]))
    if R.get("shifts"):
        print("biggest layout shifts (section, value, what moved):")
        for x in R["shifts"]:
            print(f"  {x[0]:9} {x[1]:>6}  {x[2][:90]}")
    if F["long"]:
        print("long tasks on load (start ms, ms):", [(x[0], x[1]) for x in F["long"]][:12])
    for e in R["errors"][:15]:
        print("  error:", e)
    print(f"\n{len(miss)} budget misses" + ("".join("\n  - " + m for m in miss) if miss else ""))
    return miss


def main() -> int:
    a = sys.argv[1:]
    tmp = tempfile.mkdtemp(prefix="v6bud-") if "--heads" in a else ""
    try:
        if "--v7" in a:   # BUDGET v7 (dash7 brief): 700 KB / 45 requests, 3D lanes 140 KB
            BUDGET.update(first_kb=700, first_req=45, lane3d_kb=140)
        if "--v8" in a:   # BUDGET v8 (lead 2026-12-03 20:44Z): 750 KB / 48 requests, LCP < 2.0 s, CLS < 0.05, 1 WebGL, no long task > 120 ms
            BUDGET.update(first_kb=750, first_req=48, lane3d_kb=140)
        if "--base" in a:
            bdir = tempfile.mkdtemp(prefix="v6base-")
            ROOTWEB[0] = base_tree(a[a.index("--base") + 1], bdir)
            BASE_FILES.update(git("ls-tree", "-r", "--name-only", a[a.index("--base") + 1], "--", NQREL).splitlines())
            print("base:", a[a.index("--base") + 1], git("rev-parse", "--short", a[a.index("--base") + 1]).strip())
        heads = overlay_heads(tmp) if tmp else None
        try:
            q = a[a.index("--q") + 1] if "--q" in a else ""   # x-gl picks its own mode, as on the phone (--q "?glmode=blit" forces copies)
            live = a[a.index("--url") + 1] if "--url" in a else ""
            R = run(tmp, "--no-throttle" not in a, "none" if "--net" in a and a[a.index("--net") + 1] == "none" else "4g", q, live)
            if live:
                R["query"] = " LIVE " + live
            R.setdefault("query", q)
        except ImportError as e:
            print(f"SKIP: playwright missing ({e})")
            return 0
        miss = report(R, {} if R.get("query", "").startswith(" LIVE") else lane_files(tmp), heads)
        if "--json" in a:
            with open(a[a.index("--json") + 1], "w", encoding="utf-8") as f:
                json.dump({"result": R, "misses": miss, "heads": heads, "at": time.strftime("%Y-%m-%d %H:%M:%S")}, f, indent=1)
        ok_run = R["first"]["req"] > 0 and bool(R["sections"])
        print(("[ok] " if ok_run else "[FAIL] ") + "budget harness ran: v5.html loaded, every section opened and scrolled")
        return 1 if (not ok_run or ("--strict" in a and miss)) else 0
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
        if ROOTWEB[0] != WEB:
            shutil.rmtree(ROOTWEB[0].rsplit(os.sep + "tools" + os.sep, 1)[0], ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
