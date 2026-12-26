/* THE PLANNER: Later (#tasks; wc-depts 2026-12-14, the backlog since night 12-17) + the small kit the department pages share (wcgoals.js,
 * wcmore.js import it). Later = the ONE task store (ren.planner.tasks, planui.js) seen as Upcoming / Inbox / Waiting / Someday / Done, with
 * search, a department and a priority filter, quick add (natural language + voice) and a clear checkbox. Today's tasks and the overdue ones
 * live on Today; Later says how many are overdue and links there, so none is lost.
 * The kit: line icons, the head row (back, title, + New), panels, rows, checkboxes, bars, tabs, empty states, and the exec store of this
 * phone ('ren.planner.exec', wccore.js normExec; every storage access in try/catch).
 * Text only: every value goes in with textContent (planui h()), never as HTML. */
import * as C from './plancore.js?v=7';
import * as W from './wccore.js?v=2';
import { A, h, clear, now, sheet, closeAll, commit, snap, toast, quickAdd, openTask, toggleDone, deptName, projName, goalName, ico, wcPanel, wcCheck, wcBar, wcChip, slot } from './planui.js?v=9';

/* ------------------------------------------------------------------ icons (24 px grid, 1.8 stroke, currentColor) */
const SVG = 'http://www.w3.org/2000/svg';
const P = {
  back: 'M14.5 6l-6 6 6 6', right: 'M9.5 6l6 6-6 6', down: 'M6 9.5l6 6 6-6', plus: 'M12 5v14M5 12h14', check: 'M5 12.5l4.2 4.2L19 7', x: 'M6 6l12 12M18 6L6 18',
  search: 'M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5L20 20',
  target: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16.5a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM12 12.6a.6.6 0 1 0 0-1.2.6.6 0 0 0 0 1.2zM12 12l6.5-6.5M16 4.5l2.5 1 1 2.5',
  layers: 'M12 3.5l8.5 4.5L12 12.5 3.5 8zM3.5 12L12 16.5 20.5 12M3.5 16L12 20.5 20.5 16',
  clip: 'M9 4.5H7.5A2 2 0 0 0 5.5 6.5v12a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2v-12a2 2 0 0 0-2-2H15M9 3.5h6v2.5H9zM9 13l2 2 4-4.5',
  cal: 'M5.5 5.5h13a1.5 1.5 0 0 1 1.5 1.5v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19V7a1.5 1.5 0 0 1 1.5-1.5zM4 10h16M8.5 3.5v4M15.5 3.5v4',
  calcheck: 'M5.5 5.5h13a1.5 1.5 0 0 1 1.5 1.5v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19V7a1.5 1.5 0 0 1 1.5-1.5zM4 10h16M8.5 3.5v4M15.5 3.5v4M9 15l2 2 4-4',
  flag: 'M5.5 21V4.5M5.5 4.5h11l-2.2 4 2.2 4h-11',
  nodes: 'M12 7.5a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4zM6 20.9a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4zM18 20.9a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4zM11 7.3l-4 9.4M13 7.3l4 9.4',
  cross: 'M12 18.5a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM12 2.5v4M12 17.5v4M2.5 12h4M17.5 12h4M12 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2z',
  warn: 'M12 4L21 19.5H3zM12 10v4.5M12 17.2v.1',
  bolt: 'M13 2.5L5 13.5h6l-1 8 8-11h-6z',
  folder: 'M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z',
  timer: 'M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM12 9v4l2.5 1.5M9.5 2.5h5',
  leaf: 'M5 19c0-8 5-13 14-14-1 9-6 14-14 14zM5 19l6-6',
  coin: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM14.8 9.3c-.5-.9-1.5-1.4-2.8-1.4-1.6 0-2.7.8-2.7 2s1 1.7 2.7 2.1 2.9.9 2.9 2.2-1.2 2.1-2.9 2.1c-1.4 0-2.5-.6-3-1.6M12 6.4v1.5M12 16.2v1.5',
  note: 'M6.5 3.5h8l4 4v12a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1zM14.5 3.5v4h4M8.5 12h7M8.5 15.5h7M8.5 8.5h3',
  scale: 'M12 4v16M7 20h10M4.5 7.5h15M7 7.5l-3 6.5a3 3 0 0 0 6 0zM17 7.5l-3 6.5a3 3 0 0 0 6 0zM12 4l1.5 1.5',
  pen: 'M4.5 19.5l1-4L15.5 5.5a2.1 2.1 0 0 1 3 3L8.5 18.5zM13.5 7.5l3 3',
  bulb: 'M9 17.5h6M10 20.5h4M12 3.5a5.5 5.5 0 0 0-3.3 9.9c.8.6 1.3 1.5 1.3 2.4v.2h4v-.2c0-.9.5-1.8 1.3-2.4A5.5 5.5 0 0 0 12 3.5z',
  chart: 'M5 20V12M10 20V6M15 20v-9M20 20V4M3.5 20.5h17',
  trend: 'M3.5 17l6-6 4 4 7-7.5M15.5 7.5h5v5',
  book: 'M4.5 5.5c2.5-1 5-1 7.5.5v13c-2.5-1.5-5-1.5-7.5-.5zM19.5 5.5c-2.5-1-5-1-7.5.5v13c2.5-1.5 5-1.5 7.5-.5z',
  gear: 'M12 15.2a3.2 3.2 0 1 0 0-6.4 3.2 3.2 0 0 0 0 6.4zM19.4 13.5l1.6 1.2-1.8 3.1-1.9-.6a7 7 0 0 1-1.6.9L15.4 20h-3.6l-.3-1.9a7 7 0 0 1-1.6-.9l-1.9.6-1.8-3.1 1.6-1.2a7 7 0 0 1 0-1.9L6.2 10.3 8 7.2l1.9.6a7 7 0 0 1 1.6-.9L11.8 5h3.6l.3 1.9a7 7 0 0 1 1.6.9l1.9-.6 1.8 3.1-1.6 1.2a7 7 0 0 1 0 2z',
  archive: 'M3.5 5h17v4h-17zM5 9v10.5h14V9M10 13h4', refresh: 'M19.5 12a7.5 7.5 0 0 1-13.3 4.8M4.5 12a7.5 7.5 0 0 1 13.3-4.8M18 3.5v4h-4M6 20.5v-4h4',
  list: 'M9 6.5h11M9 12h11M9 17.5h11M4.5 6.5h.01M4.5 12h.01M4.5 17.5h.01', inbox: 'M3.5 13.5l2.5-8h12l2.5 8v5h-17zM3.5 13.5H9l1 2h4l1-2h5.5',
  clock: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7.5V12l3 2', hour: 'M7 3.5h10M7 20.5h10M8 3.5c0 4 8 5 8 8.5s-8 4.5-8 8.5M16 3.5c0 4-8 5-8 8.5s8 4.5 8 8.5',
  done: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM8 12.5l2.8 2.8L16.5 9.5', moon: 'M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z',
  db: 'M12 8.8c4.1 0 7.5-1.25 7.5-2.8S16.1 3.2 12 3.2 4.5 4.45 4.5 6s3.4 2.8 7.5 2.8zM4.5 6v12c0 1.55 3.4 2.8 7.5 2.8s7.5-1.25 7.5-2.8V6M4.5 12c0 1.55 3.4 2.8 7.5 2.8s7.5-1.25 7.5-2.8',
};
/** a monochrome icon: planui's set first (one look across the Planner), this file's own paths for the few it lacks */
export function wico(name, cls) {
  const a = ico(name, cls); if (a.firstChild && a.firstChild.getAttribute('d')) return a;
  const s = document.createElementNS(SVG, 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor');
  s.setAttribute('stroke-width', '1.8'); s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round'); s.setAttribute('aria-hidden', 'true');
  s.setAttribute('class', 'wc-ico' + (cls ? ' ' + cls : ''));
  const p = document.createElementNS(SVG, 'path'); p.setAttribute('d', P[name] || ''); s.appendChild(p); return s;
}

/* ------------------------------------------------------------------ the kit */
/** go to a route of the shell: '#tasks', '#more/habits' (A.go keeps the hash and the nav in step) */
export const go = (hash) => A.go(String(hash).replace(/^#/, ''));
/** a 44 px tap even before wcdepts.css loads (the head row is the first thing on Goals) */
export const TAP = 'min-width:44px;min-height:44px';
/** the head row: o = { back ('#route' | fn), backLabel, action: [label, fn, aria-label], sub (a quiet line instead of a title) }.
 *  With a back chevron the title sits in the middle (a sub-page); without one (a top-level page) the title or the sub sits on the left. */
export function head(title, o) {
  const x = o || {};
  const back = x.back ? h('button', { type: 'button', class: 'wd-back', style: TAP, 'aria-label': x.backLabel || 'Back', onclick: () => (typeof x.back === 'function' ? x.back() : go(x.back)) }, wico('chev-l')) : null;
  const act = x.action ? h('button', { type: 'button', class: 'wd-new', style: TAP, onclick: x.action[1], 'aria-label': x.action[2] || null }, h('span', {}, wico('plus'), x.action[0])) : h('span', { class: 'wd-back-sp', 'aria-hidden': 'true' });
  const mid = title ? h('h2', { class: 'wd-title', text: title }) : h('p', { class: 'wd-hsum', text: x.sub || '' });
  return h('div', { class: 'wd-head' + (back ? '' : ' nb') }, back, mid, act);
}
/** a panel (planui wcPanel): o = { title, icon, sub ('(This Week)'), note (side text), right (node), more (fn: the chevron), cls, id } + body nodes */
export function panel(o, ...kids) {
  const x = o || {};
  const side = x.right || (x.note != null && x.note !== '' ? String(x.note) : null);
  if (x.right && x.right.classList) x.right.classList.add('side');   // wc.css orders .side last (after the title)
  const p = wcPanel({ title: x.title, q: x.sub, side, go: x.more || null, goLabel: x.moreLabel, cls: 'wd-panel' + (x.cls ? ' ' + x.cls : ''), id: x.id });
  if (x.icon) { const ph = p.querySelector('.wc-ph'); if (ph) ph.insertBefore(wico(x.icon), ph.firstChild); }   // planui's set + this file's extra paths
  for (const k of kids.flat(3)) if (k) p.appendChild(k);
  return p;
}
/** a clear square checkbox (planui wcCheck: a 21 px box in a 44 px tap, aria-pressed) */
export const check = (on, label, onclick, opts) => wcCheck(on, label, onclick, opts);
export const wbar = (pct, label, tone) => wcBar(pct, label, tone);
export const chip = (text, tone) => wcChip(text, tone);
export const meta = (text, cls) => h('span', { class: 'wc-meta' + (cls ? ' ' + cls : ''), text });
export const wbtn = (label, onclick, cls, extra) => h('button', { type: 'button', class: 'wc-btn' + (cls ? ' ' + cls : ''), onclick, ...(extra || {}) }, label);
/** a finished-looking empty state: an icon, one line, a second quieter line, its button ([label, fn, icon name: '+' by default, null for none]) */
export function empty(icon, text, add, sub) {
  const bi = add ? (add[2] === undefined ? 'plus' : add[2]) : null;
  return h('div', { class: 'wc-empty wd-empty' }, icon ? wico(icon, 'lg') : null, h('p', { class: 'wd-e1', text }), sub ? h('p', { text: sub }) : null,
    add ? h('button', { type: 'button', class: 'wc-btn soft', onclick: add[1] }, bi ? wico(bi) : null, add[0]) : null);
}
/** tabs like planui wcTabs (wc.css: pills, the selected one filled with the accent), with an optional small count; the strip scrolls
 *  sideways on a phone, so the selected tab is brought into view once it is on the page */
export function tabs(opts, value, onpick, label) {
  const box = h('div', { class: 'wc-tabs wd-tabs', role: 'group', 'aria-label': label || null }, opts.map(([v, l, n]) =>
    h('button', { type: 'button', 'aria-pressed': String(v === value), 'data-v': v, onclick: () => onpick(v) }, h('span', { class: 'wd-tl' }, l, n ? h('span', { class: 'wd-n', text: String(n) }) : null))));
  const show = () => {
    try {
      const b = box.querySelector('[aria-pressed="true"]'); if (!b || !box.isConnected) return;
      const br = box.getBoundingClientRect(), r = b.getBoundingClientRect();
      if (r.right > br.right) box.scrollLeft += r.right - br.right + 16; else if (r.left < br.left) box.scrollLeft -= br.left - r.left + 16;
    } catch (e) { /* no layout */ }
  };
  try { requestAnimationFrame(show); } catch (e) { /* no window */ }
  return box;
}
export const money0 = (v) => (v == null ? '—' : (v < 0 ? '−' : '') + '$' + Math.round(Math.abs(v)).toLocaleString('en-US'));
export const money2 = (v) => (v == null ? '—' : (v < 0 ? '−' : '') + '$' + Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: Math.round(v) === v ? 0 : 2, maximumFractionDigits: 2 }));
/** the page wrapper inside the shell's #view (never adds classes to #view itself: the shell reuses it for every route) */
export const page = (root, cls) => root.appendChild(h('div', { class: 'wd-page wc-stack' + (cls ? ' ' + cls : '') }));

/* ------------------------------------------------------------------ the exec store of this phone (decisions log, opportunities, development, weekly habits, main goal) */
let EX = null, hooked = false;
function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
function lsSet(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } }
export function exec() {
  if (!hooked) { hooked = true; try { addEventListener('storage', (e) => { if (e.key === W.EXEC_KEY) { EX = null; A.render(); } }); } catch (e) { /* no window */ } }
  if (!EX) {
    const raw = lsGet(W.EXEC_KEY); let x = null;
    if (raw) { try { x = JSON.parse(raw); } catch (e) { lsSet(W.EXEC_KEY + '.bad', raw); } }
    EX = W.normExec(x);
  }
  return EX;
}
export function saveExec() { const e = exec(); e.updated = Date.now(); const ok = lsSet(W.EXEC_KEY, JSON.stringify(e)); if (!ok) toast('Could not save on this phone (storage full or private mode)'); return ok; }
export function setExec(x) { EX = W.normExec(x); return saveExec(); }
export function execCommit(msg, undo) { saveExec(); A.render(); if (msg) toast(msg, undo); }
export function execSnap() { const s = JSON.stringify(exec()); return () => { EX = W.normExec(JSON.parse(s)); execCommit('Undone'); }; }
export const dropExecCache = () => { EX = null; };

