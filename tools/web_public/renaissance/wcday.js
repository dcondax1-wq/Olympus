/* DAILY COMMAND + FOCUS DAY (owner directive 2026-12-14, references 03 + 04; SPEC section 4: "This is where I execute my day").
 * Daily: the selected date with prev / next and the 7-day strip, Daily Progress (tasks, events, top 3), Daily Focus (one primary outcome;
 * a suggestion from his own entries, with its reason, replaces nothing until he taps Accept), Top 3 Priorities (editable; suggestions need
 * Accept), the Schedule (a chronological timeline with a current-time marker and what is next; tap = open, edit or reschedule), and the
 * Task Checklist, the page's last section (the owner: the spec ends there).
 * Focus Day (#daily/focus): the time-blocked day with the current block highlighted, priority tasks, habit check-ins, focus metrics and
 * the upcoming block. Only his entries + read-only rows that say their source. No sample data. */
import * as C from './plancore.js?v=3';
import { A, h, now, save, commit, snap, sheet, toast, icon, ico, openTask, toggleDone,
  wcPanel, wcCheck, wcNum, wcBar, wcProg, wcChip, wcBtn, wcEmpty, wcMore, wcStrip, textSheet, CAT_ICON, catColor, whereOf } from './planui.js?v=3';
import { itemsFor, openItem, openEvent, openPlan } from './plancal.js?v=3';
import { dateBar, stripMarks, apptRow, newHabit } from './wcweek.js?v=1';

const md = (d) => `${C.WD[C.dow(d)]}, ${C.MON[Number(d.slice(5, 7)) - 1]} ${Number(d.slice(8))}`;
const dismissed = new Set();   // suggestions he waved away (this visit only)
const endOf = (x) => { const s = C.toMin(x.start), e = x.end ? C.toMin(x.end) : s + 30; return e > s ? e : s + 30; };
const span = (x) => `${C.fmtTime(x.start)} – ${C.fmtTime(C.toHm(Math.min(1439, endOf(x))))} (${C.fmtDurS(endOf(x) - C.toMin(x.start))})`;
/** the compact span of ref 04: "7:00–8:00 AM (1h)"; across noon "11:30 AM–12 PM (30m)". The range never breaks; the duration may go under it */
const spanC = (x) => {
  const a = C.fmtTime(x.start), b = C.fmtTime(C.toHm(Math.min(1439, endOf(x)))), d = C.fmtDurS(endOf(x) - C.toMin(x.start));
  const r = a.slice(-2) === b.slice(-2) ? `${a.slice(0, -3)}–${b}` : `${a.replace(':00 ', ' ')}–${b.replace(':00 ', ' ')}`;
  return h('span', { class: 'wc-meta' }, h('span', { class: 'nw', text: r }), ` (${d})`);
};

