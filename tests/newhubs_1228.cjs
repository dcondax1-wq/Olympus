// The new hubs of 12-28 in a real browser, for tests/test_newhubs_1228.py:  node tests/newhubs_1228.cjs btcclock,metals
// Phone, reduced motion. Prints one [PASS]/[FAIL] line per check, 7 per hub.
const { chromium } = require('./_still.cjs'), http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, '..', 'tools', 'web_public');
const T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', jpg: 'image/jpeg', webp: 'image/webp', png: 'image/png', svg: 'image/svg+xml' };
const srv = http.createServer((q, s) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); s.end(e ? '' : b); }); });
const check = (n, ok, why) => console.log(`[${ok ? 'PASS' : 'FAIL'}] ${n}${ok ? '' : ' :: ' + String(typeof why === 'string' ? why : JSON.stringify(why)).replace(/\s+/g, ' ').slice(0, 300)}`);
async function page(b, base, h) {
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce', colorScheme: 'dark' }), g = await c.newPage(), err = [], txt = (q) => g.innerText(q);
  g.on('pageerror', (e) => err.push(String(e))); g.on('console', (m) => { if (m.type() === 'error') err.push(m.text()); });
  await g.goto(base + h + '.html?tier=full'); await g.waitForFunction('window.HUB && HUB.ready', null, { timeout: 60000 }); await g.waitForTimeout(3500);
  check(h + ': opens clean and draws', !err.length && await g.evaluate('HUB.probe().lit') > 25, err);
  const words = await txt('.hub-card'); check(h + ': number and sentence are there', !['', '—'].includes(await txt('[data-k=big]')) && (await txt('.hub-one')).length > 60 && !/undefined|NaN/.test(words), words);
  const over = await g.evaluate(() => { const r = [...document.querySelectorAll('.hub-tag.is-on:not(.is-under) span')].map((e) => e.getBoundingClientRect()); let n = 0; r.forEach((a, i) => r.slice(i + 1).forEach((q) => { if (a.left < q.right - 1 && q.left < a.right - 1 && a.top < q.bottom - 1 && q.top < a.bottom - 1) n++; })); return n; });
  check(h + ': labels do not overlap', over === 0, over);
  // every tap opens a card with real lines, and different places open different things
  const top = await g.evaluate("document.querySelector('.hub-card').getBoundingClientRect().top"), pts = (await g.evaluate('HUB.pickables()')).filter((q) => q[1] > 70 && q[1] < top - 60 && q[0] > 10 && q[0] < 380), names = new Set();
  for (let i = 0; i < pts.length; i += Math.max(1, Math.floor(pts.length / 9))) { await g.touchscreen.tap(pts[i][0], pts[i][1]); await g.waitForTimeout(120);
    if (await g.evaluate("!document.querySelector('.hub-detail').hidden")) { names.add(await txt('.hub-detail h2')); if (await g.locator('.hub-detail dt').count() < 3) names.add('card with under 3 lines'); await g.click('.hub-detail-x'); } }
  check(h + ': taps open several different cards, each with its lines', names.size >= 3 && !names.has('Detail') && !names.has('card with under 3 lines'), [...names]);
  const was = await txt('.hub-scrub output'); await g.evaluate(() => { const i = document.querySelector('.hub-scrub input'); i.value = i.min; i.dispatchEvent(new Event('input', { bubbles: true })); }); await g.waitForTimeout(700);
  check(h + ': the slider moves', await txt('.hub-scrub output') !== was && !err.length, err);
  await g.click('.hub-more'); await g.waitForTimeout(500); const card = await txt('.hub-card');
  check(h + ': More says what it means, what it cannot tell and the source', card.includes('What this means for you') && card.includes('What it cannot tell you') && (await txt('[data-k=means]')).length > 60 && (await txt('[data-k=src]')).length > 40, card);
  const bad = await c.newPage(); await bad.route(`**/nq/hubs/${h}.json*`, (r) => r.abort()); await bad.goto(base + h + '.html'); await bad.waitForTimeout(1500);
  check(h + ': no file = older picture and plain words', (await bad.innerText('#hubFallback')).includes('did not load') && await bad.locator('img.hub-still').count() === 1, await bad.innerText('#hubFallback')); await c.close();
}
srv.listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), q = (process.argv[2] || '').split(',').filter(Boolean), base = `http://127.0.0.1:${srv.address().port}/renaissance/hubs/`;
  await Promise.all([0, 1].map(async () => { while (q.length) { const h = q.shift(); try { await page(b, base, h); } catch (e) { check(h + ': ran to the end', false, String(e.message || e)); } } }));
  await b.close(); srv.close();
});
