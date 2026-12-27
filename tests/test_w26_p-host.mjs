/* The planner's parts (renaissance/plx/host.js, wave 12-26): the real planner.html with good, broken, late and freezing parts in it.
 *   node tests/test_w26_p-host.mjs        about 10 s, no network (every request off the local port is refused) */
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const { chromium } = createRequire('/opt/')('playwright'), HERE = path.dirname(fileURLToPath(import.meta.url)), WEB = path.resolve(HERE, '../tools/web_public'), PLX = path.join(WEB, 'renaissance/plx');
const X = await import(path.join(PLX, 'plxcore.js')), W = await import(path.join(WEB, 'renaissance/wccore.js'));
let good = 0; const bad = []; const T = (name, ok, info) => { if (ok) { good++; console.log('[PASS] ' + name); } else { bad.push(name); console.log('[FAIL] ' + name + '  -> ' + JSON.stringify(info === undefined ? null : info).slice(0, 500)); } };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/* ------------------------------------------------------------------ the pure half */
const row = (id, order, slots) => ({ id, title: id, line: '', src: `./${id}.js?v=1`, slots: slots || ['today-mid'], order });
{
  const N = X.normManifest({ modules: [row('a1', 2), row('b1', 1), row('a1', 3), { id: 'Bad!', src: './x.js' }, { ...row('evil', 1), src: 'https://x.y/z.js' }, { ...row('up', 1), src: '../a.js' }, { ...row('none', 1), slots: ['nowhere'] }, null] });
  T('manifest: doubles, odd ids, scripts from outside the folder and parts without a place are left out and named', eq(N.mods.map((m) => m.id), ['a1', 'b1']) && N.bad.length === 6, N);
  T('manifest: rubbish gives an empty list', [null, 3, [], { modules: 'x' }].every((x) => X.normManifest(x).mods.length === 0));
  const M = [row('aa', 10), row('bb', 20), row('cc', 30)]; let p = X.normPrefs(null); const ids = (q, all) => X.listFor('today-mid', M, q, { all }).map((m) => m.id).join('');
  const H = (h, m) => X.dueNow(X.normManifest({ modules: [{ ...row('hh', 1), hours: h }] }).mods[0], m * 60); T('hours: over midnight, inside a day, rubbish means all day', H([17, 3], 18) && H([17, 3], 2) && !H([17, 3], 3) && !H([17, 3], 8) && H([6, 11], 6) && !H([6, 11], 11) && [null, 'x', [5], [5, 5], [5, 99]].every((h) => H(h, 12)));
  T('order: the parts\' own first; his order after a move; a new part slips in without breaking it', ids(p) === 'aabbcc' && ids((p = X.moveTo(p, 'today-mid', M, 'cc', 0))) === 'ccaabb' && X.listFor('today-mid', [...M, row('dd', 15)], p).map((m) => m.id).join('') === 'ddccaabb', ids(p));
  T('off: gone from the page, still in the list; on again keeps its place', ids(X.toggle(p, 'aa', false)) === 'ccbb' && ids(X.toggle(p, 'aa', false), true) === 'ccaabb' && ids(X.toggle(X.toggle(p, 'aa', false), 'aa', true)) === 'ccaabb');
  T('routes: #x/id/rest is a part\'s page, everything else is the planner\'s', eq(X.parseX('#x/focus/now/2'), { id: 'focus', path: 'now/2' }) && eq(X.parseX('x/focus'), { id: 'focus', path: '' }) && [X.parseX('#daily'), X.parseX(''), X.parseX('#more/x/y'), X.parseX('#x/')].every((v) => v === null));
  const mem = new Map(); let full = false; const warns = [], S = X.makeStores({ getItem: (k) => (mem.has(k) ? mem.get(k) : null), setItem: (k, v) => { if (full) throw new Error('quota'); mem.set(k, v); } }, { warn: (k) => warns.push(k) });
  const s = S.store('tt', { n: 1, list: [] }), heard = []; const off = s.on((v) => heard.push(v.n)); const g = s.get(); g.list.push(9);
  T('store: defaults filled in, a copy every time, one write reaches every listener', eq(s.get(), { n: 1, list: [] }) && s.set((o) => ({ ...o, n: 2 })) === true && S.store('tt', { n: 1, more: 5 }).get().more === 5 && eq(heard, [2]) && mem.has('olympus.plx.tt'));
  off(); s.set({ n: 3 }); T('store: off() ends the listening', eq(heard, [2]) && s.get().n === 3);
  full = true; T('store: a full phone says false and keeps the entry until the page closes', s.set({ n: 4 }) === false && s.get().n === 4 && warns.includes('full')); full = false;
  s.set({ n: 5 }); mem.set('olympus.plx.tt', '{broken'); T('store: a damaged entry gives the defaults and is put aside, not lost', s.get().n === 1 && mem.get('olympus.plx.tt.bad') === '{broken');
  const E = [['ren.planner.tasks', '[{"id":"t1","text":"a"}]'], ['ren.planner.v2', '{"kind":"olympus-planner"}'], ['olympus.plx.focus', '{"n":7}'], ['olympus.plx.host', '[1]'], ['ren.money.v1', '{"secret":1}'], ['olympus.plx.x.bad', '1'], ['ren.planner.backup', '{}']];
  const B = X.makeBackup(E, 5), R = X.readBackup(JSON.parse(JSON.stringify(B)));
  T('backup: the plan and the parts go in; money, damaged and old copies stay out', eq(Object.keys(B.keys).sort(), ['olympus.plx.focus', 'ren.planner.tasks', 'ren.planner.v2']) && R.ok && R.tasks === 1 && R.parts === 1, B);
  T('backup: the planner\'s own Import reads the same file', W.importAll(B).ok === true && 'ren.planner.tasks' in W.importAll(B).keys);
  T('backup: other files are refused', [null, {}, { kind: 'x', keys: {} }, { kind: X.ALL_KIND, keys: { 'ren.money.v1': '{}' } }, { kind: X.ALL_KIND, keys: { 'ren.planner.tasks': '{}' } }].every((x) => X.readBackup(x).ok === false));
}

