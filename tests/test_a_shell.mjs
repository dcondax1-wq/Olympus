// Deep Field shell (lane a-shell). Fast, no network: a small server of its own + made-up fixtures below (never published).
//   node tests/test_a_shell.mjs            all checks          SHOTS=/some/dir node tests/test_a_shell.mjs   also saves pictures
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public'), DIR = 'deepfield', require = createRequire(import.meta.url);
const { chromium } = (() => { try { return require('./_still.cjs'); } catch (e) { return require('/opt/node22/lib/node_modules/playwright'); } })();
const N = await import(`../tools/web_public/${DIR}/core/norm.js`);
let bad = 0; const ok = (name, c, why = '') => { if (!c) bad++; console.log((c ? '[PASS] ' : '[FAIL] ') + name + (c ? '' : '  ' + JSON.stringify(why))); };

// ------------------------------------------------------------------ made-up fixtures
const now = new Date().toISOString(), old = new Date(Date.now() - 5 * 36e5).toISOString(), EVIL = '<img src=x onerror="window.pwned=1">';
let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1, r2 = (x) => +x.toFixed(3);
const F = [['on_rng_atr', 'Overnight range', 'ATR', '09:30', 'overnight'], ['on_ret_atr', 'Overnight move', 'ATR', '09:30', 'overnight'], ['gap_atr', 'Opening gap', 'ATR', '09:30', 'open'], ['vxn_prev', 'VXN, last close', 'points', '00:00', 'volatility'], ['atr14_pct', 'ATR 14, percent', '%', '00:00', 'volatility'], ['ret5', '5-session move', '%', '00:00', 'prior'], ['ret20', '20-session move', '%', '00:00', 'prior'], ['ev_any', 'CPI, jobs or Fed day', '0/1', '00:00', 'calendar'], ['or30_ret_atr', 'First 30 minutes, move', 'ATR', '10:00', 'opening'], ['ret_atr', 'Cash session move', 'ATR', '16:00', 'outcome'], ['up', 'Closed above the open', '0/1', '16:00', 'outcome'], ['rth_rng_atr', 'Cash session range', 'ATR', '16:00', 'outcome']];
const rows = []; for (let d = Date.parse('2026-03-02'); rows.length < 212; d += 864e5) { const w = new Date(d).getUTCDay(); if (w && w < 6) { const m = r2(rnd()); rows.push([new Date(d).toISOString().slice(0, 10), r2(0.5 + rnd() / 3), r2(rnd() / 2), r2(rnd() / 4), r2(22 + 5 * rnd()), r2(2 + rnd()), r2(3 * rnd()), r2(6 * rnd()), rnd() > 0.8 ? 1 : 0, r2(rnd() / 4), m, m > 0 ? 1 : 0, r2(0.7 + rnd() / 3)]); } }
rows[rows.length - 1].splice(10, 3, null, null, null);
const spec = { where: [{ f: 'on_rng_atr', op: '>=', v: 0.6 }], outcome: { f: 'ret_atr', stat: 'mean' } }, res = (v, verdict, p) => ({ n: 77, base: { n: 211, val: 0.01 }, val: v, diff: v - 0.01, ci: [v - 0.1, v + 0.1], p, years: [{ y: 2025, n: 40, val: 0.1 }, { y: 2026, n: 37, val: -0.04 }], verdict });
const FIX = {
  features: { features: F.map(([id, label, unit, knownAt, group]) => ({ id, label, unit, knownAt, group, how: 'fixture', role: group === 'outcome' ? 'outcome' : 'context' })) }, sessions: { at: '2026-12-25 18:42 ET', cols: ['date', ...F.map((f) => f[0])], rows },
  status: { at: old, lastRun: old, state: 'running', counts: { experiments: 1234 }, running: ['FIXTURE a job from five hours ago'], next: ['FIXTURE next question'] },
  experiments: { total: 1234, items: [{ id: 'e1', q: 'FIXTURE wide nights: ' + EVIL, ...spec, result: res(0.12, 'holds up', 0.004), at: now }, { id: 'e2', q: 'FIXTURE a dead idea', ...spec, result: res(0.02, 'no edge', 0.61), at: old }] },
  strategies: { at: now, items: [{ id: 's1', name: 'FIXTURE night fade ' + EVIL, status: 'Rejected', why: 'Costs eat it', dna: { trigger: 'gap', exit: 'close' }, parents: [], children: ['s2'], stats: { n: 210, pf: 0.92, win: 0.47, net: -1200 }, equity: [0, 3, 1, -4, -2], dd: -7, by: { year: { 2025: { n: 100, net: -300 }, 2026: { n: 110, net: -900 } } }, skeptic: { weakest: 'small sample' } }, { id: 's2', name: 'FIXTURE child', status: 'Promising', why: 'Both halves up', dna: ['gap', 'calm'], parents: ['s1'], children: [], stats: { n: 90, pf: 1.3, win: 55 }, equity: [0, 1, 2, 4], by: {} }] },
  journal: { items: [{ at: now, kind: 'rejected', title: 'FIXTURE night fade rejected', text: 'Costs eat it', ref: 's1' }] }, queue: { items: [{ q: 'FIXTURE does volume matter', why: 'follow-up', priority: 0.8, ...spec }] }, briefing: { at: now, session: '2026-12-28', headline: 'FIXTURE quiet night', lines: [{ id: 'range', label: 'Expected range', text: 'FIXTURE range line', kind: 'estimate', source: 'fixture' }, { id: 'vol', label: 'Volatility', text: 'FIXTURE vol line', kind: 'recorded' }], gaps: ['FIXTURE gap'] },
  unknown: { at: now, items: [{ id: 'k', text: 'FIXTURE known story', status: 'confirmed pattern', why: 'arithmetic' }, { id: 'w', text: 'FIXTURE faded thing', status: 'unconfirmed' }] },
  regimes: { states: [{ id: 2, name: 'FIXTURE calm drift', line: 'FIXTURE small days' }], current: { state: 2, name: 'FIXTURE calm drift', odds: [0.1, 0.1, 0.8], after: '2026-12-22' } }, datacenter: { at: now, sets: [{ name: 'FIXTURE NQ 5m', rows: 1000, from: '2021-10-18', to: '2026-12-24', gaps: 2, status: 'good' }] },
};

