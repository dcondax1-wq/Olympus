/* PERSONAL (owner 2026-12-19: "one card for personal: my work schedules or my calendar, which can go into planner as well, my main stuff,
 * my Gmail, passwords, think of more stuff to add"). Home's 7th wallet card; personal.html + personal.css.
 *
 * PRIVACY (this is a public site): everything he types stays on this device. Storage (every access in try/catch):
 *   ren.personal.v1     his data, plain JSON { kind, v, shifts, tiles, bills, dates, notes, spots, security, updated }   (no lock)
 *   ren.personal.lock   the same data encrypted { kind: 'olympus-personal-lock', v, iter, salt, iv, ct } (lock on: v1 is removed)
 *                       PBKDF2-SHA256 (ITER iterations, random 16-byte salt) -> AES-GCM 256, a fresh random 12-byte iv on every save.
 *                       The key lives only in this page's memory; a reload asks for the passcode again. Forgotten passcode = data gone.
 *   ren.personal.prev   the stored copy (plain or locked) from before the last restore / erase (encrypted too when the lock goes on)
 *   ren.personal.saved  the day of the last backup download (a date, nothing else)
 *   ren.personal.home   a tiny summary for Home's card: upcoming shift times, bills in 7 days (never names, notes or amounts when locked)
 * Backup = a downloaded .json (encrypted when the lock is on); Restore = pick that file. No fetch, no outside request, no markup from his
 * values (DOM + textContent only). Passwords are never stored: the Security check points to the iPhone Passwords app.
 *
 * WORK SHIFTS -> PLANNER: each shift is also written into the Planner's calendar (ren.planner.v2 .events, calendar 'work', the planner's
 * event shape from plancore.js normEvent) with ids 'pws<shift>d<weekday>' (the planner keeps ids but drops unknown fields, so the id is
 * the mark: only 'pws' events are ever changed or removed here). Before any change the planner's current copy is saved to
 * ren.planner.backup (the planner's export shape). An unreadable planner save is never overwritten.
 * window.PERSONAL = { ready, data, nextShift, syncPlanner, setPasscode, removePasscode, lock, unlock, exportBackup, importBackup } for the tests. */

import { parseQuick } from './personal_quick.js?v=3';

const W = window, D = document;
const $ = (s, r) => (r || D).querySelector(s);
const KEY = 'ren.personal.v1', LOCK_KEY = 'ren.personal.lock', PREV_KEY = 'ren.personal.prev', HOME_KEY = 'ren.personal.home', SAVED_KEY = 'ren.personal.saved', BAD_KEY = 'ren.personal.v1.bad';
const PLAN_KEY = 'ren.planner.v2', PLAN_TASKS = 'ren.planner.tasks', PLAN_BACKUP = 'ren.planner.backup';
const KIND = 'olympus-personal', V = 1, ITER = 250000, MARK = 'pws';

/* ------------------------------------------------------------------ storage */
function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
function lsSet(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } }
function lsDel(k) { try { localStorage.removeItem(k); } catch (e) { /* blocked */ } }

/* ------------------------------------------------------------------ small helpers */
const pad = (n) => String(n).padStart(2, '0');
const dayOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const clip = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const clipML = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u0009\u000b-\u001f\u007f]+/g, ' ').trim().slice(0, n);
const HM = /^([01]\d|2[0-3]):[0-5]\d$/, DAY = /^\d{4}-\d{2}-\d{2}$/;
const hmOk = (s) => typeof s === 'string' && HM.test(s);
const dayOk = (s) => typeof s === 'string' && DAY.test(s) && dayOf(parseDay(s)) === s;   /* a real day: Feb 30 is not one */
const arr = (x) => (Array.isArray(x) ? x : []);
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
let seq = 0;
const newId = (p) => p + Date.now().toString(36) + (seq++).toString(36);
const idOk = (s) => String(s || '').replace(/[^\w]/g, '').slice(0, 24);
const parseDay = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const addDays = (s, n) => { const d = parseDay(s); d.setDate(d.getDate() + n); return dayOf(d); };
const daysBetween = (a, b) => Math.round((Date.UTC(...b.split('-').map((x, i) => i === 1 ? x - 1 : +x)) - Date.UTC(...a.split('-').map((x, i) => i === 1 ? x - 1 : +x))) / 864e5);
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
function fmtTime(hm) { const h = +hm.slice(0, 2), m = hm.slice(3); return `${h % 12 || 12}:${m} ${h < 12 ? 'AM' : 'PM'}`; }
function fmtDay(s) { const d = parseDay(s); return `${WD[d.getDay()]} ${MON[d.getMonth()]} ${d.getDate()}`; }
function fmtIn(ms) {
  const m = Math.max(0, Math.round(ms / 60000));
  if (m < 60) return `${m} m`;
  const h = Math.floor(m / 60), r = m % 60;
  if (h < 24) return r ? `${h} h ${r} m` : `${h} h`;
  const d = Math.floor(h / 24), hh = h % 24;
  return d < 4 && hh ? `${d} d ${hh} h` : `${Math.round(h / 24)} days`;
}
function usd(v) {
  const a = Math.round(Math.abs(+v || 0) * 100) / 100;
  return '$' + (Math.round(a) === a ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
}
const today = () => dayOf(new Date());

/* ------------------------------------------------------------------ the data (one shape; anything odd is dropped, never thrown on) */
/* deep links: the only outside addresses in this file. A tile opens the app; if the app is not there, the website. */
const DEFAULT_TILES = [
  { id: 'gmail', label: 'Gmail', kind: 'app', icon: 'mail', url: 'googlegmail://', web: 'https://mail.google.com/' },
  { id: 'gcal', label: 'Google Calendar', kind: 'app', icon: 'gcal', url: 'googlecalendar://', web: 'https://calendar.google.com/' },
  { id: 'acal', label: 'Calendar', kind: 'app', icon: 'cal', url: 'calshow:', web: '' },
  { id: 'pw', label: 'Passwords', kind: 'passwords', icon: 'key', url: '', web: '' },
  { id: 'prop', label: 'Prop firm', kind: 'link', icon: 'chart', url: 'https://myfundedfutures.com/', web: '' },
  { id: 'bank', label: 'Bank', kind: 'link', icon: 'bank', url: '', web: '' },
];
/* a tile's line icon (symbols 'pi-*' in personal.html): its own icon, else the default tile's (older saves), else by kind; never a letter */
const ICONS = ['mail', 'gcal', 'cal', 'key', 'chart', 'bank', 'phone', 'chat', 'link'];
const ICON_BY_ID = { gmail: 'mail', gcal: 'gcal', acal: 'cal', pw: 'key', prop: 'chart', bank: 'bank' };
function iconOf(t) {
  if (t.kind === 'tel') return 'phone';
  if (t.kind === 'sms') return 'chat';
  if (t.kind === 'passwords') return 'key';
  if (ICONS.includes(t.icon)) return t.icon;
  return ICON_BY_ID[t.id] || 'link';
}
const DEFAULT_SECURITY = ['Gmail', 'Apple ID', 'Prop firm (MFFU)', 'NinjaTrader', 'Bank', 'Brokerage'];
const OK_SCHEMES = /^(https?:|tel:|sms:|mailto:|googlegmail:|googlecalendar:|calshow:)/i;

function blank() {
  return { kind: KIND, v: V, shifts: [], tiles: DEFAULT_TILES.map((t) => ({ ...t })), bills: [], dates: [], notes: [], spots: [],
    security: DEFAULT_SECURITY.map((n, i) => ({ id: 's' + i, name: n, twoStep: false, unique: false, codes: false, checked: '' })), updated: 0 };
}
function safeUrl(u) { const s = clip(u, 300); return s && OK_SCHEMES.test(s) ? s : ''; }
function norm(raw) {
  const o = blank(); if (!isObj(raw) || raw.kind !== KIND) return o;
  o.shifts = arr(raw.shifts).map((s) => {
    if (!isObj(s) || !hmOk(s.start) || !hmOk(s.end)) return null;
    const kind = s.kind === 'once' ? 'once' : 'weekly';
    const days = [...new Set(arr(s.days).map(Number).filter((d) => Number.isInteger(d) && d >= 0 && d <= 6))].sort();
    if (kind === 'weekly' && !days.length) return null;
    if (kind === 'once' && !dayOk(s.date)) return null;
    return { id: idOk(s.id) || newId('k'), kind, days: kind === 'weekly' ? days : [], date: kind === 'once' ? s.date : '', from: dayOk(s.from) ? s.from : today(),
      start: s.start, end: s.end, place: clip(s.place, 60), planner: s.planner !== false };
  }).filter(Boolean).slice(0, 60);
  if (Array.isArray(raw.tiles)) o.tiles = raw.tiles.map((t) => {
    if (!isObj(t) || !clip(t.label, 24)) return null;
    const kind = ['app', 'link', 'tel', 'sms', 'passwords'].includes(t.kind) ? t.kind : 'link';
    const x = { id: idOk(t.id) || newId('t'), label: clip(t.label, 24), kind, url: kind === 'passwords' ? '' : safeUrl(t.url), web: safeUrl(t.web) };
    x.icon = iconOf({ ...x, icon: t.icon });
    return x;
  }).filter(Boolean).slice(0, 24);
  o.bills = arr(raw.bills).map((b) => {
    if (!isObj(b) || !clip(b.name, 40) || !dayOk(b.due)) return null;
    const amt = Math.round(Math.max(0, +b.amount || 0) * 100) / 100;
    return { id: idOk(b.id) || newId('b'), name: clip(b.name, 40), amount: amt, due: b.due, every: ['month', 'year', 'week', 'once'].includes(b.every) ? b.every : 'month',
      cat: clip(b.cat, 24) || 'Other', autopay: b.autopay === true, dom: Number.isInteger(b.dom) && b.dom >= 1 && b.dom <= 31 ? b.dom : +b.due.slice(8) };
  }).filter(Boolean).slice(0, 120);
  o.dates = arr(raw.dates).map((x) => (isObj(x) && clip(x.name, 40) && dayOk(x.date) ? { id: idOk(x.id) || newId('d'), name: clip(x.name, 40), date: x.date, kind: clip(x.kind, 20) || 'Other', yearly: x.yearly === true } : null)).filter(Boolean).slice(0, 200);
  o.notes = arr(raw.notes).map((n) => (isObj(n) && clipML(n.text, 2000) ? { id: idOk(n.id) || newId('n'), text: clipML(n.text, 2000), pin: n.pin === true, at: +n.at || 0 } : null)).filter(Boolean).slice(0, 300);
  o.spots = arr(raw.spots).map((n) => (isObj(n) && clip(n.what, 40) && clip(n.where, 80) ? { id: idOk(n.id) || newId('w'), what: clip(n.what, 40), where: clip(n.where, 80) } : null)).filter(Boolean).slice(0, 100);
  if (Array.isArray(raw.security)) o.security = raw.security.map((s) => (isObj(s) && clip(s.name, 30) ? { id: idOk(s.id) || newId('s'), name: clip(s.name, 30), twoStep: s.twoStep === true, unique: s.unique === true, codes: s.codes === true, checked: dayOk(s.checked) ? s.checked : '' } : null)).filter(Boolean).slice(0, 30);
  o.updated = +raw.updated || 0;
  return o;
}

/* ------------------------------------------------------------------ crypto (WebCrypto only) */
const b64 = (buf) => { let s = ''; const a = new Uint8Array(buf); for (let i = 0; i < a.length; i++) s += String.fromCharCode(a[i]); return btoa(s); };
const unb64 = (s) => { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; };
const cryptoOk = () => !!(W.crypto && W.crypto.subtle && W.isSecureContext !== false);
async function deriveKey(pass, salt, iter) {
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pass), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: iter, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
async function seal(obj, key, salt, iter) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, new TextEncoder().encode(JSON.stringify(obj)));
  return { kind: KIND + '-lock', v: V, iter, salt: b64(salt), iv: b64(iv), ct: b64(ct) };
}
async function open(rec, pass) {   /* -> { data, key, salt, iter }; throws on a wrong passcode */
  if (!isObj(rec) || rec.kind !== KIND + '-lock') throw new Error('not a lock');
  const salt = unb64(rec.salt), iter = Math.max(100000, Math.min(2000000, +rec.iter || ITER));
  const key = await deriveKey(pass, salt, iter);
  const pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(rec.iv) }, key, unb64(rec.ct));
  return { data: JSON.parse(new TextDecoder().decode(pt)), key, salt, iter };
}

