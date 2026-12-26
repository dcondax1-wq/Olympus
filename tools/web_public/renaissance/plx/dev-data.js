/* Made-up planner data for the workshop (dev.html) only: never shipped into the planner, never his. day = today, C = plancore. */
export function sample(kind, C, today) {
  const d = (n) => C.addDays(today, n), T = Date.now(), H = 36e5;
  if (kind === 'empty') return { tasks: [], st: C.blank() };
  const mon = C.weekStart(today);
  const tasks = [
    { id: 's1', text: 'Send the quote to the dentist', due: today, prio: 1, est: 45, dept: 'business', energy: 'high' },
    { id: 's2', text: 'Call the bank', due: today, time: '15:00', est: 20, dept: 'money' },
    { id: 's3', text: 'Review two demo sites', status: 'today', est: 60, dept: 'business', block: { day: today, start: '13:30', end: '14:30' } },
    { id: 's4', text: 'Groceries', status: 'today', est: 40, dept: 'personal', energy: 'low' },
    { id: 's5', text: 'Old invoice', due: d(-2), prio: 2, est: 15, dept: 'money' },
    { id: 's6', text: 'Write the landing page', due: d(1), prio: 1, est: 90, dept: 'business', energy: 'high' },
    { id: 's7', text: 'Book the dentist', status: 'inbox' }, { id: 's8', text: 'Read 20 pages', due: today, est: 30, dept: 'personal', recur: { f: 'day', n: 1 } },
    { id: 's9', text: 'Answer from the accountant', status: 'waiting', due: d(3) }, { id: 's10', text: 'Learn a new kitchen recipe', status: 'someday' },
    ...Array.from({ length: 18 }, (_, i) => ({ id: 'sd' + i, text: ['Follow-up calls', 'Fix the menu', 'Gym', 'Invoice sent', 'Notes from the call', 'Clean the desk'][i % 6], done: true, doneAt: T - (i * 19 + 3) * H, due: d(-Math.floor((i * 19 + 3) / 24)), est: [25, 45, 60, 10, 30, 15][i % 6], dept: ['business', 'business', 'fitness', 'money', 'business', 'personal'][i % 6] })),
  ].map((t, i) => ({ created: T - (40 - i) * H, ...t }));
  if (kind === 'huge') for (let i = 0; i < 600; i++) tasks.push({ id: 'h' + i, text: `A long list, line ${i + 1}: ${'something that needs a decision '.repeat(1 + (i % 4))}`, due: d((i % 60) - 20), done: i % 3 === 0, doneAt: i % 3 === 0 ? T - i * H : 0, est: 15 + (i % 6) * 15, prio: i % 4, created: T - i * H });
  const raw = {
    events: [{ id: 'e1', title: 'Gym', cal: 'fitness', day: d(-30), start: '07:00', end: '08:00', repeat: 'weekdays' }, { id: 'e2', title: 'Lunch', cal: 'personal', day: today, start: '12:00', end: '13:00', repeat: 'none' },
      { id: 'e3', title: 'Site call', cal: 'business', day: today, start: '16:30', end: '17:00', repeat: 'none', loc: 'Zoom' }, { id: 'e4', title: 'Family dinner', cal: 'personal', day: d(1), start: '18:30', end: '20:00', repeat: 'none' }],
    goals: [{ id: 'g1', title: 'First 5 website clients', level: 'quarter', deadline: d(90), metric: 'number', cur: 1, goal: 5, unit: 'clients', next: 'Send the quote to the dentist' }, { id: 'g2', title: 'Train 4 times a week', level: 'month', deadline: d(20) }],
    habits: [{ id: 'h1', name: 'Gym', created: d(-60) }, { id: 'h2', name: 'Read', created: d(-60) }, { id: 'h3', name: 'Plan the day', created: d(-60) }], habitLog: {},
    focus: Array.from({ length: 24 }, (_, i) => ({ id: 'f' + i, task: 's' + (1 + (i % 6)), start: T - (i * 17 + 2) * H, mins: [25, 50, 25, 90][i % 4], plan: [25, 50, 25, 90][i % 4], full: i % 5 !== 4, outcome: i % 3 ? 'done' : 'progress' })),
    wins: [{ id: 'w1', text: 'Second demo call booked', kind: 'business', day: mon }], waiting: [{ id: 'q1', text: 'Logo files', who: 'the print shop', done: false }],
    prefs: { wake: '07:00', sleep: '22:30', daySet: true, fixed: [{ label: 'Work', days: [1, 2, 3, 4, 5], start: '09:00', end: '11:30', kind: 'work' }] },
  };
  for (let i = 0; i < 40; i++) { const day = d(-i); raw.habitLog[day] = { h1: i % 7 < 4 ? 1 : 0, h2: i % 5 !== 2 ? 1 : 0, h3: i % 3 !== 1 ? 1 : 0 }; }
  return { tasks: C.normTasks(tasks), st: C.normState(raw) };
}
