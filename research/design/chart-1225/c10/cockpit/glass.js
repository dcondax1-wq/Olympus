/* The cockpit, part 3: the windshield. Canvas 2D, exact. The pane is curved: a price line is a bow, the edges are nearer than the middle.
   Y(px, x) and P(y, x) are exact inverses, so what the finger reads is what the file says. */
(function (G) {
  'use strict';
  const C = G.C = { ice: '#a5e1ff', ice2: '#4fb4f0', vio: '#b79bff', vio2: '#7d55f2', now: '#ffffff', txt: '#e9f1fb', dim: '#9fb0c6', line: 'rgba(150,185,220,' };
  const FF = 'B612, "Helvetica Neue", Arial, sans-serif'; G.font = (s, b) => `${b ? 700 : 400} ${s}px ${FF}`;
  const cl = (v, a, b) => Math.max(a, Math.min(b, v)); G.cl = cl;
  G.text = (c, s, x, y, o = {}) => { c.font = G.font(o.s || 13, o.b); c.textAlign = o.al || 'left'; c.textBaseline = o.bl || 'alphabetic'; c.globalAlpha = o.a ?? 1; if (o.halo) { c.lineJoin = 'round'; c.lineWidth = 3.5; c.strokeStyle = 'rgba(3,7,13,.62)'; c.strokeText(s, x, y); } c.fillStyle = o.c || C.txt; c.fillText(s, x, y); c.globalAlpha = 1; };
  const K = .06, STEP = [5, 10, 25, 50, 100, 200, 500], BUCK = [2, 4, 6, 8, 10, 20, 40, 100];
  G.zone = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };

  class Glass {
    constructor() { this.v = { tR: 0, spp: 60, lo: 0, hi: 1 }; this.hits = []; }
    lay(geo) { this.geo = geo; const [x0, y0, x1, y1] = geo.S; this.cx = (x0 + x1) / 2; this.hw = (x1 - x0) / 2; this.yc = (y0 + y1) / 2; }
    k(x) { const u = (x - this.cx) / this.hw; return 1 - u * u; }
    bend(y, x) { const q = this.k(x); return this.yc + (y - this.yc) * (1 - K * q) - this.geo.bow * q; }
    flat(y, x) { const q = this.k(x); return (y + this.geo.bow * q - this.yc) / (1 - K * q) + this.yc; }
    y0(px) { const p = this.geo.plot, v = this.v; return p.y1 - (px - v.lo) / (v.hi - v.lo) * (p.y1 - p.y0); }
    Y(px, x) { return this.bend(this.y0(px), x); }
    P(y, x) { const p = this.geo.plot, v = this.v; return v.lo + (p.y1 - this.flat(y, x)) / (p.y1 - p.y0) * (v.hi - v.lo); }
    X(t) { return this.geo.plot.x1 - (this.v.tR - t) / this.v.spp; }
    T(x) { return this.v.tR - (this.geo.plot.x1 - x) * this.v.spp; }
    bow(c, y, a, b, flatY) { const n = Math.max(2, Math.ceil((b - a) / 14)); c.beginPath(); for (let i = 0; i <= n; i++) { const x = a + (b - a) * i / n, q = flatY ? this.bend(y, x) : this.Y(y, x); i ? c.lineTo(x, q) : c.moveTo(x, q); } }
    band(c, ya, yb, a, b) { const n = Math.max(2, Math.ceil((b - a) / 14)); c.beginPath(); for (let i = 0; i <= n; i++) { const x = a + (b - a) * i / n; i ? c.lineTo(x, this.bend(ya, x)) : c.moveTo(x, this.bend(ya, x)); } for (let i = n; i >= 0; i--) { const x = a + (b - a) * i / n; c.lineTo(x, this.bend(yb, x)); } c.closePath(); }

    draw(c, d, T, st) {
      const g = this.geo, p = g.plot, v = this.v, tf = st.tf, s = tf * 60, bars = st.bars, px = st.px, xn = Math.min(p.x1 - 2, this.X(st.tn)), step = s / v.spp, x0 = p.x0, x1 = p.x1; this.hits = [];
      const i0 = Math.max(0, bars.findIndex(b => b.t + s >= this.T(x0))), vis = bars.filter(b => b.t + s > this.T(x0) && b.t < v.tR); this.vis = vis;
      c.save(); const [sx0, sy0, sx1, sy1] = g.S; c.beginPath(); for (let i = 0; i <= 30; i++) { const x = sx0 + 5 + (sx1 - sx0 - 10) * i / 30; i ? c.lineTo(x, sy0 + 4 - g.bow * this.k(x)) : c.moveTo(x, sy0 + 4 - g.bow * this.k(x)); } for (let i = 30; i >= 0; i--) { const x = sx0 + 5 + (sx1 - sx0 - 10) * i / 30; c.lineTo(x, sy1 - 4 - g.bow * this.k(x)); } c.clip();

      // price lines, very quiet
      const pps = (p.y1 - p.y0) / (v.hi - v.lo), stp = STEP.find(q => q * pps >= 34) || 1000; this.stp = stp; c.lineWidth = 1;
      c.strokeStyle = C.line + '.075)'; for (let q = Math.ceil(v.lo / stp) * stp; q <= v.hi; q += stp) { this.bow(c, q, x0, x1 + 4); c.stroke(); }

      // the day's fair price is the horizon: under it the glass is a shade lighter, like ground seen at night
      const vw = d.min, a0 = Math.max(0, d.idx(this.T(x0)) - 1), a1 = Math.min(vw.length - 1, T >= d.tLast ? vw.length - 1 : d.idx(T) - 1), sk = Math.max(1, Math.floor(v.spp * 2 / 60)), V = [];
      for (let i = a0; i <= a1; i += sk) { const x = this.X(vw[i].t + 60); V.push([x, this.Y(vw[i].vw, x)]); }
      const inside = () => { c.save(); this.band(c, p.y0 - 14, p.y1 + 4, x0 - 5, x1 + 1); c.clip(); };
      if (V.length > 1) { inside(); const last = V[V.length - 1], ye = this.bend(p.y1 + 2, x1); c.beginPath(); V.forEach((q, i) => i ? c.lineTo(...q) : c.moveTo(...q)); const yl = Math.max(...V.map(q => q[1])), yh = Math.min(...V.map(q => q[1])); c.lineTo(x1, this.Y(vw[a1].vw, x1)); c.lineTo(x1, ye); c.lineTo(V[0][0], ye); c.closePath();
        const gr = c.createLinearGradient(0, yh, 0, Math.min(ye, yh + 130)); gr.addColorStop(0, 'rgba(70,125,175,.17)'); gr.addColorStop(1, 'rgba(70,125,175,0)'); c.fillStyle = gr; c.fill(); c.restore(); }

      // volume at each price, from the left edge; the value area is the brighter part, the most traded price carries a line
      const pr = d.profile(T), rh = Math.max(1, 2 * pps), wmax = (x1 - x0) * .30, grp = Math.max(1, Math.ceil(2.2 / rh)); let gm = 0; const R = [];
      for (let k = 0; k < pr.v.length; k += grp) { let q = 0; for (let j = 0; j < grp && k + j < pr.v.length; j++) q += pr.v[k + j]; gm = Math.max(gm, q); R.push([d.lo + k * 2, q]); } this.prof = pr;
      if (step < 84) for (const [a, q] of R) { const b = a + grp * 2; if (b < v.lo || a > v.hi || !q) continue; const ya = this.Y(b, x0), yb = this.Y(a, x0), inn = a >= pr.a && b <= pr.b; c.fillStyle = inn ? 'rgba(96,150,205,.26)' : 'rgba(96,150,205,.11)'; c.fillRect(x0 - 4, ya, 4 + wmax * q / gm, Math.max(.8, yb - ya - (yb - ya > 3 ? 1 : .2))); }

      // levels
      const L = d.known(T), foc = st.plan; c.lineCap = 'butt';
      for (const l of L) { if (l.px < v.lo || l.px > v.hi) continue; const a = Math.max(x0, this.X(l.k)), tk = l.taken ? this.X(l.taken) : null, hot = foc && Math.abs(foc.px - l.px) < .3, soft = l.id === 'pdc' || l.id === 'opn'; if (a > x1) continue;
        const end = tk == null ? x1 : cl(tk, x0, x1); c.lineWidth = hot ? 1.8 : 1; c.strokeStyle = hot ? 'rgba(235,245,255,.95)' : C.line + (soft ? '.30)' : '.52)'); c.setLineDash(soft ? [2, 4] : []); if (end > a) { this.bow(c, l.px, a, end); c.stroke(); }
        if (tk != null) { c.setLineDash([3, 5]); c.lineWidth = 1; c.strokeStyle = C.line + '.15)'; this.bow(c, l.px, Math.max(a, end), x1); c.stroke(); c.setLineDash([]); if (tk > x0 && tk < x1) { const y = this.Y(l.px, tk), age = T - l.taken, r = 3.6; if (age < 420 && st.motion) { const q = age / 420; c.strokeStyle = `rgba(230,244,255,${.7 * (1 - q)})`; c.lineWidth = 1.5; this.bow(c, l.px, Math.max(x0, tk - 90 * Math.sqrt(q)), Math.min(x1, tk + 90 * Math.sqrt(q))); c.stroke(); } c.lineWidth = 1.4; c.strokeStyle = '#dfeeff'; c.fillStyle = '#04070c'; c.beginPath(); c.moveTo(tk, y - r); c.lineTo(tk + r, y); c.lineTo(tk, y + r); c.lineTo(tk - r, y); c.closePath(); c.fill(); c.stroke(); } }
        c.setLineDash([]); }
      if (pr.top > v.lo && pr.top < v.hi) { c.strokeStyle = 'rgba(120,180,235,.5)'; c.lineWidth = 1; c.setLineDash([1, 3]); this.bow(c, pr.top, x0, x1); c.stroke(); c.setLineDash([]); }

      if (foc) this.zones(c, d, T, st, foc, xn);

      // candles. up = filled ice, down = hollow violet
      const big = step >= 84, bw = cl(step * .66, 1, 26); this.close = big;
      for (const b of vis) { const x = this.X(b.t + s / 2), up = b.c >= b.o, yo = this.Y(b.o, x), yc = this.Y(b.c, x), yh = this.Y(b.h, x), yl = this.Y(b.l, x), ya = Math.min(yo, yc), h = Math.max(1, Math.abs(yo - yc)); if (x < x0 - bw || x > x1 + bw) continue;
        if (big && b.cells) { this.cells(c, b, x, step, pps); }
        const w = big ? 7 : bw; c.strokeStyle = up ? C.ice : C.vio; c.lineWidth = w > 5 ? 1.3 : 1;
        if (w < 2.6) { c.globalAlpha = .95; c.beginPath(); c.moveTo(x, yh); c.lineTo(x, yl); c.stroke(); c.lineWidth = Math.max(1.4, w); c.beginPath(); c.moveTo(x, ya); c.lineTo(x, ya + h); c.stroke(); c.globalAlpha = 1; continue; }
        c.beginPath(); c.moveTo(x, yh); c.lineTo(x, ya); c.moveTo(x, ya + h); c.lineTo(x, yl); c.stroke();
        if (up) { const q = c.createLinearGradient(x - w / 2, 0, x + w / 2, 0); q.addColorStop(0, '#d9f3ff'); q.addColorStop(.35, C.ice); q.addColorStop(1, '#58b2e6'); c.fillStyle = q; c.fillRect(x - w / 2, ya, w, h); }
        else { c.fillStyle = 'rgba(58,34,120,.72)'; c.fillRect(x - w / 2, ya, w, h); c.lineWidth = 1.25; c.strokeRect(x - w / 2 + .6, ya + .6, w - 1.2, Math.max(.4, h - 1.2)); } }
      // fair price line on top, thin
      if (V.length > 1) { inside(); c.beginPath(); V.forEach((q, i) => i ? c.lineTo(...q) : c.moveTo(...q)); c.lineWidth = 1.5; c.strokeStyle = 'rgba(214,232,250,.78)'; c.setLineDash([7, 3]); c.stroke(); c.setLineDash([]); c.globalAlpha = .4; c.lineWidth = 1; this.bow(c, vw[a1].vw, V[V.length - 1][0], x1); c.stroke(); c.globalAlpha = 1; c.restore(); }

      // volume, and bought minus sold, for every bar
      const vy0 = g.vol[0], vy1 = g.vol[1], dy0 = g.del[0], dy1 = g.del[1], vm = Math.max(1, ...vis.map(b => b.v)), dm = Math.max(1, ...vis.filter(b => b.rec).map(b => Math.abs(b.bought - b.sold)));
      for (const b of vis) { const x = this.X(b.t + s / 2), w = Math.max(1, Math.min(step * .72, 30)), up = b.c >= b.o; if (x < x0 || x > x1) continue; const h = b.v / vm * (vy1 - vy0), yb = this.bend(vy1, x); c.fillStyle = up ? 'rgba(120,195,240,.62)' : 'rgba(150,120,235,.62)'; c.fillRect(x - w / 2, yb - h, w, h);
        const ym = this.bend((dy0 + dy1) / 2, x); if (b.rec) { const q = b.bought - b.sold, e = q / dm * (dy1 - dy0) / 2; c.fillStyle = q >= 0 ? C.ice : C.vio2; c.fillRect(x - w / 2, Math.min(ym, ym - e), w, Math.max(1, Math.abs(e))); } else { c.fillStyle = C.line + '.22)'; c.fillRect(x - .6, ym - .6, 1.2, 1.2); } }

      // clock and sessions
      const hr = [300, 900, 1800, 3600, 7200, 14400, 21600].find(q => q / v.spp >= 62) || 21600; for (let t = Math.ceil(this.T(x0 + 16) / hr) * hr; t < v.tR; t += hr) { const x = this.X(t); if (x > x1 - 22) break; c.strokeStyle = C.line + '.3)'; c.lineWidth = 1; const y = this.bend(g.timeY - 13, x); c.beginPath(); c.moveTo(x, y); c.lineTo(x, y + 3); c.stroke(); G.text(c, G.clock(t, false), x, this.bend(g.timeY, x), { al: 'center', c: C.dim }); }
      if (!st.read) { const ss = [['Asia', 0, 480, '.30)'], ['London', 480, 930, '.5)'], ['New York', 930, 1320, '.85)'], ['', 1320, 1380, '.2)']];
      for (const [n, a, b, al] of ss) { const xa = Math.max(x0, this.X(d.t0 + a * 60) + 1), xb = Math.min(this.X(d.t0 + b * 60) - 1, x1 + 40); if (xb <= xa) continue; c.strokeStyle = C.line + al; c.lineWidth = 2.5; this.bow(c, g.stripY, xa, xb, true); c.stroke(); c.font = G.font(13); if (n && xb - xa > c.measureText(n).width + 8) G.text(c, n, xa + 2, this.bend(g.stripY + 16, xa + 20), { c: C.dim }); }
      }
      if (!st.read) for (const n of d.news) { const x = this.X(n[0]); if (x < x0 || x > x1) continue; const y = this.bend(g.stripY, x); c.fillStyle = '#fff'; c.beginPath(); c.moveTo(x, y - 5); c.lineTo(x + 5, y); c.lineTo(x, y + 5); c.lineTo(x - 5, y); c.fill(); c.strokeStyle = 'rgba(255,255,255,.22)'; c.setLineDash([2, 4]); c.beginPath(); c.moveTo(x, y + 6); c.lineTo(x, this.bend(p.y1, x)); c.stroke(); c.setLineDash([]); }

      // now
      const yn = this.Y(px, xn); c.strokeStyle = 'rgba(255,255,255,.55)'; c.lineWidth = 1; c.setLineDash([2, 3]); this.bow(c, px, xn, x1 + 6); c.stroke(); c.setLineDash([]); c.fillStyle = '#fff'; c.beginPath(); c.arc(xn, yn, 3, 0, 7); c.fill();
      if (foc) this.roads(c, d, T, st, foc, xn);
      this.names(c, d, T, st, L, pr, xn, px);
      this.tape(c, d, st, px, pps);
      if (st.read) { const r = st.read; c.strokeStyle = 'rgba(255,255,255,.75)'; c.lineWidth = 1; c.beginPath(); c.moveTo(r.x, this.bend(p.y0 - 6, r.x)); c.lineTo(r.x, this.bend(dy1, r.x)); c.stroke(); this.bow(c, r.px, x0, x1); c.stroke(); }
      c.restore();
    }
    cells(c, b, x, step, pps) {
      const k = BUCK.find(q => q * pps >= 15.5) || 200, m = new Map(); let mx = 0; for (const [q, z] of b.cells) { const a = Math.floor(q / k) * k, e = m.get(a) || [0, 0]; e[0] += z[0]; e[1] += z[1]; m.set(a, e); mx = Math.max(mx, e[0], e[1]); } this.bucket = k;
      let top = null; for (const [a, z] of m) if (!top || z[0] + z[1] > top[1]) top = [a, z[0] + z[1]]; const hw = step / 2 - 4;
      for (const [a, z] of m) { const ya = this.Y(a + k, x), yb = this.Y(a, x), h = yb - ya - 1; const L = z[1] / mx, R = z[0] / mx; c.fillStyle = `rgba(116,78,232,${.12 + .5 * L})`; c.fillRect(x - 6 - (hw - 6) * L, ya, (hw - 6) * L, h); c.fillStyle = `rgba(62,150,215,${.12 + .5 * R})`; c.fillRect(x + 6, ya, (hw - 6) * R, h);
        if (top[0] === a) { c.strokeStyle = 'rgba(255,255,255,.8)'; c.lineWidth = 1; c.strokeRect(x - hw, ya, hw * 2, h); }
        if (h > 12) { const o = { bl: 'middle' }; G.text(c, String(z[1]), x - 9, ya + h / 2 + .5, { ...o, al: 'right', c: '#ded2ff', b: z[1] > z[0] * 1.5 }); G.text(c, String(z[0]), x + 9, ya + h / 2 + .5, { ...o, c: '#dff4ff', b: z[0] > z[1] * 1.5 }); } }
    }
    /* risk under, goal above: light in the empty right side only, from the entry on */
    away(m) { return m.entry < this.v.lo || m.entry > this.v.hi; }
    zones(c, d, T, st, m, xn) {
      if (m.entry != null && this.away(m)) return;
      if (m.entry == null || m.stop == null || !m.odds && !m.tOn) return; const p = this.geo.plot, a = m.tOn && !m.future ? cl(this.X(m.tOn), p.x0, p.x1) : Math.min(xn + 4, p.x1), top = p.y0 - 8, bot = p.y1 + 4, y = q => cl(this.y0(q), top, bot);
      const gw = st.grow; const paint = (q0, col, a1, a2) => { const q = m.entry + (q0 - m.entry) * gw, ya = y(m.entry), yb = y(q); this.band(c, Math.min(ya, yb), Math.max(ya, yb), a, p.x1); const g = c.createLinearGradient(0, this.bend(ya, p.x1), 0, this.bend(yb, p.x1)); g.addColorStop(0, col + a1 + ')'); g.addColorStop(1, col + a2 + ')'); c.fillStyle = g; c.fill(); if (this.y0(q) >= top && this.y0(q) <= bot) { c.strokeStyle = col + '.95)'; c.lineWidth = 1.5; this.bow(c, q, a, p.x1); c.stroke(); } };
      const w = m.state === 'waiting' ? .6 : 1; if (m.target != null) paint(m.target, 'rgba(110,200,250,', .05 * w, .30 * w); paint(m.stop, 'rgba(130,90,245,', .10 * w, .40 * w);
      c.strokeStyle = '#fff'; c.lineWidth = 1.6; c.setLineDash(m.about ? [5, 4] : []); this.bow(c, m.entry, a, p.x1); c.stroke(); c.setLineDash([]);
    }
    /* both roads, as gates to fly through: as many and as bright as the setup's own record, never one line to the goal */
    roads(c, d, T, st, m, xn) {
      if (!m.odds || !m.odds.ok || m.target == null || m.state === 'won' || m.state === 'lost') return; const p = this.geo.plot, w = m.odds.won / m.odds.n, X1 = p.x1 - 8, W = X1 - xn; if (W < 50) return;
      if (st.grow < .6 || this.away(m)) return; const lim = q => cl(this.y0(q), p.y0 + 2, p.y1 - 2), y0 = this.y0(st.px), on = m.state === 'on', ye = lim(m.entry), xe = on ? xn : xn + W * .30;
      const run = (yt, share, col, solid) => { const n = Math.max(3, Math.min(Math.round(4 + 7 * share), Math.floor(Math.hypot(X1 - xe, yt - ye) / 15))); for (let i = 0; i <= n; i++) { const t = (i + .6) / (n + .8), e = t * t * (3 - 2 * t), x = xe + (X1 - xe) * t, ya = on ? y0 : ye, y = this.bend(ya + (yt - ya) * e, x), z = 1 - t * .45, a = (.50 + .50 * share) * (.55 + .45 * Math.sin(Math.PI * Math.min(1, t + .25))), sw = 5.6 * z, sh = 4.2 * z, dy = Math.sign(yt - ya); c.globalAlpha = a; c.strokeStyle = col; c.fillStyle = col; c.lineWidth = 1.6; c.beginPath(); if (solid) { c.moveTo(x - sw, y - dy * sh * .6); c.lineTo(x, y + dy * sh); c.lineTo(x + sw, y - dy * sh * .6); c.closePath(); c.fill(); } else { c.moveTo(x - sw, y - dy * sh * .7); c.lineTo(x, y + dy * sh); c.lineTo(x + sw, y - dy * sh * .7); c.stroke(); } } c.globalAlpha = 1; };
      if (!on) { c.strokeStyle = 'rgba(255,255,255,.45)'; c.setLineDash([1, 4]); c.lineWidth = 1.5; c.beginPath(); c.moveTo(xn, this.bend(y0, xn)); c.quadraticCurveTo(xn + W * .14, this.bend(ye + (ye - y0) * .3, xe), xe, this.bend(ye, xe)); c.stroke(); c.setLineDash([]); }
      run(lim(m.target), w, C.ice, true); run(lim(m.stop), 1 - w, C.vio, false);
    }
    /* names live in the empty right side only, never on a candle */
    names(c, d, T, st, L, pr, xn, px) {
      const p = this.geo.plot, v = this.v, m = st.plan, x = p.x1 - 6, used = [], said = new Set(), room = p.x1 - xn - 14; if (room < 62) return;
      const yp = cl(this.Y(px, p.x1 + 30), p.y0, p.y1), must = (s, y, o) => [0, 17, -17, 34, -34, 51].some(q => put(s, y + q, o));
      const put = (s, y, o) => { if (said.has(s)) return false; if (y < p.y0 - 4 || y > p.y1 + 24) return false; if (Math.abs(this.bend(y, x - 30) - 4.5 - yp) < 22) return false; for (const u of used) if (Math.abs(u - y) < 16.5) return false; c.font = G.font(13, o.b); if (c.measureText(s).width > room) return false; used.push(y); said.add(s); G.text(c, s, x, this.bend(y, x - 30), { al: 'right', halo: 1, ...o }); return true; };
      if (m && m.entry != null && this.away(m)) { const up = m.entry > px, y = up ? p.y0 + 2 : p.y1 - 2; must(`${m.side === 'long' ? 'Buy' : 'Sell'} at ${G.fmt(m.entry, 0)}`, y, { b: 1, c: '#fff' }); must(`${G.pts(m.entry - px)} pts ${up ? 'up' : 'down'}`, y + (up ? 17 : -17), { c: C.txt }); }
      else if (m && m.entry != null && (m.odds || m.tOn)) { const s = m.side === 'long' ? 1 : -1, end = m.state === 'won' || m.state === 'lost', ab = m.about ? 'about ' : ''; const at = (q, a, b, col, dir) => { if (q == null) return; const yy = this.y0(q), off = yy < p.y0 || yy > p.y1, y = cl(yy, p.y0 + 2, p.y1 - 2) + (dir > 0 ? 17 : -6); if (off && !end) b = `${G.pts(q - m.entry)} pts away`; must(a, y, { c: col, b: 1 }); if (b) put(b, y + (dir > 0 ? 17 : -17), { c: col }); };
        const yt = this.y0(m.target ?? m.entry), inT = Math.abs(yt - this.y0(m.entry)) > 60;
        if (!end) { at(m.target, `Goal +$${m.win}`, m.odds && m.odds.ok ? `${m.odds.won} won` : '', '#c6ecff', inT ? s : -s); at(m.stop, `Risk -$${m.risk}`, m.odds && m.odds.ok ? `${m.odds.n - m.odds.won} lost` : '', '#d6c6ff', s); } else must(`${m.usd > 0 ? 'Won +' : 'Lost -'}$${Math.abs(Math.round(m.usd))}`, this.y0(m.x) + (m.x > m.entry ? -6 : 17), { c: m.usd > 0 ? '#c6ecff' : '#d6c6ff', b: 1 });
        const hot = L.find(l => Math.abs(l.px - m.px) < .3); if (hot) put(m.future ? m.level.replace(/^the /, '').replace(/^(\w{3})\w*day's/, '$1').replace(/^./, q => q.toUpperCase()) : hot.short, this.y0(hot.px) + (s > 0 ? -5 : 15), { c: '#fff' }); }
      const A = L.concat([{ short: 'Fair price', px: d.vwap(T), v: 1 }, { short: 'Most traded', px: pr.top, v: 1 }]).filter(l => l.px > v.lo && l.px < v.hi && l.id !== 'opn').sort((a, b) => (a.taken ? 1 : 0) - (b.taken ? 1 : 0) || Math.abs(a.px - px) - Math.abs(b.px - px)); let n = m && m.odds ? 2 : 6;
      for (const l of A) { if (n <= 0) break; const y = this.y0(l.px); if (put(l.short, y - 4, { c: l.taken ? '#b3c1d3' : l.v ? '#a9cdec' : C.txt })) { n--; if (l.taken && put('swept ' + G.clock(l.taken, false), y + 13, { c: '#b3c1d3' })) n--; } }
    }
    /* the price scale: a tape like an altimeter's, last price in the window */
    tape(c, d, st, px, pps) {
      const g = this.geo, p = g.plot, v = this.v, x = p.x1, xr = Math.min(g.W, g.S[2]) - 7, w = xr - x; c.fillStyle = 'rgba(16,26,38,.72)'; this.band(c, p.y0 - 14, p.y1 + 6, x, xr); c.fill(); c.strokeStyle = C.line + '.45)'; c.lineWidth = 1; c.beginPath(); c.moveTo(x + .5, this.bend(p.y0 - 12, x)); c.lineTo(x + .5, this.bend(p.y1 + 6, x)); c.stroke();
      const sm = this.stp / 5, yl = this.Y(px, x + w / 2); c.beginPath(); for (let q = Math.ceil(v.lo / sm); q * sm <= v.hi; q++) { const y = this.Y(q * sm, x), mj = q % 5 === 0; c.moveTo(x, y); c.lineTo(x + (mj ? 8 : 4), y); } c.strokeStyle = C.line + '.6)'; c.stroke();
      const pr = this.prof; if (pr) { const ya = this.Y(Math.min(pr.b, v.hi), xr), yb = this.Y(Math.max(pr.a, v.lo), xr); if (yb > ya) { c.fillStyle = 'rgba(120,180,235,.6)'; c.fillRect(xr - 3, ya, 2, yb - ya); } }
      for (let q = Math.ceil(v.lo / this.stp) * this.stp; q <= v.hi; q += this.stp) { const y = this.Y(q, x + w / 2); if (Math.abs(y - yl) < 24 || y < this.bend(p.y0 - 6, x)) continue; G.text(c, G.fmt(q, 0), xr - 6, y + 4.5, { al: 'right', c: '#b9c8da' }); }
      // window with rolling digits
      const s = G.fmt(px), fs = 15; c.font = G.font(fs, 1); const cw = c.measureText('0').width, tw = [...s].reduce((a, q) => a + (/\d/.test(q) ? cw : c.measureText(q).width), 0), bw = tw + 14, bx = xr - bw, by = cl(yl, p.y0, p.y1) - 14, h = 28;
      c.beginPath(); c.moveTo(bx - 8, by + h / 2); c.lineTo(bx, by + 5); c.lineTo(bx, by); c.lineTo(xr, by); c.lineTo(xr, by + h); c.lineTo(bx, by + h); c.lineTo(bx, by + h - 5); c.closePath(); c.fillStyle = '#e8f5ff'; c.fill();
      c.save(); c.beginPath(); c.rect(bx, by + 2, bw, h - 4); c.clip(); let X = bx + 7; const o = st.roll && st.roll.from, e = st.roll ? st.roll.e : 1, dir = st.roll ? st.roll.dir : 1; for (let i = 0; i < s.length; i++) { const ch = s[i], wd = /\d/.test(ch) ? cw : c.measureText(ch).width, od = o && o.length === s.length ? o[i] : ch; if (od !== ch && e < 1) { G.text(c, od, X, by + 19.5 - dir * e * 24, { s: fs, b: 1, c: '#06101a' }); G.text(c, ch, X, by + 19.5 + dir * (1 - e) * 24, { s: fs, b: 1, c: '#06101a' }); } else G.text(c, ch, X, by + 19.5, { s: fs, b: 1, c: '#06101a' }); X += wd; c.font = G.font(fs, 1); } c.restore();
    }
  }
  G.Glass = Glass;
})(window.CP = window.CP || {});
