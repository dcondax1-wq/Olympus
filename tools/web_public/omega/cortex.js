// OMEGA cortex (2026-12-08, BRAIN screens): the one data layer of PROMETHEUS / GENESIS / POSEIDON / REACTOR. ES module, GET only.
// It reads only what the site already publishes and never invents a number: a missing file = null, and the page says "waiting for data".
//   loadPc()          -> { lite, home } : the PC's 15-minute status post (pc_feed.js, the same channel truth.js uses) + home.json with it laid over
//   loadHub()         -> research/hub.json, else clio/hub.json (the same Research Hub, published under Clio), normalised to { built, t, counts, items, src }
//   loadAtomic()      -> omega/data/atomic.json (the atomic validation tests) or null
//   brainRegions(src) -> the 10 PROMETHEUS regions, each wired to a real part of the system (pure: tests call it with fixtures)
import { ROOT, getJSON, tsec } from './kit.js';
import * as T from '../olympus/truth.js?v=r20';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
export const num = (v) => { const x = typeof v === 'string' ? parseFloat(v.replace(/[$,\s]/g, '')) : v; return typeof x === 'number' && Number.isFinite(x) ? x : null; };
const cut = (x) => { const t = String(x || '').trim(); return t.length >= 80 ? t + '…' : t; };   // the PC cuts its lines at 80 characters
const sentence = (x) => { const t = String(x || '').toLowerCase(); return t.charAt(0).toUpperCase() + t.slice(1); };
const later = (ms, v) => new Promise((r) => setTimeout(() => r(v), ms));
export const usd = (v, signed) => { const x = num(v); if (x == null) return '—'; const a = Math.round(Math.abs(x)).toLocaleString('en-US'); return (x < -0.5 ? '−' : signed && x > 0.5 ? '+' : '') + '$' + a; };
export const int = (v) => (num(v) == null ? '—' : Math.round(num(v)).toLocaleString('en-US'));

/** owner 12-07 21:50 ET: the third Rapid 50K slot was NOT bought; it is never shown. The hidden paper bot never either. */
export const HIDDEN_RE = /rapid\s*eod\s*50k|rapid3|#3\b|slot:empty|blitz/i;
/** research items: only the hidden paper bot and the unbought slot's own key are private (a study of an account TYPE is research) */
export const PRIVATE_RE = /blitz|rapid3/i;

/** a date-only string ('2026-11-28') -> the end of that day in New York (epoch s); a full ISO / epoch -> epoch s */
export function when(v) {
  if (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v)) { const p = Date.parse(v + 'T23:59:00-05:00'); return Number.isFinite(p) ? p / 1000 : null; }
  if (typeof v === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2} (UTC|ET)$/.test(v)) { const p = Date.parse(v.slice(0, 10) + 'T' + v.slice(11, 16) + ':00' + (/UTC$/.test(v) ? 'Z' : '-05:00')); return Number.isFinite(p) ? p / 1000 : null; }
  return tsec(v);
}
/** fresh | aging | stale | waiting, the same rule as the kit's fresh() chip (aging up to 3x the limit) */
export function stateOf(t, sla, now) {
  if (t == null) return 'waiting';
  const age = (now || Date.now() / 1000) - t;
  return age <= sla ? 'live' : age <= sla * 3 ? 'aging' : 'stale';
}
export function ageText(t, now) {
  if (t == null) return 'no time stated';
  const s = Math.max(0, (now || Date.now() / 1000) - t);
  if (s < 90) return 'just now';
  if (s < 3600) return Math.round(s / 60) + ' min ago';
  if (s < 86400 * 2) return Math.round(s / 3600) + ' h ago';
  return Math.round(s / 86400) + ' d ago';
}
const ET = (() => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }); } catch (e) { return null; } })();
export function etStamp(t) { if (t == null) return '—'; try { return ET ? ET.format(new Date(t * 1000)) + ' ET' : new Date(t * 1000).toISOString(); } catch (e) { return '—'; } }

