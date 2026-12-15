const { chromium, devices } = require('playwright');
const BASE = 'http://127.0.0.1:8765/';
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext(Object.assign({}, devices['iPhone 14'], { viewport: { width: 390, height: 844 }, serviceWorkers: 'block' }));
  const ext = [];
  await ctx.route('**/*', r => { const u = r.request().url(); if (u.startsWith(BASE)) return r.continue(); ext.push(u.replace(/\?.*/, '').slice(0, 80)); return r.abort(); });
  const page = await ctx.newPage(); const rows = {};
  page.on('requestfinished', async req => { try { if (!/fetch|xhr/.test(req.resourceType())) return; const s = await req.sizes(); const u = req.url().replace(BASE, '').replace(/\?.*/, ''); rows[u] = rows[u] || [0, 0]; rows[u][0]++; rows[u][1] += s.responseBodySize; } catch (e) {} });
  await page.goto(BASE + 'renaissance/home.html', { waitUntil: 'load' }); await page.waitForTimeout(6000);
  const list = Object.entries(rows).sort((a, b) => b[1][1] - a[1][1]);
  console.log('unique fetch urls', list.length, 'total fetches', list.reduce((a, x) => a + x[1][0], 0));
  for (const [u, [n, s]] of list.slice(0, 15)) console.log(n, Math.round(s / 1024) + 'KB', u);
  console.log('external blocked:', [...new Set(ext)].join(' | '));
  await b.close();
})();
