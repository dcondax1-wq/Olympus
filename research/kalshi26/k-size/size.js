/* KALSHI LAB, how big a paper bet may be. Pure functions only: no page, no network, no storage, no order. Lift it as it is.
 * The balance is an argument. It is never kept here: the caller keeps it on the phone, or nowhere.
 * Same arithmetic as world.py / study.py beside this file; tests/test_w26_k-size.py holds the two together and holds fee() to kalshilab/pricing.py.
 * Everything it returns is arithmetic in a made-up world with a stated win rate. It is never a forecast.
 *
 *   fee(price, count)                       Kalshi's taker fee of one order at one price, $
 *   unitCost(price, count)                  what one contract really costs = the win rate a bet needs to break even
 *   belief(won, bets, {price})              {real, win}: what a record is worth once luck is allowed for
 *   evidence(won, bets, {price})            {state: 'stop' | 'go' | 'open', stopAt, goAt, line}
 *   watch(results)                          {swing, stop}: has a rule that was good died?
 *   contracts({balance, peak, price, won, bets, paid, depth})   {count, dollars, pct, why}     paid = average price of the record
 *   crowd(k, phi)                           what share of a lone bet each of k bets may be when they win and lose together
 *   race({win, balance, count, price, weeks})             exact {doubled, halved, neither}, percent
 *   road({win, balance, count | perHundred | pct, weeks}) {weeks, bad, mid, good, fallMid, fallBad, fell20, down}   simulated
 *   needed(win, against)                    {bets, weeks} before luck and skill can be told apart
 */
export const CLOCK = Object.freeze({
  price: 0.53,               // average paid Nov 19 - Dec 24 2026
  phi: 0.58,                 // the afternoon gold and silver bets: 81 of 98 days ended the same way
  perWeek: 14, won: 45, bets: 69,
  book: [257, 336, 14],      // a quarter of the usual size on offer: gold morning, gold afternoon, silver afternoon (8 to 10 days each)
});
export const RULE = Object.freeze({ perHundred: 1, provenPerHundred: 2, proven: 0.95, stop: 0.20, share: 0.25, h1: 0.60, stopOdds: 10, goOdds: 20 });
const CYCLE = [...Array(9).fill([1, 2]).flat(), 1];           // ten weekdays: a morning bet each, nine afternoon pairs = 28 bets in two weeks
const ok = (...v) => v.every(x => typeof x === 'number' && isFinite(x));

/* ---------- cost */
export function fee(price, count, { rate = 0.07, mult = 1, step = 0.0001 } = {}) {
  if (!ok(price, count, rate, mult, step) || price <= 0 || price >= 1 || count <= 0) return 0;
  const P = BigInt(Math.round(price * 1e4)), n = BigInt(Math.floor(count)), r = BigInt(Math.round(rate * mult * 1e6)), up = (a, b) => (a + b - 1n) / b;
  const micro = up(r * n * P * (10000n - P), 100000000n), s = BigInt(Math.round(step * 1e6)), cost = n * P * 100n;
  return Number(up(cost + micro, s) * s - cost) / 1e6;
}
export const unitCost = (price, count = 1, o) => price + fee(price, count, o) / Math.max(1, Math.floor(count));
export const perDollar = (win, price, count = 1) => win / unitCost(price, count) - 1;              // -0.032 = loses 3.2 cents on every $1 bet
export const kelly = (win, cost) => cost > 0 && cost < 1 ? Math.max(0, (win - cost) / (1 - cost)) : 0;

/* ---------- what the record is worth */
/* Two bets that mostly end alike are not two pieces of news. n bets of this clock say as much as separate(n) bets that have nothing to do with each other. */
export const separate = (bets, phi = CLOCK.phi) => bets * (10 + 18 / (1 + phi)) / 28;
export function belief(won, bets, { price = CLOCK.price, prior = 0.5, phi = CLOCK.phi } = {}) {
  if (!ok(won, bets) || bets < 0 || won < 0 || won > bets) return { real: null, win: null };
  const n = separate(bets, phi), k = bets ? won * n / bets : 0, grid = Array.from({ length: 11 }, (_, i) => 0.55 + i / 100);
  let sum = 0, mean = 0;
  for (const q of grid) {
    const l = Math.exp(Math.min(700, k * Math.log(q / price) + (n - k) * Math.log((1 - q) / (1 - price)))) / grid.length * prior;
    sum += l; mean += l * q;
  }
  const all = sum + 1 - prior;
  return { real: sum / all, win: (mean + (1 - prior) * price) / all };
}
/* A running test of "60% wins" against "the price is right". It may be read after every bet. */
export function evidence(won, bets, { price = CLOCK.price, phi = CLOCK.phi } = {}) {
  const share = separate(1, phi), a = Math.log(RULE.h1 / price), b = Math.log((1 - price) / (1 - RULE.h1)), per = b / (a + b);
  const stopAt = Math.max(-1, Math.floor(per * bets - Math.log(RULE.stopOdds) / share / (a + b) + 1e-9));
  const goAt = Math.ceil(per * bets + Math.log(RULE.goOdds) / share / (a + b) - 1e-9);
  const state = !ok(won, bets) ? 'open' : won <= stopAt ? 'stop' : won >= goAt ? 'go' : 'open';
  const line = state === 'stop' ? `Stop: ${won} of ${bets} won. That is 10 times more like luck running out than like a 60% rule.`
    : state === 'go' ? `Ahead of luck: ${won} of ${bets} won. No edge gets this far about 1 time in 20.`
      : `Too early to say: ${won} of ${bets} won. ${goAt <= bets ? `${goAt} wins would settle it` : 'No result could settle it yet'}${stopAt >= 0 ? `, ${stopAt} or fewer means stop` : ''}.`;
  return { state, stopAt, goAt, line };
}

