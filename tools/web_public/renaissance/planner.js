/* PROJECT MOMENTUM: the Olympus planner page (PROJECT ASCEND section 4, 2026-12-09).
 * One page, one nav: Today, Tasks, Calendar, Goals, and More (Projects, Focus, Habits, Reviews, My day & backup). Hash routes (#today ...).
 * Reads: his entries on this phone (plancore.js keys), the live model from ren-live.js ('ren:data': the bot's high-impact news, the 7-day
 * rule, accounts), nq/news_week.json (the economic calendar, its age shown), his Money entries (fincore.js, savings goals).
 * Writes: only this phone's storage (planui.js). No sample data: every empty part says how to add the first entry. */
import * as C from './plancore.js?v=2';
import * as F from './fincore.js?v=1';
import { A, h, $, clear, now, load, save, backup, commit, snap, btn, iconBtn, field, select, seg, bar, sheet, closeSheet, closeAll, toast, icon, quickAdd, taskList, taskRow, savedEl, savedNote, localEpoch, openTask, themePref, setThemePref, THEME_KEY } from './planui.js?v=2';
import { renderCal, itemsFor, openPlan, openReplan, openEvent, openItem, econInfo } from './plancal.js?v=2';
import { renderGoals, renderProjects, openGoal, openProject } from './plangoal.js?v=2';
import { renderFocus, renderHabits, renderReview, habitsToday, tick, focusTask } from './planlife.js?v=2';

const VIEWS = {
  today: { label: 'Today', render: renderToday }, tasks: { label: 'Tasks', render: renderTasks }, cal: { label: 'Calendar', render: renderCal }, goals: { label: 'Goals', render: renderGoals },
  projects: { label: 'Projects', render: renderProjects, more: true }, focus: { label: 'Focus', render: renderFocus, more: true }, habits: { label: 'Habits', render: renderHabits, more: true },
  review: { label: 'Reviews', render: renderReview, more: true }, settings: { label: 'My day & backup', render: renderSettings, more: true },
};
let view = 'today', entering = false;

/* ------------------------------------------------------------------ the shell: theme (dark = OLYMPUS NIGHT by default, light, or like the phone) */
const MQ = (() => { try { return window.matchMedia ? matchMedia('(prefers-color-scheme: light)') : null; } catch (e) { return null; } })();
let fadeT = 0;
const shownTheme = () => { const p = themePref(); return p === 'auto' ? (MQ && MQ.matches ? 'light' : 'dark') : p; };
function applyTheme(animate) {
  const t = shownTheme(), r = document.documentElement;
  let calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* old Safari */ }
  if (animate && !calm) { r.classList.add('theme-fade'); clearTimeout(fadeT); fadeT = setTimeout(() => r.classList.remove('theme-fade'), 420); }
  if (r.getAttribute('data-theme') !== t) r.setAttribute('data-theme', t);
  const m = document.querySelector('meta[name="theme-color"]'); if (m) m.setAttribute('content', t === 'light' ? '#f6f4fa' : '#000000');
  const b = $('themeBtn'); if (b) { b.setAttribute('aria-pressed', String(t === 'dark')); b.title = t === 'dark' ? 'Switch to light' : 'Switch to dark'; }
}
function toggleTheme() { setThemePref(shownTheme() === 'dark' ? 'light' : 'dark'); applyTheme(true); if (view === 'settings') render(); }
function greet() { try { return (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.greet()) || 'Hello'; } catch (e) { return 'Hello'; } }
const botName = () => (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior';
function helloLine() {
  const T = now(), L = C.lists(A.tasks, T.day), free = C.freeLeft(T.day, A.st, A.tasks, T.min, T.day), bits = [];
  const n = L.today.length + L.overdue.length; bits.push(n ? `${n} open task${n === 1 ? '' : 's'} today` : 'No tasks for today');
  bits.push(T.min < C.dayWindow(A.st.prefs).sleep ? `${C.fmtDur(free)} free until ${C.fmtTime(A.st.prefs.sleep)}` : 'the day is over');
  return bits.join(' · ');
}
function nav() {
  const tabs = $('tabs'); clear(tabs);
  for (const k of ['today', 'tasks', 'cal', 'goals']) tabs.appendChild(h('button', { type: 'button', 'aria-current': view === k ? 'page' : null, onclick: () => go(k) }, VIEWS[k].label));
  tabs.appendChild(h('button', { type: 'button', class: 'more', 'aria-label': VIEWS[view].more ? `More: ${VIEWS[view].label}` : 'More views', 'aria-current': VIEWS[view].more ? 'page' : null, onclick: openMore }, icon('more')));
}
function openMore() {
  const items = [['projects', 'folder', 'Projects', 'Outcomes with steps: board, milestones, decisions, risks'], ['focus', 'timer', 'Focus', 'A timer on one task; the week counts finished work'],
    ['habits', 'leaf', 'Habits', 'Daily or weekly, gentle runs'], ['review', 'pen', 'Reviews', 'Morning, evening and weekly'], ['settings', 'sliders', 'My day & backup', 'Wake, sleep, work hours, theme, export']];
  sheet('More', (b) => b.appendChild(h('ul', { class: 'menu' }, items.map(([k, ic, l, s]) => h('li', {}, h('button', { type: 'button', 'aria-current': view === k ? 'page' : null, onclick: () => { closeAll(); go(k); } }, icon(ic), h('span', {}, h('b', { text: l }), h('small', { text: s }))))))));
}
export function go(k, params) {
  if (!VIEWS[k]) k = 'today';
  if (k === 'focus' && params && params.task) focusTask(params.task);
  entering = k !== view; view = k; if (location.hash !== '#' + k) history.replaceState(null, '', '#' + k);
  render(); window.scrollTo({ top: 0, behavior: 'instant' });
}
function render() {
  applyTheme(); nav();
  const hello = document.querySelector('.hello'); if (hello) hello.hidden = view !== 'today';
  const sub = $('pSub'); if (sub && view === 'today') sub.textContent = helloLine();
  const g = $('pGreet'); if (g && view === 'today') g.textContent = greet();
  try { const d = $('pDate'); if (d) d.textContent = new Date().toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); } catch (e) { /* no Intl */ }
  const root = $('view'); const y = window.scrollY; clear(root);
  if (entering) { entering = false; root.classList.add('enter'); setTimeout(() => root.classList.remove('enter'), 600); }
  try { VIEWS[view].render(root); } catch (e) { root.appendChild(h('p', { class: 'empty', text: 'This part could not be drawn: ' + (e && e.message ? e.message : 'error') + '. Your entries are safe on this phone.' })); console.error(e); }
  root.appendChild(savedEl());
  window.scrollTo({ top: y, behavior: 'instant' });
}
A.render = render; A.go = go;