/* ------------------------------------------------------------------ state */
let S = blank();          // the data in memory
let LK = null;            // { key, salt, iter } while unlocked with a passcode
let locked = false;       // a lock record exists and this page has not opened it
let saveOk = true;

function readLockRec() { const r = lsGet(LOCK_KEY); if (!r) return null; try { const x = JSON.parse(r); return isObj(x) && x.kind === KIND + '-lock' ? x : null; } catch (e) { return null; } }
function load() {
  const rec = readLockRec();
  if (rec) { locked = !LK; return; }
  locked = false;
  const raw = lsGet(KEY);
  if (raw) { try { S = norm(JSON.parse(raw)); } catch (e) { lsSet(BAD_KEY, raw); S = blank(); } } else S = blank();
}
let saving = Promise.resolve();
function save() {
  if (locked) return saving;   /* locked = nothing of his is in memory: never write over the encrypted copy */
  S.updated = Date.now();
  const snap = JSON.parse(JSON.stringify(S));
  if (LK) {
    saving = saving.then(async () => { try { const rec = await seal(snap, LK.key, LK.salt, LK.iter); saveOk = lsSet(LOCK_KEY, JSON.stringify(rec)); lsDel(KEY); } catch (e) { saveOk = false; } });
  } else saveOk = lsSet(KEY, JSON.stringify(snap));
  writeHome();
  return saving;
}

/* ------------------------------------------------------------------ work shifts */
function epoch(day, hm) { const d = parseDay(day); d.setHours(+hm.slice(0, 2), +hm.slice(3), 0, 0); return d.getTime(); }
/** every shift occurrence overlapping [fromMs, fromMs + days] as { s, e, shift, day } sorted by start */
function occurrences(shifts, fromMs, days) {
  const out = [], d0 = addDays(dayOf(new Date(fromMs)), -1);
  for (let i = 0; i <= days + 1; i++) {
    const day = addDays(d0, i), w = parseDay(day).getDay();
    for (const sh of shifts) {
      const hit = sh.kind === 'once' ? sh.date === day : sh.days.includes(w);
      if (!hit) continue;
      const s = epoch(day, sh.start), e = sh.end > sh.start ? epoch(day, sh.end) : epoch(addDays(day, 1), sh.end);
      if (e > fromMs) out.push({ s, e, shift: sh, day });
    }
  }
  return out.sort((a, b) => a.s - b.s);
}
function nextShift(nowMs) { const n = nowMs || Date.now(); return occurrences(S.shifts, n, 14)[0] || null; }
function shiftWords(o, nowMs) {
  const n = nowMs || Date.now();
  if (!o) return null;
  const endHm = o.shift.end, startHm = o.shift.start;
  if (o.s <= n) return { big: `On shift now`, small: `ends ${fmtTime(endHm)} (in ${fmtIn(o.e - n)})${o.shift.place ? ' · ' + o.shift.place : ''}` };
  const sameDay = dayOf(new Date(o.s)) === dayOf(new Date(n)), tmr = dayOf(new Date(o.s)) === addDays(dayOf(new Date(n)), 1);
  const when = sameDay ? fmtTime(startHm) : (tmr ? 'tomorrow ' : fmtDay(o.day) + ' ') + fmtTime(startHm);
  return { big: `Next shift in ${fmtIn(o.s - n)}`, small: `${when} to ${fmtTime(endHm)}${o.shift.place ? ' · ' + o.shift.place : ''}`, when };
}
function shiftSummary(sh) {
  const days = sh.kind === 'once' ? fmtDay(sh.date) : sh.days.length === 5 && [1, 2, 3, 4, 5].every((d) => sh.days.includes(d)) ? 'Mon to Fri' : [1, 2, 3, 4, 5, 6, 0].filter((d) => sh.days.includes(d)).map((d) => WD[d]).join(', ');
  return { t: `${days}\u00a0· ${`${fmtTime(sh.start)} to ${fmtTime(sh.end)}`.replace(/ /g, '\u00a0')}`, d: (sh.kind === 'once' ? 'One day' : 'Every week') + (sh.place ? ' · ' + sh.place : '') + (sh.planner ? ' · in the Planner' : '') };
}
/** the planner events for the shifts (the planner's own event shape, calendar 'work') */
function plannerEvents(shifts) {
  const out = [];
  for (const sh of shifts) {
    if (!sh.planner) continue;
    const title = clip('Work' + (sh.place ? ' · ' + sh.place : ''), 200), end = sh.end !== sh.start ? sh.end : '';   // an end before the start = the next day (plancore.js overnight)
    const note = 'From Personal (your work schedule): edit or remove it there.' + (sh.end > sh.start ? '' : ` Ends ${fmtTime(sh.end)} the next day.`);
    const base = { title, cal: 'work', start: sh.start, end, until: '', ex: [], remind: 0, loc: sh.place, note, color: '', after: '', source: 'personal' };
    if (sh.kind === 'once') out.push({ id: `${MARK}${sh.id}d`, day: sh.date, repeat: 'none', ...base });
    else for (const w of sh.days) {
      let day = sh.from; for (let i = 0; i < 7 && parseDay(day).getDay() !== w; i++) day = addDays(day, 1);
      out.push({ id: `${MARK}${sh.id}d${w}`, day, repeat: 'weekly', ...base });
    }
  }
  return out;
}
/** write the shifts into the planner's calendar. Takes the planner's backup first; touches only 'pws' events; never overwrites an
 *  unreadable planner save. -> { ok, changed, why } */
function syncPlanner() {
  const raw = lsGet(PLAN_KEY);
  let st = null;
  if (raw) { try { st = JSON.parse(raw); } catch (e) { return { ok: false, changed: false, why: 'The Planner save could not be read, so it was left alone.' }; } if (!isObj(st)) return { ok: false, changed: false, why: 'The Planner save looks odd, so it was left alone.' }; }
  const mine = plannerEvents(S.shifts);
  const had = st ? arr(st.events) : [];
  const keep = had.filter((e) => !(isObj(e) && String(e.id || '').startsWith(MARK)));
  const old = had.filter((e) => isObj(e) && String(e.id || '').startsWith(MARK));
  const strip = (e) => JSON.stringify([e.id, e.title, e.cal, e.day, e.start, e.end, e.repeat, e.loc]);
  if (old.length === mine.length && old.every((e, i) => strip(e) === strip(mine[i]))) return { ok: true, changed: false };
  if (!st && !mine.length) return { ok: true, changed: false };
  /* the planner's backup first (its export shape), so nothing of his plan can be lost */
  let tasks = []; try { tasks = JSON.parse(lsGet(PLAN_TASKS) || '[]'); } catch (e) { tasks = []; }
  if (st) lsSet(PLAN_BACKUP, JSON.stringify({ kind: 'olympus-planner', v: 2, exported: Date.now(), note: 'Olympus planner backup: taken by Personal before it updated your work shifts.', tasks: Array.isArray(tasks) ? tasks : [], state: st }));
  const next = st ? { ...st } : { kind: 'olympus-planner', v: 2, events: [] };
  next.events = keep.concat(mine);
  next.updated = Date.now();
  const ok = lsSet(PLAN_KEY, JSON.stringify(next));
  return { ok, changed: ok, why: ok ? '' : 'The Planner could not be saved (storage full or private mode).' };
}

/* ------------------------------------------------------------------ bills and dates */
/* b.dom = the day of the month the bill is really due: a bill of the 31st paid in February goes back to the 31st in March */
function nextDue(b, t) {
  let d = b.due, n = 0;
  if (b.every === 'once') return d;
  while (d < t && n++ < 600) {
    if (b.every === 'week') d = addDays(d, 7);
    else { const [y, m, d0] = b.due.split('-').map(Number), dd = b.dom || d0, k = b.every === 'year' ? 12 : 1; const steps = monthsBetween(b.due, d) + k; d = monthAdd(y, m, dd, steps); }
  }
  return d;
}
function monthsBetween(a, b) { const [y1, m1] = a.split('-').map(Number), [y2, m2] = b.split('-').map(Number); return (y2 - y1) * 12 + (m2 - m1); }
function monthAdd(y, m, dd, k) { const t = new Date(y, m - 1 + k, 1), last = new Date(t.getFullYear(), t.getMonth() + 1, 0).getDate(); return dayOf(new Date(t.getFullYear(), t.getMonth(), Math.min(dd, last))); }
function billRows(t) {
  return S.bills.map((b) => ({ b, due: nextDue(b, t) })).map((x) => ({ ...x, inDays: daysBetween(t, x.due) })).sort((a, b) => a.due.localeCompare(b.due) || a.b.name.localeCompare(b.b.name));
}
const monthly = (b) => (b.every === 'month' ? b.amount : b.every === 'year' ? b.amount / 12 : b.every === 'week' ? b.amount * 52 / 12 : 0);
function billTotals(t) {
  const rows = billRows(t), week = rows.filter((r) => r.inDays >= 0 && r.inDays < 7);   /* the same seven days as the glass: today and the six after it */
  const late = rows.filter((r) => r.inDays < 0);
  return { rows, n7: week.length, sum7: week.reduce((a, r) => a + r.b.amount, 0), month: S.bills.reduce((a, b) => a + monthly(b), 0), late: late.length, repeats: S.bills.filter((b) => b.every !== 'once').length };
}
function dateRows(t) {
  return S.dates.map((x) => {
    let d = x.date;
    if (x.yearly) { const [, m, dd] = x.date.split('-'); const y = +t.slice(0, 4); d = `${y}-${m}-${dd}`; if (d < t) d = `${y + 1}-${m}-${dd}`; if (!dayOk(d)) d = `${d.slice(0, 4)}-${m}-28`; }
    return { x, d, inDays: daysBetween(t, d) };
  }).sort((a, b) => a.d.localeCompare(b.d));
}
const daysWords = (n) => (n === 0 ? 'today' : n === 1 ? 'tomorrow' : n === -1 ? 'yesterday' : n < 0 ? `${-n} days ago` : `in ${n} days`);

/* ------------------------------------------------------------------ Home's card summary (no names, no notes; amounts only when unlocked) */
function writeHome() {
  const n = Date.now(), occ = occurrences(S.shifts, n, 14).slice(0, 20).map((o) => ({ s: o.s, e: o.e }));
  const bt = billTotals(today());
  lsSet(HOME_KEY, JSON.stringify({ v: 1, updated: n, locked: !!LK, shifts: occ, bills7: bt.n7, sum7: LK ? null : Math.round(bt.sum7 * 100) / 100, late: bt.late, any: S.shifts.length + S.bills.length + S.dates.length > 0 }));
}