/* ------------------------------------------------------------------ Later (#tasks): the backlog. Today's tasks and the overdue ones live on Today. */
const VIEWS = [['upcoming', 'Upcoming'], ['inbox', 'Inbox'], ['waiting', 'Waiting'], ['someday', 'Someday'], ['done', 'Done']];
/** older saved choices (the Today tab moved to the Today page, night 12-17): each lands on a tab that exists */
const ALIAS = { today: 'upcoming', tomorrow: 'upcoming', overdue: 'upcoming', anytime: 'upcoming' };
const EMPTY = {
  upcoming: ['Nothing scheduled ahead', 'Give a task a day and it lines up here by date: "dentist fri 2pm" or "report dec 22". Today\'s tasks are on Today.'],
  inbox: ['Inbox is clear', 'Anything added without a date lands here first. Open it to give it a day, or move it to Someday.'],
  waiting: ['Nothing waiting on others', 'Open a task, set its List to Waiting, and note who it waits on.'],
  someday: ['No someday ideas', 'Park an idea for later: type "someday learn piano".'],
  done: ['Nothing finished yet', 'Tasks you tick off show here, newest first.'],
};
const VICON = { upcoming: 'cal', inbox: 'inbox', waiting: 'hour', someday: 'moon', done: 'done' };
/** the list an UNDATED task joins when it is added on each tab (on Upcoming and Done: the Inbox; a task with a day goes to that day) */
const ADD_TO = { upcoming: 'inbox', inbox: 'inbox', waiting: 'waiting', someday: 'someday', done: 'inbox' };
const HINT = { upcoming: 'Add a task with a day, e.g. dentist fri 2pm', inbox: 'Add to the inbox, e.g. call Joe', waiting: 'Add something you wait on, e.g. reply from Sam',
  someday: 'Add an idea for someday', done: 'Add a task, e.g. call Joe tmrw 3pm !1' };
