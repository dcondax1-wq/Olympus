// OLYMPUS HQ data (day-olyworld 2026-12-07): the ONE place the world reads real numbers. Nothing in the city moves "because of data" unless
// it comes from here, and here only reads what the site already publishes:
//   ../home.json (the cloud copy) with the PC's 15-minute post laid over it (olympus/truth.js withPcFeed -> pc_feed.js, the rule every app
//   uses): the bots' state, today's $ and the drawdown room of the REAL accounts (Zlarior, ATLAS, the PC's other real accounts; the hidden paper bot, paper
//   and cloud twins never), the bots' own thoughts (live.pc.glance.bots[].think);
//   ../research/hub.json: every idea on file and the dated ones (the research activity).
// No number is invented: a missing source = { wait: true } and the place shows "waiting for data", calm.
// ES module. model() is pure (tests call it with fixtures); load() fetches (GET only, nothing written).
import * as T from '../olympus/truth.js?v=r20';

/** the landmarks: the world name, the plain job, the page it opens (real, live pages of the site) */
export const PLACES = [
  { id: 'titan', name: 'Titan', job: 'Trading floor', href: '../nq/', what: 'The bots right now: accounts, trades, drawdown' },
  { id: 'prometheus', name: 'Prometheus', job: 'Bot brains', href: '../brain/', what: 'Every bot as one brain: what it is thinking, next trade' },
  { id: 'aegis', name: 'Aegis', job: 'Risk vault', href: '../aegis/', what: 'Drawdown left and when to stop for the day' },
  { id: 'athena', name: 'Athena', job: 'Archive', href: '../archive/', what: 'Everything we ever tested, searchable' },
  { id: 'reactor', name: 'Reactor', job: 'Research engine', href: '../clio/', what: 'Every study in plain words' },
  { id: 'gateway', name: 'Gateway', job: 'Every place', href: '../gate/', what: 'Home: every dashboard, one tap away' },
];
/** more doors in the Gateway's list (real pages; no number of their own) */
export const MORE = [
  { id: 'home', name: 'Home', job: 'Start here', href: '../gate/' },
  { id: 'warroom', name: 'War Room', job: 'Every bot, every step', href: '../warroom/' },
  { id: 'trading', name: 'Trading', job: 'Every trade', href: '../trading/' },
  { id: 'money', name: 'Money', job: 'Accounts and payouts', href: '../business/' },
  { id: 'forge', name: 'Strategy forge', job: 'Strategies tested', href: '../prometheus/' },
  { id: 'jarvis', name: 'Jarvis', job: 'Ask anything', href: '../jarvis/' },
];

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const num = (v) => { const x = typeof v === 'string' ? parseFloat(v.replace(/[$,\s]/g, '')) : v; return typeof x === 'number' && Number.isFinite(x) ? x : null; };
export function money(n, signed) {
  const v = Math.round(Math.abs(n)), s = '$' + v.toLocaleString('en-US');
  if (!signed) return (n < 0 && v ? '-' : '') + s;
  return (n > 0.5 ? '+' : n < -0.5 ? '-' : '') + s;
}
const QUIET_S = 20 * 60, SILENT_S = 6 * 3600, THINK_S = 2 * 3600, RECENT_D = 14;
export const LEVEL = { trade: 1, scan: 0.62, idle: 0.36, quiet: 0.2, silent: 0.08, off: 0.05, unknown: 0.08 };

function wait(why) { return { wait: true, v: '', s: why || 'waiting for data' }; }

