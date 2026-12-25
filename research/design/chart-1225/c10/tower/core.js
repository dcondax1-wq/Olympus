/* The tower, part 1: the numbers. No drawing, no page: works in node too. Times are real unix seconds; clock() says New York time.
   The rule of the beam: every floor votes with ITS OWN last closed candle: did it close above or under the level? Two floors that vote the same are joined by light. */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.TOWER = make(); })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const TFS = [60, 15, 5, 1], NAMES = ['1 hour', '15 minutes', '5 minutes', '1 minute'], SHORT = ['1h', '15m', '5m', '1m'], ROW = 2;
  const offs = {};
  function nyOff(t) {
    const k = Math.floor(t / 3600);
    if (offs[k] === undefined) { const p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric' }).formatToParts(new Date(k * 3600e3)).forEach(x => { p[x.type] = +x.value; }); offs[k] = Date.UTC(p.year, p.month - 1, p.day, p.hour) / 1000 - k * 3600; }
    return offs[k];
  }
  const p2 = n => (n < 10 ? '0' : '') + n;
  function clock(t, ap = true) { const m = Math.floor((t + nyOff(t)) / 60) % 1440, h = Math.floor(m / 60); return (h % 12 || 12) + ':' + p2(m % 60) + (ap ? (h < 12 ? ' AM' : ' PM') : ''); }
  const fmt = (p, d = 2) => p.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const px = p => fmt(p, p % 1 ? 2 : 0), usd = v => (v < 0 ? '-$' : '$') + fmt(Math.abs(v), 0);
  const cap = s => s[0].toUpperCase() + s.slice(1);
  const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const dow = d => WD[new Date(d + 'T12:00:00Z').getUTCDay()], dshort = d => dow(d).slice(0, 3) + ' ' + MO[+d.slice(5, 7) - 1] + ' ' + +d.slice(8);

  /* raw = one day of data.js, or the shared feed shape ({bars, levels, ...}, nq/chartdata.js) New York wall time as in the brief) */
  class Day {
    constructor(raw, planner) {
      if (raw.bars) { const u = t => t && t - nyOff(t - nyOff(t)); raw = { ...raw, bars: raw.bars.map(b => ({ ...b, t: u(b.t) })), levels: (raw.levels || []).map(l => ({ ...l, taken: u(l.taken) || null, from: u(l.from) })), mock: (raw.mock || []).map(m => ({ ...m, tOn: u(m.tOn) || null, tEnd: u(m.tEnd) || null })) }; const f = raw.bars[0].t, l = f + nyOff(f) + 21600; raw.t0 = f - (l - Math.floor(l / 86400) * 86400); }
      this.day = raw.day; this.PL = planner || null; this.isLast = raw.isLast; this.feed = raw.bars ? raw : null;
      const p = v => raw.base + v / 4;
      this.unit = raw.unit || (raw.day > '2026-10-16' ? 'MNQ' : 'NQ');
      this.step = raw.bars ? raw.tf * 60 : 60;
      this.min = raw.bars ? raw.bars.map(b => ({ t: b.t, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v || 0 })) : raw.mins.map(m => ({ t: raw.t0 + m[0] * 60, o: p(m[1]), h: p(m[2]), l: p(m[3]), c: p(m[4]), v: m[5] }));
      this.t0 = raw.t0 || this.min[0].t; const M = this.min, n = M.length;
      this.end = M[n - 1].t + this.step; this.news = raw.news || []; this.prevClose = raw.prevClose; this.prevCloseAt = raw.prevCloseAt || '';
      this.lo = Math.min(...M.map(m => m.l)); this.hi = Math.max(...M.map(m => m.h));
      const midnight = this.t0 + 6 * 3600; this.london = midnight + 2 * 3600; this.ny = midnight + 9.5 * 3600; this.close = midnight + 16 * 3600;
      this.cells = {};
      if (raw.bars) raw.bars.forEach(b => { if (b.cells) this.cells[b.t] = b.cells; });
      else for (const k in raw.cells) { const [b0, f] = raw.cells[k], L = []; for (let i = 0; i < f.length; i += 3) L.push([b0 + f[i] * ROW, f[i + 1], f[i + 2]]); this.cells[k] = L; }
      this.flow = {}; for (const k in this.cells) { let b = 0, s = 0; for (const c of this.cells[k]) { b += c[1]; s += c[2]; } this.flow[k] = [b, s]; }
      this.tf = {}; for (const f of TFS) this.tf[f] = this._group(f, n);
      this.vw = new Float64Array(n); let a = 0, b = 0;
      for (let i = 0; i < n; i++) { const m = M[i]; a += (m.h + m.l + m.c) / 3 * m.v; b += m.v; this.vw[i] = b ? a / b : m.c; }
      this.row0 = Math.floor(this.lo / ROW) * ROW; this.rows = Math.ceil((this.hi - this.row0) / ROW) + 1; this._pv = new Float64Array(this.rows); this._pi = 0; this._pk = null; this._lk = null; this._mk = null;
    }
    _group(f) {
      const s = f * 60, out = []; let b = null;
      for (const m of this.min) { const t = Math.floor(m.t / s) * s; if (!b || b.t !== t) { out.push(b = { t, o: m.o, h: m.h, l: m.l, c: m.c, v: 0, b: 0, s: 0, rec: 0, end: t + s }); } b.h = Math.max(b.h, m.h); b.l = Math.min(b.l, m.l); b.c = m.c; b.v += m.v; }
      if (f >= 5) for (const x of out) for (let t = x.t; t < x.end; t += 300) if (this.flow[t]) { x.b += this.flow[t][0]; x.s += this.flow[t][1]; x.rec++; }
      return out;
    }
    idx(T) { let a = 0, b = this.min.length; while (a < b) { const m = (a + b) >> 1; this.min[m].t < T ? a = m + 1 : b = m; } return a; }   // minutes started before T
    /* the minute forming at T, walked open -> near end -> far end -> close */
    partial(T) {
      const i = this.idx(T) - 1; if (i < 0) return null; const m = this.min[i], f = Math.min(1, (T - m.t) / this.step); if (f >= 1) return { i, ...m };
      const w = m.c >= m.o ? [m.o, m.l, m.h, m.c] : [m.o, m.h, m.l, m.c], len = [0, 1, 2].map(k => Math.abs(w[k + 1] - w[k])); let d = f * (len[0] + len[1] + len[2]), p = m.o, h = m.o, l = m.o;
      for (let k = 0; k < 3 && d > 0; k++) { const s = Math.min(d, len[k]); p = len[k] ? w[k] + (w[k + 1] - w[k]) * s / len[k] : w[k]; h = Math.max(h, p); l = Math.min(l, p); d -= s; }
      return { i, t: m.t, o: m.o, h, l, c: p, v: m.v * f };
    }
    price(T) { const p = this.partial(T); return p ? Math.round(p.c * 4) / 4 : this.min[0].o; }
    /* candles of one floor as known at T; the last may still be forming (live: true) */
    bars(f, T) {
      const all = this.tf[f]; if (T >= this.end) return all; const p = this.partial(T); if (!p) return [];
      const s = f * 60, bt = Math.floor(p.t / s) * s; let a = 0, b = all.length; while (a < b) { const m = (a + b) >> 1; all[m].t < bt ? a = m + 1 : b = m; }
      if (T >= all[a].end) return all.slice(0, a + 1);
      const out = all.slice(0, a), q = { t: bt, end: bt + s, o: 0, h: -1e9, l: 1e9, c: p.c, v: 0, b: 0, s: 0, rec: 0, live: true };
      for (let i = p.i; i >= 0 && this.min[i].t >= bt; i--) { const m = i === p.i ? p : this.min[i]; q.o = m.o; q.h = Math.max(q.h, m.h); q.l = Math.min(q.l, m.l); q.v += m.v; }
      if (f >= 5) for (let t = bt; t + 300 <= T; t += 300) if (this.flow[t]) { q.b += this.flow[t][0]; q.s += this.flow[t][1]; q.rec++; }
      out.push(q); return out;
    }
    /* the last CLOSED candle of a floor at T */
    closed(f, T) { const all = this.tf[f]; let a = 0, b = all.length; while (a < b) { const m = (a + b) >> 1; all[m].end <= T ? a = m + 1 : b = m; } return a ? all[a - 1] : null; }
    /* volume at price: each minute's contracts spread evenly over the 2-point rows it covered. {v, max, poc (most traded price), lo, hi (value area = 70%)} */
    profile(T) {
      const n = this.idx(T + 1 - this.step); if (this._pk && this._pk.n === n) return this._pk;
      if (n < this._pi) { this._pv.fill(0); this._pi = 0; }
      for (; this._pi < n; this._pi++) { const m = this.min[this._pi], a = Math.floor((m.l - this.row0) / ROW), b = Math.floor((m.h - this.row0) / ROW), q = m.v / (b - a + 1); for (let k = a; k <= b; k++) this._pv[k] += q; }
      let mi = 0, tot = 0; const V = this._pv; for (let k = 0; k < V.length; k++) { tot += V[k]; if (V[k] > V[mi]) mi = k; }
      let a = mi, b = mi, sum = V[mi]; while (sum < tot * .7 && (a > 0 || b < V.length - 1)) { const d = a > 0 ? V[a - 1] : -1, u = b < V.length - 1 ? V[b + 1] : -1; if (u >= d) sum += V[++b]; else sum += V[--a]; }
      return this._pk = { n, v: V, max: V[mi] || 1, tot, poc: this.row0 + (mi + .5) * ROW, lo: this.row0 + a * ROW, hi: this.row0 + (b + 1) * ROW };
    }
    vwap(T) { const i = this.idx(T) - 1; return i < 0 ? this.min[0].o : this.vw[i]; }
    levels(T) {
      const k = Math.floor(T / 60); if (this._lk && this._lk.k === k) return this._lk.L; let L = [];
      if (this.feed) L = (this.feed.levels || []).map(x => ({ ...x, from: x.from || this.t0 }));
      else if (this.PL) L = this.PL.levels(this.day, T).map(x => ({ id: x.id, name: x.name.replace(/^the /, ''), px: x.px, from: x.k, taken: x.taken && this.cross(x.px, x.taken - 300) }));
      if (this.prevClose) L.push({ id: 'pc', name: this.prevClose[0], px: this.prevClose[1], from: this.t0 });
      if (T >= this.ny) { const m = this.min[this.idx(this.ny + 1) - 1]; if (m && m.t === this.ny) L.push({ id: 'op', name: "New York's open", px: m.o, from: this.ny }); }
      if (T >= this.close || (T >= this.end && !this.feed)) { let h = -1e9, l = 1e9; for (const m of this.min) if (m.t >= this.ny && m.t < this.close) { h = Math.max(h, m.h); l = Math.min(l, m.l); } if (h > 0) { L.push({ id: 'dh', name: dow(this.day) + "'s high", px: h, from: this.end }, { id: 'dl', name: dow(this.day) + "'s low", px: l, from: this.end }); } }
      const out = []; for (const x of L) { const same = out.find(y => y.px === x.px); if (same) { if (!same.also) same.also = x.name; } else { x.name = cap(x.name); out.push(x); } }
      this._lk = { k, L: out }; return out;
    }
    /* the exact minute a level was first traded through, inside the 5-minute bar the planner names */
    cross(p, t) { const i = this.idx(t + 1) - 1, a = this.min[Math.max(0, i - 1)].c; for (let k = i; k < this.min.length && this.min[k].t < t + 300; k++) if (a < p ? this.min[k].h > p : this.min[k].l < p) return this.min[k].t; return t; }
    /* what each floor says about a price: +1 its last closed candle closed above, -1 under, 0 exactly on it; poke = that candle's wick went through and came back */
    votes(p, T) { return TFS.map(f => { const b = this.closed(f, T); if (!b) return { v: 0, b: null }; const v = Math.sign(b.c - p); return { v, b, poke: v > 0 ? b.l < p : v < 0 ? b.h > p : false }; }); }
    voteWords(p, T) {
      const V = this.votes(p, T).map(x => x.v), up = V.filter(v => v > 0).length, dn = V.filter(v => v < 0).length;
      if (up === 4) return 'All four floors closed above it.'; if (dn === 4) return 'All four floors closed under it.';
      const say = s => TFS.map((f, i) => V[i] === s ? SHORT[i] : null).filter(Boolean).join(' and ').replace(/ and (?=.* and )/g, ', '); return `${say(1) || 'None'} closed above, ${say(-1) || 'none'} under: the beam breaks.`;
    }
    plans(T) {
      if (!this.PL) return ((this.feed && this.feed.mock) || []).map(m => typeof m.level === 'string' ? m : { ...m, px: m.level, level: 'the level' });
      const k = Math.floor(T); if (this._mk && this._mk.k === k) return this._mk.L; let L;
      if (this.isLast && T >= this.end) L = this.PL.next().mock.map(m => ({ ...m, next: true }));
      else L = this.PL.day(this.day, T).filter(m => !(['won', 'lost'].includes(m.state) ? T > m.tEnd + 3600 : m.state === 'cancelled' ? T > m.tEnd + 300 : false));
      const rank = m => (m.state === 'on' ? 0 : m.state === 'won' || m.state === 'lost' ? 1 : m.code === 'signal' ? 2 : m.entry == null || m.target == null || m.code === 'deep' || m.code === 'nogoal' ? 9 : m.state === 'close' ? 4 : m.state === 'waiting' ? 5 : 10), pr = this.price(T);
      L.sort((a, b) => rank(a) - rank(b) || Math.abs(a.px - pr) - Math.abs(b.px - pr)); this._mk = { k, L }; return L;
    }
    nearest(T) { const p = this.price(T); let up = null, dn = null; for (const l of this.levels(T)) if (l.px > p) { if (!up || l.px < up.px) up = l; } else if (l.px < p) { if (!dn || l.px > dn.px) dn = l; } return { up, dn }; }
    /* one plain line from the data */
    agree(p, T) {
      const V = this.votes(p, T).map(x => x.v), up = V.filter(v => v > 0).length, dn = V.filter(v => v < 0).length; if (up === 4 || dn === 4) return 'All four floors agree.';
      const s = up <= dn ? 1 : -1, w = TFS.map((f, i) => V[i] === s ? SHORT[i] : null).filter(Boolean); return w.length ? `${w.length === 1 ? 'Only ' : ''}${w.join(' and ').replace(/ and (?=.* and )/g, ', ')} closed ${s > 0 ? 'above' : 'under'} it.` : '';
    }
    matters(T, f) {
      const p = this.price(T), { up, dn } = this.nearest(T), five = this.bars(5, T).filter(b => !b.live), L = this.levels(T), hit = (f ? [f] : L).filter(l => l.taken && T - l.taken < 900 && T > l.taken).sort((a, b) => b.taken - a.taken)[0]; let a;
      if (hit) a = `Price went through ${low(hit.name)} at ${clock(hit.taken)}.`;
      else { const n = f || (!up ? dn : !dn ? up : up.px - p < p - dn.px ? up : dn), d = n && Math.abs(n.px - p); a = n ? `Price is ${d % 1 ? fmt(d, d < 10 ? 2 : 0) : d} ${d === 1 ? 'point' : 'points'} ${n.px >= p ? 'under' : 'above'} ${low(n.name)}.` : ''; if (n && !d) a = `Price is right on ${low(n.name)}.`; }
      const last = five[five.length - 1]; let b = '';
      if (last && last.rec) { const s = Math.sign(last.b - last.s); let n = 0; for (let i = five.length - 1; i >= 0 && five[i].rec && Math.sign(five[i].b - five[i].s) === s; i--) n++; b = `${s > 0 ? 'Buyers' : 'Sellers'} led ${n === 1 ? 'the last 5 minutes' : `the last ${n} bars`}.`; }
      else if (last) { const s = Math.sign(last.c - last.o); let n = 0; for (let i = five.length - 1; i >= 0 && Math.sign(five[i].c - five[i].o) === s; i--) n++; b = s ? `${n === 1 ? 'The last bar' : `The last ${n} bars`} closed ${s > 0 ? 'up' : 'down'}.` : ''; }
      const nw = this.news.find(x => T >= x[0] && T < x[0] + 900); const ag = f ? this.agree(f.px, T) : ''; return [a, nw ? '' : ag, !nw && (a + ag + b).length > 88 ? '' : nw ? `${nw[1]} came out at ${clock(nw[0])}.` : b];
    }
    sessionName(t) { return t < this.london ? 'Asia' : t < this.ny ? 'London' : t < this.close ? 'New York' : 'After the close'; }
  }
  const low = s => /^(Monday|Tuesday|Wednesday|Thursday|Friday|New York|London|Asia|Last)/.test(s) ? s.replace(/^London /, 'the London ').replace(/^Asia /, 'the Asia ').replace(/^Last/, 'last') : 'the ' + s[0].toLowerCase() + s.slice(1);
  /* bought / sold in rows of g points */
  function merge(cells, g) { const m = new Map(); for (const c of cells) { const k = Math.floor(c[0] / g) * g, x = m.get(k) || [k, 0, 0]; x[1] += c[1]; x[2] += c[2]; m.set(k, x); } return [...m.values()]; }
  return { Day, TFS, NAMES, SHORT, clock, fmt, px, usd, cap, low, dow, dshort, merge, ROW };
});
