/* the engine's own checks (run by test_w26_p_auto.py, twice: New York and Los Angeles) */
import * as C from '../tools/web_public/renaissance/plancore.js';
import make, { normRules } from '../tools/web_public/renaissance/plx/auto-core.js';
const K = make(C); let n = 0, note = ''; const ok = (what, v) => { n++; if (!v) { console.log('FAIL ' + what); process.exitCode = 1; } };
let seed = 11; const R = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648, ri = (a, b) => a + Math.floor(R() * (b - a + 1)), pk = (a) => a[ri(0, a.length - 1)];
const T = '2026-12-28', day = (k) => C.addDays(T, k), st0 = (o) => C.normState({ prefs: { wake: '07:00', sleep: '22:30' }, ...(o || {}) });
const mk = (o) => C.normTasks(o.map((t, i) => ({ id: 't' + i, text: 'Task ' + i, created: i + 1, ...t }))), at = (p, id) => p.blocks.find((b) => b.id === id);
/* no block may ever touch anything it must not */
function clean(p, tasks, st, now, Rl) {
  const by = C.byIdMap(tasks), bad = [];
  for (const F of p.frames) {
    const B = p.blocks.filter((b) => b.day === F.day).sort((a, b) => a.s - b.s);
    for (const b of B) {
      if (b.s < F.from || b.e > F.to) bad.push('outside his day'); if (F.day === T && b.s < now) bad.push('in the past');
      if (by.get(b.id).done || by.get(b.id).time) bad.push('a task that is done or has a set time');
      for (const e of C.expand(st.events, F.day, F.day)) if (e.start) { const go = e.loc ? Rl.travel : 0, s = C.toMin(e.start) - go, f = C.toMin(e.end || '23:59') + go; if (b.s < f && s < b.e) bad.push('on or too close to an event'); }
      for (const t of tasks) if (!t.done && t.time && t.due === F.day && b.s < C.toMin(t.time) + (t.est || 5) && C.toMin(t.time) < b.e) bad.push('on a set time');
      for (const k of F.busy) if (k.kind === 'kept' && b.s < k.e && k.s < b.e) bad.push('on an accepted block');
    }
    for (let i = 1; i < B.length; i++) if (B[i].s < B[i - 1].e) bad.push('two tasks at once');
  }
  if (new Set(p.blocks.map((b) => b.id)).size !== p.blocks.length) bad.push('a task twice');
  return bad;
}
let worst = 0; const bad = new Set(); let moved = 0, must = 0, placed = 0;
for (let i = 0; i < 340; i++) {
  const week = i >= 300, ev = [];
  for (let d = 0; d < (week ? 7 : 1); d++) { let t = ri(420, 640); for (let k = ri(0, 5); k--;) { const l = pk([30, 45, 60, 120, 240]); if (t + l > 1380) break; ev.push({ id: `e${d}_${k}`, title: 'E' + k, cal: pk(['work', 'personal']), day: day(d), start: C.toHm(t), end: C.toHm(t + l), loc: R() < 0.3 ? 'Main Street' : '' }); t += l + pk([0, 15, 45, 90, 150]); } }
  const tasks = mk(Array.from({ length: ri(1, week ? 24 : 13) }, (_, k) => { const due = pk([day(0), day(0), day(-1), day(1), day(3), day(6), '']); return { due, time: due && R() < 0.12 ? C.toHm(ri(480, 1200)) : '', est: pk([null, 15, 30, 45, 60, 90, 150]), prio: pk([0, 0, 1, 2, 3]), energy: pk(['', 'high', 'low']), status: due ? '' : pk(['', 'today', 'inbox', 'someday', 'waiting']), done: R() < 0.06, deps: R() < 0.1 && k ? ['t' + (k - 1)] : [], block: R() < 0.15 ? { day: day(week ? ri(0, 6) : 0), start: C.toHm(ri(28, 80) * 15), end: '' } : null }; }).map((t) => { if (t.block) { t.block.end = C.toHm(C.toMin(t.block.start) + 30); } return t; }));
  const st = st0({ events: ev }), now = pk([400, 480, 610, 780, 1000]), ctx = { st, tasks, today: T, nowMin: now }, before = JSON.stringify([st, tasks]), t0 = performance.now();
  const p = week ? K.planWeek(ctx, T, 7) : K.planDay(ctx, T); worst = Math.max(worst, performance.now() - t0);
  for (const b of clean(p, tasks, st, now, normRules())) bad.add(b);
  if (JSON.stringify([st, tasks]) !== before) moved++;
  const q = week ? K.planWeek(ctx, T, 7) : K.planDay(ctx, T); if (JSON.stringify(K.rows(p)) !== JSON.stringify(K.rows(q))) bad.add('not the same plan twice');
  for (const t of tasks) for (const d of t.deps) { const a = at(p, t.id), b = at(p, d); if (a && b && (a.day < b.day || (a.day === b.day && a.s < b.e))) bad.add('before the task it waits on'); }
  must += p.must; placed += p.blocks.filter((b) => !b.opt).length;
}
ok('no block where it must not be: ' + [...bad].join(', '), !bad.size); ok('planning alone never changes his lists', !moved); ok(`fast enough (${worst.toFixed(0)} ms at worst)`, worst < 600);
/* energy, priority, deadlines */
{ const st = st0(), tasks = mk([{ due: T, est: 60, energy: 'low' }, { due: T, est: 60, energy: 'high', prio: 2 }]), p = K.planDay({ st, tasks, today: T, nowMin: 400 }, T); ok('hard work in his best hours, light work after them', at(p, 't1').e <= 720 && at(p, 't0').s >= 720); }
{ const st = st0({ events: [{ id: 'e', title: 'Shift', day: T, start: '08:00', end: '20:30', cal: 'work' }] }), tasks = mk([{ due: T, est: 45, prio: 3 }, { due: T, est: 45, prio: 1 }]), p = K.planDay({ st, tasks, today: T, nowMin: 420 }, T); ok('one gap, two tasks: the one that matters more gets it', at(p, 't1') && !at(p, 't0') && p.out.length === 1); ok('the other one gets a real way out', p.out[0].day && p.out[0].day.day === day(1)); }
{ const st = st0(), tasks = mk([{ due: day(2), est: 60, prio: 1 }, { due: day(5), est: 60 }]), p = K.planWeek({ st, tasks, today: T, nowMin: 480 }, T, 7); ok('a week keeps every date', p.blocks.length === 2 && p.blocks.every((b) => b.day <= tasks.find((t) => t.id === b.id).due && !b.late)); }
/* slipped, clashing, kept */
{ const st = st0({ events: [{ id: 'e', title: 'Dentist', day: T, start: '15:00', end: '16:00' }] }), tasks = mk([{ due: T, est: 30, block: { day: T, start: '08:00', end: '08:30' } }, { due: T, est: 30, block: { day: T, start: '15:15', end: '15:45' } }, { due: T, est: 30, block: { day: T, start: '18:00', end: '18:30' } }]), c = { st, tasks, today: T, nowMin: 600 }, p = K.planDay(c, T);
  ok('a slipped block is placed again', at(p, 't0') && /Slipped from 8:00 AM/.test(at(p, 't0').why[0])); ok('a block under a new event moves and says why', at(p, 't1') && /Dentist/.test(at(p, 't1').why[0])); ok('an accepted block stays', !at(p, 't2') && p.kept.some((b) => b.id === 't2')); ok('the line on Today says it slipped', /slipped/.test(K.line(c, 'today-mid').t));
  const r = K.planDay({ ...c, draft: { redo: true } }, T); ok('re-plan it all moves that one too', at(r, 't2') || r.blocks.length === 3); }