// ------------------------------------------------------------------------------------------------ the PC's status post
let feedP = null;
function pcFeedScript() {
  if (typeof window === 'undefined') return Promise.resolve(null);
  if (window.PC_FEED) return Promise.resolve(window.PC_FEED);
  if (!feedP) {
    feedP = new Promise((res) => {
      try {
        const s = document.createElement('script'); s.src = ROOT + 'pc_feed.js?v=n14'; s.async = true;   // the same file + version truth.js loads
        s.onload = () => res(window.PC_FEED || null); s.onerror = () => res(null); document.head.appendChild(s);
      } catch (e) { res(null); }
    });
  }
  return feedP;
}
/** the newest lite post (pc_feed.fetchLatest: core + extras merged) or null; never waits more than ms */
export async function pcPost(ms) {
  try {
    const F = await Promise.race([pcFeedScript(), later(3000, null)]);
    if (!F) return null;
    const lite = await Promise.race([F.fetchLatest({ feedUrl: ROOT + 'status_feed.json' }), later(ms || 6000, null)]);
    return isObj(lite) ? lite : null;
  } catch (e) { return null; }
}
/** home.json + the PC post laid over it: exactly olympus/truth.js withPcFeed, without asking the channel twice */
export function overlay(home, lite) {
  try {
    const F = typeof window !== 'undefined' ? window.PC_FEED : null;
    if (!F || !isObj(home) || !isObj(lite)) return home;
    const out = F.overlayHome(home, lite);
    return out !== home && Array.isArray(lite.accounts) ? { ...out, pc_accounts: lite.accounts, pc_accounts_t: num(lite.t) } : out;
  } catch (e) { return home; }
}
export async function loadPc() {
  const [home, lite] = await Promise.all([getJSON('home.json'), pcPost()]);
  return { home: home ? overlay(home, lite) : null, lite, rawHome: home };
}

/** the real accounts (truth.js: the PC's numbers first; no hidden paper bot, no paper twin, no unbought slot) */
export function accounts(home) {
  if (!isObj(home)) return [];
  let A = {}, X = [];
  try { A = T.accountsOf(home); } catch (e) { A = {}; }
  try { X = T.extraOf(home); } catch (e) { X = []; }
  const out = [];
  ['lit', 'atlas'].forEach((k) => { const a = A[k]; if (a && a.has && !a.paper) out.push(a); });
  arr(X).forEach((a) => { if (a && a.has && !a.paper && !HIDDEN_RE.test(String(a.id || '') + ' ' + String(a.name || ''))) out.push(a); });
  return out;
}

// ------------------------------------------------------------------------------------------------ the Research Hub
const CLIO_STATUS = { works: 'live', leads: 'lead', rejected: 'rejected', decide: 'decide' };
function familyOf(s) {
  const t = String(s || '').toLowerCase();
  if (/kalshi/.test(t)) return 'kalshi';
  if (/atlas/.test(t)) return 'atlas';
  if (/order.?flow|footprint|absorption|delta/.test(t)) return 'filters';
  if (/\blit\b|zlarior|sweep/.test(t)) return 'lit';
  if (/payout|fee|money|price|\$|business/.test(t)) return 'money';
  if (/risk|drawdown|size|sizing|loss/.test(t)) return 'risk';
  if (/session|london|asia|new york|monday|friday/.test(t)) return 'sessions';
  if (/pc|ninjatrader|alert|feed|update|server/.test(t)) return 'ops';
  return 'management';
}
export function normHub(j, src) {
  if (!isObj(j)) return null;
  if (Array.isArray(j.items)) {
    const items = j.items.filter((x) => isObj(x) && !PRIVATE_RE.test(String(x.title || '') + ' ' + String(x.id || '') + ' ' + String(x.summary || ''))).map((x) => ({
      id: String(x.id || ''), title: String(x.title || ''), family: String(x.family || familyOf(x.title)), status: String(x.status || ''),
      usd: num(x.usd_month), date: /^\d{4}-\d{2}-\d{2}$/.test(String(x.date || '')) ? String(x.date) : '', summary: String(x.summary || ''), url: String(x.url || '') }));
    return { built: String(j.built || ''), t: when(String(j.built || '')), counts: obj(j.counts), items, left: j.items.length - items.length, src: src || 'research/hub.json' };
  }
  if (isObj(j.counts) && (Array.isArray(j.works) || Array.isArray(j.rejected))) {
    const items = [];
    Object.keys(CLIO_STATUS).forEach((k) => arr(j[k]).forEach((x, i) => {
      if (!isObj(x) || PRIVATE_RE.test(String(x.title || '') + ' ' + String(x.line || ''))) return;
      const d = String(x.date || x.added || x.since || '');
      items.push({ id: String(x.id || x.slug || k + '-' + i), title: String(x.title || ''), family: familyOf((x.bot || '') + ' ' + x.title), status: CLIO_STATUS[k],
        usd: num(x.usd_month), date: /^\d{4}-\d{2}-\d{2}$/.test(d) ? d : '', summary: String(x.line || ''), url: x.slug ? '../clio/?read=' + encodeURIComponent(x.slug) : '' });
    }));
    const all = Object.keys(CLIO_STATUS).reduce((n, k) => n + arr(j[k]).length, 0);
    return { built: String(j.built || ''), t: when(String(j.built || '')), counts: {}, items, left: all - items.length, src: src || 'clio/hub.json' };
  }
  return null;
}
export async function loadHub() {
  const a = await getJSON('research/hub.json');
  const n = normHub(a, 'research/hub.json');
  if (n && n.items.length) return n;
  return normHub(await getJSON('clio/hub.json'), 'clio/hub.json');
}
/** counted from the items this site shows (the file's own totals also count private items) */
export function hubCounts(h) {
  if (!h) return null;
  const out = { live: 0, lead: 0, rejected: 0, decide: 0 };
  h.items.forEach((x) => { if (out[x.status] != null) out[x.status]++; });
  out.total = out.live + out.lead + out.rejected + out.decide;
  out.left = h.left || 0;
  return out;
}
export function recentOf(h, days, now) {
  if (!h) return 0;
  const from = (now || Date.now() / 1000) - days * 86400;
  return h.items.filter((x) => { const t = x.date ? when(x.date) : null; return t != null && t >= from; }).length;
}

