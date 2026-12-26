/* HABITS, the pure part (wave 12-26, lane p-habits). No DOM, no storage: node runs it (tests/test_w26_p_habits.mjs).
 * The habit list and the ticks are the planner's own: st.habits = [{ id, name, per: 'day' | 'week', target, created, archived }] and
 * st.habitLog = { 'YYYY-MM-DD': { habitId: 1 } }. Only what the planner does not have lives in the module's store (olympus.plx.habits):
 *   { v: 1, routines: [{ id, name, icon, from: 'HH:MM', to: 'HH:MM', days: 'all' | 'weekdays' | 'weekends', steps: [{ h: habitId, m: minutes }] }],
 *     checks: { 'YYYY-MM-DD': { sleep: hours, energy: 1..5 } } }
 * A habit sits in one routine at most. A step whose habit was deleted stays stored but is never shown, so Undo brings it back in its place. */

export const MIN_N = 10;          // days needed in EACH group before two groups are compared (fixed, never tuned to the data)
export const SLEEP_LINE = 7;      // "slept 7 hours or more" against "less than 7": a plain split, not advice
export const LOOK_BACK = 180;     // days the comparison looks at
export const ENERGY = ['', 'Empty', 'Low', 'Okay', 'Good', 'Great'];
export const DAYS = [['all', 'Every day'], ['weekdays', 'Mon to Fri'], ['weekends', 'Weekends']];
export const BLANK = { v: 1, routines: [], checks: {} };
export const RULE = 'One missed day never breaks a run. Two in a row do.';
export const RULE_WEEK = 'A weekly habit counts the weeks that reached their number.';

/* ---------- days (the same calendar math as plancore) ---------- */
const DAY = /^\d{4}-\d{2}-\d{2}$/, HM = /^([01]\d|2[0-3]):[0-5]\d$/;
const pad = (n) => String(n).padStart(2, '0');
const utc = (d) => { const [y, m, x] = d.split('-').map(Number); return Date.UTC(y, m - 1, x); };
const iso = (ms) => { const t = new Date(ms); return `${t.getUTCFullYear()}-${pad(t.getUTCMonth() + 1)}-${pad(t.getUTCDate())}`; };
export const okDay = (d) => typeof d === 'string' && DAY.test(d) && iso(utc(d)) === d;
export const addDays = (d, n) => iso(utc(d) + n * 864e5);
export const between = (a, b) => Math.round((utc(b) - utc(a)) / 864e5);
export const dow = (d) => new Date(utc(d)).getUTCDay();
export const monday = (d) => addDays(d, -((dow(d) + 6) % 7));
const min = (hm) => Number(hm.slice(0, 2)) * 60 + Number(hm.slice(3));
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const clip = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
export const did = (log, d, id) => !!(log && log[d] && log[d][id]);

