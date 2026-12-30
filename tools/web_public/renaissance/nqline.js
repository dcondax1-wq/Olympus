/* NQ's NEWEST SESSION, in words and bars (t-trading 2026-12-25; the picture moved to trading-hero.js the same day): the PC's own signed bars when
 * it is posting (ren-live m.nq.bars), else the last published session (nq/dataroom.json, tools/dataroom_build.py: futures bars). Which one is
 * newer decides; a bar dated ahead of the clock is never used.
 *   marketOf(nowS)          -> { open, words }  CME hours with holidays ('Closed for Christmas. Reopens Sun 6:00 PM.')
 *   barsOf(m, file, nowS)   -> { bars: [[t, close, high, low, open]], t, last, live }  the newest session (from its 6 PM ET open), at least 6.5 h
 *   priceOf(m, file, nowS)  -> { px, t, live }  the newest price known, with its time
 *   wordsOf(m, file, nowS)  -> { main, sub, stamp, mv, dir }  the words by the price
 *   offUntil(days, nowS)    -> 'Mon, Dec 28' : the first day after today that is not in pc_off.json ('' when today is not in it)
 *   pauseOf(m, state, nowS) -> { until, label, ka, lit } or null: the PC's own pause when it is talking, else trading_state.json
 * Pure: runs in node (tests/test_ren_trading.py). Also read by Home (home2.js) and the NQ desk (nq/nqrest.js). */
import { etParts } from './home8.js?v=9';

const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const WD3 = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const addDays = (ymd, n) => { const [y, m, d] = String(ymd).split('-').map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };
const wdOf = (ymd) => new Date(ymd + 'T12:00:00Z').getUTCDay();
/** 'Mon, Dec 28' */
export const dayWord = (ymd) => (/^\d{4}-\d{2}-\d{2}$/.test(String(ymd)) ? `${WD3[wdOf(ymd)]}, ${MO[+ymd.slice(5, 7) - 1]} ${+ymd.slice(8)}` : '');
export const clock = (min) => `${Math.floor(min / 60) % 12 || 12}:${String(min % 60).padStart(2, '0')} ${Math.floor(min / 60) % 24 >= 12 ? 'PM' : 'AM'}`;

/* CME days that stop early (minutes after midnight ET) or stay shut: the same table as trading/tradingcore.js (engine/cme_calendar.py) */
export const HALTS = { '2026-12-24': 795, '2027-01-18': 780, '2027-02-15': 780, '2027-03-26': 555, '2027-05-31': 780, '2027-06-18': 780, '2027-07-05': 780, '2027-09-06': 780, '2027-11-25': 780, '2027-11-26': 795 };
export const SHUT = ['2026-12-25', '2027-01-01', '2027-12-24'];
const NAMES = { '12-24': 'Christmas', '12-25': 'Christmas', '01-01': "New Year's Day" };
const OPEN = 1080, CLOSE = 1020;
const trades = (ymd) => { const w = wdOf(ymd); return w >= 1 && w <= 5 && !SHUT.includes(ymd); };
export function marketOf(nowS) {
  const e = etParts(num(nowS) || Date.now() / 1000), next = addDays(e.ymd, 1);
  if ((trades(e.ymd) && e.min < (HALTS[e.ymd] || CLOSE)) || (e.min >= OPEN && trades(next))) return { open: true, words: 'Market open' };
  let i = e.min < OPEN ? 0 : 1; while (i < 12 && !trades(addDays(e.ymd, i + 1))) i += 1;
  const eve = addDays(e.ymd, i), when = i === 0 ? 'at 6:00 PM' : `${WD3[wdOf(eve)]} 6:00 PM`;
  let hol = ''; for (let k = 0; k <= i + 1 && !hol; k += 1) { const d = addDays(e.ymd, k); if (SHUT.includes(d)) hol = NAMES[d.slice(5)] || 'the holiday'; }
  if (!hol && HALTS[e.ymd]) hol = 'the holiday';
  const why = hol ? `Closed for ${hol}` : i > 0 || wdOf(e.ymd) % 6 === 0 ? 'Closed for the weekend' : 'Closed for the daily break';
  return { open: false, words: `${why}. Reopens ${when}.` };
}