/* ------------------------------------------------------------------ DOM helpers (text as text, never markup) */
function h(tag, attrs, ...kids) {
  const n = D.createElement(tag);
  if (attrs) for (const k of Object.keys(attrs)) {
    const v = attrs[k];
    if (v == null || v === false) continue;
    if (k === 'class') n.className = v; else if (k === 'text') n.textContent = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids) if (c != null && c !== false) n.appendChild(typeof c === 'string' ? D.createTextNode(c) : c);
  return n;
}
let toastT = 0, undoFn = null;
function toastOff() { clearTimeout(toastT); undoFn = null; const t = $('#pToast'); if (t) { t.hidden = true; $('#pToastT').textContent = ''; } }
function toast(msg, undo) {
  const t = $('#pToast'); if (!t) return;
  $('#pToastT').textContent = msg; undoFn = undo || null; $('#pToastU').hidden = !undo; t.hidden = false;
  clearTimeout(toastT); toastT = setTimeout(() => { t.hidden = true; undoFn = null; }, undo ? 6000 : 2600);
}
/** a change with an Undo: snapshot, change, save, render */
function change(fn, msg, undoable) {
  if (locked) return;
  const snap = JSON.stringify(S);
  fn(); save(); afterChange();
  if (msg) toast(msg, undoable ? () => { if (locked) return; S = norm(JSON.parse(snap)); save(); afterChange(); toast('Undone'); } : null);
}
function afterChange() { const r = syncPlanner(); if (!r.ok && r.why) toast(r.why); render(); }

/* ------------------------------------------------------------------ rendering */
/** a row's text is its edit button: tap the words to change them */
function rowText(label, onclick, ...kids) { return h('button', { class: 'p-itx p-tap', type: 'button', 'aria-label': 'Edit ' + label, onclick }, ...kids); }
function empty(text) { return h('li', { class: 'p-empty', text }); }
let G = { unread: null, nextEvent: null, live: false };
/* everything ahead in one line of time: shifts, bills, dates. k = when it counts (an overdue bill first, then what is on now) */
function ahead(now) {
  const t = today(), out = [], morning = (d) => epoch(d, '09:00');
  const occ = occurrences(S.shifts, now, 14).slice(0, 3);
  for (const o of occ) {
    const on = o.s <= now, w = shiftWords(o, now), place = o.shift.place ? ' · ' + o.shift.place : '';
    out.push({ kind: 'shift', id: o.shift.id, k: on ? now - 1 : o.s, day: o.day, kick: on ? 'Off work in' : 'Work starts in', num: fmtIn((on ? o.e : o.s) - now), sub: on ? `at ${fmtTime(o.shift.end)}${place}` : cap(w.small),
      name: on ? 'At work' : 'Work', line: `${fmtDay(o.day)} · ${fmtTime(o.shift.start)} to ${fmtTime(o.shift.end)}${place}`, right: on ? 'now' : fmtIn(o.s - now), href: '#work' });
  }
  for (const r of billRows(t)) {
    const b = r.b, late = r.inDays < 0;
    out.push({ kind: 'bill', id: b.id, due: r.due, k: late ? 0 : Math.max(now, morning(r.due)), day: r.due, late, kick: `${b.name} ${late ? 'was due' : 'is due'}`, num: numIn(r.inDays), sub: `${usd(b.amount)} · ${fmtDay(r.due)}${b.autopay ? ' · autopay' : ''}`,
      name: b.name, line: `${usd(b.amount)} · ${fmtDay(r.due)}${b.autopay ? ' · autopay' : ''}`, right: late ? 'overdue' : daysWords(r.inDays), tone: late ? 'hs-bad' : r.inDays <= 3 ? 'hs-warn' : '', href: '#bills' });
  }
  for (const r of dateRows(t)) if (r.inDays >= 0) out.push({ kind: 'date', id: r.x.id, k: Math.max(now, morning(r.d)), day: r.d, kick: r.x.name, num: numIn(r.inDays), sub: fmtDay(r.d) + (r.d.slice(0, 4) === t.slice(0, 4) ? '' : ' ' + r.d.slice(0, 4)),
    name: r.x.name, line: fmtDay(r.d), right: daysWords(r.inDays), tone: r.inDays <= 7 ? 'hs-warn' : '', href: '#dates' });
  return out.sort((a, b) => a.k - b.k);
}
const cap = (x) => x.charAt(0).toLocaleUpperCase() + x.slice(1);
const numIn = (n) => (n < 0 ? (n === -1 ? 'Yesterday' : `${-n} days ago`) : n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : `${n} days`);
function payBill(id, due) {
  const b = S.bills.find((x) => x.id === id); if (!b) return;
  change(() => { if (b.every === 'once') S.bills = S.bills.filter((x) => x.id !== b.id); else b.due = nextDue(b, addDays(due, 1)); }, b.name + ' marked paid', true);
}
const paidBtn = (x, cls) => h('button', { class: cls, type: 'button', 'data-paid': x.id, 'aria-label': 'Mark ' + x.name + ' paid', onclick: () => payBill(x.id, x.due) }, 'Paid');
/** the hero says the ONE next thing with its countdown; "Coming up" lists the four after it */
function renderToday() {
  const box = $('#pToday'), hero = $('#pNext'); if (!box) return;
  const now = Date.now(), all = locked ? [] : ahead(now), one = all[0] || null, rest = [];
  for (const x of all.slice(1)) { if (rest.length < 4 && !(x.kind === 'shift' && rest.filter((y) => y.kind === 'shift').length > 1)) rest.push(x); }
  const sig = JSON.stringify([locked, one, rest, G, !S.notes.length]); if (box.dataset.sig === sig) return;   /* nothing new: leave the page (and his finger) alone */
  box.dataset.sig = sig; box.textContent = ''; hero.textContent = '';
  $('#pSay').dataset.tone = one && one.late ? 'bad' : '';
  if (one) {
    hero.appendChild(h('p', { class: 'hs-k', text: one.kick })); hero.appendChild(h('p', { class: 'hs-num' }, ...one.num.split(/( (?:d|h|m|days ago|days)(?= |$))/).filter(Boolean).map((v) => (/^ [dhm]/.test(v) ? h('i', { text: v }) : v))));
    hero.appendChild(h('div', { class: 'p-sayrow' }, h('p', { class: 'hs-sub', text: one.sub }), one.kind === 'bill' ? paidBtn(one, 'hs-btn') : null));
  } else {
    hero.appendChild(h('p', { class: 'hs-line', text: locked ? 'Your week is locked' : 'Nothing on your week yet.' }));
    hero.appendChild(h('p', { class: 'hs-sub', text: locked ? 'Only your passcode opens it.' : 'Type a shift, a bill or a date.' }));
  }
  for (const x of rest) box.appendChild(h('div', { class: 'p-up' }, h('a', { href: x.href }, h('b', { text: x.name }), h('small', { text: x.line }), h('em', { class: x.tone || '', text: x.right })), x.kind === 'bill' && x.tone ? paidBtn(x, 'p-mini') : null));
  if (G.live && !locked) box.appendChild(h('div', { class: 'p-up' }, h('a', { href: '#google' }, h('b', { text: G.unread == null ? 'Google Calendar' : `${G.unread} unread` }), h('small', { text: G.nextEvent ? 'Next: ' + clip(G.nextEvent, 60) : 'No events soon' }))));
  $('#pUp').hidden = !box.firstChild;
  renderTry(!locked && ((!all.length && !S.notes.length) || W.matchMedia('(min-width: 700px)').matches));   /* a big screen has the room to keep the three examples */
}
/* an empty phone: three things to try, named and never shown as if they were his. A tap puts the words in the box; he changes them and adds */
const TRY = [['a shift', 'Work Fri 9-5'], ['a bill', 'Rent 1450 the 1st'], ['a date', 'Passport Mar 3']];
function renderTry(on) {
  const box = $('#pTry'); box.hidden = !on;
  if (!on) { box.textContent = ''; return; }
  if (box.firstChild) return;
  for (const [name, words] of TRY) box.appendChild(h('button', { class: 'hs-btn', type: 'button', 'data-try': words, text: 'Try ' + name, onclick: () => { setWant(''); F('pQ').value = words; quickSay(); F('pQ').focus({ preventScroll: true }); } }));
}

/* ------------------------------------------------------------------ the week ahead: seven glass columns, his days as light in them */
let weekPick = '', GL = null;
/** hours on the clock: two shifts that overlap (the weekly one and a short holiday one) count the shared hours once */
const hoursOf = (list) => { let sum = 0, end = 0; for (const o of [...list].sort((a, b) => a.s - b.s)) { if (o.e > end) { sum += o.e - Math.max(o.s, end); end = o.e; } } return sum / 36e5; };
/** one day of the next seven: { day, shifts, hours, bills, dates, late, level 0..1 }. The light is his hours (12 h of work fills a column); each bill or date
 *  floats on it as one thin bright layer; an overdue bill stays in today's column, red, until it is paid */
function weekDays(t) {
  const occ = occurrences(S.shifts, epoch(t, '00:00'), 7), bills = billRows(t), dates = dateRows(t), out = [];
  for (let i = 0; i < 7; i++) {
    const day = addDays(t, i), shifts = occ.filter((o) => o.day === day), hours = hoursOf(shifts);
    const b = bills.filter((r) => r.due === day), d = dates.filter((r) => r.d === day), late = i ? [] : bills.filter((r) => r.inDays < 0);
    out.push({ day, shifts, hours, bills: b, dates: d, late, level: Math.min(1, hours / 12) });
  }
  return out;
}
function dayWords(x, t) {
  const bits = x.shifts.map((o) => `Work ${fmtTime(o.shift.start)} to ${fmtTime(o.shift.end)}`).concat(x.late.map((r) => `${r.b.name} ${usd(r.b.amount)} overdue`), x.bills.map((r) => `${r.b.name} ${usd(r.b.amount)}`), x.dates.map((r) => r.x.name));
  return { day: x.day === t ? 'Today' : fmtDay(x.day), text: bits.length ? bits.join(' · ') : 'Free' };
}
function pick(day) { if (weekPick === day) return; weekPick = day; renderWeek(); }
function renderWeek() {
  const box = $('#pWeek'), line = $('#pWeekLine'); if (!box) return;
  const t = today(), days = weekDays(t);
  if (!days.some((x) => x.day === weekPick)) weekPick = '';
  const sig = JSON.stringify([locked, days.map((x) => [x.day, x.level, dayWords(x, t)]), weekPick]);
  if (box.dataset.sig === sig) return;
  box.dataset.sig = sig; box.hidden = locked;
  days.forEach((x, i) => {   /* the seven buttons stay the same elements: a finger can slide over them */
    let b = box.children[i]; const w = dayWords(x, t);
    if (!b) { b = h('button', { type: 'button', class: 'p-day' + (i ? '' : ' today') }, h('span', { 'aria-hidden': 'true' }), h('span', { class: 'p-dm', 'aria-hidden': 'true' })); b.addEventListener('click', () => { if (slid) return; pick(weekPick === b.dataset.day ? '' : b.dataset.day); }); box.appendChild(b); }
    b.dataset.day = x.day; b.dataset.level = x.level.toFixed(3); b.setAttribute('aria-pressed', String(weekPick === x.day)); b.setAttribute('aria-label', `${w.day}: ${w.text}`);
    b.firstChild.textContent = i ? WD[parseDay(x.day).getDay()] : 'Today';
    const owed = x.late.concat(x.bills).reduce((c, r) => c + r.b.amount, 0), m = b.lastChild; b.dataset.layers = x.late.length + x.bills.length + x.dates.length; m.className = 'p-dm' + (x.late.length && !x.hours ? ' late' : '');
    m.textContent = x.hours ? `${Math.round(x.hours * 10) / 10} h` : owed ? (owed < 1e4 ? usd(owed) : '$') : x.dates.length ? (x.dates.length === 1 ? '1 date' : x.dates.length + ' dates') : '';
  });
  line.textContent = ''; line.hidden = !weekPick; $('#pNext').hidden = !!weekPick;
  if (weekPick) { const w = dayWords(days.find((x) => x.day === weekPick), t); line.appendChild(h('p', { class: 'hs-k', text: w.day })); line.appendChild(h('p', { class: 'hs-line', text: w.text })); }
  const hrs = days.reduce((a, x) => a + x.hours, 0), due = days.reduce((a, x) => a + x.bills.reduce((c, r) => c + r.b.amount, 0), 0);
  $('#pWeekSum').textContent = [hrs ? `${Math.round(hrs * 10) / 10} h of work` : '', due ? `${usd(due)} due` : ''].filter(Boolean).join(' · ');
  if (GL) GL.set(days.map((x) => (locked ? { v: 0, n: 0, late: 0 } : { v: x.level, n: x.late.length + x.bills.length + x.dates.length, late: x.late.length })), days.findIndex((x) => x.day === weekPick));
}
/* slide a finger along the glass: each day reads itself out */
let slid = false;
(() => {
  const box = $('#pWeek'); let x0 = 0, on = false;
  box.addEventListener('pointerdown', (e) => { on = true; slid = false; x0 = e.clientX; if (e.target.releasePointerCapture && e.target.hasPointerCapture && e.target.hasPointerCapture(e.pointerId)) e.target.releasePointerCapture(e.pointerId); });
  W.addEventListener('pointermove', (e) => {
    if (!on || (!slid && Math.abs(e.clientX - x0) < 12)) return; slid = true;
    const b = [...box.children].find((c) => { const q = c.getBoundingClientRect(); return e.clientX >= q.left && e.clientX < q.right; }); if (b) pick(b.dataset.day);
  }, { passive: true });
  for (const n of ['pointerup', 'pointercancel']) W.addEventListener(n, () => { on = false; setTimeout(() => { slid = false; }, 0); });
})();

