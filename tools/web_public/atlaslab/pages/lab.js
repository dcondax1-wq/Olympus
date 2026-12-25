// Research Lab: ask a structured question, run it on the session table, see every finished experiment and the queue.
import * as N from '../core/norm.js';
const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
const items = (j, ...k) => { if (Array.isArray(j)) return j; for (const n of k) if (j && Array.isArray(j[n])) return j[n]; return []; };
const EMPTY = { where: [{ f: 'on_rng_atr', op: '>=', v: 0.6 }], outcome: { f: 'ret_atr', stat: 'mean' } };
let S = null;

export default {
  id: 'lab', title: 'Research Lab',
  async mount(el, ctx) { const me = (S = { el, ctx, draft: ctx.store.get('draft', EMPTY), tab: 'done', q: '', v: '' }); await load(); if (S !== me) return; for (const n of ['experiments', 'queue']) ctx.off(ctx.store.on('data:' + n, async () => { await load(); if (S === me && !S.building) draw(); })); ctx.off(ctx.store.on('set:mine', () => { if (S === me) S.mine = mine(); })); draw(); },
  update(ctx) { if (S) { S.ctx = ctx; draw(); } },
  unmount() { S = null; },
};
const mine = () => S.ctx.store.get('mine', []).map((x) => ({ ...N.exp(x), src: 'yours' }));
async function load() { const s = S, { store } = s.ctx, [T, X, Q] = await Promise.all([store.table(), store.data('experiments'), store.data('queue')]); Object.assign(s, { T, X: items(X, 'items').map(N.exp).filter(Boolean), total: (X && X.total) || 0, Q: items(Q, 'items', 'queue') }); if (S) S.mine = mine(); }
const all = () => S.mine.concat(S.X.filter((x) => !S.mine.some((m) => m.id === x.id)));

function draw() {
  const { el, ctx } = S, { ui, path, query } = ctx, { h, fill, fmt } = ui; if (path[0]) return detail(path[0]);
  if (query.tab) S.tab = query.tab; if (query.spec) { try { const x = JSON.parse(query.spec); if (x && Array.isArray(x.where) && x.outcome) { S.draft = x; S.tab = 'ask'; } } catch (e) { /* a broken link: keep the draft */ } delete query.spec; }
  const tabs = [['done', 'Finished'], ['ask', 'New question'], ['queue', 'Queue']], body = h('div'); S.building = S.tab === 'ask';
  fill(el, h('div.head', h('div', h('h1', 'Research Lab'), h('p', S.total || S.X.length ? `${fmt.num(S.total || S.X.length)} experiments done by the engine. Every try is counted, so a lucky one does not pass as a finding.` : 'Turn a question about NQ into a test on real sessions.')), h('div.seg', { role: 'group', 'aria-label': 'Show' }, tabs.map(([k, n]) => h('button', { type: 'button', 'aria-pressed': String(S.tab === k), onclick: () => { S.tab = k; ctx.query = {}; draw(); } }, n)))), body);
  ({ done: listView, ask: builder, queue: queueView })[S.tab in { done: 1, ask: 1, queue: 1 } ? S.tab : 'done'](body);
}

