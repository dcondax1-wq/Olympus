/* The front line, part 1: the numbers. No drawing, no page. Times are New York wall time as unix seconds.
   new FrontModel.Day(raw, planner): what was known at any second T of a recorded day. feed(f) takes the shared chartdata.js shape. */
(function (root) {
  'use strict';
  const BK = 2, HOUR = 3600, M = {};
  const clamp = M.clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = M.mix = (a, b, f) => a + (b - a) * f;
  const f0 = M.f0 = (x) => Math.round(x).toLocaleString('en-US'), f2 = M.f2 = (x) => x.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  M.px = (x) => x % 1 ? f2(x) : f0(x);
  M.pts = (x) => (Math.round(x * 4) / 4).toLocaleString('en-US', { maximumFractionDigits: 2 });
  const mod = M.mod = (t) => Math.floor(t / 60) % 1440;
  M.hm = (t, ap) => { const m = mod(t), h = Math.floor(m / 60); return (h % 12 || 12) + ':' + String(m % 60).padStart(2, '0') + (ap === false ? '' : h < 12 ? ' AM' : ' PM'); };
  const cap = M.cap = (s) => s[0].toUpperCase() + s.slice(1);
  const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  M.date = (day) => { const d = new Date(day + 'T12:00:00Z'); return WD[d.getUTCDay()] + ' ' + MO[d.getUTCMonth()] + ' ' + d.getUTCDate(); };
  const low = M.low = (x) => /day's /.test(x) ? x : 'the ' + x.replace(/^The /, '').replace(/^(Overnight|First|Evening)/, (y) => y.toLowerCase());
  M.SESSIONS = [['Asia', -4, 0], ['London', 2, 5], ['New York', 9.5, 16]];                    // the same hours the levels "Asia high", "London low" are taken from

  function unpack(r) {
    const p = (q) => r.base + q / 4, bars = r.bars.map((b) => {
      const o = { t: r.t0 + b[0] * 300, o: p(b[1]), h: p(b[2]), l: p(b[3]), c: p(b[4]), v: b[5], d: null, b: null, s: null, k0: null, f: null };
      if (b.length > 6) { o.k0 = b[6]; o.f = b[7]; o.b = o.s = 0; for (let i = 0; i < o.f.length; i += 2) { o.b += o.f[i]; o.s += o.f[i + 1]; } o.micro = o.v; o.v = o.b + o.s; o.d = o.b - o.s; }
      return o; });
    const mins = []; for (let i = 0; i < r.mins.length; i += 6) mins.push({ t: r.t0 + r.mins[i] * 60, o: p(r.mins[i + 1]), h: p(r.mins[i + 2]), l: p(r.mins[i + 3]), c: p(r.mins[i + 4]), v: r.mins[i + 5] });
    return { day: r.day, name: r.name, t0: r.t0, off: r.off, close: r.close, news: r.news, bars, mins };
  }
  /** the shared shape of docs/CHART_1225.md (nq/chartdata.js) -> the same thing; without minutes the bars themselves are the path */
  function feed(f) {
    const bars = f.bars.map((x) => { const o = { t: x.t, o: x.o, h: x.h, l: x.l, c: x.c, v: x.v || 0, d: null, b: null, s: null, k0: null, f: null };
      if (x.cells && x.cells.length) { const n = x.cells.length; o.k0 = x.cells[0][0]; o.f = new Array(((x.cells[n - 1][0] - o.k0) / BK + 1) * 2).fill(0); o.b = o.s = 0;
        for (const c of x.cells) { const i = (c[0] - o.k0) / BK * 2; o.f[i] += c[1]; o.f[i + 1] += c[2]; o.b += c[1]; o.s += c[2]; } o.v = o.b + o.s; o.d = o.b - o.s; } return o; });
    return { day: f.day, name: '', t0: bars[0].t, off: f.off == null ? 18000 : f.off, close: null, news: f.news || [], bars, mins: f.mins || bars, levels: f.levels, step: f.mins ? 60 : 300, mode: f.mode, words: f.words };
  }

  class Day {
    constructor(raw, planner) {
      Object.assign(this, Array.isArray(raw.mins) && typeof raw.mins[0] === 'number' ? unpack(raw) : feed(raw)); this.P = planner; this.step = this.step || 60;
      const B = this.bars, n = B.length; this.t1 = B[n - 1].t + 300; this.hi = -1e9; this.lo = 1e9;
      for (const b of B) { this.hi = Math.max(this.hi, b.h); this.lo = Math.min(this.lo, b.l); }
      this.k0 = Math.floor(this.lo / BK) * BK - 40; this.rows = Math.ceil((this.hi - this.k0) / BK) + 21;
      this.slots = Math.round((this.t1 - this.t0) / 300); this.slot = new Int32Array(this.slots).fill(-1); B.forEach((b, i) => { this.slot[(b.t - this.t0) / 300] = i; });
      this.flow0 = (B.find((b) => b.f) || {}).t || null;                      // the first bar with bought and sold
      // running fair price: every minute's middle price weighted by its volume, since 18:00
      let pv = 0, sv = 0; this.fair = this.mins.map((m) => { pv += (m.h + m.l + m.c) / 3 * m.v; sv += m.v; return sv ? pv / sv : m.c; });
      this.d0 = Date.parse(this.day + 'T00:00:00Z') / 1000; this.open = this.d0 + 9.5 * HOUR; this._c = {};
      this.levels = this.makeLevels();
    }
    real(T) { return T + this.off; }
    minAt(T) { const m = this.mins; let a = 0, b = m.length; while (a < b) { const q = (a + b) >> 1; if (m[q].t < T) a = q + 1; else b = q; } return a - 1; }   // the last minute that began before T
    makeLevels() {
      const L = [], add = (id, name, px, from, side) => { if (px != null) L.push({ id, name, px, from, side }); };
      if (this.levels) this.levels.forEach((l) => add(l.id, l.name, l.px, l.from || this.t0, l.side));
      else if (this.P) for (const l of this.P.levels(this.day)) if (!/^pw/.test(l.id)) add(l.id, cap(l.name.replace(/^the /, '')), l.px, l.k - this.off, /h$/.test(l.id) ? 'above' : 'below');
      if (this.close) { const c = this.close; add('pdc', c.name + "'s close", c.px, this.t0, null); }
      const o = this.bars[this.slot[(this.open - this.t0) / 300]]; if (o) add('open', 'The open', o.o, this.open, null);
      for (const l of L) {                                                    // broken = the first minute that trades beyond it; held = came within 6 points and turned without trading through
        l.taken = null; l.held = [];
        if (!l.side) continue; const up = l.side === 'above'; let near = false;
        for (const m of this.mins) { if (m.t < l.from) continue; if (up ? m.h > l.px : m.l < l.px) { l.taken = m.t; break; }
          const g = up ? l.px - m.h : m.l - l.px; if (g <= 6 && !near) { near = true; l.held.push(m.t); } else if (g > 25) near = false; }
        if (l.taken && l.held.length && l.taken - l.held[l.held.length - 1] < 900) l.held.pop();   // the last approach is the one that broke it
      }
      const by = {}; return L.filter((l) => { const e = by[l.px]; if (e && Math.abs(e.from - l.from) < 86400) { (e.also = e.also || []).push(l); l.dup = e; } else by[l.px] = l; return true; });
    }
    /** the walls known at T, one per price (the newest name wins, the others are kept in .also) */
    walls(T) {
      const by = {}; for (const l of this.levels) { if (l.from > T) continue; const w = { id: l.id, name: l.name, px: l.px, from: l.from, side: l.side, taken: l.taken != null && l.taken <= T ? l.taken : null, held: l.held.filter((t) => t <= T) };
        const e = by[l.px]; if (e) { e.also.push(w); if (e.taken == null && w.taken != null) e.taken = w.taken; } else by[l.px] = Object.assign(w, { also: [] }); }
      return Object.values(by).sort((a, b) => b.px - a.px);
    }
    /** closed bars at T = count, and the forming one from its minutes (its bought and sold are known only when it closes) */
    at(T) {
      if (this._c.T === T) return this._c; const B = this.bars; let n = 0, a = 0, b = B.length; while (a < b) { const q = (a + b) >> 1; if (B[q].t + 300 <= T) a = q + 1; else b = q; } n = a;
      let form = null, nb = B[n];
      if (nb && nb.t < T) for (let i = Math.max(0, this.minAt(nb.t + 1)); i < this.mins.length; i++) { const m = this.mins[i]; if (m.t < nb.t) continue; if (m.t >= T || m.t >= nb.t + 300) break;
        const f = clamp((T - m.t) / this.step, 0, 1), up = m.c >= m.o, P = [m.o, up ? m.l : m.h, up ? m.h : m.l, m.c], k = f * 3, j = Math.min(2, Math.floor(k)), g = k - j, c = f >= 1 ? m.c : mix(P[j], P[j + 1], g * g * (3 - 2 * g));
        let h = Math.max(m.o, c), l = Math.min(m.o, c); for (let q = 1; q <= j; q++) { h = Math.max(h, P[q]); l = Math.min(l, P[q]); }
        if (!form) form = { t: nb.t, o: m.o, h, l, c, v: m.v * f, d: null, b: null, s: null, f: null, forming: true }; else { form.h = Math.max(form.h, h); form.l = Math.min(form.l, l); form.c = c; form.v += m.v * f; } }
      const last = form ? form.c : n ? B[n - 1].c : B[0].o;
      return (this._c = { T, n, form, last, lastT: Math.min(T, this.t1) });
    }
    /** bars of tf minutes known at T, whole clock periods */
    group(T, tf) {
      const s = this.at(T), key = tf + ':' + s.n; let G = this._g && this._g.key === key ? this._g.v : null;
      const join = (g, b) => { if (!g || g.t !== Math.floor(b.t / tf / 60) * tf * 60) return { t: Math.floor(b.t / tf / 60) * tf * 60, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v, b: b.b, s: b.s, d: b.d, part: [b], forming: !!b.forming };
        const x = { ...g, h: Math.max(g.h, b.h), l: Math.min(g.l, b.l), c: b.c, v: g.v + b.v, part: g.part.concat(b), forming: g.forming || !!b.forming }; if (b.forming) return x; x.b = g.b == null || b.b == null ? null : g.b + b.b; x.s = g.s == null || b.s == null ? null : g.s + b.s; x.d = x.b == null ? null : x.b - x.s; return x; };
      if (!G) { G = []; for (let i = 0; i < s.n; i++) { const g = G[G.length - 1], x = join(g, this.bars[i]); if (g && x.t === g.t) G[G.length - 1] = x; else G.push(x); } this._g = { key, v: G }; }
      if (!s.form) return G; const g = G[G.length - 1], x = join(g, s.form); return g && x.t === g.t ? G.slice(0, -1).concat(x) : G.concat(x);
    }
    /** contracts bought / sold at each 2-point price in bars[a..b) : [k -> [bought, sold]] as two arrays over this.rows */
    sum(a, b) { const B = new Float64Array(this.rows), S = new Float64Array(this.rows); for (let i = a; i < b; i++) { const x = this.bars[i]; if (x.f) { const q = (x.k0 - this.k0) / BK; for (let j = 0; j < x.f.length; j += 2) { B[q + j / 2] += x.f[j]; S[q + j / 2] += x.f[j + 1]; } } } return { B, S }; }
    /** volume by price so far, the most traded price and the value area (the 70% of the volume around it) */
    profile(T) {
      const n = this.at(T).n; if (this._p && this._p.n === n) return this._p; const { B, S } = this.sum(0, n); let tot = 0, top = 0;
      for (let i = 0; i < this.rows; i++) { tot += B[i] + S[i]; if (B[i] + S[i] > B[top] + S[top]) top = i; }
      let a = top, b = top, got = B[top] + S[top]; const v = (i) => i < 0 || i >= this.rows ? -1 : B[i] + S[i];
      while (got < tot * 0.7) { const u = v(b + 1) + Math.max(0, v(b + 2)), d = v(a - 1) + Math.max(0, v(a - 2)); if (u >= d) { got += Math.max(0, v(b + 1)) + Math.max(0, v(b + 2)); b += 2; } else { got += Math.max(0, v(a - 1)) + Math.max(0, v(a - 2)); a -= 2; } }
      return (this._p = { n, B, S, tot, max: v(top), poc: tot ? this.k0 + top * BK : null, va: tot ? [this.k0 + a * BK, this.k0 + b * BK + BK] : null });
    }
    /** bought / sold of the last closed bar, the clock hour and the day so far */
    tug(T) {
      const n = this.at(T).n, B = this.bars, add = (a, b) => { let x = 0, y = 0, k = 0; for (let i = a; i < b; i++) if (B[i].f) { x += B[i].b; y += B[i].s; k++; } return k ? { b: x, s: y, d: x - y, n: k } : null; };
      if (!n) return { bar: null, hour: null, day: null }; const h = Math.floor(B[n - 1].t / HOUR) * HOUR; let i = n; while (i > 0 && B[i - 1].t >= h) i--;
      return { bar: add(n - 1, n), hour: add(i, n), day: add(0, n), barT: B[n - 1].t, hourT: h };
    }
    fairAt(T) { const i = this.minAt(T); return i < 0 ? null : this.fair[i]; }
    /** ATLAS's plans as the planner knew them at T */
    plans(T) {
      if (!this.P) return []; const k = this.at(T).n + ':' + Math.floor(T / 60); if (this._pl && this._pl.k === k) return this._pl.v;
      const v = this.P.day(this.day, this.real(T)).map((m) => this.plan(m)); this._pl = { k, v }; return v;
    }
    plan(m, next) { const alive = m.state === 'waiting' || m.state === 'close' || m.state === 'on'; return { ...m, next: !!next, alive, uid: (next || this.day) + m.id, dr: m.side === 'long' ? 1 : -1, on: m.tOn == null ? null : m.tOn - 1 - this.off, end: m.tEnd == null ? null : m.tEnd - this.off, ready: !!m.odds && m.target != null }; }
    next() { const x = this.P && this.P.next(); return x ? { ...x, mock: x.mock.map((m) => this.plan(m, x.day)) } : null; }

    /** what matters now: one or two short sentences, all from the data known at T */
    now(T) {
      const s = this.at(T), W = this.walls(T).filter((w) => w.side || w.id === 'pdc'), out = [], B = this.bars, n = s.n; let best = null;
      for (const w of W) { const g = Math.abs(w.px - s.last); if (!best || g < best.g) best = { w, g }; }
      const fresh = W.filter((w) => w.taken != null && T - w.taken < 1500).sort((a, b) => b.taken - a.taken)[0];
      if (fresh) { const back = (fresh.side === 'above') === (s.last < fresh.px); out.push(`${fresh.name} broke at ${M.hm(fresh.taken)}` + (back ? ', and price is already back.' : `, price is ${M.pts(Math.abs(s.last - fresh.px))} points past it.`)); }
      else if (best && best.g > 250) out.push(`Price is ${s.last < best.w.px ? 'under' : 'over'} every wall of the day.`);
      else if (best) out.push(best.g < 1 ? `Price is right at ${low(best.w.name)}.` : `Price is ${f0(best.g)} points ${s.last < best.w.px ? 'under' : 'over'} ${low(best.w.name)}.`);
      const nw = this.news.filter((q) => q[0] <= T && T - q[0] < 1500); if (nw.length) { out.length = 0; out.push(`${M.hm(nw[0][0], false)} news: ${nw.sort((a, b) => (a[2] === 'high' ? 0 : 1) - (b[2] === 'high' ? 0 : 1))[0][1]}${nw.length > 1 ? ` and ${nw.length - 1} more` : ''}.`); }
      let run = 0, side = 0; for (let i = n - 1; i >= 0 && B[i].d != null && B[i].d !== 0; i--) { const q = Math.sign(B[i].d); if (!side) side = q; if (q !== side) break; run++; }
      const day = this.tug(T).day, who = (x) => x > 0 ? 'Buyers' : 'Sellers';
      const z = B[n - 1], odd = z && z.d && Math.abs(z.d) / z.v > .05 && Math.sign(z.c - z.o) === -Math.sign(z.d) && Math.abs(z.c - z.o) > 12;   // one side pushed clearly harder and price still went the other way
      if (odd) { const o0 = out[0]; out.length = 0; if (o0.length < 42) out.push(o0); }
      if (odd) out.push(`${who(z.d)} pushed harder last bar, yet price ${z.c < z.o ? 'fell' : 'rose'} ${f0(Math.abs(z.c - z.o))} points.`);
      else if (run >= 2) out.push(`${who(side)} won the last ${run} bars.`); else if (run === 1) out.push(`${who(side)} won the last bar.`);
      if (day && Math.abs(day.d) / (day.b + day.s) > 0.004 && !fresh && !odd && out.join(' ').length < 62) { const same = side && Math.sign(day.d) === side; out.push(same ? `They lead the day by ${f0(Math.abs(day.d))}.` : `${who(day.d)} lead the day by ${f0(Math.abs(day.d))}.`); }
      if (!day) out.push('Bought and sold are not recorded yet.');
      return out.join(' ');
    }
    /** everything about one spot (the reader) */
    spot(t, px, T, tf) {
      const G = this.group(T, tf), b = G.find((x) => t >= x.t && t < x.t + tf * 60) || null; let near = null;
      for (const w of this.walls(Math.max(t, Math.min(T, b ? b.t + tf * 60 : T)))) { const g = px - w.px; if (!near || Math.abs(g) < Math.abs(near.g)) near = { w, g }; }
      let row = null; if (b) for (const p of b.part) if (p.f) { row = row || [0, 0]; const i = Math.floor((px - p.k0) / BK) * 2; if (i >= 0 && i < p.f.length) { row[0] += p.f[i]; row[1] += p.f[i + 1]; } }
      return { b, near, row, k: Math.floor(px / BK) * BK, plans: b ? this.plans(Math.min(T, b.t + tf * 60)) : null };
    }
  }
  M.Day = Day; M.BK = BK; root.FrontModel = M; if (typeof module !== 'undefined') module.exports = M;
})(typeof window !== 'undefined' ? window : globalThis);
