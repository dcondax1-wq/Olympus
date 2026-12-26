/* THE PLANNER'S PARTS, the pure half (wave 12-26, lane p-host): the list of parts, their places and order, the store, the backup.
 * No DOM and no network here: node tests import it (tests/test_w26_p-host.py). The page half is host.js, the contract is README.md. */

export const PRE = 'olympus.plx.';            // every part saves under olympus.plx.<id>, on this phone only
export const PREFS_KEY = PRE + 'host';        // which parts are off, their order
export const ALL_KIND = 'olympus-planner-all';   // the planner's one backup file (wccore.js reads and writes the same kind)
export const PLAN_PRE = 'ren.planner.';
export const SLOTS = [
  ['today-top', 'Today', 'at the top'], ['today-mid', 'Today', 'in the middle'], ['today-end', 'Today', 'at the end'],
  ['week-top', 'Week', 'at the top'], ['week-end', 'Week', 'at the end'], ['goals-top', 'Goals', 'at the top'], ['goals-end', 'Goals', 'at the end'],
  ['later-top', 'Later', 'at the top'], ['more-top', 'More', 'at the top'],
];
export const SLOT_IDS = SLOTS.map((s) => s[0]);
const RESERVED = ['host', 'parts'];
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const line = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
export const idOk = (id) => typeof id === 'string' && /^[a-z][a-z0-9-]{1,23}$/.test(id) && !RESERVED.includes(id);
/** only a script that sits in plx/ itself: './focus.js?v=12' */
export const srcOk = (s) => typeof s === 'string' && /^\.\/[a-z0-9][a-z0-9_-]*\.js(\?v=[A-Za-z0-9]+)?$/.test(s);

/** hours: [17, 3] = the part is on its page from 5 PM until 3 AM; no hours = all day */
const hoursOk = (h) => Array.isArray(h) && h.length === 2 && h.every((x) => Number.isFinite(x) && x >= 0 && x <= 24) && h[0] !== h[1];
export function dueNow(mod, min) { if (!mod.hours) return true; const [a, b] = mod.hours.map((x) => x * 60); return a < b ? min >= a && min < b : min >= a || min < b; }

/** manifest.json -> clean rows; a row that is wrong is left out, never guessed: { mods, bad: [why] } */
export function normManifest(raw) {
  const mods = [], bad = [], seen = new Set();
  for (const m of isObj(raw) && Array.isArray(raw.modules) ? raw.modules : []) {
    const id = isObj(m) ? m.id : null;
    if (!idOk(id)) { bad.push(`${line(id, 30) || 'a row'}: the id must be 2 to 24 small letters, digits or dashes (host and parts are taken)`); continue; }
    if (seen.has(id)) { bad.push(`${id}: listed twice`); continue; }
    if (!srcOk(m.src)) { bad.push(`${id}: src must look like ./${id}.js?v=1`); continue; }
    const slots = (Array.isArray(m.slots) ? m.slots : []).filter((s, i, a) => SLOT_IDS.includes(s) && a.indexOf(s) === i);
    if (!slots.length && !m.page) { bad.push(`${id}: no slot and no page`); continue; }
    seen.add(id);
    mods.push({ id, title: line(m.title, 40) || id, line: line(m.line, 120), src: m.src, slots, order: Number.isFinite(m.order) ? m.order : 50, page: !!m.page, fold: typeof m.fold === 'boolean' ? m.fold : null, hours: hoursOk(m.hours) ? [m.hours[0], m.hours[1]] : null });
  }
  return { mods, bad };
}