/** the glass itself. The still / loop is the empty glass (the film's last picture); hs-personal-light.webp is only the LIGHT of seven full
 *  days (same camera, colour + alpha), so a column shows it from its foot up to its own level, mirrored in the water. The numbers below are
 *  the camera's (tools/films/intros/week.py), in units of a 402 px wide picture. */
function glass(el) {
  const V = W.HS; if (!V || !el) return null;
  const C = Array.from({ length: 7 }, (_, i) => { const s = 1 - .34 * i / 6; return { x: 46 + 51.6 * i, s, half: 20.7 * s, in: 14.6 * s, top: 232 - 128 * s, foot: 232 + 89 * s, base: 232 + 104 * s, o: 46 + 51.6 * i }; });   /* o: where it stands on the screen; on a phone that is where the camera has it */
  const WIDE = W.matchMedia('(min-width: 700px)');
  const IW = 402, PH = 874, IH = 640, HOR = 232, lv = new Array(7).fill(0), al = new Array(7).fill(1), ly = new Array(7).fill(0); let nl = new Array(7).fill(0), late = nl.slice(), to = lv.slice(), sel = -1, dirty = true, L = null, T = null, first = true, img = new Image(), ok = false;
  img.decoding = 'async'; img.onload = () => { ok = true; dirty = true; view.redraw(); };
  /** phone: the picture as it was filmed. From 700 px up the seven tubes are set out again over the wide hero (personal-wide.css): beside the
   *  words on a computer, above them on an upright iPad. Same tubes, same scale both ways, only the space between them grows. */
  const geo = (w, H) => {
    if (!WIDE.matches) { const k = Math.max(w / IW, H / PH); C.forEach((c) => { c.o = c.x; }); return { k, ox: (w - IW * k) / 2, oy: 0, ow: IW, pitch: 51.6 }; }
    const side = w >= 1000, gut = $('#pSay').offsetLeft || 36, top = side ? .12 : .11, k = (side ? .66 : .42) * H / 232, a = side ? Math.max(w * .37, gut + 330 + Math.max(0, w - 1440) * .15) : gut + 24 * k, b = w - (side ? Math.max(60, gut * .5) : gut) - 20 * k;
    C.forEach((c, i) => { c.o = (a + (b - a) * i / 6) / k; }); return { k, ox: 0, oy: top * H - 104 * k, ow: w / k, pitch: (b - a) / 6 / k, words: side ? a - 21 * k - 28 - gut : 0 };
  };
  /** the empty glass for the wide hero, drawn once per size: the picture's own background carried to both edges, then each tube with its reflection */
  let G = null, gk = '';
  function backdrop(w, H, m) {
    const im = el.querySelector('img'), dp = Math.min(2, W.devicePixelRatio || 1), key = [w, H, dp].join(); if (!WIDE.matches || !im || !im.naturalWidth || key === gk) return; gk = key;
    if (!G) { G = D.createElement('canvas'); G.setAttribute('aria-hidden', 'true'); el.insertBefore(G, el.firstChild); }
    G.width = Math.round(w * dp); G.height = Math.round(H * dp); const g = G.getContext('2d'), sx = im.naturalWidth / IW, q = D.createElement('canvas'), z = q.getContext('2d'), hw = 30; g.setTransform(dp, 0, 0, dp, 0, 0); g.imageSmoothingQuality = 'high';
    g.drawImage(im, 393 * sx, 0, 7 * sx, im.naturalHeight, 0, m.oy, w, PH * m.k);
    q.width = Math.ceil(hw * 2 * m.k * dp); q.height = Math.ceil(PH * m.k * dp);
    for (const c of C) {
      z.globalCompositeOperation = 'source-over'; z.clearRect(0, 0, q.width, q.height); z.drawImage(im, (c.x - hw) * sx, 0, hw * 2 * sx, im.naturalHeight, 0, 0, q.width, q.height);
      z.globalCompositeOperation = 'destination-in'; const e = z.createLinearGradient(0, 0, q.width, 0), f = Math.max(.12, (hw - c.half * 1.08) / (hw * 2)); e.addColorStop(0, 'rgba(0,0,0,0)'); e.addColorStop(f, '#000'); e.addColorStop(1 - f, '#000'); e.addColorStop(1, 'rgba(0,0,0,0)'); z.fillStyle = e; z.fillRect(0, 0, q.width, q.height);
      g.drawImage(q, (c.o - hw) * m.k, m.oy, hw * 2 * m.k, PH * m.k);
    }
  }
  const disc = (g, c, y, d, fill, glow, th) => { const rx = c.in * d, ry = Math.max(.7, c.in * Math.abs(HOR - y) / 500) * d; g.save(); g.shadowColor = glow; g.shadowBlur = 9 * d; g.fillStyle = fill; g.beginPath(); g.ellipse(c.o * d, y * d, rx, ry + th * d, 0, 0, 7); g.fill(); g.restore(); };
  /** the bills and dates of a day: thin plates of light over his hours, the overdue ones red and lowest */
  function layers(g, c, i, d, y) {
    const n = Math.ceil(ly[i] - .02), gap = 8.5 * c.s;
    for (let j = 0; j < n; j++) {
      const red = j < late[i], yy = y - gap * (j + .9), a = al[i] * Math.min(1, ly[i] - j); g.globalAlpha = a;
      disc(g, c, yy, d, red ? 'rgba(255,150,150,.96)' : 'rgba(236,255,252,.96)', red ? 'rgba(255,90,90,.95)' : 'rgba(90,255,225,.95)', 1.1 * c.s);
      g.globalAlpha = a * .22 * Math.max(0, 1 - (c.base - yy) / 90); disc(g, c, 2 * c.base - yy, d, red ? 'rgba(255,150,150,.9)' : 'rgba(190,255,244,.9)', 'rgba(0,0,0,0)', 1.4 * c.s);
    }
    g.globalAlpha = 1;
  }
  function build(d) {   /* the light at its present levels, at the canvas's own sharpness */
    const g = L.getContext('2d'), q = T.getContext('2d'), sx = img.naturalWidth / IW; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, L.width, L.height);
    if (L.ow !== IW) C.forEach((c, i) => {   /* wide: every filled day also lights the air around it */
      if (lv[i] < .02) return; const R = 150 * d, v = g.createRadialGradient(c.o * d, 215 * d, 0, c.o * d, 215 * d, R); v.addColorStop(0, `rgba(40,214,196,${(.2 * lv[i] * al[i]).toFixed(3)})`); v.addColorStop(.45, `rgba(24,150,150,${(.07 * lv[i] * al[i]).toFixed(3)})`); v.addColorStop(1, 'rgba(10,90,96,0)'); g.fillStyle = v; g.fillRect(c.o * d - R, 215 * d - R, 2 * R, 2 * R);
    });
    C.forEach((c, i) => {
      if (lv[i] < .004) { layers(g, c, i, d, c.foot); return; }
      const y = c.foot - lv[i] * (c.foot - c.top), mir = 2 * c.base - y, x0 = c.x - 25.8, y0 = Math.max(0, y - 18), y1 = Math.min(IH, mir + 16), cw = 51.6 * d, ch = (y1 - y0) * d;
      q.setTransform(1, 0, 0, 1, 0, 0); q.globalCompositeOperation = 'source-over'; q.clearRect(0, 0, T.width, T.height);
      q.drawImage(img, x0 * sx, y0 * sx, 51.6 * sx, (y1 - y0) * sx, 0, 0, cw, ch); q.globalCompositeOperation = 'destination-in';
      const fade = (ga, a, b) => { const v = q.createLinearGradient(...ga); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(a, '#000'); v.addColorStop(b, '#000'); v.addColorStop(1, 'rgba(0,0,0,0)'); q.fillStyle = v; q.fillRect(0, 0, cw, ch); };
      const at = (yy) => Math.min(1, Math.max(0, (yy - y0) / (y1 - y0))), hw = c.in * d, px0 = (c.o - 25.8) * d, py0 = y0 * d, cx = cw / 2;
      fade([0, 0, 0, ch], Math.min(.49, at(y + 34)), Math.max(.5, at(mir - 34))); g.globalAlpha = al[i] * Math.min(1, lv[i] / .05);
      /* outside the tube the glow has no edge at all; inside it the light ends sharp at its surface */
      const tube = (inside) => { g.save(); g.beginPath(); if (!inside) g.rect(px0, py0, cw, ch); g.rect(px0 + cx - hw, y * d, hw * 2, (mir - y) * d); g.clip('evenodd'); g.drawImage(T, 0, 0, cw, ch, px0, py0, cw, ch); g.restore(); };
      const keep = q.globalCompositeOperation; fade([0, 0, cw, 0], .16, .84); tube(false);
      q.globalCompositeOperation = 'source-over'; q.clearRect(0, 0, cw, ch); q.drawImage(img, x0 * sx, y0 * sx, 51.6 * sx, (y1 - y0) * sx, 0, 0, cw, ch); q.globalCompositeOperation = keep; fade([0, y * d - py0 - 1, 0, ch], .004, Math.max(.5, 1 - 44 / (y1 - y))); tube(true);
      /* its surface: a bright skin, seen from just below or above */
      disc(g, c, y, d, 'rgba(226,255,249,.94)', 'rgba(120,255,230,.9)', .9); layers(g, c, i, d, y);
    });
    g.globalAlpha = 1;
  }
  function draw(x, w, H, t, dt) {
    const m = geo(w, H), { k, ox, oy, ow } = m, d = Math.min(3, k * Math.min(3, W.devicePixelRatio || 1)); backdrop(w, H, m);
    if (!L || Math.abs(L.d - d) > .01 || L.ow !== ow) { L = D.createElement('canvas'); L.d = d; L.ow = ow; L.width = Math.ceil(ow * d); L.height = Math.ceil(IH * d); T = D.createElement('canvas'); T.width = Math.ceil(52 * d); T.height = L.height; dirty = true; }
    if (!ok) return;
    for (let i = 0; i < 7; i++) {
      const a = sel < 0 || sel === i ? 1 : .42, e = V.calm ? 1 : 1 - Math.exp(-dt * 4.2);
      if (Math.abs(to[i] - lv[i]) > .0008) { lv[i] += (to[i] - lv[i]) * e; dirty = true; } else if (lv[i] !== to[i]) { lv[i] = to[i]; dirty = true; }
      if (Math.abs(nl[i] - ly[i]) > .004) { ly[i] += (nl[i] - ly[i]) * e; dirty = true; } else if (ly[i] !== nl[i]) { ly[i] = nl[i]; dirty = true; }
      if (Math.abs(a - al[i]) > .01) { al[i] += (a - al[i]) * (V.calm ? 1 : 1 - Math.exp(-dt * 12)); dirty = true; }
    }
    if (dirty) { build(d); dirty = false; }
    x.drawImage(L, 0, 0, L.width, L.height, ox, oy, ow * k, IH * k);
    if (V.calm) return;
    x.globalCompositeOperation = 'lighter';   /* sparks rising through the light */
    for (let i = 0; i < 7; i++) if (lv[i] > .1) for (let j = 0; j < 4; j++) {
      const c = C[i], p = (t * (.07 + .017 * j) + i * .37 + j * .271) % 1, y = c.foot - p * lv[i] * (c.foot - c.top), px = c.o + Math.sin(t * .5 + i * 2 + j * 2.4) * c.half * .5, f = Math.sin(Math.PI * p) * al[i] * .8;
      x.fillStyle = `rgba(190,255,240,${(f * .22).toFixed(3)})`; x.beginPath(); x.arc(ox + px * k, y * k + oy, 2.6 * k * c.s, 0, 7); x.fill(); x.fillStyle = `rgba(240,255,252,${f.toFixed(3)})`; x.beginPath(); x.arc(ox + px * k, y * k + oy, .9 * k * c.s, 0, 7); x.fill();
    }
    x.globalCompositeOperation = 'source-over';
  }
  const view = V.view(el, { still: 'assets/hs-personal-full.webp?v=1', loop: WIDE.matches ? '' : 'assets/hs-personal-full.mp4?v=1', draw });
  { const im = el.querySelector('img'); if (im) im.addEventListener('load', () => view.redraw()); }
  img.src = 'assets/hs-personal-light.webp?v=1';
  function place() {   /* the seven buttons stand exactly on their columns */
    const box = $('#pWeek'), r0 = box.getBoundingClientRect(), r = el.getBoundingClientRect(), { k, ox, oy, pitch, words } = geo(r.width, r.height), foot = WIDE.matches ? 52 : 40; $('#pSay').style.width = words ? words + 'px' : '';   /* the words end before the first tube */
    [...box.children].forEach((b, i) => { const c = C[i], lx = r.left - r0.left + ox + (c.o - pitch / 2) * k, y0 = (c.top - 14) * k + oy; b.style.left = lx + 'px'; b.style.width = pitch * k + 'px'; b.style.top = y0 + 'px'; b.style.height = 350 * k + oy + foot - y0 + 'px'; });
  }
  try { new ResizeObserver(place).observe(el); } catch (e) { W.addEventListener('resize', place); }
  return { place, set(days, i) {
    nl = days.map((x) => Math.min(4, x.n)); late = days.map((x) => x.late); to = days.map((x, j) => Math.min(x.v, 1 - nl[j] * 8.5 / 217)); sel = i; place();   /* a full day still leaves room for its layers */
    if (first && days.some((x) => x.v || x.n)) { first = false; if (V.calm || (W.OlyOnce && !W.OlyOnce.first('hs:personal-fill'))) { for (let j = 0; j < 7; j++) { lv[j] = to[j]; ly[j] = nl[j]; } dirty = true; } }   /* the pour runs once per app open */
    if (V.calm) view.redraw();
  } };
}
function renderWork() {
  const now = Date.now(), o = nextShift(now), w = shiftWords(o, now), big = $('#pShiftBig');
  big.textContent = '';
  if (w) { big.appendChild(h('b', { text: w.big })); big.appendChild(h('span', { text: w.small })); } 
  $('#pWorkSum').textContent = !S.shifts.length ? 'Add yours' : S.shifts.length === 1 ? shiftSummary(S.shifts[0]).t.split(' · ')[0] : S.shifts.length + ' shifts';
  const ul = $('#pShifts'); ul.textContent = '';
  if (!S.shifts.length) ul.appendChild(empty('No shifts yet. Add them once: they count down here and show in the Planner.'));
  for (const sh of S.shifts) {
    const s = shiftSummary(sh);
    ul.appendChild(h('li', { class: 'p-item' }, h('div', { class: 'p-itx' }, h('span', { class: 'p-it', text: s.t }), h('span', { class: 'p-id', text: s.d })),
      h('button', { class: 'p-mini', type: 'button', 'aria-label': 'Edit shift ' + s.t, onclick: () => editShift(sh) }, 'Edit'),
      h('button', { class: 'p-mini p-x', type: 'button', 'aria-label': 'Remove shift ' + s.t, onclick: () => change(() => { S.shifts = S.shifts.filter((x) => x.id !== sh.id); }, 'Shift removed (and from the Planner)', true) }, '×')));
  }
}
let editingTiles = false, pending = null;   /* pending = a locked backup waiting for its passcode */
function iconBox(name) {
  const NS = 'http://www.w3.org/2000/svg', sv = D.createElementNS(NS, 'svg'), u = D.createElementNS(NS, 'use');
  sv.setAttribute('class', 'p-ico'); sv.setAttribute('aria-hidden', 'true'); sv.setAttribute('focusable', 'false');
  u.setAttribute('href', '#pi-' + name); sv.appendChild(u);
  const box = h('span', { class: 'p-mono', 'aria-hidden': 'true', 'data-icon': name }); box.appendChild(sv); return box;
}
function tileHref(t) { if (t.kind === 'tel') return 'tel:' + t.url.replace(/^tel:/i, ''); if (t.kind === 'sms') return 'sms:' + t.url.replace(/^sms:/i, ''); return t.url; }
function renderTiles() {
  const box = $('#pTiles'); box.textContent = '';
  for (const t of S.tiles) {
    const mono = iconBox(iconOf(t));
    const need = t.kind !== 'passwords' && !t.url;
    const a = h('a', { class: 'p-launch' + (need ? ' need' : ''), 'data-tile': t.id, title: t.label }, mono, h('span', { class: 'p-ll', text: t.label === 'Google Calendar' ? 'Google Cal' : t.label }), need ? h('span', { class: 'p-lh', text: 'Add link' }) : null);
    if (editingTiles) {
      a.setAttribute('role', 'button'); a.setAttribute('tabindex', '0');
      a.addEventListener('click', (e) => { e.preventDefault(); editTile(t); });
      box.appendChild(h('div', { class: 'p-tw' }, a, h('button', { class: 'p-tdel', type: 'button', 'aria-label': 'Remove ' + t.label, onclick: () => change(() => { S.tiles = S.tiles.filter((x) => x.id !== t.id); }, t.label + ' removed', true) }, '×')));
      continue;
    }
    if (t.kind === 'passwords') { a.href = '#security'; a.addEventListener('click', () => { showPwHow(true); }); }
    else if (need) { a.setAttribute('role', 'button'); a.setAttribute('tabindex', '0'); a.addEventListener('click', (e) => { e.preventDefault(); editTile(t); }); }
    else {
      a.href = tileHref(t);
      if (/^https?:/i.test(t.url)) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
      if (t.kind === 'app' && t.web) a.addEventListener('click', () => { const t0 = Date.now(); setTimeout(() => { if (!D.hidden && Date.now() - t0 < 2500) location.href = t.web; }, 1200); });
    }
    box.appendChild(a);
  }
  if (editingTiles) box.appendChild(h('button', { class: 'p-launch p-addt', type: 'button', onclick: () => editTile(null) }, iconBox('plus'), h('span', { class: 'p-ll', text: 'Add tile' })));
  if (!S.tiles.length && !editingTiles) box.appendChild(h('p', { class: 'p-muted', text: 'No tiles. Tap Edit to add Gmail, your bank or a favourite contact.' }));
}
function renderBills() {
  const t = today(), bt = billTotals(t), k = $('#pBillKpi'); k.textContent = '';
  k.appendChild(h('div', { class: 'p-kpi' }, h('span', { text: 'Next 7 days' }), h('b', { text: usd(bt.sum7) }), h('small', { text: bt.n7 === 1 ? '1 bill' : bt.n7 + ' bills' })));
  k.appendChild(h('div', { class: 'p-kpi' }, h('span', { text: 'Every month' }), h('b', { text: usd(bt.month) }), h('small', { text: bt.repeats === 1 ? '1 repeating bill' : bt.repeats + ' repeating bills' })));
  k.hidden = !S.bills.length;
  $('#pBillsSum').textContent = !S.bills.length ? 'Add yours' : bt.late ? (bt.late === 1 ? '1 overdue' : bt.late + ' overdue') : bt.n7 ? usd(bt.sum7) + ' this week' : bt.month ? usd(bt.month) + ' a month' : S.bills.length === 1 ? '1 bill' : S.bills.length + ' bills';
  const ul = $('#pBills'); ul.textContent = '';
  if (!S.bills.length) ul.appendChild(empty('No bills yet. Add rent, phone, car, subscriptions: you will see what is due this week.'));
  for (const r of bt.rows) {
    const b = r.b, badge = r.inDays < 0 ? ['late', 'Overdue'] : r.inDays <= 3 ? ['warn', r.inDays === 0 ? 'Today' : daysWords(r.inDays)] : r.inDays <= 7 ? ['soon', daysWords(r.inDays)] : null;
    ul.appendChild(h('li', { class: 'p-item' },
      rowText(b.name, () => editBill(b, r.due), h('span', { class: 'p-it' }, b.name, badge ? h('em', { class: 'p-badge ' + badge[0], text: badge[1] }) : null),
        h('span', { class: 'p-id' }, `${fmtDay(r.due)}${b.every === 'once' ? '' : ' · every ' + b.every}${b.autopay ? ' · autopay' : ''} · `, h('u', { text: 'Edit' }))),
      h('b', { class: 'p-amt', text: usd(b.amount) }),
      h('button', { class: 'p-mini', type: 'button', 'aria-label': 'Mark ' + b.name + ' paid', onclick: () => payBill(b.id, r.due) }, 'Paid'),
      h('button', { class: 'p-mini p-x', type: 'button', 'aria-label': 'Remove ' + b.name, onclick: () => change(() => { S.bills = S.bills.filter((x) => x.id !== b.id); }, b.name + ' removed', true) }, '×')));
  }
}
function renderDates() {
  $('#pDatesSum').textContent = S.dates.length ? (S.dates.length === 1 ? '1 date' : S.dates.length + ' dates') : 'Add yours';
  const ul = $('#pDates'); ul.textContent = '';
  if (!S.dates.length) ul.appendChild(empty('Nothing yet. Add your licence, registration, insurance, passport, lease and birthdays: you get a heads-up at 30 and 7 days.'));
  for (const r of dateRows(today())) {
    const x = r.x, badge = r.inDays < 0 ? ['late', 'Expired'] : r.inDays <= 7 ? ['warn', r.inDays === 0 ? 'Today' : r.inDays + ' days'] : r.inDays <= 30 ? ['soon', r.inDays + ' days'] : null;
    ul.appendChild(h('li', { class: 'p-item' },
      rowText(x.name, () => editDate(x), h('span', { class: 'p-it' }, x.name, badge ? h('em', { class: 'p-badge ' + badge[0], text: badge[1] }) : null),
        h('span', { class: 'p-id' }, `${fmtDay(r.d)}${badge ? '' : ' · ' + daysWords(r.inDays)}${x.yearly ? ' · every year' : ''} · `, h('u', { text: 'Edit' }))),
      h('button', { class: 'p-mini p-x', type: 'button', 'aria-label': 'Remove ' + x.name, onclick: () => change(() => { S.dates = S.dates.filter((y) => y.id !== x.id); }, x.name + ' removed', true) }, '×')));
  }
}
function renderNotes() {
  const ul = $('#pNotes'); ul.textContent = '';
  $('#pNotesSum').textContent = S.notes.length ? String(S.notes.length) : '';
  const list = S.notes.slice().sort((a, b) => (b.pin - a.pin) || b.at - a.at);
  if (!list.length) ul.appendChild(empty('No notes. Type above and Save: pin the ones you need often.'));
  for (const n of list) {
    ul.appendChild(h('li', { class: 'p-item p-note' + (n.pin ? ' pinned' : '') },
      rowText('note', () => editNote(n), h('span', { class: 'p-nt', text: n.text }), h('span', { class: 'p-id' }, (n.pin ? 'Pinned · ' : '') + new Date(n.at || Date.now()).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) + ' · ', h('u', { text: 'Edit' }))),
      h('button', { class: 'p-mini', type: 'button', 'aria-pressed': String(n.pin), 'aria-label': (n.pin ? 'Unpin' : 'Pin') + ' note', onclick: () => change(() => { n.pin = !n.pin; }) }, n.pin ? 'Unpin' : 'Pin'),
      h('button', { class: 'p-mini p-x', type: 'button', 'aria-label': 'Delete note', onclick: () => change(() => { S.notes = S.notes.filter((x) => x.id !== n.id); }, 'Note deleted', true) }, '×')));
  }
}
function renderSpots() {
  const ul = $('#pSpots'); ul.textContent = '';
  $('#pSpotsSum').textContent = S.spots.length ? String(S.spots.length) : '';
  if (!S.spots.length) ul.appendChild(empty('Spare key, car title, warranty papers: note where they are, find them in seconds.'));
  for (const s of S.spots) ul.appendChild(h('li', { class: 'p-item' }, rowText(s.what, () => editSpot(s), h('span', { class: 'p-it', text: s.what }), h('span', { class: 'p-id' }, s.where + ' · ', h('u', { text: 'Edit' }))),
    h('button', { class: 'p-mini p-x', type: 'button', 'aria-label': 'Remove ' + s.what, onclick: () => change(() => { S.spots = S.spots.filter((x) => x.id !== s.id); }, s.what + ' removed', true) }, '×')));
}
function secScore() {
  const t = today(); let got = 0, of = 0;
  for (const a of S.security) { of += 4; got += (a.twoStep ? 1 : 0) + (a.unique ? 1 : 0) + (a.codes ? 1 : 0) + (a.checked && daysBetween(a.checked, t) <= 180 ? 1 : 0); }
  return of ? Math.round(got / of * 100) : 0;
}
function renderSecurity() {
  const sc = secScore(), box = $('#pSecScore'); box.textContent = '';
  $('#pSecSum').textContent = !S.security.length ? '' : sc ? sc + '% locked down' : 'Start with Gmail';
  const tone = sc >= 80 ? 'good' : sc >= 50 ? 'mid' : 'low';
  box.appendChild(h('b', { class: 'p-sc ' + tone, text: sc + '%' }));
  box.appendChild(h('span', { text: sc >= 80 ? 'Locked down well. Re-check every 6 months.' : sc >= 50 ? 'Getting there. Turn on 2-step for the rest.' : 'Start with Gmail and your bank: 2-step on, a unique password.' }));
  const bar = h('i', { class: 'p-bar' }); bar.style.setProperty('--w', sc + '%'); box.appendChild(bar);
  const ul = $('#pSec'); ul.textContent = '';
  if (!S.security.length) ul.appendChild(empty('Add the accounts that matter: email, Apple ID, bank, prop firm.'));
  const t = today();
  for (const a of S.security) {
    const tg = (k, label, long) => h('button', { class: 'p-tog', type: 'button', 'aria-pressed': String(a[k]), 'aria-label': `${a.name}: ${long}`, onclick: () => change(() => { a[k] = !a[k]; }) }, h('i', { 'aria-hidden': 'true' }), label);
    const old = !a.checked || daysBetween(a.checked, t) > 180;
    ul.appendChild(h('li', { class: 'p-sitem' },
      h('div', { class: 'p-shead' }, h('span', { class: 'p-it', text: a.name }),
        h('button', { class: 'p-mini' + (old ? '' : ' done'), type: 'button', 'aria-label': `Mark ${a.name} checked today`, onclick: () => change(() => { a.checked = t; }) }, a.checked ? (old ? 'Checked ' + fmtDay(a.checked) + ' · again' : 'Checked ' + fmtDay(a.checked)) : 'Mark checked'),
        h('button', { class: 'p-mini p-x', type: 'button', 'aria-label': 'Remove ' + a.name, onclick: () => change(() => { S.security = S.security.filter((x) => x.id !== a.id); }, a.name + ' removed', true) }, '×')),
      h('div', { class: 'p-togs' }, tg('twoStep', '2-step', '2-step verification on'), tg('unique', 'Unique', 'unique password'), tg('codes', 'Codes', 'recovery codes saved'))));
  }
}
function renderLock() {
  const on = !!LK, saved = lsGet(SAVED_KEY);
  $('#pBkSum').textContent = (on ? 'Locked · ' : 'Lock off · ') + (dayOk(saved) ? 'backup ' + fmtDay(saved).slice(4) : 'no backup');
  $('#pLockState').textContent = !cryptoOk() ? 'The lock needs a secure (https) page: it is not available here.' : on ? 'The lock is on: your personal data on this device is encrypted with your passcode. Shifts you show in the Planner stay readable there.' : 'The lock is off. Add a passcode to encrypt your personal data on this device.';
  $('#fPassL').textContent = on ? 'New passcode (to change it)' : 'New passcode (4+ characters)';
  $('#fPassB').textContent = on ? 'Change passcode' : 'Turn on the lock';
  $('#fPass').hidden = !cryptoOk();
  $('#pLockBtns').hidden = !on;
}
function render() {
  $('#pLock').hidden = !locked; $('#pApp').hidden = locked;   /* locked: the lists are drawn from the empty copy, so nothing of his stays behind the lock screen */
  renderToday(); renderWeek(); renderWork(); renderTiles(); renderBills(); renderDates(); renderNotes(); renderSpots(); renderSecurity(); renderLock();
  $('#pLead').textContent = saveOk ? '' : 'Could not save on this device (storage full or private mode). Download a backup.';
}

