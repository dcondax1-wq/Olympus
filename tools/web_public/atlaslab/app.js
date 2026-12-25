// ATLAS Research: the shell. Sidebar on a wide screen, a bottom bar + menu on the phone, top bar (New York time, engine, data, NQ), router, ask bar,
// command palette, keyboard shortcuts.
//
// PAGE CONTRACT (every file in pages/):
//   export default { id, title, mount(el, ctx), unmount() }          mount may be async; el is an empty <div class="page p-<id>">
//   ctx.store    core/store.js   data(name), meta, on, emit, get, set, table(), visit, fmt
//   ctx.ui       core/ui.js      h, panel, stat, tag, table, spark, waiting, fmt, verdict ...
//   ctx.chart    core/chart.js   nq(el, opts), line(el, series, opts), bars(...)
//   ctx.feed     core/feed.js    the NQ bars this site already has (delayed 10+ min or the last session)
//   ctx.exp      core/exp.js     await ctx.exp() -> that module, or null while the file is missing
//   ctx.go(hash)                 go('#/library/abc') or go('library/abc')
//   ctx.ask(text)                opens the analyst with that question
//   ctx.path / ctx.query         '#/library/abc?tab=x' -> path ['abc'], query {tab:'x'}
//   ctx.off(fn)                  fn runs when the page is left (unsubscribe, timers, charts)
// Optional: update(ctx) is called instead of a new mount when only path / query changed on the same page.
import * as store from './core/store.js';
import * as ui from './core/ui.js';
import * as chart from './core/chart.js';
import * as feed from './core/feed.js';

const { h, icon, fmt, fill } = ui;
const V = '1';
export const PAGES = [
  ['Desk', [['command', 'Command Center', 'c'], ['analyst', 'Analyst', 'a'], ['lab', 'Research Lab', 'l']]],
  ['Strategies', [['library', 'Strategy Library', 's'], ['evolution', 'Strategy Evolution', 'e'], ['skeptic', 'The Skeptic', 'k']]],
  ['Market', [['market', 'Market Intelligence', 'm'], ['memory', 'Historical Memory', 'h'], ['replay', 'Market Replay', 'r'], ['unknown', 'The Unknown', 'u']]],
  ['Knowledge', [['graph', 'Knowledge Graph', 'g'], ['journal', 'Research Journal', 'j'], ['inbox', 'Research Inbox', 'i']]],
  ['System', [['datacenter', 'Data Center', 'd'], ['settings', 'Settings', ',']]],
];
const FLAT = PAGES.flatMap((g) => g[1]), TITLE = Object.fromEntries(FLAT.map((p) => [p[0], p[1]]));
const $ = (s, r = document) => r.querySelector(s);
const reduced = matchMedia('(prefers-reduced-motion: reduce)');

// ------------------------------------------------------------------ the frame
const link = (id, name, key) => h('a.nav', { href: '#/' + id, 'data-id': id, title: `${name}  (g ${key})` }, icon(id), h('span', name));
const MARK = () => { const s = h('svg', { viewBox: '0 0 28 28', width: 26, height: 26, 'aria-hidden': 'true' }); s.classList.add('mark');
  s.append(h('path', { d: 'M4 23.5L14 4l10 19.5', fill: 'none', stroke: 'currentColor', 'stroke-width': 1.8, 'stroke-linejoin': 'round' }), h('path', { d: 'M8.2 18.5c2.4-3.6 4-1 5.8-3s2.600-4.200 4.200-3.400', fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.8, 'stroke-linecap': 'round' }), h('circle', { cx: 18.4, cy: 12.200, r: 1.700, fill: 'var(--accent)' })); return s; };

const view = h('main#view', { tabindex: -1 });
const crumbs = h('div.crumb');
const clock = h('b.num'), session = h('span'), engine = h('button.pill', { type: 'button', onclick: () => go('datacenter') }), dataPill = h('button.pill', { type: 'button', onclick: () => go('datacenter') }), tape = h('button.tape', { type: 'button', title: 'NQ futures', onclick: () => go('command') });
const askIn = h('input', { type: 'text', id: 'ask-in', autocomplete: 'off', enterkeyhint: 'send', placeholder: 'Ask anything about NQ', 'aria-label': 'Ask the analyst about NQ' });
const askBar = h('form.ask', { onsubmit: (e) => { e.preventDefault(); const t = askIn.value.trim(); if (t) { askIn.value = ''; askIn.blur(); ask(t); } } }, icon('analyst'), askIn, h('kbd.wide', '/'), h('button.ask-go', { type: 'submit', 'aria-label': 'Ask' }, icon('send')));
const side = h('nav.side', { 'aria-label': 'Pages' }, h('a.brand', { href: '#/command' }, MARK(), h('span', h('b', 'ATLAS'), h('small', 'Research'))),
  h('div.side-l', PAGES.map(([g, ps]) => h('div.side-g', h('p', g), ps.map((p) => link(...p))))),
  h('div.side-f', h('a.nav', { href: '../renaissance/home.html' }, icon('back'), h('span', 'Olympus')), h('button.nav.fold', { type: 'button', title: 'Fold the menu  ([)', onclick: () => foldSide() }, icon('side'), h('span', 'Fold'))));