// ------------------------------------------------------------------ pure parts
const T = { rows, cols: FIX.sessions.cols, has: (i) => FIX.sessions.cols.includes(i), get: (r, i) => r[FIX.sessions.cols.indexOf(i)] ?? null, feature: (i) => FIX.features.features.find((f) => f.id === i), col: (i) => rows.map((r) => r[FIX.sessions.cols.indexOf(i)]) };
ok('a question reads as plain words', N.words(spec, T) === 'When overnight range is at least 0.60 ATR, what is the average cash session move?', N.words(spec, T));
ok('matching days all meet the condition', N.match(T, spec.where).length > 10 && N.match(T, spec.where).every((r) => r[1] >= 0.6));
ok('a condition known after the outcome starts is called out', /10:00/.test(N.overlap(T, { where: [{ f: 'or30_ret_atr' }], outcome: { f: 'ret_atr' } })) && !N.overlap(T, spec));
{ const day = rows[170][0], a = N.near({ ...T, has: (i) => T.has(i) }, day, 8), cut = { ...T, rows: rows.slice(0, 171) }, b = N.near(cut, day, 8); ok('similar days never use the future', a.length === 8 && a.every((x) => x.day < day) && JSON.stringify(a.map((x) => x.day)) === JSON.stringify(b.map((x) => x.day)), a.map((x) => x.day)); }
ok('an experiment row without a result does not break', N.exp({ id: 'x' }).res.val === undefined && N.exp(null) === null);

