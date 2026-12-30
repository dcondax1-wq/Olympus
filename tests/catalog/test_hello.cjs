#!/usr/bin/env node
// The first sentence of the morning on the JARVIS page (jarvis-hello.js): it stands over the reactor, is said once, and nothing is there in the afternoon.
//   flock /tmp/olympus_browser.lock node tests/catalog/test_hello.cjs        SHOTS=<folder> also takes pictures
'use strict';
const { start, test, done } = require('./screen_kit.cjs');
(async () => {
  const s = await start(), W = (code) => s.py(code), line = (p) => p.evaluate(() => document.getElementById('jline').textContent), spy = (p) => p.evaluate(() => { window.__said = []; window.JPAGE.say = (t) => { window.__said.push(t); return true; }; }), said = (p) => p.evaluate(() => window.__said);
  const clock = (h) => W(`__import__("core.hello").hello.__dict__.update(hour=lambda: ${h}) and None`), tap = (p) => p.evaluate(() => { const e = document.querySelector('#jline'); for (const t of ['pointerdown', 'pointerup']) e.dispatchEvent(new PointerEvent(t, { bubbles: true })); }), size = (p) => p.evaluate(() => { const r = document.getElementById('jline').getBoundingClientRect(); return { l: r.left, r: r.right, w: innerWidth, wide: document.documentElement.scrollWidth, f: parseFloat(getComputedStyle(document.getElementById('jline')).fontSize) }; });
  await W('store.put("task", {"title": "Order the tiles for the garden path", "status": "open", "due": "2026-01-05T09:00:00"}) and None');
  for (const [name, o] of [['a phone', {}], ['a computer', { desk: true }]]) await test('hello', name, async () => {
    await clock(8); const p = await s.open(o); await spy(p); if (!await p.till(() => !!window.JHELLO)) return 'no sentence'; const t = await line(p), z = await size(p); await p.shot('hello-' + name.slice(2)); if (!/\bis at \d|thing is late/.test(t)) return 'line: ' + t;
    if (z.l < -1 || z.r > z.w + 1 || z.wide > z.w + 1 || z.f < 15) return 'does not fit ' + JSON.stringify(z); if ((await said(p)).length) return 'spoke before he touched the page'; await tap(p); await p.waitForTimeout(1200); let v = await said(p); if (v.length !== 1 || v[0] !== t.replace(/\u00a0/g, ' ')) return 'said ' + JSON.stringify(v);
    await p.reload(); await p.waitForFunction(() => window.JHELLO && window.JPAGE); await spy(p); await tap(p); await p.waitForTimeout(1200); v = await said(p); if (v.length) return 'said again after a reload'; await p.context().close(); return true;
  });
  await test('hello', 'edge: he starts something himself', async () => { await clock(8); const p = await s.open({}); await spy(p); await p.till(() => !!window.JHELLO); await p.click('#q'); await p.waitForTimeout(1200); await tap(p); await p.waitForTimeout(1200); const v = await said(p); await p.context().close(); return v.length ? 'talked into his work: ' + v : true; });
  await test('hello', 'edge: the afternoon', async () => { await clock(15); const p = await s.open({}); await spy(p); await p.waitForTimeout(2500); await tap(p); await p.waitForTimeout(1000); const v = await said(p), h = await p.evaluate(() => window.JHELLO || null), t = await line(p); await p.context().close(); return !v.length && !h && !/thing is late/.test(t) ? true : JSON.stringify([v, h, t]); });
  await done(s);
})();
