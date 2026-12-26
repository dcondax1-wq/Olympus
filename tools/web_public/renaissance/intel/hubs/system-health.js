// 04 System health: the machine room. A heartbeat strip for every job, how long each night step ran, how heavy the site is, how fast pages
// open, what broke before and what is ready if it breaks again. Only what is really measured; the rest is named as not measured.
import { h, s, hub, ops, site, pcPost, T, ago, dDay, n0, pl, src, sec, lead, light, bar, chips, more, peek, bytes, today, dayET, plus, clock } from './ops-kit.js';
import { due } from './automation.js';
export default hub('system-health', 'System health', 'olympus', 'health', async (el, ctx, end) => {
  const [C, A, off, post] = await Promise.all([ops('health'), ops('auto'), site('pc_off.json'), pcPost()]), N = A.night, bad = N.steps.filter((x) => !x.ok), planned = off && off.days.includes(today());
  const pt = post && T((post.reporter && post.reporter.t) || post.t), jobs = A.jobs.filter((j) => j.when.length && !['land'].includes(j.when[0][0]));
  const late = jobs.filter((j) => due(j).late);
  el.append(lead(bad.length ? `${pl(bad.length, 'night step')} failed` : late.length ? `${pl(late.length, 'job')} quiet for two runs` : 'The machines are doing their work', bad.length ? bad.map((x) => x.n).join(', ') : late.length ? late.map((j) => j.name).join(', ') : `Last night: ${N.steps.length} of ${N.steps.length} steps worked.`));
  // the wall: vital signs
  const online = navigator.onLine !== false, sw = 'serviceWorker' in navigator ? await navigator.serviceWorker.getRegistration().catch(() => null) : null;
  let store = null; try { store = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate() : null; } catch (_) { /* not told */ }
  const nav = performance.getEntriesByType('navigation')[0];
  const vit = [['Trading PC', pt && Date.now() - pt < 12e5 ? 'ok' : planned ? 'off' : 'warn', pt ? 'Reported ' + ago(pt) : planned ? 'Off, your choice' : 'No report heard'], ['This phone', online ? 'ok' : 'bad', online ? 'Online' : 'Offline'], ['Offline copy', sw ? 'ok' : 'none', sw ? 'Ready' : 'Not installed here'],
    ['Space on this phone', store ? 'ok' : 'none', store ? `${bytes(store.usage || 0)} used by Olympus` : 'Not told by the browser'], ['This page', 'ok', nav && nav.domContentLoadedEventEnd ? `Opened in ${(nav.domContentLoadedEventEnd / 1000).toFixed(1)} s` : 'Open'], ['Night work', bad.length ? 'warn' : 'ok', 'Ran ' + ago(N.finished)]];
  el.append(h('div.ox-vitals', vit.map(([n, st, x]) => h('div', { data: { s: st } }, light(st), h('b', n), h('span', x)))), src('live', 'this phone and the PC\'s status post', Date.now()));
  // heartbeats: 14 days, one tick a run
  const d0 = plus(today(), -13), days = Array.from({ length: 14 }, (_, i) => plus(d0, i));
  el.append(sec('Heartbeats', 'A mark for each run, last 14 days', h('div.ox-beats', jobs.map((j) => { const t0 = T(d0 + 'T05:00Z'), t1 = Date.now(), x = (r) => ((T(r) - t0) / (t1 - t0)) * 100, rs = j.runs.filter((r) => T(r) > t0), D = due(j);
    return h('div', h('p', light(D.late ? 'warn' : 'ok'), h('b', j.name), h('small', j.runs[0] ? ago(j.runs[0]) : 'never')), h('div.ox-beat', { role: 'img', 'aria-label': `${rs.length} runs in 14 days` }, rs.map((r) => h('i', { style: { left: x(r).toFixed(2) + '%' } })))); })), src('recorded', 'the saves of each job\'s own file', A.at, 'A run that changed nothing leaves no mark.')));
  const st = N.steps.filter((x) => x.s > 0).sort((a, b) => b.s - a.s), mx = st[0] ? st[0].s : 1, tot = st.reduce((a, x) => a + x.s, 0);
  el.append(sec('What the night spent its time on', `${Math.round(tot / 60)} min of work, ${dDay(N.finished)}`, h('div.ox-steps', st.slice(0, 10).map((x) => h('details', h('summary', h('span', x.n.replace(/^.* \/ /, '').replace(/_/g, ' ')), bar(x.s, mx, `${x.s} seconds`), h('b', x.s.toFixed(0) + ' s')), h('p.ox-src', x.say)))), src('recorded', 'nq/hubs/index.json', N.finished)));
  const big = C.size.slice(0, 6), bm = big[0][1];
  el.append(sec('Weight', `${n0(C.files)} files`, h('p.ox-big', bytes(C.bytes), h('small', 'the whole site')), h('dl.ox-split', big.map(([n, v]) => [h('dt', n), h('dd', h('i', { style: { width: (v / bm) * 100 + '%' } }), h('span', bytes(v)))])), src('recorded', 'the site folder', C.at)));
  if (C.pages.length) el.append(sec('How fast pages open', dDay(C.pages_at), h('dl.ox-split', C.pages.map((p) => [h('dt', p.p === 'gate' ? 'old home' : p.p), h('dd', h('i', { style: { width: (p.lcp / C.pages[0].lcp) * 100 + '%' } }), h('span', (p.lcp / 1000).toFixed(1) + ' s'))])), src('tested', 'research/ops/perf_budget.json', C.pages_at, `Old and slow on purpose: ${C.pages_note}. The machine was busy too, so real phones are faster. It has not been measured again since.`)));
  let tag = 'all'; const tags = {}; for (const i of C.incidents) for (const g of i.g) tags[g] = (tags[g] || 0) + 1;
  const box = h('div'), draw = () => box.replaceChildren(more(C.incidents.filter((i) => tag === 'all' || i.g.includes(tag)), (i) => h('details.ox-ev', h('summary', h('time', dDay(i.d)), h('span', i.t)), h('div', h('p.ox-p', i.r), h('p.ox-src', i.f))), 6)); draw();
  el.append(sec('What broke before', `${C.incidents.length} on file`, chips([['all', 'All', C.incidents.length], ...Object.entries(tags).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([t, n]) => [t, t, n])], 'all', (v) => { tag = v; draw(); }), box, src('recorded', 'research/mnemosyne/registry.json', C.incidents[0] && C.incidents[0].d)));
  el.append(sec('If it breaks again', null, more(C.risks, (r) => h('details.ox-ev', h('summary', h('time', r.like), h('span', r.t)), h('div', h('p.ox-p', h('b', 'Sign: '), r.trig), h('p.ox-p', h('b', 'Then: '), r.resp))), 5), src('hand', 'research/ops/risks.json', '2026-12-07')));
  el.append(sec('Not measured yet', null, h('p.ox-p', 'Errors on your phone, the PC\'s disk and memory, and how long each AI answer takes have no log. Nothing is shown for them on purpose.')));
}, async (el) => { const A = await ops('auto'), N = A.night, ok = N.steps.filter((x) => x.ok).length; peek(el, 'olympus', `${ok} of ${N.steps.length} steps`, 'worked last night, ' + ago(N.finished), h('div.ox-ticks', N.steps.map((x) => h('i', { data: { s: x.ok ? 'ok' : 'bad' } })))); });
