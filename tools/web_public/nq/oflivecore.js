// ORDER FLOW LIVE core (h8-ofpage 2026-12-02): the numbers behind nq/orderflow-live.html. Pure functions; classic script (window.OFLIVE)
// + CommonJS for node tests (tests/test_orderflow_live.py). It only READS: nothing here arms, routes, sizes or trades.
//
// Inputs (all optional; a missing one renders an honest "no data" state, never a made-up number):
//   strip  nq/of_strip.json (tools/build_of_room.strip_from_summary): the newest recorded day's RTH 5-minute bars
//          {day, bucket, bars:[{t "HH:MM", o,h,l,c, v lots, d delta (buy - sell), big, cells [[cell low, buy, sell]], abs [{side, who, px, vz, dz}]}]}
//   days   nq/of_days.json (tools/build_of_days.py): {cols ["day","d","v","o","c","cvd"], days [[...]]} one row per recorded day
//   lite   the PC's public status post (../pc_feed.js + nqfeed.js): t / reporter.t, ck.og (POSEIDON Sim lane, engine/of_grad.tiny),
//          ofl (today's Sim lane), ofp (paper bot today). POSEIDON's Sim card reuses READY.poseidon (ready_core.js): one reading of ck.og.
(function (root) {
  'use strict';
  var RC = (typeof module !== 'undefined' && module.exports && typeof require === 'function') ? require('./ready_core.js') : (root && root.READY);
  var IMB_RATIO = 2, IMB_MIN = 0.15, TOP = 4, HIST_N = 30, FRESH_S = 1200, OLD_S = 36 * 3600;

  var isObj = function (x) { return !!x && typeof x === 'object' && !Array.isArray(x); };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : null; };
  function signed(v) {
    var n = num(v); if (n == null) return '-';
    return (n > 0 ? '+' : n < 0 ? '−' : '') + Math.abs(Math.round(n)).toLocaleString('en-US');
  }
  function lots(v) { var n = num(v); return n == null ? '-' : Math.abs(Math.round(n)).toLocaleString('en-US'); }
  function px(v) { var n = num(v); return n == null ? '-' : n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function etDay(nowS) { return RC && RC.etDay ? RC.etDay(nowS) : new Date(nowS * 1000 - 5 * 3600000).toISOString().slice(0, 10); }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function dayWords(d) { return /^\d{4}-\d{2}-\d{2}$/.test(String(d)) ? MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)) : String(d || ''); }

  // ------------------------------------------------------------------------------------------------ one day (of_strip.json)
  /** the day's delta, the intraday CVD points, the biggest absorption + imbalance levels; ok false without a usable bar */
  function flow(strip, nowS) {
    var bars = isObj(strip) && Array.isArray(strip.bars) ? strip.bars.filter(function (b) { return isObj(b) && typeof b.t === 'string' && num(b.d) != null; }) : [];
    if (!bars.length) return { ok: false, day: isObj(strip) ? strip.day || null : null };
    var today = etDay(nowS), cum = 0, vol = 0, pts = [], hi = null, lo = null;
    bars.forEach(function (b) {
      cum += b.d; vol += num(b.v) || 0;
      var p = { t: b.t, v: cum, c: num(b.c), d: b.d };
      pts.push(p);
      if (!hi || cum > hi.v) hi = p;
      if (!lo || cum < lo.v) lo = p;
    });
    // absorption: every bar's OF1 mark, merged per price (a level absorbed twice adds up), biggest zone volume first
    var ab = {};
    bars.forEach(function (b) {
      (Array.isArray(b.abs) ? b.abs : []).forEach(function (a) {
        if (!isObj(a) || num(a.px) == null) return;
        var k = a.px.toFixed(2), x = ab[k] || (ab[k] = { px: a.px, who: a.who === 'sellers' ? 'sellers' : 'buyers', side: a.side === 'high' ? 'high' : 'low', vz: 0, dz: 0, n: 0, t: b.t });
        x.vz += num(a.vz) || 0; x.dz += num(a.dz) || 0; x.n += 1; x.t = b.t;
      });
    });
    var absorb = Object.keys(ab).map(function (k) { return ab[k]; }).sort(function (a, b) { return b.vz - a.vz || Math.abs(b.dz) - Math.abs(a.dz); }).slice(0, TOP)
      .map(function (x) { return Object.assign(x, { text: x.who + ' absorbed ' + (x.side === 'low' ? 'selling' : 'buying') + ' at ' + px(x.px),
        sub: lots(x.vz) + ' contracts at the level' + (x.n > 1 ? ', ' + x.n + ' times, last ' + x.t : ', ' + x.t) }); });
    // imbalance: the day's footprint per price cell, one side >= 2x the other, biggest net first
    var cells = {};
    bars.forEach(function (b) {
      (Array.isArray(b.cells) ? b.cells : []).forEach(function (c) {
        if (!Array.isArray(c) || num(c[0]) == null) return;
        var k = c[0].toFixed(2), x = cells[k] || (cells[k] = { px: c[0], buy: 0, sell: 0 });
        x.buy += num(c[1]) || 0; x.sell += num(c[2]) || 0;
      });
    });
    var bucket = num(strip.bucket) || 2;
    var cl = Object.keys(cells).map(function (k) { return cells[k]; }), big = Math.max.apply(null, cl.map(function (x) { return x.buy + x.sell; }).concat([0]));
    var imbal = cl   // a real level: one side >= 2x the other AND at least 15% of the busiest cell's volume (10 lots floor), not a 6-lot tail print
      .filter(function (x) { var mx = Math.max(x.buy, x.sell), mn = Math.min(x.buy, x.sell); return mx >= Math.max(10, IMB_MIN * big) && mx >= IMB_RATIO * Math.max(1, mn); })
      .sort(function (a, b) { return Math.abs(b.buy - b.sell) - Math.abs(a.buy - a.sell); }).slice(0, TOP)
      .map(function (x) {
        var buy = x.buy > x.sell, r = Math.max(x.buy, x.sell) / Math.max(1, Math.min(x.buy, x.sell));
        return { px: x.px, top: x.px + bucket, buy: x.buy, sell: x.sell, net: x.buy - x.sell, who: buy ? 'buyers' : 'sellers', ratio: Math.round(r * 10) / 10,
          text: (buy ? 'buyers' : 'sellers') + ' ' + (r >= 10 ? '10x+' : (Math.round(r * 10) / 10) + 'x') + ' at ' + px(x.px) + ' - ' + px(x.px + bucket),
          sub: 'net ' + signed(x.buy - x.sell) + ' (' + lots(x.buy) + ' bought, ' + lots(x.sell) + ' sold)' };
      });
    var share = vol ? cum / vol : 0, bought = vol ? Math.round((vol + cum) / 2 / vol * 100) : null;
    var who = Math.abs(share) < 0.02 ? 'Two-sided (nobody in control)' : cum > 0 ? 'Buyers led' : 'Sellers led';
    var isToday = strip.day === today;
    return { ok: true, day: strip.day || null, isToday: isToday, dayText: isToday ? 'Today' : dayWords(strip.day), delta: cum, deltaText: signed(cum), vol: vol,
      bought: bought, line: who + ': delta ' + signed(cum) + ' of ' + lots(vol) + ' lots' + (bought != null ? ' (' + bought + '% bought)' : '') + '.',
      pts: pts, hi: hi, lo: lo, first: bars[0].t, last: bars[bars.length - 1].t, absorb: absorb, imbal: imbal, n: bars.length };
  }

  // ------------------------------------------------------------------------------------------------ past days (of_days.json)
  function history(doc, flowDay) {
    var cols = isObj(doc) && Array.isArray(doc.cols) ? doc.cols : null, rows = isObj(doc) && Array.isArray(doc.days) ? doc.days : [];
    if (!cols) return { ok: false, rows: [] };
    var ix = {}; cols.forEach(function (c, i) { ix[c] = i; });
    var all = rows.filter(Array.isArray).map(function (r) { return { day: String(r[ix.day]), d: num(r[ix.d]), v: num(r[ix.v]), cvd: num(r[ix.cvd]) }; })
      .filter(function (r) { return /^\d{4}-\d{2}-\d{2}$/.test(r.day) && r.d != null; });
    if (!all.length) return { ok: false, rows: [] };
    var shown = all.slice(-HIST_N), up = shown.filter(function (r) { return r.d > 0; }).length;
    var run = 0;   // the CVD line of the shown days: running total of their daily deltas, from 0
    shown = shown.map(function (r) { run += r.d; return Object.assign({}, r, { cv: run, dayText: dayWords(r.day) }); });
    var last = shown[shown.length - 1];
    return { ok: true, rows: shown, n: shown.length, up: up, down: shown.length - up, first: shown[0].day, last: last.day,
      net: last.cv, netText: signed(last.cv), hasDay: !!(flowDay && all.some(function (r) { return r.day === flowDay; })),
      line: 'Last ' + shown.length + ' recorded days: ' + up + ' buyer-led, ' + (shown.length - up) + ' seller-led; CVD ' + signed(last.cv) + ' lots since ' + dayWords(shown[0].day) + '.' };
  }

  // ------------------------------------------------------------------------------------------------ the PC post + POSEIDON's Sim lane
  function pc(lite, nowS) {
    var t = isObj(lite) ? num(lite.t) || (isObj(lite.reporter) ? num(lite.reporter.t) : null) : null;
    if (!t) return { state: 'none', age: null, text: 'PC offline: no report yet', level: 'bad' };
    var age = Math.max(0, Math.floor(nowS - t)), at = RC && RC.ageText ? RC.ageText(age) : age + ' s ago';
    if (age > OLD_S) return { state: 'old', age: age, text: 'PC report old (' + at + ')', level: 'bad' };
    if (age > FRESH_S) return { state: 'stale', age: age, text: 'PC report ' + at, level: 'warn' };
    return { state: 'ok', age: age, text: 'PC live · ' + at, level: 'ok' };
  }
  function sim(lite, nowS) {
    var P = RC && RC.poseidon ? RC.poseidon(isObj(lite) ? lite : null, nowS) : null;
    var og = isObj(lite) ? (isObj(lite.ck) && isObj(lite.ck.og) ? lite.ck.og : isObj(lite.og) ? lite.og : null) : null;
    if (!P) return { reported: false, line: 'The Sim lane reader (ready_core.js) did not load.' };
    var pfBar = (P.bars || []).filter(function (b) { return b.id === 'pf'; })[0], tr = (P.bars || []).filter(function (b) { return b.id === 'trades'; })[0];
    var td = P.today, today = !td ? 'No Sim trade today yet.'
      : td.words ? 'Today: ' + td.words + '.'
        : 'Today (' + td.where + '): ' + td.n + ' closed' + (td.usd != null ? ', ' + RC.usd(td.usd, true) : td.R != null ? ', ' + (td.R >= 0 ? '+' : '') + (Math.round(td.R * 10) / 10) + 'R' : '') + (td.o ? ', ' + td.o + ' open' : '') + (td.sk ? ', ' + td.sk + ' skipped' : '') + '.';
    return { reported: !!P.reported, n: P.f, need: P.need, nText: P.f + ' of ' + P.need, fill: tr ? tr.fill : 0,
      pf: P.pf != null ? P.pf : null, pfText: P.reported ? (pfBar ? pfBar.text : '-') : 'not reported', pfTone: pfBar ? pfBar.tone : 'grey',
      net: P.net, netText: P.reported ? P.netText : 'not reported', status: P.status, statusWord: P.statusWord, today: today,
      run: og ? (num(og.run) === 1 ? 'runner alive' : 'runner not seen') : null, left: (P.left || []).slice(0, 2),
      line: P.reported ? 'POSEIDON Sim lane: ' + P.f + ' of ' + P.need + ' trades, PF ' + (pfBar ? pfBar.text : '-') + ', ' + P.netText + ' (Sim money).'
        : 'The PC has not sent POSEIDON\'s Sim lane numbers yet (status block "ck.og").' };
  }

  // ------------------------------------------------------------------------------------------------ chart geometry (pure)
  /** points [{v}] -> an SVG path in a w x h box (pad inside), the zero line's y and each point's x/y */
  function lineGeom(vals, w, h, pad) {
    var p = pad == null ? 6 : pad, n = vals.length;
    if (!n) return { d: '', zeroY: h / 2, pts: [] };
    var mx = Math.max.apply(null, vals.concat([0])), mn = Math.min.apply(null, vals.concat([0]));
    if (mx === mn) { mx += 1; mn -= 1; }
    var X = function (i) { return n === 1 ? w / 2 : p + i * (w - 2 * p) / (n - 1); }, Y = function (v) { return p + (mx - v) * (h - 2 * p) / (mx - mn); };
    var pts = vals.map(function (v, i) { return { x: Math.round(X(i) * 10) / 10, y: Math.round(Y(v) * 10) / 10 }; });
    return { d: pts.map(function (q, i) { return (i ? 'L' : 'M') + q.x + ' ' + q.y; }).join(''), zeroY: Math.round(Y(0) * 10) / 10, pts: pts, max: mx, min: mn };
  }
  /** daily delta bars [{d}] in a w x h box: {x, y, w, h, up} each, around the zero line */
  function barGeom(vals, w, h, pad) {
    var p = pad == null ? 4 : pad, n = vals.length, m = Math.max.apply(null, vals.map(Math.abs).concat([1]));
    var bw = (w - 2 * p) / Math.max(1, n), z = h / 2;
    return vals.map(function (v, i) {
      var bh = Math.max(1, Math.abs(v) / m * (h / 2 - p));
      return { x: Math.round((p + i * bw + bw * 0.12) * 10) / 10, w: Math.round(bw * 0.76 * 10) / 10, y: Math.round((v >= 0 ? z - bh : z) * 10) / 10, h: Math.round(bh * 10) / 10, up: v >= 0 };
    });
  }

  // ------------------------------------------------------------------------------------------------ the page
  function page(inp) {
    var I = inp || {}, nowS = num(I.now) || Date.now() / 1000;
    var F = flow(I.strip, nowS), H = history(I.days, F.day), P = pc(I.lite, nowS), S = sim(I.lite, nowS);
    var chip = F.ok ? (F.isToday ? { text: 'today', level: 'ok' } : { text: 'last recorded day · ' + dayWords(F.day), level: 'warn' }) : { text: 'no order-flow day yet', level: 'bad' };
    var note = !F.ok ? 'No order-flow day has reached the site yet. The PC records the ticks; the footprint shows here the night it is sent.'
      : F.isToday ? 'Today\'s RTH bars up to ' + F.last + ' ET.'
        : 'The footprint reaches the site each night, so during the session this is the last recorded day (' + dayWords(F.day) + ', ' + F.first + ' - ' + F.last + ' ET).';
    return { now: nowS, flow: F, hist: H, pc: P, sim: S, chip: chip, note: note };
  }

  var api = { page: page, flow: flow, history: history, pc: pc, sim: sim, lineGeom: lineGeom, barGeom: barGeom, signed: signed, lots: lots, px: px, dayWords: dayWords, IMB_RATIO: IMB_RATIO };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.OFLIVE = api;
})(typeof window !== 'undefined' ? window : null);
