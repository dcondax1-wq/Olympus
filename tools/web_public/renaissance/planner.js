/* THE PLANNER shell (Weekly Command look, owner directive 2026-12-14; reorganised night 12-17 for "more organized ... easily read").
 * Five destinations under one header, the order a busy day reads: Today (the landing page: next up, the must-dos, the time blocks with the
 * bots' trading windows, today's tasks; wcday.js, + the block view #daily/focus) · Week (the 7-day strip, events, priorities, goals, what is
 * due; wcweek.js) · Goals (wcgoals.js) · Later (the backlog: upcoming, inbox, waiting, someday; wctasks.js) · More (wcmore.js: Calendar,
 * Projects, Focus, Habits, Financial Goals, Notes, Decisions, Reviews, Opportunities, Analytics, Personal Development, Settings).
 * Hash routes #daily #daily/focus #weekly #tasks #goals #more #more/<dept>; the old ones (#today #cal #projects #focus #habits #review
 * #settings) still land in the right place; no hash = Today. The departments load on demand; a missing or broken one shows a clean
 * placeholder and the rest keeps working. One bottom bar only: the global Olympus tab bar (restyled on this page); the Add button above it.
 * Reads: his entries on this phone (plancore.js keys), the live model from ren-live.js ('ren:data'), nq/news_week.json (the economic
 * calendar), his Money savings goals (fincore.js). Writes: only this phone's storage (planui.js). No sample data anywhere. */
import * as C from './plancore.js?v=7';
import * as F from './fincore.js?v=1';
import * as UI from './planui.js?v=9';
import { A, h, $, clear, now, load, save, backup, commit, snap, btn, iconBtn, field, select, seg, sheet, closeSheet, closeAll, toast, icon, ico, quickAdd, savedEl, savedNote, localEpoch, openTask, publishToday, undoLast, undoTop,
  wcPanel, wcBtn, wcEmpty, textSheet, lsGet } from './planui.js?v=9';
import { renderCal, openEvent, openItem } from './plancal.js?v=11';
import { renderProjects, openGoal, openProject } from './plangoal.js?v=9';
import { renderFocus, renderHabits, renderReview, tick, focusTask } from './planlife.js?v=9';
import { renderWeekly, addWeeklyGoal, editPriorities, addWin, addWaiting, addTaskSheet, editWin, editWaiting } from './wcweek.js?v=10';
import { renderDaily } from './wcday.js?v=17';
import { gestures, arm } from './wcgest.js?v=5';

/* ------------------------------------------------------------------ routes */
const MAIN = {
  daily: { title: 'Today', sub: '' }, weekly: { title: 'This week', sub: '' }, tasks: { title: 'Later', sub: 'Everything not for today' },
  goals: { title: 'Goals', sub: 'What it all adds up to' }, more: { title: 'More', sub: 'Everything else, one tap away' },
};
const FOCUSDAY = { title: 'Day blocks', sub: '' };
/** the header of Today / Week follows the selected day: 'Today' | 'Tomorrow' | 'Yesterday' | 'Friday'; 'This week' | 'Next week' | 'Week of Dec 21' */
function dayHead(day) {
  const T = now(), k = C.daysBetween(T.day, day);
  const title = k === 0 ? 'Today' : k === 1 ? 'Tomorrow' : k === -1 ? 'Yesterday' : C.WDL[C.dow(day)];
  return { title, sub: C.dayLong(day) };
}
function weekHead(day) {
  const T = now(), ws = C.weekStart(day), k = Math.round(C.daysBetween(C.weekStart(T.day), ws) / 7);
  return { title: k === 0 ? 'This week' : k === 1 ? 'Next week' : k === -1 ? 'Last week' : 'Week of ' + C.MON[Number(ws.slice(5, 7)) - 1] + ' ' + Number(ws.slice(8)), sub: C.weekLabel(ws) };
}
export const DEPT_IDS = ['calendar', 'projects', 'focus', 'habits', 'finance', 'notes', 'decisions', 'reviews', 'opportunities', 'analytics', 'growth', 'settings'];
const DEPT_DEF = {
  calendar: ['Calendar', 'calendar', 'Day, week, month and agenda'], projects: ['Projects', 'folder', 'Outcomes with milestones and next actions'], focus: ['Focus', 'timer', 'A timer on one task; finished work counts'],
  habits: ['Habits', 'layers', 'The few that matter, gentle runs'], finance: ['Financial Goals', 'coin', 'Savings, payouts and money targets'], notes: ['Notes', 'doc', 'Everything you wrote down'],
  decisions: ['Decisions', 'scale', 'What you decided and why'], reviews: ['Reviews', 'pen', 'Daily, weekly and morning / evening'], opportunities: ['Opportunities', 'bulb', 'Ideas and leads worth a look'],
  analytics: ['Analytics', 'chart', 'How the weeks are going'], growth: ['Personal Development', 'trend', 'Skills, reading, health'], settings: ['Settings', 'sliders', 'My day, fixed hours, backup'],
};
const OLD = { today: 'daily', cal: 'more/calendar', calendar: 'more/calendar', projects: 'more/projects', focus: 'more/focus', habits: 'more/habits', review: 'more/reviews', reviews: 'more/reviews',
  settings: 'more/settings', week: 'weekly', focusday: 'daily/focus', notes: 'more/notes', finance: 'more/finance', decisions: 'more/decisions' };