/** 18:00 ET sessions: the trading date a bar belongs to */
const SESS = new Map();                // one answer per bar: barsOf runs four times per draw
const sessOf = (t) => { let s = SESS.get(t); if (!s) { const e = etParts(t); s = e.min >= OPEN ? addDays(e.ymd, 1) : e.ymd; SESS.set(t, s); } return s; };
const openOf = (bars) => num(bars[0][4]) ?? bars[0][1];
export const FRESH_S = 80 * 60;       // the PC sends its bars about hourly (nqbars.js FRESH_S)
export function barsOf(m, file, nowS) {
  const now = num(nowS) || Date.now() / 1000, ok = (b) => num(b[0]) && num(b[1]) != null && b[0] <= now + 600;
  const pc = arr(obj(obj(m).nq).bars).filter(Array.isArray).map((b) => [b[0], b[4], b[2], b[3], b[1]]).filter(ok);
  const q = obj(obj(file).nq5), pub = arr(q.t).map((t, i) => [t, arr(q.c)[i], arr(q.h)[i], arr(q.l)[i], arr(q.o)[i]]).filter(ok);
  const a = pc.length > 1 && (!pub.length || pc[pc.length - 1][0] >= pub[pub.length - 1][0]) ? pc : pub, live = a === pc && pc.length > 1;
  if (a.length < 2) return { bars: [], t: null, last: null, live: false };
  const s = sessOf(a[a.length - 1][0]); let i = a.length - 1; while (i > 0 && sessOf(a[i - 1][0]) === s) i -= 1;
  const bars = a.slice(Math.min(i, Math.max(0, a.length - 78))), z = bars[bars.length - 1];
  return { bars, t: z[0] + 300, last: z[1], live: live && now - z[0] < FRESH_S };
}
export function priceOf(m, file, nowS) {
  const now = num(nowS) || Date.now() / 1000, b = barsOf(m, file, now), nq = obj(obj(m).nq), p = num(nq.price), pc = obj(obj(m).pc);
  const pt = p == null ? null : num(nq.lastT) && !num(pc.t) ? nq.lastT + 300 : num(pc.t);
  if (p != null && (b.last == null || (pt != null && pt >= b.t))) return { px: p, t: pt, live: pt != null && now - pt < 1800 };
  return b.last == null ? { px: p, t: pt, live: false } : { px: b.last, t: b.t, live: b.live };
}
export function offUntil(days, nowS) {
  const L = arr(days).map(String); let d = etParts(num(nowS) || Date.now() / 1000).ymd;
  if (!L.includes(d)) return '';
  while (L.includes(d)) d = addDays(d, 1);
  return dayWord(d);
}
export function pauseOf(m, state, nowS) {
  const today = etParts(num(nowS) || Date.now() / 1000).ymd, pc = obj(obj(m).pc), a = obj(obj(obj(m).ops).armed), s = obj(state), p = obj(s.pause);
  const lit = obj(s.lit).paused === true && today >= String(obj(s.lit).from);
  if (a.paused) return { label: String(a.paused).replace(/^(\w{3}) /, '$1, '), ka: a.ka === true, lit };
  if (pc.state === 'flat' || pc.state === 'trade') return null;            // the PC is talking and names no pause: it knows better
  return p.until && today >= p.from && today < p.until ? { label: dayWord(p.until), ka: p.keepalive === true, lit } : null;
}

const fmt = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
/** the words under the price: closed -> why and until when + the last bar's time; open -> the move and how old it is */
export function wordsOf(m, file, nowS) {
  const now = num(nowS) || Date.now() / 1000, mk = marketOf(now), S = barsOf(m, file, now), P = priceOf(m, file, now);
  if (P.px == null) return { main: mk.words, sub: 'No price yet', dir: '' };
  const e = P.t ? etParts(P.t) : null, one = S.t && P.t && sessOf(S.t - 300) === sessOf(P.t), base = one ? openOf(S.bars) : null, ch   /* a price of tonight never against the open of an older night */ = base == null || S.last == null ? null : P.px - base;
  const stamp = e ? `${e.ymd === etParts(now).ymd ? '' : dayWord(e.ymd) + ', '}${clock(e.min)}` : '';
  const mv = ch == null ? '' : `${ch < 0 ? '−' : '+'}${fmt(Math.abs(ch))} points`;
  return { main: mk.open && !P.live ? 'Market open. The PC is not sending prices.' : mk.words, sub: [mv ? mv + ' that session.' : '', stamp ? (mv ? stamp : `Last price ${stamp}`) : ''].filter(Boolean).join(' '), stamp, mv, dir: ch == null ? '' : ch < 0 ? 'dn' : 'up' };
}
