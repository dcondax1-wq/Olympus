/* ONE RULE FOR OLD MONEY FORECASTS (2026-12-26). Trading is on hold, so a forecast made with both bots trading is not true any more.
 * Every page and JARVIS ask here; the builders ask tools/hold.py (the same rule; tests/test_money_hold.py runs both on the same cases).
 *   HIDE a forecast while the hold runs (business/goals.json hold.until is after today) AND, once it is over, for as long as the
 *   forecast's own date is before the hold's end. So a page comes back by itself with the first numbers made after the hold.
 * goals.json is the truth. It forgets the hold once the hold is over, so LAST keeps the newest end date (a later date in goals.json wins).
 * Pure ES module: no DOM; goals() is the only fetch. Text for people goes through the caller's textContent. */
export const FROM = '2026-12-22', LAST = '2027-01-05';
const DAY = /^\d{4}-\d\d-\d\d/, MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const ymd = (s) => { const m = DAY.exec(String(s == null ? '' : s)); return m ? m[0] : ''; };
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
/** the New York date of a time (ms) */
export function etDay(ms) { const d = new Date(ms == null ? Date.now() : ms); try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(d); } catch (_) { return d.toISOString().slice(0, 10); } }
/** the hold's end from goals.json ('' = the file says no hold); no file at all = the last end we know */
export function holdEnd(G) { return G && typeof G === 'object' ? ymd(G.hold && G.hold.until) : LAST; }
/** is trading on hold on this day? */
export function onHold(G, day) { const t = day || etDay(); return t >= FROM && t < holdEnd(G); }
/** true = do not show this forecast. made = the day its numbers were made */
export function oldForecast(made, G, day) {
  const t = day || etDay(), u = holdEnd(G); if (t < FROM) return false;
  return t < u || ymd(made) < (u > LAST ? u : LAST);
}
/** "Tue Jan 5" */
export function dayWord(s) { const p = ymd(s).split('-').map(Number); return p.length === 3 ? `${WD[new Date(Date.UTC(p[0], p[1] - 1, p[2])).getUTCDay()]} ${MON[p[1] - 1]} ${p[2]}` : ''; }
/** business/atlas_only.json -> { avg, typical, net, bad, half, from, made } ($ a month; half = the typical 6 months), null without it */
export function atlasOnly(A) {
  const R = (A && A.rows) || {}, h = R.H2 || {}, b = R.REF || {}, avg = num(h.usd_month), mid = num(h.p50_6m); if (avg == null) return null;
  return { avg, typical: mid == null ? null : Math.round(mid / 6), net: num(h.net_month), bad: num(b.usd_month), half: mid, from: ymd(A.from), made: ymd(A.made) };
}
const usd = (v) => (v < 0 ? '-$' : '$') + Math.abs(Math.round(v)).toLocaleString('en-US');
/** the one honest sentence about a month: average, typical run, bad market. '' without the file */
export function atlasLine(A) {
  const x = atlasOnly(A); if (!x) return '';
  return `If ATLAS alone trades your accounts again from ${dayWord(x.from)}: about ${usd(x.avg)} a month on average before tax${x.net != null ? ` (${usd(x.net)} after)` : ''} in a market like late 2026`
    + `${x.typical != null ? `; a typical run is nearer ${usd(x.typical)}` : ''}${x.bad != null ? `. In one like 2021-25: about ${usd(x.bad)}` : ''}. An estimate, not a promise.`;
}
let P = null;
/** business/goals.json, fetched once per page (null when it does not load) */
export function goals(f) {
  if (!P) P = Promise.resolve().then(() => (f || fetch)(new URL('../business/goals.json', import.meta.url).href, { cache: 'no-cache' })).then((r) => (r && r.ok ? r.json() : null)).catch(() => null);
  return P;
}
