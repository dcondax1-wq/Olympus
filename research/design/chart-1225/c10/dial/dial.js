/* Day dial, part 3: the chart itself. Takes a Day, a moment and a camera; draws light (gl.js) and words (2D canvas on top). */
(function (G) {
  'use strict';
  const ICE = [.5, .83, 1], VIO = [.6, .42, 1], WHT = [.93, .97, 1], DIM = [.42, .52, .66], { fmt, clock, SESS } = G;
  const rgba = (c, a) => `rgba(${c.map(v => Math.round(v * 255)).join(',')},${a})`, mix = (a, b, t) => a + (b - a) * t, cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), ss = (a, b, v) => { v = cl((v - a) / (b - a)); return v * v * (3 - 2 * v); };
  const FONT = '-apple-system,"SF Pro Text","Helvetica Neue","Segoe UI",Roboto,Arial,sans-serif';
  const SEAM = 28, GAP = 82800 * SEAM / (360 - SEAM) / 2;                      // the ring is open 28 degrees at the top: the price scale lives there
  const RING = { ref: 172, d0: 71, d1: 87, p0: 91, p1: 162, h0: 164.5, h1: 180, v0: 181.5, v1: 195.5 };   // radii on a 195.5 px dial
  const step = r => { for (const s of [2, 4, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000]) if (s >= r) return s; return 2000; };
  class Dial {
    constructor(gl2, words) { this.L = new G.Light(gl2); this.W2 = words; this.c = words.getContext('2d'); this.cam = { u: 0, t: 0, sx: 0, lo: 0, hi: 1 }; this.tf = 0; }
    size(W, H, dpr, lay) { this.W = W; this.H = H; this.dpr = dpr; this.lay = lay; this.L.size(W, H, dpr); const w = Math.round(W * dpr), h = Math.round(H * dpr); if (this.W2.width !== w || this.W2.height !== h) { this.W2.width = w; this.W2.height = h; } this.S = lay.R / 195.5; this.sx0 = RING.ref * this.S * (360 - SEAM) * Math.PI / 180 / 82800; }
    setDay(D) { this.D = D; this.cam.lo = this.cam.hi = 0; }
    seam(end) { return end ? this.D.t1 + GAP : this.D.t0 - GAP; }
    /* camera -> the bend and the bands. u 0 = dial, 1 = flat */
    view(T) {
      const { D, cam, S, lay } = this, u = cam.u, f = lay.flat, H = f.y1 - f.y0, R = (k) => (RING[k] - RING.ref) * S, k = (1 - u) / (RING.ref * S);
      const vt = 38 * lay.f, ht = 22 * lay.f, dt = 46 * lay.f, F = { v1: 0, v0: -vt, h1: -vt - 3, h0: -vt - ht, p1: -vt - ht - 6, p0: -H + dt + 8, d1: -H + dt, d0: -H }, off = f.y0;            // flat bands, y down from the top of the plot
      const B = {}; for (const q of ['v0', 'v1', 'h0', 'h1', 'p0', 'p1', 'd0', 'd1']) B[q] = mix(R(q), F[q] - F.h1, u);
      const V = { k, ox: mix(lay.cx, f.ax, u), oy: mix(lay.cy - RING.ref * S, off - F.h1, u), flat: u, B, sx: cam.sx, t: cam.t, lean: this.lean || .6 };
      V.x = t => (t - cam.t) * cam.sx; V.y = p => B.p0 + (p - cam.lo) / (cam.hi - cam.lo) * (B.p1 - B.p0); V.T = x => cam.t + x / cam.sx; V.P = y => cam.lo + (y - B.p0) / (B.p1 - B.p0) * (cam.hi - cam.lo);
      V.xs = [V.x(D.t0), V.x(D.t1), V.x(T), 0]; V.band = [B.p0, B.p1, B.d0 - 6, B.v1 + 3 * S]; V.sy = (B.p1 - B.p0) / (cam.hi - cam.lo); this.V = V; return V;
    }
    at(x, y) { return G.bend(this.V, x, y); }
    /* the price range the camera should show at T */
    want(T) {
      const { D, cam, lay } = this, B = D.bars(T, 5), u = cam.u; let a = 1e9, b = -1e9, a2 = 1e9, b2 = -1e9; const w0 = cam.t - (lay.flat.ax - lay.flat.x0) / cam.sx, w1 = cam.t + (lay.flat.x1 - lay.flat.ax) / cam.sx;
      for (const q of B) { a = Math.min(a, q.l); b = Math.max(b, q.h); if (q.t + 300 > w0 && q.t < w1) { a2 = Math.min(a2, q.l); b2 = Math.max(b2, q.h); } }
      if (a > b) { a = D.min[0].l; b = D.min[0].h; } if (a2 > b2) { a2 = a; b2 = b; }
      for (const p of this.plansNow || []) if (p.entry != null && p.target != null && (p.state === 'on' || p.state === 'close')) { const l = Math.min(p.stop, p.target), h = Math.max(p.stop, p.target), rm = (b - a) * .35 + 60, r2 = (b2 - a2) * .6 + 40; a = Math.min(a, Math.max(l, a - rm)); b = Math.max(b, Math.min(h, b + rm)); a2 = Math.min(a2, Math.max(l, a2 - r2)); b2 = Math.max(b2, Math.min(h, b2 + r2)); }
      const g = (l, h, m, k) => { const c = (l + h) / 2, s = Math.max(h - l, m) * k; return [c - s / 2, c + s / 2]; }, d = g(a, b, 90, 1.05), f = g(a2, b2, 24, 1.14), e = ss(.1, .9, u); return [mix(d[0], f[0], e), mix(d[1], f[1], e)];
    }
    /* words along the ring (or straight on the flat chart) */
    word(s, x, y, size, col, al, align = 0, wt = 500, halo = 0) {
      if (al <= .02) return; const c = this.c, V = this.V; c.font = `${wt} ${size}px ${FONT}`; c.fillStyle = typeof col === 'string' ? col : rgba(col, al); c.globalAlpha = typeof col === 'string' ? al : 1; c.textBaseline = 'middle'; c.textAlign = 'center';
      const w = c.measureText(s).width, sc = 1 + y * V.k; let x0 = x + (align < 0 ? w / 2 : align > 0 ? -w / 2 : 0) / sc;
      if (halo) { c.lineJoin = 'round'; c.lineWidth = halo; c.strokeStyle = `rgba(3,4,8,${.86 * al})`; }
      const put = (g, px, py, r) => { c.save(); c.translate(px, py); if (r) c.rotate(r); if (halo) c.strokeText(g, 0, .5); c.fillText(g, 0, .5); c.restore(); };
      if (V.k * w < .02) { const [px, py, t] = G.bend(V, x0, y); put(s, px, py, t); c.globalAlpha = 1; return; }
      const flip = Math.cos(x0 * V.k) < -.05 ? -1 : 1; let a = -w / 2, pre = 0;
      for (let i = 0; i < s.length; i++) { const e = c.measureText(s.slice(0, i + 1)).width, m = (pre + e) / 2; pre = e; const [px, py, t] = G.bend(V, x0 + flip * (a + m) / sc, y); put(s[i], px, py, t + (flip < 0 ? Math.PI : 0)); } c.globalAlpha = 1;
    }
    draw(T, st = {}) {
      const { D, L, S, c } = this, u = this.cam.u, V = this.view(T), B = V.B, tf = this.tfNow = this.tf || (u < .5 ? 15 : 5), s = tf * 60, bars = D.bars(T, tf), x = V.x, y = V.y, now = x(T), px = D.price(T), bw = s * V.sx, big = bw * (1 + (B.p0 + B.p1) / 2 * V.k), dial = 1 - ss(0, .5, u), flat = ss(.6, 1, u), f = this.lay.flat;
      const vx0 = u > .98 ? (f.x0 - 4 - V.ox) : -1e9, vx1 = u > .98 ? (f.x1 + 4 - V.ox) : 1e9, vis = (a, b) => b > vx0 && a < vx1; this.big = big;
      L.begin(); c.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); c.clearRect(0, 0, this.W, this.H);
      const X0 = Math.max(V.xs[0], vx0), X1 = Math.min(V.xs[1], vx1), A = D.area(T), ar = this.A = A; if (!(X1 > X0)) { this._fin(T, V, A); return; }
      this.occ = []; this.tags = []; const inP = p => p >= this.cam.lo && p <= this.cam.hi;
      // ---- the ring lines and the minute track
      L.box(X0, B.v0 - .4, X1, B.v0 + .4, DIM, .5); L.box(X0, B.h0 - .3, X1, B.h0 + .3, DIM, .4); L.box(X0, B.d0 - 2.4, X1, B.d0 - 1.8, DIM, .28);
      const dm = (B.d0 + B.d1) / 2; L.box(X0, dm - .3, X1, dm + .3, DIM, .45);
      if (dial > 0) { const q = step(16 / V.sy) / 4; for (let p = Math.ceil(this.cam.lo / q) * q, i; p <= this.cam.hi; p += q) { const Y = y(p), g = Math.round(p / q) % 4 === 0, w = (g ? 7 : 3.4) / (1 + Y * V.k); for (const e of [V.xs[0], V.xs[1]]) L.box(e === V.xs[0] ? e - w - 2 : e + 2, Y - .35, e === V.xs[0] ? e - 2 : e + w + 2, Y + .35, WHT, (g ? .7 : .35) * dial); }
        L.box(X0, B.v1 + 1.6 * S, X1, B.v1 + 2.3 * S, WHT, .2 * dial); }
      const tk = 300 * V.sx < 2.4 ? 900 : 300; for (let t = D.t0; t <= D.t1; t += tk) { const X = x(t); if (!vis(X, X)) continue; const h = t % 3600 === 0, fut = t >= T; if (h) L.box(X - .5, B.h0, X + .5, B.h0 + 3.4, WHT, .55); if (fut && !h) L.box(X + bw * .3, B.v0 + 1, X + bw * .3 + .9, B.v0 + 2.6, DIM, .75); if (h && u < .5) L.box(X - .35, B.v0, X + .35, B.v1, WHT, fut ? .3 : .16); }
      for (const [nm, a, b] of SESS) { const p = x(D.t0 + a * 3600), q = x(D.t0 + b * 3600); if (!vis(p, q)) continue; const on = T >= D.t0 + a * 3600 && T < D.t0 + b * 3600; L.box(Math.max(p, X0), B.h0 - .9, Math.min(q, X1), B.h0 + .9, nm === 'New York' ? WHT : nm === 'London' ? ICE : VIO, on ? .95 : .55, .9, on ? 7 : 3); }
      // ---- levels of the day: most traded price, value area, fair price
      const full = (p, col, al, w, dash, a = X0, b = X1) => { if (inP(p) && b > a) L.box(a, y(p) - w / 2, b, y(p) + w / 2, col, al, 0, 0, dash); };
      full(A.hi, ICE, .24, .7); full(A.lo, ICE, .24, .7); full(A.top, ICE, .8, 1.1, 0);
      const known = D.known(T), nr = D.near(px, T), sel = this.sel;
      for (const l of known) { if (!inP(l.px)) continue; const a = Math.max(x(l.k), X0), hot = l === nr.up || l === nr.dn || l.id === sel, end = l.taken ? x(l.taken) : X1, Y = y(l.px); if (vis(a, end)) { L.box(a, Y - .45, Math.min(end, X1), Y + .45, WHT, hot ? .75 : .36, 0, hot ? 3 : 0); }
        if (l.taken && vis(end, end)) { const q = ss(0, 1200, T - l.taken), g = 1 - q, r = 2.4 + 9 * g * (st.still ? 0 : 1); L.seg(end, Y, end, Y, WHT, .9, 4.4, 5); if (g > 0 && g < 1) { L.box(end - 26 * (1 - g) - 6, Y - .6, end + 26 * (1 - g) + 6, Y + .6, WHT, g, .6, 9); L.seg(end, Y, end, Y, WHT, .35 * g, r * 2, 16); } } }
      // ---- volume teeth, bought against sold, candles
      const cross = this.tf ? 0 : ss(.3, .7, u);
      if (this.tf) this._bars(bars, tf, 1, T, st, V, vis, dm); else { if (cross > 0) this._bars(cross < 1 ? D.bars(T, 5) : bars, 5, cross, T, st, V, vis, dm); if (cross < 1) { this._bars(D.bars(T, 5), 5, 1 - cross, T, st, V, vis, dm, 1); this._bars(D.bars(T, 15), 15, 1 - cross, T, st, V, vis, dm, 2); } }
      this.occ.push([now - 7 / (1 + V.B.p0 * V.k), now + 7 / (1 + V.B.p0 * V.k), V.B.p0, V.B.p1]);
      let last = null; for (let i = 0, n = D.idx(T), sk = tf === 60 ? 15 : 5; i < n; i += sk) { const j = Math.min(i + sk - 1, n - 1), X = x(D.min[j].t + 60), Y = y(D.vw[j]); if (last && vis(last[0], X) && Y > B.p0 && Y < B.p1) { L.seg(last[0], last[1], X, Y, [.03, .04, .07], .8, 3); L.seg(last[0], last[1], X, Y, WHT, .8, 1.3); } last = [X, Y]; }
      // ---- news of the day
      for (const n of D.news) { const X = x(n.t); if (!vis(X, X)) continue; L.box(X - .5, B.p0, X + .5, B.p1, WHT, .5, 0, 3, 5); L.seg(X, B.v1 + 3 * S * dial, X, B.v0, WHT, 1, 2.6, 6); }
      // ---- the bot's mock-ups
      for (const p of st.plans || []) this._plan(p, T, px, V, X0, X1, st);
      // ---- now: the hand, the last price all the way round
      const yp = y(px); full(px, WHT, .5, .8, 5);
      if (dial > 0) { L.box(now - .8, B.d0 - 6 * S, now + .8, B.v1 + 2 * S, WHT, dial, .8, 9); L.box(now - 1.7, B.v0 - 1, now + 1.7, B.v1 + 5 * S, WHT, dial, 1.7, 12); }
      if (flat > 0) L.box(now - .5, B.d0, now + .5, B.v1, WHT, .55 * flat, 0, 5);
      L.seg(now, yp, now, yp, WHT, 1, 5.6, 14);
      if (st.read) { const X = x(st.read.t + s / 2), Y = cl(y(st.read.p), B.p0, B.p1); L.box(X - .4, B.d0, X + .4, B.v1, WHT, .85); L.box(X0, Y - .35, X1, Y + .35, WHT, .55); L.seg(X, Y, X, Y, WHT, 1, 7, 10); }
      this._words(T, V, A, known, nr, px, dial, flat, bars, st); this._fin(T, V, A);
    }
    _bars(bars, tf, fade, T, st, V, vis, dm, part = 3) {
      const { D, L } = this, { x, y, B } = V, s = tf * 60, bw = s * V.sx, big = bw * (1 + (B.p0 + B.p1) / 2 * V.k), vm = D.vmax[tf], dx = D.dmax[tf], cells = big >= 58, lod = ss(9, 20, big), n0 = L.short.n, m0 = L.long.n; const age = b => st.lit ? 1 : .5 + .5 * Math.exp(-Math.max(0, T - b.t) / 7200);
      for (let i = 0; i < bars.length; i++) {
        const b = bars[i], a = x(b.t), e = a + bw; if (!vis(a, e)) continue; const up = b.c >= b.o, col = up ? ICE : VIO, gl = age(b), m = (a + e) / 2, hv = cl(b.v / vm, .02, 1.12), hot = i === st.bar;
        if (part & 1) { const pad = Math.max(.32, bw * .16); L.box(a + pad, B.v0 + .6, e - pad, B.v0 + .6 + hv * (B.v1 - B.v0 - .6), col, .4 + .55 * gl, Math.min(2, bw * .2), hv > .8 ? 5 : 0);
        const dh = (B.d1 - B.d0) / 2; if (b.rec) { const q = cl(b.d / dx, -1, 1), h = Math.max(.7, Math.abs(q) * dh); q >= 0 ? L.box(a + pad, dm, e - pad, dm + h, ICE, .55 + .45 * gl, Math.min(2, bw * .2)) : L.box(a + pad, dm - h, e - pad, dm, VIO, .65 + .35 * gl, Math.min(2, bw * .2)); }
        else L.box(m - .5, dm - .5, m + .5, dm + .5, DIM, .9); if (hot) L.box(a, B.d0, e, B.v1, WHT, .1, 2, 0); } if (!(part & 2)) continue;
        const yh = y(b.h), yl = y(b.l), yo = y(b.o), yc = y(b.c), w = cells ? 4 : bw * (big < 9 ? .8 : .72), bx = cells ? a + 3 : m - w / 2, wx = cells ? a + 5 : m, y0 = Math.min(yo, yc), y1 = Math.max(yo, yc, y0 + .9), near = T - b.t < 3600;
        this.occ.push([a, e, yl, yh]);
{ const h = Math.max(.4, Math.min(.8, Math.max(.55, bw * .1))), al = .5 + .4 * gl; if (cells) L.box(wx - h, yl, wx + h, yh, col, al); else { if (y0 > yl) L.box(wx - h, yl, wx + h, y0, col, al); if (yh > y1) L.box(wx - h, y1, wx + h, yh, col, al); } }
        if (up || lod < .5 || cells) L.box(bx, y0, bx + w, y1, col, .62 + .38 * gl, Math.min(2.5, w * .18), near && !st.lit ? 6 : 0);
        else { L.box(bx, y0, bx + w, y1, [.05, .035, .11], 1, Math.min(2.5, w * .18)); const q = 1.3; L.box(bx, y0, bx + q, y1, VIO, 1, 0); L.box(bx + w - q, y0, bx + w, y1, VIO, 1, 0); L.box(bx, y0, bx + w, y0 + q, VIO, 1, 0); L.box(bx, y1 - q, bx + w, y1, VIO, 1, 0); }
        // inside the bar: the price where most traded (middle), bought and sold at each price (close)
        if (b.cells && lod > .3 && !cells) { let k = null, z = 0; for (const [p, v] of b.cells) if (v[0] + v[1] > z) { z = v[0] + v[1]; k = p + 1; } L.box(bx - 1.5, y(k) - 1, bx + w + 1.5, y(k) + 1, WHT, .95 * lod, 1); }
        if (cells && b.cells) this._cells(b, a, bw, y, V, big);
      }
      if (fade < 1) for (const [Q, n] of [[L.short, n0], [L.long, m0]]) for (let i = n; i < Q.n; i++) Q.a[i * 12 + 7] *= fade;
    }
    _fin(T, V, A) {
      const P = this.D.profile(T), n = P.length; if (!this.pt || this.pt.length !== n) this.pt = new Uint8Array(n); for (let i = 0; i < n; i++) { const s = (P[Math.max(0, i - 1)] + 2 * P[i] + P[Math.min(n - 1, i + 1)]) / 4; this.pt[i] = Math.min(255, s / (A.max || 1) * 255); }
      const D = this.D, c = this.cam, r = n * 2; V.tex = [(c.lo - D.lo) / r, (c.hi - c.lo) / r, 0, 0]; V.va = [V.y(A.lo), V.y(A.hi), 0, 0]; this.L.draw(V, this.pt);
    }
    _cells(b, a, bw, y, V, big) {
      const L = this.L, c = this.c, bs = step(15.5 / V.sy), M = new Map(); let mx = 0, mk = 0; for (const [p, v] of b.cells) { const k = Math.floor(p / bs) * bs, e = M.get(k) || M.set(k, [0, 0]).get(k); e[0] += v[0]; e[1] += v[1]; if (e[0] + e[1] > mx) { mx = e[0] + e[1]; mk = k; } }
      this.bs = bs; const x0 = a + 9, x1 = a + bw - 3, mid = (x0 + x1) / 2, two = big >= 94; c.font = `500 13px ${FONT}`; c.textBaseline = 'middle';
      for (const [k, v] of M) { const y0 = y(k) + .7, y1 = y(k + bs) - .7, t = v[0] + v[1]; if (y1 < V.B.p0 || y0 > V.B.p1) continue; const h = Math.sqrt(t / mx), win = v[0] >= v[1] * 3 ? 1 : v[1] >= v[0] * 3 ? -1 : 0;
        L.box(x0, y0, mid - .5, y1, VIO, .08 + .34 * h * (v[1] / t) * 1.4, 2); L.box(mid + .5, y0, x1, y1, ICE, .06 + .3 * h * (v[0] / t) * 1.4, 2); if (k === mk) { L.box(x0, y1 - .5, x1, y1 + .5, WHT, .95); L.box(x0, y0 - .5, x1, y0 + .5, WHT, .95); }
        const [px, py] = this.at(mid, (y0 + y1) / 2); if (two) { c.textAlign = 'right'; c.fillStyle = win < 0 ? '#fff' : 'rgba(214,204,255,.92)'; c.fillText(v[1], px - 4, py + .5); c.textAlign = 'left'; c.fillStyle = win > 0 ? '#fff' : 'rgba(205,238,255,.95)'; c.fillText(v[0], px + 4, py + .5); }
        else { c.textAlign = 'center'; c.fillStyle = v[0] >= v[1] ? 'rgba(205,238,255,.95)' : 'rgba(214,204,255,.95)'; c.fillText((v[0] >= v[1] ? '+' : '-') + Math.abs(v[0] - v[1]), px, py + .5); } }
    }
    _plan(p, T, px, V, X0, X1, st) {
      const L = this.L, { x, y, B } = V, s = p.side === 'long' ? 1 : -1, foc = !st.focus || st.focus === p.id, end = p.state === 'won' || p.state === 'lost', on = p.state === 'on', cy = v => cl(v, B.p0, B.p1);
      if (p.px != null && y(p.px) > B.p0 && y(p.px) < B.p1 && !end && p.state !== 'cancelled') { const a = p.next ? x(T) : Math.max(X0, x(T - 3600)); L.box(a, y(p.px) - .8, Math.min(X1, x(T) + 7200 * V.sx), y(p.px) + .8, WHT, foc ? .95 : .4, .8, p.state === 'close' ? 9 : 5); }
      if (p.entry == null || p.target == null || p.stop == null || p.state === 'cancelled') return;
      const k = V.flat > .5 ? 1 : 1.35, a = on || end ? x(p.tOn) : x(T), b = end ? Math.max(x(p.tEnd), a + 6) : Math.min(V.xs[1], Math.max(x(T) + 5400 * k * Math.min(V.sx, 60 / 5400 / 1) , a + 30)), fade = end ? 1 - .75 * ss(600, 5400, T - p.tEnd) : 1, al = fade * (foc ? 1 : .4) * (p.state === 'waiting' ? .7 : 1), about = p.about;
      if (b <= a) return; const e = cy(y(p.entry)), g = cy(y(p.target)), r = cy(y(p.stop));
      const fl = this.big >= 58 && end ? .25 : 1; L.box(a, Math.min(e, g), b, Math.max(e, g), ICE, .2 * al * fl, 1.5, 0); L.box(a, Math.min(e, r), b, Math.max(e, r), VIO, .3 * al * fl, 1.5, 0, 4);
      if (foc) { if (!end) this.occ.push([a, b, Math.min(g, r), Math.max(g, r)]); this.tags = V.flat > .6 && (!end || T - p.tEnd < 2400) ? [[a, e, g, r, s, p, al * ss(.6, 1, V.flat)]] : []; }
      L.box(a, e - .6, b, e + .6, WHT, .95 * al, .6, 0, about ? 5 : 0); if (g > B.p0 && g < B.p1) L.box(a, g - .8, b, g + .8, ICE, al, .8, 6, about ? 5 : 0); if (r > B.p0 && r < B.p1) L.box(a, r - .8, b, r + .8, VIO, al, .8, 4, about ? 5 : 0);
      if (end) { const X = x(p.tEnd), Y = cy(y(p.x != null ? p.x : p.state === 'won' ? p.target : p.stop)), q = ss(0, 900, T - p.tEnd); L.seg(X, Y, X, Y, WHT, al, 5, 6 + 14 * (1 - q)); if (this.big < 58) L.seg(a, e, X, Y, WHT, .8 * al, 1.2, 0, 5); }
      // both roads, as wide and as bright as the setup's own record; none when there is no record
      if (!end && p.odds && p.odds.ok && foc) { const w = p.odds.won / p.odds.n, x0 = on ? x(T) : a, y0 = on ? y(px) : e, m = (yy, pr, col) => { let q = null; for (let i = 0; i <= 14; i++) { const z = i / 14, X = mix(x0, b, z), Y = mix(y0, yy, z * z * (3 - 2 * z)) + Math.sin(z * Math.PI) * 0; if (q && i % 2) L.seg(q[0], q[1], X, Y, col, (.35 + .65 * pr) * al, .8 + 3.4 * pr, 4 * pr); q = [X, Y]; } }; if (b - x0 > 8) { m(g, w, ICE); m(r, 1 - w, VIO); } }
    }
    /* what the two quiet bands are, written where they are empty */
    _keys(V, T, now, fs, f) {
      const { D } = this, B = V.B, u = V.flat, rec = Object.keys(D.flow).length > 0, col = [.62, .72, .84], dm = (B.d0 + B.d1) / 2;
      if (u < .5) { const a = 1 - ss(.1, .4, u); this.word('Volume', V.x(D.t0 + 12.4 * 3600), (B.v0 + B.v1) / 2 + 1.5, 13, col, a, 0, 500); this.word(rec ? 'Bought / sold from 9:30' : 'Bought / sold not recorded', V.x(D.t0 + 6.2 * 3600), dm, 13, col, a, 0, 500, 5); }
      else { const X = f.x1 - V.ox - 6, a = ss(.7, 1, u); if (X - now > 74) this.word('Volume', X, B.v0 + 11, 13, col, a, 1, 500); if (X - now > 90) this.word('Bought / sold', X, dm + 11, 13, col, a, 1, 500); } }
    /* free = no candle under these words */
    _free(x0, x1, Y, h) { for (const o of this.occ) if (o[1] > x0 && o[0] < x1 && o[2] - h < Y && o[3] + h > Y) return false; const m = 9 / (1 + Y * this.V.k); for (const o of this.lab) if (o[1] > x0 - m && o[0] < x1 + m && Math.abs(o[2] - Y) < this.lay.fs + 2.5) return false; return true; }
    _words(T, V, A, known, nr, px, dial, flat, bars, st) {
      const { D, S, c } = this, now0 = V.x(T), B = V.B, { x, y } = V, fs = this.lay.fs, mid = this.lab = []; c.textBaseline = 'middle';
      // hours and sessions
      const yh = (B.h0 + B.h1) / 2 + .6, H = [[2, '8 PM'], [6, '12 AM'], [8, '2 AM'], [11, '5 AM'], [13, '7 AM'], [15.5, '9:30'], [17, '11 AM'], [20, '2 PM'], [22, '4 PM']], u = V.flat;
      if (u < .5) { const al = 1 - ss(.2, .5, u); for (const [h, s] of H) this.word(s, x(D.t0 + h * 3600), yh, fs, T >= D.t0 + h * 3600 ? WHT : [.62, .7, .8], .9 * al, 0, 500); for (const [n, a, b] of SESS) { const on = T >= D.t0 + a * 3600; this.word(n, x(D.t0 + (a + b) / 2 * 3600), yh, fs, n === 'New York' ? WHT : n === 'London' ? ICE : [.74, .64, 1], al * (on ? 1 : .75), 0, 700); } }
      else { const al = ss(.5, .8, u), f = this.lay.flat, sp = 62 / V.sx, g = [300, 900, 1800, 3600, 7200, 10800, 14400].find(v => v >= sp) || 14400; for (let t = D.t0; t <= D.t1; t += g) { const X = x(t), sx = V.ox + X; if (sx < f.x0 + 18 || sx > f.x1 - 30) continue; this.word(clock(t, g >= 3600), X, yh, 13, WHT, .82 * al, 0, 500); } }
      const hw = (s, w = 600) => { c.font = `${w} ${fs}px ${FONT}`; return c.measureText(s).width; };
      // names on the lines, only where no candle is
      const f = this.lay.flat, lo = u > .5 ? f.x0 - V.ox + 4 : V.xs[0] + 8, hi = u > .5 ? f.x1 - V.ox - 6 : V.xs[1] - 6;
      const name = (s, p, a, b, col, al, side = 1, wt = 600) => { const Y0 = y(p); if (Y0 < B.p0 + 4 || Y0 > B.p1 - 4) return; const w = hw(s, wt) / (1 + Y0 * V.k) + 8; a = Math.max(a, lo); b = Math.min(b, hi); for (const sd of [side, -side]) { const Y = Y0 + sd * (fs * .5 + 2.5); if (Y < B.p0 + fs * .4 || Y > B.p1 - fs * .3) continue; for (let e = b; e - w >= a; e -= 5 / Math.max(.5, 1 + Y0 * V.k)) if (this._free(e - w, e, Y, fs * .5 + 1)) { this.lab.push([e - w, e, Y]); this.word(s, e - w / 2, Y, fs, col, al, 0, wt); return true; } } };
      for (const [a, , g, r, s, p, al] of this.tags) for (const [t, Y, sd, cc] of [[p.state === 'won' ? 'Goal reached' : `Goal +$${p.win}`, g, s, [.75, .92, 1]], [p.state === 'lost' ? 'Exit hit' : `Exit -$${p.risk}`, r, -s, [.82, .75, 1]]]) { const yy = Y + sd * (fs * .5 + 5), w = hw(t, 700); if (yy > B.p1 || yy < B.p0) continue; const X = Math.min(a + 3, f.x1 - V.ox - w - 4); if (V.ox + X < f.x0 || V.ox + a > f.x1 - 12 || (/^(won|lost)$/.test(p.state) && !this._free(X, X + w, yy, 6))) continue; this.lab.push([X, X + w, yy]); this.word(t, X, yy, 13, cc, al, -1, 700, 3); }
      const w = [...known].sort((a, b) => (b === nr.up || b === nr.dn) - (a === nr.up || a === nr.dn) || Math.abs(a.px - px) - Math.abs(b.px - px)), end = V.xs[1];
      for (const n of D.news) { const s = (/jobs/i.test(n.name) ? 'Jobs report' : n.name.replace(/\(.*\)/, '').trim()) + ' ' + clock(n.t, false), ww = hw(s) / (1 + B.p0 * V.k) + 8, X = x(n.t); for (const yy of [B.p1 - fs * .7, B.p0 + fs * .8, B.p1 - fs * 2]) { const q = [[X + 4, X + 4 + ww], [X - 4 - ww, X - 4]].find(z => this._free(z[0], z[1], yy, fs * .5)); if (q) { this.lab.push([q[0], q[1], yy]); this.word(s, (q[0] + q[1]) / 2, yy, fs, WHT, 1, 0, 600); break; } } }
      name('Most traded', A.top, lo, end, [.62, .87, 1], 1);
      let k = 0; for (const l of w) { if (k >= (u > .5 ? 7 : 6)) break; const nm = l.name.replace("First half hour's", 'First 30 min'), go = s => name(s, l.px, x(l.k), l.taken ? x(l.taken) : end, l === nr.up || l === nr.dn ? WHT : [.7, .78, .88], 1, l.px >= px ? 1 : -1); if ((l.taken && go(nm + ', broken ' + clock(l.taken, false))) || go(nm)) k++; }
      if (u > .5) name('Value area', A.hi, lo, end, [.62, .8, .95], .95); this._keys(V, T, now0, fs, f, bars);
      { const i = Math.max(0, D.idx(T) - 1); name('Fair price', D.vw[i], x(T) - 200, x(T) + 160, WHT, .95); }
      // price scale: up the open seam of the dial, on the right of the flat chart
      const pxs = V.sy, sp = step(18.5 / pxs), rng = this.cam;
      if (dial > 0) { const X = x(this.seam(this.cam.t > D.t0 + 40000)), dt = G.date(D.t1).split(' '); this.word(dt[0] + ' ' + dt[2], X, yh, fs, WHT, dial * .95, 0, 700); for (let p = Math.ceil(rng.lo / sp) * sp; p <= rng.hi; p += sp) { if (y(p) < B.p0 + 5 || y(p) > B.p1 - 3) continue; this.word(fmt(p, 0), X, y(p), fs, [.8, .87, .95], dial, 0, 500); } }
      if (flat > 0) { const g = c.createLinearGradient(f.x1 - 10, 0, f.x1 + 4, 0); g.addColorStop(0, 'rgba(3,4,7,0)'); g.addColorStop(1, `rgba(3,4,7,${flat})`); c.fillStyle = g; c.fillRect(f.x1 - 10, f.y0 - 4, this.W, f.y1 - f.y0 + 8); c.textAlign = 'left'; c.font = `500 13px ${FONT}`; const Y = p => V.oy - y(p), sq = step(34 / pxs); for (let p = Math.ceil(rng.lo / sq) * sq; p <= rng.hi; p += sq) { if (Math.abs(Y(p) - Y(px)) < 17) continue; c.fillStyle = `rgba(205,220,238,${.9 * flat})`; c.fillText(fmt(p, 0), f.x1 + 6, Y(p)); }
        const q = st.read ? st.read.p : px, yy = Y(q); c.fillStyle = `rgba(240,247,255,${flat})`; c.beginPath(); const s = fmt(q, 2), tw = (c.font = `700 13px ${FONT}`, c.measureText(s).width); const rx = Math.min(f.x1 + 1, this.W - tw - 12); c.roundRect(rx, yy - 11, tw + 10, 22, 5); c.fill(); c.fillStyle = `rgba(4,6,12,${flat})`; c.fillText(s, rx + 5, yy + .5); }
      // the heart of the watch
      if (dial > 0) { const cx = V.ox, cy = V.oy + 1 / (V.k || 1e-6); if (cy < 4000) { c.globalAlpha = dial; c.textAlign = 'center'; const m = st.read, z = Math.min(1.45, S); c.fillStyle = '#f2f8ff'; c.font = `600 ${25.5 * z}px ${FONT}`; c.fillText(fmt(m ? m.bar.c : px), cx, cy - 1); c.font = `500 ${14 * Math.min(1.2, z)}px ${FONT}`; c.fillStyle = 'rgba(196,212,232,.95)'; c.fillText(clock(m ? m.t : Math.min(T, D.tLast)), cx, cy + 25 * z); const ch = (m ? m.bar.c : px) - D.min[0].o; c.fillStyle = ch >= 0 ? '#9fe0ff' : '#c3adff'; c.fillText((ch >= 0 ? '▲ ' : '▼ ') + fmt(Math.abs(ch)), cx, cy - 27 * z); c.globalAlpha = 1; } }
    }
  }
  Object.assign(G, { Dial, RING, GAP, cl, ss, mix });
})(window.Dial = window.Dial || {});