const top = h('header.top', h('a.brand.narrow', { href: '#/command', 'aria-label': 'ATLAS Research, Command Center' }, MARK(), h('b', 'ATLAS')), crumbs, tape, h('div.top-r', engine, dataPill, h('div.clock', clock, session), h('button.sq.wide', { type: 'button', 'aria-label': 'Find anything', title: 'Find anything  (Ctrl K)', onclick: () => palette() }, icon('search')), h('span.slot', { 'data-theme-slot': '' })));
const TAB = [['command', 'Desk'], ['lab', 'Lab'], ['analyst', 'Ask'], ['library', 'Library']];
const tabs = h('nav.tabs', { 'aria-label': 'Main pages' }, TAB.map(([id, n]) => h('a', { href: '#/' + id, 'data-id': id }, icon(id, 22), h('span', n))), h('button', { type: 'button', 'data-id': 'menu', 'aria-haspopup': 'dialog', onclick: () => menu() }, icon('menu', 22), h('span', 'Menu')));
$('#app').replaceChildren(side, h('div.work', top, view, askBar), tabs);

function foldSide(v) { const f = v == null ? !document.body.classList.contains('folded') : v; document.body.classList.toggle('folded', f); if (v == null) store.set('folded', f); }
foldSide(!!store.get('folded', innerWidth < 1180));

// ------------------------------------------------------------------ dialogs (menu, palette, shortcuts): one at a time, Escape closes
let dlg = null;
function dialog(cls, label, ...body) {
  close(); const d = h('dialog.dlg.' + cls, { 'aria-label': label, onclick: (e) => { if (e.target === d) close(); }, onclose: () => { d.remove(); if (dlg === d) dlg = null; } }, h('div.dlg-b', body));
  document.body.append(d); dlg = d; d.showModal(); return d;
}
function close() { if (dlg) { const d = dlg; dlg = null; d.close(); d.remove(); } }
function menu() {
  dialog('sheet', 'All pages', h('header.dlg-h', h('h2', 'All pages'), h('button.sq', { type: 'button', 'aria-label': 'Close', onclick: close }, icon('close'))),
    h('label.sheet-f', icon('search'), h('input', { type: 'search', placeholder: 'Find a page, strategy or experiment', onfocus: () => palette() })),
    PAGES.map(([g, ps]) => h('section', h('p.eyebrow', g), h('div.sheet-g', ps.map(([id, n]) => { const a = link(id, n, ''); a.removeAttribute('title'); a.addEventListener('click', close); if (id === cur.id) a.setAttribute('aria-current', 'page'); return a; })))),
    h('a.nav.out', { href: '../renaissance/home.html' }, icon('back'), h('span', 'Back to Olympus')));
}
async function palette() {
  const list = h('div.pal-l', { role: 'listbox' }), inp = h('input', { type: 'text', placeholder: 'Page, strategy, experiment, or a question', 'aria-label': 'Find anything', autocomplete: 'off' });
  let all = FLAT.map(([id, n, k]) => ({ ic: id, n, s: 'g ' + k, go: () => go(id) })), hits = [], at = 0;
  const draw = () => {
    const q = inp.value.trim().toLowerCase(), words = q.split(/\s+/).filter(Boolean);
    hits = all.filter((x) => words.every((w) => (x.n + ' ' + (x.more || '')).toLowerCase().includes(w))).slice(0, 40);
    if (q) hits.push({ ic: 'analyst', n: 'Ask: ' + inp.value.trim(), s: 'analyst', go: () => ask(inp.value.trim()) });
    at = Math.min(at, hits.length - 1);
    fill(list, hits.map((x, i) => h('button.pal-i' + (i === at ? '.on' : ''), { type: 'button', role: 'option', 'aria-selected': String(i === at), onclick: () => { close(); x.go(); } }, icon(x.ic, 16), h('span', x.n), h('small', x.s))));
    const on = $('.on', list); if (on) on.scrollIntoView({ block: 'nearest' });
  };
  inp.addEventListener('input', () => { at = 0; draw(); });
  dialog('pal', 'Find anything', h('label.pal-f', icon('search'), inp), list); inp.focus(); draw();
  inp.addEventListener('keydown', (e) => { if (e.key === 'ArrowDown') at = Math.min(at + 1, hits.length - 1); else if (e.key === 'ArrowUp') at = Math.max(at - 1, 0); else if (e.key === 'Enter') { e.preventDefault(); const x = hits[at]; if (x) { const f = x.go; f && setTimeout(f); close(); } return; } else return; e.preventDefault(); draw(); });
  const [S, X] = await Promise.all([store.data('strategies'), store.data('experiments')]);
  all = all.concat(((S && S.items) || []).map((x) => ({ ic: 'library', n: x.name || x.id, s: x.status || 'strategy', more: x.id, go: () => go('library/' + encodeURIComponent(x.id)) })), ((X && X.items) || []).map((x) => ({ ic: 'lab', n: x.q || x.id, s: 'experiment', more: x.id, go: () => go('lab/' + encodeURIComponent(x.id)) })));
  if (dlg) draw();
}
function shortcuts() {
  const K = [['/', 'Ask a question'], ['Ctrl K', 'Find anything'], ['[', 'Fold the menu'], ['f', 'Chart full screen'], ['1 to 5', 'Chart timeframe'], ['t', 'Light or dark'], ['Esc', 'Close'], ...FLAT.map((p) => ['g ' + p[2], p[1]])];
  dialog('keys', 'Keyboard shortcuts', h('header.dlg-h', h('h2', 'Keyboard shortcuts'), h('button.sq', { type: 'button', 'aria-label': 'Close', onclick: close }, icon('close'))), h('div.keys-g', K.map(([k, n]) => h('div', h('span', n), k.split(' ').map((x) => h('kbd', x))))));
}

