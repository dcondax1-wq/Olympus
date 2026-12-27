/* PROJECT MOMENTUM planner core (PROJECT ASCEND section 4, 2026-12-09). Pure functions: no DOM, no storage, no network (node tests import them).
 *
 * STORAGE (this phone only; planner.js wraps every access in try/catch):
 *   ren.planner.tasks   the ONE task list, an array. Home (renaissance/home2.js) reads it: text, done, due, status, prio.
 *                       The first planner's items { text, done } stay valid: normTask() fills the new fields around them.
 *   ren.planner.v2      everything else: { kind, v, events, goals, projects, habits, habitLog, focus, reviews, notes, filters, dayFocus,
 *                       prefs, timer, migrated, updated, weeks, days, wins, waiting }.
 *                       WEEKLY COMMAND (2026-12-14): weeks { 'Monday': { priorities[3] {text, done}, review {done, problems, next}, habitsShown[] | null } },
 *                       days { day: { focus, top3[3] {text, done, task} } } (dayFocus copied in, never removed), wins [{ id, day, text, kind, source }],
 *                       waiting [{ id, text, who, since, due, done, doneAt }].
 *   ren.planner.backup  the previous copy, written before an import replaces anything.
 *   planner.agora.v2    the OLD planner's plan (planner/plannercore.js): read once by migrateAgora(), never changed or deleted.
 * Days are the phone's local calendar days 'YYYY-MM-DD'; times 'HH:MM' local. The bot's economic calendar is New York time: etToLocal().
 * Nothing here invents an entry: blank() is empty, and every suggestion is a rule over the owner's own entries with its reason. */

export const TASKS_KEY = 'ren.planner.tasks';
export const KEY = 'ren.planner.v2';
export const BACKUP_KEY = 'ren.planner.backup';
/** the small summary of New York's today other Olympus pages read (JARVIS jarvis/data.js plannerDayOf + answers, gate/gate.js, hub/hub.js,
 *  olympus/hub-status.js); the same shape the old planner/ app writes (planner/plannercore.js todaySummary). Night 12-17. */
export const TODAY_KEY = 'planner.today.v1';
export const OLD_KEY = 'planner.agora.v2';
export const KIND = 'olympus-planner';
export const V = 2;
export const MAX = { tasks: 2000, text: 200, note: 2000, events: 1000, goals: 120, projects: 60, habits: 30, focus: 1500, reviews: 800, notes: 800, check: 40, tags: 8, hist: 20, filters: 20, weeks: 104, days: 400, wins: 500, waiting: 300 };

export const DEPTS = [['trading', 'Trading'], ['mercury', 'Mercury'], ['business', 'Business'], ['money', 'Money'], ['work', 'Work'], ['personal', 'Personal'], ['fitness', 'Fitness']];
export const STATUSES = [['inbox', 'Inbox'], ['', 'Active'], ['today', 'Today'], ['someday', 'Someday'], ['waiting', 'Waiting']];
export const PRIOS = [[1, 'P1', 'Highest'], [2, 'P2', 'High'], [3, 'P3', 'Medium'], [0, 'None', 'No priority']];
export const ENERGY = [['', 'Any'], ['high', 'High focus'], ['med', 'Medium'], ['low', 'Low energy']];
export const CALS = [
  { id: 'work', label: 'Work', own: true }, { id: 'business', label: 'Business', own: true }, { id: 'personal', label: 'Personal', own: true },
  { id: 'fitness', label: 'Gym / fitness', own: true }, { id: 'trading', label: 'Trading', own: true },
  /* Weekly Command categories (2026-12-14): the day's timeline supports every kind of block */
  { id: 'appointments', label: 'Appointments', own: true }, { id: 'meetings', label: 'Meetings', own: true }, { id: 'focus', label: 'Focus / deep work', own: true },
  { id: 'research', label: 'Research', own: true }, { id: 'travel', label: 'Travel', own: true }, { id: 'breaks', label: 'Breaks', own: true },
  { id: 'sleep', label: 'Sleep / recovery', own: true },
  { id: 'google', label: 'Google', own: false }, { id: 'economic', label: 'Economic news', own: false }, { id: 'deadlines', label: 'Deadlines', own: false },
];
export const REPEATS = [['none', 'Does not repeat'], ['daily', 'Every day'], ['weekdays', 'Every weekday'], ['weekly', 'Every week'], ['biweekly', 'Every 2 weeks'], ['monthly', 'Every month'], ['yearly', 'Every year']];
export const REMINDS = [[0, 'No reminder'], [5, '5 min before'], [10, '10 min before'], [15, '15 min before'], [30, '30 min before'], [60, '1 hour before'], [1440, '1 day before']];
export const LEVELS = [['vision', 'Vision'], ['year', 'Annual'], ['quarter', 'Quarterly'], ['month', 'Monthly'], ['week', 'Weekly'], ['day', 'Daily']];
export const METRICS = [['auto', 'Automatic (sub-goals, tasks, milestones)'], ['tasks', 'Linked tasks done'], ['number', 'A number I update'], ['manual', 'Percent I set'],
  ['money', 'A savings goal in Money'], ['payouts', 'Real payouts received'], ['acct:lit', 'Zlarior 50K eval profit'], ['acct:atlas', 'ATLAS first payout']];
export const PROJECT_STATUS = [['active', 'Active'], ['paused', 'Paused'], ['done', 'Done'], ['archived', 'Archived']];
export const PROMPTS = {
  morning: [['focus', 'One word or line for today'], ['top', 'What would make today a win?'], ['energy', 'Energy right now (low, ok, high) and why'], ['risk', 'What could get in the way?']],
  evening: [['wins', 'What went well today?'], ['miss', "What didn't happen, and why?"], ['lesson', 'One lesson for tomorrow'], ['first', "Tomorrow's first task"]],
  weekly: [['done', 'The work that really moved this week'], ['loops', 'Open loops to close or drop'], ['next', 'Next week: the three outcomes that matter'], ['goals', 'Goals: on track, behind, change?']],
  daily: [['well', 'What went well today?'], ['improve', 'What could be improved?'], ['tomorrow', 'Key focus for tomorrow?']],
};
export const WIN_KINDS = [['milestone', 'Milestone'], ['payout', 'Payout'], ['business', 'Business'], ['money', 'Savings / money'], ['research', 'Research'], ['infra', 'Infrastructure'], ['other', 'Other']];

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const pad = (n) => String(n).padStart(2, '0');
export const clip = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const clipMulti = (s, n) => String(s == null ? '' : s).replace(/\r/g, '').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, '').slice(0, n);
const intIn = (v, lo, hi) => { const n = typeof v === 'string' && v.trim() !== '' ? Number(v) : v; return typeof n === 'number' && Number.isFinite(n) ? Math.max(lo, Math.min(hi, Math.round(n))) : null; };
const usdIn = (v) => { const n = typeof v === 'string' ? Number(v.replace(/[$,\s]/g, '')) : v; return typeof n === 'number' && Number.isFinite(n) && n >= 0 ? Math.round(n * 100) / 100 : null; };
const idOk = (s) => clip(s, 40).replace(/[^\w-]/g, '');
let seq = 0;
export const newId = (pre) => `${pre}${Date.now().toString(36)}${(seq++).toString(36)}`;

/* ------------------------------------------------------------------ days and times (the phone's local calendar) */
const DAY_RE = /^\d{4}-\d{2}-\d{2}$/;
const HM_RE = /^([01]\d|2[0-3]):[0-5]\d$/;
export const hmOk = (s) => typeof s === 'string' && HM_RE.test(s);
export function validDay(s) {
  if (typeof s !== 'string' || !DAY_RE.test(s)) return false;
  const [y, m, d] = s.split('-').map(Number), t = new Date(Date.UTC(y, m - 1, d));
  return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d;
}
export const dayOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export function nowOf(d) { return { day: dayOf(d), min: d.getHours() * 60 + d.getMinutes() }; }
export function addDays(day, n) { const [y, m, d] = day.split('-').map(Number), t = new Date(Date.UTC(y, m - 1, d + n)); return `${t.getUTCFullYear()}-${pad(t.getUTCMonth() + 1)}-${pad(t.getUTCDate())}`; }
export function daysBetween(a, b) { const [y1, m1, d1] = a.split('-').map(Number), [y2, m2, d2] = b.split('-').map(Number); return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 864e5); }
export function dow(day) { const [y, m, d] = day.split('-').map(Number); return new Date(Date.UTC(y, m - 1, d)).getUTCDay(); }
export function weekStart(day) { const w = dow(day); return addDays(day, w === 0 ? -6 : 1 - w); }
export const daysInMonth = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();
/** the same day-of-month n months later (dom = the anchor day, clamped to the month's length: Jan 31 + 1 month = Feb 28) */
export function addMonths(day, n, dom) {
  const [y, m, d] = day.split('-').map(Number), t = y * 12 + (m - 1) + n, ny = Math.floor(t / 12), nm = (t % 12) + 1;
  return `${ny}-${pad(nm)}-${pad(Math.min(dom || d, daysInMonth(ny, nm)))}`;
}
export const toMin = (hm) => (hmOk(hm) ? Number(hm.slice(0, 2)) * 60 + Number(hm.slice(3)) : null);
export const toHm = (n) => { const m = ((Math.round(n) % 1440) + 1440) % 1440; return `${pad(Math.floor(m / 60))}:${pad(m % 60)}`; };
export function fmtTime(hm) { if (!hmOk(hm)) return ''; const h = Number(hm.slice(0, 2)), m = hm.slice(3); return `${h % 12 || 12}:${m} ${h < 12 ? 'AM' : 'PM'}`; }
export function fmtDur(min) {
  const m = Math.round(num(min) || 0); if (m <= 0) return '0 min';
  if (m < 60) return `${m} min`; const h = Math.floor(m / 60), r = m % 60; return r ? `${h} h ${r} min` : `${h} h`;
}
export function fmtDurS(min) { const m = Math.round(num(min) || 0); if (m < 60) return `${m}m`; const h = Math.floor(m / 60), r = m % 60; return r ? `${h}h ${r}m` : `${h}h`; }
export const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
export const WDL = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
export const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const MONL = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export function dayShort(day) { const [, m, d] = day.split('-').map(Number); return `${WD[dow(day)]} ${MON[m - 1]} ${d}`; }   // US order, as the rest of Olympus: 'Fri Dec 11'
export function dayLong(day) { const [, m, d] = day.split('-').map(Number); return `${WDL[dow(day)]}, ${MONL[m - 1]} ${d}`; }
/** 'Today' / 'Tomorrow' / 'Yesterday' / 'Fri 12 Dec' */
export function dayWord(day, today) {
  if (!validDay(day)) return ''; const k = daysBetween(today, day);
  return k === 0 ? 'Today' : k === 1 ? 'Tomorrow' : k === -1 ? 'Yesterday' : dayShort(day);
}
/** the same inside a sentence: 'overdue since yesterday', 'due Fri Dec 11' */
export const dayWordLc = (day, today) => { const w = dayWord(day, today); return /^(Today|Tomorrow|Yesterday)$/.test(w) ? w.toLowerCase() : w; };
/* New York wall-clock time -> the phone's local day and time (the US daylight rule, no Intl: the same on every phone) */
function nthSunday(y, m0, n) { const dw = new Date(Date.UTC(y, m0, 1)).getUTCDay(); return 1 + ((7 - dw) % 7) + (n - 1) * 7; }
function etOffsetMin(ms) { const y = new Date(ms).getUTCFullYear(), a = Date.UTC(y, 2, nthSunday(y, 2, 2), 7), b = Date.UTC(y, 10, nthSunday(y, 10, 1), 6); return ms >= a && ms < b ? -240 : -300; }
export function etEpoch(day, hhmm) {
  const [y, m, d] = day.split('-').map(Number), mins = toMin(hhmm) || 0, wall = Date.UTC(y, m - 1, d, Math.floor(mins / 60), mins % 60);
  const edt = wall + 240 * 60000; return etOffsetMin(edt) === -240 ? edt : wall + 300 * 60000;
}
export function etToLocal(day, hhmm) { const t = new Date(etEpoch(day, hhmm)); return { day: dayOf(t), time: `${pad(t.getHours())}:${pad(t.getMinutes())}` }; }

/* ------------------------------------------------------------------ the bots' trading windows (Today's Time blocks, night 12-17; read-only, pure) */
/** the 50K bot's usual entry hours and the NQ cash session, New York time, weekdays (engine/live_board.py LIT_WINDOW; renaissance/twowords.js) */
export const LIT_HOURS = ['02:00', '15:30'];
export const CASH_HOURS = ['09:30', '16:00'];
/** a PC report window line -> { open, wd ('mon'..'sun' | ''), a, z (New York 'HH:MM') } | null:
 *  'next entry window Thu 02:00-15:30 ET' | 'entry window open until 15:30 ET' | 'open now, closes 15:30 ET'; anything else -> null.
 *  A window that ends at 24:00 ends at 23:59. */
export function parseWindow(text) {
  const s = String(text || ''), hm = (h, m) => (Number(h) >= 24 ? '23:59' : `${String(h).padStart(2, '0')}:${m}`);
  let m = /(?:open until|closes)\s+(\d{1,2}):(\d{2})\s*ET/i.exec(s);
  if (m) return { open: true, wd: '', a: '', z: hm(m[1], m[2]) };
  m = /\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\.?\s+(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})\s*ET/i.exec(s);
  if (m) return { open: false, wd: m[1].slice(0, 3).toLowerCase(), a: hm(m[2], m[3]), z: hm(m[4], m[5]) };
  return null;
}
/** New York's date and minute at an instant (ms) */
let ET_FMT = null;   // one formatter for the page: building it is the slow part
export function etAt(ms) {
  try {
    const p = (ET_FMT = ET_FMT || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })).formatToParts(new Date(ms));
    const g = (k) => (p.find((x) => x.type === k) || {}).value, date = `${g('year')}-${g('month')}-${g('day')}`;
    if (validDay(date)) return { date, min: (Number(g('hour')) % 24) * 60 + Number(g('minute')) };
  } catch (e) { /* no Intl time zones: below */ }
  const d = new Date(ms); return { date: dayOf(d), min: d.getHours() * 60 + d.getMinutes() };
}
/** the New York date of a local day (New York's date at the phone's local noon) */
export function etDayOf(day) { const [y, m, d] = day.split('-').map(Number); return etAt(new Date(y, m - 1, d, 12, 0).getTime()).date; }
/** the bots' rows on a local day for Today's Time blocks; one row per bot: the window on now, else the next one that day, else the last one.
 *  cards = the live model's { lit, atlas } (each .window = { open, text }; pass null when the PC report is old) ; today / nowMin = the phone's
 *  day and minute; name = the 50K bot's display name. Never the hidden bot. Works in real instants, so a phone west of New York sees the
 *  window that starts the evening before (a window crossing the phone's midnight carries aOff -1 / zOff +1).
 *  The 50K bot: its usual hours on New York weekdays; the PC report's line only for the one date it names (an open window: today's end;
 *  'next ... Fri': that Friday's hours, and no window on the weekdays before it, a holiday, unless today's already passed). ATLAS: only from
 *  the report (its members' hours change); with no ATLAS window on the day it says 'Done for today' (next window the next trading day) or
 *  'Not today'. The NQ cash session last. -> { weekend, rows: [{ name, a, z, aOff, zOff, state 'now'|'later'|'done'|'off', src, note, market }] } */
