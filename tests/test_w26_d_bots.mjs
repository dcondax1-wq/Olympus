/* Wave 12-26, lane d-bots, browser part: trade sky + idea graveyard at 402 x 874 (iPhone 16 Pro).
 *   node tests/test_w26_d_bots.mjs             checks (about 20 s)
 *   node tests/test_w26_d_bots.mjs --posters   renders renaissance/hubs/poster-<id>.png at 720 x 794 for tools to turn into jpg */
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
const load = () => { const q = createRequire(import.meta.url); try { return q('./_still.cjs'); } catch (e) { return q(path.join(execSync('npm root -g').toString().trim(), 'playwright')); } };
const { chromium } = load();
const WEB = path.resolve(import.meta.dirname, '../tools/web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webmanifest': 'application/json' };
const srv = http.createServer((q, r) => { const p = path.join(WEB, path.normalize(decodeURIComponent(q.url.split('?')[0]))); fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); r.end(b); }); });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
const base = 'http://127.0.0.1:' + srv.address().port + '/renaissance/hubs/', posters = process.argv.includes('--posters'); let bad = 0;
const check = (n, ok, why) => { console.log((ok ? '[PASS] ' : '[FAIL] ') + n + (ok ? '' : '  ' + JSON.stringify(why))); if (!ok) bad++; };
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
await Promise.all(['tradesky', 'graveyard'].map(async (h) => {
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
  if (h === 'tradesky') { const big = () => p.innerText('[data-k="big"]'), a = await big(); await p.click('#tkBest'); const z = await big(); await p.click('#tkBest'); const k = await big(); check(h + ': hiding the best few turns the total red, and back', a.startsWith('+') && /^[−-]/.test(z) && k === a, { a, z, k }); }
  const at = await p.evaluate('HUB.pickables()'), sp = at.find((q) => q[1] > 150 && q[1] < 420 && q[0] > 60 && q[0] < 340); await p.evaluate(([x, y]) => HUB.tapAt(x, y), sp); const card = await p.innerText('.hub-detail');
  check(h + ': a tap opens the one behind the light', at.length > 100 && card.length > 40 && !/NaN|undefined/.test(card), { n: at.length, card }); await p.keyboard.press('Escape');
  if (h === 'graveyard') {
    const drop = await p.evaluate(async () => { const m = await import('./hubs.js?v=9'), d = await (await fetch('../../nq/hubs/graveyard.json')).json(); return m.safe ? d.ideas.flatMap((r) => [r[0], r[5]]).filter((t) => t && m.safe(t) !== t) : 'no safe()'; }); check(h + ': no name or reason is held back by the page guard', !drop.length, drop);
    await p.click('#gyAsk'); await p.fill('#gyFind', 'vwap'); const hit = await p.innerText('#gySaid'), n = await p.locator('#gyHits button').count(); await p.fill('#gyFind', 'zzqq'); const no = await p.innerText('#gySaid'); await p.fill('#gyFind', '');
    check(h + ': the search finds what was tried and says when it was not', /^\d+ tests? on "vwap"/.test(hit) && n === 8 && /^Not on the list/.test(no), { hit, n, no });
    await p.click('#gyCauses button'); const lit2 = await p.innerText('[data-k="big"]'); await p.click('#gyCauses button'); check(h + ': a cause lights only its lamps', +lit2 > 50 && +lit2 < 300 && (await p.innerText('[data-k="big"]')) !== lit2, lit2); } else await p.click('.hub-more');
  const out = await p.evaluate(() => { const all = [...document.querySelectorAll('.hub-card *')].filter((e) => e.offsetParent || e.getClientRects().length); const text = all.filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()));
    return { small: text.filter((e) => parseFloat(getComputedStyle(e).fontSize) < 13).map((e) => e.className + ':' + e.textContent.slice(0, 20)), taps: all.filter((e) => /^(BUTTON|INPUT|A)$/.test(e.tagName) && e.type !== 'range' && e.getBoundingClientRect().height < 44).map((e) => e.className + ':' + e.textContent.slice(0, 20)), junk: /NaN|undefined|Infinity/.test(document.querySelector('.hub-card').textContent), wide: text.filter((e) => e.getBoundingClientRect().right > 392).map((e) => e.textContent.slice(0, 20)) }; });
  check(h + ': text 13 px up, taps 44 px up, nothing cut off or broken', !out.small.length && !out.taps.length && !out.junk && !out.wide.length, out); await c.close();
}));
if (!posters) { /* no signal, and a phone that asks for less motion */
  const c = await b.newContext({ viewport: { width: 402, height: 874 }, reducedMotion: 'reduce' }), p = await c.newPage(); await p.route('**/graveyard.json*', (r) => r.abort()); await p.goto(base + 'graveyard.html?still=1'); await p.waitForFunction('window.HUB && HUB.error', null, { timeout: 20000 });
  check('no signal: a calm line instead of an empty page', (await p.innerText('#hubFallback')).length > 10 && !(await p.isVisible('#gyAsk')), await p.innerText('#hubFallback')); await c.close(); }
await b.close(); srv.close(); process.exitCode = bad ? 1 : 0;