/* ---------- the module's own store ---------- */
export function normRoutine(r, seen) {
  if (!isObj(r) || !clip(r.name, 40)) return null;
  const steps = [], used = seen || new Set();
  for (const s of Array.isArray(r.steps) ? r.steps : []) {
    const id = isObj(s) ? s.h : s; if (typeof id !== 'string' || !id || used.has(id)) continue;
    used.add(id); steps.push({ h: id, m: Math.min(180, Math.max(0, Math.round(Number(isObj(s) ? s.m : 0)) || 0)) });
  }
  return { id: clip(r.id, 24) || 'r', name: clip(r.name, 40), icon: clip(r.icon, 12), from: HM.test(r.from) ? r.from : '06:00', to: HM.test(r.to) ? r.to : '10:00',
    days: DAYS.some((x) => x[0] === r.days) ? r.days : 'all', steps: steps.slice(0, 20) };
}
export function normCheck(c) {
  if (!isObj(c)) return null; const o = {}, s = Number(c.sleep), e = Number(c.energy);
  if (c.sleep != null && s >= 0 && s <= 16) o.sleep = Math.round(s * 2) / 2;
  if (c.energy != null && e >= 1 && e <= 5) o.energy = Math.round(e);
  return Object.keys(o).length ? o : null;
}
export function normStore(raw) {
  const o = { v: 1, routines: [], checks: {} }; if (!isObj(raw)) return o;
  const seen = new Set(), ids = new Set();
  for (const r of Array.isArray(raw.routines) ? raw.routines : []) { const x = normRoutine(r, seen); if (!x) continue; while (ids.has(x.id)) x.id += 'x'; ids.add(x.id); o.routines.push(x); if (o.routines.length >= 6) break; }
  if (isObj(raw.checks)) for (const d of Object.keys(raw.checks).filter(okDay).sort().slice(-800)) { const c = normCheck(raw.checks[d]); if (c) o.checks[d] = c; }
  return o;
}
/** put a habit into a routine ('' = none); it leaves the one it was in. Returns a new store. */
export function assign(store, habitId, routineId, minutes) {
  const s = normStore(store);
  let m = minutes; for (const r of s.routines) { const old = r.steps.find((x) => x.h === habitId); if (old && m == null) m = old.m; if (r.id !== routineId) r.steps = r.steps.filter((x) => x.h !== habitId); }
  const to = s.routines.find((r) => r.id === routineId);
  if (to) { const old = to.steps.find((x) => x.h === habitId); if (old) old.m = m || 0; else to.steps.push({ h: habitId, m: m || 0 }); }
  return s;
}
/** move a shown step up (-1) or down (1) past the next shown one (a deleted habit's hidden step never eats the tap) */
export function moveStep(store, routineId, habitId, by, live) {
  const s = normStore(store), r = s.routines.find((x) => x.id === routineId); if (!r) return s;
  const i = r.steps.findIndex((x) => x.h === habitId); if (i < 0) return s;
  let j = i + by; while (r.steps[j] && live && !live.has(r.steps[j].h)) j += by;
  if (!r.steps[j]) return s; const [x] = r.steps.splice(i, 1); r.steps.splice(j, 0, x); return s;
}
export const runsOn = (r, day) => { const w = dow(day), we = w === 0 || w === 6; return r.days === 'all' || (r.days === 'weekends') === we; };
/** is the minute inside from-to (a routine may pass midnight: 22:00 to 01:00) */
export function inWindow(r, m) { const a = min(r.from), b = min(r.to); return a <= b ? m >= a && m < b : m >= a || m < b; }

/** the day's list, grouped: every routine of the day with its steps in order, then the rest. Each habit appears once. */
export function groups(habits, log, store, day, minute) {
  const live = habits.filter((h) => !h.archived), by = new Map(live.map((h) => [h.id, h])), used = new Set(), out = [];
  for (const r of store.routines) {
    if (!runsOn(r, day)) continue;
    const steps = r.steps.filter((s) => by.has(s.h)).map((s) => { used.add(s.h); return { h: by.get(s.h), m: s.m, on: did(log, day, s.h) }; });
    out.push({ r, steps, done: steps.filter((s) => s.on).length, left: steps.reduce((a, s) => a + (s.on ? 0 : s.m), 0), now: inWindow(r, minute) });
  }
  out.sort((a, b) => min(a.r.from) - min(b.r.from));
  const rest = live.filter((h) => !used.has(h.id)).map((h) => ({ h, m: 0, on: did(log, day, h.id) }));
  if (rest.length) out.push({ r: null, steps: rest, done: rest.filter((s) => s.on).length, left: 0, now: false });
  return out;
}
/** the one line on Today: the routine that fits this hour while it has a step open, else the day's habits as dots, else nothing */
export function slotLine(habits, log, store, day, minute) {
  const G = groups(habits, log, store, day, minute), r = G.find((g) => g.r && g.now && g.steps.length && g.done < g.steps.length);
  if (r) return { kind: 'routine', id: r.r.id, name: r.r.name, next: r.steps.find((s) => !s.on), done: r.done, n: r.steps.length, left: r.left };
  const all = G.flatMap((g) => g.steps).filter((s) => s.on || s.h.per !== 'week' || weekCount(log, s.h.id, day) < s.h.target), must = all.filter((s) => due(s.h, log, day)), free = all.filter((s) => !due(s.h, log, day));
  return all.length ? { kind: 'dots', items: [...must, ...free], done: must.filter((s) => s.on).length, n: must.length } : null;   // a weekly habit with days to spare waits at the end, uncounted
}
/** does this day need the habit: daily ones always; a weekly one when it is ticked, or when only the days left can still reach its number */
export function due(h, log, day) {
  if (h.per !== 'week' || did(log, day, h.id)) return true;
  const need = h.target - weekCount(log, h.id, day), left = 7 - between(monday(day), day);   // today included
  return need > 0 && need >= left;
}
export function weekCount(log, id, day) { let n = 0; for (let d = monday(day); d <= day; d = addDays(d, 1)) if (did(log, d, id)) n++; return n; }

