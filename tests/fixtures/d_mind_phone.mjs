// A MADE-UP phone for the mind hubs' tests (lane d-mind): every name, number and note here is invented. One link is planted on purpose
// (free morning -> more important tasks), everything else is noise, so the tests can check that the first is found and the noise is not.
const day = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export function demoPhone(now = Date.now(), DAYS = 90) {
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, at = (k, h = 0, m = 0) => { const d = new Date(now); d.setHours(h, m, 0, 0); d.setDate(d.getDate() - k); return d; }, D = (k) => day(at(k)), ym = (k) => D(k).slice(0, 7);
  const tasks = [], events = [], focus = [], days = {}, habitLog = {}, spend = [], income = [], log = [];
  for (let k = DAYS; k >= 1; k--) {
    const wd = at(k).getDay(), wk = wd > 0 && wd < 6, busy = wk ? rnd() < 0.5 : rnd() < 0.2;
    if (busy) events.push({ id: `e${k}`, title: 'Demo client call', cal: 'work', day: D(k), start: '09:30', end: rnd() < 0.5 ? '10:30' : '11:45', repeat: 'none' });
    const big = Math.max(0, Math.round((wk ? 1 : 0) + (busy ? 0 : 2) + rnd() * 1.6 - 0.3)), small = Math.floor(rnd() * 3);
    for (let i = 0; i < big; i++) tasks.push({ id: `b${k}x${i}`, text: `Demo work item ${k}.${i}`, done: true, doneAt: at(k, 11 + i, 10).getTime(), created: at(k + 2, 9).getTime(), prio: 1, est: 30, actual: 38 + Math.floor(rnd() * 10) });
    for (let i = 0; i < small; i++) tasks.push({ id: `s${k}x${i}`, text: `Demo errand ${k}.${i}`, done: true, doneAt: at(k, 17, i * 9).getTime(), created: at(k + 1, 9).getTime() });
    if (k % 7 === 3) tasks.push({ id: `r${k}`, text: 'Send the weekly demo report', done: true, doneAt: at(k, 16, 40).getTime(), created: at(k, 8).getTime(), est: 30 });
    if (wk && rnd() < 0.75) focus.push({ id: `f${k}`, title: 'Demo deep work', start: at(k, 13).getTime(), end: at(k, 14).getTime(), plan: 50, mins: 25 + Math.floor(rnd() * 4) * 25, full: true, outcome: 'progress', distractions: rnd() < 0.4 ? ['phone'] : [] });
    if (rnd() < 0.6) habitLog[D(k)] = { h1: 1, ...(rnd() < 0.5 ? { h2: 1 } : {}) };
    if (rnd() < 0.5) days[D(k)] = { focus: 'One demo thing' };
    if (rnd() < 0.35) spend.push({ id: `sp${k}`, date: D(k), scope: 'business', label: ['Demo ads', 'Demo hosting', 'Demo food'][k % 3], usd: 8 + Math.floor(rnd() * 50) });
    if (wk) for (let i = 0; i < Math.floor(rnd() * 6); i++) log.push({ t: at(k, 15, i * 4).getTime(), id: `L${1 + (i % 4)}`, k: 'dial', o: 'no answer' });
  }
  for (const k of [80, 50, 20]) income.push({ id: `i${k}`, date: D(k), src: 'mercury', label: 'Demo Bakery', usd: 600 }, { id: `j${k}`, date: D(k), src: 'job', label: 'Demo job', usd: 1400 });
  spend.push({ id: 'big', date: D(1), scope: 'business', label: 'Demo camera', usd: 640 });
  tasks.push({ id: 'o1', text: 'Send the Demo Bakery proposal', prio: 1, due: D(-1), est: 45, goal: 'g1', dept: 'agency', created: at(3).getTime() }, { id: 'o2', text: 'Film the demo video', prio: 2, due: D(4), est: 90, created: at(20).getTime(), history: [1, 2, 3].map((i) => ({ t: at(4 + i).getTime(), a: 'due', d: 'moved' })) },
    { id: 'o3', text: 'Pick the demo logo', prio: 2, status: 'today', est: 10, created: at(2).getTime() }, { id: 'o4', text: 'Edit the demo video', prio: 2, deps: ['o2'], est: 60, created: at(9).getTime() }, { id: 'o5', text: 'Book the demo dentist', status: 'inbox', created: at(6).getTime() });
  events.push({ id: 'n1', title: 'Demo planning', cal: 'work', day: D(0), start: '19:30', end: '20:00', repeat: 'none' }, { id: 'n2', title: 'Demo visit', cal: 'work', day: D(-1), start: '10:00', end: '11:00', repeat: 'none' });
  const planner = { events, focus, habitLog, days, habits: [{ id: 'h1', name: 'Demo walk', per: 'day', created: D(DAYS) }, { id: 'h2', name: 'Demo reading', per: 'day', created: D(DAYS) }], goals: [{ id: 'g1', level: 'quarter', title: 'Three demo clients', metric: 'number', cur: 1, goal: 3, unit: 'clients', deadline: D(-40), created: D(50), obstacles: 'Not enough demo calls each week' }], waiting: [], prefs: { wake: '07:00', sleep: '23:00', daySet: true }, updated: now };
  return {
    'ren.planner.v2': planner, 'ren.planner.tasks': tasks,
    'ren.money.v1': { income, spend, recur: [{ id: 'r1', label: 'Demo editor', usd: 55, kind: 'subscription', scope: 'business', day: 28, start: ym(80) }, { id: 'r2', label: 'Demo editor pro', usd: 30, kind: 'subscription', scope: 'business', day: 3, start: ym(80) }, { id: 'r3', label: 'Demo phone plan', usd: 40, kind: 'bill', scope: 'personal', day: 30, start: ym(80), essential: true }], goals: [{ id: 'mg', label: 'Demo cushion', target: 5000, saved: 1200 }], plan: {} },
    'agency.offers.v1': { clients: [{ id: 'c1', name: 'Demo Bakery', package: 'growth', monthly: 600, start: D(80), active: true }], invoices: [{ id: 'v1', client: 'Demo Bakery', what: 'Demo month', amount: 600, due: D(9), made: D(23) }] },
    'agency.crm.v1': { leads: { L1: { stage: 'callback', callback: D(0) }, L2: { stage: 'demo' } }, log: [{ id: 'L2', stage: 'demo', d: D(8) }, { id: 'L1', stage: 'callback', d: D(3) }] },
    'agency.calls.v1': { leads: [1, 2, 3, 4].map((i) => ({ id: `L${i}`, name: `Demo Shop ${i}` })), log },
    'jarvis.assistant.v1': { facts: [{ id: 'x', text: 'A demo fact' }], todos: [], reminders: [] },
  };
}
export const storage = (o) => ({ getItem: (k) => (o && k in o ? JSON.stringify(o[k]) : null), setItem(k, v) { o[k] = JSON.parse(v); }, removeItem(k) { delete o[k]; } });
