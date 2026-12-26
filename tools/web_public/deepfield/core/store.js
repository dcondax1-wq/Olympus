// Deep Field: the one place the pages read data from and keep things on this phone.
//   await store.data('status')          the parsed data/status.json, or null when the file is not there yet (never throws, never invents)
//   store.meta('status')                {name, ok, at, from:'site'|'newer copy', bytes, why}   how fresh what you read is
//   store.on('data:status', fn)         a newer copy landed (fn(json)); returns an unsubscribe function
//   store.get(key, fallback) / store.set(key, value)      small things on this phone (localStorage 'deepfield.<key>')
//   store.emit(name, value) / store.on(name, fn)          events between pages ('phone' = the phone's own research loop)
//   store.table()                       sessions.json + features.json as {cols, rows, features, col(id), row(date), get(row,id)} or null
// Private things stay in localStorage / IndexedDB. Nothing here sends anything anywhere.
import { toMs } from './ui.js';
const BASE = new URL('../data/', import.meta.url).href;
const RAW = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/tools/web_public/' + BASE.split('/').slice(-3).join('/');      // the same folder, whatever it is called
export const FILES = {
  status: 'The engine: state, last run, counts', briefing: 'Morning briefing', experiments: 'The last 400 experiments', strategies: 'Strategy library',
  queue: 'Research queue', journal: 'Research journal', skeptic: 'The Skeptic', unknown: 'The Unknown', regimes: 'Market regimes', similar: 'Similar days',
  sessions: 'Session table, one row a session', features: 'What each column means', datacenter: 'Data health', graph: 'Knowledge graph', inbox: 'Research inbox',
};
// these change with every engine run: a newer copy may already be in the repo before the site is published again
const LIVE = new Set(['status', 'briefing', 'experiments', 'strategies', 'queue', 'journal', 'skeptic', 'unknown', 'regimes', 'similar', 'datacenter']);
const cache = new Map(), metas = new Map(), subs = new Map();
const site = /\.github\.io$/.test(location.hostname);

const stamp = (j) => { const t = toMs((j && (j.at || j.built || j.lastRun)) || ''); return Number.isFinite(t) ? t : 0; };
async function pull(url, ms, opt) {
  const ac = new AbortController(), tm = setTimeout(() => ac.abort(), ms);
  try {
    const r = await fetch(url, { signal: ac.signal, ...opt });
    if (!r.ok) return { why: r.status === 404 ? 'not there yet' : 'answered ' + r.status };
    const text = await r.text();
    try { return { json: JSON.parse(text), bytes: text.length }; } catch (e) { return { why: 'not readable' }; }
  } catch (e) { return { why: 'no answer' }; } finally { clearTimeout(tm); }
}
function note(name, r, from) {
  metas.set(name, { name, ok: !!r.json, at: r.json ? (r.json.at || r.json.built || r.json.lastRun || null) : null, from, bytes: r.bytes || 0, why: r.why || '' });
}
async function first(name) {
  const r = await pull(BASE + name + '.json', 15000, { cache: 'no-cache' });
  note(name, r, 'site');
  if (site && LIVE.has(name)) newer(name, r.json || null);
  return r.json || null;
}
async function newer(name, have) {
  const r = await pull(RAW + name + '.json', 8000, { cache: 'no-cache', credentials: 'omit', referrerPolicy: 'no-referrer' });
  if (!r.json || (have && stamp(r.json) <= stamp(have))) return;
  note(name, r, 'newer copy'); cache.set(name, Promise.resolve(r.json)); emit('data:' + name, r.json);
}
export function data(name) {
  if (!cache.has(name)) { const p = first(name); cache.set(name, p); p.then((j) => { if (j == null && cache.get(name) === p) cache.delete(name); }); }
  return cache.get(name);
}
export async function refresh(name) {
  const had = await data(name), r = await pull(BASE + name + '.json', 15000, { cache: 'no-store' });
  if (r.json && stamp(r.json) > stamp(had)) { note(name, r, 'site'); cache.set(name, Promise.resolve(r.json)); emit('data:' + name, r.json); } else if (site && LIVE.has(name)) await newer(name, had);
  return data(name);
}
export const meta = (name) => metas.get(name) || null;

export function on(ev, fn) { if (!subs.has(ev)) subs.set(ev, new Set()); subs.get(ev).add(fn); return () => subs.get(ev).delete(fn); }
export function emit(ev, v) { (subs.get(ev) || []).forEach((fn) => { try { fn(v); } catch (e) { console.error(e); } }); }

const K = 'deepfield.', mem = {};
export function get(k, d) { try { const v = localStorage.getItem(K + k); return v == null ? (k in mem ? mem[k] : d) : JSON.parse(v); } catch (e) { return k in mem ? mem[k] : d; } }
export function set(k, v) { mem[k] = v; try { localStorage.setItem(K + k, JSON.stringify(v)); } catch (e) { /* storage blocked: kept until the page closes */ } emit('set:' + k, v); }
export function del(k) { delete mem[k]; try { localStorage.removeItem(K + k); } catch (e) { /* */ } emit('set:' + k, undefined); }

let T = null;
export function table() {
  if (!T) T = Promise.all([data('sessions'), data('features')]).then(([s, f]) => {
    if (!s || !Array.isArray(s.cols) || !Array.isArray(s.rows) || !s.rows.length) { T = null; return null; }
    const ix = {}; s.cols.forEach((c, i) => { ix[c] = i; });
    const features = ((f && f.features) || []).filter((x) => x && x.id in ix), by = {}; let days = null; features.forEach((x) => { by[x.id] = x; });
    return { at: s.at || null, cols: s.cols, rows: s.rows, features, feature: (id) => by[id] || null, ix, has: (id) => id in ix, get: (row, id) => (row && id in ix ? row[ix[id]] : null),
      col: (id) => (id in ix ? s.rows.map((r) => r[ix[id]]) : []), row: (d) => { if (!days) { days = {}; s.rows.forEach((r) => { days[r[0]] = r; }); } return days[d] || null; } };
  });
  return T;
}

// the visit before this one: "since your last visit" on this phone. A new visit starts after 30 minutes away.
const nowMs = Date.now(), v = get('visit', null);
export const visit = { first: !v, last: v ? (nowMs - v.seen > 30 * 60000 ? v.seen : v.last) : 0 };
set('visit', { last: visit.last, seen: nowMs });
addEventListener('pagehide', () => set('visit', { last: visit.last, seen: Date.now() }));

export default { data, refresh, meta, on, emit, get, set, del, table, visit, FILES };