/* The same test read from its best point, so a rule that WAS good and died is caught too. results: oldest first, [{won: true, pair: false}, ...]
 * (pair = placed together with another bet). swing = how far the odds fell from their best; 30 = call it gone. */
export function watch(results, { price = CLOCK.price, phi = CLOCK.phi, limit = 30 } = {}) {
  let l = 0, best = 0;
  for (const r of Array.isArray(results) ? results : []) {
    if (!r || typeof r.won !== 'boolean') continue;
    l += (r.won ? Math.log(RULE.h1 / price) : Math.log((1 - RULE.h1) / (1 - price))) * (r.pair ? 1 / (1 + phi) : 1);
    if (l > best) best = l;
  }
  const swing = Math.exp(best - l);
  return { swing, stop: swing >= limit - 1e-9 };
}

/* ---------- how many contracts (paper) */
export function contracts({ balance, peak, price = CLOCK.price, won = 0, bets = 0, paid = CLOCK.price, depth = null } = {}) {
  const no = why => ({ count: 0, dollars: 0, pct: 0, why });
  if (!ok(balance) || balance <= 0) return no('No balance typed yet.');
  if (!ok(price) || price <= 0 || price >= 1) return no('No price yet.');
  const top = ok(peak) ? Math.max(peak, balance) : balance, cost = unitCost(price), b = belief(won, bets, { price: paid });
  if (balance <= top * (1 - RULE.stop) + 1e-9) return no('Down 20% from the best point: stop and look at it before any new bet.');
  if (b.win === null) return no('The record does not add up.');
  if (evidence(won, bets, { price: paid }).state === 'stop') return no('The record says there is no edge. No size fixes that.');
  const worth = Math.min(b.win, price + b.win - paid);                     // a cheap price is partly a worse bet, a dear one is not a better bet
  if (worth <= cost) return no(`One contract costs ${(cost * 100).toFixed(1)}c and the record is worth ${(worth * 100).toFixed(1)}c. No bet.`);
  if (balance < 100) return no('Under $100 one contract is already more than the rule allows.');
  let count = Math.floor(balance / 100 + 1e-9) * (b.real >= RULE.proven ? RULE.provenPerHundred : RULE.perHundred), why = b.real >= RULE.proven ? '2 contracts for every $100: the record is proven.' : '1 contract for every $100 until the record is proven.';
  if (ok(depth) && Math.floor(depth * RULE.share) < count) { count = Math.floor(depth * RULE.share); why = 'Only a quarter of what is on offer.'; }
  if (count < 1) return no('Too few contracts on offer.');
  const dollars = count * price + fee(price, count);
  return { count, dollars, pct: 100 * dollars / balance, why };
}

/* k bets that agree this often are not k chances: each may be this share of what one alone may be (two at 0.58: 63%; five at 0.25: 50%). */
export const crowd = (k, phi = CLOCK.phi) => k > 1 ? 1 / (1 + (k - 1) * Math.max(0, phi)) : 1;

