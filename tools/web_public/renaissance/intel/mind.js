// THE MIND of Data (lane d-mind, 2026-12-25): one snapshot W of everything the phone knows, a table of days, and the links between areas.
// Used by judge.js (radar, anomalies, bottlenecks, priorities, executive), briefs.js, ask.js and hubs 63-67 and 69. No DOM here (node tests).
//   gather({ core?, storage?, now?, fetchJSON? }) -> W   the phone's private stores (read only) + the site's own files + core's events
//   daily(W) -> [{ id, area, label, unit, private, days: { 'YYYY-MM-DD': number }, src }]
//   connections(W) -> { pairs, counts, checked }          "together, not because": rank correlation, shuffles, false-discovery control, both halves
// PRIVACY: everything read from localStorage stays in this object, in memory, on this phone. Nothing here sends anything anywhere: the only
// requests are GETs of the site's own files, with no question, name or number of his in the address.
import * as P from '../plancore.js?v=7';
import * as F from '../fincore.js?v=1';
import * as AC from '../../agency/agencycore.js';
import * as CC from '../../agency/callcore.js';
import * as OC from '../../agency/offers/offerscore.js?v=2';
import * as JC from '../../journal/journalcore.js';

export { P, F };
export const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
export const arr = (x) => (Array.isArray(x) ? x : []);
export const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
export const plural = (n, w, p) => `${n.toLocaleString('en-US')} ${n === 1 ? w : p || w + 's'}`;
export const usd = (v, sign) => `${v < 0 ? '-' : sign && v > 0 ? '+' : ''}$${Math.abs(Math.round(v)).toLocaleString('en-US')}`;
export const hours = (m) => (m < 60 ? `${Math.round(m)} min` : `${(Math.round(m / 6) / 10).toLocaleString('en-US')} h`);
export const dayWord = (d, today) => P.dayWordLc(d, today);
const median = (a) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
export { median };
export const mean = (a) => (a.length ? a.reduce((s, x) => s + x, 0) / a.length : null);

