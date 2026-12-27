/* PROJECT MOMENTUM: the shared planner UI (store on this phone, DOM helpers, the sheet, the task row, the task editor, quick add).
 * WEEKLY COMMAND (2026-12-14): plus the Executive Monochrome builders (wcPanel, wcCheck, wcNum, wcBar, wcChip, wcEmpty, wcTabs, wcStrip ...)
 * every Planner module uses, the monochrome icon set, and the routing state (A.route, A.day). The contract: renaissance/WC_UI.md.
 * Text only: every value from the owner or a data file goes in with textContent / value, never as HTML. */
import * as C from './plancore.js?v=7';

export const A = { tasks: [], st: C.blank(), M: null, econ: null, fin: [], paid: null, savedAt: 0, saveOk: true, render: () => {}, go: () => {}, route: 'weekly', sub: '', day: '', openGoal: null, openProject: null };

/* ------------------------------------------------------------------ clock */
export function now() { const d = new Date(); return { ms: d.getTime(), ...C.nowOf(d) }; }
export const localEpoch = (day, hm) => { const [y, m, d] = day.split('-').map(Number), n = C.toMin(hm) || 0; return new Date(y, m - 1, d, Math.floor(n / 60), n % 60).getTime(); };

/* ------------------------------------------------------------------ storage: localStorage, every access in try/catch */
export function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
export function lsSet(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } }
export function load() {
  let raw = lsGet(C.TASKS_KEY), list = [];
  if (raw) { try { list = JSON.parse(raw); } catch (e) { lsSet(C.TASKS_KEY + '.bad', raw); list = []; } }
  A.tasks = C.normTasks(Array.isArray(list) ? list : []);
  let st = null; const s2 = lsGet(C.KEY);
  if (s2) { try { st = JSON.parse(s2); } catch (e) { lsSet(C.KEY + '.bad', s2); } }
  A.st = C.normState(st);
  A.savedAt = A.st.updated || 0;
  /* the old planner's plan, copied in once (its own key is never touched) */
  const old = lsGet(C.OLD_KEY);
  rebase((raw || '') + (s2 || ''));
  if (old && !A.st.migrated.agora) { try { const r = C.migrateAgora(JSON.parse(old), A.tasks, A.st, Date.now(), now().day); if (r.did) { quiet = true; save(); } } catch (e) { /* unreadable: left alone */ } quiet = false; }
}
export function save(label) {
  A.st.updated = Date.now();
  const t = JSON.stringify(A.tasks), s = JSON.stringify(A.st), ok1 = lsSet(C.TASKS_KEY, t), ok2 = lsSet(C.KEY, s);
  A.saveOk = ok1 && ok2; if (A.saveOk) A.savedAt = A.st.updated;
  keep(t, s, label);
  publishToday();
  document.querySelectorAll('[data-saved]').forEach(savedNote);
  return A.saveOk;
}
/* ------------------------------------------------------------------ undo, always there (t-planner 2026-12-25)
 * Every save that changes his entries (a drag, a swipe, a tick, an edit in a sheet) first puts the state before it on this list; the round Undo
 * button beside Add walks back through it, also after a reload or a trip to another page (sessionStorage, this visit only). Which list or
 * calendar view is open and the running focus timer are not entries: they never count and are never undone. When another page (JARVIS) wrote
 * the store in between, the list is dropped, so an undo can never wipe what that page added. */
const UNDO_KEY = 'ren.planner.undo', UNDO_MAX = 30, UNDO_BYTES = 1.5e6;
let past = [], base = null, quiet = false;
const sig = (x) => { let k = 5381; for (let i = 0; i < x.length; i++) k = ((k << 5) + k + x.charCodeAt(i)) | 0; return x.length + ':' + k; };
const entries = () => { const { updated, timer, ...o } = A.st; return JSON.stringify({ ...o, prefs: { ...o.prefs, list: '', calView: '' } }); };
export const undoTop = () => past[past.length - 1] || null;
function told() { try { if (typeof A.onUndo === 'function') A.onUndo(undoTop(), past.length); } catch (e) { /* the button is a view */ } }
function stash(t, s) {
  const out = []; let n = 0;
  for (let i = past.length - 1; i >= 0 && out.length < 8; i--) { n += past[i].t.length + past[i].s.length; if (n > UNDO_BYTES) break; out.unshift(past[i]); }
  try { sessionStorage.setItem(UNDO_KEY, JSON.stringify({ sig: sig(t + s), past: out })); } catch (e) { try { sessionStorage.removeItem(UNDO_KEY); } catch (x) { /* private mode: this page only */ } }
}
function keep(t, s, label) {
  const e = entries();
  if (base && !quiet && (base.t !== t || base.e !== e)) { past.push({ t: base.t, s: base.s, label: label || 'Last change' }); if (past.length > UNDO_MAX) past.shift(); }
  base = { t, s, e }; stash(t, s); told();
}
function rebase(raw) {
  past = [];
  try { const j = JSON.parse(sessionStorage.getItem(UNDO_KEY) || 'null'); if (j && Array.isArray(j.past) && raw && j.sig === sig(raw)) past = j.past.filter((x) => x && typeof x.t === 'string' && typeof x.s === 'string'); } catch (e) { past = []; }
  base = { t: JSON.stringify(A.tasks), s: JSON.stringify(A.st), e: entries() }; told();
}
function restore(x) {
  const P = A.st.prefs, timer = A.st.timer; A.tasks = C.normTasks(JSON.parse(x.t)); A.st = C.normState(JSON.parse(x.s));
  A.st.prefs.list = P.list; A.st.prefs.calView = P.calView; A.st.timer = timer;
  quiet = true; try { save(); } finally { quiet = false; }
  A.render();
}
/** one step back; the note offers Redo while nothing else has changed */
export function undoLast() {
  const x = past.pop(); if (!x) return false;
  const was = { t: JSON.stringify(A.tasks), s: JSON.stringify(A.st) }; restore(x);
  const at = base, n = past.length;
  toast(x.label && x.label !== 'Last change' ? `Undone: ${x.label}` : 'Undone', () => { if (base !== at || past.length !== n) return; past.push(x); restore(was); toast('Redone'); }, 'Redo');
  return true;
}
/** a demo or a screenshot run (?demo, ?shot=1) never writes the owner's day for the other pages */
function quietRun() { try { const q = new URLSearchParams(location.search); return q.has('demo') || q.get('shot') === '1'; } catch (e) { return false; } }
/** 'planner.today.v1': New York's today for JARVIS, the gate and the hubs (the old planner's shape, plancore todaySummary); written on every
 *  save, after load and on pagehide (never in a ?demo / ?shot=1 run). A summary that fails to build never stops a save. */