function listView(el) {
  const { ui, go } = S.ctx, { h, fill, fmt } = ui, X = all(), out = h('div'), count = h('span.panel-n'), words = [...new Set(X.map((x) => x.res.verdict).filter(Boolean))], order = ['holds up', 'weak', 'no edge', 'too few']; words.sort((a, b) => order.indexOf(a) - order.indexOf(b));
  if (!X.length) { fill(el, h('section.panel', h('div.panel-b', ui.waiting('No finished experiments yet', S.T ? 'The engine has not published any. You can run your own on ' + fmt.num(S.T.rows.length) + ' real sessions.' : 'The session table and the engine files are not here yet.', h('button.btn', { type: 'button', onclick: () => { S.tab = 'ask'; draw(); } }, 'New question'))))); return; }
  const paint = () => {
    const w = S.q.toLowerCase().split(/\s+/).filter(Boolean), r = X.filter((x) => (!S.v || x.res.verdict === S.v) && w.every((k) => (x.q + ' ' + N.words(x.spec, S.T)).toLowerCase().includes(k))); count.textContent = `${fmt.num(r.length)} shown`;
    const u = (x) => x.spec && x.spec.outcome, max = S.more ? 400 : 60;
    fill(out, r.length ? ui.table([{ t: 'Question', k: (x) => h('div', h('div.row-t', x.q), h('div.row-m', x.src === 'yours' ? ui.tag('yours', 'accent') : null, h('span.phone', ui.verdict(x.res.verdict)), x.at ? fmt.ago(x.at) : null)) }, { t: 'Result', num: true, k: (x) => N.show(S.T, u(x), x.res.val) }, { t: 'Any day', num: true, hide: true, k: (x) => N.show(S.T, u(x), x.res.base.val) }, { t: 'Days', num: true, hide: true, k: (x) => fmt.num(x.res.n) }, { t: 'p', num: true, hide: true, k: (x) => fmt.p(x.res.p) }, { t: 'Verdict', hide: true, k: (x) => ui.verdict(x.res.verdict) }], r.slice(0, max), { onRow: (x) => go('lab/' + encodeURIComponent(x.id)) }) : ui.waiting('Nothing matches', 'Try fewer words or another verdict.'), r.length > max ? h('button.btn.sm.wide-b', { type: 'button', onclick: () => { S.more = true; paint(); } }, 'Show the rest') : null);
  };
  fill(el, h('section.panel.flush', { 'aria-label': 'Finished experiments' }, h('div.bar', h('input.in', { type: 'search', placeholder: 'Search questions', 'aria-label': 'Search questions', value: S.q, oninput: (e) => { S.q = e.target.value; paint(); } }), h('div.seg', { role: 'group', 'aria-label': 'Verdict' }, ['', ...words].map((v) => h('button', { type: 'button', 'aria-pressed': String(S.v === v), onclick: (e) => { S.v = v; e.target.parentNode.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b === e.target))); paint(); } }, v ? v[0].toUpperCase() + v.slice(1) : 'All'))), count), out)); paint();
}

function queueView(el) {
  const { ui, store } = S.ctx, { h, fill, fmt } = ui, own = store.get('queue', []), txt = (x) => (typeof x === 'string' ? x : x.q || x.title || x.text || x.id);
  const row = (x, o) => h('div', h('span.row-t', txt(x)), x.why || x.reason ? h('span.row-s', x.why || x.reason) : null, h('span.row-m', ui.tag(o ? 'yours' : x.kind || x.source || 'engine', o ? 'accent' : 'ai'), isNum(x.priority) ? h('span.num', 'priority ' + fmt.num(x.priority, 2)) : null, x.spec || (x.where && x.outcome) ? h('button.lnk', { type: 'button', onclick: () => { S.draft = x.spec || { where: x.where, outcome: x.outcome }; S.tab = 'ask'; draw(); } }, 'Open and run it here') : null, o ? h('button.lnk', { type: 'button', onclick: () => { store.set('queue', store.get('queue', []).filter((y) => y.id !== x.id)); draw(); } }, 'Remove') : null));
  fill(el, h('section.panel.flush', { 'aria-label': 'Research queue' }, own.length || S.Q.length ? h('div.rows', own.map((x) => row(x, true)), S.Q.slice(0, 80).map((x) => row(x))) : h('div.panel-b', ui.waiting('The queue is empty', 'The engine writes its next questions here, and the ones you save wait beside them.'))));
}