/* what if */
{ const st = st0({ events: [{ id: 'w', title: 'Shift', cal: 'work', day: T, start: '09:00', end: '13:00' }] }), tasks = mk([{ due: T, est: 60, prio: 1 }, { due: T, est: 60 }]), c = { st, tasks, today: T, nowMin: 530 }, p = K.planDay(c, T), q = K.planDay({ ...c, what: { k: 'over', min: 60 } }, T); ok('work an hour over: nothing sits in that hour', q.blocks.every((b) => b.s >= 840 || b.e <= 540)); ok('compare names what moved', K.compare(p, q).moved.length >= 1); ok('every offered what-if can be worked out', K.whatIfs(c, p).every((w) => K.planDay({ ...c, what: w }, T))); }
/* draft */
{ const st = st0(), tasks = mk([{ due: T, est: 30 }, { due: T, est: 30 }]), c = { st, tasks, today: T, nowMin: 480 }, d = { est: { t0: 90 }, at: { t1: { day: T, s: 900 } } }, p = K.planDay({ ...c, draft: d }, T); ok('his length and his time are used', at(p, 't0').e - at(p, 't0').s === 90 && at(p, 't1').s === 900); K.accept(tasks, p, d, 1); ok('accept writes both', tasks[0].est === 90 && tasks[1].block.start === '15:00'); ok('accept leaves the dates alone', tasks[0].due === T); }
{ const st = st0({ events: [{ id: 'e', title: 'Shift', day: T, start: '08:30', end: '21:30' }] }), tasks = mk([{ due: T, est: 120 }]), c = { st, tasks, today: T, nowMin: 430 }, p = K.planDay(c, T), d = { part: { t0: p.out[0].short } }, q = K.planDay({ ...c, draft: d }, T); K.accept(tasks, q, d, 1); ok('a long task can be started in a short gap, its full length stays', p.out[0].short >= 45 && q.blocks.length === 1 && tasks[0].est === 120 && tasks[0].block); }
/* the first task agrees with the page's own Top 3 */
{ const tasks = mk([{ due: T, est: 30, prio: 1 }, { due: T, est: 30 }, { due: T, est: 30, energy: 'low' }]), st = st0({ days: { [T]: { focus: '', top3: [{ text: 'Task 2', done: false, task: 't2' }] } } }), p = K.planDay({ st, tasks, today: T, nowMin: 480 }, T); ok('the first of his top 3 comes first', C.dayTop3(st, tasks, T)[0].task === 't2' && p.blocks[0].id === 't2' && p.blocks[0].why[0] === 'In your top 3');
  let same = 0, can = 0; for (let i = 0; i < 200; i++) { const ts = mk(Array.from({ length: ri(2, 9) }, () => ({ due: pk([day(0), day(0), day(-1), day(2)]), est: pk([15, 30, 45, 60]), prio: pk([0, 1, 2, 3]), energy: pk(['', 'high', 'low']) }))), s0 = st0(), g = C.suggestFocus(s0, ts, T, ''), q = K.planDay({ st: s0, tasks: ts, today: T, nowMin: 480 }, T); if (g && at(q, g.task)) { can++; if (q.blocks[0].id === g.task) same++; } } note = `, focus first ${same} of ${can}`; ok(`with no top 3, the suggested focus leads (${same} of ${can})`, same >= can * 0.9); }
{ const far = C.addDays(T, 45), p = K.planDay({ st: st0(), tasks: mk([{ due: far, est: 30 }]), today: T, nowMin: 480 }, far); ok('any later day can be planned', p.blocks.length === 1 && p.blocks[0].day === far); }
{ const st = st0({ events: [{ id: 'w', title: 'Shift', day: T, start: '09:00', end: '13:00' }, { id: 'c', title: 'Call', day: T, start: '15:00', end: '15:30' }, { id: 'm', title: 'Mom', day: T, start: '17:30', end: '17:50' }] }), tasks = mk([{ due: T, est: 45, prio: 1, top: T }, { due: T, est: 90, prio: 1 }, { due: T, est: 90 }, { due: T, est: 30, prio: 2 }, { due: T, est: 60, prio: 2 }, { due: T, est: 120 }]), p = K.planDay({ st, tasks, today: T, nowMin: 500 }, T); ok('a day too full: what matters most keeps the first hour that is long enough', at(p, 't0').s <= 790 && at(p, 't1') && p.out.every((o) => o.id !== 't0' && o.id !== 't1')); }
/* waiting on */
{ const st = st0(), tasks = mk([{ due: T, est: 30, deps: ['t1'] }, { status: 'waiting', est: 30 }]), p = K.planDay({ st, tasks, today: T, nowMin: 480 }, T); ok('a task that waits on another is not planned and says so', !at(p, 't0') && p.out[0].wait); }
/* lengths */
{ const st = st0(), done = Array.from({ length: 6 }, (_, i) => ({ id: 'd' + i, text: 'Old ' + i, done: true, doneAt: i + 1, est: 30, actual: 45 })), tasks = mk([{ due: T, est: 60 }, { due: T, text: 'Call mom' }, { due: T, text: 'Fix the site', est: 60, actual: 40 }].concat(done)), c = K.ready({ st, tasks, today: T, nowMin: 480 }); ok('his real pace: 1.5x over 6 tasks', K.pace(tasks).x === 1.5 && c.len(tasks[0]).min === 90); ok('a guess is called a guess', /guess/.test(c.len(tasks[1]).say)); ok('a started task needs only the rest', c.len(tasks[2]).min === 20); ok('under 5 tasks no pace is claimed', K.pace(tasks.slice(0, 6)) === null); }
/* the edges */
{ const st = st0(), tasks = mk([{ due: T, est: 30 }, { due: T, est: 30 }]), p = K.planDay({ st, tasks, today: T, nowMin: 1430 }, T), l = K.line({ st, tasks, today: T, nowMin: 1430 }, 'today-mid'); ok('ten to midnight: nothing is squeezed in', !p.blocks.length); ok('and the line offers tomorrow', l && l.day === day(1)); ok('an empty phone says nothing', K.line({ st, tasks: [], today: T, nowMin: 480 }, 'today-mid') === null && K.line({ st, tasks: [], today: T, nowMin: 480 }, 'week-top') === null); }
{ const st = st0(), tasks = mk([{ due: T, est: 30 }, { status: 'today', est: 30 }, { due: day(1), est: 30 }]), a = K.planDay({ st, tasks, today: T, nowMin: 480 }, day(1)), b = K.planDay({ st, tasks, today: T, nowMin: 1400 }, day(1)); ok('in the morning tomorrow leaves today\'s work to today', a.blocks.length === 1); ok('at night what is left rolls into tomorrow', b.blocks.length === 3 && at(b, 't0').why[0] === 'Was due today'); }
{ const st = st0({ events: [{ id: 'e', title: 'Shift', day: T, start: '07:00', end: '21:30' }] }), tasks = mk([{ due: T, est: 60 }, { due: T, est: 60 }]), p = K.planDay({ st, tasks, today: T, nowMin: 420 }, T); ok('two ways out never share an hour', p.out.length === 2 && (p.out[0].day.day !== p.out[1].day.day || p.out[0].day.e <= p.out[1].day.s || p.out[1].day.e <= p.out[0].day.s)); }
/* the market: information, right on both coasts, closed on its holidays */
{ const ny = new Date(C.etEpoch(T, '09:30')), s = K.session(T); ok('the session starts at 9:30 New York on this phone\'s clock', s.s === ny.getHours() * 60 + ny.getMinutes()); ok('closed on weekends and holidays', ['2026-12-25', '2026-12-26', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24'].every((d) => K.closedNY(d))); ok('open on plain days', ['2026-12-24', '2026-12-31', '2027-01-04', '2027-03-25', '2027-11-26'].every((d) => !K.closedNY(d))); }
console.log(process.exitCode ? 'some failed' : `${n} checks, 340 made-up plans, ${placed} of ${must} due tasks placed, slowest ${worst.toFixed(0)} ms${note}`);
