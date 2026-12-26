// Life map + Streaks (wave 12-26, lane d-life): the numbers behind the two private hubs, the writes, and that nothing of the owner's leaves the phone.
//   node tests/test_w26_d_life.mjs        (no network, no browser, about a second)
import fs from 'node:fs'; import path from 'node:path'; import { spawnSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
process.env.TZ = 'America/New_York';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), HUBS = path.join(ROOT, 'tools/web_public/renaissance/hubs');
const L = await import(path.join(HUBS, 'lifecore.js')), C = L.C; let bad = 0;
const ok = (name, x, why) => { if (!x) bad++; console.log(`${x ? '[PASS]' : '[FAIL]'} ${name}${x ? '' : '  ' + JSON.stringify(why)}`); };
const store = (o) => { const m = new Map(Object.entries(o || {})); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), m }; };
const at = (d, h) => new Date(`${d}T${String(h).padStart(2, '0')}:00:00`).getTime(), NOW = at('2026-12-26', 18), T = '2026-12-26', ago = (n) => C.addDays(T, -n);
const st = (x) => ({ kind: 'olympus-planner', v: 2, ...x }), mk = (tasks, s, fin) => L.read(store({ 'ren.planner.tasks': JSON.stringify(tasks), 'ren.planner.v2': JSON.stringify(st(s)), 'ren.money.v1': JSON.stringify(fin || {}) }));

{ const e = L.read(store()), m = L.lifeMap(e, NOW), s = L.streaks(e, NOW);
  ok('an empty phone: empty map, no made-up lamp, one calm line', m.empty && !m.time.items.length && !m.goals.length && m.money.empty && m.say.length === 1 && s.empty && !s.list.length, [m.say, s]);
  const broken = L.read(store({ 'ren.planner.v2': '{oops', 'ren.planner.tasks': '7', 'ren.money.v1': 'null' })); ok('broken stores read as empty, nothing thrown', L.lifeMap(broken, NOW).empty); }

{ const tasks = []; for (let i = 0; i < 9; i++) tasks.push({ id: 'a' + i, text: 'x', done: true, doneAt: at(ago(i), 9), goal: i < 2 ? 'g1' : '' });
  let m = L.lifeMap(mk(tasks, {}), NOW); ok('best hours stay silent at 9 finished things', m.time.best === null && m.time.done === 9, m.time.best);
  tasks.push({ id: 'b', text: 'late', done: true, doneAt: at(ago(3), 23) }, { id: 'old', text: 'old', done: true, doneAt: at(ago(28), 9) }, { id: 'c', text: 'open', done: false, goal: 'g2', due: T });
  m = L.lifeMap(mk(tasks, { goals: [{ id: 'g1', title: 'One', metric: 'manual', pct: 40 }, { id: 'g2', title: 'Two', metric: 'manual', pct: 10 }, { id: 'g0', title: 'Top' }, { id: 'g3', title: 'Under', parent: 'g0' }] }), NOW);
  ok('best hours: 9 of 10 between 8 and 10 or 9 and 11, with its count', m.time.best && m.time.best.k === 9 && m.time.best.n === 10, m.time.best);
  ok('four weeks means 28 days: the 29th day back counts as before', m.time.done === 10 && m.time.donePrev === 1, [m.time.done, m.time.donePrev]);
  const g = Object.fromEntries(m.goals.map((x) => [x.id, x])); ok('work reaches its goal only; the open task is the next step', g.g1.work === 2 && g.g2.work === 0 && g.g2.next === 'open', m.goals);
  ok('the first finding names a goal that stood still', m.say[0].area === 'goals' && /1 of 4 goals moved/.test(m.say[0].text), m.say[0]);
  const p = L.lifeMap(mk([{ id: 't', text: 'x', done: true, doneAt: at(T, 9), goal: 'g3' }], { goals: [{ id: 'g0', title: 'Top', parent: 'g3' }, { id: 'g3', title: 'Under', parent: 'g0' }] }), NOW); ok('a goal under itself never hangs; a child moves its parent', p.goals.every((x) => x.work === 1), p.goals); }

{ const m = L.lifeMap(mk([], {}, { income: [{ date: '2026-12', src: 'job', label: 'x', usd: 1000 }, { date: '2026-11', src: 'job', label: 'x', usd: 500 }], spend: [{ date: '2026-12-02', scope: 'personal', label: 'y', usd: 250 }], goals: [{ label: 'Fund', target: 100, saved: 25 }] }), NOW), a = m.money.months.at(-1);
  ok('money: shares of the biggest month, saving share', a.a === 1 && a.b === 0.25 && m.money.months.at(-2).a === 0.5 && m.money.saving[0].p === 0.25, m.money);
  ok('no finding ever writes an amount of money', m.say.every((s) => !/\$|1,?000|500|250/.test(s.text)), m.say); }

