/* Review of the new data hubs, 12-26 (lane v-hubs-a). Real bugs this holds:
 * 1. with effects off (?still=1) a scene that asks for a redraw while it is being built killed the page ("3D could not start on this phone")
 * 2. a wide screen drew 3D labels under the sheet
 * 3. 'More' on a phone pushed the camera past its own far limit: a black strip (insiders)
 * 4. no signal showed a file path and a page of empty headings
 * 5. a hub without its still picture shows an empty page when 3D is missing
 *   node tests/test_w26_v_hubs_a.mjs   (needs the installed browser) */
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const req = createRequire(import.meta.url); let pw; for (const p of ['playwright', '/opt/node22/lib/node_modules/playwright']) { try { pw = req(p); break; } catch (e) { /* next */ } }
if (!pw) { console.log('SKIP: no playwright'); process.exit(0); }
const WEB = path.resolve(import.meta.dirname, '../tools/web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png' };
const srv = http.createServer((q, r) => fs.readFile(path.join(WEB, path.normalize(decodeURIComponent(q.url.split('?')[0]))), (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }); r.end(b); }));
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = 'http://127.0.0.1:' + srv.address().port + '/renaissance/hubs/'; let bad = 0;
const check = (n, ok, why) => { console.log((ok ? '[PASS] ' : '[FAIL] ') + n + (ok ? '' : '  ' + JSON.stringify(why))); if (!ok) bad++; };
const HUBS = ['auctions', 'bigmoney', 'daydna', 'engine', 'fedvoice', 'graveyard', 'headlines', 'heartbeat', 'insiders', 'magnets', 'mood', 'barrel', 'bubble', 'canyon', 'chips', 'closemath', 'cryptopulse', 'dollar', 'economy', 'evals', 'expiry', 'flood', 'lifemap', 'localmap', 'margin'];
const only = process.argv.slice(2);          // node tests/test_w26_v_hubs_a.mjs bubble chips
for (const h of HUBS) check(h + ': has its still picture', fs.existsSync(path.join(WEB, 'renaissance/hubs/poster-' + h + '.jpg')));
/* the strip above the open sheet: true when it holds one flat colour (nothing drawn there) */
const blackStrip = async (p) => { const n = (await p.screenshot({ type: 'png', clip: { x: 20, y: 70, width: 362, height: 180 } })).length; return n < 4500; };
const b = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), q = only.length ? only.filter((h) => fs.existsSync(path.join(WEB, 'renaissance/hubs/' + h + '.html'))) : [...HUBS];
await Promise.all([0, 1].map(async () => { while (q.length) {
  const h = q.shift(), p = await b.newPage({ viewport: { width: 1280, height: 800 } }); await p.goto(base + h + '.html?still=1');
  await p.waitForFunction('window.HUB && HUB.ready', null, { timeout: 40000 }).catch(() => {}); await p.waitForTimeout(500);
  const r = await p.evaluate(() => { const c = document.querySelector('.hub-card').getBoundingClientRect();
    return { err: HUB.error || null, nogl: document.body.classList.contains('hub-nogl'), under: [...document.querySelectorAll('.hub-tag.is-on')].filter((e) => { const x = e.getBoundingClientRect(); return x.width && x.left < c.right && x.right > c.left && x.top < c.bottom && x.bottom > c.top; }).map((e) => e.textContent) }; });
  check(h + ': draws with effects off, no label under the sheet', !r.err && !r.nogl && !r.under.length, r);
  await p.setViewportSize({ width: 402, height: 874 }); await p.waitForTimeout(200); await p.reload(); await p.waitForFunction('window.HUB && HUB.ready', null, { timeout: 40000 }).catch(() => {});
  await p.click('.hub-more'); await p.waitForTimeout(700); const open = await p.evaluate(() => HUB.probe()), low = await p.evaluate(() => { const n = document.querySelector('.hub-nav'); return !!(n && n.nextElementSibling); }); check(h + ': nothing hangs under the last row of buttons', !low); check(h + ': the picture stays when the sheet opens', open.lit >= 6 && !(await blackStrip(p)), open);
  if (h === 'lifemap' || h === 'streaks' || h === 'vol') { await p.close(); continue; }          // read this phone, or have a second file to fall back on (vol)
  await p.route('**/nq/hubs/*.json*', (x) => x.abort()); await p.reload(); await p.waitForTimeout(900);
  const off = await p.evaluate(() => ({ say: document.getElementById('hubFallback').textContent, heads: [...document.querySelectorAll('.hub-card h2')].filter((e) => e.offsetParent).length, card: document.querySelector('.hub-card').offsetHeight }));
  check(h + ': no signal = one plain line, no empty headings', /did not load/.test(off.say) && !/json|\.\.|404/.test(off.say) && !off.heads && off.card < 200, off); await p.close();
} }));
await b.close(); srv.close(); process.exitCode = bad ? 1 : 0;