export function publishToday() {
  if (quietRun() || typeof C.todaySummary !== 'function') return false;
  try { return lsSet(C.TODAY_KEY, JSON.stringify(C.todaySummary(A.tasks, A.st, Date.now()))); } catch (e) { return false; }
}
export function backup() { lsSet(C.BACKUP_KEY, JSON.stringify(C.exportObj(A.tasks, A.st, Date.now()))); }
/* the theme on this phone (night-planner 2026-12-13): 'dark' (OLYMPUS NIGHT, the default) | 'light' | 'auto' (like the phone).
   The head script of planner.html reads the same key before the first paint; private mode keeps the choice for this visit only. */
export const THEME_KEY = 'ren.planner.theme';
let themeMem = null;
export function themePref() { const v = themeMem || lsGet(THEME_KEY); return v === 'light' || v === 'auto' ? v : 'dark'; }
export function setThemePref(v) { const x = v === 'light' || v === 'auto' ? v : 'dark'; themeMem = lsSet(THEME_KEY, x) ? null : x; }
/* a tick plays its short moment before the page redraws (day-1218-planner): holdRender(ms) delays the redraw of the next commit() by up to
   ms; the save itself always happens at once (JARVIS, the other tabs and a reload see it immediately) */
let holdUntil = 0, holdT = 0;
export function holdRender(ms) { holdUntil = Math.max(holdUntil, Date.now() + ms); }
export function commit(msg, undo) {
  const was = undoTop(); save(msg); const step = undoTop();
  const w = holdUntil - Date.now();
  if (w > 0) { clearTimeout(holdT); holdT = setTimeout(() => { holdT = 0; A.render(); }, w); } else A.render();
  /* every change can be taken back from its own note, also where the caller brought no undo of its own */
  const can = undo || (step && step !== was);
  if (msg) toast(msg, can ? () => { if (step && undoTop() === step) undoLast(); else if (undo) undo(); } : null);
}
/** snapshot for one-tap undo */
export function snap() { const t = JSON.stringify(A.tasks), s = JSON.stringify(A.st); return () => { A.tasks = C.normTasks(JSON.parse(t)); A.st = C.normState(JSON.parse(s)); commit('Undone'); }; }

/* ------------------------------------------------------------------ DOM */
export const $ = (id) => document.getElementById(id);
export function h(tag, p, ...kids) {
  const e = document.createElement(tag);
  if (p) for (const k of Object.keys(p)) {
    const v = p[k]; if (v == null || v === false) continue;
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else if (k === 'style') e.setAttribute('style', v);
    else if (k.startsWith('on') && typeof v === 'function') e.addEventListener(k.slice(2), v);
    else if (k === 'value') e.value = v; else if (k === 'checked') e.checked = !!v; else if (k === 'html') { /* never */ } else e.setAttribute(k, v === true ? '' : String(v));
  }
  for (const c of kids.flat(3)) { if (c == null || c === false) continue; e.appendChild(typeof c === 'string' || typeof c === 'number' ? document.createTextNode(String(c)) : c); }
  return e;
}
export function clear(e) { while (e.firstChild) e.removeChild(e.firstChild); return e; }
/* THE SLOTS (wave 12-26): the places where the parts of plx/ plug in. One node per name for the whole visit: a redraw puts the SAME node back,
   so a running timer or a half-typed line inside it lives on. Empty = not there at all (wc.css). plx/host.js fills them. */
