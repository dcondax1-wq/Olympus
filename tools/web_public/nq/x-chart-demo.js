// DASH v5 lane "chart": the DEMO fixture for lab-chart.html?demo=1 ONLY (x-chart.js loads nothing from here unless ctx.demo).
// It builds a post in the PC's exact "le-bars" shape (tools/pc_report.py pack_bars) from a seeded random walk, plus the optional
// fields the chart can show when the PC sends them (vol = volume per bar, lv = prior day levels). Every screen that shows it says DEMO DATA.
(function () {
  'use strict';
  var NS = (window.NQX = window.NQX || {});
  var TF = 300, TICK = 0.25;
  function rng(seed) { var s = seed >>> 0; return function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  var F = null;
  function etHour(t) {
    try { F = F || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', hour: '2-digit', minute: '2-digit' });
      var p = F.formatToParts(new Date(t * 1000)), h = 0, m = 0;
      for (var i = 0; i < p.length; i++) { if (p[i].type === 'hour') h = +p[i].value % 24; if (p[i].type === 'minute') m = +p[i].value; }
      return h + m / 60; } catch (e) { return ((t / 3600) - 5 + 48) % 24; }
  }
  function post(nowS) {
    var r = rng(20261203), end = Math.floor(nowS / TF) * TF, start = end - 30 * 3600, bars = [], vols = [];
    var p = 21480, drift = 0;
    for (var t = start; t <= end; t += TF) {
      var h = etHour(t);
      if (h >= 17 && h < 18) continue;                                   // the CME's daily close
      if (h >= 4.0 && h < 4.67 && t > end - 20 * 3600) continue;         // a 40-minute FEED GAP (to show the marker)
      var vol = h >= 9.5 && h < 11 ? 3.2 : h >= 8 && h < 16 ? 2.1 : h >= 2 && h < 8 ? 1.3 : 0.8;
      drift = drift * 0.9 + (r() - 0.5) * 0.6;
      var o = p, c = o + (r() - 0.5) * 9 * vol + drift * 4;
      var hi = Math.max(o, c) + r() * 5 * vol, lo = Math.min(o, c) - r() * 5 * vol;
      bars.push([t, o, hi, lo, c]); vols.push(Math.round((400 + r() * 900) * vol * (h >= 9.5 && h < 9.75 ? 2.4 : 1)));
      p = c;
    }
    var q = function (x) { return Math.round(x / TICK); };
    var p0 = q(bars[0][1]), prev = p0, prevT = null, b = [], g = [];
    for (var i = 0; i < bars.length; i++) {
      var O = q(bars[i][1]), H = q(bars[i][2]), L = q(bars[i][3]), C = q(bars[i][4]);
      b.push(O - prev, Math.max(0, H - O), Math.max(0, O - L), C - O);
      if (prevT !== null && bars[i][0] !== prevT + TF) g.push([i, bars[i][0]]);
      prev = C; prevT = bars[i][0];
    }
    var un = function (i, k) { return Math.round(bars[i][k] / TICK) * TICK; }, n = bars.length;
    var hiAll = -1e9, loAll = 1e9; for (i = 0; i < Math.min(n, 120); i++) { hiAll = Math.max(hiAll, bars[i][2]); loAll = Math.min(loAll, bars[i][3]); }
    var e1 = n - 70, x1 = n - 58, e2 = n - 40, x2 = n - 33, e3 = n - 9;
    var ent3 = un(e3, 4);
    return {
      v: 1, kind: 'le-bars', src: 'demo', t: end + TF, rt: nowS, sym: 'NQ DEMO', tf: TF, tick: TICK, t0: bars[0][0], p0: p0, n: n, b: b, g: g.length ? g : undefined, f: 1,
      lv: { pdh: Math.round(hiAll / TICK) * TICK, pdl: Math.round(loAll / TICK) * TICK },
      ac: { z50k: ['Zlarior 50K', 'LIT', 'SIM'], atlas25f: ['ATLAS funded', 'ATLAS', 'SIM'] },
      open: [{ k: 'z50k', s: 1, q: 4, t: bars[e3][0] + 60, e: ent3, sl: ent3 - 22, tp: ent3 + 66, be: false }],
      closed: [
        { k: 'z50k', s: 1, q: 4, t: bars[e1][0] + 120, e: un(e1, 4), xt: bars[x1][0] + 200, x: un(x1, 4), usd: Math.round((un(x1, 4) - un(e1, 4)) * 4 * 2 - 3), r: Math.round(((un(x1, 4) - un(e1, 4)) / 20) * 10) / 10, why: 'TARGET' },
        { k: 'atlas25f', s: -1, q: 2, t: bars[e2][0] + 90, e: un(e2, 4), xt: bars[x2][0] + 150, x: un(x2, 4), usd: Math.round((un(e2, 4) - un(x2, 4)) * 2 * 2 - 2), r: Math.round(((un(e2, 4) - un(x2, 4)) / 20) * 10) / 10, why: 'STOP' },   // R = points / a 20-point stop (demo)
      ],
      vol: vols,   // volume per bar: the PC does not send it yet (asked for as post.vol); the demo shows what it would look like
    };
  }
  function ymd(t) { var d = new Date((t - 5 * 3600) * 1000); return d.getUTCFullYear() + '-' + ('0' + (d.getUTCMonth() + 1)).slice(-2) + '-' + ('0' + d.getUTCDate()).slice(-2); }
  function news(nowS) {
    return { events: [
      { date: ymd(nowS - 6 * 3600), time: '08:30', title: 'Jobless claims (demo)', impact: 'high' },
      { date: ymd(nowS - 6 * 3600), time: '10:00', title: 'ISM Services (demo)', impact: 'high' },
      { date: ymd(nowS + 86400), time: '08:30', title: 'Non-Farm Payrolls (demo)', impact: 'high' },
    ] };
  }
  NS.chartDemo = { post: post, news: news };
})();
