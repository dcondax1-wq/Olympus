/* TODAY (route #daily, the Planner's landing page since night 12-17; was Daily Command, owner directive 2026-12-14, reference 03) and the
 * block view of a day (#daily/focus, "Day blocks"; was Focus Day, reference 04). Today reads top to bottom the way a busy day does:
 *   The horizon (wcdawn.js: what is on now / next over the 24 hours, his blocks lit; drag along it to plan an hour) · the next free block, one tap
 *   to fill it · Top 3 (his one focus on top, then the three; suggestions need Accept, never the same task twice) · Your day (the ribbon, wcribbon.js: tap free time to
 *   add, drag to move, swipe to finish; one line "Free until" while the day is empty; the bots' windows folded under it) · Tasks (today's checklist; one tap puts a loose task on the day; the backlog folds into "Later"), the
 *   last section (owner 2026-12-14: nothing after it).
 * Only his entries + read-only rows that say their source (the PC report, the bots' news calendar, the bots' usual hours). No sample data. */
import * as C from './plancore.js?v=7';
import { A, h, now, save, commit, snap, sheet, toast, icon, ico, openTask, toggleDone,
  wcPanel, wcCheck, wcNum, wcBar, wcProg, wcChip, wcBtn, wcEmpty, slot, textSheet, lsGet, lsSet, CAT_ICON, catColor, whereOf } from './planui.js?v=9';
import { itemsFor, openItem, openEvent, openPlan, openReplan } from './plancal.js?v=11';
import { dateBar, newHabit } from './wcweek.js?v=10';
import { heroCard } from './wchero.js?v=6';
import { ribbon, placeNext } from './wcribbon.js?v=5';
import { dawn, slotCard, offered } from './wcdawn.js?v=9';