/* ------------------------------------------------------------------ Today */
function nextUp(T) {
  for (const d of [T.day, C.addDays(T.day, 1)]) {
    const it = itemsFor(d, { today: true }).timed.filter((x) => !x.bg && x.kind !== 'block' && !x.done && (d > T.day || C.toMin(x.start) > T.min));
    if (it.length) return { ...it[0], day: d };
  }
  return null;
}
function timeline(T) {
  const P = A.st.prefs, W = C.dayWindow(P), { timed, allDay } = itemsFor(T.day, { today: true });
  const rows = [];
  for (const x of timed) rows.push({ m: C.toMin(x.start), x });
  /* free gaps from now (or wake) to sleep, around his commitments, events, timed tasks and planned blocks */
  const from = Math.max(W.wake, Math.ceil(T.min / 5) * 5);
  if (from < W.sleep) for (const [a, b] of C.freeSlots(C.busyOn(T.day, A.st, A.tasks), from, W.sleep)) if (b - a >= 30) rows.push({ m: a, free: [a, b] });
  rows.push({ m: T.min, now: true });
  rows.sort((p, q) => p.m - q.m || (p.now ? -1 : q.now ? 1 : 0));
  const ol = h('ol', { class: 'tl' });
  for (const r of rows) {
    if (r.now) { if (T.min >= W.wake - 60 && T.min <= W.sleep + 60) ol.appendChild(h('li', {}, h('span', { class: 'now', text: 'Now ' + C.fmtTime(C.toHm(T.min)) }))); continue; }
    if (r.free) { ol.appendChild(h('li', {}, h('span', { class: 'tm', text: C.fmtTime(C.toHm(r.free[0])).replace(':00 ', ' ') }), h('div', { class: 'free' }, h('span', { text: `Free · ${C.fmtDur(r.free[1] - r.free[0])}` }), btn('Plan', () => openPlan(T.day), 'ghost')))); continue; }
    const x = r.x, past = C.toMin(x.end || x.start) <= T.min;
    const it = h('button', { type: 'button', class: 'it' + (x.kind === 'fixed' ? ' fixed' : '') + (x.kind === 'block' ? ' block' : '') + (past ? ' past' : '') + (x.done ? ' done' : ''), onclick: () => openItem(x) },
      h('b', { text: x.title }), h('small', { text: [x.end && x.kind !== 'econ' ? `${C.fmtTime(x.start)} – ${C.fmtTime(x.end)}` : C.fmtTime(x.start), x.kind === 'econ' ? 'high-impact news' : x.kind === 'block' ? (x.missed ? 'planned · missed' : 'planned') : x.kind === 'task' ? 'task' : x.sub].filter(Boolean).join(' · ') }));
    it.style.setProperty('--c', `var(--c-${x.color || (x.kind === 'fixed' ? 'deadlines' : x.cal)})`);
    ol.appendChild(h('li', {}, h('span', { class: 'tm', text: C.fmtTime(x.start).replace(':00 ', ' ') }), it));
  }
  const ad = allDay.length ? h('div', { class: 'alld' }, allDay.map((x) => { const b = h('button', { type: 'button', onclick: () => openItem(x) }, x.title); b.style.setProperty('--c', `var(--c-${x.color || x.cal})`); return b; })) : null;
  return { ol, ad, count: timed.filter((x) => !x.bg).length + allDay.length };
}
/* ------------------------------------------------------------------ Today at a glance: what is due, what is next, the bots' hours (ET), the money line.
 * Four tiles, read in three seconds; each one opens the place that holds the detail. Live parts come from the PC report (ren-live.js), never invented. */