let q = '', fDept = '', fPrio = '', findOpen = false;
const short = (d) => W.wmd(d);
/** one task row: the checkbox, the task (its notes on a line under it), its day on the right (o.noDay: the list is already grouped by day) */
export function taskRowW(t, today, o) {
  const x = o || {}, late = C.isOverdue(t, today), bits = [];
  if (t.prio) bits.push(chip('P' + t.prio, 'p' + t.prio));
  if (t.status === 'waiting' && !t.done) bits.push(meta('Waiting' + (t.waitFor ? ' on ' + t.waitFor : '')));
  if (t.dept) bits.push(meta(deptName(t.dept)));
  if (t.project && !x.noProject) { const n = projName(t.project); if (n) bits.push(meta(n, 'wd-link')); }
  if (t.goal && !x.noGoal) { const n = goalName(t.goal); if (n) bits.push(meta(n, 'wd-link')); }
  if (t.recur) bits.push(meta('↻ ' + C.recurWords(t.recur)));
  if (t.checklist.length) bits.push(meta(`${t.checklist.filter((c) => c.done).length} of ${t.checklist.length} steps`));
  let when = '';
  if (t.done && t.doneAt) when = 'Done ' + short(W.dayOfMs(t.doneAt));
  else if (t.due) {
    const tm = t.time ? C.fmtTime(t.time) : '';
    when = late ? 'Overdue · ' + short(t.due) : x.noDay ? tm : t.due === today ? tm || 'Today' : short(t.due);
  }
  return h('li', { class: 'wc-row wd-task' + (t.done ? ' done' : ''), 'data-id': t.id },
    check(t.done, (t.done ? 'Mark not done: ' : 'Done: ') + t.text, () => toggleDone(t.id)),
    h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text }), bits.length ? h('span', { class: 'wd-tm' }, bits) : null),
    when ? h('span', { class: 'r' + (late ? ' late' : t.done ? ' m' : ''), text: when }) : null);
}
export function taskUl(list, today, o) { return h('ul', { class: 'wc-list' }, list.map((t) => taskRowW(t, today, o))); }
const filt = (list) => list.filter((t) => (!fDept || t.dept === fDept) && (!fPrio || String(t.prio) === fPrio));
const focusQa = () => { const i = document.getElementById('wdQa'); if (i) { try { i.focus(); } catch (e) { /* ok */ } } };