const SLOTS = new Map();
export const SLOT_NAMES = ['today-top', 'today-mid', 'today-end', 'week-top', 'week-end', 'goals-top', 'goals-end', 'later-top', 'more-top'];
export function slot(name) {
  let n = SLOTS.get(name);
  if (!n) { n = document.createElement('div'); n.className = 'wc-slot'; n.dataset.plx = name; SLOTS.set(name, n); }
  return n;
}
const SVG = 'http://www.w3.org/2000/svg';
const ICONS = {
  plus: 'M12 5v14M5 12h14', check: 'M5 12.5l4.2 4.2L19 7', x: 'M6 6l12 12M18 6L6 18', back: 'M14.5 6l-6 6 6 6', more: 'M5 12h.01M12 12h.01M19 12h.01',
  gear: 'M12 15.2a3.2 3.2 0 1 0 0-6.4 3.2 3.2 0 0 0 0 6.4zM19.4 13.5l1.6 1.2-1.8 3.1-1.9-.6a7 7 0 0 1-1.6.9L15.4 20h-3.6l-.3-1.9a7 7 0 0 1-1.6-.9l-1.9.6-1.8-3.1 1.6-1.2a7 7 0 0 1 0-1.9L6.2 10.3 8 7.2l1.9.6a7 7 0 0 1 1.6-.9L11.8 5h3.6l.3 1.9a7 7 0 0 1 1.6.9l1.9-.6 1.8 3.1-1.6 1.2a7 7 0 0 1 0 2z',
  mic: 'M12 15a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3zM6.5 11.5a5.5 5.5 0 0 0 11 0M12 17v3.5', left: 'M14.5 6l-6 6 6 6', right: 'M9.5 6l6 6-6 6',
  folder: 'M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z', timer: 'M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM12 9v4l2.5 1.5M9.5 2.5h5',
  leaf: 'M5 19c0-8 5-13 14-14-1 9-6 14-14 14zM5 19l6-6', pen: 'M4.5 19.5l1-4L15.5 5.5a2.1 2.1 0 0 1 3 3L8.5 18.5zM13.5 7.5l3 3', sliders: 'M5 7h9M18 7h1M5 17h3M12 17h7M16 5v4M10 15v4',
  repeat: 'M17 2.5l3 3-3 3M4 11v-1a4.5 4.5 0 0 1 4.5-4.5H20M7 21.5l-3-3 3-3M20 13v1a4.5 4.5 0 0 1-4.5 4.5H4', link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  coin: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM14.8 9.3c-.5-.9-1.5-1.4-2.8-1.4-1.6 0-2.7.8-2.7 2s1 1.7 2.7 2.1 2.9.9 2.9 2.2-1.2 2.1-2.9 2.1c-1.4 0-2.5-.6-3-1.6M12 6.4v1.5M12 16.2v1.5',
  phone: 'M8 3.5h8a1.5 1.5 0 0 1 1.5 1.5v14a1.5 1.5 0 0 1-1.5 1.5H8A1.5 1.5 0 0 1 6.5 19V5A1.5 1.5 0 0 1 8 3.5zM11 17.5h2', sun: 'M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4',
  /* WEEKLY COMMAND: one consistent monochrome line set (24 grid, 1.8 stroke, currentColor) */
  calendar: 'M4 6.5A1.5 1.5 0 0 1 5.5 5h13A1.5 1.5 0 0 1 20 6.5v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5zM4 10h16M8 3v4M16 3v4', calgrid: 'M4 6.5A1.5 1.5 0 0 1 5.5 5h13A1.5 1.5 0 0 1 20 6.5v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5zM4 10h16M8 3v4M16 3v4M8 13.5h.01M12 13.5h.01M16 13.5h.01M8 17h.01M12 17h.01M16 17h.01', calplus: 'M4 6.5A1.5 1.5 0 0 1 5.5 5h13A1.5 1.5 0 0 1 20 6.5v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5zM4 10h16M8 3v4M16 3v4M12 12.5v5M9.5 15h5', calcheck: 'M4 6.5A1.5 1.5 0 0 1 5.5 5h13A1.5 1.5 0 0 1 20 6.5v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5zM4 10h16M8 3v4M16 3v4M9 14.8l2 2 4-4',
  search: 'M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.4 15.4 20 20', target: 'M20 12a8 8 0 1 1-8-8M16 12a4 4 0 1 1-4-4M12 12l7-7M16 5h3v3',
  bullseye: 'M12 20.5a8.5 8.5 0 1 0 0-17 8.5 8.5 0 0 0 0 17zM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 12.01v-.02', bolt: 'M13 3 5 13.5h6L10 21l8-10.5h-6z',
  checklist: 'M9 4.5h6v3H9zM9 6H6.5A1.5 1.5 0 0 0 5 7.5v11A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5v-11A1.5 1.5 0 0 0 17.5 6H15M9 13.5l2 2 4-4',
  checkbox: 'M5.5 4h13A1.5 1.5 0 0 1 20 5.5v13a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5v-13A1.5 1.5 0 0 1 5.5 4zM8.5 12.5l2.5 2.5 5-5.5',
  layers: 'M12 4l8.5 4.5L12 13 3.5 8.5zM3.5 12.5 12 17l8.5-4.5M3.5 16.5 12 21l8.5-4.5', trophy: 'M8 4h8v5a4 4 0 0 1-8 0zM8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v4M9.5 17h5v3h-5z',
  flag: 'M5.5 21V4M5.5 4.5h11l-2 4 2 4h-11', hourglass: 'M7 3.5h10M7 20.5h10M8 3.5c0 4 4 5.5 4 8.5s-4 4.5-4 8.5M16 3.5c0 4-4 5.5-4 8.5s4 4.5 4 8.5',
  doc: 'M6.5 4h11A1.5 1.5 0 0 1 19 5.5v13a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 18.5v-13A1.5 1.5 0 0 1 6.5 4zM8.5 8.5h7M8.5 12h7M8.5 15.5h4',
  chart: 'M5 20v-4M10 20V11M15 20V7M20 20V4', play: 'M7 4.5v15l12-7.5z', note: 'M5 4.5h14v10l-5 5H5zM14 19.5v-5h5',
  clock: 'M12 20.5a8.5 8.5 0 1 0 0-17 8.5 8.5 0 0 0 0 17zM12 7.5V12l3 2', pin: 'M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z',
  video: 'M4 7.5A1.5 1.5 0 0 1 5.5 6h8A1.5 1.5 0 0 1 15 7.5v9a1.5 1.5 0 0 1-1.5 1.5h-8A1.5 1.5 0 0 1 4 16.5zM15 10.5l5-3v9l-5-3',
  people: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20c.4-3.6 3-5.5 6.5-5.5s6.1 1.9 6.5 5.5M16 4.3a3.5 3.5 0 0 1 0 6.4M18 14.8c2 .7 3.3 2.4 3.5 5.2',
  laptop: 'M5.5 5.5h13a1 1 0 0 1 1 1V15h-15V6.5a1 1 0 0 1 1-1zM3 18.5h18', dumbbell: 'M6.5 7.5v9M17.5 7.5v9M3.5 10v4M20.5 10v4M6.5 12h11',
  book: 'M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5c-3.5-.5-6.5 0-8.5 1.5zM12 6.5v13',
  bed: 'M3 7v12M3 15h18v4M21 15v-2.5a3 3 0 0 0-3-3h-7.5V15M7 13a1.6 1.6 0 1 0 0-3.2 1.6 1.6 0 0 0 0 3.2z', warn: 'M12 4l9 15.5H3zM12 10v4M12 17h.01',
  crosshair: 'M12 19.5a7.5 7.5 0 1 0 0-15 7.5 7.5 0 0 0 0 15zM12 2.5v4M12 17.5v4M2.5 12h4M17.5 12h4', 'chev-l': 'M14.5 6l-6 6 6 6', 'chev-r': 'M9.5 6l6 6-6 6', 'chev-d': 'M6.5 9.5l5.5 5.5 5.5-5.5',
  circle: 'M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16z', checkcircle: 'M20.5 12a8.5 8.5 0 1 1-4-7.2M8.5 11.5l3 3 8.5-9',
  coffee: 'M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5zM16 10.5h1.5a2.5 2.5 0 0 1 0 5H16M8 3.5v2.5M11.5 3.5v2.5', fork: 'M7 3.5v7M5 3.5v5a2 2 0 0 0 4 0v-5M7 10.5v10M16.5 20.5v-17c-2 1-3.5 3.5-3.5 7h3.5',
  plane: 'M10.5 13.5 4 11l1.5-1.5 7 1 4-4.5c1-1 2.5-1.5 3-1s0 2-1 3l-4.5 4 1 7L13.5 21 11 14.5l-3 2.5v2.5l-1.5 1-1-3-3-1 1-1.5H6z',
  info: 'M12 20.5a8.5 8.5 0 1 0 0-17 8.5 8.5 0 0 0 0 17zM12 11v5.5M12 7.8h.01', trash: 'M5 7h14M10 7V4.5h4V7M7 7l1 13h8l1-13',
  bulb: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z', scale: 'M12 4v16M8 20h8M5 7h14M5 7l-2.5 6a2.8 2.8 0 0 0 5 0zM19 7l-2.5 6a2.8 2.8 0 0 0 5 0z',
  trend: 'M4 18l6-6 4 4 6-8M15 8h5v5', grid: 'M4.5 4.5h6v6h-6zM13.5 4.5h6v6h-6zM4.5 13.5h6v6h-6zM13.5 13.5h6v6h-6z', briefcase: 'M4 8h16v11H4zM9 8V5.5h6V8M4 13h16',
  refresh: 'M19.5 12a7.5 7.5 0 0 1-13 5M4.5 12a7.5 7.5 0 0 1 13-5M17.5 3.5V7H14M6.5 20.5V17H10', dots: 'M6 12h.01M12 12h.01M18 12h.01',
};
export function icon(name) {
  const s = document.createElementNS(SVG, 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor');
  s.setAttribute('stroke-width', '1.8'); s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round'); s.setAttribute('aria-hidden', 'true');
  const p = document.createElementNS(SVG, 'path'); p.setAttribute('d', ICONS[name] || ''); s.appendChild(p); return s;
}
export const btn = (label, onclick, cls, extra) => h('button', { type: 'button', class: 'btn ' + (cls || ''), onclick, ...(extra || {}) }, label);
export const iconBtn = (name, label, onclick, extra) => h('button', { type: 'button', class: 'icon-btn', 'aria-label': label, title: label, onclick, ...(extra || {}) }, icon(name));
export function field(label, input, cls) { return h('label', { class: 'f ' + (cls || '') }, h('span', { text: label }), input); }
export function select(opts, value, onchange, extra) {
  const s = h('select', { onchange: onchange ? (e) => onchange(e.target.value) : null, ...(extra || {}) });
  for (const [v, l] of opts) { const o = h('option', { value: String(v) }, l); if (String(v) === String(value)) o.selected = true; s.appendChild(o); }
  return s;
}
export function seg(opts, value, onpick, label) {
  const g = h('div', { class: 'seg', role: 'group', 'aria-label': label || null });
  for (const [v, l] of opts) g.appendChild(h('button', { type: 'button', 'aria-pressed': String(String(v) === String(value)), onclick: () => onpick(v) }, l));
  return g;
}
export function bar(pct, label) { const b = h('div', { class: 'bar', role: 'progressbar', 'aria-label': label || 'progress', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(pct || 0) }, h('i')); b.firstChild.style.setProperty('--p', (pct || 0) + '%'); return b; }
export function savedNote(e) {
  clear(e); e.className = 'saved' + (A.saveOk ? '' : ' bad');
  const t = A.savedAt ? new Date(A.savedAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : '';
  e.append(icon('phone'), h('span', { text: A.saveOk ? `Saved on this phone only${t ? ', ' + t : ''}. Back it up in Settings.` : 'Could not save on this phone (storage full or private mode): export a backup' }));
}
export const savedEl = () => { const e = h('p', { 'data-saved': '' }); savedNote(e); return e; };
export const money = (v) => (v == null ? '—' : '$' + Math.round(v).toLocaleString('en-US'));

/* ------------------------------------------------------------------ toast + sheet (one dialog, a stack of screens) */
let toastT = 0;
export function toast(msg, undo, word) {
  let t = $('toast'); if (t) t.remove();
  t = h('div', { class: 'toast', id: 'toast', role: 'status' }, h('span', { text: msg }), undo ? h('button', { type: 'button', onclick: () => { t.remove(); undo(); } }, word || 'Undo') : null);
  document.body.appendChild(t); clearTimeout(toastT); toastT = setTimeout(() => t.remove(), undo ? 6000 : 3200);
}
const stack = [];
function sheetEl() {
  let d = $('sheet');
  if (!d) {
    d = h('dialog', { class: 'sheet', id: 'sheet', 'aria-labelledby': 'sheetT' });
    d.addEventListener('cancel', (e) => { e.preventDefault(); closeSheet(); });
    d.addEventListener('click', (e) => { if (e.target === d) closeSheet(); });
    document.body.appendChild(d);
  }
  return d;
}
function paint() {
  const d = sheetEl(), top = stack[stack.length - 1]; clear(d);
  if (!top) { if (d.open) d.close(); return; }
  const body = h('div', { class: 'sh-b' });
  const head = h('div', { class: 'sh-h' }, stack.length > 1 ? iconBtn('back', 'Back', () => closeSheet()) : null, h('h2', { id: 'sheetT', text: top.title }), iconBtn('x', 'Close', () => closeAll()));
  d.append(head, body);
  top.build(body);
  if (!d.open) { try { d.showModal(); } catch (e) { d.setAttribute('open', ''); } }
  body.scrollTop = 0;
}
export function sheet(title, build) { stack.push({ title, build }); paint(); }
export function closeSheet() { stack.pop(); paint(); }
export function closeAll() { stack.length = 0; paint(); }
export function repaintSheet() { if (stack.length) { const b = document.querySelector('#sheet .sh-b'), y = b ? b.scrollTop : 0; paint(); const b2 = document.querySelector('#sheet .sh-b'); if (b2) b2.scrollTop = y; } }

/* ------------------------------------------------------------------ names */
export const deptName = (id) => (C.DEPTS.find((d) => d[0] === id) || [, ''])[1];
export const projName = (id) => (A.st.projects.find((p) => p.id === id) || {}).name || '';
export const goalName = (id) => (A.st.goals.find((g) => g.id === id) || {}).title || '';
export function projectByName(n) { const k = String(n || '').toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''); return k ? A.st.projects.find((p) => p.status !== 'archived' && p.name.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '').startsWith(k)) : null; }

