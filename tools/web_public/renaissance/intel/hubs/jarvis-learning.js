// 13 JARVIS learning: the lab notebook. Left page: what the bots' memory learned and what faded again. Right page: what he can do now that he
// could not do last week, from the saved work on him.
import { h, hub, ops, T, ago, dDay, dLong, n0, pl, src, sec, lead, chips, peek, more, range, bar, plain } from './ops-kit.js';
const S = { watching: 'Watching', flips: 'Flips', rejected: 'Faded', confirmed: 'Held', adopted: 'Kept', kept: 'Kept', lesson: 'Lesson' };
// One lesson can sit in the journal many times. Shown once: where it ended, and if the learner dropped it and took it back on the same day with the
// same numbers, that is said ("flips"), because then it is neither learned nor faded.
export function merge(L) {
  const m = new Map();
  for (const x of L.journal) { const t = x.t.split(/ vs its own av| - FADED/)[0], k = x.p + t.slice(0, 120), o = m.get(k) || { ...x, t, days: {} }; (o.days[x.d] = o.days[x.d] || new Set()).add(x.s); m.set(k, o); }
  return { ...L, at: L.journal[0] && L.journal[0].d > String(L.at).slice(0, 10) ? L.journal[0].d : L.at, journal: [...m.values()].map((o) => { const f = Object.values(o.days).filter((s) => s.has('rejected') && s.size > 1).length; return { ...o, flips: f, s: f ? 'flips' : o.s }; }) };
}
/** "avg R 1.128 / 0.868 / 0.142 (Jan-Jun / Jul-Oct / 2021-25)" in words (q-charts 12-26) */
const said = (t) => { const n = (v) => (v < 0 ? '\u2212' : '+') + Math.abs(v).toFixed(2) + 'R';
  return t.replace(/ vs its own…?$/, '').replace(/ avg R (-?[\d.]+) \/ (-?[\d.]+) \/ (-?[\d.]+) \(Jan-Jun \/ Jul-Oct \/ 2021-25\)/, (_, a, b, c) => ` A trade there made ${n(+a)} in January to June, ${n(+b)} in July to October and ${n(+c)} in 2021 to 2025.`).replace(/when: /, 'when: ').replace(/ \+ /g, ' and '); };
export default hub('jarvis-learning', 'JARVIS learning', 'jarvis', 'notebook', async (el, ctx) => {
  const J = await ops('jarvis'), R = range(ctx), L = merge(J.learn), w = J.log.filter((x) => R.has(x.d)), jr = L.journal, flip = jr.filter((x) => x.flips), nights = Math.max(0, ...flip.map((x) => x.flips));
  el.append(lead(flip.length ? `The bots' memory argues with itself on ${flip.length} of ${jr.length} lessons` : `${jr.length} lessons on file`, `${flip.length ? `It dropped them and took them back on the same day, on up to ${pl(nights, 'day')}, with the same numbers. Treat none of these as settled. ` : ''}${pl(w.length, 'improvement')} to JARVIS himself in this time.`), src('recorded', 'brain/learn.json', L.at));
  el.append(sec('How sure each mind is', 'Its own score, from past trades only', h('div.ox-grade', L.state.filter((x) => x.last || x.read).map((x) => h('details', h('summary', h('span', x.n), h('b', Math.round((x.c || 0) * 100) + '%'), bar(x.c || 0, 1)), h('div', x.last ? h('p.ox-p', h('b', 'Last learned: '), said(x.last.split(/ vs its own av/)[0])) : null, x.read ? h('p.ox-p', h('b', 'Now: '), x.read) : null)))), src('tested', 'brain/learn.json', L.at, 'Sure of its lessons, not sure to win. No lesson changes a live bot by itself.')));
  let k = 'all'; const box = h('div'), draw = () => box.replaceChildren(more(jr.filter((x) => k === 'all' || x.s === k), (x) => h('div.ox-note', { data: { s: x.s } }, h('p', said(x.t[0].toUpperCase() + x.t.slice(1))), h('small', [x.p, x.flips ? `Dropped and taken back on ${pl(x.flips, 'day')}` : S[x.s] || x.s, x.n ? pl(x.n, 'trade') : null, dDay(x.d)].filter(Boolean).join(', '))), 8)); draw();
  el.append(sec('Lessons, newest first', null, chips([['all', 'All', jr.length], ...Object.keys(S).map((s) => [s, S[s], jr.filter((x) => x.s === s).length]).filter((x) => x[2])], 'all', (v) => { k = v; draw(); }), box, src('tested', 'brain/learn.json', L.at, 'R = dollars made for each dollar risked, in January to June, July to October, and 2021 to 2025.')));
  const by = {}; for (const x of (w.length ? w : J.log).slice(0, 60)) (by[x.d] = by[x.d] || []).push(x.t);
  el.append(sec('What he can do now', 'Saved work on JARVIS, by day', h('ol.ox-births', Object.entries(by).slice(0, 10).map(([d, l]) => h('li', h('time', dDay(d)), h('div', l.slice(0, 5).map((t) => h('p', plain(t, 120))), l.length > 5 ? h('small', `and ${l.length - 5} more`) : null)))), src('recorded', 'the repository\'s history', J.at)));
}, async (el) => { const J = await ops('jarvis'), d = J.log[0]; peek(el, 'jarvis', `${J.log.filter((x) => Date.now() - T(x.d) < 7 * 864e5).length} improvements`, d ? 'this week. Last: ' + d.t.replace(/^JARVIS:?\s*/, '') : ''); }, true);
