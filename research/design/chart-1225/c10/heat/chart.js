/* The heat wall, part 3: everything exact on top of the wall: candles, levels, fair price, the plan, axes, numbers. Canvas 2D, no state of its own. */
(function (G) {
  'use strict';
  const { fmt, clock, cash, pts, cap, STEP, ROW } = G, ICE = '#a9e2ff', ICE2 = '#e4f6ff', VIO = '#bfa4ff', INK = '#eef4ff', DIM = '#a3b1cc', FONT = '-apple-system,"SF Pro Text",Inter,system-ui,sans-serif';
  const RR = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, Math.min(r, w / 2, h / 2)); };
  const smooth = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  class Chart {
    constructor(cv) { this.cv = cv; this.c = cv.getContext('2d'); }
    /* which bars suit this zoom */
    static tf(bw) { return bw >= 4 ? 5 : bw * 3 >= 2.3 ? 15 : 60; }
    draw(q) {
      const c = this.c, { D, T, S, cam, L, dpr } = q, bw = cam.bw, R = L.x + L.w, B = L.y + L.h, X = t => L.x + ((t - D.t0) / STEP - cam.x0) * bw, Y = p => B - (p - cam.p0) * cam.pp, P = y => cam.p0 + (B - y) / cam.pp;
      Object.assign(this, { X, Y, P, L, R, B, q }); this.drawn = []; this.shown = []; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, L.W, L.H); c.textBaseline = 'middle'; this.boxes = []; const now = X(Math.min(T, D.end)), close = smooth(52, 92, bw); this.now = now; this.close = close;
      const tf = Chart.tf(bw), bars = D.group(T, tf), n5 = tf / 5; this.tf = tf;
      c.save(); c.beginPath(); c.rect(L.x, L.y, L.w, L.h); c.clip();
      this.sessions(); const seen = [];
      for (const b of bars) { const x = X(b.t), w = bw * n5; if (x + w < L.x || x > R) continue; seen.push({ b, x, w }); this.boxes.push([x - 1, Y(b.h) - 3, x + w + 1, Y(b.l) + 3]); }
      this.levels(); this.fair(); this.doneTrades(); this.candles(seen); if (close > .5) this.numbers(seen);
      const F = q.focus; if (F && !(F.state === 'won' || F.state === 'lost')) this.plan(F); this.lastLine();
      this.labels(); c.restore();
      this.axis(); this.time(); this.flow(seen); if (q.hold) this.cross(q.hold);
    }
    font(s, w) { this.c.font = `${w || 500} ${s}px ${FONT}`; }
    text(s, x, y, col, al) { const c = this.c; c.textAlign = al || 'left'; c.fillStyle = col; c.fillText(s, x, y); }
    line(x0, y0, x1, y1, col, w, dash) { const c = this.c; c.strokeStyle = col; c.lineWidth = w || 1; c.setLineDash(dash || []); c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke(); c.setLineDash([]); }
    free(b) { return b[0] >= this.L.x + 4 && b[2] <= this.R - 2 && b[1] >= this.L.y - 4 && b[3] <= this.B - 2 && !this.boxes.some(o => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]); }
    /* a word gets a place only where no candle and no other word is; otherwise it waits */
    put(s, y, o) {
      o = o || {}; const c = this.c; this.font(13, o.w || 500); const w = c.measureText(s).width + 14, h = 20, spots = []; const xs = o.xs || [this.R - w - 6, Math.max(this.now + 12, this.L.x + 6), this.L.x + 8, this.L.x + this.L.w * .3, this.L.x + this.L.w * .5];
      for (const dy of o.dy || [-12, 12]) for (const x of xs) spots.push([x, y + dy - h / 2, x + w, y + dy + h / 2]); const b = spots.find(k => this.free(k)); if (!b) return null; this.boxes.push([b[0] - 2, b[1] - 1, b[2] + 2, b[3] + 1]);
      c.fillStyle = o.bg || 'rgba(3,5,14,.74)'; RR(c, b[0], b[1], w, h, 6); c.fill(); this.text(s, b[0] + 7, (b[1] + b[3]) / 2 + .5, o.col || INK); return b;
    }
    sessions() {
      const { D, T } = this.q, L = this.L; for (const [name, a, b] of D.sessions) { if (a > T) continue; const x = Math.round(this.X(a)) + .5; if (x > L.x + 1 && x < this.R) { const g = this.c.createLinearGradient(0, L.y, 0, this.B); g.addColorStop(0, 'rgba(200,220,255,.30)'); g.addColorStop(.5, 'rgba(200,220,255,.07)'); g.addColorStop(1, 'rgba(200,220,255,.22)'); this.line(x, L.y, x, this.B, g, 1); } }
      for (const [tm, name] of D.news) { const [h, m] = tm.split(':').map(Number), t = D.midnight + h * 3600 + m * 60, x = this.X(t); if (t > T || x < L.x || x > this.R) continue; this.line(x, L.y, x, this.B, 'rgba(238,244,255,.4)', 1, [1, 5]); this.newsAt = [x, clock(t, false) + '  ' + name.replace('Non-Farm Payrolls', 'Jobs report')]; const c = this.c; c.fillStyle = INK; c.save(); c.translate(x, this.B - 7); c.rotate(Math.PI / 4); c.fillRect(-3.5, -3.5, 7, 7); c.restore(); }
    }
    levels() {
      const { D, T, focus: F } = this.q, c = this.c; this.want = [];
      for (const l of D.known(T)) {
        const y = this.Y(l.px); if (y < this.L.y + 4 || y > this.B - 4) continue; const x0 = Math.max(this.L.x, this.X(l.k)), xt = l.taken ? this.X(l.taken) : this.R, on = F && F.px === l.px, yy = Math.round(y) + .5, fl = this.q.flash[l.id] || 0;
        if (xt > x0) this.line(x0, yy, Math.min(xt, this.R), yy, on ? 'rgba(238,246,255,.95)' : 'rgba(205,222,250,.50)', on ? 1.5 : 1); if (l.taken) this.line(Math.max(xt, this.L.x), yy, this.R, yy, 'rgba(205,222,250,.26)', 1, [2, 5]);
        if (l.taken && xt > this.L.x && xt < this.R) { c.strokeStyle = 'rgba(238,246,255,.9)'; c.lineWidth = 1.25; c.fillStyle = '#05070f'; c.beginPath(); c.arc(xt, yy, 3.2, 0, 7); c.fill(); c.stroke(); }
        if (fl > 0) { const g = c.createLinearGradient(xt - 130, 0, xt + 130, 0); g.addColorStop(0, 'rgba(230,245,255,0)'); g.addColorStop(.5, `rgba(240,248,255,${.9 * fl})`); g.addColorStop(1, 'rgba(230,245,255,0)'); c.fillStyle = g; c.fillRect(xt - 130, yy - 1.25, 260, 2.5); c.strokeStyle = `rgba(230,245,255,${.7 * fl})`; c.beginPath(); c.arc(xt, yy, 4 + 22 * (1 - fl), 0, 7); c.stroke(); }
        const d = Math.abs(l.px - this.q.S.price); this.want.push({ y, s: l.name + ' ' + fmt(l.px) + (l.taken && (d < 60 || this.L.wide) ? ', taken ' + clock(l.taken, false) : ''), k: (l.taken ? 40 : 0) + d * .3 + (on ? -200 : 0), col: l.taken ? DIM : INK });
      }
    }
    fair() {
      const { D, T } = this.q, c = this.c, i1 = D.idx(T), st = Math.max(1, Math.round(2 / (this.q.cam.bw / 5))); c.beginPath(); let on = false; for (let i = 0; i <= i1; i += st) { const x = this.X(D.min[i].t + 60); if (x < this.L.x - 20 || x > this.R + 20) continue; const y = this.Y(D.vw[i]); on ? c.lineTo(x, y) : c.moveTo(x, y); on = true; }
      const v = D.vwap(T), y = this.Y(v); if (on) c.lineTo(this.now, y); c.lineJoin = 'round'; c.strokeStyle = 'rgba(2,4,12,.7)'; c.lineWidth = 3.5; c.stroke(); c.strokeStyle = 'rgba(255,255,255,.86)'; c.lineWidth = 1.4; c.setLineDash([5, 3]); c.stroke(); c.setLineDash([]); if (y > this.L.y && y < this.B) this.want.push({ y, s: 'Fair price ' + fmt(v, 0), k: 4, col: '#fff' });
      const V = this.q.val, yt = this.Y(V.px + 1); if (yt > this.L.y && yt < this.B) this.want.push({ y: yt, s: 'Most traded price ' + fmt(V.px, 0), k: 2, col: ICE });
      for (const [p, s] of [[V.hi, 'Value area top '], [V.lo, 'Value area bottom ']]) { const yy = this.Y(p); if (yy > this.L.y + 8 && yy < this.B - 8) this.want.push({ y: yy, s: s + fmt(p, 0), k: 46, col: DIM, sz: 1 }); }
      const a = Math.max(this.L.y + 4, this.Y(V.hi)), b = Math.min(this.B - 2, this.Y(V.lo)); if (b > a) { const x = this.R - 2.5; this.line(x, a, x, b, 'rgba(169,226,255,.55)', 1.5); for (const p of [V.hi, V.lo]) { const yy = this.Y(p); if (yy > this.L.y && yy < this.B) this.line(x - 6, yy, x, yy, 'rgba(169,226,255,.55)', 1.5); } }
      for (const s of D.shelves(T)) { const yy = this.Y(s.px + 1); if (Math.abs(s.px - V.px) < 14 || yy < this.L.y + 8 || yy > this.B - 8) continue; this.want.push({ y: yy, s: `Shelf ${fmt(s.px, 0)}: turned ${s.turned}, through ${s.through}`, k: 10 + Math.abs(s.px - this.q.S.price) * .1, col: ICE }); }
    }
    candles(seen) {
      const c = this.c, q = this.q, k = this.close, Y = this.Y;
      for (const pass of [0, 1]) for (const { b, x, w } of seen) {
        const up = b.c >= b.o, cw = Math.max(1, k > .5 ? 7 : Math.min(15, w * .62)), cx = k > .5 ? x + 6.5 : x + w / 2, yo = Y(b.o), yc = Y(b.c), yh = Y(b.h), yl = Y(b.l), t = Math.min(yo, yc), h = Math.max(1.2, Math.abs(yo - yc)), thin = cw < 3.4;
        if (!pass) { c.fillStyle = 'rgba(1,3,10,.62)'; c.fillRect(cx - 1.7, yh - 1, 3.4, yl - yh + 2); c.fillRect(cx - cw / 2 - 1.3, t - 1.3, cw + 2.6, h + 2.6); continue; }
        this.drawn.push({ t: b.t, x: cx, yo, yh, yl, yc, live: !!b.live }); const col = up ? ICE2 : VIO; c.fillStyle = col; const ww = Math.max(1, Math.min(1.4, w * .3)); c.globalAlpha = .92; c.fillRect(cx - ww / 2, yh, ww, t - yh); c.fillRect(cx - ww / 2, t + h, ww, yl - t - h); c.globalAlpha = 1;
        if (up || thin) c.fillRect(cx - cw / 2, t, cw, h); else { c.fillStyle = '#150b30'; c.fillRect(cx - cw / 2, t, cw, h); c.strokeStyle = col; c.lineWidth = 1.2; c.strokeRect(cx - cw / 2 + .6, t + .6, cw - 1.2, Math.max(.4, h - 1.2)); }
      }
    }
    numbers(seen) {
      const c = this.c, q = this.q, D = q.D, rh = ROW * q.cam.pp; if (rh < 12.5) return; const bw = q.cam.bw, a = smooth(.5, 1, this.close); c.globalAlpha = a;
      for (const { b, x, w } of seen) {
        const mid = x + (bw + 15) / 2; let top = 0; if (b.cells) for (const z of b.cells) top = Math.max(top, z[1] + z[2]);
        const put = (p, bo, so, n) => { const y = this.Y(p + 1); if (y < this.L.y || y > this.B) return; if (n != null) { this.font(13, 500); this.text(Math.round(n), mid, y + .5, '#c6d3ea', 'center'); return; } const hot = bo + so === top; this.font(13, so >= 3 * bo && so > 20 ? 700 : 500); this.text(so, mid - 6, y + .5, so >= 3 * bo && so > 20 ? '#fff' : '#e6dcff', 'right'); this.font(13, bo >= 3 * so && bo > 20 ? 700 : 500); this.text(bo, mid + 6, y + .5, bo >= 3 * so && bo > 20 ? '#fff' : '#dcf3ff'); if (hot) { c.strokeStyle = '#fff'; c.lineWidth = 1.2; RR(c, x + 15.5, y - rh / 2 + 1, bw - 19, rh - 2, 3); c.stroke(); } };
        if (b.cells) for (const z of b.cells) { put(z[0], z[1], z[2]); this.shown.push([b.t, z[0], z[1], z[2]]); } else { const N = D.rows; for (let r = Math.max(0, D.row(b.l)); r <= D.row(b.h) && r < N; r++) { const v = b.live ? D._form[r] : D.cT[b.i * N + r]; if (v >= .5) put(D.p0 + r * ROW, 0, 0, v); } }
      }
      c.globalAlpha = 1;
    }
    box(x, y0, y1, kind, a, x1) {
      const c = this.c, w = x1 - x, t = Math.min(y0, y1), h = Math.abs(y1 - y0), up = kind === 'goal', g = c.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, up ? `rgba(90,190,255,${.05 * a})` : `rgba(150,96,255,${.16 * a})`); g.addColorStop(1, up ? `rgba(120,210,255,${.24 * a})` : `rgba(160,110,255,${.36 * a})`); c.fillStyle = g; c.fillRect(x, t, w, h);
      if (!up) { c.save(); c.beginPath(); c.rect(x, t, w, h); c.clip(); c.strokeStyle = `rgba(191,164,255,${.26 * a})`; c.lineWidth = 1; c.beginPath(); for (let k = -h; k < w; k += 8) { c.moveTo(x + k, t + h); c.lineTo(x + k + h, t); } c.stroke(); c.restore(); }
      this.line(x, Math.round(y1) + .5, x1, Math.round(y1) + .5, up ? `rgba(169,226,255,${a})` : `rgba(191,164,255,${a})`, 1.75);
    }
    /* the plan in front of the wall: goal above, risk below, and both roads as wide as they really were */
    plan(F) {
      const c = this.c, q = this.q, a = q.planA, x1 = this.R - 8, live = F.state === 'on', x0 = live ? Math.max(this.L.x, this.X(F.wOn)) : Math.min(this.now + 10, x1 - 60); if (F.entry == null || a <= 0) return; const ye = this.Y(F.entry), yt = F.target != null ? this.Y(F.target) : null, ys = F.stop != null ? this.Y(F.stop) : null, full = F.roads || live;
      if (!full || yt == null || ys == null) return; const op = (F.state === 'waiting' ? .72 : 1) * a, grow = a * a * (3 - 2 * a), ygt = ye + (yt - ye) * grow, yst = ye + (ys - ye) * grow;
      this.box(x0, ye, ygt, 'goal', op, x1); this.box(x0, ye, yst, 'risk', op, x1); this.line(x0, Math.round(ye) + .5, x1, Math.round(ye) + .5, `rgba(255,255,255,${op})`, 2);
      const dr = F.side === 'long' ? 1 : -1, xs = this.now, w = x1 - xs, py = this.Y(q.S.price), xe = xs + w * .42, e = [xe, ye];
      if (F.odds && F.odds.ok && w > 70 && a > .5) {
        const gx = x1 - 12, p = F.odds.won / F.odds.n, al = (a - .5) * 2, road = (pp, col, share, ey, up) => { /* a ribbon: as wide as its share of the past trades, with a bright thread in the middle */
          const g = c.createLinearGradient(sx, 0, gx, 0); g.addColorStop(0, `rgba(${col},.10)`); g.addColorStop(1, `rgba(${col},.62)`); c.strokeStyle = g; c.lineWidth = 26 * share; c.beginPath(); pp(); c.stroke(); c.strokeStyle = `rgba(${col},1)`; c.lineWidth = 1.5; c.setLineDash([6, 4]); c.beginPath(); pp(); c.stroke(); c.setLineDash([]); const s = 13 * share; c.fillStyle = `rgba(${col},1)`; c.beginPath(); c.moveTo(gx - 1, ey - s - 3); c.lineTo(gx + 7, ey); c.lineTo(gx - 1, ey + s + 3); c.fill(); };
        c.globalAlpha = al * op; const yd = live ? null : this.Y(F.entry - dr * Math.abs(F.entry - F.stop) * .55), sx = live ? xs : e[0], sy = live ? py : e[1];
        if (!live) { c.strokeStyle = 'rgba(238,246,255,.85)'; c.lineWidth = 1.5; c.setLineDash([2, 5]); c.beginPath(); c.moveTo(xs, py); c.bezierCurveTo(xs + w * .14, py, xs + w * .16, yd, xs + w * .27, yd); c.quadraticCurveTo(xs + w * .36, yd, e[0], e[1]); c.stroke(); c.setLineDash([]); }
        const mg = ygt + (ye - ygt) * .12, mr = yst + (ye - yst) * .16; road(() => { c.moveTo(sx, sy); c.bezierCurveTo(sx + (gx - sx) * .45, sy, sx + (gx - sx) * .5, mg, gx, mg); }, '150,220,255', p, mg); road(() => { c.moveTo(sx, sy); c.bezierCurveTo(sx + (gx - sx) * .4, sy, sx + (gx - sx) * .45, mr, gx, mr); }, '184,154,255', 1 - p, mr);
        c.fillStyle = '#fff'; c.beginPath(); c.arc(sx, sy, 4, 0, 7); c.fill(); c.globalAlpha = 1;
      }
      if (a > .7) { const up = yt < ye, R = this.R - 8, xs = s => { this.font(13, 600); const k = this.c.measureText(s).width + 14; return [R - k - 2, this.now + 14, x0 + 6]; }, g = `Goal +${cash(F.win)}, ${pts(F.target - F.entry)}`, r = `Risk ${cash(F.risk)}, ${pts(F.entry - F.stop)}`, en = `${F.side === 'long' ? 'Buy' : 'Sell'} ${F.about ? 'near ' : ''}${fmt(F.entry)}`;
        const gd = { col: ICE, w: 600, dy: up ? [-13, 13, -34] : [13, -13, 34] }, gs = `Goal +${cash(F.win)}`; this.put(g, yt, { ...gd, xs: xs(g) }) || this.put(gs, yt, { ...gd, xs: xs(gs) }); this.put(r, ys, { col: '#d2bfff', w: 600, xs: xs(r), dy: up ? [13, -13, 34] : [-13, 13, -34] }); this.put(en, ye, { col: '#fff', w: 600, xs: xs(en), dy: up ? [13, -13] : [-13, 13] }); }
    }
    doneTrades() {
      const { D, T } = this.q, c = this.c; for (const m of D.done(T)) { const x = this.X(m.wOn), x1 = Math.max(x + 6, this.X(m.wEnd)); if (x1 < this.L.x || x > this.R || m.target == null) continue; const ye = this.Y(m.entry), yx = this.Y(m.x), won = m.state === 'won', col = won ? ICE : VIO; const fresh = T - m.wEnd < 1500 ? 1 : .6;
        c.globalAlpha = fresh; this.box(x, ye, this.Y(m.target), 'goal', .55, x1); this.box(x, ye, this.Y(m.stop0 || m.stop), 'risk', .5, x1); this.line(x, ye, x1, ye, '#fff', 1.5); c.fillStyle = col; c.strokeStyle = '#05070f'; c.lineWidth = 1.5; c.beginPath(); won ? c.arc(x1, yx, 5, 0, 7) : c.rect(x1 - 4.5, yx - 4.5, 9, 9); c.fill(); c.stroke(); c.globalAlpha = 1;
        (this.tags = this.tags || []).push([`${won ? 'Won' : 'Lost'} ${m.usd > 0 ? '+' : ''}${cash(m.usd)}`, x1, yx, col]); }
    }
    lastLine() { const { S } = this.q, y = this.Y(S.price), c = this.c; if (y < this.L.y || y > this.B) return; if (this.now > this.L.x) this.line(Math.round(this.now) + .5, this.L.y, Math.round(this.now) + .5, this.B, 'rgba(255,255,255,.22)', 1); this.line(Math.max(this.now, this.L.x), Math.round(y) + .5, this.R, Math.round(y) + .5, 'rgba(255,255,255,.75)', 1, [1, 4]); c.fillStyle = '#fff'; c.beginPath(); c.arc(this.now, y, 3.4, 0, 7); c.fill(); }
    labels() {
      for (const [s, x, y, col] of this.tags || []) this.put(s, y, { col, w: 600, xs: [x + 10, x - 100, x + 40], dy: [0, -16, 16, -36, 36, 60, -60] }); this.tags = null; if (this.newsAt) { this.put(this.newsAt[1], this.L.y + 14, { xs: [this.newsAt[0] + 6, this.newsAt[0] - 160], dy: [0, 24] }); this.newsAt = null; }
      const busy = this.q.focus && this.q.focus.roads, max = this.close > .5 ? 3 : this.L.wide ? 11 : busy ? 4 : 6; let n = 0; for (const w of this.want.sort((a, b) => a.k - b.k)) { if (n >= max) break; if (this.put(w.s, w.y, { col: w.col })) n++; }
      { for (const [name, a, b] of this.q.D.sessions) { if (a > this.q.T) continue; const x0 = Math.max(this.L.x + 4, this.X(a) + 4), x1 = name === 'New York' ? this.R : this.X(name === 'London' ? b + 5400 : b); this.font(13, 500); if (x1 - x0 > this.c.measureText(name).width + 12) { const b4 = [x0, this.L.y, x0 + this.c.measureText(name).width + 8, this.L.y + 18]; if (this.free(b4)) { this.boxes.push(b4); this.text(name, x0 + 2, this.L.y + 9, DIM); } } } }
    }
    axis() {
      const c = this.c, L = this.L, q = this.q, lo = this.P(this.B), hi = this.P(L.y), st = [2, 5, 10, 20, 25, 50, 100, 200, 250, 500].find(s => s * q.cam.pp >= (L.wide ? 54 : 46)) || 500, py = this.Y(q.S.price); this.font(13, 500); const tags = [[py, 14]], F = q.focus;
      for (let p = Math.ceil(lo / st) * st; p <= hi; p += st) { const y = this.Y(p); if (y < L.y + 6 || y > this.B - 6 || tags.some(t => Math.abs(t[0] - y) < t[1] + 9)) continue; this.text(fmt(p, 0), L.W0 - 10, y, DIM, 'right'); this.line(this.R + 1, y, this.R + 5, y, 'rgba(163,177,204,.5)', 1); }
      const y = Math.max(L.y + 8, Math.min(this.B - 10, py)), s = fmt(q.S.price, 2), w = c.measureText(s).width + 12; this.font(13, 700); const ww = c.measureText(s).width + 12; c.fillStyle = '#f2f8ff'; RR(c, L.W0 - ww - 3, y - 11, ww, 22, 6); c.fill(); this.text(s, L.W0 - 9, y + .5, '#05070f', 'right');
    }
    time() {
      const c = this.c, L = this.L, q = this.q, D = q.D, y = this.B + 14, st = [5, 10, 15, 30, 60, 120, 180, 240, 360].find(m => m / 5 * q.cam.bw >= 62) || 360, t0 = this.q.cam.x0 * STEP + D.t0; this.font(13, 500);
      for (let t = Math.ceil((t0 - D.midnight) / (st * 60)) * st * 60 + D.midnight; ; t += st * 60) { const x = this.X(t); if (x > this.R - 6) break; if (x < L.x + 4) continue; const h = new Date(t * 1000), m = h.getUTCMinutes(), s = m ? clock(t, false) : clock(t).replace(':00', ''); const w = c.measureText(s).width / 2; if (x - w < L.x + 4) continue; this.text(s, x, y, t > q.T ? '#7f8ca8' : DIM, 'center'); this.line(x, this.B + 1, x, this.B + 5, 'rgba(163,177,204,.5)', 1); }
    }
    /* bought above the line, sold under it, what is left over is bright */
    flow(seen) {
      const c = this.c, L = this.L, q = this.q, D = q.D, f = L.flow, m = f.y + f.h / 2, k = D.ratio; c.save(); c.beginPath(); c.rect(L.x, f.y - 2, L.w, f.h + 4); c.clip(); let top = 1; for (const { b } of seen) top = Math.max(top, b.rec ? Math.max(b.b, b.s) : b.v * k / 2); q.flowTop = q.flowTop0 ? q.flowTop0 + (top - q.flowTop0) * .2 : top; const u = (f.h / 2 - 1) / top; let any = false, none = false, net = 1; for (const { b } of seen) if (b.rec) net = Math.max(net, Math.abs(b.b - b.s));
      for (const { b, x, w } of seen) { const bw = Math.max(1, Math.min(w - 1, w * .74)), x0 = x + (w - bw) / 2; if (b.rec) { any = true; c.fillStyle = 'rgba(120,205,255,.42)'; c.fillRect(x0, m - b.b * u, bw, b.b * u); c.fillStyle = 'rgba(160,120,255,.46)'; c.fillRect(x0, m, bw, b.s * u); const d = b.b - b.s, h = Math.max(1.5, Math.abs(d) / net * (f.h / 2 - 1)), nw = Math.max(1, bw * .42); c.fillStyle = d >= 0 ? '#f0faff' : '#cdb8ff'; c.fillRect(x + (w - nw) / 2, d >= 0 ? m - h : m, nw, h); if (w >= 46) { this.font(13, 600); const s = (d > 0 ? '+' : d < 0 ? '-' : '') + Math.abs(d).toLocaleString('en-US'); const y = d >= 0 ? f.y + f.h - 9 : f.y + 9; c.fillStyle = 'rgba(3,5,14,.7)'; const tw = c.measureText(s).width; RR(c, x + w / 2 - tw / 2 - 5, y - 9, tw + 10, 18, 5); c.fill(); this.text(s, x + w / 2, y, '#fff', 'center'); } } else { none = true; const h = b.v * k / 2 * u; c.fillStyle = b.live ? 'rgba(210,222,245,.62)' : 'rgba(150,170,210,.42)'; c.fillRect(x0, m - h, bw, h * 2); } }
      c.restore(); this.line(L.x, Math.round(m) + .5, this.R, Math.round(m) + .5, 'rgba(200,220,255,.25)', 1); this.font(13, 500); if (any) { this.text('bought', L.W0 - 10, f.y + 10, ICE, 'right'); this.text('sold', L.W0 - 10, f.y + f.h - 10, VIO, 'right'); this.text('net', L.W0 - 10, m, '#fff', 'right'); } else this.text('volume', L.W0 - 10, m, DIM, 'right');
    }
    cross(h) {
      const c = this.c, L = this.L, y = Math.max(L.y, Math.min(this.B, h.y)), x = h.b ? this.X(h.b.t) + this.q.cam.bw / 2 : h.x; this.line(x, L.y, x, L.flow.y + L.flow.h, 'rgba(255,255,255,.55)', 1); this.line(L.x, y, this.R, y, 'rgba(255,255,255,.55)', 1); this.font(13, 700); const s = fmt(h.p, 2), w = c.measureText(s).width + 12; c.fillStyle = '#0b1a33'; c.strokeStyle = '#a9e2ff'; c.lineWidth = 1; RR(c, L.W0 - w - 3, y - 11, w, 22, 6); c.fill(); c.stroke(); this.text(s, L.W0 - 9, y + .5, '#fff', 'right');
      const t = clock(h.t), tw = c.measureText(t).width + 14, tx = Math.max(L.x + tw / 2 + 2, Math.min(this.R - tw / 2, x)); c.fillStyle = '#0b1a33'; RR(c, tx - tw / 2, this.B + 3, tw, 22, 6); c.fill(); c.stroke(); this.text(t, tx, this.B + 14.5, '#fff', 'center');
    }
  }
  G.Chart = Chart; G.smooth = smooth;
})(window.HEAT = window.HEAT || {});
