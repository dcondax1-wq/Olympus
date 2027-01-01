// Deep Field: the analyst page. A question in plain words -> a real test on every recorded session -> the answer, kept on this phone.
// The thinking is core/analyst.js, run in the worker (core/research.js). This file only draws. Everything from a file goes in as text.
import research from '../core/research.js';
import * as A from '../core/analyst.js?v=1';
import { keepCsv } from '../core/import.js?v=1';
import { open } from '../core/mem.js?v=1';
import { aiSpec, hasAi } from '../core/ai.js?v=13';

const KIND = { fact: 'Fact', estimate: 'Estimate', idea: 'Idea', unknown: 'Not known' };
let ui, h, fill, C = null, T = null, els = {}, busy = false, turn = 0;

/** dot = the value, line = its 95% range, tick = all days. One measure, direct labels, no colour to decode */
function forest(rows, o) {
  const v = rows.flatMap((r) => [r.val, r.base, ...(r.ci || [])]).filter((x) => typeof x === 'number'); if (!v.length) return null;
  let lo = Math.min(...v), hi = Math.max(...v); const pad = (hi - lo || Math.abs(hi) || 1) * 0.06; lo -= pad; hi += pad; const X = (x) => ((x - lo) / (hi - lo) * 100).toFixed(2) + '%';
  const f = (x) => A.fmt(T, o, x);
  return h('div', h('div.fp', { style: { '--k': Math.max(...rows.map((r) => r.k.length)) + 'ch' }, role: 'img', 'aria-label': rows.map((r) => `${r.k}: ${f(r.val)}`).join(', ') }, rows.map((r) => h('div.fp-r', { title: `${r.k}: ${f(r.val)}${r.base != null ? ', all days ' + f(r.base) : ''}, ${r.n} sessions` }, h('span.fp-k', r.k),
    h('span.fp-t', r.ci ? h('i.fp-c', { style: { left: X(r.ci[0]), width: ((r.ci[1] - r.ci[0]) / (hi - lo) * 100).toFixed(2) + '%' } }) : null, r.base != null ? h('i.fp-b', { style: { left: X(r.base) } }) : null, r.val != null ? h('i.fp-d', { style: { left: X(r.val) } }) : null), h('span.num.v', f(r.val)), h('span.num.n', String(r.n))))),
  h('p.fp-key', h('span', h('i.a'), 'These sessions'), h('span', h('i.b'), 'All days'), rows.some((r) => r.ci) ? h('span', 'Line: 95% range') : null, h('span', 'Last column: sessions')));
}
function chartOf(r) {
  const x = r.result, s = r.spec; if (!x || !s || !x.n) return null; let rows;
  if (r.chart === 'groups' && x.groups) rows = x.groups.filter((g) => g.n).map((g) => ({ k: A.groupLabel(T, s.by, g), val: g.val, ci: g.n >= 10 ? g.ci : null, base: x.val, n: g.n }));
  else rows = [{ k: 'All years', val: x.val, ci: x.ci, base: x.base.val, n: x.n }].concat(x.years.map((y) => ({ k: String(y.y), val: y.val, base: y.base, n: y.n })));
  return h('section.an-sec', h('h3', A.sayOut(T, s.outcome) + (r.chart === 'groups' ? ', by ' + (T.feats[s.by] || { label: 'year' }).label.replace(/ \(.*/, '').toLowerCase() : ', year by year')), forest(rows, s.outcome));
}
function card(q, r) {
  const f = r.follow || [];
  return h('article.an-card', h('header.an-q', h('span', q), r.hash ? ui.tag(r.result.verdict, ui.TONE[r.result.verdict] || 'mute') : null), h('h2.an-t', r.title),
    h('ul.an-l', r.lines.map((l) => h('li', h('span.an-k.' + (KIND[l.k] ? l.k : 'fact'), KIND[l.k] || 'Fact'), h('span', l.t)))),
    chartOf(r),
    r.table ? h('section.an-sec', h('h3', r.kind === 'similar' ? 'The closest sessions' : 'The best of the search'), ui.table(r.table.head.map((t, i) => ({ t, k: (x) => x[i], num: i > 0 })), r.table.rows, r.table.specs ? { onRow: (x) => go(null, r.table.specs[r.table.rows.indexOf(x)]) } : {})) : null,
    r.dates && r.dates.length && r.kind !== 'day' ? h('section.an-sec', h('h3', 'Look at the days'), h('div.an-dates', r.dates.map((d) => h('button.num', { type: 'button', onclick: () => ask('What happened on ' + d) }, d)))) : null,
    f.length ? h('div.an-f', h('h3', r.queued ? `Next questions. ${r.queued} added to the queue.` : 'Next questions'), f.map((x) => h('button', { type: 'button', disabled: !!x.needs, onclick: () => (x.spec ? go(x.q, x.spec) : ask(x.q)) }, h('span', x.q, x.needs ? h('small.mute', ' Waits for data.') : null), x.needs ? null : ui.icon('right', 16)))) : null,
    h('footer.an-src', (r.how ? r.how + ' ' : '') + (r.source || '')));
}
const ask = (t) => { els.in.value = ''; els.in.blur(); go(t); };
async function go(q, spec) {
  if (busy || (!q && !spec)) return; busy = true; const me = ++turn; els.send.disabled = true; q = q || (T ? A.sayQ(T, spec) : '');
  const w = h('div.an-card.wait-a', { role: 'status' }, `Testing: ${q}`); els.out.prepend(w); if (els.out.getBoundingClientRect().top < 0) w.scrollIntoView({ block: 'center' });
  let c;
  try {
    let r = spec ? await research.run({ ...spec, q }) : await research.ask(q);
    if (r.kind === 'unknown' && !spec && hasAi()) { w.textContent = 'My own rules did not get that one. Asking your AI to word it as a test.'; const s = await aiSpec(q, T).catch(() => null); if (s) { r = await research.run({ ...s, q }); r.how = 'Your AI turned the question into this test: ' + A.sayQ(T, s) + '. The numbers are from the test, not from the AI.'; } }
    c = card(q, r);
  } catch (e) { c = h('article.an-card', h('header.an-q', q), h('h2.an-t', 'That did not run.'), h('ul.an-l', h('li', h('span.an-k.unknown', 'Not known'), h('span', String(e.message || e))))); }
  busy = false; if (!els.out || me !== turn) return; els.send.disabled = false; w.replaceWith(c); while (els.out.children.length > 12) els.out.lastChild.remove(); kept();
}
function live() {
  if (!els.now) return; const s = research.status(), k = s.s || {}, n = (x) => (x || 0).toLocaleString('en-US');
  const name = { running: 'Running on this phone', paused: 'Paused', rested: 'Done for this visit', waiting: 'Waiting', error: 'Not working', off: 'Starting' }[s.state] || s.state;
  fill(els.state, ui.dot(s.state === 'running' ? 'ai' : s.state === 'error' ? 'down' : 'mute'), ' ' + name);
  fill(els.now, s.now ? [h('span.mute', 'Testing now: '), s.now.q] : s.why ? s.why : s.state === 'running' ? 'Between two tests.' : 'No test is running.');
  fill(els.nums, ui.stat('Tests run', n(k.tries)), ui.stat('Held up', n(k.holds)), ui.stat('Luck alone', '~' + n(Math.round((k.tries || 0) / 100))), ui.stat('Waiting', n(k.queue)));
  els.sw.textContent = s.wanted && s.state !== 'rested' ? 'Pause the research' : 'Start the research';
}
const verd = (e) => ui.verdict(e.result.verdict);
async function kept() {
  let l, asks; try { [l, asks] = await Promise.all([research.list(400), open().then((m) => m.all('asks'))]); } catch (e) { if (els.finds) fill(els.finds, ui.waiting('No session table yet', String(e.message))); return; }
  if (!els.finds) return; research.status().s || live();
  const good = l.exps.filter((e) => e.result.verdict === 'holds up' && (e.spec.where || []).length).sort((a, b) => ((b.held && b.held.same) ? 1 : 0) - ((a.held && a.held.same) ? 1 : 0) || Math.max(a.result.p, a.result.pShift) - Math.max(b.result.p, b.result.pShift)).slice(0, 6);
  const row = (q, sub, right, fn) => h(fn ? 'button.an-row' : 'div.an-row', fn ? { type: 'button', onclick: fn } : {}, h('span', q, h('small', sub)), right);
  fill(els.finds, good.length ? good.map((e) => row(e.q, `${A.fmt(T, e.spec.outcome, e.result.val)} against ${A.fmt(T, e.spec.outcome, e.result.base.val)}. Kept-back months: ${e.held && e.held.same != null ? (e.held.same ? 'agree' : 'disagree') : 'too few'}.`, null, () => go(e.q, e.spec))) : ui.waiting('Nothing has held up yet', 'Most ideas fail. That is normal.'));
  fill(els.last, l.exps.slice(0, 6).map((e) => row(e.q, ui.fmt.ago(e.at) + (e.why ? ', ' + e.why : ''), verd(e), () => go(e.q, e.spec))));
  fill(els.queue, l.queue.length ? l.queue.slice(0, 6).map((e) => row(e.q, e.needs ? 'Waits for data: ' + e.needs : e.why, null, e.spec ? () => go(e.q, e.spec) : null)) : ui.waiting('The queue is empty', 'Follow-ups of your questions land here.'));
  asks.sort((a, b) => b.at - a.at); fill(els.asks, asks.length ? asks.slice(0, 12).map((a) => row(a.q, `${ui.fmt.when(a.at)}. ${a.title}`, null, () => (a.spec && a.kind === 'exp' ? go(a.q, a.spec) : ask(a.q)))) : ui.waiting('No question yet', 'Every question and its answer stays here.'));
  els.table.textContent = `${l.table.rows.toLocaleString('en-US')} sessions, ${l.table.first} to ${l.table.last}.`; if (!l.state.saved) els.table.textContent += ' This browser does not let me keep anything after you close it.';
}
async function bring(file) {
  const m = els.msg; if (!file) return; m.textContent = `Reading ${file.name}...`;
  try { if (file.size > 80e6) throw new Error('That file is over 80 MB. Cut it into years first.'); const s = await C.store.data('sessions'); if (!s) throw new Error('The session table is not loaded yet.'); const r = await keepCsv(await file.text(), s.cols, await open()); await research.reload();
    const have = new Set(s.rows.map((x) => x[0])), own = (await (await open()).all('bars')).filter((b) => !have.has(b.date)).length;
    m.textContent = `${r.bars.toLocaleString('en-US')} bars of ${r.step} minutes became ${r.sessions} sessions, ${r.first} to ${r.last}. ${own} of them are new to the table and are now in every test.${r.thin ? ` ${r.thin} days were left out (not a full day, or the 14 days needed first).` : ''}${r.skipped ? ` ${r.skipped} lines could not be read.` : ''}${r.local ? ' I read the times as New York time.' : ''}`; kept();
  } catch (e) { m.textContent = String(e.message || e); }
}
async function save() { const m = await open(), o = { made: new Date().toISOString(), exps: await m.all('exps'), queue: await m.all('queue'), asks: await m.all('asks'), kv: await m.all('kv') }, a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify(o)], { type: 'application/json' })), download: 'deep-field-research.json' }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }
let clearArm = 0;
async function wipe(b) { if (Date.now() - clearArm > 5000) { clearArm = Date.now(); b.textContent = 'Tap again to delete your imported bars'; return; } clearArm = 0; await (await open()).clear('bars'); await research.reload(); b.textContent = 'Remove my imported bars'; els.msg.textContent = 'Your imported bars are gone. The published table is untouched.'; kept(); }