export function botWindows(cards, day, today, nowMin, name) {
  if (!validDay(day) || !validDay(today)) return { weekend: false, rows: [] };
  const lms = (d, min) => { const [y, m, dd] = d.split('-').map(Number); return new Date(y, m - 1, dd, Math.floor(min / 60), min % 60).getTime(); };
  const D0 = lms(day, 0), D1 = lms(addDays(day, 1), 0), NOW = lms(today, num(nowMin) || 0), et = etAt(NOW), etNow = et.date;
  const wk = (d) => { const w = dow(d); return w >= 1 && w <= 5; };
  const nextTrading = (d) => { let x = addDays(d, 1); while (!wk(x)) x = addDays(x, 1); return x; };
  const dateOf = (wd) => { for (let k = 0; k < 7; k++) { const x = addDays(etNow, k); if (WD[dow(x)].toLowerCase() === wd) return x; } return ''; };
  const win = (k) => { const c = cards && typeof cards === 'object' ? cards[k] : null; return c && c.window && typeof c.window === 'object' ? parseWindow(c.window.text) : null; };
  const span = (X, a, z, src, extra) => ({ s: a ? etEpoch(X, a) : -Infinity, e: etEpoch(X, z), src, ...(extra || {}) });
  const local = (ms) => { const d = new Date(ms); return { day: dayOf(d), time: `${pad(d.getHours())}:${pad(d.getMinutes())}` }; };
  const cands = [-1, 0, 1].map((k) => addDays(etDayOf(day), k));
  /* one row per bot: on now, else the next one that day, else the last one that ended */
  const pick = (list) => {
    const on = list.filter((w) => w.e > D0 && w.s < D1);
    return on.find((w) => NOW >= w.s && NOW < w.e && !w.over) || on.filter((w) => w.s > NOW).sort((x, y) => x.s - y.s)[0] || on.filter((w) => w.e <= NOW || w.over).sort((x, y) => y.e - x.e)[0] || null;
  };
  const rows = [];
  const push = (nm, w, market) => {
    if (!w) return;
    const A1 = Number.isFinite(w.s) ? local(w.s) : null, Z1 = local(w.e);
    const state = w.over || NOW >= w.e ? 'done' : NOW >= w.s ? 'now' : 'later';
    rows.push({ name: nm, a: A1 ? A1.time : '', z: Z1.time, aOff: A1 && A1.day < day ? -1 : 0, zOff: Z1.day > day ? 1 : 0, state, src: w.src, note: '', market: !!market });
  };
  /* the 50K bot */
  const lw = win('lit'), R = lw && lw.wd ? dateOf(lw.wd) : '', lit = [];
  let litNone = '';
  for (const X of cands) {
    if (!wk(X)) continue;
    if (lw && lw.open && X === etNow) lit.push(span(X, LIT_HOURS[0], lw.z, 'PC report'));
    else if (R && X === R) lit.push(span(X, lw.a, lw.z, 'PC report'));
    else if (R && X >= etNow && X < R) {
      if (X === etNow && et.min >= toMin(LIT_HOURS[0])) lit.push(span(X, LIT_HOURS[0], LIT_HOURS[1], 'PC report', { over: true }));   // today's window has passed
      else if (X === etDayOf(day)) litNone = X;   // the report's next window is later: none on this date (a holiday)
    } else lit.push(span(X, LIT_HOURS[0], LIT_HOURS[1], 'usual hours'));
  }
  const lp = pick(lit);
  if (lp) push(name || 'The 50K bot', lp);
  else if (litNone) rows.push({ name: name || 'The 50K bot', a: '', z: '', aOff: 0, zOff: 0, state: 'off', src: 'PC report', note: 'No entry window on this day', market: false });
  /* ATLAS */
  const aw = win('atlas'), atl = [];
  if (aw) for (const X of cands) {
    if (!wk(X)) continue;
    if (aw.open && X === etNow) atl.push(span(X, '', aw.z, 'PC report'));
    else if (!aw.open && aw.wd && X === dateOf(aw.wd)) atl.push(span(X, aw.a, aw.z, 'PC report'));
  }
  const ap = pick(atl);
  if (ap) push('ATLAS', ap);
  else if (aw && !aw.open && aw.wd && day === today && wk(etNow)) {
    const Rn = dateOf(aw.wd), a1 = Rn ? local(etEpoch(Rn, aw.a)) : null, z1 = Rn ? local(etEpoch(Rn, aw.z)) : null;
    if (Rn) {
      const when = `${WD[dow(a1.day)]} ${fmtTime(a1.time)} – ${fmtTime(z1.time)}`, done = Rn === nextTrading(etNow);
      rows.push({ name: 'ATLAS', a: '', z: '', aOff: 0, zOff: 0, state: done ? 'done' : 'off', src: 'PC report', note: `${done ? 'Done for today' : 'Not today'}. Next window ${when}`, market: false });
    }
  }
  /* the NQ cash session */
  const cash = cands.filter(wk).map((X) => span(X, CASH_HOURS[0], CASH_HOURS[1], 'regular hours, holidays not checked'));
  push('NQ market (cash session)', pick(cash), true);
  const weekend = !rows.some((r) => r.state !== 'off') && !wk(etDayOf(day));
  return weekend ? { weekend: true, rows: [] } : { weekend: false, rows };
}
/* ------------------------------------------------------------------ planner.today.v1: New York's today for the other Olympus pages (night 12-17) */
/** the bot's day marks, New York time, weekdays (the old planner's MARKS: the same titles and times the readers know) */
export const DAY_MARKS = [['Entries open', '02:00'], ['Last entry', '15:30'], ['Bot flat', '15:55'], ['MFFU flat by', '16:10']];
/** { v: 1, day (New York's date), events: [{ title, start, end ('HH:MM' New York, '' when none), allDay }] (all-day first, then by start;
 *  on weekdays the 4 day marks sit in their time slots; max 40, the marks always kept), tasks: [{ title, due, done }] (today's, the ones finished today, then the open overdue; max 60), projects: [{ name, open, late }]
 *  (max 12), updated (ms) }. Events are his own (repeats expanded), moved to New York time, so a phone elsewhere still says New York's day. */
export function todaySummary(tasks, st, nowMs) {
  const T = Number.isFinite(nowMs) ? nowMs : Date.now(), et = etAt(T), day = et.date, w = dow(day), weekday = w >= 1 && w <= 5;
  const lms = (d, hm) => { const [y, m, dd] = d.split('-').map(Number), mins = toMin(hm) || 0; return new Date(y, m - 1, dd, Math.floor(mins / 60), mins % 60).getTime(); };
  const events = weekday ? DAY_MARKS.map(([title, start]) => ({ title, start, end: '', allDay: false })) : [];
  const own = [];
  const S0 = st && Array.isArray(st.events) ? st.events : [];
  for (const e of expand(S0, addDays(day, -1), addDays(day, 1))) {
    if (!e.start) { if (e.occ === day) own.push({ title: clip(e.title, 120), start: '', end: '', allDay: true }); continue; }
    const a = etAt(lms(e.occ, e.start)); if (a.date !== day) continue;
    const z = e.end ? etAt(lms(e.occ, e.end)) : null;
    own.push({ title: clip(e.title, 120), start: toHm(a.min), end: z && z.date === day ? toHm(z.min) : '', allDay: false });
  }
  /* one list by time (lead 12-17): all-day first, then everything by start, the day marks in their slots (so a reader's "next" is his real
     next thing); his events are cut first so the 4 marks always fit the 40 */
  const byTime = (x, y) => (x.allDay === y.allDay ? (x.start || '').localeCompare(y.start || '') : x.allDay ? -1 : 1);
  own.sort(byTime);
  const merged = own.slice(0, 40 - events.length).concat(events).map((e, i) => [e, i]);
  merged.sort((x, y) => byTime(x[0], y[0]) || (DAY_MARKS.some((m) => m[0] === x[0].title) ? -1 : 0) - (DAY_MARKS.some((m) => m[0] === y[0].title) ? -1 : 0) || x[1] - y[1]);
  const L = Array.isArray(tasks) ? tasks : [], ld = (ms) => (ms ? etAt(ms).date : '');
  const todays = L.filter((t) => isToday(t, day)), doneToday = L.filter((t) => t.done && t.status !== 'someday' && t.doneAt && ld(t.doneAt) === day), late = L.filter((t) => isOverdue(t, day));
  const seen = new Set(), tk = [];
  for (const t of [...todays.sort(sortTasks), ...doneToday, ...late.sort(sortTasks)]) { if (seen.has(t.id)) continue; seen.add(t.id); tk.push({ title: clip(t.text, 200), due: t.due || '', done: !!t.done }); }
  const P = st && Array.isArray(st.projects) ? st.projects : [];
  const projects = P.filter((p) => p.status !== 'archived' && p.status !== 'done').slice(0, 12).map((p) => {
    const mine = L.filter((t) => t.project === p.id && !t.done);
    return { name: clip(p.name, 120), open: mine.length, late: mine.filter((t) => isOverdue(t, day)).length };
  });
  return { v: 1, day, events: merged.map((x) => x[0]), tasks: tk.slice(0, 60), projects, updated: T };
}