/* ------------------------------------------------------------------ the page */
const part = (id, o) => `const M = (window.SEEN ||= {}), S = (M['${id}'] ||= { mount: 0, update: 0, un: 0, ticks: 0 });
export default { id: '${id}', title: 'Part ${id}', line: 'For the test', slots: ${JSON.stringify(o.slots || ['today-mid'])}, order: ${o.order || 50}, mount(el, api) { S.mount++; S.api = api; ${o.mount || "el.append(api.ui.h('p', { text: 'here is ' + api.id + ' in ' + api.slot }));"} }, update(api) { S.update++; ${o.update || ''} }, unmount() { S.un++; }${o.page ? `, updatePage() { S.up = (S.up || 0) + 1; }, page(el, api) { ${o.page} }` : ''} };`;
const PARTS = {
  good: part('good', { slots: ['today-mid', 'week-top'], order: 10, page: "S.paged = (S.paged || 0) + 1; S.path = api.path; el.append(api.ui.h('p', { text: 'page of good ' + api.path })); api.signal.addEventListener('abort', () => { S.left = (S.left || 0) + 1; });",
    mount: "const i = api.ui.h('input', { type: 'text', id: 'gi' + api.slot, 'aria-label': 'Say something' }); const sc = api.ui.h('div', { style: 'height:60px;overflow:auto', class: 'sc' }, api.ui.h('div', { style: 'height:400px', text: 'long' })); el.append(api.ui.h('p', { text: 'good is here' }), i, sc); api.every(50, () => { S.ticks++; });" }),
  boom: part('boom', { order: 20, mount: "throw new Error('boom on purpose');" }),
  promise: part('promise', { order: 25, mount: "el.append('half'); return Promise.reject(new Error('later on purpose'));", slots: ['today-end'] }),
  upd: part('upd', { order: 30, update: "if (window.BREAK) throw new Error('update on purpose');" }),
  late: part('late', { order: 40, slots: ['today-end'], mount: "el.append(api.ui.h('p', { text: 'late is here' })); if (window.LATE) return; window.LATE = () => { const t = setInterval(() => { S.ticks++; if (S.ticks > 4) clearInterval(t); throw new Error('timer on purpose'); }, 20); };" }),
  silent: part('silent', { order: 45, mount: '' + '/* nothing to show */;' }),
  shy: part('shy', { order: 60, slots: ['week-top'], mount: "el.append(api.ui.h('p', { text: 'shy is open' }));" }).replace('unmount()', "glance(api) { S.glance = (S.glance || 0) + 1; return api.ui.A.tasks.filter((t) => !t.done).length + ' left'; }, unmount()"),
  odd: 'export default { id: "other" };', syntax: 'export default {{{',
};
const MAN = { v: 1, modules: Object.keys(PARTS).map((id) => ({ id, title: 'Part ' + id, line: 'For the test', src: `./${id}.js?v=1`, slots: id === 'good' ? ['today-mid', 'week-top'] : id === 'shy' ? ['week-top'] : ['promise', 'late'].includes(id) ? ['today-end'] : ['today-mid'], order: { good: 10, boom: 20, promise: 25, upd: 30, late: 40, silent: 45 }[id] || 60, page: id === 'good', fold: id === 'shy' ? undefined : false })) };
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp' };
let man = MAN;
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]), f = path.normalize(path.join(WEB, u)), m = /\/renaissance\/plx\/([a-z]+)\.js$/.exec(u); const send = (b, t) => { r.writeHead(200, { 'content-type': t, 'cache-control': 'no-store' }); r.end(b); };
  if (m && PARTS[m[1]]) return send(PARTS[m[1]], TYPE['.js']); if (u.endsWith('/plx/manifest.json')) return send(JSON.stringify(man), TYPE['.json']);
  if (!f.startsWith(WEB) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f);
  if (u.endsWith('/renaissance/planner.html')) b = b.toString().replace(/<script src="intro\.js[^>]*><\/script>/, '');
  send(b, TYPE[path.extname(f)] || 'application/octet-stream');
});
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`, br = await chromium.launch();
async function phone(hash, save) {
  const c = await br.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, timezoneId: 'America/New_York' }), errs = []; await c.route('**/*', (r) => (r.request().url().startsWith(base) ? r.continue() : r.abort()));
  const p = await c.newPage(); p.on('pageerror', (e) => errs.push(e.message));
  if (save) await p.addInitScript((s) => { if (!location.protocol.startsWith('http')) return; if (!localStorage.getItem('t.seeded')) { for (const k of Object.keys(s)) localStorage.setItem(k, s[k]); localStorage.setItem('t.seeded', '1'); } }, save);
  const open = async (h) => { await p.goto('about:blank'); await p.goto(base + '/renaissance/planner.html' + h); await p.waitForFunction(() => window.PLANNER && window.OlyPlx && window.OlyPlx.parts().length && window.OlyPlx.parts().every((x) => x.at.every((a) => ['on', 'bad', 'fold'].includes(a.state))), null, { timeout: 15000 }); };
  await open(hash); return { c, p, errs, open };
}
const TASKS = JSON.stringify([{ id: 't1', text: 'Send the proposal', status: 'today', created: 1 }, { id: 't2', text: 'Call the bank', status: 'today', created: 2 }]);
const SAVE = { 'ren.planner.tasks': TASKS, 'olympus.plx.keepme': '{"n":7}' }, see = (p, id) => p.evaluate((k) => { const s = (window.SEEN || {})[k] || {}; return { mount: s.mount, update: s.update, un: s.un, ticks: s.ticks, paged: s.paged, path: s.path, left: s.left, up: s.up }; }, id);
const A1 = async () => {
  const { c, p, errs, open } = await phone('', SAVE);
  const st = Object.fromEntries((await p.evaluate(() => window.OlyPlx.parts())).map((x) => [x.id, x.at.map((a) => a.state).join()]));
  T('the real planner opens on Today with its parts; the five that break are folded, the rest work', eq(st, { good: 'on', boom: 'bad', promise: 'bad', upd: 'on', late: 'on', silent: 'on', shy: '', odd: 'bad', syntax: 'bad' }) && errs.length === 0, { st, errs });
  T('the planner itself is all there', await p.evaluate(() => document.querySelectorAll('#view .wc-row, #view .wc-rb').length > 0));
  T('a part with nothing to show leaves no empty box', await p.evaluate(() => document.querySelector('[data-mod="silent"]').offsetHeight === 0));
  await p.evaluate(() => { window.EL = document.querySelector('[data-mod="good"]'); const sc = document.querySelector('[data-mod="good"] .sc'); return new Promise((ok) => { sc.addEventListener('scroll', () => setTimeout(ok, 30), { once: true }); sc.scrollTop = 120; }); });   // the browser has told the page of the scroll, also on a busy machine
  await p.fill('#gitoday-mid', 'hello there'); await p.evaluate(() => document.getElementById('gitoday-mid').setSelectionRange(3, 5)); const u0 = (await see(p, 'good')).update;
  await p.evaluate(() => { for (let i = 0; i < 20; i++) window.PLANNER.A.render(); }); await p.waitForTimeout(60);
  const k = await p.evaluate(() => { const i = document.getElementById('gitoday-mid'); return { same: window.EL === document.querySelector('[data-mod="good"]') && window.EL.isConnected, n: document.querySelectorAll('[data-mod="good"]').length, v: i.value, f: document.activeElement === i, c: [i.selectionStart, i.selectionEnd], y: document.querySelector('[data-mod="good"] .sc').scrollTop }; });
  T('20 redraws while he types: the same part, his words, the caret and the inner scroll stay', eq(k, { same: true, n: 1, v: 'hello there', f: true, c: [3, 5], y: 120 }), k);
  T('no update lands in the field he is typing in; one comes when he leaves it', (await see(p, 'good')).update === u0 && (await p.evaluate(() => { document.activeElement.blur(); return new Promise((r) => setTimeout(r, 60)); }), (await see(p, 'good')).update === u0 + 1), await see(p, 'good'));
  T('mounted once, its timer still runs', (await see(p, 'good')).mount === 1 && (await see(p, 'good')).ticks > 1);
  await p.evaluate(() => { window.BREAK = 1; window.PLANNER.A.render(); }); T('a part that breaks in an update folds, its neighbour stays', await p.evaluate(() => !!document.querySelector('[data-mod="upd"] .plx-sorry') && !document.querySelector('[data-mod="good"] .plx-sorry')));
  await p.evaluate(() => { window.BREAK = 0; }); await p.click('[data-mod="upd"] .plx-sorry .wc-btn.soft'); await p.waitForTimeout(80); T('Try again brings it back', await p.evaluate(() => document.querySelector('[data-mod="upd"]').textContent.includes('here is upd')));
  await p.evaluate(() => window.LATE()); await p.waitForTimeout(300); T('three errors from its own timer fold a part too', await p.evaluate(() => !!document.querySelector('[data-mod="late"] .plx-sorry')));
  /* pages */
  await p.evaluate(() => { window.scrollTo(0, 300); window.SEEN.good.api.go('x/good/now'); }); await p.waitForSelector('#view .wc-x');
  T('a part\'s page opens over the planner with its path', await p.evaluate(() => location.hash === '#x/good/now' && document.querySelector('#view .wc-x').textContent.includes('page of good now') && document.getElementById('wcTitle').textContent === 'Part good'), await p.evaluate(() => [location.hash, document.getElementById('view').textContent.slice(0, 200)]));
  await p.evaluate(() => { for (let i = 0; i < 3; i++) window.PLANNER.A.render(); }); T('a planner redraw leaves the page as it is', await p.evaluate(() => document.querySelectorAll('#view .wc-x').length === 1 && location.hash === '#x/good/now') && (await see(p, 'good')).paged === 1 && (await see(p, 'good')).up === 3, await see(p, 'good'));
  await p.evaluate(() => window.SEEN.good.api.go('x/good/later')); await p.waitForTimeout(80); T('deeper into the same page: drawn again with the new path', (await see(p, 'good')).path === 'later' && (await see(p, 'good')).left === 1, await see(p, 'good'));
  await p.goBack(); await p.waitForTimeout(80); await p.goBack(); await p.waitForFunction(() => !document.querySelector('.wc-x')); T('the phone\'s own back gesture goes back a step at a time, then to Today; the page is told', await p.evaluate(() => window.PLANNER.A.route === 'daily') && (await see(p, 'good')).left === 3, [await p.evaluate(() => location.hash), await see(p, 'good')]);
  await p.evaluate(() => window.SEEN.good.api.go('x/good')); await p.waitForSelector('#view .wc-x p'); await p.keyboard.press('Escape'); await p.waitForFunction(() => !document.querySelector('.wc-x')); T('Escape on a computer leaves it too', true);
  await p.evaluate(() => window.SEEN.good.api.go('x/good')); await p.waitForSelector('#view .wc-x'); await p.evaluate(() => window.PLANNER.A.go('weekly')); T('from a page straight to Week, also with the planner\'s own go', await p.evaluate(() => !document.querySelector('.wc-x') && window.PLANNER.A.route === 'weekly' && document.querySelector('[data-at="week-top"][data-mod="good"]').textContent.includes('good is here')));
  T('the second part of a place is one line with its own summary, and its content is not built', await p.evaluate(() => document.querySelector('[data-mod="shy"]').textContent.includes('2 left') && document.querySelector('[data-mod="shy"]').offsetHeight < 80) && !(await see(p, 'shy')).mount, await p.evaluate(() => document.querySelector('[data-mod="shy"]').textContent));
  await p.evaluate(() => { window.PLANNER.A.tasks[0].done = true; window.PLANNER.A.render(); }); T('the line follows the planner', await p.evaluate(() => document.querySelector('[data-mod="shy"]').textContent.includes('1 left'))); await p.evaluate(() => { window.PLANNER.A.tasks[0].done = false; window.PLANNER.A.render(); });
  await p.click('[data-mod="shy"] .plx-line'); await p.waitForSelector('[data-mod="shy"] .plx-up'); T('a tap opens it', await p.evaluate(() => document.querySelector('[data-mod="shy"]').textContent.includes('shy is open'))); await p.click('[data-mod="shy"] .plx-up'); T('and folds it again, told to stop', await p.evaluate(() => !document.querySelector('[data-mod="shy"]').textContent.includes('shy is open')) && (await see(p, 'shy')).un === 1);
  await p.click('[data-mod="shy"] .plx-line'); await open('#weekly'); T('his choice is remembered after a restart', await p.evaluate(() => document.querySelector('[data-mod="shy"]').textContent.includes('shy is open')));
  /* a finger drags: the planner waits */
  await p.evaluate(() => window.PLANNER.go('daily')); const dr = await p.evaluate(() => { const a = window.SEEN.good.api, v = document.getElementById('view'); a.drag(true); const f = v.firstChild; window.PLANNER.A.render(); const held = v.firstChild === f; a.drag(false); return [held, v.firstChild !== f, window.PLANNER.A.drag]; }); T('while a part drags the planner holds its redraw, then draws once', eq(dr, [true, true, null]), dr);
  /* the list */
  await open('#x/good/deep/er'); await p.waitForFunction(() => window.SEEN && window.SEEN.good && window.SEEN.good.paged); T('a deep address from a cold start reaches the part whole', (await see(p, 'good')).path === 'deep/er', await see(p, 'good'));
  await open('#x/parts'); T('opening on a page works from a cold start', await p.evaluate(() => !!document.querySelector('#view .wc-x .plx-rows') && location.hash === '#x/parts'), await p.evaluate(() => location.hash));
  T('taps on the list are 44 px and nothing scrolls sideways', await p.evaluate(() => [...document.querySelectorAll('#view .wc-x button, #view .wc-x a')].every((b) => { const r = b.getBoundingClientRect(); return r.width >= 43.5 && r.height >= 43.5; }) && document.documentElement.scrollWidth <= 402));
  T('new parts are marked once', await p.evaluate(() => document.querySelectorAll('#view .wc-x [data-list] .wc-chip').length === 9)); await p.click('.plx-sort summary'); await p.click('[data-slot="today-mid"] [data-id="upd"] [data-mv="-1"]'); await p.click('[data-list] [data-id="good"] .plx-sw');
  await open(''); const now = await p.evaluate(() => [...document.querySelectorAll('[data-plx="today-mid"] > .plx-mod')].map((e) => e.dataset.mod)); T('off and the new order are remembered after a restart', !now.includes('good') && now.indexOf('upd') < now.indexOf('boom'), now);
  /* backup */
  await open('#x/parts'); const file = await p.evaluate(() => JSON.stringify(window.OlyPlx.backup())); T('the backup holds the plan and the parts\' stores', JSON.parse(file).keys['olympus.plx.keepme'] === '{"n":7}' && JSON.parse(file).keys['ren.planner.tasks'].includes('Send the proposal'));
  await p.evaluate(() => { window.OlyPlx.store('keepme', {}).set({ n: 0 }); window.PLANNER.A.tasks.splice(0, 1); window.PLANNER.A.tasks.push({ ...window.PLANNER.A.tasks[0], id: 't9', text: 'Written later' }); localStorage.setItem('ren.planner.tasks', JSON.stringify(window.PLANNER.A.tasks)); }); await p.setInputFiles('#view .wc-x input[type=file]', { name: 'b.json', mimeType: 'application/json', buffer: Buffer.from(file) }); await p.waitForSelector('#sheet[open]');
  const ask = await p.textContent('#sheet'), pick = () => p.setInputFiles('#view .wc-x input[type=file]', { name: 'b.json', mimeType: 'application/json', buffer: Buffer.from(file) }); T('the restore names what comes back and what would go', /1 task would come back/.test(ask) && /Send the proposal/.test(ask) && /1 task on this phone would go/.test(ask) && /Written later/.test(ask), ask);
  await p.click('#sheet .wc-btn'); await p.waitForTimeout(80); T('"Only add the missing tasks" adds them and keeps the newer one', await p.evaluate(() => window.PLANNER.A.tasks.map((t) => t.id).sort().join() === 't1,t2,t9' && window.OlyPlx.store('keepme', {}).get().n === 0), await p.evaluate(() => window.PLANNER.A.tasks.map((t) => t.id)));
  await pick(); await p.waitForSelector('#sheet[open]'); await p.click('#sheet .wc-btn.soft, #sheet .wc-btn:not(.ghost)'); await p.waitForTimeout(100); T('a restore says what is in the file first, then brings it all back', /2 tasks/.test(ask) && await p.evaluate(() => window.OlyPlx.store('keepme', {}).get().n === 7 && window.PLANNER.A.tasks.length === 2), ask);
  await p.click('#toast button'); T('Undo puts everything back as it was', await p.evaluate(() => window.OlyPlx.store('keepme', {}).get().n === 0));
  await p.waitForFunction(() => document.querySelector('.plx-days'), null, { timeout: 4000 }).catch(() => {}); T('today\'s copy is kept on the phone and can be opened', await p.evaluate(async () => { const M = await import('./plx/snaps.js?v=1'), L = await M.list(); return L.length === 1 && L[0].tasks === 2 && !!document.querySelector('.plx-days .plx-day'); }));
  T('copies: the last 14 days stay, one a day', await p.evaluate(async () => { const M = await import('./plx/snaps.js?v=1'); for (let i = 1; i <= 16; i++) await M.keep('2020-01-' + String(i).padStart(2, '0'), () => ({ keys: { a: '1' } })); const again = await M.keep('2020-01-16', () => ({ keys: { a: '1' } })); const L = await M.list(); return L.length === 14 && again === false && L[0].day > '2020-02'; }));
  await p.setInputFiles('#view .wc-x input[type=file]', { name: 'b.json', mimeType: 'application/json', buffer: Buffer.from('{"hello":1}') }); await p.waitForTimeout(80); T('a wrong file changes nothing and says so', /not a planner backup/.test(await p.textContent('#view .wc-x .plx-back-up')));
  T('no error reached the page except the ones made on purpose', errs.every((e) => /on purpose/.test(e)), errs); await c.close();
};
const A2 = async () => {
  const { c, p, open } = await phone('', { ...SAVE, 'plx.trying': '{"good":2}' }); T('a part that froze the planner twice waits for his tap', await p.evaluate(() => !!document.querySelector('[data-mod="good"] .plx-sorry')));
  await p.click('[data-mod="good"] .wc-btn.soft'); await p.waitForTimeout(100); T('and works again after Try again', await p.evaluate(() => document.querySelector('[data-mod="good"]').textContent.includes('good is here') && !localStorage.getItem('plx.trying')));
  await p.click('[data-mod="boom"] .wc-btn.ghost'); T('Turn it off removes the broken one, Undo is offered', await p.evaluate(() => !document.querySelector('[data-mod="boom"]') && !!document.querySelector('#toast button')));
  const sec = await c.newPage(); await sec.goto(base + '/renaissance/plx/dev.html?panel=0'); await sec.waitForFunction(() => window.PLX_READY && window.PLX_READY()); const d = await sec.evaluate(() => [window.PLX_CHECK().map((x) => x.t), JSON.parse(localStorage.getItem('ren.planner.tasks')).length]); T('the workshop runs clean on its own data', d[0].length === 0 && d[1] > 20, d);
  T('and the real planner\'s data next to it is untouched', await p.evaluate((t) => localStorage.getItem('ren.planner.tasks') === t, TASKS)); await sec.close();
  man = { modules: 'broken' }; await p.goto('about:blank'); await p.goto(base + '/renaissance/planner.html'); await p.waitForFunction(() => window.PLANNER && window.OlyPlx); await p.waitForTimeout(200); T('a broken list of parts: the planner opens as always', await p.evaluate(() => document.querySelectorAll('#view .wc-row, #view .wc-rb').length > 0 && window.OlyPlx.parts().length === 0)); await c.close();
};
const A3 = async () => {     // a part with hours: the evening one takes no room in the morning
  man = { v: 1, modules: MAN.modules.filter((m) => ['good', 'late'].includes(m.id)).map((m) => (m.id === 'late' ? { ...m, fold: true, hours: [17, 3], page: false } : m)) };
  const { c, p } = await phone('', SAVE), at = () => p.evaluate(() => [...document.querySelectorAll('.plx-mod[data-mod="late"]')].filter((e) => e.offsetHeight).length);
  await p.goto('about:blank'); await p.clock.install({ time: '2026-12-28T16:58:00-05:00' }); await p.goto(base + '/renaissance/planner.html'); await p.waitForFunction(() => window.OlyPlx && window.OlyPlx.parts().length === 2 && window.SEEN && window.SEEN.good); const before = await at();
  await p.clock.fastForward(130000); await p.waitForTimeout(400); const after = await at(); T('a part with hours: not there at 4:58 PM, there at 5 PM without a redraw', before === 0 && after === 1, [before, after]);
  await p.evaluate(() => window.PLANNER.A.render()); T('and it stays after a redraw', (await at()) === 1);
  const chip = (days, n) => p.evaluate(([days, n]) => { localStorage.setItem('olympus.plx.host', JSON.stringify({ seen: ['good', 'late'] })); dispatchEvent(new StorageEvent('storage', { key: 'olympus.plx.host' })); const A = window.PLANNER.A, one = A.tasks[0]; while (A.tasks.length < n) A.tasks.push({ ...one, id: 'z' + A.tasks.length }); localStorage.setItem('plx.backup.at', String(Date.now() - days * 864e5)); A.go('more'); const t = document.querySelector('.plx-entry').textContent; A.go('daily'); return /Back up/.test(t); }, [days, n]);
  const few = await chip(20, 0), old = await chip(20, 12), fine = await chip(3, 12); T('a backup older than two weeks is asked for, a fresh one or a nearly empty plan is not', !few && old && !fine, [few, old, fine]);
  /* a nearly full phone: a restore that does not fit leaves everything as it was; one that fits can be undone whole */
  const full = await p.evaluate(() => {
    const L = localStorage, T = 'ren.planner.tasks', big = (n) => JSON.stringify({ n: 'x'.repeat(n) }), one = JSON.parse(L.getItem(T))[0], tasks = (n) => JSON.stringify([{ ...one, note: 'y'.repeat(n) }]), keys = [T, 'olympus.plx.aa', 'olympus.plx.bb'], now = () => keys.map((k) => L.getItem(k)).join('|');
    L.setItem(T, tasks(1e6)); L.setItem(keys[1], big(10)); L.setItem(keys[2], big(10)); window.PLANNER.UI && window.PLANNER.UI.load && window.PLANNER.UI.load(); let f = 0; try { for (;; f++) L.setItem('fill' + f, 'z'.repeat(1e5)); } catch (e) { /* full */ }
    const make = (a, b, c) => ({ ...window.OlyPlx.backup(), keys: { [T]: tasks(a), [keys[1]]: big(b), [keys[2]]: big(c) } }), before = now(), no = window.OlyPlx.restore(make(10, 9.5e5, 9.5e5)), same = now() === before, yes = window.OlyPlx.restore(make(10, 5e5, 3e5)), changed = now() !== before; document.querySelector('#toast button').click(); const back = keys.map((k) => (L.getItem(k) || '').length), want = before.split('|').map((x) => x.length); for (let i = 0; i < f; i++) L.removeItem('fill' + i); return { no: no.ok, same, yes: yes.ok, changed, back, want };
  }); T('a nearly full phone: a restore that does not fit changes nothing, one that fits is undone whole', full.no === false && full.same && full.yes && full.changed && eq(full.back.slice(1), full.want.slice(1)) && Math.abs(full.back[0] - full.want[0]) < 200, full);
  await p.evaluate(() => window.OlyPlx.go('x/parts')); await p.waitForSelector('[data-list] [data-id="late"]'); T('the list of parts says when it shows', /from 5:00 PM to 3:00 AM/.test(await p.textContent('[data-list] [data-id="late"]')), await p.textContent('[data-list] [data-id="late"]')); await c.close();
};
try { await A1(); await A2(); await A3(); } catch (e) { T('the run finished', false, String(e && e.stack)); }
await br.close(); srv.close(); console.log(`\n${good}/${good + bad.length} passed`); process.exit(bad.length ? 1 : 0);
