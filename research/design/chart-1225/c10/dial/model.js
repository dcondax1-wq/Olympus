/* Day dial, part 1: the numbers. No drawing. Times are New York wall time as unix seconds. */
(function (G) {
  'use strict';
  const EST = 18000;                                   // the planner counts in real unix seconds; winter New York is 5 hours behind
  const SESS = [['Asia', 2, 6], ['London', 8, 11], ['New York', 15.5, 22]];   // hours after 6 PM, the same windows the planner's levels use
  const p2 = n => (n < 10 ? '0' : '') + n;
  const fmt = (p, d = 2) => p.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const clock = (t, ap = true) => { const d = new Date(t * 1000), h = d.getUTCHours(); return (h % 12 || 12) + ':' + p2(d.getUTCMinutes()) + (ap ? (h < 12 ? ' AM' : ' PM') : ''); };
  const date = t => { const d = new Date(t * 1000); return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ' ' + ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()] + ' ' + d.getUTCDate(); };
  const pts = v => { const a = Math.abs(v); return a >= 10 ? String(Math.round(a)) : String(Math.round(a * 4) / 4); };
  const the = n => /^(London|Asia)/.test(n) ? 'the ' + n : /^(Last|Today)/.test(n) ? n[0].toLowerCase() + n.slice(1) : /^(Overnight|First)/.test(n) ? 'the ' + n[0].toLowerCase() + n.slice(1) : n;
  const cap = s => s[0].toUpperCase() + s.slice(1);

  /* the feed every look shares (nq/chartdata.js): 5-minute bars, cells inside, levels, mock */
  function fromFeed(f) {
    const b = f.bars, step = f.tf * 60, flow = {}, d = new Date(b[0].t * 1000), t0 = Math.floor((b[0].t - 64800) / 86400) * 86400 + 64800;
    for (const x of b) if (x.cells && x.d != null) flow[x.t] = { v: x.cells.reduce((a, c) => a + c[1] + c[2], 0), d: x.d, cells: x.cells };
    return { day: f.day, name: '', t0, t1: t0 + 82800, step, rows: b.map(x => ({ t: x.t, o: x.o, h: x.h, l: x.l, c: x.c, v: x.v || 0 })), flow, news: f.news || [], live: f.mode === 'live', words: f.words,
      lv: (f.levels || []).map(l => ({ id: l.id, name: l.name, px: l.px, k: l.from || t0, taken: l.taken || null })), feedMock: f.mock || [] };
  }

  class Day {
    constructor(raw, planner) {
      if (raw.bars) raw = fromFeed(raw);
      Object.assign(this, { day: raw.day, name: raw.name, t0: raw.t0, t1: raw.t1, news: raw.news, flow: raw.flow, step: raw.step || 60, PL: planner, live: !!raw.live, words: raw.words, feedMock: raw.feedMock });
      const p = v => raw.base + v / 4;
      this.min = raw.rows || raw.mins.map(m => ({ t: raw.t0 + m[0] * 60, o: p(m[1]), h: p(m[2]), l: p(m[3]), c: p(m[4]), v: m[5] }));
      this.tLast = this.min[this.min.length - 1].t + this.step;
      this.lo = Math.floor(Math.min(...this.min.map(m => m.l)) / 2) * 2;   // rows sit on fixed 2-point prices, never on the day's final low
      this.hi = Math.max(...this.min.map(m => m.h));
      this.tf = {}; for (const k of [5, 15, 60]) this.tf[k] = this._group(k);
      this.vmax = {}; for (const k of [5, 15, 60]) { const v = this.tf[k].map(b => b.v).sort((a, b) => a - b); this.vmax[k] = v[Math.floor(v.length * .996)] || 1; }
      this.dmax = {}; for (const k of [5, 15, 60]) { const v = this.tf[k].filter(b => b.rec).map(b => Math.abs(b.d)).sort((a, b) => a - b); this.dmax[k] = v[Math.floor(v.length * .97)] || 1; }
      // the day's fair price: volume-weighted average of each minute's (high + low + close) / 3
      let pv = 0, vv = 0; this.vw = this.min.map(m => { pv += (m.h + m.l + m.c) / 3 * m.v; vv += m.v; return vv ? pv / vv : m.c; });
      this.levels = raw.lv || this._levels(raw);
      this.rows = Math.ceil((this.hi - this.lo) / 2) + 1; this._pv = new Float32Array(this.rows); this._pi = 0;
    }
    _levels(raw) {
      const L = this.PL ? this.PL.levels(this.day).map(l => ({ id: l.id, name: cap(l.name.replace(/^the /, '')), px: l.px, k: l.k - EST })) : [];
      L.push({ id: 'pdc', name: raw.prev + "'s close", px: raw.close, k: this.t0 }, { id: 'open', name: "Today's open", px: raw.open, k: this.t0 + 15.5 * 3600 });
      for (const l of L) { l.k = Math.max(l.k, this.t0); l.taken = l.id === 'pdc' || l.id === 'open' ? null : this._swept(l); }
      return L;
    }
    /* the first minute that trades beyond the level after it is known (a high: above it, a low: below it) */
    _swept(l) { const hi = /h$/.test(l.id); for (const m of this.min) if (m.t >= l.k && (hi ? m.h > l.px : m.l < l.px)) return m.t; return null; }
    _group(tf) {
      const s = tf * 60, out = []; let b = null;
      for (const m of this.min) {
        const t = Math.floor(m.t / s) * s;
        if (!b || b.t !== t) out.push(b = { t, o: m.o, h: m.h, l: m.l, c: m.c, v: 0, d: 0, fv: 0, bought: 0, sold: 0, rec: false, cells: null });
        b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.c = m.c; b.v += m.v;
      }
      const at = new Map(out.map(b => [b.t, b]));
      for (const k in this.flow) {
        const x = this.flow[k], q = at.get(Math.floor(+k / s) * s); if (!q) continue;
        q.rec = true; q.d += x.d; q.fv += x.v; const M = q.cells || (q.cells = new Map());
        for (const c of x.cells) { q.bought += c[1]; q.sold += c[2]; const e = M.get(c[0]); e ? (e[0] += c[1], e[1] += c[2]) : M.set(c[0], [c[1], c[2]]); }
      }
      return out;
    }
    idx(T) { let a = 0, b = this.min.length; while (a < b) { const m = (a + b) >> 1; this.min[m].t < T ? a = m + 1 : b = m; } return a; }     // minutes started before T
    /* the minute forming at T, walked open -> near extreme -> far extreme -> close */
    partial(T) {
      const i = this.idx(T) - 1; if (i < 0) return null; const m = this.min[i], f = Math.min(1, (T - m.t) / this.step); if (f >= 1) return { ...m, i };
      const w = m.c >= m.o ? [m.o, m.l, m.h, m.c] : [m.o, m.h, m.l, m.c], len = [0, 1, 2].map(k => Math.abs(w[k + 1] - w[k])); let d = f * (len[0] + len[1] + len[2]), c = m.o, h = m.o, l = m.o;
      for (let k = 0; k < 3; k++) { const s = Math.min(d, len[k]); c = len[k] ? w[k] + (w[k + 1] - w[k]) * s / len[k] : w[k]; h = Math.max(h, c); l = Math.min(l, c); d -= s; if (d <= 0) break; }
      const k4 = v => Math.round(v * 4) / 4; c = k4(c); h = k4(h); l = k4(l); return { i, t: m.t, o: m.o, h, l, c, v: m.v * f };
    }
    bars(T, tf) {
      const all = this.tf[tf], s = tf * 60; if (T >= this.tLast) return all;
      const p = this.partial(T); if (!p) return []; const bt = Math.floor(p.t / s) * s; let n = 0; while (n < all.length && all[n].t < bt) n++;
      const b = { t: bt, o: p.o, h: p.h, l: p.l, c: p.c, v: p.v, rec: false, live: true };
      for (let i = p.i - 1; i >= 0 && this.min[i].t >= bt; i--) { const m = this.min[i]; b.o = m.o; b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.v += m.v; }
      const out = all.slice(0, n); if (all[n] && T >= bt + s) out.push(all[n]); else out.push(b); return out;
    }
    price(T) { const p = this.partial(T); return p ? p.c : this.min[0].o; }
    vwap(T) { const i = this.idx(T) - 1; return i < 0 ? this.min[0].o : this.vw[i]; }
    /* volume by price up to T: each minute's contracts spread evenly over the 2-point rows it covered */
    profile(T) {
      const n = this.idx(T); if (n < this._pi) { this._pv.fill(0); this._pi = 0; }
      for (; this._pi < n; this._pi++) { const m = this.min[this._pi], a = Math.floor((m.l - this.lo) / 2), b = Math.floor((m.h - this.lo) / 2), q = m.v / (b - a + 1); for (let k = a; k <= b; k++) this._pv[k] += q; }
      return this._pv;
    }
    /* most traded price and the value area (70% of the volume, grown from the most traded row to its heavier side) */
    area(T) {
      const P = this.profile(T); let k = 0, sum = 0; for (let i = 0; i < P.length; i++) { sum += P[i]; if (P[i] > P[k]) k = i; }
      let a = k, b = k, s = P[k]; while (s < sum * .7 && (a > 0 || b < P.length - 1)) { const u = b < P.length - 1 ? P[b + 1] : -1, d = a > 0 ? P[a - 1] : -1; if (u >= d) s += P[++b]; else s += P[--a]; }
      return { top: this.lo + k * 2 + 1, hi: this.lo + b * 2 + 2, lo: this.lo + a * 2, max: P[k], sum };
    }
    known(T) { return this.levels.filter(l => l.k <= T).map(l => ({ ...l, taken: l.taken != null && l.taken <= T ? l.taken : null })); }
    /* ATLAS's plans as the planner knew them at T; a finished one stays 90 minutes, a dropped one 10 */
    plans(T) {
      if (!this.PL) return this.feedMock.map(m => ({ ...m, level: m.level, when: m.when }));
      return this.PL.day(this.day, T + EST).map(q => ({ ...q, t0: q.t0 - EST, tOn: q.tOn && q.tOn - EST, tEnd: q.tEnd && q.tEnd - EST }))
        .filter(q => !(q.tEnd && T > q.tEnd + (q.state === 'cancelled' ? 600 : 5400)));
    }
    next() { const n = this.PL && this.PL.next(); return n ? { ...n, mock: n.mock.map(q => ({ ...q, next: true, tOn: null, tEnd: null })) } : null; }
    near(px, T) { let up = null, dn = null; for (const l of this.known(T)) { if (l.px >= px && (!up || l.px < up.px)) up = l; if (l.px < px && (!dn || l.px > dn.px)) dn = l; } return { up, dn }; }
    /* one line in plain words, only from what is known at T */
    say(T, plans) {
      const px = this.price(T), on = plans.find(q => q.state === 'on'), out = [];
      if (on) { const s = on.side === 'long' ? 1 : -1; return `ATLAS would be in: ${pts((on.target - px) * s)} points to the goal, ${pts((px - on.stop) * s)} to the exit.`; }
      const done = plans.find(q => (q.state === 'won' || q.state === 'lost') && T - q.tEnd < 1800); if (done) out.push(done.state === 'won' ? `ATLAS's plan reached its goal: +$${Math.round(done.usd)}.` : `ATLAS's plan was stopped: -$${Math.round(-done.usd)}.`);
      const L = this.known(T), sw = L.filter(l => l.taken && T - l.taken < 1500).sort((a, b) => b.taken - a.taken)[0], { up, dn } = this.near(px, T);
      if (!out.length && sw) out.push(`Price went through ${the(sw.name)} at ${clock(sw.taken)}.`);
      if (!out.length) { const a = up ? up.px - px : 1e9, b = dn ? px - dn.px : 1e9, l = a < b ? up : dn; if (l) out.push(Math.min(a, b) < .5 ? `Price is right at ${the(l.name)}.` : `Price is ${pts(l.px - px)} points ${a < b ? 'under' : 'above'} ${the(l.name)}.`); }
      const R = this.tf[5].filter(b => b.t + 300 <= T).slice(-3), v = px - this.vwap(T);
      if (R.length === 3 && R.every(b => b.rec)) { const k = R.filter(b => b.d > 0).length; out.push(k === 3 ? 'Buyers won the last 3 bars.' : k === 0 ? 'Sellers won the last 3 bars.' : `Buyers won ${k} of the last 3 bars.`); }
      else out.push(Math.abs(v) < 2 ? `${/^Price/.test(out[0] || '') ? 'It' : 'Price'} sits at the day's fair price.` : `${/^Price/.test(out[0] || '') ? 'It' : 'Price'} is ${pts(v)} points ${v > 0 ? 'above' : 'under'} the day's fair price.`);
      return out.join(' ');
    }
    /* everything about one spot (the reader) */
    read(t, T, tf) {
      const B = this.bars(T, tf); if (!B.length) return null; let b = B[0]; for (const x of B) if (x.t <= t) b = x;
      const e = Math.min(T, b.t + tf * 60), L = this.known(e); let n = null; for (const l of L) if (!n || Math.abs(l.px - b.c) < Math.abs(n.px - b.c)) n = l;
      return { ...b, end: e, near: n, gap: n ? n.px - b.c : 0, vwap: this.vwap(e), plans: this.plans(e) };
    }
  }
  Object.assign(G, { Day, EST, SESS, fmt, clock, date, pts, cap, the });
})(typeof window !== 'undefined' ? (window.Dial = window.Dial || {}) : (globalThis.Dial = globalThis.Dial || {}));