/** one control per part of the question; how many sessions match is counted while you build */
export function builder(el) {
  const { ui, store, exp } = S.ctx, { h, fill, fmt } = ui, T = S.T; if (!T) { fill(el, h('section.panel', h('div.panel-b', ui.waiting('The session table is not here yet', 'Questions run on data/sessions.json, one row for each NQ session.')))); return; }
  const d = JSON.parse(JSON.stringify(S.draft)); d.where = d.where.filter((c) => T.has(c.f)); if (!T.has(d.outcome.f)) d.outcome = { f: (T.features.find((f) => f.role === 'outcome') || T.features[0]).id, stat: 'mean' };
  const groups = (role) => { const g = {}; T.features.filter((f) => (role === 'outcome' ? f.role === 'outcome' : f.role !== 'outcome' && f.role !== 'label')).forEach((f) => (g[f.group || 'other'] = g[f.group || 'other'] || []).push(f)); return Object.entries(g).map(([k, fs]) => h('optgroup', { label: k[0].toUpperCase() + k.slice(1) }, fs.map((f) => h('option', { value: f.id }, f.label)))); };
  const sel = (label, value, opts, on) => { const s = h('select.in', { 'aria-label': label, onchange: () => on(s.value) }, opts); s.value = value; return h('label.lab', label, s); };
  const conds = h('div.conds'), out = h('div.conds'), prev = h('p.row-s', { 'aria-live': 'polite' }), say = h('p.lede'), warn = h('p.row-s.t-warn'), look = h('div'), result = h('div.res'), run = h('button.btn.go', { type: 'button' }, ui.icon('play', 16), 'Run the test');
  const bin = (f) => { const x = T.feature(f); return x && x.unit === '0/1'; };
  const mid = (f) => { const v = T.col(f).filter(isNum).sort((a, b) => a - b); return bin(f) ? 1 : v.length ? +v[Math.floor(v.length * 0.75)].toFixed(2) : 0; };
  const hint = (f) => { const x = T.feature(f), v = T.col(f).filter(isNum).sort((a, b) => a - b), q = (p) => N.num(T, f, v[Math.floor(p * (v.length - 1))]); return x ? (bin(f) ? 'Known at ' + x.knownAt : `Known at ${x.knownAt}. Middle half of days: ${q(0.25)} to ${q(0.75)}`) : ''; };
  const live = () => { S.draft = d; store.set('draft', d); const m = N.match(T, d.where), p = N.measure(T, d.outcome, m); say.textContent = N.words(d, T); prev.textContent = `${fmt.num(m.length)} of ${fmt.num(T.rows.length)} sessions match${p.n < 30 ? '. Fewer than 30 is too few to trust' : ''}.`; run.disabled = !p.n; warn.textContent = N.overlap(T, d);
    const v = m.map((r) => T.get(r, d.outcome.f)).filter((x) => x != null), a = N.measure(T, d.outcome, T.rows), box = h('div'); fill(look, p.n ? [h('div.stats', ui.stat('On these days', N.show(T, d.outcome, p.val)), ui.stat('On any day', N.show(T, d.outcome, a.val))), box] : null);
    if (new Set(v).size > 4) S.ctx.chart.hist(box, v, { height: 90, fmt: (z) => N.num(T, d.outcome.f, z), mark: d.outcome.stat === 'prob' ? null : p.val }); };
  const paint = () => {
    fill(conds, d.where.map((c, i) => h('div.cond', sel(i ? 'and' : 'When', c.f, groups('context'), (v) => { c.f = v; c.op = bin(v) ? '==' : '>='; c.v = mid(v); paint(); }), bin(c.f) ? sel('Is', String(c.v), [h('option', { value: '1' }, 'yes'), h('option', { value: '0' }, 'no')], (v) => { c.op = '=='; c.v = +v; live(); }) : [sel('Is', c.op, [['>=', 'at least'], ['<=', 'at most'], ['==', 'exactly']].map(([k, n]) => h('option', { value: k }, n)), (v) => { c.op = v; live(); }), h('label.lab', 'Value', h('input.in.num', { type: 'number', step: 'any', inputmode: 'decimal', value: c.v, oninput: (e) => { if (e.target.value !== '') { c.v = +e.target.value; live(); } } }))], h('button.sq', { type: 'button', 'aria-label': 'Remove this condition', onclick: () => { d.where.splice(i, 1); paint(); } }, ui.icon('close')), h('p.row-m', hint(c.f)))), h('button.btn.sm', { type: 'button', onclick: () => { d.where.push({ f: 'vxn_prev', op: '>=', v: mid('vxn_prev') }); paint(); } }, ui.icon('plus', 16), 'Add a condition'));
    fill(out, h('div.cond.two', sel('What happened next', d.outcome.f, groups('outcome'), (v) => { d.outcome = bin(v) ? { f: v, stat: 'prob' } : { f: v, stat: 'mean' }; paint(); }), sel('Measured as', d.outcome.stat, (bin(d.outcome.f) ? [['prob', 'how often']] : [['mean', 'average'], ['median', 'median'], ['prob', 'how often above 0']]).map(([k, n]) => h('option', { value: k }, n)), (v) => { d.outcome = { f: d.outcome.f, stat: v, ...(v === 'prob' && !bin(d.outcome.f) ? { op: '>', v: 0 } : {}) }; live(); }))); live();
  };
  run.onclick = async () => {
    run.disabled = true; fill(result, h('p.mute', 'Running: 2,000 reshuffles of the real sessions...')); const spec = { id: 'q' + Date.now().toString(36), q: N.words(d, T), where: JSON.parse(JSON.stringify(d.where)), outcome: { ...d.outcome } };
    const E = await exp(), f = E && (E.run || E.runSpec || E.runExperiment || (E.default && (E.default.run || E.default))); if (!S) return;
    if (typeof f !== 'function') { fill(result, ui.waiting('The test engine is not connected yet', 'The count above is real. The error bars and the verdict need core/exp.js, which is not on this page yet.')); run.disabled = false; return; }
    try { const r = await f(spec, { cols: T.cols, rows: T.rows, features: T.features }), x = N.exp({ ...spec, spec, result: r.result || r, at: new Date().toISOString() }); if (!S) return; store.set('mine', [{ ...spec, spec, result: r.result || r, at: x.at }, ...store.get('mine', [])].slice(0, 200)); S.mine = mine(); fill(result, card(x), h('div.acts', h('a.btn', { href: '#/lab/' + x.id }, 'Open the full result'))); } catch (e) { console.error(e); fill(result, ui.waiting('The test did not finish', String(e.message || e))); }
    run.disabled = false; result.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  };
  fill(el, h('div.lab-g', h('section.panel', { 'aria-label': 'Build a question' }, h('header.panel-h', h('h2', 'Build a question')), h('div.panel-b', conds, h('hr'), out)), h('div.grid', h('section.panel', { 'aria-label': 'Your question' }, h('header.panel-h', h('h2', 'Your question')), h('div.panel-b', say, prev, warn, h('div.acts', run, h('button.btn', { type: 'button', onclick: (e) => { store.set('queue', [{ id: 'y' + Date.now().toString(36), q: N.words(d, T), spec: d, at: new Date().toISOString() }, ...store.get('queue', [])].slice(0, 100)); e.target.textContent = 'Saved in the queue'; } }, 'Save for later')), h('p.row-m', 'Your questions and results stay on this device.'), result)), h('section.panel', { 'aria-label': 'First look' }, h('header.panel-h', h('h2', 'First look'), h('span.panel-n', 'no error bars yet: run the test before believing it')), h('div.panel-b', look))))); paint();
}

