/* The cockpit, part 1: the numbers. No drawing. Times are New York wall time as unix seconds (T); the planner counts real unix seconds. */
(function (G) {
  'use strict';
  const EST = 18000, p2 = n => (n < 10 ? '0' : '') + n;
  G.fmt = (p, d = 2) => p.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  G.int = v => Math.round(v).toLocaleString('en-US');
  G.pts = v => (Math.abs(v) < 10 ? (Math.round(Math.abs(v) * 4) / 4).toString() : G.int(Math.abs(v)));
  G.clock = (t, ap = true) => { const d = new Date(t * 1000), h = d.getUTCHours(); return (h % 12 || 12) + ':' + p2(d.getUTCMinutes()) + (ap ? (h < 12 ? ' AM' : ' PM') : ''); };
  const DN = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  G.date = t => { const d = new Date(t * 1000); return DN[d.getUTCDay()] + ', ' + MN[d.getUTCMonth()] + ' ' + d.getUTCDate(); };
  const cap = s => s[0].toUpperCase() + s.slice(1);
  const NAME = { orh: "First 30 minutes' high", orl: "First 30 minutes' low" }, SHORT = { orh: 'First 30m high', orl: 'First 30m low', pwh: 'Last week high', pwl: 'Last week low' };

  class Day {
    constructor(raw, planner) {
      Object.assign(this, { day: raw.day, t0: raw.t0, normal: raw.normal, news: raw.news, prev: raw.prev, unit: raw.unit, flow: raw.flow || {}, P: planner });
      const p = v => raw.base + v / 4;
      this.min = raw.mins.map(m => ({ t: raw.t0 + m[0] * 60, o: p(m[1]), h: p(m[2]), l: p(m[3]), c: p(m[4]), v: m[5] }));
      const M = this.min; this.tLast = M[M.length - 1].t + 60;
      this.lo = Math.min(...M.map(m => m.l)); this.hi = Math.max(...M.map(m => m.h));
      let pv = 0, vv = 0, h = -1e9, l = 1e9;
      for (const m of M) { pv += (m.h + m.l + m.c) / 3 * m.v; vv += m.v; h = Math.max(h, m.h); l = Math.min(l, m.l); m.vw = pv / vv; m.H = h; m.L = l; }
      this.nyo = raw.t0 + 930 * 60; this.g = {}; for (const tf of [5, 15, 60]) this.g[tf] = this._group(tf);
      this.rows = Math.ceil((this.hi - this.lo) / 2) + 1; this._pv = new Float64Array(this.rows); this._pi = 0;
      const lv = planner.levels(raw.day, null).map(x => ({ id: x.id, name: NAME[x.id] || cap(x.name.replace(/^the /, '')), short: SHORT[x.id] || (/^pd/.test(x.id) ? raw.prev.slice(0, 3) + (x.id === 'pdh' ? ' high' : ' low') : cap(x.name.replace(/^the /, ''))), px: x.px, k: x.k - EST }));
      lv.push({ id: 'pdc', name: raw.prev + "'s close", short: raw.prev.slice(0, 3) + ' close', px: raw.yclose, k: raw.t0 });
      const oi = M.findIndex(m => m.t >= this.nyo); if (oi > 0) lv.push({ id: 'opn', name: 'New York open', short: 'NY open', px: M[oi].o, k: M[oi].t });
      // the same price under two names is one level (the wider name wins); swept = the first minute that trades through it from the inside, after it is known
      const rank = ['pdh', 'pdl', 'onh', 'onl', 'pwh', 'pwl', 'loh', 'lol', 'ash', 'asl', 'orh', 'orl', 'pdc', 'opn'];
      lv.sort((a, b) => rank.indexOf(a.id) - rank.indexOf(b.id));
      this.levels = lv; for (const x of lv) {
        x.taken = null; const up = /h$/.test(x.id), i0 = Math.max(1, M.findIndex(m => m.t >= x.k));
        if (x.id === 'pdc' || x.id === 'opn') continue;
        for (let i = i0; i < M.length; i++) if (up ? M[i].h > x.px && M[i - 1].c <= x.px : M[i].l < x.px && M[i - 1].c >= x.px) { x.taken = M[i].t; break; }
      }
    }
    _group(tf) {
      const s = tf * 60, out = []; let b = null;
      this.min.forEach((m, i) => { const t = Math.floor(m.t / s) * s; if (!b || b.t !== t) out.push(b = { t, o: m.o, h: m.h, l: m.l, c: m.c, v: 0, i, bought: 0, sold: 0, rec: 0, cells: null }); b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.c = m.c; b.v += m.v; b.vw = m.vw; });
      const at = {}; for (const q of out) at[q.t] = q;
      for (const k in this.flow) { const q = at[Math.floor(+k / s) * s]; if (!q) continue; q.rec++; q.cells = q.cells || new Map(); for (const c of this.flow[k].c) { q.bought += c[1]; q.sold += c[2]; const z = q.cells.get(c[0]) || [0, 0]; z[0] += c[1]; z[1] += c[2]; q.cells.set(c[0], z); } }
      return out;
    }
    idx(T) { let a = 0, b = this.min.length; while (a < b) { const m = (a + b) >> 1; this.min[m].t <= T ? a = m + 1 : b = m; } return a - 1; }
    /* the minute forming at T: open, near end, far end, close. Only its four prices are recorded; the glide between them is drawn */
    partial(T) {
      const i = Math.max(0, this.idx(T)), m = this.min[i], f = Math.max(0, Math.min(1, (T - m.t) / 60)), w = m.c >= m.o ? [m.o, m.l, m.h, m.c] : [m.o, m.h, m.l, m.c];
      if (f >= 1) return { i, t: m.t, o: m.o, h: m.h, l: m.l, c: m.c, v: m.v, f };
      const len = [0, 1, 2].map(k => Math.abs(w[k + 1] - w[k])); let d = f * (len[0] + len[1] + len[2]), px = m.o, h = m.o, l = m.o;
      for (let k = 0; k < 3; k++) { const s = Math.min(d, len[k]); px = len[k] ? w[k] + (w[k + 1] - w[k]) * s / len[k] : w[k]; h = Math.max(h, px); l = Math.min(l, px); d -= s; if (d <= 0) break; }
      return { i, t: m.t, o: m.o, h, l, c: Math.round(px * 4) / 4, cf: px, v: m.v * f, f };
    }
    price(T) { return this.partial(T).c; }
    bars(T, tf) {
      const all = this.g[tf]; if (T >= this.tLast) return all;
      const p = this.partial(T), s = tf * 60, bt = Math.floor(p.t / s) * s; let n = Math.min(all.length, Math.ceil((bt - this.t0) / s) + 1); while (n > 0 && all[n - 1].t >= bt) n--;
      const out = all.slice(0, n), q = all[n], b = { t: bt, o: q.o, h: p.h, l: p.l, c: p.cf ?? p.c, v: p.v, rec: 0, live: true, vw: this.min[Math.max(0, p.i - 1)].vw, i: q.i };
      for (let i = q.i; i < p.i; i++) { const m = this.min[i]; b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.v += m.v; }
      out.push(b); return out;
    }
    /* volume at price: every minute's contracts spread evenly over the 2-point rows it covered, closed minutes only */
    profile(T) {
      const n = T >= this.tLast ? this.min.length : Math.max(0, this.idx(T)); if (n < this._pi) { this._pv.fill(0); this._pi = 0; } if (n === this._pi && this._pr) return this._pr;
      for (; this._pi < n; this._pi++) { const m = this.min[this._pi], a = Math.floor((m.l - this.lo) / 2), b = Math.floor((m.h - this.lo) / 2), q = m.v / (b - a + 1); for (let k = a; k <= b; k++) this._pv[k] += q; }
      const V = this._pv; let mx = 0, top = 0, sum = 0; for (let k = 0; k < V.length; k++) { sum += V[k]; if (V[k] > mx) { mx = V[k]; top = k; } }
      let a = top, b = top, got = mx; while (got < sum * .7 && (a > 0 || b < V.length - 1)) { const u = b < V.length - 1 ? V[b + 1] : -1, d = a > 0 ? V[a - 1] : -1; if (u >= d) got += V[++b]; else got += V[--a]; }
      const px = k => this.lo + k * 2 + 1; return this._pr = { v: V, max: mx, sum, top: Math.round(px(top) * 4) / 4, a: this.lo + a * 2, b: this.lo + (b + 1) * 2, px };
    }
    vwap(T) { return this.min[Math.max(0, this.idx(T) - (T >= this.tLast ? 0 : 1))].vw; }
    slot(T) { return Math.max(0, Math.min(275, Math.floor((Math.min(T, this.tLast - 1) - this.t0) / 300))); }
    /* speed = the average 1-minute range of the last 5 closed minutes, against the middle 1-minute range at this clock time over the 20 sessions before */
    speed(T) { const i = T >= this.tLast ? this.min.length - 1 : Math.max(0, this.idx(T) - 1); let s = 0, n = 0; for (let k = Math.max(0, i - 4); k <= i; k++) { s += this.min[k].h - this.min[k].l; n++; } const pm = s / n, nm = this.normal.min[this.slot(this.min[i].t)]; return { pm, nm, x: pm / nm }; }
    range(T) { const p = this.partial(T), q = this.min[Math.max(0, p.i - 1)], H = Math.max(p.h, p.i ? q.H : p.h), L = Math.min(p.l, p.i ? q.L : p.l); return { hi: H, lo: L, r: H - L, day: this.normal.day, now: this.normal.sofar[this.slot(T)] }; }
    /* bought and sold: totals per closed 5-minute bar, only where they were recorded */
    fight(T, n) { const g = this.g[5]; let k = g.length - 1; while (k >= 0 && g[k].t + 300 > T && !(T >= this.tLast)) k--; const last = g.slice(Math.max(0, k - n + 1), k + 1).filter(b => b.rec); if (last.length < n || n > 500) { if (n < 500) return null; }
      let b = 0, s = 0; const day = n > 500 ? g.slice(0, k + 1).filter(q => q.rec) : last; if (!day.length) return null; for (const q of day) { b += q.bought; s += q.sold; } return { bought: b, sold: s, d: b - s, n: day.length, bars: day }; }
    known(T) { const seen = new Set(), out = []; for (const x of this.levels) if (x.k <= T && !seen.has(x.px)) { seen.add(x.px); out.push({ ...x, taken: x.taken != null && x.taken <= T ? x.taken : null }); } return out; }
    around(T) { const px = this.price(T), pr = this.profile(T), L = this.known(T).map(x => ({ ...x, d: x.px - px })); L.push({ id: 'vwap', name: "Day's fair price", short: 'Fair price', px: Math.round(this.vwap(T) * 4) / 4 }, { id: 'top', name: 'Most traded price', short: 'Most traded', px: pr.top }); for (const x of L) x.d = x.px - px; return L.sort((a, b) => b.px - a.px); }
    session(T) { const m = Math.floor((T - this.t0) / 60); return m < 480 ? 'Asia' : m < 930 ? 'London' : m < 1320 ? 'New York' : 'After hours'; }
    plans(T) {
      if (T >= this.tLast && this.next) return this.next.mock.map(m => ({ ...m, future: true }));
      const px = this.price(T), O = { on: 0, won: 1, lost: 1, close: 2, waiting: 3, cancelled: 4 };
      return this.P.day(this.day, T + EST).filter(m => { const age = T + EST - (m.tEnd || 0); return !m.tEnd || (m.state === 'cancelled' ? age < 240 : age < 1800); }).map(m => ({ ...m, tOn: m.tOn && m.tOn - EST, tEnd: m.tEnd && m.tEnd - EST, t0: m.t0 - EST }))
        .sort((a, b) => O[a.state] - O[b.state] || (a.odds ? 0 : 1) - (b.odds ? 0 : 1) || Math.abs(a.px - px) - Math.abs(b.px - px));
    }
    /* what matters now: two short sentences, by rule: news close by, then a level just swept, then the nearest level; then who won, else the speed */
    matters(T) {
      const px = this.price(T), L = this.known(T).filter(x => x.id !== 'opn' && x.id !== 'pdc'), nw = this.news.find(n => n[0] - T < 1800 && n[0] - T > -900), done = T >= this.tLast; let a;
      const sw = L.filter(x => x.taken && T - x.taken < 900).sort((x, y) => y.taken - x.taken)[0], nr = L.filter(x => !x.taken).sort((x, y) => Math.abs(x.px - px) - Math.abs(y.px - px))[0];
      const on = this.plans(T).find(m => m.state === 'on' && !m.future);
      if (on) { const g = Math.round((px - on.entry) * (on.side === 'long' ? 1 : -1) * 2); a = `Plan ${g < 0 ? 'down' : 'up'} $${Math.abs(g)}. Goal ${G.pts(on.target - px)} points away, stop ${G.pts(px - on.stop)}.`; }
      else if (nw) a = nw[0] > T ? `${nw[1]} in ${Math.ceil((nw[0] - T) / 60)} min, at ${G.clock(nw[0])}.` : `${nw[1]} came out at ${G.clock(nw[0])}.`;
      else if (sw && !done) a = `Price went through ${low(sw.name)} at ${G.clock(sw.taken, false)}.`;
      else if (nr && Math.abs(nr.px - px) <= 250) a = Math.abs(nr.px - px) < .5 ? `Price is at ${low(nr.name)}.` : `Price is ${G.pts(nr.px - px)} points ${nr.px > px ? 'under' : 'above'} ${low(nr.name)}.`;
      else a = `Price is ${G.pts(px - this.vwap(T))} points ${px > this.vwap(T) ? 'above' : 'under'} the day's fair price.`;
      const f = this.fight(T, 999), s = this.speed(T); let b;
      if (f) { const bs = f.bars, w = Math.sign(bs[bs.length - 1].bought - bs[bs.length - 1].sold); let k = 0; while (k < bs.length && Math.sign(bs[bs.length - 1 - k].bought - bs[bs.length - 1 - k].sold) === w) k++; b = `${w > 0 ? 'Buyers' : 'Sellers'} won the last ${k > 1 ? k + ' bars' : 'bar'}.`; }
      else b = s.x > 1.25 ? `It moves ${s.x.toFixed(1)} times as fast as normal.` : s.x < .75 ? 'It moves slower than normal.' : 'Its speed is normal for this hour.';
      return [a, b];
    }
  }
  const low = n => /^(Overnight|Asia|London|First|Evening)/.test(n) ? 'the ' + (/^(First|Overnight|Evening)/.test(n) ? n[0].toLowerCase() + n.slice(1) : n) : n[0] === 'L' && /^Last/.test(n) ? 'l' + n.slice(1) : n;
  G.low = low; G.Day = Day; G.EST = EST;
  if (typeof module === 'object') module.exports = G;
})(typeof window !== 'undefined' ? (window.CP = window.CP || {}) : {});
