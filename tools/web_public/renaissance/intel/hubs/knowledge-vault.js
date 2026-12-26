// 91 Knowledge vault: a reading room. The search box is the page; every file, claim, rule, decision and guide is one card in the drawer.
import { h, hub, ops, own, dDay, n0, pl, src, lead, chips, search, find, peek, more, plain } from './ops-kit.js';
const K = { claim: 'Findings', rejected: 'Tried and rejected', study: 'Studies', guide: 'Guides', incident: 'Problems', version: 'Bot versions', test: 'Tests', word: 'Your words', decision: 'Decisions' };
const TRY = ['sweep', 'stop size', 'VIX', 'Monday', 'overnight', 'payout', 'news'];
export default hub('knowledge-vault', 'Knowledge vault', 'know', 'vault', async (el, ctx) => {
  const V = await ops('vault'), rows = V.rows, st = { q: '', k: 'all' }, out = h('div'), count = h('p.ox-sub', { role: 'status' });
  const inp = search(`Search ${n0(rows.length)} notes`, (v) => { st.q = v; draw(); });
  const saved = () => own.get('vaultsave', []), key = (r) => r[4] + '|' + r[2];
  const row = (r) => h('details.ox-ev', { data: { k: r[0] } }, h('summary', h('time', r[1] ? dDay(r[1]) : ''), h('span', plain(r[2], 140), h('small', K[r[0]] || r[0]))), h('div', r[3] ? h('p.ox-p', r[3]) : null, src(r[0] === 'word' || r[0] === 'decision' || r[0] === 'guide' ? 'hand' : 'recorded', r[4], r[1]),
    h('div.ox-acts', h('button.ox-btn', { type: 'button', onclick: (e) => { const l = saved(), i = l.indexOf(key(r)); if (i < 0) l.push(key(r)); else l.splice(i, 1); own.set('vaultsave', l); e.target.textContent = i < 0 ? 'Kept. Tap to drop' : 'Keep'; } }, saved().includes(key(r)) ? 'Kept. Tap to drop' : 'Keep'), h('button.ox-btn', { type: 'button', onclick: () => ctx.ask && ctx.ask(`Explain this note in plain words: ${r[2]}`) }, 'Ask JARVIS'))));
  function draw() {
    let l = rows; if (st.k === 'kept') { const s = new Set(saved()); l = rows.filter((r) => s.has(key(r))); } else if (st.k !== 'all') l = rows.filter((r) => r[0] === st.k);
    l = find(l, st.q, (r) => [r[2] + ' ' + r[5], r[3] + ' ' + r[4]]); if (!st.q) l = l.slice().sort((a, b) => String(b[1] || '').localeCompare(String(a[1] || '')));
    count.textContent = st.q ? `${pl(l.length, 'note')} about "${st.q}", best first` : 'Newest first'; out.replaceChildren(more(l, row, 14, st.k === 'kept' ? 'Nothing kept yet. Open a note and tap Keep.' : 'No note has all those words. Try fewer.'));
  }
  el.append(h('div.ox-desk', inp, h('div.ox-try', TRY.map((t) => h('button', { type: 'button', onclick: () => { inp.value = t; st.q = t; draw(); } }, t)))), chips([['all', 'All', rows.length], ...Object.keys(K).map((k) => [k, K[k], rows.filter((r) => r[0] === k).length]).filter((x) => x[2]), ['kept', 'Kept by you']], 'all', (v) => { st.k = v; draw(); }), count, out, src('recorded', 'research, docs and the bots\' versions', V.at));
  draw();
}, async (el) => { const V = await ops('vault'); peek(el, 'know', n0(V.rows.length) + ' notes', 'Findings, rejections, decisions, guides'); });