const ETZ = 'America/New_York';
function etNow() {
  try {
    const p = {}; new Intl.DateTimeFormat('en-US', { timeZone: ETZ, weekday: 'short', hour: 'numeric', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date()).forEach((x) => { p[x.type] = x.value; });
    return { wd: C.WD.indexOf(p.weekday), min: (Number(p.hour) % 24) * 60 + Number(p.minute) };
  } catch (e) { const d = new Date(); return { wd: d.getDay(), min: d.getHours() * 60 + d.getMinutes() }; }
}
const usd0 = (x) => (x < 0 ? '−' : '') + '$' + Math.round(Math.abs(x)).toLocaleString('en-US');
/* the PC's window line in 12-hour time: "next entry window Thu 02:00-15:30 ET" -> "next Thu 2:00 AM–3:30 PM ET" */
const tidyWin = (t) => String(t || '').replace(/\b(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\b/g, (m, a, b, c, d) => `${C.fmtTime(a.padStart(2, '0') + ':' + b)}–${C.fmtTime(c.padStart(2, '0') + ':' + d)}`)
  .replace(/^next (entry |ATLAS )?window /i, 'next ').replace(/^(entry |ATLAS )?window /i, '').replace(/\s+ET$/, '').slice(0, 80);
function botsTile() {
  const M = A.M, e = etNow(), wk = e.wd >= 1 && e.wd <= 5, cash = wk && e.min >= 570 && e.min < 960;
  const cards = (M && M.cards) || {}, lit = cards.lit && cards.lit.window ? cards.lit : null, atl = cards.atlas && cards.atlas.window ? cards.atlas : null;
  let v, tone;
  if (M && M.pc && M.pc.state === 'down') { v = M.pc.code === 'OFF' ? 'Bot off' : M.pc.code === 'DOWN' ? 'Bot down' : 'PC silent'; tone = 'warn'; }
  else if (M && M.pc && M.pc.state === 'trade') { v = 'In a trade'; tone = 'ok'; }
  else if (lit) { v = lit.window.open ? 'Window open' : 'Window shut'; tone = lit.window.open ? 'ok' : 'vio'; }
  else { v = cash ? 'Session open' : wk && e.min < 570 ? 'Opens 9:30 AM' : wk ? 'Session closed' : 'Weekend'; tone = cash ? 'ok' : 'vio'; }
  const s = lit ? `${botName()}: ${tidyWin(lit.window.text) || (lit.window.open ? 'open' : 'shut')}` : 'NQ cash session 9:30 AM–4:00 PM';
  const s2 = atl ? `ATLAS: ${tidyWin(atl.window.text) || (atl.window.open ? 'open' : 'shut')}` : M ? '' : 'Waiting for the PC report';
  return { k: 'bots', icon: 'pulse', l: 'Bots · ET', v, s, s2, tone, href: 'trading.html' };
}
function moneyTile() {
  const M = A.M, a = M && M.atlas, z = M && M.lit;
  const zl = z && z.toGo != null ? `${botName()} 50K: ${z.toGo > 0 ? usd0(z.toGo) + ' to pass' : 'target reached'}` : '';
  if (a && a.toGo != null) return { k: 'money', l: 'Next payout', v: a.toGo > 0 ? usd0(a.toGo) : 'Ready', s: a.toGo > 0 ? 'ATLAS to its first ($250 at $1,350)' : 'ATLAS can ask for its first payout', s2: zl, tone: a.toGo > 0 ? 'gold' : 'ok', href: 'mffu.html' };
  if (z && z.toGo != null) return { k: 'money', l: 'Eval', v: z.toGo > 0 ? usd0(z.toGo) : 'Passed', s: `${botName()} 50K to pass`, s2: z.room != null ? `${usd0(z.room)} drawdown room` : '', tone: 'gold', href: 'mffu.html' };
  return { k: 'money', l: 'Next payout', v: '—', s: M ? 'No account numbers in the PC report' : 'Waiting for the PC report', s2: 'MFFU accounts', tone: '', href: 'mffu.html' };
}
function glance(T, L, doneN, nx) {
  const open = L.today.length + L.overdue.length, free = C.freeLeft(T.day, A.st, A.tasks, T.min, T.day), over = L.overdue.length;
  const tiles = [
    { k: 'due', l: 'Due today', v: String(open), s: over ? `${over} overdue` : open ? 'none overdue' : 'all clear', sCls: over ? 'late' : 'good', s2: `${doneN} done today`, tone: over ? 'warn' : 'ok',
      go: () => { A.st.prefs.list = over ? 'overdue' : 'today'; save(); go('tasks'); } },
    nx ? { k: 'next', l: 'Next', v: C.fmtTime(nx.start), s: nx.title, s2: `${nx.day === T.day ? '' : 'tomorrow · '}in ${C.fmtDur((nx.day === T.day ? 0 : 1440) + C.toMin(nx.start) - T.min)}`, tone: 'vio', go: () => openItem(nx) }
      : { k: 'next', l: 'Next', v: 'Clear', s: 'Nothing else on today', s2: T.min < C.dayWindow(A.st.prefs).sleep ? `${C.fmtDur(free)} free` : 'Day is over', tone: 'vio', go: () => openPlan(T.day) },
    botsTile(), moneyTile(),
  ];
  const ICON = { due: 'check', next: 'timer', bots: 'pulse', money: 'coin' };
  return h('section', { class: 'glance', 'aria-label': 'Today at a glance' }, tiles.map((t) => {
    const kids = [h('span', { class: 'k-l' }, t.k === 'bots' ? h('i', { class: 'pulse', 'aria-hidden': 'true' }) : icon(ICON[t.k]), t.l), h('b', { class: 'k-v', text: t.v }),
      t.s ? h('span', { class: 'k-s' + (t.sCls ? ' ' + t.sCls : ''), text: t.s }) : null, t.s2 ? h('span', { class: 'k-s k-s2', text: t.s2 }) : null];
    return t.href ? h('a', { class: 'kpi ' + (t.tone || ''), href: t.href, 'data-k': t.k }, kids) : h('button', { type: 'button', class: 'kpi ' + (t.tone || ''), 'data-k': t.k, onclick: t.go }, kids);
  }));
}
/* the next 7 days, one line each: his events, deadlines, the bot's high-impact news, the MFFU 7-day rule */
function comingUp(T) {
  const rows = [];
  for (let k = 1; k <= 7 && rows.length < 6; k++) {
    const d = C.addDays(T.day, k), it = itemsFor(d);
    for (const x of it.allDay) rows.push({ d, tm: 'All day', x });
    for (const x of it.timed) if (!x.bg && x.kind !== 'block') rows.push({ d, tm: C.fmtTime(x.start), x });
  }
  const what = (x) => x.kind === 'econ' ? 'high-impact news' : x.kind === 'k7' ? 'MFFU 7-day rule' : x.kind === 'task' ? 'task' : (C.CALS.find((c) => c.id === x.cal) || { label: '' }).label;
  const card = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Next 7 days' }), btn('Calendar', () => { A.st.prefs.calView = 'agenda'; save(); go('cal'); }, 'ghost')));
  if (!rows.length) { card.appendChild(h('p', { class: 'empty', text: 'Nothing in the next 7 days yet. Type a date in quick add ("dentist fri 2pm") or add an event in the Calendar.' })); return card; }
  card.appendChild(h('ul', { class: 'upc' }, rows.slice(0, 6).map(({ d, tm, x }) => {
    const b = h('button', { type: 'button', onclick: () => openItem(x), 'aria-label': `${C.dayLong(d)}, ${tm}: ${x.title}` },
      h('span', { class: 'd' }, h('b', { text: C.daysBetween(T.day, d) === 1 ? 'Tomorrow' : C.WD[C.dow(d)] }), h('span', { text: `${C.MON[Number(d.slice(5, 7)) - 1]} ${Number(d.slice(8))}` })),
      h('span', { class: 'w' }, h('b', { text: x.title }), h('small', { text: [tm, what(x)].filter(Boolean).join(' · ') })));
    b.querySelector('.w').style.setProperty('--c', `var(--c-${x.color || (x.kind === 'fixed' ? 'deadlines' : x.cal)})`);
    return h('li', {}, b);
  })));
  return card;
}
function renderToday(root) {
  const T = now(), st = A.st, L = C.lists(A.tasks, T.day), byId = C.byIdMap(A.tasks);
  /* 0. at a glance */
  const doneToday = A.tasks.filter((t) => t.done && t.doneAt && C.dayOf(new Date(t.doneAt)) === T.day);
  root.appendChild(glance(T, L, doneToday.length, nextUp(T)));
  /* 1. quick add + daily focus */
  root.appendChild(quickAdd({ status: 'today', id: 'qaToday', placeholder: 'Add a task, e.g. call Joe 3pm 30m' }));
  if (!A.tasks.length) root.appendChild(h('p', { class: 'hint' }, 'Type the way you talk: ', h('code', { text: 'gym every mon wed fri 7am 1h #fitness' }), ' or ', h('code', { text: 'tax filing jan 15 !2' }), '. A task without a date lands on Today.'));
  root.appendChild(h('input', { type: 'text', class: 'focus-in', 'aria-label': "Today's focus", maxlength: '140', placeholder: "Today's focus, in one line", value: st.dayFocus[T.day] || '',
    onchange: (e) => { const v = C.clip(e.target.value, 140); if (v) st.dayFocus[T.day] = v; else delete st.dayFocus[T.day]; save(); } }));
  /* 2. top 3 */
  const tp = C.top3(A.tasks, T.day), topCard = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Top 3' }), h('span', { class: 'note', text: tp.pinned.length ? `${tp.pinned.filter((t) => t.done).length} of ${tp.pinned.length} done` : 'pick up to three' })));
  if (tp.pinned.length) topCard.appendChild(h('ul', { class: 'tasks' }, tp.pinned.map((t, i) => taskRow(t, T.day, { byId, num: i + 1, side: iconBtn('x', 'Unpin ' + t.text, () => { t.top = ''; commit('Unpinned'); }) }))));
  for (const s of tp.suggested) {
    const row = taskRow(s.t, T.day, { byId, side: btn('Pin', () => { s.t.top = T.day; C.hist(s.t, 'pinned', '', T.ms); commit('Pinned to top 3'); }, 'ghost') });
    row.classList.add('sug'); const mt = row.querySelector('.t-meta'); if (mt) mt.remove(); row.querySelector('.t-main').appendChild(h('span', { class: 't-meta' }, h('span', { class: C.isOverdue(s.t, T.day) ? 'late' : '', text: 'Suggested · ' + s.why })));
    topCard.appendChild(row);
  }
  if (!tp.pinned.length && !tp.suggested.length) topCard.appendChild(h('p', { class: 'empty', text: 'Nothing for today yet. Add tasks above, then pin the three that matter most (open a task and tap Pin to top 3).' }));
  root.appendChild(topCard);
  /* 3. schedule */
  const tl = timeline(T), nx = nextUp(T), free = C.freeLeft(T.day, st, A.tasks, T.min, T.day), miss = C.missedBlocks(A.tasks, T.day, T.min);
  const sched = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Schedule' }), h('div', { class: 'row nowrap' }, btn('Plan my day', () => openPlan(T.day), 'soft'))));
  if (nx) {
    const mins = (nx.day === T.day ? 0 : 1440) + C.toMin(nx.start) - T.min;
    sched.appendChild(h('button', { type: 'button', class: 'next', style: 'border:0;width:100%;text-align:left;color:inherit;min-height:44px', onclick: () => openItem(nx) },
      h('span', { class: 'when', text: (nx.day === T.day ? '' : 'Tomorrow ') + C.fmtTime(nx.start) }), h('span', { class: 'what' }, h('b', { text: 'Next: ' }), nx.title, h('span', { class: 'muted', text: ` · in ${C.fmtDur(mins)}` }))));
  }
  if (tl.ad) sched.appendChild(tl.ad);
  sched.appendChild(tl.ol);
  if (miss.length) sched.appendChild(h('div', { class: 'gentle' }, h('span', { text: `${miss.length} planned block${miss.length === 1 ? '' : 's'} missed` }), btn('Re-plan', openReplan, 'soft')));
  sched.appendChild(h('p', { class: 'src', text: `${T.min < C.dayWindow(st.prefs).sleep ? `${C.fmtDur(free)} free until ${C.fmtTime(st.prefs.sleep)}` : 'Day is over'}${st.prefs.daySet ? '' : ' (default 7 AM–10 PM: set your day in My day)'}. ${st.prefs.fixed.length ? '' : 'Add your work hours in My day so free time is right. '}${econInfo().ok ? 'News: the bot\'s high-impact calendar.' : ''}` }));
  root.appendChild(sched);
  /* 4. overdue */
  if (L.overdue.length) {
    const ids = L.overdue.map((t) => t.id);
    root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Overdue' }), h('span', { class: 'note', text: String(L.overdue.length) })),
      taskList(L.overdue, T.day),
      h('div', { class: 'row', style: 'margin-top:8px' }, btn('All to today', () => { const u = snap(); C.moveTasks(A.tasks, ids, T.day, T.ms); commit(`Moved ${ids.length} to today`, u); }, 'soft'), btn('All to tomorrow', () => { const u = snap(); C.moveTasks(A.tasks, ids, C.addDays(T.day, 1), T.ms); commit(`Moved ${ids.length} to tomorrow`, u); }, 'ghost'))));
  }
  /* 5. the rest of today + progress */
  const pinned = new Set(tp.pinned.map((t) => t.id)), rest = L.today.filter((t) => !pinned.has(t.id));
  const total = doneToday.length + L.today.length + L.overdue.length, pct = total ? Math.round((doneToday.length / total) * 100) : 0;
  const tc = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Today' }), h('span', { class: 'note', text: total ? `${doneToday.length} of ${total} done` : '' })));
  if (total) tc.appendChild(h('div', { style: 'margin:0 0 6px' }, bar(pct, "Today's progress")));
  tc.appendChild(taskList(rest, T.day, { noDay: true }, pinned.size ? 'Everything for today is in your top 3.' : 'No other tasks for today.'));
  if (doneToday.length) tc.appendChild(h('details', { class: 'sub', style: 'margin-top:6px' }, h('summary', {}, 'Done today', h('span', { class: 'n', text: String(doneToday.length) })), taskList(doneToday, T.day, { noDay: true })));
  const tm = L.tomorrow.length; if (tm) tc.appendChild(h('p', { class: 'hint' }, `${tm} task${tm === 1 ? '' : 's'} tomorrow. `, h('button', { type: 'button', class: 'btn ghost', onclick: () => { A.st.prefs.list = 'tomorrow'; go('tasks'); } }, 'See tomorrow')));
  root.appendChild(tc);
  /* 5b. the next 7 days */
  root.appendChild(comingUp(T));
  /* 6. JARVIS suggestions: rules over his entries */
  const S = C.suggestions(st, A.tasks, T.day, T.min, { nowMs: T.ms });
  if (S.length) {
    root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'JARVIS suggests' }), h('span', { class: 'note', text: 'rules, from your entries' })),
      h('ul', { class: 'sugs' }, S.map((s) => h('li', {}, h('b', { text: s.text }), h('p', { text: 'Why: ' + s.why }), s.act ? h('div', { class: 'row' }, btn(s.act.label, () => act(s.act, T), 'soft'), s.alt ? btn(s.alt.label, () => act(s.alt, T), 'ghost') : null) : null)))));
  }
  /* 7. habits today */
  const hb = habitsToday(T);
  if (hb) root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Habits' }), btn('All habits', () => go('habits'), 'ghost')), hb));
  /* 8. from Olympus (live): what needs him from the bots and the business */
  const M = A.M, P = M && window.REN && window.REN.priorities ? window.REN.priorities(M) : [];
  const live = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'From Olympus' }), h('span', { class: 'note', text: M ? 'live' : 'loading' })));
  if (P.length) live.appendChild(h('ul', { class: 'feed' }, P.map((p) => h('li', {}, h('a', { href: p.href }, h('i', { class: 'dot' + (p.hot ? ' hot' : '') }), h('span', { class: 'grow wrap', text: p.text }), h('span', { class: 'r', text: p.due }))))));
  else live.appendChild(h('p', { class: 'empty', text: M ? 'Nothing from the bots or the business needs you right now.' : 'Waiting for the live report from the PC.' }));
  root.appendChild(live);
  /* 9. the numbers, after the plan */
  const W = C.focusWeek(st.focus, A.tasks, T.day);
  root.appendChild(h('div', { class: 'stats' }, h('div', { class: 'stat' }, h('b', { text: `${doneToday.length}/${total}` }), h('span', { text: 'done today' })),
    h('div', { class: 'stat' }, h('b', { text: C.fmtDurS(free) }), h('span', { text: 'free left' })), h('div', { class: 'stat' }, h('b', { text: C.fmtDurS(W.mins) }), h('span', { text: 'deep work this week' }))));
}
function act(a, T) {
  if (a.kind === 'move') { const u = snap(); const n = C.moveTasks(A.tasks, a.ids, a.to, T.ms); commit(`Moved ${n} to ${C.dayWordLc(a.to, T.day)}`, u); }
  else if (a.kind === 'pin') { const u = snap(); for (const t of A.tasks) if (a.ids.includes(t.id)) { t.top = T.day; C.hist(t, 'pinned', '', T.ms); } commit('Pinned to top 3', u); }
  else if (a.kind === 'replan') openReplan();
  else if (a.kind === 'plan') openPlan(T.day);
  else if (a.kind === 'list') { A.st.prefs.list = a.to; go('tasks'); }
  else if (a.kind === 'open') openTask(a.id);
  else if (a.kind === 'goal') openGoal(a.id);
  else if (a.kind === 'project') openProject(a.id);
  else if (a.kind === 'settings') go('settings');
}