/* ------------------------------------------------------------------ on / off and order */
export function normPrefs(p) {
  const o = { off: [], order: {}, open: {}, seen: null };
  if (!isObj(p)) return o;
  if (Array.isArray(p.off)) o.off = [...new Set(p.off.filter(idOk))];
  if (isObj(p.open)) for (const k of Object.keys(p.open).slice(0, 200)) if (/^[a-z][a-z0-9-]*@[a-z-]+$/.test(k) && typeof p.open[k] === 'boolean') o.open[k] = p.open[k];   // folded or open, by his hand
  if (Array.isArray(p.seen)) o.seen = [...new Set(p.seen.filter(idOk))];   // the parts he has seen on the list: the others carry 'New'
  if (isObj(p.order)) for (const s of SLOT_IDS) if (Array.isArray(p.order[s])) o.order[s] = [...new Set(p.order[s].filter(idOk))];
  return o;
}
/** the parts of one place in the order to draw them; opts.all: the ones he turned off too (the settings page) */
export function listFor(slot, mods, prefs, opts) {
  const mine = prefs.order[slot] || [], at = (m) => mine.indexOf(m.id);
  const base = mods.filter((m) => m.slots.includes(slot)).sort((a, b) => a.order - b.order || a.id.localeCompare(b.id));
  const out = base.filter((m) => at(m) >= 0).sort((a, b) => at(a) - at(b));
  /* a part that came after he sorted the list goes where its own order puts it, his order stays as it is */
  for (const m of base) if (at(m) < 0) { const i = out.findIndex((x) => x.order > m.order); if (i < 0) out.push(m); else out.splice(i, 0, m); }
  return opts && opts.all ? out : out.filter((m) => !prefs.off.includes(m.id));
}
export function toggle(prefs, id, on) {
  const p = normPrefs(prefs); p.off = p.off.filter((x) => x !== id); if (!on && idOk(id)) p.off.push(id); return p;
}
/** move a part to a new index in its place */
export function moveTo(prefs, slot, mods, id, to) {
  const p = normPrefs(prefs), ids = listFor(slot, mods, p, { all: true }).map((m) => m.id), i = ids.indexOf(id);
  if (i < 0) return p;
  ids.splice(i, 1); ids.splice(Math.max(0, Math.min(ids.length, to)), 0, id); p.order[slot] = ids; return p;
}

/* ------------------------------------------------------------------ routes: #x/<id>/<rest> */
export function parseX(hash) {
  const m = /^#?\/?x\/([a-z][a-z0-9-]*)(?:\/([^?]*))?/.exec(String(hash || ''));
  if (!m) return null;
  let path = m[2] || ''; try { path = decodeURIComponent(path); } catch (e) { /* as it is */ }
  return { id: m[1], path };
}

/* ------------------------------------------------------------------ the store */
const copy = (x) => (x === undefined ? undefined : JSON.parse(JSON.stringify(x)));
export const storeKey = (id) => {
  if (typeof id !== 'string' || !/^[a-z][a-z0-9.-]{1,39}$/.test(id)) throw new Error(`store id "${id}": use small letters, digits, dots or dashes`);
  return PRE + id;
};
/** makeStores(ls, { warn }) -> { store(id, defaults), changed(key) }. ls = localStorage (or a stand-in with getItem / setItem).
 *  get() a fresh copy with the defaults filled in · set(v) or set((old) => new) -> true when the phone kept it · on(fn(value)) -> off() */
export function makeStores(ls, opts) {
  const warn = (opts && opts.warn) || (() => {}), subs = new Map(), mem = new Map();
  const raw = (k) => { if (mem.has(k)) return mem.get(k); try { return ls.getItem(k); } catch (e) { return null; } };
  const tell = (k) => { for (const s of [...(subs.get(k) || [])]) { try { s.fn(s.get()); } catch (e) { warn('listener', k, e); } } };
  function store(id, defaults) {
    const k = storeKey(id), d = defaults === undefined ? {} : copy(defaults);
    const get = () => {
      const r = raw(k); if (r == null) return copy(d);
      let v; try { v = JSON.parse(r); } catch (e) { try { ls.setItem(k + '.bad', r); } catch (x) { /* full */ } warn('unreadable', k, e); return copy(d); }
      if (isObj(d)) return isObj(v) ? { ...copy(d), ...v } : copy(d);
      return Array.isArray(d) && !Array.isArray(v) ? copy(d) : v;
    };
    const set = (v) => {
      const next = typeof v === 'function' ? v(get()) : v; if (next === undefined) return false;
      const s = JSON.stringify(next); let ok = true;
      try { ls.setItem(k, s); mem.delete(k); } catch (e) { mem.set(k, s); ok = false; warn('full', k, e); }   // full or private: kept until the page closes, and said
      tell(k); return ok;
    };
    const on = (fn) => { const s = { fn, get }; if (!subs.has(k)) subs.set(k, new Set()); subs.get(k).add(s); return () => subs.get(k).delete(s); };
    return { get, set, on, key: k };
  }
  /** another tab, an import or an undo wrote this key (null: everything) */
  const changed = (key) => { if (key) { mem.delete(key); tell(key); } else { mem.clear(); for (const k of subs.keys()) tell(k); } };
  return { store, changed };
}

