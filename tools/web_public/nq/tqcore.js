// QUANT TERMINAL core (night-1221-quantview): the numbers behind nq/terminal.html. Pure functions, no DOM, no network, no storage.
// Classic script (window.TQ) and a CommonJS module for node tests (tests/test_quant_terminal.py).
//   parseStrip(j)            the footprint file (of_strip.json, or the PC's /api/live/footprint: same shape) -> {day, tick, bucket, bars}
//                            bar = {t (New York wall time as unix s), hm, o, h, l, c, v, d, big, cells [[cellLow, buy, sell]], abs}
//   fromOhlc(rows)           [[t, o, h, l, c]] (PC state bars, wall time) -> bars without cells (candles only)
//   aggregate(bars, min)     5m -> 15m / 60m (cells merged per price)
//   vwap(bars)               session VWAP + 1 / 2 sd per bar from the cell volumes
//   profile(bars, bucket)    volume at price, VPOC, value area (70 %) high / low
//   cvd(bars)                running delta
//   imbalances(cells, b)     diagonal bid x ask imbalances (3:1, >= 8 lots) and stacks of 3+
//   rebuild(bar, seed)       REPLAY ONLY: the bar's recorded volume at each 2-pt cell split into prints along the bar's path
//                            (size per price is real; the order and the time inside the 5 minutes are rebuilt, and the page says so)
//   partial(bar, prints, k)  the bar as it stood after its first k rebuilt prints
//   botLine(lite, etNow)     the bots' state in plain words: no $ amounts, no account names, no ids
//   clean(text)              the same scrub for any line shown on the public page
// Never invents market data: no depth = no book columns, no 1-minute data = no 1m button.
(function (root) {
  'use strict';
  var isObj = function (x) { return !!x && typeof x === 'object' && !Array.isArray(x); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : (typeof v === 'string' && v.trim() !== '' && isFinite(+v) ? +v : null); };
  var HM = /^(\d{1,2}):(\d{2})$/;

  function wall(day, hm) {
    var d = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(day || '')), m = HM.exec(String(hm || ''));
    if (!d || !m) return null;
    return Date.UTC(+d[1], +d[2] - 1, +d[3], +m[1], +m[2]) / 1000;
  }
  function hmOf(t) { var x = new Date(t * 1000); return ('0' + x.getUTCHours()).slice(-2) + ':' + ('0' + x.getUTCMinutes()).slice(-2); }
  function hmsOf(t) { var x = new Date(Math.floor(t) * 1000); return hmOf(t) + ':' + ('0' + x.getUTCSeconds()).slice(-2); }

  // ------------------------------------------------------------------ the footprint file
  function parseStrip(j) {
    if (!isObj(j)) return null;
    var tick = num(j.tick) || 0.25, bucket = num(j.bucket) || 2, day = String(j.day || ''), out = [];
    arr(j.bars).forEach(function (b) {
      if (!isObj(b)) return;
      var t = wall(day, b.t), o = num(b.o), h = num(b.h), l = num(b.l), c = num(b.c);
      if (t == null || [o, h, l, c].some(function (v) { return v == null; }) || h < l) return;
      var cells = [];
      arr(b.cells).forEach(function (r) {
        if (!Array.isArray(r) || r.length < 3) return;
        var px = num(r[0]), by = num(r[1]), sl = num(r[2]);
        if (px == null || by == null || sl == null || by < 0 || sl < 0) return;
        cells.push([px, Math.round(by), Math.round(sl)]);
      });
      cells.sort(function (a, z) { return a[0] - z[0]; });
      var v = num(b.v), d = num(b.d);
      if (v == null) v = cells.reduce(function (s, r) { return s + r[1] + r[2]; }, 0);
      if (d == null) d = cells.reduce(function (s, r) { return s + r[1] - r[2]; }, 0);
      out.push({ t: t, hm: hmOf(t), o: o, h: h, l: l, c: c, v: v, d: d, big: num(b.big) || 0, cells: cells,
        abs: arr(b.abs).filter(isObj).map(function (a) { return { side: a.side === 'high' ? 'high' : 'low', who: a.who === 'sellers' ? 'sellers' : 'buyers', px: num(a.px), vz: num(a.vz), dz: num(a.dz) }; }) });
    });
    out.sort(function (a, z) { return a.t - z.t; });
    var asof = num(j.asof);
    return { day: day, tick: tick, bucket: bucket, bars: out, live: j.live === true, asof: asof };
  }
  function fromOhlc(rows) {
    var out = [];
    arr(rows).forEach(function (r) {
      if (!Array.isArray(r) || r.length < 5) return;
      var v = r.slice(0, 5).map(num);
      if (v.some(function (x) { return x == null; }) || v[2] < v[3]) return;
      out.push({ t: v[0], hm: hmOf(v[0]), o: v[1], h: v[2], l: v[3], c: v[4], v: 0, d: 0, big: 0, cells: [], abs: [] });
    });
    out.sort(function (a, z) { return a.t - z.t; });
    return out;
  }
  /** candles from one source + cells from the footprint where both have the bar (same wall-time start) */
  function mergeCells(ohlc, fp) {
    var by = {};
    arr(fp).forEach(function (b) { by[b.t] = b; });
    var out = arr(ohlc).map(function (b) { return by[b.t] ? by[b.t] : b; });
    var have = {}; out.forEach(function (b) { have[b.t] = 1; });
    arr(fp).forEach(function (b) { if (!have[b.t]) out.push(b); });
    out.sort(function (a, z) { return a.t - z.t; });
    return out;
  }

  // ------------------------------------------------------------------ time frames
  function aggregate(bars, min) {
    var step = (min || 5) * 60, out = [], cur = null, cm = null;
    arr(bars).forEach(function (b) {
      var k = Math.floor(b.t / step) * step;
      if (!cur || cur.t !== k) {
        if (cur) { cur.cells = Object.keys(cm).map(function (p) { return cm[p]; }).sort(function (a, z) { return a[0] - z[0]; }); out.push(cur); }
        cur = { t: k, hm: hmOf(k), o: b.o, h: b.h, l: b.l, c: b.c, v: 0, d: 0, big: 0, cells: [], abs: [] }; cm = {};
      }
      cur.h = Math.max(cur.h, b.h); cur.l = Math.min(cur.l, b.l); cur.c = b.c;
      cur.v += b.v || 0; cur.d += b.d || 0; cur.big += b.big || 0;
      cur.abs = cur.abs.concat(b.abs || []);
      (b.cells || []).forEach(function (r) { var m = cm[r[0]]; if (m) { m[1] += r[1]; m[2] += r[2]; } else cm[r[0]] = [r[0], r[1], r[2]]; });
    });
    if (cur) { cur.cells = Object.keys(cm).map(function (p) { return cm[p]; }).sort(function (a, z) { return a[0] - z[0]; }); out.push(cur); }
    return out;
  }

  // ------------------------------------------------------------------ studies
  /** session VWAP from the cell volumes (each cell at its middle); bars without cells use their typical price x volume, else carry */
  function vwap(bars, bucket) {
    var half = (bucket || 2) / 2, sv = 0, spv = 0, sp2v = 0, out = [];
    arr(bars).forEach(function (b) {
      if (b.cells && b.cells.length) b.cells.forEach(function (r) { var v = r[1] + r[2], p = r[0] + half; sv += v; spv += p * v; sp2v += p * p * v; });
      else if (b.v > 0) { var p = (b.h + b.l + b.c) / 3; sv += b.v; spv += p * b.v; sp2v += p * p * b.v; }
      if (sv > 0) { var m = spv / sv, va = Math.max(0, sp2v / sv - m * m); out.push({ t: b.t, vw: m, sd: Math.sqrt(va) }); } else out.push(null);
    });
    return out;
  }
  function profile(bars, bucket) {
    var m = {}, tot = 0;
    arr(bars).forEach(function (b) { (b.cells || []).forEach(function (r) { var x = m[r[0]] || (m[r[0]] = [r[0], 0, 0]); x[1] += r[1]; x[2] += r[2]; tot += r[1] + r[2]; }); });
    var rows = Object.keys(m).map(function (k) { return m[k]; }).sort(function (a, z) { return a[0] - z[0]; });
    if (!rows.length) return { rows: [], tot: 0, max: 0, poc: null, vah: null, val: null, bucket: bucket || 2 };
    var pi = 0, max = 0;
    rows.forEach(function (r, i) { var v = r[1] + r[2]; if (v > max) { max = v; pi = i; } });
    var lo = pi, hi = pi, acc = rows[pi][1] + rows[pi][2], need = tot * 0.7;
    while (acc < need && (lo > 0 || hi < rows.length - 1)) {
      var up = hi < rows.length - 1 ? rows[hi + 1][1] + rows[hi + 1][2] : -1, dn = lo > 0 ? rows[lo - 1][1] + rows[lo - 1][2] : -1;
      if (up >= dn) { hi++; acc += up; } else { lo--; acc += dn; }
    }
    var bk = bucket || 2;
    return { rows: rows, tot: tot, max: max, poc: rows[pi][0] + bk / 2, vah: rows[hi][0] + bk, val: rows[lo][0], bucket: bk };
  }
  function cvd(bars) { var s = 0; return arr(bars).map(function (b) { s += b.d || 0; return s; }); }
  /** diagonal imbalance: buyers at a price vs sellers one cell lower (and the mirror), ratio >= R and >= MIN lots; stacks = 3+ in a row */
  function imbalances(cells, bucket, R, MIN) {
    R = R || 3; MIN = MIN || 8; var bk = bucket || 2, by = {}, buy = {}, sell = {};
    arr(cells).forEach(function (r) { by[r[0]] = r; });
    arr(cells).forEach(function (r) {
      var below = by[r[0] - bk], above = by[r[0] + bk];
      var sb = below ? below[2] : 0, ba = above ? above[1] : 0;
      if (r[1] >= MIN && r[1] >= R * Math.max(1, sb)) buy[r[0]] = 1;
      if (r[2] >= MIN && r[2] >= R * Math.max(1, ba)) sell[r[0]] = 1;
    });
    function stacks(set) {
      var ks = Object.keys(set).map(Number).sort(function (a, z) { return a - z; }), out = [], run = [];
      ks.forEach(function (p) { if (run.length && Math.abs(p - run[run.length - 1] - bk) > 1e-9) { if (run.length >= 3) out.push([run[0], run[run.length - 1] + bk]); run = []; } run.push(p); });
      if (run.length >= 3) out.push([run[0], run[run.length - 1] + bk]);
      return out;
    }
    return { buy: buy, sell: sell, buyStacks: stacks(buy), sellStacks: stacks(sell) };
  }

  // ------------------------------------------------------------------ replay: rebuilt prints
  function rng(seed) { var s = (seed >>> 0) || 1; return function () { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
  /** the bar's path: a down bar tops first, an up bar bottoms first (o -> h -> l -> c or o -> l -> h -> c) */
  function path(b) { return b.c < b.o ? [b.o, b.h, b.l, b.c] : [b.o, b.l, b.h, b.c]; }
  /** the fractions (0..1) of the bar at which its path passes price p */
  function crossings(pts, p) {
    var len = [], tot = 0, i;
    for (i = 0; i < 3; i++) { len.push(Math.abs(pts[i + 1] - pts[i]) + 1e-9); tot += len[i]; }
    var out = [], at = 0;
    for (i = 0; i < 3; i++) {
      var a = pts[i], z = pts[i + 1];
      if ((p >= Math.min(a, z) - 1e-9) && (p <= Math.max(a, z) + 1e-9)) out.push((at + len[i] * (Math.abs(p - a) / len[i])) / tot);
      at += len[i];
    }
    return out.length ? out : [0.5];
  }
  function rebuild(b, seed, tick, bucket) {
    tick = tick || 0.25; bucket = bucket || 2;
    var R = rng(seed || Math.round(b.t)), pts = path(b), out = [], tot = b.cells.reduce(function (s, r) { return s + r[1] + r[2]; }, 0);
    var mean = Math.max(2, tot / 420), nT = Math.round(bucket / tick);
    function sizes(v) {
      var s = [], left = v;
      while (left > 0) {
        var u = R(), z = u < 0.62 ? 1 + Math.floor(R() * mean * 0.6) : u < 0.95 ? Math.ceil(mean * (0.8 + R() * 1.6)) : Math.ceil(mean * (4 + R() * 8));
        z = Math.max(1, Math.min(left, z)); s.push(z); left -= z;
      }
      return s;
    }
    b.cells.forEach(function (r) {
      var lo = Math.max(r[0], b.l), hi = Math.min(r[0] + bucket - tick, b.h);
      if (hi < lo) { lo = Math.min(Math.max(r[0], b.l), b.h); hi = lo; }
      var xs = crossings(pts, (lo + hi) / 2);
      [[r[1], 1], [r[2], -1]].forEach(function (pair) {
        sizes(pair[0]).forEach(function (z) {
          var px = lo + Math.floor(R() * (Math.round((hi - lo) / tick) + 1)) * tick;
          var f = xs[Math.floor(R() * xs.length)] + (R() - 0.5) * 0.06;
          out.push({ f: Math.min(0.999, Math.max(0.001, f)), px: Math.min(b.h, Math.max(b.l, Math.round(px / tick) * tick)), z: z, s: pair[1] });
        });
      });
    });
    out.sort(function (a, z) { return a.f - z.f; });
    // the open and the close are the bar's own: first print at the open, last at the close
    if (out.length > 3) {
      out[0].px = b.o; out[out.length - 1].px = b.c;
      // the recorded high and low are printed once each, at the inner print nearest to them
      var hi = 1, lo = 1;
      for (var i = 1; i < out.length - 1; i++) { if (out[i].px > out[hi].px) hi = i; if (out[i].px < out[lo].px) lo = i; }
      out[hi].px = b.h; if (lo !== hi) out[lo].px = b.l;
    }
    return out;
  }
  /** the bar after its first k prints (o / h / l / c / v / d / cells from those prints, in the recorded 2-pt cells) */
  function partial(b, prints, k, bucket) {
    bucket = bucket || 2;
    var cm = {}, o = b.o, h = b.o, l = b.o, c = b.o, v = 0, d = 0, big = 0;
    for (var i = 0; i < k && i < prints.length; i++) {
      var p = prints[i], key = Math.floor(p.px / bucket + 1e-9) * bucket, x = cm[key] || (cm[key] = [key, 0, 0]);
      if (p.s > 0) x[1] += p.z; else x[2] += p.z;
      h = Math.max(h, p.px); l = Math.min(l, p.px); c = p.px; v += p.z; d += p.s * p.z; if (p.z >= 20) big += p.s * p.z;
    }
    return { t: b.t, hm: b.hm, o: o, h: h, l: l, c: c, v: v, d: d, big: big, cells: Object.keys(cm).map(function (q) { return cm[q]; }).sort(function (a, z) { return a[0] - z[0]; }), abs: [], forming: true };
  }

  // ------------------------------------------------------------------ words
  var NAMES = /\b(zlarior(?:\s+\d+k(?:\s*#\d+)?)?|builder\s*\d+k|mffu|apex|topstep|tradeify)\b/gi;
  function clean(text, n) {
    return String(text == null ? '' : text)
      .replace(/[-+]?\$\s?[\d,]+(?:\.\d+)?k?/gi, '')            // no dollar amounts
      .replace(/\b(?:acct|account|id)[\s#:=]*[A-Za-z0-9_-]{4,}\b/gi, '') // no account ids
      .replace(/\b[A-Z]{2,}[A-Z0-9]*\d{5,}\b/g, '')            // id-shaped tokens (letters + long digits)
      .replace(NAMES, function (m) { return /^zlarior/i.test(m) ? 'LIT' : ''; })
      .replace(/[<>]/g, '').replace(/\(\s*\)/g, '').replace(/\s+([,.;:])/g, '$1').replace(/\s{2,}/g, ' ').trim().slice(0, n || 160);
  }
  /** what the bots wait for, from the PC's public status post (board.lit / board.atlas: arm + wait), scrubbed */
  function botLine(lite, etMin) {
    var L = isObj(lite) ? lite : {}, B = isObj(L.board) ? L.board : L, lit = isObj(B.lit) ? B.lit : {}, atl = isObj(B.atlas) ? B.atlas : {};
    var arm = arr(lit.arm).filter(function (x) { return isObj(x) && x.trig; })[0];
    if (arm) return { src: 'pc', text: 'LIT armed ' + (/short/i.test(arm.side) ? 'short' : 'long') + ': ' + clean(arm.trig, 140) };
    var w = clean(lit.wait, 150);
    if (w) return { src: 'pc', text: 'LIT: ' + w };
    var aw = clean(atl.wait, 150);
    if (aw) return { src: 'pc', text: 'ATLAS: ' + aw };
    return { src: 'clock', text: clockLine(etMin) };
  }
  /** the schedule in plain words from the New York clock (minutes after midnight; dow 0 = Sunday) */
  function clockLine(etMin, dow) {
    var m = num(etMin); if (m == null) return 'Bot state unknown';
    if (dow === 6 || (dow === 0 && m < 18 * 60) || (dow === 5 && m >= 17 * 60)) return 'Market closed for the weekend. It opens Sunday at 6:00 PM ET';
    if (m >= 16 * 60 + 10 && m < 18 * 60) return 'Bots flat after the close; Asia range starts at 18:00 ET';
    if (m >= 18 * 60 || m < 120) return 'Building the Asia range; LIT waits for a London sweep, entries from 02:00 ET';
    if (m < 5 * 60) return 'London session: LIT watches the Asia and prior-day highs / lows for a sweep';
    if (m < 9 * 60 + 30) return 'London range set; LIT waits for a sweep and a shift, entries until 15:30 ET';
    if (m < 15 * 60 + 30) return 'New York session: LIT and ATLAS watch the levels; new entries until 15:30 ET';
    return 'Last half hour: no new LIT entries, bots flatten by 15:55 ET';
  }

  function levels(room) {
    var R = isObj(room) ? room : {};
    return arr(R.levels).filter(function (l) { return isObj(l) && num(l.px) != null; }).map(function (l) {
      return { k: String(l.name || '').slice(0, 8), label: clean(l.label, 30), px: num(l.px), side: l.side === 'low' ? 'low' : 'high', read: clean(l.read, 24), t: HM.test(String(l.t || '')) ? String(l.t) : null };
    });
  }
  function econ(cal, day) {
    return arr(isObj(cal) ? cal.events : null).filter(function (e) { return isObj(e) && e.date >= day; }).slice(0, 12).map(function (e) {
      return { date: String(e.date), time: HM.test(String(e.time || '')) ? String(e.time) : '', title: clean(e.title, 60), impact: e.impact === 'high' ? 'high' : e.impact === 'medium' ? 'medium' : 'low' };
    });
  }
  /** the newest S&P 500 dealer-gamma close (nq/hubs/gamma.json: {last: {date, gex $bn}}) as a figure like "+5.1bn" with its day, or null */
  function gamma(hub) {
    var l = isObj(hub) && isObj(hub.last) ? hub.last : null, v = l ? num(l.gex) : null;
    if (v == null || !/^\d{4}-\d{2}-\d{2}$/.test(String(l.date || ''))) return null;
    return { value: (v < 0 ? '−' : '+') + Math.abs(v).toFixed(1) + 'bn', neg: v < 0, day: String(l.date), read: v < 0 ? 'Dealers make moves bigger' : 'Dealers calm the moves' };
  }
  /** the prices NQ most often reaches next (nq/hubs/liquidity.json), nearest first: two above and two below, each at least 25 points away */
  function pulls(hub) {
    var L = arr(isObj(hub) ? hub.levels : null).filter(function (l) { return isObj(l) && num(l.price) != null && num(l.p_touch) != null && Math.abs(+l.dist) >= 25; })
      .map(function (l) { return { px: +l.price, p: +l.p_touch, above: l.side === 'above', name: clean(l.name, 80), d: Math.abs(+l.dist) }; }).sort(function (a, b) { return a.d - b.d; });
    return L.filter(function (l) { return l.above; }).slice(0, 2).reverse().concat(L.filter(function (l) { return !l.above; }).slice(0, 2));
  }
  function daysApart(a, b) { var x = wall(a, '12:00'), y = wall(b, '12:00'); return x == null || y == null ? Infinity : Math.round(Math.abs(y - x) / 86400); }

  function fmt(p, dp) { if (p == null || !isFinite(p)) return '–'; var s = (+p).toFixed(dp == null ? 2 : dp), i = s.indexOf('.'), a = i < 0 ? s : s.slice(0, i); return a.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (i < 0 ? '' : s.slice(i)); }
  function kfmt(v) { var a = Math.abs(v); return a >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : a >= 1e4 ? (v / 1e3).toFixed(1) + 'k' : String(Math.round(v)); }
  function signed(v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + kfmt(Math.abs(v)); }

  var API = { parseStrip: parseStrip, fromOhlc: fromOhlc, mergeCells: mergeCells, aggregate: aggregate, vwap: vwap, profile: profile, cvd: cvd,
    imbalances: imbalances, rebuild: rebuild, partial: partial, path: path, clean: clean, botLine: botLine, clockLine: clockLine, levels: levels,
    econ: econ, gamma: gamma, pulls: pulls, daysApart: daysApart, fmt: fmt, kfmt: kfmt, signed: signed, wall: wall, hmOf: hmOf, hmsOf: hmsOf };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  root.TQ = API;
})(typeof window !== 'undefined' ? window : globalThis);