/* ------------------------------------------------------------------ Tasks */
let q = '', selMode = false; const sel = new Set();
const EMPTY = {
  inbox: 'Inbox is empty. Anything you type without a date (here or by voice) lands here first; give it a day later.', today: 'Nothing for today.', tomorrow: 'Nothing for tomorrow.',
  upcoming: 'Nothing scheduled after tomorrow. Type a date: "dentist dec 22 2pm".', overdue: 'Nothing overdue.', anytime: 'Anytime holds open tasks with no date that are not in the inbox.',
  someday: 'Someday holds ideas for later. Type "someday learn piano".', waiting: 'Waiting holds things you handed to someone else. Open a task, set List: Waiting, and say who.', done: 'Finished tasks show here.',
};
function renderTasks(root) {
  const T = now(), P = A.st.prefs, L = C.lists(A.tasks, T.day), saved = A.st.filters.find((f) => f.id === P.list);
  root.appendChild(h('div', { class: 'sec-h' }, h('h2', { class: 'view-t', text: 'Tasks' }), btn(selMode ? 'Cancel' : 'Select', () => { selMode = !selMode; sel.clear(); render(); }, 'ghost')));
  const sq = h('input', { type: 'search', placeholder: 'Search, or filter: #mercury due:week !1', 'aria-label': 'Search tasks', value: q, enterkeyhint: 'search' });
  sq.addEventListener('input', () => { q = sq.value; drawList(); });
  root.appendChild(h('div', { class: 'f' }, sq, h('p', { class: 'hint' }, 'Filters: ', h('code', { text: '#tag' }), ' ', h('code', { text: '@context' }), ' ', h('code', { text: '!1' }), ' ', h('code', { text: 'due:today' }), ' ', h('code', { text: 'due:overdue' }), ' ', h('code', { text: 'is:blocked' }), ' ', h('code', { text: 'is:repeat' }), ' ', h('code', { text: 'is:done' }))));
  const fl = h('div', { class: 'pills', role: 'group', 'aria-label': 'Saved filters' });
  for (const f of A.st.filters) fl.appendChild(h('button', { type: 'button', 'aria-pressed': String(P.list === f.id), onclick: () => { P.list = f.id; q = ''; save(); render(); } }, f.name));
  const saveF = btn('Save this search', () => {
    const name = C.clip(prompt('Name this filter', q.slice(0, 30)) || '', 40); if (!name) return;
    A.st.filters.push({ id: 'q' + Date.now().toString(36), name, q: C.clip(q, 200) }); P.list = A.st.filters[A.st.filters.length - 1].id; q = ''; commit('Filter saved');
  }, 'ghost');
  if (A.st.filters.length || q) root.appendChild(h('div', { class: 'f' }, fl, saved ? h('div', { class: 'row' }, h('span', { class: 'hint', style: 'margin:0', text: `Filter: ${saved.q}` }), btn('Delete filter', () => { A.st.filters = A.st.filters.filter((x) => x !== saved); P.list = 'today'; commit('Filter deleted'); }, 'ghost')) : null));
  const lists = h('div', { class: 'lists', role: 'group', 'aria-label': 'Lists' });
  for (const [k, l] of C.LISTS) lists.appendChild(h('button', { type: 'button', class: k === 'overdue' && L.overdue.length ? 'late' : '', 'aria-pressed': String(P.list === k && !q), onclick: () => { P.list = k; q = ''; sq.value = ''; save(); render(); } }, h('span', { text: l }), h('span', { class: 'n', text: k === 'done' ? '' : String(L[k].length) })));
  root.appendChild(lists);
  const stDefault = { inbox: 'inbox', today: 'today', someday: 'someday', waiting: 'waiting', anytime: '' }[P.list];
  root.appendChild(quickAdd({ status: stDefault != null ? stDefault : 'inbox', id: 'qaTasks' }));
  const box = h('div'); root.appendChild(box);
  function drawList() {
    clear(box); const T2 = now();
    let items, title, grouped = false;
    const sv = A.st.filters.find((f) => f.id === P.list);
    if (q.trim()) { items = C.query(A.tasks, q, T2.day); title = `${items.length} found`; saveF.hidden = false; }
    else if (sv) { items = C.query(A.tasks, sv.q, T2.day); title = sv.name; }
    else { items = L[P.list] || []; title = (C.LISTS.find((x) => x[0] === P.list) || [, 'Today'])[1]; grouped = P.list === 'upcoming'; if (P.list === 'done') items = items.slice(0, 100); }
    const card = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: title }), h('span', { class: 'note', text: q.trim() ? '' : String(items.length) }), q.trim() ? saveF : null));
    if (selMode) card.appendChild(bulkBar(items, T2));
    const opts = selMode ? { sel, onsel: () => { const b = box.querySelector('.bulk .cnt'); if (b) b.textContent = `${sel.size} selected`; } } : {};
    if (grouped && items.length) {
      let last = null, ul = null; const byId = C.byIdMap(A.tasks);
      for (const t of items) {
        if (t.due !== last) { last = t.due; card.appendChild(h('p', { class: 'grp', text: C.dayLong(t.due) })); ul = h('ul', { class: 'tasks' }); card.appendChild(ul); }
        ul.appendChild(taskRow(t, T2.day, { byId, noDay: true, ...opts }));
      }
    } else card.appendChild(taskList(items, T2.day, { noDay: P.list === 'today' || P.list === 'tomorrow', ...opts }, q.trim() ? 'No task matches. Try fewer words.' : EMPTY[P.list] || 'Nothing matches this filter.'));
    box.appendChild(card);
  }
  drawList();
}
function bulkBar(items, T) {
  const go1 = (fn, msg) => { if (!sel.size) { toast('Select tasks first'); return; } const u = snap(); const n = fn([...sel]); sel.clear(); selMode = false; commit(`${msg} (${n})`, u); };
  const all = btn('All', () => { items.forEach((t) => sel.add(t.id)); render(); });
  const prio = select([['', 'Priority…'], [1, 'P1'], [2, 'P2'], [3, 'P3'], [0, 'None']], '', (v) => { if (v !== '') go1((ids) => { let n = 0; for (const t of A.tasks) if (ids.includes(t.id)) { t.prio = Number(v); C.hist(t, 'edited', 'priority', T.ms); n++; } return n; }, 'Priority set'); }, { 'aria-label': 'Set priority' });
  const proj = select([['', 'Project…'], ['-', 'No project'], ...A.st.projects.filter((p) => p.status === 'active').map((p) => [p.id, p.name])], '', (v) => { if (v) go1((ids) => { let n = 0; for (const t of A.tasks) if (ids.includes(t.id)) { t.project = v === '-' ? '' : v; n++; } return n; }, 'Project set'); }, { 'aria-label': 'Set project' });
  return h('div', { class: 'bulk', role: 'toolbar', 'aria-label': 'Bulk edit' },
    h('div', { class: 'row' }, h('span', { class: 'cnt', style: 'padding:0 6px;font-weight:600', text: `${sel.size} selected` }), all),
    h('div', { class: 'row' },
      btn('Done', () => go1((ids) => { ids.forEach((id) => C.complete(A.tasks, id, T.ms, T.day)); return ids.length; }, 'Done')),
      btn('Today', () => go1((ids) => C.moveTasks(A.tasks, ids, T.day, T.ms), 'Moved to today')),
      btn('Tomorrow', () => go1((ids) => C.moveTasks(A.tasks, ids, C.addDays(T.day, 1), T.ms), 'Moved to tomorrow')),
      btn('Next week', () => go1((ids) => C.moveTasks(A.tasks, ids, C.addDays(C.weekStart(T.day), 7), T.ms), 'Moved to next week')),
      btn('Someday', () => go1((ids) => C.setStatus(A.tasks, ids, 'someday', T.ms), 'Moved to someday')),
      btn('Waiting', () => go1((ids) => C.setStatus(A.tasks, ids, 'waiting', T.ms), 'Marked waiting')),
      btn('Delete', () => go1((ids) => { const S = new Set(ids); A.tasks = A.tasks.filter((t) => !S.has(t.id)); for (const t of A.tasks) t.deps = t.deps.filter((d) => !S.has(d)); return ids.length; }, 'Deleted'))),
    h('div', { class: 'row nowrap' }, prio, proj));
}