/* ------------------------------------------------------------------ the task row */
export function taskMeta(t, today, opts) {
  const o = opts || {}, out = [], byId = o.byId || C.byIdMap(A.tasks);
  if (t.due && !o.noDay) out.push(h('span', { class: C.isOverdue(t, today) ? 'late' : '' }, (C.isOverdue(t, today) ? 'Overdue · ' : '') + C.dayWord(t.due, today) + (t.time ? ' ' + C.fmtTime(t.time) : '')));
  else if (t.time && o.noDay) out.push(h('span', { text: C.fmtTime(t.time) }));
  if (t.block && !t.done) out.push(h('span', { text: `planned ${t.block.day === today ? '' : C.dayWord(t.block.day, today) + ' '}${C.fmtTime(t.block.start)}` }));
  if (t.est) out.push(h('span', { text: C.fmtDur(t.est) }));
  if (t.recur) out.push(h('span', { text: '↻ ' + C.recurWords(t.recur) }));
  const bl = C.blockers(t, byId); if (bl.length && !t.done) out.push(h('span', { class: 'blk', text: `waits on ${bl[0].text.slice(0, 40)}` }));
  if (t.status === 'waiting' && !t.done) out.push(h('span', { class: 'blk', text: `waiting${t.waitFor ? ' on ' + t.waitFor : ''}` }));
  if (t.checklist.length) out.push(h('span', { text: `${t.checklist.filter((c) => c.done).length}/${t.checklist.length}` }));
  if (t.project && !o.noProject) { const n = projName(t.project); if (n) out.push(h('span', { text: '▸ ' + n })); }
  if (t.dept && !t.tags.includes(t.dept)) out.push(h('span', { text: deptName(t.dept) }));
  for (const g of t.tags.slice(0, 3)) out.push(h('span', { text: '#' + g })); for (const g of t.ctx.slice(0, 2)) out.push(h('span', { text: '@' + g }));
  if (t.prio) out.push(h('span', { class: 'chip p' + t.prio, text: 'P' + t.prio }));
  return out;
}
/** opts: { sel: Set (select mode), onsel, num, noDay, side (extra node) } */
export function taskRow(t, today, opts) {
  const o = opts || {};
  const li = h('li', { class: 'task' + (t.done ? ' done' : ''), 'data-id': t.id });
  if (o.sel) {
    const cb = h('input', { type: 'checkbox', 'aria-label': 'Select ' + t.text, checked: o.sel.has(t.id), onchange: (e) => { if (e.target.checked) o.sel.add(t.id); else o.sel.delete(t.id); o.onsel && o.onsel(); } });
    li.appendChild(h('label', { class: 'sel' }, cb));
  } else if (o.num) li.appendChild(h('span', { class: 'num', 'aria-hidden': 'true', text: String(o.num) }));
  if (!o.sel) li.appendChild(h('button', { type: 'button', class: 'tick' + (t.prio ? ' p' + t.prio : ''), 'aria-pressed': String(t.done), 'aria-label': (t.done ? 'Mark not done: ' : 'Done: ') + t.text, onclick: () => toggleDone(t.id) }, h('i')));
  const meta = taskMeta(t, today, o);
  li.appendChild(h('button', { type: 'button', class: 't-main', onclick: () => openTask(t.id) }, h('span', { class: 't-text', text: t.text }), meta.length ? h('span', { class: 't-meta' }, meta) : null));
  if (o.side) li.appendChild(h('div', { class: 't-side' }, o.side));
  return li;
}
export function taskList(tasks, today, opts, empty) {
  if (!tasks.length) return h('p', { class: 'empty', text: empty || 'Nothing here.' });
  const byId = C.byIdMap(A.tasks);
  return h('ul', { class: 'tasks' }, tasks.map((t) => taskRow(t, today, { byId, ...(opts || {}) })));
}
export function toggleDone(id) {
  const t = A.tasks.find((x) => x.id === id); if (!t) return;
  const undo = snap(), T = now();
  if (t.done) { C.reopen(A.tasks, id, T.ms); commit('Marked not done', undo); return; }
  const r = C.complete(A.tasks, id, T.ms, T.day);
  commit(r.next ? `Done. Next one: ${C.dayWord(r.next.due, T.day)}` : 'Done', undo);
}