/* ------------------------------------------------------------------ tasks: one store, backward compatible */
const cleanTags = (t) => {
  const out = [], src = Array.isArray(t) ? t : typeof t === 'string' ? t.split(/[\s,]+/) : [];
  for (const x of src) { const s = clip(x, 24).toLowerCase().replace(/^[#@]+/, '').replace(/[^\p{L}\p{N}_-]/gu, ''); if (s && !out.includes(s) && out.length < MAX.tags) out.push(s); }
  return out;
};
export function normRecur(r) {
  if (!isObj(r) || !['day', 'week', 'month', 'year'].includes(r.f)) return null;
  const o = { f: r.f, n: intIn(r.n, 1, 99) || 1 };
  if (r.f === 'week') o.wd = [...new Set(arr(r.wd).map((x) => intIn(x, 0, 6)).filter((x) => x != null))].sort();
  if ((r.f === 'month' || r.f === 'year') && intIn(r.dom, 1, 31)) o.dom = intIn(r.dom, 1, 31);
  return o;
}
export function recurWords(r) {
  if (!r) return '';
  const n = r.n || 1, every = (u) => (n === 1 ? `Every ${u}` : `Every ${n} ${u}s`);
  if (r.f === 'day') return every('day');
  if (r.f === 'week') {
    const wd = r.wd || []; if (wd.join() === '1,2,3,4,5' && n === 1) return 'Every weekday';
    return wd.length ? `${n === 1 ? 'Every' : `Every ${n} weeks on`} ${wd.map((i) => WD[i]).join(', ')}` : every('week');
  }
  return every(r.f);
}
/** the next due day strictly after `from` */
export function nextDue(r, from) {
  if (!r || !validDay(from)) return '';
  const n = r.n || 1;
  if (r.f === 'day') return addDays(from, n);
  if (r.f === 'week') {
    const wd = r.wd && r.wd.length ? r.wd : [dow(from)];
    for (let k = 1; k <= 7; k++) { const d = addDays(from, k); if (wd.includes(dow(d))) return n > 1 && weekStart(d) !== weekStart(from) ? addDays(d, 7 * (n - 1)) : d; }
  }
  if (r.f === 'month') return addMonths(from, n, r.dom);
  if (r.f === 'year') return addMonths(from, 12 * n, r.dom);
  return '';
}
/** the first due day on or after `today` */
export function firstDue(r, today) {
  if (!r) return today;
  if (r.f === 'week' && r.wd && r.wd.length && !r.wd.includes(dow(today))) return nextDue({ ...r, n: 1 }, today);
  if ((r.f === 'month' || r.f === 'year') && r.dom && r.dom !== Number(today.slice(8))) {
    const [y, m] = today.split('-').map(Number), here = `${y}-${pad(m)}-${pad(Math.min(r.dom, daysInMonth(y, m)))}`;
    return here >= today ? here : addMonths(here, 1, r.dom);
  }
  return today;
}
const normCheck = (c) => arr(c).filter((x) => isObj(x) && clip(x.text, 120)).slice(0, MAX.check).map((x, i) => ({ id: idOk(x.id) || `c${i + 1}`, text: clip(x.text, 120), done: x.done === true }));
function normBlock(b) {
  if (!isObj(b) || !validDay(b.day) || !hmOk(b.start) || !hmOk(b.end) || b.end <= b.start) return null;
  return { day: b.day, start: b.start, end: b.end };
}
/** a task in the one shape (anything odd is dropped or defaulted, never thrown on). Old { text, done } items keep working. */
export function normTask(t, used) {
  if (typeof t === 'string') t = { text: t };
  if (!isObj(t)) return null;
  const text = clip(t.text, MAX.text); if (!text) return null;
  let id = idOk(t.id); if (!id || (used && used.has(id))) id = newId('t'); if (used) used.add(id);
  const due = validDay(t.due) ? t.due : '';
  const status = ['inbox', 'today', 'someday', 'waiting', ''].includes(t.status) ? t.status : t.status == null && !due ? 'today' : '';
  return {
    id, text, done: t.done === true, doneAt: num(t.doneAt) || 0, created: num(t.created) || 0,
    due, time: due && hmOk(t.time) ? t.time : '', prio: [0, 1, 2, 3].includes(t.prio) ? t.prio : 0,
    dept: DEPTS.some((d) => d[0] === t.dept) ? t.dept : '', tags: cleanTags(t.tags), ctx: cleanTags(t.ctx),
    est: intIn(t.est, 1, 1440), actual: intIn(t.actual, 0, 1e5),
    project: idOk(t.project), goal: idOk(t.goal), deps: arr(t.deps).map(idOk).filter(Boolean).slice(0, 12),
    recur: normRecur(t.recur), checklist: normCheck(t.checklist), status, stage: t.stage === 'doing' ? 'doing' : 'todo',
    energy: ['high', 'med', 'low'].includes(t.energy) ? t.energy : '', note: clipMulti(t.note, MAX.note), waitFor: clip(t.waitFor, 80),
    block: normBlock(t.block), top: validDay(t.top) ? t.top : '', prev: idOk(t.prev),
    history: arr(t.history).filter((h) => isObj(h) && num(h.t)).slice(-MAX.hist).map((h) => ({ t: h.t, a: clip(h.a, 16), d: clip(h.d, 80) })),
  };
}
export function normTasks(list) {
  const used = new Set(), out = [];
  for (const t of arr(list)) { const n = normTask(t, used); if (n) out.push(n); }
  const ids = new Set(out.map((t) => t.id));
  for (const t of out) t.deps = t.deps.filter((d) => d !== t.id && ids.has(d));
  if (out.length > MAX.tasks) {   // over the cap: the oldest finished tasks go first, open ones are kept
    const drop = out.filter((t) => t.done).sort((a, b) => a.doneAt - b.doneAt).slice(0, out.length - MAX.tasks).map((t) => t.id);
    const dropS = new Set(drop); return out.filter((t) => !dropS.has(t.id)).slice(-MAX.tasks);
  }
  return out;
}
export function hist(t, a, d, nowMs) { t.history.push({ t: nowMs, a, d: clip(d, 80) }); if (t.history.length > MAX.hist) t.history.splice(0, t.history.length - MAX.hist); }
export const byIdMap = (tasks) => new Map(tasks.map((t) => [t.id, t]));
/** the open tasks this one waits on (its dependencies not done yet) */
export function blockers(t, byId) { return t.deps.map((d) => byId.get(d)).filter((x) => x && !x.done); }

/** a new task from the quick-add parse (or a plain { text }) */
export function makeTask(p, nowMs) {
  const t = normTask({ ...p, id: newId('t'), created: nowMs, status: p.status != null ? p.status : p.due ? '' : 'inbox' });
  if (t) hist(t, 'created', '', nowMs);
  return t;
}
/** before 4 AM a tick of yesterday's task still belongs to yesterday (plx/reviewcore.js closes the day the same way) */
export const lateTick = (due, ms) => { const d = new Date(ms); return !!due && d.getHours() < 4 && due < dayOf(d); };
/** done: records when; a repeating task leaves its done copy in the history and gets its next date (never in the past) */
export function complete(tasks, id, nowMs, today) {
  const t = tasks.find((x) => x.id === id); if (!t || t.done) return { task: t || null, next: null };
  t.done = true; t.doneAt = nowMs; t.stage = 'todo'; hist(t, 'done', '', nowMs);
  if (lateTick(t.due, nowMs)) today = addDays(dayOf(new Date(nowMs)), -1);   // ticked just after midnight: that was yesterday's, today's is still to come
  let next = null;
  if (t.recur) {
    let d = nextDue(t.recur, t.due || today), guard = 0;
    while (d && d <= today && guard++ < 800) d = nextDue(t.recur, d);
    if (d) {
      next = normTask({ ...t, id: newId('t'), done: false, doneAt: 0, created: nowMs, due: d, block: null, top: '', actual: null, history: [],
        checklist: t.checklist.map((c) => ({ ...c, done: false })), status: '', prev: t.id });
      hist(next, 'repeat', `from ${t.due || today}`, nowMs);
      tasks.push(next);
    }
  }
  return { task: t, next };
}
/** not done after all. A repeat's next date, made by the tick, goes away again (else the task would stand there twice); when he already worked on that one
 *  (moved, planned, ticked, edited), it stays and carries the repeat alone */
export function reopen(tasks, id, nowMs) {
  const t = tasks.find((x) => x.id === id); if (!t || !t.done) return t;
  t.done = false; t.doneAt = 0; hist(t, 'reopened', '', nowMs);
  const k = t.recur ? tasks.findIndex((x) => x.prev === id) : -1;
  if (k >= 0) { if (!tasks[k].done && tasks[k].history.length <= 1) tasks.splice(k, 1); else t.recur = null; }
  return t;
}
/** move tasks to a day ('' = no date); a planned block is cleared, the old date kept in the history */
export function moveTasks(tasks, ids, toDay, nowMs) {
  const S = new Set(ids); let n = 0;
  for (const t of tasks) {
    if (!S.has(t.id) || t.done) continue;
    const from = t.due || 'no date'; t.due = validDay(toDay) ? toDay : ''; if (!t.due) t.time = '';
    t.block = null; if (t.due && ['inbox', 'someday', 'today'].includes(t.status)) t.status = '';
    hist(t, 'moved', `${from} -> ${t.due || 'no date'}`, nowMs); n++;
  }
  return n;
}
export function setStatus(tasks, ids, status, nowMs) {
  const S = new Set(ids); let n = 0;
  for (const t of tasks) if (S.has(t.id) && !t.done) { const was = t.status || 'active'; t.status = status; if (status === 'someday' || status === 'inbox') { t.due = ''; t.time = ''; t.block = null; } hist(t, 'status', `${was} -> ${status || 'active'}`, nowMs); n++; }
  return n;
}

/* ------------------------------------------------------------------ the task lists */
export function isOverdue(t, today) { return !t.done && !!t.due && t.due < today && t.status !== 'someday'; }
export function isToday(t, today) { return !t.done && (t.due === today || t.top === today || (t.status === 'today' && (!t.due || t.due <= today))) && !isOverdue(t, today) && t.status !== 'someday'; }
const PR = (t) => (t.prio || 4);
export function sortTasks(a, b) { return (a.due || '9999').localeCompare(b.due || '9999') || (a.time || '99').localeCompare(b.time || '99') || PR(a) - PR(b) || a.created - b.created; }
export function lists(tasks, today) {
  const tm = addDays(today, 1), open = tasks.filter((t) => !t.done), L = {};
  L.overdue = open.filter((t) => isOverdue(t, today)).sort(sortTasks);
  L.today = open.filter((t) => isToday(t, today)).sort(sortTasks);
  L.tomorrow = open.filter((t) => t.due === tm && t.status !== 'someday').sort(sortTasks);
  L.upcoming = open.filter((t) => t.due > tm && t.status !== 'someday').sort(sortTasks);
  L.inbox = open.filter((t) => t.status === 'inbox' && !t.due).sort(sortTasks);
  L.anytime = open.filter((t) => !t.due && t.status === '').sort(sortTasks);
  L.someday = open.filter((t) => t.status === 'someday').sort(sortTasks);
  L.waiting = open.filter((t) => t.status === 'waiting').sort(sortTasks);
  L.done = tasks.filter((t) => t.done).sort((a, b) => b.doneAt - a.doneAt);
  return L;
}
export const LISTS = [['inbox', 'Inbox'], ['today', 'Today'], ['tomorrow', 'Tomorrow'], ['upcoming', 'Upcoming'], ['overdue', 'Overdue'], ['anytime', 'Anytime'], ['someday', 'Someday'], ['waiting', 'Waiting'], ['done', 'Done']];

/** how much a task matters today (higher first): pinned, overdue, due today, priority, due soon, then oldest */
export function score(t, today) {
  let s = 0;
  if (t.top === today) s += 1000;
  if (t.due && t.due < today) s += 500 + Math.min(60, daysBetween(t.due, today));
  else if (t.due === today || (t.status === 'today' && !t.due)) s += 300;
  else if (t.due) s += Math.max(0, 7 - daysBetween(today, t.due)) * 10;
  s += [0, 200, 100, 50][t.prio] || 0;
  return s;
}
/** today's top 3: the ones he pinned, then suggestions (marked, with their reason) */
export function top3(tasks, today) {
  const byId = byIdMap(tasks), open = tasks.filter((t) => !t.done && t.status !== 'someday' && t.status !== 'waiting');
  const pinned = open.filter((t) => t.top === today).slice(0, 3);
  const pool = open.filter((t) => t.top !== today && !blockers(t, byId).length && (isOverdue(t, today) || isToday(t, today) || t.prio === 1))
    .sort((a, b) => score(b, today) - score(a, today) || a.created - b.created);
  const sug = pool.slice(0, Math.max(0, 3 - pinned.length)).map((t) => ({ t, why: reason(t, today) }));
  return { pinned, suggested: sug };
}
export function reason(t, today) {
  const bits = [];
  if (t.due && t.due < today) bits.push(`overdue since ${dayWordLc(t.due, today)}`);
  else if (t.due === today) bits.push(t.time ? `due today at ${fmtTime(t.time)}` : 'due today');
  else if (t.status === 'today') bits.push('you put it on today');
  else if (t.due) bits.push(`due ${dayWordLc(t.due, today)}`);
  if (t.prio) bits.push(`priority ${t.prio}`);
  return bits.join(' · ') || 'open task';
}

/* ------------------------------------------------------------------ search and saved filters: one query language
 * words match the text, notes, tags and checklist; #tag @context !1 due:today|tomorrow|overdue|week|none is:open|done|blocked|repeat|waiting|someday|inbox
 * dept:<id> proj:<id> goal:<id> */
export function query(tasks, q, today) {
  const toks = String(q || '').toLowerCase().split(/\s+/).filter(Boolean), byId = byIdMap(tasks);
  const wk = addDays(today, 7);
  const tests = toks.map((k) => {
    if (k.startsWith('#')) { const v = k.slice(1); return (t) => t.tags.includes(v) || t.dept === v; }
    if (k.startsWith('@')) { const v = k.slice(1); return (t) => t.ctx.includes(v); }
    if (/^!([0-3])$/.test(k)) { const v = Number(k.slice(1)); return (t) => t.prio === v; }
    const m = /^(due|is|dept|proj|goal):(.+)$/.exec(k);
    if (m) {
      const [, f, v] = m;
      if (f === 'due') return (t) => (v === 'today' ? t.due === today : v === 'tomorrow' ? t.due === addDays(today, 1) : v === 'overdue' ? isOverdue(t, today) : v === 'week' ? !!t.due && t.due >= today && t.due <= wk : v === 'none' ? !t.due : t.due === v);
      if (f === 'is') return (t) => (v === 'open' ? !t.done : v === 'done' ? t.done : v === 'blocked' ? blockers(t, byId).length > 0 : v === 'repeat' ? !!t.recur : v === 'doing' ? t.stage === 'doing' : t.status === v);
      if (f === 'dept') return (t) => t.dept === v;
      if (f === 'proj') return (t) => t.project === v;
      if (f === 'goal') return (t) => t.goal === v;
    }
    return (t) => (t.text + ' ' + t.note + ' ' + t.tags.join(' ') + ' ' + t.ctx.join(' ') + ' ' + t.checklist.map((c) => c.text).join(' ') + ' ' + t.waitFor).toLowerCase().includes(k);
  });
  const hasState = toks.some((k) => /^is:(done|open)$/.test(k));
  return tasks.filter((t) => (hasState || !t.done) && tests.every((f) => f(t))).sort(sortTasks);
}

/* ------------------------------------------------------------------ quick add: "call Joe tomorrow 3pm 30m #mercury !1" */
const WDRE = '(sun(?:day)?|mon(?:day)?|tue(?:s|sday)?|wed(?:nesday)?|thu(?:r|rs|rsday)?|fri(?:day)?|sat(?:urday)?)';
const MRE = '(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)';
const wdOf = (w) => ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'].indexOf(w.slice(0, 3).toLowerCase());
const monOf = (w) => ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'].indexOf(w.slice(0, 3).toLowerCase());
const NUMW = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, ten: 10 };
function h12(h, mi, ap) {
  let H = Number(h); const M = Number(mi || 0); if (H > 12 || M > 59) return '';
  const p = String(ap || '').toLowerCase().replace(/\./g, '');
  if (p.startsWith('p') && H < 12) H += 12; if (p.startsWith('a') && H === 12) H = 0;
  return `${pad(H)}:${pad(M)}`;
}
function monthDay(mo, d, today) {
  const y = Number(today.slice(0, 4)); if (mo < 0 || d < 1 || d > daysInMonth(y, mo + 1)) return '';
  const s = `${y}-${pad(mo + 1)}-${pad(d)}`; return s >= today ? s : `${y + 1}-${pad(mo + 1)}-${pad(Math.min(d, daysInMonth(y + 1, mo + 1)))}`;
}
/* four readings shared by parseQuick and the Add box (plx/add-core.js), so every add field and JARVIS read them alike. s always starts and ends with a space */
const SHORTD = 'sun|mon|tues?|wed|thu(?:rs?)?|fri|sat', AMOUNT = '(?:an?|half|\\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty|thirty|quarter)';
/** "in 20 min", "in an hour and a half", "20 minutes from now" -> { s, due, time }: a moment, never a length. ms = the exact now (right over midnight and a clock change);
 *  without it the given minute, and with no minute (JARVIS, a field on another day) the phone's own clock */
export function fromNow(s, today, nowMin, ms) {
  let due = '', time = '';
  const at = (k) => {
    if (!(k > 0) || k > 60 * 72) return false;
    if (ms == null && nowMin > 0) { const t = nowMin + k; due = addDays(today, Math.floor(t / 1440)); time = toHm(t); return true; }
    const n = nowOf(new Date((ms != null ? ms : Date.now()) + k * 60000)); due = n.day; time = toHm(n.min); return true;
  };
  const N = (w) => (/^an?$/i.test(w) ? 1 : Number(w)), take = (re, k) => { s = s.replace(re, (...m) => (at(k(...m)) ? ' ' : m[0])).replace(/ {2,}/g, ' '); };
  take(/ in (?:an? )?half(?: an?)? hour(?= )/gi, () => 30); take(/ in (?:a )?quarter of an hour(?= )/gi, () => 15);
  take(/ in an hour and a half(?= )/gi, () => 90); take(/ in (\d{1,2}) and a half hours(?= )/gi, (_, h) => Number(h) * 60 + 30);
  take(/ in (an?|\d{1,2}(?:\.\d{1,2})?) ?(?:h|hr|hrs|hours?)(?: (?:and )?(\d{1,2}) ?(?:m|mins?|minutes?))?(?: from now)?(?= )/gi, (_, h, m) => Math.round(N(h) * 60) + Number(m || 0));
  take(/ in (an?|\d{1,3}) ?(?:m|mins?|minutes?)(?: from now)?(?= )/gi, (_, m) => N(m));
  take(/ (\d{1,3}) ?(?:mins?|minutes?) from now(?= )/gi, (_, m) => Number(m)); take(/ (an|\d{1,2}) ?(?:hours?|hrs?) from now(?= )/gi, (_, h) => N(h) * 60);
  return { s, due, time };
}
/** a short weekday is a day when a time stands next to it or it ends the sentence ("call Joe fri 3pm"); "sat down" and "sun cream" stay words */
export function shortDays(s) {
  const full = (d) => WDL[wdOf(d)].toLowerCase(), led = (all, i) => /(?:^| |,)(?:every|other|last|and|next|on|this|by|or|,)$/i.test(all.slice(0, i)) || /,$/.test(all.slice(0, i));   // read elsewhere
  return s.replace(new RegExp(` (${SHORTD}),? (?=(?:at |by |from )?(?:\\d{1,2}(?::\\d\\d)?(?: ?(?:am|pm))|\\d{1,2}:\\d\\d|at \\d|noon|midnight|morning|afternoon|evening|night))`, 'gi'), (m0, d, i, all) => (led(all, i) ? m0 : ` on ${full(d)} `))
    .replace(new RegExp(` ((?:at )?\\d{1,2}(?::\\d\\d)? ?(?:am|pm)|\\d{1,2}:\\d\\d) (${SHORTD})(?= )`, 'gi'), (_, t, d) => ` ${t} on ${full(d)}`)
    .replace(/ (mon|tues?|wed|thu|thurs?|fri) $/i, (m0, d, i, all) => (led(all, i) ? m0 : ` on ${full(d)} `));
}
/** "tonight at 9": the part of the day (half = 'am' / 'pm') settles an hour written without one */
export function halfDay(s, half) {
  const mk = (m0, h, m) => (Number(h) < 1 || Number(h) > 11 ? m0 : ` ${Number(h)}:${m || '00'}${half}`);
  return half ? s.replace(/ at (\d{1,2})(?::(\d\d))?(?= )(?! ?[ap]\.?m)/gi, mk).replace(/ (\d{1,2}):(\d\d)(?= )(?! ?[ap]\.?m)/gi, mk) : s;
}
/** "check in tomorrow": the little word belongs to the verb, not to the date ("check in 20 min" and "move on monday" do not) */
export function keepVerb(raw, text) {
  const v = new RegExp(`\\b(?:(check|log|sign|clock|turn|hand|fill|move|drop|stop|swing) (in)(?! ${AMOUNT}\\b(?!.* from (?:now|today)))|(log|sign|clock|turn|move) (on)(?! (?:${SHORTD}|${MRE.slice(1, -1)}|the|\\d)[a-z]*\\b)|(drop|stop|swing) (by))\\b`, 'i').exec(raw);
  const a = v && (v[1] || v[3] || v[5]), b = v && (v[2] || v[4] || v[6]); return v && new RegExp(`\\b${a}$`, 'i').test(text) ? `${text} ${b}` : text;
}
/** natural language -> task fields. today 'YYYY-MM-DD', nowMin (minutes since midnight, or null). opts.status = the status of an undated task, opts.ms = the exact now. */
export function parseQuick(input, today, nowMin, opts) {
  const o = opts || {}, raw = String(input || '').replace(/\s+/g, ' ').trim().slice(0, 300);
  const r = { text: '', due: '', time: '', est: null, prio: 0, tags: [], ctx: [], dept: '', recur: null, project: '', status: '' };
  let s = ` ${raw} `;
  const take = (re, fn) => { s = s.replace(re, (...m) => { const keep = fn(...m); return keep === false ? m[0] : ' '; }); };
  take(/\s#([\p{L}\p{N}_-]{1,24})(?=\s)/gu, (_, v) => { const k = v.toLowerCase(); if (!r.tags.includes(k)) r.tags.push(k); if (!r.dept && DEPTS.some((d) => d[0] === k)) r.dept = k; });
  take(/\s@([\p{L}\p{N}_-]{1,24})(?=\s)/gu, (_, v) => { r.ctx.push(v.toLowerCase()); });
  take(/\s\+([\p{L}\p{N}_-]{1,30})(?=\s)/gu, (_, v) => { r.project = v.toLowerCase(); });
  take(/\s(?:!([0-4])|p([1-4])|(!{1,3}))(?=\s)/gi, (_, a, b, c) => { const v = a || b ? Number(a || b) : 4 - c.length; r.prio = v >= 4 ? 0 : v; });
  take(new RegExp(`\\severy\\s+${WDRE}((?:(?:\\s*,\\s*|\\s+and\\s+|\\s+)${WDRE})*)(?=\\s)`, 'gi'), (m0) => {
    const wd = [...m0.toLowerCase().matchAll(new RegExp(WDRE, 'g'))].map((x) => wdOf(x[1])).filter((x) => x >= 0);
    r.recur = { f: 'week', n: 1, wd: [...new Set(wd)].sort() };
  });
  take(/\s(?:every\s+(other\s+)?(day|weekday|week|month|year)|every\s+(\d{1,2})\s+(days|weeks|months)|(daily|weekly|monthly|yearly|weekdays))(?=\s)/gi, (_, other, u1, n2, u2, w) => {
    const U = (w || u1 || u2 || '').toLowerCase();
    if (U === 'weekday' || U === 'weekdays') { r.recur = { f: 'week', n: 1, wd: [1, 2, 3, 4, 5] }; return; }
    const f = /^da/.test(U) ? 'day' : /^we/.test(U) ? 'week' : /^mo/.test(U) ? 'month' : 'year';
    r.recur = { f, n: n2 ? Number(n2) : other ? 2 : 1 };
  });
  s = ` ${s.trim().replace(/\s+/g, ' ')} `; const soon = fromNow(s, today, nowMin, o.ms); s = shortDays(soon.s); s = halfDay(s, / tonight /i.test(s) ? 'pm' : '');
  take(/\ssomeday(?=\s)/gi, () => { r.status = 'someday'; });
  take(/\s(?:the\s+)?day\s+after\s+tomorrow(?=\s)/gi, () => { r.due = addDays(today, 2); });
  /* a time range needs am/pm or a colon ("2-3" in "chapters 2-3" stays text) */
  take(/\s(?:from\s+)?(\d{1,2})(?::([0-5]\d))?\s?(am|pm)?\s?(?:-|–|to)\s?(\d{1,2})(?::([0-5]\d))?\s?(am|pm)?(?=\s)/gi, (m0, h1, m1, a1, h2, m2, a2) => {
    if (!a1 && !a2 && !m1 && !m2) return false;
    const ap2 = a2 || (Number(h2) < 12 && Number(h2) < Number(h1) ? 'pm' : a1 || ''), ap1 = a1 || (a2 && Number(h1) <= Number(h2) ? a2 : a1 || '');
    const st = ap1 ? h12(h1, m1, ap1) : Number(h1) < 24 && Number(m1 || 0) < 60 ? `${pad(Number(h1))}:${pad(Number(m1 || 0))}` : '';
    const en = ap2 ? h12(h2, m2, ap2) : Number(h2) < 24 ? `${pad(Number(h2))}:${pad(Number(m2 || 0))}` : '';
    if (!hmOk(st) || !hmOk(en) || en <= st) return false;
    r.time = st; r.est = toMin(en) - toMin(st);
  });
  take(/\s(?:for\s+)?(\d{1,2}(?:\.\d{1,2})?)\s?(h|hr|hrs|hour|hours)(?:\s?(\d{1,2})\s?(?:m|min|mins|minutes)?)?(?=\s)/gi, (_, h, u, m) => { r.est = Math.round(Number(h) * 60 + Number(m || 0)); });
  take(/\s(?:for\s+)?(\d{1,3})\s?(m|min|mins|minute|minutes)(?=\s)/gi, (_, m) => { r.est = Number(m); });
  take(/\s(?:at\s+)?(\d{1,2})(?::([0-5]\d))?\s?(am|pm|a\.m\.|p\.m\.)(?=\s)/gi, (_, h, m, ap) => { const v = h12(h, m, ap); if (!v) return false; r.time = v; });
  take(/\s(?:at\s+)?([01]?\d|2[0-3]):([0-5]\d)(?=\s)/g, (_, h, m) => { r.time = `${pad(Number(h))}:${m}`; });
  take(/\s(?:at\s+)?(noon|midday|midnight)(?=\s)/gi, (_, w) => { r.time = /mid/i.test(w) && !/day/i.test(w) ? '00:00' : '12:00'; });
  take(/\sat\s+(\d{1,2})(?=\s)/gi, (_, h) => { const H = Number(h); if (H < 1 || H > 12) return false; r.time = `${pad(H <= 6 ? H + 12 : H)}:00`; });
  take(/\s(?:on\s+)?(20\d\d)-(\d{2})-(\d{2})(?=\s)/g, (m0, y, m, d) => { const v = `${y}-${m}-${d}`; if (!validDay(v)) return false; r.due = v; });
  take(/\s(?:on\s+)?(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?(?=\s)/g, (m0, mo, d, y) => {
    let v = y ? `${String(y).length === 2 ? '20' + y : y}-${pad(Number(mo))}-${pad(Number(d))}` : monthDay(Number(mo) - 1, Number(d), today); if (!validDay(v)) return false; r.due = v;
  });
  take(new RegExp(`\\s(?:on\\s+)?${MRE}\\.?\\s+(\\d{1,2})(?:st|nd|rd|th)?(?=\\s)`, 'gi'), (m0, mo, d) => { const v = monthDay(monOf(mo), Number(d), today); if (!v) return false; r.due = v; });
  take(new RegExp(`\\s(?:on\\s+)?(\\d{1,2})(?:st|nd|rd|th)?\\s+(?:of\\s+)?${MRE}(?=\\s)`, 'gi'), (m0, d, mo) => { const v = monthDay(monOf(mo), Number(d), today); if (!v) return false; r.due = v; });
  take(/\sin\s+(\d{1,3}|a|an|one|two|three|four|five|six|seven|ten)\s+(day|days|week|weeks|month|months)(?=\s)/gi, (_, n, u) => {
    const k = NUMW[n.toLowerCase()] || Number(n); r.due = /^m/i.test(u) ? addMonths(today, k) : addDays(today, /^w/i.test(u) ? 7 * k : k);
  });
  take(/\s(today|tonight|eod)(?=\s)/gi, (_, w) => { r.due = today; if (/tonight/i.test(w) && !r.time && !(nowMin >= 1200)) r.time = '20:00'; });   // after 8 PM: tonight, without an hour that has passed
  take(/\s(tomorrow|tmr|tmrw)(?=\s)/gi, () => { r.due = addDays(today, 1); });
  take(/\snext\s+week(?=\s)/gi, () => { r.due = addDays(weekStart(today), 7); });
  take(/\snext\s+month(?=\s)/gi, () => { const [y, m] = today.split('-').map(Number); r.due = m === 12 ? `${y + 1}-01-01` : `${y}-${pad(m + 1)}-01`; });
  take(/\s(?:this\s+)?weekend(?=\s)/gi, () => { const w = dow(today); r.due = w === 6 || w === 0 ? today : addDays(today, 6 - w); });
  take(/\seow(?=\s)/gi, () => { const w = dow(today); r.due = addDays(today, w <= 5 ? 5 - w : 5 + 7 - w); });
  take(new RegExp(`\\s(on\\s+|next\\s+|this\\s+|by\\s+)?${WDRE}(?=\\s)`, 'gi'), (m0, pre, w) => {
    const full = /^(sunday|monday|tuesday|wednesday|thursday|friday|saturday)$/i.test(w);
    if (!pre && !full) return false;                       // "sun cream", "sat down": short names need on / next / this / by
    const want = wdOf(w), P = String(pre || '').trim().toLowerCase();
    if (P === 'next') { r.due = addDays(addDays(weekStart(today), 7), (want + 6) % 7); return; }
    let k = (want - dow(today) + 7) % 7; if (k === 0 && P !== 'this') k = 7; r.due = addDays(today, k);
  });
  let leap = 0; if (r.recur && r.recur.f === 'year') take(/\s(?:on\s+)?(?:feb(?:ruary)?\.?\s+29(?:th)?|29(?:th)?\s+(?:of\s+)?feb(?:ruary)?)(?=\s)/gi, () => { const y = Number(today.slice(0, 4)), v = addMonths(`${y}-02-01`, 0, 29); leap = 29; r.due = v >= today ? v : addMonths(v, 12, 29); });   // a year without one: Feb 28
  if (soon.due) { r.due = soon.due; r.time = soon.time; }
  if (r.recur) {
    r.recur = normRecur({ ...r.recur, dom: r.recur.f === 'month' || r.recur.f === 'year' ? leap || Number((r.due || today).slice(8)) : undefined });
    if (!r.due || (r.recur.f === 'month' && r.recur.dom)) r.due = firstDue(r.recur, today);   // "every month on the 1st": the next 1st, not next year's
    if (r.recur.f === 'week' && !r.recur.wd.length) r.recur.wd = [dow(r.due)];
  }
  if (r.time && !r.due) r.due = nowMin != null && toMin(r.time) <= nowMin ? addDays(today, 1) : today;
  let text = s.replace(/\s+/g, ' ').trim();
  for (let k = 0; k < 3; k++) text = text.replace(/\s+(at|on|by|for|in|from|due|every)$/i, '').replace(/^(at|on|by)\s+/i, '');
  r.text = clip(text ? keepVerb(raw, text) : raw, MAX.text);
  if (!r.due && !r.status) r.status = o.status != null ? o.status : 'inbox';
  return r;
}
/** the chips under the quick-add field: what was understood */
export function describe(p, today) {
  const out = [];
  if (p.due) out.push(dayWord(p.due, today)); if (p.time) out.push(fmtTime(p.time)); if (p.est) out.push(fmtDur(p.est));
  if (p.recur) out.push(recurWords(p.recur)); if (p.prio) out.push(`P${p.prio}`);
  for (const t of p.tags) out.push('#' + t); for (const c of p.ctx) out.push('@' + c);
  if (p.project) out.push('+' + p.project); if (p.status === 'someday') out.push('Someday'); else if (!p.due && p.status === 'inbox') out.push('Inbox');
  return out;
}

/* ------------------------------------------------------------------ calendar events */
export const CAL_IDS = CALS.map((c) => c.id);
export function normEvent(e, used) {
  if (!isObj(e)) return null;
  const title = clip(e.title, MAX.text); if (!title || !validDay(e.day)) return null;
  let id = idOk(e.id); if (!id || (used && used.has(id))) id = newId('e'); if (used) used.add(id);
  const start = hmOk(e.start) ? e.start : '', end = start && hmOk(e.end) && e.end !== start ? e.end : '';   // an end before the start = it ends the next day (a night shift 22:00-06:00)
  return { id, title, cal: CALS.some((c) => c.own && c.id === e.cal) ? e.cal : 'personal', day: e.day, start, end,
    repeat: REPEATS.some((x) => x[0] === e.repeat) ? e.repeat : 'none', until: validDay(e.until) && e.until >= e.day ? e.until : '',
    ex: arr(e.ex).filter(validDay).slice(-400), remind: REMINDS.some((x) => x[0] === e.remind) ? e.remind : 0,
    loc: clip(e.loc, 120), note: clipMulti(e.note, 1000), color: ['', 'sage', 'slate', 'lilac', 'apricot', 'ochre', 'rose'].includes(e.color) ? e.color : '', after: idOk(e.after) };
}
/** the day of the month a repeat falls on: the 29th to the 31st land on the last day of a shorter month (the same rule as addMonths) */
const onDom = (first, day) => { const [y, m, d] = day.split('-').map(Number); return d === Math.min(Number(first.slice(8)), daysInMonth(y, m)); };
export function occursOn(ev, day) {
  if (!validDay(day) || day < ev.day || (ev.until && day > ev.until) || ev.ex.includes(day)) return false;
  switch (ev.repeat) {
    case 'daily': return true;
    case 'weekdays': { const w = dow(day); return w >= 1 && w <= 5; }
    case 'weekly': return daysBetween(ev.day, day) % 7 === 0;
    case 'biweekly': return daysBetween(ev.day, day) % 14 === 0;
    case 'monthly': return onDom(ev.day, day);
    case 'yearly': return day.slice(5, 7) === ev.day.slice(5, 7) && onDom(ev.day, day);
    default: return day === ev.day;
  }
}
/** it runs past midnight (22:00 to 06:00, or 20:00 to 00:00) */
export const overnight = (e) => !!(e && e.start && e.end && e.end < e.start);
/** every occurrence between from and to (inclusive), each { ...event, occ: day } sorted by day and time. One that runs past midnight comes as two pieces, so
 *  every reader sees each day right: { end: '23:59', ends: its real end } on its own day and { start: '00:00', cont: true, from: its own day } on the next */
export function expand(events, from, to) {
  const out = []; let d = from, n = 0;
  const late = events.filter((e) => overnight(e) && e.end !== '00:00');
  while (d <= to && n++ < 400) {
    for (const e of events) if (occursOn(e, d)) out.push(overnight(e) ? { ...e, occ: d, end: e.start === '23:59' ? '' : '23:59', ends: e.end } : { ...e, occ: d });
    if (late.length) { const y = addDays(d, -1); for (const e of late) if (occursOn(e, y)) out.push({ ...e, occ: d, start: '00:00', cont: true, from: y }); }
    d = addDays(d, 1);
  }
  return out.sort((a, b) => (a.occ + (a.start || '00:00')).localeCompare(b.occ + (b.start || '00:00')));
}
/** "starts after" links: an occurrence that begins before the event it follows has ended that day */
export function afterConflicts(events, day) {
  const occ = expand(events, day, day).filter((e) => !e.cont), byId = new Map(occ.map((e) => [e.id, e])), out = [];
  for (const e of occ) { const a = e.after && byId.get(e.after); if (a && e.start && (a.end || a.start) && e.start < (a.end || a.start)) out.push({ id: e.id, after: a.id, text: `${e.title} starts before ${a.title} ends` }); }
  return out;
}
/** reminders due in (lastMs, nowMs]: own events with a reminder, and timed tasks (at their time) */
export function dueReminders(events, tasks, lastMs, nowMs, localEpoch) {
  const out = [], d0 = dayOf(new Date(lastMs - 864e5)), d1 = dayOf(new Date(nowMs + 864e5 * 1.1));
  for (const e of expand(events.filter((x) => x.remind > 0 && x.start), d0, d1)) {
    if (e.cont) continue;
    const at = localEpoch(e.occ, e.start) - e.remind * 60000; if (at > lastMs && at <= nowMs) out.push({ key: `e:${e.id}:${e.occ}`, title: e.title, when: `${fmtTime(e.start)}${e.loc ? ' · ' + e.loc : ''}` });
  }
  for (const t of tasks) if (!t.done && t.due && t.time) { const at = localEpoch(t.due, t.time); if (at > lastMs && at <= nowMs) out.push({ key: `t:${t.id}:${t.due}`, title: t.text, when: `now · ${fmtTime(t.time)}` }); }
  return out;
}

/* ------------------------------------------------------------------ fixed commitments, busy time, free time */
export function normFixed(f) {
  if (!isObj(f) || !clip(f.label, 60) || !hmOk(f.start) || !hmOk(f.end) || f.start === f.end) return null;
  const days = [...new Set(arr(f.days).map((x) => intIn(x, 0, 6)).filter((x) => x != null))].sort();
  if (!days.length) return null;
  return { id: idOk(f.id) || newId('f'), label: clip(f.label, 60), days, start: f.start, end: f.end, kind: ['work', 'sleep', 'family', 'gym', 'other'].includes(f.kind) ? f.kind : 'other' };
}
/** a day's fixed blocks as [start, end] minutes; a block past midnight (sleep 23:00-07:00) is split across the two days */
export function fixedOn(fixed, day) {
  const out = [], w = dow(day), wPrev = (w + 6) % 7;
  for (const f of fixed) {
    const s = toMin(f.start), e = toMin(f.end);
    if (s < e) { if (f.days.includes(w)) out.push({ s, e, label: f.label, kind: f.kind, id: f.id }); }
    else { if (f.days.includes(w)) out.push({ s, e: 1440, label: f.label, kind: f.kind, id: f.id }); if (f.days.includes(wPrev)) out.push({ s: 0, e, label: f.label, kind: f.kind, id: f.id }); }
  }
  return out.sort((a, b) => a.s - b.s);
}
export function merge(iv) {
  const s = iv.filter((x) => x.e > x.s).map((x) => [x.s, x.e]).sort((a, b) => a[0] - b[0]), out = [];
  for (const [a, b] of s) { if (out.length && a <= out[out.length - 1][1]) out[out.length - 1][1] = Math.max(out[out.length - 1][1], b); else out.push([a, b]); }
  return out;
}
export function freeSlots(busy, from, to) {
  const out = []; let cur = from;
  for (const [a, b] of merge(busy)) { if (b <= cur) continue; if (a >= to) break; if (a > cur) out.push([cur, Math.min(a, to)]); cur = Math.max(cur, b); }
  if (cur < to) out.push([cur, to]);
  return out.filter(([a, b]) => b - a >= 5);
}
/** the busy time of a day: fixed commitments, his own timed events, timed tasks and accepted planned blocks */
export function busyOn(day, st, tasks, opts) {
  const o = opts || {}, def = st.prefs.defEst || 30, iv = fixedOn(st.prefs.fixed, day).map((f) => ({ s: f.s, e: f.e }));
  for (const e of expand(st.events, day, day)) if (e.start) iv.push({ s: toMin(e.start), e: e.end ? toMin(e.end) : toMin(e.start) + 60 });
  for (const t of tasks) {
    if (t.done || (o.skip && o.skip.has(t.id))) continue;
    if (t.due === day && t.time) iv.push({ s: toMin(t.time), e: toMin(t.time) + (t.est || def) });
    else if (t.block && t.block.day === day && !o.noBlocks) iv.push({ s: toMin(t.block.start), e: toMin(t.block.end) });
  }
  return iv;
}
export const dayWindow = (prefs) => ({ wake: toMin(prefs.wake) ?? 420, sleep: toMin(prefs.sleep) ?? 1320 });
export function freeLeft(day, st, tasks, nowMin, today) {
  const W = dayWindow(st.prefs), from = day === today ? Math.max(W.wake, nowMin) : W.wake;
  if (day < today || from >= W.sleep) return 0;
  return freeSlots(busyOn(day, st, tasks), from, W.sleep).reduce((a, [x, y]) => a + (y - x), 0);
}

/* ------------------------------------------------------------------ the scheduling engine (deterministic: same entries -> same plan)
 * It only proposes. Appointments and fixed commitments are never moved; nothing changes until the owner taps Accept. */
const ceil15 = (m) => Math.ceil(m / 15) * 15;
function peakWin(peak, W) { return peak === 'afternoon' ? [720, 1020] : peak === 'evening' ? [1020, W.sleep] : [W.wake, 720]; }
export function missedBlocks(tasks, today, nowMin) {
  return tasks.filter((t) => !t.done && t.block && (t.block.day < today || (t.block.day === today && toMin(t.block.end) <= nowMin)));
}
/** propose blocks for `day`. Returns { blocks:[{ id, start, end, why, assumed }], unplaced:[{ id, why }], free } */
export function planDay(day, st, tasks, today, nowMin, opts) {
  const o = opts || {}, P = st.prefs, W = dayWindow(P), buf = P.buffer != null ? P.buffer : 5, def = P.defEst || 30, byId = byIdMap(tasks);
  const missed = new Set(missedBlocks(tasks, today, nowMin).map((t) => t.id)), force = new Set(o.force || []);
  const from = day === today ? Math.max(W.wake, ceil15(nowMin)) : W.wake;
  /* tasks that already have a future block or a fixed time stay where they are (busy); missed ones are free to move */
  let free = freeSlots(busyOn(day, st, tasks, { skip: missed }).filter((x) => x.e > from), from, W.sleep);
  const unplaced = [], must = [], soon = [];
  for (const t of tasks) {
    if (t.done || t.time || t.status === 'someday' || t.status === 'waiting') continue;
    if (t.block && !missed.has(t.id) && !force.has(t.id)) continue;
    const bl = blockers(t, byId);
    const due = (t.due && t.due <= day) || (day === today && t.status === 'today' && !t.due) || t.top === day || missed.has(t.id) || force.has(t.id);
    if (bl.length) { if (due) unplaced.push({ id: t.id, why: `waiting on "${bl[0].text}"` }); continue; }
    if (due) must.push(t);
    else if (o.fill !== false && ((t.due && daysBetween(day, t.due) <= 7 && t.due > day) || (!t.due && t.prio === 1 && t.status !== 'inbox'))) soon.push(t);
  }
  const rank = (a, b) => score(b, day) + (missed.has(b.id) || force.has(b.id) ? 400 : 0) - score(a, day) - (missed.has(a.id) || force.has(a.id) ? 400 : 0) || a.created - b.created || (a.id < b.id ? -1 : 1);
  must.sort(rank); soon.sort(rank);
  const blocks = [], pk = peakWin(P.peak, W);
  const place = (t, optional) => {
    const len = t.est || def, need = len;
    const tryIn = (lo, hi) => { for (let i = 0; i < free.length; i++) { const a = Math.max(free[i][0], lo), b = Math.min(free[i][1], hi); if (b - a >= need) return [i, a]; } return null; };
    let hit = null;
    if (t.energy === 'high') hit = tryIn(pk[0], pk[1]);
    else if (t.energy === 'low') hit = tryIn(pk[1], W.sleep) || tryIn(W.wake, pk[0]);
    hit = hit || tryIn(0, 1440);
    if (!hit) { if (!optional) unplaced.push({ id: t.id, why: `no free ${fmtDur(len)} gap left` }); return; }
    const [i, a] = hit, [s0, e0] = free[i], parts = [];
    if (a - s0 >= 5) parts.push([s0, a]); if (e0 - (a + len + buf) >= 5) parts.push([a + len + buf, e0]);
    free.splice(i, 1, ...parts);
    const why = [missed.has(t.id) ? 'missed its earlier block' : reason(t, day), t.est ? `${fmtDur(len)} (your estimate)` : `${fmtDur(len)} (assumed: no estimate)`];
    if (t.energy === 'high' && a >= pk[0] && a < pk[1]) why.push('in your best-energy hours');
    if (optional) why.unshift('fits in free time');
    blocks.push({ id: t.id, start: toHm(a), end: toHm(a + len), why: why.join(' · '), assumed: !t.est });
  };
  must.forEach((t) => place(t, false));
  soon.forEach((t) => place(t, true));
  blocks.sort((a, b) => a.start.localeCompare(b.start));
  return { day, blocks, unplaced, free: free.reduce((a, [x, y]) => a + (y - x), 0), from: toHm(from), to: toHm(W.sleep) };
}
/** missed blocks: a proposal to move them later today, then tomorrow. Each row { id, from, to: { day, start, end } | null, why } */
export function replan(st, tasks, today, nowMin) {
  const miss = missedBlocks(tasks, today, nowMin); if (!miss.length) return [];
  const ids = miss.map((t) => t.id), out = [];
  const a = planDay(today, st, tasks, today, nowMin, { force: ids, fill: false });
  const left = ids.filter((id) => !a.blocks.some((b) => b.id === id));
  const tm = addDays(today, 1), b = left.length ? planDay(tm, st, tasks, today, nowMin, { force: left, fill: false }) : { blocks: [] };
  for (const t of miss) {
    const x = a.blocks.find((k) => k.id === t.id), y = b.blocks.find((k) => k.id === t.id);
    out.push({ id: t.id, from: t.block, to: x ? { day: today, start: x.start, end: x.end } : y ? { day: tm, start: y.start, end: y.end } : null, why: x || y ? 'next free gap' : 'no free gap today or tomorrow' });
  }
  return out;
}
export function applyBlocks(tasks, rows, nowMs) {
  const byId = byIdMap(tasks); let n = 0;
  for (const r of rows) { const t = byId.get(r.id); if (!t || t.done) continue; const b = normBlock({ day: r.day, start: r.start, end: r.end }); if (!b) continue; t.block = b; hist(t, 'planned', `${b.day} ${b.start}-${b.end}`, nowMs); n++; }
  return n;
}

/* ------------------------------------------------------------------ goals */
export function normGoal(g, used) {
  if (!isObj(g) || !clip(g.title, 120)) return null;
  let id = idOk(g.id); if (!id || (used && used.has(id))) id = newId('g'); if (used) used.add(id);
  const ms = arr(g.milestones).filter((x) => isObj(x) && clip(x.text, 120)).slice(0, 30).map((x, i) => ({ id: idOk(x.id) || `m${i + 1}`, text: clip(x.text, 120), due: validDay(x.due) ? x.due : '', done: x.done === true }));
  return { id, level: LEVELS.some((l) => l[0] === g.level) ? g.level : 'quarter', title: clip(g.title, 120), parent: idOk(g.parent), why: clipMulti(g.why, 600),
    target: clip(g.target, 120), deadline: validDay(g.deadline) ? g.deadline : '', metric: METRICS.some((m) => m[0] === g.metric) ? g.metric : 'auto',
    pct: intIn(g.pct, 0, 100) || 0, cur: usdIn(g.cur), goal: usdIn(g.goal), unit: clip(g.unit, 16), fin: idOk(g.fin), milestones: ms,
    obstacles: clipMulti(g.obstacles, 600), next: clip(g.next, 160), review: validDay(g.review) ? g.review : '', dept: DEPTS.some((d) => d[0] === g.dept) ? g.dept : '',
    done: g.done === true, archived: g.archived === true, created: validDay(g.created) ? g.created : '' };
}
/** roots first by level (vision -> daily), children under their parent; a parent that is gone makes its child a root */
export function goalTree(goals) {
  const live = goals.filter((g) => !g.archived), ids = new Set(live.map((g) => g.id)), lv = (g) => LEVELS.findIndex((l) => l[0] === g.level);
  const kids = new Map(); for (const g of live) { const p = g.parent && ids.has(g.parent) && g.parent !== g.id ? g.parent : ''; if (!kids.has(p)) kids.set(p, []); kids.get(p).push(g); }
  for (const v of kids.values()) v.sort((a, b) => lv(a) - lv(b) || (a.deadline || '9999').localeCompare(b.deadline || '9999') || a.title.localeCompare(b.title));
  const out = [], seen = new Set();
  const walk = (p, depth) => { for (const g of kids.get(p) || []) { if (seen.has(g.id)) continue; seen.add(g.id); out.push({ g, depth }); walk(g.id, depth + 1); } };
  walk('', 0);
  return out;
}
/** progress 0-100 (or null) with the words that say where it comes from. ctx: { tasks, goals, fin (Money entries), paid (real payouts $ or null), accts } */
export function goalProgress(g, ctx, depth) {
  const c = ctx || {}, money = (v) => '$' + Math.round(v).toLocaleString('en-US');
  const pctOf = (a, b) => (b > 0 ? Math.max(0, Math.min(100, Math.round((a / b) * 100))) : null);
  const linked = arr(c.tasks).filter((t) => t.goal === g.id), ms = g.milestones;
  const kids = arr(c.goals).filter((x) => x.parent === g.id && !x.archived && x.id !== g.id);
  if (g.done) return { pct: 100, text: 'Done', src: 'done' };
  switch (g.metric) {
    case 'manual': return { pct: g.pct, text: 'set by you', src: 'manual' };
    case 'number': return g.goal ? { pct: pctOf(g.cur || 0, g.goal), text: `${(g.cur || 0).toLocaleString('en-US')} of ${g.goal.toLocaleString('en-US')}${g.unit ? ' ' + g.unit : ''}`, src: 'number' } : { pct: null, text: 'Set the target number', src: 'number' };
    case 'tasks': return linked.length ? { pct: pctOf(linked.filter((t) => t.done).length, linked.length), text: `${linked.filter((t) => t.done).length} of ${linked.length} linked tasks done`, src: 'tasks' } : { pct: null, text: 'Link tasks to this goal', src: 'tasks' };
    case 'money': {
      const f = arr(c.fin).find((x) => x.id === g.fin);
      return f ? { pct: pctOf(f.saved || 0, f.target), text: `${money(f.saved || 0)} of ${money(f.target)} saved (entered by you in Money)`, src: 'money' } : { pct: null, text: 'Pick a savings goal from Money', src: 'money' };
    }
    case 'payouts': return c.paid == null ? { pct: null, text: 'Waiting for the money file', src: 'payouts' } : g.goal ? { pct: pctOf(c.paid, g.goal), text: `${money(c.paid)} of ${money(g.goal)} in real payouts`, src: 'payouts' } : { pct: null, text: `${money(c.paid)} paid so far: set a target $`, src: 'payouts' };
    case 'acct:lit': case 'acct:atlas': {
      const a = (c.accts || {})[g.metric.slice(5)];
      return a && a.profit != null && a.goal ? { pct: pctOf(Math.max(0, a.profit), a.goal), text: `${money(Math.max(0, a.profit))} of ${money(a.goal)} (live from the PC, simulated $)`, src: 'acct' } : { pct: null, text: 'Waiting for the PC report', src: 'acct' };
    }
    default: {
      if (kids.length && (depth || 0) < 6) {
        const v = kids.map((k) => goalProgress(k, c, (depth || 0) + 1).pct).filter((x) => x != null);
        if (v.length) return { pct: Math.round(v.reduce((a, b) => a + b, 0) / v.length), text: `average of ${v.length} sub-goal${v.length === 1 ? '' : 's'}`, src: 'kids' };
      }
      if (linked.length) return { pct: pctOf(linked.filter((t) => t.done).length, linked.length), text: `${linked.filter((t) => t.done).length} of ${linked.length} linked tasks done`, src: 'tasks' };
      if (ms.length) return { pct: pctOf(ms.filter((m) => m.done).length, ms.length), text: `${ms.filter((m) => m.done).length} of ${ms.length} milestones`, src: 'milestones' };
      return { pct: null, text: 'No measure yet: add milestones, tasks or sub-goals', src: 'none' };
    }
  }
}
/** a straight-line ESTIMATE of when the goal lands at its pace so far (null without a start, a deadline or any progress) */
export function goalPace(g, pct, today) {
  if (pct == null || pct <= 0 || pct >= 100 || !g.created || !g.deadline) return null;
  const spent = daysBetween(g.created, today); if (spent < 3) return null;
  const land = addDays(g.created, Math.round((spent * 100) / pct));
  return { land, ok: land <= g.deadline, text: land <= g.deadline ? `On pace: about ${dayShort(land)} (estimate)` : `Behind: at this pace about ${dayShort(land)}, after the ${dayShort(g.deadline)} deadline (estimate)` };
}

/* ------------------------------------------------------------------ projects */
export function normProject(p, used) {
  if (!isObj(p) || !clip(p.name, 80)) return null;
  let id = idOk(p.id); if (!id || (used && used.has(id))) id = newId('p'); if (used) used.add(id);
  const L = (x, f) => arr(x).filter(isObj).slice(0, 80).map(f).filter(Boolean);
  return { id, name: clip(p.name, 80), dept: DEPTS.some((d) => d[0] === p.dept) ? p.dept : '', status: PROJECT_STATUS.some((s) => s[0] === p.status) ? p.status : 'active',
    deadline: validDay(p.deadline) ? p.deadline : '', notes: clipMulti(p.notes, 3000), goal: idOk(p.goal), created: validDay(p.created) ? p.created : '',
    milestones: L(p.milestones, (m, i) => (clip(m.text, 120) ? { id: idOk(m.id) || `m${i + 1}`, text: clip(m.text, 120), due: validDay(m.due) ? m.due : '', done: m.done === true } : null)),
    decisions: L(p.decisions, (m, i) => (clip(m.text, 200) ? { id: idOk(m.id) || `d${i + 1}`, day: validDay(m.day) ? m.day : '', text: clip(m.text, 200), why: clipMulti(m.why, 600) } : null)),
    risks: L(p.risks, (m, i) => (clip(m.text, 200) ? { id: idOk(m.id) || `r${i + 1}`, text: clip(m.text, 200), level: ['low', 'med', 'high'].includes(m.level) ? m.level : 'med', plan: clipMulti(m.plan, 400), closed: m.closed === true } : null)),
    budget: { plan: usdIn(isObj(p.budget) ? p.budget.plan : null), spent: usdIn(isObj(p.budget) ? p.budget.spent : null) } };
}
export function projectStats(p, tasks, focus, today) {
  const T = tasks.filter((t) => t.project === p.id), done = T.filter((t) => t.done).length, ids = new Set(T.map((t) => t.id));
  const fmins = arr(focus).filter((f) => ids.has(f.task)).reduce((a, f) => a + (f.mins || 0), 0), actual = T.reduce((a, t) => a + (t.actual || 0), 0);
  const ms = p.milestones, units = T.length + ms.length;
  return { total: T.length, done, open: T.length - done, pct: units ? Math.round(((done + ms.filter((m) => m.done).length) / units) * 100) : null,
    doing: T.filter((t) => !t.done && t.stage === 'doing').length, waiting: T.filter((t) => !t.done && t.status === 'waiting').length,
    overdue: T.filter((t) => isOverdue(t, today)).length, mins: fmins + actual, late: !!p.deadline && p.deadline < today && p.status !== 'done' };
}
export function kanban(tasks, pid) {
  const T = tasks.filter((t) => t.project === pid);
  return { todo: T.filter((t) => !t.done && t.stage !== 'doing' && t.status !== 'waiting').sort(sortTasks), doing: T.filter((t) => !t.done && t.stage === 'doing' && t.status !== 'waiting').sort(sortTasks),
    waiting: T.filter((t) => !t.done && t.status === 'waiting').sort(sortTasks), done: T.filter((t) => t.done).sort((a, b) => b.doneAt - a.doneAt) };
}

/* ------------------------------------------------------------------ habits: gentle streaks, never-miss-twice */
export function normHabit(h, used) {
  if (!isObj(h) || !clip(h.name, 80)) return null;
  let id = idOk(h.id); if (!id || (used && used.has(id))) id = newId('h'); if (used) used.add(id);
  return { id, name: clip(h.name, 80), per: h.per === 'week' ? 'week' : 'day', target: intIn(h.target, 1, 7) || (h.per === 'week' ? 3 : 7), created: validDay(h.created) ? h.created : '', archived: h.archived === true };
}
export function habitStats(h, log, today) {
  const did = (d) => !!(log[d] && log[d][h.id]), start = h.created || addDays(today, -400), yd = addDays(today, -1);
  const ws = weekStart(today); let week = 0; for (let d = ws; d <= today; d = addDays(d, 1)) if (did(d)) week++;
  const hist35 = []; for (let k = 34; k >= 0; k--) { const d = addDays(today, -k); hist35.push({ d, on: did(d), before: d < start }); }
  let streak = 0, label = '';
  if (h.per === 'day') {
    /* a run of done days where one missed day in a row is forgiven (never miss twice); today not done yet does not break it */
    let d = did(today) ? today : yd, gap = 0;
    while (d >= start && streak < 999) { if (did(d)) { streak++; gap = 0; } else if (++gap >= 2) break; d = addDays(d, -1); }
    label = streak ? `${streak}-day run` : 'Start today';
  } else {
    let w = addDays(ws, -7), n = 0;
    while (w >= weekStart(start) && n < 200) { let c = 0; for (let k = 0; k < 7; k++) if (did(addDays(w, k))) c++; if (c < h.target) break; streak++; w = addDays(w, -7); n++; }
    if (week >= h.target) streak++;
    label = streak ? `${streak}-week run` : 'Start this week';
  }
  const missedY = h.per === 'day' && yd >= start && !did(yd);
  return { today: did(today), yesterday: did(yd), week, target: h.per === 'week' ? h.target : 7, streak, label, missedY, hist: hist35 };
}

/* ------------------------------------------------------------------ focus sessions: measured by finished work */
export function normSession(f) {
  if (!isObj(f) || !num(f.start)) return null;
  return { id: idOk(f.id) || newId('s'), task: idOk(f.task), title: clip(f.title, 120), objective: clip(f.objective, 160), start: f.start, end: num(f.end) || f.start,
    plan: intIn(f.plan, 1, 600) || 25, mins: intIn(f.mins, 0, 600) || 0, full: f.full === true, outcome: ['done', 'progress', 'stuck', ''].includes(f.outcome) ? f.outcome : '',
    notes: clipMulti(f.notes, 1000), distractions: arr(f.distractions).map((x) => clip(x, 120)).filter(Boolean).slice(0, 30), imported: f.imported === true, day: validDay(f.day) ? f.day : '' };
}
/** this week's deep work: only sessions that ran their full time or ended with the task done; and the tasks finished this week */
export function focusWeek(sessions, tasks, today) {
  const ws = weekStart(today), inWeek = (ms) => { const d = dayOf(new Date(ms)); return d >= ws && d <= today; };
  const S = sessions.filter((s) => !s.imported && inWeek(s.start)), done = S.filter((s) => s.full || s.outcome === 'done');
  const finished = tasks.filter((t) => t.done && t.doneAt && inWeek(t.doneAt)), viaFocus = new Set(done.map((s) => s.task));
  const byDay = {}; for (const s of done) { const d = dayOf(new Date(s.start)); byDay[d] = (byDay[d] || 0) + s.mins; }
  return { sessions: done.length, started: S.length, mins: done.reduce((a, s) => a + s.mins, 0), finished: finished.length, finishedFocus: finished.filter((t) => viaFocus.has(t.id)).length, byDay };
}

/* ------------------------------------------------------------------ the whole state */
export function prefsBlank() {
  return { wake: '07:00', sleep: '22:00', daySet: false, fixed: [], buffer: 5, peak: 'morning', defEst: 30, theme: 'auto', calView: 'day', calsOff: [], pomo: 25, brk: 5, notify: false, list: 'today', name: '' };
}
export function blank() {
  return { kind: KIND, v: V, events: [], goals: [], projects: [], habits: [], habitLog: {}, focus: [], reviews: [], notes: [], filters: [], dayFocus: {}, prefs: prefsBlank(), timer: null, migrated: {}, updated: 0,
    weeks: {}, days: {}, wins: [], waiting: [] };
}
export function normState(raw) {
  const o = blank(); if (!isObj(raw)) return o;
  const uE = new Set(), uG = new Set(), uP = new Set(), uH = new Set();
  o.events = arr(raw.events).map((e) => normEvent(e, uE)).filter(Boolean).slice(-MAX.events);
  o.goals = arr(raw.goals).map((g) => normGoal(g, uG)).filter(Boolean).slice(-MAX.goals);
  o.projects = arr(raw.projects).map((p) => normProject(p, uP)).filter(Boolean).slice(-MAX.projects);
  o.habits = arr(raw.habits).map((h) => normHabit(h, uH)).filter(Boolean).slice(-MAX.habits);
  const hids = new Set(o.habits.map((h) => h.id));
  if (isObj(raw.habitLog)) for (const d of Object.keys(raw.habitLog)) { if (!validDay(d) || !isObj(raw.habitLog[d])) continue; const x = {}; for (const k of Object.keys(raw.habitLog[d])) if (hids.has(k) && raw.habitLog[d][k]) x[k] = 1; if (Object.keys(x).length) o.habitLog[d] = x; }
  o.focus = arr(raw.focus).map(normSession).filter(Boolean).slice(-MAX.focus);
  o.reviews = arr(raw.reviews).filter((r) => isObj(r) && PROMPTS[r.kind] && validDay(r.day)).slice(-MAX.reviews).map((r) => {
    const a = {}; for (const [k] of PROMPTS[r.kind]) if (r.a && clip(r.a[k], 2)) a[k] = clipMulti(r.a[k], 1500); return { id: idOk(r.id) || newId('r'), kind: r.kind, day: r.day, a, at: num(r.at) || 0, imported: r.imported === true };
  }).filter((r) => Object.keys(r.a).length);
  o.notes = arr(raw.notes).filter((n) => isObj(n) && (clip(n.title, 2) || clip(n.text, 2))).slice(-MAX.notes).map((n) => ({ id: idOk(n.id) || newId('n'), title: clip(n.title, 120), text: clipMulti(n.text, 4000), tags: cleanTags(n.tags), day: validDay(n.day) ? n.day : '', at: num(n.at) || 0 }));
  o.filters = arr(raw.filters).filter((f) => isObj(f) && clip(f.name, 40) && clip(f.q, 200)).slice(0, MAX.filters).map((f) => ({ id: idOk(f.id) || newId('q'), name: clip(f.name, 40), q: clip(f.q, 200) }));
  if (isObj(raw.dayFocus)) for (const d of Object.keys(raw.dayFocus)) if (validDay(d) && clip(raw.dayFocus[d], 1)) o.dayFocus[d] = clip(raw.dayFocus[d], 140);
  const p = isObj(raw.prefs) ? raw.prefs : {}, P = o.prefs;
  if (hmOk(p.wake)) P.wake = p.wake; if (hmOk(p.sleep) && (toMin(p.sleep) > toMin(P.wake))) P.sleep = p.sleep;
  P.daySet = p.daySet === true; P.fixed = arr(p.fixed).map(normFixed).filter(Boolean).slice(0, 20);
  P.buffer = intIn(p.buffer, 0, 60) ?? 5; P.peak = ['morning', 'afternoon', 'evening'].includes(p.peak) ? p.peak : 'morning'; P.defEst = intIn(p.defEst, 5, 240) || 30;
  P.theme = ['auto', 'light', 'dark'].includes(p.theme) ? p.theme : 'auto'; P.calView = ['day', '3day', 'week', 'month', 'agenda'].includes(p.calView) ? p.calView : 'day';
  P.calsOff = arr(p.calsOff).filter((c) => CAL_IDS.includes(c)); P.pomo = intIn(p.pomo, 5, 180) || 25; P.brk = intIn(p.brk, 1, 60) || 5; P.notify = p.notify === true;
  P.list = LISTS.some((l) => l[0] === p.list) || /^q/.test(String(p.list || '')) ? String(p.list) : 'today';
  o.timer = isObj(raw.timer) && num(raw.timer.start) ? { start: raw.timer.start, endsAt: num(raw.timer.endsAt) || 0, left: num(raw.timer.left) || 0, plan: intIn(raw.timer.plan, 1, 600) || 25,
    task: idOk(raw.timer.task), objective: clip(raw.timer.objective, 160), notes: clipMulti(raw.timer.notes, 1000), distractions: arr(raw.timer.distractions).map((x) => clip(x, 120)).filter(Boolean).slice(0, 30), phase: raw.timer.phase === 'break' ? 'break' : 'work' } : null;
  o.migrated = isObj(raw.migrated) ? { agora: num(raw.migrated.agora) || 0, n: isObj(raw.migrated.n) ? raw.migrated.n : {} } : {};
  o.updated = num(raw.updated) || 0;
  /* Weekly Command: per-week plans, per-day plans, wins, waiting-on (absent in older saves: they start empty, nothing else changes) */
  if (isObj(raw.weeks)) for (const k of Object.keys(raw.weeks).filter((d) => validDay(d) && dow(d) === 1).sort().slice(-MAX.weeks)) { const w = normWeekPlan(raw.weeks[k], hids); if (w) o.weeks[k] = w; }
  if (isObj(raw.days)) for (const k of Object.keys(raw.days).filter(validDay).sort().slice(-MAX.days)) { const d = normDayPlan(raw.days[k]); if (d) o.days[k] = d; }
  for (const d of Object.keys(o.dayFocus)) { if (!o.days[d]) o.days[d] = blankDay(); if (!o.days[d].focus) o.days[d].focus = o.dayFocus[d]; }   // the old one-line focus, copied (dayFocus itself is kept)
  const uW = new Set(), uX = new Set();
  o.wins = arr(raw.wins).map((w) => normWin(w, uW)).filter(Boolean).slice(-MAX.wins);
  o.waiting = arr(raw.waiting).map((w) => normWaiting(w, uX)).filter(Boolean).slice(-MAX.waiting);
  return o;
}

/* ------------------------------------------------------------------ WEEKLY COMMAND: weeks, days, wins, waiting-on (2026-12-14) */
const slot3 = (a, f) => { const x = arr(a).slice(0, 3).map(f); while (x.length < 3) x.push(f(null)); return x; };
const prioItem = (p) => (isObj(p) ? { text: clip(p.text, 140), done: p.done === true && !!clip(p.text, 140) } : typeof p === 'string' ? { text: clip(p, 140), done: false } : { text: '', done: false });
export function blankWeek() { return { priorities: slot3([], prioItem), review: { done: '', problems: '', next: '' }, habitsShown: null, at: 0 }; }
export function blankDay() { return { focus: '', top3: slot3([], (p) => ({ ...prioItem(p), task: '' })), at: 0 }; }
/** one week's plan (key = its Monday); null when nothing in it is set */
export function normWeekPlan(w, habitIds) {
  if (!isObj(w)) return null;
  const o = blankWeek(), r = isObj(w.review) ? w.review : {};
  o.priorities = slot3(w.priorities, prioItem);
  o.review = { done: clipMulti(r.done, 1500), problems: clipMulti(r.problems, 1500), next: clipMulti(r.next, 1500) };
  o.habitsShown = Array.isArray(w.habitsShown) ? [...new Set(w.habitsShown.map(idOk).filter((id) => id && (!habitIds || habitIds.has(id))))].slice(0, 8) : null;
  o.at = num(w.at) || 0;
  const any = o.priorities.some((p) => p.text) || o.review.done.trim() || o.review.problems.trim() || o.review.next.trim() || o.habitsShown;
  return any ? o : null;
}
export function normDayPlan(d) {
  if (!isObj(d)) return null;
  const o = blankDay();
  o.focus = clip(d.focus, 140);
  o.top3 = slot3(d.top3, (p) => ({ ...prioItem(p), task: isObj(p) ? idOk(p.task) : '', ...(isObj(p) && p.off === true ? { off: true } : {}) })).map((p) => (p.text ? p : { text: '', done: false, task: '' }));
  o.at = num(d.at) || 0;
  return o.focus || o.top3.some((p) => p.text) ? o : null;
}
export function normWin(w, used) {
  if (!isObj(w) || !clip(w.text, 160) || !validDay(w.day)) return null;
  let id = idOk(w.id); if (!id || (used && used.has(id))) id = newId('w'); if (used) used.add(id);
  return { id, day: w.day, text: clip(w.text, 160), kind: WIN_KINDS.some((k) => k[0] === w.kind) ? w.kind : 'other', source: clip(w.source, 24) || 'manual' };
}
export function normWaiting(x, used) {
  if (!isObj(x) || !clip(x.text, 160)) return null;
  let id = idOk(x.id); if (!id || (used && used.has(id))) id = newId('x'); if (used) used.add(id);
  return { id, text: clip(x.text, 160), who: clip(x.who, 60), since: validDay(x.since) ? x.since : '', due: validDay(x.due) ? x.due : '', done: x.done === true, doneAt: num(x.doneAt) || 0 };
}
/** the plan of a week (a fresh blank one when nothing is saved; call weekRef to get one you can write to) */
export const weekPlan = (st, ws) => st.weeks[ws] || blankWeek();
export function weekRef(st, ws) { if (!st.weeks[ws]) st.weeks[ws] = blankWeek(); return st.weeks[ws]; }
export const dayPlan = (st, day) => st.days[day] || blankDay();
export function dayRef(st, day) { if (!st.days[day]) st.days[day] = blankDay(); return st.days[day]; }
/** the day's one primary outcome (the new per-day plan, else the old dayFocus line) */
export const dayFocusOf = (st, day) => (st.days[day] && st.days[day].focus) || st.dayFocus[day] || '';
/** sets it in both places (the reviews page and older readers use dayFocus) */
export function setDayFocus(st, day, text) {
  const v = clip(text, 140); dayRef(st, day).focus = v;
  if (v) st.dayFocus[day] = v; else delete st.dayFocus[day];
  return v;
}
/** the habits shown on Weekly for a week: this week's choice, else the latest earlier week's (carried forward); null = never chosen */
export function habitsShownFor(st, ws) {
  const live = new Set(st.habits.filter((h) => !h.archived).map((h) => h.id));
  const ks = Object.keys(st.weeks).filter((k) => k <= ws && Array.isArray(st.weeks[k].habitsShown)).sort();
  if (!ks.length) return null;
  return st.weeks[ks[ks.length - 1]].habitsShown.filter((id) => live.has(id));
}
/** 'Dec 14 – 20, 2026' / 'Dec 28 – Jan 3, 2027' */
export function weekLabel(ws) {
  const we = addDays(ws, 6), [y1, m1, d1] = ws.split('-').map(Number), [y2, m2, d2] = we.split('-').map(Number);
  if (y1 !== y2) return `${MON[m1 - 1]} ${d1}, ${y1} – ${MON[m2 - 1]} ${d2}, ${y2}`;
  return m1 === m2 ? `${MON[m1 - 1]} ${d1} – ${d2}, ${y1}` : `${MON[m1 - 1]} ${d1} – ${MON[m2 - 1]} ${d2}, ${y2}`;
}
/** 'Thu, Jan 23, 2025' */
export function dayTitle(day) { const [y, m, d] = day.split('-').map(Number); return `${WD[dow(day)]}, ${MON[m - 1]} ${d}, ${y}`; }
/** the weekly goals of a week: level 'week', due in that week (or undated and still open / made that week) */
export function weekGoals(goals, ws) {
  const we = addDays(ws, 6);
  return goals.filter((g) => !g.archived && g.level === 'week' && (g.deadline ? g.deadline >= ws && g.deadline <= we : !g.done || (g.created >= ws && g.created <= we) || !g.created));
}
/** a goal's parent chain, nearest first (the larger objective it serves) */
export function goalChain(goals, g) {
  const byId = new Map(goals.map((x) => [x.id, x])), out = [], seen = new Set([g.id]);
  let p = g.parent && byId.get(g.parent);
  while (p && !seen.has(p.id) && out.length < 6) { out.push(p); seen.add(p.id); p = p.parent && byId.get(p.parent); }
  return out;
}
/** the next meaningful deadlines: his goals, projects, milestones, important tasks (P1 / P2 or tied to a goal or project), plus outside ones
 *  passed in (extra: [{ title, day, kind, src }], e.g. the MFFU 7-day rule from the PC report). Overdue first, then by day. */
export function keyDeadlines(st, tasks, today, extra, opts) {
  const o = opts || {}, out = [], horizon = addDays(today, o.days || 60);
  for (const g of st.goals) if (g.deadline && !g.done && !g.archived && g.deadline <= horizon) out.push({ title: g.title, day: g.deadline, kind: 'goal', id: g.id });
  for (const p of st.projects) {
    if (p.status === 'archived' || p.status === 'done') continue;
    if (p.deadline && p.deadline <= horizon) out.push({ title: p.name, day: p.deadline, kind: 'project', id: p.id });
    for (const m of p.milestones) if (m.due && !m.done && m.due <= horizon) out.push({ title: m.text, day: m.due, kind: 'milestone', id: p.id, sub: p.name });
  }
  for (const t of tasks) if (!t.done && t.due && t.due <= horizon && t.status !== 'someday' && (t.prio === 1 || t.prio === 2 || t.goal || t.project)) out.push({ title: t.text, day: t.due, time: t.time, kind: 'task', id: t.id });
  for (const x of arr(extra)) if (isObj(x) && validDay(x.day) && clip(x.title, 160) && x.day <= horizon) out.push({ title: clip(x.title, 160), day: x.day, time: hmOk(x.time) ? x.time : '', kind: 'live', src: clip(x.src, 60) });
  const oldest = addDays(today, -(o.back == null ? 14 : o.back));
  return out.filter((x) => x.day >= oldest).map((x) => {
    const left = daysBetween(today, x.day);
    return { ...x, left, status: left < 0 ? 'overdue' : left === 0 ? 'today' : left <= 2 ? 'soon' : 'ok', leftText: left < 0 ? `${-left}d late` : left === 0 ? 'Today' : `${left}d` };
  }).sort((a, b) => a.day.localeCompare(b.day) || (a.time || '99').localeCompare(b.time || '99') || a.title.localeCompare(b.title));
}
/** what he is waiting on: his waiting-on list, plus tasks he marked Waiting (they stay tasks) */
export function waitingOpen(st, tasks) {
  const a = st.waiting.filter((x) => !x.done).map((x) => ({ ...x, kind: 'waiting' }));
  const b = tasks.filter((t) => !t.done && t.status === 'waiting').map((t) => ({ id: t.id, text: t.text, who: t.waitFor, since: '', due: t.due, done: false, kind: 'task' }));
  return a.concat(b).sort((x, y) => (x.due || '9999').localeCompare(y.due || '9999') || (x.since || '').localeCompare(y.since || ''));
}
export const winsOfWeek = (st, ws) => { const we = addDays(ws, 6); return st.wins.filter((w) => w.day >= ws && w.day <= we).sort((a, b) => a.day.localeCompare(b.day)); };
/** must-dos he typed on the last seven days (a line of their own, not a task) and never ticked: offered again on the next day, else they are gone
 *  with the page. A line he wrote again later, made a task of, or put away ({ off }) is not offered; the newest day comes first */
export function leftMustDos(st, tasks, day) {
  const key = (s) => String(s || '').trim().toLowerCase(), seen = new Set(tasks.map((t) => key(t.text)).concat(dayPlan(st, day).top3.map((p) => key(p.text)))), out = [];
  for (let k = 1; k <= 7; k++) { const d = addDays(day, -k); dayPlan(st, d).top3.forEach((p, i) => { const x = key(p.text); if (!x || seen.has(x)) return; seen.add(x); if (!p.done && !p.off && !p.task) out.push({ day: d, slot: i, text: p.text }); }); }
  return out;
}
/** the day's top three: what he set (a line, or a task linked to it), then tasks he pinned to that day; never more than three */
export function dayTop3(st, tasks, day) {
  const byId = byIdMap(tasks), P = dayPlan(st, day), out = [], used = new Set();
  P.top3.forEach((p, i) => {
    if (!p.text) return; const t = p.task && byId.get(p.task);
    if (t) used.add(t.id);
    out.push({ slot: i, text: t ? t.text : p.text, done: t ? t.done : p.done, task: t ? t.id : '' });
  });
  for (const t of tasks) if (out.length < 3 && t.top === day && !used.has(t.id) && t.status !== 'someday') { out.push({ slot: -1, text: t.text, done: t.done, task: t.id }); used.add(t.id); }
  return out.slice(0, 3);
}
/** the one task that would move the most today, with its reason: overdue / due / pinned / priority (score) plus the nearest goal or project
 *  deadline it serves. A suggestion only: the page shows it and he must accept it. null when nothing qualifies. */
export function suggestFocus(st, tasks, day, current) {
  const byId = byIdMap(tasks), goals = new Map(st.goals.map((g) => [g.id, g])), projs = new Map(st.projects.map((p) => [p.id, p])), cur = clip(current, 140).toLowerCase();
  let best = null;
  for (const t of tasks) {
    if (t.done || t.status === 'someday' || t.status === 'waiting' || blockers(t, byId).length || t.text.toLowerCase() === cur) continue;
    const near = isToday(t, day) || isOverdue(t, day) || t.prio === 1 || (t.due && daysBetween(day, t.due) <= 3);
    const g = t.goal && goals.get(t.goal), p = t.project && projs.get(t.project);
    const gd = g && !g.done && g.deadline ? daysBetween(day, g.deadline) : null, pd = p && p.deadline && p.status === 'active' ? daysBetween(day, p.deadline) : null;
    const dl = [gd, pd].filter((x) => x != null && x >= 0);
    if (!near && !dl.length) continue;
    let s = score(t, day); if (dl.length) s += Math.max(0, 60 - Math.min(...dl)) * 4;
    if (!best || s > best.s || (s === best.s && t.created < best.t.created)) best = { s, t, g: gd != null && gd >= 0 ? g : null, p: pd != null && pd >= 0 ? p : null };
  }
  if (!best) return null;
  const bits = [reason(best.t, day)];
  if (best.g) bits.push(`moves your goal "${best.g.title}" (deadline ${dayWordLc(best.g.deadline, day)})`);
  else if (best.p) bits.push(`moves the project "${best.p.name}" (due ${dayWordLc(best.p.deadline, day)})`);
  return { text: best.t.text, task: best.t.id, why: bits.filter((b) => b && b !== 'open task').join(' · ') || 'your highest-ranked open task' };
}
/** the habits whose day counts today (daily ones, and weekly ones not yet at their target this week) */
export function habitsDue(st, day) {
  return st.habits.filter((h) => !h.archived && (h.per === 'day' || habitStats(h, st.habitLog, day).week < h.target || (st.habitLog[day] && st.habitLog[day][h.id])));
}

/* ------------------------------------------------------------------ export / import */
export function exportObj(tasks, st, nowMs) { return { kind: KIND, v: V, exported: nowMs, note: 'Olympus planner backup: your tasks and plan, from this phone.', tasks, state: st }; }
export function importObj(x) {
  if (!isObj(x) || x.kind !== KIND) return { ok: false, why: 'This is not an Olympus planner export.' };
  const tasks = normTasks(x.tasks), st = normState(x.state);
  return { ok: true, tasks, st, n: tasks.length };
}

/* ------------------------------------------------------------------ the old planner (planner.agora.v2): copied in once, never changed */
const OLD_CAL = { trading: 'trading', work: 'work', money: 'business', health: 'fitness', life: 'personal', study: 'personal', other: 'personal' };
const OLD_DEPT = { trading: 'trading', work: 'work', money: 'money', health: 'fitness', life: 'personal', study: 'personal' };
const DEFAULT_OLD_HABITS = ['Journal the day', 'Review the trades', 'Move: walk or train'];
export function migrateAgora(raw, tasks, st, nowMs, today) {
  const n = { tasks: 0, events: 0, projects: 0, goals: 0, notes: 0, habits: 0, reviews: 0 };
  if (!isObj(raw) || raw.v !== 2 || (st.migrated && st.migrated.agora)) return { n, did: false };
  const have = new Set(tasks.map((t) => t.id)), same = new Set(tasks.map((t) => `${t.text}|${t.due}`));
  for (const p of arr(raw.projects)) { const q = normProject({ id: 'ap' + idOk(p && p.id), name: p && p.name, dept: OLD_DEPT[p && p.cat] || '', status: p && p.done ? 'done' : 'active', created: today }); if (q && !st.projects.some((x) => x.id === q.id)) { st.projects.push(q); n.projects++; } }
  for (const g of arr(raw.goals)) { const q = normGoal({ id: 'ag' + idOk(g && g.id), title: g && g.name, level: 'year', deadline: g && g.due, metric: 'manual', pct: g && g.pct, why: g && g.note, created: today }); if (q && !st.goals.some((x) => x.id === q.id)) { st.goals.push(q); n.goals++; } }
  const old = arr(raw.tasks).filter(isObj), subs = old.filter((t) => t.parent);
  for (const t of old) {
    if (t.parent) continue;
    const id = 'at' + idOk(t.id), due = validDay(t.day) ? t.day : '';
    if (have.has(id) || same.has(`${clip(t.text, MAX.text)}|${due}`)) continue;
    const q = normTask({ id, text: t.text, done: t.done === true, doneAt: t.done ? nowMs : 0, created: nowMs, due, time: t.slot, prio: [0, 3, 2, 1][t.prio] || 0,
      status: due ? '' : t.lane === 'someday' ? 'someday' : t.lane === 'today' ? 'today' : 'inbox', project: t.project ? 'ap' + idOk(t.project) : '', goal: t.goal ? 'ag' + idOk(t.goal) : '', note: t.note,
      checklist: subs.filter((s) => s.parent === t.id).map((s, i) => ({ id: 'c' + (i + 1), text: s.text, done: s.done === true })) });
    if (q) { hist(q, 'imported', 'from the old planner', nowMs); tasks.push(q); have.add(id); n.tasks++; }
  }
  const pids = new Set(st.projects.map((p) => p.id)), gids = new Set(st.goals.map((g) => g.id));
  for (const t of tasks) { if (t.project && !pids.has(t.project) && t.project.startsWith('ap')) t.project = ''; if (t.goal && !gids.has(t.goal) && t.goal.startsWith('ag')) t.goal = ''; }
  for (const e of arr(raw.events)) {
    if (!isObj(e)) continue;
    const q = normEvent({ id: 'ae' + idOk(e.id), title: e.title, cal: OLD_CAL[e.cat] || 'personal', day: e.day, start: e.start, end: e.end, repeat: e.repeat, until: e.until, ex: e.ex, remind: e.remind, note: e.note });
    if (q && !st.events.some((x) => x.id === q.id)) { st.events.push(q); n.events++; }
  }
  const log = isObj(raw.habitLog) ? raw.habitLog : {}, used = (hid) => Object.keys(log).some((d) => isObj(log[d]) && log[d][hid] === true);
  for (const h of arr(raw.habits)) {
    if (!isObj(h) || (DEFAULT_OLD_HABITS.includes(h.name) && !used(h.id))) continue;   // the old planner's three starter habits are not his unless he ticked them
    const q = normHabit({ id: 'ah' + idOk(h.id), name: h.name, per: (h.perWeek || 7) >= 7 ? 'day' : 'week', target: h.perWeek || 7, created: today });
    if (q && !st.habits.some((x) => x.id === q.id)) {
      st.habits.push(q); n.habits++;
      for (const d of Object.keys(log)) if (validDay(d) && isObj(log[d]) && log[d][h.id] === true) { st.habitLog[d] = st.habitLog[d] || {}; st.habitLog[d][q.id] = 1; if (!q.created || d < q.created) q.created = d; }
    }
  }
  for (const x of arr(raw.notes)) { if (isObj(x) && (clip(x.title, 2) || clip(x.text, 2))) { st.notes.push({ id: 'an' + idOk(x.id), title: clip(x.title, 120), text: clipMulti(x.text, 4000), tags: cleanTags(x.tags), day: validDay(x.day) ? x.day : '', at: num(x.at) || 0 }); n.notes++; } }
  if (isObj(raw.post)) for (const d of Object.keys(raw.post)) {
    const p = raw.post[d]; if (!validDay(d) || !isObj(p)) continue;
    const a = {}; if (clip(p.lesson, 2)) a.lesson = clip(p.lesson, 300); if (clip(p.rule, 2)) a.first = clip(p.rule, 200); if (p.rating || p.mood) a.wins = [p.rating, p.mood].filter(Boolean).join(', ');
    if (Object.keys(a).length) { st.reviews.push({ id: 'ar' + d.replace(/-/g, ''), kind: 'evening', day: d, a, at: num(p.at) || 0, imported: true }); n.reviews++; }
  }
  if (isObj(raw.focus)) for (const d of Object.keys(raw.focus)) { const f = raw.focus[d]; if (validDay(d) && isObj(f) && num(f.min) > 0) st.focus.push({ id: 'af' + d.replace(/-/g, ''), task: '', title: 'Focus (old planner)', objective: '', start: new Date(d + 'T12:00:00').getTime(), end: 0, plan: Math.round(f.min), mins: Math.min(600, Math.round(f.min)), full: true, outcome: '', notes: '', distractions: [], imported: true, day: d }); }
  st.migrated = { agora: nowMs, n };
  return { n, did: true };
}

/* ------------------------------------------------------------------ JARVIS suggestions: rules over his own entries, each with its reason */
export function suggestions(st, tasks, today, nowMin, extra) {
  const x = extra || {}, L = lists(tasks, today), out = [], byId = byIdMap(tasks);
  if (L.overdue.length) out.push({ id: 'overdue', text: `${L.overdue.length} overdue task${L.overdue.length === 1 ? '' : 's'}: move ${L.overdue.length === 1 ? 'it' : 'them'} to today?`, why: `Due before today and not done (oldest: ${dayWord(L.overdue[0].due, today)}).`, act: { kind: 'move', ids: L.overdue.map((t) => t.id), to: today, label: 'Move to today' }, alt: { kind: 'move', ids: L.overdue.map((t) => t.id), to: addDays(today, 1), label: 'Tomorrow' } });
  const miss = missedBlocks(tasks, today, nowMin);
  if (miss.length) out.push({ id: 'missed', text: `${miss.length} planned block${miss.length === 1 ? ' was' : 's were'} missed: re-plan?`, why: 'Their time passed and the task is not done. You see the new times before anything changes.', act: { kind: 'replan', label: 'Show re-plan' } });
  const T = L.today.concat(L.overdue), need = T.filter((t) => !t.time && !t.block).reduce((a, t) => a + (t.est || st.prefs.defEst), 0), free = freeLeft(today, st, tasks, nowMin, today);
  if (T.length && need > free + 15 && nowMin < dayWindow(st.prefs).sleep) {
    const low = T.filter((t) => !t.time && t.top !== today).sort((a, b) => score(a, today) - score(b, today)), drop = []; let over = need - free;
    for (const t of low) { if (over <= 0) break; drop.push(t); over -= t.est || st.prefs.defEst; }
    if (drop.length) out.push({ id: 'overfull', text: `Today has ${fmtDur(need)} of tasks but ${fmtDur(free)} free: move ${drop.length} to tomorrow?`, why: `Lowest priority first: ${drop.slice(0, 3).map((t) => t.text).join(', ')}${drop.length > 3 ? '…' : ''}. Estimates missing count as ${st.prefs.defEst} min.`, act: { kind: 'move', ids: drop.map((t) => t.id), to: addDays(today, 1), label: 'Move to tomorrow' } });
  }
  const tp = top3(tasks, today);
  if (!tp.pinned.length && tp.suggested.length) out.push({ id: 'top3', text: `Pick today's top ${Math.min(3, tp.suggested.length)}?`, why: `Suggested from your list: ${tp.suggested.map((s) => s.t.text).join(', ')}.`, act: { kind: 'pin', ids: tp.suggested.map((s) => s.t.id), label: 'Pin them' } });
  const plan = T.filter((t) => !t.time && !t.block && !blockers(t, byId).length);
  if (plan.length >= 2 && free >= 30) out.push({ id: 'plan', text: `Plan ${plan.length} unscheduled tasks into your ${fmtDur(free)} free?`, why: 'The planner proposes times around your commitments; you approve.', act: { kind: 'plan', label: 'Plan my day' } });
  if (L.inbox.length >= 5) out.push({ id: 'inbox', text: `${L.inbox.length} tasks in the inbox: give them a day or drop them?`, why: 'Captured without a date.', act: { kind: 'list', to: 'inbox', label: 'Open inbox' } });
  const stale = L.waiting.filter((t) => { const h = t.history.filter((y) => y.a === 'status').pop(); return h && nowMinMs(x) - h.t > 7 * 864e5; });
  if (stale.length) out.push({ id: 'waiting', text: `Follow up: ${stale.length} waiting item${stale.length === 1 ? '' : 's'} for over a week`, why: stale.slice(0, 2).map((t) => t.text + (t.waitFor ? ` (on ${t.waitFor})` : '')).join(', '), act: { kind: 'list', to: 'waiting', label: 'Open waiting' } });
  const blocked = T.filter((t) => blockers(t, byId).length);
  if (blocked.length) out.push({ id: 'blocked', text: `"${blocked[0].text}" is waiting on "${blockers(blocked[0], byId)[0].text}"`, why: 'Its dependency is not done, so it is left out of the plan.', act: { kind: 'open', id: blockers(blocked[0], byId)[0].id, label: 'Open it' } });
  const noEst = T.filter((t) => !t.est).length;
  if (T.length >= 3 && noEst >= 2) out.push({ id: 'est', text: `${noEst} of today's tasks have no time estimate`, why: `The planner assumes ${st.prefs.defEst} min each. Add "30m" or "1h" when you type a task.`, act: null });
  for (const g of st.goals.filter((g) => !g.done && !g.archived && g.review && g.review <= today).slice(0, 1)) out.push({ id: 'goal:' + g.id, text: `Review goal "${g.title}"`, why: `You set its review for ${dayWord(g.review, today)}.`, act: { kind: 'goal', id: g.id, label: 'Review' } });
  for (const p of st.projects.filter((p) => p.status === 'active' && p.deadline && p.deadline >= today && daysBetween(today, p.deadline) <= 7)) {
    const open = tasks.filter((t) => t.project === p.id && !t.done).length;
    if (open) { out.push({ id: 'proj:' + p.id, text: `${p.name}: deadline ${dayWordLc(p.deadline, today)}, ${open} task${open === 1 ? '' : 's'} open`, why: 'The project deadline is within a week.', act: { kind: 'project', id: p.id, label: 'Open project' } }); break; }
  }
  if (!st.prefs.daySet && (T.length || st.events.length)) out.push({ id: 'day', text: 'Set your day: wake, sleep and work hours', why: 'The free time and the planner use 7 AM to 10 PM until you set yours.', act: { kind: 'settings', label: 'Set my day' } });
  return out.slice(0, 6);
}
const nowMinMs = (x) => (x && num(x.nowMs)) || Date.now();