// ------------------------------------------------------------------ the real page in a browser
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2' }; let mode = 'fix';
const srv = createServer(async (q, s) => { const u = decodeURIComponent(q.url.split('?')[0]), m = new RegExp(`^/${DIR}/data/(\\w+)\\.json$`).exec(u); if (m) { const j = mode === 'fix' && FIX[m[1]]; s.writeHead(j ? 200 : 404, { 'content-type': 'application/json' }); s.end(j ? JSON.stringify(j) : ''); return; } try { const f = path.join(WEB, u.endsWith('/') ? u + 'index.html' : u); if (!f.startsWith(WEB)) throw 0; const b = await readFile(f); s.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream' }); s.end(b); } catch (e) { s.writeHead(404); s.end(); } });
await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const URL0 = `http://127.0.0.1:${srv.address().port}/${DIR}/`, b = await chromium.launch();
const open = async (w, h, scheme) => { const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: w < 500 ? 2 : 1, isMobile: w < 500, hasTouch: w < 500, reducedMotion: 'reduce' }); await c.route((u) => u.hostname !== '127.0.0.1', (r) => r.abort()); await c.addInitScript((s) => { try { localStorage.setItem('ren.theme', s); } catch (e) { /* */ } }, scheme); const p = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(e.message)); p.go = async (r) => { await p.evaluate((x) => { location.hash = x; }, '#/' + r); await p.waitForTimeout(450); }; await p.goto(URL0); await p.waitForTimeout(1300); return p; };
const wide = async (p) => p.evaluate(() => { const v = document.querySelector('#view'); return Math.max(v.scrollWidth - v.clientWidth, document.documentElement.scrollWidth - innerWidth); });
const IDS = ['command', 'analyst', 'lab', 'lab?tab=ask', 'lab?tab=queue', 'lab/e1', 'library', 'library/s1', 'evolution', 'skeptic', 'market', 'memory', 'replay', 'unknown', 'graph', 'journal', 'inbox', 'datacenter', 'settings'], OWN = /^(command|lab|library|datacenter|settings)/;
async function walk(w, h, scheme) {
  const p = await open(w, h, scheme), side = [], small = [], empty = [];
  for (const id of IDS) { await p.go(id); if (await wide(p) > 0) side.push(id); if ((await p.innerText('#view')).trim().length < 20) empty.push(id);
    if (w < 500 && OWN.test(id)) small.push(...await p.evaluate((i) => [...document.querySelectorAll('#app button, #app a, #app select, #app input:not([type=file])')].filter((e) => e.offsetParent && !e.closest('.credit,.row-m')).map((e) => [e, e.getBoundingClientRect()]).filter(([, r]) => r.height > 0 && r.height < 39.5).map(([e, r]) => i + ' ' + (e.className || e.tagName) + ' ' + Math.round(r.height)), id));
    if (process.env.SHOTS) await p.screenshot({ path: `${process.env.SHOTS}/fix_${id.replace(/\W/g, '_')}_${scheme}_${w}.png` }); }
  ok(`${w}px ${scheme}: every page opens, no script error`, !p.errs.length && !empty.length, [p.errs, empty]); ok(`${w}px ${scheme}: no sideways scroll`, !side.length, side); if (w < 500) ok('phone: nothing to tap is too small', !small.length, [...new Set(small)].slice(0, 9)); return p;
}
const [desk, phone] = await Promise.all([walk(1440, 900, 'dark'), walk(402, 874, 'light')]);
await desk.go('command'); await desk.waitForTimeout(700); const t = await desk.innerText('#view'), top = await desk.innerText('.top');
ok('real NQ bars reach the chart', /\d\d,\d{3}\.\d\d/.test(top) && await desk.locator('.nqc-canvas canvas').count() > 0, top);
const calm = await open(1440, 900, 'dark'); await calm.waitForTimeout(400);
ok('an old "running" file is not shown as running', /Idle/.test(await calm.innerText('.top')) && !/Engine\s+Running/.test(top) && !/a job from five hours ago/.test(t), top);
ok('Command Center shows findings, briefing, regime, changes', /wide nights/.test(t) && /quiet night/.test(t) && /calm drift/.test(t) && /night fade rejected/.test(t) && /1,234/.test(t));
ok('a pattern with a known reason, or one that faded, is not called a discovery', !/known story|faded thing/.test(t)); ok('the briefing says what is missing and what kind of fact each line is', /range line/.test(t) && /estimate/.test(t) && await desk.locator('.cc-brief li', { hasText: 'FIXTURE gap' }).count() === 1);
ok('on screen it is called Deep Field', /Deep Field/.test(await desk.innerText('.side')) && await desk.title() === 'Deep Field', await desk.title());
ok('text from files is never markup', !(await desk.evaluate(() => window.pwned)) && !(await phone.evaluate(() => window.pwned)));
await desk.keyboard.press('g'); await desk.keyboard.press('s'); await desk.waitForTimeout(300); ok('g then s opens the library', /#\/library/.test(desk.url()), desk.url());
await desk.keyboard.press('Control+k'); await desk.waitForTimeout(200); await desk.keyboard.type('dead idea'); await desk.keyboard.press('Enter'); await desk.waitForTimeout(400); ok('Ctrl K finds an experiment', /#\/lab\/e2/.test(desk.url()), desk.url());
await desk.keyboard.press('/'); await desk.keyboard.type('what precedes a big move'); await desk.keyboard.press('Enter'); await desk.waitForTimeout(300); ok('the ask bar opens the analyst with the question', /#\/analyst\?q=what%20precedes/.test(desk.url()), desk.url());
await phone.locator('.tabs button').click(); await phone.waitForTimeout(300); ok('the phone menu lists all 15 pages', await phone.locator('.sheet a[data-id]').count() === 15); await phone.locator('.sheet a[data-id=settings]').click(); await phone.waitForTimeout(400); ok('a menu page opens and the menu closes', /Appearance/.test(await phone.innerText('#view')) && !(await phone.locator('dialog').count()));
mode = 'none'; { const p = await open(402, 874, 'dark'); const s = await p.innerText('#view'); ok('no research files: calm waiting states, no made-up number', /No discoveries yet/.test(s) && /Nothing has run yet/.test(s) && /Not connected/.test(await p.innerText('.top')) && !p.errs.length, [p.errs, s.slice(0, 300)]); }
await b.close(); srv.close(); console.log(bad ? `\n${bad} failed` : '\nall passed'); process.exit(bad ? 1 : 0);
