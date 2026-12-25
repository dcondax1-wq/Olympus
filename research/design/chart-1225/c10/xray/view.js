/* The X-ray, part 3: one frame. V.draw(S) puts a session (model.js) on the light table (gl.js) and writes the numbers. No clocks, no touch, no story here.
   S = { D, tf, T, f (bar under the scanner), s (px a bar), A (extra px the scanner opens), xf, pc, ppt, plan, planA, roads, dev(bar), read, move, spark } */
(function (root) {
  'use strict';
  const X = root.XRAY, ICE = [.46, .80, 1], VIO = [.61, .40, 1], WHITE = [.90, .95, 1], STEEL = [.42, .52, .68], SIG = .74;
  const cl = (v, a, b) => Math.max(a, Math.min(b, v)), sm = (a, b, v) => { v = cl((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
  X.C = { ICE, VIO, WHITE, STEEL }; X.u = { cl, sm, mix };
  const T_ = { ice: '#a9dcff', vio: '#c9b2ff', white: '#f2f7ff', soft: '#a7b4c9', dim: '#8593ab' };
  X.View = class {
    constructor(gl, ink) { this.L = new X.Table(gl); this.ink = ink; this.g = ink.getContext('2d'); this.keep = {}; }
    size(W, H, dpr) {
      this.W = W; this.H = H; this.dpr = dpr; this.L.size(W, H, dpr); const c = this.ink; if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
      const wide = this.wide = W >= 900, x1 = wide ? W - 430 : W - 72, low = wide ? H - 34 : H - 34;
      const sy = low - 46, card = wide ? 0 : Math.max(136, H * .155);                              // from below: the day strip, the words, the time row, the contracts, the stage
      const row = wide ? sy - 34 : sy - 14 - card - 26, vy1 = row - 16, vh = wide ? 84 : cl(H * .078, 50, 72), y1 = vy1 - vh - 10;
      this.B = { x0: wide ? 24 : 0, x1, ax: x1 + 8, y0: wide ? 172 : 178, y1, sess: wide ? 132 : 146, v0: vy1 - vh, v1: vy1, row, sx0: wide ? 84 : 66, sx1: wide ? x1 : W - 18, sy0: sy + 4, sy1: low - 6, card: sy - 14 - card };
      return this.B;
    }
    X(S, i) { const u = i - S.f; return S.xf + S.s * u + S.A * SIG * Math.tanh(u / SIG); }
    wid(S, i) { const c = Math.cosh(cl((i - S.f) / SIG, -20, 20)); return S.s + S.A / (c * c); }
    at(S, x) { let a = S.f - 400, b = S.f + 400; for (let k = 0; k < 30; k++) { const m = (a + b) / 2; this.X(S, m) < x ? a = m : b = m; } return (a + b) / 2; }
    Y(S, p) { return (this.B.y0 + this.B.y1) / 2 - (p - S.pc) * S.ppt; }
    price(S, y) { return S.pc - (y - (this.B.y0 + this.B.y1) / 2) / S.ppt; }
    text(s, x, y, o) { const g = this.g; g.font = `${o.w || 500} ${o.z || 13}px -apple-system,"SF Pro Text",Inter,system-ui,sans-serif`; g.textAlign = o.a || 'left'; g.globalAlpha = o.o == null ? 1 : o.o; if (o.halo) { g.lineWidth = 4; g.lineJoin = 'round'; g.strokeStyle = `rgba(2,4,8,${o.halo})`; g.strokeText(s, x, y); } g.fillStyle = o.c || T_.soft; g.fillText(s, x, y); g.globalAlpha = 1; }
    measure(s, z, w) { this.g.font = `${w || 500} ${z || 13}px -apple-system,"SF Pro Text",Inter,system-ui,sans-serif`; return this.g.measureText(s).width; }
    /** the closed bars and the forming one at S.T */
    list(S) { const B = S.D.bars(S.tf); let n = B.length; while (n && B[n - 1].t + B[n - 1].len > S.T) n--; const live = B[n] && B[n].t < S.T ? S.D.forming(B[n], S.T) : null; return { B, n, live, N: n + (live ? 1 : 0), get: i => (i < n ? B[i] : i === n ? live : null) }; }
    range(S, Q, pad) { let h = -1e9, l = 1e9; const a = Math.max(0, Math.floor(this.at(S, this.B.x0 + 6))), z = Math.min(Q.N - 1, Math.ceil(this.at(S, this.B.x1 - 4))); for (let i = a; i <= z; i++) { const b = Q.get(i); h = Math.max(h, b.h); l = Math.min(l, b.l); } return [h, l, a, z]; }

    draw(S) {
      const { L, B, g } = this, D = S.D, Q = this.list(S), last = Q.get(Q.N - 1), px = last ? last.c : 0, y = p => this.Y(S, p), x = i => this.X(S, i), it = t => (t - D.b5[0].t) / (S.tf * 60) - .5;
      this.S = S; this.Q = Q; g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); g.clearRect(0, 0, this.W, this.H); g.textBaseline = 'middle'; g.fontVariantNumeric = 'tabular-nums'; try { g.fontKerning = 'none'; } catch (e) { /* old */ } L.begin();
      const a = Math.max(0, Math.floor(this.at(S, B.x0 - 12))), z = Math.min(Q.N - 1, Math.ceil(this.at(S, B.x1 + 4))), foc = cl(Math.round(S.f), 0, Q.N - 1), fb = Q.get(foc), hw = (S.s + S.A) / 2, edge = Q.N ? x(Q.N - 1) + this.wid(S, Q.N - 1) / 2 : B.x0;
      const clipX = v => cl(v, B.x0, B.x1); this.busy = []; this.tags = []; this.flags = [];
      // ---- the plate: the column of light the scanner throws, its two rails and their scale
      const open = sm(4, 40, S.A), mv = S.move || 0;
      L.glow(S.xf, (B.y0 + B.y1) / 2, 210, (B.y1 - B.y0) * .62, [.10, .22, .42], .20 + mv * .1, 1.6);
      L.plate(S.xf, B.sess + 8, B.v1 + 3, hw + 7, [.20, .42, .72], .115 * open + .03, .32);
      for (const e of [-1, 1]) { const r = S.xf + e * (hw + 7); if (r < B.x0 + 1 || r > B.x1) continue; L.vline(r, B.sess + 8, B.v1 + 3, 1, WHITE, (.40 + mv * .5) * open + .04); L.glow(r, (B.y0 + B.y1) / 2, 14 + mv * 16, (B.y1 - B.y0) * .56, ICE, (.10 + .34 * mv) * open, 1.8); for (const yy of [B.sess + 8, B.v1 + 3]) L.hline(r - (e > 0 ? 9 : 0), r + (e > 0 ? 0 : 9), yy, 1.4, WHITE, .7 * open); }
      // ---- the price scale: a ruler
      const steps = [1, 2, 5, 10, 25, 50, 100, 200, 250, 500], step = steps.find(v => v * S.ppt >= 46) || 1000, fine = step / 5, top = this.price(S, B.y0 - 4), bot = this.price(S, B.y1 + 4), grid = [];
      for (let p = Math.ceil(bot / fine) * fine; p <= top; p += fine) { const big = Math.abs(p / step - Math.round(p / step)) < 1e-6, yy = y(p); L.hline(B.x1 + (big ? -7 : -3), B.x1 + 1, yy, 1, STEEL, big ? .75 : .38); if (big) { L.hline(B.x0, B.x1 - 8, yy, 1, STEEL, .085); grid.push([p, yy]); } if (open > .3) for (const e of [-1, 1]) { const r = S.xf + e * (hw + 7); if (r > B.x0 && r < B.x1) L.hline(r, r + e * (big ? 6 : 3), yy, 1, WHITE, (big ? .42 : .2) * open); } }
      // ---- the day's skeleton: contracts at each price, behind everything, growing from the scale
      const F = D.profile(S.T), pw = this.wide ? 130 : 58; if (F.rows.length) { const m = Math.max(1, Math.ceil(2.4 / (2 * S.ppt))), acc = new Map(); let mx = 0; F.rows.forEach(r => { const k = Math.floor(r[0] / 2 / m); const v = (acc.get(k) || 0) + r[1]; acc.set(k, v); mx = Math.max(mx, v); });
        for (const [k, v] of acc) { const p = (k * m + m / 2) * 2, yy = y(p); if (yy < B.y0 || yy > B.y1) continue; const inn = p >= F.lo && p <= F.hi; L.box(B.x1 - 9 - pw * v / mx, yy - m * S.ppt, B.x1 - 9, yy + m * S.ppt, inn ? [.30, .44, .68] : [.24, .31, .45], inn ? .24 : .16); L.box(B.x1 - 10 - pw * v / mx, yy - m * S.ppt, B.x1 - 9 - pw * v / mx, yy + m * S.ppt, [.55, .70, .95], inn ? .62 : .34); }
        for (const p of [F.lo, F.hi]) { const yy = y(p); if (yy > B.y0 && yy < B.y1) { L.hline(B.x1 - 9 - pw * .55, B.x1 - 8, yy, 1, WHITE, .34, 3); } }
        const yy = y(F.most); if (yy > B.y0 && yy < B.y1) { L.hline(B.x1 - 9 - pw * 1.04, B.x1 - 8, yy, 1.5, WHITE, .72); L.hline(B.x0, B.x1 - 9 - pw * 1.04, yy, 1, WHITE, .2, 1.5); } this.F = F; }
      // ---- sessions and news on top of the film
      for (const s of X.SESS) { const t0 = D.t0 + (s[1] - 1080) * 60, t1 = D.t0 + (s[2] - 1080) * 60; if (S.T <= t0) continue; const xa = clipX(x(it(t0) + 0)), xb = clipX(Math.min(x(it(Math.min(t1, S.T)) - 0), B.x1)); if (xb - xa < 3) continue; L.hline(xa + 2, xb - 2, B.sess + 8, 1.2, s[0] === 'New York' ? WHITE : s[0] === 'London' ? ICE : VIO, .42); if (x(it(t0)) > B.x0 + 2) L.vline(xa, B.sess + 8, B.v1, 1, STEEL, .26, 3); const w = this.measure(s[0], 13), cx = cl((xa + xb) / 2, xa + w / 2 + 4, xb - w / 2 - 4); if (xb - xa > w + 10) this.text(s[0], cx, B.sess - 3, { a: 'center', c: T_.dim }); }
      for (const n of D.news) { if (n.t > S.T + 3600) continue; const nx = x(it(n.t)); if (nx < B.x0 + 8 || nx > B.x1 - 8) continue; L.vline(nx, B.sess + 8, B.v1, 1.2, WHITE, .4, 2); L.box(nx - 3, B.sess + 5, nx + 3, B.sess + 11, WHITE, .95, 3); }
      // ---- levels: a line that is whole until price goes through it
      const lv = D.levels(S.T); this.lv = lv;
      for (const q of lv) { const yy = y(q.px); if (yy < B.y0 - 2 || yy > B.y1 + 2) continue; const xs = clipX(x(it(q.k))), xt = q.when ? clipX(x(it(q.when))) : B.x1 - 8, near = 1 - sm(8, 46, Math.abs(q.px - px) * S.ppt), col = q.side > 0 ? [.62, .82, 1] : q.side < 0 ? [.74, .66, 1] : [.7, .76, .86];
        L.hline(xs, xt, yy, 1.1, col, q.side ? .42 + .3 * near : .24, q.side ? 0 : 2); if (q.when) { L.hline(xt, B.x1 - 8, yy, 1, col, .2, 4); if (xt > B.x0 + 4 && xt < B.x1 - 10) { L.box(xt - 3.2, yy - 3.2, xt + 3.2, yy + 3.2, WHITE, .85, 3.2); L.box(xt - 1.6, yy - 1.6, xt + 1.6, yy + 1.6, [0, 0, 0], 1, 1.6, 1); } const k = S.spark ? S.spark(q) : 0; if (k > 0) { L.hline(Math.max(B.x0, xt - 260 * (1 - k * .4)), Math.min(B.x1, xt + 260 * (1 - k * .4)), yy, 1.6, WHITE, k, 0, 1); L.glow(xt, yy, 120, 26, col, .7 * k, 2); } } }
      // ---- the plan's own ground
      if (S.plan && S.planA > .01) this.plan(S, Q, x, y, it, edge, px);
      // ---- the fair price
      for (let i = Math.max(1, a); i <= z; i++) { const b = Q.get(i), v = D.vwap(Math.min(S.T, b.t + b.len)), v0 = D.vwap(b.t); if (!v || !v0) continue; const xa = x(i - .5), xb = x(i + .5), n = Math.max(1, Math.round((xb - xa) / 5)); for (let k = 0; k < n; k++) { const f = (k + .5) / n, yy = y(mix(v0, v, f)), xx = mix(xa, xb, f); if (yy > B.y0 && yy < B.y1 && xx > B.x0 && xx < B.x1 && (S.s > 4 || i % 2)) L.box(xx - .85, yy - .85, xx + .85, yy + .85, WHITE, .62, .85); } }
      // ---- the candles
      const nums = [], vol = b => (b.cells ? b.v : b.v / D.feed); let vmax = 1; for (let i = a; i <= z; i++) vmax = Math.max(vmax, vol(Q.get(i)));
      for (let i = a; i <= z; i++) {
        const b = Q.get(i), cx = x(i), w = this.wid(S, i), up = b.c >= b.o, col = up ? ICE : VIO, xr = sm(19, 40, w), dv = b.live ? 1 : S.dev ? S.dev(b) : 1, far = Math.abs(i - S.f), light = mix(1, .62, sm(.6, 5, far) * open * (1 - sm(30, 90, S.s))), half = Math.max(.6, mix(Math.min(w * .34, 11), w * .47, xr)), r = mix(Math.min(2.2, half), 7, xr);
        const yo = y(b.o), yc = y(b.c), yh = y(b.h), yl = y(b.l); if (cx < B.x0 - w || cx > B.x1 + w) continue; if (cx + half > B.x1 - 8) continue;
        L.clip(B.y0 - 14, B.y1 + 4); this.busy.push([cx - half - 2, yh - 3, cx + half + 2, yl + 3]);
        const ya = Math.min(yo, yc), yb = Math.max(yo, yc, ya + 1), ww = mix(Math.min(1.5, Math.max(.8, w * .14)), 1.2, xr);
        if (xr > .02) { L.glow(cx, (yh + yl) / 2, half * 1.5, (yl - yh) * .62 + 10, col, .10 * xr, 1.5); }
        L.box(cx - ww / 2, yh, cx + ww / 2, ya, mixc(col, WHITE, .25 + .5 * xr), light * mix(.85, .6, xr), .5, .6); L.box(cx - ww / 2, yb, cx + ww / 2, yl, mixc(col, WHITE, .25 + .5 * xr), light * mix(.85, .6, xr), .5, .6);
        L.shell(cx, ya, yb, half, col, 1, xr, up, light, r);
        if (xr > .04) this.inside(S, b, cx, half, w, xr, dv, y, nums, ya, yb, i === foc);
        if (b.live) { L.glow(cx, yc, 26, 26, WHITE, .5, 2.2); }
        L.clip(null); // the contracts under it: bought above the line, sold below; one grey bar where that was not recorded
        const vm = (B.v0 + B.v1) / 2, hh = (B.v1 - B.v0) / 2 - 3, vw = Math.max(.6, Math.min(w * .38, mix(9, w * .46, xr))), rad = Math.min(2, vw);
        if (b.cells) { const m = vmax / 2 * 1.12, u = Math.min(1, b.bought / m) * hh * dv, d = Math.min(1, b.sold / m) * hh * dv, win = b.d >= 0; L.box(cx - vw, vm - 1 - u, cx + vw, vm - 1, mixc(ICE, WHITE, .1), (win ? .82 : .4) * light, rad, .5); L.box(cx - vw, vm + 1, cx + vw, vm + 1 + d, VIO, (win ? .42 : .9) * light, rad, .5); }
        else { const u = vol(b) / vmax * hh; L.box(cx - vw, vm - 1 - u, cx + vw, vm + 1 + u, STEEL, .5 * light, rad, .4); }
      }
      L.hline(B.x0, B.x1, (B.v0 + B.v1) / 2, 1, STEEL, .3);
      // ---- the last price
      if (last) { const yy = y(px); if (yy > B.y0 - 2 && yy < B.y1 + 2) L.hline(Math.min(edge + 2, B.x1 - 10), B.x1 + 2, yy, 1.2, WHITE, .6, 3); this.tag(px, yy, X.fmt(px, 2), 0, 1); }
      this.strip(S, D, last);
      if (S.read) this.cross(S);
      L.end();
      this.words(S, Q, { a, z, x, y, it, px, grid, foc, fb, nums, F, edge, open, hw });
      return this;
    }

    /** what is inside a candle */
    inside(S, b, cx, half, w, xr, dv, y, nums, ya, yb, foc) {
      const L = this.L, B = this.B;
      if (!b.cells) {                                                                                        // not recorded by price: its own 1-minute bars
        const n = b.ones.length; if (!n) return; const st = half * 1.72 / Math.max(n, b.len / 60), hw = Math.max(.6, st * .3), x0 = cx - half * .86; b.ones.forEach((m, i) => { const xx = x0 + st * (i + .5), up = m.c >= m.o, c = up ? ICE : VIO, a = Math.min(y(m.o), y(m.c)), z = Math.max(y(m.o), y(m.c), a + 1); L.box(xx - .5, y(m.h), xx + .5, y(m.l), WHITE, .4 * xr, .5); L.shell(xx, a, z, hw, c, xr, 0, up, .85, 1.5); }); return;
      }
      const lab = sm(74, 92, w), max = half * mix(.96, .56, lab), m = Math.max(1, Math.ceil(2.6 / (2 * S.ppt))), rows = this.rows(b, m), top = Math.max(...rows.map(r => Math.max(r[1], r[2]))), hh = Math.max(.9, m * S.ppt - .8), g = 2.2;
      rows.forEach((r, i) => { const yy = y(r[0]), e = dv >= 1 ? 1 : sm(0, 1, dv * 1.7 - .7 * Math.abs(i / rows.length - .5) * 2), k = (r[1] + r[2]) / (2 * top); if (yy < B.y0 - 4 || yy > B.y1 + 4) return;
        const f = (r[1] >= 20 || r[2] >= 20) && Math.max(r[1], r[2]) >= 3 * Math.min(r[1], r[2]) ? (r[1] > r[2] ? 1 : -1) : 0, s = .52 + .85 * k; L.glow(cx, yy, half * 1.02, hh + 1.5, mixc(r[1] >= r[2] ? ICE : VIO, WHITE, .2), .30 * Math.pow(k, 1.3) * xr * e, 1.1);
        if (r[1]) L.rib(cx + g, cx + g + Math.max(.8, max * r[1] / top * e), yy, hh, ICE, xr, s * (f > 0 ? 1.7 : 1), f > 0 ? .9 : k * .4); if (r[2]) L.rib(cx - g, cx - g - Math.max(.8, max * r[2] / top * e), yy, hh, VIO, xr, s * (f < 0 ? 1.8 : 1.12), f < 0 ? .9 : k * .4); });
      if (w > 60) for (const o of b.over) { const yy = y(o[0] + 1); if (yy > B.y0 && yy < B.y1) this.flags.push([cx + o[1] * (half + 4), yy, o[1], sm(60, 90, w) * dv]); }
      const ym = y(b.most + 1); L.glow(cx, ym, half * 1.1, 9 + half * .12, WHITE, .42 * xr * dv, 2); L.box(cx - 2.6, ym - 2.6, cx + 2.6, ym + 2.6, WHITE, xr, 2.6);     // the price where most traded
      if (b.stuck) { for (const yy of [ya - 3, yb + 3]) { L.hline(cx - half * .98, cx + half * .98, yy, 2, WHITE, .95 * xr); } L.glow(cx, (ya + yb) / 2, half * 1.5, (yb - ya) / 2 + 26, WHITE, .3 * xr, 1.8); for (const e of [-1, 1]) L.vline(cx + e * half * .98, ya - 3, yb + 3, 2, WHITE, .8 * xr); }
      if (lab > .05) { const mm = Math.max(1, Math.ceil(15.5 / (2 * S.ppt))), RR = this.rows(b, mm); RR.forEach(r => { const yy = y(r[0]); if (yy < B.y0 + 4 || yy > B.y1 - 4) return; const f = 0, mo = b.most >= r[3] && b.most < r[3] + mm * 2; nums.push([cx, half, yy, r[1], r[2], f, mo, lab * sm(.5, 1, dv), b.t, r[3], mm]); }); }
    }
    /** a bar's recorded prices in steps of m x 2 points: [middle, bought, sold, from] */
    rows(b, m) { const k = '_r' + m; if (b[k]) return b[k]; const q = new Map(); b.cells.forEach(c => { const i = Math.floor(c[0] / 2 / m), r = q.get(i) || [(i * m + m / 2) * 2, 0, 0, i * m * 2]; r[1] += c[1]; r[2] += c[2]; q.set(i, r); }); return (b[k] = [...q.values()]); }

    plan(S, Q, x, y, it, edge, px) {
      const L = this.L, B = this.B, m = S.plan, A = S.planA; this.lab = null; if (m.entry == null) return; if (!S.roads && !m.tOn) { const yy = y(m.entry); if (yy < B.y0 || yy > B.y1) return; L.hline(S.xf + (S.s + S.A) / 2 + 8, B.x1 - 8, yy, 1.4, m.side === 'long' ? ICE : VIO, .9 * A, 4); this.tag(m.entry, yy, null, 3, 2, A); return; } const live = S.roads, x1 = B.x1 - 8, up = m.side === 'long', cy = (p) => cl(y(p), B.y0, B.y1);
      const x0 = m.tOn ? cl(x(it(m.tOn)), B.x0, B.x1 - 40) : Math.min(edge + 5, x1 - 40), xe = m.tEnd && m.tOn ? cl(x(it(m.tEnd)), x0 + 8, x1) : x1, ye = cy(m.entry), ys = cy(m.stop), dim = m.state === 'waiting' ? .75 : 1, done = m.state === 'won' || m.state === 'lost';
      if (m.target != null) { const yt = cy(m.target); L.field(x0, yt, xe, ye, ICE, .62 * A * dim * (m.state === 'lost' ? .4 : 1), 0, up ? -1 : 1); L.hline(x0, xe, yt, 1.6, ICE, .95 * A); this.tag(m.target, y(m.target), null, 1, 2, A); }
      L.field(x0, ye, xe, ys, VIO, .85 * A * dim * (m.state === 'won' ? .4 : 1), 1, up ? 1 : -1); L.hline(x0, xe, ys, 1.6, VIO, 1 * A); L.hline(x0, xe, ye, 1.4, WHITE, .85 * A, m.about ? 4 : 0); this.tag(m.stop, y(m.stop), null, 2, 2, A); this.tag(m.entry, y(m.entry), null, 3, 2, A);
      if (done && m.x != null) { const yy = cy(m.x); L.glow(xe, yy, 26, 26, WHITE, .5 * A, 2); L.box(xe - 4, yy - 4, xe + 4, yy + 4, WHITE, A, 4); }
      if (!live || !m.odds || m.target == null) return;                                      // both roads, or none
      const O = m.odds, xs = Math.min(edge, x1 - 60), w = x1 - xs, on = m.state === 'on', E = [on ? xs : xs + w * .40, on ? y(px) : ye], n = 30, share = O.ok ? O.won / O.n : .5;
      const road = (p, q, c, k, n, bend) => { for (let i = 0; i < n; i++) { const t = (i + .5) / n, e = t * t * (3 - 2 * t), xx = mix(p[0], q[0], t), yy = mix(p[1], q[1], bend ? e : t), fl = S.flow == null ? 0 : Math.exp(-Math.pow(((t - S.flow) % 1 + 1) % 1 * 5, 2)); if (yy < B.y0 || yy > B.y1) continue; const r = 1.1 + 1.1 * k; L.box(xx - r, yy - r, xx + r, yy + r, mixc(c, WHITE, .3 + fl * .5), A * (.35 + .65 * k + fl * .3), r); if (k > .5) L.glow(xx, yy, 7, 7, c, .25 * A * k, 2); } };
      if (!on) road([xs, y(px)], E, WHITE, .3, Math.max(4, Math.round(w * .4 / 7)), true);
      if (O.ok) { const beads = yy => cl(Math.round(Math.hypot(x1 - 4 - E[0], yy - E[1]) / 9.5), 12, 60); road(E, [x1 - 4, cy(m.target)], ICE, share, beads(cy(m.target)), true); road(E, [x1 - 4, ys], VIO, 1 - share, beads(ys), true); }
      this.lab = { m, x: x1 - 5, yt: cy(m.target), ys, O, up, ye };
    }
    tag(p, yy, s, kind, pr, o) { if (yy < this.B.y0 - 2 || yy > this.B.y1 + 2) return; this.tags.push({ p, y: yy, s: s || X.fmt(p, 2), kind, pr, o: o == null ? 1 : o }); }
    /** the whole day in one line, with the scanner on it */
    strip(S, D, last) {
      const L = this.L, B = this.B, R = D.b5, w = (B.sx1 - B.sx0) / 276, m = (B.sy0 + B.sy1) / 2; if (!D.rng) { D.rng = [Math.max(...R.map(b => b.h)), Math.min(...R.map(b => b.l)), Math.max(...R.map(b => b.cv))]; } const [h, l, v] = D.rng, Y = p => B.sy1 - 5 - (p - l) / (h - l) * (B.sy1 - B.sy0 - 10);
      R.forEach(b => { const xx = B.sx0 + (b.k + .5) * w, on = b.t + 300 <= S.T, k = .42 + .58 * Math.sqrt(b.cv / v); if (!on) { L.box(xx - .5, m - .5, xx + .5, m + .5, STEEL, .4, .5); return; } L.box(xx - w * .4, Y(b.h) - .3, xx + w * .4, Y(b.l) + 1, on ? (b.cells ? mixc(b.d >= 0 ? ICE : VIO, WHITE, .1) : b.c >= b.o ? [.42, .6, .8] : [.48, .42, .74]) : STEEL, on ? k : .24, .4); });
      const fb = D.bars(S.tf)[cl(Math.round(S.f), 0, D.bars(S.tf).length - 1)], sx = B.sx0 + ((fb.t + fb.len / 2 - D.t0) / 300) * w; L.vline(sx, B.sy0 - 3, B.sy1 + 3, 1.6, WHITE, 1); L.glow(sx, m, 16, 26, ICE, .55, 1.8); if (S.T < R[R.length - 1].t + 300) { const tx = B.sx0 + (S.T - D.t0) / 300 * w; L.vline(tx, B.sy0, B.sy1, 1, ICE, .5); }
      for (const s of X.SESS) L.hline(B.sx0 + (s[1] - 1080) / 5 * w + 1, B.sx0 + (s[2] - 1080) / 5 * w - 1, B.sy1 + 2, 1, s[0] === 'New York' ? WHITE : s[0] === 'London' ? ICE : VIO, .32);
    }
    cross(S) { const L = this.L, B = this.B, r = S.read; L.vline(r.x, B.y0, B.v1, 1, WHITE, .7, 2); L.hline(B.x0, B.x1, r.y, 1, WHITE, .7, 2); L.glow(r.x, r.y, 30, 30, ICE, .5, 2); this.tag(r.p, r.y, X.fmt(r.p, 2), 4, 0); }

    words(S, Q, o) {
      const B = this.B, g = this.g, D = S.D, used = [];
      // numbers inside the opened candles
      const nm = v => (v >= 10000 ? (v / 1000).toFixed(1) + 'k' : String(v)); this.nums = o.nums;
      for (const [cx, half, yy, b, s, f, mo, al] of o.nums) { this.text(nm(b), cx + half - 5, yy, { a: 'right', o: al, w: mo ? 750 : b >= s ? 600 : 500, c: mo ? '#fff' : b >= s ? '#c6e7ff' : '#a9bfd6', halo: .5 }); this.text(nm(s), cx - half + 5, yy, { o: al, w: mo ? 750 : s > b ? 600 : 500, c: mo ? '#fff' : s > b ? '#ddcfff' : '#bdb0dc', halo: .5 });
        if (0) { const xx = cx + f * (half + 5); g.globalAlpha = al; g.fillStyle = f > 0 ? T_.ice : T_.vio; g.beginPath(); g.moveTo(xx + f * 5, yy); g.lineTo(xx - f * 1.5, yy - 4.5); g.lineTo(xx - f * 1.5, yy + 4.5); g.fill(); g.globalAlpha = 1; } }
      for (const [xx, yy, f, al] of this.flags) { g.globalAlpha = al; g.fillStyle = f > 0 ? T_.ice : T_.vio; g.beginPath(); g.moveTo(xx + f * 5.5, yy); g.lineTo(xx - f * 1, yy - 4.5); g.lineTo(xx - f * 1, yy + 4.5); g.fill(); g.globalAlpha = 1; }
      if (o.fb && o.fb.cells && o.hw > 44) { const q = sm(44, 56, o.hw); this.text('sold', S.xf - 8, B.y0 - 9, { a: 'right', c: T_.vio, o: q }); this.text('bought', S.xf + 8, B.y0 - 9, { c: T_.ice, o: q }); }
      // the plan's two ends
      if (this.lab && S.plan && S.planA > .3) { const q = this.lab, m = q.m, put = (yy, s, w, c, dn) => { const z = 14; yy = cl(yy + (dn ? 13 : -13), B.y0 + 8, B.y1 - 8); this.text(s, q.x, yy, { a: 'right', z, w: 650, c, o: S.planA, halo: .8 }); used.push([q.x - 90, yy - 10, q.x, yy + 10]); if (w) { const y2 = yy + (dn ? 16 : -16); this.text(w, q.x, y2, { a: 'right', c, o: .95 * S.planA, halo: .8 }); used.push([q.x - 90, y2 - 9, q.x, y2 + 9]); } }; const O = q.O; put(q.yt, '+$' + X.int(m.win), O.ok ? `won ${O.won}` : null, T_.ice, !q.up); put(q.ys, '\u2212$' + X.int(m.risk), O.ok ? `lost ${O.n - O.won}` : null, T_.vio, q.up); }
      // the scale: the last price first, then the plan, then round prices
      const done = [], free = (yy, d) => done.every(v => Math.abs(v - yy) >= d), tags = this.tags.slice().sort((a, b) => a.y - b.y || b.p - a.p), lo = B.y0 + 9, hi = B.y1 - 9; tags.forEach(t => { t.z = cl(t.y, lo, hi); });
      for (let n = 0; n < 24; n++) for (let i = 1; i < tags.length; i++) { const p = tags[i - 1], q = tags[i], d = 22 - (q.z - p.z); if (d > .05) { const a = p.pr < q.pr ? 0 : p.pr > q.pr ? 1 : .5; p.z -= d * a; q.z += d * (1 - a); } }   // tags never cover each other and keep their order; the last price does not move
      for (const t of tags) { const yy = t.z, w = 66, hot = t.kind === 0 || t.kind === 4; done.push(yy); g.globalAlpha = t.o; g.beginPath(); g.roundRect(B.ax - 5, yy - 10.5, w + 3, 21, 5); g.fillStyle = hot ? (t.kind ? '#a9dcff' : '#eef6ff') : t.kind === 1 ? 'rgba(30,84,130,.85)' : t.kind === 2 ? 'rgba(74,42,146,.9)' : 'rgba(62,72,94,.9)'; g.fill(); g.globalAlpha = 1; this.text(hot ? t.s : t.s.replace(/\.00$/, ''), B.ax + w / 2 - 3.5, yy + .5, { a: 'center', z: 13, w: hot ? 700 : 600, c: hot ? '#04101c' : '#f0f6ff', o: t.o }); }
      for (const [p, yy] of o.grid) if (free(yy, 19) && yy > B.y0 + 4 && yy < B.y1 - 2) this.text(X.fmt(p), B.ax + 2, yy, { c: T_.dim });
      // names of the levels, only where no candle is
      const W = o.edge < B.x1 - 90 && !this.lab ? B.x1 - 12 : B.x1 - 12, cand = this.lv.map(q => ({ q, y: o.y(q.px), d: Math.abs(q.px - o.px) })).filter(q => q.y > B.y0 + 6 && q.y < B.y1 - 6).sort((p, q) => (p.q.side ? 0 : 1) - (q.q.side ? 0 : 1) || p.d - q.d);
      if (this.F && this.F.most) { const yy = o.y(this.F.most); if (yy > B.y0 + 8 && yy < B.y1 - 8) cand.splice(3, 0, { q: { id: 'most', name: 'Most traded', px: this.F.most }, y: yy }); }
      const vb = D.vwap(S.T); if (vb) { const yy = o.y(vb); if (yy > B.y0 + 8 && yy < B.y1 - 8) cand.splice(4, 0, { q: { id: 'vwap', name: 'Fair price', px: vb }, y: yy, fair: 1 }); }
      const hit = (r, L) => L.some(b => b[0] < r[2] && b[2] > r[0] && b[1] < r[3] && b[3] > r[1]), max = this.wide ? 12 : 7; let k = 0;
      const pl = S.xf - o.hw - 7, pr = S.xf + o.hw + 7, plate = o.open > .3;
      for (const c of cand) { if (k >= max) break; const q = c.q; let best = null, say = '';
        for (const s of q.when ? [q.name + ', taken ' + D.clock(q.when), q.name] : [q.name]) { const w = this.measure(s, 13) + 4;
          for (const dy of [-10, 11]) { const try_ = xx => { let yy = c.y + dy; if (c.fair) { const t = D.t0 + (this.at(S, xx + w / 2) + .5) * S.tf * 60, v = D.vwap(Math.min(S.T, t)); if (!v || t > S.T) return null; yy = o.y(v) + dy * 1.25; } const r = [xx, yy - 8, xx + w, yy + 8]; return xx >= B.x0 + 8 && xx + w <= W && yy > B.y0 + 8 && !hit(r, this.busy) && !hit(r, used) && !(plate && ((xx < pl + 6 && xx + w > pl - 3) || (xx < pr + 3 && xx + w > pr - 3))) ? r : null; };
            const old = this.keep[q.id]; if (old && old.dy === dy && old.s === s) best = try_(old.x); for (let xx = B.x0 + 10; !best && xx + w <= W; xx += 8) best = try_(xx); if (!best && plate) best = try_(pl + 8); if (best) { this.keep[q.id] = { x: best[0], dy, s }; break; } }
          if (best) { say = s; break; } }
        if (!best) continue; used.push([best[0] - 4, best[1], best[2] + 4, best[3]]); k++; this.text(say, best[0], (best[1] + best[3]) / 2, { c: q.when ? T_.dim : q.side > 0 ? '#bfe2ff' : q.side < 0 ? '#d3c4ff' : T_.soft, halo: .7 }); }
      // news names
      for (const n of D.news) { const nx = o.x(o.it(n.t)); if (n.t > S.T + 3600 || nx < 8 || nx > B.x1 - 8) continue; const s = `${D.clock(n.t)} ${n.name.replace(/ \(.*/, '')}`, w = this.measure(s), xx = cl(nx + 8, 8, B.x1 - w - 8), r = [xx, B.y0 + 2, xx + w, B.y0 + 18]; if (!hit(r, this.busy) && !hit(r, used)) { used.push(r); this.text(s, xx, B.y0 + 10, { c: T_.white, halo: .7 }); } }
      // hours
      const every = [5, 15, 30, 60, 120, 180, 240, 360].find(v => v / S.tf * S.s >= 74) || 360; const row = []; const fb = o.fb; if (fb) { const s = D.clock(fb.t); const w = this.measure(s, 14, 700); this.text(s, cl(S.xf, w / 2 + 6, B.x1 - w / 2), B.row, { a: 'center', z: 14, w: 700, c: T_.white }); row.push([cl(S.xf, w / 2 + 6, B.x1) - w / 2 - 8, cl(S.xf, w / 2 + 6, B.x1) + w / 2 + 8]); }
      for (let t = D.t0; t <= D.t0 + 82800; t += every * 60) { const xx = o.x((t - D.t0) / (S.tf * 60)); if (xx < 24 || xx > B.x1 - 14) continue; const s = D.clock(t, 1), w = this.measure(s, 13) / 2 + 5; if (row.some(r => xx - w < r[1] && xx + w > r[0])) continue; row.push([xx - w, xx + w]); this.text(s, xx, B.row, { a: 'center', c: T_.dim }); }
      // the contracts' words
      const vm = (B.v0 + B.v1) / 2; if (fb && !fb.cells) this.text('volume', B.ax + 2, vm, { c: T_.soft }); else { this.text('bought', B.ax + 2, vm - 13, { c: T_.ice }); this.text('sold', B.ax + 2, vm + 13, { c: T_.vio }); }
      const fx = o.x(o.foc), fo = sm(.5, .12, Math.abs(S.f - o.foc)); if (fb && fb.cells && o.hw > 26) { this.text(X.int(fb.bought), fx, vm - 12, { o: fo, a: 'center', w: 700, c: '#fff', halo: .75 }); this.text(X.int(fb.sold), fx, vm + 13, { o: fo, a: 'center', w: 700, c: '#fff', halo: .75 }); } else if (fb && !fb.cells && o.hw > 26) this.text(X.int(fb.v), fx, vm + .5, { o: fo, a: 'center', w: 700, c: '#fff', halo: .75 });
    }
  };
  function mixc(a, b, t) { return [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]; }
})(window);