/** the tasks of a day: today = the Today list (overdue first) + what he finished today; another day = what is due or pinned there */
export function dayTasks(day, T) {
  if (day === T.day) {
    const L = C.lists(A.tasks, T.day);
    const done = A.tasks.filter((t) => t.done && t.doneAt && C.dayOf(new Date(t.doneAt)) === T.day && t.status !== 'someday');
    return { open: [...L.overdue, ...L.today], done };
  }
  const on = A.tasks.filter((t) => (t.due === day || t.top === day) && t.status !== 'someday');
  return { open: on.filter((t) => !t.done).sort(C.sortTasks), done: on.filter((t) => t.done) };
}
function addTaskFor(day) {
  textSheet(`New task · ${md(day)}`, [{ k: 'text', label: 'Task (a time, length or priority works: 3pm 30m !1)', max: 300, placeholder: 'e.g. call the bank 3pm 20m' }], (v) => {
    const T = now(), isT = day === T.day, p = C.parseQuick(v.text, day, isT ? T.min : 0, { status: isT ? 'today' : '' });
    if (!p.text) { toast('Write the task'); return false; }
    if (p.project) { p.tags.push(String(p.project).slice(0, 24)); p.project = ''; }
    if (!p.due && p.status !== 'someday' && !isT) p.due = day;
    const t = C.makeTask(p, T.ms); if (!t) return false;
    const u = snap(); A.tasks.push(t); commit(`Added${t.due ? ' · ' + C.dayWord(t.due, T.day) : ' to Today'}${t.time ? ' ' + C.fmtTime(t.time) : ''}`, u);
  }, { saveLabel: 'Add task' });
}
function editFocus(day) {
  textSheet('Daily focus', [{ k: 'f', label: `The one outcome for ${C.dayTitle(day)}`, value: C.dayFocusOf(A.st, day), max: 140, placeholder: 'What would make this day count?' }], (v) => {
    const u = snap(); const s = C.setDayFocus(A.st, day, v.f); commit(s ? 'Focus set' : 'Focus cleared', u);
  }, { saveLabel: 'Save focus' });
}
function editTop3(day) {
  const P = C.dayPlan(A.st, day).top3;
  textSheet('Top 3 Priorities', [0, 1, 2].map((i) => ({ k: 'p' + i, label: `Priority ${i + 1}`, value: P[i].text, max: 140, placeholder: i === 0 ? 'The most important outcome today' : '' })), (v) => {
    const u = snap(), R = C.dayRef(A.st, day);
    R.top3 = [0, 1, 2].map((i) => { const t = C.clip(v['p' + i], 140), o = R.top3[i]; return t && t === o.text ? o : { text: t, done: false, task: '' }; });
    R.at = Date.now(); commit('Top 3 saved', u);
  }, { lead: `${C.dayTitle(day)}. Tasks you pinned to this day fill any empty place.`, saveLabel: 'Save' });
}

/* ------------------------------------------------------------------ the page */
export function renderDaily(root) {
  const T = now(); if (!C.validDay(A.day || '')) A.day = T.day;
  const day = A.day, focus = A.sub === 'focus';
  root.appendChild(h('div', { class: 'wc-seg-row' }, h('div', { class: 'wc-seg', role: 'group', 'aria-label': 'Day view' },
    h('button', { type: 'button', 'aria-pressed': String(!focus), onclick: () => A.go('daily') }, 'Daily'), h('button', { type: 'button', 'aria-pressed': String(focus), onclick: () => A.go('daily/focus') }, 'Focus Day'))));
  root.appendChild(dateBar(C.dayTitle(day), () => { A.day = C.addDays(day, -1); A.render(); }, () => { A.day = C.addDays(day, 1); A.render(); }, day === T.day ? null : ['Today', () => { A.day = T.day; A.render(); }], ['Previous day', 'Next day']));
  if (focus) { focusDay(root, day, T); return; }
  const ws = C.weekStart(day);
  root.appendChild(wcStrip([0, 1, 2, 3, 4, 5, 6].map((k) => C.addDays(ws, k)), day, (d) => { A.day = d; A.render(); }, stripMarks(T), T.day));
  const it = itemsFor(day, { today: true }), D = dayTasks(day, T), top = C.dayTop3(A.st, A.tasks, day);
  root.appendChild(progress(day, T, it, D, top));
  root.appendChild(h('div', { class: 'wc-grid2 even' }, focusPanel(day, T), top3Panel(day, T, top)));
  root.appendChild(schedule(day, T, it));
  root.appendChild(checklist(day, T, D));   // the last section of Daily (owner 2026-12-14)
}