/** the bots' state from the PC post: trade | scan | idle | quiet | silent | off | unknown */
function botsOf(home, ages, now) {
  const h = obj(home), pc = obj(obj(h.live).pc), board = obj(h.board);
  const age = ages && ages.pc ? ages.pc.age : null;
  const running = typeof pc.running === 'boolean' ? pc.running : typeof board.running === 'boolean' ? board.running : null;
  const open = [];
  ['lit', 'atlas'].forEach((k) => {
    const ps = obj(obj(board[k]).position);
    if (num(ps.entry_t) > 0) open.push({ key: k, name: k === 'lit' ? 'Zlarior' : 'ATLAS', side: String(ps.side || (num(ps.dir) === -1 ? 'SHORT' : 'LONG')).toUpperCase() === 'SHORT' ? 'short' : 'long', pnl: num(ps.unrealized_usd) });
  });
  const armed = ['lit', 'atlas'].filter((k) => String(obj(board[k]).badge || '').toUpperCase() === 'LIVE').length;
  let level = 'unknown', word = 'No report from the PC yet';
  if (age == null) { level = 'unknown'; }
  else if (running === false) { level = 'off'; word = 'Bots stopped'; }
  else if (age > SILENT_S) { level = 'silent'; word = 'PC silent for ' + T.ageWords(age); }
  else if (open.length) { level = 'trade'; word = 'In a trade: ' + open[0].name + ' ' + open[0].side; }
  else if (age > QUIET_S) { level = 'quiet'; word = 'Bots flat · PC quiet ' + T.ageWords(age); }
  else if (armed) { level = 'scan'; word = 'Bots live · flat, scanning'; }
  else { level = 'idle'; word = 'Bots on · flat'; }
  return { level, word, age, open, armed, running, has: age != null };
}

/** the real accounts (no hidden paper bot, no paper / cloud twin) with numbers */
function accountsOf(home) {
  if (!isObj(home)) return [];
  let A = {}, X = [];
  try { A = T.accountsOf(home); } catch (e) { A = {}; }
  try { X = T.extraOf(home); } catch (e) { X = []; }
  const out = [];
  ['lit', 'atlas'].forEach((k) => { const a = A[k]; if (a && a.has && !a.paper) out.push(a); });
  (X || []).forEach((a) => { if (a && a.has && !a.paper) out.push(a); });
  return out;
}

/** the bots' own thoughts in the PC post (glance.bots[].think), the newest first; the hidden paper bot is never shown */
function thoughtsOf(home, now) {
  const g = obj(obj(obj(obj(home).live).pc).glance), t = num(g.t);
  if (t == null || now - t > THINK_S) return { list: [], t, fresh: false };
  const list = [];
  (Array.isArray(g.bots) ? g.bots : []).forEach((b) => {
    if (!isObj(b) || /blitz/i.test(String(b.id || '') + ' ' + String(b.name || ''))) return;
    (Array.isArray(b.think) ? b.think : []).forEach((x) => { if (Array.isArray(x) && x[1]) list.push({ bot: String(b.name || b.id || ''), at: String(x[0] || ''), text: String(x[1]).slice(0, 160) }); });
  });
  return { list, t, fresh: true };
}

/** the research hub: every idea on file + how many are dated in the last RECENT_D days */
function researchOf(hub, now) {
  if (!isObj(hub) || !isObj(hub.counts)) return null;
  const c = hub.counts, total = ['live', 'decide', 'lead', 'rejected'].reduce((s, k) => s + (num(c[k]) || 0), 0);
  const items = Array.isArray(hub.items) ? hub.items : [];
  const from = now - RECENT_D * 86400;
  let recent = 0;
  items.forEach((it) => { const d = isObj(it) && /^\d{4}-\d{2}-\d{2}$/.test(String(it.date || '')) ? Date.parse(it.date + 'T12:00:00Z') / 1000 : NaN; if (Number.isFinite(d) && d >= from && d <= now + 86400) recent++; });
  return { total: total || items.length, recent, built: String(hub.built || ''), live: num(c.live) || 0 };
}

