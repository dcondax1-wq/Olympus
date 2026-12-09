// NQ PRICE TRUTH (day-ascend-chart 2026-12-09, docs/NQ_PRICE_TRUTH.md): PURE (no DOM, no network, no storage), node-tested by
// tests/test_nq_rtchart.py. One answer to "which NQ price is this, from which contract, from when?" for every NQ figure on a page.
//
// The owner's 12-08 screenshot: headline 26,431.25 vs chart ~26,734. Both were MNQ 12-26 (Dec); the headline was the PC's 23:14 ET
// status post, the chart's last bar was 15:45 ET (the public chart post stops at 16:10 ET). A 7.5-hour gap, not a contract gap.
// The roll (Thu Dec 10: Dec -> Mar, Mar ~+1% = ~300 pts) can make the SAME-looking gap between two contracts: this module never
// compares two figures of different contracts, and every figure carries its contract and its own time.
//
//   parseSym('MNQ 03-27')            -> { root: 'MNQ', mm: 3, yy: 27, code: 'MNQH7', month: 'Mar', label: 'MNQ 03-27 · Mar' } | null
//   frontSym(root, tSec)             -> the front quarterly contract at tSec by the bot's roll rule (8 days before the 3rd-Friday
//                                       expiry, engine/ninjatrader.nt_instrument / engine/tickrec.front_names): 'MNQ 12-26'
//   sameMonth(a, b)                  -> true / false / null (unknown): MNQ and NQ of one month ARE the same month (same index points)
//   badge(ageS)                      -> { level: 'live' | 'recent' | 'stale' | 'none', text }   (live <= 10 s, recent <= 20 min)
//   compare(chart, now, nowS)        -> the honest line for a chart figure vs the newest price figure:
//                                       { same, gap, text, label, mixed } ; never a difference across two contracts
// A figure = { px, t (unix s of THAT price), sym ('MNQ 12-26' | ''), src ('chart' | 'pc' | 'tick'), inferred (sym guessed by the roll rule) }
const MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const CODE = { 3: 'H', 6: 'M', 9: 'U', 12: 'Z' };
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : typeof v === 'string' && v.trim() !== '' && Number.isFinite(+v) ? +v : null);
export const LIVE_S = 10, RECENT_S = 20 * 60;

