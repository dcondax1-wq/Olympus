/* KALSHI LAB, the numbers behind the page. Pure functions only (no page, no network): tests/test_k_dash.py runs this file in node.
 * Files: docs/projects/PLAN.md section 1. Every reader is forgiving: a missing value is null and shows as "not recorded", never as 0. */
export const num = v => (typeof v === 'number' && isFinite(v)) ? v
  : (typeof v === 'string' && v.trim() !== '' && isFinite(+v)) ? +v : null;
export const first = (o, ...ks) => { for (const k of ks) if (o && o[k] !== undefined && o[k] !== null && o[k] !== '') return o[k]; return null; };
export const arr = v => Array.isArray(v) ? v : [];

/* a time from epoch seconds, epoch ms or an ISO string -> ms, else null */
export function T(x) {
  const n = num(x);
  if (n !== null) return n > 1e11 ? n : n > 1e8 ? n * 1000 : null;
  if (typeof x === 'string' && x) { const t = Date.parse(x); return isNaN(t) ? null : t; }
  return null;
}

/* the copy beside the page and the repo's copy: the newer one wins; without times, the repo's */
export function newer(a, b) {
  if (!a) return b || null; if (!b) return a;
  const ta = T(a.at), tb = T(b.at);
  if (ta !== null && tb !== null) return tb > ta ? b : a;
  if (ta !== null) return a;
  return b;
}

export function ago(ms, now) {
  if (ms === null || ms === undefined) return 'time not recorded';
  const s = Math.max(0, (now - ms) / 1000);
  if (s < 90) return 'just now';
  if (s < 5400) return Math.round(s / 60) + ' min ago';
  if (s < 129600) return Math.round(s / 3600) + ' h ago';
  return Math.round(s / 86400) + ' days ago';
}
export function until(ms, now) {
  if (ms === null || ms === undefined) return null;
  const s = (ms - now) / 1000;
  if (s <= 0) return 'closed';
  if (s < 5400) return Math.max(1, Math.round(s / 60)) + ' min';
  if (s < 172800) return Math.round(s / 3600) + ' h';
  return Math.round(s / 86400) + ' days';
}