function parse(hash) {
  let k = String(hash || '').replace(/^#\/?/, '').toLowerCase().split('?')[0];
  if (OLD[k]) k = OLD[k];
  const [r, s] = k.split('/');
  if (r === 'daily') return { route: 'daily', sub: s === 'focus' ? 'focus' : '' };
  if (r === 'x') return /^[a-z0-9][a-z0-9_-]{0,40}$/.test(s || '') ? { route: 'x', sub: s } : { route: 'more', sub: '' };   // a part's own page (plx/)
  if (r === 'more') return { route: 'more', sub: DEPT_IDS.includes(s) ? s : '' };
  return { route: MAIN[r] ? r : 'daily', sub: '' };
}
const hashOf = (route, sub) => '#' + route + (sub ? '/' + sub : '');
/* the parts of plx/ that took over an older screen: while the part is on and works its page opens, otherwise the old screen does */
const TAKES = { focus: 'focus', habits: 'habits', reviews: 'review' };
const partOn = (id) => { try { return window.OlyPlx.parts().some((x) => x.id === id && x.on && x.page && !x.broke); } catch (e) { return false; } };
/** part('auto/2026-12-28') opens that part's page; false when it is off, broken or not here (the caller then opens its own) */
function part(path) { if (!partOn(String(path).split('/')[0])) return false; window.OlyPlx.go('x/' + path); return true; }
A.part = part;
/* a part's address may say more (#x/auto/week, #x/add?text=pay rent): it stays, so a reload and a shared link open the same thing */
const longer = (want) => want.startsWith('#x/') && (location.hash.startsWith(want + '/') || location.hash.startsWith(want + '?'));
let entering = false;
/** go('weekly' | 'daily' | 'daily/focus' | 'tasks' | 'goals' | 'more' | 'more/<dept>' | an old name, params) */
export function go(k, params) {
  const r = parse(k), tk = r.route === 'more' && TAKES[r.sub];
  if (tk && !(params && params.old) && part(tk + (params && params.task ? '/' + params.task : ''))) return;
  if (r.route === 'more' && r.sub === 'focus' && params && params.task) { try { focusTask(params.task); } catch (e) { /* the focus module changed */ } }
  if (params && params.day && C.validDay(params.day)) A.day = params.day;
  else if (r.route === 'daily' && A.route !== 'daily') A.day = now().day;   // the Today tab always opens on today (a link to a day passes { day })
  entering = r.route !== A.route || r.sub !== A.sub;
  if (r.route === 'x' && A.route !== 'x') X.from = hashOf(A.route, A.sub);   // the way back from a part's page
  A.route = r.route; A.sub = r.sub;
  const want = hashOf(r.route, r.sub);
  if (location.hash !== want && !longer(want)) { try { history.replaceState(null, '', want); } catch (e) { location.hash = want; } }
  render(); window.scrollTo({ top: 0, behavior: 'instant' });
  const fab = $('wcAdd'); if (fab) fab.classList.remove('away');
}
A.go = go;

/* ------------------------------------------------------------------ the department modules (helper B's), loaded on demand */
const MODS = {}, LOADED = {};
/* plain quoted URLs, so tools/bump_versions.py bumps them together with the static imports of the same files (wcmore.js / wcgoals.js import
   './wctasks.js?v=N'): ONE tag per module, else a phone keeps an old copy or loads a second one (night 12-17) */
const MOD_URL = { 'wctasks.js': './wctasks.js?v=7', 'wcgoals.js': './wcgoals.js?v=7', 'wcmore.js': './wcmore.js?v=9' };
function mod(name) {
  if (!MODS[name]) MODS[name] = import(MOD_URL[name]).then((m) => { LOADED[name] = m; return m; }).catch((e) => { LOADED[name] = null; console.warn('Planner: ' + name + ' did not load', e); return null; });
  return MODS[name];
}
function placeholder(root, what) {
  root.appendChild(h('section', { class: 'wc-panel wc-placeholder' }, h('div', { class: 'wc-ph' }, ico('info'), h('h3', { 'aria-level': '2', text: what })),
    wcEmpty(`${what} is not available on this phone right now (it did not load). Your entries are safe on this phone; reload to try again.`, 'Back to Today', () => go('daily'))));
}
/** draw from a lazily loaded module: drawn now when it is ready, else a short loading line and a re-render when it arrives */
function lazy(root, name, what, draw) {
  if (name in LOADED) {
    const m = LOADED[name];
    if (!m) { fallbackOr(root, what); return; }
    try { if (draw(m) === false) fallbackOr(root, what); } catch (e) { console.error(e); clear(root); fallbackOr(root, what); }
    return;
  }
  root.appendChild(h('p', { class: 'wc-meta', style: 'padding:12px 2px', text: 'Loading…' }));
  const want = A.route + '/' + A.sub;
  mod(name).then(() => { if (A.route + '/' + A.sub === want) render(); });
}
/* the older department views (plancal / plangoal / planlife) and the shell's own settings, used when wcmore.js has no view for an id */
const LEGACY = { calendar: renderCal, projects: renderProjects, focus: renderFocus, habits: renderHabits, reviews: renderReview, settings: renderSettings };
function fallbackOr(root, what) {
  if (A.route === 'more' && A.sub && LEGACY[A.sub]) { LEGACY[A.sub](root); return; }
  if (A.route === 'more' && !A.sub) { moreGrid(root); return; }
  placeholder(root, what);
}
function moreGrid(root) {
  root.appendChild(h('div', { class: 'wc-moregrid' }, DEPT_IDS.map((id) => { const [l, ic, s] = DEPT_DEF[id]; return h('a', { href: '#more/' + id }, ico(ic), h('b', { text: l }), h('small', { text: s })); })));
}
function deptTitle(id) {
  const m = LOADED['wcmore.js'], t = m && m.DEPT_TITLES && m.DEPT_TITLES[id], s = m && m.DEPT_SUBS && m.DEPT_SUBS[id];
  return { title: typeof t === 'string' && t ? t : (DEPT_DEF[id] || [id])[0], sub: typeof s === 'string' && s ? s : (DEPT_DEF[id] || ['', '', ''])[2] };
}

/* ------------------------------------------------------------------ the parts of plx/ (wave 12-26): small features that plug into the slots
 * What this page needs from plx/host.js (every one optional, checked before the call; nothing here breaks when the file is missing):
 *   start({ C, ui, A, go, toast, sheet, render })  once, before the first scan
 *   scan(root)       after every redraw: mount what belongs in root's [data-plx] nodes that is not mounted yet, update() the rest. The nodes are
 *                    the same objects for the whole visit (planui.js slot()), taken out and put back by a redraw, so mount only once
 *   page(id, el)     fill the empty el with the part's own page (#x/<id>) and return { title, line } (or a promise of it), or false when there is no such part.
 *                    Called once per visit of the page; a redraw keeps el
 *   leave(id, el)    he left that page (stop what should not run on) */
const X = { host: undefined, id: '', el: null, info: null, from: '#daily' };
function hostCall(fn, ...a) { try { const f = X.host && X.host[fn]; return typeof f === 'function' ? f(...a) : undefined; } catch (e) { console.warn('Planner parts: ' + fn, e); return undefined; } }
function loadHost() {
  import('./plx/host.js?v=2').then((m) => { X.host = m.default && typeof m.default === 'object' ? { ...m.default, ...m } : m; }).catch(() => { X.host = null; }).then(() => {
    import('./plx/add.js?v=1').then((m) => { ADD = m; }).catch(() => {});   // ahead of time: the tap itself opens it, so the iPhone keyboard comes up
    hostCall('start', { C, ui: UI, A, go, toast, sheet, render, cold: X.cold }); hostCall('scan', $('view')); if (A.route === 'x') { X.id = ''; render(); }
    /* opened straight on #more/focus, /habits or /reviews: the part's page takes over as soon as the list of parts is here */
    const at = A.route === 'more' ? A.sub : ''; let n = 0;
    const take = () => { if (!TAKES[at] || A.route !== 'more' || A.sub !== at || /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName)) return; if (!part(TAKES[at]) && ++n < 30) setTimeout(take, 100); }; take();
  });
}
function xPage(root) {
  if (X.id === A.sub && X.el) { if (X.el.parentNode !== root) { clear(root); root.appendChild(X.el); } return; }
  clear(root); if (X.host === undefined) { root.appendChild(h('p', { class: 'wc-meta', style: 'padding:12px 2px', text: 'Loading…' })); return; }
  X.id = A.sub; X.info = null; const el = X.el = h('div', { class: 'wc-x wc-stack' }), id = X.id; root.appendChild(el);
  const none = () => { if (X.el !== el) return; clear(el); el.appendChild(wcEmpty('This part is not on this phone yet. Everything you saved is safe.', 'Back to Today', () => go('daily'))); };
  Promise.resolve(hostCall('page', id, el)).then((r) => { if (X.el !== el) return; if (!r) { if (!el.firstChild) none(); return; } X.info = r; head(); }, none);
}
function xLeave() { if (X.el && (A.route !== 'x' || A.sub !== X.id)) { hostCall('leave', X.id, X.el); X.el = null; X.id = ''; X.info = null; } }

