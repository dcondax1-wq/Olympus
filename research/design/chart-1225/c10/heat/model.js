/* The heat wall, part 1: the numbers. No screen; runs in node too. Times are New York wall time as unix seconds.
   One row = 2 points. One column = 5 minutes. Heat of a brick = contracts traded at that price so far that day. */
(function (root) {
  'use strict';
  const PL = root.PLANNER || (typeof require === 'function' ? require('./planner_core.js') : null);
  const NQ_PER_MNQ = .1867;   // both recorded days together: 584,766 NQ against 3,131,298 MNQ in the same bars. One fixed number, so nothing of a day is known early
  const ROW = 2, STEP = 300, OFF = -18000;
  const DAYN = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const fmt = (p, d) => { const n = d == null ? (Number.isInteger(p) ? 0 : 2) : d; return p.toLocaleString('en-US', { minimumFractionDigits: n, maximumFractionDigits: n }); };
  const clock = (t, ap) => { const d = new Date(t * 1000), h = d.getUTCHours(), m = d.getUTCMinutes(); return (h % 12 || 12) + ':' + (m < 10 ? '0' : '') + m + (ap === false ? '' : h < 12 ? ' AM' : ' PM'); };
  const date = t => { const d = new Date(t * 1000); return DAYN[d.getUTCDay()].slice(0, 3) + ' ' + MON[d.getUTCMonth()] + ' ' + d.getUTCDate(); };
  const cash = v => (v < 0 ? '-$' : '$') + Math.abs(Math.round(v)).toLocaleString('en-US');
  const cap = s => s[0].toUpperCase() + s.slice(1), pts = v => { const r = Math.round(Math.abs(v)); return r + (r === 1 ? ' point' : ' points'); };

  class Day {
    constructor(raw, planner) {
      const px = v => raw.base + v / 4;
      this.day = raw.day; this.t0 = raw.t0; this.news = raw.news || []; this.P = planner; this.midnight = raw.t0 + 21600;
      this.min = raw.mins.map(m => ({ t: raw.t0 + m[0] * 60, o: px(m[1]), h: px(m[2]), l: px(m[3]), c: px(m[4]), v: m[5] }));
      const M = this.min; this.end = M[M.length - 1].t + 60; this.hi = Math.max(...M.map(m => m.h)); this.lo = Math.min(...M.map(m => m.l));
      this.p0 = Math.floor(this.lo / ROW) * ROW - 24; this.rows = Math.ceil((this.hi - this.p0) / ROW) + 13; const N = this.rows;
      this.cols = Math.ceil((this.end - this.t0) / STEP); this.bars = []; this.has = {};
      for (let i = 0; i < this.cols; i++) this.bars.push({ i, t: this.t0 + i * STEP, o: null, h: -1e9, l: 1e9, c: null, v: 0, nq: null, b: null, s: null, d: null, rec: false });
      this.first = new Int32Array(this.cols + 1).fill(-1);
      M.forEach((m, k) => { const b = this.bars[(m.t - this.t0) / STEP | 0]; if (b.o == null) { b.o = m.o; this.first[b.i] = k; } b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.c = m.c; b.v += m.v; });
      let nq = 0;
      for (const k in raw.cells) { const b = this.bars[(+k - this.t0) / STEP | 0], [c0, L] = raw.cells[k]; b.rec = true; b.cells = L.map(c => [c0 + c[0] * ROW, c[1], c[2]]); b.b = b.s = 0; for (const c of L) { b.b += c[1]; b.s += c[2]; } b.d = b.b - b.s; b.nq = b.b + b.s; nq += b.nq; }
      this.hasSides = nq > 0; this.ratio = nq ? NQ_PER_MNQ : 1; this.unit = nq ? 'NQ' : 'MNQ';      // bricks without a recording: one-minute volume spread evenly over the minute's prices, scaled to the recorded unit
      if (raw.unit) this.unit = raw.unit; const S = this.cols * N; this.cT = new Float32Array(S); this.cD = new Float32Array(S); this.uT = new Float32Array(S); this.uD = new Float32Array(S);
      for (const m of M) { const b = this.bars[(m.t - this.t0) / STEP | 0]; if (!b.rec) this._spread(this.cT, b.i * N, m.l, m.h, m.v * this.ratio); }
      for (const b of this.bars) if (b.rec) for (const c of b.cells) { const r = this.row(c[0]); if (r >= 0 && r < N) { this.cT[b.i * N + r] += c[1] + c[2]; this.cD[b.i * N + r] += c[1] - c[2]; } }
      for (let i = 0; i < this.cols; i++) for (let r = 0; r < N; r++) { const k = i * N + r; this.uT[k] = this.cT[k] + (i ? this.uT[k - N] : 0); this.uD[k] = this.cD[k] + (i ? this.uD[k - N] : 0); }
      this.vw = []; let a = 0, q = 0; for (const m of M) { a += (m.h + m.l + m.c) / 3 * m.v; q += m.v; this.vw.push(a / q); }
      const w = h => this.midnight + h * 3600; this.sessions = [['Asia', this.t0, w(2)], ['London', w(2), w(8)], ['New York', w(9.5), w(16)]];
      this.levels = this._levels(raw); this._pc = {}; this._form = new Float32Array(N);
    }
    row(p) { return Math.floor((p - this.p0) / ROW + 1e-6); }
    _spread(A, at, l, h, v) { const a = this.row(l), b = this.row(h), q = v / (b - a + 1); for (let r = a; r <= b; r++) if (r >= 0 && r < this.rows) A[at + r] += q; }
    _levels(raw) {
      const L = [], add = (id, name, px, k) => { const same = L.find(x => x.px === px); if (same) { if (!same.name.includes(name)) same.also = name; return; } L.push({ id, name: cap(name.replace(/^the /, '')), px, k, tk: null }); };
      const rank = ['pdh', 'pdl', 'onh', 'onl', 'loh', 'lol', 'orh', 'orl', 'ash', 'asl', 'pwh', 'pwl'];
      if (this.P) for (const x of this.P.levels(this.day).slice().sort((a, b) => rank.indexOf(a.id) - rank.indexOf(b.id))) add(x.id, x.name, x.px, x.k + OFF);
      for (const x of raw.levels || []) add(x.id, x.name, x.px, x.from || this.t0); if (raw.yclose) add('pdc', raw.yname + "'s close", raw.yclose, this.t0); const o = this.min.find(m => m.t >= this.midnight + 9.5 * 3600); if (o) add('open', "New York's open", o.o, o.t);
      for (const x of L) { const at = this.min.findIndex(m => m.t >= x.k); if (at < 0) continue; const from = at ? this.min[at - 1].c : this.min[0].o; x.side = from <= x.px ? 1 : -1; if (x.id === 'pdc' || x.id === 'open') continue; const m = this.min.slice(at).find(q => x.side > 0 ? q.h > x.px : q.l < x.px); x.tk = m ? m.t : null; }
      return L;
    }
    idx(T) { let a = 0, b = this.min.length; while (a < b) { const m = (a + b) >> 1; this.min[m].t <= T ? a = m + 1 : b = m; } return a - 1; }
    /* the minute under way: open, near end, far end, close. Only this glide is drawn, the four prices are recorded */
    part(T) {
      const i = Math.max(0, this.idx(T)), m = this.min[i], f = Math.max(0, Math.min(1, (T - m.t) / 60)), w = m.c >= m.o ? [m.o, m.l, m.h, m.c] : [m.o, m.h, m.l, m.c], n = [0, 1, 2].map(k => Math.abs(w[k + 1] - w[k])), all = n[0] + n[1] + n[2];
      let d = f * all, p = w[0], h = m.o, l = m.o; for (let k = 0; k < 3 && all; k++) { const s = Math.min(d, n[k]); p = w[k] + (n[k] ? (w[k + 1] - w[k]) * s / n[k] : 0); h = Math.max(h, p); l = Math.min(l, p); d -= s; if (d <= 0) break; }
      return { i, t: m.t, o: m.o, h, l, c: f >= 1 ? m.c : p, v: m.v * f, f };
    }
    /* the state at T: closed bars before n, the bar that is forming */
    at(T) {
      if (this._T === T) return this._S; T = Math.min(T, this.end); const n = Math.min(this.cols, Math.floor((T - this.t0) / STEP)), S = { T, n, form: null, price: this.min[this.min.length - 1].c };
      if (n < this.cols && this.first[n] >= 0) {
        const p = this.part(T), b = { i: n, t: this.t0 + n * STEP, o: null, h: -1e9, l: 1e9, c: p.c, v: 0, rec: false, live: true, d: null, b: null, s: null }; this._form.fill(0);
        for (let k = this.first[n]; k <= p.i; k++) { const m = k === p.i ? p : this.min[k]; if (b.o == null) b.o = m.o; b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.v += m.v; if (m.v) this._spread(this._form, 0, m.l, m.h, m.v * this.ratio); }
        if (b.o != null) S.form = b; b.c = S.price = Math.round(p.c * 4) / 4;
      } else if (n < this.cols || T < this.end) S.price = this.min[Math.max(0, this.idx(T))].c;
      this._T = T; return this._S = S;
    }
    /* contracts at every price so far */
    profile(T) { const S = this.at(T), N = this.rows, A = new Float32Array(N); if (S.n) A.set(this.uT.subarray((S.n - 1) * N, S.n * N)); if (S.form) for (let r = 0; r < N; r++) A[r] += this._form[r]; return A; }
    value(A) { // most traded price and the 70% around it
      let k = 0, all = 0; for (let r = 0; r < A.length; r++) { all += A[r]; if (A[r] > A[k]) k = r; } let a = k, b = k, s = A[k]; while (s < all * .7) { const u = b + 1 < A.length ? A[b + 1] : -1, d = a ? A[a - 1] : -1; if (u < 0 && d < 0) break; if (u >= d) s += A[++b]; else s += A[--a]; }
      return { r: k, px: this.p0 + k * ROW, lo: this.p0 + a * ROW, hi: this.p0 + (b + 1) * ROW, all, top: A[k] };
    }
    vwap(T) { const i = this.idx(T); return i < 0 ? this.min[0].o : this.vw[i]; }
    /* 5, 15 or 60 minute bars as known at T */
    group(T, tf) {
      const S = this.at(T), all = this.bars.slice(0, S.n).filter(b => b.o != null); if (S.form) all.push(S.form); if (tf === 5) return all; const s = tf * 60, out = []; let g = null;
      for (const b of all) { const t = Math.floor(b.t / s) * s; if (!g || g.t !== t) out.push(g = { t, i: b.i, o: b.o, h: b.h, l: b.l, c: b.c, v: 0, b: 0, s: 0, d: null, rec: false, k: 0 }); g.h = Math.max(g.h, b.h); g.l = Math.min(g.l, b.l); g.c = b.c; g.v += b.v; if (b.rec) { g.b += b.b; g.s += b.s; g.d = g.b - g.s; g.rec = true; } if (b.live) g.live = true; }
      return out;
    }
    /* shelves: the prices where the wall is brightest, and how often price turned there or went through */
    shelves(T) {
      const S = this.at(T); if (this._sk === S.n && this._sh) return this._sh; const N = this.rows, A = S.n ? this.uT.subarray((S.n - 1) * N, S.n * N) : new Float32Array(N), W = new Float32Array(N), HW = 4; let top = 0;
      for (let r = 0; r < N; r++) { let s = 0; for (let k = -HW; k <= HW; k++) s += r + k >= 0 && r + k < N ? A[r + k] : 0; W[r] = s; top = Math.max(top, s); }
      const pk = []; for (let r = 1; r < N - 1; r++) if (W[r] > top * .3 && W[r] >= W[r - 1] && W[r] > W[r + 1]) { let dl = W[r], dr = W[r]; for (let k = r; k >= 0 && W[k] <= W[r]; k--) dl = Math.min(dl, W[k]); for (let k = r; k < N && W[k] <= W[r]; k++) dr = Math.min(dr, W[k]); if (W[r] - Math.max(dl, dr) > W[r] * .1) pk.push(r); }
      pk.sort((a, b) => W[b] - W[a]); const keep = []; for (const r of pk) if (keep.length < 4 && keep.every(q => Math.abs(q - r) > 14)) keep.push(r);
      this._sk = S.n; return this._sh = keep.map(r => { const lo = this.p0 + (r - HW) * ROW, hi = this.p0 + (r + HW + 1) * ROW; let side = 0, inn = false, turned = 0, through = 0; for (let i = 0; i < S.n; i++) { const b = this.bars[i]; if (b.o == null) continue; const o = b.c >= hi ? 1 : b.c < lo ? -1 : 0, touch = b.h >= lo && b.l < hi; if (touch) inn = true; if (o) { if (inn && side) { if (o === side) turned++; else through++; } side = o; inn = false; } } let peak = r; for (let k = r - HW; k <= r + HW; k++) if (k >= 0 && k < N && A[k] > A[peak]) peak = k; return { px: this.p0 + peak * ROW, mid: (lo + hi) / 2, lo, hi, vol: Math.round(W[r]), turned, through }; });
    }
    traded(T, a, b) { const A = this.profile(T); let s = 0; for (let r = Math.max(0, this.row(a)); r <= Math.min(A.length - 1, this.row(b)); r++) s += A[r]; return Math.round(s); }
    /* the planner's plans as known at T. One leads: in a trade, then the nearest, then the last result */
    plans(T) {
      if (!this.P) return []; const k = Math.floor(T / 60); if (this._pk !== k) { this._pk = k; this._pl = this.P.day(this.day, k * 60 - OFF).filter(q => q.px != null && q.t0 + OFF <= T); }
      const px = this.at(T).price, rank = q => q.state === 'on' ? 0 : q.state === 'close' ? 1e3 : q.state === 'waiting' ? 2e3 : q.state === 'cancelled' ? 9e5 : 4e3;
      return this._pl.filter(q => !(q.state === 'cancelled') && !(q.tEnd && T - (q.tEnd + OFF) > (q.state === 'won' || q.state === 'lost' ? 3600 : 0))).map(q => ({ ...q, day: this.day, key: this.day + q.id, dist: Math.abs(px - q.px), roads: !!(q.odds && q.odds.ok && q.size && q.entry != null && q.stop != null && q.target != null), wOn: q.tOn && q.tOn + OFF, wEnd: q.tEnd && q.tEnd + OFF })).sort((a, b) => rank(a) + a.dist - rank(b) - b.dist);
    }
    done(T) { if (!this.P) return []; if (this._dk !== T) { this._dk = T; this._dn = this.P.day(this.day, T - OFF).filter(q => q.state === 'won' || q.state === 'lost').map(q => ({ ...q, key: this.day + q.id, wOn: q.tOn + OFF, wEnd: q.tEnd + OFF })); } return this._dn; }
    known(T) { return this.levels.filter(l => l.k <= T).map(l => ({ ...l, taken: l.tk != null && l.tk <= T ? l.tk : null })); }
    near(T, p) { return this.known(T).map(l => ({ l, d: p - l.px })).sort((a, b) => Math.abs(a.d) - Math.abs(b.d))[0] || null; }
    /* one line, in plain words, by rule */
    matter(T) {
      const S = this.at(T), p = S.price, out = [], sh = this.shelves(T), closed = this.bars.slice(0, S.n).filter(b => b.o != null), sw = this.known(T).filter(l => l.taken && T - l.taken < 1200).sort((a, b) => b.taken - a.taken)[0];
      const inn = sh.find(s => p >= s.lo && p < s.hi);
      if (sw) out.push(`Price went through ${low(sw.name)} at ${clock(sw.taken)}.`);
      else if (inn) out.push(`Price sits in the hot shelf at ${fmt(inn.px)}.`);
      else { const s = sh.slice().sort((a, b) => Math.abs(a.mid - p) - Math.abs(b.mid - p))[0]; if (s) out.push(`Price is ${pts(p - s.px)} ${p > s.px ? 'above' : 'under'} the hot shelf at ${fmt(s.px)}.`); }
      const rec = closed.slice(-3); if (rec.length === 3 && rec.every(b => b.rec)) { const w = rec.filter(b => b.d > 0).length; out.push(w === 3 ? 'Buyers won the last 3 bars.' : w === 0 ? 'Sellers won the last 3 bars.' : w === 2 ? 'Buyers won 2 of the last 3 bars.' : 'Sellers won 2 of the last 3 bars.'); }
      else { const v = this.vwap(T); out.push(`${cap(pts(p - v))} ${p >= v ? 'above' : 'under'} the day's fair price.`); }
      return out.join(' ');
    }
    /* what stands between the entry and the goal */
    way(T, q) { if (q.entry == null || q.target == null) return null; const a = Math.min(q.entry, q.target), b = Math.max(q.entry, q.target), s = this.shelves(T).filter(x => x.mid > a + 6 && x.mid < b - 6); return s.length ? `In the way: a hot shelf at ${fmt(s[0].px)}.` : 'No hot shelf between entry and goal.'; }
    read(t, p, T) {
      const S = this.at(T), i = Math.floor((t - this.t0) / STEP), r = this.row(p), row = this.p0 + r * ROW; let b = i >= 0 && i < S.n ? this.bars[i] : S.form && i === S.n ? S.form : null; if (b && b.o == null) b = null;
      const ok = r >= 0 && r < this.rows, c = b && b.cells && b.cells.find(x => x[0] === row), A = b && b.live ? this._form : null, k = i * this.rows + r;
      const tEnd = b ? Math.min(T, b.t + STEP) : T, so = !ok || !b ? null : Math.round(b.live ? this.profile(T)[r] : this.uT[k]);
      return { b, t: b ? b.t : t, p: Math.round(p * 4) / 4, row, bought: c ? c[1] : b && b.rec ? 0 : null, sold: c ? c[2] : b && b.rec ? 0 : null, here: !ok || !b ? null : A ? Math.round(A[r]) : Math.round(this.cT[k]), sofar: so, near: this.near(tEnd, p), plan: this.plans(tEnd)[0] || null, unit: this.unit };
    }
  }
  /* the shape every page shares (nq/chartdata.js) in, the shape of data.js out. f.mins = one-minute bars when there are any; else a 5-minute bar appears at once */
  function fromFeed(f) {
    const q = p => Math.round(p * 4), noon = Math.floor(f.bars[f.bars.length - 1].t / 86400) * 86400, t0 = f.t0 || (f.day ? Date.parse(f.day) / 1000 : noon) - 21600, cells = {};
    for (const b of f.bars) if (b.cells && b.cells.length) { const c0 = b.cells[0][0]; cells[b.t] = [c0, b.cells.map(c => [Math.round((c[0] - c0) / ROW), c[1], c[2]])]; }
    return { day: f.day, t0, base: 0, mins: (f.mins || f.bars).map(b => [Math.round((b.t - t0) / 60), q(b.o), q(b.h), q(b.l), q(b.c), b.v || 0]), cells, levels: f.levels, news: f.news || [], unit: f.unit };
  }
  const low = s => s.replace(/^(First|Overnight|Asia|London|Last)/, m => 'the ' + (m === 'Asia' || m === 'London' ? m : m.toLowerCase()));
  const api = { Day, fromFeed, ROW, STEP, OFF, fmt, clock, date, cash, cap, pts, low, planner: PL };
  root.HEAT = Object.assign(root.HEAT || {}, api); if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
