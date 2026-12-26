// 02 Activity: everything that happened, newest first, on one time line. Sources: the core's event history when it is there, else the
// hubs' own records (saved work, night runs, research results, decisions, incidents). Filter by kind, area, words and the shell's range.
import { h, hub, ops, T, clock, dLong, dayET, src, sec, lead, chips, search, find, peek, range, pl, n0, own, ago, today, norm, plain, chore } from './ops-kit.js';
const KINDS = { build: 'Built', research: 'Research', run: 'Night runs', decision: 'Decisions', incident: 'Problems', find: 'Found', other: 'Other' };

async function events(core) {
  const [H, A, R, C, L] = await Promise.all([ops('history'), ops('auto'), ops('research'), ops('health'), ops('lessons')]), out = [], seen = new Set();
  const put = (t, k, area, x, more, f, w = 1) => { const m = T(t), key = k + String(x).toLowerCase().slice(0, 60) + dayET(m || 0); if (m == null || !x || seen.has(key)) return; seen.add(key); out.push({ t: m, timed: /T|\d{9}/.test(String(t)), k, area, x, more, f, w }); };
  const names = H ? Object.fromEntries(H.areas) : {};
  for (const d of H ? H.days : []) for (const [a, s] of d.s) if (!chore(s)) put(d.d, 'build', names[a], s, null, 'the repository\'s history', a === 'bots' ? 2 : 1);
  for (const p of H ? H.pages : []) put(p.d, 'build', p.a, `New page: ${p.t}`, p.x, 'the repository\'s history', 2);
  for (const m of H ? H.marks : []) put(m.d, m.k === 'decision' ? 'decision' : 'build', m.k === 'decision' ? 'You' : 'Bots', m.t, m.r === m.t ? null : m.r, m.f, 3);
  for (const j of A ? A.jobs : []) if (j.id !== 'publish' && j.id !== 'forward-paper') for (const r of j.runs) put(r, 'run', 'Night work', `${j.name} saved its work`, j.what, j.proof, 0);
  for (const f of R ? R.newest : []) put(f.d, 'research', 'Research', f.s, null, 'nq/hubs/research.json', 2);
  for (const f of L ? L.items.filter((x) => x.k === 'tested') : []) put(f.d, 'research', 'Research', 'Tested and dropped: ' + f.t, f.x, f.f, 1);
  for (const i of C ? C.incidents : []) put(i.d, 'incident', 'Bots', i.t, i.r, i.f, 3);
  for (const i of C ? C.found : []) put(i.d, 'find', 'Checks', i.t, i.r, 'research/findings/LEDGER.md', 1);
  try {                                                                    // the shared history adds what these files do not hold
    const more = core && core.events ? await core.events({}) : [];
    const seen = new Set(out.map((x) => norm(x.x).slice(0, 60)));
    for (const e of more || []) { const n = norm(e.title).slice(0, 60); if (!n || chore(e.title) || e.w === 0 || seen.has(n) || T(e.t) > Date.now()) continue; seen.add(n); put(e.t, /shipped|fixed/.test(e.kind) ? 'build' : /research|discovery/.test(e.kind) ? 'research' : e.kind === 'automation' ? 'run' : 'other', e.area || 'Olympus', String(e.title), e.note || null, e.src || 'intel/events.json', e.w || 1); }
  } catch (_) { /* its own records are enough */ }
  return out.sort((a, b) => b.t - a.t);
}
export default hub('olympus-activity', 'Olympus activity', 'olympus', 'activity', async (el, ctx) => {
  const all = await events(ctx.core), H = await ops('history'), R = range(ctx), inR = all.filter((e) => R.has(dayET(e.t)));
  const st = { k: own.get('act.k', 'all'), big: false, q: '' }, list = h('div.ox-tl'), count = h('p.ox-sub');
  const use = inR.length ? inR : all;
  const n = (k) => use.filter((e) => e.k === k).length;
  let shown = 40;
  const draw = () => {
    const f = find(use.filter((e) => (st.k === 'all' || e.k === st.k) && (!st.big || e.w >= 2)), st.q, (e) => [e.x, (e.more || '') + ' ' + e.area]).sort((a, b) => b.t - a.t);
    count.textContent = `${n0(f.length)} of ${n0(use.length)} events`; list.replaceChildren();
    let day = '';
    for (const e of f.slice(0, shown)) {
      const d = dayET(e.t);
      if (d !== day) { day = d; list.append(h('h3', d === today() ? 'Today' : dLong(d), h('small', pl(f.filter((x) => dayET(x.t) === d).length, 'event')))); }
      list.append(h('details.ox-ev', { data: { k: e.k, w: e.w } }, h('summary', h('time', e.timed ? clock(e.t) : ''), h('span', plain(e.x, 120))), h('div', plain(e.x, 120) !== e.x ? h('p.ox-p', e.x) : null, e.more ? h('p.ox-p', e.more) : null, h('p.ox-src', h('b', e.area), ' ' + e.f))));
    }
    if (!f.length) list.append(h('p.ox-none', 'Nothing here for these filters. Widen the time range or clear the search.'));
    if (f.length > shown) list.append(h('button.ox-btn', { type: 'button', onclick: () => { shown += 60; draw(); } }, 'Show older'));
  };
  const newest = all[0];
  el.append(lead(newest ? plain(newest.x, 70) : 'No events on file', newest ? `The newest event, ${dayET(newest.t) === today() ? 'today' : ago(newest.t)}` : ''));
  el.append(search('Search everything that happened', (v) => { st.q = v; shown = 40; draw(); }),
    chips([['all', 'All', use.length], ...Object.keys(KINDS).filter((k) => n(k)).map((k) => [k, KINDS[k], n(k)])], st.k, (v) => { st.k = v; own.set('act.k', v); shown = 40; draw(); }, 'Kind'),
    h('label.ox-tog', h('input', { type: 'checkbox', onchange: (e) => { st.big = e.target.checked; draw(); } }), h('span', 'Important only')), count, list,
    src('recorded', 'saved work, night runs, research and decisions', H && H.at, 'Days come from the files. A time is shown only when the file has one.'));
  if (st.k !== 'all' && !n(st.k)) st.k = 'all';
  draw();
}, async (el, core) => {
  const all = await events(null), d = today(), t = all.filter((e) => dayET(e.t) === d);
  peek(el, 'olympus', t.length ? pl(t.length, 'event') + ' today' : 'Quiet today', (t.find((e) => e.w >= 2) || all[0] || { x: '' }).x);
});