function progress(day, T, it, D, top) {
  const ev = it.timed.filter((x) => x.kind === 'event').concat(it.allDay.filter((x) => x.kind === 'event'));
  const evDone = ev.filter((x) => day < T.day || (day === T.day && (x.start ? endOf(x) <= T.min : false))).length;
  const tTot = D.open.length + D.done.length, tDone = D.done.length, pTot = top.length, pDone = top.filter((x) => x.done).length;
  const tot = tTot + ev.length + pTot, dn = tDone + evDone + pDone, pct = tot ? Math.round((dn / tot) * 100) : 0;
  const R = 34, L = 2 * Math.PI * R, NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 78 78'); svg.setAttribute('aria-hidden', 'true');
  for (const [cls, off] of [['tr', 0], ['fg', L * (1 - pct / 100)]]) { const c = document.createElementNS(NS, 'circle'); c.setAttribute('cx', '39'); c.setAttribute('cy', '39'); c.setAttribute('r', String(R)); c.setAttribute('class', cls); if (cls === 'fg') { c.setAttribute('stroke-dasharray', String(L)); c.setAttribute('stroke-dashoffset', String(off)); } svg.appendChild(c); }
  const stat = (ic, l, a, b) => h('div', {}, icon(ic), h('span', { text: l }), h('b', { text: `${a} / ${b}` }));
  return h('section', { class: 'wc-panel wc-dprog', 'aria-label': 'Daily progress' },
    h('div', { class: 'wc-ring', role: 'img', 'aria-label': `${pct}% of the day done` }, svg, h('b', { text: pct + '%' })),
    h('div', { class: 'ttl' }, h('h3', { text: 'Daily Progress' }), h('span', { text: tot ? `${dn} of ${tot} complete` : 'Nothing planned yet' })),
    h('div', { class: 'stats' }, stat('checkbox', 'Tasks', tDone, tTot), stat('calendar', 'Events', evDone, ev.length), stat('bolt', 'Top 3', pDone, pTot)));
}
function focusPanel(day, T) {
  const f = C.dayFocusOf(A.st, day), p = wcPanel({ icon: 'crosshair', title: 'Daily Focus', go: () => editFocus(day), goLabel: 'Edit the daily focus', id: 'wcFocus' });
  p.appendChild(h('p', { class: 'wc-focus' + (f ? '' : ' none'), text: f || 'No focus set: the one outcome that would make this day count.' }));
  const sug = day >= T.day ? C.suggestFocus(A.st, A.tasks, day, f) : null;
  if (sug && !dismissed.has(day + '|f|' + sug.task)) {
    p.appendChild(h('div', { class: 'wc-sug', role: 'group', 'aria-label': 'Suggested focus' }, h('span', { class: 'k', text: f ? 'Another option' : 'Suggested' }), h('b', { text: sug.text }), h('span', { class: 'why', text: 'Why: ' + sug.why }),
      h('div', { class: 'wc-btns' }, wcBtn(f ? 'Replace' : 'Accept', () => { const u = snap(); C.setDayFocus(A.st, day, sug.text); commit('Focus set', u); }), wcBtn('Not now', () => { dismissed.add(day + '|f|' + sug.task); A.render(); }, 'soft'))));
  } else if (!f) p.appendChild(wcBtn('Set focus', () => editFocus(day), 'soft sm', 'pen'));
  return p;
}
function top3Panel(day, T, top) {
  const p = wcPanel({ icon: 'bolt', title: 'Top 3 Priorities', go: () => editTop3(day), goLabel: 'Edit the top 3', id: 'wcTop3' });
  const ul = h('ul', { class: 'wc-list' });
  top.forEach((x, i) => ul.appendChild(h('li', { class: 'wc-row' + (x.done ? ' done' : '') },
    wcNum(i + 1, i === 0, () => {
      if (x.task) { toggleDone(x.task); return; }
      const u = snap(), R = C.dayRef(A.st, day); R.top3[x.slot].done = !R.top3[x.slot].done; commit(R.top3[x.slot].done ? 'Done' : 'Reopened', u);
    }, (x.done ? 'Not done: ' : 'Done: ') + x.text, x.done),
    h('button', { type: 'button', class: 'main', onclick: () => (x.task ? openTask(x.task) : editTop3(day)) }, h('span', { class: 't', text: x.text }), x.task ? h('span', { class: 'wc-meta', text: x.slot < 0 ? 'pinned task' : 'task' }) : null))));
  let sugs = [];
  if (top.length < 3 && day >= T.day) {
    const have = new Set(top.map((x) => x.task).filter(Boolean));
    sugs = C.top3(A.tasks, day).suggested.filter((s) => !have.has(s.t.id) && !dismissed.has(day + '|t|' + s.t.id)).slice(0, 3 - top.length);
    for (const s of sugs) ul.appendChild(h('li', { class: 'wc-row sug' }, h('span', { class: 'main' }, h('span', { class: 't', text: s.t.text }), h('span', { class: 'wc-meta', text: 'Suggested · ' + s.why })),
      wcBtn('Accept', () => {
        const u = snap(), R = C.dayRef(A.st, day), k = R.top3.findIndex((y) => !y.text);
        if (k < 0) { toast('Your top 3 is full'); return; }
        R.top3[k] = { text: s.t.text, done: false, task: s.t.id }; R.at = Date.now(); commit('Added to your top 3', u);
      }, 'sm soft', null, { 'aria-label': 'Accept: ' + s.t.text })));
  }
  if (!top.length && !sugs.length) { p.appendChild(wcEmpty('Pick the three outcomes that make this day a win.', 'Set top 3', () => editTop3(day))); return p; }
  p.appendChild(ul);
  if (top.length && top.length < 3 && !sugs.length) p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => editTop3(day) }, icon('plus'), `Add priority ${top.length + 1}`));
  return p;
}
function nextUp(T) {
  for (const d of [T.day, C.addDays(T.day, 1)]) {
    const x = itemsFor(d, { today: true }).timed.find((y) => !y.bg && y.kind !== 'block' && !y.done && (d > T.day || C.toMin(y.start) > T.min));
    if (x) return { x, d };
  }
  return null;
}
function schedule(day, T, it) {
  const isT = day === T.day, rows = it.timed.filter((x) => x.kind !== 'market');
  const p = wcPanel({ icon: 'calendar', title: 'Schedule', side: isT ? 'Today' : md(day), add: () => openEvent(null, { day: day < T.day ? T.day : day, start: isT ? C.toHm(Math.min(1380, Math.ceil((T.min + 1) / 60) * 60)) : '09:00' }), addLabel: 'Add an event', id: 'wcSched' });
  /* what is next (today only): the green card of reference 03 */
  if (isT) {
    const n = nextUp(T);
    if (n) {
      const w = whereOf(n.x), mins = (n.d === T.day ? 0 : 1440) + C.toMin(n.x.start) - T.min;
      p.appendChild(h('p', { class: 'wc-meta', style: 'margin:0 0 4px;font-weight:650;color:var(--wc-text)' }, icon('play'), 'Next up'));
      p.appendChild(h('button', { type: 'button', class: 'wc-next', onclick: () => openItem(n.x), 'aria-label': `Next up: ${n.x.title}, in ${C.fmtDur(mins)}` }, h('i', { class: 'cb', 'aria-hidden': 'true' }),
        h('span', {}, h('b', { text: n.x.title }), h('span', { class: 'wc-meta', style: 'display:block;color:var(--wc-text)', text: `${n.d === T.day ? '' : 'Tomorrow '}${C.fmtTime(n.x.start)}${n.x.end && n.x.kind !== 'econ' ? ' – ' + C.fmtTime(n.x.end) : ''} (in ${C.fmtDurS(mins)})` }),
          w.text ? h('span', { class: 'wc-meta', style: 'display:flex;align-items:center;gap:4px' }, icon(w.icon), h('span', { text: w.text })) : null), icon('chev-r')));
    } else p.appendChild(h('p', { class: 'wc-meta', style: 'margin:0 0 6px', text: 'Nothing else scheduled today.' }));
  }
  if (it.allDay.length) p.appendChild(h('div', { class: 'wc-alld', style: 'margin-top:8px' }, it.allDay.slice(0, 6).map((x) => { const b = h('button', { type: 'button', onclick: () => openItem(x), title: x.title }, x.title); b.style.setProperty('--cat', x.kind === 'event' ? catColor(x) : 'var(--c-deadlines)'); return b; })));
  if (!rows.length) {
    p.appendChild(wcEmpty(`Nothing scheduled for ${isT ? 'today' : md(day)}.`, 'Add event', () => openEvent(null, { day: day < T.day ? T.day : day, start: '09:00' }), day >= T.day ? wcBtn('Plan my day', () => openPlan(day), 'ghost', 'layers') : null));
    return p;
  }
  /* the timeline: hour rows where nothing is on, the items, and the current-time marker */
  const first = Math.min(...rows.map((x) => C.toMin(x.start))), last = Math.max(...rows.map(endOf));
  const H0 = Math.floor(Math.min(first, 480, isT ? T.min : 1440) / 60), H1 = Math.min(24, Math.ceil(Math.max(last, 1080, isT ? T.min + 30 : 0) / 60));
  const ent = rows.map((x) => ({ m: C.toMin(x.start), x }));
  for (let H = H0; H < H1; H++) if (!rows.some((x) => C.toMin(x.start) < (H + 1) * 60 && endOf(x) > H * 60)) ent.push({ m: H * 60, hr: true });
  ent.sort((a, b) => a.m - b.m || (a.hr ? -1 : 1));
  const ol = h('ol', { class: 'wc-tl', 'aria-label': 'Timeline' });
  let nowDone = !isT;
  const nowRow = () => h('li', { class: 'now', 'aria-label': 'Now ' + C.fmtTime(C.toHm(T.min)) }, h('span', { text: C.fmtTime(C.toHm(T.min)) }), h('i'));
  for (const e of ent) {
    if (!nowDone && e.m > T.min) { ol.appendChild(nowRow()); nowDone = true; }
    if (e.hr) ol.appendChild(h('li', { class: 'hr' }, h('span', { text: C.fmtTime(C.toHm(e.m)) }), h('i')));
    else ol.appendChild(h('li', {}, apptRow(e.x, day, T)));
  }
  if (!nowDone) ol.appendChild(nowRow());
  p.appendChild(ol);
  if (rows.some((x) => x.kind === 'econ')) p.appendChild(h('p', { class: 'wc-src', text: 'News rows: the bots\' high-impact calendar (nq/news_week.json), in your phone\'s time.' }));
  if (day >= T.day) p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => openPlan(day) }, icon('layers'), 'Plan my day (place tasks around this)'));
  return p;
}
function checklist(day, T, D) {
  const all = [...D.open, ...D.done], dn = D.done.length;
  const p = wcPanel({ icon: 'calcheck', title: 'Task Checklist', q: day === T.day ? '(Today)' : `(${md(day)})`, go: () => A.go('tasks'), goLabel: 'Open Tasks', id: 'wcChecklist' });
  if (!all.length) { p.appendChild(wcEmpty(`No tasks for ${day === T.day ? 'today' : md(day)}.`, 'Add task', () => addTaskFor(day))); return p; }
  p.appendChild(h('ul', { class: 'wc-list' }, all.slice(0, 12).map((t) => {
    const late = C.isOverdue(t, T.day), chips = [];
    if (t.time) chips.push(wcChip(C.fmtTime(t.time), 'line'));
    if (t.prio) chips.push(wcChip('P' + t.prio, t.prio === 1 ? 'blue' : 'line'));
    return h('li', { class: 'wc-row' + (t.done ? ' done' : '') }, wcCheck(t.done, (t.done ? 'Mark not done: ' : 'Done: ') + t.text, () => toggleDone(t.id)),
      h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text }), late ? h('span', { class: 'wc-meta late', text: 'Overdue · since ' + C.dayWordLc(t.due, T.day) }) : null),
      chips.length ? h('span', { class: 'r', style: 'display:flex;gap:4px' }, chips) : null);
  })));
  if (all.length > 12) p.appendChild(wcMore(`All ${all.length} tasks`, () => A.go('tasks')));
  p.append(...wcProg(dn, all.length, 'completed', dn === all.length ? 'green' : ''));
  p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => addTaskFor(day) }, icon('plus'), 'Add task'));
  return p;
}