/** the whole world model (pure). src = { home, hub, now } -> one entry per landmark + the city's activity */
export function model(src) {
  const s = obj(src), now = num(s.now) != null ? num(s.now) : Date.now() / 1000;
  const home = isObj(s.home) ? s.home : null;
  let ages = null;
  try { ages = home ? T.agesOf(home, now) : null; } catch (e) { ages = null; }
  const bots = botsOf(home, ages, now), accts = accountsOf(home), th = thoughtsOf(home, now), rs = researchOf(s.hub, now);
  const M = { now, has: false, bots, places: {} };
  // TITAN: today's $ across the real accounts + the bots' state
  if (accts.length && bots.has) {
    const day = accts.reduce((a, x) => a + (num(x.today) || 0), 0);
    M.places.titan = { v: money(day, true), s: 'today · ' + bots.word.charAt(0).toLowerCase() + bots.word.slice(1), n: Math.round(day), tone: day > 0.5 ? 'up' : day < -0.5 ? 'down' : '' };
  } else M.places.titan = wait(bots.has ? 'waiting for account numbers' : 'waiting for data');
  // AEGIS: the smallest drawdown room among the real accounts (the one closest to its floor)
  const rooms = accts.filter((a) => num(a.room) != null && num(a.mll) > 0);
  if (rooms.length) {
    const a = rooms.slice().sort((x, y) => x.room / x.mll - y.room / y.mll)[0], ratio = Math.max(0, Math.min(1, a.room / a.mll));
    M.places.aegis = { v: money(a.room), s: 'room left · ' + a.name + (rooms.length > 1 ? ' (tightest of ' + rooms.length + ')' : ''), n: Math.round(a.room), ratio, tone: ratio < 0.25 ? 'down' : ratio < 0.5 ? 'warn' : 'up' };
  } else M.places.aegis = wait();
  // PROMETHEUS: how many thoughts the bots posted in their last report (the brain's lit nodes)
  if (th.fresh && th.list.length) M.places.prometheus = { v: String(th.list.length), s: 'bot thoughts · newest ' + (th.list[0].at || '') + ' ' + th.list[0].bot, n: th.list.length, thoughts: th.list.slice(0, 24) };
  else M.places.prometheus = wait(bots.has ? 'no fresh bot thoughts' : 'waiting for data');
  if (th.fresh && th.list.length) M.places.prometheus.heat = Math.min(1, th.list.length / 12);
  // ATHENA: every idea on file; REACTOR: the ones dated in the last 14 days (its intensity)
  if (rs) {
    M.places.athena = { v: rs.total.toLocaleString('en-US'), s: 'ideas on file · ' + rs.live + ' live', n: rs.total };
    M.places.reactor = { v: String(rs.recent), s: 'new in ' + RECENT_D + ' days' + (rs.built ? ' · built ' + rs.built : ''), n: rs.recent, heat: Math.min(1, rs.recent / 10) };
  } else { M.places.athena = wait(); M.places.reactor = wait(); }
  // GATEWAY: the doors in its list (the landmarks + the extra doors)
  M.places.gateway = { v: String(PLACES.length - 1 + MORE.length), s: 'places one tap away', n: PLACES.length - 1 + MORE.length, nav: true };
  // the real accounts, by name only (no id): today's $ and the room, for the trading floor's screens
  M.accounts = bots.has ? accts.map((a) => ({ name: String(a.name || '').slice(0, 24), today: money(num(a.today) || 0, true), tone: (num(a.today) || 0) > 0.5 ? 'up' : (num(a.today) || 0) < -0.5 ? 'down' : '', room: num(a.room) != null ? money(a.room) : '' })) : [];
  M.has = ['titan', 'aegis', 'prometheus', 'athena'].some((k) => !M.places[k].wait);
  // the city's activity: lit windows + traffic follow the bots (calm when there is no word from the PC)
  M.activity = LEVEL[bots.level] != null ? LEVEL[bots.level] : LEVEL.unknown;
  M.status = bots.has ? bots.word + (ages && ages.pc && ages.pc.age != null ? ' · PC ' + (ages.pc.short || '') : '') : 'Waiting for data: no report from the PC yet';
  return M;
}

/** fetch the sources (GET only). opts.base = the site root URL; opts.demo = the bundled SAMPLE (labelled on screen) */
export async function load(opts) {
  const o = opts || {}, base = o.base || new URL('../', import.meta.url).href;
  const get = (rel) => fetch(base + rel + (rel.indexOf('?') < 0 ? '?t=' : '&t=') + Date.now(), { cache: 'no-store' })
    .then((r) => (r && r.ok ? r.json() : null)).then((j) => (j && typeof j === 'object' ? j : null), () => null);
  if (o.demo) {
    const f = await get('world/fixture.json');
    return f ? { home: f.home || null, hub: f.hub || null, now: num(f.now), demo: true } : { home: null, hub: null, demo: true };
  }
  const [home0, hub] = await Promise.all([get('home.json'), get('research/hub.json')]);
  let home = home0;
  try {
    const h2 = await Promise.race([T.withPcFeed(home0 || {}), new Promise((r) => setTimeout(() => r(null), 4500))]);
    if (h2 && (home0 || Object.keys(h2).length)) home = h2;
  } catch (e) { /* home.json as it was */ }
  return { home: home && Object.keys(home).length ? home : null, hub, demo: false };
}
