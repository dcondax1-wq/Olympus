const { chromium, devices } = require('playwright');
const BASE = 'http://127.0.0.1:8765/';
(async () => {
  const b = await chromium.launch();
  for (const path of ['nq/index.html', 'jarvis/index.html']) {
    const ctx = await b.newContext(Object.assign({}, devices['iPhone 14'], { viewport: { width: 390, height: 844 }, serviceWorkers: 'block' }));
    await ctx.route('**/*', r => r.request().url().startsWith(BASE) ? r.continue() : r.abort());
    const page = await ctx.newPage(); const rows = [];
    page.on('requestfinished', async req => { try { const s = await req.sizes(); const t = req.resourceType(); if (t === 'stylesheet' || t === 'script') rows.push([t, s.responseBodySize, req.url().replace(BASE, '').replace(/\?.*/, '')]); } catch (e) {} });
    await page.goto(BASE + path, { waitUntil: 'load' }); await page.waitForTimeout(5000);
    rows.sort((a, b) => b[1] - a[1]);
    console.log('== ' + path); for (const r of rows) console.log(r[0].slice(0, 3), String(Math.round(r[1] / 1024)).padStart(5), r[2]);
    await ctx.close();
  }
  await b.close();
})();
