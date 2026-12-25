/* The X-ray, part 1: one session as numbers. No screen, no drawing (works in node). Prices are real numbers, times are unix seconds (UTC).
   new XRAY.Day(id, raw, planner)   raw = data.js's shape; XRAY.fromChart(state) turns nq/chartdata.js's live shape into raw. */
(function (root) {
  'use strict';
  const X = root.XRAY = root.XRAY || {}, S5 = 300;
  const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  X.SESS = [['Asia', 1080, 1620], ['London', 1620, 2010], ['New York', 2010, 2460]];                         // minutes since midnight of the evening before: 6 PM to 3 AM, to 9:30 AM, to 5 PM
  X.fmt = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: d == null ? (v % 1 ? 2 : 0) : d, maximumFractionDigits: 2 });
  X.int = v => Math.round(v).toLocaleString('en-US');
  X.pts = v => { const a = Math.abs(v); return X.fmt(a >= 10 ? Math.round(a) : Math.round(a * 4) / 4) + (a === 1 ? ' point' : ' points'); };
  X.Day = class {
    constructor(id, raw, planner) {
      this.id = id; this.t0 = raw.t0; this.off = raw.off; this.P = planner; this.news = (raw.news || []).map(n => ({ t: this.at(n[0]), name: n[1], high: n[2] === 'high' })); this.total = raw.total || [null, null];
      const d = new Date(id + 'T12:00:00Z'); this.wd = WD[d.getUTCDay()]; this.date = `${this.wd.slice(0, 3)}, ${MO[d.getUTCMonth()]} ${d.getUTCDate()}`;
      this.ones = raw.ones.map(r => ({ t: this.t0 + r[0] * 60, o: r[1] / 4, h: r[2] / 4, l: r[3] / 4, c: r[4] / 4, v: r[5] }));
      const by = new Map(); this.ones.forEach(m => { const k = Math.floor((m.t - this.t0) / S5); by.has(k) ? by.get(k).push(m) : by.set(k, [m]); });
      this.b5 = raw.bars.map(r => {
        const c = raw.cells[r[0]], cells = c ? (typeof c[0] === 'number' ? c[1].reduce((a, x, i) => (i % 2 ? a[a.length - 1].push(x) : a.push([(c[0] + i / 2) * 2, x]), a), []) : c.map(z => [z[0] * 2, z[1], z[2]])) : null;
        return this.finish({ k: r[0], t: this.t0 + r[0] * S5, len: S5, o: r[1] / 4, h: r[2] / 4, l: r[3] / 4, c: r[4] / 4, v: r[5], cells, ones: by.get(r[0]) || [] });
      });
      this.findings(this.b5); this.sets = { 5: this.b5 }; this.given = raw.profile && raw.profile.length ? raw.profile : null; if (raw.vwap) this.vw = raw.vwap; else this.fair(); this.end = this.b5[this.b5.length - 1].t + S5; const k = this.b5.filter(b => b.cells).map(b => b.cv / b.v).sort((a, b) => a - b); this.feed = k.length ? k[k.length >> 1] : 1;   // how many the chart feed counts for one of the recorder's
    }
    at(hm) { const [h, m] = hm.split(':').map(Number); return this.t0 + ((h * 60 + m - 1080 + 1440) % 1440) * 60; }
    /** bought / sold, the price where most traded, and the prices where one side overran the other three to one (20 contracts or more) */
    finish(b) {
      if (b.cv == null) b.cv = b.v;                                                                         // the chart feed's own count; the recorder counts fewer, so the two are never added up
      if (!b.cells) { b.bought = b.sold = b.d = null; return b; }
      b.bought = b.sold = 0; let best = -1; b.over = [];
      for (const c of b.cells) { b.bought += c[1]; b.sold += c[2]; if (c[1] + c[2] > best) { best = c[1] + c[2]; b.most = c[0]; b.mostV = best; } if (Math.max(c[1], c[2]) >= 20 && Math.max(c[1], c[2]) >= 3 * Math.min(c[1], c[2])) b.over.push([c[0], c[1] > c[2] ? 1 : -1, c[1], c[2]]); }
      b.v = b.bought + b.sold; b.d = b.bought - b.sold; b.top = Math.max(...b.cells.map(c => Math.max(c[1], c[2]))); return b;
    }
    /** stuck = heavy volume that did not move price: 1.4 times the usual of the 12 bars before, yet open to close under a fifth of the bar's height */
    findings(B) { B.forEach((b, i) => { const p = B.slice(Math.max(0, i - 12), i).filter(x => !!x.cells === !!b.cells); b.usual = p.length > 5 ? p.reduce((a, x) => a + x.v, 0) / p.length : null; b.stuck = !!b.usual && !!b.cells && b.v >= 1.4 * b.usual && Math.abs(b.c - b.o) <= 0.2 * (b.h - b.l); }); }
    bars(tf) {
      if (this.sets[tf]) return this.sets[tf];
      const n = tf / 5, out = []; let g = null;
      for (const b of this.b5) {
        const k = Math.floor(b.k / n);
        if (!g || g.k !== k) { g = { k, t: this.t0 + k * tf * 60, len: tf * 60, o: b.o, h: b.h, l: b.l, c: b.c, v: 0, cv: 0, ones: [], parts: [] }; out.push(g); }
        g.h = Math.max(g.h, b.h); g.l = Math.min(g.l, b.l); g.c = b.c; g.v += b.v; g.cv += b.cv; g.ones = g.ones.concat(b.ones); g.parts.push(b);
      }
      out.forEach(b => { const all = b.parts.every(p => p.cells), m = new Map(); if (all) b.parts.forEach(p => p.cells.forEach(c => { const q = m.get(c[0]) || [c[0], 0, 0]; q[1] += c[1]; q[2] += c[2]; m.set(c[0], q); })); b.cells = all ? [...m.values()].sort((x, y) => x[0] - y[0]) : null; this.finish(b); });
      this.findings(out); return (this.sets[tf] = out);
    }
    /** the fair price: the volume-weighted average since 6 PM from the 1-minute bars (their high + low + close, over three) */
    fair() { let a = 0, v = 0; this.vw = this.ones.map(m => { a += (m.h + m.l + m.c) / 3 * m.v; v += m.v; return [m.t + 60, v ? a / v : null]; }); }
    vwap(T) { const q = this.vw; let lo = 0, hi = q.length - 1; if (!q.length || T < q[0][0]) return null; while (lo < hi) { const m = (lo + hi + 1) >> 1; q[m][0] <= T ? lo = m : hi = m - 1; } return q[lo][1]; }
    /** volume by price up to T in 2-point steps: each 1-minute bar's volume spread evenly over its range. One feed for the whole day, so it is an
        estimate by price (the recorder's exact bought / sold cover New York only and count fewer contracts: mixing them would bend the picture) */
    profile(T) {
      const key = Math.floor((T - this.t0) / S5); if (this._p && this._p.key === key) return this._p;
      const m = new Map(); let tot = 0; if (this.given) this.given.forEach(r => { tot += r[1]; m.set(Math.floor(r[0] / 2) * 2, (m.get(Math.floor(r[0] / 2) * 2) || 0) + r[1]); }); else
      for (const o of this.ones) { if (o.t + 60 > this.t0 + key * S5) break; tot += o.v; const a = Math.floor(o.l / 2), z = Math.floor(o.h / 2), n = z - a + 1; for (let i = a; i <= z; i++) m.set(i * 2, (m.get(i * 2) || 0) + o.v / n); }
      const rows = (tot ? [...m.entries()] : []).sort((a, b) => a[0] - b[0]); let mx = 0, at = 0; rows.forEach((r, i) => { if (r[1] > mx) { mx = r[1]; at = i; } });
      let lo = at, hi = at, got = rows.length ? rows[at][1] : 0;                                               // the value area: 70% of the contracts around the most traded price
      while (rows.length && got < 0.7 * tot && (lo > 0 || hi < rows.length - 1)) { const a = lo > 0 ? rows[lo - 1][1] : -1, z = hi < rows.length - 1 ? rows[hi + 1][1] : -1; if (z >= a) got += rows[++hi][1]; else got += rows[--lo][1]; }
      return (this._p = { key, rows, max: mx, most: rows.length ? rows[at][0] + 1 : null, lo: rows.length ? rows[lo][0] : null, hi: rows.length ? rows[hi][0] + 2 : null });
    }
    levels(T) {
      const key = Math.floor(T / 60); if (this._l && this._l.key === key) return this._l.L;
      const L = this.P ? this.P.levels(this.id, T).map(x => ({ ...x, name: x.name.replace(/^the /, '').replace(/^./, s => s.toUpperCase()), side: /h$/.test(x.id) ? 1 : -1 })) : [];
      const prev = this.prevClose; if (prev) L.push({ id: 'pdc', name: prev[0] + "'s close", px: prev[1], k: this.t0, side: 0, taken: null });
      const open = this.ones.find(m => m.t >= this.at('09:30')); if (open && open.t < T) L.push({ id: 'open', name: 'New York open', px: open.o, k: open.t, side: 0, taken: null });
      L.forEach(x => { if (!x.taken && x.side) { const i = this.ones.findIndex(m => m.t >= x.k), q = this.ones[i]; if (q && (q.o - x.px) * x.side < 0) { const b = this.ones.slice(i).find(m => (x.side > 0 ? m.h > x.px : m.l < x.px)); if (b && b.t + 60 <= T) x.taken = b.t + 60; } }   // outside the bot's own hours too
        if (x.taken) { const b = this.ones.find(m => m.t >= x.taken - S5 && (x.side > 0 ? m.h > x.px : m.l < x.px)); x.when = b ? b.t : x.taken - S5; } });   // the minute it went
      this._l = { key, L }; return L;
    }
    mocks(T) { return this.P ? this.P.day(this.id, T) : []; }
    /** the plan that matters at T: in a trade, then close, then waiting (nearest), then one that ended in the last 30 minutes */
    plans(T, px) {
      const rank = { on: 0, close: 1, waiting: 2, won: 3, lost: 3, cancelled: 4 };
      return this.mocks(T).filter(m => (rank[m.state] < 3 || (m.tEnd && T - m.tEnd <= (m.state === 'cancelled' ? 600 : 2400)))).sort((a, b) => rank[a.state] - rank[b.state] || Math.abs(a.px - px) - Math.abs(b.px - px));
    }
    clock(t, short) { const m = Math.floor((t + this.off) / 60) % 1440, h = Math.floor(m / 60); return `${h % 12 || 12}${short && !(m % 60) ? '' : ':' + String(m % 60).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; }
    sessionOf(t) { const m = (t - this.t0) / 60 + 1080; return X.SESS.find(s => m >= s[1] && m < s[2]) || X.SESS[2]; }
    /** the last price at T, moving through the 1-minute bars: open, then the nearer end, the far end, the close (the way inside a minute is a drawing) */
    price(T) {
      const o = this.ones; let lo = 0, hi = o.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; o[m].t <= T ? lo = m : hi = m - 1; }
      const m = o[lo], f = Math.min(1, Math.max(0, (T - m.t) / 60)); if (f >= 1) return m.c;
      const p = m.c >= m.o ? [m.o, m.l, m.h, m.c] : [m.o, m.h, m.l, m.c], i = Math.min(2, Math.floor(f * 3)), z = f * 3 - i; return Math.round((p[i] + (p[i + 1] - p[i]) * z) * 4) / 4;
    }
    /** the bar that is still forming at T */
    forming(b, T) {
      const px = this.price(T); let h = -1e9, l = 1e9, v = 0; const ones = [];
      for (const m of b.ones) { if (m.t + 60 <= T) { h = Math.max(h, m.h); l = Math.min(l, m.l); v += m.v; ones.push(m); } else if (m.t <= T) { const f = (T - m.t) / 60; h = Math.max(h, m.o, px); l = Math.min(l, m.o, px); v += m.v * f; ones.push({ ...m, h: Math.max(m.o, px), l: Math.min(m.o, px), c: px, v: m.v * f }); } }
      if (h < 0) h = l = b.o; return { k: b.k, t: b.t, len: b.len, o: b.o, h: Math.max(h, b.o, px), l: Math.min(l, b.o, px), c: px, v: Math.round(v), cells: null, bought: null, sold: null, d: null, ones, live: true };
    }
    /** what matters now, in plain words, from the closed bars up to T */
    matters(T, tf) {
      const mk = Math.floor(T / 15) + '|' + tf; if (this._m && this._m.k === mk) return this._m.s; const s = this.matters_(T, tf); this._m = { k: mk, s }; return s; }
    matters_(T, tf) {
      const px = this.price(T), L = this.levels(T).filter(x => !x.taken && x.side), near = L.sort((a, b) => Math.abs(a.px - px) - Math.abs(b.px - px))[0], out = [];
      const sw = this.levels(T).filter(x => x.taken && T - x.when < 900 && T >= x.when).sort((a, b) => b.when - a.when)[0];
      const nm = s => s.replace(/^(First|Overnight|Asia|London|Last|New)/, m => (m === 'Last' ? 'last' : m === 'First' || m === 'Overnight' ? 'the ' + m.toLowerCase() : 'the ' + m));
      const done = this.bars(tf || 5).filter(b => b.t + b.len <= T), e = done[done.length - 1], pre = done.slice(-13, -1), usual = pre.reduce((a, b) => a + Math.abs(b.c - b.o), 0) / Math.max(1, pre.length), move = e ? e.c - e.o : 0;
      if (e && e.stuck) return `Heavy trading in the ${this.clock(e.t)} bar did not move price: ${X.int(e.v)} contracts, ${X.pts(e.c - e.o)}.`;
      if (e && pre.length > 5 && Math.abs(move) >= 2.2 * usual && Math.abs(move) > 12) { out.push(`Price ${move > 0 ? 'rose' : 'fell'} ${X.pts(move)} in the last bar${e.cells && e.d * move < 0 ? `, although ${e.d > 0 ? 'buyers' : 'sellers'} traded ${X.int(Math.abs(e.d))} more` : ''}.`); if (sw) out.push(`It went ${sw.side > 0 ? 'over' : 'under'} ${nm(sw.name)} at ${this.clock(sw.when)}.`); if (sw || (e.cells && e.d * move < 0)) { if (out.join(' ').length > 86) out.length = 1; return out.join(' '); } }
      else if (sw) out.push(`Price went ${sw.side > 0 ? 'over' : 'under'} ${nm(sw.name)} at ${this.clock(sw.when)}.`);
      else if (near) { const d = near.px - px; out.push(Math.abs(d) < 0.25 ? `Price is at ${nm(near.name)}.` : `Price is ${X.pts(d)} ${d > 0 ? 'under' : 'over'} ${nm(near.name)}.`); }
      const B = this.bars(tf || 5).filter(b => b.t + b.len <= T).slice(-3);
      if (B.length && B[B.length - 1].cells) { const s = Math.sign(B[B.length - 1].d); let n = 0; for (let i = B.length - 1; i >= 0 && B[i].cells && Math.sign(B[i].d) === s; i--) n++; const w = s > 0 ? 'Buyers' : 'Sellers', e = B[B.length - 1]; out.push(n > 1 ? `${w} won the last ${n} bars.` : `${w} won the last bar by ${X.int(Math.abs(e.d))}.`); }
      else { const f = this.vwap(T); if (f) out.push(`It trades ${X.pts(px - f)} ${px > f ? 'over' : 'under'} the day's fair price.`); }
      while (out.length > 1 && out.join(' ').length > 86) out.pop(); return out.join(' ');
    }
  };
  X.fromChart = s => {                                                                                        // nq/chartdata.js (bars in New York wall time) -> raw
    const t0 = Math.floor((s.bars[0].t - 64800) / 86400) * 86400 + 64800, q = x => Math.round(x * 4), k = t => Math.floor((t - t0) / 300);
    return { t0, off: 0, bars: s.bars.map(b => [k(b.t), q(b.o), q(b.h), q(b.l), q(b.c), b.v || 0]), ones: s.bars.map(b => [k(b.t) * 5, q(b.o), q(b.h), q(b.l), q(b.c), b.v || 0]), cells: Object.fromEntries(s.bars.filter(b => b.cells).map(b => [k(b.t), b.cells.map(c => [c[0] / 2, c[1], c[2]])])), news: [], vwap: (s.vwap || []).map(r => [r[0] + 300, r[1]]), profile: s.profile,
      planner: { day: () => s.mock || [], levels: T => (s.levels || []).map(x => ({ id: x.id + (x.side === 'below' ? 'l' : 'h'), name: x.name, px: x.px, k: t0, taken: x.taken && x.taken + 300 <= T ? x.taken + 300 : null })) } };
  };
  if (typeof module === 'object' && module.exports) module.exports = X;
})(typeof window !== 'undefined' ? window : globalThis);
