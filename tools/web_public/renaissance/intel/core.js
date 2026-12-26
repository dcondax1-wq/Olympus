/* DATA, the shared core of every intelligence hub (docs/projects/DATA.md, contract in intel/README.md). ES module, no build step, no network but
 * this site's own files. One definition of every number: core.metric(id) -> { id, label, value, text, unit, at, source, how, kind, private, series }.
 * A number that cannot be read is value null + `need` (what is missing); nothing is ever made up. The phone's private stores (planner, money, agency,
 * journal, JARVIS) are READ here and never written, never sent, never put in a file; their metrics carry private: true.
 * kind = live (as it stands now) | recorded (it happened) | tested (backtest) | simulated (paper) | estimate | yours (typed by you).
 * Tests swap the edges: core.io = { json(path), store(key), now() }. */
import { shared } from './metrics.js?v=1';

const HERE = new URL('./', import.meta.url), SITE = new URL('../../', import.meta.url);
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), arr = (x) => (Array.isArray(x) ? x : []);
const fin = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const DAY = 864e5, pad = (n) => String(n).padStart(2, '0');
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

export const KINDS = { live: 'Live', recorded: 'Recorded', tested: 'Tested', simulated: 'Simulated', estimate: 'Estimate', yours: 'Yours' };
export const KIND_SAYS = { live: 'As it stands in the newest file', recorded: 'It happened and was written down', tested: 'A backtest on past data, not money made', simulated: 'Paper: no real money', estimate: 'A calculation about what may come, not a fact', yours: 'You typed it. It stays on this phone' };
export const AREAS = { olympus: 'Olympus', jarvis: 'JARVIS', trading: 'Trading', research: 'Research', agency: 'Agency', planner: 'Planner', money: 'Money', data: 'Data', knowledge: 'Knowledge' };