/* ------------------------------------------------------------------ forms */
function formErr(f, msg) { const e = $('.p-err', f); if (e) e.textContent = msg || ''; }
/* a form that also edits: its button's words when adding, when changing */
const FORM_WORDS = { fShift: ['Save shift', 'Save changes'], fBill: ['Save bill', 'Save changes'], fDate: ['Save date', 'Save changes'], fSpot: ['Save', 'Save changes'] };
function editForm(id, rec, vals) {
  const f = D.getElementById(id); openForm(id, false); openForm(id, true); f.dataset.edit = rec.id; $('button[type=submit]', f).textContent = FORM_WORDS[id][1];
  for (const k of Object.keys(vals)) { const el = f.elements[k]; if (el.type === 'checkbox') el.checked = !!vals[k]; else { if (el.tagName === 'SELECT' && ![...el.options].some((o) => o.value === vals[k])) el.add(new Option(vals[k], vals[k])); el.value = vals[k]; } }
  toView(f);
}
const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
function toView(el) { el.scrollIntoView({ block: 'center', behavior: still() ? 'auto' : 'smooth' }); }
const editBill = (b, due) => editForm('fBill', b, { name: b.name, amount: b.amount, due, every: b.every, cat: b.cat, autopay: b.autopay });
const editDate = (x) => editForm('fDate', x, { name: x.name, date: x.date, kind: x.kind, yearly: x.yearly });
const editSpot = (s) => editForm('fSpot', s, { what: s.what, where: s.where });
function editNote(n) { const f = F('fNote'); f.dataset.edit = n.id; f.elements.text.value = n.text; $('#fNoteB').textContent = 'Save changes'; f.elements.text.focus({ preventScroll: true }); toView(f); }
function openForm(id, on) {
  const f = D.getElementById(id); if (!f) return;
  f.hidden = !on; if (on) fold(f.closest('.p-fold'), true);
  const b = D.querySelector(`[data-open="${id}"]`); if (b) b.setAttribute('aria-expanded', String(on));
  if (on) { formErr(f, ''); const i = f.querySelector('input:not([type=radio]):not([type=checkbox]),textarea'); if (i) { try { i.focus({ preventScroll: true }); } catch (e) { /* */ } } }   /* in the same tap, or the iPhone keeps its keyboard down */
  else { f.reset(); delete f.dataset.edit; if (FORM_WORDS[id]) $('button[type=submit]', f).textContent = FORM_WORDS[id][0]; }
}
D.addEventListener('click', (e) => {
  const o = e.target.closest && e.target.closest('[data-open]'); if (o) { const f = D.getElementById(o.dataset.open); if (!f) return;   /* JARVIS's own button also carries data-open */ openForm(o.dataset.open, f.hidden); if (o.dataset.open === 'fShift') shiftKind(); return; }
  const c = e.target.closest && e.target.closest('[data-cancel]'); if (c) { const f = c.closest('form'); openForm(f.id, false); if (f.id === 'fShift') shiftKind(); }
});
const F = (id) => D.getElementById(id);
function shiftKind() {
  const f = F('fShift'), k = f.elements.kind.value;
  f.querySelectorAll('[data-for]').forEach((x) => { x.hidden = x.dataset.for !== k; });
}
F('fShift').addEventListener('change', (e) => { if (e.target.name === 'kind') shiftKind(); });
function editShift(sh) {
  const f = F('fShift'); openForm('fShift', true); f.dataset.edit = sh.id; $('button[type=submit]', f).textContent = FORM_WORDS.fShift[1];
  f.elements.kind.value = sh.kind; f.querySelectorAll('input[name=d]').forEach((c) => { c.checked = sh.days.includes(+c.value); });
  f.elements.date.value = sh.date; f.elements.start.value = sh.start; f.elements.end.value = sh.end; f.elements.place.value = sh.place; f.elements.planner.checked = sh.planner;
  shiftKind(); toView(f);
}
F('fShift').addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target, k = f.elements.kind.value, days = [...f.querySelectorAll('input[name=d]:checked')].map((c) => +c.value);
  const start = f.elements.start.value, end = f.elements.end.value, date = f.elements.date.value;
  if (!hmOk(start) || !hmOk(end) || start === end) return formErr(f, 'Pick a start and an end time.');
  if (k === 'weekly' && !days.length) return formErr(f, 'Pick at least one day.');
  if (k === 'once' && !dayOk(date)) return formErr(f, 'Pick the date.');
  const id = f.dataset.edit;
  const rec = { kind: k, days: k === 'weekly' ? days : [], date: k === 'once' ? date : '', start, end, place: clip(f.elements.place.value, 60), planner: f.elements.planner.checked };
  change(() => {
    const old = id && S.shifts.find((x) => x.id === id);
    if (old) Object.assign(old, rec); else S.shifts.push({ id: newId('k'), from: today(), ...rec });
  }, id ? 'Shift updated' + (rec.planner ? ' (Planner too)' : '') : 'Shift saved' + (rec.planner ? ': it is in the Planner too' : ''));
  openForm('fShift', false); shiftKind();
});
F('fBill').addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target, name = clip(f.elements.name.value, 40), amount = +f.elements.amount.value, due = f.elements.due.value;
  if (!name) return formErr(f, 'Give it a name.');
  if (!(amount >= 0)) return formErr(f, 'Type the amount.');
  if (!dayOk(due)) return formErr(f, 'Pick the next due date.');
  const id = f.dataset.edit, rec = { name, amount: Math.round(amount * 100) / 100, due, every: f.elements.every.value, cat: f.elements.cat.value, autopay: f.elements.autopay.checked, dom: +due.slice(8) };
  change(() => { const old = id && S.bills.find((x) => x.id === id); if (old) { if (due === nextDue(old, today()) && old.dom) rec.dom = old.dom; Object.assign(old, rec); } else S.bills.push({ id: newId('b'), ...rec }); }, name + (id ? ' updated' : ' saved'), true);
  openForm('fBill', false);
});
F('fDate').addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target, name = clip(f.elements.name.value, 40), date = f.elements.date.value;
  if (!name || !dayOk(date)) return formErr(f, 'Type what it is and pick the date.');
  const id = f.dataset.edit, rec = { name, date, kind: f.elements.kind.value, yearly: f.elements.yearly.checked };
  change(() => { const old = id && S.dates.find((x) => x.id === id); if (old) Object.assign(old, rec); else S.dates.push({ id: newId('d'), ...rec }); }, name + (id ? ' updated' : ' saved'), true);
  openForm('fDate', false);
});
F('fDate').elements.kind.addEventListener('change', (e) => { if (e.target.value === 'Birthday') F('fDate').elements.yearly.checked = true; });
F('fNote').addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target, text = clipML(f.elements.text.value, 2000); if (!text) return;
  const id = f.dataset.edit;
  change(() => { const old = id && S.notes.find((x) => x.id === id); if (old) old.text = text; else S.notes.push({ id: newId('n'), text, pin: false, at: Date.now() }); }, id ? 'Note updated' : 'Note saved', true);
  f.reset(); delete f.dataset.edit; $('#fNoteB').textContent = 'Save note';
});
F('fSpot').addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target, what = clip(f.elements.what.value, 40), where = clip(f.elements.where.value, 80); if (!what || !where) return;
  const id = f.dataset.edit;
  change(() => { const old = id && S.spots.find((x) => x.id === id); if (old) Object.assign(old, { what, where }); else S.spots.push({ id: newId('w'), what, where }); }, what + (id ? ' updated' : ' saved'), true);
  openForm('fSpot', false);
});
F('fSec').addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target, name = clip(f.elements.name.value, 30); if (!name) return;
  change(() => { S.security.push({ id: newId('s'), name, twoStep: false, unique: false, codes: false, checked: '' }); }, name + ' added');
  openForm('fSec', false);
});

