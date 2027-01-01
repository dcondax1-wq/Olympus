// The Observatory (hub 70): the model tells the truth, and the page works. node tests/test_observatory.mjs   (~25 s, no network)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..'), WEB = 'tools/web_public/renaissance/';
const O = await import(path.join(ROOT, WEB, 'intel/observatory.js'));
let bad = 0; const ok = (c, m) => { if (!c) { bad++; console.log('FAIL', m); } };
const J = (f) => JSON.parse(fs.readFileSync(f, 'utf8')), now = Date.UTC(2026, 11, 25, 23), D = 864e5;

// ---- the model
const reg = { hubs: [{ id: 'nq', cat: 'trading', name: 'NQ', state: 'live', sources: ['nq/a.json'] }, { id: 'cash', cat: 'money', name: 'Cash', state: 'live', sources: ['nq/a.json', 'old.json'] }, { id: 'crm', cat: 'agency', name: 'CRM', state: 'needs', needs: 'a key', sources: ['nq/a.json'] }, { id: 'odd', cat: 'knowledge', name: 'Odd', state: 'glowing' }] };
const src = { sources: [{ id: 'nq/a.json', at: new Date(now - D / 2).toISOString(), maxH: 24 }, { id: 'old.json', at: new Date(now - 40 * D).toISOString(), maxH: 24 }] };
const ev = { from: '2026-12-15', src: ['x', 'Scout, FOMC', 'Goals'], days: [['2026-12-16', 7, { money: 7 }], ['2026-12-20', 2, { trading: 2 }]], events: [['a', new Date(now - 5 * D).toISOString(), 'shipped', 'trading', 1, 'x', 0], ['b', new Date(now + 9 * D).toISOString(), 'upcoming', 'trading', 1, 'future', 0], ['c', '2026-12-20', 'decision', 'trading', 1, 'g', 2], ['d', '2026-12-18', 'data', 'trading', 1, 'fomc', 1]] };
const m = O.build(reg, src, ev, now), area = (id) => m.areas.find((a) => a.id === id), hub = (id) => m.hub.get(id);
ok(m.links.length === 3 && m.links.every((l) => l.files.length === 1), 'a thread exists only for a file both read');
ok(O.hubLight(m, hub('nq'), now) === 1, 'a file on time = full light');
ok(O.hubLight(m, hub('cash'), now) < 0.7, 'an overdue file dims its hub');
ok(O.hubLight(m, hub('crm'), now) === 0, 'a waiting hub is never lit, whatever it would read');
ok(hub('odd').state === 'planned' && O.hubLight(m, hub('odd'), now) === 0, 'an unknown state is never shown as live');
ok(!m.events.some((e) => e.title === 'future'), 'what is still to come is not history');
ok(area('goals').ev.length === 1 && area('market').ev.length === 1, 'goal records and market news go to their own worlds');
ok(O.areaLight(m, area('knowledge'), now).last === null && O.areaLight(m, area('knowledge'), now).v < 0.07, 'an area with no file and no event stays dark');
ok(O.areaLight(m, area('trading'), now - 8 * D).last === null, 'before its first event an area is dark');
ok(O.areaLight(m, area('money'), now - 4 * D).last === Date.parse('2026-12-16T17:00:00Z') + 1, 'looking back uses the record, not the newest file');
ok(m.days.find((d) => d.day === '2026-12-16').n === 7, 'day counts come from the full record');
ok(O.ago(now, O.ms('2026-12-25')) === 'today' && O.ago(now, O.ms('2026-12-24')) === 'yesterday', 'a date without an hour never claims hours');
ok(O.ago(now, now - 5 * 36e5) === '5 h ago' && O.ago(now, null) === 'no date', 'ages');
ok(O.build({}, {}, {}, now).hubs.length === 0, 'empty files do not crash');
const real = path.join(ROOT, WEB, 'intel/registry.json');
if (fs.existsSync(real)) {
  globalThis.localStorage = globalThis.localStorage || { getItem: () => null, setItem() {} };
  const g = (n) => J(path.join(ROOT, WEB, 'intel', n)), core = (await import(path.join(ROOT, WEB, 'intel/core.js'))).default; core.io.json = async (p) => J(path.join(ROOT, 'tools/web_public', p)); core.io.store = () => null;
  const rd = await O.reads(g('registry.json'), core), r = O.build(g('registry.json'), g('sources.json'), g('events.json'), 0, rd);
  ok(r.hubs.length >= 50 && !r.demo, 'the real registry reads'); ok(r.areas.every((a) => a.hubs.length), 'every world has hubs: ' + r.areas.filter((a) => !a.hubs.length).map((a) => a.id)); ok(r.hub.get('giant') && r.hub.get('giant').href.endsWith('hubs/giant.html') && r.hubs.filter((x) => x.id === 'giant').length === 1, 'the giant is on the map, once'); ok(r.links.length > 10, 'real threads: ' + r.links.length);
  ok(r.files.filter((f) => f.private).every((f) => !f.used && O.fileLight(f, r.now) < 0.1), 'an empty phone lights nothing private');
  const un = [...new Set(Object.values(rd.hubs).flat())].filter((k) => !r.files.some((f) => f.file === k)); if (un.length) console.log('note: read by a hub but not dated in sources.json:', un.join(', '));
  console.log(`real: ${r.n.all} hubs (${r.n.live} live, ${r.n.partial} partly), ${r.files.filter((f) => f.hubs.length).length} files read, ${r.links.length} threads, ${r.days.length} days, ${r.events.length} headlines`);
}