/* ------------------------------------------------------------------ quick add (natural language + voice) */
const SR = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
export const hasVoice = () => !!SR;
/** opts: { status (undated default), project, goal, placeholder, onadd, event (event mode allowed), id } */
export function quickAdd(opts) {
  const o = opts || {}, wrap = h('div', { class: 'qa-box' });
  const inp = h('input', { type: 'text', id: o.id || null, placeholder: o.placeholder || 'Add a task, e.g. call Joe tmrw 3pm', 'aria-label': 'Add a task', enterkeyhint: 'done', maxlength: '300', autocomplete: 'off' });
  const prev = h('div', { class: 'qa-prev', 'aria-live': 'polite' });
  const mic = h('button', { type: 'button', class: 'mic', 'aria-label': 'Add by voice', title: 'Add by voice', hidden: !SR }, icon('mic'));
  const go = h('button', { type: 'submit', class: 'go', 'aria-label': 'Add' }, icon('plus'));
  const form = h('form', { class: 'qa', autocomplete: 'off' }, inp, mic, go);
  const parse = () => { const T = now(); return C.parseQuick(inp.value, T.day, T.min, { status: o.status != null ? o.status : 'inbox' }); };
  inp.addEventListener('input', () => { clear(prev); if (!inp.value.trim()) return; const p = parse(); for (const c of C.describe(p, now().day)) prev.appendChild(h('span', { class: 'chip', text: c })); });
  form.addEventListener('submit', (e) => {
    e.preventDefault(); const v = inp.value.trim(); if (!v) { inp.focus(); return; }
    const T = now(), p = parse();
    const pr = p.project ? projectByName(p.project) : null;
    if (p.project && !pr) p.tags.push(p.project.slice(0, 24));
    const t = C.makeTask({ ...p, project: pr ? pr.id : o.project || '', goal: o.goal || '' }, T.ms);
    if (!t) return;
    A.tasks.push(t); inp.value = ''; clear(prev);
    const undo = () => { A.tasks = A.tasks.filter((x) => x.id !== t.id); commit('Removed'); };
    commit(`Added${t.due ? ' · ' + C.dayWord(t.due, T.day) + (t.time ? ' ' + C.fmtTime(t.time) : '') : t.status === 'inbox' ? ' to Inbox' : t.status === 'today' ? ' to Today' : ''}`, undo);
    o.onadd && o.onadd(t);
    const again = o.id ? $(o.id) : null; if (again) again.focus();
  });
  if (SR) {
    let rec = null;
    mic.addEventListener('click', () => {
      if (rec) { try { rec.stop(); } catch (e) { /* stopped */ } return; }
      try {
        rec = new SR(); rec.lang = navigator.language || 'en-US'; rec.interimResults = true; rec.maxAlternatives = 1;
        mic.classList.add('on'); mic.setAttribute('aria-label', 'Stop listening');
        rec.onresult = (ev) => { let s = ''; for (const r of ev.results) s += r[0].transcript; inp.value = s.trim(); inp.dispatchEvent(new Event('input')); };
        const end = () => { rec = null; mic.classList.remove('on'); mic.setAttribute('aria-label', 'Add by voice'); inp.focus(); };
        rec.onend = end; rec.onerror = (ev) => { end(); toast(ev && ev.error === 'not-allowed' ? 'Microphone not allowed for this page' : 'Did not catch that'); };
        rec.start();
      } catch (e) { rec = null; mic.classList.remove('on'); toast('Voice is not available here'); }
    });
  }
  wrap.append(form, prev);
  return wrap;
}

