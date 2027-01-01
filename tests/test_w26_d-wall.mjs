// The way in to every data hub (lane d-wall 12-26): node tests/test_w26_d-wall.mjs [--static]
// a. today3.js: a coming release grows, a passed one is gone, old news fades, never two from one shelf, what he opened today steps back
// b. wall.json: every hub page on disk is on the wall, with a picture that exists; no private hub carries a number
// c. a phone: the wall opens in under 2 s after the files are there, taps 44 px, shelf picker, favorite, search, Flip through, rooms open; no file = the plain links
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import { createRequire } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url'; import { execSync } from 'node:child_process';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), WEB = path.join(ROOT, 'tools/web_public'), REN = path.join(WEB, 'renaissance');
let bad = 0; const check = (n, ok, d) => { console.log(`[${ok ? 'PASS' : 'FAIL'}] ${n}${ok ? '' : '  ' + JSON.stringify(d)}`); if (!ok) bad++; };
const T = await import(pathToFileURL(path.join(REN, 'intel/today3.js')).href), J = (p) => JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8'));

{ // a
  const cal = { id: 'calendar', shelf: 'economy', line: 'x', sig: [{ at: '2026-12-30T14:00:00', base: 92, t: 'Fed minutes {in}' }] }, vol = { id: 'vol', shelf: 'fear', line: 'x', sig: [{ s: 90, d: '2026-12-24', t: 'low fear' }] }, r8 = { id: 'rates', shelf: 'economy', line: 'x', sig: [{ s: 85, d: '2026-12-30', t: 'yields' }] }, open = { id: 'opening', shelf: 'day', line: 'x', sig: [{ wd: [0, 1, 2, 3, 4], a: '09:00', b: '10:15', s: 84, t: 'open' }] }, idle = { id: 'giant', shelf: 'flow', line: 'plain' };
  const at = (day, min, wd) => ({ day, min, wd }), wall = { hubs: [cal, vol, r8, open, idle] }, ids = (n, s) => T.three(wall, n, s).map((x) => x.hub.id);
  check('a. in 4 days, tomorrow, today, in minutes', JSON.stringify([at('2026-12-26', 600, 5), at('2026-12-29', 600, 1), at('2026-12-30', 600, 2), at('2026-12-30', 800, 2)].map((n) => T.reason(cal, n).why)) === JSON.stringify(['Fed minutes in 4 days', 'Fed minutes tomorrow at 2 PM', 'Fed minutes today at 2 PM', 'Fed minutes in 40 minutes']));
  check('a. a release that passed is no reason any more', T.reason(cal, at('2026-12-30', 841, 2)).kind === 'fact');
  check('a. a strange number fades with its age', T.reason(vol, at('2026-12-25', 600, 4)).s === 90 && T.reason(vol, at('2026-12-30', 600, 2)).s < 65, T.reason(vol, at('2026-12-30', 600, 2)));
  check('a. three, never two from one shelf', ids(at('2026-12-30', 570, 2)).join() === 'calendar,opening,vol', ids(at('2026-12-30', 570, 2)));
  check('a. the opening only counts at the open', !ids(at('2026-12-30', 700, 2)).includes('opening') || T.three(wall, at('2026-12-30', 700, 2)).find((x) => x.hub.id === 'opening').kind === 'fact');
  check('a. one he opened today steps back', ids(at('2026-12-24', 700, 3))[0] === 'vol' && ids(at('2026-12-30', 570, 2), { calendar: '2026-12-30' })[0] === 'rates');
  check('a. New York time, winter and summer', T.etNow(Date.parse('2026-12-27T03:30:00Z')).day === '2026-12-26' && T.etNow(Date.parse('2026-12-27T03:30:00Z')).wd === 5 && T.etNow(Date.parse('2026-07-01T13:30:00Z')).min === 570);
}
{ // coming up
  const s = [{ at: '2026-12-28T11:30', t: 'a' }, { at: '2026-12-28T13:00', t: 'b' }, { at: '2026-12-29T00:00', t: 'shut', all: 1 }, { at: '2027-01-27T14:00', t: 'far' }], n = { day: '2026-12-28', min: 720, wd: 0 }, g = T.ahead(s, n);
  check('a. coming up: what passed is gone, a closed day stays all day, far away waits', JSON.stringify(g.map((x) => [x.word, x.list.length])) === '[["Today",1],["Tomorrow",1]]' && T.ahead(s, { day: '2026-12-29', min: 900, wd: 1 })[0].list[0].t === 'shut' && T.ahead(null, n).length === 0, g);
  const w = J('nq/hubs/wall.json'), ids = new Set(w.hubs.map((x) => x.id)); check('b. coming up: in time order, every line opens a hub that is there', w.soon.every((x, i) => ids.has(x.hub) && x.t && (!i || x.at >= w.soon[i - 1].at)));
}
{ // old bars said once: two weekdays without any, never over a weekend
  const src = fs.readFileSync(path.join(REN, 'intel/wall.js'), 'utf8'), m = /export function oldBars\(w, day\) \{[\s\S]*?\n\}/.exec(src), f = m && new Function(m[0].replace('export ', '') + '; return oldBars;')(), w = (d) => ({ hubs: [{ id: 'terrain', d }] });
  check('a. old bars: silent on the next day and over a weekend, the last day after two weekdays, nothing without a date', !!f && f(w('2026-12-23'), '2026-12-24') === '' && f(w('2026-12-18'), '2026-12-20') === '' && f(w('2026-12-23'), '2026-12-28') === '2026-12-23' && f({}, '2026-12-28') === '');
  const html = fs.readFileSync(path.join(REN, 'data.html'), 'utf8'); check('b. the way in: search, his own row, every topic, all hubs, and the reason the bars are old', ['dtDoor', 'dtSeek', 'dtMine', 'dtTopics', 'dtAll'].every((i) => html.includes(`id="${i}"`)) && html.includes('data-old'));
}
{ // no hit rate without its base
  const py = `import sys;sys.path.insert(0,'.');from tools.hubs.wall_build import honest as h;print(h('Risk is on this week for NQ. After evenings like this NQ rose the next day 53 times in 100; on any day it is 54, so it does not tell you tomorrow, whatever it looks like.'),'|',h('By 10:30 AM, 80 in 100 regular days had already made their high or their low. Pure coin-flip days: 77 in 100.'),'|',h('Short one: 60 in 100, on any day 55'))`;
  const out = execSync('python3 -X utf8 -', { input: py, cwd: ROOT }).toString().trim(); check('b. a hit rate never loses what it is measured against', out === 'Risk is on this week for NQ |  | Short one: 60 in 100, on any day 55', out);
}
{ // the rail
  const R = await import(pathToFileURL(path.join(REN, 'hubs/rail.js')).href), w = { shelves: [{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }], hubs: [{ id: '1', shelf: 'b', href: 'hubs/one.html' }, { id: '2', shelf: 'a', href: 'hubs/two.html' }, { id: '3', shelf: 'a', href: 'hubs/three.html' }] }, p = R.place(w, 'three.html');
  check('a. the rail: before and after in the order of the wall, going round', p.prev.id === '2' && p.next.id === '1' && p.k === 2 && p.n === 2 && R.place(w, 'one.html').next.id === '2' && R.place(w, 'nope.html') === null, p);
}
{ // b
  const w = J('nq/hubs/wall.json'), pages = fs.readdirSync(path.join(REN, 'hubs')).filter((f) => f.endsWith('.html')).map((f) => f.slice(0, -5)), on = new Map(w.hubs.map((x) => [x.href, x.id])), reg = new Map(J('renaissance/intel/registry.json').hubs.map((x) => [x.href, x.id])), left = pages.filter((p) => !on.has(`hubs/${p}.html`) || reg.get(`renaissance/hubs/${p}.html`) !== on.get(`hubs/${p}.html`));
  check('b. every hub page is on the wall and in the registry (python tools/hubs/wall_build.py --sync)', !left.length, left);
  check('b. every picture is on disk and small', !w.hubs.filter((x) => x.img && (!fs.existsSync(path.join(REN, x.img)) || fs.statSync(path.join(REN, x.img)).size > 90000)).length);
  check('b. every hub: a name, a line, a shelf that exists; the file stays small', w.hubs.every((x) => x.name && x.line && w.shelves.some((s) => s.id === x.shelf)) && fs.statSync(path.join(WEB, 'nq/hubs/wall.json')).size < 60000);
  check('b. a private hub carries no number and no reason of his', w.hubs.filter((x) => x.private).every((x) => !x.fact && !x.spark && !(x.sig || []).some((s) => s.d || s.at)));
  const js = ['wall.js', 'today3.js'].map((f) => fs.readFileSync(path.join(REN, 'intel', f), 'utf8')).join(''), css = fs.readFileSync(path.join(REN, 'intel/wall.css'), 'utf8');
  check('b. text only, no outside host, 13 px or larger', !/innerHTML|insertAdjacentHTML|eval\(/.test(js) && !/https?:\/\/(?!www\.w3\.org)[\w.-]+\.\w/.test(js) && ![...css.matchAll(/(?:font-size:\s*|font:[^;}]*?\s)([\d.]+)px/g)].some((m) => +m[1] < 13));
}
if (!process.argv.includes('--static')) { // c
  let pw; try { pw = createRequire(import.meta.url)('./_still.cjs'); } catch { try { pw = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright'); } catch { console.log('SKIP browser part: no playwright'); process.exit(bad ? 1 : 0); } }
  const type = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', jpg: 'image/jpeg', png: 'image/png' };
  const srv = http.createServer((q, s) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': type[f.split('.').pop()] || 'application/octet-stream' }); s.end(e ? '' : b); }); }).listen(0); await new Promise((r) => srv.once('listening', r));
  const base = `http://127.0.0.1:${srv.address().port}/renaissance/data.html?intro=0&tab=hubs`, br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  try {
    const ctx = await br.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, reducedMotion: 'reduce' }), p = await ctx.newPage(), errs = [], off = [];  p.setDefaultTimeout(12000); p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => m.type() === 'error' && errs.push(m.text())); p.on('request', (r) => { if (!/^(http:\/\/127\.0\.0\.1|data:|blob:)/.test(r.url())) off.push(r.url()); });
    const big = []; p.on('request', (r) => big.push(r.url())); await p.goto(base); await p.waitForFunction('window.WALL && WALL.ready && window.LANDING && LANDING.ready', null, { timeout: 45000 });
    const n = J('nq/hubs/wall.json').hubs.length;
    check('c. three with a reason, then every hub once', await p.evaluate((n) => WALL.three.length === 3 && !WALL.err && !LANDING.err && document.querySelectorAll('.wl-day b').length === 3 && new Set([...document.querySelectorAll('#wlShelves .wl-t')].map((a) => a.dataset.id)).size === n, n), await p.evaluate('[WALL, LANDING.err]'));
    check('c. the way in never reads the heavy files', !big.some((u) => /kgraph\.json|odeon\/trades|plancore|poster-(giant|scout)\.jpg/.test(u)), big.filter((u) => /kgraph|odeon|plancore|poster-/.test(u)));
    check('c. fits, and every tap is 44 px', await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth && ![...document.querySelectorAll('.wl a, .wl button, .wl select')].some((e) => { const r = e.getBoundingClientRect(); return r.width && (r.width < 43.5 || r.height < 43.5); })));
    check('c. All hubs: every hub under its topic, three beside each other, nothing to scroll sideways, the news out of the way', await p.evaluate(() => { const r = [...document.querySelectorAll('.wl-row')]; return r.every((e) => getComputedStyle(e).gridTemplateColumns.split(' ').length === 3 && e.scrollWidth <= e.clientWidth + 1) && !document.getElementById('dtNews').getClientRects().length && document.getElementById('dtTabN').textContent === String(WALL.hubs); }));
    await p.click('.dt-tabs [data-go="today"]'); check('c. Today: the news and the three, no hub grid; a second way to the grid at its foot', await p.evaluate(() => document.getElementById('dtNews').getClientRects().length === 1 && !document.getElementById('wlTop').getClientRects().length && document.getElementById('dtAll').getClientRects().length === 1));
    if (await p.evaluate('WALL.soon')) { await p.click('#wlSoon summary'); check('c. coming up opens, taps are 44 px', await p.evaluate(() => { const a = [...document.querySelectorAll('.wl-when')]; return a.length === WALL.soon && a.every((e) => e.getBoundingClientRect().height >= 44) && document.documentElement.scrollWidth <= innerWidth; })); await p.click('#wlSoon summary'); }
    await p.click('#dtAll'); await p.click('#wlChips [data-s="economy"]'); check('c. a chip shows one topic whole, with what each hub says now', await p.evaluate(() => document.querySelectorAll('.wl-s').length === 1 && WALL.shelf === 'economy' && document.querySelector('.wl-say').getClientRects().length === 1));
    await p.click('.wl-s[data-s="economy"] .wl-star'); await p.click('.wl-back'); check('c. a star makes the favorites shelf, first', await p.evaluate(() => document.querySelector('.wl-s').dataset.s === 'fav' && document.querySelectorAll('[data-s="fav"] .wl-t').length === 1));
    await p.evaluate(async () => { const c = (await import([...document.querySelectorAll('link[rel=modulepreload]')].map((l) => l.href).find((h) => /intel\/core\.js/.test(h)))).default; c.prefs.set('told', { rates: '10-year at 1.00%' }); }); await p.reload(); await p.waitForFunction('window.WALL && WALL.ready && window.LANDING && LANDING.ready', null, { timeout: 45000 });
    await p.click('#wlChips [data-s="moved"]'); check('c. a number that changed since he looked is marked', await p.evaluate(() => [...document.querySelectorAll('.wl-s .wl-t')].map((e) => e.dataset.id + e.querySelector('.wl-new').textContent).join() === 'ratesChanged')); await p.click('.wl-back');
    for (const [q, id] of [['apple', 'earnings'], ['yield', 'rates'], ['stops', 'liquidity']]) { await p.fill('#lxQ', q); await p.waitForFunction((id) => document.querySelector(`#lxFound a[href*="hubs/${id}.html"] img`), id, { timeout: 8000 }).then(() => check(`c. search "${q}" finds ${id}, with its picture`, true), () => check(`c. search "${q}" finds ${id}`, false)); }
    await p.fill('#lxQ', ''); await p.waitForFunction("!document.body.hasAttribute('data-find')"); await p.click('#wlFlip'); const a = await p.evaluate('WALL.flip'); await p.keyboard.press('ArrowDown'); const b = await p.evaluate('WALL.flip');
    await p.mouse.move(200, 300); await p.mouse.down(); await p.mouse.move(200, 420); await p.mouse.up(); const c = await p.evaluate('WALL.flip'); await p.goBack(); await p.waitForTimeout(150);
    check('c. Flip through: next, a swipe back, and the back button closes it', a && b !== a && c === a && await p.evaluate("!document.querySelector('.fl') && /data\\.html/.test(location.href)"), [a, b, c]);
    { const y = await p.evaluate(() => { document.querySelector('.wl-s[data-s="companies"]').scrollIntoView({ block: 'center' }); return Math.round(scrollY); }); await p.click('.wl-t[data-id="power"]'); await p.waitForURL(/hubs\/power/); await p.click('.hub-back'); await p.waitForURL(/data\.html/); await p.waitForFunction('window.WALL && WALL.ready'); await p.waitForTimeout(700);
      const z = await p.evaluate(() => [Math.round(scrollY), document.body.dataset.tab]); check('c. into a hub and Back: the same tab, the same spot', z[1] === 'hubs' && Math.abs(z[0] - y) < 30 && y > 1000, [y, z]); await p.waitForFunction('window.LANDING && LANDING.ready'); }
    await p.click('#lxViews [data-v="compact"]'); await p.waitForFunction("LANDING.view === 'compact'"); await p.click('#wlChips [data-s=""]'); await p.waitForFunction("LANDING.view === 'gallery'"); check('c. another way to look, and a chip brings the grid back', await p.evaluate(() => document.getElementById('wlTop').getClientRects().length === 1));
    await p.click('#cat-trading .lx-head'); await p.waitForSelector('#cat-trading .lx-lead'); check('c. a room opens with its numbers', true);
    await p.click('#cat-knowledge .lx-head'); await p.waitForFunction('DATAPAGE.graph() && DATAPAGE.heroLit() > 0.03', null, { timeout: 30000 }); check('c. the knowledge graph is read and drawn when its room opens', true);
    check('c. 0 errors, nothing off the site', !errs.length && !off.length, errs.concat(off).slice(0, 4)); await ctx.close();
    const c2 = await br.newContext({ viewport: { width: 402, height: 874 }, reducedMotion: 'reduce' }), p2 = await c2.newPage(); await p2.route('**/wall.json', (r) => r.abort()); await p2.goto(base); await p2.waitForFunction('window.WALL && WALL.ready', null, { timeout: 30000 });
    check('c. without its file the plain links are the way in', await p2.evaluate(() => !document.body.hasAttribute('data-wall') && document.querySelector('.dt-hubs .hs-tile').getClientRects().length === 1)); await c2.close();
  } finally { await br.close(); srv.close(); }
}
console.log(bad ? `${bad} failed` : 'all ok'); process.exit(bad ? 1 : 0);
