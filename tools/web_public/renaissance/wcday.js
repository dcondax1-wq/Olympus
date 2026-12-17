/* TODAY (route #daily, the Planner's landing page since night 12-17; was Daily Command, owner directive 2026-12-14, reference 03) and the
 * block view of a day (#daily/focus, "Day blocks"; was Focus Day, reference 04). Today reads top to bottom the way a busy day does:
 *   Next up (what is on now / next, and how soon) · Focus (one outcome; a suggestion from his own entries waits for his Accept) ·
 *   Top 3 must-dos (set by him; suggestions need Accept, never the same task twice on the page) · Time blocks (the bots' trading windows,
 *   then the day in order with the free time between, a now-line) · Tasks (today's checklist; the backlog folds into "Later") - the
 *   last section (owner 2026-12-14: nothing after it).
 * Only his entries + read-only rows that say their source (the PC report, the bots' news calendar, the bots' usual hours). No sample data. */
import * as C from './plancore.js?v=3';
import { A, h, now, save, commit, snap, sheet, toast, icon, ico, openTask, toggleDone,
  wcPanel, wcCheck, wcNum, wcBar, wcProg, wcChip, wcBtn, wcEmpty, wcMore, wcStrip, textSheet, CAT_ICON, catColor, whereOf } from './planui.js?v=3';
import { itemsFor, openItem, openEvent, openPlan } from './plancal.js?v=4';
import { dateBar, stripMarks, apptRow, newHabit } from './wcweek.js?v=2';

