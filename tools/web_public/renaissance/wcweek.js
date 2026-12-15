/* WEEKLY COMMAND: the Planner's landing page (owner directive 2026-12-14, references 01 + 02; SPEC section 3).
 * The week (Mon-Sun) with prev / next / this week, the 7-day strip (black selected + a blue underline, event dot, deadline mark),
 * Appointments of the selected day, Goals (This Week) tied to their larger objective, Priorities (This Week) 1-2-3, Upcoming Tasks (5),
 * Habit Progress (only the habits he picks), Wins This Week, Key Deadlines (next 3, time left, status), Waiting On, and the Weekly
 * Review / Blockers summary (the detailed reviews live under More > Reviews).
 * Everything is his own entries on this phone, plus read-only rows that say their source: the bots' high-impact news (nq/news_week.json),
 * the PC report (ren-live.js: the MFFU 7-day rule, account milestones) and the money file (real payouts). No sample data. */
import * as C from './plancore.js?v=3';
import { A, h, clear, now, save, commit, snap, sheet, closeSheet, closeAll, repaintSheet, toast, icon, ico, btn, field, select, openTask, toggleDone, quickAdd,
  wcPanel, wcCheck, wcNum, wcBar, wcProg, wcChip, wcBtn, wcEmpty, wcMore, wcStrip, textSheet, CAT_ICON, catColor, whereOf } from './planui.js?v=3';
import { itemsFor, openItem, openEvent } from './plancal.js?v=4';

