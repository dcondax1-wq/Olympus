/* KALSHI LAB, the floor's numbers: pure functions, no page and no network (tests/test_w26_k_floor.py runs this file in node).
 * strategies.json = who has a desk; ranking.json (research/kalshi26, may be absent) = the honest dollars a week; paper.json = the real record. */
import { num, first, arr, level, whatif, T } from './model.js?v=1';

export const GOAL = { bets: 100, events: 30 };                       // docs/kalshilab/RISK_POLICY.md, "Level 3 to 4"
export const VERDICTS = { paper: 'Testing on paper', watch: 'Watching only', guard: 'Keeps us out of bad bets', dead: 'Closed' };
const ORDER = { paper: 0, watch: 1, guard: 2, dead: 3 };
const text = v => typeof v === 'string' && v.trim() ? v.trim() : null;

const money = p => { const n = num(p && p.mid); return n === null ? null : { mid: n, low: num(p.low), contracts: num(p.contracts) }; };
const banks = o => { const a = money(o && o['100']), b = money(o && o['1000']); return a || b ? { 100: a, 1000: b } : null; };

/* one desk a strategy, best first. A field nobody wrote stays null, it never becomes 0 */
export function desks(strats, ranking, trades, positions, byStrategy) {
  const R = arr(ranking && ranking.strategies).filter(r => r && first(r, 'id', 'name')), out = new Map();
  for (const x of arr(strats)) { if (!x || !x.id) continue; out.set(String(x.id), { s: x, r: null }); }
  for (const r of R) { const id = String(first(r, 'id', 'name')), d = out.get(id); if (d) d.r = r; else out.set(id, { s: {}, r }); }
  const l = [...out].map(([id, { s, r }]) => {
    const n = s.numbers || {}, q = r || {}, lv = level(s.level), mine = trades.filter(t => t.strategy === id), st = (byStrategy && byStrategy[id]) || {};
    const v = ORDER[q.verdict] !== undefined ? q.verdict : r === null && lv === 0 ? 'dead' : s.running ? 'paper' : 'watch';
    const c = num(q.cents), per = num(n.netPer$1);
    const test = c !== null ? { unit: 'c', v: c, lo: num(q.lo), hi: num(q.hi) } : per !== null ? { unit: '%', v: per * 100, lo: num(n.ciLow) === null ? null : n.ciLow * 100, hi: num(n.ciHigh) === null ? null : n.ciHigh * 100 } : null;
    const seen = test === null && num(n.hits) !== null ? { n: num(n.hits), c: num(n.medianCents) } : null;
    return { id, seen, half: test && test.unit === '%' && num(n.olderHalf) < 0, name: String(first(q, 'name') || s.name || id), raw: s, verdict: v, ranked: r !== null, rank: num(q.rank) ?? num(s.rank), running: s.running === true, level: lv, test,
      n: num(q.n) ?? num(n.bets), days: num(q.days) ?? num(n.days), win: num(q.winRate) ?? num(n.winRate), price: num(q.price) ?? num(n.avgPrice), week: num(q.week) ?? (id === CLOCK ? 15 : null), room: num(q.room), streak: num(q.streak),
      perWeek: banks(q.perWeek), ifReal: banks(q.ifReal), why: text(q.why) || text(s.hypothesis), kill: text(q.kill) || text(s.fails), says: text(q.note) || text(s.verdict),
      settled: mine.length, events: new Set(mine.map(t => t.event)).size, won: mine.filter(t => t.won).length, net: mine.reduce((a, t) => a + t.pnl, 0), results: [...mine].sort((a, b) => (a.settled || 0) - (b.settled || 0)).map(t => t.pnl > 0),
      rangeLo: num(st.perEventLo), open: positions.filter(t => t.strategy === id) };
  });
  l.sort((a, b) => ORDER[a.verdict] - ORDER[b.verdict] || (b.ranked - a.ranked) || (a.rank ?? 99) - (b.rank ?? 99));
  l.forEach((d, i) => { d.place = i + 1; }); return l;
}

/* the desk furthest along its paper test: most settled bets, then the best rank */
export const lead = l => { const p = l.filter(d => d.verdict === 'paper'); return p.reduce((a, b) => (b.settled > a.settled ? b : a), p[0]) || null; };