/* ---------- runs: the planner's rule (plancore habitStats), plus the longest one ---------- */
export const startOf = (h, log, today) => { if (okDay(h.created)) return h.created; const ds = Object.keys(log).filter((d) => log[d][h.id]).sort(); return ds[0] || today; };
export function runs(h, log, today) {
  const start = startOf(h, log, today); let best = 0, cur = 0;
  if (h.per === 'week') {
    const mon = monday(today);
    for (let w = monday(start); w <= mon; w = addDays(w, 7)) {
      let c = 0; for (let k = 0; k < 7; k++) if (did(log, addDays(w, k), h.id)) c++;
      if (c >= h.target) best = Math.max(best, ++cur); else if (w !== mon) cur = 0;   // the week still running never breaks it
    }
    return { now: cur, best };
  }
  let gap = 0;
  for (let d = start; d <= today; d = addDays(d, 1)) {
    if (did(log, d, h.id)) { cur++; gap = 0; best = Math.max(best, cur); } else if (d !== today && ++gap >= 2) cur = 0;
  }
  return { now: cur, best };
}
/** which weekday holds and which slips; null until every weekday came round at least 6 times */
export function weekdays(h, log, today) {
  if (h.per === 'week') return null;
  const n = Array(7).fill(0), k = Array(7).fill(0), start = startOf(h, log, today);
  for (let d = start < addDays(today, -LOOK_BACK) ? addDays(today, -LOOK_BACK) : start; d < today; d = addDays(d, 1)) { const w = dow(d); n[w]++; if (did(log, d, h.id)) k[w]++; }
  if (Math.min(...n) < 6) return null;
  const rows = n.map((x, w) => ({ w, k: k[w], n: x, p: k[w] / x })), s = [...rows].sort((a, b) => b.p - a.p || a.w - b.w);
  return s[0].p - s[6].p < 0.25 ? null : { best: s[0], worst: s[6] };
}

/* ---------- the heat map ---------- */
/** weeks (Monday first) up to today; a day = { d, p: 0..1 or null (no habit then, or still to come), done, n }. id = one habit, '' = all */
export function heat(habits, log, today, weeks, id) {
  const H = habits.filter((h) => (id ? h.id === id : !h.archived)), st = new Map(H.map((h) => [h.id, startOf(h, log, today)]));
  const first = addDays(monday(today), -7 * (weeks - 1)), out = [];
  for (let w = 0; w < weeks; w++) {
    const row = [];
    for (let k = 0; k < 7; k++) {
      const d = addDays(first, w * 7 + k); if (d > today) { row.push({ d, p: null, done: 0, n: 0, later: true }); continue; }
      let done = 0, n = 0;
      for (const h of H) { const on = did(log, d, h.id); if (on) done++; if (on || (d >= st.get(h.id) && (h.per !== 'week' || id))) n++; }   // a weekly habit has no "missed day" in the all view
      row.push({ d, p: n ? done / n : null, done, n });
    }
    out.push(row);
  }
  return out;
}
export const level = (p) => (p == null ? -1 : p <= 0 ? 0 : p < 0.34 ? 1 : p < 0.67 ? 2 : p < 1 ? 3 : 4);