// ------------------------------------------------------------------ router
let cur = { id: null, page: null, offs: [], ctx: null }, turn = 0;
export function go(to) { const t = String(to || 'command').replace(/^#?\/?/, ''); if (location.hash === '#/' + t) route(); else location.hash = '#/' + t; }
export function ask(text) { go('analyst?q=' + encodeURIComponent(text) + '&n=' + Date.now().toString(36)); }
function parse() {
  const [p, q] = location.hash.replace(/^#\/?/, '').split('?'), parts = p.split('/').filter(Boolean).map((x) => { try { return decodeURIComponent(x); } catch (e) { return x; } });
  return { id: TITLE[parts[0]] ? parts[0] : 'command', path: TITLE[parts[0]] ? parts.slice(1) : [], query: Object.fromEntries(new URLSearchParams(q || '')) };
}
let expP = null;
const exp = () => { if (!expP) expP = import('./core/exp.js').catch(() => { expP = null; return null; }); return expP; };
async function leave() { const c = cur; cur = { id: null, page: null, offs: [], ctx: null }; c.offs.splice(0).forEach((f) => { try { f(); } catch (e) { console.error(e); } }); try { if (c.page && c.page.unmount) await c.page.unmount(); } catch (e) { console.error(e); } }
async function route() {
  const r = parse(), me = ++turn; close();
  document.querySelectorAll('[data-id]').forEach((a) => { const on = a.dataset.id === r.id || (a.dataset.id === 'menu' && !TAB.some((t) => t[0] === r.id)); if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  crumbs.textContent = TITLE[r.id]; document.title = r.id === 'command' ? 'ATLAS Research' : TITLE[r.id] + ' \u00b7 ATLAS Research';
  document.body.dataset.page = r.id;
  if (cur.id === r.id && cur.page && cur.page.update) { Object.assign(cur.ctx, { path: r.path, query: r.query }); cur.page.update(cur.ctx); return; }
  await leave(); if (me !== turn) return;
  const el = h('div.page.p-' + r.id), offs = [];
  fill(view, el); view.scrollTop = 0; scrollTo(0, 0);
  const slow = setTimeout(() => { if (me === turn && !el.childNodes.length) el.append(h('div.load', 'Opening ' + TITLE[r.id])); }, 250);
  let page = null, why = null;
  try { page = (await import(`./pages/${r.id}.js?v=${V}`)).default; } catch (e) { why = e; }
  clearTimeout(slow); if (me !== turn) return;
  el.replaceChildren();
  const ctx = { store, ui, chart, feed, exp, go, ask, path: r.path, query: r.query, off: (f) => { if (typeof f === 'function') offs.push(f); return f; } };
  if (!page) {
    let gone = true; try { gone = (await fetch(`./pages/${r.id}.js`, { method: 'HEAD' })).status === 404; } catch (e) { /* offline */ }
    if (me !== turn) return; if (!gone) console.error(why);
    fill(el, ui.waiting(TITLE[r.id] + (gone ? ' is not connected yet' : ' did not open'), gone ? 'This page is still being built. Nothing is shown here until it reads real research.' : 'Something in this page failed to load. The rest of the desk still works.', h('button.btn', { type: 'button', onclick: route }, 'Try again')));
    return;
  }
  cur = { id: r.id, page, offs, ctx };
  try { await page.mount(el, ctx); } catch (e) { console.error(e); if (me === turn) fill(el, ui.waiting(TITLE[r.id] + ' did not open', 'Something in this page failed. The rest of the desk still works.', h('button.btn', { type: 'button', onclick: route }, 'Try again'))); }
}
addEventListener('hashchange', route);

// ------------------------------------------------------------------ top bar: only what is really known
const NYF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
function tick() {
  clock.textContent = NYF.format(new Date()); const s = feed.sessionNow(); session.textContent = s.name; session.className = s.open ? 't-up' : ''; setTimeout(tick, 1000 - (Date.now() % 1000) + 8);
}
/** what the engine is really doing. status.json is written when the engine runs; an old 'running' is not running */
export function engineState(s) {
  if (!s) return { tone: 'mute', name: 'Not connected', line: 'No status file from the research engine yet.' };
  const t = Date.parse(s.at || s.lastRun || ''), age = (Date.now() - t) / 60000, st = String(s.state || '').toLowerCase();
  if (/error|fail/.test(st)) return { tone: 'down', name: 'Error', line: 'The last run ended with an error, ' + fmt.ago(t) + '.' };
  if (/pause/.test(st)) return { tone: 'warn', name: 'Paused', line: 'Paused ' + fmt.ago(t) + '.' };
  if (/wait/.test(st)) return { tone: 'warn', name: 'Waiting for data', line: 'Waiting since ' + fmt.when(t) + '.' };
  if (/run|work|active/.test(st) && age < 15) return { tone: 'up', name: 'Running', line: 'Running now, heard ' + fmt.ago(t) + '.' };
  return { tone: age > 72 * 60 ? 'warn' : 'accent', name: 'Idle', line: Number.isFinite(t) ? 'Last run ' + fmt.ago(t) + '. It runs in bursts, not all the time.' : 'No run recorded yet.' };
}
let phone = null;
async function pills() {
  const s = await store.data('status'), e = engineState(s);
  if (phone && phone.running) fill(engine, ui.dot('ai'), h('span', 'Phone testing')); else fill(engine, ui.dot(e.tone), h('span', h('i.wide', 'Engine '), e.name));
  engine.title = (phone && phone.running ? 'This phone is running experiments while the page is open. ' : '') + e.line; engine.setAttribute('aria-label', 'Research engine: ' + e.name);
}
function paintTape(b) {
  if (!b) { fill(tape, h('b', 'NQ'), h('span.mute', 'no bars yet')); return; }
  const up = b.chg >= 0; fill(tape, h('b', 'NQ'), h('span.num', fmt.num(b.last, 2)), b.chg == null ? null : h('span.num.t-' + (up ? 'up' : 'down'), fmt.signed(b.chg, 2) + '  ' + fmt.signed(b.pct * 100, 2) + '%'));
  const tone = b.mode === 'live' ? 'up' : b.mode === 'delayed' ? 'accent' : 'mute';
  fill(dataPill, ui.dot(tone), h('span', b.mode === 'live' ? 'Live' : b.mode === 'delayed' ? 'Delayed' : 'Last session')); dataPill.title = 'NQ prices: ' + b.words; dataPill.setAttribute('aria-label', 'NQ prices: ' + b.words);
}

// ------------------------------------------------------------------ keys
let lead = 0;
addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); palette(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey || dlg || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable) { if (e.key === 'Escape' && e.target.blur) e.target.blur(); return; }
  if (Date.now() - lead < 1200) { const p = FLAT.find((x) => x[2] === e.key.toLowerCase()); lead = 0; if (p) { e.preventDefault(); go(p[0]); return; } }
  if (e.key === 'g') lead = Date.now(); else if (e.key === '/') { e.preventDefault(); const own = $('[data-ask]', view); (own || askIn).focus(); } else if (e.key === '[') foldSide(); else if (e.key === '?') shortcuts(); else if (e.key === 't') window.OlyTheme && window.OlyTheme.toggle();
  else store.emit('key', e);
});

window.__atlas = { store, go, ask, feed };          // for the tests
store.on('data:status', pills); store.on('phone', (p) => { phone = p; pills(); }); store.on('palette', palette); store.on('shortcuts', shortcuts);
document.addEventListener('visibilitychange', () => { if (!document.hidden) store.refresh('status').then(pills); });
setInterval(() => { if (!document.hidden) store.refresh('status').then(pills); }, 120000);
paintTape(null); fill(dataPill, ui.dot('mute'), h('span', 'Data')); fill(engine, ui.dot('mute'), h('span', 'Engine'));
tick(); pills(); feed.subscribe((s) => paintTape(feed.quote(s)));
if (reduced.matches) document.body.classList.add('calm');
route();
