// REPLAY TRAINER core (night-1221-replay): the numbers behind nq/trainer.html. Pure functions: no DOM, no network, no storage.
// Classic script (window.RT) and a CommonJS module for node tests (tests/test_replay.py).
//   decode(raw, day)          one session of nq/trainer/<month>.json -> {day, bars:[{t, s, hm, o, h, l, c, v, w}], lv, lit}
//   levelsAt(S, k)            the levels known before bar k plays: PDH / PDL, overnight high / low so far (no look-ahead), VWAP
//   defaultStop(bars, k, side) 1 tick beyond the last sweep extreme before bar k (a low / high that ran a prior 12-bar swing)
//   grade(bars, k, call)      the call made after bar k-1 closed: entry at bar k's open + 1 tick slippage, then bar by bar:
//                             stop first if both are inside one bar (conservative), flat at the 15:50 bar's close (time out)
//   score(calls)              the scorecard: calls, win rate, avg R, $ per call (1 MNQ), streak, best setups, weakest habit, R curve
// Costs: MNQ $2 / pt, $1.90 round trip; NQ $20 / pt, $4.50 round trip; plus the 1 tick of slippage on the fill (in the entry price).
(function (root) {
  'use strict';
  var TICK = 0.25;
  var C = { MNQ: { pv: 2, rt: 1.90 }, NQ: { pv: 20, rt: 4.50 } };
  var LAST_SLOT = 190;     // 15:50 ET bar: its close (15:55) is the time-out
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : null; };
  var rnd = function (p) { return Math.round(p / TICK) * TICK; };
  function hm(slot) { var m = slot * 5; return ('0' + Math.floor(m / 60)).slice(-2) + ':' + ('0' + (m % 60)).slice(-2); }

  function decode(raw, day) {
    if (!raw || typeof raw !== 'object') return null;
    var b = num(raw.b), sl = arr(raw.i), n = sl.length, bars = [];
    if (b == null || !n) return null;
    for (var j = 0; j < n; j++) {
      var o = num(raw.o[j]), h = num(raw.h[j]), l = num(raw.l[j]), c = num(raw.c[j]);
      if (o == null || h == null || l == null || c == null || h < l) continue;
      bars.push({ s: sl[j], hm: hm(sl[j]), t: (raw.t0 || 0) + sl[j] * 300, o: b + o * TICK, h: b + h * TICK, l: b + l * TICK, c: b + c * TICK,
        v: num(arr(raw.v)[j]) || 0, w: num(arr(raw.w)[j]) == null ? null : b + raw.w[j] * TICK });
    }
    var lit = arr(raw.lit).filter(function (x) { return x && num(x.entry) != null && num(x.stop) != null; }).map(function (x) {
      var k = -1;
      for (var q = 0; q < bars.length; q++) if (bars[q].s === x.s) { k = q; break; }
      return Object.assign({}, x, { k: k });
    }).filter(function (x) { return x.k > 0; });
    return { day: String(day || ''), bars: bars, lv: raw.lv || {}, lit: lit };
  }

  function levelsAt(S, k) {
    var lv = S.lv || {}, out = [], onH = num(lv.ah), onL = num(lv.al);
    for (var j = 0; j < k && j < S.bars.length; j++) {
      var x = S.bars[j];
      if (x.s >= 114) break;                         // 09:30 ET: the overnight range is final
      onH = onH == null ? x.h : Math.max(onH, x.h); onL = onL == null ? x.l : Math.min(onL, x.l);
    }
    if (num(lv.pdh) != null) out.push({ k: 'PDH', px: lv.pdh, label: 'Prior day high' });
    if (num(lv.pdl) != null) out.push({ k: 'PDL', px: lv.pdl, label: 'Prior day low' });
    if (onH != null) out.push({ k: 'ONH', px: onH, label: 'Overnight high' });
    if (onL != null) out.push({ k: 'ONL', px: onL, label: 'Overnight low' });
    var w = k > 0 && S.bars[k - 1] ? S.bars[k - 1].w : null;
    return { list: out, vwap: w };
  }

  /** side 'L' | 'S'. Looks back up to 36 bars for the latest sweep (a bar whose low ran the 12 bars before it); else the 6-bar extreme. */
  function defaultStop(bars, k, side) {
    var long = side === 'L', ref = k > 0 ? bars[k - 1].c : null;
    if (ref == null) return null;
    for (var j = k - 1; j >= Math.max(1, k - 36); j--) {
      var lo = Infinity, hi = -Infinity;
      for (var q = Math.max(0, j - 12); q < j; q++) { lo = Math.min(lo, bars[q].l); hi = Math.max(hi, bars[q].h); }
      if (!isFinite(lo)) continue;
      if (long && bars[j].l < lo && bars[j].l < ref - 2) return { px: rnd(bars[j].l - TICK), at: j, why: 'sweep low ' + bars[j].hm };
      if (!long && bars[j].h > hi && bars[j].h > ref + 2) return { px: rnd(bars[j].h + TICK), at: j, why: 'sweep high ' + bars[j].hm };
    }
    var ex = long ? Infinity : -Infinity;
    for (var p = Math.max(0, k - 6); p < k; p++) ex = long ? Math.min(ex, bars[p].l) : Math.max(ex, bars[p].h);
    ex = long ? Math.min(ex, ref - 4) : Math.max(ex, ref + 4);
    return { px: rnd(long ? ex - TICK : ex + TICK), at: -1, why: '6-bar ' + (long ? 'low' : 'high') };
  }

  function dollars(pts, contract) { var x = C[contract]; return pts * x.pv - x.rt; }

  /** call = {side:'L'|'S', stop, target}. Returns null when the call is impossible (no bar k, stop on the wrong side of the fill). */
  function grade(bars, k, call) {
    if (!call || (call.side !== 'L' && call.side !== 'S') || !bars[k]) return null;
    var dir = call.side === 'L' ? 1 : -1, entry = bars[k].o + dir * TICK, stop = num(call.stop), tgt = num(call.target);
    if (stop == null || tgt == null || (stop - entry) * dir >= 0 || (tgt - entry) * dir <= 0) return null;
    var risk = Math.abs(entry - stop), out = null, mfe = 0, mae = 0;
    for (var j = k; j < bars.length; j++) {
      var x = bars[j], hitS = dir > 0 ? x.l <= stop : x.h >= stop, hitT = dir > 0 ? x.h >= tgt : x.l <= tgt;
      mae = Math.max(mae, (entry - (dir > 0 ? x.l : x.h)) * dir);
      if (hitS) { out = { how: 'stop', px: stop, j: j }; break; }          // the stop bar's high (long) may come after the stop: not counted
      mfe = Math.max(mfe, ((dir > 0 ? x.h : x.l) - entry) * dir);          // both in one bar: count the stop (we cannot see the order inside)
      if (hitT) { out = { how: 'target', px: tgt, j: j }; break; }
      if (x.s >= LAST_SLOT || j === bars.length - 1) { out = { how: 'time', px: x.c, j: j }; break; }
    }
    var pts = (out.px - entry) * dir;
    return { side: call.side, k: k, entry: entry, stop: stop, target: tgt, risk: risk, exit: out.px, how: out.how, j: out.j, hm: bars[out.j].hm,
      bars: out.j - k + 1, pts: pts, r: Math.round(pts / risk * 100) / 100,
      mnq: Math.round(dollars(pts, 'MNQ') * 100) / 100, nq: Math.round(dollars(pts, 'NQ') * 100) / 100,
      mfeR: Math.round(mfe / risk * 100) / 100, maeR: Math.round(Math.min(mae, risk) / risk * 100) / 100 };
  }
  function targetFor(entry, stop, rr) { return rnd(entry + (entry - stop) * (rr || 2)); }

  function part(slot) { return slot < 36 ? 'Asia' : slot < 114 ? 'London' : slot < 138 ? 'NY open' : slot < 168 ? 'NY midday' : 'NY close'; }

  /** calls: [{day, side:'L'|'S'|'X', r, mnq, slot, quiz, litR, vwapSide:+1/-1/0, ts}] oldest first. X = skip. */
  function score(calls) {
    calls = arr(calls);
    var taken = calls.filter(function (c) { return c.side === 'L' || c.side === 'S'; });
    var n = taken.length, wins = taken.filter(function (c) { return c.r > 0; }).length, sumR = 0, sumD = 0, curve = [0];
    taken.forEach(function (c) { sumR += c.r || 0; sumD += c.mnq || 0; curve.push(Math.round(sumR * 100) / 100); });
    var streak = 0, kind = '';
    for (var i = taken.length - 1; i >= 0; i--) {
      var w = taken[i].r > 0 ? 'win' : 'loss';
      if (!kind) kind = w;
      if (w !== kind) break;
      streak++;
    }
    // best setups: side x session part, at least 2 calls, by average R
    var g = {};
    taken.forEach(function (c) {
      var key = (c.side === 'L' ? 'Long' : 'Short') + ' · ' + part(c.slot || 0);
      g[key] = g[key] || { k: key, n: 0, r: 0, w: 0 };
      g[key].n++; g[key].r += c.r || 0; if (c.r > 0) g[key].w++;
    });
    var setups = Object.keys(g).map(function (x) { var s = g[x]; return { k: s.k, n: s.n, avg: Math.round(s.r / s.n * 100) / 100, wr: Math.round(s.w / s.n * 100) }; })
      .filter(function (s) { return s.n >= 2; }).sort(function (a, b) { return b.avg - a.avg; });
    return { calls: n, skips: calls.length - n, winRate: n ? Math.round(wins / n * 100) : null, avgR: n ? Math.round(sumR / n * 100) / 100 : null,
      perCall: n ? Math.round(sumD / n * 100) / 100 : null, totalR: Math.round(sumR * 100) / 100, totalMnq: Math.round(sumD * 100) / 100,
      streak: { n: streak, kind: kind }, setups: setups.slice(0, 3), worst: setups.length > 1 ? setups[setups.length - 1] : null,
      habit: habit(calls), curve: curve, quiz: quizStats(calls) };
  }

  function quizStats(calls) {
    var q = calls.filter(function (c) { return c.quiz && c.litSide; });
    if (!q.length) return null;
    var same = q.filter(function (c) { return c.side === c.litSide; }).length;
    return { n: q.length, agree: Math.round(same / q.length * 100) };
  }

  /** the weakest habit, in plain words, from at least 3 cases; null when nothing stands out */
  function habit(calls) {
    var found = [];
    var taken = calls.filter(function (c) { return c.side === 'L' || c.side === 'S'; });
    var wr = function (xs) { return xs.length ? xs.filter(function (c) { return c.r > 0; }).length / xs.length : 0; };
    var base = wr(taken);
    // 1. skips a winner right after a loss (quiz: LIT's trade won)
    var afterLoss = [], lastTaken = null;
    calls.forEach(function (c) {
      if (c.side === 'X' && c.quiz && lastTaken && lastTaken.r <= 0) afterLoss.push(c);
      if (c.side === 'L' || c.side === 'S') lastTaken = c;
    });
    var skippedWins = afterLoss.filter(function (c) { return (c.litR || 0) > 0.5; });
    if (skippedWins.length >= 2) found.push({ k: 'skip-after-loss', w: skippedWins.length * 2, text: 'You skip winners after a loss (' + skippedWins.length + ' times). Take the next valid setup at normal size.' });
    // 2. revenge: the call right after a loss wins much less often
    var rev = [];
    for (var i = 1; i < taken.length; i++) if (taken[i - 1].r <= 0) rev.push(taken[i]);
    if (rev.length >= 3 && wr(rev) < base - 0.15) found.push({ k: 'revenge', w: (base - wr(rev)) * 10, text: 'Calls right after a loss win ' + Math.round(wr(rev) * 100) + '% vs ' + Math.round(base * 100) + '% overall. Pause one setup after a loss.' });
    // 3. fighting VWAP: longs under VWAP / shorts over it
    var against = taken.filter(function (c) { return (c.side === 'L' && c.vwapSide < 0) || (c.side === 'S' && c.vwapSide > 0); });
    if (against.length >= 3 && wr(against) < base - 0.15) found.push({ k: 'vwap', w: (base - wr(against)) * 10, text: 'Against VWAP you win ' + Math.round(wr(against) * 100) + '% (' + against.length + ' calls). Trade with the side of VWAP or wait for the sweep.' });
    // 4. one side much worse
    ['L', 'S'].forEach(function (sd) {
      var xs = taken.filter(function (c) { return c.side === sd; }), rs = xs.reduce(function (a, c) { return a + (c.r || 0); }, 0);
      if (xs.length >= 4 && rs < 0 && wr(xs) < base - 0.1) found.push({ k: 'side' + sd, w: -rs, text: 'Your ' + (sd === 'L' ? 'longs' : 'shorts') + ' lose: ' + Math.round(rs * 10) / 10 + 'R over ' + xs.length + ' calls.' });
    });
    // 5. late-day calls
    var late = taken.filter(function (c) { return (c.slot || 0) >= 168; }), lr = late.reduce(function (a, c) { return a + (c.r || 0); }, 0);
    if (late.length >= 3 && lr < 0) found.push({ k: 'late', w: -lr, text: 'Calls after 14:00 ET cost you ' + Math.round(lr * 10) / 10 + 'R. The edge is in London and the NY open.' });
    if (!found.length) return null;
    found.sort(function (a, b) { return b.w - a.w; });
    return found[0];
  }

  var API = { TICK: TICK, COSTS: C, decode: decode, levelsAt: levelsAt, defaultStop: defaultStop, grade: grade, targetFor: targetFor,
    score: score, habit: habit, part: part, hm: hm, rnd: rnd, dollars: dollars };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  root.RT = API;
})(typeof window !== 'undefined' ? window : globalThis);