/* ------------------------------------------------------------------ the task editor */
const RECUR_OPTS = [['', 'Does not repeat'], ['day', 'Every day'], ['weekdays', 'Every weekday'], ['week', 'Every week'], ['2week', 'Every 2 weeks'], ['month', 'Every month'], ['year', 'Every year']];
function recurKey(r) { if (!r) return ''; if (r.f === 'week') return r.wd && r.wd.join() === '1,2,3,4,5' ? 'weekdays' : r.n === 2 ? '2week' : 'week'; return r.f; }
function recurFrom(k, due) {
  const d = due || now().day;
  return k === 'day' ? { f: 'day', n: 1 } : k === 'weekdays' ? { f: 'week', n: 1, wd: [1, 2, 3, 4, 5] } : k === 'week' ? { f: 'week', n: 1, wd: [C.dow(d)] } : k === '2week' ? { f: 'week', n: 2, wd: [C.dow(d)] }
    : k === 'month' ? { f: 'month', n: 1, dom: Number(d.slice(8)) } : k === 'year' ? { f: 'year', n: 1, dom: Number(d.slice(8)) } : null;
}
export function openTask(id) {
  const t0 = A.tasks.find((x) => x.id === id); if (!t0) return;
  sheet('Task', (b) => {
    const t = A.tasks.find((x) => x.id === id); if (!t) { b.appendChild(h('p', { class: 'empty', text: 'This task was deleted.' })); return; }
    const T = now(), set = (patch, what) => { Object.assign(t, patch); C.hist(t, 'edited', what || Object.keys(patch).join(', '), T.ms); save(); A.render(); };
    const text = h('textarea', { rows: '2', 'aria-label': 'Task', maxlength: '200', style: 'min-height:64px;font-size:17px', value: t.text, onchange: (e) => { const v = C.clip(e.target.value, 200); if (v) set({ text: v }, 'text'); } });
    b.appendChild(text);
    b.appendChild(h('div', { class: 'row' }, btn(t.done ? 'Mark not done' : 'Mark done', () => { toggleDone(t.id); repaintSheet(); }, t.done ? '' : 'pri'),
      btn('Focus on it', () => { closeAll(); A.go('focus', { task: t.id }); }, 'soft'), t.top === T.day ? btn('Unpin from top 3', () => { set({ top: '' }, 'unpinned'); repaintSheet(); }, 'ghost') : btn('Pin to top 3', () => { set({ top: T.day }, 'pinned'); repaintSheet(); }, 'ghost')));
    const due = h('input', { type: 'date', value: t.due, onchange: (e) => { const v = e.target.value; set({ due: C.validDay(v) ? v : '', block: null, status: v && ['inbox', 'someday', 'today'].includes(t.status) ? '' : t.status, time: v ? t.time : '' }, 'date'); repaintSheet(); } });
    const time = h('input', { type: 'time', value: t.time, disabled: !t.due, onchange: (e) => set({ time: C.hmOk(e.target.value) ? e.target.value : '' }, 'time') });
    b.appendChild(h('div', { class: 'f2' }, field('Date', due), field(t.due ? 'Time' : 'Time (set a date first)', time)));
    b.appendChild(h('div', { class: 'row' }, ...[['Today', T.day], ['Tomorrow', C.addDays(T.day, 1)], ['Next week', C.addDays(C.weekStart(T.day), 7)], ['No date', '']].map(([l, d]) => btn(l, () => { C.moveTasks(A.tasks, [t.id], d, T.ms); save(); A.render(); repaintSheet(); }, 'soft'))));
    b.appendChild(field('Priority', seg(C.PRIOS.map((p) => [p[0], p[1]]), t.prio, (v) => { set({ prio: Number(v) }, 'priority'); repaintSheet(); }, 'Priority')));
    b.appendChild(h('div', { class: 'f2' },
      field('List', select(C.STATUSES, t.status, (v) => { C.setStatus(A.tasks, [t.id], v, T.ms); save(); A.render(); repaintSheet(); })),
      field('Repeat', select(RECUR_OPTS, recurKey(t.recur), (v) => { set({ recur: C.normRecur(recurFrom(v, t.due)), due: t.due || (v ? T.day : '') }, 'repeat'); repaintSheet(); }))));
    if (t.status === 'waiting') b.appendChild(field('Waiting on (who / what)', h('input', { type: 'text', maxlength: '80', value: t.waitFor, onchange: (e) => set({ waitFor: C.clip(e.target.value, 80) }, 'waiting on') })));
    b.appendChild(h('div', { class: 'f2' },
      field('Estimate (min)', h('input', { type: 'number', inputmode: 'numeric', min: '1', max: '1440', value: t.est == null ? '' : String(t.est), onchange: (e) => set({ est: e.target.value ? Math.max(1, Math.min(1440, Math.round(Number(e.target.value)) || 0)) || null : null }, 'estimate') })),
      field('Actual (min)', h('input', { type: 'number', inputmode: 'numeric', min: '0', value: t.actual == null ? '' : String(t.actual), onchange: (e) => set({ actual: e.target.value ? Math.max(0, Math.round(Number(e.target.value)) || 0) : null }, 'actual time') }))));
    b.appendChild(h('div', { class: 'f2' },
      field('Energy', select(C.ENERGY, t.energy, (v) => set({ energy: v }, 'energy'))),
      field('Department', select([['', 'None'], ...C.DEPTS], t.dept, (v) => set({ dept: v }, 'department')))));
    b.appendChild(h('div', { class: 'f2' },
      field('Project', select([['', 'None'], ...A.st.projects.filter((p) => p.status !== 'archived' || p.id === t.project).map((p) => [p.id, p.name])], t.project, (v) => set({ project: v }, 'project'))),
      field('Goal', select([['', 'None'], ...A.st.goals.filter((g) => !g.archived || g.id === t.goal).map((g) => [g.id, g.title])], t.goal, (v) => set({ goal: v }, 'goal')))));
    b.appendChild(field('Tags (#) and contexts (@)', h('input', { type: 'text', value: [...t.tags.map((x) => '#' + x), ...t.ctx.map((x) => '@' + x)].join(' '), placeholder: '#mercury @phone',
      onchange: (e) => { const w = e.target.value.split(/[\s,]+/).filter(Boolean); set({ tags: C.normTask({ text: 'x', tags: w.filter((x) => !x.startsWith('@')) }).tags, ctx: C.normTask({ text: 'x', ctx: w.filter((x) => x.startsWith('@')) }).ctx }, 'tags'); } })));
    b.appendChild(field('Notes', h('textarea', { rows: '3', maxlength: '2000', value: t.note, onchange: (e) => set({ note: e.target.value.slice(0, 2000) }, 'notes') })));
    /* checklist */
    const cl = h('ul', { class: 'mini' });
    for (const c of t.checklist) cl.appendChild(h('li', { class: c.done ? 'done' : '' },
      h('input', { type: 'checkbox', 'aria-label': c.text, checked: c.done, style: 'width:22px;height:22px;accent-color:var(--sage)', onchange: (e) => { c.done = e.target.checked; save(); A.render(); repaintSheet(); } }),
      h('span', { text: c.text }), iconBtn('x', 'Remove ' + c.text, () => { t.checklist = t.checklist.filter((x) => x !== c); save(); A.render(); repaintSheet(); })));
    const cin = h('input', { type: 'text', placeholder: 'Add a step', maxlength: '120', 'aria-label': 'Add a checklist step' });
    const addStep = () => { const v = C.clip(cin.value, 120); if (!v || t.checklist.length >= 40) return; t.checklist.push({ id: 'c' + Date.now().toString(36), text: v, done: false }); save(); A.render(); repaintSheet(); const n = document.querySelector('#sheet [aria-label="Add a checklist step"]'); if (n) n.focus(); };
    cin.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); addStep(); } });
    b.appendChild(h('div', { class: 'f' }, h('span', { text: `Checklist${t.checklist.length ? ` · ${t.checklist.filter((c) => c.done).length}/${t.checklist.length}` : ''}` }), cl, h('div', { class: 'addrow' }, cin, btn('Add', addStep))));
    /* dependencies */
    const byId = C.byIdMap(A.tasks), deps = h('ul', { class: 'mini' });
    for (const d of t.deps) { const x = byId.get(d); if (x) deps.appendChild(h('li', { class: x.done ? 'done' : '' }, h('span', { text: x.text }), iconBtn('x', 'Remove dependency', () => { t.deps = t.deps.filter((y) => y !== d); save(); A.render(); repaintSheet(); }))); }
    const cand = A.tasks.filter((x) => !x.done && x.id !== t.id && !t.deps.includes(x.id) && !x.deps.includes(t.id)).sort(C.sortTasks).slice(0, 150);
    b.appendChild(h('div', { class: 'f' }, h('span', { text: 'Waits on (do these first)' }), t.deps.length ? deps : h('p', { class: 'hint', text: 'No dependencies. A task that waits on another is left out of the day plan until that one is done.' }),
      cand.length ? select([['', 'Add a task it waits on…'], ...cand.map((x) => [x.id, x.text.slice(0, 60)])], '', (v) => { if (v) { t.deps.push(v); C.hist(t, 'edited', 'dependency', T.ms); save(); A.render(); repaintSheet(); } }, { 'aria-label': 'Add a dependency' }) : null));
    if (t.block) b.appendChild(h('p', { class: 'hint' }, `Planned: ${C.dayWord(t.block.day, T.day)} ${C.fmtTime(t.block.start)}–${C.fmtTime(t.block.end)} `, h('button', { type: 'button', class: 'btn ghost', onclick: () => { set({ block: null }, 'unplanned'); repaintSheet(); } }, 'Remove from plan')));
    /* history */
    const hl = h('ul', { class: 'mini' });
    for (const x of t.history.slice().reverse()) hl.appendChild(h('li', {}, h('span', {}, `${x.a}${x.d ? ': ' + x.d : ''}`, h('small', { text: new Date(x.t).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) }))));
    b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'History', h('span', { class: 'n', text: String(t.history.length) })), t.history.length ? hl : h('p', { class: 'hint', text: 'Changes are listed here (the last 20).' })));
    b.appendChild(h('div', { class: 'sh-foot' },
      btn('Duplicate', () => { const c = C.normTask({ ...t, id: '', done: false, doneAt: 0, created: T.ms, history: [], block: null }); C.hist(c, 'created', 'copy', T.ms); A.tasks.push(c); commit('Duplicated'); closeSheet(); }),
      btn('Delete', () => { const undo = snap(); A.tasks = A.tasks.filter((x) => x.id !== t.id); for (const x of A.tasks) x.deps = x.deps.filter((d) => d !== t.id); closeSheet(); commit('Deleted', undo); }, 'danger')));
  });
}