/* ---------------------------------------------------------------- the edges: files, the phone, the clock */
const cache = new Map();
const core = { v: 1, KINDS, KIND_SAYS, AREAS };
export default core;
core.io = {
  async json(path) { const r = await fetch(new URL(path, SITE), { cache: 'no-cache' }); if (!r.ok) throw new Error(`${path}: ${r.status}`); return r.json(); },
  store(key) { try { return globalThis.localStorage ? localStorage.getItem(key) : null; } catch (e) { return null; } },
  now: () => Date.now(),
};
/** a path from the site's root ('nq/brief.json', 'renaissance/hub.html?id=nq') as a link that works from any page */
core.url = (path) => (/^(https?:|#|mailto:|tel:)/.test(path) ? path : new URL(path, SITE).href);
/** one of the site's files, read once per page; null when it is not there (core.failed says which) */
core.failed = new Set();
core.json = (path) => {
  if (!cache.has(path)) cache.set(path, Promise.resolve().then(() => core.io.json(path)).catch(() => { core.failed.add(path); return null; }));
  return cache.get(path);
};
core.refresh = () => { cache.clear(); metricCache.clear(); evCache = null; core.failed.clear(); core.emit('refresh'); };
/** one private store of this phone, parsed; null when he has not used that page here yet. READ ONLY by contract */
core.store = (key) => { try { return JSON.parse(core.io.store(key) || 'null'); } catch (e) { return null; } };

/* ---------------------------------------------------------------- time */
/** any of the site's own time words -> ISO string, or '' ('2026-12-24', '2026-12-24T21:44 ET', '2026-12-25 01:57 UTC', epoch s / ms, 'Fri Dec 25, 3:50 PM ET' is not one) */
core.iso = (x) => {
  if (typeof x === 'number') return x > 1e11 ? new Date(x).toISOString() : x > 1e9 ? new Date(x * 1000).toISOString() : '';
  const s = String(x || '').trim(), m = /^(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2})(:\d{2})?(?:\.\d+)?\s*(Z|UTC|ET|[+-]\d{2}:?\d{2})?)?/.exec(s);
  if (!m) return '';
  if (!m[2]) return m[1];
  const z = !m[4] || m[4] === 'ET' ? etOff(m[1]) : m[4] === 'UTC' || m[4] === 'Z' ? 'Z' : m[4].replace(/(\d{2}):?(\d{2})$/, '$1:$2');
  const d = new Date(`${m[1]}T${m[2]}${m[3] || ':00'}${z}`); return isNaN(d) ? m[1] : d.toISOString();
};
function etOff(day) {   // New York's offset on that day: the second Sunday of March to the first Sunday of November is -04:00
  const [y, mo, d] = day.split('-').map(Number), nth = (m, n) => { const f = new Date(Date.UTC(y, m - 1, 1)).getUTCDay(); return 1 + ((7 - f) % 7) + (n - 1) * 7; };
  const x = mo * 100 + d; return x >= 300 + nth(3, 2) && x < 1100 + nth(11, 1) ? '-04:00' : '-05:00';
}
/** today, 'YYYY-MM-DD', in New York (the market's and the owner's day) */
let DAY_FMT = null;   // building a formatter is the slow part (0.1 ms and more on a phone): one for the page
core.today = (ms) => { const t = new Date(ms ?? core.io.now()); try { return (DAY_FMT = DAY_FMT || new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' })).format(t); } catch (e) { return t.toISOString().slice(0, 10); } };
core.addDays = (day, n) => { const [y, m, d] = day.split('-').map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };
core.gap = (a, b) => Math.round((Date.parse(b.slice(0, 10)) - Date.parse(a.slice(0, 10))) / DAY);
core.dayOf = (iso) => (iso && iso.length > 10 ? core.today(Date.parse(iso)) : iso || '');

/* ---------------------------------------------------------------- how a number is written (one way, everywhere) */
const n0 = (v, d = 0) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
core.fmt = {
  num: (v, d) => (fin(v) == null ? '' : n0(v, d ?? (Number.isInteger(v) || Math.abs(v) >= 100 ? 0 : Math.abs(v) >= 10 ? 1 : 2))),
  usd: (v, sign) => (fin(v) == null ? '' : `${v < 0 ? '\u2212' : sign && v > 0 ? '+' : ''}$${n0(Math.abs(v), Math.abs(v) < 100 && !Number.isInteger(v) ? 2 : 0)}`),
  pct: (v, d) => (fin(v) == null ? '' : `${n0(v, d ?? (Math.abs(v) < 10 && !Number.isInteger(v) ? 1 : 0))}%`),
  signed: (v, d) => (fin(v) == null ? '' : `${v > 0 ? '+' : v < 0 ? '\u2212' : ''}${core.fmt.num(Math.abs(v), d)}`),
  day: (d) => { d = core.dayOf(d); if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return ''; const w = new Date(d + 'T12:00:00Z'); return `${WD[w.getUTCDay()]} ${MON[+d.slice(5, 7) - 1]} ${+d.slice(8)}`; },
  time: (iso) => { if (!iso || iso.length <= 10) return ''; try { return new Date(iso).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }) + ' ET'; } catch (e) { return ''; } },
  when: (iso) => [core.fmt.day(iso), core.fmt.time(iso)].filter(Boolean).join(', '),
  /** 'now', '14 min ago', '5 h ago', 'yesterday', '9 days ago' (a date without a time counts in days) */
  ago: (iso) => {
    if (!iso) return 'no date'; const now = core.io.now();
    if (iso.length <= 10) { const n = core.gap(iso, core.today()); return n < 0 ? `in ${-n} day${n === -1 ? '' : 's'}` : n === 0 ? 'today' : n === 1 ? 'yesterday' : `${n} days ago`; }
    const m = Math.round((now - Date.parse(iso)) / 6e4); if (m < -1) { const d = core.gap(core.today(), core.dayOf(iso)); return d <= 0 ? 'later today' : d === 1 ? 'tomorrow' : `in ${d} days`; }
    if (m < 2) return 'now'; if (m < 60) return `${m} min ago`; if (m < 20 * 60) return `${Math.round(m / 60)} h ago`;
    const d = core.gap(core.dayOf(iso), core.today()); return d <= 1 ? 'yesterday' : `${d} days ago`;
  },
  dur: (min) => { min = Math.round(min || 0); const h = Math.floor(min / 60), m = min % 60; return h ? (m ? `${h} h ${m} min` : `${h} h`) : `${m} min`; },
  plural: (n, w, p) => `${n0(n)} ${n === 1 ? w : p || w + 's'}`,
  /** a metric's own value by its unit */
  value: (v, unit) => {
    if (v == null || v === '') return ''; if (typeof v !== 'number') return String(v);
    const F = core.fmt; if (unit === '$') return F.usd(v); if (unit === '%') return F.pct(v); if (unit === 'min') return F.dur(v);
    return F.num(v) + (unit && !/^(count|index)$/.test(unit) ? ' ' + unit : '');
  },
};

/* ---------------------------------------------------------------- metrics */
const defs = new Map(), metricCache = new Map();
/** def = { label, unit, kind, area, how, source: { name, path?, href? }, private?, need?, good?: 'up' | 'down',
 *          read: async (core) => null | value | { value, at, series?: [[iso, number]], note?, text?, need?, tone? } }
 *  A lane may define more; the first definition of an id wins (one definition of every number), so shared ones cannot drift. */
core.define = (id, def) => { if (!defs.has(id)) defs.set(id, { unit: '', kind: 'live', area: 'olympus', how: '', ...def, id }); return core; };
core.has = (id) => defs.has(id);
core.def = (id) => defs.get(id) || null;
core.defs = (f) => [...defs.values()].filter((d) => !f || Object.entries(f).every(([k, v]) => d[k] === v));
core.metric = (id) => {
  if (!metricCache.has(id)) metricCache.set(id, readMetric(id)); return metricCache.get(id);
};
core.metrics = (ids) => Promise.all(ids.map((id) => core.metric(id)));
/** the private business, planner and money figures live with their hubs (hubs/_biz/metrics.js): fetched once, the first time a number is not known here */
let bizP = null;
const biz = () => (bizP = bizP || import(new URL('hubs/_biz/metrics.js?v=1', HERE).href).then((m) => { m.register(core); }).catch(() => {}));
async function readMetric(id) {
  if (!defs.has(id)) await biz();
  const d = defs.get(id);
  if (!d) return { id, label: id, value: null, text: '', unit: '', at: '', source: null, how: '', kind: 'live', private: false, need: 'This number has no definition yet' };
  const out = { id, label: d.label, value: null, text: '', unit: d.unit, at: '', source: d.source || null, how: d.how, kind: d.kind, area: d.area, private: !!d.private, good: d.good || '', need: '' };
  let r = null; try { r = await d.read(core); } catch (e) { r = null; }
  if (r != null && !isObj(r)) r = { value: r };
  if (r) { Object.assign(out, r); out.at = core.iso(r.at) || ''; }
  if (out.value == null || out.value === '' || (typeof out.value === 'number' && !Number.isFinite(out.value))) { out.value = null; out.text = ''; out.need = out.need || d.need || `Not readable now${d.source && d.source.name ? ': ' + d.source.name : ''}`; } else { out.need = ''; if (!out.text) out.text = core.fmt.value(out.value, d.unit); }
  out.series = arr(out.series).filter((p) => Array.isArray(p) && fin(p[1]) != null && p[0]);
  return out;
}
/** a metric against the period before: { now, was, diff, pct } from its series and a range; null when the series does not reach back */
core.compare = (m, range) => {
  const r = range || core.range, cur = core.inRange(m.series, r), was = r.prev ? core.inRange(m.series, r.prev) : [];
  if (!cur.length || !was.length) return null;
  const avg = (s) => s.reduce((a, p) => a + p[1], 0) / s.length, add = defs.get(m.id) && defs.get(m.id).add, f = add ? (s) => s.reduce((a, p) => a + p[1], 0) : avg, a = f(cur), b = f(was);
  return { now: a, was: b, diff: a - b, pct: b ? (a / b - 1) * 100 : null, n: cur.length, m: was.length, what: add ? 'total' : 'average' };
};

/* ---------------------------------------------------------------- the range every hub shares */
export const RANGES = [['today', 'Today'], ['yesterday', 'Yesterday'], ['7d', '7 days'], ['30d', '30 days'], ['90d', '90 days'], ['1y', '1 year'], ['all', 'All'], ['custom', 'Dates']];
core.RANGES = RANGES;
core.makeRange = (key, from, to) => {
  const t = core.today(), D = core.addDays, n = { '7d': 7, '30d': 30, '90d': 90, '1y': 365 }[key];
  const mk = (a, b, label, prev) => ({ key, from: a, to: b, label, days: core.gap(a, b) + 1, prev });
  if (key === 'today') return mk(t, t, 'Today', { from: D(t, -1), to: D(t, -1) });
  if (key === 'yesterday') return mk(D(t, -1), D(t, -1), 'Yesterday', { from: D(t, -2), to: D(t, -2) });
  if (n) return mk(D(t, 1 - n), t, `Last ${n === 365 ? 'year' : n + ' days'}`, { from: D(t, 1 - 2 * n), to: D(t, -n) });
  if (key === 'custom' && /^\d{4}-\d\d-\d\d$/.test(from || '') && /^\d{4}-\d\d-\d\d$/.test(to || '')) { if (from > to) [from, to] = [to, from]; const k = core.gap(from, to) + 1; return mk(from, to, `${core.fmt.day(from)} to ${core.fmt.day(to)}`, { from: D(from, -k), to: D(from, -1) }); }
  return { key: 'all', from: '2000-01-01', to: '2999-12-31', label: 'All history', days: null, prev: null };
};
core.inRange = (series, r) => { r = r || core.range; return arr(series).filter((p) => { const d = core.dayOf(String(p[0])); return d >= r.from && d <= r.to; }); };
core.setRange = (key, from, to) => { core.range = core.makeRange(key, from, to); core.prefs.set('range', { key: core.range.key, from: core.range.from, to: core.range.to }); core.emit('range', core.range); return core.range; };

/* ---------------------------------------------------------------- events: what changed, when, where it came from */
let evCache = null;
const EV_KINDS = { shipped: 'Shipped', fixed: 'Fixed', research: 'Research', trading: 'Trading', data: 'Data', automation: 'Automation', jarvis: 'JARVIS', discovery: 'Discovery', decision: 'Decision', milestone: 'Milestone', upcoming: 'Ahead', task: 'Task', money: 'Money', agency: 'Agency' };
core.EVENT_KINDS = EV_KINDS;
/** newest first. { id, t (ISO), kind, area, title, note?, src, href?, w (1 small, 2 worth a look, 3 big), private? }. f = { from, to, kind, area, q, w, limit, ahead } */
core.events = async (f = {}) => {
  if (!evCache) evCache = (async () => {
    const j = await core.json('renaissance/intel/events.json'), pub = arr(j && j.events).map((e) => (Array.isArray(e) ? { id: e[0], t: e[1], kind: e[2], area: e[3], w: e[4], title: e[5], src: arr(j.src)[e[6]] || '', href: e[7] || '', note: e[8] || '' } : e));
    return pub.concat(phoneEvents()).sort((a, b) => (a.t < b.t ? 1 : a.t > b.t ? -1 : (b.w || 1) - (a.w || 1)));
  })();
  const all = await evCache, kinds = f.kind ? [].concat(f.kind) : null, areas = f.area ? [].concat(f.area) : null, q = String(f.q || '').toLowerCase().trim(), today = core.today(), out = [];
  for (const e of all) {
    const d = core.dayOf(e.t); if (!f.ahead && d > today) continue;
    if ((f.from && d < f.from) || (f.to && d > f.to) || (kinds && !kinds.includes(e.kind)) || (areas && !areas.includes(e.area)) || (f.w && (e.w || 1) < f.w)) continue;
    if (q && !(e.title + ' ' + (e.note || '') + ' ' + e.src).toLowerCase().includes(q)) continue;
    out.push(e); if (f.limit && out.length >= f.limit) break;
  }
  return out;
};
/** commits a day by area since the first one: { days: [[day, n, { area: n }]], from, total } */
core.pulse = async () => { const j = await core.json('renaissance/intel/events.json'); return { days: arr(j && j.days), from: (j && j.from) || '', total: (j && j.total) || 0 }; };
/** what this phone itself did (finished tasks, wins, agency stages), private, never stored anywhere else */
function phoneEvents() {
  const out = [], add = (t, kind, area, title, src, href, w) => { const iso = core.iso(t); if (iso && title) out.push({ id: `p:${kind}:${iso}:${out.length}`, t: iso, kind, area, title: String(title).slice(0, 160), src, href, w: w || 1, private: true }); };
  for (const t of arr(core.store('ren.planner.tasks'))) if (isObj(t) && t.done && fin(t.doneAt)) add(t.doneAt, 'task', 'planner', `Done: ${t.text}`, 'Your planner', 'renaissance/planner.html');
  const st = core.store('ren.planner.v2'); for (const w of arr(st && st.wins)) if (isObj(w)) add(w.day, 'milestone', 'planner', w.text, 'Your wins', 'renaissance/planner.html', 2);
  const crm = core.store('agency.crm.v1'), S = { demo: 'Demo built', contacted: 'Contacted', callback: 'Call back set', won: 'Won', lost: 'Lost' };
  for (const l of arr(crm && (crm.log || (crm.state && crm.state.log)))) if (isObj(l) && S[l.stage]) add(l.d, 'agency', 'agency', `${S[l.stage]}: one lead`, 'Your agency list', 'agency/', l.stage === 'won' ? 3 : 1);
  return out;
}

/* ---------------------------------------------------------------- sources: how fresh every file is */
const PHONE = [['ren.planner.v2', 'Planner', 'planner'], ['ren.planner.tasks', 'Planner tasks', 'planner'], ['ren.money.v1', 'Money entries', 'money'], ['ren.personal.v1', 'Personal', 'planner'], ['agency.crm.v1', 'Agency list', 'agency'], ['agency.hq.deals.v1', 'Agency deals', 'agency'], ['agency.clients.v1', 'Agency clients', 'agency'], ['agency.calls.v1', 'Agency calls', 'agency'], ['agency.offers.v1', 'Agency offers', 'agency'], ['argo.goals.v1', 'Goals', 'planner'], ['journal.v1', 'Trade journal', 'trading'], ['jarvis.assistant.v1', 'JARVIS memory', 'jarvis']];
core.PHONE = PHONE;
/** [{ id, name, area, at, maxH, state: 'fresh' | 'aging' | 'old' | 'none', age (hours), path, by, note, private }]. The state is worked out NOW from the file's own date */
core.sources = async () => {
  const j = await core.json('renaissance/intel/sources.json'), now = core.io.now();
  const pub = arr(j && j.sources).map((s) => { const at = core.iso(s.at), end = at.length === 10 ? Date.parse(at) + 45 * 36e5 : Date.parse(at), age = at ? Math.max(0, (now - end) / 36e5) : null, max = s.maxH || 48;   // a day without an hour counts from that evening
    return { ...s, at, age, state: age == null ? 'none' : age <= max ? 'fresh' : age <= max * 3 ? 'aging' : 'old' }; });
  const ph = PHONE.map(([key, name, area]) => { const v = core.store(key), at = core.iso(isObj(v) && (v.updated || v.at)); return { id: 'phone:' + key, name, area, at, age: at ? (now - Date.parse(at)) / 36e5 : null, state: v ? 'fresh' : 'none', path: '', by: 'You, on this phone', note: v ? 'On this phone only' : 'Not used on this phone yet', private: true }; });
  return pub.concat(ph);
};

/* ---------------------------------------------------------------- the hubs */
core.registry = () => core.json('renaissance/intel/registry.json').then((r) => r || { v: 1, categories: [], hubs: [] });
core.hubs = async (cat) => { const r = await core.registry(); return cat ? r.hubs.filter((h) => h.cat === cat) : r.hubs; };
core.hub = async (id) => (await core.registry()).hubs.find((h) => h.id === id) || null;
core.hubHref = (h) => core.url(h.href || `renaissance/hub.html?id=${encodeURIComponent(h.id)}`);
/** a hub's own module, or null (the shell then draws the hub from its registry row) */
core.module = async (h) => { if (!h || !h.module) return null; try { const m = await import(new URL(h.module, HERE).href); return m.default && typeof m.default.mount === 'function' ? m.default : null; } catch (e) { if (!/404|fetch|import|module/i.test(String(e))) core.lastError = String(e); return null; } };
/** search every hub, number, event and source: [{ type: 'hub' | 'metric' | 'event' | 'source', id, title, sub, href, score }] */
core.search = async (q, limit = 30) => {
  const words = String(q || '').toLowerCase().split(/\s+/).filter(Boolean); if (!words.length) return [];
  const hit = (title, more) => { const a = title.toLowerCase(), b = (more || '').toLowerCase(); let s = 0; for (const w of words) { const i = a.indexOf(w); if (i === 0) s += 5; else if (i > 0) s += a[i - 1] === ' ' ? 4 : 2; else if (b.includes(w)) s += 1; else return 0; } return s; };
  const reg = await core.registry(), out = [], push = (type, id, title, sub, href, more, k) => { const s = hit(title, more); if (s) out.push({ type, id, title, sub, href, score: s * k }); };
  for (const h of reg.hubs) push('hub', h.id, h.name, h.line, core.hubHref(h), `${h.line} ${(h.words || []).join(' ')}`, 3);
  for (const d of defs.values()) { const h = reg.hubs.find((x) => arr(x.metrics).includes(d.id)); push('metric', d.id, d.label, h ? h.name : AREAS[d.area] || '', h ? core.hubHref(h) : '', d.how, 2); }
  for (const s of await core.sources()) push('source', s.id, s.name, s.at ? core.fmt.ago(s.at) : 'no date', core.url('renaissance/hub.html?id=data-health'), s.path || '', 1);
  for (const e of (await core.events({ q: words[0], limit: 200 }))) push('event', e.id, e.title, `${core.fmt.day(e.t)}, ${e.src}`, e.href ? core.url(e.href) : '', e.note, 1);
  return out.sort((a, b) => b.score - a.score).slice(0, limit);
};

/* ---------------------------------------------------------------- his own headquarters: this phone only, 'intel.v1' */
const PKEY = 'intel.v1';
const blankPrefs = () => ({ v: 1, fav: [], pins: [], order: {}, cats: [], shut: [], view: 'gallery', range: { key: '30d' }, notes: {}, spaces: [], recent: [], look: null });
let P = null;
const load = () => { if (!P) { const x = core.store(PKEY); P = { ...blankPrefs(), ...(isObj(x) ? x : {}) }; for (const k of ['fav', 'pins', 'cats', 'shut', 'spaces', 'recent']) P[k] = arr(P[k]); for (const k of ['order', 'notes']) if (!isObj(P[k])) P[k] = {}; } return P; };
const save = () => { try { localStorage.setItem(PKEY, JSON.stringify(P)); } catch (e) { core.prefs.blocked = true; } core.emit('prefs', P); };
const pid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
core.prefs = {
  blocked: false,
  all: () => load(), get: (k) => load()[k], set: (k, v) => { load()[k] = v; save(); }, reload: () => { P = null; return load(); },
  isFav: (id) => load().fav.includes(id),
  fav: (id, on) => { const p = load(), has = p.fav.includes(id); on = on ?? !has; p.fav = p.fav.filter((x) => x !== id); if (on) p.fav.push(id); save(); return on; },
  /** pin = { type: 'metric' | 'hub' | 'event' | 'text' | 'chart', id, title?, note?, hub? }; chart ids = '<hub>/<name>' (the hub's module draws it: chart(name, el, ctx)) */
  isPinned: (type, id) => load().pins.some((p) => p.type === type && p.id === id),
  pin: (x, on) => { const p = load(), i = p.pins.findIndex((q) => q.type === x.type && q.id === x.id); on = on ?? i < 0; if (i >= 0) p.pins.splice(i, 1); if (on) p.pins.push({ ...x, at: new Date().toISOString() }); save(); return on; },
  note: (hub, text) => { const p = load(), t = String(text || '').trim().slice(0, 2000); if (!t) return null; const n = { id: pid(), t: new Date().toISOString(), text: t }; (p.notes[hub] = arr(p.notes[hub])).unshift(n); save(); return n; },
  dropNote: (hub, id) => { const p = load(); p.notes[hub] = arr(p.notes[hub]).filter((n) => n.id !== id); save(); },
  notes: (hub) => arr(load().notes[hub]),
  /** a workspace: { id, name, items: [pin], made }; saving one with the same id replaces it */
  space: (s) => { const p = load(), x = { id: s.id || pid(), name: String(s.name || 'Workspace').slice(0, 60), items: arr(s.items), made: s.made || new Date().toISOString() }, i = p.spaces.findIndex((q) => q.id === x.id); if (i >= 0) p.spaces[i] = x; else p.spaces.push(x); save(); return x; },
  dropSpace: (id) => { const p = load(); p.spaces = p.spaces.filter((s) => s.id !== id); save(); },
  visit: (id) => { const p = load(); p.recent = [{ id, t: new Date().toISOString() }].concat(p.recent.filter((r) => r.id !== id)).slice(0, 12); save(); },
};

/* ---------------------------------------------------------------- small shared tools */
const ears = {};
core.on = (n, fn) => { (ears[n] = ears[n] || []).push(fn); return () => { ears[n] = ears[n].filter((f) => f !== fn); }; };
core.emit = (n, x) => { for (const f of ears[n] || []) try { f(x); } catch (e) { /* one listener never stops the rest */ } };
/** make an element. Text only: values from files never become markup. on* = a listener; style = an object */
core.h = (tag, attrs, ...kids) => {
  const svg = /^(svg|path|circle|line|g|rect|text|polyline|polygon|defs|linearGradient|stop|title)$/.test(tag), el = svg ? document.createElementNS('http://www.w3.org/2000/svg', tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (v == null || v === false) continue; if (k === 'text') el.textContent = v; else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v); else if (k === 'style' && isObj(v)) for (const [a, b] of Object.entries(v)) el.style.setProperty(a, b); else el.setAttribute(k, v === true ? '' : v); }
  for (const k of kids.flat(3)) if (k != null && k !== false) el.append(k.nodeType ? k : document.createTextNode(String(k)));
  return el;
};
/** a small line of a series ([[iso, v]]). o = { h, area, zero, label, dots }. It takes the element's own colour (currentColor) */
core.spark = (series, o = {}) => {
  const s = arr(series).filter((p) => fin(p[1]) != null), W = 200, H = o.h || 44, svg = core.h('svg', { class: 'ix-spark', viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': o.label || (s.length ? `${s.length} points, from ${core.fmt.num(s[0][1])} to ${core.fmt.num(s[s.length - 1][1])}` : 'no history yet') });
  if (s.length < 2) return svg;
  let lo = Math.min(...s.map((p) => p[1])), hi = Math.max(...s.map((p) => p[1])); if (o.zero) { lo = Math.min(0, lo); hi = Math.max(0, hi); } if (hi === lo) { hi += 1; lo -= 1; }
  const X = (i) => (i / (s.length - 1)) * W, Y = (v) => H - 3 - ((v - lo) / (hi - lo)) * (H - 6), d = s.map((p, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(p[1]).toFixed(1)}`).join('');
  if (o.area !== false) svg.append(core.h('path', { d: `${d}L${W} ${H}L0 ${H}Z`, class: 'ix-spark-a' }));
  if (o.zero && lo < 0) svg.append(core.h('line', { x1: 0, x2: W, y1: Y(0), y2: Y(0), class: 'ix-spark-z' }));
  svg.append(core.h('path', { d, class: 'ix-spark-l' })); return svg;
};
/** the standard number block: label, value, kind and age, its line; a tap opens its source card (core.source) */
core.stat = (id, o = {}) => {
  const el = core.h('button', { type: 'button', class: 'ix-stat', 'data-metric': id, onclick: () => core.source(id) }, core.h('span', { class: 'ix-stat-k', text: (core.def(id) || {}).label || id }), core.h('b', { class: 'ix-stat-v', text: '\u2026' }), core.h('small', { class: 'ix-stat-s' }));
  core.metric(id).then((m) => { el.children[0].textContent = m.label; el.dataset.kind = m.kind; if (m.private) el.dataset.private = ''; if (m.tone) el.dataset.tone = m.tone;
    el.children[1].textContent = m.value == null ? '\u2013' : m.text; el.children[2].textContent = m.value == null ? m.need : [KINDS[m.kind], m.at ? core.fmt.ago(m.at) : ''].filter(Boolean).join(', '); if (m.value == null) el.dataset.empty = '';
    const cut = core.inRange(m.series, o.range); if (o.spark !== false && (cut.length > 2 || m.series.length > 2)) el.append(core.spark(cut.length > 2 ? cut : m.series, { label: `${m.label}, its history` })); });
  return el;
};
/** a sheet from the bottom: core.sheet('Title', nodes) -> close(). One at a time, Esc or a tap outside closes, focus goes back */
core.sheet = (title, ...kids) => {
  const back = document.activeElement; document.querySelectorAll('.ix-sheet').forEach((x) => x.close ? x.close() : x.remove());
  const d = core.h('dialog', { class: 'ix-sheet', 'aria-label': title }, core.h('header', {}, core.h('h2', { text: title }), core.h('button', { type: 'button', class: 'ix-x', 'aria-label': 'Close', onclick: () => d.close() }, core.icon('x'))), core.h('div', { class: 'ix-sheet-b' }, kids));
  d.addEventListener('click', (e) => { if (e.target === d) d.close(); }); d.addEventListener('close', () => { d.remove(); if (back && back.focus) back.focus({ preventScroll: true }); });
  document.body.append(d); d.showModal(); return () => d.close();
};
/** the card behind any number: what it is, how it is worked out, where it comes from, how old it is; pin it */
core.source = async (id) => {
  const m = await core.metric(id), row = (k, v) => (v ? core.h('div', {}, core.h('dt', { text: k }), core.h('dd', { text: v })) : null), s = m.source || {};
  const pinned = () => core.prefs.isPinned('metric', id), b = core.h('button', { type: 'button', class: 'ix-btn', onclick: () => { core.prefs.pin({ type: 'metric', id }); b.textContent = pinned() ? 'Unpin from my workspace' : 'Pin to my workspace'; } }, pinned() ? 'Unpin from my workspace' : 'Pin to my workspace');
  return core.sheet(m.label, core.h('p', { class: 'ix-big', text: m.value == null ? 'Not there yet' : m.text }), m.series.length > 2 ? core.spark(m.series, { h: 72 }) : null,
    core.h('dl', { class: 'ix-dl' }, row('What kind of number', `${KINDS[m.kind]}. ${KIND_SAYS[m.kind]}`), row('How it is worked out', m.how), row('Missing', m.need), row('Note', m.note), row('From', [s.name, s.path].filter(Boolean).join(', ')), row('Updated', m.at ? `${core.fmt.when(m.at)} (${core.fmt.ago(m.at)})` : m.private ? 'Now, from this phone' : 'No date in the file'), row('History', m.series.length > 1 ? `${m.series.length} points, ${core.fmt.day(m.series[0][0])} to ${core.fmt.day(m.series[m.series.length - 1][0])}` : ''), row('Who can see it', m.private ? 'Only this phone. It is never in a file and never sent' : 'Anyone with the site: it is in a public file')),
    core.h('div', { class: 'ix-row-btns' }, b, s.href ? core.h('a', { class: 'ix-btn', href: core.url(s.href), text: 'Open where it lives' }) : null));
};
const ICON = { x: 'M6 6l12 12M18 6L6 18', back: 'M15 5l-7 7 7 7', go: 'M9 5l7 7-7 7', star: 'M12 4l2.5 5.2 5.6.8-4 4 .9 5.7-5-2.7-5 2.7.9-5.7-4-4 5.6-.8z', pin: 'M9 4h6l-1 6 3 3H7l3-3zM12 13v7', note: 'M5 19h14M7 15l8.5-8.5 2.5 2.5L9.5 17.5 6 18z', ask: 'M5 6h14v10h-8l-4 3v-3H5z', src: 'M5 7c0-3 14-3 14 0v10c0 3-14 3-14 0zM5 7c0 3 14 3 14 0M5 12c0 3 14 3 14 0', find: 'M11 5a6 6 0 100 12 6 6 0 000-12zM16 16l4 4', up: 'M6 14l6-6 6 6', down: 'M6 10l6 6 6-6', more: 'M6 12h.01M12 12h.01M18 12h.01', lock: 'M7 11h10v8H7zM9 11V8a3 3 0 016 0v3' };
core.icon = (n) => core.h('svg', { viewBox: '0 0 24 24', class: `ix-i ix-i-${n}`, 'aria-hidden': 'true' }, core.h('path', { d: ICON[n] || ICON.go }));

const saved = load().range || {}; core.range = core.makeRange(saved.key || '30d', saved.from, saved.to);
shared(core);