/** the answer: the number, what any day does, the range it could really be, and the verdict */
function card(x) {
  const { ui } = S.ctx, { h, fmt } = ui, r = x.res, o = x.spec && x.spec.outcome, T = S.T;
  return h('div.card', h('div.stats', ui.stat('On these days', N.show(T, o, r.val), { note: fmt.num(r.n) + ' sessions' }), ui.stat('On any day', N.show(T, o, r.base.val), { note: isNum(r.base.n) ? fmt.num(r.base.n) + ' sessions' : '' }), ui.stat('Difference', N.show(T, o, r.diff, true), { note: r.ci ? `95% range ${N.show(T, o, r.ci[0], true)} to ${N.show(T, o, r.ci[1], true)}` : '' }), ui.stat('Luck alone (p)', fmt.p(r.p), { note: isNum(r.pAdj) ? 'after counting every try: ' + fmt.p(r.pAdj) : 'not corrected for other tries' })), h('p.row-m', ui.verdict(r.verdict), MEAN[String(r.verdict).toLowerCase()] || ''));
}
const MEAN = { 'no edge': 'Luck explains this difference. Nothing to trade here.', weak: 'There may be something, but it is not stable enough to trust.', 'holds up': 'The difference passed the tests here. It is still a tendency, not a trade.', 'too few': 'Not enough sessions to say anything.' };

