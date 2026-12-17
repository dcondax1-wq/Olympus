/* PROJECT MOMENTUM, restyled for WEEKLY COMMAND (wc-depts 2026-12-14: More > Focus / Habits / Reviews call these with { bare: true }, the
 * shell's header names the page): focus (a timer on the current task: objective, distraction capture, notes, history; the week counts FINISHED work),
 * habits (daily or N a week, gentle runs where one missed day is forgiven, never two; yesterday can be filled in) and reviews
 * (morning, evening, weekly prompts saved as entries, with facts computed from his own entries). */
import * as C from './plancore.js?v=5';
import { A, h, clear, now, btn, iconBtn, field, select, seg, bar, sheet, closeSheet, repaintSheet, commit, save, snap, toast, icon, $ } from './planui.js?v=5';

/* ------------------------------------------------------------------ focus */
const mmss = (ms) => { const s = Math.max(0, Math.round(ms / 1000)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
export function timerLeft(tm, ms) { return !tm ? 0 : tm.endsAt ? tm.endsAt - ms : tm.left; }
let pickTask = '', objective = '', notified = 0;
export function focusTask(id) { pickTask = id || ''; }
function startTimer(mins, phase) {
  const T = now(), t = A.tasks.find((x) => x.id === pickTask);
  A.st.timer = { start: T.ms, endsAt: T.ms + mins * 60000, left: 0, plan: mins, task: phase === 'break' ? '' : pickTask, objective: phase === 'break' ? '' : objective, notes: '', distractions: [], phase: phase || 'work' };
  if (t && !t.done && t.stage !== 'doing') t.stage = 'doing';
  notified = 0; commit(phase === 'break' ? `Break: ${mins} min` : `Focus: ${mins} min`);
}
function finish(outcome, full) {
  const T = now(), tm = A.st.timer; if (!tm) return;
  if (tm.phase === 'break') { A.st.timer = null; commit('Break over'); return; }
  const used = full ? tm.plan : Math.max(0, Math.round((tm.plan * 60000 - Math.max(0, timerLeft(tm, T.ms))) / 60000));
  const t = A.tasks.find((x) => x.id === tm.task);
  A.st.focus.push(C.normSession({ id: 's' + T.ms.toString(36), task: tm.task, title: t ? t.text : tm.objective || 'Focus session', objective: tm.objective, start: tm.start, end: T.ms, plan: tm.plan, mins: used, full: !!full, outcome, notes: tm.notes, distractions: tm.distractions }));
  if (t) { t.actual = (t.actual || 0) + used; C.hist(t, 'focus', `${used} min · ${outcome || 'stopped'}`, T.ms); }
  let msg = `Saved: ${C.fmtDur(used)}${full ? '' : ' (ended early)'}`;
  if (t && outcome === 'done' && !t.done) { C.complete(A.tasks, t.id, T.ms, T.day); msg += ' · task done'; }
  A.st.timer = null; commit(msg);
}
/** called every second by the page: the clock text, and the end of a session (once) */
export function tick() {
  const tm = A.st.timer; if (!tm || !tm.endsAt) return;
  const T = now(), left = tm.endsAt - T.ms, c = $('fClock');
  if (c) { c.textContent = mmss(left); const b = $('fBar'); if (b) b.firstChild.style.setProperty('--p', Math.min(100, Math.round(((tm.plan * 60000 - left) / (tm.plan * 60000)) * 100)) + '%'); }
  if (left <= 0 && notified !== tm.start) {
    notified = tm.start;
    const msg = tm.phase === 'break' ? 'Break is over' : 'Focus session complete';
    toast(msg);
    try { if (A.st.prefs.notify && 'Notification' in window && Notification.permission === 'granted') new Notification(msg, { body: tm.objective || 'Olympus planner', tag: 'focus' }); } catch (e) { /* not allowed */ }
    A.render();
  }
}
export function renderFocus(root, o) {
  const T = now(), tm = A.st.timer, P = A.st.prefs, open = A.tasks.filter((t) => !t.done && t.status !== 'someday');
  if (!(o && o.bare)) root.appendChild(h('div', { class: 'sec-h' }, h('h2', { class: 'view-t', text: 'Focus' })));
  const card = h('section', { class: 'card' });
  if (tm) {
    const left = timerLeft(tm, T.ms), t = A.tasks.find((x) => x.id === tm.task), over = left <= 0;
    card.appendChild(h('div', { class: 'timer' }, h('div', { class: 'clock', id: 'fClock', 'aria-live': 'off', text: over ? '0:00' : mmss(left) }),
      h('div', { class: 'ph', text: tm.phase === 'break' ? `Break · ${tm.plan} min` : `${tm.endsAt ? 'Focus' : 'Paused'} · ${tm.plan} min${t ? ' · ' + t.text : ''}` }), (() => { const b = bar(Math.min(100, Math.round(((tm.plan * 60000 - left) / (tm.plan * 60000)) * 100)), 'Session progress'); b.id = 'fBar'; return b; })()));
    if (tm.objective) card.appendChild(h('p', { class: 'lead', style: 'text-align:center', text: 'Objective: ' + tm.objective }));
    if (over && tm.phase !== 'break') {
      card.appendChild(h('p', { class: 'lead', style: 'text-align:center;margin-top:8px', text: 'Session complete. How did it go?' }));
      card.appendChild(h('div', { class: 'sh-foot' }, btn(t ? 'Task done' : 'Done', () => finish('done', true), 'pri'), btn('Made progress', () => finish('progress', true)), btn('Got stuck', () => finish('stuck', true))));
    } else if (over) card.appendChild(h('div', { class: 'sh-foot' }, btn('Back to work', () => { A.st.timer = null; commit(''); }, 'pri')));
    else card.appendChild(h('div', { class: 'sh-foot' },
      tm.endsAt ? btn('Pause', () => { tm.left = tm.endsAt - now().ms; tm.endsAt = 0; commit('Paused'); }) : btn('Resume', () => { tm.endsAt = now().ms + tm.left; tm.left = 0; commit('Resumed'); }, 'pri'),
      tm.phase === 'break' ? btn('End break', () => { A.st.timer = null; commit('Break ended'); }) : btn('Finish now', () => { sheet('End this session?', (b) => { b.appendChild(h('p', { class: 'lead', text: 'Saved as ended early: it counts in your history, not in the finished deep-work total unless the task is done.' })); b.appendChild(h('div', { class: 'sh-foot' }, btn('Task done', () => { closeSheet(); finish('done', false); }, 'pri'), btn('Made progress', () => { closeSheet(); finish('progress', false); }), btn('Got stuck', () => { closeSheet(); finish('stuck', false); }))); }); }),
      btn('Cancel', () => { const undo = snap(); A.st.timer = null; commit('Session cancelled (not saved)', undo); }, 'ghost')));
    if (tm.phase !== 'break') {
      const di = h('input', { type: 'text', maxlength: '120', placeholder: 'A thought or distraction: park it here', 'aria-label': 'Capture a distraction' });
      const add = () => { const v = C.clip(di.value, 120); if (!v) return; tm.distractions.push(v); commit(''); const n = document.querySelector('[aria-label="Capture a distraction"]'); if (n) n.focus(); };
      di.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); add(); } });
      card.appendChild(h('div', { class: 'f', style: 'margin-top:12px' }, h('span', { text: 'Distractions' }), h('div', { class: 'addrow' }, di, btn('Park', add)),
        tm.distractions.length ? h('ul', { class: 'mini' }, tm.distractions.map((x, i) => h('li', {}, h('span', { text: x }), btn('→ Inbox', () => { A.tasks.push(C.makeTask({ text: x, status: 'inbox' }, now().ms)); tm.distractions.splice(i, 1); commit('Sent to Inbox'); }, 'ghost')))) : null));
      card.appendChild(field('Session notes', h('textarea', { rows: '3', maxlength: '1000', value: tm.notes, onchange: (e) => { tm.notes = e.target.value.slice(0, 1000); save(); } })));
    }
  } else {
    if (pickTask && !open.some((t) => t.id === pickTask)) pickTask = '';
    const today = C.lists(A.tasks, T.day), first = [...today.overdue, ...today.today].filter((t) => !t.done);
    const opts = [['', 'No task (free focus)'], ...first.map((t) => [t.id, '★ ' + t.text.slice(0, 60)]), ...open.filter((t) => !first.includes(t)).sort(C.sortTasks).slice(0, 120).map((t) => [t.id, t.text.slice(0, 60)])];
    const fm = h('div', { class: 'form' }); card.appendChild(fm);
    fm.appendChild(field('Work on', select(opts, pickTask, (v) => { pickTask = v; })));
    fm.appendChild(field('Session objective', h('input', { type: 'text', maxlength: '160', value: objective, placeholder: 'What will be finished when the timer ends?', oninput: (e) => { objective = e.target.value; } })));
    const lens = [[25, '25'], [50, '50'], [90, '90']], custom = !lens.some((l) => l[0] === P.pomo);
    fm.appendChild(h('div', { class: 'f' }, h('span', { text: 'Minutes' }), (seg([...lens, ['c', custom ? `${P.pomo}` : 'Other']], custom ? 'c' : P.pomo, (v) => {
      if (v === 'c') { const n = Number(prompt('Minutes (5 to 180)', String(P.pomo)) || 0); if (n >= 5 && n <= 180) { P.pomo = Math.round(n); save(); A.render(); } return; } P.pomo = Number(v); save(); A.render(); }, 'Minutes'))));
    fm.appendChild(h('div', { class: 'sh-foot' }, btn(`Start ${P.pomo} min`, () => startTimer(P.pomo, 'work'), 'pri'), btn(`${P.brk} min break`, () => startTimer(P.brk, 'break'))));
  }
  root.appendChild(card);
  /* this week: finished work */
  const W = C.focusWeek(A.st.focus, A.tasks, T.day), ws = C.weekStart(T.day), mx = Math.max(30, ...Object.values(W.byDay));
  root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'This week' }), h('span', { class: 'note', text: `from ${C.dayShort(ws)}` })),
    h('div', { class: 'stats' }, h('div', { class: 'stat' }, h('b', { text: String(W.finished) }), h('span', { text: 'tasks finished' })), h('div', { class: 'stat' }, h('b', { text: C.fmtDurS(W.mins) }), h('span', { text: 'deep work' })), h('div', { class: 'stat' }, h('b', { text: String(W.sessions) }), h('span', { text: 'full sessions' }))),
    !W.mins ? null : h('div', { class: 'wk', 'aria-label': 'Deep work by day' }, [0, 1, 2, 3, 4, 5, 6].map((k) => { const d = C.addDays(ws, k), v = W.byDay[d] || 0, i = h('i'); i.style.height = Math.round((v / mx) * 52) + 'px'; return h('div', { title: `${C.dayShort(d)}: ${C.fmtDur(v)}` }, i, h('span', { text: C.WD[C.dow(d)].slice(0, 1) })); })),
    h('p', { class: 'src', text: `Deep work counts sessions that ran their full time or ended with the task done, never time spent in the app. ${W.finished ? `${W.finishedFocus} of the ${W.finished} finished task${W.finished === 1 ? '' : 's'} had a focus session. ` : ''}${W.started - W.sessions > 0 ? `${W.started - W.sessions} session${W.started - W.sessions === 1 ? '' : 's'} ended early (kept in history).` : ''}` })));
  const hist = A.st.focus.filter((s) => !s.imported).slice(-12).reverse();
  root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'History' })),
    hist.length ? h('ul', { class: 'mini' }, hist.map((s) => h('li', {}, h('span', {}, s.title, h('small', { text: [new Date(s.start).toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' }), C.fmtDur(s.mins) + (s.full ? '' : ' (early)'), s.outcome === 'done' ? 'task done' : s.outcome === 'stuck' ? 'got stuck' : s.outcome === 'progress' ? 'progress' : '', s.objective ? 'aim: ' + s.objective : '', s.distractions.length ? `${s.distractions.length} parked` : ''].filter(Boolean).join(' · ') }), s.notes ? h('small', { text: s.notes }) : null))))
      : h('div', { class: 'wc-empty' }, h('p', { text: 'No sessions yet. Pick a task, write what will be finished, and start the timer. Finished sessions and tasks show here.' }))));
}

/* ------------------------------------------------------------------ habits */
function hrow(x, T) {
  const s = C.habitStats(x, A.st.habitLog, T.day), ws = C.weekStart(T.day);
  const tog = (d) => { const L = A.st.habitLog; L[d] = L[d] || {}; if (L[d][x.id]) delete L[d][x.id]; else L[d][x.id] = 1; if (!Object.keys(L[d]).length) delete L[d]; commit(''); };
  const dots = h('span', { class: 'hdots', 'aria-hidden': 'true' }, [0, 1, 2, 3, 4, 5, 6].map((k) => { const d = C.addDays(ws, k); return h('i', { class: (A.st.habitLog[d] && A.st.habitLog[d][x.id] ? 'on' : '') + (d > T.day ? ' pre' : '') }); }));
  const row = h('div', { class: 'habit' },
    h('button', { type: 'button', class: 'hb', onclick: () => openHabit(x.id) }, h('b', { text: x.name }), h('small', { text: `${s.label} · this week ${s.week}/${x.per === 'week' ? x.target : 7}` }), dots),
    h('button', { type: 'button', class: 'hcheck', 'aria-pressed': String(s.today), 'aria-label': (s.today ? 'Undo today: ' : 'Done today: ') + x.name, onclick: () => tog(T.day) }, icon('check')));
  const wrap = h('div', {}, row);
  if (s.missedY) wrap.appendChild(h('div', { class: 'gentle' }, h('span', { text: s.today ? 'Did it yesterday too? Fill it in, or leave it: one miss is fine.' : s.streak ? 'Missed yesterday. One miss is fine, never two: today keeps the run.' : 'Yesterday was a miss. Today is a fresh start.' }), btn('I did it yesterday', () => tog(C.addDays(T.day, -1)), 'ghost')));
  return wrap;
}
export function habitsToday(T) {
  const H = A.st.habits.filter((x) => !x.archived); if (!H.length) return null;
  return h('div', {}, H.map((x) => hrow(x, T)));
}
export function renderHabits(root, o) {
  const T = now(), H = A.st.habits.filter((x) => !x.archived);
  if (!(o && o.bare)) root.appendChild(h('div', { class: 'sec-h' }, h('h2', { class: 'view-t', text: 'Habits' })));
  root.appendChild(h('section', { class: 'card' }, H.length ? [h('div', { class: 'sec-h' }, h('h2', { text: 'Today' }), h('span', { class: 'note', text: `${H.filter((x) => A.st.habitLog[T.day] && A.st.habitLog[T.day][x.id]).length} of ${H.length} done` })), ...H.map((x) => hrow(x, T))]
    : h('div', { class: 'wc-empty' }, h('p', { text: 'No habits yet. Add one small thing you want to keep doing, like "Walk 20 min" or "Journal 3 lines", below. Tick it here (or on Today and Week) when it is done.' }))));
  let per = 'day', target = 3;
  const name = h('input', { type: 'text', maxlength: '80', placeholder: 'New habit', 'aria-label': 'New habit name' });
  const tsel = select([1, 2, 3, 4, 5, 6].map((n) => [n, `${n}× a week`]), target, (v) => { target = Number(v); }, { 'aria-label': 'Times a week' }); tsel.hidden = true;
  const s = seg([['day', 'Every day'], ['week', 'Some days a week']], per, (v) => { per = v; tsel.hidden = v !== 'week'; s.querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-pressed', String((i === 0) === (v === 'day')))); }, 'How often');
  root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Add a habit' })), h('div', { class: 'form' }, name, s, tsel,
    btn('Add habit', () => { const x = C.normHabit({ name: name.value, per, target: per === 'week' ? target : 7, created: T.day }); if (!x) { name.focus(); return; } if (A.st.habits.length >= C.MAX.habits) { toast('30 habits is the limit'); return; } A.st.habits.push(x); commit('Habit added'); }, 'pri')),
    h('p', { class: 'hint', text: 'Runs are gentle: one missed day does not break a run, two in a row do. You can fill in yesterday if you forgot to tick it.' })));
  const arch = A.st.habits.filter((x) => x.archived);
  if (arch.length) root.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Archived', h('span', { class: 'n', text: String(arch.length) })), h('ul', { class: 'mini' }, arch.map((x) => h('li', {}, h('span', { text: x.name }), btn('Restore', () => { x.archived = false; commit('Restored'); }, 'ghost'))))));
}
function openHabit(id) {
  sheet('Habit', (b) => {
    const x = A.st.habits.find((y) => y.id === id); if (!x) return;
    const T = now(), s = C.habitStats(x, A.st.habitLog, T.day);
    b.appendChild(h('input', { type: 'text', maxlength: '80', 'aria-label': 'Habit name', style: 'font-size:17px', value: x.name, onchange: (e) => { const v = C.clip(e.target.value, 80); if (v) { x.name = v; save(); A.render(); } } }));
    b.appendChild(h('div', { class: 'f2' }, field('How often', select([['day', 'Every day'], ['week', 'Some days a week']], x.per, (v) => { x.per = v; x.target = v === 'day' ? 7 : 3; save(); A.render(); repaintSheet(); })),
      x.per === 'week' ? field('Times a week', select([1, 2, 3, 4, 5, 6].map((n) => [n, String(n)]), x.target, (v) => { x.target = Number(v); save(); A.render(); repaintSheet(); })) : h('span')));
    const done30 = s.hist.slice(-30).filter((d) => d.on).length;
    b.appendChild(h('p', { class: 'lead', text: `${s.label}. ${done30} of the last 30 days.` }));
    const g = h('div', { class: 'hgrid', 'aria-label': 'Last 5 weeks' }), ws = C.addDays(C.weekStart(T.day), -28);
    for (let k = 0; k < 35; k++) { const d = C.addDays(ws, k), on = !!(A.st.habitLog[d] && A.st.habitLog[d][x.id]); g.appendChild(h('i', { class: (on ? 'on' : '') + (d > T.day || (x.created && d < x.created) ? ' pre' : '') + (d === T.day ? ' t' : ''), title: `${C.dayShort(d)}${on ? ': done' : ''}` })); }
    b.appendChild(h('div', { class: 'f' }, h('span', { text: 'Last 5 weeks (Mon to Sun)' }), g));
    b.appendChild(h('div', { class: 'sh-foot' }, btn('Archive', () => { x.archived = true; closeSheet(); commit('Archived'); }), btn('Delete', () => { const undo = snap(); A.st.habits = A.st.habits.filter((y) => y.id !== x.id); closeSheet(); commit('Habit deleted', undo); }, 'danger')));
  });
}

/* ------------------------------------------------------------------ reviews */
let rKind = '';
/** Weekly's "Detailed review" link can open a kind directly: reviewKind('weekly') before A.go('more/reviews') */
export function reviewKind(k) { if (C.PROMPTS[k]) rKind = k; }
function facts(kind, T) {
  const L = C.lists(A.tasks, T.day), out = [], doneOn = (d) => A.tasks.filter((t) => t.done && t.doneAt && C.dayOf(new Date(t.doneAt)) === d);
  const H = A.st.habits.filter((x) => !x.archived);
  if (kind === 'morning') {
    out.push(`${L.today.length} task${L.today.length === 1 ? '' : 's'} for today${L.overdue.length ? `, ${L.overdue.length} overdue` : ''}`);
    const tp = C.top3(A.tasks, T.day); out.push(tp.pinned.length ? `Top 3: ${tp.pinned.map((t) => t.text).join(', ')}` : 'No top 3 pinned yet (Today screen)');
    const ev = C.expand(A.st.events, T.day, T.day); if (ev.length) out.push(`${ev.length} event${ev.length === 1 ? '' : 's'}: ${ev.slice(0, 3).map((e) => `${e.start ? C.fmtTime(e.start) + ' ' : ''}${e.title}`).join(', ')}`);
    const nx = A.M && A.M.events ? A.M.events.filter((e) => e.kind === 'news' && e.dayWord === 'Today') : []; if (nx.length) out.push(`High-impact news today: ${nx.map((e) => `${e.title.replace(/\s*\(.*\)$/, '')} ${e.at} ET`).join(', ')}`);
  } else if (kind === 'evening' || kind === 'daily') {
    const d = doneOn(T.day); out.push(`${d.length} task${d.length === 1 ? '' : 's'} done today${d.length ? ': ' + d.slice(0, 4).map((t) => t.text).join(', ') : ''}`);
    out.push(`${L.today.length} still open for today${L.overdue.length ? `, ${L.overdue.length} overdue` : ''}`);
    const f = A.st.focus.filter((s) => !s.imported && C.dayOf(new Date(s.start)) === T.day); if (f.length) out.push(`Focus: ${f.length} session${f.length === 1 ? '' : 's'}, ${C.fmtDur(f.reduce((a, s) => a + s.mins, 0))}`);
    if (H.length) out.push(`Habits: ${H.filter((x) => A.st.habitLog[T.day] && A.st.habitLog[T.day][x.id]).length} of ${H.length} today`);
  } else {
    const W = C.focusWeek(A.st.focus, A.tasks, T.day); out.push(`${W.finished} task${W.finished === 1 ? '' : 's'} finished this week · ${C.fmtDur(W.mins)} deep work in ${W.sessions} full session${W.sessions === 1 ? '' : 's'}`);
    for (const x of H.slice(0, 5)) { const s = C.habitStats(x, A.st.habitLog, T.day); out.push(`${x.name}: ${s.week}/${s.target} this week`); }
    const rg = A.st.goals.filter((g) => !g.done && !g.archived && g.review && g.review <= C.addDays(T.day, 2)); if (rg.length) out.push(`Goals to review: ${rg.map((g) => g.title).join(', ')}`);
    if (L.overdue.length) out.push(`${L.overdue.length} overdue · ${L.inbox.length} in the inbox · ${L.waiting.length} waiting`);
  }
  return out;
}
export function renderReview(root, o) {
  const T = now(), hr = new Date().getHours(), hasDaily = !!C.PROMPTS.daily;
  if (!rKind || !C.PROMPTS[rKind]) rKind = C.dow(T.day) === 0 || (C.dow(T.day) === 5 && hr >= 15) ? 'weekly' : hr < 12 ? 'morning' : hasDaily ? 'daily' : 'evening';
  const day = rKind === 'weekly' ? C.weekStart(T.day) : T.day, ex = A.st.reviews.find((r) => r.kind === rKind && r.day === day);
  if (!(o && o.bare)) root.appendChild(h('div', { class: 'sec-h' }, h('h2', { class: 'view-t', text: 'Reviews' })));
  root.appendChild(seg([...(hasDaily ? [['daily', 'Daily']] : []), ['weekly', 'Weekly'], ['morning', 'Morning'], ['evening', 'Evening']], rKind, (v) => { rKind = v; A.render(); }, 'Review'));
  /* Weekly Command's compact summary of this week (written on Weekly), shown here next to the detailed prompts */
  const wk = rKind === 'weekly' && A.st.weeks && A.st.weeks[day] ? A.st.weeks[day].review : null;
  if (wk && (wk.done || wk.problems || wk.next)) root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'This week on the Week page' }), A.go ? btn('Edit on Week', () => A.go('weekly'), 'ghost') : null),
    h('dl', {}, [['Accomplishments', wk.done], ['Problems', wk.problems], ['Next actions', wk.next]].filter(([, v]) => v && v.trim()).map(([k, v]) => [h('dt', { text: k }), h('dd', { text: v })]))));
  const F = facts(rKind, T), boxes = {};
  const card = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: rKind === 'weekly' ? `Week of ${C.dayShort(day)}` : C.dayLong(day) }), ex ? h('span', { class: 'chip ok', text: 'saved' }) : null),
    h('div', { class: 'facts' }, h('span', { class: 'over', text: 'From your entries' }), F.map((x) => h('span', { text: x }))));
  const form = h('div', { class: 'form', style: 'margin-top:12px' });
  for (const [k, q] of C.PROMPTS[rKind]) { boxes[k] = h('textarea', { rows: '2', maxlength: '1500', value: (ex && ex.a[k]) || (rKind === 'morning' && k === 'focus' ? A.st.dayFocus[T.day] || '' : '') }); form.appendChild(field(q, boxes[k])); }
  form.appendChild(btn(ex ? 'Update entry' : 'Save entry', () => {
    const a = {}; for (const k of Object.keys(boxes)) if (boxes[k].value.trim()) a[k] = boxes[k].value.slice(0, 1500);
    if (!Object.keys(a).length) { toast('Write at least one answer'); return; }
    if (ex) { ex.a = a; ex.at = T.ms; } else A.st.reviews.push({ id: 'r' + T.ms.toString(36), kind: rKind, day, a, at: T.ms });
    if (rKind === 'morning' && a.focus) A.st.dayFocus[T.day] = C.clip(a.focus, 140);
    commit('Review saved on this phone');
  }, 'pri'));
  const first = ex && ex.a.first;
  if (rKind === 'evening' && first) form.appendChild(btn("Add tomorrow's first task", () => { const t = C.makeTask({ text: C.clip(first, 200), due: C.addDays(T.day, 1), top: C.addDays(T.day, 1) }, T.ms); A.tasks.push(t); commit('Added to tomorrow, pinned to its top 3'); }, 'soft'));
  card.appendChild(form); root.appendChild(card);
  const past = A.st.reviews.filter((r) => r.kind === rKind && !(r.day === day)).sort((a, b) => b.day.localeCompare(a.day)).slice(0, 12);
  const Q = Object.fromEntries(C.PROMPTS[rKind]);
  root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Past entries' }), h('span', { class: 'note', text: String(A.st.reviews.filter((r) => r.kind === rKind).length) })),
    past.length ? past.map((r) => h('details', { class: 'entry' }, h('summary', {}, h('span', { text: rKind === 'weekly' ? `Week of ${C.dayShort(r.day)}` : C.dayLong(r.day) }), r.imported ? h('span', { class: 'chip', text: 'old planner' }) : null),
      h('dl', {}, Object.keys(r.a).map((k) => [h('dt', { text: Q[k] || k }), h('dd', { text: r.a[k] })]))))
      : h('div', { class: 'wc-empty' }, h('p', { text: `Your ${rKind} entries collect here. Two minutes is enough.` }))));
}
export { clear, iconBtn };
