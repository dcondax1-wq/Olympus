/* Wave 12-26, lane d-crypto, browser part: cryptopulse + dollar at 402 x 874 (iPhone 16 Pro).
 *   node tests/test_w26_d_crypto.mjs             checks (about 20 s)
 *   node tests/test_w26_d_crypto.mjs --posters   renders renaissance/hubs/poster-<id>.png at 720 x 794 for tools to turn into jpg */
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
const load = () => { const q = createRequire(import.meta.url); try { return q('playwright'); } catch (e) { return q(path.join(execSync('npm root -g').toString().trim(), 'playwright')); } };
const { chromium } = load();
const WEB = path.resolve(import.meta.dirname, '../tools/web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webmanifest': 'application/json' };
const srv = http.createServer((q, r) => { const p = path.join(WEB, path.normalize(decodeURIComponent(q.url.split('?')[0]))); fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); r.end(b); }); });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
const base = 'http://127.0.0.1:' + srv.address().port + '/renaissance/hubs/', posters = process.argv.includes('--posters'); let bad = 0;
const check = (n, ok, why) => { console.log((ok ? '[PASS] ' : '[FAIL] ') + n + (ok ? '' : '  ' + JSON.stringify(why))); if (!ok) bad++; };
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
await Promise.all([['cryptopulse', 700], ['dollar', 300]].map(async ([h, at]) => {
  if (posters) {
    const c = await b.newContext({ viewport: { width: 360, height: 640 }, deviceScaleFactor: 2 }), p = await c.newPage();
    await p.goto(base + h + '.html?tier=full&poster=1&still=1');
    await p.addStyleTag({ content: '.hub-top,.hub-sheet,.hub-hint,.hub-tags,#jarvisOrb,[class*="orb"]{display:none!important}.hub-stage::after{display:none!important}body>:not(.hub-stage):not(script):not(style){display:none!important}' });
    await p.waitForFunction('window.HUB && HUB.ready'); await p.evaluate("dispatchEvent(new Event('resize'))"); await p.waitForTimeout(900);
    await p.screenshot({ path: path.join(WEB, 'renaissance/hubs/poster-' + h + '.png'), clip: { x: 0, y: 121, width: 360, height: 397 } }); await c.close(); return;
  }
  const c = await b.newContext({ viewport: { width: 402, height: 874 }, hasTouch: true, isMobile: true }), p = await c.newPage(), err = [];
  p.on('pageerror', (e) => err.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') err.push(m.text()); });
  await p.goto(base + h + '.html?still=1'); await p.waitForFunction('window.HUB && HUB.ready', null, { timeout: 40000 });
  const lit = await p.evaluate('HUB.probe()'), sw = await p.evaluate('document.documentElement.scrollWidth'), he = await p.evaluate('HUB.error');
  check(h + ': draws, no errors, no sideways scroll', lit.lit > 8 && !err.length && !he && sw <= 402, { lit, err, he, sw });
  const text = () => p.evaluate("[document.querySelector('[data-k=big]').textContent, document.querySelector('.hub-one').textContent, document.getElementById('hubTags').textContent].join('|')");
  const now = await text(), slide = (v) => p.evaluate((x) => { const e = document.querySelector('.hub-scrub input'); e.value = x; e.dispatchEvent(new Event('input')); }, v);
  await slide(at); const then = await text(); await slide(1e6); const back = await text();
  check(h + ': the slider moves the picture, the number and the sentence, and comes back to today', then !== now && back === now && / 20\d\d /.test(then) && !/NaN|undefined/.test(then), { now, then, back });
  const pk = await p.evaluate("(() => { const q = HUB.pickables()[0]; if (!q) return ''; HUB.tapAt(q[0], q[1]); return document.querySelector('.hub-detail').textContent; })()");
  check(h + ': a tap opens a card with real numbers', /\d/.test(pk) && !/NaN|undefined/.test(pk), pk); await p.click('.hub-detail-x');
  await p.click('.hub-more'); if (h === 'dollar') { await p.click('.xk-seg button:nth-child(2)'); check('dollar: the yen button shows the yen', /Yen weaker/.test(await p.innerText('#dpBig'))); }
  const out = await p.evaluate(() => { const all = [...document.querySelectorAll('.hub-card *')].filter((e) => e.offsetParent || e.getClientRects().length); const text = all.filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()));
    return { small: text.filter((e) => parseFloat(getComputedStyle(e).fontSize) < 13).map((e) => e.className + ':' + e.textContent.slice(0, 20)), taps: all.filter((e) => /^(BUTTON|INPUT|A)$/.test(e.tagName) && e.type !== 'range' && e.getBoundingClientRect().height < 44).map((e) => e.className + ':' + e.textContent.slice(0, 20)), junk: /NaN|undefined|Infinity/.test(document.querySelector('.hub-card').textContent), wide: text.filter((e) => e.getBoundingClientRect().right > 392).map((e) => e.textContent.slice(0, 20)) }; });
  check(h + ': text 13 px up, taps 44 px up, nothing cut off or broken', !out.small.length && !out.taps.length && !out.junk && !out.wide.length, out); await c.close();
}));
await b.close(); srv.close(); process.exitCode = bad ? 1 : 0;
