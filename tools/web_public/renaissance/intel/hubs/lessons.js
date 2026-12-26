// 95 Lessons learned: "before you try it again". Type an idea and see whether it was tried, how it ended and by how much; below, the lessons by theme.
import { h, hub, ops, dDay, n0, pl, src, sec, lead, chips, search, find, peek, more, words, plain, range } from './ops-kit.js';
const K = { tested: 'Ideas that failed', incident: 'Problems fixed', trade: 'From trades' };
/** near matches: rare words count more than common ones, a title word more than a text word */
export function near(items, q) {
  const w = [...new Set(words(q))]; if (!w.length) return []; const bag = items.map((x) => [' ' + words(x.t).join(' ') + ' ', ' ' + words(x.x).join(' ') + ' ']), N = items.length;
  const df = w.map((k) => bag.filter((b) => b[0].includes(' ' + k) || b[1].includes(' ' + k)).length), wt = df.map((d) => (d ? Math.log(1 + N / d) : Math.log(1 + N))), tot = wt.reduce((a, b) => a + b, 0);
  return items.map((x, i) => { let sc = 0, hit = 0; w.forEach((k, j) => { const a = bag[i][0].includes(' ' + k), b = bag[i][1].includes(' ' + k); if (a || b) { hit++; sc += wt[j] * (a ? 1 : 0.6); } }); return { x, m: sc / tot, hit }; }).filter((r) => r.m >= (w.length > 1 ? 0.42 : 0.55)).sort((a, b) => b.m - a.m || String(b.x.d).localeCompare(String(a.x.d))).slice(0, 8);
}
export default hub('lessons', 'Lessons learned', 'know', 'lessons', async (el, ctx) => {
  const L = await ops('lessons'), I = L.items, nt = I.filter((x) => x.k === 'tested').length, res = h('div', { role: 'status' });
  const row = (x) => h('details.ox-ev', { data: { k: x.k } }, h('summary', h('time', x.d ? dDay(x.d) : ''), h('span', plain(x.t, 140))), h('div', h('p.ox-p', x.x), src(x.k === 'tested' ? 'tested' : 'recorded', x.f, x.d)));
  const inp = h('input', { type: 'text', placeholder: 'e.g. bigger size on Mondays', 'aria-label': 'Your idea', maxlength: 160 });
  const ask = () => { const q = inp.value.trim(); if (!q) return res.replaceChildren(); const r = near(I.filter((x) => x.k === 'tested'), q); res.replaceChildren(h('p.ox-verdict', { data: { s: r.length ? 'warn' : 'ok' } }, r.length ? `${pl(r.length, 'test')} already came close to this` : 'Nothing close on file. It may be new.'), h('div.ox-rows', r.map((k) => row(k.x)))); };
  el.append(h('form.ox-before', { onsubmit: (e) => { e.preventDefault(); ask(); } }, h('h2', 'Before you try it again'), h('p.ox-sub', `${n0(nt)} ideas were tested and thrown out. Type yours and see.`), h('div.ox-form.is-row', inp, h('button.ox-btn.is-main', 'Check')), h('div.ox-try', ['bigger size on Mondays', 'trail the stop', 'trade the overnight session', 'skip high VIX'].map((t) => h('button', { type: 'button', onclick: () => { inp.value = t; ask(); } }, t))), res));
  const R = range(ctx), th = Object.entries(L.themes).sort((a, b) => b[1] - a[1]), mx = th[0][1], st = { th: null, k: 'all', q: '' }, box = h('div');
  const draw = () => { for (const b of tb.children) b.setAttribute('aria-pressed', String(b.dataset.t === st.th)); const l = find(I.filter((x) => (!st.th || x.th === st.th) && (st.k === 'all' || x.k === st.k)), st.q, (x) => [x.t, x.x]); box.replaceChildren(more(st.q ? l : l.slice().sort((a, b) => String(b.d).localeCompare(String(a.d))), row, 10)); };
  const tb = h('div.ox-themes', { role: 'group', 'aria-label': 'Themes' }, th.map(([t, n]) => h('button', { type: 'button', data: { t }, 'aria-pressed': 'false', style: { '--w': n / mx }, onclick: () => { st.th = st.th === t ? null : t; draw(); } }, h('span', t[0].toUpperCase() + t.slice(1)), h('b', n0(n)))));
  const nw = I.filter((x) => R.has(x.d)).length;
  el.append(sec('Where the lessons are', `${n0(nw)} new in this time`, tb), sec('All lessons', null, chips([['all', 'All', I.length], ...Object.keys(K).map((k) => [k, K[k], I.filter((x) => x.k === k).length]).filter((x) => x[2])], 'all', (v) => { st.k = v; draw(); }), search('Search the lessons', (v) => { st.q = v; draw(); }), box, src('tested', 'docs/TESTED_AND_REJECTED.md', L.at))); draw();
}, async (el) => { const L = await ops('lessons'), n = L.items.filter((x) => x.k === 'tested').length; peek(el, 'know', `${n0(n)} ideas failed`, 'Check yours before it is tested again'); }, true);