const md = (d) => `${C.WD[C.dow(d)]}, ${C.MON[Number(d.slice(5, 7)) - 1]} ${Number(d.slice(8))}`;
const dismissed = new Set();   // suggestions he waved away (this visit only)
const endOf = (x) => { const s = C.toMin(x.start), e = x.end ? C.toMin(x.end) : s + 30; return e > s ? e : s + 30; };
const span = (x) => `${C.fmtTime(x.start)} – ${C.fmtTime(C.toHm(Math.min(1439, endOf(x))))} (${C.fmtDurS(endOf(x) - C.toMin(x.start))})`;
/** the compact span of a block: "7:00–8:00 AM (1h)"; across noon "11:30 AM–12 PM (30m)". The range never breaks; the duration may go under it */
const spanC = (x) => {
  const a = C.fmtTime(x.start), b = C.fmtTime(C.toHm(Math.min(1439, endOf(x)))), d = C.fmtDurS(endOf(x) - C.toMin(x.start));
  const r = a.slice(-2) === b.slice(-2) ? `${a.slice(0, -3)}–${b}` : `${a.replace(':00 ', ' ')}–${b.replace(':00 ', ' ')}`;
  return h('span', { class: 'wc-meta' }, h('span', { class: 'nw', text: r }), ` (${d})`);
};
const range = (a, b) => `${C.fmtTime(a)} – ${C.fmtTime(b)}`;
const botName = () => { try { return (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior'; } catch (e) { return 'Zlarior'; } };
let showAllTasks = false;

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
  textSheet('Focus', [{ k: 'f', label: `The one outcome for ${C.dayTitle(day)}`, value: C.dayFocusOf(A.st, day), max: 140, placeholder: 'What would make this day count?' }], (v) => {
    const u = snap(); const s = C.setDayFocus(A.st, day, v.f); commit(s ? 'Focus set' : 'Focus cleared', u);
  }, { saveLabel: 'Save focus' });
}
function editTop3(day) {
  const P = C.dayPlan(A.st, day).top3;
  textSheet('Top 3 must-dos', [0, 1, 2].map((i) => ({ k: 'p' + i, label: `Must-do ${i + 1}`, value: P[i].text, max: 140, placeholder: i === 0 ? 'The most important thing today' : '' })), (v) => {
    const u = snap(), R = C.dayRef(A.st, day);
    R.top3 = [0, 1, 2].map((i) => { const t = C.clip(v['p' + i], 140), o = R.top3[i]; return t && t === o.text ? o : { text: t, done: false, task: '' }; });
    R.at = Date.now(); commit('Top 3 saved', u);
  }, { lead: `${C.dayTitle(day)}. Tasks you pinned to this day fill any empty place.`, saveLabel: 'Save' });
}

/* ------------------------------------------------------------------ the bots' trading windows (read-only; never a hidden bot) */
/** 'next entry window Thu 02:00-15:30 ET' | 'entry window open until 15:30 ET' | 'open now, closes 15:30 ET' -> { open, wd, a, z } (ET 'HH:MM') */
export function parseWindow(text) {
  const s = String(text || '');
  let m = /(?:open until|closes)\s+(\d{1,2}):(\d{2})\s*ET/i.exec(s);
  if (m) return { open: true, wd: '', a: '', z: `${m[1].padStart(2, '0')}:${m[2]}` };
  m = /\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\w*\s+(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})\s*ET/i.exec(s);
  if (m) return { open: false, wd: m[1].slice(0, 3).toLowerCase(), a: `${m[2].padStart(2, '0')}:${m[3]}`, z: `${m[4].padStart(2, '0')}:${m[5]}` };
  return null;
}
/** the ET day ('YYYY-MM-DD', weekday 0-6) of a local day: the ET date at local noon (the US is one day everywhere at noon) */
function etDayOf(day) {
  try {
    const [y, m, d] = day.split('-').map(Number), t = new Date(y, m - 1, d, 12, 0);
    const p = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(t), g = (k) => (p.find((x) => x.type === k) || {}).value;
    return `${g('year')}-${g('month')}-${g('day')}`;
  } catch (e) { return day; }
}
/** the bots' rows for a day: [{ name, a, z (local 'HH:MM'), state: 'now' | 'later' | 'done' | 'off', src }]; a weekend says so */
export function botWindows(day, T) {
  const ed = etDayOf(day), w = C.dow(ed), weekend = w === 0 || w === 6, out = [];
  if (weekend) return { weekend: true, rows: [] };
  const live = A.M && A.M.cards ? A.M.cards : null, wd3 = C.WD[w].toLowerCase();
  const at = (hm) => C.etToLocal(ed, hm);
  const row = (name, a, z, src) => {
    const A1 = at(a), Z1 = at(z); if (A1.day !== day && Z1.day !== day) return;
    const s = A1.day === day ? A1.time : '00:00', e = Z1.day === day ? Z1.time : '23:59';
    const st = day < T.day ? 'done' : day > T.day ? 'later' : T.min >= C.toMin(e) ? 'done' : T.min >= C.toMin(s) ? 'now' : 'later';
    out.push({ name, a: s, z: e, state: st, src });
  };
  /* the 50K bot (LIT): its own card's window when the PC report gives today's hours, else its usual entry hours (02:00-15:30 ET, weekdays) */
  const lw = live && live.lit && live.lit.window ? parseWindow(live.lit.window.text) : null;
  if (lw && !lw.open && lw.wd === wd3) row(botName(), lw.a, lw.z, 'PC report');
  else if (lw && lw.open && day === T.day) row(botName(), '02:00', lw.z, 'PC report');
  else row(botName(), '02:00', '15:30', 'usual hours');
  /* ATLAS: only from the PC report (its members' hours change); no report -> no row */
  const aw = live && live.atlas && live.atlas.window ? parseWindow(live.atlas.window.text) : null;
  if (aw && !aw.open && aw.wd === wd3) row('ATLAS', aw.a, aw.z, 'PC report');
  else if (aw && aw.open && day === T.day) out.push({ name: 'ATLAS', a: '', z: at(aw.z).time, state: 'now', src: 'PC report' });
  else if (aw && !aw.open && aw.wd && day === T.day) {
    const W = C.WD.findIndex((x) => x.toLowerCase() === aw.wd), nx = C.addDays(ed, (W - w + 7) % 7 || 7), a1 = C.etToLocal(nx, aw.a), z1 = C.etToLocal(nx, aw.z);
    out.push({ name: 'ATLAS', a: '', z: '', state: 'off', src: 'PC report', note: `Not today · next window ${C.WD[C.dow(a1.day)]} ${C.fmtTime(a1.time)} – ${C.fmtTime(z1.time)}`, day: nx });
  }
  row('NQ market (cash session)', '09:30', '16:00', 'regular hours, holidays not checked');
  if (out.length) out[out.length - 1].market = true;
  return { weekend: false, rows: out };
}
function botsBlock(day, T) {
  const B = botWindows(day, T), isT = day === T.day;
  const box = h('div', { class: 'wc-botsw', role: 'group', 'aria-label': 'The bots today' }, h('p', { class: 'wc-bots-h' }, icon('chart'), isT ? 'Bots today' : 'Bots on ' + md(day)));
  if (B.weekend) { box.appendChild(h('ul', { class: 'wc-bots' }, h('li', {}, h('i', { class: 'cb off', 'aria-hidden': 'true' }), h('span', {}, h('b', { text: 'Market closed' }), h('span', { class: 'wc-meta', text: 'The bots do not trade on the weekend. Futures reopen Sunday 6:00 PM New York time.' }))))); return box; }
  const chipOf = (r) => (r.state === 'off' ? null : r.state === 'now' ? wcChip(r.market ? 'Open now' : 'Window open', 'blue') : r.state === 'later' ? wcChip(isT ? 'Later today' : 'Scheduled', 'line')
    : wcChip(r.market ? 'Closed' : 'Done for today', 'line'));
  box.appendChild(h('ul', { class: 'wc-bots' }, B.rows.map((r) => h('li', {},
    h('i', { class: 'cb' + (r.state === 'done' || r.state === 'off' ? ' off' : ''), 'aria-hidden': 'true' }),
    h('span', {}, h('b', { text: r.name }), h('span', { class: 'wc-meta', text: r.note ? `${r.note} · ${r.src}` : `${r.a ? range(r.a, r.z) : 'until ' + C.fmtTime(r.z)} · ${r.src}` })),
    chipOf(r)))));
  return box;
}

/* ------------------------------------------------------------------ the page */
export function renderDaily(root) {
  const T = now(); if (!C.validDay(A.day || '')) A.day = T.day;
  const day = A.day, focus = A.sub === 'focus';
  const nb = (d) => `${C.WD[C.dow(d)]} ${Number(d.slice(8))}`;
  root.appendChild(dateBar(md(day), () => { A.day = C.addDays(day, -1); A.render(); }, () => { A.day = C.addDays(day, 1); A.render(); }, day === T.day ? null : ['Back to today', () => { A.day = T.day; A.render(); }],
    ['Previous day', 'Next day'], [nb(C.addDays(day, -1)), nb(C.addDays(day, 1))]));
  if (focus) { focusDay(root, day, T); return; }
  const it = itemsFor(day, { today: true }), D = dayTasks(day, T), top = C.dayTop3(A.st, A.tasks, day);
  const fsug = day >= T.day ? C.suggestFocus(A.st, A.tasks, day, C.dayFocusOf(A.st, day)) : null;
  if (day >= T.day) root.appendChild(nextCard(day, T));
  root.appendChild(focusPanel(day, T, fsug));
  root.appendChild(top3Panel(day, T, top, fsug));
  root.appendChild(schedule(day, T, it));
  root.appendChild(checklist(day, T, D));   // the last section of Today (owner 2026-12-14: nothing invented after it)
}

/** Next up: what is on now (until when) or next (how soon); on a later day, the first thing of that day */
function nextCard(day, T) {
  const isT = day === T.day, rows = itemsFor(day, { today: true }).timed.filter((y) => !y.bg && y.kind !== 'block' && y.kind !== 'market' && !y.done);
  const cur = isT ? rows.find((y) => C.toMin(y.start) <= T.min && endOf(y) > T.min) : null;
  let nx = isT ? rows.find((y) => C.toMin(y.start) > T.min) : rows[0], nd = day;
  if (isT && !nx) { const tm = C.addDays(T.day, 1), r2 = itemsFor(tm, { today: true }).timed.filter((y) => !y.bg && y.kind !== 'block' && y.kind !== 'market'); if (r2.length) { nx = r2[0]; nd = tm; } }
  const x = cur || nx;
  if (!x) return h('div', { class: 'wc-next none', id: 'wcNext', role: 'status' }, h('span', {}, h('span', { class: 'k', text: isT ? 'Next up' : 'First up' }), h('b', { text: isT ? 'Nothing else scheduled today' : 'Nothing scheduled' }), h('span', { class: 'wc-meta', text: 'Tap Add to put an event or a timed task on the day.' })));
  const w = whereOf(x), mins = (nd === T.day ? 0 : 1440) + C.toMin(x.start) - T.min;
  const when = cur ? `Now · until ${C.fmtTime(C.toHm(endOf(cur)))}` : isT ? `${nd === T.day ? '' : 'Tomorrow '}${C.fmtTime(x.start)} · in ${C.fmtDur(mins)}` : C.fmtTime(x.start) + (x.end && x.kind !== 'econ' ? ' – ' + C.fmtTime(x.end) : '');
  const then = cur && nx ? `Then ${C.fmtTime(nx.start)}: ${nx.title}` : '';
  return h('button', { type: 'button', class: 'wc-next', id: 'wcNext', onclick: () => openItem(x), 'aria-label': `${cur ? 'Now' : isT ? 'Next up' : 'First up'}: ${x.title}, ${when}` }, h('i', { class: 'cb', 'aria-hidden': 'true' }),
    h('span', {}, h('span', { class: 'k', text: cur ? 'Now' : isT ? 'Next up' : 'First up' }), h('b', { text: x.title }), h('span', { class: 'wc-meta', text: when }),
      w.text ? h('span', { class: 'wc-meta', text: w.text }) : null, then ? h('span', { class: 'wc-meta', text: then }) : null), icon('chev-r'));
}
function focusPanel(day, T, sug) {
  const f = C.dayFocusOf(A.st, day), p = wcPanel({ icon: 'crosshair', title: 'Focus', q: day === T.day ? '' : '(' + md(day) + ')', go: () => editFocus(day), goLabel: 'Edit the focus', id: 'wcFocus' });
  if (f) p.appendChild(h('p', { class: 'wc-focus', text: f }));
  if (sug && !f && !dismissed.has(day + '|f|' + sug.task)) {
    p.appendChild(h('p', { class: 'wc-focus none', text: 'The one outcome that would make this day count.' }));
    p.appendChild(h('div', { class: 'wc-sug', role: 'group', 'aria-label': 'Suggested focus' }, h('span', { class: 'k', text: 'Suggested' }), h('b', { text: sug.text }), h('span', { class: 'why', text: 'Why: ' + sug.why }),
      h('div', { class: 'wc-btns' }, wcBtn('Accept', () => { const u = snap(); C.setDayFocus(A.st, day, sug.text); commit('Focus set', u); }), wcBtn('Not now', () => { dismissed.add(day + '|f|' + sug.task); A.render(); }, 'soft'))));
  } else if (!f) p.appendChild(wcEmpty('No focus set: the one outcome that would make this day count.', 'Set focus', () => editFocus(day)));
  return p;
}
function top3Panel(day, T, top, fsug) {
  const p = wcPanel({ icon: 'bolt', title: 'Top 3 must-dos', go: () => editTop3(day), goLabel: 'Edit the top 3', id: 'wcTop3' });
  const ul = h('ul', { class: 'wc-list' });
  top.forEach((x, i) => ul.appendChild(h('li', { class: 'wc-row' + (x.done ? ' done' : '') },
    wcNum(i + 1, i === 0, () => {
      if (x.task) { toggleDone(x.task); return; }
      const u = snap(), R = C.dayRef(A.st, day); R.top3[x.slot].done = !R.top3[x.slot].done; commit(R.top3[x.slot].done ? 'Done' : 'Reopened', u);
    }, (x.done ? 'Not done: ' : 'Done: ') + x.text, x.done),
    h('button', { type: 'button', class: 'main', onclick: () => (x.task ? openTask(x.task) : editTop3(day)) }, h('span', { class: 't', text: x.text }), x.task ? h('span', { class: 'wc-meta', text: x.slot < 0 ? 'Pinned task' : 'Task' }) : null))));
  let sugs = [];
  if (top.length < 3 && day >= T.day) {
    /* never the same task twice on the page: the focus suggestion (while it waits for Accept) is left out here */
    const have = new Set(top.map((x) => x.task).filter(Boolean)), showF = fsug && !C.dayFocusOf(A.st, day) && !dismissed.has(day + '|f|' + fsug.task) ? fsug.task : '';
    sugs = C.top3(A.tasks, day).suggested.filter((s) => !have.has(s.t.id) && s.t.id !== showF && !dismissed.has(day + '|t|' + s.t.id)).slice(0, 3 - top.length);
    for (const s of sugs) ul.appendChild(h('li', { class: 'wc-row sug sug2' }, h('span', { class: 'main' }, h('span', { class: 't', text: s.t.text }), h('span', { class: 'wc-meta', text: 'Suggested · ' + s.why })),
      h('div', { class: 'wc-btns' },
        h('button', { type: 'button', class: 'x', onclick: () => { dismissed.add(day + '|t|' + s.t.id); A.render(); }, 'aria-label': 'Not now: ' + s.t.text, title: 'Not now' }, icon('x')),
        wcBtn('Add', () => {
          const u = snap(), R = C.dayRef(A.st, day), k = R.top3.findIndex((y) => !y.text);
          if (k < 0) { toast('Your top 3 is full'); return; }
          R.top3[k] = { text: s.t.text, done: false, task: s.t.id }; R.at = Date.now(); commit('Added to your top 3', u);
        }, 'sm soft', null, { 'aria-label': 'Accept: ' + s.t.text }))));
  }
  if (!top.length && !sugs.length) { p.appendChild(wcEmpty('Pick the three things that make this day a win.', 'Set top 3', () => editTop3(day))); return p; }
  p.appendChild(ul);
  if (top.length && top.length < 3 && !sugs.length) p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => editTop3(day) }, icon('plus'), `Add must-do ${top.length + 1}`));
  return p;
}
function schedule(day, T, it) {
  const isT = day === T.day, rows = it.timed.filter((x) => x.kind !== 'market');
  const addEv = () => openEvent(null, { day: day < T.day ? T.day : day, start: isT ? C.toHm(Math.min(1380, Math.ceil((T.min + 1) / 60) * 60)) : '09:00' });
  const p = wcPanel({ icon: 'clock', title: 'Time blocks', side: isT ? null : md(day), add: addEv, addLabel: 'Add an event or a time block', id: 'wcSched' });
  p.appendChild(botsBlock(day, T));
  if (it.allDay.length) p.appendChild(h('div', { class: 'wc-alld', style: 'margin-top:8px' }, it.allDay.slice(0, 6).map((x) => { const b = h('button', { type: 'button', onclick: () => openItem(x), title: x.title }, x.title); b.style.setProperty('--cat', x.kind === 'event' ? catColor(x) : 'var(--c-deadlines)'); return b; })));
  const foot = () => h('div', { class: 'wc-btns', style: 'margin-top:12px' }, day >= T.day ? wcBtn('Plan my day', () => openPlan(day), 'soft', 'layers') : null,
    wcBtn('Block view', () => A.go('daily/focus'), 'ghost', 'calendar', { 'aria-label': 'Block view of ' + md(day) }));
  if (!rows.length) {
    p.appendChild(wcEmpty(`Nothing scheduled for ${isT ? 'today' : md(day)}.`, 'Add event', addEv));
    p.appendChild(foot());
    return p;
  }
  /* the day in order: the items, the free time between them (an hour or more), and the now-line */
  const ol = h('ol', { class: 'wc-tl', 'aria-label': 'The day in order' });
  let nowDone = !isT, prevEnd = null;
  const nowRow = () => h('li', { class: 'now', 'aria-label': 'Now ' + C.fmtTime(C.toHm(T.min)) }, h('span', { text: C.fmtTime(C.toHm(T.min)) }), h('i'));
  for (const x of rows) {
    const s = C.toMin(x.start);
    if (prevEnd != null && s - prevEnd >= 60) {
      if (!nowDone && prevEnd > T.min) { ol.appendChild(nowRow()); nowDone = true; }
      ol.appendChild(h('li', { class: 'hr' }, h('span', { text: C.fmtTime(C.toHm(prevEnd)) }), h('i', { text: `Free · ${C.fmtDurS(s - prevEnd)}` })));
    }
    if (!nowDone && s > T.min) { ol.appendChild(nowRow()); nowDone = true; }
    const r = apptRow(x, day, T);
    if (isT && s <= T.min && endOf(x) > T.min) { r.classList.add('cur'); r.querySelector('.tx').appendChild(wcChip('Now', 'blue')); }
    ol.appendChild(h('li', {}, r));
    prevEnd = Math.max(prevEnd == null ? 0 : prevEnd, endOf(x));
  }
  if (!nowDone) ol.appendChild(nowRow());
  p.appendChild(ol);
  if (rows.some((x) => x.kind === 'econ')) p.appendChild(h('p', { class: 'wc-src', text: 'News rows: the bots\' high-impact calendar (nq/news_week.json), in your phone\'s time. The bots stand aside around them.' }));
  p.appendChild(foot());
  return p;
}
function checklist(day, T, D) {
  const all = [...D.open, ...D.done], dn = D.done.length, isT = day === T.day;
  const p = wcPanel({ icon: 'checkbox', title: 'Tasks', q: isT ? '(today)' : `(${md(day)})`, go: () => A.go('tasks'), goLabel: 'Open Later (every list)', id: 'wcChecklist' });
  const row = (t) => {
    const late = C.isOverdue(t, T.day), chips = [];
    if (t.time) chips.push(wcChip(C.fmtTime(t.time), 'line'));
    if (t.prio) chips.push(wcChip('P' + t.prio, t.prio === 1 ? 'blue' : 'line'));
    return h('li', { class: 'wc-row' + (t.done ? ' done' : '') }, wcCheck(t.done, (t.done ? 'Mark not done: ' : 'Done: ') + t.text, () => toggleDone(t.id)),
      h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text }), late ? h('span', { class: 'wc-meta late', text: 'Overdue · since ' + C.dayWordLc(t.due, T.day) }) : null),
      chips.length ? h('span', { class: 'r', style: 'display:flex;gap:4px' }, chips) : null);
  };
  if (!all.length) p.appendChild(wcEmpty(`No tasks for ${isT ? 'today' : md(day)}.`, 'Add task', () => addTaskFor(day)));
  else {
    const MAX = 6, open = D.open, first = showAllTasks ? open : open.slice(0, MAX);
    if (first.length) p.appendChild(h('ul', { class: 'wc-list' }, first.map(row)));
    if (open.length > MAX && !showAllTasks) p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => { showAllTasks = true; A.render(); } }, `Show ${open.length - MAX} more`, icon('chev-d')));
    if (D.done.length) p.appendChild(h('details', { class: 'wc-subfold' }, h('summary', {}, `Done today (${D.done.length})`, icon('chev-d')), h('ul', { class: 'wc-list' }, D.done.map(row))));
    p.append(...wcProg(dn, all.length, 'done', dn === all.length ? 'green' : ''));
    p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => addTaskFor(day) }, icon('plus'), 'Add task'));
  }
  /* the backlog folds into Later: one tap to each list */
  const L = C.lists(A.tasks, T.day), up = L.tomorrow.length + L.upcoming.length + L.anytime.length;
  const lk = (k, l, n) => h('button', { type: 'button', onclick: () => { A.st.prefs.list = k; save(); A.go('tasks'); }, 'aria-label': `Later: ${l}, ${n}` }, l, h('b', { text: String(n) }));
  const bits = [['upcoming', 'Upcoming', up], ['inbox', 'Inbox', L.inbox.length], ['waiting', 'Waiting', L.waiting.length], ['someday', 'Someday', L.someday.length]].filter((x) => x[2]);
  if (bits.length) p.appendChild(h('div', { class: 'wc-later', role: 'group', 'aria-label': 'Later' }, h('span', { text: 'Later' }), bits.map(([k, l, n]) => lk(k, l, n))));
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
  const p = wcPanel({ icon: 'calendar', title: 'Blocks', id: 'wcBlocks' });   // ref 04: the title alone; "Add block" sits under the blocks
  p.appendChild(h('p', { class: 'wc-meta', style: 'margin:-4px 0 12px', text: `${blocks.length} block${blocks.length === 1 ? '' : 's'} on this day` }));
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
      h('b', { text: x.title }), spanC(x), cur ? wcChip('Now', 'solid') : null);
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
  const p = wcPanel({ icon: 'checkcircle', title: 'Priority tasks', q: day === T.day ? '(today)' : '', go: () => A.go('tasks'), goLabel: 'Open Tasks', id: 'wcPTasks' });
  if (!L.length) { p.appendChild(wcEmpty('No tasks for this day.', 'Add task', () => addTaskFor(day))); return p; }
  p.appendChild(h('ul', { class: 'wc-list' }, L.map((t) => h('li', { class: 'wc-row' + (t.done ? ' done' : '') }, wcCheck(t.done, (t.done ? 'Mark not done: ' : 'Done: ') + t.text, () => toggleDone(t.id)),
    h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text }))))));
  p.append(...wcProg(dn, L.length, 'completed'));
  return p;
}
function habitCheckins(day, T) {
  const H = C.habitsDue(A.st, day), future = day > T.day;
  const p = wcPanel({ icon: 'layers', title: 'Habits today', go: () => A.go('more/habits'), goLabel: 'Open Habits', id: 'wcHabitsDay' });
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
  const p = wcPanel({ icon: 'chart', title: 'Focus metrics', q: isT ? '(today)' : '', id: 'wcMetrics',
    side: h('button', { type: 'button', class: 'go', 'aria-label': 'How these are counted', title: 'How these are counted', onclick: () => toast('Deep work = your Focus and Research blocks plus planned task blocks. Focus time = their share of the blocked day. Day Focus = how much of that deep work is behind you.') }, ico('info')) });
  if (!blocks.length) { p.appendChild(h('p', { class: 'wc-meta', text: 'No blocks yet, so nothing to measure. Put Focus or Research blocks in your day.' })); return p; }
  const fp = total ? Math.round((dm / total) * 100) : 0, dp = dm ? Math.round((doneM / dm) * 100) : 0;
  p.appendChild(h('div', { class: 'wc-metrics' }, h('div', {}, h('b', { text: C.fmtDurS(dm) }), h('span', { text: 'Deep work' })), h('div', {}, h('b', { text: String(blocks.length) }), h('span', { text: 'Blocks' })), h('div', {}, h('b', { text: fp + '%' }), h('span', { text: 'Focus time' }))));
  p.appendChild(h('div', { class: 'wc-prog' }, h('span', { text: 'Deep work done so far' }), h('b', { text: dp + '%' })));
  p.appendChild(wcBar(dp, 'Deep work done so far'));
  if (logged) p.appendChild(h('p', { class: 'wc-src', text: `Focus timer: ${C.fmtDur(logged)} logged on this day.` }));
  return p;
}
function upcomingBlock(day, T, blocks) {
  const isT = day === T.day, nx = isT ? blocks.find((x) => C.toMin(x.start) > T.min) : day > T.day ? blocks[0] : null;
  const p = wcPanel({ icon: 'calendar', title: 'Next block', id: 'wcUpBlock' });
  if (!nx) { p.appendChild(h('p', { class: 'wc-meta', text: day < T.day ? 'This day is over.' : blocks.length ? 'No more blocks today.' : 'No blocks planned yet.' })); return p; }
  p.appendChild(h('button', { type: 'button', class: 'wc-up', onclick: () => openItem(nx) }, h('i', { class: 'cb', 'aria-hidden': 'true' }), icon(CAT_ICON[nx.cal] || 'calendar'), h('span', {}, h('b', { text: nx.title }), Object.assign(spanC(nx), { style: 'display:block;color:var(--wc-text)' }))));
  return p;
}