/* ------------------------------------------------------------------ My day & backup */
function renderSettings(root) {
  const T = now(), P = A.st.prefs;
  root.appendChild(h('div', { class: 'sec-h' }, h('h2', { class: 'view-t', text: 'My day & backup' })));
  const set = (patch, msg) => { Object.assign(P, patch, { daySet: true }); commit(msg || 'Saved'); };
  root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Your day' }), P.daySet ? null : h('span', { class: 'chip warn', text: 'defaults' })),
    h('div', { class: 'form' },
      h('div', { class: 'f2' }, field('Day starts', h('input', { type: 'time', value: P.wake, onchange: (e) => { if (C.hmOk(e.target.value) && e.target.value < P.sleep) set({ wake: e.target.value }); else toast('Start must be before the end'); } })),
        field('Day ends', h('input', { type: 'time', value: P.sleep, onchange: (e) => { if (C.hmOk(e.target.value) && e.target.value > P.wake) set({ sleep: e.target.value }); else toast('End must be after the start'); } }))),
      field('Best focus hours', seg([['morning', 'Morning'], ['afternoon', 'Afternoon'], ['evening', 'Evening']], P.peak, (v) => set({ peak: v }), 'Best focus hours')),
      h('div', { class: 'f2' }, field('Gap between blocks', select([[0, 'None'], [5, '5 min'], [10, '10 min'], [15, '15 min']], P.buffer, (v) => set({ buffer: Number(v) }))),
        field('Task with no estimate', select([[15, '15 min'], [30, '30 min'], [45, '45 min'], [60, '1 h']], P.defEst, (v) => set({ defEst: Number(v) })))),
      !P.daySet ? btn('These are right', () => set({}, 'Day saved'), 'soft') : null),
    h('p', { class: 'hint', text: 'The planner fills tasks only between these times, around your fixed commitments and events.' })));
  /* fixed commitments */
  const fx = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Fixed commitments' }), h('span', { class: 'note', text: String(P.fixed.length) })));
  if (P.fixed.length) fx.appendChild(h('ul', { class: 'mini' }, P.fixed.map((f) => h('li', {}, h('span', {}, f.label, h('small', { text: `${f.days.length === 7 ? 'Every day' : f.days.join() === '1,2,3,4,5' ? 'Weekdays' : f.days.map((d) => C.WD[d]).join(', ')} · ${C.fmtTime(f.start)}–${C.fmtTime(f.end)}` })),
    iconBtn('x', 'Remove ' + f.label, () => { const u = snap(); P.fixed = P.fixed.filter((x) => x !== f); commit('Removed', u); })))));
  else fx.appendChild(h('p', { class: 'empty', text: 'Nothing entered. Add your job hours, the school run, training: anything the planner must never touch.' }));
  const lab = h('input', { type: 'text', maxlength: '60', placeholder: 'Work', 'aria-label': 'Commitment name' }), fs = h('input', { type: 'time', value: '09:00', 'aria-label': 'Starts' }), fe = h('input', { type: 'time', value: '17:00', 'aria-label': 'Ends' });
  const days = new Set([1, 2, 3, 4, 5]), dg = h('div', { class: 'days', role: 'group', 'aria-label': 'Days' });
  const paintDays = () => { clear(dg); [1, 2, 3, 4, 5, 6, 0].forEach((d) => dg.appendChild(h('button', { type: 'button', 'aria-pressed': String(days.has(d)), 'aria-label': C.WDL[d], onclick: () => { if (days.has(d)) days.delete(d); else days.add(d); paintDays(); } }, C.WD[d].slice(0, 2)))); };
  paintDays();
  fx.appendChild(h('details', { class: 'sub', open: !P.fixed.length }, h('summary', {}, 'Add a commitment'), h('div', { class: 'form' }, lab, dg, h('div', { class: 'f2' }, field('From', fs), field('To', fe)),
    btn('Add', () => { const f = C.normFixed({ label: lab.value || 'Work', days: [...days], start: fs.value, end: fe.value, kind: /sleep/i.test(lab.value) ? 'sleep' : /work|job|shift/i.test(lab.value) ? 'work' : 'other' }); if (!f) { toast('Pick days and two different times'); return; } P.fixed.push(f); set({}, 'Commitment added'); }, 'pri'),
    h('p', { class: 'hint', text: 'A time that ends before it starts (22:00 to 06:00) runs past midnight.' }))));
  root.appendChild(fx);
  /* look + alerts */
  const canN = typeof window !== 'undefined' && 'Notification' in window;
  root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Look and alerts' })), h('div', { class: 'form' },
    field('Theme', seg([['dark', 'Dark'], ['light', 'Light'], ['auto', 'Like the phone']], themePref(), (v) => { setThemePref(v); applyTheme(true); render(); }, 'Theme')),
    canN ? h('div', { class: 'row' }, btn(P.notify && Notification.permission === 'granted' ? 'Alerts on' : 'Allow alerts', async () => { try { const r = await Notification.requestPermission(); P.notify = r === 'granted'; commit(r === 'granted' ? 'Alerts on while the Planner is open' : 'Alerts not allowed'); } catch (e) { toast('Alerts are not available here'); } }, P.notify ? 'soft' : ''), P.notify ? btn('Turn off', () => { P.notify = false; commit('Alerts off'); }, 'ghost') : null) : null,
    h('p', { class: 'hint', text: 'Event reminders and timed tasks alert you while this page is open (a banner, plus a phone notification if allowed). Nothing is sent from a server yet.' }))));
  /* backup */
  const ta = h('textarea', { rows: '3', placeholder: 'Or paste an exported backup here', 'aria-label': 'Paste a backup' }), fileIn = h('input', { type: 'file', accept: 'application/json,.json', 'aria-label': 'Import a backup file', style: 'font-size:14px' }), msg = h('p', { class: 'hint', 'aria-live': 'polite' });
  const doImport = (text) => {
    let x = null; try { x = JSON.parse(text); } catch (e) { msg.textContent = 'That is not a readable backup (not JSON).'; return; }
    const r = C.importObj(x); if (!r.ok) { msg.textContent = r.why + ' Nothing was changed.'; return; }
    backup(); const u = snap(); A.tasks = r.tasks; A.st = r.st; commit(`Imported ${r.n} tasks (your previous plan is kept as a backup on this phone)`, u);
  };
  fileIn.addEventListener('change', () => { const f = fileIn.files && fileIn.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = () => doImport(String(rd.result || '')); rd.readAsText(f); });
  const mg = A.st.migrated && A.st.migrated.agora ? A.st.migrated : null;
  root.appendChild(h('section', { class: 'card', id: 'backup' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Backup' })),
    h('p', { class: 'lead', text: `Everything is saved on this phone only (this browser): ${A.tasks.length} tasks, ${A.st.events.length} events, ${A.st.goals.length} goals, ${A.st.projects.length} projects, ${A.st.habits.length} habits, ${A.st.reviews.length} reviews. There is no cloud sync yet, so export a copy now and then.` }),
    h('div', { class: 'row' }, btn('Export backup', () => {
      const blob = new Blob([JSON.stringify(C.exportObj(A.tasks, A.st, Date.now()), null, 1)], { type: 'application/json' }), a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = `olympus-planner-${now().day}.json`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); toast('Backup downloaded');
    }, 'pri')),
    h('details', { class: 'sub' }, h('summary', {}, 'Import a backup'), h('div', { class: 'form' }, fileIn, ta, btn('Import pasted text', () => doImport(ta.value)), msg, h('p', { class: 'hint', text: 'Importing replaces the plan on this phone; the current one is saved aside first (ren.planner.backup) and Undo works right after.' }))),
    h('p', { class: 'src', text: mg ? `Old planner: copied in on ${new Date(mg.agora).toLocaleDateString()} (${Object.entries(mg.n || {}).filter(([, v]) => v).map(([k, v]) => `${v} ${k}`).join(', ') || 'nothing to copy'}). The old planner's own data was left untouched.` : 'Old planner: no data from it on this phone.' })));
  const old = A.tasks.filter((t) => t.done && t.doneAt && T.ms - t.doneAt > 90 * 864e5);
  if (old.length) root.appendChild(btn(`Remove ${old.length} done tasks older than 90 days`, () => { const u = snap(); const S = new Set(old.map((t) => t.id)); A.tasks = A.tasks.filter((t) => !S.has(t.id)); commit('Cleaned up', u); }, 'ghost'));
}

