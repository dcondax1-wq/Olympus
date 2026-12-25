/* The river, pure maths (no DOM, no GL): the session as it was known at a moment, plans in words, the view. Tested by tests.js */
(function (root) {
  'use strict';
  var C = {};
  var clamp = C.clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var ss = C.ss = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  var mix = C.mix = function (a, b, f) { return a + (b - a) * f; };
  C.PRESS = 0.05;                       // bought minus sold, as a share of the volume, that counts as full pressure (fixed, no look-ahead)

  C.MAXSTOP = 80;                       // points, second_model.json sr_nyreclaim max_stop

  /* price inside a minute: open, near extreme, far extreme, close. The four prices are recorded; only the glide between them is drawn */
  function inMinute(m, f) {
    var up = m[4] >= m[1], P = [m[1], up ? m[3] : m[2], up ? m[2] : m[3], m[4]], k = clamp(f, 0, 1) * 3, i = Math.min(2, Math.floor(k)), g = k - i;
    var h = P[0], l = P[0]; for (var j = 1; j <= i; j++) { h = Math.max(h, P[j]); l = Math.min(l, P[j]); }
    var c = mix(P[i], P[i + 1], g * g * (3 - 2 * g));
    return { h: Math.max(h, c), l: Math.min(l, c), c: c, v: m[5] * clamp(f, 0, 1) };
  }
  /** the 5-minute bars known at T (the forming one from its minutes; its bought / sold arrive only when it closes) */
  C.barsAt = function (S, T) {
    var out = [], M = S.mins || [], i, b;
    for (i = 0; i < S.bars.length; i++) {
      b = S.bars[i];
      if (b.t + 300 <= T) { out.push(b); continue; }
      if (b.t >= T) break;
      var f = null;
      for (var j = Math.max(0, Math.floor((b.t - (M[0] ? M[0][0] : 0)) / 60) - 3); j < M.length; j++) {
        var m = M[j]; if (m[0] < b.t) continue; if (m[0] >= T || m[0] >= b.t + 300) break;
        var q = inMinute(m, (T - m[0]) / 60);
        if (!f) f = { t: b.t, o: m[1], h: q.h, l: q.l, c: q.c, v: q.v, d: null, cells: null, forming: true };
        else { f.h = Math.max(f.h, q.h); f.l = Math.min(f.l, q.l); f.c = q.c; f.v += q.v; }
      }
      if (f) out.push(f);
      break;
    }
    return out;
  };
  /** 5m -> 15m / 1h. Bought and sold add up only where they were recorded */
  C.group = function (bars, tf) {
    if (tf === 5) return bars;
    var w = tf * 60, out = [], g = null;
    bars.forEach(function (b) {
      var k = Math.floor(b.t / w) * w;
      if (!g || g.t !== k) { g = { t: k, o: b.o, h: b.h, l: b.l, c: b.c, v: 0, d: 0, cells: {}, vps: [], nod: false, forming: false }; out.push(g); }
      g.h = Math.max(g.h, b.h); g.l = Math.min(g.l, b.l); g.c = b.c; g.v += b.v; g.forming = !!b.forming;
      if (b.d == null) { if (!b.forming) g.nod = true; } else g.d += b.d;
      if (b.cells) b.cells.forEach(function (c) { var e = g.cells[c[0]] || (g.cells[c[0]] = [c[0], 0, 0]); e[1] += c[1]; e[2] += c[2]; });
      if (b.vp) g.vps.push(b.vp);
    });
    out.forEach(function (g) {
      g.cells = Object.keys(g.cells).map(function (k) { return g.cells[k]; }).sort(function (a, b) { return a[0] - b[0]; });
      if (!g.cells.length || g.nod) { g.d = null; if (!g.cells.length) g.cells = null; }
    });
    return out;
  };
  /** traded contracts by price inside a bar: [[price, vol, bought - sold | null]] */
  C.split = function (b) {
    if (b.cells) return b.cells.map(function (c) { return [c[0] + 1, c[1] + c[2], c[1] - c[2]]; });
    var a = b.vps || (b.vp ? [b.vp] : null); if (!a || !a.length) return null;
    var o = {}; a.forEach(function (vp) { vp[1].forEach(function (v, i) { var k = vp[0] + i * 4 + 2; o[k] = (o[k] || 0) + v; }); });
    return Object.keys(o).map(Number).sort(function (x, y) { return x - y; }).map(function (k) { return [k, o[k], null]; });
  };
  C.pressure = function (b) { return b.d == null || !b.v ? 0 : clamp(b.d / b.v / C.PRESS, -1, 1); };
  C.levelsAt = function (S, T) { return S.levels.filter(function (l) { return l.from <= T; }).map(function (l) { return { id: l.id, name: l.name, px: l.px, from: l.from, taken: l.taken != null && l.taken <= T ? l.taken : null }; }); };

  function atr(b) { var n = Math.min(14, b.length - 1), s = 0, i; for (i = b.length - n; i < b.length; i++) s += Math.max(b[i].h, b[i - 1].c) - Math.min(b[i].l, b[i - 1].c); return n > 0 ? s / n : 40; }
  C.atr = atr;
  /** every plan as it stood at T: state, prices (exact once known, `est` before), how near price is (0..1), words */
  C.plansAt = function (S, T, bars) {
    var last = bars.length ? bars[bars.length - 1].c : S.last, A = atr(bars), out = [];
    S.mock.forEach(function (m) {
      if (T < m.tOn) return;
      var lng = m.side === 'long', s = lng ? 1 : -1, p = { id: m.id, m: m, side: m.side, s: s, px: m.px, name: m.name, hist: m.hist, mins: m.mins, est: true, ready: true, swept: false };
      var e = m.est[0]; m.est.forEach(function (q) { if (q[0] <= T) e = q; });
      p.entry = e[1]; p.stop = e[2]; p.target = e[3]; p.ready = !!e[4];
      p.near = 1 - ss(0.35 * A, 2.6 * A, Math.abs(last - m.px)); p.gap = Math.abs(last - m.px);
      if (m.tSweep != null && T >= m.tSweep) {
        p.swept = true; p.near = 1;
        bars.forEach(function (b) { if (b.t + 300 > m.tSweep && (m.tBack == null || b.t < m.tBack)) { var x = lng ? b.l - 0.25 : b.h + 0.25; if (s * x < s * p.stop) p.stop = x; } });
        p.target = Math.round((p.entry + 2 * (p.entry - p.stop)) * 4) / 4;
      }
      if (Math.abs(p.entry - p.stop) > C.MAXSTOP) { p.wide = true; p.ready = false; }   // its rule: no trade with a stop this wide
      p.state = p.near > 0.5 && p.ready ? 'close' : 'waiting';
      if (m.tIn != null && T >= m.tIn) { p.state = 'on'; p.est = false; p.ready = true; p.wide = false; p.entry = m.entry; p.stop = m.stop; p.target = m.target; p.tIn = m.tIn; p.near = 1; p.prog = clamp((last - m.entry) / (m.target - m.entry), -1, 1); }
      if (T >= m.tEnd) { p.state = m.final; p.since = T - m.tEnd; p.tOut = m.tEnd; p.why = m.why; p.out = m.out; }
      p.risk = 2 * (Math.abs(p.entry - p.stop) + 0.25) + 1.9; p.win = 2 * Math.abs(p.target - p.entry) - 1.9;   // one micro, $1.90 costs, 1 tick on the stop
      out.push(p);
    });
    return out;
  };
  C.alive = function (p) { return p.state === 'waiting' || p.state === 'close' || p.state === 'on'; };
  /** how much a plan still shows (a finished one resolves, then goes) */
  C.show = function (p) { return C.alive(p) ? 1 : p.state === 'cancelled' ? 1 - ss(0, 420, p.since) : 1 - ss(1500, 2700, p.since); };
  /** the plan to put first: the one that is on, just finished, swept, then the nearest that its rules allow */
  C.pick = function (P) {
    var best = null, bs = -1;
    P.forEach(function (p) { var v = C.show(p); if (v <= 0.02) return; var q = p.state === 'on' ? 9 : p.state === 'won' || p.state === 'lost' ? 6 * v : p.state === 'cancelled' ? 0.4 * v * (p.swept ? 1 : 0.2) : (p.ready ? 1 : 0.3) + 2 * p.near + (p.swept ? 2 : 0) + 1 / (1 + p.gap); if (q > bs) { bs = q; best = p; } });
    return best;
  };
  /** share of the water that reaches the goal: counted trades only. Under 10 there is nothing to count: null */
  C.odds = function (h) { return h && h.n >= 10 ? h.won / h.n : null; };

  var f0 = C.f0 = function (x) { return Math.round(x).toLocaleString('en-US'); };
  C.f2 = function (x) { return x.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  C.px = function (x) { return x % 1 ? C.f2(x) : f0(x); };
  C.tick = function (x) { return Math.round(x * 4) / 4; };
  C.hm = function (t) { var m = Math.floor(t / 60) % 1440, h = Math.floor(m / 60); return (h % 12 || 12) + ':' + ('0' + m % 60).slice(-2) + (h < 12 ? ' AM' : ' PM'); };
  C.histWords = function (h) { return !h ? 'No trade of this kind since 2021: no odds to show.' : h.n < 10 ? 'Only ' + h.n + ' trade' + (h.n > 1 ? 's' : '') + ' like this since ' + h.since + ': too few for odds.' : 'Won ' + h.won + ' of ' + h.n + ' since ' + h.since + ': ' + (h.avgR > 0.05 ? 'made money' : h.avgR < -0.05 ? 'lost money' : 'about break-even') + ' after costs.'; };
  /** the plan in plain words: [headline, sentence] */
  C.words = function (p) {
    var L = p.s > 0, lv = C.px(p.px), buy = L ? 'buy' : 'sell', dips = L ? 'dips under ' : 'pushes over ', back = L ? 'above' : 'below', un = L ? 'under' : 'over';
    var money = 'Risk ' + (p.est ? 'about ' : '') + '$' + f0(p.risk) + ', goal ' + (p.est ? 'about ' : '') + '$' + f0(p.win) + ' on one micro.';
    if (p.state === 'on') return [p.name, 'NQ closed back ' + back + ' ' + lv + '. ATLAS would ' + buy + ' ' + C.px(p.entry) + '. ' + money];
    if (p.state === 'won') return [p.name, 'Goal reached at ' + C.px(p.target) + '. This mock-up made $' + f0(p.win) + ' on one micro.'];
    if (p.state === 'lost') return [p.name, 'Stop hit at ' + C.px(p.stop) + '. This mock-up lost $' + f0(p.risk) + ' on one micro.'];
    if (p.state === 'cancelled') return [p.name, 'No trade here. ' + p.why + '.'];
    if (p.wide) return [p.name, (p.swept ? 'NQ is ' + un + ' ' + lv + '. ' : 'ATLAS watches ' + lv + '. ') + 'The stop would be wider than its ' + C.MAXSTOP + ' point limit, so it would skip a trade here.'];
    if (p.swept && !p.ready) return [p.name, 'NQ is ' + un + ' ' + lv + ', but no small swing was taken on the way. ATLAS would skip this one.'];
    if (p.swept) return [p.name, 'NQ is ' + un + ' ' + lv + '. If a strong 5-minute bar closes back ' + back + ', ATLAS would ' + buy + ' near ' + f0(p.entry) + '. ' + money];
    if (!p.ready) return [p.name, 'ATLAS watches ' + lv + '. Its rules first need a small swing ' + (L ? 'low just above' : 'high just below') + ' it.'];
    return [p.name, 'If NQ ' + dips + lv + ' and closes back ' + back + ', ATLAS would ' + buy + ' near ' + f0(p.entry) + '. ' + money];
  };
  C.stateWord = function (p) { if (p.swept && !p.ready && C.alive(p)) return 'No trade'; return { waiting: 'Waiting', close: p.swept ? 'Swept' : 'Near', on: 'On', won: 'Won', lost: 'Lost', cancelled: 'No trade' }[p.state]; };

  /* ---- view: x(t), y(p) in CSS px on the flat plane; lean() is the camera (0 = straight down = exact) */
  C.View = function () { this.W = 402; this.H = 874; this.tRef = 0; this.ax = 0; this.kx = 0.03; this.pRef = 0; this.yRef = 0; this.ky = 1; this.lean = 0; };
  C.View.prototype.x = function (t) { return this.ax + (t - this.tRef) * this.kx; };
  C.View.prototype.y = function (p) { return this.yRef - (p - this.pRef) * this.ky; };
  C.View.prototype.t = function (x) { return this.tRef + (x - this.ax) / this.kx; };
  C.View.prototype.p = function (y) { return this.pRef + (this.yRef - y) / this.ky; };
  C.LEAN = 0.86;
  C.View.prototype.to = function (x, y) {
    if (!this.lean) return [x, y];
    var a = this.lean * C.LEAN, cx = this.W / 2, cy = this.H * 0.55, D = this.H * 1.25, X = x - cx, Y = y - cy, w = Math.max(0.05, 1 - Y * Math.sin(a) / D);
    return [cx + X / w, cy + Y * Math.cos(a) / w, 1 / w];
  };
  C.View.prototype.from = function (x, y) {
    if (!this.lean) return [x, y];
    var a = this.lean * C.LEAN, cx = this.W / 2, cy = this.H * 0.55, D = this.H * 1.25, yy = y - cy, Y = yy / (Math.cos(a) + yy * Math.sin(a) / D), w = 1 - Y * Math.sin(a) / D;
    return [cx + (x - cx) * w, cy + Y];
  };
  /** the river's edges at time t (same easing as the shader): exact high and low at every bar's middle */
  C.edge = function (bars, tfs, t) {
    var x = (t - bars[0].t) / tfs - 0.5, i = clamp(Math.floor(x), 0, bars.length - 1), j = Math.min(bars.length - 1, i + 1), f = clamp(x - i, 0, 1); f = f * f * (3 - 2 * f);
    return { lo: mix(bars[i].l, bars[j].l, f), hi: mix(bars[i].h, bars[j].h, f) };
  };
  C.niceStep = function (raw) { var p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; };
  root.RiverCore = C; if (typeof module !== 'undefined') module.exports = C;
})(typeof window !== 'undefined' ? window : globalThis);