/* ------------------------------------------------------------------ Focus Day (reference 04) */
function focusDay(root, day, T) {
  const isT = day === T.day, blocks = itemsFor(day, { today: true }).timed.filter((x) => !['market', 'econ', 'k7'].includes(x.kind));
  const grid = h('div', { class: 'wc-grid2 fd' }), col = h('div', { class: 'wc-col' });
  grid.append(blockSchedule(day, T, blocks), col);
  col.append(priorityTasks(day, T), habitCheckins(day, T), metrics(day, T, blocks), upcomingBlock(day, T, blocks));
  root.appendChild(grid);
}
function blockSchedule(day, T, blocks) {
  const isT = day === T.day, addBlock = () => openEvent(null, { day: day < T.day ? T.day : day, start: isT ? C.toHm(Math.min(1380, Math.ceil((T.min + 1) / 60) * 60)) : '09:00' });
  const p = wcPanel({ icon: 'calendar', title: 'Time-Blocked Schedule', id: 'wcBlocks' });   // ref 04: the title alone; "Add block" sits under the blocks
  p.appendChild(h('p', { class: 'wc-meta', style: 'margin:-4px 0 8px 30px', text: `Focus Day · ${blocks.length} Block${blocks.length === 1 ? '' : 's'}` }));
  if (!blocks.length) {
    p.appendChild(wcEmpty('No time blocks for this day. Add events, or let the planner place your tasks around your commitments.', 'Add block', () => openEvent(null, { day: day < T.day ? T.day : day, start: '09:00' }), day >= T.day ? wcBtn('Plan my day', () => openPlan(day), 'ghost', 'layers') : null));
    return p;
  }
  const lbl = (m) => { const s = C.fmtTime(C.toHm(Math.min(1439, m))).split(' '); return h('span', { class: 'h' }, h('span', { text: s[0] }), h('br'), h('span', { text: s[1] })); };
  const ul = h('ul', { class: 'wc-fd' }); let prevEnd = null;
  for (const x of blocks) {
    const s = C.toMin(x.start), e = endOf(x);
    if (prevEnd != null && s - prevEnd >= 30) ul.appendChild(h('li', {}, lbl(prevEnd), h('i', { class: 'o' }), h('span', { style: 'min-height:34px' })));
    const cur = isT && T.min >= s && T.min < e, past = day < T.day || (isT && e <= T.min);
    const b = h('button', { type: 'button', class: 'blk' + (cur ? ' cur' : '') + (past ? ' past' : ''), onclick: () => openItem(x), 'aria-label': `${x.title}, ${span(x)}${cur ? ', current block' : ''}` },
      icon(x.kind === 'fixed' ? 'clock' : x.kind === 'task' ? 'checkbox' : x.kind === 'block' ? 'layers' : CAT_ICON[x.cal] || 'calendar'),
      h('b', { text: x.title }), spanC(x), cur ? wcChip('Current Block', 'solid') : null);
    ul.appendChild(h('li', {}, lbl(s), h('i', { class: 'o' }), b));
    prevEnd = Math.max(prevEnd == null ? 0 : prevEnd, e);
  }
  ul.appendChild(h('li', {}, lbl(prevEnd), h('i', { class: 'o' }), h('span')));
  p.appendChild(ul);
  p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: addBlock }, icon('plus'), 'Add block'));
  return p;
}
function priorityTasks(day, T) {
  const D = dayTasks(day, T), linked = new Set(C.dayTop3(A.st, A.tasks, day).map((x) => x.task).filter(Boolean));
  const open = D.open.slice().sort((a, b) => Number(linked.has(b.id)) - Number(linked.has(a.id)) || C.score(b, day) - C.score(a, day));
  const L = open.concat(D.done).slice(0, 5), dn = L.filter((t) => t.done).length;
  const p = wcPanel({ icon: 'checkcircle', title: 'Priority Tasks', q: day === T.day ? '(Today)' : '', go: () => A.go('tasks'), goLabel: 'Open Tasks', id: 'wcPTasks' });
  if (!L.length) { p.appendChild(wcEmpty('No tasks for this day.', 'Add task', () => addTaskFor(day))); return p; }
  p.appendChild(h('ul', { class: 'wc-list' }, L.map((t) => h('li', { class: 'wc-row' + (t.done ? ' done' : '') }, wcCheck(t.done, (t.done ? 'Mark not done: ' : 'Done: ') + t.text, () => toggleDone(t.id)),
    h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text }))))));
  p.append(...wcProg(dn, L.length, 'completed'));
  return p;
}
function habitCheckins(day, T) {
  const H = C.habitsDue(A.st, day), future = day > T.day;
  const p = wcPanel({ icon: 'layers', title: 'Habit Check-Ins', go: () => A.go('more/habits'), goLabel: 'Open Habits', id: 'wcHabitsDay' });
  if (!A.st.habits.some((x) => !x.archived)) { p.appendChild(wcEmpty('No habits yet.', 'Add habit', () => newHabit(C.weekStart(day)))); return p; }
  if (!H.length) { p.appendChild(h('p', { class: 'wc-meta', text: 'Every habit is at its target for this week.' })); return p; }
  p.appendChild(h('ul', { class: 'wc-list' }, H.map((x) => {
    const on = !!(A.st.habitLog[day] && A.st.habitLog[day][x.id]);
    return h('li', { class: 'wc-row' }, wcCheck(on, (on ? 'Not done: ' : 'Done: ') + x.name, () => {
      if (future) { toast('That day has not come yet'); return; }
      const u = snap(), log = A.st.habitLog;
      if (on) { delete log[day][x.id]; if (!Object.keys(log[day]).length) delete log[day]; } else { log[day] = log[day] || {}; log[day][x.id] = 1; }
      commit(on ? 'Unchecked' : 'Checked in', u);
    }), h('span', { class: 'main' }, h('span', { class: 't', text: x.name })));   // one line like ref 04 (the weekly target lives in Habits)
  })));
  return p;
}
function metrics(day, T, blocks) {
  const isT = day === T.day, dur = (x) => endOf(x) - C.toMin(x.start);
  const deep = blocks.filter((x) => x.kind === 'block' || (x.kind === 'event' && (x.cal === 'focus' || x.cal === 'research')));
  const total = blocks.reduce((a, x) => a + dur(x), 0), dm = deep.reduce((a, x) => a + dur(x), 0);
  const doneM = deep.reduce((a, x) => a + (day < T.day ? dur(x) : isT ? Math.max(0, Math.min(dur(x), T.min - C.toMin(x.start))) : 0), 0);
  const logged = A.st.focus.filter((s) => !s.imported && C.dayOf(new Date(s.start)) === day).reduce((a, s) => a + (s.mins || 0), 0);
  const p = wcPanel({ icon: 'chart', title: 'Focus Metrics', q: isT ? '(Today)' : '', id: 'wcMetrics',
    side: h('button', { type: 'button', class: 'go', 'aria-label': 'How these are counted', title: 'How these are counted', onclick: () => toast('Deep work = your Focus and Research blocks plus planned task blocks. Focus time = their share of the blocked day. Day Focus = how much of that deep work is behind you.') }, ico('info')) });
  if (!blocks.length) { p.appendChild(h('p', { class: 'wc-meta', text: 'No blocks yet, so nothing to measure. Put Focus or Research blocks in your day.' })); return p; }
  const fp = total ? Math.round((dm / total) * 100) : 0, dp = dm ? Math.round((doneM / dm) * 100) : 0;
  p.appendChild(h('div', { class: 'wc-metrics' }, h('div', {}, h('b', { text: C.fmtDurS(dm) }), h('span', { text: 'Deep Work' })), h('div', {}, h('b', { text: String(blocks.length) }), h('span', { text: 'Blocks' })), h('div', {}, h('b', { text: fp + '%' }), h('span', { text: 'Focus Time' }))));
  p.appendChild(h('div', { class: 'wc-prog' }, h('span', { text: 'Day Focus' }), h('b', { text: dp + '%' })));
  p.appendChild(wcBar(dp, 'Deep work done so far'));
  if (logged) p.appendChild(h('p', { class: 'wc-src', text: `Focus timer: ${C.fmtDur(logged)} logged on this day.` }));
  return p;
}
function upcomingBlock(day, T, blocks) {
  const isT = day === T.day, nx = isT ? blocks.find((x) => C.toMin(x.start) > T.min) : day > T.day ? blocks[0] : null;
  const p = wcPanel({ icon: 'calendar', title: 'Upcoming Block', id: 'wcUpBlock' });
  if (!nx) { p.appendChild(h('p', { class: 'wc-meta', text: day < T.day ? 'This day is over.' : blocks.length ? 'No more blocks today.' : 'No blocks planned yet.' })); return p; }
  p.appendChild(h('button', { type: 'button', class: 'wc-up', onclick: () => openItem(nx) }, h('i', { class: 'cb', 'aria-hidden': 'true' }), icon(CAT_ICON[nx.cal] || 'calendar'), h('span', {}, h('b', { text: nx.title }), Object.assign(spanC(nx), { style: 'display:block;color:var(--wc-text)' }))));
  return p;
}
