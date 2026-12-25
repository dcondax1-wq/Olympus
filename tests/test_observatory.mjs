// The Observatory (hub 70): the model tells the truth, and the page works. node tests/test_observatory.mjs   (~25 s, no network)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..'), WEB = 'tools/web_public/renaissance/', FX = path.join(ROOT, 'tests/observatory_fixture/');
const O = await import(path.join(ROOT, WEB, 'intel/observatory.js'));
let bad = 0; const ok = (c, m) => { if (!c) { bad++; console.log('FAIL', m); } };
const J = (f) => JSON.parse(fs.readFileSync(f, 'utf8')), now = Date.UTC(2026, 11, 25, 23), D = 864e5;

// ---- the model
const reg = { hubs: [{ id: 'nq', cat: 3, name: 'NQ', state: 'live', sources: ['nq/a.json'] }, { id: 'cash', cat: 6, name: 'Cash', state: 'live', sources: ['nq/a.json'] }, { id: 'crm', cat: 4, name: 'CRM', state: 'needs', needs: 'a key', sources: [] }, { id: 'odd', cat: 7, name: 'Odd', state: 'glowing' }] };
const src = { sources: [{ id: 'nq/a.json', asof: new Date(now - D / 2).toISOString() }] };
const ev = { events: [{ at: now - 5 * D, area: 'trading', hub: 'nq', title: 'x' }, { at: now + 9 * D, area: 'trading', title: 'future' }] };
const m = O.build(reg, src, ev, now);
ok(m.links.length === 1 && m.links[0].files.length === 1, 'a thread exists only for a shared file');
ok(O.hubLight(m, m.hub.get('nq'), now) === 1, 'fresh file = full light');
ok(O.hubLight(m, m.hub.get('crm'), now) === 0, 'a waiting hub is never lit');
ok(m.hub.get('odd').state === 'planned', 'an unknown state is never shown as live');
ok(m.events.length === 1, 'events from the future are dropped');
const biz = m.areas.find((a) => a.id === 'business'), tr = m.areas.find((a) => a.id === 'trading');
ok(O.areaLight(m, biz, now).last === null && O.areaLight(m, biz, now).v < 0.05, 'an area with no file and no event stays dark');
ok(O.areaLight(m, tr, now - 6 * D).last === null, 'before its first event an area is dark');
ok(O.areaLight(m, tr, now - 4 * D).last === now - 5 * D, 'looking back uses the event record, not today\'s file');
ok(O.hubLight(m, m.hub.get('cash'), now - 4 * D) === 0, 'a hub with no record then is not lit then');
ok(O.build({}, {}, {}, now).hubs.length === 0, 'empty files do not crash');
const f = O.build(J(FX + 'registry.json'), J(FX + 'sources.json'), J(FX + 'events.json')); ok(f.demo && f.hubs.length === 69, 'fixture is marked as demonstration data');
const real = path.join(ROOT, WEB, 'intel/registry.json');
if (fs.existsSync(real)) { const g = (n) => { const p = path.join(ROOT, WEB, 'intel', n); return fs.existsSync(p) ? J(p) : {}; }; const r = O.build(J(real), g('sources.json'), g('events.json')); ok(r.hubs.length >= 50 && !r.demo, 'real registry reads'); ok(r.areas.every((a) => a.hubs.length), 'every area has hubs: ' + r.areas.filter((a) => !a.hubs.length).map((a) => a.id)); console.log(`real: ${r.hubs.length} hubs, ${r.files.length} files, ${r.links.length} threads, ${r.events.length} events`); }

// ---- the page
const req = createRequire(import.meta.url); let chromium; try { ({ chromium } = req('playwright')); } catch (e) { try { ({ chromium } = req('/opt/node22/lib/node_modules/playwright')); } catch (x) { console.log('no playwright: page part skipped'); } }
if (chromium) {
  const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
  const srv = http.createServer((q, r) => fs.readFile(path.join(ROOT, decodeURIComponent(q.url.split('?')[0])), (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }); r.end(e ? '' : d); })); await new Promise((r) => srv.listen(0, r));
  const U = `http://localhost:${srv.address().port}/${WEB}observatory.html?`; const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const open = async (q, o = {}) => { const c = await b.newContext({ viewport: { width: 402, height: 874 }, hasTouch: true, ...o }), p = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(e.message)); if (o.block) await p.route(o.block, (r) => r.fulfill({ status: 404 })); await p.goto(U + q); await p.waitForFunction('window.OBS&&OBS.ready', null, { timeout: 30000 }); return p; };
  await Promise.all([
    (async () => {
      const p = await open('fixture=1&dpr=0.5'); ok(await p.evaluate('OBS.err') === '', 'WebGL draws: ' + await p.evaluate('OBS.err'));
      await p.waitForFunction('OBS.frames>3'); await p.evaluate('OBS.settle(),OBS.draw(5)');
      const yaw = await p.evaluate('OBS.goal.yaw'); await p.mouse.move(200, 640); await p.mouse.down(); await p.mouse.move(290, 640, { steps: 4 }); await p.mouse.up(); ok(Math.abs(await p.evaluate('OBS.goal.yaw') - yaw) > 0.1, 'drag turns the sky'); ok(await p.evaluate('OBS.focus') == null, 'a drag is not a tap');
      await p.evaluate('OBS.settle(),OBS.draw(5)'); await p.locator('.ob-tag[data-area="money"]').dispatchEvent('click'); ok(await p.evaluate('OBS.focus') === 'money', 'tap opens an area'); ok((await p.locator('#obCard h2').textContent()) === 'Money', 'its card shows');
      await p.locator('.ob-chip').first().click(); const href = await p.locator('.ob-go').getAttribute('href'); ok(/^hub\.html\?id=\w/.test(href), 'a hub leads to its page: ' + href);
      await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); ok(await p.evaluate('OBS.focus') == null, 'Escape goes back out');
      await p.evaluate('OBS.at(OBS.model.events[40].at)'); ok(await p.locator('#obNow').isVisible() && (await p.locator('#obWhen').textContent()) !== 'Now', 'looking back says when'); await p.locator('#obNow').click(); ok((await p.locator('#obWhen').textContent()) === 'Now', 'back to now');
      await p.locator('#obView').click(); ok(await p.locator('.ol-hubs a').count() === 69, 'the list holds every hub'); const n = await p.evaluate('OBS.frames'); await p.waitForTimeout(300); ok(await p.evaluate('OBS.frames') === n, 'no drawing behind the list');
      ok(await p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'no sideways scroll'); ok(!p.errs.length, 'errors: ' + p.errs);
    })(),
    (async () => { const p = await open('fixture=1', { reducedMotion: 'reduce' }); ok(await p.evaluate('OBS.view') === 'list', 'reduced motion opens the list'); ok(!p.errs.length, 'errors: ' + p.errs); })(),
    (async () => { const p = await open('fixture=1&gl=0'); ok(await p.evaluate('OBS.view') === 'list', 'no WebGL opens the list'); ok(!p.errs.length, 'errors: ' + p.errs); })(),
    (async () => { const p = await open('', { block: '**/registry.json' }); ok(await p.locator('#obEmpty').isVisible(), 'no registry = an honest empty state'); ok(!p.errs.length, 'errors: ' + p.errs); })(),
  ]);
  await b.close(); srv.close();
}
console.log(bad ? `${bad} failed` : 'observatory: all good'); process.exit(bad ? 1 : 0);