const md = (d) => `${C.WD[C.dow(d)]}, ${C.MON[Number(d.slice(5, 7)) - 1]} ${Number(d.slice(8))}`;
const dismissed = new Set();   // suggestions he waved away (this visit only)
const endOf = (x) => { const s = C.toMin(x.start), e = x.end ? C.toMin(x.end) : s + 30; return e > s ? e : s + 30; };
const span = (x) => `${C.fmtTime(x.start)} – ${C.fmtTime(x.ends || C.toHm(Math.min(1439, endOf(x))))} (${C.fmtDurS(endOf(x) - C.toMin(x.start))})`;
/** the compact span of a block: "7:00–8:00 AM (1h)"; across noon "11:30 AM–12 PM (30m)". The range never breaks; the duration may go under it */
const spanC = (x) => {
  const a = C.fmtTime(x.start), b = C.fmtTime(x.ends || C.toHm(Math.min(1439, endOf(x)))), d = C.fmtDurS((x.ends ? C.toMin(x.ends) + 1440 : endOf(x)) - C.toMin(x.start));
  const r = a.slice(-2) === b.slice(-2) ? `${a.slice(0, -3)}–${b}` : `${a.replace(':00 ', ' ')}–${b.replace(':00 ', ' ')}`;
  return h('span', { class: 'wc-meta' }, h('span', { class: 'nw', text: r }), ` (${d})`);
};
const range = (a, b) => `${C.fmtTime(a)} – ${C.fmtTime(b)}`;
const botName = () => { try { return (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior'; } catch (e) { return 'Zlarior'; } };
let botsOpen = null, ideasOpen = false, aboveOpen = false, showAllFor = '', railFor = '';   // the day whose full task list he opened (this visit only)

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

/* ------------------------------------------------------------------ the bots' trading windows (read-only; never a hidden bot; pure part: plancore botWindows) */
export const parseWindow = (text) => (typeof C.parseWindow === 'function' ? C.parseWindow(text) : null);
/* an older cached plancore.js (before its ?v bump reaches the phone) has no botWindows: the block then says nothing rather than breaking Today */
/* the PC report's window lines count only while the report is fresh (3 h): an old one would name the wrong day */
const freshCards = () => { const pc = A.M && A.M.pc, t = pc && (pc.heardT || pc.t); return t && Date.now() / 1000 - t < 3 * 3600 ? A.M.cards : null; };
export const botWindows = (day, T) => (typeof C.botWindows === 'function' ? C.botWindows(freshCards(), day, T.day, T.min, botName()) : { weekend: false, rows: [] });
/** why the bots are not trading on this day, from what the site knows (pc_off.json: the days he switched the PC off; the PC report: his entry
 *  pause); '' = nothing known. A bot's usual hours are never shown as an open window on such a day. */
function botsRest(day, T) {
  if (Array.isArray(A.pcOff) && A.pcOff.includes(C.etDayOf(day))) return 'PC off (your choice)';
  const l = String((A.M && A.M.pc && A.M.pc.label) || ''); return day === T.day && /^Paused until /.test(l) ? l : A.pause && day >= A.pause.from && day < A.pause.until ? 'Paused until ' + new Date(A.pause.until + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '') : '';      // a silent PC cannot say it: his own pause (trading_state.json) does
}
function botsBlock(day, T) {
  const B = botWindows(day, T), isT = day === T.day, rest = botsRest(day, T);
  if (!B.weekend && !B.rows.length) return h('span', { hidden: true });
  const chipOf = (r) => (r.note || r.state === 'off' ? null : rest && !r.market ? wcChip('Resting', 'line') : r.state === 'now' ? wcChip(r.market ? 'Open now' : 'Window open', 'blue') : r.state === 'later' ? wcChip(isT ? 'Later today' : 'Scheduled', 'line')
    : wcChip(r.market ? 'Closed' : isT ? 'Done for today' : 'Done', 'line'));
  const tm = (hm, off) => C.fmtTime(hm) + (off < 0 ? ' (day before)' : off > 0 ? ' next day' : '');
  const on = B.rows.filter((r) => !r.market && r.state === 'now').length;
  const word = B.weekend ? 'Market closed' : rest || (on ? 'Window open' : 'No window open now');
  const li = B.weekend ? h('li', {}, h('i', { class: 'cb off', 'aria-hidden': 'true' }), h('span', {}, h('b', { text: 'Market closed' }), h('span', { class: 'wc-meta', text: 'The bots do not trade on the weekend. Futures reopen Sunday 6:00 PM New York time.' })))
    : B.rows.map((r) => h('li', {},
      h('i', { class: 'cb' + (r.state === 'done' || r.state === 'off' || (rest && !r.market) ? ' off' : ''), 'aria-hidden': 'true' }),
      h('span', {}, h('b', { text: r.name }), h('span', { class: 'wc-meta', text: r.note ? `${r.note} (${r.src})` : `${r.a ? tm(r.a, r.aOff) + ' – ' + tm(r.z, r.zOff) : 'Until ' + tm(r.z, r.zOff)} (${r.src})` })),
      chipOf(r)));
  const d = h('details', { class: 'wc-subfold wc-botsw', open: botsOpen || null }, h('summary', {}, icon('chart'), h('span', { class: 'bt' }, isT ? 'Bots today' : 'Bots', h('span', { class: 'wc-meta', text: word })), icon('chev-d')), h('ul', { class: 'wc-bots', 'aria-label': 'The bots on this day' }, li));
  d.addEventListener('toggle', () => { botsOpen = d.open; });
  return d;
}

/* ------------------------------------------------------------------ the page */
/** what can still be suggested: a task with its hour booked on this day (and that hour not over) is settled. */
const unbooked = (day, T) => A.tasks.filter((t) => {
  const b = t.block && t.block.day === day ? C.toMin(t.block.end || t.block.start) : null;
  return b == null || (day === T.day && b <= T.min);
});
const BIG = () => !!window.matchMedia && matchMedia('(min-width: 700px)').matches;   // planner-wide.css
export function renderDaily(root) {
  const T = now(); if (!C.validDay(A.day || '')) A.day = T.day;
  const day = A.day, focus = A.sub === 'focus';
  const nb = (d) => `${C.WD[C.dow(d)]} ${Number(d.slice(8))}`;
  const bar = dateBar(md(day), () => { A.day = C.addDays(day, -1); A.render(); }, () => { A.day = C.addDays(day, 1); A.render(); }, day === T.day ? null : ['Back to today', () => { A.day = T.day; A.render(); }],
    ['Previous day', 'Next day'], [nb(C.addDays(day, -1)), nb(C.addDays(day, 1))]);
  if (focus) root.appendChild(bar);
  if (focus) { focusDay(root, day, T); return; }
  const it = itemsFor(day, { today: true }), D = dayTasks(day, T), top = C.dayTop3(A.st, A.tasks, day);
  const fsug = day >= T.day ? C.suggestFocus(A.st, unbooked(day, T), day, C.dayFocusOf(A.st, day)) : null;
  /* big screens: three columns (planner-wide.css). Left the next thing and Top 3, middle the day, right Tasks, the bots and the parts of the evening */
  const big = BIG(), page = root, col = (k) => page.appendChild(h('div', { class: 'dw-col ' + k }));
  const L = big ? col('l') : page, M = big ? col('m') : page, R = big ? col('r') : page;
  dawn(day, T, it.timed, nextCard(day, T), bar);   // the horizon over the page (planner.html #wcDawn): his blocks on the hours, the sun at now
  if (day >= T.day) L.appendChild(slotCard(day, T));   // the one next thing: the next free block, or the hour he picked on the horizon
  const isT = day === T.day, put = (n, to) => { if (isT) to.appendChild(slot(n)); };   // the parts of plx/ speak about today, so they show on today only
  put('today-top', L);
  L.appendChild(top3Panel(day, T, top, fsug));
  put('today-mid', L);
  const sch = schedule(day, T, it); M.appendChild(sch);   // the day ribbon
  if (big) { R.appendChild(checklist(day, T, D)); const bots = sch.lastElementChild; if (bots && bots.matches('.wc-botsw')) { if (botsOpen === null && T.min < 1020) bots.open = true; R.appendChild(h('section', { class: 'wc-panel dw-bots' }, bots)); } put('today-end', R); return; }
  put('today-end', R);   // before Tasks, never after them
  R.appendChild(checklist(day, T, D));   // the last section of Today (owner 2026-12-14: nothing invented after it)
}

/** the words over the horizon: what is on now (until when) or next (how soon); on another day, the first thing of that day */
function nextCard(day, T) {
  const isT = day === T.day, all = itemsFor(day, { today: true }).timed, rows = all.filter((y) => !y.bg && y.kind !== 'block' && y.kind !== 'market' && !y.done);
  const cur = isT ? rows.find((y) => C.toMin(y.start) <= T.min && endOf(y) > T.min) : null;
  let nx = isT ? rows.find((y) => C.toMin(y.start) > T.min) : rows.find((y) => !y.cont) || rows[0], nd = day;
  if (isT && !nx) { const tm = C.addDays(T.day, 1), r2 = itemsFor(tm, { today: true }).timed.filter((y) => !y.bg && y.kind !== 'block' && y.kind !== 'market' && !y.done && !y.cont); if (r2.length) { nx = r2[0]; nd = tm; } }
  const x = cur || nx;
  return heroCard(day, T, x, cur, nd, nx, x ? () => openItem(x) : null);
}
function focusPanel(day, T, sug) {
  /* the first line of Top 3 (home wave 12-25): the one outcome over the three */
  const f = C.dayFocusOf(A.st, day), p = h('div', { id: 'wcFocus', class: 'dw-focus', role: 'group', 'aria-label': 'Focus' });
  /* 25 minutes on it, one tap: the focus part's page, else the older timer */
  const play = (id, text) => (day === T.day ? h('button', { type: 'button', class: 'dw-play', 'aria-label': 'Start 25 min: ' + text, title: 'Start 25 min', onclick: () => { if (id && A.part && A.part('focus/' + id)) return; if (!id && A.part && A.part('focus')) return; A.go('more/focus', id ? { task: id } : {}); } }, icon('play')) : null);
  const same = f ? A.tasks.find((t) => !t.done && t.text === f) : null;
  if (f) p.append(play(same ? same.id : '', f) || '', h('button', { type: 'button', class: 'dw-f', onclick: () => editFocus(day), 'aria-label': `Focus: ${f}. Edit` }, h('span', { class: 'k', text: 'Focus' }), h('b', { class: 'wc-focus', text: f })));
  if (f) p.classList.add('set');
  if (sug && !f && !dismissed.has(day + '|f|' + sug.task)) {
    p.appendChild(h('div', { class: 'wc-sug', role: 'group', 'aria-label': 'Suggested focus' }, play(sug.task, sug.text), h('span', { class: 'k', text: 'Suggested focus' }), h('b', { text: sug.text }), h('span', { class: 'why', text: 'Why: ' + sug.why.split(' · ').slice(0, 2).join(', ') }),
      h('div', { class: 'wc-btns' }, h('button', { type: 'button', class: 'x', onclick: () => { dismissed.add(day + '|f|' + sug.task); A.render(); }, 'aria-label': 'Not now: ' + sug.text, title: 'Not now' }, icon('x')),
        wcBtn('Accept', () => { const u = snap(); C.setDayFocus(A.st, day, sug.text); commit('Focus set', u); }))));
  } else if (!f) { p.classList.add('none'); p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => editFocus(day) }, icon('plus'), day === T.day ? 'One focus for today' : 'One focus for this day')); }
  return p;
}
/** the free places of the top 3, ready to type in: Enter keeps the line and goes to the next one, leaving it keeps it too */
let nextSlot = '';
const HINT3 = ['What matters most', 'Then this', 'And this'];
function slots3(day, from) {
  const R0 = C.dayRef(A.st, day), free = [0, 1, 2].filter((k) => !(R0.top3[k] && R0.top3[k].text)).slice(0, 3 - from);
  return free.map((k, i) => {
    const inp = h('input', { type: 'text', class: 'dw-slot', maxlength: '140', autocomplete: 'off', enterkeyhint: 'done', placeholder: HINT3[from + i], 'aria-label': `Must-do ${from + i + 1}` }); let kept = false;
    const keep = (on) => { const t = inp.value.trim(); if (!t || kept) return; kept = true; const u = snap(), R = C.dayRef(A.st, day); R.top3[k] = { text: t, done: false, task: '' }; R.at = Date.now(); nextSlot = on ? day : ''; commit('Added to your top 3', u); };
    inp.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); keep(true); } else if (e.key === 'Escape') { inp.value = ''; inp.blur(); } }); inp.addEventListener('change', () => keep(false));
    if (!i && nextSlot === day) { nextSlot = ''; setTimeout(() => inp.isConnected && inp.focus({ preventScroll: true }), 0); }
    return h('li', { class: 'dw-sl' }, wcNum(from + i + 1, !from && !i), inp);
  });
}
function top3Panel(day, T, top, fsug) {
  const p = wcPanel({ icon: 'bolt', title: 'Top 3', go: () => editTop3(day), goLabel: 'Edit the top 3', id: 'wcTop3' });
  p.appendChild(focusPanel(day, T, fsug));
  const ul = h('ul', { class: 'wc-list' });
  top.forEach((x, i) => ul.appendChild(h('li', { class: 'wc-row' + (x.done ? ' done' : '') },
    wcNum(i + 1, i === 0, () => {
      if (x.task) { toggleDone(x.task); return; }
      const u = snap(), R = C.dayRef(A.st, day); R.top3[x.slot].done = !R.top3[x.slot].done; commit(R.top3[x.slot].done ? 'Done' : 'Reopened', u);
    }, (x.done ? 'Not done: ' : 'Done: ') + x.text, x.done),
    h('button', { type: 'button', class: 'main', onclick: () => (x.task ? openTask(x.task) : editTop3(day)) }, h('span', { class: 't', text: x.text }), x.task ? h('span', { class: 'wc-meta', text: x.slot < 0 ? 'Pinned task' : 'Task' }) : null))));
  let sugs = []; const ideas = [];
  /* a must-do he typed on an earlier day and did not tick: offered once more, first, never silently gone */
  const left = day === T.day && typeof C.leftMustDos === 'function' ? C.leftMustDos(A.st, A.tasks, day).slice(0, 3 - top.length) : [];
  const old = left.map((s) => h('li', { class: 'wc-row sug sug2' }, h('span', { class: 'main' }, h('span', { class: 't', text: s.text }), h('span', { class: 'wc-meta', text: 'Must-do from ' + C.dayWordLc(s.day, T.day) })),
    h('div', { class: 'wc-btns' },
      h('button', { type: 'button', class: 'x', onclick: () => { const u = snap(); C.dayRef(A.st, s.day).top3[s.slot].off = true; commit('Put away', u); }, 'aria-label': 'Put away: ' + s.text, title: 'Put away' }, icon('x')),
      wcBtn('Add', () => { const u = snap(), R = C.dayRef(A.st, day), k = R.top3.findIndex((y) => !y.text); if (k < 0) { toast('Your top 3 is full'); return; } R.top3[k] = { text: s.text, done: false, task: '' }; R.at = Date.now(); commit('Added to your top 3', u); }, 'sm soft', null, { 'aria-label': 'Add to today: ' + s.text }))));
  if (top.length + left.length < 3 && day >= T.day) {
    /* never the same task twice on the page: the focus suggestion (while it waits for Accept) is left out here */
    const have = new Set(top.map((x) => x.task).filter(Boolean)), showF = fsug && !C.dayFocusOf(A.st, day) && !dismissed.has(day + '|f|' + fsug.task) ? fsug.task : '';
    sugs = C.top3(unbooked(day, T), day).suggested.filter((s) => !have.has(s.t.id) && s.t.id !== showF && !dismissed.has(day + '|t|' + s.t.id)).slice(0, 3 - top.length - left.length);
    for (const s of sugs) ideas.push(h('li', { class: 'wc-row sug sug2' }, h('span', { class: 'main' }, h('span', { class: 't', text: s.t.text }), h('span', { class: 'wc-meta', text: 'Suggested: ' + s.why.replace(/ · /g, ', ') })),
      h('div', { class: 'wc-btns' },
        h('button', { type: 'button', class: 'x', onclick: () => { dismissed.add(day + '|t|' + s.t.id); A.render(); }, 'aria-label': 'Not now: ' + s.t.text, title: 'Not now' }, icon('x')),
        wcBtn('Add', () => {
          const u = snap(), R = C.dayRef(A.st, day), k = R.top3.findIndex((y) => !y.text);
          if (k < 0) { toast('Your top 3 is full'); return; }
          R.top3[k] = { text: s.t.text, done: false, task: s.t.id }; R.at = Date.now(); commit('Added to your top 3', u);
        }, 'sm soft', null, { 'aria-label': 'Accept: ' + s.t.text }))));
  }
  if (!top.length && !sugs.length && !old.length && day >= T.day) { const fp = p.querySelector('.dw-focus'); ul.append(...slots3(day, 0)); p.appendChild(ul); if (fp && fp.classList.contains('none')) p.appendChild(fp); return p; }
  if (!top.length && !sugs.length && !old.length) { p.appendChild(wcEmpty('Nothing was set for this day.', 'Set top 3', () => editTop3(day))); return p; }
  /* one clear thing first: while the focus itself waits for a yes, the other ideas stay behind one line */
  const wait = ideas.length > 1 && !top.length && p.querySelector('.wc-sug');
  ul.append(...old); if (!wait) ul.append(...ideas);
  if (ul.firstChild) p.appendChild(ul);
  if (wait) { const d = h('details', { class: 'wc-subfold', open: ideasOpen || null }, h('summary', {}, `${ideas.length} more ideas for today`, icon('chev-d')), h('ul', { class: 'wc-list' }, ideas)); d.addEventListener('toggle', () => { ideasOpen = d.open; }); p.appendChild(d); }
  if (top.length && top.length < 3 && !sugs.length && !old.length) { ul.append(...slots3(day, top.length)); if (!ul.isConnected && !ul.parentNode) p.appendChild(ul); const fp = p.querySelector('.dw-focus.none'); if (fp) p.appendChild(fp); }
  return p;
}
/** the swipe hint: on the first three days he sees it, then he knows */
function tipDue(today) {
  const k = 'ren.planner.tip', L = (lsGet(k) || '').split(',').filter(Boolean); if (L.includes(today)) return true;
  if (L.length >= 3) return false;
  lsSet(k, [...L, today].join(',')); return true;
}
function schedule(day, T, it) {
  const isT = day === T.day, rows = it.timed.filter((x) => x.kind !== 'market');
  const addEv = () => openEvent(null, { day: day < T.day ? T.day : day, start: isT ? C.toHm(Math.min(1380, Math.ceil((T.min + 1) / 60) * 60)) : '09:00' });
  const p = wcPanel({ icon: 'clock', title: isT ? 'Your day' : 'The day', add: addEv, addLabel: 'Add an event or a time block', id: 'wcSched' });
  if (it.allDay.length) p.appendChild(h('div', { class: 'wc-alld', style: 'margin-top:8px' }, it.allDay.slice(0, 6).map((x) => { const b = h('button', { type: 'button', onclick: () => openItem(x), title: x.title }, x.title); b.style.setProperty('--cat', x.kind === 'event' ? catColor(x) : 'var(--c-deadlines)'); return b; })));
  const missed = isT ? C.missedBlocks(A.tasks, T.day, T.min).length : 0;
  const foot = () => h('div', { class: 'wc-btns', style: 'margin-top:12px' }, day >= T.day ? wcBtn('Plan my day', () => (A.part && A.part('auto/' + day)) || openPlan(day), 'soft', 'layers') : null,
    missed ? wcBtn(`Re-plan missed (${missed})`, () => (A.part && A.part('auto/' + T.day)) || openReplan(), 'soft', 'refresh') : null,
    wcBtn('Block view', () => A.go('daily/focus'), 'ghost', 'calendar', { 'aria-label': 'Block view of ' + md(day) }));
  /* an empty day is one line, not thirteen blank hours: a tap opens the ribbon to add into */
  if (!rows.length && railFor !== day && !(BIG() && (day > T.day || (isT && T.min < 1080)))) {   // a big screen has room for the hours, while there are hours left
    const W = C.dayWindow(A.st.prefs || {}), z = isT && T.min >= W.sleep ? 1440 : W.sleep;
    p.appendChild(day < T.day ? h('p', { class: 'wc-meta', text: 'Nothing was planned.' }) : h('button', { type: 'button', class: 'dw-open', onclick: () => { railFor = day; A.render(); } },
      h('b', { text: isT ? `Free until ${z === 1440 ? 'midnight' : C.fmtTime(C.toHm(z)).replace(':00', '')}` : 'Free all day' }), h('span', { text: 'Show the hours' }), icon('chev-d')));
    if (day >= T.day) p.appendChild(foot()); p.appendChild(botsBlock(day, T)); return p;
  }
  const rb = ribbon(day, T, rows); p.appendChild(rb);
  if (rb.querySelector('.rb-it.tk:not(.done)') && tipDue(T.day)) p.querySelector('.wc-ph .add').before(h('span', { class: 'side rb-tip', text: 'Swipe right: done, left: tomorrow' }));
  if (rows.some((x) => x.kind === 'econ')) p.appendChild(h('p', { class: 'wc-src', text: 'News times are in your phone\'s time.' }));
  p.appendChild(foot());
  p.appendChild(botsBlock(day, T));
  return p;
}
function checklist(day, T, D) {
  const all = [...D.open, ...D.done], dn = D.done.length, isT = day === T.day;
  const p = wcPanel({ icon: 'checkbox', title: 'Tasks', q: isT ? '(today)' : `(${md(day)})`, side: all.length ? `${dn} of ${all.length} done` : null, add: all.length ? () => addTaskFor(day) : null, addLabel: 'Add task', go: () => A.go('tasks'), goLabel: 'Open Later (every list)', id: 'wcChecklist' });
  const row = (t) => {
    const late = C.isOverdue(t, T.day), chips = [];
    if (t.time) chips.push(wcChip(C.fmtTime(t.time), 'line'));
    if (t.prio) chips.push(wcChip('P' + t.prio, t.prio === 1 ? 'blue' : 'line'));
    /* not on the ribbon yet: one tap puts it in the next free gap */
    const loose = !t.done && day >= T.day && !(t.due === day && t.time) && !(t.block && t.block.day === day);
    if (t.block && t.block.day === day && !t.done) chips.unshift(wcChip(C.fmtTime(t.block.start), 'line'));
    return h('li', { class: 'wc-row' + (t.done ? ' done' : ''), 'data-id': t.id }, wcCheck(t.done, (t.done ? 'Mark not done: ' : 'Done: ') + t.text, () => toggleDone(t.id)),
      h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text }), late ? h('span', { class: 'wc-meta late', text: 'Overdue since ' + C.dayWordLc(t.due, T.day) }) : null),
      chips.length ? h('span', { class: 'r', style: 'display:flex;gap:4px' }, chips) : null,
      loose ? h('button', { type: 'button', class: 'wc-put', 'aria-label': 'Put on the day: ' + t.text, title: 'Put on the day', onclick: () => placeNext(t.id, day) }, icon('calplus')) : null);
  };
  if (!all.length) p.appendChild(wcEmpty(`No tasks for ${isT ? 'today' : md(day)}.`, 'Add task', () => addTaskFor(day)));
  else {
    /* a long list says each task once: the ones that already stand on the day above (with their own tick box) wait behind one line */
    const onDay = (t) => !C.isOverdue(t, T.day) && ((t.due === day && t.time) || (t.block && t.block.day === day)), card = day >= T.day ? offered(day, T) : '', said = (t) => onDay(t) || t.id === card, above = D.open.length > 4 ? D.open.filter(said) : [];
    const MAX = 6, open = above.length ? D.open.filter((t) => !said(t)) : D.open, all6 = showAllFor === day, first = all6 ? open : open.slice(0, MAX);
    if (first.length) p.appendChild(h('ul', { class: 'wc-list' }, first.map(row)));
    if (open.length > MAX && !all6) p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => { showAllFor = day; A.render(); } }, `Show ${open.length - MAX} more`));
    if (above.length) { const d = h('details', { class: 'wc-subfold', open: aboveOpen || null }, h('summary', {}, `${above.length} on your day above`, icon('chev-d')), h('ul', { class: 'wc-list' }, above.map(row))); d.addEventListener('toggle', () => { aboveOpen = d.open; }); p.appendChild(d); }
    if (D.done.length) p.appendChild(h('details', { class: 'wc-subfold' }, h('summary', {}, `${isT ? 'Done today' : 'Done'} (${D.done.length})`, icon('chev-d')), h('ul', { class: 'wc-list' }, D.done.map(row))));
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
    p.appendChild(wcEmpty('No time blocks for this day. Add events, or let the planner place your tasks around your commitments.', 'Add block', () => openEvent(null, { day: day < T.day ? T.day : day, start: '09:00' }), day >= T.day ? wcBtn('Plan my day', () => (A.part && A.part('auto/' + day)) || openPlan(day), 'ghost', 'layers') : null));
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