/* ------------------------------------------------------------------ the backup: the planner's own keys and every part's, one file */
export const backKeyOk = (k) => typeof k === 'string' && k.length <= 60 && !/\.bad$/.test(k) && k !== PLAN_PRE + 'backup' && k !== PLAN_PRE + 'undo'
  && (k.startsWith(PLAN_PRE) || k.startsWith(PRE));
const LISTS = [PLAN_PRE + 'tasks'], OBJS = [PLAN_PRE + 'v2', PLAN_PRE + 'exec', PREFS_KEY];
/** a value is only taken when it is what that key must hold */
export function backValOk(k, v) {
  if (!backKeyOk(k) || typeof v !== 'string' || v.length > 4e6) return false;
  let x; try { x = JSON.parse(v); } catch (e) { return k.startsWith(PLAN_PRE) && !LISTS.includes(k) && !OBJS.includes(k) && v.length <= 2000 && !/^\s*[[{]/.test(v); }
  return LISTS.includes(k) ? Array.isArray(x) : OBJS.includes(k) ? isObj(x) : true;
}
export function makeBackup(entries, nowMs) {
  const keys = {}; for (const [k, v] of entries) if (backValOk(k, v)) keys[k] = v;
  return { kind: ALL_KIND, v: 1, exported: nowMs || 0, note: 'Olympus planner: your plan and every part of it, from this phone. Bring it back on Planner, More, Planner parts.', keys };
}
/** a parsed file -> { ok, keys, n, parts, tasks, exported, skipped, why }; refuses anything that is not a planner backup */
export function readBackup(x) {
  const no = { ok: false, why: 'This is not a planner backup.' };
  if (!isObj(x)) return no;
  let src = null;
  if (x.kind === ALL_KIND && isObj(x.keys)) src = x.keys;
  else if (x.kind === 'olympus-planner' && Array.isArray(x.tasks) && isObj(x.state)) src = { [PLAN_PRE + 'tasks']: JSON.stringify(x.tasks), [PLAN_PRE + 'v2']: JSON.stringify(x.state) };
  if (!src) return no;
  const keys = {}; let skipped = 0;
  for (const k of Object.keys(src)) if (backValOk(k, src[k])) keys[k] = src[k]; else skipped++;
  const n = Object.keys(keys).length; if (!n) return { ok: false, why: 'The file holds no planner data.' };
  let tasks = null; try { tasks = JSON.parse(keys[PLAN_PRE + 'tasks']).length; } catch (e) { /* no task list in this file */ }
  return { ok: true, keys, n, skipped, tasks, parts: Object.keys(keys).filter((k) => k.startsWith(PRE) && k !== PREFS_KEY).length, exported: Number.isFinite(x.exported) ? x.exported : 0 };
}

/* what a restore would do, said before it is done */
const tasksOf = (keys) => { try { const x = JSON.parse(keys[PLAN_PRE + 'tasks']); return Array.isArray(x) ? x.filter((t) => isObj(t) && t.id && t.text) : []; } catch (e) { return []; } };
/** { back: tasks only the backup has, leave: tasks only the phone has, changed: how many differ, same } */
export function compare(backup, now) {
  const a = tasksOf(backup), b = tasksOf(now), B = new Map(b.map((t) => [t.id, t])), ids = new Set(a.map((t) => t.id)); let changed = 0;
  for (const t of a) { const u = B.get(t.id); if (u && (u.text !== t.text || !!u.done !== !!t.done || (u.due || '') !== (t.due || '') || (u.note || '') !== (t.note || ''))) changed++; }
  return { back: a.filter((t) => !B.has(t.id)), leave: b.filter((t) => !ids.has(t.id)), changed };
}
/** only the tasks that are missing now, added to what is there: { 'ren.planner.tasks': ... } */
export function onlyMissing(backup, now) { const { back } = compare(backup, now); return back.length ? { [PLAN_PRE + 'tasks']: JSON.stringify([...tasksOf(now), ...back]) } : null; }
