// 94 The unknown: a case board. Open cases first (numbers that do not add up), then questions stuck for want of data, by region; the owner can
// put his own question on the board (this phone only).
import { h, hub, ops, own, T, dDay, ago, pl, src, sec, lead, chips, peek, more } from './ops-kit.js';
// '0.02 won for each $1 lost, against 3.91' reads as two kinds of number: both are dollars (q-charts 12-26)
const usd = (t) => String(t || '').replace(/(^|[ :])(\d+\.\d\d) won for each \$1 lost, against (\d+\.\d\d)/, '$1$$$2 won for each $$1 lost, against $$$3');
export default hub('unknown', 'The unknown', 'know', 'cases', async (el, ctx) => {
  const U = await ops('unknown'), odd = U.odd, W = U.waiting;
  el.append(lead(odd[0] ? usd(odd[0].t) : 'No open contradiction', `${pl(odd.length, 'open case')}, ${W.length} questions waiting for data, ${U.testing.length} under test.`));
  el.append(h('div.ox-cases', odd.map((o, i) => h('article', h('b.ox-no', `Case ${i + 1}`), i ? h('h3', usd(o.t)) : null, h('p.ox-p', o.x), h('p.ox-so', h('b', 'What would settle it: '), o.test), src(o.kind || 'recorded', o.f, o.at), h('button.ox-btn', { type: 'button', onclick: () => ctx.ask && ctx.ask(`What could explain this? ${o.t}. ${o.x}`) }, 'Think it through with JARVIS')))));
  const mine = h('div'), inp = h('input', { type: 'text', maxlength: 240, placeholder: 'What do you want to know?', 'aria-label': 'Your question' });
  const dm = () => { const l = own.get('questions', []); mine.replaceChildren(...l.map((q, i) => h('div.ox-row', h('span', q.x, h('small', ago(q.t))), h('button.ox-x', { type: 'button', 'aria-label': 'Take it off the board', onclick: () => { const n = own.get('questions', []); n.splice(i, 1); own.set('questions', n); dm(); } }, '×')))); };
  el.append(sec('Your own questions', 'Kept on this phone', h('form.ox-form.is-row', { onsubmit: (e) => { e.preventDefault(); const x = inp.value.trim(); if (!x) return; own.set('questions', [{ x, t: Date.now() }, ...own.get('questions', [])].slice(0, 50)); inp.value = ''; dm(); } }, inp, h('button.ox-btn.is-main', 'Add')), mine)); dm();
  const by = {}; for (const w of W) (by[w.r] = by[w.r] || []).push(w); const rs = Object.entries(by).sort((a, b) => b[1].length - a[1].length); let r = rs[0] && rs[0][0]; const box = h('div'), mx = rs[0] ? rs[0][1].length : 1;
  const draw = () => { for (const b of dark.children) b.setAttribute('aria-pressed', String(b.dataset.r === r)); box.replaceChildren(more(by[r] || [], (w) => h('details.ox-ev', h('summary', h('time', dDay(w.d)), h('span', w.t)), h('div', h('p.ox-p', w.x), w.so ? h('p.ox-so', w.so) : null, src('tested', w.f, w.d))), 8)); };
  const dark = h('div.ox-dark', { role: 'group', 'aria-label': 'Regions' }, rs.map(([k, l]) => h('button', { type: 'button', data: { r: k }, style: { '--w': l.length / mx }, onclick: () => { r = k; draw(); } }, h('b', String(l.length)), h('span', U.regions[k] || k))));
  el.append(sec('Where the map is blank', 'Questions that wait for more data', dark, box, src('tested', 'research/flowbase/KNOWLEDGE.json', U.at))); if (r) draw();
  el.append(sec('Under test now', null, more(U.testing, (t) => h('p.ox-row', h('time', dDay(t.d)), h('span', t.t)), 5), src('tested', 'nq/hubs/research.json', U.at)));
}, async (el) => { const U = await ops('unknown'); peek(el, 'know', `${U.waiting.length + U.odd.length} open questions`, U.odd[0] ? usd(U.odd[0].t) : ''); });