// ---- the page
const req = createRequire(import.meta.url); let chromium; try { ({ chromium } = req('./_still.cjs')); } catch (e) { try { ({ chromium } = req('/opt/node22/lib/node_modules/playwright')); } catch (x) { console.log('no playwright: page part skipped'); } }
if (chromium) {
  const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
  const srv = http.createServer((q, r) => fs.readFile(path.join(ROOT, decodeURIComponent(q.url.split('?')[0])), (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }); r.end(e ? '' : d); })); await new Promise((r) => srv.listen(0, r));
  const U = `http://localhost:${srv.address().port}/${WEB}observatory.html?`; const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const open = async (q, o = {}) => { const c = await b.newContext({ viewport: { width: 402, height: 874 }, hasTouch: true, ...o }), p = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(e.message)); if (o.block) await p.route(o.block, (r) => r.fulfill({ status: 404 })); await p.goto(U + q); await p.waitForFunction('window.OBS&&OBS.ready', null, { timeout: 30000 }); return p; };
  await Promise.all([
    (async () => {
      const p = await open('dpr=0.5'); ok(await p.evaluate('OBS.err') === '', 'WebGL draws: ' + await p.evaluate('OBS.err'));
      await p.waitForFunction('OBS.frames>3'); await p.evaluate('OBS.settle(),OBS.draw(5)');
      const yaw = await p.evaluate('OBS.goal.yaw'); await p.mouse.move(200, 640); await p.mouse.down(); await p.mouse.move(290, 640, { steps: 4 }); await p.mouse.up(); ok(Math.abs(await p.evaluate('OBS.goal.yaw') - yaw) > 0.1, 'drag turns the sky'); ok(await p.evaluate('OBS.focus') == null, 'a drag is not a tap');
      await p.evaluate('OBS.settle(),OBS.draw(5)'); await p.locator('.ob-tag[data-area="money"]').dispatchEvent('click'); ok(await p.evaluate('OBS.focus') === 'money', 'tap opens an area'); ok((await p.locator('#obCard h2').textContent()) === 'Money', 'its card shows');
      await p.locator('.ob-chip').first().click(); const href = await p.locator('.ob-go').getAttribute('href'); ok(/^hub\.html\?id=\w/.test(href), 'a hub leads to its page: ' + href);
      await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); ok(await p.evaluate('OBS.focus') == null, 'Escape goes back out');
      await p.evaluate('OBS.at(OBS.model.start+20*864e5)'); ok(await p.locator('#obNow').isVisible() && (await p.locator('#obWhen').textContent()) !== 'Now', 'looking back says when'); await p.locator('#obNow').click(); ok((await p.locator('#obWhen').textContent()) === 'Now', 'back to now');
      await p.locator('#obView').click(); ok(await p.locator('.ol-hubs a').count() === await p.evaluate('OBS.model.hubs.length'), 'the list holds every hub'); const n = await p.evaluate('OBS.frames'); await p.waitForTimeout(300); ok(await p.evaluate('OBS.frames') === n, 'no drawing behind the list');
      ok(await p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'no sideways scroll'); ok(!p.errs.length, 'errors: ' + p.errs);
    })(),
    (async () => { const p = await open('', { reducedMotion: 'reduce' }); ok(await p.evaluate('OBS.view') === 'list', 'reduced motion opens the list'); ok(!p.errs.length, 'errors: ' + p.errs); })(),
    (async () => { const p = await open('gl=0'); ok(await p.evaluate('OBS.view') === 'list', 'no WebGL opens the list'); ok(!p.errs.length, 'errors: ' + p.errs); })(),
    (async () => { const p = await open('', { block: '**/registry.json' }); ok(await p.locator('#obEmpty').isVisible(), 'no registry = an honest empty state'); ok(!p.errs.length, 'errors: ' + p.errs); })(),
  ]);
  await b.close(); srv.close();
}
console.log(bad ? `${bad} failed` : 'observatory: all good'); process.exit(bad ? 1 : 0);