/* words */
export const MINUS = '\u2212';
export function pct(v, d = 1, sign = false) {           // v is a percent (1.5 = 1.5%)
  if (num(v) === null) return '–';
  const r = +(+v).toFixed(d), s = Math.abs(r).toFixed(d);
  return (r < 0 ? MINUS : sign && r > 0 ? '+' : '') + s + '%';
}
export function cents(v, d = 0, sign = false) {         // v is dollars (0.42 = 42¢)
  if (num(v) === null) return '–';
  const c = +(v * 100).toFixed(d); return (c < 0 ? MINUS : sign && c > 0 ? '+' : '') + Math.abs(c).toFixed(d) + '¢';
}
export function usd(v, sign = false) {
  if (num(v) === null) return '–';
  const r = +(+v).toFixed(2), a = Math.abs(r);
  return (r < 0 ? MINUS : sign && r > 0 ? '+' : '') + '$' + a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
export const int = v => num(v) === null ? '–' : Math.round(v).toLocaleString('en-US');
const KNOWN = { maxdd: 'Max drawdown', dd: 'Drawdown', pf: 'Profit factor', ev: 'Expected value', roi: 'Return', clv: 'Closing-line value', n: 'Count',
  brier: 'Brier score', logloss: 'Log loss', winrate: 'Win rate', oos: 'Out of sample', ci: 'Confidence interval', kelly: 'Kelly fraction' };
export function words(k) {                              // "maxPerTrade" / "max_per_trade" -> "Max per trade"
  const c = KNOWN[String(k).toLowerCase().replace(/[_\s-]/g, '')]; if (c) return c;
  const s = String(k).replace(/[_-]+/g, ' ').replace(/([a-z\s])Pct$|\spct$/i, '$1').replace(/([a-z])([A-Z])/g, '$1 $2').replace(/\s+/g, ' ').trim().toLowerCase();
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export const LEVELS = [
  ['Speculative', 'An idea with no real evidence yet.'],
  ['Makes sense on paper', 'A sound reason it could work, not yet tested.'],
  ['Worked in the past', 'Past results point to a profit.'],
  ['Held on unseen data', 'Still made money, after costs, on data it was not built on.'],
  ['Holding in paper trading', 'Real-time paper trades keep showing a profit.'],
  ['Proven with real money', 'Enough real trades, after all costs.']];
export const level = v => { const n = num(typeof v === 'string' ? v.replace(/\D/g, '') : v); return n === null ? null : Math.max(0, Math.min(5, Math.round(n))); };

/* one opportunity, cleaned */
export function opp(o, now) {
  const side = String(first(o, 'side', 'direction') || '').toUpperCase();
  const r = { raw: o, id: String(first(o, 'id', 'ticker') || ''), ticker: first(o, 'ticker'), event: first(o, 'event'),
    title: String(first(o, 'title', 'event', 'ticker') || 'Untitled market'), contract: first(o, 'contract', 'subtitle'), side: side || '–',
    level: level(o.level), strategy: first(o, 'strategy'), decision: String(o.decision || 'PASS').toUpperCase().replace('PAPER TRADE', 'PAPER') };
  for (const k of ['price', 'fair', 'lo', 'hi', 'breakeven', 'gross', 'fee', 'slip', 'net', 'roi', 'maxLoss', 'maxGain', 'riskPct', 'liq', 'maxPrice', 'qty']) r[k] = num(o[k]);
  if (r.breakeven === null && r.price !== null) r.breakeven = r.price + (r.fee || 0) + (r.slip || 0);
  if (r.net === null && r.fair !== null && r.breakeven !== null) r.net = r.fair - r.breakeven;
  r.set = side === 'SET'; r.unit = r.set ? 'a set' : 'a contract'; r.pays = (r.set && num(o.payout)) || 1; r.contract = r.set ? setName(r.contract) : r.contract;
  if (r.net !== null && r.breakeven) r.roi = r.net / r.breakeven * 100; else if (r.roi !== null) r.roi *= 100;
  r.closes = T(o.closes); r.settles = T(o.settles) ?? r.closes;
  r.closed = r.closes !== null && r.closes <= now;
  return r;
}
/* a set = several contracts bought together; its prices are per $1 it must pay (engine units), so one set costs price x payout */
const setName = c => String(c || '').replace(/^every-NO:\s*/, '').replace(/^every-YES:\s*/, '').replace(/^[\w-]+:\s+/, '');
/* limits and drawdowns as percents, whatever the engine wrote: keys ending in Pct are percents, the rest are shares of 1 */
const RULES = [['trade', /^max(per)?trade$/, 'Most on one bet'], ['event', /^max(per)?event$/, 'Most on one event'], ['group', /^max(group|correlated)$/, 'Most on bets tied together'], ['category', /^max(per)?category$/, 'Most on one kind of market'],
  ['total', /^maxtotal$/, 'Most in open bets at once'], ['cash', /^mincash$/, 'Always kept in cash'], ['kelly', /^kellyfraction$/, 'Bet size, share of full Kelly'], ['doubt', /^uncertainty(weight)?$/, 'Weight on the careful end of our range'],
  ['ddStart', /^(ddstart|shrinkfromdrawdown)$/, 'Bets shrink after a drop of'], ['ddStop', /^(ddstop|stopdrawdown)$/, 'New bets stop after a drop of'], ['ddResume', /^(ddresume|resumedrawdown)$/, 'And start again once the drop is under'], ['depth', /^(maxdepth|maxshareofbook)$/, 'Most of the size on offer'], ['edge', /^(minnetedge|minedgecents)$/, 'Smallest edge worth a bet']];
export function policy(p) {
  const out = {};
  for (const [k, v] of Object.entries(p || {})) { const n = num(v); if (n === null) continue; const isPct = /pct$/i.test(k), key = k.replace(/pct$/i, '').replace(/[_-]/g, '').toLowerCase(), r = RULES.find(x => x[1].test(key)); if (!r || out[r[0]]) continue;
    out[r[0]] = r[0] === 'edge' ? { label: r[2], cents: /cents$/i.test(k) ? n : n * 100 } : { label: r[2], v: isPct ? n : n * 100 }; }
  return { rules: RULES.map(r => out[r[0]]).filter(Boolean), get: k => out[k] && out[k].v !== undefined ? out[k].v : null, inPct: Object.keys(p || {}).some(k => /pct$/i.test(k)), provisional: !!(p && (p.provisional || p.status === 'provisional')) };
}
/* chances in the simulation file as percents: old files hold 0 to 1 */
export function simScale(f) { if (/0 to 1/.test(String(f && f.units))) return 100; const v = arr(f && f.policies).flatMap(p => [p.ruin, p.double, ...Object.values(p.dd || {})]).map(num).filter(x => x !== null); return v.length && Math.max(...v) <= 1 ? 100 : 1; }
/* a strategy's own numbers in words: [label, text] */
export function facts(o) {
  const x = { ...(o || {}) }, out = [], lo = num(x.ciLow), hi = num(x.ciHigh); const NAME = { bets: 'Bets', days: 'Days', winRate: 'Won', avgPrice: 'Average price', netPer$1: 'Profit per $1', newest14daysPer1: 'Newest 14 days, per $1', olderHalf: 'Older half, per $1', fillRate: 'Orders filled', hits: 'Times seen', eventHours: 'Event-hours checked', medianCents: 'Usual size', maxCents: 'Biggest' };
  for (const [k, v] of Object.entries(x)) { if (k === 'ciLow' || k === 'ciHigh' || v === null || v === '') continue; const n = num(v);
    out.push([NAME[k] || words(k), n === null ? (typeof v === 'object' ? null : String(v)) : /cents$/i.test(k) ? n + '¢' : /price$/i.test(k) ? cents(n) : /winRate|fillRate/.test(k) ? pct(n * 100, 0) : /per\$?1$|half$/i.test(k) ? pct(n * 100, 1, true) : n.toLocaleString('en-US', { maximumFractionDigits: 3 })]);
    if (/^netPer/.test(k) && lo !== null && hi !== null) out.push(['95% range', pct(lo * 100, 0, true) + ' to ' + pct(hi * 100, 0, true)]); }
  return out.filter(r => r[1] !== null);
}
/* does the whole confidence band clear the break-even? */
export function clears(o) {
  if (o.breakeven === null || o.fair === null) return null;
  if (o.lo !== null && o.lo > o.breakeven) return 'all';
  return o.fair > o.breakeven ? 'some' : 'none';
}
export const RANK = { PAPER: 0, TRADE: 0, WATCH: 1, PASS: 2 };
export function sortOpps(list, by) {
  const v = (x, d) => x === null ? d : x;
  const f = { best: (a, b) => (RANK[a.decision] ?? 3) - (RANK[b.decision] ?? 3) || v(b.net, -9) - v(a.net, -9),
    net: (a, b) => v(b.net, -9) - v(a.net, -9), roi: (a, b) => v(b.roi, -9e9) - v(a.roi, -9e9),
    soon: (a, b) => v(a.settles, 9e15) - v(b.settles, 9e15), liq: (a, b) => v(b.liq, -1) - v(a.liq, -1) }[by] || (() => 0);
  return [...list].sort(f);
}
/* contracts for a balance: the risk percent buys whole contracts only, one contract over the budget = none */
export function contracts(o, equity) {
  if (!equity || o.riskPct === null || o.price === null) return null;
  const budget = equity * o.riskPct / 100, unit = (o.price + (o.fee || 0) + (o.slip || 0)) * (o.pays || 1);
  return unit > 0 ? Math.floor(budget / unit + 1e-9) : null;
}

/* equity [[t, eq]] -> drawdown [[t, -percent]] */
export function curve(eq) { return arr(eq).map(p => [T(p[0]), num(p[1])]).filter(p => p[0] !== null && p[1] !== null).sort((a, b) => a[0] - b[0]); }
export function drawdown(c) { let hi = -Infinity; return c.map(([t, v]) => { hi = Math.max(hi, v); return [t, hi > 0 ? (v / hi - 1) * 100 : 0]; }); }

/* one settled paper trade, cleaned */
export function trade(t) {
  const won = first(t, 'won', 'win');
  const price = num(first(t, 'price', 'entry', 'fill')), q = num(first(t, 'qty', 'quantity', 'contracts', 'count', 'q')), f = num(first(t, 'fee', 'fees'));
  const pnl = num(first(t, 'pnl', 'realized', 'profit'));
  let ev = num(first(t, 'ev', 'expected', 'expectedPnl'));
  const fair = num(first(t, 'fair', 'p')), net = num(t.net);
  if (ev === null && net !== null && q !== null) ev = net * q;
  if (ev === null && fair !== null && price !== null && q !== null) ev = q * (fair - price) - (f || 0);
  return { raw: t, id: first(t, 'id', 'ticker'), title: String(first(t, 'title', 'event', 'ticker') || 'Untitled'), contract: t.side === 'SET' ? setName(t.contract) : first(t, 'contract'), side: String(t.side || '').toUpperCase(),
    strategy: first(t, 'strategy'), category: first(t, 'category', 'cat'), group: first(t, 'group', 'event'), event: first(t, 'event', 'event_ticker', 'title'),
    price, q, fee: f, pnl, ev, fair, slip: num(first(t, 'slip', 'slippage')), cost: num(first(t, 'cost', 'stake')) ?? (price !== null && q !== null ? price * q + (f || 0) : null),
    mark: num(first(t, 'mark', 'now', 'bid')), won: won === null ? (pnl === null ? null : pnl > 0) : !!won,
    opened: T(first(t, 'opened', 'at', 'entered', 'openedAt', 't')), settled: T(first(t, 'settled', 'closed', 'settledAt', 'exit', 'closedAt')), settles: T(first(t, 'settles', 'closes')) };
}
/* the clock rule's own record (data/clock.json), or null before its first window */
const LEG = { gold_down_am: 'Gold down, 5:15 AM', gold_up_pm: 'Gold up, 4:45 PM', silver_up_pm: 'Silver up, 4:45 PM' };
export function clock(f) {
  if (!f || !num(f.windows)) return null;
  const n = k => num(f[k]) ?? 0, day = d => { const t = T(String(d) + 'T12:00:00Z'); return t === null ? '' : new Date(t).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }); };
  const rows = arr(f.rows).filter(r => r && typeof r === 'object').map(r => {
    const ask = num(r.ask), state = { buy: 'Open', no_buy: 'Not bought', skipped: 'Skipped', missed: 'Missed' }[r.state] || words(String(r.state || 'unknown'));
    return { title: (LEG[r.leg] || words(String(r.leg || 'window'))) + ', ' + day(r.day), state, pnl: r.state === 'buy' ? num(r.pnl) : null,
      note: r.state === 'buy' ? `Bought ${int(r.qty)} at ${cents(num(r.avg) ?? ask)}` : String(r.why || 'No reason written') + (r.state === 'no_buy' && num(r.won) !== null ? (num(r.won) > .5 ? '. It would have won.' : '. It would have lost.') : '') };
  });
  return { stake: num(f.stake), cap: num(f.cap), settled: n('settled'), rate: num(f.winRate) === null ? null : num(f.winRate) * 100, net: n('net'), noBuy: n('no_buy'), skipped: n('skipped'), missed: n('missed'), rows };
}
export function perf(trades) {
  const s = trades.filter(t => t.pnl !== null).sort((a, b) => (a.settled ?? a.opened ?? 0) - (b.settled ?? b.opened ?? 0));
  if (!s.length) return null;
  const w = s.filter(t => t.pnl > 0), l = s.filter(t => t.pnl < 0), sum = (a, f) => a.reduce((x, t) => x + (f(t) || 0), 0);
  const gw = sum(w, t => t.pnl), gl = -sum(l, t => t.pnl); let run = 0, streak = 0;
  for (const t of s) { run = t.pnl < 0 ? run + 1 : 0; streak = Math.max(streak, run); }
  const c = s.filter(t => t.fair !== null && t.won !== null), withEv = s.filter(t => t.ev !== null);
  let a = 0, b = 0; const exp = [], real = [];
  for (const t of withEv) { a += t.ev; b += t.pnl; const x = t.settled ?? t.opened; if (x !== null) { exp.push([x, a]); real.push([x, b]); } }
  return { n: s.length, events: new Set(s.map(t => t.event)).size, win: w.length / s.length * 100, avgWin: w.length ? gw / w.length : null, avgLoss: l.length ? -gl / l.length : null,
    pf: gl > 0 ? gw / gl : null, net: gw - gl, fees: sum(s, t => t.fee), slip: sum(s, t => t.slip === null || t.q === null ? 0 : t.slip * t.q), streak,
    ev: withEv.length ? a / withEv.length : null, actual: withEv.length ? b / withEv.length : null, exp, real, cost: sum(s, t => t.cost),
    brier: c.length ? sum(c, t => (t.fair - (t.won ? 1 : 0)) ** 2) / c.length : null };
}
/* the average result of the last n bets, after each bet */
export function rolling(trades, n) {
  const l = trades.filter(t => t.pnl !== null && (t.settled ?? t.opened) !== null).sort((a, b) => (a.settled ?? a.opened) - (b.settled ?? b.opened)), o = []; let x = 0;
  l.forEach((t, i) => { x += t.pnl; if (i >= n) x -= l[i - n].pnl; if (i >= n - 1) o.push([t.settled ?? t.opened, x / n]); }); return o;
}
/* money tied up in open bets over time */
export function used(trades) {
  const m = new Map(), add = (t, v) => m.set(t, (m.get(t) || 0) + v);
  for (const t of trades) if (t.cost && t.opened !== null) { add(t.opened, t.cost); if (t.settled !== null) add(t.settled, -t.cost); }
  let x = 0; return [...m].sort((a, b) => a[0] - b[0]).map(([t, v]) => [t, Math.max(0, x += v)]);
}
/* group trades: name -> {n, net} */
export function group(trades, key) {
  const m = new Map();
  for (const t of trades) { if (t.pnl === null) continue; const k = t[key] || 'Not labelled', g = m.get(k) || { name: k, n: 0, net: 0 }; g.n++; g.net += t.pnl; m.set(k, g); }
  return [...m.values()].sort((a, b) => b.net - a.net);
}
/* byStrategy / byCategory from the file, as a list or as a map */
export function groups(x) {
  const l = Array.isArray(x) ? x : Object.entries(x || {}).map(([k, v]) => (v && typeof v === 'object') ? { name: k, ...v } : { name: k, net: v });
  return l.map(g => ({ name: String(first(g, 'name', 'id', 'strategy', 'category') || '–'), n: num(first(g, 'n', 'trades', 'count', 'settled')), net: num(first(g, 'net', 'pnl', 'realized')) }))
    .filter(g => g.net !== null).sort((a, b) => b.net - a.net);
}
/* open positions by a key, as a percent of equity */
export function exposure(pos, key, equity) {
  const m = new Map();
  for (const p of pos) { const k = p[key] || 'Not labelled', g = m.get(k) || { name: k, n: 0, cost: 0 }; g.n++; g.cost += p.cost || 0; m.set(k, g); }
  return [...m.values()].map(g => ({ ...g, pct: equity ? g.cost / equity * 100 : null })).sort((a, b) => b.cost - a.cost);
}
/* calibration bins: won may be a count or a share */
export function bins(c) {
  return arr(c && c.bins).map(b => { const n = num(b.n) || 0, w = num(first(b, 'won', 'actual')); let a = w; if (w !== null && (w > 1 || (n > 1 && w === 1 && num(b.hi) !== null && b.hi < 1))) a = n ? w / n : null;
    return { p: num(b.p), n, a, lo: num(b.lo), hi: num(b.hi) }; }).filter(b => b.p !== null && b.a !== null && b.n > 0);
}
export function hist(vals, k) {
  const v = vals.filter(x => num(x) !== null); if (v.length < 2) return [];
  const m = Math.max(...v.map(Math.abs), 1e-9), n = k || Math.max(6, Math.min(16, 2 * Math.ceil(Math.sqrt(v.length) / 1.6))), raw = 2 * m / n;
  const p = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 2.5, 5, 10].map(x => x * p).find(x => x >= raw - 1e-12), h = Math.ceil(m / st - 1e-9);
  const out = Array.from({ length: 2 * h }, (_, i) => ({ a: (i - h) * st, b: (i - h + 1) * st, n: 0 }));
  for (const x of v) { let i = Math.floor(x / st + h + (x < 0 ? 0 : 1e-9)); i = Math.max(0, Math.min(2 * h - 1, i)); out[i].n++; }
  let i = 0, j = out.length; while (i < h - 1 && !out[i].n) i++; while (j > h + 1 && !out[j - 1].n) j--;
  return out.slice(i, j);
}

