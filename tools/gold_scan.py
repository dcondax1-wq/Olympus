"""Gold detector (owner 2026-12-19: "make sure that nothing is that gold stuff we used to have ... I want all of that eliminated").

Opens each page at 402x874 in dark AND light (localStorage 'ren.theme') and reads the computed color, background, border, outline,
box-shadow, text-shadow, SVG fill / stroke and every gradient stop of every visible element. A colour is GOLD when its hue is
36-58 deg, saturation >= 30 % and lightness 32-82 % (calibrated on the old AGORA / OLYMPUS NIGHT pages: #c9a227, #d4af37, #e9c98b,
#b8860b, #f5d27a ... all land here; the hub oranges #FFB46A (30 deg) and lime #C6FF5A (82 deg) do not).
Allowed: a small amber STATUS mark (an element <= 48x48 px, or text <= 16 px tall, whose own class/role says warn / amber / caution
/ pending / hold / wait / late / stale), anything inside [data-gold-ok], canvas / video / img pixels (not computed styles).

    python tools/gold_scan.py                      every reachable page (tools/gold_reach.py), dark + light, prints offenders
    python tools/gold_scan.py nq/live.html ...     just these pages
    python tools/gold_scan.py --json out.json      also write the full result
The guard is tests/test_no_gold.py. A page that sends a person elsewhere (location.replace for a human visitor) is judged at its target.
"""
from __future__ import annotations

import asyncio
import functools
import http.server
import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "web_public")
sys.path.insert(0, HERE)

# every page with its known legacy / test-only pages left out (they redirect now: see tools/gold_reach.py)
JS = r"""
() => {
  const out = [];
  const OKCLS = /(warn|amber|caution|pending|hold|wait|late|stale|alert|yellow|attention)/i;
  function hsl(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2;
    let h = 0, s = 0;
    if (mx !== mn) {
      const d = mx - mn; s = l > .5 ? d / (2 - mx - mn) : d / (mx + mn);
      if (mx === r) h = (g - b) / d + (g < b ? 6 : 0); else if (mx === g) h = (b - r) / d + 2; else h = (r - g) / d + 4;
      h *= 60;
    }
    return [h, s * 100, l * 100];
  }
  function golds(str) {
    const hits = [];
    if (!str || str === 'none') return hits;
    const re = /rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)|color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)(?: \/ ([\d.]+))?\)/g;
    let m;
    while ((m = re.exec(str))) {
      let r, g, b, a;
      if (m[1] !== undefined) { r = +m[1]; g = +m[2]; b = +m[3]; a = m[4] === undefined ? 1 : (m[4].endsWith('%') ? parseFloat(m[4]) / 100 : +m[4]); }
      else { r = m[5] * 255; g = m[6] * 255; b = m[7] * 255; a = m[8] === undefined ? 1 : +m[8]; }
      if (a < 0.18) continue;
      const [h, s, l] = hsl(r, g, b);
      if (h >= 36 && h <= 58 && s >= 30 && l >= 32 && l <= 82)
        hits.push('#' + [r, g, b].map(v => Math.round(v).toString(16).padStart(2, '0')).join(''));
    }
    return hits;
  }
  function desc(el) {
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id;
    const c = (el.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (c.length) s += '.' + c.join('.');
    const p = el.parentElement;
    if (p && p !== document.body) {
      let ps = p.tagName.toLowerCase(); if (p.id) ps += '#' + p.id;
      const pc = (p.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean)[0]; if (pc) ps += '.' + pc;
      s = ps + ' > ' + s;
    }
    return s;
  }
  function ownText(el) {
    for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim()) return true;
    return false;
  }
  const vw = innerWidth, vh = document.documentElement.scrollHeight;
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('[data-gold-ok],script,style,noscript,template,head')) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || r.right < 0 || r.left > vw || r.bottom < -50 || r.top > vh + 50) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity < 0.08) continue;
    let hidden = false;
    for (let p = el; p && p !== document.body; p = p.parentElement) {
      const ps = p === el ? cs : getComputedStyle(p);
      if (+ps.opacity < 0.08 || ps.visibility === 'hidden') { hidden = true; break; }
    }
    if (hidden) continue;
    const props = [];
    if (ownText(el)) props.push(['color', cs.color], ['text-shadow', cs.textShadow], ['-webkit-text-fill-color', cs.webkitTextFillColor]);
    props.push(['background-color', cs.backgroundColor], ['background-image', cs.backgroundImage], ['box-shadow', cs.boxShadow]);
    for (const side of ['Top', 'Right', 'Bottom', 'Left'])
      if (parseFloat(cs['border' + side + 'Width']) > 0 && cs['border' + side + 'Style'] !== 'none') props.push(['border-' + side.toLowerCase(), cs['border' + side + 'Color']]);
    if (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) props.push(['outline', cs.outlineColor]);
    if (el instanceof SVGElement && !(el instanceof SVGSVGElement)) {
      if (cs.fill !== 'none') props.push(['fill', cs.fill]);
      if (cs.stroke !== 'none' && parseFloat(cs.strokeWidth) > 0) props.push(['stroke', cs.stroke]);
    }
    // ::before / ::after carry many of the old gold rules and glows
    for (const pe of ['::before', '::after']) {
      const ps = getComputedStyle(el, pe);
      if (!ps.content || ps.content === 'none' || ps.display === 'none') continue;
      props.push([pe + ' color', ps.content !== '""' ? ps.color : ''], [pe + ' background', ps.backgroundColor + ' ' + ps.backgroundImage],
                 [pe + ' box-shadow', ps.boxShadow]);
      if (parseFloat(ps.borderTopWidth) > 0) props.push([pe + ' border', ps.borderTopColor]);
    }
    for (const [prop, val] of props) {
      const g = golds(val);
      if (!g.length) continue;
      const smallMark = (r.width <= 48 && r.height <= 48) || (ownText(el) && parseFloat(cs.fontSize) <= 16 && r.height <= 30);
      let okName = false;
      for (let p = el, i = 0; p && i < 3; p = p.parentElement, i++)
        if (OKCLS.test((p.getAttribute('class') || '') + ' ' + (p.getAttribute('data-state') || '') + ' ' + (p.getAttribute('role') || ''))) { okName = true; break; }
      if (smallMark && okName) continue;
      out.push({el: desc(el), prop, color: g[0]});
    }
  }
  return out;
}
"""

