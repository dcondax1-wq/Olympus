/* PULLED APART (owner 2026-12-31, as in the film: two fingers open a hologram): what is inside the part he pulled on.
 *   apart(visual, i, hit, have) -> the picture one level further in, or null when there is nothing under it
 *     hit    the part (jarvis-holo.js hits: { text, ref })          have   { rows, trades, tasks } of jarvis-picture.js
 * All accounts -> one account, its real trades in order -> one trade with its prices.   A month -> the trades of that day.   Won or lost -> those trades.   A day or a list -> the task.
 * A picture may bring its own insides: data.into = [visual or null, one for each part]. Nothing is worked out that the files do not say; a trade with a missing price shows what is there.
 * Pure. Test: tests/test_jarvis_look.cjs */
const arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null), str = (s, n = 90) => (s == null || typeof s === 'object' ? '' : String(s).replace(/\s+/g, ' ').trim().slice(0, n));
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const V = (kind, title, unit, data, from = '') => ({ kind, title, unit, data, from }), cents = (x) => Math.round(x * 100) / 100;
export const nice = (iso, wd = true) => { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(String(iso || '')); if (!m) return ''; const d = new Date(+m[1], +m[2] - 1, +m[3], 12); return `${wd ? WD[d.getDay()] + ' ' : ''}${MON[d.getMonth()]} ${d.getDate()}`; };
export const clock = (hm) => { const m = /^(\d{1,2}):(\d\d)/.exec(String(hm || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'}` : ''; };
const outAt = (s) => (num(s) ? new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(new Date(s * 1000)) : '');
/* the names on the screen and the account in the trade log */
const KEY = { atlas: 'atlas25f', zlarior: 'z50k', fresh25: 'z25k2', rapid1: 'rapid25', rapid2: 'rapid2' }, same = (a, b) => str(a).toLowerCase() === str(b).toLowerCase();
const real = (t) => obj(t) && num(t.usd) !== null && /^\d{4}-\d\d-\d\d/.test(String(t.day || '')), when = (a, b) => `${a.day} ${a.hm || ''}`.localeCompare(`${b.day} ${b.hm || ''}`);
/** trades as standing plates, the oldest left; at most 24, and it says when there are more */
export function run(title, list, from, by = '') {
  const L = arr(list).filter(real).sort(when), S = L.slice(-24); if (!S.length) return null; const names = new Set(S.map((t) => t.an));
  return V('run', title, '$', { of: L.length, sum: cents(L.reduce((a, t) => a + t.usd, 0)), by, items: S.map((t) => ({ d: nice(t.day, false), t: clock(t.hm), side: /^(l|b)/i.test(String(t.side)) ? 'long' : 'short', v: t.usd, who: names.size > 1 ? str(t.an, 40) : '', trade: t })) }, from);
}
export function one(t) {
  if (!real(t)) return null; const long = /^(l|b)/i.test(String(t.side)), e = num(t.e), s = num(t.s), x = num(t.x); if (e === null || (s === null && x === null)) return null; const side = long ? 'long' : 'short', q = num(t.q);
  const moved = s !== null && (long ? s >= e : s <= e);          // a stop that was carried past the entry is no risk any more: drawn as a price, it would read as a loss
  return V('trade', `${nice(t.day)}, ${str(t.an, 40) || 'one trade'}`, 'points', { side, entry: e, stop: moved ? null : s, target: num(t.tg), exit: x, in: clock(t.hm), out: outAt(t.xt), usd: t.usd, name: `${side}${q ? `, ${q} ${q === 1 ? 'micro' : 'micros'}` : ''}` }, moved ? 'Trade log. The stop had been moved past the entry' : 'Trade log');
}
export function account(name, have) {
  const r = arr(have.rows).find((x) => obj(x) && same(x.name, name)), k = r && KEY[r.key], T = arr(have.trades).filter((t) => real(t) && (k ? t.ak === k : same(t.an, name))), title = r ? r.name : str(name, 60); if (!r && !T.length) return null; const x = run(title, T, 'Trade log, real fills'); if (x) return x;
  const $ = (v) => (num(v) === null ? '' : `${v < 0 ? '-' : ''}$${Math.abs(v).toLocaleString('en-US', { maximumFractionDigits: 2 })}`), rows = [[r.funded ? 'Profit' : 'Balance', $(r.bal)], ['Room', $(r.room)], [r.funded ? 'To payout' : 'To pass', $(r.go)]].filter((q) => q[1]); return rows.length ? V('card', title, '', { name: title, sub: 'no trades in the log yet', rows }, "The PC's last report") : null;
}
const task = (t) => (obj(t) && str(t.title) ? V('card', 'On your list', '', { name: str(t.title, 60), sub: t.done ? 'done' : 'open', rows: [['When', [t.due ? nice(t.due) : '', clock(t.time)].filter(Boolean).join(', ')], ['Why', str(t.why, 120)]].filter((x) => x[1]) }, 'Your planner') : null);
const ROWS = { bill: 1, deal: 1, job: 1, file: 1, site: 1 }, one1 = (v, x, d) => V(v.kind, str(x.name, 60), v.unit || '', { ...(v.kind === 'deal' && Array.isArray(d.stages) ? { stages: d.stages } : {}), ...x }, str(v.from, 60));
export function apart(v, i, hit, have) {
  if (!obj(v) || !obj(v.data) || !(i >= 0)) return null; const d = v.data, H = obj(have) ? have : {}, trades = arr(H.trades).filter(real), ref = hit && hit.ref !== undefined ? hit.ref : i;
  if (Array.isArray(d.into)) return obj(d.into[i]) ? d.into[i] : null;
  if (ROWS[v.kind] && Array.isArray(d.items)) { const x = d.items[ref]; if (!obj(x)) return null; const s = one1(v, x, d); return d.items.length > 1 ? s : null; }          /* a row of his bills, deals, jobs, files, shops: that one, solid */
  if (v.kind === 'run') return d.items && d.items[ref] ? one(d.items[ref].trade) : null;
  if (v.kind === 'compare' || v.kind === 'bars' || v.kind === 'table') { const x = arr(d.items || d.rows)[ref], name = Array.isArray(x) ? x[0] : x && (x.name || x.label); return name ? account(name, { rows: H.rows, trades }) : null; }
  if (v.kind === 'path') { const f = arr(H.rows).filter((r) => r.funded); return f.length === 1 && /payout/i.test(v.title) ? account(f[0].name, { rows: H.rows, trades }) : null; }
  if (v.kind === 'month') { const T = trades.filter((t) => t.day === ref); return v.unit === '$' && T.length ? run(nice(ref), T, 'Trade log, real fills') : null; }
  if (v.kind === 'split') { const n = arr(d.parts || d.items)[ref], w = str(Array.isArray(n) ? n[0] : n && n.name), m = new RegExp(`^(${MON.join('|')})[a-z]*: trades$`, 'i').exec(v.title), s = /^won$/i.test(w) ? 1 : /^lost$/i.test(w) ? -1 : 0, want = num(Array.isArray(n) ? n[1] : n && n.value); if (!m || !s) return null; const k = `-${String(MON.findIndex((x) => x.toLowerCase() === m[1].toLowerCase()) + 1).padStart(2, '0')}-`, T = trades.filter((t) => t.day.includes(k) && Math.sign(t.usd) === s); return T.length === want ? run(`${v.title.split(':')[0]}: ${w.toLowerCase()}`, T, 'Trade log, real fills') : null; }
  if (/^(steps|list|hours|day)$/.test(v.kind)) { const text = String((hit && hit.text) || '').toLowerCase(), T = arr(H.tasks).filter((t) => t && str(t.title).length > 2 && text.includes(str(t.title).toLowerCase())); return T.length === 1 && (T[0].why || T[0].due) ? task(T[0]) : null; }
  return null;
}