export function renderTasks(root) {
  root = page(root, 'wd-tasks');   // the shell's header says "Later · Upcoming, inbox, waiting and someday"
  const T = now(), Pf = A.st.prefs, L = C.lists(A.tasks, T.day);
  let v = ALIAS[Pf.list] || Pf.list; if (!VIEWS.some((x) => x[0] === v)) v = 'upcoming';
  const count = { upcoming: L.tomorrow.length + L.upcoming.length + L.anytime.length, inbox: L.inbox.length, waiting: L.waiting.length, someday: L.someday.length, done: '' };
  /* the overdue ones are on Today: say how many and link there, so none is lost */
  const od = L.overdue.length;
  if (od) root.appendChild(h('button', { type: 'button', class: 'wd-notice late', 'data-act': 'overdue', onclick: () => go('daily') },
    wico('warn'), h('span', { text: `${od} overdue task${od === 1 ? ' is' : 's are'} on Today` }), wico('chev-r')));
  /* search */
  const sq = h('input', { type: 'search', class: 'wd-search-in', placeholder: 'Search all tasks', 'aria-label': 'Search tasks', value: q, enterkeyhint: 'search', autocomplete: 'off' });
  root.appendChild(tabs(VIEWS.map(([k, l]) => [k, l, count[k]]), q.trim() ? '' : v, (k) => { Pf.list = k; q = ''; commit(''); }, 'Lists'));
  /* quick add: a task with a day goes to that day; an undated one to the list you are on (Upcoming: the Inbox) */
  root.appendChild(h('div', { class: 'wd-qa' }, quickAdd({ status: ADD_TO[v], id: 'wdQa', placeholder: HINT[v] })));
  root.appendChild(slot('later-top'));
  /* filters: department and priority */
  const sel = (opts, val, on, label) => { const s = h('select', { class: 'wd-sel', 'aria-label': label, onchange: (e) => on(e.target.value) }); for (const [k, l] of opts) { const o = h('option', { value: k }, l); if (k === val) o.selected = true; s.appendChild(o); } return s; };
  const filters = h('div', { class: 'wd-filters' },
    sel([['', 'All departments'], ...C.DEPTS], fDept, (x) => { fDept = x; draw(); }, 'Department'),
    sel([['', 'Any priority'], ['1', 'P1 only'], ['2', 'P2 only'], ['3', 'P3 only']], fPrio, (x) => { fPrio = x; draw(); }, 'Priority'));
  /* the search and the two filters fold under one line, so the tasks come first; it stays open while one of them is in use */
  const find = h('details', { class: 'wc-subfold wd-find', open: findOpen || q || fDept || fPrio || null }, h('summary', {}, wico('search'), 'Search and filter', wico('chev-d')), h('label', { class: 'wd-search' }, wico('search'), sq), filters);
  find.addEventListener('toggle', () => { findOpen = find.open; });
  const box = h('div', { class: 'wd-box wc-stack' }); root.append(box, find);
  sq.addEventListener('input', () => { q = sq.value; draw(); root.querySelectorAll('.wd-tabs button').forEach((b) => b.setAttribute('aria-pressed', String(!q.trim() && b.dataset.v === v))); });
  function draw() {
    clear(box); const T2 = now(), L2 = C.lists(A.tasks, T2.day), name = VIEWS.find((x) => x[0] === v)[1];
    if (q.trim()) {
      const R = filt(C.query(A.tasks, q, T2.day));
      box.appendChild(panel({ title: 'Search', note: `${R.length} found`, icon: 'search' }, R.length ? taskUl(R, T2.day) : empty(null, 'No task matches', null, 'Try fewer words, or #tag, !1, due:week.')));
      return;
    }
    const filtered = fDept || fPrio;
    const blank = () => box.appendChild(panel({ title: name, icon: VICON[v] }, filtered
      ? empty(null, 'No task matches the filters', ['Show all', () => { fDept = ''; fPrio = ''; A.render(); }, null], 'The department or priority filter above hides the rest.')
      : empty(null, EMPTY[v][0], v === 'done' ? ['Open Today', () => go('daily'), null] : ['Add a task', focusQa], EMPTY[v][1])));
    if (v === 'upcoming') {
      const up = filt([...L2.tomorrow, ...L2.upcoming]), any = filt(L2.anytime);
      if (!up.length && !any.length) { blank(); return; }
      if (up.length) {
        const p = panel({ title: 'Upcoming', note: String(up.length), icon: 'cal' }); let last = null, ul = null;
        for (const t of up) {
          if (t.due !== last) { last = t.due; p.appendChild(h('p', { class: 'wd-grp', text: t.due === C.addDays(T2.day, 1) ? 'Tomorrow · ' + short(t.due) : C.dayLong(t.due) })); ul = h('ul', { class: 'wc-list' }); p.appendChild(ul); }
          ul.appendChild(taskRowW(t, T2.day, { noDay: true }));
        }
        box.appendChild(p);
      }
      if (any.length) box.appendChild(panel({ title: 'No date', note: String(any.length), icon: 'list' }, taskUl(any, T2.day), h('p', { class: 'wc-src', text: 'Open tasks without a day or a list. Give them a day to plan them.' })));
      return;
    }
    const list = filt(v === 'done' ? L2.done.slice(0, 150) : L2[v] || []);
    if (!list.length) { blank(); return; }
    box.appendChild(panel({ title: name, note: String(list.length), icon: VICON[v] }, taskUl(list, T2.day)));
    if (v === 'done' && L2.done.length > 150) box.appendChild(meta(`Showing the last 150 of ${L2.done.length} finished tasks.`, 'wd-foot'));
  }
  draw();
}

/* the + New on any page: one sheet to add a task (or jump to the right place for the rest) */
export function newSheet(extra) {
  sheet('Add', (b) => {
    b.appendChild(quickAdd({ status: 'inbox', id: 'wdQaSheet', onadd: () => closeAll() }));
    if (extra) b.appendChild(h('div', { class: 'row' }, extra.map(([l, fn]) => wbtn(l, () => { closeAll(); fn(); }))));
    setTimeout(() => { const i = document.getElementById('wdQaSheet'); if (i) i.focus(); }, 60);
  });
}
export { snap };