/* the gates to "it works", in order. now/goal null = a yes or no gate */
export function gates(d, forecast) {
  const f = forecast || {}, b = num(f.brier), m = num(f.brierMarket), full = d && d.settled >= GOAL.bets && d.events >= GOAL.events, n = d ? d.settled : 0, e = d ? d.events : 0;
  return [
    { t: 'First settled paper bet', now: Math.min(1, n), goal: 1, ok: n >= 1 },
    { t: `${GOAL.events} separate events`, now: Math.min(GOAL.events, e), goal: GOAL.events, ok: e >= GOAL.events },
    { t: `${GOAL.bets} settled paper bets`, now: Math.min(GOAL.bets, n), goal: GOAL.bets, ok: n >= GOAL.bets },
    { t: 'Profit even at the low end of its range', now: null, goal: null, ok: !!(full && d.rangeLo !== null && d.rangeLo > 0) },
    { t: 'Our chances beat the market\u2019s own price', now: null, goal: null, ok: !!(full && b !== null && m !== null && b < m) }];
}
export const proven = (d, f) => gates(d, f).every(g => g.ok);

/* 100 bets of at most 2% in three worlds: the past test was right, half of it is real, it was luck (then the fees are lost). Simulated on the phone, same seed */
export const STAKE = .02;
export function worlds(d, bets = GOAL.bets) {
  if (!d || d.price === null || d.price <= 0 || d.price >= 1) return null;
  const fee = .07 * d.price * (1 - d.price), cost = d.price + fee, p = d.test && d.test.unit === 'c' ? cost + d.test.v / 100 : d.win;
  if (p === null || p <= cost || p >= 1) return null;
  const edge = p - cost, run = (id, t, keep) => { const r = whatif({ p, c: d.price, keep, kelly: .25, cap: STAKE, bets, together: d.id === CLOCK ? 2 : 1 }); return { id, t, fan: r.fan, end: r.end, f: r.f, lost: r.lost }; };
  return [run('test', 'The past test was right', 1), run('half', 'Half of it is real', .5), run('luck', 'It was luck', -fee / edge)];
}

/* the fixed clock of kalshilab/strategies/metals_clock.py (LEGS and SKIP there; the test compares both) */
export const CLOCK = 'metals_clock';
const LEGS = [['Gold down', 'Europe/London', 10, 15, 'am'], ['Gold up', 'America/New_York', 16, 45, 'pm'], ['Silver up', 'America/New_York', 16, 45, 'pm']];
const SKIP = { am: ['2026-12-25', '2026-12-28', '2027-01-01', '2027-03-26', '2027-03-29'], pm: ['2026-12-24', '2026-12-25', '2027-01-01', '2027-03-26'] };
const parts = (t, tz) => Object.fromEntries(new Intl.DateTimeFormat('en-CA', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(t).map(p => [p.type, +p.value]));
export function zoned(y, m, d, h, mi, tz) { const want = Date.UTC(y, m - 1, d, h, mi); let t = want; for (let i = 0; i < 2; i++) { const p = parts(t, tz); t += want - Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute); } return t; }
export const dayKey = t => { const p = parts(t, 'America/New_York'); return `${p.year}-${String(p.month).padStart(2, '0')}-${String(p.day).padStart(2, '0')}`; };
export function windows(now, days = 6) {
  const out = [], p = parts(now, 'America/New_York');
  for (let i = 0; i < days; i++) {
    const D = new Date(Date.UTC(p.year, p.month - 1, p.day + i)), w = D.getUTCDay(), key = D.toISOString().slice(0, 10); if (w === 0 || w === 6) continue;
    for (const [t, tz, h, m, part] of LEGS) if (!SKIP[part].includes(key)) out.push({ t, at: zoned(D.getUTCFullYear(), D.getUTCMonth() + 1, D.getUTCDate(), h, m, tz) });
  }
  return out.filter(x => x.at + 6e4 > now).sort((a, b) => a.at - b.at);
}

/* paper bets of one New York day: opened, still open or settled on it */
export function today(trades, positions, now) {
  const k = dayKey(now), on = t => t !== null && t !== undefined && dayKey(t) === k;
  return { open: positions, done: trades.filter(t => on(t.settled) || on(t.opened)) };
}

/* the market's public page on kalshi.com (its live price is only there: Kalshi answers no other website) */
export function series(ticker) { const s = String(ticker || '').split('-')[0].toLowerCase(); return /^[a-z0-9]{3,40}$/.test(s) ? s : null; }
export const when = T;
