// JARVIS on every page, where a number COMES FROM (loaded with anywhere-point.js). He does not guess: he looks for the very number in the files this
// page itself read (the browser's own list of them, this site only, from its cache) and names the file whose words fit, and when it was written.
//   source(x, { root }) -> { t: "From the PC's last report, Wed 3:11 PM", old: days | null, file, found: true | false } | null
//   pure, tested in node: seek(json, x) -> { score, path } | null, stamp(json, _, path) -> ms | null (the file's own word only), plain(file)
// Nothing leaves the phone: only files the page already has are read again, never another address. The hidden bot is never named.
const NAMES = { 'board/board.json': "the PC's last report", 'nq/hubs/dayplan.json': 'the day plan', 'nq/hubs/vol.json': 'the volatility file', 'nq/hubs/gamma.json': 'the dealer gamma file', 'nq/hubs/liquidity.json': 'the liquidity file',
  'nq/week_review.json': 'the weekly trade review', 'business/goals.json': 'the goals file', 'business/plan.json': 'the money plan', 'nq/brief.json': 'the morning brief', 'trading/trades.json': 'the trade journal', 'nq/hubs/events.json': 'the event calendar',
  'renaissance/agency_bot.json': 'the agency file', 'agency/leads/summary.json': 'the lead list', 'kalshilab/data/state.json': "Kalshi Lab's last scan", 'nq/hubs/orderflow.json': 'the order flow file', 'nq/hubs/rates.json': 'the rates file',
  'nq/hubs/earnings.json': 'the earnings file', 'nq/hubs/portfolio.json': 'the picks file', 'research/foundry/leaderboard.json': 'the strategy test results', 'nq/dataroom.json': 'the NQ price file', 'nq/hubs/terrain.json': 'the NQ session file' };
const HIDDEN = new RegExp('bl' + 'itz', 'i'), SMALL = 4e6;
const low = (s) => String(s || '').toLowerCase().replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[^a-z0-9]+/g, ' ').trim();
export function plain(file) { return NAMES[file] || (/(^|\/)(board|status)[^/]*\.json$/.test(file) ? "the PC's last report" : `the ${low(file.split('/').pop().replace(/\.json$/, ''))} file`); }
const SAME = { pass: ['pass', 'topass'], payout: ['payout', 'topayout'], room: ['room'], profit: ['profit', 'net', 'pnl'], balance: ['balance', 'equity'], win: ['win', 'wins', 'wr', 'hit'], trades: ['trades', 'n'], price: ['price', 'last', 'close'], month: ['month', 'mo'], drawdown: ['dd', 'drawdown'], high: ['high', 'hi', 'h'], low: ['low', 'lo', 'l'] };
/** the same number inside a file, with how well its place there fits the words on the page */
export function seek(json, x) {
  const raw = String(x.value).replace(/[^\d.]/g, ''), dec = (raw.split('.')[1] || '').length, want = Math.abs(x.n), digits = raw.replace(/^0+|\./g, '').length;
  if (!isFinite(want) || !digits) return null;
  const big = /\d\s?[kKMB]\b/.test(x.value), words = low(`${x.head} ${x.label}`).split(' ').filter((w) => w.length > 1), hits = [], seen = { n: 0 };
  const eq = (v) => { const a = Math.abs(v); if (big) return Math.abs(a - want) <= want * .006; const f = Math.pow(10, dec); return Math.abs(Math.round(a * f) / f - want) < 1e-9 || Math.abs(Math.floor(a * f) / f - want) < 1e-9 || x.unit === '%' && a <= 1 && Math.abs(Math.round(a * 100 * f) / f - want) < 1e-9; };
  (function walk(o, path, names) {
    if (seen.n++ > 60000 || path.length > 9) return;
    if (typeof o === 'number') { if (eq(o)) hits.push({ path, names }); return; }
    if (typeof o === 'string') { if (digits > 2 && o.length < 400 && o.indexOf(String(x.value).replace(/^[+−–-]/, '')) >= 0) hits.push({ path, names: names.concat(low(o)), text: true }); return; }
    if (!o || typeof o !== 'object') return;
    const own = Array.isArray(o) ? names : names.concat([o.name, o.title, o.label, o.id, o.key, o.plan, o.k, o.t].filter((v) => typeof v === 'string' && v.length < 60).map(low));
    for (const k of Object.keys(o)) if (!HIDDEN.test(k)) walk(o[k], path.concat(k), own);
  })(json, [], []);
  let best = null;
  for (const h of hits) {
    const key = low(h.path.slice(-2).join(' ')).split(' '), near = low(h.names.join(' ')).split(' '); let s = Math.min(digits, 5) - 1 - Math.min(3, hits.length / 4);
    for (const w of words) { const like = SAME[w] || [w]; if (like.some((y) => key.indexOf(y) >= 0)) s += 3; else if (near.indexOf(w) >= 0) s += 1; }
    if (HIDDEN.test(h.names.join(' '))) continue;
    if (!best || s > best.score) best = { score: s, path: h.path.join('.'), n: hits.length };
  }
  return best;
}
/* a time as the files write it: seconds, milliseconds, "2026-12-31", "2026-12-31 20:58 ET", "2026-12-31T20:58:00Z", "... UTC", "... -0500"; a time with no zone is New York */
const ms = (v) => {
  if (typeof v === 'number') return v > 1e12 ? v : v > 1e9 ? v * 1000 : null; if (typeof v !== 'string') return null;
  const m = /^(20\d\d-\d\d-\d\d)(?:[T ](\d\d:\d\d(?::\d\d(?:\.\d+)?)?)\s*(Z|UTC|GMT|ET|EST|EDT|[+-]\d\d:?\d\d)?)?$/.exec(v.trim()); if (!m) return null; if (!m[2]) return Date.parse(m[1] + 'T21:00:00Z') || null;
  const mo = +m[1].slice(5, 7), z = !m[3] || /^E/.test(m[3]) ? (m[3] === 'EDT' || m[3] !== 'EST' && mo > 3 && mo < 11 ? '-04:00' : '-05:00') : /^[ZUG]/.test(m[3]) ? 'Z' : m[3].replace(/^(.\d\d)(\d\d)$/, '$1:$2'), d = Date.parse(`${m[1]}T${m[2]}${z}`); return isNaN(d) ? null : d;
};
const WHEN = ['asof', 'asof_et', 'as_of', 'generated', 'generated_at', 'updated', 'updated_at', 'built_t', 'built', 'made', 'fetched', 'checked', 'at', 'ts', 't', 'time', 'date'];
/** when a file says it was written; for the PC's report the moment the PC spoke, not the moment the cloud copied it. Only the file's own word counts: the
    header of a download says when the site was published, which is not when the number was measured. No word in the file = null, and he says so */
