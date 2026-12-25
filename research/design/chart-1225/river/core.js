/* The river, pure maths (no DOM, no GL): the session as it was known at a moment, plans in words, the view. Tested by tests.js */
(function (root) {
  'use strict';
  var C = {};
  var clamp = C.clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var ss = C.ss = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  var mix = C.mix = function (a, b, f) { return a + (b - a) * f; };
  C.PRESS = 0.05;                       // bought minus sold, as a share of the volume, that counts as full pressure (fixed, no look-ahead)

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
  var cap = function (t) { return t.charAt(0).toUpperCase() + t.slice(1); };
  /** every plan as the shared planner (planner_core.js) knew it at T: state, prices, how near price is (0..1) */
  C.plansAt = function (S, T, bars, PL, next) {
    var last = bars.length ? bars[bars.length - 1].c : S.last, A = atr(bars), off = S.off, L = next ? PL.next().mock : PL.day(S.day, T + off);
    return (L || []).filter(function (m) { return m.entry != null && m.stop != null && m.target != null; }).map(function (m) {
      var s = m.side === 'long' ? 1 : -1, p = { id: m.id, m: m, kind: m.kind, side: m.side, s: s, px: m.px, name: cap(m.level), hist: m.hist, est: m.about, swept: /swept|signal/.test(m.code), state: m.state, code: m.code, entry: m.entry, stop: m.stop, target: m.target, risk: m.risk, win: m.win, usd: m.usd, next: !!next };
      p.ready = m.code !== 'deep' && m.code !== 'nogoal'; p.gap = Math.abs(last - m.px); p.near = Math.max(1 - ss(0.35 * A, 2.6 * A, p.gap), m.state === 'close' ? 0.7 : m.state === 'on' ? 1 : next ? 0.45 : 0);
      var fb = bars[bars.length - 1]; if (!next && fb && fb.forming && /^sr\.(wait|near)$/.test(m.code) && s * ((s > 0 ? fb.l : fb.h) - m.px) < 0) { p.through = p.swept = true; p.near = 1; }   // inside the bar: price is through, the bar has not closed
      if (m.tOn != null) p.tIn = m.tOn - 1 - off;
      if (m.tEnd != null) { p.tOut = m.tEnd - off; p.since = T - p.tOut; }
      return p;
    });
  };
  /** the moments of a day where something happens: [from, to, a trade?] */
  C.moments = function (S, PL) {
    return ((PL.doc.days[S.day] || {}).mock || []).filter(function (m) { return m.kind === 'sr' && m.steps.some(function (z) { return z.s === 'on' || z.c === 'sr.swept'; }); }).map(function (m) {
      var g = function (f) { var z = m.steps.filter(f)[0]; return z ? z.t - S.off : null; }, on = g(function (z) { return z.s === 'on'; }), sw = g(function (z) { return z.c === 'sr.swept'; });
      var lv = S.levels.filter(function (l) { return l.px === m.px && l.taken != null; })[0]; if (lv && (sw == null || lv.taken < sw)) sw = lv.taken;
      return { id: m.id, tSweep: sw, tIn: on == null ? null : on - 1, tEnd: m.steps[m.steps.length - 1].t - S.off }; });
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
  C.histWords = function (h) { return !h ? 'No past trades to count.' : h.n < 10 ? 'Only ' + h.n + ' past trades: too few for odds.' : 'Won ' + h.won + ' of ' + h.n + ' since ' + String(h.since).slice(0, 4) + ', ' + (Math.abs(h.avg) < 3 ? 'about break-even' : (h.avg > 0 ? '+$' : '-$') + f0(Math.abs(h.avg)) + ' a trade') + ' after costs.'; };
  C.KIND = { sr: 'turn-back', macd: 'fading push', ema: 'pullback' };
  /** [headline, sentence]: the planner's own words */
  C.words = function (p) { return [p.name + ', ' + C.KIND[p.kind], p.through ? 'NQ just went ' + (p.s > 0 ? 'under ' : 'over ') + C.px(p.px) + '. ATLAS waits: only a 5-minute bar that closes back ' + (p.s > 0 ? 'above' : 'below') + ' it counts.' : p.m.when]; };
  C.stateWord = function (p) { return p.next ? 'Next session' : !p.ready && C.alive(p) ? 'Skips' : { waiting: 'Waiting', close: p.swept ? 'Swept' : 'Near', on: 'On', won: 'Won', lost: 'Lost', cancelled: 'No trade' }[p.state]; };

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