const md = (d) => `${C.WD[C.dow(d)]}, ${C.MON[Number(d.slice(5, 7)) - 1]} ${Number(d.slice(8))}`;   // 'Mon, Jan 20'
const lines = (s) => String(s || '').split('\n').map((x) => x.replace(/^\s*[-•*]\s*/, '').trim()).filter(Boolean);
const botName = () => { try { return (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior'; } catch (e) { return 'Zlarior'; } };
const usd0 = (x) => '$' + Math.round(Math.abs(x)).toLocaleString('en-US');
let taskFilter = 'week';

/* ------------------------------------------------------------------ shared pieces (Daily uses them too) */
/** the date bar: < label > (+ a 'This week' / 'Today' button when away from now) */
export function dateBar(label, prev, next, back, words) {
  const w = words || ['Previous', 'Next'];
  return h('div', { class: 'wc-datebar' },
    h('button', { type: 'button', class: 'nav', 'aria-label': w[0], title: w[0], onclick: prev }, icon('chev-l')),
    h('div', { class: 'lbl' }, h('b', { text: label, 'aria-live': 'polite' }), back ? h('button', { type: 'button', class: 'back-now', onclick: back[1] }, back[0]) : null),
    h('button', { type: 'button', class: 'nav', 'aria-label': w[1], title: w[1], onclick: next }, icon('chev-r')));
}
/** live deadlines from the PC report (the MFFU 7-day rule), in the phone's time */
export function liveDeadlines() {
  const M = A.M; if (!M || !Array.isArray(M.events)) return [];
  return M.events.filter((e) => e && e.kind === 'own' && C.validDay(e.date)).map((e) => { const L = C.etToLocal(e.date, C.hmOk(e.time) ? e.time : '16:00'); return { title: String(e.title || '').slice(0, 120), day: L.day, time: L.time, src: 'PC report' }; });
}
/** the day marks of the strip: an appointment dot, a deadline mark */
export function stripMarks(T) {
  const dl = C.keyDeadlines(A.st, A.tasks, T.day, liveDeadlines(), { days: 120, back: 60 }), byDay = new Map();
  for (const x of dl) byDay.set(x.day, x.status === 'overdue' ? 'late' : byDay.get(x.day) || 'soon');
  return (d) => {
    let ev = false;
    try { const it = itemsFor(d); ev = it.timed.some((x) => !x.bg && (x.kind === 'event' || x.kind === 'task' || x.kind === 'block')) || it.allDay.some((x) => x.kind === 'event'); } catch (e) { ev = false; }
    return { ev, dl: byDay.get(d) || '' };
  };
}
/** an appointment row (time | category bar | title + where) */
export function apptRow(x, day, T) {
  const w = whereOf(x), past = day < T.day || (day === T.day && C.toMin(x.end || x.start) <= T.min);
  const b = h('button', { type: 'button', class: 'wc-appt' + (past ? ' past' : '') + (x.done ? ' done' : ''), onclick: () => openItem(x), 'aria-label': `${C.fmtTime(x.start)}${x.end ? ' to ' + C.fmtTime(x.end) : ''}: ${x.title}${w.text ? ', ' + w.text : ''}` },
    h('span', { class: 'tm' }, h('span', { text: C.fmtTime(x.start) + (x.end && x.kind !== 'econ' ? ' –' : '') }), x.end && x.kind !== 'econ' ? h('span', { text: C.fmtTime(x.end) }) : null),
    h('i', { class: 'cb', 'aria-hidden': 'true' }),
    h('span', { class: 'tx' }, h('b', { text: x.title }), w.text ? h('span', { class: 'wc-meta' }, icon(w.icon), h('span', { text: w.text })) : null));
  b.style.setProperty('--cat', x.kind === 'econ' ? 'var(--c-economic)' : x.kind === 'k7' ? 'var(--c-deadlines)' : x.kind === 'fixed' ? 'var(--c-fixed)' : catColor(x));
  return b;
}
/** a native date picker behind a text label (tap -> the phone's own date wheel) */
function datePick(day, onpick) {
  return h('label', { class: 'wc-datepick side' }, h('span', { text: md(day) }), icon('chev-d'),
    h('input', { type: 'date', value: day, 'aria-label': 'Pick a day', onchange: (e) => { if (C.validDay(e.target.value)) onpick(e.target.value); } }));
}

/* ------------------------------------------------------------------ sheets: weekly goal, priorities, win, waiting-on, task, habits, review */
export function addWeeklyGoal(ws0) {
  const T = now(), ws = ws0 || C.weekStart(A.day || T.day), we = C.addDays(ws, 6);
  const parents = A.st.goals.filter((g) => !g.archived && !g.done && g.level !== 'week' && g.level !== 'day');
  textSheet('New weekly goal', [
    { k: 'title', label: 'Goal for the week of ' + C.weekLabel(ws), placeholder: 'e.g. Close 2 new opportunities', max: 120 },
    { k: 'parent', label: 'Serves (the larger objective)', value: '', options: [['', parents.length ? 'None' : 'None yet (add quarterly or annual goals under Goals)'], ...parents.map((g) => [g.id, `${g.title} (${(C.LEVELS.find((l) => l[0] === g.level) || [, ''])[1]})`])] },
  ], (v) => {
    const g = C.normGoal({ title: v.title, level: 'week', parent: v.parent, deadline: we, created: T.day, metric: 'auto' });
    if (!g) { toast('Give the goal a name'); return false; }
    if (C.weekGoals(A.st.goals, ws).length >= 5) toast('That makes more than five this week: keep it to what matters');
    const u = snap(); A.st.goals.push(g); commit('Weekly goal added', u);
  }, { saveLabel: 'Add goal' });
}
export function editPriorities(ws0) {
  const ws = ws0 || C.weekStart(A.day || now().day), P = C.weekPlan(A.st, ws).priorities;
  textSheet('Priorities (This Week)', [0, 1, 2].map((i) => ({ k: 'p' + i, label: `Priority ${i + 1}`, value: P[i].text, max: 140, placeholder: i === 0 ? 'The one outcome that matters most' : 'An important outcome, not a small task' })), (v) => {
    const u = snap(), W = C.weekRef(A.st, ws);
    W.priorities = [0, 1, 2].map((i) => { const t = C.clip(v['p' + i], 140), old = W.priorities[i]; return { text: t, done: !!t && t === old.text && old.done }; });
    W.at = Date.now(); commit('Priorities saved', u);
  }, { lead: `Week of ${C.weekLabel(ws)}. The three outcomes that would make this week a success.`, saveLabel: 'Save priorities' });
}
export function addWin(win) {
  const T = now(), w = win || null;
  textSheet(w ? 'Win' : 'New win', [
    { k: 'text', label: 'What did you achieve?', value: w ? w.text : '', max: 160, placeholder: 'e.g. Received the first trading payout' },
    { k: 'kind', label: 'Kind', value: w ? w.kind : 'milestone', options: C.WIN_KINDS },
    { k: 'day', label: 'Day', type: 'date', value: w ? w.day : (A.day && A.day <= T.day ? A.day : T.day) },
  ], (v) => {
    const n = C.normWin({ id: w ? w.id : '', text: v.text, kind: v.kind, day: C.validDay(v.day) ? v.day : T.day, source: 'manual' });
    if (!n) { toast('Write the win in a few words'); return false; }
    const u = snap();
    if (w) A.st.wins = A.st.wins.map((x) => (x.id === w.id ? n : x)); else A.st.wins.push(n);
    commit(w ? 'Win saved' : 'Win recorded', u);
  }, { saveLabel: w ? 'Save' : 'Add win', extra: w ? btn('Delete', () => { const u = snap(); A.st.wins = A.st.wins.filter((x) => x.id !== w.id); closeSheet(); commit('Win deleted', u); }, 'danger') : null, lead: w ? '' : 'Milestones and meaningful achievements only: a payout, a launch, a finished project, a problem solved.' });
}
export const editWin = (id) => { const w = A.st.wins.find((x) => x.id === id); if (w) addWin(w); };
export function addWaiting(item) {
  const T = now(), x = item || null;
  textSheet(x ? 'Waiting on' : 'New waiting-on', [
    { k: 'text', label: 'What are you waiting for?', value: x ? x.text : '', max: 160, placeholder: 'e.g. Customer feedback on the proposal' },
    { k: 'who', label: 'From whom (a person, agent, customer, service)', value: x ? x.who : '', max: 60 },
    { k: 'due', label: 'Expected by (optional)', type: 'date', value: x ? x.due : '' },
  ], (v) => {
    const n = C.normWaiting({ id: x ? x.id : '', text: v.text, who: v.who, due: v.due, since: x ? x.since : T.day, done: x ? x.done : false, doneAt: x ? x.doneAt : 0 });
    if (!n) { toast('Say what you are waiting for'); return false; }
    const u = snap();
    if (x) A.st.waiting = A.st.waiting.map((y) => (y.id === x.id ? n : y)); else A.st.waiting.push(n);
    commit(x ? 'Saved' : 'Added to Waiting On', u);
  }, { saveLabel: x ? 'Save' : 'Add', extra: x ? btn('Delete', () => { const u = snap(); A.st.waiting = A.st.waiting.filter((y) => y.id !== x.id); closeSheet(); commit('Removed', u); }, 'danger') : null });
}
export const editWaiting = (id) => { const x = A.st.waiting.find((y) => y.id === id); if (x) addWaiting(x); };
/** the quick-add task sheet (natural language: "call Joe fri 3pm 30m !1") */
export function addTaskSheet(opts) {
  const o = opts || {};
  sheet(o.title || 'New task', (b) => {
    b.appendChild(quickAdd({ status: o.status != null ? o.status : 'inbox', id: 'qaSheet', placeholder: o.placeholder || 'e.g. send the Q1 plan fri 10am !1', onadd: (t) => { if (o.onadd) o.onadd(t); closeAll(); } }));
    b.appendChild(h('p', { class: 'hint' }, 'Dates: ', h('code', { text: 'today' }), ' ', h('code', { text: 'fri' }), ' ', h('code', { text: 'dec 22' }), ' · time ', h('code', { text: '3pm' }), ' · length ', h('code', { text: '30m' }),
      ' · priority ', h('code', { text: '!1' }), ' · ', h('code', { text: '#tag' }), ' ', h('code', { text: 'every mon' }), '. Without a date it goes to the Inbox.'));
    setTimeout(() => { const i = document.getElementById('qaSheet'); if (i) try { i.focus(); } catch (e) { /* ok */ } }, 80);
  });
}
export function newHabit(ws) {
  const T = now();
  textSheet('New habit', [
    { k: 'name', label: 'Habit', max: 80, placeholder: 'e.g. Deep work (2 h)' },
    { k: 'per', label: 'How often', value: 'day', options: [['day', 'Every day'], ['week', 'Some days a week']] },
    { k: 'target', label: 'Times a week (for "some days")', value: '3', options: [1, 2, 3, 4, 5, 6].map((n) => [String(n), String(n)]) },
  ], (v) => {
    const x = C.normHabit({ name: v.name, per: v.per, target: v.per === 'day' ? 7 : Number(v.target), created: T.day });
    if (!x) { toast('Name the habit'); return false; }
    const u = snap(); A.st.habits.push(x);
    const W = C.weekRef(A.st, ws), cur = C.habitsShownFor(A.st, ws) || []; W.habitsShown = [...cur, x.id].slice(0, 8);
    commit('Habit added and shown on Weekly', u);
  }, { saveLabel: 'Add habit' });
}
function chooseHabits(ws) {
  sheet('Habits on Weekly', (b) => {
    const live = A.st.habits.filter((x) => !x.archived), cur = new Set(C.habitsShownFor(A.st, ws) || []);
    b.appendChild(h('p', { class: 'lead', text: 'Show only the important ones (up to 8). The full list lives under More > Habits.' }));
    b.appendChild(h('ul', { class: 'wc-list' }, live.map((x) => h('li', { class: 'wc-row' }, wcCheck(cur.has(x.id), (cur.has(x.id) ? 'Hide ' : 'Show ') + x.name, () => {
      const W = C.weekRef(A.st, ws), s = new Set(C.habitsShownFor(A.st, ws) || []);
      if (s.has(x.id)) s.delete(x.id); else if (s.size < 8) s.add(x.id); else { toast('Up to 8 on Weekly'); return; }
      W.habitsShown = live.map((y) => y.id).filter((id) => s.has(id)); W.at = Date.now(); save(); A.render(); repaintSheet();
    }), h('span', { class: 'main' }, h('span', { class: 't', text: x.name }), h('span', { class: 'wc-meta', text: x.per === 'day' ? 'every day' : `${x.target}× a week` }))))));
    b.appendChild(h('div', { class: 'sh-foot' }, btn('Done', () => closeAll(), 'pri'), btn('New habit', () => { closeAll(); newHabit(ws); }, 'soft')));
  });
}
function editReview(ws) {
  const R = C.weekPlan(A.st, ws).review, we = C.addDays(ws, 6), T = now();
  textSheet('Weekly review', [
    { k: 'done', label: 'Accomplishments (one per line)', value: R.done, rows: 4, placeholder: 'What really moved this week' },
    { k: 'problems', label: 'Problems and blockers', value: R.problems, rows: 3, placeholder: 'What got in the way' },
    { k: 'next', label: 'Next actions', value: R.next, rows: 3, placeholder: 'What happens next' },
  ], (v) => {
    const u = snap(), W = C.weekRef(A.st, ws);
    W.review = { done: v.done.slice(0, 1500), problems: v.problems.slice(0, 1500), next: v.next.slice(0, 1500) }; W.at = Date.now();
    /* the same words as a weekly review entry, so the Reviews page keeps the history (one entry per week, updated) */
    const id = 'rw' + ws.replace(/-/g, ''), a = {}; if (v.done.trim()) a.done = v.done.slice(0, 1500); if (v.problems.trim()) a.loops = v.problems.slice(0, 1500); if (v.next.trim()) a.next = v.next.slice(0, 1500);
    A.st.reviews = A.st.reviews.filter((r) => r.id !== id);
    if (Object.keys(a).length) A.st.reviews.push({ id, kind: 'weekly', day: we < T.day ? we : T.day, a, at: Date.now(), imported: false });
    commit('Weekly review saved', u);
  }, { lead: `Week of ${C.weekLabel(ws)}. Short lines; the detailed history is under More > Reviews.`, saveLabel: 'Save review', noFocus: true });
}
function addDeadline() {
  const T = now();
  textSheet('New deadline', [{ k: 'text', label: 'What is due?', max: 200, placeholder: 'e.g. Q1 plan (final)' }, { k: 'due', label: 'Due', type: 'date', value: C.addDays(T.day, 3) }], (v) => {
    if (!C.validDay(v.due)) { toast('Pick the due date'); return false; }
    const t = C.makeTask({ text: v.text, due: v.due, prio: 2, status: '' }, T.ms); if (!t) { toast('Say what is due'); return false; }
    const u = snap(); A.tasks.push(t); commit('Deadline added (a P2 task)', u);
  }, { lead: 'Saved as an important task with a date. Goals and projects with a deadline show here too.', saveLabel: 'Add deadline' });
}
function openDeadline(x) {
  if (x.kind === 'goal' && A.openGoal) return A.openGoal(x.id);
  if ((x.kind === 'project' || x.kind === 'milestone') && A.openProject) return A.openProject(x.id);
  if (x.kind === 'task') return openTask(x.id);
  sheet(x.title, (b) => { b.appendChild(h('p', { class: 'lead', text: `${C.dayLong(x.day)}${x.time ? ' · ' + C.fmtTime(x.time) : ''} (your phone's time)` })); b.appendChild(h('p', { class: 'src', text: 'From the live PC report (the MFFU 7-day rule). The accounts are on the MFFU page.' })); b.appendChild(h('a', { class: 'btn soft', href: 'mffu.html' }, 'Open MFFU accounts')); });
}
function allDeadlines(T) {
  sheet('Key deadlines', (b) => {
    const L = C.keyDeadlines(A.st, A.tasks, T.day, liveDeadlines(), { days: 90 });
    if (!L.length) { b.appendChild(wcEmpty('No deadlines in the next 90 days.', 'Add deadline', () => { closeAll(); addDeadline(); })); return; }
    b.appendChild(h('ul', { class: 'wc-list' }, L.map((x) => h('li', {}, dlRow(x, () => { closeAll(); openDeadline(x); })))));
  });
}
function allWaiting() {
  sheet('Waiting on', (b) => {
    const open = C.waitingOpen(A.st, A.tasks), done = A.st.waiting.filter((x) => x.done).sort((a, c) => c.doneAt - a.doneAt).slice(0, 20);
    if (!open.length) b.appendChild(wcEmpty('Nothing pending from others.', 'Add waiting-on', () => { closeAll(); addWaiting(); }));
    else b.appendChild(h('ul', { class: 'wc-list' }, open.map((x) => waitRow(x, now()))));
    if (done.length) b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Received', h('span', { class: 'n', text: String(done.length) })),
      h('ul', { class: 'wc-list' }, done.map((x) => h('li', { class: 'wc-row done' }, wcCheck(true, 'Not received yet: ' + x.text, () => { x.done = false; x.doneAt = 0; save(); A.render(); repaintSheet(); }, { round: true }), h('span', { class: 'main' }, h('span', { class: 't', text: x.text }), x.who ? h('span', { class: 'wc-meta', text: x.who }) : null))))));
    b.appendChild(h('div', { class: 'sh-foot' }, btn('Add waiting-on', () => { closeAll(); addWaiting(); }, 'pri')));
  });
}
function allWins(T) {
  sheet('Wins', (b) => {
    const W = A.st.wins.slice().sort((a, c) => c.day.localeCompare(a.day));
    if (!W.length) b.appendChild(wcEmpty('No wins recorded yet.', 'Add win', () => { closeAll(); addWin(); }));
    else b.appendChild(h('ul', { class: 'wc-list' }, W.slice(0, 60).map((w) => h('li', { class: 'wc-row' }, ico('check', 'sm'), h('button', { type: 'button', class: 'main', onclick: () => { closeAll(); addWin(w); } }, h('span', { class: 't', text: w.text }), h('span', { class: 'wc-meta', text: `${C.dayWord(w.day, T.day)} · ${(C.WIN_KINDS.find((k) => k[0] === w.kind) || [, ''])[1]}` }))))));
    b.appendChild(h('div', { class: 'sh-foot' }, btn('Add win', () => { closeAll(); addWin(); }, 'pri')));
  });
}

/* ------------------------------------------------------------------ rows */
function dlRow(x, onclick) {
  const tone = x.status === 'overdue' ? 'red' : x.status === 'today' || x.status === 'soon' ? 'amber' : 'blue';
  const sub = [md(x.day), x.kind === 'live' ? 'PC report' : x.kind === 'milestone' && x.sub ? x.sub : x.kind === 'project' ? 'project' : x.kind === 'goal' ? 'goal' : ''].filter(Boolean).join(' · ');
  return h('button', { type: 'button', class: 'wc-dl', onclick, 'aria-label': `${x.title}, due ${C.dayLong(x.day)}, ${x.status === 'overdue' ? 'overdue' : x.leftText + ' left'}` },
    icon('calendar'), h('span', {}, h('b', { text: x.title }), h('span', { class: 'wc-meta', text: sub })), wcChip(x.leftText, tone));
}
function waitRow(x, T) {
  const since = x.since ? C.daysBetween(x.since, T.day) : null;
  const meta = [x.who, since != null && since > 0 ? `${since}d waiting` : '', x.due ? (x.due < T.day ? 'expected ' + C.dayWordLc(x.due, T.day) + ' (late)' : 'expected ' + C.dayWordLc(x.due, T.day)) : '', x.kind === 'task' ? 'task' : ''].filter(Boolean).join(' · ');
  const resolve = () => {
    const u = snap();
    if (x.kind === 'task') { C.setStatus(A.tasks, [x.id], '', T.ms); commit('No longer waiting: back in your tasks', u); return; }
    const y = A.st.waiting.find((z) => z.id === x.id); if (y) { y.done = true; y.doneAt = T.ms; } commit('Received', u);
  };
  return h('li', { class: 'wc-row' }, wcCheck(false, 'Received: ' + x.text, resolve, { round: true }),
    h('button', { type: 'button', class: 'main', onclick: () => (x.kind === 'task' ? openTask(x.id) : editWaiting(x.id)) }, h('span', { class: 't', text: x.text }), meta ? h('span', { class: 'wc-meta' + (x.due && x.due < T.day ? ' late' : ''), text: meta }) : null));
}
function habitIcon(name) {
  const n = name.toLowerCase();
  return /gym|workout|exercise|train|lift|run|walk|swim|move/.test(n) ? 'dumbbell' : /read|book|study|learn/.test(n) ? 'book' : /sleep|bed|rest/.test(n) ? 'bed'
    : /deep work|focus|write|code/.test(n) ? 'laptop' : /plan|journal|meditat|mind|review|gratitude/.test(n) ? 'leaf' : /money|save|budget/.test(n) ? 'coin' : 'checkcircle';
}
/** real milestones from the live PC report and the money file (read-only, labeled): never invented */
function liveWins() {
  const M = A.M, out = []; if (!M) return out;
  const a = M.atlas, z = M.lit;
  if (a && a.kind === 'funded') out.push({ text: a.toGo === 0 ? 'ATLAS reached its first-payout line' : 'ATLAS passed its eval (now sim-funded)', src: 'PC report' });
  if (z && z.toGo === 0) out.push({ text: `${botName()} 50K reached its profit target`, src: 'PC report' });
  if (typeof A.paid === 'number' && A.paid > 0) out.push({ text: `Real payouts received: ${usd0(A.paid)} so far`, src: 'money file' });
  return out;
}

/* ------------------------------------------------------------------ the page */
export function renderWeekly(root) {
  const T = now(); if (!C.validDay(A.day || '')) A.day = T.day;
  const st = A.st, ws = C.weekStart(A.day), we = C.addDays(ws, 6), cur = C.weekStart(T.day) === ws, days = [0, 1, 2, 3, 4, 5, 6].map((k) => C.addDays(ws, k));
  const move = (k) => { A.day = C.addDays(A.day, k); A.render(); };
  root.appendChild(dateBar(C.weekLabel(ws), () => move(-7), () => move(7), cur ? null : ['This week', () => { A.day = T.day; A.render(); }], ['Previous week', 'Next week']));
  root.appendChild(wcStrip(days, A.day, (d) => { A.day = d; A.render(); }, stripMarks(T), T.day));

  /* 1. Appointments | Goals + Priorities */
  const grid = h('div', { class: 'wc-grid2' }), col = h('div', { class: 'wc-col' });
  grid.append(appointments(T), col); col.append(goalsPanel(T, ws), prioritiesPanel(ws));
  root.appendChild(grid);
  /* 2. Upcoming Tasks | Habit Progress */
  root.appendChild(h('div', { class: 'wc-grid2 even pair' }, upcoming(T, ws, we, cur), habitsPanel(T, ws, we)));
  /* 3. Wins | Key Deadlines | Waiting On */
  root.appendChild(h('div', { class: 'wc-grid3' }, winsPanel(T, ws, cur), deadlinesPanel(T), waitingPanel(T)));
  /* 4. Weekly Review / Blockers */
  root.appendChild(reviewPanel(T, ws, we));
}

function appointments(T) {
  const day = A.day, it = itemsFor(day), rows = it.timed.filter((x) => !x.bg && x.kind !== 'task' && x.kind !== 'block'), all = it.allDay.filter((x) => x.kind === 'event');
  /* appointments = calendar entries (yours, news, the 7-day rule); tasks live in Upcoming Tasks, deadlines in Key Deadlines */
  const p = wcPanel({ icon: 'calendar', title: 'Appointments', side: datePick(day, (d) => { A.day = d; A.render(); }), id: 'wcAppts' });
  if (all.length) p.appendChild(h('div', { class: 'wc-alld' }, all.slice(0, 6).map((x) => { const b = h('button', { type: 'button', onclick: () => openItem(x), title: x.title }, x.title); b.style.setProperty('--cat', x.kind === 'event' ? catColor(x) : 'var(--c-deadlines)'); return b; })));
  if (!rows.length) p.appendChild(wcEmpty(`No appointments on ${md(day)}.`, 'Add appointment', () => openEvent(null, { day: day < T.day ? T.day : day, start: '09:00' })));
  else {
    /* five rows like ref 01 (the page stays one screen); today starts at what has not ended yet; the full day is on Daily */
    const MAX = 5; let from = 0;
    if (day === T.day && rows.length > MAX) { const i = rows.findIndex((x) => (x.end ? C.toMin(x.end) : C.toMin(x.start) + 30) > T.min); from = i < 0 ? rows.length - MAX : Math.min(i, rows.length - MAX); }
    p.appendChild(h('ul', { class: 'wc-list' }, rows.slice(from, from + MAX).map((x) => h('li', {}, apptRow(x, day, T)))));
    if (rows.length > MAX) p.appendChild(wcMore(`All ${rows.length} on this day`, () => A.go('daily', { day })));
    p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => openEvent(null, { day: day < T.day ? T.day : day, start: '09:00' }) }, icon('plus'), 'Add appointment'));
    if (rows.some((x) => x.kind === 'econ')) p.appendChild(h('p', { class: 'wc-src', text: 'News rows: the bots\' high-impact calendar (nq/news_week.json), in your phone\'s time.' }));
  }
  return p;
}
function goalsPanel(T, ws) {
  const G = C.weekGoals(A.st.goals, ws).slice(0, 5), done = G.filter((g) => g.done).length;
  const p = wcPanel({ icon: 'target', title: 'Goals', q: '(This Week)', go: () => A.go('goals'), goLabel: 'Open Goals', id: 'wcGoals' });
  if (!G.length) { p.appendChild(wcEmpty('No weekly goals yet. Up to five outcomes for this week, each tied to a bigger goal.', 'Add weekly goal', () => addWeeklyGoal(ws))); return p; }
  const ctx = { tasks: A.tasks, goals: A.st.goals, fin: A.fin, paid: A.paid, accts: { lit: A.M && A.M.lit, atlas: A.M && A.M.atlas } };
  p.appendChild(h('ul', { class: 'wc-list' }, G.map((g) => {
    // one line per goal like refs 01-02; the bigger goal it serves (and its %) is read out and shown in Goals
    const chain = C.goalChain(A.st.goals, g), pr = C.goalProgress(g, ctx), meta = [chain.length ? 'for ' + chain[0].title : '', !g.done && pr.pct != null ? pr.pct + '%' : ''].filter(Boolean).join(', ');
    return h('li', { class: 'wc-row' + (g.done ? ' done' : '') }, wcCheck(g.done, (g.done ? 'Not done: ' : 'Done: ') + g.title, () => { const u = snap(); g.done = !g.done; commit(g.done ? 'Weekly goal done' : 'Goal reopened', u); }),
      h('button', { type: 'button', class: 'main', onclick: () => A.openGoal && A.openGoal(g.id), 'aria-label': meta ? `${g.title}, ${meta}` : g.title }, h('span', { class: 't', text: g.title })));
  })));
  p.append(...wcProg(done, G.length, 'completed'));
  if (G.length < 5) p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => addWeeklyGoal(ws) }, icon('plus'), 'Add weekly goal'));
  return p;
}
function prioritiesPanel(ws) {
  const W = C.weekPlan(A.st, ws), set = W.priorities.map((x, i) => ({ ...x, i })).filter((x) => x.text);
  const p = wcPanel({ icon: 'bolt', title: 'Priorities', q: '(This Week)', go: () => editPriorities(ws), goLabel: 'Edit priorities', id: 'wcPrios' });
  if (!set.length) { p.appendChild(wcEmpty('Set the three outcomes that matter most this week.', 'Set priorities', () => editPriorities(ws))); return p; }
  p.appendChild(h('ul', { class: 'wc-list' }, set.map((x) => h('li', { class: 'wc-row' + (x.done ? ' done' : '') },
    wcNum(x.i + 1, x.i === 0, () => { const u = snap(), R = C.weekRef(A.st, ws); R.priorities[x.i].done = !R.priorities[x.i].done; R.at = Date.now(); commit(R.priorities[x.i].done ? 'Priority done' : 'Priority reopened', u); }, (x.done ? 'Not done: ' : 'Done: ') + x.text, x.done),
    h('button', { type: 'button', class: 'main', onclick: () => editPriorities(ws) }, h('span', { class: 't', text: x.text }))))));
  if (set.length < 3) p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => editPriorities(ws) }, icon('plus'), `Add priority ${set.length + 1}`));
  return p;
}
function upcoming(T, ws, we, cur) {
  const open = A.tasks.filter((t) => !t.done && t.status !== 'someday');
  const F = { week: (t) => t.due && t.due <= we && (t.due >= ws || (cur && C.isOverdue(t, T.day))), '7': (t) => t.due && t.due >= T.day && t.due <= C.addDays(T.day, 6), overdue: (t) => C.isOverdue(t, T.day), all: (t) => true };
  const L = open.filter(F[taskFilter] || F.week).sort(C.sortTasks);
  const sel = select([['week', 'This Week'], ['7', 'Next 7 days'], ['overdue', 'Overdue'], ['all', 'All open']], taskFilter, (v) => { taskFilter = v; A.render(); }, { 'aria-label': 'Which tasks', class: 'side' });
  const p = wcPanel({ icon: 'calcheck', title: 'Upcoming Tasks', side: sel, id: 'wcTasks' });
  if (!L.length) p.appendChild(wcEmpty(taskFilter === 'overdue' ? 'Nothing overdue.' : taskFilter === 'all' ? 'No open tasks.' : 'No tasks due in this range.', 'Add task', () => addTaskSheet()));
  else p.appendChild(h('ul', { class: 'wc-list' }, L.slice(0, 5).map((t) => {
    const late = C.isOverdue(t, T.day);
    return h('li', { class: 'wc-row' }, wcCheck(false, 'Done: ' + t.text, () => toggleDone(t.id)),
      h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text })),   // one line like ref 01: the name, and the day on the right (the editor has the rest)
      t.due ? h('span', { class: 'r' + (late ? ' late' : ' m'), text: late ? 'Late · ' + md(t.due).slice(5) : md(t.due) }) : h('span', { class: 'r m', text: 'Anytime' }));
  })));
  p.appendChild(wcMore(`All tasks (${open.length})`, () => A.go('tasks')));
  return p;
}
function habitsPanel(T, ws, we) {
  const live = A.st.habits.filter((x) => !x.archived), shown = C.habitsShownFor(A.st, ws);
  const p = wcPanel({ icon: 'layers', title: 'Habit Progress', q: '(This Week)', go: () => A.go('more/habits'), goLabel: 'Open Habits', id: 'wcHabits' });
  if (!live.length) { p.appendChild(wcEmpty('No habits yet. Add the few that matter, then track them here.', 'Add habit', () => newHabit(ws))); return p; }
  const H = (shown || []).map((id) => live.find((x) => x.id === id)).filter(Boolean);
  if (!H.length) { p.appendChild(wcEmpty('Pick the important habits to track on Weekly.', 'Choose habits', () => chooseHabits(ws))); return p; }
  const last = we < T.day ? we : T.day;
  p.appendChild(h('ul', { class: 'wc-list' }, H.map((x) => {
    let n = 0; for (let d = ws; d <= last && d <= we; d = C.addDays(d, 1)) if (A.st.habitLog[d] && A.st.habitLog[d][x.id]) n++;
    const tgt = x.per === 'week' ? x.target : 7, pct = Math.min(100, Math.round((n / tgt) * 100));
    return h('li', { class: 'wc-hab' }, icon(habitIcon(x.name)), h('span', { class: 'nm' }, h('span', { text: x.name }), wcChip(`${n} of ${tgt}`, 'line')), h('span', { class: 'pc', text: pct + '%' }), wcBar(pct, `${x.name}: ${n} of ${tgt} this week`, pct >= 100 ? 'green' : ''));
  })));
  p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => chooseHabits(ws) }, icon('sliders'), 'Choose habits'));
  return p;
}
function winsPanel(T, ws, cur) {
  const mine = C.winsOfWeek(A.st, ws), live = cur ? liveWins() : [];
  const p = wcPanel({ icon: 'trophy', title: 'Wins This Week', go: () => allWins(T), goLabel: 'All wins', id: 'wcWins', cls: 'wc-wins' });
  if (!mine.length && !live.length) { p.appendChild(wcEmpty('No wins logged yet. Record what really moved: a payout, a launch, a solved problem.', 'Add win', () => addWin())); return p; }
  const ul = h('ul', { class: 'wc-list' });
  for (const w of mine.slice(0, 5)) ul.appendChild(h('li', { class: 'wc-row' }, ico('check', 'sm'), h('button', { type: 'button', class: 'main', onclick: () => addWin(w) }, h('span', { class: 't', text: w.text }))));
  for (const w of live) ul.appendChild(h('li', { class: 'wc-row' }, ico('check', 'sm'), h('span', { class: 'main' }, h('span', { class: 't', text: w.text }), h('span', { class: 'wc-meta', text: 'From the ' + w.src }))));
  p.appendChild(ul);
  p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => addWin() }, icon('plus'), 'Add win'));
  return p;
}
function deadlinesPanel(T) {
  const L = C.keyDeadlines(A.st, A.tasks, T.day, liveDeadlines(), { days: 60 }).filter((x) => x.day >= T.day || x.status === 'overdue').slice(0, 3);
  const p = wcPanel({ icon: 'flag', title: 'Key Deadlines', go: () => allDeadlines(T), goLabel: 'All deadlines', id: 'wcDeadlines' });
  if (!L.length) { p.appendChild(wcEmpty('No deadlines ahead. Give a goal, project or important task a date.', 'Add deadline', addDeadline)); return p; }
  p.appendChild(h('ul', { class: 'wc-list' }, L.map((x) => h('li', {}, dlRow(x, () => openDeadline(x))))));
  return p;
}
function waitingPanel(T) {
  const L = C.waitingOpen(A.st, A.tasks);
  const p = wcPanel({ icon: 'hourglass', title: 'Waiting On', go: allWaiting, goLabel: 'All waiting-on', id: 'wcWaiting' });
  if (!L.length) { p.appendChild(wcEmpty('Nothing pending from others. Add what depends on someone else: a reply, a payment, an approval.', 'Add waiting-on', () => addWaiting())); return p; }
  p.appendChild(h('ul', { class: 'wc-list' }, L.slice(0, 4).map((x) => waitRow(x, T))));
  p.appendChild(L.length > 4 ? wcMore(`${L.length - 4} more`, allWaiting) : h('button', { type: 'button', class: 'wc-more', onclick: () => addWaiting() }, icon('plus'), 'Add waiting-on'));
  return p;
}
function reviewPanel(T, ws, we) {
  const R = C.weekPlan(A.st, ws).review, D = lines(R.done), Pb = lines(R.problems), N = lines(R.next);
  const p = wcPanel({ icon: 'doc', title: 'Weekly Review / Blockers', go: () => A.go('more/reviews'), goLabel: 'Open Reviews', id: 'wcReview' });
  /* facts from his own entries this week (counted, not judged) */
  const last = we < T.day ? we : T.day, inWeek = (ms) => { if (!ms) return false; const d = C.dayOf(new Date(ms)); return d >= ws && d <= last; };
  const tDone = A.tasks.filter((t) => t.done && inWeek(t.doneAt)).length, G = C.weekGoals(A.st.goals, ws), gDone = G.filter((g) => g.done).length, wins = C.winsOfWeek(A.st, ws).length;
  const facts = [`${tDone} task${tDone === 1 ? '' : 's'} done`, G.length ? `${gDone} of ${G.length} weekly goals` : '', wins ? `${wins} win${wins === 1 ? '' : 's'}` : ''].filter(Boolean).join(' · ');
  if (!D.length && !Pb.length && !N.length) {
    p.appendChild(wcEmpty('No review for this week yet. Three short notes: what moved, what blocked, what is next.', 'Write weekly review', () => editReview(ws)));
    p.appendChild(h('p', { class: 'wc-src', text: 'This week so far: ' + facts + '.' }));
    return p;
  }
  p.appendChild(h('div', { class: 'wc-two' },
    h('div', {}, h('h4', {}, icon('chart'), 'Weekly Review'), D.length ? h('ul', { class: 'wc-bul' }, D.slice(0, 5).map((x) => h('li', { text: x }))) : h('p', { class: 'wc-meta', text: 'No accomplishments written yet.' })),
    h('div', {}, h('h4', {}, icon('warn'), 'Blockers & Next Steps'), Pb.length ? h('ul', { class: 'wc-bul warn' }, Pb.slice(0, 4).map((x) => h('li', { text: x }))) : null,
      N.length ? h('ul', { class: 'wc-bul next', style: Pb.length ? 'margin-top:6px' : null }, N.slice(0, 4).map((x) => h('li', { text: x }))) : null, !Pb.length && !N.length ? h('p', { class: 'wc-meta', text: 'No blockers written.' }) : null)));
  p.appendChild(h('p', { class: 'wc-src', text: 'Counted from your entries: ' + facts + '.' }));
  p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => editReview(ws) }, icon('pen'), "Edit this week's review"));
  return p;
}