/* ------------------------------------------------------------------ live data, reminders, boot */
async function getJSON(path) { try { const r = await fetch(path + '?t=' + Math.floor(Date.now() / 6e5), { cache: 'no-store' }); return r.ok ? await r.json() : null; } catch (e) { return null; } }
function onLive(m) {
  A.M = m; const T = m && m.src && m.src.money; A.paid = T && T.realized && T.realized.state === 'ok' && typeof T.realized.total === 'number' ? T.realized.total : null;
  if (['today', 'cal', 'goals'].includes(view) && !document.querySelector('#sheet[open]') && !(document.activeElement && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))) render();
}
let lastRem = Date.now() - 60000;
function reminders() {
  const T = Date.now(); const due = C.dueReminders(A.st.events, A.tasks, lastRem, T, localEpoch); lastRem = T;
  for (const r of due) {
    toast(`${r.title} · ${r.when}`);
    try { if (A.st.prefs.notify && 'Notification' in window && Notification.permission === 'granted') new Notification(r.title, { body: r.when, tag: r.key }); } catch (e) { /* not allowed */ }
  }
}
function boot() {
  load();
  try { A.fin = (F.load().goals || []); } catch (e) { A.fin = []; }
  const h0 = (location.hash || '').slice(1); view = VIEWS[h0] ? h0 : 'today';
  applyTheme(); $('themeBtn').addEventListener('click', toggleTheme);
  /* the view bar is clear at the top (no band over the glow) and frosted once it sticks */
  const navEl = document.querySelector('.nav'); let navQ = false;
  const navStuck = () => { navQ = false; if (navEl) navEl.classList.toggle('stuck', navEl.getBoundingClientRect().top <= 1 && window.scrollY > 4); };
  addEventListener('scroll', () => { if (!navQ) { navQ = true; requestAnimationFrame(navStuck); } }, { passive: true });
  $('addBtn').addEventListener('click', () => sheet('Add', (b) => {
    const T = now();
    b.appendChild(quickAdd({ status: view === 'tasks' && ['someday', 'waiting', 'inbox'].includes(A.st.prefs.list) ? A.st.prefs.list : 'inbox', id: 'qaSheet', onadd: () => closeAll() }));
    b.appendChild(h('p', { class: 'hint' }, 'Dates: ', h('code', { text: 'today' }), ' ', h('code', { text: 'tomorrow' }), ' ', h('code', { text: 'fri' }), ' ', h('code', { text: 'dec 22' }), ' ', h('code', { text: 'in 3 days' }), ' · time ', h('code', { text: '3pm' }), ' ', h('code', { text: '9-10am' }),
      ' · length ', h('code', { text: '30m' }), ' ', h('code', { text: '1h' }), ' · repeat ', h('code', { text: 'every mon' }), ' ', h('code', { text: 'daily' }), ' · ', h('code', { text: '#tag' }), ' ', h('code', { text: '@context' }), ' ', h('code', { text: '+project' }), ' ', h('code', { text: '!1' }), ' ', h('code', { text: 'someday' })));
    b.appendChild(h('div', { class: 'row' }, btn('New event instead', () => { closeAll(); openEvent(null, { day: T.day }); }, 'ghost'), btn('New project', () => { closeAll(); openProject(null); }, 'ghost'), btn('New goal', () => { closeAll(); openGoal(null, {}); }, 'ghost')));
    setTimeout(() => { const i = $('qaSheet'); if (i) i.focus(); }, 60);
  }));
  $('setBtn').addEventListener('click', () => go('settings'));
  addEventListener('hashchange', () => { const k = (location.hash || '').slice(1); if (VIEWS[k] && k !== view) go(k); });
  addEventListener('ren:data', (e) => onLive(e.detail));
  if (window.REN && window.REN.last && window.REN.last.m) onLive(window.REN.last.m);
  addEventListener('storage', (e) => { if (e.key === C.TASKS_KEY || e.key === C.KEY) { load(); render(); } else if (e.key === THEME_KEY) applyTheme(true); });
  if (MQ) { try { MQ.addEventListener('change', () => { if (themePref() === 'auto') applyTheme(true); }); } catch (e) { /* old Safari */ } }
  render(); navStuck();
  getJSON('../nq/news_week.json').then((j) => { A.econ = j; if (['today', 'cal'].includes(view) && !document.querySelector('#sheet[open]')) render(); });
  setInterval(() => { tick(); }, 1000);
  setInterval(reminders, 20000);
  let lastDay = now().day;
  setInterval(() => { const d = now().day; if (d !== lastDay) { lastDay = d; render(); } }, 60000);
  window.PLANNER = { ready: () => true, A, C };
}
boot();