/* ------------------------------------------------------------------ WEEKLY COMMAND builders (Executive Monochrome, wc.css; contract: WC_UI.md) */
/** an icon with the wc-ico class ('sm' | 'lg' | 'xl' sizes) */
export function ico(name, size) { const s = icon(name); s.setAttribute('class', 'wc-ico' + (size ? ' ' + size : '')); return s; }
/** a panel: o = { icon, title, q ('(This Week)'), go (fn | '#route'), goLabel, side (node or text), add (fn), addLabel, cls, id, label }.
 *  Returns the <section>; append the body to it. */
export function wcPanel(o) {
  const p = o || {}, ph = h('div', { class: 'wc-ph' });
  if (p.icon) ph.appendChild(ico(p.icon));
  ph.appendChild(h('h3', { 'aria-level': '2' }, h('span', { class: 'tt', text: p.title || '' }), p.q ? h('span', { class: 'q', text: ' ' + p.q }) : null));   // .q drops whole when the column is narrow (wc.css)
  if (p.side != null) ph.appendChild(typeof p.side === 'string' ? h('span', { class: 'side', text: p.side }) : p.side);
  if (p.add) ph.appendChild(h('button', { type: 'button', class: 'add', 'aria-label': p.addLabel || 'Add', title: p.addLabel || 'Add', onclick: p.add }, ico('plus')));
  if (p.go) {
    const lbl = p.goLabel || 'Open ' + (p.title || '');
    ph.appendChild(typeof p.go === 'string' ? h('a', { class: 'go', href: p.go, 'aria-label': lbl, title: lbl }, ico('chev-r')) : h('button', { type: 'button', class: 'go', 'aria-label': lbl, title: lbl, onclick: p.go }, ico('chev-r')));
  }
  return h('section', { class: 'wc-panel' + (p.cls ? ' ' + p.cls : ''), id: p.id || null, 'aria-label': p.label || p.title || null }, ph);
}
const calmMotion = () => { try { return document.documentElement.classList.contains('oly-off') || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return true; } };
/** a clear checkbox button (aria-pressed); opts: { round, blue, disabled }. Ticking it (day-1218-planner) is a quiet moment: the box fills
 *  with a small spring, the tick draws itself, a soft ring opens and the row's name strikes through; the redraw waits 260 ms for it (the
 *  save does not). Un-ticking and Reduce Motion are instant. If nothing redraws (the action was refused), the box goes back. */
