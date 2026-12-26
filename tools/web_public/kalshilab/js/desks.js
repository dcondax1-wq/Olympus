/* KALSHI LAB, the floor's numbers: pure functions, no page and no network (tests/test_w26_k_floor.py runs this file in node).
 * strategies.json = who has a desk; ranking.json (research/kalshi26, may be absent) = the honest dollars a week; paper.json = the real record. */
import { num, first, arr, level, T } from './model.js?v=1';
import * as S from './size.js?v=1';

export const GOAL = { bets: 100, events: 30 };                       // docs/kalshilab/RISK_POLICY.md, "Level 3 to 4"
export const VERDICTS = { paper: 'Testing on paper', watch: 'Watching only', guard: 'Keeps us out of bad bets', dead: 'Closed' };
const ORDER = { paper: 0, watch: 1, guard: 2, dead: 3 };
const text = v => typeof v === 'string' && v.trim() ? v.trim() : null;
/* a check note counts when it holds a number; 'preliminary' alone does not replace a verdict */
const said = v => { const t = text(v); return t && /\d/.test(t) ? t.replace(/ by the captain\b/i, '') : null; };

const money = p => { const n = num(p && p.mid); return n === null ? null : { mid: n, low: num(p.low), contracts: num(p.contracts) }; };
const banks = o => { const a = money(o && o['100']), b = money(o && o['1000']); return a || b ? { 100: a, 1000: b } : null; };

/* a rule that changed: paper.json counts its older bets under "<id> (before <version>)". Those bets were all opened before the new rule's first one, so the
 * oldest ones take that name here too and are counted apart everywhere */
const OLD = /^(.+) \(before (.+)\)$/;
export const oldName = id => { const m = OLD.exec(String(id)); return m ? m[1] : null; };
export function split(rows, by, open = false) {
  const names = Object.keys(by || {}).filter(k => OLD.test(k)); if (!names.length) return rows;
  const was = new Map(); for (const k of names) {
    const [, id, now] = OLD.exec(k), mine = rows.filter(t => t.strategy === id), keep = num(by[id] && by[id][open ? 'open' : 'n']) || 0;
    const v = t => t.raw && text(t.raw.version), l = mine.some(v) ? mine.filter(t => v(t) !== now) : [...mine].sort((a, b) => (a.opened || 0) - (b.opened || 0)).slice(0, Math.max(0, mine.length - keep));
    for (const t of l) was.set(t, k);
  }
  return rows.map(t => was.has(t) ? { ...t, strategy: was.get(t) } : t);
}

