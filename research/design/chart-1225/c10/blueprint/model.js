/* The blueprint's numbers: no drawing, no DOM. Times are New York wall time as unix seconds.
   new MODEL.Day(rec, planner)          rec = one day of data.js (one-minute bars); MODEL.fromChart(chart) makes the same from the chartdata.js shape
   day.at(T) -> {last, i}  day.bars(tf, T)  day.vwap(T)  day.profile(T)  day.levels(T)  day.mocks(T)  day.notes(T)  day.matters(T)  */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.MODEL = make(); })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const two = (n) => (n < 10 ? '0' : '') + n;
  const px = (v) => { const s = (Math.round(Math.abs(v) * 4) / 4).toFixed(2).replace(/\.00$/, ''), [a, b] = s.split('.'); return (v < 0 ? '-' : '') + a.replace(/\B(?=(\d{3})+$)/g, ',') + (b ? '.' + b : ''); };
  const clock = (t) => { const d = new Date(t * 1000), h = d.getUTCHours(); return ((h + 11) % 12 + 1) + ':' + two(d.getUTCMinutes()) + (h < 12 ? ' AM' : ' PM'); };
  const pts = (v) => px(v) + (Math.abs(v) === 1 ? ' point' : ' points'), int = (v) => String(Math.round(v)).replace(/\B(?=(\d{3})+$)/g, ',');
  const cap = (s) => s[0].toUpperCase() + s.slice(1), bare = (s) => s.replace(/^(the|its) /, '');
  const NAMES = { 'first half hour\'s high': 'first 30 minutes\' high', 'first half hour\'s low': 'first 30 minutes\' low' };
  const nice = (s) => s.replace(/first half hour's/, "first 30 minutes'");
  class Day {
    constructor(rec, planner) {
      Object.assign(this, { rec, day: rec.day, name: rec.name, t0: rec.t0, off: rec.off, P: planner, unit: rec.unit || 60, news: rec.news || [] });
      const b = rec.base; this.m = rec.mins.map((q) => ({ t: rec.t0 + q[0] * 60, o: b + q[1] / 4, h: b + q[2] / 4, l: b + q[3] / 4, c: b + q[4] / 4, v: q[5] }));
      this.end = this.m[this.m.length - 1].t + this.unit; this.flow = {};
      for (const k in rec.flow) { const [d, f] = rec.flow[k], cells = []; for (let i = 0; i < f.length; i += 3) cells.push([f[i], f[i + 1], f[i + 2]]); this.flow[k] = { d, cells, b: cells.reduce((s, c) => s + c[1], 0), s: cells.reduce((s, c) => s + c[2], 0) }; }
      this.flowFrom = Math.min(...Object.keys(this.flow).map(Number), Infinity);
      const mid = Date.parse(rec.day + 'T00:00:00Z') / 1000; this.S = { asia: [rec.t0, mid + 7200], london: [mid + 7200, mid + 34200], ny: [mid + 34200, mid + 57600] }; this.mid = mid;
      let pv = 0, v = 0; this.vw = this.m.map((q) => { pv += (q.h + q.l + q.c) / 3 * q.v; v += q.v; return pv / v; });
      this.five = this.bars(300, this.end); this.cache = {};
    }
    idx(T) { let a = 0, b = this.m.length - 1; const m = this.m, x = T - this.unit; if (m[0].t > x) return -1; while (a < b) { const c = (a + b + 1) >> 1; if (m[c].t <= x) a = c; else b = c - 1; } return a; }   // last finished minute at T
    at(T) { const i = this.idx(T), m = this.m; if (i < 0) return { i, last: m[0].o }; const n = m[i + 1]; let last = m[i].c; if (n && T > n.t) last += (n.c - last) * Math.min(1, (T - n.t) / this.unit); return { i, last }; }
    bars(tf, T) {                                                            // finished minutes only, the forming bar slides to the next minute's close
      const i = this.idx(T), k = tf + ':' + i; if (this.bk !== undefined && this.bk[k]) { const r = this.bk[k]; this.slide(r, tf, T); return r; }
      const out = []; let b = null;
      for (let j = 0; j <= i; j++) { const q = this.m[j], t = Math.floor(q.t / tf) * tf; if (!b || b.t !== t) out.push(b = { t, o: q.o, h: q.h, l: q.l, c: q.c, v: 0, d: null, tf }); if (q.h > b.h) b.h = q.h; if (q.l < b.l) b.l = q.l; b.c = q.c; b.v += q.v; }
      if (tf >= 300) for (const z of out) for (let t = z.t; t < z.t + tf; t += 300) { const f = this.flow[t]; if (f && t + 300 <= T) { z.d = (z.d || 0) + f.d; z.b = (z.b || 0) + f.b; z.s = (z.s || 0) + f.s; if (tf === 300) z.cells = f.cells; } }
      const z = out[out.length - 1]; if (z) z.real = [z.h, z.l, z.c]; if (!this.bk || Object.keys(this.bk).length > 40) this.bk = {}; this.bk[k] = out; this.slide(out, tf, T); return out;
    }
    slide(out, tf, T) { const z = out[out.length - 1]; if (!z || !z.real) return; [z.h, z.l, z.c] = z.real; z.forming = T < z.t + tf && T < this.end; if (!z.forming) return; const n = this.m[this.idx(T) + 1]; if (!n || Math.floor(n.t / tf) * tf !== z.t) return; const L = this.at(T).last; z.c = L; z.h = Math.max(z.h, L); z.l = Math.min(z.l, L); }
    vwap(T) { const i = this.idx(T); return i < 0 ? null : this.vw[i]; }
    profile(T, step = 4) {                                                   // each minute's volume spread evenly over that minute's own range
      const i = this.idx(T), k = i + ':' + step; if (this.pk === k) return this.pv; const a = new Map(); let tot = 0;
      for (let j = 0; j <= i; j++) { const q = this.m[j], x = Math.floor(q.l / step), y = Math.floor(q.h / step), w = q.v / (y - x + 1); tot += q.v; for (let z = x; z <= y; z++) a.set(z, (a.get(z) || 0) + w); }
      const r = [...a].sort((p, q) => p[0] - q[0]).map(([z, v]) => [z * step, v]); if (!r.length) return this.pv = { rows: r, top: null };
      let t = 0; r.forEach((q, n) => { if (q[1] > r[t][1]) t = n; }); let lo = t, hi = t, s = r[t][1]; while (s < tot * .7 && (lo > 0 || hi < r.length - 1)) { const u = hi < r.length - 1 ? r[hi + 1][1] : -1, d = lo > 0 ? r[lo - 1][1] : -1; if (u >= d) s += r[++hi][1]; else s += r[--lo][1]; }
      this.pk = k; return this.pv = { rows: r, step, max: r[t][1], top: r[t][0] + step / 2, lo: r[lo][0], hi: r[hi][0] + step, tot };
    }
    levels(T) {
      const U = T - this.off, k = Math.floor(U / 60); if (this.lk === k) return this.lv; const out = [], seen = {};
      const add = (l) => { const s = seen[l.px]; if (s) { s.also = l.name; if (l.taken && !s.taken) s.taken = l.taken; return; } seen[l.px] = l; out.push(l); };
      const O = ['pdh', 'pdl', 'onh', 'onl', 'loh', 'lol', 'orh', 'orl', 'ash', 'asl', 'pwh', 'pwl'];
      const lv = this.rec.live; if (lv && lv.levels) { for (const l of lv.levels) add({ id: l.id, name: cap(bare(l.name)), px: l.px, k: l.k || this.t0, taken: l.taken && l.taken <= T ? l.taken : null }); this.lk = k; return this.lv = out; }
      if (this.P) for (const l of this.P.levels(this.day, U).sort((a, b) => O.indexOf(a.id) - O.indexOf(b.id))) add({ id: l.id, name: cap(bare(nice(l.name))), px: l.px, k: Math.max(l.k + this.off, this.t0), taken: l.taken ? l.taken + this.off : null });
      const y = this.rec.yclose; if (y) add({ id: 'pdc', name: y[0], px: y[1], k: this.t0, taken: null, ref: true });
      const n = this.m.find((q) => q.t >= this.S.ny[0]); if (n && T > n.t) add({ id: 'open', name: '9:30 open', px: n.o, k: n.t, taken: null, ref: true });
      for (const l of out) if (l.taken) { const own = /^(on|lo|or|as)([hl])$/.exec(l.id), q = own ? this.m.find((b) => b.t >= l.k && b.t < l.taken && (own[2] === 'h' ? b.h > l.px : b.l < l.px)) : this.m.find((b) => b.t >= l.taken - 300 && b.t < l.taken && b.h > l.px && b.l < l.px) || this.m.find((b) => b.t >= l.taken - 300 && (b.h > l.px !== this.m[Math.max(0, this.idx(l.taken - 300))].h > l.px || b.h > l.px && b.l < l.px)); if (q) l.taken = q.t; }   // the exact minute, known once the bar that took it has closed
      this.lk = k; return this.lv = out;
    }
    mocks(T) {
      if (this.rec.live && this.rec.live.mock) return this.rec.live.mock.filter((q) => (q.t0 || 0) <= T).map((q) => ({ ...q, px: q.px != null ? q.px : q.level, level: q.px != null ? q.level : q.name || 'the level' }));
      if (!this.P) return []; const U = Math.floor((T - this.off) / 60) * 60; if (this.mk === U) return this.mv; this.mk = U;
      this.mv = this.P.day(this.day, U + 1).map((m) => this.fix(m)); if (T >= this.end && this.newest) { const n = this.P.next(); if (n) this.mv = this.mv.concat(n.mock.map((m) => ({ ...this.fix(m), next: n.day, missing: n.missing }))); } return this.mv;
    }
    fix(m) { return { ...m, level: nice(m.level), when: nice(m.when), tOn: m.tOn && m.tOn + this.off, tEnd: m.tEnd && m.tEnd + this.off, since: m.since + this.off, t0: m.t0 + this.off }; }
    focus(T, want) {                                                          // the one plan that matters now
      const M = this.mocks(T), last = this.at(T).last, w = want && M.find((m) => m.id === want); if (w && (w.odds || w.tOn)) return w; const near = (a, b) => Math.abs(a.px - last) - Math.abs(b.px - last);
      return M.find((m) => m.state === 'on') || M.filter((m) => (m.state === 'won' || m.state === 'lost') && T - m.tEnd < 1500).sort((a, b) => b.tEnd - a.tEnd)[0] || M.filter((m) => m.state === 'close' && m.odds).sort(near)[0] || M.filter((m) => m.state === 'waiting' && m.odds).sort(near)[0] || null;
    }
    allNotes() {
      if (this.nv) return this.nv; const F = this.five, E = this.end, N = [], ov = this.S.ny[0];
      const at = (t) => F.findIndex((b) => b.t === Math.floor(t / 300) * 300), M = this.mocks(E).filter((m) => !m.next);
      const night = this.m.filter((q) => q.t < ov); let nh = night[0], nl = night[0]; for (const q of night) { if (q.h > nh.h) nh = q; if (q.l < nl.l) nl = q; }
      if (E > ov) N.push({ id: 'night', t: ov, w: 60, kind: 'range', at: { t: nh.t, p: nh.h }, dim: { p0: nl.l, p1: nh.h, t0: nl.t, t1: nh.t }, head: `The night moved ${pts(nh.h - nl.l)}`, text: `Low ${px(nl.l)}, high ${px(nh.h)}. Stops tend to wait past both ends, so ATLAS watches them.`, see: [this.t0 - 8400, ov + 10800, nl.l, nh.h] });
      let G = []; for (const l of this.levels(E)) if (l.taken && !l.ref) { const j = at(l.taken); if (j < 1) continue; const own = /^(on|lo|or|as)([hl])$/.exec(l.id), up = own ? (own[2] === 'h' ? 1 : -1) : F[j - 1].c <= l.px ? 1 : -1; let ext = l.px, te = F[j].t, back = null, q = j; for (; q < F.length; q++) { const x = up > 0 ? F[q].h : F[q].l; if ((x - ext) * up > 0) { ext = x; te = F[q].t; } if ((F[q].c - l.px) * up < 0) { back = F[q].t + 300; break; } if (q - j >= 3) break; }
        if (ext === l.px) continue; G.push({ l, j, up, ext, te, back, t: back || Math.min(F[Math.min(q, F.length - 1)].t + 300, E) }); }
      G.sort((a, b) => a.j - b.j || (b.l.px - a.l.px) * b.up); const H = []; for (const g of G) { const p = H[H.length - 1]; if (p && p.up === g.up && Math.abs(p.j - g.j) <= 1) { if ((g.l.px - p.l.px) * g.up > 0) { g.with = p.l; H[H.length - 1] = g; } else p.with = p.with || g.l; } else H.push(g); }
      for (const g of H) { const { l, up, ext, back } = g, d = Math.abs(ext - l.px), nm = bare(l.name), low = /^[A-Z][a-z]+day/.test(nm) ? nm : /^Last/.test(nm) ? nm[0].toLowerCase() + nm.slice(1) : 'the ' + nm[0].toLowerCase() + nm.slice(1), say = low.replace('the london', 'the London').replace('the asia', 'the Asia');
        const m = M.find((q) => q.px === l.px && q.kind === 'sr' && q.state === 'cancelled' && /turn|body|idm|wide|hours|goal/.test(q.code)), mins = back ? Math.round((back - F[g.j].t) / 60) : 0;
        N.push({ id: 'sw' + l.id, t: Math.max(g.t, m && m.tEnd <= E && m.tEnd - g.t < 1200 ? m.tEnd : 0), w: 30 + Math.min(20, d / 4) - (d < 2 ? 30 : 0) + (m ? 18 : 0) + (F[g.j].t >= ov ? 8 : 0) - (/asia|week/i.test(l.name) ? 12 : 0), kind: back ? 'swept' : 'broke', at: { t: g.te, p: ext }, up, dim: { p0: l.px, p1: ext, t0: F[g.j].t, t1: g.te }, lev: l.px, tin: F[g.j].t,
          head: back ? `${pts(d)} past, then a turn back` : 'Through the level, no turn back',
          text: (back ? `Price ${up > 0 ? 'poked above' : 'dipped under'} ${say}, ${px(l.px)}, and a 5-minute bar closed back ${up > 0 ? 'below' : 'above'} it ${mins <= 5 ? 'at once' : 'within ' + mins + ' minutes'}.` : `Price ${up > 0 ? 'rose above' : 'fell under'} ${say}, ${px(l.px)}, and stayed there for four bars.`) + ' ' + (m ? m.when : back ? (M.some((q) => q.tOn && q.px === l.px) ? 'ATLAS acted on this one.' : 'ATLAS only acts on this in its own hours.') : 'Without a turn back there is no setup.'), see: [F[g.j].t - 3600, F[g.j].t + 4500, Math.min(l.px, ext), Math.max(l.px, ext)] }); }
      for (const e of this.news.filter((q) => q.impact === 'high')) { const q = this.m.filter((b) => b.t >= e.t && b.t < e.t + 900); if (!q.length) continue; const h = Math.max(...q.map((b) => b.h)), l = Math.min(...q.map((b) => b.l)); N.push({ id: 'news', t: e.t + 900, w: 62, kind: 'news', at: { t: e.t, p: h }, dim: { p0: l, p1: h, t0: e.t, t1: e.t + 600 }, head: `${e.title.replace(/ \(.*/, '')}: ${pts(h - l)} in 15 minutes`, text: `The report came out at ${clock(e.t)}. NQ ran from ${px(l)} to ${px(h)} before it settled.`, see: [e.t - 3600, e.t + 3600, l, h] }); }
      for (const m of M.filter((q) => q.tOn)) { const on = !this.P || this.rec.live ? m : this.P.day(this.day, m.tOn - this.off + 1).map((q) => this.fix(q)).find((q) => q.id === m.id) || m, b = m.side === 'long', w = m.usd >= 0;
        N.push({ id: 'on' + m.id, t: m.tOn + 60, w: 100, kind: 'plan', mock: m.id, at: { t: m.tOn, p: on.entry }, head: `ATLAS would have ${b ? 'bought' : 'sold'} here`, text: on.when, see: [m.tOn - 5400, m.tOn + 5400, Math.min(on.stop, on.entry), Math.max(on.stop, on.entry)] });
        if (m.tEnd && m.tEnd <= E) N.push({ id: 'end' + m.id, t: m.tEnd + 60, w: 100, kind: w ? 'won' : 'lost', mock: m.id, at: { t: m.tEnd, p: m.x != null ? m.x : w ? m.target : m.stop }, head: w ? `Goal reached: +$${Math.round(m.usd)}` : `Exit hit: -$${Math.round(-m.usd)}`, text: cap(m.when.replace(/^[+-]\$\d+: /, '')) + ' ' + (m.hist ? `This setup won ${m.hist.won} of ${m.hist.n} since ${m.hist.since.slice(0, 4)}, ${m.hist.avg < 0 ? '-' : '+'}$${Math.abs(Math.round(m.hist.avg))} a trade after costs.` : ''), see: [m.tOn - 3600, m.tEnd + 5400, Math.min(m.stop, m.entry), Math.max(m.stop, m.entry)] }); }
      let bg = F[0]; for (const b of F) if (b.v > bg.v) bg = b;
      N.push({ id: 'heavy', t: E, w: 55, kind: 'heavy', at: { t: bg.t, p: bg.h }, bar: bg.t, head: `The day's heaviest 5 minutes: ${clock(bg.t)}`, text: `${int(bg.v)} micro contracts changed hands, ${(bg.v / (F.reduce((s, b) => s + b.v, 0) / F.length)).toFixed(1)} times a normal bar of this day. ` + (bg.d == null ? 'Who bought and who sold was not recorded.' : `Buyers minus sellers: ${bg.d >= 0 ? '+' : '-'}${int(Math.abs(bg.d))} NQ contracts.`), see: [bg.t - 3600, bg.t + 3600, bg.l, bg.h] });
      if (!M.some((q) => q.tOn)) { const no = M.filter((q) => q.state === 'cancelled').length; N.push({ id: 'none', t: E, w: 90, kind: 'none', at: { t: this.m[this.m.length - 1].t, p: this.m[this.m.length - 1].c }, head: 'No trade on this day', text: `ATLAS looked at ${no} setups and turned every one down. A day without a trade is a normal day for it.`, see: [ov - 3600, E, 0, 0] }); }
      if (this.newest) { const x = this.focus(E); if (x && x.next) N.push({ id: 'next', t: E, w: 95, kind: 'plan', mock: x.id, at: null, head: `Next: ${new Date(Date.parse(x.next)).toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' })}'s first drawing`, text: x.when, see: null }); }
      const O = { heavy: 1, none: 2, next: 3 }, keep = N.filter((n) => n.w > 12).sort((a, b) => b.w - a.w).slice(0, 8).sort((a, b) => a.t - b.t || (O[a.id] || 0) - (O[b.id] || 0)); keep.forEach((n, i) => n.n = i + 1); return this.nv = keep;
    }
    notes(T) { return this.allNotes().filter((n) => n.t <= T); }
    near(p, T) { let up = null, dn = null; for (const l of this.levels(T)) { if (l.px > p && (!up || l.px < up.px)) up = l; if (l.px < p && (!dn || l.px > dn.px)) dn = l; } return { up, dn }; }
    matters(T) {
      const { last, i } = this.at(T); if (i < 0) return ''; const { up, dn } = this.near(last, T), n = !up ? dn : !dn ? up : up.px - last < last - dn.px ? up : dn, B = this.five.filter((b) => b.t + 300 <= T && b.d != null).slice(-3);
      const low = (s) => /day's|week's/.test(s) && /^[A-Z][a-z]+day/.test(s) ? s : 'the ' + s.replace(/^(First|Overnight|Last)/, (q) => q.toLowerCase()); let s = n ? `Price is ${pts(Math.abs(n.px - last))} ${n.px > last ? 'under' : 'over'} ${low(n.name).replace('the last week', 'last week')}.` : `Price is ${px(last)}.`;
      if (B.length === 3 && T - B[2].t < 1200) { const w = B.filter((b) => b.d > 0).length, sum = B.reduce((q, b) => q + b.d, 0); s += w === 3 ? ' Buyers won the last 3 bars.' : w === 0 ? ' Sellers won the last 3 bars.' : ` ${sum > 0 ? 'Buyers' : 'Sellers'} lead the last 3 bars by ${int(Math.abs(sum))}.`; }
      else { const v = this.vwap(T); s += ` It is ${pts(Math.abs(last - v))} ${last > v ? 'above' : 'below'} the day's fair price.`; } return s;
    }
  }
  /* the live shape (nq/chartdata.js) -> the record above; 5-minute bars, levels and plans then come from the chart itself */
  function fromChart(c) { const t0 = c.bars[0].t, base = Math.floor(Math.min(...c.bars.map((b) => b.l))), q = (v) => Math.round((v - base) * 4), flow = {}; for (const b of c.bars) if (b.cells) flow[b.t] = [b.d, b.cells.flat()];
    return { day: c.day, t0, off: c.off || 0, base, unit: c.tf * 60, name: new Date(Date.parse(c.day)).toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' }), mins: c.bars.map((b) => [(b.t - t0) / 60, q(b.o), q(b.h), q(b.l), q(b.c), b.v]), flow, news: c.news || [], live: { levels: c.levels, mock: c.mock } }; }
  return { Day, fromChart, px, clock, pts, int, cap, bare };
});