export function wcCheck(on, label, onclick, opts) {
  const o = opts || {};
  const b = h('button', { type: 'button', class: 'wc-check' + (on ? ' on' : '') + (o.round ? ' round' : '') + (o.blue ? ' blue' : ''), 'aria-pressed': String(!!on), 'aria-label': label, title: label, disabled: !!o.disabled,
    onclick: (e) => {
      if (b.dataset.busy) return;
      if (!on && !calmMotion()) {
        b.dataset.busy = '1'; b.classList.add('on', 'tk');
        const row = b.closest('.wc-row'); if (row) row.classList.add('tk-row');
        holdRender(260);
        setTimeout(() => { if (b.isConnected) { b.classList.remove('on', 'tk'); delete b.dataset.busy; if (row) row.classList.remove('tk-row'); } }, 900);
      }
      if (typeof onclick === 'function') onclick(e);
    } }, h('i', {}, icon('check')));
  const path = b.querySelector('path'); if (path) path.setAttribute('pathLength', '1');
  return b;
}
/** a numbered badge: 1 black (on), others light grey; with onclick it is a 44 px button (ok = done, green) */
export function wcNum(n, on, onclick, label, ok) {
  if (!onclick) return h('span', { class: 'wc-num' + (on ? ' on' : ''), 'aria-hidden': 'true', text: String(n) });
  return h('button', { type: 'button', class: 'wc-num' + (on ? ' on' : '') + (ok ? ' ok' : ''), 'aria-pressed': String(!!ok), 'aria-label': label || `Priority ${n}`, title: label || `Priority ${n}`, onclick }, h('span', { text: ok ? '✓' : String(n) }));
}
/** a compact progress bar (tone: '' blue | 'green' | 'amber' | 'red' | 'black') */
export function wcBar(pct, label, tone) {
  const v = Math.max(0, Math.min(100, Math.round(pct || 0))), i = h('i');
  i.style.width = v + '%';
  return h('div', { class: 'wc-bar' + (tone ? ' ' + tone : ''), role: 'progressbar', 'aria-label': label || 'progress', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(v) }, i);
}
/** '2 of 3 completed ........ 67%' + its bar */
export function wcProg(done, total, word, tone) {
  const pct = total ? Math.round((done / total) * 100) : 0;
  return [h('div', { class: 'wc-prog' }, h('span', { text: `${done} of ${total} ${word || 'completed'}` }), h('b', { text: pct + '%' })), wcBar(pct, `${done} of ${total} ${word || 'completed'}`, tone)];
}
export const wcChip = (text, tone) => h('span', { class: 'wc-chip' + (tone ? ' ' + tone : ''), text });
export const wcMeta = (...kids) => h('span', { class: 'wc-meta' }, ...kids);
/** a black primary button (cls 'soft' | 'ghost' | 'danger' | 'sm'), optional leading icon */
export const wcBtn = (label, onclick, cls, iconName, extra) => h('button', { type: 'button', class: 'wc-btn' + (cls ? ' ' + cls : ''), onclick, ...(extra || {}) }, iconName ? icon(iconName) : null, label);
/** an honest empty state with its add button: text, button label, onclick (button optional) */
export function wcEmpty(text, label, onclick, extra) {
  return h('div', { class: 'wc-empty' }, h('p', { text }), label && onclick ? wcBtn(label, onclick, 'soft', 'plus') : null, extra || null);
}
/** the footer link of a panel ('All tasks (12) ›') */
export const wcMore = (label, onclick) => h('button', { type: 'button', class: 'wc-more', onclick }, label);   // no arrow after link text (house rules 12-17)
/** sub-tabs like reference 05 (Overview Projects Goals ...): opts [[value, label]], the selected one black + a thin blue underline */
export function wcTabs(opts, value, onpick, label) {
  return h('div', { class: 'wc-tabs', role: 'group', 'aria-label': label || 'Sections' }, opts.map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(String(v) === String(value)), onclick: () => onpick(v) }, l)));
}
/** the 7-day strip: days ['YYYY-MM-DD' x7], sel (selected day), onpick(day), marks(day) -> { ev: bool, dl: '' | 'soon' | 'late' } */
export function wcStrip(days, sel, onpick, marks, today) {
  const T = today || now().day;
  return h('div', { class: 'wc-strip', role: 'group', 'aria-label': 'Days of the week' }, days.map((d) => {
    const m = (marks && marks(d)) || {}, bits = [C.dayLong(d)];
    if (m.ev) bits.push('has appointments'); if (m.dl) bits.push(m.dl === 'late' ? 'a deadline passed' : 'a deadline');
    return h('button', { type: 'button', class: d === T ? 'today' : '', 'aria-pressed': String(d === sel), 'aria-label': bits.join(', '), onclick: () => onpick(d) },
      h('span', { class: 'wd', text: C.WD[C.dow(d)] }), h('span', { class: 'dn', text: String(Number(d.slice(8))) }),
      m.ev ? h('i', { class: 'ev', 'aria-hidden': 'true' }) : null, m.dl ? h('i', { class: 'dl' + (m.dl === 'late' ? ' late' : ''), 'aria-hidden': 'true' }) : null);
  }));
}
/** the category of an event / item -> its icon (monochrome) and colour token */
export const CAT_ICON = { work: 'laptop', business: 'briefcase', personal: 'leaf', fitness: 'dumbbell', trading: 'chart', appointments: 'calendar', meetings: 'people', focus: 'laptop',
  research: 'search', travel: 'plane', breaks: 'coffee', sleep: 'bed', economic: 'warn', deadlines: 'flag', fixed: 'clock', task: 'checkbox', block: 'layers' };
export const catColor = (x) => `var(--c-${(x && (x.color || x.cal)) || 'appointments'})`;
/** where / what an appointment is: 'Online' (a link or a call word) with the video icon, a place with the pin, else its category */
export function whereOf(x) {
  const loc = String((x && x.loc) || '').trim();
  if (loc && /^(https?:|www\.)|\b(online|zoom|meet|teams|video|call|webex|facetime|skype)\b/i.test(loc)) return { icon: 'video', text: /^(https?:|www\.)/i.test(loc) ? 'Online' : loc.slice(0, 60) };
  if (loc) return { icon: 'pin', text: loc.slice(0, 60) };
  const cal = C.CALS.find((c) => c.id === (x && x.cal));
  return { icon: CAT_ICON[(x && x.kind === 'task') ? 'task' : (x && x.cal)] || 'calendar', text: x && x.kind === 'econ' ? 'High-impact news' : x && x.kind === 'k7' ? 'MFFU 7-day rule (PC report)' : x && x.kind === 'task' ? 'Task' : x && x.kind === 'block' ? 'Planned block' : cal ? cal.label : '' };
}
/** a text sheet: fields [{ k, label, value, rows, max, placeholder }] -> onsave(values) */
export function textSheet(title, fields, onsave, opts) {
  const o = opts || {};
  sheet(title, (b) => {
    const els = {};
    if (o.lead) b.appendChild(h('p', { class: 'lead', text: o.lead }));
    for (const f of fields) {
      const el = f.rows ? h('textarea', { rows: String(f.rows), maxlength: String(f.max || 1500), value: f.value || '', placeholder: f.placeholder || '', 'aria-label': f.label })
        : f.type === 'date' ? h('input', { type: 'date', value: f.value || '', 'aria-label': f.label })
        : f.options ? select(f.options, f.value || '', null, { 'aria-label': f.label })
        : h('input', { type: 'text', maxlength: String(f.max || 160), value: f.value || '', placeholder: f.placeholder || '', 'aria-label': f.label, enterkeyhint: 'done' });
      els[f.k] = el; b.appendChild(field(f.label, el));
    }
    const go = () => { const v = {}; for (const f of fields) v[f.k] = els[f.k].value; if (onsave(v) !== false) closeSheet(); };
    for (const f of fields) if (!f.rows && !f.options && f.type !== 'date') els[f.k].addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); go(); } });
    b.appendChild(h('div', { class: 'sh-foot' }, btn(o.saveLabel || 'Save', go, 'pri'), o.extra || null));
    setTimeout(() => { const first = fields.length && els[fields[0].k]; if (first && !o.noFocus) try { first.focus(); } catch (e) { /* ok */ } }, 80);
  });
}
