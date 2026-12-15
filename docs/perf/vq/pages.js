const { chromium, devices } = require('playwright');
const BASE = 'http://127.0.0.1:8765/';
const PAGES = (process.env.PAGES || '').split(',').filter(Boolean);
const dev = Object.assign({}, devices['iPhone 14'], { viewport: { width: 390, height: 844 } });
const INIT = `(() => {
  window.__vq = { lt: [], rafCalls: 0, t0: performance.now() };
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) window.__vq.lt.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ type: 'longtask', buffered: true }); } catch (e) {}
  const r0 = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = function (f) { window.__vq.rafCalls++; return r0(f); };
  const g0 = HTMLCanvasElement.prototype.getContext; window.__vq.ctx = {};
  HTMLCanvasElement.prototype.getContext = function (k) { const c = g0.apply(this, arguments); if (c) window.__vq.ctx[k] = (window.__vq.ctx[k] || 0) + (this.__vqk ? 0 : 1); this.__vqk = 1; return c; };
})();`;
async function measure(page, cdp, label, ms) {
  const m0 = await cdp.send('Performance.getMetrics');
  const r = await page.evaluate(async (ms) => {
    const q = window.__vq; const own0 = q.rafCalls; let n = 0, worst = 0, last = 0, slow = 0; const t0 = performance.now();
    const r0 = Object.getPrototypeOf(window).requestAnimationFrame ? window.requestAnimationFrame : null;
    await new Promise(res => { function f(t) { n++; if (last) { const d = t - last; if (d > worst) worst = d; if (d > 25) slow++; } last = t; if (t - t0 < ms) requestAnimationFrame(f); else res(); } requestAnimationFrame(f); });
    const secs = (performance.now() - t0) / 1000;
    return { fps: +(n / secs).toFixed(1), worstFrameMs: Math.round(worst), framesOver25ms: slow, pageRafCallsPerSec: +(((q.rafCalls - own0) - n) / secs).toFixed(1) };
  }, ms);
  const m1 = await cdp.send('Performance.getMetrics');
  const g = (m, k) => (m.metrics.find(x => x.name === k) || {}).value || 0;
  const secs = ms / 1000;
  for (const k of ['TaskDuration', 'ScriptDuration', 'LayoutDuration', 'RecalcStyleDuration']) r[k + '_ms_per_s'] = Math.round((g(m1, k) - g(m0, k)) * 1000 / secs);
  r.layouts_per_s = +((g(m1, 'LayoutCount') - g(m0, 'LayoutCount')) / secs).toFixed(1);
  r.styleRecalcs_per_s = +((g(m1, 'RecalcStyleCount') - g(m0, 'RecalcStyleCount')) / secs).toFixed(1);
  return r;
}
(async () => {
  const b = await chromium.launch();
  for (const path of PAGES) {
    const ctx = await b.newContext(Object.assign({}, dev, { serviceWorkers: 'block' }));
    const reqs = []; let blocked = 0;
    await ctx.route('**/*', (route) => { const u = route.request().url(); if (u.startsWith(BASE)) return route.continue(); blocked++; return route.abort(); });
    await ctx.addInitScript(INIT);
    const page = await ctx.newPage();
    const errors = []; page.on('pageerror', e => errors.push(String(e).slice(0, 120)));
    page.on('requestfinished', async (req) => { try { const s = await req.sizes(); reqs.push([req.resourceType(), s.responseBodySize, req.url()]); } catch (e) {} });
    const cdp = await ctx.newCDPSession(page); await cdp.send('Performance.enable');
    const t0 = Date.now(); let navErr = '';
    try { await page.goto(BASE + path, { waitUntil: 'load', timeout: 45000 }); } catch (e) { navErr = String(e).slice(0, 100); }
    const loadMs = Date.now() - t0;
    await page.waitForTimeout(6000);
    const idle = await measure(page, cdp, 'idle', 5000);
    // scroll: 6 px per frame down then up, 4 s
    const scroll = await (async () => {
      const m0 = await cdp.send('Performance.getMetrics');
      const r = await page.evaluate(async () => { let n = 0, worst = 0, last = 0, slow = 0, dir = 1; const t0 = performance.now(); const se = document.scrollingElement || document.documentElement; const max = Math.max(0, se.scrollHeight - innerHeight);
        await new Promise(res => { function f(t) { n++; if (last) { const d = t - last; if (d > worst) worst = d; if (d > 25) slow++; } last = t; let y = se.scrollTop + 12 * dir; if (y >= max) dir = -1; if (y <= 0) dir = 1; window.scrollTo(0, y); if (t - t0 < 4000) requestAnimationFrame(f); else res(); } requestAnimationFrame(f); });
        return { scrollFps: +(n / ((performance.now() - t0) / 1000)).toFixed(1), scrollWorstFrameMs: Math.round(worst), scrollFramesOver25ms: slow, scrollableHeightPx: max }; });
      const m1 = await cdp.send('Performance.getMetrics'); const g = (m, k) => (m.metrics.find(x => x.name === k) || {}).value || 0;
      r.scroll_TaskDuration_ms_per_s = Math.round((g(m1, 'TaskDuration') - g(m0, 'TaskDuration')) * 1000 / 4); return r; })();
    const info = await page.evaluate(() => {
      const all = document.getElementsByTagName('*'); let bdf = 0, filt = 0, shadow = 0, w3d = 0;
      for (const el of all) { const cs = getComputedStyle(el); if ((cs.backdropFilter && cs.backdropFilter !== 'none') || (cs.webkitBackdropFilter && cs.webkitBackdropFilter !== 'none')) bdf++; if (cs.filter && cs.filter !== 'none') filt++; if (cs.boxShadow && cs.boxShadow !== 'none') shadow++; if (cs.willChange && cs.willChange !== 'auto') w3d++; }
      const anims = document.getAnimations ? document.getAnimations() : []; const running = anims.filter(a => a.playState === 'running');
      const inf = running.filter(a => { try { return a.effect.getTiming().iterations === Infinity; } catch (e) { return false; } }).length;
      const mem = performance.memory || {};
      const q = window.__vq;
      return { finalUrl: location.pathname + location.search, domNodes: all.length, stylesheets: document.styleSheets.length, scriptTags: document.scripts.length,
        canvases: document.getElementsByTagName('canvas').length, ctxCreated: q.ctx, svgs: document.getElementsByTagName('svg').length, imgs: document.images.length, videos: document.getElementsByTagName('video').length,
        runningAnimations: running.length, infiniteAnimations: inf, elemsBackdropFilter: bdf, elemsFilter: filt, elemsBoxShadow: shadow, elemsWillChange: w3d,
        heapMB: mem.usedJSHeapSize ? +(mem.usedJSHeapSize / 1048576).toFixed(1) : null,
        longTasks: q.lt.length, longTaskMsTotal: q.lt.reduce((a, x) => a + x[1], 0), longestTaskMs: q.lt.reduce((a, x) => Math.max(a, x[1]), 0),
        olyPerf: window.OlyPerf ? window.OlyPerf.stats() : null, olympusFx: (window.OLYMPUS && OLYMPUS.fx) ? (function(){try{return OLYMPUS.fx();}catch(e){return 'err';}})() : null,
        fonts: Array.from(document.fonts || []).filter(f => f.status === 'loaded').map(f => f.family).filter((v, i, a) => a.indexOf(v) === i).slice(0, 12) };
    });
    const byType = {}; let bytes = 0;
    for (const [t, s] of reqs) { byType[t] = byType[t] || [0, 0]; byType[t][0]++; byType[t][1] += s; bytes += s; }
    for (const k in byType) byType[k] = byType[k][0] + ' req / ' + Math.round(byType[k][1] / 1024) + ' KB';
    console.log(JSON.stringify({ path, loadMs, navErr, totalReq: reqs.length, totalKB: Math.round(bytes / 1024), externalBlocked: blocked, byType, idle, scroll, info, errors: errors.slice(0, 4) }));
    await ctx.close();
  }
  await b.close();
})();