/* ------------------------------------------------------------------ quick add: a few words, read back before they save */
const ASK = { '': 'Shift, bill or date', shift: 'Work Mon to Fri 9-5', bill: 'Phone 45 the 12th', date: 'Passport Jun 3' };
let want = '';
/* two more things the box files by itself: 'paid rent' ticks that bill off, 'spare key is in the drawer' goes to Where things are */
function quickMore(text) {
  const s = clip(text, 200); let m;
  if ((m = /^(?:paid|pay|i paid)(?: the| my)? (.+)$/i.exec(s))) { const w = m[1].replace(/ bill$/i, '').toLowerCase(), hit = billRows(today()).filter((r) => r.b.name.toLowerCase() === w || r.b.name.toLowerCase().startsWith(w + ' ')); if (hit.length) return { kind: 'paid', rec: { id: hit[0].b.id, name: hit[0].b.name, amount: hit[0].b.amount, due: hit[0].due } }; }
  if ((m = /^(?:the |my )?(.{2,40}?) (?:is|are) ((?:in|on|under|behind|inside|above|next to|at) .{2,80})$/i.exec(s)) && !/\d/.test(m[2])) return { kind: 'spot', rec: { what: cap(m[1]), where: cap(m[2]) } };
  return null;
}
const quick = () => { const n = new Date(), x = want ? null : quickMore(F('pQ').value); return x || parseQuick(F('pQ').value, today(), want, `${pad(n.getHours())}:${pad(n.getMinutes())}`); };
function quickWords(q) {
  const r = q.rec;
  if (q.kind === 'shift') return 'Shift: ' + shiftSummary({ ...r, planner: false }).t + (r.place ? ' · ' + r.place : '');
  if (q.kind === 'bill') return `Bill: ${r.name} ${usd(r.amount)} · ${fmtDay(r.due)}${r.every === 'once' ? ' · just once' : ' · every ' + r.every}`;
  if (q.kind === 'date') return `Date: ${r.name} · ${fmtDay(r.date)}${r.date.slice(0, 4) === today().slice(0, 4) ? '' : ' ' + r.date.slice(0, 4)}${r.yearly ? ' · every year' : ''}`;
  if (q.kind === 'paid') return `Paid: ${r.name} ${usd(r.amount)} · ${fmtDay(r.due)}`;
  if (q.kind === 'spot') return `Where things are: ${r.what} · ${r.where}`;
  return 'Note: ' + clip(r.text, 80);
}
/* only the day is missing: Today, 1st, 15th or a picked day goes in after his words. dayBase = his words while the phone's date wheel is open */
let dayBase = '';
function putDay(d, words) { F('pQ').value = `${words} ${d}`; quickSay(); }
const mdy = (d) => { const [y, m, x] = d.split('-').map(Number); return `${m}/${x}/${y}`; };
D.querySelectorAll('[data-day-put]').forEach((b) => b.addEventListener('click', () => { const v = b.dataset.dayPut; dayBase = ''; putDay(v === 'today' ? mdy(today()) : v, F('pQ').value.trim()); }));
$('#pDayPick').addEventListener('input', (e) => { if (!e.target.value) return; dayBase = dayBase || F('pQ').value.trim(); putDay(mdy(e.target.value), dayBase); });
$('#pDayPick').addEventListener('blur', (e) => { e.target.value = ''; dayBase = ''; quickSay(); });
function quickSay() {
  const q = quick(), say = $('#pQSay'); say.className = 'p-qs' + (q && q.need ? ' need' : q ? ' ok' : '');
  say.textContent = q ? (q.need || quickWords(q)) : 'It files itself.';
  $('#pDay').hidden = !(dayBase || (q && q.ask === 'day')); $('#pWant').hidden = !$('#pDay').hidden;
}
function setWant(k) { want = k; D.querySelectorAll('[data-want]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.want === k))); F('pQ').placeholder = ASK[k]; quickSay(); }
D.querySelectorAll('[data-want]').forEach((b) => b.addEventListener('click', () => { setWant(want === b.dataset.want ? '' : b.dataset.want); F('pQ').focus({ preventScroll: true }); }));
F('pQ').addEventListener('input', () => { dayBase = ''; quickSay(); });
F('pQ').addEventListener('focus', () => { $('#fQuick').dataset.typing = '1'; });   /* the three kinds show once he is typing */
quickSay();
F('fQuick').addEventListener('submit', (e) => {
  e.preventDefault();
  const q = quick(); if (!q) { F('pQ').focus({ preventScroll: true }); return; }
  if (q.need) { quickSay(); F('pQ').focus({ preventScroll: true }); return; }
  const said = quickWords(q).replace(/^[A-Z][a-z ]+: /, ''), where = { shift: 'Work schedule', bill: 'Bills', date: 'Important dates', spot: 'Where things are', note: 'Notes' }[q.kind]; dayBase = '';
  if (q.kind === 'paid') { payBill(q.rec.id, q.rec.due); F('pQ').value = ''; setWant(''); F('pQ').blur(); delete $('#fQuick').dataset.typing; return; }
  weekPick = '';
  change(() => {
    if (q.kind === 'shift') S.shifts.push({ id: newId('k'), from: today(), ...q.rec });
    else if (q.kind === 'bill') S.bills.push({ id: newId('b'), ...q.rec, dom: +q.rec.due.slice(8) });
    else if (q.kind === 'date') S.dates.push({ id: newId('d'), ...q.rec });
    else if (q.kind === 'spot') S.spots.push({ id: newId('w'), ...q.rec });
    else S.notes.push({ id: newId('n'), text: q.rec.text, pin: false, at: Date.now() });
  }, `Saved in ${where}: ${said}`, true);
  F('pQ').value = ''; setWant(''); F('pQ').blur(); delete $('#fQuick').dataset.typing;
});

/* ------------------------------------------------------------------ folded sections: a tap, a link (#bills, #security ...) or his edit opens one */
function fold(sec, on) { const b = sec && $('.p-ft', sec); if (!b) return; b.setAttribute('aria-expanded', String(on)); D.getElementById(b.getAttribute('aria-controls')).hidden = !on; }
D.querySelectorAll('.p-ft').forEach((b) => b.addEventListener('click', () => fold(b.closest('.p-fold'), b.getAttribute('aria-expanded') !== 'true')));
function openHash(id, jump) { if (!/^[a-zA-Z]{2,20}$/.test(id)) return; const el = D.getElementById(id), sec = el && el.closest('.p-fold'); if (sec) fold(sec, true); if (jump && el && !locked) (sec || el).scrollIntoView({ block: 'start' }); }
D.addEventListener('click', (e) => { const a = e.target.closest && e.target.closest('a[href^="#"]'); if (a) openHash(a.getAttribute('href').slice(1)); });
W.addEventListener('hashchange', () => openHash(location.hash.slice(1), true));

/* tiles */
$('#pTilesEdit').addEventListener('click', (e) => { editingTiles = !editingTiles; e.currentTarget.setAttribute('aria-pressed', String(editingTiles)); e.currentTarget.textContent = editingTiles ? 'Done' : 'Edit'; if (!editingTiles) openForm('fTile', false); renderTiles(); });
function tileWhat() { const f = F('fTile'), k = f.elements.kind.value; $('#fTileWhat').textContent = k === 'tel' ? 'Phone number' : k === 'sms' ? 'Phone number to text' : 'Link (https://...)'; f.elements.url.inputMode = k === 'link' ? 'url' : 'tel'; }
F('fTile').elements.kind.addEventListener('change', tileWhat);
function editTile(t) {
  const f = F('fTile'); openForm('fTile', true);
  if (t) {
    f.dataset.edit = t.id; f.elements.label.value = t.label;
    f.elements.kind.value = t.kind === 'tel' || t.kind === 'sms' ? t.kind : 'link';
    f.elements.url.value = t.kind === 'tel' || t.kind === 'sms' ? t.url.replace(/^(tel|sms):/i, '') : t.url;
    f.elements.kind.disabled = t.kind === 'app' || t.kind === 'passwords'; f.elements.url.disabled = t.kind === 'passwords' || t.kind === 'app';
  } else { f.elements.kind.disabled = false; f.elements.url.disabled = false; }
  tileWhat();
}
F('fTile').addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target, label = clip(f.elements.label.value, 24), id = f.dataset.edit, old = id && S.tiles.find((x) => x.id === id);
  if (!label) return formErr(f, 'Give it a name.');
  let kind = old && (old.kind === 'app' || old.kind === 'passwords') ? old.kind : f.elements.kind.value, url = clip(f.elements.url.value, 300);
  if (kind === 'tel' || kind === 'sms') { const num = url.replace(/[^\d+*#]/g, ''); if (num.length < 3) return formErr(f, 'Type the phone number.'); url = kind + ':' + num; }
  else if (kind === 'link') { if (url && !/^[a-z][\w+.-]*:/i.test(url)) url = 'https://' + url; url = safeUrl(url); if (!url) return formErr(f, 'Type a web address (https://...).'); }
  else if (kind === 'app') { url = old.url; }
  change(() => { if (old) { Object.assign(old, { label, kind, url: kind === 'passwords' ? '' : url }); if (kind === 'tel' || kind === 'sms' || !ICON_BY_ID[old.id]) old.icon = iconOf({ ...old, icon: kind === 'link' && ['phone', 'chat'].includes(old.icon) ? '' : old.icon }); } else S.tiles.push({ id: newId('t'), label, kind, url, web: '', icon: iconOf({ kind }) }); }, label + ' saved');
  openForm('fTile', false);
});
/* passwords help */
function showPwHow(on) { const b = $('#pPwOpen'), x = $('#pPwHow'); x.hidden = !on; b.setAttribute('aria-expanded', String(on)); }
$('#pPwOpen').addEventListener('click', () => showPwHow($('#pPwHow').hidden));
$('#pPwTry').href = 'App-prefs:PASSWORDS';
/* toast */
$('#pToastU').addEventListener('click', () => { const f = undoFn; undoFn = null; $('#pToast').hidden = true; if (f) f(); });

/* ------------------------------------------------------------------ lock */
async function setPasscode(pw) {
  if (!cryptoOk()) throw new Error('no crypto');
  const salt = crypto.getRandomValues(new Uint8Array(16)), key = await deriveKey(pw, salt, ITER);
  const rec = await seal(S, key, salt, ITER);
  /* the older copies kept on this device (before a restore, an unreadable save) are encrypted with the same key: no plain text stays */
  for (const k of [PREV_KEY, BAD_KEY]) { const old = lsGet(k); if (!old || old.includes(KIND + '-lock')) continue; let o; try { o = JSON.parse(old); } catch (e) { o = { raw: old }; } if (!lsSet(k, JSON.stringify(await seal(o, key, salt, ITER)))) lsDel(k); }
  const prev = lsGet(KEY);
  if (!lsSet(LOCK_KEY, JSON.stringify(rec))) throw new Error('save');
  LK = { key, salt, iter: ITER }; locked = false;
  if (prev != null) lsDel(KEY);
  writeHome();
  return true;
}
async function removePasscode() { await saving; LK = null; const ok = lsSet(KEY, JSON.stringify(S)); if (ok) lsDel(LOCK_KEY); writeHome(); return ok; }
async function unlock(pw) {
  const rec = readLockRec(); if (!rec) { locked = false; return true; }
  const r = await open(rec, pw);
  S = norm(r.data); LK = { key: r.key, salt: r.salt, iter: r.iter }; locked = false; writeHome();
  return true;
}
function lockNow() {
  if (!readLockRec()) return;
  LK = null; S = blank(); locked = true; editingTiles = false; pending = null; toastOff();
  D.querySelectorAll('#pApp form').forEach((f) => { f.reset(); delete f.dataset.edit; if (D.querySelector(`[data-open="${f.id}"]`) || f.id === 'fTile' || f.id === 'fRestorePw') openForm(f.id, false); });
  $('#fNoteB').textContent = 'Save note'; $('#pTilesEdit').textContent = 'Edit'; $('#pTilesEdit').setAttribute('aria-pressed', 'false'); shiftKind(); setWant(''); weekPick = '';
  render(); W.scrollTo(0, 0);
}
F('fPass').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = e.target, a = f.elements.pw.value, b = f.elements.pw2.value;
  if (a.length < 4) return formErr(f, 'Use at least 4 characters.');
  if (a !== b) return formErr(f, 'The two passcodes do not match.');
  const was = !!LK;
  try { await saving; await setPasscode(a); try { W.localStorage.removeItem('jarvis.undo.secret.v1'); } catch (_) { /* none kept */ } f.reset(); formErr(f, ''); toast(was ? 'Passcode changed' : 'Lock on: your data is encrypted'); render(); } catch (err) { formErr(f, 'Could not turn on the lock on this device.'); }
});
$('#pLockNow').addEventListener('click', async () => { await saving; lockNow(); });
$('#pUnlockOff').addEventListener('click', async () => {
  if (!W.confirm('Turn the lock off? Your personal data will be stored without encryption on this device.')) return;
  await removePasscode(); toast('Lock off'); render();
});
F('pUnlock').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = e.target, err = $('#pUnlockErr'); err.textContent = '';
  try { await unlock(f.elements[0].value); f.reset(); syncPlanner(); render(); openHash(location.hash.slice(1), true); } catch (x) { err.textContent = 'Wrong passcode. Try again.'; }
});
$('#pErase').addEventListener('click', () => {
  if (!W.confirm('Erase all personal data on this device? This cannot be undone.')) return;
  const r = lsGet(LOCK_KEY); if (r) lsSet(PREV_KEY, r);
  lsDel(LOCK_KEY); lsDel(KEY); LK = null; S = blank(); locked = false; save(); syncPlanner(); fold(F('backup'), true); render(); toast('Erased. You can restore a backup below.');
});