/* THE WHAT-IF SIMULATOR. Simulated on the phone; the same seed always gives the same picture.
 * x = {p: what we think, c: price, keep: share of the edge that is real (0..1, below 0 = we are wrong), kelly, cap: most per bet, bets, together: bets that share one result} */
export function rng(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const quant = (s, q) => { const i = (s.length - 1) * q, a = Math.floor(i), b = Math.ceil(i); return s[a] + (s[b] - s[a]) * (i - a); };
export function whatif(x, paths = 1500, seed = 7) {
  const cost = x.c + 0.07 * x.c * (1 - x.c), edge = x.p - cost, truth = Math.max(0, Math.min(1, cost + edge * x.keep));
  const full = cost < 1 ? Math.max(0, (x.p - cost) / (1 - cost)) : 0, g = Math.max(1, x.together | 0);
  const f = Math.min(full * x.kelly, x.cap, 1 / g), win = 1 / cost - 1, steps = Math.max(1, Math.ceil(x.bets / g)), r = rng(seed);
  const every = Math.ceil(steps / 32), show = Math.ceil(steps / every), cols = Array.from({ length: show + 1 }, () => new Float64Array(paths)), ends = new Float64Array(paths), dds = new Float64Array(paths); let twice = 0;
  for (let i = 0; i < paths; i++) {
    let e = 1, hi = 1, dd = 0, two = false, k = 1; cols[0][i] = 1;
    for (let s = 1; s <= steps; s++) {
      const n = s === steps ? x.bets - g * (steps - 1) : g;
      e *= r() < truth ? 1 + f * n * win : 1 - f * n;
      if (e > hi) hi = e; else dd = Math.max(dd, 1 - e / hi); if (e >= 2) two = true;
      while (k <= show && (s === steps || s >= k * every)) cols[k++][i] = e;
    }
    ends[i] = e; dds[i] = dd; if (two) twice++;
  }
  const fan = cols.map((c, k) => { const s = Float64Array.from(c).sort(); return { x: Math.min(x.bets, k * every * g), p5: quant(s, .05), p25: quant(s, .25), p50: quant(s, .5), p75: quant(s, .75), p95: quant(s, .95) }; });
  const over = d => dds.reduce((n, v) => n + (v >= d - 1e-12 ? 1 : 0), 0) / paths * 100;
  return { cost, edge, truth, full, f, fan, end: fan[fan.length - 1], dd: { 10: over(.1), 25: over(.25), 50: over(.5), 75: over(.75), 90: over(.9) }, lost: ends.reduce((n, v) => n + (v < 1 ? 1 : 0), 0) / paths * 100, double: twice / paths * 100, paths };
}

/* a small markdown reader for the research summary: blocks of plain text, never markup */
export function md(src) {
  const out = []; let para = null; const clean = s => s.replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\*\*|__|`/g, '').replace(/(^|\s)[*_](\S[^*_]*)[*_](?=\s|[.,;:]|$)/g, '$1$2').trim();
  for (const l of String(src || '').split(/\r?\n/)) {
    let m;
    if (!l.trim()) { para = null; continue; }
    if ((m = /^(#{1,6})\s+(.*)/.exec(l))) { out.push({ k: 'h', n: m[1].length, t: clean(m[2]) }); para = null; }
    else if (/^\s*\|/.test(l)) { if (/^\s*\|[\s:|-]+\|?\s*$/.test(l)) continue; const c = l.trim().replace(/^\||\|$/g, '').split('|').map(clean); const last = out[out.length - 1]; if (last && last.k === 'table' && para === 'table') last.rows.push(c); else { out.push({ k: 'table', rows: [c] }); para = 'table'; } }
    else if ((m = /^\s*(?:[-*+]|\d+[.)])\s+(.*)/.exec(l))) { const q = /^\s*\d+[.)]\s+([^?]*\?)(.*)$/.exec(l); if (q) { out.push({ k: 'h', n: 3, t: clean(q[1].replace(/\*\*/g, '')) }); const a = clean(q[2].replace(/^\s*\*\*/, '')); if (a) out.push({ k: 'p', t: a }); para = a ? 'p' : null; } else { out.push({ k: 'li', t: clean(m[1]) }); para = 'li'; } }
    else if (/^\s*(-{3,}|={3,}|\*{3,})\s*$/.test(l)) para = null;
    else { const last = out[out.length - 1]; if (last && (para === 'p' || para === 'li')) last.t += ' ' + clean(l); else { out.push({ k: 'p', t: clean(l) }); para = 'p'; } }
  }
  return out;
}