// the site's own files this lane reads: id -> [path from the site root, the plain name, the page it belongs to]
export const FILES = {
  board: ['board/board.json', 'The Board (last PC report)', 'board/'],
  decisions: ['business/decisions.json', 'Your decisions file', 'business/'],
  dash: ['business/dash.json', 'The strategy tests', 'renaissance/trading.html'],
  truth: ['money/truth.json', 'The money file (payouts and fees)', 'renaissance/money.html'],
  research: ['research/hub.json', 'The research list', 'research/'],
  threads: ['nq/threads.json', 'NQ futures sessions', 'renaissance/hubs/terrain.html'],
  news: ['nq/news_week.json', 'The news calendar', 'renaissance/hubs/calendar.html'],
  health: ['nq/data_health.json', 'The market data check', 'renaissance/dataroom.html'],
  trades: ['odeon/trades.json', 'The trade list', 'journal/'],
  kalshi: ['kalshi/cloud_paper.json', 'The Kalshi paper record', 'kalshi/'],
  pause: ['renaissance/trading_state.json', 'Your trading pause', 'renaissance/trading.html'],
  pcoff: ['pc_off.json', 'Days you switched the PC off', 'renaissance/trading.html'],
  brain: ['renaissance/databrain.json', 'The data index', 'renaissance/dataroom.html'],
  events: ['renaissance/intel/events.json', 'The Olympus event history', 'renaissance/data.html'],
};
export const fromIntel = (path) => (/^[a-z]+:|^#|^\?/.test(path) ? path : path.startsWith('renaissance/') ? path.slice(12) : `../${path}`);   // links are written from renaissance/hub.html

function stamp(f) {                                            // a file's own time, in ms (never the time it was fetched)
  if (!isObj(f)) return null;
  for (const k of ['t', 'built_t']) if (num(f[k]) > 1e9) return f[k] * (f[k] > 1e12 ? 1 : 1000);
  for (const k of ['at', 'updated', 'built', 'asof']) {
    const v = f[k]; if (num(v) > 1e9) return v * (v > 1e12 ? 1 : 1000);
    if (typeof v === 'string') { const t = Date.parse(/^\d{4}-\d\d-\d\d$/.test(v) ? v + 'T17:00:00Z' : v.replace(/ ET$/, ' GMT-0500')); if (Number.isFinite(t)) return t; }
  }
  return null;
}

/* ------------------------------------------------------------------ the snapshot */
export function readPhone(storage) {
  const S = storage || (() => { try { return globalThis.localStorage; } catch (e) { return null; } })();
  const get = (k) => { try { const t = S && S.getItem(k); return t ? JSON.parse(t) : null; } catch (e) { return null; } };
  const has = {}, seen = (k, v) => { has[k] = v != null; return v; };
  const plan = seen('plan', get('ren.planner.v2')), tasks = seen('tasks', get('ren.planner.tasks')), money = seen('money', get('ren.money.v1'));
  const crm = seen('crm', get('agency.crm.v1')), calls = seen('calls', get('agency.calls.v1')), offers = seen('offers', get('agency.offers.v1'));
  const goals = seen('goals', get('argo.goals.v1')), journal = seen('journal', get('journal.v1')), mem = seen('memory', get('jarvis.assistant.v1'));
  const pers = seen('personal', get('ren.personal.v1'));
  const safe = (fn, d) => { try { return fn(); } catch (e) { return d; } };
  return {
    has, any: Object.values(has).some(Boolean),
    plan: safe(() => P.normState(plan), P.blank()), tasks: safe(() => P.normTasks(tasks), []), money: safe(() => F.clean(money), F.blank()),
    crm: safe(() => AC.normState(crm), { leads: {}, log: [] }), calls: safe(() => CC.loadState(JSON.stringify(calls || {})), { leads: [], log: [] }),
    offers: safe(() => OC.normState(offers), { clients: [], invoices: [] }),
    voyage: arr(isObj(goals) ? goals.goals : goals).filter((g) => isObj(g) && g.name),
    journal: isObj(journal) && isObj(journal.entries) ? journal.entries : {},
    memory: { facts: arr(mem && mem.facts).filter((x) => isObj(x) && x.text), todos: arr(mem && mem.todos).filter((x) => isObj(x) && x.text), reminders: arr(mem && mem.reminders).filter((x) => isObj(x) && x.text) },
    bills: arr(pers && pers.bills).filter(isObj), dates: arr(pers && pers.dates).filter(isObj),
  };
}
/** core.events rows (lane d-core) or events.json rows, in one shape: { t, day, kind, area, title, href } */
export function normEvents(list) {
  const out = [];
  for (const e of arr(list)) {
    if (!isObj(e) || e.private) continue;                       // what this phone did itself is read from its own stores, not twice
    const raw = e.t ?? e.at ?? e.time ?? e.date ?? e.day; let t = num(raw); if (t != null && t < 1e12) t *= 1000;
    if (t == null && typeof raw === 'string') t = Date.parse(/^\d{4}-\d\d-\d\d$/.test(raw) ? raw + 'T17:00:00Z' : raw);
    const title = String(e.title || e.text || e.line || e.what || '').replace(/\s+/g, ' ').trim();
    if (!Number.isFinite(t) || !title) continue;
    out.push({ t, day: P.dayOf(new Date(t)), kind: String(e.kind || e.type || ''), area: String(e.area || e.cat || ''), title: plainName(title).slice(0, 200), href: typeof e.href === 'string' && !/^\s*javascript:/i.test(e.href) ? fromIntel(e.href) : '', w: num(e.w) || 1, note: plainName(e.note).slice(0, 240), src: String(e.src || '') });
  }
  return out.sort((a, b) => b.t - a.t);
}
const siteRoot = () => new URL('../../', import.meta.url);
async function getJSON(path) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, k = ac ? setTimeout(() => ac.abort(), 9000) : 0;
  try { const r = await fetch(new URL(path, siteRoot()), { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await r.json() : null; } catch (e) { return null; } finally { clearTimeout(k); }
}
let kept = null;
export async function gather(opts) {
  const o = opts || {}, nowMs = o.now == null ? Date.now() : +o.now;
  if (!o.fresh && !o.now && !o.storage && kept && nowMs - kept.at < 45e3) return kept.W;
  const get = o.fetchJSON || getJSON, names = Object.keys(FILES).filter((n) => n !== 'events' || !(o.core && o.core.events));
  const files = {}, got = await Promise.all(names.map((n) => Promise.resolve(get(FILES[n][0])).catch(() => null)));
  names.forEach((n, i) => { files[n] = isObj(got[i]) || Array.isArray(got[i]) ? got[i] : null; });
  let ev = null; try { ev = o.core && o.core.events ? await o.core.events({}) : files.events; } catch (e) { ev = null; }
  if (isObj(ev) && Array.isArray(ev.events)) ev = ev.events.map((e) => (Array.isArray(e) ? { id: e[0], t: e[1], kind: e[2], area: e[3], w: e[4], title: e[5], src: arr(ev.src)[e[6]], href: e[7], note: e[8] } : e));
  const W = build(files, readPhone(o.storage), nowMs, Array.isArray(ev) ? ev : []);
  try { W.pulse = o.core && o.core.pulse ? arr((await o.core.pulse()).days) : arr(files.events && files.events.days); } catch (e) { W.pulse = []; }
  if (!o.now && !o.storage) kept = { at: nowMs, W };
  return W;
}
const plainName = (s) => String(s || '').replace(/\bBLITZ\b/gi, 'the paper scalper');          // the hidden paper bot has one public name
export function build(files, phone, nowMs, events) {
  if (files.research && Array.isArray(files.research.items)) files.research = { ...files.research, items: files.research.items.map((x) => (isObj(x) ? { ...x, title: plainName(x.title), summary: plainName(x.summary) } : x)).filter(isObj) };
  const d = new Date(nowMs), W = { now: nowMs, today: P.dayOf(d), min: d.getHours() * 60 + d.getMinutes(), files, me: phone, events: normEvents(events), at: {} };
  for (const k of Object.keys(files)) W.at[k] = stamp(files[k]);
  W.pause = (() => { const p = files.pause && files.pause.pause; return isObj(p) && p.until > W.today ? p : null; })();
  W.pcOff = arr(files.pcoff && files.pcoff.days).includes(W.today);
  return W;
}
/** where a number comes from, for the evidence lines */
export function src(W, id) { const f = FILES[id]; return { label: f[1], href: fromIntel(f[2]), at: W.at[id], ok: !!W.files[id] }; }
export const PHONE_SRC = { plan: ['Your Planner, on this phone', 'planner.html'], money: ['Your Money entries, on this phone', 'money.html'], calls: ['Your call list, on this phone', '../agency/call.html'], crm: ['Your lead list, on this phone', 'agency.html'],
  offers: ['Your clients and invoices, on this phone', '../agency/offers/'], journal: ['Your trade journal, on this phone', '../journal/'], memory: ['What you told JARVIS, on this phone', 'more.html'] };
export const mine = (k) => ({ label: PHONE_SRC[k][0], href: PHONE_SRC[k][1], at: null, ok: true, private: true });

/* ------------------------------------------------------------------ one table: a number a day */
const localDay = (ms) => P.dayOf(new Date(ms));
export function daily(W) {
  if (W._daily) return W._daily;
  const { plan: st, tasks } = W.me, today = W.today, out = [], floor = P.addDays(today, -400);
  // fill = true: a day without a record is a real 0 from the first record on (he had the list and finished nothing)
  const add = (id, area, label, unit, map, o) => {
    const x = o || {}, ks = Object.keys(map).filter((k) => P.validDay(k) && k >= floor && k < today).sort(); if (!ks.length) return;
    const days = {}; if (x.fill) for (let d = ks[0]; d < today; d = P.addDays(d, 1)) days[d] = map[d] || 0; else for (const k of ks) days[k] = map[k];
    out.push({ id, area, label, unit, days, n: Object.keys(days).length, private: x.private !== false, src: x.src, word: x.word || label, more: x.more || 'higher' });
  };
  const count = (rows, day, val) => { const m = {}; for (const r of rows) { const d = day(r); if (d) m[d] = (m[d] || 0) + (val ? val(r) : 1); } return m; };
  const done = tasks.filter((t) => t.done && t.doneAt);
  add('tasks', 'planner', 'Tasks finished', '', count(done, (t) => localDay(t.doneAt)), { fill: true, src: 'plan', word: 'you finish more tasks' });
  add('bigtasks', 'planner', 'Important tasks finished', '', count(done.filter((t) => t.prio === 1 || t.prio === 2 || t.goal), (t) => localDay(t.doneAt)), { fill: true, src: 'plan', word: 'you finish more important tasks' });
  const F1 = st.focus.filter((s) => !s.imported && (s.full || s.outcome === 'done'));
  add('focus', 'focus', 'Deep work', 'min', count(F1, (s) => localDay(s.start), (s) => s.mins), { fill: true, src: 'plan', word: 'you do more deep work' });
  add('distract', 'focus', 'Distractions noted', '', count(st.focus, (s) => localDay(s.start), (s) => s.distractions.length), { src: 'plan', word: 'you note more distractions' });
  const evs = st.events, first = evs.map((e) => e.day).sort()[0];
  if (first) {
    const load = {}, early = {}, n = {}; let from = first < floor ? floor : first;
    for (let d = from; d < today; d = P.addDays(d, 1)) {
      const occ = P.expand(evs, d, d).filter((e) => e.start && e.cal !== 'focus'); let m = 0;
      for (const e of occ) m += Math.max(15, (P.toMin(e.end) ?? P.toMin(e.start) + 60) - P.toMin(e.start));
      load[d] = m; n[d] = occ.length; early[d] = occ.some((e) => P.toMin(e.start) < 720) ? 0 : 1;
    }
    add('meetings', 'schedule', 'Time in events', 'min', load, { src: 'plan', word: 'your calendar is fuller' });
    add('events', 'schedule', 'Events in the calendar', '', n, { src: 'plan', word: 'you have more events' });
    add('freeam', 'schedule', 'Free morning', 'yes/no', early, { src: 'plan', word: 'your morning is free' });
  }
  const pf = {}; for (const [d, x] of Object.entries(st.days)) pf[d] = x.focus || x.top3.some((t) => t.text) ? 1 : 0;
  if (Object.keys(pf).length) { const f0 = Object.keys(pf).sort()[0]; for (let d = f0 < floor ? floor : f0; d < today; d = P.addDays(d, 1)) if (!(d in pf)) pf[d] = 0; add('planned', 'planner', 'Planned the day first', 'yes/no', pf, { src: 'plan', word: 'you write a plan for the day' }); }
  const H = st.habits.filter((h) => !h.archived), hl = {};
  for (const [d, x] of Object.entries(st.habitLog)) hl[d] = H.filter((h) => x[h.id]).length;
  if (H.length) add('habits', 'habits', 'Habits kept', '', hl, { fill: true, src: 'plan', word: 'you keep more habits' });
  for (const h of H.filter((x) => x.per === 'day').slice(0, 6)) { const m = {}; for (const [d, x] of Object.entries(st.habitLog)) m[d] = x[h.id] ? 1 : 0; add('habit:' + h.id, 'habits', `Habit: ${h.name}`, 'yes/no', m, { fill: true, src: 'plan', word: `you keep "${h.name}"` }); }
  const day10 = (d) => (/^\d{4}-\d\d-\d\d$/.test(d) ? d : '');
  add('spend', 'money', 'Money spent', '$', count(W.me.money.spend, (s) => day10(s.date), (s) => s.usd), { fill: true, src: 'money', word: 'you spend more' });
  add('income', 'money', 'Money in', '$', count(W.me.money.income, (s) => day10(s.date), (s) => s.usd), { fill: true, src: 'money', word: 'more money comes in' });
  add('calls', 'agency', 'Sales calls', '', count(W.me.calls.log.filter((e) => e.k === 'dial'), (e) => localDay(e.t)), { fill: true, src: 'calls', word: 'you make more sales calls' });
  add('leads', 'agency', 'Lead steps moved', '', count(W.me.crm.log, (e) => e.d), { fill: true, src: 'crm', word: 'more leads move' });
  const T = JC.normTrades(W.files.trades, 5000), byId = new Map(T.map((t) => [t.id, t]));
  add('trades$', 'trading', 'Account trades (MFFU, simulated $)', '$', count(T.filter((t) => t.src === 'real'), (t) => t.day, (t) => t.usd), { private: false, src: 'trades', word: 'the accounts do better' });
  const slip = {}, seen = {}; for (const [id, e] of Object.entries(W.me.journal)) { const t = byId.get(id), d = t ? t.day : e.at ? localDay(e.at < 1e12 ? e.at * 1000 : e.at) : ''; if (!d || !e.rating) continue; seen[d] = (seen[d] || 0) + 1; slip[d] = (slip[d] || 0) + (e.rating === 'plan' ? 0 : 1); }
  add('slips', 'trading', 'Trades off the plan', '', slip, { src: 'journal', word: 'you leave the trading plan more often' });
  const nq = {}, mv = {}; for (const x of arr(W.files.threads && W.files.threads.days)) if (num(x.h) && num(x.l)) { nq[x.d] = Math.round(x.h - x.l); mv[x.d] = Math.round(x.c - x.o); }
  add('nqrange', 'market', 'NQ high to low', 'pts', nq, { private: false, src: 'threads', word: 'NQ moves more' });
  add('nqmove', 'market', 'NQ open to close', 'pts', mv, { private: false, src: 'threads', word: 'NQ rises more' });
  add('kalshi', 'trading', 'Kalshi paper result', '$', count(arr(W.files.kalshi && W.files.kalshi.rows).filter((r) => r.live_leg && num(r.pnl) != null), (r) => r.day, (r) => r.pnl), { private: false, src: 'kalshi', word: 'the Kalshi paper bets do better' });
  add('updates', 'olympus', 'Olympus updates', '', count(arr(W.pulse), (d) => d[0], (d) => num(d[1]) || 0), { fill: true, private: false, src: 'events', word: 'more gets built in Olympus' });
  return (W._daily = out);
}

/* ------------------------------------------------------------------ the statistics (small, honest) */
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export function ranks(a) { const ix = a.map((v, i) => [v, i]).sort((x, y) => x[0] - y[0]), r = new Array(a.length); for (let i = 0; i < ix.length;) { let j = i; while (j + 1 < ix.length && ix[j + 1][0] === ix[i][0]) j++; for (let k = i; k <= j; k++) r[ix[k][1]] = (i + j) / 2 + 1; i = j + 1; } return r; }
export function pearson(x, y) { const n = x.length, mx = mean(x), my = mean(y); let a = 0, b = 0, c = 0; for (let i = 0; i < n; i++) { const u = x[i] - mx, v = y[i] - my; a += u * v; b += u * u; c += v * v; } return b > 0 && c > 0 ? a / Math.sqrt(b * c) : null; }
export const spearman = (x, y) => pearson(ranks(x), ranks(y));
// Shuffles stay inside weekdays and inside weekends, so "both are lower on Saturdays" is not counted as a link. Ranks are taken out of each group's own mean.
export function linkTest(x, y, wk, tries, seed) {
  const n = x.length, res = (v) => { const r = ranks(v), g = [0, 1].map((k) => mean(r.filter((_, i) => wk[i] === k))); return r.map((q, i) => q - g[wk[i]]); };
  const rx = res(x), ry = res(y), rho = pearson(rx, ry); if (rho == null) return null;
  const G = [0, 1].map((k) => wk.map((w, i) => (w === k ? i : -1)).filter((i) => i >= 0)), R = rng(seed || 7), z = [...ry]; let hit = 0;
  // both sides have mean 0 by now, so the shuffled strength is one sum. A pair no shuffle of the first 600 beats gets 10,000: with hundreds of pairs, 1 in 600 is not rare
  let T = tries || 600, bar = 0; for (let i = 0; i < n; i++) bar += rx[i] * ry[i]; bar = Math.abs(bar) * (1 - 1e-12);
  for (let t = 0; t < T; t++) { let s = 0; for (const g of G) { for (let i = g.length - 1; i > 0; i--) { const j = Math.floor(R() * (i + 1)), a = z[g[i]]; z[g[i]] = z[g[j]]; z[g[j]] = a; } for (const i of g) s += rx[i] * z[i]; } if (Math.abs(s) >= bar) hit++; if (t === 599 && T === 600 && hit < 2) T = 10000; }
  const zf = Math.atanh(Math.max(-0.999, Math.min(0.999, rho))), se = 1.06 / Math.sqrt(Math.max(1, n - 3));
  return { rho, p: (hit + 1) / (T + 1), lo: Math.tanh(zf - 1.96 * se), hi: Math.tanh(zf + 1.96 * se), raw: spearman(x, y) };
}
export const MIN_DAYS = 20;
// the areas worth crossing. A pair inside one area, or two sides of the same record, is not a discovery and is never tested
const SAME = new Set(['planner|focus', 'tasks|bigtasks']), CROSS = (a, b) => a.area !== b.area && !SAME.has(`${a.area}|${b.area}`);
const DRIVES = { schedule: 0, habits: 1, market: 2, olympus: 3, planner: 4, focus: 5, agency: 6, trading: 7, money: 8 };     // which one is said first ("when X, Y")
export function connections(W) {
  if (W._links) return W._links;
  const D = daily(W), pairs = [], few = [];
  const wkOf = (d) => { const w = P.dow(d); return w === 0 || w === 6 ? 1 : 0; };
  for (let i = 0; i < D.length; i++) for (let j = i + 1; j < D.length; j++) {
    let a = D[i], b = D[j]; if (!CROSS(a, b)) continue;
    if (DRIVES[a.area] > DRIVES[b.area]) [a, b] = [b, a];
    if (!a.private && !b.private && a.area !== 'olympus' && b.area !== 'olympus' && !(a.area === 'market' && b.area === 'trading')) continue;
    if (a.id === 'olympus') continue;
    for (const lag of [0, 1]) {
      const ds = Object.keys(a.days).map((d) => [d, P.addDays(d, lag)]).filter(([, e]) => e in b.days).sort((p, q) => (p[0] < q[0] ? -1 : 1)), n = ds.length;
      const x = ds.map((p) => a.days[p[0]]), y = ds.map((p) => b.days[p[1]]), spread = (v) => { const c = new Map(); v.forEach((q) => c.set(q, (c.get(q) || 0) + 1)); return v.length - Math.max(...c.values()); };
      if (n < MIN_DAYS) { if (!lag) few.push({ id: `${a.id}~${b.id}`, a, b, n, need: MIN_DAYS - n }); continue; }
      if (spread(x) < 5 || spread(y) < 5) { if (!lag) few.push({ id: `${a.id}~${b.id}`, a, b, n, need: 0, flat: true }); continue; }
      const wk = ds.map((p) => wkOf(p[1])), t = linkTest(x, y, wk, 600, 7 + i * 131 + j * 17 + lag); if (!t) continue;
      const h = n >> 1, r1 = spearman(x.slice(0, h), y.slice(0, h)), r2 = spearman(x.slice(h), y.slice(h)), both = r1 != null && r2 != null && Math.sign(r1) === Math.sign(t.rho) && Math.sign(r2) === Math.sign(t.rho);
      const cut = median(x), hiI = x.map((v, k) => k).filter((k) => (a.unit === 'yes/no' ? x[k] === 1 : x[k] > cut)), loI = x.map((v, k) => k).filter((k) => !hiI.includes(k));
      pairs.push({ id: `${a.id}~${b.id}${lag ? '+1' : ''}`, a, b, lag, n, ...t, both, r1, r2, up: { n: hiI.length, v: mean(hiI.map((k) => y[k])) }, down: { n: loI.length, v: mean(loI.map((k) => y[k])) }, cut, from: ds[0][0], to: ds[n - 1][0], pts: ds.map((p, k) => [x[k], y[k], p[0]]) });
    }
  }
  // "Holds up" = under 5% chance of even ONE such pair by luck among EVERY pair tried (Bonferroni), and the same sign in both halves. q (Benjamini-Hochberg) is kept beside it
  const S = [...pairs].sort((p, q) => p.p - q.p), m = S.length; let q = 1;
  for (let k = m - 1; k >= 0; k--) { q = Math.min(q, (S[k].p * m) / (k + 1)); S[k].q = q; }
  for (const p of pairs) p.level = p.p * m <= 0.05 && p.both ? 'steady' : p.p <= 0.05 ? 'maybe' : 'none';
  const rank = { steady: 0, maybe: 1, none: 2 };
  pairs.sort((p, r) => rank[p.level] - rank[r.level] || Math.abs(r.rho) - Math.abs(p.rho));
  // the same two things on the same day and the day after: only the stronger one is shown, both are counted
  const shown = [], got = new Set(); for (const p of pairs) { const k = p.id.replace('+1', ''); if (!got.has(k)) { got.add(k); shown.push(p); } }
  // three ways to say "busy" against two ways to say "done" is one finding, not six: one per two areas counts, the rest are marked as the same thing
  const fam = new Set(); for (const p of shown) { const k = `${p.a.area}~${p.b.area}`; p.same = p.level !== 'none' && fam.has(k); if (p.level !== 'none') fam.add(k); }
  return (W._links = { pairs: shown, few: few.sort((a, b) => b.n - a.n), checked: pairs.length, steady: shown.filter((p) => p.level === 'steady' && !p.same).length, maybe: shown.filter((p) => p.level === 'maybe' && !p.same).length, series: D });
}
export const LEVEL = { steady: 'Holds up so far', maybe: 'Could be chance', none: 'No link seen' };
export const fmtVal = (v, unit) => (v == null ? 'no number' : unit === '$' ? usd(v) : unit === 'min' ? hours(v) : unit === 'pts' ? `${Math.round(v).toLocaleString('en-US')} points` : unit === 'yes/no' ? `${Math.round(v * 100)}% of days` : `${Math.round(v * 10) / 10}`);
/** a link in words: what was seen, never why */
export function linkWords(p) {
  const when = p.a.unit === 'yes/no' ? `On days ${p.a.word}` : `On days ${p.a.word} than usual`, later = p.lag ? ', the next day' : '';
  return { title: `${p.a.label} and ${p.b.label.charAt(0).toLowerCase() === p.b.label.charAt(0) ? p.b.label : p.b.label.replace(/^([A-Z])(?![A-Z])/, (c) => c.toLowerCase())}${p.lag ? ' the day after' : ''}`,
    line: `${when}${later}: ${p.b.label.replace(/^([A-Z])(?![A-Z])/, (c) => c.toLowerCase())} ${fmtVal(p.up.v, p.b.unit)} on average. Other days: ${fmtVal(p.down.v, p.b.unit)}.`,
    size: `${p.n} days (${p.up.n} against ${p.down.n})`, strength: `${Math.abs(p.rho) >= 0.5 ? 'Strong' : Math.abs(p.rho) >= 0.3 ? 'Medium' : 'Weak'} (${p.rho > 0 ? '+' : ''}${p.rho.toFixed(2)}, likely between ${p.lo.toFixed(2)} and ${p.hi.toFixed(2)})` };
}