/* ------------------------------------------------------------------ backup / restore */
async function exportBackup() {
  await saving;
  if (LK) { const rec = readLockRec(); return { kind: KIND + '-backup', v: V, exported: Date.now(), locked: true, enc: rec }; }
  return { kind: KIND + '-backup', v: V, exported: Date.now(), locked: false, data: S };
}
/** restore from a backup object: plain right away; a locked one needs its passcode. Keeps the current stored copy in ren.personal.prev. */
async function importBackup(obj, pw) {
  if (!isObj(obj) || obj.kind !== KIND + '-backup') throw new Error('This is not an Olympus Personal backup.');
  let data;
  if (obj.locked) { if (!pw) { const e = new Error('passcode'); e.need = true; throw e; } data = (await open(obj.enc, pw)).data; }
  else data = obj.data;
  if (!isObj(data) || data.kind !== KIND) throw new Error('The backup file is damaged.');
  await saving;
  const cur = lsGet(LOCK_KEY) || lsGet(KEY); if (cur) lsSet(PREV_KEY, cur);
  S = norm(data);
  await save();
  syncPlanner();
  return true;
}
$('#pBackup').addEventListener('click', async () => {
  const obj = await exportBackup();
  const blob = new Blob([JSON.stringify(obj, null, 1)], { type: 'application/json' });
  const a = h('a', { download: `olympus-personal-${today()}.json` }); a.href = URL.createObjectURL(blob);
  D.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  lsSet(SAVED_KEY, today()); renderLock();
  $('#pBkNote').textContent = 'Backup downloaded' + (obj.locked ? ' (encrypted: you need the passcode to restore it).' : '. It is not encrypted: keep it somewhere private.');
});
function restored(was) {
  const n = S.shifts.length + S.bills.length + S.dates.length + S.notes.length + S.spots.length;
  $('#pBkNote').textContent = 'Restored.'; render();
  toast(`Restored: ${n} ${n === 1 ? 'item' : 'items'}`, () => { if (locked) return; S = norm(JSON.parse(was)); save(); afterChange(); $('#pBkNote').textContent = ''; toast('Your earlier data is back'); });
}
$('#pRestore').addEventListener('change', async (e) => {
  const file = e.target.files && e.target.files[0]; e.target.value = '';
  if (!file) return;
  let obj; try { obj = JSON.parse(await file.text()); } catch (x) { $('#pBkNote').textContent = 'That file could not be read.'; return; }
  if (!W.confirm('Replace the personal data on this device with this backup? (The current copy is kept once, just in case.)')) return;
  const was = JSON.stringify(S);
  try { await importBackup(obj); restored(was); }
  catch (x) { if (x.need) { pending = obj; openForm('fRestorePw', true); } else $('#pBkNote').textContent = x.message || 'Could not restore.'; }
});
F('fRestorePw').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = e.target;
  const was = JSON.stringify(S);
  try { await importBackup(pending, f.elements.pw.value); pending = null; openForm('fRestorePw', false); restored(was); }
  catch (x) { formErr(f, 'Wrong passcode for this backup.'); }
});