_SERVER = None


def serve() -> str:
    """One quiet static server over tools/web_public on a free port (kept for the process)."""
    global _SERVER
    if _SERVER is None:
        class Q(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        h = functools.partial(Q, directory=ROOT)
        _SERVER = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
        _SERVER.handle_error = lambda *a: None          # a page that closes mid-request is not news
        threading.Thread(target=_SERVER.serve_forever, daemon=True).start()
    return "http://127.0.0.1:%d/" % _SERVER.server_address[1]


def _chrome():
    import glob
    c = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))
    return c[-1] if c else None


async def _scan_one(ctx_by_theme, base, page_path, settle_ms, results):
    res = {}
    for theme, ctx in ctx_by_theme.items():
        pg = await ctx.new_page()
        hits, final = [], page_path
        try:
            try:
                await pg.goto(base + page_path, wait_until="load", timeout=20000)
            except Exception:
                pass
            await pg.wait_for_timeout(settle_ms)
            final = pg.url.replace(base, "").split("?")[0].split("#")[0] or page_path
            for _ in range(2):
                try:
                    hits = await pg.evaluate(JS)
                    break
                except Exception:          # the page navigated (a redirect) while we read it
                    await pg.wait_for_timeout(800)
                    final = pg.url.replace(base, "").split("?")[0].split("#")[0] or page_path
        finally:
            await pg.close()
        res[theme] = {"final": final, "hits": hits}
    results[page_path] = res


async def _scan(pages, themes=("dark", "light"), conc=4, settle_ms=1500):
    from playwright.async_api import async_playwright
    base = serve()
    results = {}
    async with async_playwright() as pw:
        kw = {"args": ["--no-sandbox", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]}
        exe = _chrome()
        if exe:
            kw["executable_path"] = exe
        br = await pw.chromium.launch(**kw)
        ctxs = {}
        for t in themes:
            ctx = await br.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=1, reduced_motion="reduce")
            await ctx.add_init_script("try { localStorage.setItem('oly.motion', 'still'); } catch (e) { /* no storage */ }")          # the pages follow his word about motion, not the browser's (renaissance/motion.js)
            # a human visitor: old pages redirect for people (they skip it for navigator.webdriver); the theme choice is set
            await ctx.add_init_script("try{Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false});"
                                      "localStorage.setItem('ren.theme',%s);localStorage.setItem('oly.intro.seen','1')}catch(e){}" % json.dumps(t))

            async def route(r):
                u = r.request.url
                if u.startswith(base):
                    await r.continue_()
                elif "fonts.g" in u:
                    await r.abort()
                else:
                    await r.fulfill(status=200, body="{}", content_type="application/json")
            await ctx.route("**/*", route)
            ctxs[t] = ctx
        sem = asyncio.Semaphore(conc)

        async def one(p):
            async with sem:
                await _scan_one(ctxs, base, p, settle_ms, results)
        await asyncio.gather(*(one(p) for p in pages))
        await br.close()
    return results


def scan(pages, themes=("dark", "light"), conc=4, settle_ms=1500):
    return asyncio.run(_scan(list(pages), themes, conc, settle_ms))


def reachable():
    import gold_reach
    return sorted(gold_reach.crawl())


def summarize(results, limit=6):
    bad = 0
    lines = []
    for p in sorted(results):
        for theme, r in results[p].items():
            if r["hits"]:
                bad += 1
                where = p if r["final"] == p else "%s -> %s" % (p, r["final"])
                lines.append("GOLD %-5s %s : %d" % (theme, where, len(r["hits"])))
                seen = set()
                for h in r["hits"]:
                    k = (h["el"], h["prop"])
                    if k in seen:
                        continue
                    seen.add(k)
                    lines.append("      %s  %s  %s" % (h["color"], h["prop"], h["el"][:110]))
                    if len(seen) >= limit:
                        break
    return bad, lines


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = None
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        args = [a for a in args if a != out]
    pages = args or reachable()
    res = scan(pages)
    bad, lines = summarize(res)
    print("\n".join(lines))
    print("%d pages scanned (dark + light), %d page-themes with gold" % (len(pages), bad))
    if out:
        json.dump(res, open(out, "w"), indent=1)
    sys.exit(1 if bad else 0)
