/* POSEIDON LAB core (day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.5; docs/NQ_PRICE_TRUTH.md section 6). PURE: no DOM, no network,
   no storage. window.OFLAB in the page, module.exports in node (tests/test_nq_markets.py).

   Inputs, exactly what the PC records (nothing else is assumed):
     trades  [t_ms, price, size, bid, ask, side]   LE_TickRec: every NQ print with the quote in force at that print; side = +1 the
                                                   buyer lifted the ask / -1 the seller hit the bid by the QUOTE RULE (tick rule when
                                                   there is no usable quote): a CLASSIFICATION, not a field the exchange sends
     book    [t_ms, bestBid, [[px, size] x <=10 bids], [[px, size] x <=10 asks], flow | null]
                                                   LE_DepthRec / LE_TickRec top-10 snapshots, at most one every 250 ms; flow = [bid
                                                   added, bid removed, ask added, ask removed, events, kind] counted by LE_DepthRec
                                                   (a removal is a cancel OR a fill)
   Every view says what it is:
     OBSERVED  read straight off the recorded prints / snapshots (DOM ladder, time & sales prints, volume at price, trade intensity,
               large prints, spread, depth imbalance, depth heatmap)
     INFERRED  computed from the side CLASSIFICATION or from snapshot differences (CVD, aggressive buy / sell volume, order-flow
               imbalance)
     ESTIMATED liquidity replenishment / withdrawal: size changes at an unchanged price between two snapshots minus the trades printed
               there in between. "Estimated from 250 ms snapshots": an add and a pull inside one interval cancel out and are never
               seen; nothing here can tell an iceberg or a cancellation apart from a fill.

     create({cap, depthCap})          -> lab;  lab.addTrades(rows) / lab.addBook(rows) / lab.reset() / lab.size()
     lab.view({bucketS, largeMin, windowS, heatRows, heatCols, tapeN}) -> everything the page draws
     LARGE_DEFAULT                    20 NQ contracts in one print */
