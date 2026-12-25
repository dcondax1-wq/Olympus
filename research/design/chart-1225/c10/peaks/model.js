/* The mountain range, part 1: the numbers. No drawing, no page. Times are New York wall time as unix seconds; "u" = bars since the start. */
(function (G) {
  'use strict';
  const STEP = 300, ROW = 2, HALF = 9, FADE = Math.pow(0.5, 1 / HALF);        // the land halves every 9 bars (45 minutes)
  const cap = s => s[0].toUpperCase() + s.slice(1), clamp = (x, a, b) => x < a ? a : x > b ? b : x;
  class Day {
    constructor(raw, planner) {
      if (raw.bars && raw.t0 == null) raw = { ...raw, t0: raw.bars[0].t };
      this.feed = raw.bars ? raw : null; this.ms = raw.bars ? STEP : 60;                                    // the smallest bar there is: a minute, or the feed's own 5
      Object.assign(this, { day: raw.day, t0: raw.t0, off: raw.off || 0, news: raw.news || [], unit: raw.unit || 'NQ', PL: planner });
      this.cap = this.unit === 'NQ' && raw.bars ? 1300 : 5200;                                              // one height for every day of a kind (MNQ trades several times NQ's contracts)
      this.levels = raw.levels.map(l => ({ ...l, from: l.from ?? raw.t0, side: l.side || 'above', past: !!l.past }));
      const p = v => raw.base + v / 4;
      this.min = raw.mins ? raw.mins.map(m => ({ t: raw.t0 + m[0] * 60, o: p(m[1]), h: p(m[2]), l: p(m[3]), c: p(m[4]), v: m[5] })) : null;
      const map = new Map();
      if (raw.bars) raw.bars.forEach(b => map.set(Math.round((b.t - raw.t0) / STEP), { o: b.o, h: b.h, l: b.l, c: b.c, v: b.v || 0, cells: b.cells }));   // the shared chartdata shape
      else for (const m of this.min) {
        const i = Math.floor((m.t - raw.t0) / STEP), b = map.get(i);
        if (!b) map.set(i, { o: m.o, h: m.h, l: m.l, c: m.c, v: m.v, cells: raw.cells[i] || null });
        else { b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.c = m.c; b.v += m.v; }
      }
      if (!this.min) this.min = [...map].map(([i, b]) => ({ t: raw.t0 + i * STEP, ...b }));
      this.n = Math.max(...map.keys()) + 1; this.bars = [];
      for (let i = 0; i < this.n; i++) {
        const b = map.get(i); if (!b) { this.bars.push(null); continue; }
        b.i = i; b.t = raw.t0 + i * STEP; b.bought = b.sold = 0; b.rec = !!b.cells;
        if (b.cells) for (const c of b.cells) { b.bought += c[1]; b.sold += c[2]; }
        b.d = b.bought - b.sold; this.bars.push(b);
      }
      const L = this.bars.filter(Boolean); this.lo = Math.min(...L.map(b => b.l)); this.hi = Math.max(...L.map(b => b.h));
      this.p0 = Math.floor((this.lo - 120) / ROW) * ROW; this.cols = Math.ceil((this.hi + 120 - this.p0) / ROW) + 1;
      this.uEnd = (this.min[this.min.length - 1].t + this.ms - this.t0) / STEP;
      this._land(); this._vwap();
    }
    k(p) { return clamp(Math.floor((p - this.p0) / ROW), 0, this.cols - 1); }
    /* contracts of one bar at each 2-point price. Recorded cells give the split; otherwise each minute is spread evenly over the prices it covered */
    split(b, mins, out, side) {
      out.fill(0); if (side) side.fill(0);
      if (b.cells && !b.forming) {
        const tot = b.bought + b.sold || 1;
        for (const c of b.cells) { const k = this.k(c[0]); out[k] += b.v * (c[1] + c[2]) / tot; if (side) side[k] += b.v * (c[1] - c[2]) / tot; }
      } else for (const m of mins) { const a = this.k(m.l), z = this.k(m.h), q = m.v / (z - a + 1); for (let k = a; k <= z; k++) out[k] += q; }
    }
    minsOf(i, T) { const a = this.t0 + i * STEP, r = []; for (let j = this.idx(a - 1); j < this.min.length && this.min[j].t < a + STEP; j++) { if (T != null && this.min[j].t >= T) break; r.push(this.min[j]); } return r; }
    idx(T) { let a = 0, b = this.min.length; while (a < b) { const m = (a + b) >> 1; this.min[m].t <= T ? a = m + 1 : b = m; } return a; }
    _land() {
      const C = this.cols, N = this.n, V = new Float32Array(C), S = new Float32Array(C);
      this.H = new Float32Array(C * (N + 1)); this.D = new Float32Array(C * (N + 1)); this.cum = new Float32Array(C * (N + 1)); this.tex = new Float32Array(C * (N + 1) * 4);
      for (let i = 0; i < N; i++) { const b = this.bars[i]; if (b) this.split(b, this.minsOf(i), V, S); else { V.fill(0); S.fill(0); } this._row(i, V, S); }
    }
    _row(i, V, S) {                                                           // the land after bar i = row i + 1. Nothing later is ever in it
      const C = this.cols, a = i * C, z = a + C;
      for (let k = 0; k < C; k++) { this.H[z + k] = this.H[a + k] * FADE + V[k]; this.D[z + k] = this.D[a + k] * FADE + S[k]; this.cum[z + k] = this.cum[a + k] + V[k]; }
      const w = [.06, .13, .2, .22, .2, .13, .06];                                // a 6-point soft brush over price, so it reads as land
      for (let k = 0; k < C; k++) { let h = 0, d = 0; for (let j = -3; j <= 3; j++) { const q = clamp(k + j, 0, C - 1); h += this.H[z + q] * w[j + 3]; d += this.D[z + q] * w[j + 3]; } const o = (z + k) * 4; this.tex[o] = this.up(h); this.tex[o + 1] = h > 1 ? clamp(d / h * 9, -1, 1) : 0; }
    }
    /* contracts -> height 0..1. Fixed for every day, so two days can be compared */
    up(h) { return 1 - Math.exp(-Math.pow(h / this.cap, 0.72) * 1.35); }
    height(p, u) {
      const x = clamp((p - this.p0) / ROW - .5, 0, this.cols - 1.001), y = clamp(u, 0, this.n - .001), i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, q = (a, b) => this.tex[(b * this.cols + a) * 4];
      return (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g;
    }
    _vwap() { this.vw = new Float32Array(this.n + 1); this.va = new Float64Array(this.n + 1); this.vb = new Float64Array(this.n + 1); for (let i = 0; i < this.n; i++) { this.vw[i] = this._fair(i, null); } this.vw[this.n] = this.vw[this.n - 1]; }
    /* fair price after bar i, or inside it from the minutes that are over at T */
    _fair(i, T) { let a = this.va[i], b = this.vb[i]; for (const m of this.minsOf(i, T)) { a += (m.h + m.l + m.c) / 3 * m.v; b += m.v; } if (T == null) { this.va[i + 1] = a; this.vb[i + 1] = b; } return b ? a / b : (this.vw[i - 1] || this.min[0].o); }
    /* the bar forming at T: the minutes that are over, plus the running minute walked open -> near extreme -> far extreme -> close */
    forming(T) {
      const j = this.idx(T) - 1; if (j < 0) return null;
      const m = this.min[j], f = Math.min(1, (T - m.t) / this.ms), up = m.c >= m.o, w = up ? [m.o, m.l, m.h, m.c] : [m.o, m.h, m.l, m.c], s = f * 3, e = Math.min(2, Math.floor(s)), px = Math.round((w[e] + (w[e + 1] - w[e]) * (s - e)) * 4) / 4;
      let h = m.o, l = m.o; for (let q = 0; q <= e; q++) { h = Math.max(h, w[q]); l = Math.min(l, w[q]); } h = Math.max(h, px); l = Math.min(l, px);
      const i = Math.floor((m.t - this.t0) / STEP), b = { i, t: this.t0 + i * STEP, o: m.o, h, l, c: f >= 1 ? m.c : px, v: m.v * f, forming: true, bought: 0, sold: 0, rec: false };
      for (let q = j - 1; q >= 0 && this.min[q].t >= b.t; q--) { const x = this.min[q]; b.o = x.o; b.h = Math.max(b.h, x.h); b.l = Math.min(b.l, x.l); b.v += x.v; }
      return b;
    }
    /* everything known at T. Rows of the land after T are never shown; the running bar's row is rebuilt from its own minutes */
    at(T) {
      const end = this.t0 + this.uEnd * STEP; T = Math.min(T, end); const done = T >= end, u = (T - this.t0) / STEP, b = done ? null : this.forming(T), i = b ? b.i : this.n;
      if (this._dirty != null && (!b || this._dirty !== b.i)) { const q = this._dirty; this.vw[q] = this._fair(q, null); const V = new Float32Array(this.cols), S = new Float32Array(this.cols); this.split(this.bars[q], this.minsOf(q), V, S); this._row(q, V, S); this.touched = q + 1; this._dirty = null; this._dm = -1; }
      if (b) { const M = this.minsOf(b.i, T - this.ms + 1); if (this._dm !== M.length || this._dirty !== b.i) { this.vw[b.i] = this._fair(b.i, T - this.ms + 1); const V = new Float32Array(this.cols), S = new Float32Array(this.cols); this.split(b, M, V, S); this._row(b.i, V, S); this.touched = b.i + 1; this._dirty = b.i; this._dm = M.length; } }
      const bars = this.bars.slice(0, i); if (b) bars.push(b); let hi = -1e9, lo = 1e9; for (const x of bars) if (x) { hi = Math.max(hi, x.h); lo = Math.min(lo, x.l); }
      const last = bars[bars.length - 1], row = Math.min(this.n, i + (b ? 1 : 0));
      return { T, u, bars, last: last.c, bar: last, hi, lo, row, done, vwap: this.vw[Math.max(0, row - 1)], levels: this.levels.filter(l => l.from <= T).map(l => ({ ...l, taken: l.taken != null && l.taken < T ? l.taken : null })) };
    }
    /* the day's volume by price at a moment: most traded price and the value area (70% of the contracts) */
    profile(row) {
      if (this._pr && this._pr.row === row && row !== this._dirty + 1) return this._pr;
      const C = this.cols, a = this.cum.subarray(row * C, row * C + C), G4 = 2, n = Math.floor(C / G4), v = new Float32Array(n); let tot = 0, best = 0;
      for (let k = 0; k < n; k++) { v[k] = a[k * 2] + a[k * 2 + 1]; tot += v[k]; if (v[k] > v[best]) best = k; }
      let x = best, y = best, s = v[best]; while (s < tot * .7 && (x > 0 || y < n - 1)) { const p = x > 0 ? v[x - 1] : -1, q = y < n - 1 ? v[y + 1] : -1; if (q >= p) s += v[++y]; else s += v[--x]; }
      return this._pr = { row, v, step: 4, max: v[best], tot, top: this.p0 + best * 4 + 2, lo: this.p0 + x * 4, hi: this.p0 + y * 4 + 4 };
    }
    /* 5 minutes -> 15 -> 60 for the far zoom */
    group(bars, m) {
      if (m === 1) return bars; const out = [];
      for (const b of bars) { if (!b) continue; const i = Math.floor(b.i / m), g = out[out.length - 1]; if (!g || g.gi !== i) out.push({ ...b, gi: i, i: i * m, t: this.t0 + i * m * STEP, w: m, all: b.rec }); else { g.h = Math.max(g.h, b.h); g.l = Math.min(g.l, b.l); g.c = b.c; g.v += b.v; g.bought += b.bought; g.sold += b.sold; g.d += b.d; g.all = g.all && b.rec; g.rec = g.all; g.forming = b.forming; } }
      return out;
    }
    plans(T) {
      if (this.feed) return { next: null, list: (this.feed.mock || []).filter(m => typeof m.level === 'string') };
      const last = this.min[this.min.length - 1]; if (T >= last.t + 60 && this.isLast) { const n = this.PL.next(); return { next: n, list: n.mock.map(m => ({ ...m, next: true })) }; }
      return { next: null, list: this.PL.day(this.day, T - this.off).map(m => ({ ...m, tOn: m.tOn && m.tOn + this.off, tEnd: m.tEnd && m.tEnd + this.off })) };
    }
    pick(list, px, T) {
      let best = null, bs = 0;
      for (const m of list) {
        const gap = Math.abs(px - m.px), age = m.tEnd ? T - m.tEnd : 0; let s = 0;
        if (m.state === 'on') s = 9; else if (m.state === 'won' || m.state === 'lost') s = age < 2700 ? 7 : 0;
        else if (m.state === 'cancelled') s = age < 420 ? .3 : 0; else s = (m.odds ? 2 : .5) + (m.state === 'close' ? 2 : 0) + 1 / (1 + gap / 40);
        if (s > bs) { bs = s; best = m; }
      }
      return best;
    }
    near(px, S) { let a = null, b = null; for (const l of S.levels) { if (l.px > px && (!a || l.px < a.px)) a = l; if (l.px <= px && (!b || l.px > b.px)) b = l; } return { up: a, dn: b }; }
    /* one plain sentence: what matters now */
    now(S) {
      const px = S.last, swept = S.levels.filter(l => l.taken && S.T - l.taken < 1200).sort((a, b) => b.taken - a.taken)[0], n = this.near(px, S), out = [];
      if (swept) { const m = Math.max(1, Math.round((S.T - swept.taken) / 60)), back = swept.side === 'above' ? px < swept.px : px > swept.px; out.push(`Price went ${swept.side === 'above' ? 'over' : 'under'} ${swept.name} ${m} min ago${back ? ', now back ' + (swept.side === 'above' ? 'below' : 'above') : ''}.`); }
      else { const a = n.up && n.up.px - px, b = n.dn && px - n.dn.px, up = a != null && (b == null || a <= b), l = up ? n.up : n.dn; if (l) out.push(`Price is ${Math.round(up ? a : b)} ${Math.round(up ? a : b) === 1 ? 'point' : 'points'} ${up ? 'under' : 'over'} ${l.name}.`); }
      const L = S.bars.filter(b => b && !b.forming).slice(-3);
      if (L.length === 3 && L.every(b => b.rec)) { const k = L.filter(b => b.d > 0).length; out.push(k === 3 ? 'Buyers won the last 3 bars.' : k === 0 ? 'Sellers won the last 3 bars.' : `${k > 1 ? 'Buyers' : 'Sellers'} won 2 of the last 3.`); }
      else if (L.length === 3) { const k = L.filter(b => b.c > b.o).length; out.push(k === 3 ? 'The last 3 bars closed up.' : k === 0 ? 'The last 3 bars closed down.' : `${k} of the last 3 bars closed up.`); }
      return out.join(' ');
    }
  }
  const p2 = n => (n < 10 ? '0' : '') + n;
  G.Day = Day; G.STEP = STEP; G.ROW = ROW; G.cap = cap; G.clamp = clamp;
  G.px = (p, d) => p.toLocaleString('en-US', { minimumFractionDigits: d ?? (p % 1 ? 2 : 0), maximumFractionDigits: d ?? 2 });
  G.int = v => Math.round(v).toLocaleString('en-US');
  G.clock = (t, ap = true) => { const d = new Date(t * 1000), h = d.getUTCHours(); return (h % 12 || 12) + ':' + p2(d.getUTCMinutes()) + (ap ? (h < 12 ? ' AM' : ' PM') : ''); };
  G.date = day => { const d = new Date(day + 'T12:00:00Z'); return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ' ' + ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()] + ' ' + d.getUTCDate(); };
  /* sessions as ATLAS's own levels use them (Asia to midnight, London 2 to 5 AM), New York 9:30 to 4 PM */
  G.SESS = [['Asia', -6, 0], ['London', 2, 5], ['New York', 9.5, 16]];
  if (typeof module !== 'undefined') module.exports = G;
})(typeof window !== 'undefined' ? (window.Peaks = window.Peaks || {}) : {});