const log = (id, days) => Object.fromEntries(days.map((d) => [d, { [id]: 1 }])), H = (x) => ({ id: 'h', name: 'Read', per: 'day', target: 7, created: ago(40), ...x });
{ const one = (days, h) => L.streaks(mk([], { habits: [H(h)], habitLog: log('h', days) }), NOW).list[0];
  let r = one([5, 4, 2, 1, 0].map(ago)); ok('one missed day is forgiven and shows as a dark layer', r.run === 5 && r.now.days.join('') === '110111', r.now);
  r = one([6, 5, 2, 1].map(ago)); ok('two missed days end the run; the old one is kept beside it', r.run === 2 && r.past.length === 1 && r.past[0].n === 2 && r.best === 2, r);
  r = one([3, 2].map(ago)); ok('missed yesterday, today open: the run lives and is at risk', r.run === 2 && r.risk, r);
  r = one([4, 3].map(ago)); ok('missed two days: the run is over although today is open', r.run === 0 && !r.now && r.best === 2, r);
  r = one([1].map(ago)); ok('today not done yet does not break a run', r.run === 1 && !r.risk && !r.today, r);
  /* the same answer as the planner's own page, on 60 random histories */
  let s = 11, same = 0; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 60; i++) { const p = 0.4 + 0.6 * rnd(), ds = []; for (let k = 0; k <= 40; k++) if (rnd() < p) ds.push(ago(k)); const wk = i % 3 === 0, h = H(wk ? { per: 'week', target: 3 } : {}), lg = log('h', ds), a = L.streaks(mk([], { habits: [h], habitLog: lg }), NOW).list[0], b = C.habitStats(C.normHabit(h), lg, T); if (a.run === b.streak) same++; else console.log(i, wk, a.run, b.streak, ds.join()); }
  ok('60 random histories: the run equals the planner\'s own number', same === 60, same);
  const auto = L.streaks(mk([{ id: 'q', text: 'x', done: true, doneAt: at(T, 9) }], { focus: [{ id: 'f', start: at(T, 10), mins: 9 }] }), NOW); ok('a finished task grows its own crystal; 9 minutes of focus does not', auto.list.length === 1 && auto.list[0].id === '_done' && auto.empty, auto.list); }

{ const S = store({ 'ren.planner.v2': JSON.stringify(st({ habits: [H()], habitLog: {}, somethingNew: { keep: 1 }, prefs: { wake: '06:00' } })) });
  ok('a tick is saved and reads back', L.tick(S, 'h', true, NOW) && L.streaks(L.read(S), NOW).list[0].run === 1);
  const raw = JSON.parse(S.m.get('ren.planner.v2')); ok('a field this page does not know stays as it was', raw.somethingNew.keep === 1 && raw.prefs.wake === '06:00' && raw.updated === NOW);
  ok('untick takes the day away again', L.tick(S, 'h', false, NOW) && !JSON.parse(S.m.get('ren.planner.v2')).habitLog[T]);
  ok('a forgotten tick goes on yesterday, never on an older day', L.tick(S, 'h', true, NOW, 1) && JSON.parse(S.m.get('ren.planner.v2')).habitLog[ago(1)].h === 1 && L.tick(S, 'h', true, NOW, 9) && Object.keys(JSON.parse(S.m.get('ren.planner.v2')).habitLog).length === 2);
  ok('next marks', [0, 6, 7, 99, 100, 250].map((n) => L.nextMark(n, 'day')).join() === '7,7,14,100,200,300' && L.nextMark(52, 'week') === 104);
  ok('a habit that is gone is never ticked', L.tick(S, 'nope', true, NOW) === false);
  const id = L.plant(S, '  Gym ', 'week', 3, NOW), h = L.read(S).st.habits.find((x) => x.id === id); ok('a planted habit is a normal planner habit', h && h.name === 'Gym' && h.per === 'week' && h.target === 3 && h.created === T, h);
  ok('the same name twice, or no name, plants nothing', L.plant(S, 'gym', 'day', 7, NOW) === '' && L.plant(S, '  ', 'day', 7, NOW) === '');
  const E = store(); ok('on an empty phone the first habit makes a planner the planner can read', !!L.plant(E, 'Read', 'day', 7, NOW) && C.normState(JSON.parse(E.m.get('ren.planner.v2'))).habits.length === 1);
  const B = store({ 'ren.planner.v2': '{broken' }); ok('a planner it cannot read is never written over', L.plant(B, 'Read', 'day', 7, NOW) === '' && B.m.get('ren.planner.v2') === '{broken');
  const X = store(); L.lifeMap(L.example(NOW), NOW); L.streaks(L.example(NOW), NOW); ok('the example writes nothing', X.m.size === 0); }

for (const f of ['lifecore.js', 's_lifemap.js', 's_streaks.js', 'lifemap.html', 'streaks.html', 'life.css']) {
  const p = path.join(HUBS, f); if (!fs.existsSync(p)) { ok(f + ' exists', false); continue; } const t = fs.readFileSync(p, 'utf8');
  ok(`${f}: sends nothing (no fetch, beacon, socket or outside address), no unseeded random`, !/\bfetch\(|sendBeacon|XMLHttp|WebSocket|https?:\/\/(?!www\.w3\.org)|Math\.random/.test(t));
}
for (const f of ['s_lifemap.js', 's_streaks.js', 'lifeui.js']) { const r = spawnSync(process.execPath, ['--input-type=module', '--check'], { input: fs.readFileSync(path.join(HUBS, f), 'utf8'), encoding: 'utf8' }); ok(f + ': the code reads', r.status === 0, r.stderr.slice(0, 200)); }
process.exit(bad ? 1 : 0);