/* ------------------------------------------------------------------ the Google slot (lane day-1219-google writes personal_google.js) */
function googlePlaceholder(el) {
  if (!el) return;
  el.textContent = '';
  el.appendChild(h('section', { class: 'p-gph', 'aria-label': 'Gmail and Google Calendar' },
    h('div', { class: 'p-head' }, h('h2', { text: 'Gmail + Calendar' }), h('em', { class: 'p-badge soon', text: 'Coming' })),
    h('p', { class: 'p-muted', text: 'Connect Gmail + Calendar here (coming): unread mail and your next event, right on this page. Until then, use the Gmail and Calendar tiles below.' })));
}
function googleSum() { const st = $('#pgState'); $('#pGoogleSum').textContent = G.live && G.unread != null ? G.unread + ' unread' : st ? st.textContent : 'Not set up'; }
function mountGoogle() {
  const el = D.getElementById('pGoogle');
  const back = /(^#|&)(access_token|error)=/.test(location.hash);   /* back from Google's sign-in: show what it said */
  if (back) fold(F('google'), true);
  import('./personal_google.js?v=1').then((m) => m.mount(el, { onCounts: (c) => {
    if (!isObj(c)) return;
    const ev = isObj(c.nextEvent) ? [c.nextEvent.title, c.nextEvent.when].filter(Boolean).join(', ') : c.nextEvent;
    G = { unread: Number.isFinite(+c.unread) && c.unread != null ? +c.unread : null, nextEvent: ev ? clip(ev, 80) : null, live: c.unread != null || !!ev };
    googleSum(); renderToday();
  } })).then(() => { googleSum(); if (back) F('google').scrollIntoView({ block: 'start' }); })
    .catch(() => { googlePlaceholder(el); googleSum(); });
}

/* ------------------------------------------------------------------ start */
function start() {
  load(); GL = glass($('#pView')); render();
  if (!locked) { syncPlanner(); writeHome(); }
  mountGoogle();
  openHash(location.hash.slice(1), true);
  setInterval(() => { if (!D.hidden && !locked) { renderToday(); renderWeek(); renderWork(); } }, 30000);
  W.addEventListener('storage', (e) => { if ((e.key === KEY || e.key === LOCK_KEY) && !LK) { load(); render(); } });
  D.addEventListener('visibilitychange', () => { if (!D.hidden && !locked) { renderToday(); renderWeek(); renderWork(); renderBills(); renderDates(); } });
}
start();

W.PERSONAL = {
  ready: () => true,
  data: () => JSON.parse(JSON.stringify(S)),
  locked: () => locked,
  nextShift: (ms) => { const o = nextShift(ms); return o ? { s: o.s, e: o.e, words: shiftWords(o, ms) } : null; },
  plannerEvents: () => plannerEvents(S.shifts),
  syncPlanner, setPasscode, removePasscode, unlock, lock: lockNow, exportBackup, importBackup, render,
};