/* ------------------------------------------------------------------ header + nav + the view */
function head() {
  const td = A.route === 'daily' && A.sub !== 'focus', H = document.documentElement;   // Today wears the horizon (planner.html #wcDawn, wcdawn.js?v=7); the other four keep the plain header
  if ((H.dataset.pl === 'today') !== td) { H.dataset.pl = td ? 'today' : 'page'; $('main').classList.toggle('hs', td); if (window.OlyTheme && window.OlyTheme.paint) window.OlyTheme.paint(); }
  H.dataset.route = A.route;
  const day = C.validDay(A.day || '') ? A.day : now().day;
  const d = A.route === 'daily' ? (A.sub === 'focus' ? { title: FOCUSDAY.title, sub: dayHead(day).title === 'Today' ? 'Today · ' + C.dayLong(day) : C.dayLong(day) } : { title: dayHead(day).title, sub: C.dayShort(day) })
    : A.route === 'weekly' ? weekHead(day) : A.route === 'x' ? { title: (X.info && X.info.title) || A.sub[0].toUpperCase() + A.sub.slice(1).replace(/[-_]/g, ' '), sub: '' } : A.route === 'more' && A.sub ? deptTitle(A.sub) : MAIN[A.route];
  $('wcTitle').textContent = d.title; clear($('wcSub')); { const m = td && /^(\S+ )(\S+ )(\d+)$/.exec(d.sub || ''); if (m) $('wcSub').append(m[1], h('span', { class: 'mo', text: m[2] }), m[3]); else $('wcSub').textContent = d.sub || ''; }   // the month steps aside while Undo stands in the row
  const bk = $('wcBack'), toDay = A.route === 'daily' && A.sub === 'focus';
  const from = A.route === 'x' ? parse(X.from) : null, up = toDay ? ['#daily', 'Today'] : from && from.route !== 'x' ? [X.from, from.sub && from.route === 'more' ? deptTitle(from.sub).title : from.route === 'weekly' ? 'Week' : MAIN[from.route].title] : ['#more', 'More'];
  bk.hidden = !((A.route === 'more' && A.sub) || toDay || A.route === 'x');
  bk.setAttribute('href', up[0]); if (bk.lastChild) bk.lastChild.textContent = up[1];
  try { document.title = `${d.title} · Olympus`; } catch (e) { /* ok */ }
  document.querySelectorAll('#wcNav a').forEach((a) => { if (a.dataset.r === (A.route === 'x' ? 'more' : A.route)) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  navInd();
}
/** the nav's sliding indicator (day-1218-planner): one soft pill under the current destination that glides there (transform only, wc.css);
 *  placed without motion the first time and after a resize */
function navInd(still) {
  const nav = $('wcNav'); if (!nav) return;
  let ind = nav.querySelector('.wc-dnav-ind');
  if (!ind) { ind = h('span', { class: 'wc-dnav-ind', 'aria-hidden': 'true' }); nav.prepend(ind); nav.classList.add('has-ind'); }
  const a = nav.querySelector('a[aria-current="page"]');
  if (!a || !a.offsetWidth) { ind.classList.remove('on'); return; }
  const glide = ind.classList.contains('on') && !still;
  if (!glide) ind.classList.remove('glide');
  ind.style.width = a.offsetWidth + 'px'; ind.style.height = a.offsetHeight + 'px'; ind.style.transform = `translate(${a.offsetLeft}px, ${a.offsetTop}px)`;
  if (!glide) { ind.classList.add('on'); requestAnimationFrame(() => requestAnimationFrame(() => ind.classList.add('glide'))); }
}
/* the round JARVIS button (jarvis/anywhere.js looks for a spot free of controls): on these pages of words it also stays off the words. The first
   spot up the right edge with nothing of the page under it, else it is not there (JARVIS is in the tab bar too) */
let jarT = 0;
const jarSoon = (ms) => { clearTimeout(jarT); jarT = setTimeout(jar, ms || 380); };
function jar() {
  const host = $('jarvis-any'), b = host && host.shadowRoot && host.shadowRoot.querySelector('.b'), H = document.documentElement; if (!b || host.hasAttribute('data-open') || A.drag) return;
  const cs = getComputedStyle(b), base = innerHeight - parseFloat(cs.bottom) - 56, x0 = H.clientWidth - parseFloat(cs.right) - 60, x1 = x0 + 64, R = [], seen = (e) => (e.checkVisibility ? e.checkVisibility() : !!e.offsetParent);   // not what lies in a closed fold
  const take = (r) => { if (r.width && r.height && r.right > x0 && r.left < x1 && r.bottom > 0 && r.top < innerHeight) R.push([r.top, r.bottom]); };
  document.querySelectorAll('.tabbar, .wc-fab:not(.away), .wc-undo:not([hidden]):not(.away), .toast, #main :is(button, a, input, select, summary, svg)').forEach((e) => { if (seen(e)) take(e.getBoundingClientRect()); });
  const w = document.createTreeWalker($('main'), NodeFilter.SHOW_TEXT); while (w.nextNode()) { const n = w.currentNode; if (!n.data.trim() || !seen(n.parentElement)) continue; const g = document.createRange(); g.selectNodeContents(n); for (const r of g.getClientRects()) take(r); }
  let y = 0; while (y < 150 && R.some(([a, z]) => a < base - y + 66 && z > base - y - 10)) y += 8;
  const ok = y < 150; if (ok) H.style.setProperty('--wc-jy', -y + 'px'); H.classList.toggle('wc-jhide', !ok);
  if (!H.classList.contains('wc-jok')) setTimeout(() => H.classList.add('wc-jok'), 520);   // the first time it goes to its spot unseen: it never slides up over the tab bar
}
function render() {
  if (A.drag) { A.drag.late = true; return; }   // never redraw under his thumb: the drop draws
  head();
  const root = $('view'), y = window.scrollY, had = document.activeElement, inSlot = had && had.closest && had.closest('[data-plx]');
  xLeave(); if (A.route !== 'x') clear(root);
  root.classList.toggle('wc-dense', A.route === 'weekly' || A.route === 'daily');   // a hook for Today / Week (rows are 48 px everywhere since night 12-17)
  if (entering) { entering = false; root.classList.add('enter'); setTimeout(() => root.classList.remove('enter'), 600); }   // the sections rise in turn (wc.css, 30 ms apart)
  try {
    if (A.route === 'x') xPage(root);
    else if (A.route === 'weekly') renderWeekly(root);
    else if (A.route === 'daily') renderDaily(root);
    else if (A.route === 'tasks') lazy(root, 'wctasks.js', 'Tasks', (m) => (typeof m.renderTasks === 'function' ? m.renderTasks(root) : false));
    else if (A.route === 'goals') lazy(root, 'wcgoals.js', 'Goals', (m) => (typeof m.renderGoals === 'function' ? m.renderGoals(root) : false));
    else if (A.route === 'more') lazy(root, 'wcmore.js', A.sub ? deptTitle(A.sub).title : 'More', (m) => {
      if (!A.sub) return typeof m.renderMore === 'function' ? m.renderMore(root) : false;
      const f = m.DEPTS && m.DEPTS[A.sub]; return typeof f === 'function' ? f(root) : false;
    });
  } catch (e) {
    console.error(e); clear(root);
    root.appendChild(wcEmpty('This part could not be drawn: ' + (e && e.message ? e.message : 'error') + '. Your entries are safe on this phone.', 'Back to Today', () => go('daily')));
  }
  arm(root); if (X.host) hostCall('scan', root);
  if (inSlot && had.isConnected && document.activeElement !== had) { try { had.focus({ preventScroll: true }); } catch (e) { /* gone */ } }   // he was typing in a part: the redraw put it back
  head();   // a lazily loaded department may name itself
  const sv = $('wcSaved'); if (sv) savedNote(sv); else root.appendChild(savedEl());   // the page's one "Saved on this phone" note, under the view
  window.scrollTo({ top: y, behavior: 'instant' }); jarSoon();
}
A.render = render;

/* ------------------------------------------------------------------ search: one box over tasks, events, goals, projects, notes, wins, waiting */
function openSearch() {
  let q = '';
  sheet('Search', (b) => {
    const inp = h('input', { type: 'search', placeholder: 'Search tasks, events, goals, notes…', 'aria-label': 'Search the planner', enterkeyhint: 'search', value: q, autocomplete: 'off' });
    const out = h('div', { class: 'wc-sr', 'aria-live': 'polite' });
    const draw = () => {
      clear(out); const s = q.trim().toLowerCase(), T = now(); if (!s) { out.appendChild(h('p', { class: 'wc-meta', text: 'Type a word. Task filters work too: #tag !1 due:week is:waiting.' })); return; }
      const has = (...xs) => xs.some((x) => String(x || '').toLowerCase().includes(s));
      const group = (title, rows) => { if (!rows.length) return; out.appendChild(h('h4', { text: `${title} (${rows.length})` })); out.appendChild(h('ul', { class: 'wc-list' }, rows.slice(0, 8))); };
      const row = (t, meta, onclick) => h('li', { class: 'wc-row' }, h('button', { type: 'button', class: 'main', onclick: () => { closeAll(); onclick(); } }, h('span', { class: 't', text: t }), meta ? h('span', { class: 'wc-meta', text: meta }) : null));
      let tk = []; try { tk = C.query(A.tasks, q, T.day); } catch (e) { tk = []; }
      tk = tk.concat(A.tasks.filter((t) => !tk.includes(t) && has(t.note)));
      group('Tasks', tk.sort((a, b2) => Number(a.done) - Number(b2.done) || C.sortTasks(a, b2)).map((t) => row(t.text, [t.done ? 'done' : t.due ? C.dayWord(t.due, T.day) : (C.STATUSES.find((x) => x[0] === t.status) || [, ''])[1], t.prio ? 'P' + t.prio : ''].filter(Boolean).join(' · '), () => openTask(t.id))));
      group('Events', A.st.events.filter((e) => has(e.title, e.loc, e.note)).map((e) => row(e.title, `${C.dayShort(e.day)}${e.start ? ' · ' + C.fmtTime(e.start) : ''}${e.repeat !== 'none' ? ' · repeats' : ''}`, () => openEvent(e.id))));
      group('Goals', A.st.goals.filter((g) => !g.archived && has(g.title, g.why, g.next, g.target)).map((g) => row(g.title, [(C.LEVELS.find((l) => l[0] === g.level) || [, ''])[1], g.deadline ? 'by ' + C.dayShort(g.deadline) : '', g.done ? 'done' : ''].filter(Boolean).join(' · '), () => openGoal(g.id))));
      group('Projects', A.st.projects.filter((p) => has(p.name, p.notes)).map((p) => row(p.name, p.status + (p.deadline ? ' · due ' + C.dayShort(p.deadline) : ''), () => openProject(p.id))));
      group('Notes', A.st.notes.filter((n) => has(n.title, n.text)).map((n) => row(n.title || n.text.split('\n')[0].slice(0, 80), n.day ? C.dayShort(n.day) : '', () => go('more/notes'))));
      group('Wins', A.st.wins.filter((w) => has(w.text)).map((w) => row(w.text, C.dayShort(w.day), () => editWin(w.id))));
      group('Waiting on', A.st.waiting.filter((w) => has(w.text, w.who)).map((w) => row(w.text, [w.who, w.done ? 'received' : 'open'].filter(Boolean).join(' · '), () => editWaiting(w.id))));
      if (!out.querySelector('h4')) out.appendChild(h('p', { class: 'wc-meta', text: 'Nothing matches. Try fewer words.' }));
    };
    inp.addEventListener('input', () => { q = inp.value; draw(); });
    b.append(inp, out); draw();
    setTimeout(() => { try { inp.focus(); } catch (e) { /* ok */ } }, 80);
  });
}

/* ------------------------------------------------------------------ quick create: task, event, weekly goal, priority, win, waiting-on */
let ADD = null;
function openCreate() {
  if (ADD && partOn('add')) {   // one box that reads plain sentences (plx/add.js); the six kinds below stay the way in without it
    const d = A.day || now().day, ws = C.weekStart(d);
    try { ADD.openAdd({ C, ui: UI }, d, { full: { event: (p) => openEvent(null, { day: p.due || d, start: p.time }), priority: () => editPriorities(ws), goal: () => addWeeklyGoal(ws), win: () => addWin(), waiting: () => addWaiting() } }); return; } catch (e) { console.warn('Planner: Add', e); closeAll(); }
  }
  const T = now(), day = A.day || T.day;
  const items = [
    ['checkbox', 'Task', 'Type it the way you talk: "call Joe fri 3pm"', () => addTaskSheet()],
    ['calendar', 'Event', 'An appointment or a time block', () => openEvent(null, { day: day < T.day ? T.day : day })],
    ['bolt', 'Priority', "This week's top three", () => editPriorities(C.weekStart(day))],
    ['target', 'Weekly goal', 'Tied to a bigger goal', () => addWeeklyGoal(C.weekStart(day))],
    ['trophy', 'Win', 'A milestone that moved', () => addWin()],
    ['hourglass', 'Waiting on', 'Someone else has the ball', () => addWaiting()],
  ];
  sheet('Add', (b) => b.appendChild(h('div', { class: 'wc-qc' }, items.map(([ic, l, s, fn]) => h('button', { type: 'button', onclick: () => { closeAll(); fn(); } }, ico(ic), h('span', {}, h('b', { text: l }), h('small', { text: s })))))));
}

/* ------------------------------------------------------------------ Settings (My day & backup): the shell's own, used until More has its own */
function renderSettings(root) {
  const T = now(), P = A.st.prefs;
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
  const fx = h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Fixed commitments' }), h('span', { class: 'note', text: String(P.fixed.length) })));
  if (P.fixed.length) fx.appendChild(h('ul', { class: 'mini' }, P.fixed.map((f) => h('li', {}, h('span', {}, f.label, h('small', { text: `${f.days.length === 7 ? 'Every day' : f.days.join() === '1,2,3,4,5' ? 'Weekdays' : f.days.map((d) => C.WD[d]).join(', ')} · ${C.fmtTime(f.start)}–${C.fmtTime(f.end)}` })),
    iconBtn('x', 'Remove ' + f.label, () => { const u = snap(); P.fixed = P.fixed.filter((x) => x !== f); commit('Removed', u); })))));
  else fx.appendChild(h('p', { class: 'empty', text: 'Nothing entered. Add your job hours, the school run, training: anything the planner must never touch.' }));
  const lab = h('input', { type: 'text', maxlength: '60', placeholder: 'Work', 'aria-label': 'Commitment name' }), fs = h('input', { type: 'time', value: '09:00', 'aria-label': 'Starts' }), fe = h('input', { type: 'time', value: '17:00', 'aria-label': 'Ends' });
  const days = new Set([1, 2, 3, 4, 5]), dg = h('div', { class: 'days', role: 'group', 'aria-label': 'Days' });
  const paintDays = () => { clear(dg); [1, 2, 3, 4, 5, 6, 0].forEach((d) => dg.appendChild(h('button', { type: 'button', 'aria-pressed': String(days.has(d)), 'aria-label': C.WDL[d], onclick: () => { if (days.has(d)) days.delete(d); else days.add(d); paintDays(); } }, C.WD[d].slice(0, 2)))); };
  paintDays();
  fx.appendChild(h('details', { class: 'sub', open: !P.fixed.length }, h('summary', {}, 'Add a commitment'), h('div', { class: 'form' }, lab, dg, h('div', { class: 'f2' }, field('From', fs), field('To', fe)),
    btn('Add', () => { const f = C.normFixed({ label: lab.value || 'Work', days: [...days], start: fs.value, end: fe.value, kind: /sleep/i.test(lab.value) ? 'sleep' : /work|job|shift/i.test(lab.value) ? 'work' : /gym|train/i.test(lab.value) ? 'gym' : 'other' }); if (!f) { toast('Pick days and two different times'); return; } P.fixed.push(f); set({}, 'Commitment added'); }, 'pri'),
    h('p', { class: 'hint', text: 'A time that ends before it starts (22:00 to 06:00) runs past midnight.' }))));
  root.appendChild(fx);
  const canN = typeof window !== 'undefined' && 'Notification' in window;
  root.appendChild(h('section', { class: 'card' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Alerts' })), h('div', { class: 'form' },
    canN ? h('div', { class: 'row' }, btn(P.notify && Notification.permission === 'granted' ? 'Alerts on' : 'Allow alerts', async () => { try { const r = await Notification.requestPermission(); P.notify = r === 'granted'; commit(r === 'granted' ? 'Alerts on while the Planner is open' : 'Alerts not allowed'); } catch (e) { toast('Alerts are not available here'); } }, P.notify ? 'soft' : ''), P.notify ? btn('Turn off', () => { P.notify = false; commit('Alerts off'); }, 'ghost') : null) : null,
    h('p', { class: 'hint', text: 'Event reminders and timed tasks alert you while this page is open (a banner, plus a phone notification if allowed). Nothing is sent from a server yet.' }))));
  const ta = h('textarea', { rows: '3', placeholder: 'Or paste an exported backup here', 'aria-label': 'Paste a backup' }), fileIn = h('input', { type: 'file', accept: 'application/json,.json', 'aria-label': 'Import a backup file', style: 'font-size:14px' }), msg = h('p', { class: 'hint', 'aria-live': 'polite' });
  const doImport = (text) => {
    let x = null; try { x = JSON.parse(text); } catch (e) { msg.textContent = 'That is not a readable backup (not JSON).'; return; }
    const r = C.importObj(x); if (!r.ok) { msg.textContent = r.why + ' Nothing was changed.'; return; }
    backup(); const u = snap(); A.tasks = r.tasks; A.st = r.st; commit(`Imported ${r.n} tasks (your previous plan is kept as a backup on this phone)`, u);
  };
  fileIn.addEventListener('change', () => { const f = fileIn.files && fileIn.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = () => doImport(String(rd.result || '')); rd.readAsText(f); });
  const mg = A.st.migrated && A.st.migrated.agora ? A.st.migrated : null;
  root.appendChild(h('section', { class: 'card', id: 'backup' }, h('div', { class: 'sec-h' }, h('h2', { text: 'Backup' })),
    h('p', { class: 'lead', text: `Everything is saved on this phone only (this browser): ${A.tasks.length} tasks, ${A.st.events.length} events, ${A.st.goals.length} goals, ${A.st.projects.length} projects, ${A.st.habits.length} habits, ${A.st.reviews.length} reviews, ${A.st.wins.length} wins. There is no cloud sync yet, so export a copy now and then.` }),
    h('div', { class: 'row' }, btn('Export backup', () => {
      const blob = new Blob([JSON.stringify(C.exportObj(A.tasks, A.st, Date.now()), null, 1)], { type: 'application/json' }), a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = `olympus-planner-${now().day}.json`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); toast('Backup downloaded');
    }, 'pri')),
    h('details', { class: 'sub' }, h('summary', {}, 'Import a backup'), h('div', { class: 'form' }, fileIn, ta, btn('Import pasted text', () => doImport(ta.value)), msg, h('p', { class: 'hint', text: 'Importing replaces the plan on this phone; the current one is saved aside first (ren.planner.backup) and Undo works right after.' }))),
    h('p', { class: 'src', text: mg ? `Old planner: copied in on ${new Date(mg.agora).toLocaleDateString()} (${Object.entries(mg.n || {}).filter(([, v]) => v).map(([k, v]) => `${v} ${k}`).join(', ') || 'nothing to copy'}). The old planner's own data was left untouched.` : 'Old planner: no data from it on this phone.' })));
  const old = A.tasks.filter((t) => t.done && t.doneAt && T.ms - t.doneAt > 90 * 864e5);
  if (old.length) root.appendChild(btn(`Remove ${old.length} done tasks older than 90 days`, () => { const u = snap(); const S = new Set(old.map((t) => t.id)); A.tasks = A.tasks.filter((t) => !S.has(t.id)); commit('Cleaned up', u); }, 'ghost'));
}
export { renderSettings };

/* ------------------------------------------------------------------ live data, reminders, boot */
async function getJSON(path) { try { const r = await fetch(path + '?t=' + Math.floor(Date.now() / 6e5), { cache: 'no-store' }); return r.ok ? await r.json() : null; } catch (e) { return null; } }
const calm = () => !document.querySelector('#sheet[open]') && !($('dwNew') && $('dwNew').value) && !(document.activeElement && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName));
function onLive(m) {
  A.M = m; const T = m && m.src && m.src.money; A.paid = T && T.realized && T.realized.state === 'ok' && typeof T.realized.total === 'number' ? T.realized.total : (m && m.money && typeof m.money.paid === 'number' ? m.money.paid : null);
  if (['weekly', 'daily', 'goals'].includes(A.route) && calm()) render();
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
  publishToday();   // JARVIS / the gate / the hubs read New York's today from 'planner.today.v1' (night 12-17)
  addEventListener('pagehide', () => publishToday());
  try { A.fin = (F.load().goals || []); } catch (e) { A.fin = []; }
  A.openGoal = A.openGoal || ((id) => openGoal(id)); A.openProject = A.openProject || ((id) => openProject(id));
  A.day = now().day;
  X.cold = location.hash;   // the whole address (#x/auto/week), before the next line shortens it
  const r = parse(location.hash); A.route = r.route; A.sub = r.sub;
  if (location.hash !== hashOf(r.route, r.sub) && !longer(hashOf(r.route, r.sub))) { try { history.replaceState(null, '', hashOf(r.route, r.sub)); } catch (e) { /* file:// */ } }
  $('wcSearch').addEventListener('click', openSearch);
  $('wcAdd').addEventListener('click', openCreate);
  const und = $('wcUndo'); A.onUndo = (x) => { und.hidden = !x; document.documentElement.classList.toggle('un-on', !!x); if (A.route !== 'daily') navInd(true); und.setAttribute('aria-label', x ? 'Undo: ' + x.label : 'Undo'); };
  A.onUndo(undoTop()); und.addEventListener('click', () => { undoLast(); });
  gestures($('view'));
  /* 'away' = he is reading down the page: Add stands small in the bar on top (wc.css, wave 12-26). It ends when he scrolls back up a little, near the top, at the end of the page, or when it gets the keyboard focus. The anchor moves with the scroll in the current
     direction and the state flips only after 48 px down / 24 px up, so slow scrolling works too. */
  const fab = $('wcAdd'); let anchor = window.scrollY || 0;
  const setAway = (on) => { if (fab.classList.contains('away') !== on) { fab.classList.toggle('away', on); } anchor = window.scrollY || 0; };
  fab.addEventListener('focus', () => setAway(false));
  const top = () => { const H = document.documentElement, was = H.classList.contains('dw-top'), on = (window.scrollY || 0) < 40; H.classList.toggle('dw-top', on); if (was !== on && H.dataset.pl === 'page') navInd(true); }; top();   // Today: where Add sits (wcdawn.css)
  new MutationObserver(() => jarSoon(260)).observe($('main'), { childList: true, subtree: true });   // a part changed what it shows
  [2500, 5000, 9000].forEach((ms) => setTimeout(() => jarSoon(), ms));   // it comes when the page is idle
  addEventListener('scroll', () => {
    document.documentElement.classList.add('wc-jhide'); jarSoon(); top(); const y = window.scrollY || 0, away = fab.classList.contains('away');
    if (y < 40 || y + innerHeight >= document.documentElement.scrollHeight - 160) { if (away) setAway(false); anchor = y; return; }
    if (!away) { if (y - anchor > 48) setAway(true); else if (y < anchor) anchor = y; }
    else if (anchor - y > 24) setAway(false); else if (y > anchor) anchor = y;
  }, { passive: true });
  /* the Today tab while Today (or its block view) already shows another day: back to today */
  const todayTab = document.querySelector('#wcNav a[data-r="daily"]');
  if (todayTab) todayTab.addEventListener('click', (e) => { if (A.route === 'daily' && (A.sub || A.day !== now().day)) { e.preventDefault(); A.day = now().day; go('daily'); } });
  addEventListener('resize', () => navInd(true), { passive: true });
  addEventListener('hashchange', () => { const x = parse(location.hash); if (x.route !== A.route || x.sub !== A.sub) go(hashOf(x.route, x.sub).slice(1)); });
  addEventListener('ren:data', (e) => onLive(e.detail));
  if (window.REN && window.REN.last && window.REN.last.m) onLive(window.REN.last.m);
  /* one event per key, and another page writes two: read once both are there */
  let stT = 0; addEventListener('storage', (e) => { if (e.key === C.TASKS_KEY || e.key === C.KEY) { clearTimeout(stT); stT = setTimeout(() => { load(); render(); }, 0); } });
  /* back from another page (JARVIS adds tasks here too): a page restored from the back-forward cache missed the storage events, so it
     reads the store again before he can change anything (a stale copy would otherwise be saved over what the other page wrote) */
  addEventListener('pageshow', (e) => { if (e.persisted) { load(); render(); } });
  /* the message after a change already carries Undo: the round button waits until it is gone (wcdawn.css) */
  new MutationObserver(() => { if ($('jarvis-any') && !document.documentElement.classList.contains('wc-jok')) jarSoon(700); const b = document.querySelector('#toast button'); document.documentElement.classList.toggle('un-said', !!b && b.textContent === 'Undo'); }).observe(document.body, { childList: true });
  render(); loadHost();
  /* the other departments warm up in the background once the landing page is drawn (they are small; no request leaves this site) */
  setTimeout(() => { mod('wctasks.js'); mod('wcgoals.js'); mod('wcmore.js'); }, 900);
  getJSON('trading_state.json').then((j) => { const q = j && j.pause; A.pause = q && /^\d{4}-\d\d-\d\d$/.test(q.until || '') ? { from: String(q.from || ''), until: q.until } : null; if (A.pause && A.route === 'daily' && calm()) render(); });
  getJSON('../pc_off.json').then((j) => { A.pcOff = j && Array.isArray(j.days) ? j.days : []; if (A.route === 'daily' && calm()) render(); });
  /* the agency bot's list with his Approve / Skip taps (read only, 'agency.bot.v1'): what a free hour is offered when his own list has nothing for it (wcdawn.js) */
  getJSON('agency_bot.json').then((j) => {
    let D = {}; try { D = (JSON.parse(lsGet('agency.bot.v1') || '{}') || {}).decisions || {}; } catch (e) { /* none yet */ }
    A.agency = (j && Array.isArray(j.queue) ? j.queue : []).filter((x) => x && !(D[x.id] && D[x.id].s === 'skip')).map((x) => ({ channel: x.channel, stage: x.stage, said: !!D[x.id] }));
    if (A.agency.length && A.route === 'daily' && calm()) render();
  });
  getJSON('../nq/news_week.json').then((j) => { A.econ = j; if (['weekly', 'daily'].includes(A.route) && calm()) render(); });
  setInterval(() => { try { tick(); } catch (e) { /* the focus module changed */ } }, 1000);
  setInterval(reminders, 20000);
  let lastDay = now().day, lastMin = -1;
  const turn = () => {
    const T = now();
    const f = document.activeElement, mid = f && /^(INPUT|TEXTAREA)$/.test(f.tagName) && f.value && $('view').contains(f);   // half a line typed at midnight is not thrown away
    if (T.day !== lastDay) { if (mid) return; if (A.day === lastDay) A.day = T.day; lastDay = T.day; publishToday(); render(); return; }
    if (A.route === 'daily' && T.min !== lastMin && calm()) { lastMin = T.min; if (T.min % 5 === 0 || (!A.sub && window.scrollY < 500)) render(); }   // every minute while the horizon shows the time   // the now-marker and Next Up stay true
  };
  setInterval(turn, 30000);
  /* the phone froze this page in his pocket: the day and the time are right the moment it is back, not half a minute later (he may tap at once) */
  document.addEventListener('visibilitychange', () => { if (!document.hidden) turn(); }); addEventListener('focus', turn);
  window.PLANNER = { ready: () => true, A, C, go };
}
boot();