export function stamp(j, header, path) {
  if (!j || typeof j !== 'object') return null;
  if (path) { let o = j, t = null; for (const k of String(path).split('.')) { o = o && o[k]; if (o && typeof o === 'object' && !Array.isArray(o)) t = ms(o.src_t) || t; } if (t) return t; }
  if (Array.isArray(j.accounts)) { const L = j.accounts.map((a) => ms(a && a.src_t)).filter(Boolean); if (L.length) return Math.max(...L); }
  for (const k of WHEN) { const t = ms(j[k]); if (t) return t; } return null;
}
/** the file gives a day and no hour: then no hour is told either */
export const dayOnly = (j) => { if (!j || Array.isArray(j.accounts) && j.accounts.some((a) => a && ms(a.src_t))) return false; const k = WHEN.find((x) => ms(j[x])); return !!k && /^\d{4}-\d\d-\d\d$/.test(j[k]); };
export const when = (t, now) => { const d = new Date(t), o = { timeZone: 'America/New_York' }, days = Math.floor((now - t) / 864e5); return { t: d.toLocaleString('en-US', Object.assign({ weekday: 'short' }, days > 5 ? { month: 'short', day: 'numeric' } : {}, { hour: 'numeric', minute: '2-digit' }, o)) + ' ET', days }; };
const got = new Map();                                               // address -> what was in it, for a minute
async function readFile(u, root) {
  const file = u.slice(root.length).split('?')[0]; if (HIDDEN.test(file)) return null;
  try { const r = await fetch(u, { cache: 'force-cache' }); if (!r.ok || +(r.headers.get('content-length') || 0) > SMALL) return null; const s = await r.text(); if (s.length > SMALL) return null; return { file, json: JSON.parse(s) }; } catch (_) { return null; }
}
/** the data files this page has read: [{ file, json }] */
export async function files(root) {
  const R = performance.getEntriesByType('resource'), me = R.find((e) => /\/jarvis\/chain\.js/.test(e.name)), t0 = me ? me.startTime : Infinity, last = new Map();   // what JARVIS read himself, after his brain came, is not the page's
  R.forEach((e) => { const u = e.name; if ((e.startTime < t0 || last.has(u.split('?')[0])) && u.indexOf(root) === 0 && /\.json(\?|$)/.test(u) && !/manifest|search-index|meaning/.test(u)) last.set(u.split('?')[0], u); });
  const now = Date.now(), out = await Promise.all([...last.values()].slice(-30).map((u) => { let g = got.get(u); if (!g || now - g.t > 6e4) { g = { t: now, p: readFile(u, root) }; got.set(u, g); } return g.p; }));
  return out.filter(Boolean);
}
export async function source(x, cfg) {
  const F = await files(cfg.root); if (!F.length) return null;
  let best = null;                                                   // the PC's own report wins a tie: other files copy from it
  for (const f of F) { const h = seek(f.json, x); if (h && f.file === 'board/board.json') h.score += 2; if (h && (!best || h.score > best.h.score)) best = { f, h }; }
  if (!best || best.h.score < 3.5) return { found: false, file: null, old: null, t: '' };
  const t = stamp(best.f.json, null, best.h.path), w = t && t < Date.now() + 36e5 ? when(t, Date.now()) : null;
  return { found: true, file: best.f.file, score: best.h.score, path: best.h.path, old: w ? w.days : null, t: `From ${plain(best.f.file)}${w ? ', ' + w.t : ', which gives no date'}${w && w.days >= 1 ? ` (${w.days} day${w.days > 1 ? 's' : ''} old)` : ''}` };
}