/* one desk a strategy, best first. A field nobody wrote stays null, it never becomes 0 */
export function desks(strats, ranking, trades, positions, byStrategy) {
  trades = split(trades, byStrategy); positions = split(positions, byStrategy, true); const olds = Object.keys(byStrategy || {}).filter(oldName);
  const R = arr(ranking && ranking.strategies).filter(r => r && first(r, 'id', 'name')), out = new Map();
  const rows = new Map(R.map(r => [String(first(r, 'id', 'name')), r]));
  for (const x of arr(strats)) { if (!x || !x.id) continue; out.set(String(x.id), { s: rebuilt(x, rows.get(String(x.id))), r: null }); }
  for (const r of R) { const id = String(first(r, 'id', 'name')), d = out.get(id); if (d) d.r = r; else out.set(id, { s: {}, r }); }
  const l = [...out].map(([id, { s, r }]) => {
    const n = s.numbers || {}, q = r || {}, lv = level(s.level), mine = trades.filter(t => t.strategy === id), st = (byStrategy && byStrategy[id]) || {};
    const v = ORDER[q.verdict] !== undefined ? q.verdict : r === null && lv === 0 ? 'dead' : s.running ? 'paper' : 'watch';
    const c = num(q.cents), per = num(n.netPer$1);
    const test = c !== null ? { unit: 'c', v: c, lo: num(q.lo), hi: num(q.hi) } : per !== null ? { unit: '%', v: per * 100, lo: num(n.ciLow) === null ? null : n.ciLow * 100, hi: num(n.ciHigh) === null ? null : n.ciHigh * 100 } : null;
    const seen = test === null && num(n.hits) !== null ? { n: num(n.hits), c: num(n.medianCents) } : null;
    return { id, seen, half: test && test.unit === '%' && num(n.olderHalf) < 0, name: String(first(q, 'name') || s.name || id), raw: s, verdict: v, ranked: r !== null, rank: num(q.rank) ?? num(s.rank), running: s.running === true, level: lv, test,
      n: num(q.n) ?? num(n.bets), days: num(q.days) ?? num(n.days), win: num(q.winRate) ?? num(n.winRate), price: num(q.price) ?? num(n.avgPrice), week: num(q.week) ?? (id === CLOCK ? S.CLOCK.perWeek : null), room: num(q.room), streak: num(q.streak),
      perWeek: banks(q.perWeek), ifReal: banks(q.ifReal), why: text(q.why) || text(s.hypothesis), kill: text(q.kill) || text(s.fails), says: text(s.check) || text(s.verdict) || said(q.check) || text(q.note),
      older: olds.filter(k => oldName(k) === id).map(k => ({ n: num(byStrategy[k].n) || 0, net: num(byStrategy[k].net) || 0, open: num(byStrategy[k].open) || 0 })).reduce((a, b) => a ? { n: a.n + b.n, net: a.net + b.net, open: a.open + b.open } : b, null),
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
    { t: 'Better than luck, even at the low end', now: null, goal: null, ok: !!(full && d.rangeLo !== null && d.rangeLo > 0 && (d.id !== CLOCK || (record(d) && record(d).state === 'go'))) },
    { t: 'Our chances beat the market\u2019s own price', now: null, goal: null, ok: !!(full && b !== null && m !== null && b < m) }];
}
export const proven = (d, f) => gates(d, f).every(g => g.ok);

/* what a year of its bets could do in three worlds: the past test was right, half of it is real, it was luck (then the fees are lost). One contract for
 * every $100, stop 20% under the best point (js/size.js, from the bet size study). Simulated on the phone, same seed, same picture */
const memo = new Map();
export function size(d, balance) {
  if (!d || d.price === null || d.price <= 0 || d.price >= 1 || d.win === null || d.n === null) return null;
  const cost = S.unitCost(d.price), win = d.id === CLOCK ? d.win : d.test && d.test.unit === 'c' ? cost + d.test.v / 100 : d.win; if (win <= cost || win >= 1) return null;
  const key = [d.id, d.price, win, d.n, balance].join(); if (memo.has(key)) return memo.get(key);
  const phi = d.id === CLOCK ? S.CLOCK.phi : 0, won = Math.round(d.win * d.n), bet = S.contracts({ balance, price: d.price, won, bets: d.n, paid: d.price });
  const run = (id, t, w) => { const r = S.road({ win: w, balance, perHundred: 1, price: d.price, phi }), k = S.race({ win: w, balance, count: Math.max(1, Math.floor(balance / 100)), price: d.price, phi }), e = r.weeks.length - 1;
    return { id, t, win: w, fan: r.weeks.map((x, i) => ({ x, p5: r.bad[i] / balance, p50: r.mid[i] / balance, p95: r.good[i] / balance })), end: { p5: r.bad[e] / balance, p50: r.mid[e] / balance, p95: r.good[e] / balance }, stopped: r.stopped, doubled: k ? k.doubled : null, halved: k ? k.halved : null, need: S.needed(w, d.price, { phi, perWeek: d.week || S.CLOCK.perWeek }) }; };
  const o = { bet, worlds: d.id === CLOCK && bet.count > 0 ? [run('test', 'The past test was right', win), run('half', 'Half of it is real', d.price + (win - d.price) / 2), run('luck', 'It was luck', d.price)] : null,
    doubt: S.belief(won, d.n, { price: d.price, phi, prior: .1 }).real, even: S.belief(won, d.n, { price: d.price, phi }).real };
  if (memo.size > 12) memo.clear(); memo.set(key, o); return o;
}

/* luck or skill, read from the paper record itself (never from the past test) */
export const record = d => d && d.price !== null && d.price < S.RULE.h1 && d.id === CLOCK ? { ...S.evidence(d.won, d.settled, { price: d.price }), at100: S.evidence(0, 100, { price: d.price }).stopAt, watch: S.watch(d.results.map(w => ({ won: w })), { price: d.price }) } : null;

/* a ranking row that was rebuilt replaces the older numbers of strategies.json, wherever they are shown: per $1 from the note, else worked out from cents.
 * A rebuilt range that touches zero is not "held on unseen data": the level falls to 2 at most */
export function rebuilt(s, r) {
  const c = num(r && r.cents), p = num(r && r.price); if (!r || c === null || !p || num(r.lo) === null || num(r.hi) === null) return s;
  const m = /([+\u2212-]?\d+(?:\.\d+)?)% per \$1 \(([+\u2212-]?\d+(?:\.\d+)?)% to ([+\u2212-]?\d+(?:\.\d+)?)%\)/.exec(String(r.check || '')), f = x => +x.replace('\u2212', '-') / 100, cost = p + .07 * p * (1 - p), k = m ? [f(m[1]), f(m[2]), f(m[3])] : [c, r.lo, r.hi].map(x => x / 100 / cost);
  if (num(s.numbers && s.numbers.netPer$1) !== null && Math.abs(s.numbers.netPer$1 - k[0]) < .005) return s;            // strategies.json has the rebuilt result itself: its words stand
  const w = num(r.winRate); return { ...s, check: said(r.check), verdict: said(r.check) || s.verdict, evidence: [said(r.check), text(s.evidence) && 'Published before that: ' + s.evidence].filter(Boolean).join(' '),
    level: k[1] > 0 ? s.level : Math.min(level(s.level) ?? 0, 2),
    numbers: { bets: num(r.n), days: num(r.days), ...(w === null ? {} : { winRate: w }), avgPrice: p, netPer$1: k[0], ciLow: k[1], ciHigh: k[2] } };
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

/* the coming releases (data/econ_calendar.json, research/kalshi26/k-econ), soonest first; one that is out drops off. chance = the price of the middle line,
 * near = the public nowcast's chance of the same line */
export function releases(cal, now) {
  return arr(cal && cal.releases).map(r => {
    const m = /^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)$/.exec(String(r && r.release_ny)), says = /^(\d+(?:\.\d+)?)% (?:that it is )?(.+)$/.exec(String(r && r.says)); if (!m || !text(r.name)) return null;
    const c = r.nowcast || {}, w = c.who_was_closer || {}, a = num(w.price), b = num(w.nowcast), near = num(c.odds_same_strike);
    return { at: zoned(+m[1], +m[2], +m[3], +m[4], +m[5], 'America/New_York'), name: text(r.name), about: text(r.about), series: series(r.series), chance: says ? +says[1] : null, line: says ? plainMove(says[2]) : null,
      now: num(c.value) === null ? null : { value: num(c.value) + (typeof r.unit === 'string' ? r.unit : ''), source: text(c.source), date: text(c.published), chance: near === null ? null : near * 100, n: num(w.releases), closer: a === null || b === null ? null : a < b ? 'price' : 'nowcast' } };
  }).filter(r => r && r.at > now).sort((a, b) => a.at - b.at);
}
const plainMove = t => { const m = /^(Hike|Cut) (>?)(\d+)bps$/.exec(t); return m ? `rates go ${m[1] === 'Hike' ? 'up' : 'down'} ${m[2] ? 'more than ' : ''}${m[3] / 100} points` : /^Fed maintains rate$/.test(t) ? 'rates stay the same' : t; };

/* the market's public page on kalshi.com (its live price is only there: Kalshi answers no other website) */
export function series(ticker) { const s = String(ticker || '').split('-')[0].toLowerCase(); return /^[a-z0-9]{3,40}$/.test(s) ? s : null; }
export const when = T;