export function parseSym(sym) {
  const s = String(sym == null ? '' : sym).trim().toUpperCase();
  let m = /^([A-Z]{1,4})\s+(\d{2})-(\d{2})\b/.exec(s);                 // NinjaTrader: 'MNQ 12-26'
  if (m) { const mm = +m[2], yy = +m[3]; if (mm < 1 || mm > 12) return null; return mk(m[1], mm, yy); }
  m = /^([A-Z]{1,4}?)([HMUZ])(\d{1,2})$/.exec(s);                       // CME: 'NQH7' / 'MNQZ26'
  if (m) { const mm = { H: 3, M: 6, U: 9, Z: 12 }[m[2]]; const yy = m[3].length === 2 ? +m[3] : 20 + +m[3]; return mk(m[1], mm, yy); }   // one-digit year = the 2020s
  return null;
}
function mk(root, mm, yy) {
  const code = `${root}${CODE[mm] || '?'}${yy % 10}`;
  return { root, mm, yy, code, month: MON[mm], label: `${root} ${String(mm).padStart(2, '0')}-${String(yy).padStart(2, '0')} · ${MON[mm]}` };
}
/** New York calendar date of unix seconds -> {y, m, d} (Intl; a fixed -5 h fallback on a phone without time zones) */
function nyDate(tSec) {
  try {
    const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(tSec * 1000)).split('-').map(Number);
    if (p.length === 3 && p.every(Number.isFinite)) return { y: p[0], m: p[1], d: p[2] };
  } catch (e) { /* below */ }
  const d = new Date((tSec - 5 * 3600) * 1000); return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate() };
}
/** the front quarterly contract (NinjaTrader name) at tSec: next contract from 8 days before the 3rd Friday (Dec 2026 -> Mar 2027 on Thu Dec 10) */
export function frontSym(root, tSec) {
  const t = num(tSec); if (t == null) return '';
  const D = nyDate(t), today = Date.UTC(D.y, D.m - 1, D.d);
  let y = D.y, m = D.m;
  for (let i = 0; i < 5; i += 1) {
    if (m % 3 === 0) {
      const first = new Date(Date.UTC(y, m - 1, 1)).getUTCDay();                   // 0 = Sunday
      const fri3 = Date.UTC(y, m - 1, 1 + ((5 - first + 7) % 7) + 14);
      if (today < fri3 - 8 * 86400000) break;
    }
    if (m === 12) { m = 1; y += 1; } else m += 1;
  }
  return `${String(root || 'NQ').toUpperCase()} ${String(m).padStart(2, '0')}-${String(y % 100).padStart(2, '0')}`;
}
export function sameMonth(a, b) {
  const A = parseSym(a), B = parseSym(b);
  if (!A || !B) return null;
  return A.mm === B.mm && A.yy === B.yy;
}
export function ageWords(s) {
  const a = Math.max(0, Math.floor(num(s) || 0));
  if (a < 60) return `${a} s`;
  if (a < 3600) return `${Math.floor(a / 60)} min`;
  if (a < 86400) { const h = Math.floor(a / 3600), m = Math.floor((a % 3600) / 60); return `${h} h${m ? ' ' + m + ' min' : ''}`; }
  const d = Math.floor(a / 86400), h = Math.floor((a % 86400) / 3600); return `${d} d${h ? ' ' + h + ' h' : ''}`;
}
export function badge(ageS) {
  const a = num(ageS);
  if (a == null) return { level: 'none', text: 'no time' };
  const s = Math.max(0, a);
  if (s <= LIVE_S) return { level: 'live', text: 'LIVE' };
  if (s <= RECENT_S) return { level: 'recent', text: `${ageWords(s)} old` };
  return { level: 'stale', text: `STALE · ${ageWords(s)} old` };
}
export function hm(tSec) {
  const t = num(tSec); if (t == null) return '';
  try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(t * 1000)) + ' ET'; } catch (e) { return ''; }
}
export const pxText = (v) => { const n = num(v); return n == null ? '-' : n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
/** a figure's contract: its own sym, else the front by the roll rule at its time (marked inferred) */
export function withSym(f, root) {
  if (!f || num(f.px) == null || num(f.t) == null) return null;
  const own = parseSym(f.sym);
  return own ? { ...f, sym: String(f.sym).trim(), inferred: false } : { ...f, sym: frontSym(root || 'MNQ', num(f.t)), inferred: true };
}
/** the chart's last price vs the newest price: same contract -> the move since the chart stopped; different -> say so, no number */
export function compare(chart, now, nowS) {
  const C = withSym(chart), N = withSym(now, chart && parseSym(chart.sym) ? parseSym(chart.sym).root : 'MNQ');
  if (!C || !N) return null;
  const n = num(nowS), cl = parseSym(C.sym), nl = parseSym(N.sym);
  const same = sameMonth(C.sym, N.sym);
  const cTxt = `chart ${pxText(C.px)} at ${hm(C.t)}`, nTxt = `${N.src === 'tick' ? 'last trade' : 'PC price'} ${pxText(N.px)} at ${hm(N.t)}`;
  if (same === false) {
    return { same: false, gap: null, mixed: true,
      text: `Different contracts: chart ${cl.label} (${pxText(C.px)}, ${hm(C.t)}) · PC ${nl.label}${N.inferred ? ' (by the roll date)' : ''} (${pxText(N.px)}, ${hm(N.t)}). Not compared.`,
      label: `The chart is on ${cl.label} and the PC's price is on ${nl.label}. Two contracts are about a roll apart, so their prices are never compared.` };
  }
  const gap = Math.round((num(N.px) - num(C.px)) * 100) / 100, lag = Math.max(0, num(N.t) - num(C.t));
  const word = `${gap >= 0 ? '+' : '-'}${pxText(Math.abs(gap))}`;
  return { same: true, gap, mixed: false, lagS: lag, sym: cl ? cl.label : C.sym,
    text: `${cl ? cl.label : C.sym}: ${cTxt} · ${nTxt} (${word} since)${n != null ? ' · ' + badge(n - num(N.t)).text : ''}`,
    label: `One contract, ${cl ? cl.label : C.sym}. The chart's last bar closed at ${pxText(C.px)} at ${hm(C.t)}. The ${N.src === 'tick' ? 'last trade' : "PC's price"} is ${pxText(N.px)} at ${hm(N.t)}, ${word} points later by ${ageWords(lag)}.` };
}
