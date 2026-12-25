/* Ghost days, part 1: the numbers. No drawing, no page. Works in a browser and in node.
   Time inside a session = minutes since 6 PM New York. A bar index = that / 5. */
(function (G) {
  'use strict';
  const NB = 264, N = 20, FIRST = 12;                          // 6 PM to 4 PM; twenty ghosts; the first cast waits for an hour of trading
  const flat = async b64 => {
    const s = atob(b64), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
    return new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  };
  /* the library: whole-point closes, highs and lows of every full recorded session */
  async function library(raw) {
    const b = await flat(raw.z), m = raw.n * NB, C = new Int32Array(m), H = new Int32Array(m), L = new Int32Array(m), z = 3 * m;
    const v = i => ((b[i] | b[z + i] << 8) << 16) >> 16;
    for (let d = 0; d < raw.n; d++) { let c = raw.base[d]; for (let i = 0; i < NB; i++) { const q = d * NB + i; c += v(q); C[q] = c; H[q] = c + v(m + q); L[q] = c - v(2 * m + q); } }
    return { n: raw.n, days: raw.days, norm: raw.norm, shown: raw.shown, C, H, L };
  }
  /* the twenty earlier days most like this one after k closed bars (same rule as ghosts.py). close = whole-point closes of today */
  function cast(lib, day, close, k, norm) {
    if (k < FIRST || k >= NB) return null;
    let n = 0; while (n < lib.n && lib.days[n] < day) n++;
    const y0 = close[k - 1], y = new Float64Array(k), all = []; for (let i = 0; i < k; i++) y[i] = (close[i] - y0) / norm;
    for (let d = 0; d < n; d++) { const o = d * NB, c = lib.C[o + k - 1], a = lib.norm[d]; let s = 0; for (let i = 0; i < k; i++) { const e = (lib.C[o + i] - c) / a - y[i]; s += e * e; } all.push([Math.sqrt(s / k), d]); }
    all.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    return { k, day, n, y0, list: all.slice(0, N).map(([dist, d], rank) => ({ d, rank, dist, day: lib.days[d], s: norm / lib.norm[d], c0: lib.C[d * NB + k - 1] })) };
  }
  /* a ghost's own bar i, put on today's scale and price */
  const at = (lib, c, g, i, from, what) => from + (lib[what || 'C'][g.d * NB + i] - g.c0) * g.s;
  const quant = (a, q) => { const s = [...a].sort((x, y) => x - y), p = (s.length - 1) * q, i = Math.floor(p); return s[i] + ((s[i + 1] ?? s[i]) - s[i]) * (p - i); };
  function tally(lib, c, from) {
    const mv = c.list.map(g => at(lib, c, g, NB - 1, 0)), up = mv.filter(v => v > 0).length, down = mv.filter(v => v < 0).length;
    return { mv, up, down, mid: quant(mv, .5), q1: quant(mv, .25), q3: quant(mv, .75), lo: Math.min(...mv), hi: Math.max(...mv) };
  }
  /* a plan walked through the twenty days on their 5-minute highs and lows. Both in one bar counts as the stop */
  function through(lib, c, from, p, on) {
    const s = p.side === 'long' ? 1 : -1, r = { got: 0, goal: 0, stop: 0, open: 0 };
    for (const g of c.list) {
      let inn = on;
      for (let i = c.k; i < NB; i++) {
        const h = at(lib, c, g, i, from, 'H'), l = at(lib, c, g, i, from, 'L');
        if (!inn) { if (s > 0 ? l <= p.entry : h >= p.entry) { inn = true; r.got++; if (s > 0 ? l <= p.stop : h >= p.stop) { r.stop++; inn = null; break; } } continue; }
        if (s > 0 ? l <= p.stop : h >= p.stop) { r.stop++; inn = null; break; }
        if (s > 0 ? h >= p.target : l <= p.target) { r.goal++; inn = null; break; }
      }
      if (inn) r.open++;
    }
    if (on) r.got = N; return r;
  }
  const bin = { 5: 1, 15: 3, 60: 12 };
  class Day {
    constructor(day, raw, planner, norm) {
      Object.assign(this, { day, t0: raw.t0, pclose: raw.pclose, prev: raw.prev, unit: raw.unit, norm, P: planner });
      const p = v => raw.base + v / 4;
      this.min = raw.mins.map(m => ({ m: m[0], o: p(m[1]), h: p(m[2]), l: p(m[3]), c: p(m[4]), v: m[5] }));
      this.end = this.min[this.min.length - 1].m + 1; this.full = this.end >= 1320;
      this.news = raw.news.map(([t, n]) => { const [h, m] = t.split(':').map(Number); return { m: (h * 60 + m + 360) % 1440, name: n }; }).filter(n => n.m < this.end);
      this.b5 = []; let b = null;
      for (const q of this.min) {
        const i = Math.floor(q.m / 5); if (!b || b.i !== i) this.b5.push(b = { i, n: 1, o: q.o, h: q.h, l: q.l, c: q.c, v: 0, cells: raw.flow[i] || null });
        b.h = Math.max(b.h, q.h); b.l = Math.min(b.l, q.l); b.c = q.c; b.v += q.v;
      }
      for (const x of this.b5) { x.bought = x.sold = 0; if (x.cells) for (const c of x.cells) { x.bought += c[1]; x.sold += c[2]; } x.d = x.cells ? x.bought - x.sold : null; }
      this.by = []; for (const x of this.b5) this.by[x.i] = x;
      this.close = []; let c = this.b5[0].c; for (let i = 0; i < NB; i++) { if (this.by[i]) c = this.by[i].c; this.close[i] = Math.floor(c + .5); }
      this.vw = []; let pv = 0, vv = 0; for (const q of this.min) { pv += (q.h + q.l + q.c) / 3 * q.v; vv += q.v; this.vw.push(vv ? pv / vv : q.c); }
      const at930 = this.min.find(q => q.m >= 930); this.open = at930 && at930.m < 940 ? at930.o : null;
      this._pf = { i: 0, map: new Map() };
    }
    real(m) { return this.t0 + m * 60; }                        // minutes of the session -> unix seconds, for the planner
    idx(T) { let a = 0, b = this.min.length; while (a < b) { const m = (a + b) >> 1; this.min[m].m < T ? a = m + 1 : b = m; } return a; }   // minutes started before T
    /* the minute that is running, walked open -> near end -> far end -> close; only those four prices are recorded */
    now(T) {
      const i = this.idx(T) - 1; if (i < 0) return null; const q = this.min[i], f = Math.min(1, T - q.m); if (f >= 1) return { ...q, i, px: q.c };
      const w = q.c >= q.o ? [q.o, q.l, q.h, q.c] : [q.o, q.h, q.l, q.c], len = [0, 1, 2].map(j => Math.abs(w[j + 1] - w[j])); let d = f * (len[0] + len[1] + len[2]), px = q.o, h = q.o, l = q.o;
      for (let j = 0; j < 3; j++) { const s = Math.min(d, len[j]); px = len[j] ? w[j] + (w[j + 1] - w[j]) * s / len[j] : w[j]; h = Math.max(h, px); l = Math.min(l, px); d -= s; if (d <= 0) break; }
      return { ...q, i, h, l, c: px, px, v: q.v * f };
    }
    price(T) { const q = this.now(T); return q ? q.px : this.min[0].o; }
    vwap(T) { const i = this.idx(T) - 1; return i < 0 ? null : this.vw[i]; }
    /* bars as known at T, joined to tf minutes. The last one may be forming */
    bars(T, tf) {
      const s = bin[tf], out = [], k = Math.floor(T / 5 + 1e-9), q = this.now(T); let b = null;
      const add = x => { const i = Math.floor(x.i / s) * s; if (!b || b.i !== i) out.push(b = { i, n: s, o: x.o, h: x.h, l: x.l, c: x.c, v: 0, bought: 0, sold: 0, rec: 0, of: 0, parts: [] }); b.h = Math.max(b.h, x.h); b.l = Math.min(b.l, x.l); b.c = x.c; b.v += x.v; b.of++; if (x.cells) { b.rec++; b.bought += x.bought; b.sold += x.sold; } b.parts.push(x); };
      for (const x of this.b5) if (x.i < k) add(x);
      if (q && T > k * 5 + 1e-6 && q.m >= k * 5) { let f = null; for (let j = q.i; j >= 0 && this.min[j].m >= k * 5; j--) { const m = j === q.i ? q : this.min[j]; if (!f) f = { i: k, o: m.o, h: m.h, l: m.l, c: m.c, v: 0, live: true }; f.o = m.o; f.h = Math.max(f.h, m.h); f.l = Math.min(f.l, m.l); f.v += m.v; } add(f); b.live = true; }
      for (const x of out) x.d = x.rec === x.of ? x.bought - x.sold : null;
      return out;
    }
    /* volume at each 2-point price up to T: every minute's contracts spread evenly over the prices it touched */
    profile(T) {
      const n = this.idx(T), P = this._pf; if (n < P.i) { P.i = 0; P.map = new Map(); }
      for (; P.i < n; P.i++) { const m = this.min[P.i], a = Math.floor(m.l / 2), z = Math.floor(m.h / 2), q = m.v / (z - a + 1); for (let r = a; r <= z; r++) P.map.set(r, (P.map.get(r) || 0) + q); }
      if (P.done === n && P.day) return P.day; let max = 0, at = 0, sum = 0; for (const [r, v] of P.map) { sum += v; if (v > max) { max = v; at = r; } }
      let lo = at, hi = at, got = max; const g = r => P.map.get(r) || 0; while (got < sum * .7) { const a = g(hi + 1), b = g(lo - 1); if (!a && !b) { if (![...P.map.keys()].some(r => r > hi || r < lo)) break; hi++; lo--; continue; } if (a >= b) { hi++; got += a; } else { lo--; got += b; } }
      P.done = n; return P.day = { rows: P.map, max, sum, most: at * 2 + 1, lo: lo * 2, hi: hi * 2 + 2 };
    }
    /* named levels known at T; id, name, px, from, taken in session minutes */
    levels(T) {
      const m = t => t == null ? null : (t - this.t0) / 60, L = this.P.levels(this.day, this.real(T)).filter(l => l.id !== 'pwh' && l.id !== 'pwl').map(l => ({ id: l.id, name: l.name.replace(/^the /, '').replace(/^./, c => c.toUpperCase()), px: l.px, from: Math.max(0, m(l.k)), taken: m(l.taken), side: /h$/.test(l.id) ? 'above' : 'below' }));
      const same = {}; for (const l of [...L].sort((a, b) => 'ol'.indexOf(a.id[0]) - 'ol'.indexOf(b.id[0]))) same[l.px + l.side] = l;      // one price, one line
      const out = L.filter(l => same[l.px + l.side] === l);
      out.push({ id: 'pdc', name: `${this.prev}'s close`, px: this.pclose, from: 0, taken: null, soft: true });
      if (this.open != null && T >= 930) out.push({ id: 'open', name: 'New York open', px: this.open, from: 930, taken: null, soft: true });
      return out;
    }
    plans(T) { return this.P.day(this.day, this.real(T)).map(q => ({ ...q, on: q.tOn && (q.tOn - this.t0) / 60, out: q.tEnd && (q.tEnd - this.t0) / 60, seen: (q.t0 - this.t0) / 60 })); }
  }
  const p2 = n => (n < 10 ? '0' : '') + n;
  G.clock = m => { m = Math.floor((m + 1080) % 1440 + 1e-6); const h = Math.floor(m / 60); return `${h % 12 || 12}:${p2(m % 60)} ${h < 12 ? 'AM' : 'PM'}`; };
  G.hour = m => { m = (m + 1080) % 1440; const h = Math.floor(m / 60); return `${h % 12 || 12}${m % 60 ? ':' + p2(m % 60) : ''} ${h < 12 ? 'AM' : 'PM'}`; };
  G.fmt = (p, d) => p.toLocaleString('en-US', { minimumFractionDigits: d ?? 2, maximumFractionDigits: d ?? 2 });
  G.signed = v => (Math.round(v) > 0 ? '+' : Math.round(v) < 0 ? '-' : '') + Math.abs(Math.round(v)).toLocaleString('en-US');
  G.date = (d, y) => { const x = new Date(d + 'T12:00:00Z'), o = { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }; if (y) o.year = 'numeric'; return x.toLocaleDateString('en-US', o); };
  Object.assign(G, { NB, N, FIRST, library, cast, at, tally, through, quant, Day });
  if (typeof module === 'object') module.exports = G;
})(typeof window === 'object' && typeof document === 'object' ? (window.Ghosts = window.Ghosts || {}) : {});