function detail(id) {
  const { el, ctx } = S, { ui, chart, go, ask } = ctx, { h, fill, fmt, panel } = ui, T = S.T, x = all().find((y) => y.id === id); S.building = false;
  const back = h('a.back', { href: '#/lab' }, ui.icon('back', 16), 'Research Lab'); if (!x) { fill(el, back, ui.waiting('This experiment is not in the last 400', 'The page keeps the newest ones. The full record is in the engine\u2019s memory files.')); return; }
  const o = x.spec && x.spec.outcome, rows = T && x.spec ? N.match(T, x.spec.where).filter((r) => T.get(r, o.f) != null) : [], v = rows.map((r) => T.get(r, o.f)), yr = h('div'), ds = h('div'), run = x.spec ? '?tab=ask&spec=' + encodeURIComponent(JSON.stringify({ where: x.spec.where, outcome: x.spec.outcome })) : '';
  fill(el, back, h('div.head', h('div', h('h1', x.q), h('p', x.spec && N.words(x.spec, T) !== x.q ? N.words(x.spec, T) : '', x.at ? ` ${x.src === 'yours' ? 'Run on this device' : 'Run by the engine'} ${fmt.when(x.at)}.` : ''))), panel('Result', card(x)),
    h('div.two-g', panel('By year', { note: 'a real edge shows up in most years' }, yr), T && x.spec ? panel('Every matching day', { note: fmt.num(v.length) + ' sessions' }, ds) : null),
    rows.length ? panel('Examples', { note: 'the newest first', cls: 'flush' }, ui.table([{ t: 'Session', k: (r) => fmt.date(r[0], true) }, ...x.spec.where.slice(0, 2).map((c) => ({ t: (T.feature(c.f) || {}).label || c.f, num: true, hide: true, k: (r) => N.num(T, c.f, T.get(r, c.f)) })), { t: (T.feature(o.f) || {}).label || o.f, num: true, k: (r) => { const n = T.get(r, o.f); return h('span' + (/ATR|%|points/.test((T.feature(o.f) || {}).unit) ? '.t-' + (n >= 0 ? 'up' : 'down') : ''), N.num(T, o.f, n)); } }], rows.slice(-12).reverse(), { onRow: (r) => go('memory/' + r[0]) })) : null,
    panel('Next', h('div.acts', x.spec ? h('a.btn', { href: '#/lab' + run }, 'Change it and run again') : null, h('button.btn', { type: 'button', onclick: () => ask('Try to disprove this: ' + x.q) }, 'Try to disprove it'), h('button.btn', { type: 'button', onclick: () => ask('What should I test after this: ' + x.q) }, 'Follow-up questions')), x.follow.length ? h('ul.dash', x.follow.map((f) => h('li', typeof f === 'string' ? f : f.q || f.text))) : null));
  const y = x.res.years; if (y.length) chart.bars(yr, y.map((k) => ({ k: String(k.y), v: k.val, n: k.n })), { base: isNum(x.res.base.val) ? x.res.base.val : 0, fmt: (z) => N.show(T, o, z) }), yr.append(h('p.row-m', isNum(x.res.base.val) ? `The middle line is any day: ${N.show(T, o, x.res.base.val)}.` : '')); else fill(yr, h('p.mute', 'No yearly numbers in this record.'));
  if (v.length && new Set(v).size > 4) chart.hist(ds, v, { fmt: (z) => N.num(T, o.f, z), mark: x.res.val }); else if (v.length) { const c = {}; v.forEach((z) => { c[z] = (c[z] || 0) + 1; }); chart.bars(ds, Object.entries(c).sort((a, b) => a[0] - b[0]).map(([k, n]) => ({ k: N.num(T, o.f, +k), v: n / v.length, n, tone: 'accent' })), { fmt: (z) => fmt.pct(z) }); }
}