/* ---------- what goes together ---------- */
const avg = (a) => a.reduce((x, y) => x + y, 0) / a.length;
/** the share of random splits at least as far apart as the real one (seeded: the same data always gives the same answer) */
export function chance(a, b, rounds) {
  const all = [...a, ...b], na = a.length, N = all.length, sum = all.reduce((x, y) => x + y, 0), real = Math.abs(avg(a) - avg(b)) - 1e-9, R = rounds || 2000;
  let s = 0x9E3779B9 ^ N, hit = 0; const rnd = () => { s |= 0; s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  for (let r = 0; r < R; r++) {
    let x = 0; for (let i = 0; i < na; i++) { const j = i + Math.floor(rnd() * (N - i)), v = all[j]; all[j] = all[i]; all[i] = v; x += v; }
    if (Math.abs(x / na - (sum - x) / (N - na)) >= real) hit++;
  }
  return (hit + 1) / (R + 1);
}
/** split days into two groups and compare one number; ready only with MIN_N days in each */
export function compare(days, yes, val) {
  const a = [], b = []; for (const d of days) { const y = yes(d), v = val(d); if (y == null || v == null) continue; (y ? a : b).push(v); }
  const o = { nYes: a.length, nNo: b.length, ready: a.length >= MIN_N && b.length >= MIN_N, need: Math.max(0, MIN_N - a.length) + Math.max(0, MIN_N - b.length) };
  if (o.ready) { o.yes = avg(a); o.no = avg(b); o.diff = o.yes - o.no; o.p = chance(a, b); }
  return o;
}
/** every question asked, in a fixed list, ready or not. doneCount = { day: finished tasks }.
 *  "clear" means the gap survives a check that gets stricter the more questions are asked (0.05 divided by the questions ready). */
export function together(habits, log, checks, doneCount, today) {
  const from = addDays(today, -LOOK_BACK), days = []; for (let d = from; d < today; d = addDays(d, 1)) days.push(d);   // today is not over: it never counts
  const c = (d) => checks[d] || {}, rows = [];
  const tasks = days.filter((d) => doneCount[d]).length >= MIN_N ? (d) => doneCount[d] || 0 : () => null;   // almost no finished tasks written down: nothing to compare
  const used = (d) => !!(checks[d] || doneCount[d] || (log[d] && Object.keys(log[d]).length));   // a day he never opened the planner says nothing
  rows.push({ id: 'sleep-energy', what: 'energy', label1: `Slept ${SLEEP_LINE} h or more`, label0: `Slept under ${SLEEP_LINE} h`, ...compare(days, (d) => (c(d).sleep == null ? null : c(d).sleep >= SLEEP_LINE), (d) => c(d).energy) });
  rows.push({ id: 'sleep-tasks', what: 'tasks', label1: `Slept ${SLEEP_LINE} h or more`, label0: `Slept under ${SLEEP_LINE} h`, ...compare(days, (d) => (c(d).sleep == null ? null : c(d).sleep >= SLEEP_LINE), tasks) });
  for (const h of habits.filter((x) => !x.archived).slice(0, 12)) {
    const st = startOf(h, log, today), yes = (d) => (d < st || !used(d) ? null : did(log, d, h.id)), w = { label1: `Days with ${h.name}`, label0: 'Days without' };
    rows.push({ id: h.id + '-energy', h: h.id, what: 'energy', ...w, ...compare(days, yes, (d) => c(d).energy) });
    rows.push({ id: h.id + '-sleep', h: h.id, what: 'sleep', ...w, ...compare(days, yes, (d) => c(addDays(d, 1)).sleep) });   // the night after: written the next morning
    rows.push({ id: h.id + '-tasks', h: h.id, what: 'tasks', ...w, ...compare(days, yes, tasks) });
  }
  const ready = rows.filter((r) => r.ready); for (const r of ready) r.clear = r.p < 0.05 / ready.length && Math.abs(r.diff) > 0;
  const size = { energy: 1, sleep: 1, tasks: 1.5 };
  ready.sort((a, b) => Number(b.clear) - Number(a.clear) || Math.abs(b.diff) / size[b.what] - Math.abs(a.diff) / size[a.what]);
  return { ready, waiting: rows.filter((r) => !r.ready).sort((a, b) => a.need - b.need), asked: rows.length };
}
/** the last n nights and days that were written down */
export function recent(checks, today, n) {
  const ds = []; for (let k = n - 1; k >= 0; k--) { const d = addDays(today, -k); ds.push({ d, ...(checks[d] || {}) }); }
  const s = ds.filter((x) => x.sleep != null), e = ds.filter((x) => x.energy != null);
  return { days: ds, sleep: s.length ? avg(s.map((x) => x.sleep)) : null, nSleep: s.length, energy: e.length ? avg(e.map((x) => x.energy)) : null, nEnergy: e.length };
}

/* ---------- small words ---------- */
const ICONS = [[/gym|lift|train|workout|push.?up|exercise/i, 'dumbbell'], [/read|book|study|learn/i, 'book'], [/walk|run|move|stretch|steps/i, 'flag'], [/phone|screen/i, 'phone'],
  [/bed|sleep|wake/i, 'bed'], [/coffee|water|drink/i, 'coffee'], [/eat|meal|cook|protein|breakfast|vitamin/i, 'fork'], [/journal|write|diary|note/i, 'pen'], [/trade|chart/i, 'chart'],
  [/call|mom|dad|family|friend/i, 'people'], [/plan|review/i, 'checklist'], [/budget|money|save|spend/i, 'coin'], [/meditat|breath|pray|quiet/i, 'leaf'], [/clean|tidy|dish|laundry|room/i, 'grid'], [/focus|deep work|code|build/i, 'laptop']];
export const iconOf = (name) => (ICONS.find((x) => x[0].test(name)) || [0, 'check'])[1];
export const hours = (n) => (Math.round(n * 10) / 10).toString() + ' h';
export const num1 = (n) => (Math.round(n * 10) / 10).toFixed(1);