// ------------------------------------------------------------------------------------------------ atomic validation tests
export function normAtomic(j) {
  if (!isObj(j) || !Array.isArray(j.items)) return null;
  const items = j.items.filter(isObj).map((x) => ({
    id: String(x.id || ''), component: String(x.component || ''), question: String(x.question || ''), verdict: String(x.verdict || '').toUpperCase(),
    effect: String(x.effect_text || ''), n: isObj(x.n) ? x.n : num(x.n), periods: isObj(x.periods) ? x.periods : null, limits: String(x.limitations || '') }));
  return { built: String(j.built || ''), t: when(String(j.built || '')), rule: String(j.rule || ''), items };
}
export async function loadAtomic() { return normAtomic(await getJSON('omega/data/atomic.json')); }
export function verdictCounts(a) {
  const c = {};
  (a ? a.items : []).forEach((x) => { const v = x.verdict || 'UNKNOWN'; c[v] = (c[v] || 0) + 1; });
  return c;
}
export function nTotal(n) { if (num(n) != null) return num(n); if (isObj(n)) return Object.values(n).reduce((s, v) => s + (num(v) || 0), 0); return null; }

// ------------------------------------------------------------------------------------------------ time and sessions (the device clock, in New York)
export function etParts(t) {
  try {
    const f = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
    const p = {}; f.formatToParts(new Date((t || Date.now() / 1000) * 1000)).forEach((x) => { p[x.type] = x.value; });
    const h = parseInt(p.hour, 10) % 24, m = parseInt(p.minute, 10);
    return { wd: p.weekday, h, m, min: h * 60 + m, hm: String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0') };
  } catch (e) { return null; }
}
/** the NQ futures session by the New York clock (CME Globex: Sun 18:00 - Fri 17:00, daily break 17:00-18:00) */
export function sessionOf(t) {
  const p = etParts(t);
  if (!p) return null;
  const m = p.min, wd = p.wd;
  if (wd === 'Sat' || (wd === 'Sun' && m < 18 * 60) || (wd === 'Fri' && m >= 17 * 60)) return { k: 'closed', name: 'Weekend: market closed', span: 'reopens Sun 18:00 ET', open: false, p };
  if (m >= 17 * 60 && m < 18 * 60) return { k: 'break', name: 'Daily break: market closed', span: '17:00–18:00 ET', open: false, p };
  if (m >= 18 * 60 || m < 2 * 60) return { k: 'asia', name: 'Asia session', span: '18:00–02:00 ET', open: true, p };
  if (m < 9 * 60 + 30) return { k: 'london', name: m < 5 * 60 ? 'London session' : 'Pre-market (London / New York)', span: m < 5 * 60 ? '02:00–05:00 ET' : '05:00–09:30 ET', open: true, p };
  if (m < 16 * 60) return { k: 'ny', name: 'New York cash session', span: '09:30–16:00 ET', open: true, p };
  return { k: 'post', name: 'After the cash close', span: '16:00–17:00 ET', open: true, p };
}

// ------------------------------------------------------------------------------------------------ PROMETHEUS: the 10 regions
const MIN = 60, HOUR = 3600;
/** the published bar-data checks (nq/data_health.json) -> { daily, oneMin, files, amber, last } */
function coverage(dh) {
  if (!isObj(dh)) return null;
  const files = arr(dh.files).filter(isObj), f = (name) => files.find((x) => x.file === name) || null;
  const nq1d = f('NQ_1d.csv'), nq1m = f('NQ_1m.csv'), nq5m = f('NQ_5m.csv');
  return { daily: nq1d ? num(nq1d.rows) : null, m1: nq1m ? num(nq1m.rows) : null, m5: nq5m ? num(nq5m.rows) : null, last: String(dh.last_session || (nq1d && nq1d.last) || ''),
    files: files.length, amber: files.filter((x) => x.status === 'amber').length, red: files.filter((x) => x.status === 'red').length, say: String(dh.say || ''),
    es: files.filter((x) => /^ES_/.test(x.file)).map((x) => x.file + ' to ' + x.last), vix: files.filter((x) => /^(VIX|VXN|CBOE)/.test(x.file)).map((x) => x.file + ' to ' + x.last) };
}

/** src = { home (with the PC post laid over), lite (the raw post), hub (normHub), atomic (normAtomic), updates, dh (nq/data_health.json), cal (nq/econ_calendar.json), ofDays, now }
 *  -> [{ id, name, role, maps, state live|aging|stale|waiting|alert, t, sla, value, line, rows [[k, v]], inputs, outputs, sources, limits, links }] */
export function brainRegions(src) {
  const s = obj(src), now = num(s.now) != null ? num(s.now) : Date.now() / 1000;
  const home = isObj(s.home) ? s.home : null, lite = isObj(s.lite) ? s.lite : null;
  const live = obj(obj(home).live), board = obj(obj(home).board), rep = obj(obj(lite).reporter), pcv = obj(obj(lite).pc_verdict);
  const pcT = num(rep.t) || num(obj(lite).t) || null;
  const R = [];
  const add = (r) => { r.state = r.state || stateOf(r.t, r.sla, now); R.push(r); return r; };

  // 1 VISUAL CORTEX: market perception = the bar feed
  {
    const probs = arr(rep.problems).map(String), feedBad = probs.includes('feed_stale') || probs.includes('nt_down') || pcv.code === 'FEED';
    const h = obj(live.health), cloudBarT = num(h.age_min) != null && when(obj(home).built) != null ? when(obj(home).built) - num(h.age_min) * 60 : null;
    const rows = [];
    if (lite) {
      rows.push(['NinjaTrader on the PC', rep.nt === true ? 'connected' : rep.nt === false ? 'not running' : 'not stated']);
      rows.push(['Bar feed', feedBad ? 'FEED STALE' : rep.market_open === false ? 'market closed' : 'no stale-bar flag']);
      if (num(lite.price) != null) rows.push(['NQ price at the report', num(lite.price).toLocaleString('en-US', { minimumFractionDigits: 2 })]);
      rows.push(['PC report', ageText(pcT, now)]);
    }
    if (h.last_bar) rows.push(['Cloud copy: last bar', String(h.last_bar) + (h.stale ? ' (old)' : '')]);
    add({ id: 'visual', name: 'Visual Cortex', role: 'Market perception', maps: 'The NinjaTrader bar feed the bots see',
      t: lite ? pcT : null, sla: 20 * MIN, state: lite ? (feedBad ? 'alert' : null) : 'waiting',
      value: lite ? (feedBad ? 'Feed stale' : rep.nt === true ? 'Bars flowing' : 'Feed unclear') : '', line: lite ? (feedBad ? String(pcv.reason || 'the PC flags stale bars') : 'NinjaTrader ' + (rep.nt ? 'connected' : 'not confirmed') + ' · PC report ' + ageText(pcT, now)) : 'waiting for the PC report',
      rows, inputs: ['NinjaTrader 1- and 5-minute NQ bars on the PC (futures only)'], outputs: ['Bars to Zlarior (LIT) and ATLAS', 'Price for every page'],
      sources: ['PC status post: reporter.nt / market_open / problems, pc_verdict, price', 'home.json live.health (cloud copy)'],
      limits: ['The phone sees the feed only through the PC’s 15-minute post; the exact bar age is not in it. The PC raises FEED STALE when the last 1-minute bar is over 5 minutes old in market hours.', cloudBarT ? 'The cloud copy of the bars ends ' + etStamp(cloudBarT) + '.' : ''].filter(Boolean),
      links: [['../nq/', 'NQ cockpit'], ['titan.html', 'Titan']] });
  }
  // 2 HIPPOCAMPUS: market memory = data coverage
  {
    const c = coverage(s.dh), dt = isObj(s.dh) ? (num(s.dh.built_t) || when(s.dh.built)) : null, od = isObj(s.ofDays) ? arr(s.ofDays.days) : [];
    const rows = [];
    if (c) {
      if (c.daily != null) rows.push(['NQ daily bars', int(c.daily) + ' days (~' + (c.daily / 252).toFixed(1) + ' years)']);
      if (c.m1 != null) rows.push(['NQ 1-minute bars', int(c.m1)]);
      if (c.m5 != null) rows.push(['NQ 5-minute bars', int(c.m5)]);
      rows.push(['Newest session checked', c.last || '—']);
      rows.push(['File checks', c.files + ' files · ' + c.amber + ' amber' + (c.red ? ' · ' + c.red + ' red' : '')]);
    }
    if (od.length) rows.push(['Order-flow tick days', od.length + ' (' + od[0][0] + ' to ' + od[od.length - 1][0] + ')']);
    add({ id: 'hippo', name: 'Hippocampus', role: 'Market memory', maps: 'The futures history every test runs on',
      t: c ? dt : null, sla: 36 * HOUR, value: c && c.daily != null ? int(c.daily) + ' days' : '', line: c ? (c.daily != null ? '~' + (c.daily / 252).toFixed(1) + ' years of NQ daily bars · to ' + c.last : c.say) : 'waiting for nq/data_health.json',
      rows, inputs: ['TradingView NQ1! / ES1! exports and NinjaTrader bars (futures only, never CFD)'], outputs: ['Every backtest and research run', 'The bots’ levels (prior day, week, month)'],
      sources: ['nq/data_health.json (rows, last session, checks)', 'nq/of_days.json (order-flow days)'],
      limits: ['The data check runs with the nightly pull; between runs the newest bars are not counted here.', c && c.say ? 'Last check: ' + c.say : ''].filter(Boolean),
      links: [['../nq/datahealth.html', 'Data health'], ['athena.html', 'Athena archive']] });
  }
  // 3 PREFRONTAL: decisions = the bots' own words in the PC post
  {
    const thoughts = [];
    const g = obj(obj(obj(lite).pc).glance);
    arr(g.bots).forEach((b) => { if (!isObj(b) || HIDDEN_RE.test(String(b.id || '') + ' ' + String(b.name || ''))) return; arr(b.think).forEach((x) => { if (Array.isArray(x) && x[1]) thoughts.push([String(b.name || b.id), String(x[1]).slice(0, 160), String(x[0] || '')]); }); });
    const lb = obj(obj(obj(lite).board).lit), ab = obj(obj(obj(lite).board).atlas);
    if (lb.waiting) thoughts.unshift(['Zlarior', cut(lb.waiting), '']);
    if (ab.waiting) thoughts.splice(lb.waiting ? 1 : 0, 0, ['ATLAS', cut(ab.waiting), '']);
    const ms = obj(obj(lite).pc).model_state;
    const t = lite ? num(obj(obj(lite).board).t) || pcT : null;
    const rows = thoughts.slice(0, 6).map((x) => [x[0] + (x[2] ? ' · ' + x[2] : ''), x[1]]);
    if (ms && typeof ms === 'string') rows.push(['Model state', ms]);
    if (pcv.label) rows.push(['PC verdict', String(pcv.label)]);
    add({ id: 'prefrontal', name: 'Prefrontal Cortex', role: 'Decisions', maps: 'The bots’ latest thoughts in the PC post',
      t: thoughts.length || ms ? t : null, sla: 20 * MIN, value: pcv.label ? sentence(pcv.label) : thoughts.length ? thoughts.length + ' thoughts' : '', line: thoughts.length ? thoughts[0][0] + ': ' + thoughts[0][1] : (lite ? 'no thought in the last post' : 'waiting for the PC report'),
      thoughts, rows, inputs: ['Bars (Visual Cortex)', 'Session windows (Temporal)', 'Risk room (Amygdala)', 'VIX band (Association)'], outputs: ['Entries and skips on the real accounts (NinjaTrader)'],
      sources: ['PC status post: board.lit.waiting, board.atlas.waiting, pc.model_state, glance.bots[].think, pc_verdict'],
      limits: ['A thought is the bot’s own one-line status, posted every 15 minutes; between posts it may have moved on.', 'Only Zlarior and ATLAS are shown; paper bots are not.'],
      links: [['../brain/', 'Markets & Brain'], ['../nq/market.html', 'NQ Market Brain'], ['titan.html', 'Titan']] });
  }
  // 4 CEREBELLUM: execution quality = fills vs plan (ext "fq")
  {
    const fq = obj(obj(lite).fq), ex = obj(fq.ex), t = num(fq.t);
    const has = t != null && num(ex.n) != null;
    const rows = [];
    if (has) {
      rows.push(['Live trades matched to the backtest', int(ex.n) + (ex.fr ? ' (' + ex.fr + ' to ' + (ex.to || '') + ')' : '')]);
      if (num(ex.sl) != null) rows.push(['Slippage, total', usd(ex.sl, true)]);
      if (num(ex.la) != null) rows.push(['Median order latency', num(ex.la).toFixed(1) + ' s']);
      if (num(ex.es) != null) rows.push(['Median entry slippage', num(ex.es) + ' ticks']);
      if (num(ex.mi) != null) rows.push(['Backtest trades missed', int(ex.mi) + (num(ex.mo) != null ? ' (' + int(ex.mo) + ' while the PC was on)' : '')]);
      if (num(ex.mu) != null) rows.push(['Backtest $ on the missed ones', usd(ex.mu, true)]);
      if (num(ex.xt) != null) rows.push(['Extra trades (not in the backtest)', int(ex.xt)]);
    }
    add({ id: 'cerebellum', name: 'Cerebellum', role: 'Execution quality', maps: 'Real fills against the plan',
      t: has ? t : null, sla: 2 * HOUR, value: has ? int(ex.n) + ' matched' : '', line: has ? 'slippage ' + usd(ex.sl, true) + ' · latency ' + (num(ex.la) != null ? num(ex.la).toFixed(0) + ' s' : '—') + ' · ' + int(ex.mi) + ' missed' : 'not measured yet (no fills block in the PC post)',
      rows, inputs: ['Decisions (Prefrontal)', 'NinjaTrader fills'], outputs: ['Slippage and missed-trade checks', 'Alerts when a fill is off plan'],
      sources: ['PC status post extra "fq" (engine/feed_fills.py: Zlarior’s live trades vs the LIT backtest on the same bars, 45 days)'],
      limits: ['Few live trades so far, so these medians move a lot.', 'ATLAS fills are not in this block yet.'],
      links: [['../journal/edge.html', 'Fills vs plan'], ['../trading/', 'Every trade']] });
  }
  // 5 TEMPORAL: session and time
  {
    const se = sessionOf(now), lb = obj(obj(obj(lite).board).lit), ab = obj(obj(obj(lite).board).atlas);
    const ev = arr(obj(s.cal).events).filter((e) => isObj(e) && e.date && e.time).map((e) => ({ ...e, ts: when(e.date + 'T' + e.time + ':00-05:00') })).filter((e) => e.ts != null && e.ts >= now).sort((a, b) => a.ts - b.ts);
    const next = ev[0] || null, nextHigh = ev.find((e) => e.impact === 'high') || null;
    const rows = [];
    if (se) rows.push(['Now (New York)', se.p.wd + ' ' + se.p.hm + ' ET']);
    if (se) rows.push(['Session', se.name + ' · ' + se.span]);
    if (obj(lb.window).text) rows.push(['Zlarior', String(lb.window.text)]);
    if (obj(ab.window).text) rows.push(['ATLAS', String(ab.window.text)]);
    if (next) rows.push(['Next scheduled event', next.date + ' ' + next.time + ' ET · ' + next.title]);
    if (nextHigh && nextHigh !== next) rows.push(['Next high-impact', nextHigh.date + ' ' + nextHigh.time + ' ET · ' + nextHigh.title]);
    if (!next && isObj(s.cal)) rows.push(['Calendar', 'no event left in the published window (to ' + (s.cal.to || '?') + ')']);
    add({ id: 'temporal', name: 'Temporal Lobe', role: 'Session & time', maps: 'The clock, the entry windows, the news calendar',
      t: se ? now : null, sla: 20 * MIN, value: se ? se.p.hm + ' ET' : '', line: se ? se.name + (obj(lb.window).text ? ' · Zlarior ' + String(lb.window.text).replace(/^next entry window /, 'next ') : '') : 'clock unavailable',
      rows, inputs: ['This device’s clock in New York time', 'Entry windows from the PC post', 'nq/econ_calendar.json'], outputs: ['When the bots may enter (Prefrontal)', 'News blackout on Rapid accounts'],
      sources: ['device clock (America/New_York)', 'PC status post: board.lit.window, board.atlas.window', 'nq/econ_calendar.json' + (isObj(s.cal) && s.cal.built ? ' (built ' + s.cal.built + ')' : '')],
      limits: ['Session names are the standard CME Globex hours, not a data feed.', 'Holidays and early closes come from the bots’ own calendar, not this clock.'],
      links: [['equinox.html', 'Equinox: sessions and calendar']] });
  }
  // 6 AMYGDALA: risk and anomalies
  {
    const A = accounts(home).filter((a) => num(a.room) != null && num(a.mll) > 0);
    const tight = A.slice().sort((x, y) => x.room / x.mll - y.room / y.mll)[0] || null;
    const ups = arr(obj(s.updates).items).filter((x) => isObj(x) && !HIDDEN_RE.test(String(x.k || '') + ' ' + String(x.txt || '')));
    const bad = ups.filter((x) => x.lvl === 'bad' || x.lvl === 'warn' || x.lvl === 'error');
    const ut = num(obj(s.updates).t), at = tight ? num(tight.t) : null;
    const rows = [];
    if (tight) rows.push(['Tightest drawdown room', usd(tight.room) + ' of ' + usd(tight.mll) + ' · ' + tight.name + (tight.size ? ' ' + tight.size : '')]);
    A.forEach((a) => { if (a !== tight) rows.push([a.name + (a.size && !String(a.name).includes(a.size) ? ' ' + a.size : ''), usd(a.room) + ' room of ' + usd(a.mll)]); });
    const ntKeys = arr(obj(obj(lite).nt).a).map((x) => (Array.isArray(x) ? String(x[1] || '') : '')).filter((k) => k && !HIDDEN_RE.test(k));
    if (ntKeys.length) rows.push(['Real accounts NinjaTrader sees', ntKeys.length + ' (room published for ' + A.length + ')']);
    rows.push(['Health watch', bad.length ? bad.length + ' warning' + (bad.length > 1 ? 's' : '') : (isObj(s.updates) ? 'no warning' : 'waiting')]);
    bad.slice(0, 4).forEach((x) => rows.push([x.lvl === 'bad' ? 'Problem' : 'Warning', String(x.txt || '').slice(0, 140)]));
    const ratio = tight ? tight.room / tight.mll : null;
    const t = [at, ut].filter((x) => x != null).sort((a, b) => b - a)[0] || null;
    add({ id: 'amygdala', name: 'Amygdala', role: 'Risk & anomalies', maps: 'Drawdown room and the health watch’s warnings',
      t, sla: 2 * HOUR, state: t == null ? 'waiting' : bad.length || (ratio != null && ratio < 0.25) ? 'alert' : null,
      value: tight ? usd(tight.room) : '', line: tight ? 'tightest room ' + usd(tight.room) + ' of ' + usd(tight.mll) + ' (' + tight.name + ') · ' + (bad.length ? bad.length + ' warning(s)' : 'no warning') : (isObj(s.updates) ? (bad.length ? bad.length + ' warning(s)' : 'no warning') + ' · waiting for account numbers' : 'waiting for data'),
      tight, warnings: bad, rows, inputs: ['Account numbers from the PC (truth.js)', 'The hourly health watch (nq/updates.json)'], outputs: ['Stops for the day, size limits, alerts to the owner'],
      sources: ['home.json + PC post via olympus/truth.js (accountsOf, extraOf)', 'nq/updates.json (warn / bad items)'],
      limits: ['Room is the prop firm’s trailing drawdown as the PC last reported it, not a live tick.', 'Simulated or open P&L is never counted as money here.'],
      links: [['capital.html', 'Account towers'], ['../aegis/', 'Aegis risk vault']] });
  }
  // 7 ASSOCIATION: cross-market (VIX / VXN, ES)
  {
    const wb = obj(obj(lite).wb), vx = obj(obj(board.map).vix), h = obj(live.health);
    const cloudBarT = num(h.age_min) != null && when(obj(home).built) != null ? when(obj(home).built) - num(h.age_min) * 60 : null;
    const c = coverage(s.dh);
    const rows = [];
    if (wb.h) rows.push(['Market Brain (PC)', String(wb.h) + (wb.d ? ' · for ' + wb.d : '')]);
    if (num(vx.vix) != null) rows.push(['VIX', num(vx.vix).toFixed(2) + (cloudBarT ? ' · as of ' + etStamp(cloudBarT) : '')]);
    if (num(vx.vxn) != null) rows.push(['VXN (Nasdaq volatility)', num(vx.vxn).toFixed(2)]);
    if (num(vx.move) != null) rows.push(['VIX one-day move (NQ points)', num(vx.move).toFixed(0)]);
    if (c && c.es.length) rows.push(['ES history', c.es.filter((x) => /5m/.test(x))[0] || c.es[0]]);
    if (c && c.vix.length) rows.push(['VIX / VXN history', c.vix.filter((x) => /^VIX/.test(x))[0] || c.vix[0]]);
    const tw = num(wb.t), tv = num(vx.vix) != null ? cloudBarT : null;
    const t = tw != null ? tw : tv;
    add({ id: 'assoc', name: 'Association Cortex', role: 'Cross-market', maps: 'VIX, VXN and ES next to NQ',
      t, sla: tw != null ? 18 * HOUR : 36 * HOUR, value: wb.r ? String(wb.r).charAt(0).toUpperCase() + String(wb.r).slice(1) + ' day' : num(vx.vix) != null ? 'VIX ' + num(vx.vix).toFixed(1) : '',
      line: wb.h ? String(wb.h) : num(vx.vix) != null ? 'VIX ' + num(vx.vix).toFixed(2) + ' · VXN ' + (num(vx.vxn) != null ? num(vx.vxn).toFixed(1) : '—') : 'waiting for data',
      rows, inputs: ['VIX / VXN daily closes (CBOE)', 'ES futures bars', 'The PC’s Market Brain brief'], outputs: ['LIT’s target band (the VIX one-day move)', 'Wide / narrow day expectation'],
      sources: ['PC status post "wb" (engine/wsbrain: the Market Brain brief)', 'home.json board.map.vix (cloud copy)', 'nq/data_health.json (ES / VIX / VXN files)'],
      limits: ['No live ES price is published to the phone; ES lives in the research files.', 'The cloud copy’s VIX belongs to its last bar time shown above.'],
      links: [['../brain/', 'Markets & Brain'], ['../nq/market.html', 'NQ Market Brain']] });
  }
  // 8 RESEARCH CORTEX: research/hub.json
  const hub = s.hub, hc = hubCounts(hub);
  {
    const rec = recentOf(hub, 14, now), newest = hub ? hub.items.filter((x) => x.date).sort((a, b) => (a.date < b.date ? 1 : -1))[0] : null;
    const rows = [];
    if (hc) {
      rows.push(['Ideas on file', int(hc.total)]);
      rows.push(['Dated in the last 14 days', int(rec)]);
      rows.push(['Open leads', int(hc.lead)]);
      rows.push(['Waiting on the owner’s yes / no', int(hc.decide)]);
      if (newest) rows.push(['Newest', newest.date + ' · ' + newest.title.slice(0, 90)]);
      if (hub.left) rows.push(['Private items left out', int(hub.left)]);
      rows.push(['Hub built', hub.built + ' (' + hub.src + ')']);
    }
    add({ id: 'research', name: 'Research Cortex', role: 'Ideas being studied', maps: 'The Research Hub',
      t: hub ? hub.t : null, sla: 48 * HOUR, value: hc ? int(hc.total) + ' ideas' : '', line: hc ? int(rec) + ' new in 14 days · ' + int(hc.lead) + ' open leads · built ' + hub.built : 'waiting for research/hub.json',
      rows, inputs: ['Market memory (Hippocampus)', 'Owner questions', 'The nightly learning and finder loops'], outputs: ['Tests (Validation Cortex)', 'Yes / no decisions for the owner'],
      sources: [hub ? hub.src + ' (built, counts, items)' : 'research/hub.json'], limits: ['The hub is rebuilt by the nightly learning job; its date is the last rebuild, not the last study.'],
      links: [['genesis.html', 'Genesis lab'], ['reactor.html', 'Reactor'], ['../clio/', 'Clio write-ups']] });
  }
  // 9 VALIDATION CORTEX: omega/data/atomic.json
  {
    const a = s.atomic, vc = verdictCounts(a), rows = [];
    if (a) {
      rows.push(['Atomic tests', int(a.items.length)]);
      Object.keys(vc).sort().forEach((k) => rows.push([k.charAt(0) + k.slice(1).toLowerCase(), int(vc[k])]));
      rows.push(['Built', a.built.slice(0, 16).replace('T', ' ') + ' UTC']);
    }
    add({ id: 'valid', name: 'Validation Cortex', role: 'Testing ideas', maps: 'The atomic validation tests',
      t: a ? a.t : null, sla: 48 * HOUR, value: a ? int(a.items.length) + ' tests' : '', line: a ? Object.keys(vc).sort().map((k) => int(vc[k]) + ' ' + k.toLowerCase()).join(' · ') : 'waiting for omega/data/atomic.json',
      rows, inputs: ['Research questions', 'Futures history (2021-25, 2026 halves)'], outputs: ['Verdicts: validated / rejected / inconclusive (Memory Network)'],
      sources: ['omega/data/atomic.json'], limits: a && a.rule ? [a.rule] : ['The file is written by the research job; until it is published this region waits.'],
      links: [['genesis.html', 'Genesis lab']] });
  }
  // 10 MEMORY NETWORK: verified vs rejected
  {
    const rows = [];
    if (hc) {
      rows.push(['Live (verified and trading)', int(hc.live)]);
      rows.push(['Rejected (tested, did not hold)', int(hc.rejected)]);
      rows.push(['Leads (promising, unproven)', int(hc.lead)]);
      rows.push(['Decisions waiting', int(hc.decide)]);
    }
    add({ id: 'memory', name: 'Memory Network', role: 'What is known', maps: 'Verified vs rejected ideas',
      t: hub ? hub.t : null, sla: 48 * HOUR, value: hc ? int(hc.live) + ' verified' : '', line: hc ? int(hc.rejected) + ' rejected · ' + int(hc.lead) + ' leads · ' + int(hc.decide) + ' waiting on a yes / no' : 'waiting for research/hub.json',
      rows, inputs: ['Verdicts (Validation Cortex)'], outputs: ['The rules the bots trade (Prefrontal)', '"Tested and rejected" list that stops repeats'],
      sources: [hub ? hub.src + ' counts' : 'research/hub.json counts'], limits: ['Counts are ideas, not money; a rejected idea can be re-opened only with new proof.'],
      links: [['athena.html', 'Athena archive'], ['../clio/', 'Clio write-ups']] });
  }
  return R;
}

/** the pathways between regions: [from, to, what]; a pathway glows only while its source region is fresh */
export const PATHS = [
  ['visual', 'prefrontal', 'bars feed the decisions'], ['visual', 'hippo', 'bars become history'], ['hippo', 'research', 'history feeds research'],
  ['research', 'valid', 'ideas get tested'], ['valid', 'memory', 'verdicts are kept'], ['memory', 'prefrontal', 'verified rules guide the bots'],
  ['assoc', 'prefrontal', 'VIX band sets the target'], ['temporal', 'prefrontal', 'windows gate entries'], ['amygdala', 'prefrontal', 'risk limits'],
  ['prefrontal', 'cerebellum', 'decisions become orders'], ['cerebellum', 'amygdala', 'fills update the room'],
];
export const isLit = (st) => st === 'live' || st === 'alert';
