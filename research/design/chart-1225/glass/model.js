/* Glass chart, part 1: the numbers. No drawing here. Times are New York wall time as unix seconds. */
(function (G) {
  'use strict';
  /* the shape every lane shares (docs/CHART_1225.md, nq/chartdata.js): bars, levels, mock, words */
  function fromFeed(f) {
    const step = f.tf * 60, b = f.bars, t0 = b[0].t, flow = {};
    for (const x of b) if (x.cells) flow[x.t] = { v: x.cells.reduce((a, c) => a + c[1] + c[2], 0), d: x.d, cells: x.cells };
    return { day: f.day, name: '', t0, tLast: b[b.length - 1].t + step, step, flow, live: f.mode !== 'last', words: f.words, rows: b.map(x => ({ t: x.t, o: x.o, h: x.h, l: x.l, c: x.c, v: x.v })),
      levels: f.levels.map(l => ({ ...l, from: l.from ?? t0 })), mock: f.mock || [] };
  }
  class Day {
    constructor(raw) {
      if (raw.bars) raw = fromFeed(raw);
      Object.assign(this, { day: raw.day, name: raw.name, t0: raw.t0, tLast: raw.tLast, levels: raw.levels, mock: raw.mock, flow: raw.flow || {}, full: raw.full, live: !!raw.live, words: raw.words, unit: raw.unit || 'Contracts', step: raw.step || 60 });
      const p = v => raw.base + v / 4;
      this.min = raw.rows || raw.mins.map(m => ({ t: raw.t0 + m[0] * 60, o: p(m[1]), h: p(m[2]), l: p(m[3]), c: p(m[4]), v: m[5] }));
      this.lo = Math.min(...this.min.map(m => m.l)); this.hi = Math.max(...this.min.map(m => m.h));
      this.full5 = {};
      for (const tf of [5, 15, 60]) this.full5[tf] = this._group(tf);
      this.rows = Math.ceil((this.hi - this.lo) / 2) + 1;
      this._pv = new Float32Array(this.rows); this._pi = 0;
    }
    _group(tf) {
      const s = tf * 60, out = []; let b = null;
      for (const m of this.min) {
        const t = Math.floor(m.t / s) * s;
        if (!b || b.t !== t) out.push(b = { t, o: m.o, h: m.h, l: m.l, c: m.c, v: 0, d: 0, fv: 0, bought: 0, sold: 0, rec: false });
        b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.c = m.c; b.v += m.v;
      }
      for (const k in this.flow) {
        const x = this.flow[k], b2 = out.find(q => q.t === Math.floor(+k / s) * s); if (!b2) continue;
        b2.rec = true; b2.d += x.d; b2.fv += x.v; for (const c of x.cells) { b2.bought += c[1]; b2.sold += c[2]; }
      }
      return out;
    }
    idx(T) { // number of minutes started by T
      let a = 0, b = this.min.length; while (a < b) { const m = (a + b) >> 1; this.min[m].t <= T ? a = m + 1 : b = m; } return a;
    }
    /* the minute that is forming at T, walked open -> near extreme -> far extreme -> close */
    partial(T) {
      const i = this.idx(T) - 1; if (i < 0) return null;
      const m = this.min[i], f = Math.min(1, (T - m.t) / this.step), up = m.c >= m.o, w = up ? [m.o, m.l, m.h, m.c] : [m.o, m.h, m.l, m.c];
      const len = [Math.abs(w[1] - w[0]), Math.abs(w[2] - w[1]), Math.abs(w[3] - w[2])], tot = len[0] + len[1] + len[2] || 1;
      let d = f * tot, px = w[0], h = m.o, l = m.o;
      for (let k = 0; k < 3; k++) {
        const s = Math.min(d, len[k]), q = len[k] ? w[k] + (w[k + 1] - w[k]) * s / len[k] : w[k]; px = q; h = Math.max(h, q); l = Math.min(l, q); d -= s; if (d <= 0) break;
      }
      if (f >= 1) px = m.c;
      return { i, t: m.t, o: m.o, h, l, c: px, v: m.v * f };
    }
    bars(T, tf) {
      const all = this.full5[tf], s = tf * 60; if (T >= this.tLast) return all;
      const p = this.partial(T); if (!p) return [];
      const bt = Math.floor(p.t / s) * s; let n = 0; while (n < all.length && all[n].t < bt) n++;
      const out = all.slice(0, n), b = { t: bt, o: 0, h: -1e9, l: 1e9, c: 0, v: 0, rec: false, live: true }; let first = true;
      for (let i = p.i; i >= 0 && this.min[i].t >= bt; i--) { const m = i === p.i ? p : this.min[i]; b.o = m.o; if (first) { b.c = m.c; first = false; } b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.v += m.v; }
      out.push(b); return out;
    }
    price(T) { if (T >= this.tLast) return this.min[this.min.length - 1].c; const p = this.partial(T); return p ? p.c : this.min[0].o; }
    /* volume at price: each minute's contracts spread evenly over the prices it covered (2-point rows) */
    profile(T) {
      const n = this.idx(T); if (n < this._pi) { this._pv.fill(0); this._pi = 0; }
      for (; this._pi < n; this._pi++) {
        const m = this.min[this._pi], a = Math.floor((m.l - this.lo) / 2), b = Math.floor((m.h - this.lo) / 2), q = m.v / (b - a + 1);
        for (let k = a; k <= b; k++) this._pv[k] += q;
      }
      return this._pv;
    }
    /* what a plan looks like at time T: only what the rules knew by then */
    plan(m, T) {
      if (m.state) { // the shared feed says the state itself
        const s = m.side === 'long' ? 1 : -1, end = m.state === 'won' || m.state === 'lost' || m.state === 'cancelled', px = this.price(T), p = end && m.tEnd ? (m.state === 'won' ? m.target : m.stop) : px;
        return { m, s, px, dist: (px - m.level) * s, state: m.state, swept: m.state === 'on' || end, est: m.state === 'waiting' || m.state === 'close', nums: m, rNow: (p - m.entry) * s / Math.abs(m.entry - m.stop), usd: (p - m.entry) * s * 2 };
      }
      if (T < m.tSeen) return null;
      const px = this.price(T), s = m.side === 'long' ? 1 : -1, r = { m, s, px, dist: (px - m.level) * s, state: 'waiting', swept: false, est: true, nums: m.est };
      if (m.tOn && T >= m.tOn) {
        r.est = false; r.swept = true; r.nums = m; r.state = T >= m.tEnd ? m.end : 'on';
        const p = T >= m.tEnd ? m.out : px; r.rNow = (p - m.entry) * s / Math.abs(m.entry - m.stop); r.usd = (p - m.entry) * s * 2;
        r.gone = T > m.tEnd + 5400;
      } else if (m.tEnd && T >= m.tEnd) { r.state = 'cancelled'; r.gone = T > m.tEnd + 600; }
      else if (m.tSweep && T >= m.tSweep) {
        r.swept = true; r.state = 'close';
        let ext = m.level; const n = this.idx(T); for (let i = n - 2; i >= 0 && this.min[i].t >= m.tSweep; i--) ext = s > 0 ? Math.min(ext, this.min[i].l) : Math.max(ext, this.min[i].h);
        const pt = this.partial(T); ext = s > 0 ? Math.min(ext, pt.l) : Math.max(ext, pt.h); r.ext = ext;
      } else if (r.dist < 30) r.state = 'close';
      return r;
    }
  }
  const p2 = n => (n < 10 ? '0' : '') + n;
  G.Day = Day;
  G.fmt = (p, d = 2) => p.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  G.clock = (t, ap = true) => { const d = new Date(t * 1000), h = d.getUTCHours(); return (h % 12 || 12) + ':' + p2(d.getUTCMinutes()) + (ap ? (h < 12 ? ' AM' : ' PM') : ''); };
  G.date = t => { const d = new Date(t * 1000); return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ', ' + ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()] + ' ' + d.getUTCDate(); };
})(window.Glass = window.Glass || {});
