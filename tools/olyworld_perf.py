#!/usr/bin/env python3
"""OLYMPUS HQ performance proof (day-olyworld 2026-12-07): world/ on an emulated iPhone 13 (Playwright's descriptor: 390 x 664, DPR 3 ->
OlyPerf caps 2) with the CPU throttled 4x, per tier:
  first_frame_ms   performance.now() when the first city frame is on screen
  fps              frames the page drew per second over the window (OlyWorld.state.frames), and OlyPerf's own measure
  cpu_ms           the page's JS per frame (median / p90: camera, tags, uniforms, the render calls' CPU side)
  heap_mb          JS heap after the window; gpu_mb = the render targets + textures it allocated (estimate from their sizes)
  calls / tris     WebGL draw calls and triangles per frame
  auto             no tier forced: what the governor did (full -> lite when the frames stay under 45 fps for 3 s) and when
  js_kb            the world's own JS (raw / gzip) + three.js (shared with every 3D page, cached)
HONEST NOTE: this container has no GPU. Chromium renders WebGL in software (SwiftShader), so the fps here is a floor set by the CPU
drawing every pixel, not what an iPhone's GPU does. cpu_ms (the JS side) is the part that carries over; the governor check (auto) is
the real proof that a phone too slow for 45 fps gets the lite city by itself.
    python -X utf8 tools/olyworld_perf.py [--secs 10] [--json out.json] [--md out.md]      (takes /tmp/olympus_browser.lock by hand: flock)
"""
from __future__ import annotations

import argparse
import functools
import gzip
import http.server
import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public")
OWN = ["world.js", "city.js", "post.js", "poster.js", "worlddata.js"]


class _H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def js_kb():
    raw = sum(os.path.getsize(os.path.join(WEB, "world", f)) for f in OWN)
    gz = sum(len(gzip.compress(open(os.path.join(WEB, "world", f), "rb").read())) for f in OWN)
    three = os.path.join(WEB, "jarvis", "three.module.min.js")
    return {"world_raw_kb": round(raw / 1024), "world_gzip_kb": round(gz / 1024), "three_raw_kb": round(os.path.getsize(three) / 1024),
            "three_gzip_kb": round(len(gzip.compress(open(three, "rb").read())) / 1024)}


def run(secs=10.0):
    from playwright.sync_api import sync_playwright
    from tests import browser_kit as BK
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_H, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    out = {"device": "iPhone 13 (Playwright descriptor), CPU x4", "gpu": "SwiftShader (software)", "rows": {}, "js": js_kb()}
    with sync_playwright() as pw:
        br = BK.launch(pw, args=["--use-gl=angle", "--use-angle=swiftshader"])
        dev = dict(pw.devices["iPhone 13"])
        dev.pop("default_browser_type", None)
        for name, q in (("full", "?intro=0&demo=1&oly-tier=full"), ("lite", "?intro=0&demo=1&oly-tier=lite"), ("auto", "?intro=0&demo=1")):
            ctx = br.new_context(**dev)
            ctx.add_init_script("Object.defineProperty(Navigator.prototype,'deviceMemory',{get:()=>8,configurable:true});"
                                "Object.defineProperty(Navigator.prototype,'hardwareConcurrency',{get:()=>6,configurable:true});")
            ctx.route("**/ntfy.sh/**", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
            pg = ctx.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            cdp = ctx.new_cdp_session(pg)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            t0 = time.time()
            pg.goto(base + "/world/" + q)
            pg.wait_for_function("document.documentElement.getAttribute('data-wd-frame')==='1'", timeout=240000, polling=500)
            print("  %s: first frame after %.1f s" % (name, time.time() - t0), flush=True)
            pg.wait_for_function("OlyWorld.state.frames >= 3", timeout=240000, polling=500)
            ff = pg.evaluate("OlyWorld.state.firstFrameMs")
            f0, w0 = pg.evaluate("OlyWorld.state.frames"), time.time()
            drop_at = None
            while time.time() - w0 < (max(secs, 60) if name == "auto" else secs):   # auto: long enough for 8 slow frames
                time.sleep(0.5)
                if name == "auto" and drop_at is None and pg.evaluate("OlyWorld.state.tier") == "lite":
                    drop_at = round(time.time() - t0, 1)
            f1, w1 = pg.evaluate("OlyWorld.state.frames"), time.time()
            st = pg.evaluate("OlyWorld.stats()")
            heap = pg.evaluate("performance.memory ? performance.memory.usedJSHeapSize : 0")
            dpr = pg.evaluate("window.OlyPerf ? OlyPerf.dpr() : devicePixelRatio")
            W, H = dev["viewport"]["width"] * dpr, dev["viewport"]["height"] * dpr
            px = W * H
            gpu = (px * 4 * (8 + 4)                         # the 4x MSAA scene target: half-float colour + depth, 4 samples each
                   + px * 8 + px / 16 * 8 * 2 + px / 64 * 8 * 2  # its resolve + the two bloom levels (ping-pong)
                   + px * 4 * 2                             # the canvas itself (front + back)
                   + 512 * 512 * 4 * 1.33 + 2048 * 256 * 4 + 64 * 64 * 4)  # window atlas (mipmapped), skyline, glow
            out["rows"][name] = {"first_frame_ms": ff, "fps": round((f1 - f0) / (w1 - w0), 1), "olyperf_fps": st.get("fps"), "cpu_ms_median": st["cpuMsMedian"],
                                 "cpu_ms_p90": st["cpuMsP90"], "heap_mb": round(heap / 1048576, 1), "gpu_mb_est": round(gpu / 1048576), "calls": st["calls"],
                                 "tris": st["tris"], "buildings": st["buildings"], "bloom": st["bloom"], "tier_end": st["tier"], "dpr": dpr,
                                 "dropped_to_lite_after_s": drop_at, "stall_guard": st.get("selfLite"),
                                 "tier_changes": pg.evaluate("OlyWorld.tierChanges || []"), "errors": errs[:3]}
            print(name, json.dumps(out["rows"][name]), flush=True)
            ctx.close()
    srv.shutdown()
    return out


def md(out):
    L = ["| tier | first frame | fps (SwiftShader) | JS ms/frame (median / p90) | heap | GPU est. | draw calls | towers | bloom | governor |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in out["rows"].items():
        gov = (("dropped to lite after %ss" % r["dropped_to_lite_after_s"]) + (" (the world's stall guard)" if r.get("stall_guard") else " (OlyPerf)")
               if r["dropped_to_lite_after_s"] else ("forced" if k != "auto" else "stayed " + r["tier_end"]))
        L.append(f"| {k} | {r['first_frame_ms']} ms | {r['fps']} | {r['cpu_ms_median']} / {r['cpu_ms_p90']} | {r['heap_mb']} MB | {r['gpu_mb_est']} MB | {r['calls']} | {r['buildings']} | {r['bloom']} | {gov} |")
    j = out["js"]
    L.append(f"\nJS: the world's own {j['world_raw_kb']} KB ({j['world_gzip_kb']} KB gzip) + three.js {j['three_raw_kb']} KB ({j['three_gzip_kb']} KB gzip, shared and cached); "
             "the heroes load lazily (heroes.js ~29 KB).")
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=float, default=10.0)
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    o = run(a.secs)
    if a.json:
        json.dump(o, open(a.json, "w"), indent=1)
    t = md(o)
    print(t)
    if a.md:
        open(a.md, "w").write(t + "\n")