const page = { id: 'analyst', title: 'Analyst',
  async mount(el, ctx) {
    C = ctx; ui = ctx.ui; h = ui.h; fill = ui.fill; els = {};
    if (!document.getElementById('an-css')) { const l = h('link', { id: 'an-css', rel: 'stylesheet', href: new URL('./analyst.css?v=1', import.meta.url).href }); const ok = new Promise((r) => { l.onload = l.onerror = r; setTimeout(r, 1500); }); document.head.append(l); await ok; }
    els.in = h('input', { type: 'text', 'data-ask': '', autocomplete: 'off', enterkeyhint: 'send', placeholder: 'Ask anything about NQ', 'aria-label': 'Ask anything about NQ' });
    els.send = h('button', { type: 'submit', 'aria-label': 'Ask' }, ui.icon('send')); els.out = h('div.an-main', { 'aria-live': 'polite' });
    els.sw = h('button.btn.sm', { type: 'button', onclick: () => { if (research.status().wanted && research.status().state !== 'rested') research.stop(); else { research.stop(); research.start(true); } live(); } });
    els.state = h('span'); els.now = h('p.an-now'); els.nums = h('div.stats'); els.msg = h('p', { role: 'status' }); els.table = h('p');
    for (const k of ['finds', 'last', 'queue', 'asks']) els[k] = h('div');
    const fileIn = h('input', { type: 'file', accept: '.csv,.txt,text/csv,text/plain', onchange: () => { const f = fileIn.files[0]; bring(f).then(() => { fileIn.value = ''; }); } }), rm = h('button.btn.sm', { type: 'button', onclick: () => wipe(rm) }, 'Remove my imported bars');
    fill(el, h('div.an', h('div', h('form.an-ask', { onsubmit: (e) => { e.preventDefault(); const t = els.in.value.trim(); if (t) ask(t); else els.in.focus(); } }, ui.icon('analyst'), els.in, els.send),
      h('div.an-tips', { role: 'group', 'aria-label': 'Example questions' }, A.EXAMPLES.map((x) => h('button', { type: 'button', onclick: () => ask(x) }, x))), els.out),
    h('aside.an-side', ui.panel('Research on this phone', { cls: 'an-live', note: null, tools: els.state }, els.now, els.nums, els.sw), ui.panel('Held up so far', { cls: 'flush' }, els.finds), ui.panel('Newest tests', { cls: 'flush' }, els.last), ui.panel('Waiting to be tested', { cls: 'flush' }, els.queue), ui.panel('Your questions', { cls: 'flush' }, els.asks),
      ui.panel('Your own data', { cls: 'an-imp', id: 'import' }, els.table, h('p', 'Add a CSV of 1-minute or 5-minute NQ bars (time, open, high, low, close, volume). It stays on this phone.'), h('label.btn', fileIn, 'Choose a CSV file'), els.msg, h('button.btn.sm', { type: 'button', onclick: save }, 'Save a copy of my research'), rm))));
    live(); const on = (e) => { live(); if (e.detail.type === 'done' && e.detail.exp && (e.detail.state.tries % 5 === 0 || e.detail.exp.result.verdict === 'holds up')) kept(); };
    addEventListener('deepfield:research', on); ctx.off(() => removeEventListener('deepfield:research', on));
    try { const f = await research.feats(); T = { cols: f.cols, feats: f.feats, rows: [], last: '' }; } catch (e) { if (els.out) fill(els.out, h('div.an-card.wait-a', `The session table did not load: ${e.message}. Nothing can be tested until it does.`)); return; }
    if (C !== ctx) return; research.start(); kept(); if (ctx.query.q) { const q = ctx.query.q; page.seen = ctx.query.n || q; go(q); } else if (!els.out.children.length) els.out.append(h('div.an-card.wait-a', 'Your answer appears here, with the test behind it. Facts, estimates, ideas and unknowns are marked apart.'));
  },
  update(ctx) { const q = ctx.query.q, k = ctx.query.n || q; if (q && k !== page.seen) { page.seen = k; go(q); } },
  unmount() { els = {}; C = null; turn++; busy = false; },
};
export default page;
