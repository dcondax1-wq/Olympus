// Data Center: what the research stands on. How fresh every file is, what is missing, what each column means, your own bars, the engine.
import * as N from '../core/norm.js';
import { engineState } from '../core/ui.js';
const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
let S = null;
export default { id: 'datacenter', title: 'Data Center', async mount(el, ctx) { const me = (S = {}); await draw(el, ctx, me); }, unmount() { S = null; } };
const items = (j, ...k) => { if (Array.isArray(j)) return j; for (const n of k) if (j && Array.isArray(j[n])) return j[n]; return []; };

async function draw(el, ctx, me) {
  const { ui, store, feed } = ctx, { h, fill, fmt, panel, tag } = ui, names = Object.keys(store.FILES);
  const [T, dc, st, days] = await Promise.all([store.table(), store.data('datacenter'), store.data('status'), feed.days(), ...names.map((n) => store.data(n))]); if (S !== me) return;
  const e = engineState(st), sets = items(dc, 'sets', 'datasets', 'items', 'files', 'sources'), warn = items(dc, 'warnings', 'issues', 'problems'), imp = h('div'), q = feed.quote();
  const files = names.map((n) => ({ n, label: store.FILES[n], ...(store.meta(n) || {}) })), okN = files.filter((f) => f.ok).length;
  fill(el, h('div.head', h('div', h('h1', 'Data Center'), h('p', 'What the research stands on, how old it is, and what is missing.'))),
    panel('Now', h('div.stats', ui.stat('Research engine', e.name, { tone: e.tone === 'mute' ? null : e.tone, note: e.line }), ui.stat('Sessions on file', T ? fmt.num(T.rows.length) : '\u2013', { note: T ? `${fmt.date(T.rows[0][0], true)} to ${fmt.date(T.rows[T.rows.length - 1][0], true)}` : 'session table missing' }), ui.stat('Facts a session', T ? fmt.num(T.features.length) : '\u2013'), ui.stat('Bars for the chart', days.length ? days.length + ' days' : '\u2013', { note: q ? q.words : '' }), ui.stat('Files connected', `${okN} of ${files.length}`))),
    T ? panel('Session calendar', { note: 'one mark a session: how much of its row is filled' }, calendar(ui, T)) : null,
    sets.length ? panel('Data sets', { cls: 'flush', note: dc.at ? 'checked ' + fmt.ago(dc.at) : '' }, ui.table([{ t: 'Data', k: (x) => h('div', h('div.row-t', x.name || x.label || x.id || x.file), h('div.row-m', x.note || x.line || x.source || x.file || '')) }, { t: 'Rows', num: true, hide: true, k: (x) => fmt.num(x.rows != null ? x.rows : x.n) }, { t: 'From', hide: true, k: (x) => date(fmt, x.from || x.first || x.start) }, { t: 'Until', k: (x) => date(fmt, x.to || x.last || x.end) }, { t: 'Gaps', num: true, hide: true, k: (x) => (x.gaps != null || x.missing != null ? fmt.num(+((x.gaps && x.gaps.length != null ? x.gaps.length : x.gaps) ?? x.missing)) : '\u2013') }, { t: 'State', k: (x) => { const s = x.status || x.state || (x.ok === false ? 'problem' : 'good'); return tag(s, /good|ok|fresh/i.test(s) ? 'up' : /old|stale|late|partial/i.test(s) ? 'warn' : /bad|miss|problem|error/i.test(s) ? 'down' : 'mute'); } }], sets)) : panel('Data sets', ui.waiting('The health check has not run yet', 'It counts rows, gaps and repeated bars in every futures file.')),
    warn.length ? panel('Known problems', h('ul.dash', warn.map((w) => h('li', typeof w === 'string' ? w : w.text || w.title || w.note)))) : null,
    h('div.two-g', panel('Files this page reads', { cls: 'flush' }, ui.table([{ t: 'File', k: (f) => f.label }, { t: 'Written', k: (f) => (f.ok ? (f.at ? fmt.ago(f.at) : 'no time in it') : h('span.mute', f.why || 'not there yet')) }, { t: '', num: true, k: (f) => ui.dot(f.ok ? 'up' : 'mute') }], files)),
      h('div.grid', panel('Your own bars', imp), panel('Where prices come from', { cls: 'flush' }, h('div.rows', PROV.map(([n, s, t, l]) => h('div', h('span.row-t', n), h('span.row-s', l), h('span.row-m', tag(s, t)))))))),
    T ? columns(ui, T) : null);
  importer(imp, ctx, T);
}
const PROV = [['TradingView futures exports', 'connected', 'up', 'NQ and ES 5-minute bars, the research history.'], ['Your PC (NinjaTrader)', 'private or delayed', 'accent', 'New NQ bars. On this public page they are at least 10 minutes old.'], ['Cboe', 'connected', 'up', 'VIX and VXN daily closes.'], ['Databento, Rithmic, Tradovate', 'needs a paid account', 'mute', 'Tick and order book history. Not bought, so nothing here uses it.']];
const date = (fmt, d) => { if (d == null) return '\u2013'; const t = isNum(d) ? new Date(d < 1e12 ? d * 1000 : d).toISOString() : String(d); return /^\d{4}-\d\d-\d\d/.test(t) ? fmt.date(t, true).replace(/^\w+, /, '') : t; };
function calendar(ui, T) {
  const { h, fmt } = ui, by = {}, known = T.cols.map((c, i) => i).slice(1), full = known.length; T.rows.forEach((r) => { const m = r[0].slice(0, 7); (by[m] = by[m] || []).push([r[0], known.reduce((a, i) => a + (r[i] != null), 0) / full]); }); const years = {}; Object.keys(by).forEach((m) => (years[m.slice(0, 4)] = years[m.slice(0, 4)] || []).push(m));
  return h('div.cal', Object.keys(years).sort().reverse().map((y) => h('div.cal-y', h('b.num', y), h('div.cal-m', Array.from({ length: 12 }, (_, i) => { const m = y + '-' + ('0' + (i + 1)).slice(-2), d = by[m] || []; return h('div', { role: 'img', 'aria-label': `${m}: ${d.length} sessions`, title: d.length ? `${m}: ${d.length} sessions` : `${m}: none on file` }, d.map(([t, f]) => h('i' + (f > 0.9 ? '' : f > 0.6 ? '.part' : '.thin'), { title: `${t}: ${fmt.pct(f)} of the row` }))); })))), h('div.key', h('span', h('i.k1'), 'full row'), h('span', h('i.k2'), 'part of the row'), h('span', h('i.k3'), 'little known')));
}
function columns(ui, T) {
  const { h, fill, fmt } = ui, out = h('div'), fill1 = (id) => { const c = T.col(id); return c.filter((x) => x != null).length / c.length; };
  const paint = (q) => { const r = T.features.filter((f) => (f.label + ' ' + f.id + ' ' + f.how + ' ' + (f.group || '')).toLowerCase().includes(q.toLowerCase())); fill(out, r.length ? ui.table([{ t: 'Fact', k: (f) => h('div', h('div.row-t', f.label), h('div.row-m', f.how || '')) }, { t: 'Known at', k: (f) => h('span.num', f.knownAt) }, { t: 'Unit', hide: true, k: 'unit' }, { t: 'Last', num: true, hide: true, k: (f) => { const c = T.col(f.id); return N.num(T, f.id, c[c.length - 1]); } }, { t: 'Filled', num: true, hide: true, k: (f) => fmt.pct(fill1(f.id)) }], r) : ui.waiting('Nothing matches', '')); };
  paint(''); return h('details.panel.fold-p', h('summary.panel-h', h('h2', `What the ${T.features.length} facts mean`), h('span.panel-n', 'and the earliest time each one is known')), h('div.bar', h('input.in', { type: 'search', placeholder: 'Search the facts', 'aria-label': 'Search the facts', oninput: (e) => paint(e.target.value) })), out);
}
async function importer(el, ctx, T) {
  const { ui } = ctx, { h, fill } = ui, M = await import('../core/import.js').catch(() => null), m = M && (M.default && typeof M.default === 'object' ? { ...M, ...M.default } : M), f = m && (m.importCsv || m.importFile || m.importCSV || m.run);
  if (typeof (m && m.mount) === 'function') { m.mount(el, ctx); return; }
  if (typeof f !== 'function') { fill(el, ui.waiting('Import is not connected yet', 'You will be able to add a CSV of 1- or 5-minute NQ bars. It stays on this device.')); return; }
  const say = h('p.row-s', { 'aria-live': 'polite' }), inp = h('input', { type: 'file', accept: '.csv,text/csv,text/plain', id: 'csv', style: { position: 'absolute', opacity: 0, width: '1px' } });
  inp.addEventListener('change', async () => { const file = inp.files[0]; if (!file) return; say.textContent = 'Reading ' + file.name; try { const r = await f(file, T); say.textContent = r && (r.words || r.line || r.message) ? String(r.words || r.line || r.message) : `Done. ${(r && (r.sessions || (r.rows && r.rows.length))) || 0} sessions read.`; } catch (e) { say.textContent = 'Not read: ' + (e.message || e); } });
  fill(el, h('p.row-s', 'A CSV of 1- or 5-minute NQ futures bars (time, open, high, low, close, volume). It stays on this device.'), h('div.acts', h('label.btn', { for: 'csv' }, ui.icon('plus', 16), 'Choose a file', inp)), say);
}