/* ---------- double or half first: exact, always the same number of contracts, no simulation */
export function race({ win, balance, count = 1, price = CLOCK.price, phi = CLOCK.phi, weeks = 156, up = 2, down = 0.5 } = {}) {
  if (!ok(win, balance, count, price) || balance <= 0 || count < 1 || win < 0 || win > 1) return null;
  const c = unitCost(price, count), both = win * win + phi * win * (1 - win), max = Math.round(weeks * CLOCK.perWeek);
  const one = [1 - win, win], two = [1 - 2 * win + both, 2 * (win - both), both];
  let p = Float64Array.of(1), from = 0, hit = 0, miss = 0, t = 0;             // p[j] = chance of from + j wins so far, both ends still in the race
  for (let i = 0; t < max; i++) {
    const s = Math.min(CYCLE[i % CYCLE.length], max - t), way = s === 1 ? one : two, q = new Float64Array(p.length + s);
    for (let j = 0; j < p.length; j++) if (p[j]) for (let k = 0; k <= s; k++) q[j + k] += p[j] * way[k];
    t += s;
    let a = q.length, b = -1;
    for (let j = 0; j < q.length; j++) {
      const e = balance + count * (from + j - c * t);
      if (e >= up * balance - 1e-9) hit += q[j]; else if (e <= down * balance + 1e-9) miss += q[j]; else { if (j < a) a = j; b = j; }
    }
    if (b < a) { p = new Float64Array(0); break; }
    p = q.slice(a, b + 1); from += a;
  }
  return { doubled: 100 * hit, halved: 100 * miss, neither: 100 * p.reduce((x, y) => x + y, 0) };
}

/* ---------- the road: simulated paths, the same dice for the same seed */
function dice(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export function road({ win, balance, count = null, perHundred = null, pct = null, stop = RULE.stop, price = CLOCK.price, phi = CLOCK.phi, weeks = 52, paths = 1500, seed = 7, book = CLOCK.book } = {}) {
  if (!ok(win, balance, price) || balance <= 0 || (count === null && perHundred === null && pct === null)) return null;
  const rnd = dice(seed), c1 = unitCost(price), fees = new Map(), ends = Array.from({ length: weeks / 2 + 1 | 0 }, () => new Float64Array(paths)), falls = new Float64Array(paths);
  const pay = n => { let v = fees.get(n); if (v === undefined) fees.set(n, v = n * price + fee(price, n)); return v; };
  let stopped = 0;
  for (let i = 0; i < paths; i++) {
    let e = balance, top = balance, fall = 0, off = false; ends[0][i] = e;
    for (let w = 1; w < ends.length; w++) {
      for (const s of CYCLE) {
        const u = rnd(), v = s === 2 && rnd() >= phi ? rnd() : u;
        if (off) continue;
        const n = Math.min(count !== null ? count : perHundred !== null ? Math.max(1, Math.floor(e / 100 + 1e-9)) * perHundred : Math.floor(pct / 100 * e / c1 + 1e-9), Math.floor(e / s / c1));
        if (n < 1) continue;
        if (s === 1) { const m = Math.min(n, book[0]); e += (u < win ? m : 0) - pay(m); }
        else { const g = Math.min(n, book[1]), z = Math.min(n, book[2]); e += (u < win ? g : 0) - pay(g) + (v < win ? z : 0) - pay(z); }
        if (e > top) top = e; else if (1 - e / top > fall) fall = 1 - e / top;
        if (stop && 1 - e / top >= stop - 1e-9) { off = true; stopped++; }
      }
      ends[w][i] = e;
    }
    falls[i] = fall;
  }
  const q = (a, x) => { const b = Float64Array.from(a).sort(), k = x * (b.length - 1), j = Math.floor(k); return b[j] + (k - j) * ((b[j + 1] ?? b[j]) - b[j]); }, last = ends[ends.length - 1];
  return { kind: 'simulated', weeks: ends.map((_, i) => 2 * i), bad: ends.map(a => q(a, .05)), mid: ends.map(a => q(a, .5)), good: ends.map(a => q(a, .95)),
    fallMid: 100 * q(falls, .5), fallBad: 100 * q(falls, .95), fell20: 100 * falls.filter(x => x >= .2 - 1e-9).length / paths, stopped: 100 * stopped / paths,
    down: 100 * last.filter(x => x < balance - 1e-9).length / paths, average: last.reduce((a, b) => a + b, 0) / paths };
}

/* ---------- luck or skill */
/* Bets until luck passes only 1 time in 20 and a real `win` passes 8 times in 10. against: the price (is it better than luck) or unitCost (does it make money). */
export function needed(win, against = CLOCK.price, { perWeek = CLOCK.perWeek, phi = CLOCK.phi } = {}) {
  if (!ok(win, against) || win <= against + 1e-9) return null;
  const n = ((1.6449 * Math.sqrt(against * (1 - against)) + 0.8416 * Math.sqrt(win * (1 - win))) / (win - against)) ** 2, bets = Math.ceil(n / separate(1, phi));
  return { bets, weeks: Math.ceil(bets / perWeek) };
}
/* The plain sentence for a world without an edge. */
export function noEdge(price = CLOCK.price) {
  const loss = -100 * perDollar(price, price);
  return `If the price is right, every $1 bet loses ${loss.toFixed(1)}c to the fee. No size makes that a winner: a bigger bet only loses it faster.`;
}