(function (root) {
  'use strict';
  var TICK = 0.25, LARGE_DEFAULT = 20;
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function q(px) { return Math.round(px / TICK); }         // price -> integer ticks (exact keys)

  function okTrade(r) { return Array.isArray(r) && num(r[0]) != null && num(r[1]) != null && r[1] > 0 && num(r[2]) != null && r[2] > 0; }
  function okBook(r) { return Array.isArray(r) && num(r[0]) != null && Array.isArray(r[2]) && Array.isArray(r[3]); }

  function create(opts) {
    opts = opts || {};
    var cap = opts.cap || 80000, depthCap = opts.depthCap || 8000;
    var T = [], B = [], bad = 0;
    function trim(a, n) { if (a.length > n) a.splice(0, a.length - n); }
    function insertSorted(a, row) {                           // rows arrive in time order; a late one is placed, never appended out of order
      if (!a.length || a[a.length - 1][0] <= row[0]) { a.push(row); return; }
      var lo = 0, hi = a.length; while (lo < hi) { var mid = (lo + hi) >> 1; if (a[mid][0] <= row[0]) lo = mid + 1; else hi = mid; } a.splice(lo, 0, row);
    }
    var lab = {
      reset: function () { T = []; B = []; bad = 0; },
      size: function () { return { trades: T.length, book: B.length, bad: bad }; },
      addTrades: function (rows) {
        (rows || []).forEach(function (r) {
          if (!okTrade(r)) { bad++; return; }
          var side = r[5] === 1 || r[5] === -1 ? r[5] : 0;
          insertSorted(T, [r[0], r[1], r[2], num(r[3]) || 0, num(r[4]) || 0, side]);
        });
        trim(T, cap);
      },
      addBook: function (rows) {
        (rows || []).forEach(function (r) {
          if (!okBook(r)) { bad++; return; }
          var bids = r[2].filter(function (l) { return Array.isArray(l) && num(l[0]) != null && num(l[1]) != null && l[1] > 0; });
          var asks = r[3].filter(function (l) { return Array.isArray(l) && num(l[0]) != null && num(l[1]) != null && l[1] > 0; });
          if (!bids.length && !asks.length) { bad++; return; }
          if (bids.length && asks.length && asks[0][0] <= bids[0][0]) { bad++; return; }      // crossed / locked: junk
          var fl = Array.isArray(r[4]) && r[4].length >= 4 ? r[4].slice(0, 6) : null;
          insertSorted(B, [r[0], num(r[1]) || (bids[0] && bids[0][0]) || 0, bids, asks, fl]);
        });
        trim(B, depthCap);
      },
      view: function (o) { return view(T, B, o || {}); },
      trades: function () { return T; }, book: function () { return B; }
    };
    return lab;
  }

  function sum5(levels) { var s = 0; for (var i = 0; i < levels.length && i < 5; i++) s += levels[i][1]; return s; }

  function view(T, B, o) {
    var bucketS = o.bucketS || 60, bms = bucketS * 1000, largeMin = o.largeMin || LARGE_DEFAULT, tapeN = o.tapeN || 40;
    var lastT = Math.max(T.length ? T[T.length - 1][0] : 0, B.length ? B[B.length - 1][0] : 0);
    var from = o.windowS ? lastT - o.windowS * 1000 : -Infinity;
    var t0i = lowerBound(T, from), b0i = lowerBound(B, from);
    var buckets = {}, keys = [];
    function bk(t) { var k = Math.floor(t / bms) * bms; var b = buckets[k]; if (!b) { b = buckets[k] = { t: k, buy: 0, sell: 0, unk: 0, n: 0, vol: 0, ofi: 0, imbS: 0, imbN: 0, spS: 0, spN: 0, spMax: 0,
      bidAdd: 0, bidPull: 0, bidFill: 0, askAdd: 0, askPull: 0, askFill: 0, recBa: 0, recBr: 0, recAa: 0, recAr: 0, recN: 0, large: 0 }; keys.push(k); } return b; }
    // ---- trades: aggressive volume (classified), intensity, VAP, large prints
    var vap = {}, large = [], cvd = 0, lastPx = null, lastSide = 0, totBuy = 0, totSell = 0, totUnk = 0;
    for (var i = t0i; i < T.length; i++) {
      var r = T[i], b = bk(r[0]);
      b.n++; b.vol += r[2];
      if (r[5] > 0) { b.buy += r[2]; totBuy += r[2]; } else if (r[5] < 0) { b.sell += r[2]; totSell += r[2]; } else { b.unk += r[2]; totUnk += r[2]; }
      var k = q(r[1]), v = vap[k] || (vap[k] = { px: k * TICK, buy: 0, sell: 0, unk: 0, n: 0 });
      if (r[5] > 0) v.buy += r[2]; else if (r[5] < 0) v.sell += r[2]; else v.unk += r[2]; v.n++;
      if (r[2] >= largeMin) { b.large++; large.push({ t: r[0], px: r[1], sz: r[2], side: r[5] }); }
      lastPx = r[1]; lastSide = r[5];
    }
    // ---- book: spread, depth imbalance, OFI (Cont-Kukanov-Stoikov, best levels), replenish / withdraw estimates, recorder flow
    var ti = t0i, prev = null, est = { add: 0, pull: 0, fill: 0, intervals: 0, skipped: 0 };
    for (var j = b0i; j < B.length; j++) {
      var s = B[j], bb = bk(s[0]), bids = s[2], asks = s[3];
      if (bids.length && asks.length) { var sp = (asks[0][0] - bids[0][0]) / TICK; bb.spS += sp; bb.spN++; if (sp > bb.spMax) bb.spMax = sp; }
      var b5 = sum5(bids), a5 = sum5(asks); if (b5 + a5 > 0) { bb.imbS += (b5 - a5) / (b5 + a5); bb.imbN++; }
      if (s[4]) { bb.recBa += s[4][0] || 0; bb.recBr += s[4][1] || 0; bb.recAa += s[4][2] || 0; bb.recAr += s[4][3] || 0; bb.recN++; }
      // trades printed between the previous snapshot and this one, by price and side
      var hit = {};
      while (ti < T.length && T[ti][0] <= s[0]) {
        var tr = T[ti]; if (prev && tr[0] > prev[0]) { var kk = q(tr[1]); var h = hit[kk] || (hit[kk] = { bid: 0, ask: 0 }); if (tr[5] < 0) h.bid += tr[2]; else if (tr[5] > 0) h.ask += tr[2]; }
        ti++;
      }
      if (prev && prev[2].length && prev[3].length && bids.length && asks.length) {
        var pb = prev[2][0], pa = prev[3][0], nb = bids[0], na = asks[0];
        bb.ofi += (nb[0] >= pb[0] ? nb[1] : 0) - (nb[0] <= pb[0] ? pb[1] : 0) - (na[0] <= pa[0] ? na[1] : 0) + (na[0] >= pa[0] ? pa[1] : 0);
        est.intervals++;
        [[prev[2], bids, 'bid'], [prev[3], asks, 'ask']].forEach(function (x) {
          var before = {}; x[0].forEach(function (l) { before[q(l[0])] = l[1]; });
          x[1].forEach(function (l) {
            var key = q(l[0]); if (!(key in before)) return;              // a level that came into / left the top 10: not judged
            var d = l[1] - before[key], traded = hit[key] ? hit[key][x[2]] : 0;
            if (d > 0) { bb[x[2] + 'Add'] += d; est.add += d; }
            else if (d < 0) { var fill = Math.min(-d, traded), pull = -d - fill; bb[x[2] + 'Fill'] += fill; bb[x[2] + 'Pull'] += pull; est.fill += fill; est.pull += pull; }
          });
        });
      } else if (prev) est.skipped++;
      prev = s;
    }
    keys.sort(function (a, b) { return a - b; });
    var series = keys.map(function (k) {
      var b = buckets[k]; cvd += b.buy - b.sell;
      return { t: k, buy: b.buy, sell: b.sell, unk: b.unk, delta: b.buy - b.sell, cvd: cvd, n: b.n, vol: b.vol, tps: b.n / bucketS, large: b.large,
        ofi: b.ofi, imb: b.imbN ? b.imbS / b.imbN : null, spread: b.spN ? b.spS / b.spN : null, spreadMax: b.spN ? b.spMax : null,
        bidAdd: b.bidAdd, bidPull: b.bidPull, bidFill: b.bidFill, askAdd: b.askAdd, askPull: b.askPull, askFill: b.askFill,
        rec: b.recN ? { ba: b.recBa, br: b.recBr, aa: b.recAa, ar: b.recAr } : null };
    });
    // ---- DOM ladder from the newest snapshot, with the volume traded at each price in the window
    var nb2 = B.length ? B[B.length - 1] : null, dom = null;
    if (nb2) {
      var rows = [];
      nb2[3].slice().reverse().forEach(function (l) { var v = vap[q(l[0])]; rows.push({ px: l[0], ask: l[1], bid: null, traded: v ? v.buy + v.sell + v.unk : 0, last: lastPx != null && q(lastPx) === q(l[0]) }); });
      nb2[2].forEach(function (l) { var v = vap[q(l[0])]; rows.push({ px: l[0], bid: l[1], ask: null, traded: v ? v.buy + v.sell + v.unk : 0, last: lastPx != null && q(lastPx) === q(l[0]) }); });
      var mx = 1; rows.forEach(function (r) { mx = Math.max(mx, r.bid || 0, r.ask || 0); });
      dom = { t: nb2[0], rows: rows, max: mx, spread: nb2[2].length && nb2[3].length ? (nb2[3][0][0] - nb2[2][0][0]) / TICK : null,
        bid5: sum5(nb2[2]), ask5: sum5(nb2[3]), imb: (sum5(nb2[2]) + sum5(nb2[3])) ? (sum5(nb2[2]) - sum5(nb2[3])) / (sum5(nb2[2]) + sum5(nb2[3])) : null };
    }
    // ---- depth heatmap: mean resting size per (time bucket, price) over the snapshots, null = outside the recorded top 10
    var heat = heatmap(B, b0i, keys, bms, lastPx, o.heatRows || 41, o.heatCols || 60);
    // ---- volume at price around the last price
    var vk = Object.keys(vap).map(Number).sort(function (a, b) { return b - a; });
    if (lastPx != null && vk.length > 80) { var c = q(lastPx); vk = vk.filter(function (k) { return Math.abs(k - c) <= 40; }); }
    var vapRows = vk.map(function (k) { return vap[k]; }), vmax = 1; vapRows.forEach(function (v) { vmax = Math.max(vmax, v.buy + v.sell + v.unk); });
    var poc = null; vapRows.forEach(function (v) { if (!poc || v.buy + v.sell + v.unk > poc.buy + poc.sell + poc.unk) poc = v; });
    // ---- time & sales
    var tape = []; for (var z = T.length - 1; z >= t0i && tape.length < tapeN; z--) { var x = T[z]; tape.push({ t: x[0], px: x[1], sz: x[2], side: x[5], bid: x[3], ask: x[4], large: x[2] >= largeMin }); }
    var last60 = 0, lastN = 0; for (var y = T.length - 1; y >= t0i && T[y][0] > lastT - 60000; y--) { last60 += T[y][2]; lastN++; }
    var peak = 0; series.forEach(function (s) { peak = Math.max(peak, s.tps); });
    return {
      from: T.length > t0i || B.length > b0i ? Math.min(T.length > t0i ? T[t0i][0] : Infinity, B.length > b0i ? B[b0i][0] : Infinity) : null, to: lastT || null,
      bucketS: bucketS, largeMin: largeMin, lastPx: lastPx, lastSide: lastSide, series: series, dom: dom, tape: tape, large: large.reverse().slice(0, 50),
      vap: { rows: vapRows, max: vmax, poc: poc ? poc.px : null }, heat: heat,
      totals: { trades: T.length - t0i, buy: totBuy, sell: totSell, unk: totUnk, delta: totBuy - totSell, snapshots: B.length - b0i, tps60: lastN / 60, vol60: last60, peakTps: peak },
      est: est, hasBook: B.length > b0i, hasTrades: T.length > t0i, hasFlow: series.some(function (s) { return !!s.rec; }),
      sideShare: totBuy + totSell + totUnk ? (totBuy + totSell) / (totBuy + totSell + totUnk) : null
    };
  }

  function lowerBound(a, t) { var lo = 0, hi = a.length; while (lo < hi) { var m = (lo + hi) >> 1; if (a[m][0] < t) lo = m + 1; else hi = m; } return lo; }

  function heatmap(B, b0i, keys, bms, lastPx, rowsN, colsN) {
    if (B.length <= b0i) return null;
    var ks = keys.slice(-colsN), first = ks.length ? ks[0] : 0;
    var centre = lastPx != null ? q(lastPx) : (B[B.length - 1][2][0] ? q(B[B.length - 1][2][0][0]) : 0), half = Math.floor(rowsN / 2);
    var top = centre + half, cells = [], idx = {}, max = 1;
    ks.forEach(function (k, i) { idx[k] = i; });
    for (var r = 0; r < rowsN; r++) { cells.push([]); for (var c = 0; c < ks.length; c++) cells[r].push({ s: 0, n: 0, seen: 0 }); }
    var counts = ks.map(function () { return 0; });
    for (var j = b0i; j < B.length; j++) {
      var s = B[j]; if (s[0] < first) continue;
      var col = idx[Math.floor(s[0] / bms) * bms]; if (col == null) continue;
      counts[col]++;
      var lo = s[2].length ? q(s[2][s[2].length - 1][0]) : q(s[3][0][0]), hi = s[3].length ? q(s[3][s[3].length - 1][0]) : q(s[2][0][0]);
      var at = {}; s[2].forEach(function (l) { at[q(l[0])] = l[1]; }); s[3].forEach(function (l) { at[q(l[0])] = l[1]; });
      for (var rr = 0; rr < rowsN; rr++) {
        var p = top - rr; if (p < lo || p > hi) continue;
        var cell = cells[rr][col]; cell.seen++; cell.s += at[p] || 0;
      }
    }
    var out = cells.map(function (row) { return row.map(function (c) { if (!c.seen) return null; var v = c.s / c.seen; if (v > max) max = v; return Math.round(v * 10) / 10; }); });
    return { top: top * TICK, tick: TICK, rows: rowsN, cols: ks.length, t: ks, cells: out, max: max, snapshots: counts };
  }

  /** the research results panel: the status post's "ods" block (PC nightly order-flow studies) in plain words. Never says "passed"
      unless a verdict letter is P; W = still running / too few trades. */
  function research(ods) {
    var out = { rows: [], anyPass: false, t: null };
    if (!ods || typeof ods !== 'object') return out;
    var L = { P: 'passed the frozen bar (paper only)', F: 'failed', W: 'not enough trades yet / running' };
    var money = function (v) { return num(v) == null ? '' : (v < 0 ? '−$' : '$') + Math.abs(Math.round(v)).toLocaleString('en-US'); };
    if (ods.v) out.rows.push({ id: 'drive', name: 'Drive-stack (on days it never saw)', v: ods.v, verdict: L[ods.v] || ods.v,
      line: [num(ods.n) != null ? ods.n + ' trades' : '', num(ods.pf) != null ? 'PF ' + ods.pf : '', money(ods.net) ? 'net ' + money(ods.net) : '', money(ods.pm) ? money(ods.pm) + '/month' : '', money(ods.dd) ? 'max DD ' + money(ods.dd) : '', num(ods.sd) != null ? ods.sd + ' order-flow days' : ''].filter(Boolean).join(' · ') });
    var NM = { LF: 'Large-lot fade (LF)', DF: 'Delta flip after a sweep (DF)', HC: 'First-hour CVD continuation (HC)', S: 'Sweep + delta flip (S)',
      IB: 'Continuation IB', SG: 'Continuation SG', OD: 'Continuation OD', TD: 'Continuation TD', AC: 'Continuation AC', VW: 'Continuation VW' };
    function cell(k, c, grp) {
      var v, n, pf, net, halves;
      if (Array.isArray(c)) { v = c[0]; n = c[1]; pf = c[2]; net = c[3]; halves = c[4]; }
      else if (typeof c === 'string') { var m = /^([PFW])(\d+)\s+(\S+)\s+(-?\d+)\s*(\S*)/.exec(c); if (!m) return; v = m[1]; n = +m[2]; pf = m[3] === '-' ? null : +m[3]; net = +m[4]; halves = m[5]; }
      else return;
      out.rows.push({ id: k, group: grp, name: NM[k] || k, v: v, verdict: L[v] || v, line: [n != null ? n + ' trades' : '', pf != null ? 'PF ' + pf : '', money(net) ? 'net ' + money(net) : '', halves ? 'halves ' + halves : ''].filter(Boolean).join(' · ') });
    }
    if (ods.c && typeof ods.c === 'object') ['LF', 'DF', 'HC', 'S'].forEach(function (k) { if (k in ods.c) cell(k, ods.c[k], 'PC tick-year test'); });
    if (ods.k && typeof ods.k === 'object') ['IB', 'SG', 'OD', 'TD', 'AC', 'VW'].forEach(function (k) { if (k in ods.k) cell(k, ods.k[k], 'continuation pack'); });
    out.anyPass = out.rows.some(function (r) { return r.v === 'P'; });
    out.t = num(ods.t) || (ods.c && num(ods.c.t)) || null;
    return out;
  }

  var api = { TICK: TICK, LARGE_DEFAULT: LARGE_DEFAULT, create: create, research: research };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.OFLAB = api;
})(typeof window !== 'undefined' ? window : globalThis);
