/* Ghost days, part 2: the picture. One canvas, no library. Give it a scene, it draws it; it decides nothing about the data. */
(function (G) {
  'use strict';
  const UP = '150,214,255', DN = '164,120,255', INK = '232,240,255', SOFT = '150,166,196', TAU = Math.PI * 2;
  const rgba = (c, a) => `rgba(${c},${a})`, clamp = (v, a, b) => v < a ? a : v > b ? b : v, ease = t => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
  const FONT = '-apple-system,"SF Pro Text",Inter,"Segoe UI",Roboto,sans-serif';
  G.Draw = class {
    constructor(cv) { this.cv = cv; this.c = cv.getContext('2d'); this.hit = {}; }
    size(w, h, d) { this.w = w; this.h = h; this.d = d; this.cv.width = Math.round(w * d); this.cv.height = Math.round(h * d); this.cv.style.width = w + 'px'; this.cv.style.height = h + 'px'; }
    font(s, w = 500) { this.c.font = `${w} ${s}px ${FONT}`; }
    /* time -> x. Left of the seam: the day. Right of it: the other days, on their own narrower clock */
    layout(s) {
      const B = s.box, k = s.k, left = Math.max(0, G.NB - k), ghosts = s.cast && left > 0, lean = clamp((s.sp - 24) / 60, 0, 1), ahead = Math.min(left, Math.round(left + (12 - left) * lean)), pane = ghosts ? Math.min(B.w * (.42 - .13 * lean), ahead * Math.max(s.sp, 2.2)) : B.w * .06, sf = ghosts ? pane / ahead : s.sp;   // leaning in shortens what lies ahead, down to the next hour
      const seam = B.x + B.w - pane + s.pan, X = i => i <= k ? seam - (k - i) * s.sp : seam + (i - k) * sf, inv = x => x <= seam ? k - (seam - x) / s.sp : k + (x - seam) / sf;
      return { ...B, k, ahead, pane, sf, seam, X, inv, ghosts };
    }
    frame(s) {
      const c = this.c, L = this.L = this.layout(s), { x, y, w, h } = L; c.setTransform(this.d, 0, 0, this.d, 0, 0); c.clearRect(0, 0, this.w, this.h);
      const Y = this.Y = p => y + h - (p - s.lo) / (s.hi - s.lo) * h; this.ppt = h / (s.hi - s.lo); this.s = s; this.taken = []; this.boxes = [];
      const i0 = L.inv(x) - 13; this.vis = s.bars.filter(b => b.i >= i0 && L.X(b.i) < x + w); this.mode = s.sp * (s.tf / 5) < 1.7 ? 'far' : s.sp * (s.tf / 5) >= 88 ? 'near' : 'mid';
      c.save(); c.beginPath(); c.rect(x, y - 14, w + 7, h + 28); c.clip();
      this.other(L); this.profile(L); this.grid(L); if (L.ghosts) this.cloud(L); this.lines(L); if (s.plan) this.plan(L); if (this.mode === 'far') this.shape(L); else this.candles(L); this.real(L); this.names(L); c.restore(); this.edge(L);
      this.strip(L); this.axis(L); if (s.cross) this.cross(L);
    }
    /* ghosts that leave the picture fade out at the edge, and are counted there */
    edge(L) {
      const c = this.c, s = this.s; c.globalCompositeOperation = 'destination-out'; for (const [y, d] of [[L.y - 14, 1], [L.y + L.h + 14, -1]]) { const g = c.createLinearGradient(0, y, 0, y + 30 * d); g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(L.x, d > 0 ? y : y - 30, L.w + 2, 30); } c.globalCompositeOperation = 'source-over';
      if (!L.ghosts || !s.tally || s.tab === 'plan' || L.ahead !== G.NB - L.k || L.pane < 90) return; const hi = s.tally.mv.filter(v => s.from + v > s.hi).length, lo = s.tally.mv.filter(v => s.from + v < s.lo).length; this.font(13, 600); c.textAlign = 'right'; c.textBaseline = 'middle';
      if (hi) { c.fillStyle = '#b4e1ff'; c.fillText(`${hi} higher still`, L.x + L.w, L.y - 7); } if (lo) { c.fillStyle = '#c9adff'; c.fillText(`${lo} lower still`, L.x + L.w, L.y + L.h + 7); }
    }
    other(L) {                                                                                 // the seam: this day ends here, the other days begin
      if (!L.ghosts) return; const c = this.c, g = c.createLinearGradient(L.seam, 0, L.x + L.w, 0); g.addColorStop(0, 'rgba(96,120,190,.13)'); g.addColorStop(.35, 'rgba(60,70,130,.05)'); g.addColorStop(1, 'rgba(40,40,90,.02)');
      c.fillStyle = g; c.fillRect(L.seam, L.y - 14, L.x + L.w - L.seam, L.h + 28);
      const v = c.createLinearGradient(0, L.y - 14, 0, L.y + L.h + 14); v.addColorStop(0, rgba(INK, 0)); v.addColorStop(.25, rgba(INK, .34)); v.addColorStop(.75, rgba(INK, .34)); v.addColorStop(1, rgba(INK, 0)); c.fillStyle = v; c.fillRect(L.seam - .5, L.y - 14, 1, L.h + 28);
    }
    ticks() { const r = this.s.hi - this.s.lo, raw = r / Math.max(3, this.L.h / 74); for (const q of [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000]) if (q >= raw) return q; return 1000; }
    grid(L) { const c = this.c, q = this.ticks(); c.fillStyle = 'rgba(140,160,210,.055)'; for (let p = Math.ceil(this.s.lo / q) * q; p < this.s.hi; p += q) c.fillRect(L.x, Math.round(this.Y(p)), L.w, 1); }
    profile(L) {
      const c = this.c, P = this.s.profile; if (!P || !P.sum) return; const max = Math.min(L.w * .2, 170), q = Math.max(1, Math.ceil(2.2 / this.ppt / 2)), rows = new Map(); let top = 0;
      for (const [r, v] of P.rows) { const k = Math.floor(r / q), n = (rows.get(k) || 0) + v; rows.set(k, n); if (n > top) top = n; }
      const hh = Math.max(1, q * 2 * this.ppt - .8); for (const [k, v] of rows) { const p = k * q * 2, yy = this.Y(p + q * 2), inn = p >= P.lo && p < P.hi; c.fillStyle = inn ? 'rgba(98,124,196,.30)' : 'rgba(98,124,196,.14)'; c.fillRect(L.x, yy, Math.max(1, v / top * max), hh); if (P.most >= p && P.most < p + q * 2) { c.fillStyle = 'rgba(226,236,255,.8)'; c.fillRect(L.x, yy, v / top * max, Math.max(1.5, hh)); } }
      c.fillStyle = 'rgba(168,190,250,.75)'; c.fillRect(L.x, this.Y(P.hi), 2, this.Y(P.lo) - this.Y(P.hi));     // the bracket: the value area
    }
    cloud(L) {
      const c = this.c, s = this.s, C = s.cast, T = s.tally, k = C.k, n = G.NB, from = s.from, lib = s.lib, dim = s.plan && s.tab === 'plan' ? .5 : 1, W = L.x + L.w;
      const past = Math.max(0, Math.floor(L.inv(L.x))), step = Math.max(1, Math.round(5.5 / L.sf)), stop = Math.min(n, k + L.ahead), pstep = Math.max(1, Math.round(4 / s.sp));
      c.save(); c.globalCompositeOperation = 'lighter'; c.lineJoin = 'round';
      for (const f of s.fades) {                                                                 // one entry per ghost, old ones leaving, new ones coming in
        const g = f.g, CC = f.cast, a = f.a * dim, foc = s.ghost === g.d, off = s.ghost != null && !foc ? .3 : 1, end = G.at(lib, CC, g, n - 1, 0), col = end > 0 ? UP : DN; if (a <= .01) continue;
        const grow = k + (n - k) * ease(f.grow), last = Math.min(stop - 1, Math.floor(grow) - 1), P = [];
        if (last < k) continue; for (let i = k; i <= last; i += step) P.push(i); if (P[P.length - 1] !== last) P.push(last);
        // breath: everything the day really touched between its high and its low
        c.beginPath(); c.moveTo(L.seam, this.Y(from)); const hi = [], lo = []; let q = k;
        for (const i of P) { let H = -1e9, l = 1e9; for (; q <= i; q++) { H = Math.max(H, G.at(lib, CC, g, q, from, 'H')); l = Math.min(l, G.at(lib, CC, g, q, from, 'L')); } hi.push(H); lo.push(l); }
        P.forEach((i, j) => c.lineTo(L.X(i + 1), this.Y(hi[j]))); for (let j = P.length - 1; j >= 0; j--) c.lineTo(L.X(P[j] + 1), this.Y(lo[j])); c.closePath(); c.fillStyle = rgba(col, .085 * a * off * (foc ? 2 : 1)); c.fill();
        const path = () => { c.beginPath(); c.moveTo(L.seam, this.Y(from)); const pt = P.map(i => [L.X(i + 1), this.Y(G.at(lib, CC, g, i, from))]); for (let j = 0; j < pt.length - 1; j++) { const m = [(pt[j][0] + pt[j + 1][0]) / 2, (pt[j][1] + pt[j + 1][1]) / 2]; c.quadraticCurveTo(pt[j][0], pt[j][1], m[0], m[1]); } if (pt.length) c.lineTo(...pt[pt.length - 1]); };
        path(); if (foc) c.globalAlpha = .5; const gr = c.createLinearGradient(L.seam, 0, W, 0); gr.addColorStop(0, rgba(INK, .34 * a * off)); gr.addColorStop(.22, rgba(col, .27 * a * off)); gr.addColorStop(1, rgba(col, (foc ? 1 : .62) * a * off)); c.strokeStyle = gr; c.lineWidth = foc ? 1.5 : 1; c.stroke(); c.globalAlpha = 1;
        if (foc) {                                                                              // the chosen day as candles, on today's scale
          c.strokeStyle = rgba(col, .14); c.lineWidth = 8; c.stroke(); c.globalCompositeOperation = 'source-over'; const m = [1, 3, 6, 12].find(q => q * L.sf >= 5) || 12, bw = Math.max(2, m * L.sf * .66);
          for (let i = k; i <= last; i += m) { const e = Math.min(i + m - 1, last), o = i === k ? from : G.at(lib, CC, g, i - 1, from), z = G.at(lib, CC, g, e, from); let H = Math.max(o, z), l = Math.min(o, z); for (let j = i; j <= e; j++) { H = Math.max(H, G.at(lib, CC, g, j, from, 'H')); l = Math.min(l, G.at(lib, CC, g, j, from, 'L')); } const X = (L.X(i) + L.X(e + 1)) / 2, a = this.Y(Math.max(o, z)), b = Math.max(1.2, this.Y(Math.min(o, z)) - a); c.fillStyle = z >= o ? '#c5e8ff' : '#b08cff'; c.fillRect(X - .5, this.Y(H), 1, this.Y(l) - this.Y(H)); if (z >= o) c.fillRect(X - bw / 2, a, bw, b); else { c.fillStyle = '#150b2c'; c.fillRect(X - bw / 2, a, bw, b); c.strokeStyle = '#b08cff'; c.lineWidth = 1; c.strokeRect(X - bw / 2 + .5, a + .5, bw - 1, Math.max(.5, b - 1)); } }
          c.globalCompositeOperation = 'lighter';
        }
        if (this.mode !== 'near') { c.beginPath(); for (let i = past - past % pstep; i < k; i += pstep) { const X = L.X(i + 1), y = this.Y(G.at(lib, CC, g, i, from)); i <= past ? c.moveTo(X, y) : c.lineTo(X, y); } c.lineTo(L.seam, this.Y(from)); c.strokeStyle = rgba(foc ? col : SOFT, (foc ? .8 : .17) * a * off); c.lineWidth = foc ? 1.5 : 1; c.stroke(); }
      }
      c.restore();
      const all = s.fades.length && Math.min(...s.fades.filter(f => !f.out).map(f => f.grow));
      if (all > .85 && L.ahead === n - k) {                                                      // where the twenty came to rest
        const a = clamp((all - .85) / .15, 0, 1) * dim; C.list.forEach((g, i) => { const v = T.mv[i], y = this.Y(from + v), X = L.X(n) - 1, u = v > 0, f = s.ghost === g.d; c.beginPath(); const r = f ? 5.5 : 3.6; if (u) { c.moveTo(X, y - r); c.lineTo(X + r, y + r * .8); c.lineTo(X - r, y + r * .8); } else { c.moveTo(X, y + r); c.lineTo(X + r, y - r * .8); c.lineTo(X - r, y - r * .8); } c.closePath(); c.globalAlpha = a * (s.ghost != null && !f ? .35 : 1); if (u) { c.fillStyle = rgba(UP, .95); c.fill(); } else { c.fillStyle = '#05060c'; c.fill(); c.strokeStyle = rgba(DN, 1); c.lineWidth = 1.3; c.stroke(); } c.globalAlpha = 1; });
      }
      if (s.ghost == null && all > .9 && s.tab !== 'plan') {                                         // the middle of the twenty at every bar
        c.beginPath(); c.moveTo(L.seam, this.Y(from)); for (let i = k + step - 1; ; i += step) { const j = Math.min(i, stop - 1); c.lineTo(L.X(j + 1), this.Y(this.mid(j))); if (j < i || j === stop - 1) break; } c.lineJoin = 'round'; c.setLineDash([1.5, 5]); c.lineCap = 'round'; c.strokeStyle = rgba(INK, .95); c.lineWidth = 2; c.stroke(); c.setLineDash([]); c.lineCap = 'butt';
      }
    }
    mid(i) { const s = this.s, key = s.cast.day + s.cast.k; if (this._mk !== key) { this._mk = key; this._m = {}; } return s.from + (this._m[i] ??= G.quant(s.cast.list.map(g => G.at(s.lib, s.cast, g, i, 0)), .5)); }
    lines(L) {
      const c = this.c, s = this.s, W = L.x + L.w;
      if (s.vwap.length > 1 && this.mode !== 'near') { c.beginPath(); let on = false; for (const [i, p] of s.vwap) { const X = L.X(i); if (X < L.x - 20) continue; on ? c.lineTo(X, this.Y(p)) : c.moveTo(X, this.Y(p)); on = true; } c.strokeStyle = 'rgba(214,226,255,.55)'; c.lineWidth = 1.4; c.setLineDash([7, 4]); c.stroke(); c.setLineDash([]); }
      for (const l of s.levels) {
        const y = Math.round(this.Y(l.px)) + .5; if (y < L.y - 8 || y > L.y + L.h + 8) continue; const a = Math.max(L.x, L.X(l.from / 5)), gone = l.taken != null, b = gone ? L.X(l.taken / 5) : W; if (b < L.x) continue;
        c.strokeStyle = rgba(l.near ? INK : SOFT, gone ? .28 : l.near ? .62 : .32); c.lineWidth = 1; if (l.soft) c.setLineDash([2, 4]); c.beginPath(); c.moveTo(a, y); c.lineTo(Math.min(b, W), y); c.stroke(); c.setLineDash([]);
        if (gone && b < W) { c.beginPath(); c.arc(b, y, 3.2, 0, TAU); c.fillStyle = '#05060c'; c.fill(); c.strokeStyle = rgba(INK, .85); c.lineWidth = 1.2; c.stroke(); const t = s.T - l.taken; if (s.playing && t >= 0 && t < 12) { const e = t / 12; c.beginPath(); c.arc(b, y, 4 + 30 * ease(e), 0, TAU); c.strokeStyle = rgba(INK, .6 * (1 - e)); c.lineWidth = 1.5 * (1 - e) + .3; c.stroke(); } }
      }
    }
    candles(L) {
      const c = this.c, s = this.s, m = s.tf / 5, near = this.mode === 'near';
      for (const b of this.vis) {
        if (s.held && b.i >= L.k) continue; const live = b.i >= L.k, pw = s.sp * Math.min(m, b.live || live ? m : m), x0 = live ? L.seam : L.X(b.i), bw = near ? 5 : Math.max(1, Math.min(pw * .72, pw - 1)), x = near ? x0 + 9 : x0 + pw / 2, up = b.c >= b.o, col = up ? UP : DN;
        const yo = this.Y(Math.max(b.o, b.c)), yc = this.Y(Math.min(b.o, b.c)), H = Math.max(1, yc - yo), X = Math.round((x - bw / 2) * this.d) / this.d;
        c.fillStyle = rgba(col, up ? .9 : .95); c.fillRect(Math.round((x - .5) * this.d) / this.d, this.Y(b.h), 1, Math.max(1, this.Y(b.l) - this.Y(b.h)));
        if (up || bw < 3.2) { c.fillStyle = up ? '#a9dcff' : '#8d5cf0'; c.fillRect(X, yo, bw, H); } else { c.fillStyle = '#150b2c'; c.fillRect(X, yo, bw, H); c.strokeStyle = '#a57bff'; c.lineWidth = 1; if (H > 2) c.strokeRect(X + .5, yo + .5, bw - 1, H - 1); else { c.fillStyle = '#a57bff'; c.fillRect(X, yo, bw, H); } }
        if (near) { this.inside(b, x0 + 17, pw - 21);  }
      }
    }
    /* lean in: bought and sold contracts at each price of the bar */
    inside(b, x, w) {
      const s0 = this.s, c = this.c, q = [2, 4, 6, 10, 20, 40].find(v => v * this.ppt >= 16) || 40, R = new Map(); let rec = b.rec && b.rec === b.of, top = 0;
      if (rec) for (const p of b.parts) for (const [px, bu, se] of p.cells) { const k = Math.floor(px / q), r = R.get(k) || [0, 0]; r[0] += bu; r[1] += se; R.set(k, r); }
      else for (const p of b.parts) for (const m of s0.day.min) { if (m.m < p.i * 5 || m.m >= p.i * 5 + 5 || m.m >= s0.T) continue; const a = Math.floor(m.l / 2), z = Math.floor(m.h / 2), v = m.v / (z - a + 1); for (let i = a; i <= z; i++) { const k = Math.floor(i * 2 / q), g = R.get(k) || [0, 0]; g[0] += v; R.set(k, g); } }
      for (const r of R.values()) top = Math.max(top, r[0] + r[1]); if (!R.size) return; this.font(13, 500); c.textBaseline = 'middle';
      { const cx = x + w / 2, yy = this.Y((Math.max(...R.keys()) + 1) * q) - 10; c.fillStyle = '#93a1bf'; if (!rec) { c.textAlign = 'center'; c.fillText('traded, about', cx, yy); } else { c.textAlign = 'right'; c.fillText('sold', cx - 9, yy); c.textAlign = 'left'; c.fillText('bought', cx - 3, yy); } this.boxes.push([x - 14, yy - 10, w + 16, 20 + R.size * q * this.ppt]); } const hh = q * this.ppt, num = v => v;
      for (const [k, [bu, se]] of R) { const y0 = this.Y((k + 1) * q), y = y0 + hh / 2, h = (bu + se) / top; if (y < this.L.y - 10 || y > this.L.y + this.L.h + 10) continue; const lead = !rec ? '110,130,190' : bu > se * 1.5 ? UP : se > bu * 1.5 ? DN : '110,130,190';
        c.fillStyle = rgba(lead, .07 + .26 * h); c.fillRect(x, y0 + .5, w, hh - 1); if (h === 1) { c.strokeStyle = rgba(INK, .8); c.lineWidth = 1; c.strokeRect(x + .5, y0 + 1, w - 1, hh - 2); }
        if (!rec) { c.textAlign = 'center'; c.fillStyle = rgba(INK, .74); c.fillText(Math.round(bu).toLocaleString('en-US'), x + w / 2, y); continue; }
        c.textAlign = 'right'; c.fillStyle = se > bu * 1.5 ? '#d3bdff' : rgba(INK, .74); c.fillText(num(se), x + w / 2 - 4, y); c.textAlign = 'left'; c.fillStyle = bu > se * 1.5 ? '#c5e9ff' : rgba(INK, .74); c.fillText(num(bu), x + w / 2 + 4, y); }
    }
    /* far away: the day as one silhouette from its real highs to its real lows */
    shape(L) {
      const c = this.c, V = this.vis.filter(b => b.i < L.k); if (!V.length) return; c.beginPath(); V.forEach((b, j) => { const X = L.X(b.i + .5); j ? c.lineTo(X, this.Y(b.h)) : c.moveTo(X, this.Y(b.h)); }); for (let j = V.length - 1; j >= 0; j--) c.lineTo(L.X(V[j].i + .5), this.Y(V[j].l)); c.closePath();
      const g = c.createLinearGradient(0, L.y, 0, L.y + L.h); g.addColorStop(0, 'rgba(190,226,255,.95)'); g.addColorStop(1, 'rgba(150,120,245,.95)'); c.fillStyle = g; c.fill(); c.strokeStyle = g; c.lineWidth = .8; c.stroke();
    }
    /* what this day really did after the moment the ghosts were asked */
    real(L) {
      const c = this.c, s = this.s, tip = s.T / 5, px = s.px; let X = L.seam;
      if (s.held && tip > L.k) {
        const V = s.b5.filter(b => b.i >= L.k); c.beginPath(); c.moveTo(L.seam, this.Y(s.from)); for (const b of V) { X = L.X(Math.min(b.i + 1, tip)); c.lineTo(X, this.Y(b.live ? px : b.c)); }
        c.lineJoin = 'round'; c.strokeStyle = 'rgba(5,6,12,.85)'; c.lineWidth = 6; c.stroke(); c.strokeStyle = 'rgba(200,226,255,.28)'; c.lineWidth = 7; c.stroke(); c.strokeStyle = '#fff'; c.lineWidth = 2.3; c.stroke();
        for (const b of V) { const xx = L.X(b.i + .5); c.fillStyle = 'rgba(255,255,255,.5)'; c.fillRect(xx - .35, this.Y(b.h), .7, this.Y(b.l) - this.Y(b.h)); }
      } else if (tip > L.k) X = L.seam + s.sp * (s.tf / 5) / 2;
      this.tip = [X, this.Y(px)]; if (X > L.x + L.w) return; const y = this.Y(px), g = c.createRadialGradient(X, y, 0, X, y, 16); g.addColorStop(0, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(X - 16, y - 16, 32, 32); c.beginPath(); c.arc(X, y, 3.6, 0, TAU); c.fillStyle = '#fff'; c.fill();
      c.strokeStyle = 'rgba(255,255,255,.35)'; c.setLineDash([1, 4]); c.lineWidth = 1; c.beginPath(); c.moveTo(X + 6, y); c.lineTo(L.x + L.w, y); c.stroke(); c.setLineDash([]);
    }
    /* the bot's idea, standing inside the cloud: risk, goal, and twenty tries split the way this setup's own record split */
    plan(L) {
      const c = this.c, s = this.s, p = s.plan, on = p.state === 'on', dead = p.state === 'cancelled', done = dead || p.state === 'won' || p.state === 'lost'; if (p.entry == null || p.stop == null || p.target == null || (dead && s.tab !== 'plan')) return;
      const lead = s.tab === 'plan', x0 = dead ? clamp(L.X(p.seen / 5), L.x, L.seam) : p.on != null ? clamp(L.X(p.on / 5), L.x, L.x + L.w) : L.ghosts ? L.seam + L.pane * .2 : L.seam, x1 = done && p.out != null ? Math.max(x0 + 10, L.X(p.out / 5)) : L.x + L.w, e = this.Y(p.entry), g = this.Y(p.target), t = this.Y(p.stop), a = (dead ? .5 : lead ? 1 : on || done ? .6 : .3) * (p.about ? .85 : 1);
      const zone = (y, col, v) => { const gr = c.createLinearGradient(0, e, 0, y); gr.addColorStop(0, rgba(col, .03 * a)); gr.addColorStop(1, rgba(col, v * a)); c.fillStyle = gr; c.fillRect(x0, Math.min(e, y), x1 - x0, Math.abs(y - e)); c.fillStyle = rgba(col, .95 * a); c.fillRect(x0, y - .75, x1 - x0, 1.5); };
      zone(g, UP, .2); zone(t, DN, .34);
      c.fillStyle = rgba(INK, .95 * a); c.fillRect(x0, e - .75, x1 - x0, 1.5); if (p.about) { c.setLineDash([3, 3]); c.strokeStyle = rgba(INK, .5 * a); c.strokeRect(x0 + .5, Math.min(g, t), x1 - x0 - 1, Math.abs(g - t)); c.setLineDash([]); }
      c.save(); c.translate(x0, e); c.rotate(Math.PI / 4); c.fillStyle = on || done ? '#fff' : '#05060c'; c.strokeStyle = rgba('255,255,255', a); c.lineWidth = 1.6; c.fillRect(-4, -4, 8, 8); c.strokeRect(-4, -4, 8, 8); c.restore();
      if (lead && !done && p.odds && p.odds.ok) { const win = Math.round(p.odds.won / p.odds.n * 20), w = x1 - x0; c.lineCap = 'round'; for (let i = 0; i < 20; i++) { const good = i < win, k = good ? (i + .5) / win : (i - win + .5) / (20 - win), y = good ? g : t, X = x0 + w * (.42 + .5 * k); c.beginPath(); c.moveTo(x0, e); c.bezierCurveTo(x0 + (X - x0) * .55, e, X, e + (y - e) * .4, X, y); c.strokeStyle = rgba(good ? UP : DN, .8); c.lineWidth = 1.1; if (!good) c.setLineDash([4, 3]); c.stroke(); c.setLineDash([]); } c.lineCap = 'butt'; }
      if (lead && this.mode !== 'near') { const win = p.odds && p.odds.ok && !done ? Math.round(p.odds.won / p.odds.n * 20) : null, say = (t, y, col) => { this.font(13, 600); c.textBaseline = 'middle'; const w = c.measureText(t).width, x = clamp(x1 - 6 - w, Math.min(x0 >= L.seam ? L.seam + 12 : L.x + 6, L.x + L.w - w - 6), L.x + L.w - w - 6); y = clamp(y, L.y + 16, L.y + L.h - 16); c.fillStyle = 'rgba(5,6,14,.82)'; c.beginPath(); c.roundRect(x - 6, y - 10, w + 12, 20, 6); c.fill(); c.textAlign = 'left'; c.fillStyle = col; c.fillText(t, x, y); this.boxes.push([x - 6, y - 10, w + 12, 20]); }, out = g < t ? 1 : -1, q = (a, b) => `${Math.round(Math.abs(a - b))} pts`;
        say(`+$${p.win}, ${q(p.target, p.entry)}`, g - 14 * out, '#c5e8ff'); if (win != null) { say(`${win} in 20 won`, g - 36 * out, '#c5e8ff'); say(`${20 - win} in 20 lost`, t + 36 * out, '#d3bdff'); } say(`-$${p.risk}, ${q(p.stop, p.entry)}`, t + 14 * out, '#d3bdff'); }
    }
    /* a name goes only where no candle is; no free place = no name (the price stays on the scale) */
    names(L) {
      const c = this.c, s = this.s, V = this.vis, cand = []; const right = L.ghosts ? L.seam - 6 : L.x + L.w - 8;
      const free = (x, y, w, h) => { if (x < L.x + 2 || x + w > right || y < L.y - 12 || y + h > L.y + L.h + 12) return false; for (const b of this.boxes) if (x < b[0] + b[2] && x + w > b[0] && y < b[1] + b[3] && y + h > b[1]) return false; for (const b of V) { if (s.held && b.i >= L.k) continue; const X = b.i >= L.k ? L.seam : L.X(b.i), r = X + s.sp * b.n; if (r > x - 2 && X < x + w + 2 && this.Y(b.h) < y + h + 1 && this.Y(b.l) > y - 1) return false; } if (this.mode !== 'near') for (const q of s.vwap) { const X = L.X(q[0]); if (X > x - 2 && X < x + w + 2) { const v = this.Y(q[1]); if (v > y && v < y + h) return false; } } return true; };
      this.free = free; this.font(13, 500); c.textBaseline = 'middle'; c.textAlign = 'left';
      for (const l of s.levels) { if (l.taken != null && this.mode === 'near') continue; const y = this.Y(l.px); cand.push({ y, px: l.px, t: l.taken != null ? `${l.name}, swept ${G.clock(l.taken).replace(/ [AP]M/, '')}` : l.name, q: l.taken != null ? 1 : l.near ? 3 : 2, end: l.taken != null ? L.X(l.taken / 5) : right, beg: L.X(l.from / 5), gone: l.taken != null, near: l.near }); }
      if (s.profile && s.profile.sum && this.mode !== 'near') cand.push({ y: this.Y(s.profile.most), t: 'Most traded price', q: 2.5, end: right, beg: L.x, most: true });
      if (s.vwap.length && this.mode !== 'near') { const v = s.vwap[s.vwap.length - 1]; cand.push({ y: this.Y(v[1]), t: 'Fair price', q: 2.6, end: right, beg: L.x, fair: true }); }
      cand.sort((a, b) => b.q - a.q); let n = 0; const max = L.w > 700 ? 14 : 6;
      for (const l of cand) { if (n >= max || l.y < L.y - 6 || l.y > L.y + L.h + 6) continue; const w = c.measureText(l.t).width; let put = null;
        const xs = []; const hi = Math.min(right, l.end) - w - 6, lo = Math.max(L.x + 6, l.beg + 4); for (let x = lo; x <= Math.max(lo, hi); x += 9) xs.push(x); if (l.gone) xs.reverse();
        for (const x of xs) { for (const dy of l.fair ? [-16, 16, -30, 30] : [-9, 9]) { let yy = l.y + dy; if (l.fair) { const i = L.inv(x + w / 2); let v = s.vwap[0]; for (const q of s.vwap) if (q[0] <= i) v = q; yy = this.Y(v[1]) + dy; } if (free(x - 2, yy - 8, w + 4, 16)) { put = [x, yy]; break; } } if (put) break; }
        if (!put) continue; n++; this.boxes.push([put[0] - 4, put[1] - 9, w + 8, 18]); c.lineWidth = 3; c.strokeStyle = 'rgba(4,5,11,.9)'; c.lineJoin = 'round'; c.strokeText(l.t, ...put); c.fillStyle = l.near ? '#eef4ff' : l.gone ? '#93a1bf' : '#b6c3dd'; c.fillText(l.t, ...put); }
    }
    strip(L) {                                                                                  // under the price: contracts, who pushed, the clock, the sessions
      const c = this.c, s = this.s, y0 = L.y + L.h + 20, vh = L.vol, dh = L.del, V = this.vis, W = L.x + L.w, m = s.tf / 5, held = s.held; c.save(); c.beginPath(); c.rect(L.x, y0 - 4, W - L.x, vh + dh + 60); c.clip();
      let top = 1, dt = 1; for (const b of V) { top = Math.max(top, b.v); if (b.d != null) dt = Math.max(dt, Math.abs(b.d)); } const yb = y0 + vh, yd = yb + 5 + dh / 2; let rec = 0, not = 0;
      for (const b of V) { const live = b.i >= L.k, p = live ? (held ? L.sf : s.sp) * m : s.sp * m, x0 = live && !held ? L.seam : L.X(b.i), w = Math.max(.8, Math.min(p * .72, p - .8)), x = x0 + (p - w) / 2, h = b.v / top * vh; if (x0 > W) continue;
        c.fillStyle = live && held ? 'rgba(255,255,255,.42)' : 'rgba(124,148,206,.62)'; c.fillRect(x, yb - h, w, h); if (b.d == null) { not++; continue; } rec++; const q = Math.abs(b.d) / dt * dh / 2; c.fillStyle = b.d >= 0 ? '#a9dcff' : '#8d5cf0'; c.fillRect(x, b.d >= 0 ? yd - q : yd, w, Math.max(1, q)); }
      if (rec || !not) { c.fillStyle = 'rgba(140,160,210,.22)'; c.fillRect(L.x, yd, W - L.x, 1); } this.font(13, 500); c.textBaseline = 'middle';
      const ty = yb + dh + 18, by = ty + 17; const step = [1, 2, 3, 6, 12, 24, 36, 48, 72].find(q => q * s.sp >= 66) || 72; c.textAlign = 'center'; let lastX = -99;
      const lab = (i, a) => { const X = L.X(i), t = G.hour(i * 5), w = c.measureText(t).width; if (X - w / 2 < Math.max(L.x, lastX + 8) || X + w / 2 > W + 2) return; c.fillStyle = `rgba(168,183,214,${a})`; c.fillText(t, X, ty); lastX = X + w / 2; };
      for (let i = Math.ceil(L.inv(L.x) / step) * step; i <= L.k; i += step) if (L.X(i) < L.seam - 26) lab(i, 1); if (L.ghosts || held) { lab(L.k, 1); if (L.pane > 100) { const q = L.sf * 24 > 62 ? 24 : 36; for (let i = Math.ceil(L.k / 12 + 1) * 12; i < G.NB; i += q) if (L.X(i) < L.X(G.NB) - 52) lab(i, .85); } if (L.ghosts && L.ahead < G.NB - L.k) { c.textAlign = 'right'; c.fillStyle = 'rgba(168,183,214,1)'; const t = L.ahead <= 12 ? 'next hour' : `to ${G.hour((L.k + L.ahead) * 5)}`; if (W - c.measureText(t).width > lastX + 8) c.fillText(t, W, ty); } else if (L.X(G.NB) <= W + 2) { c.textAlign = 'right'; c.fillStyle = 'rgba(168,183,214,1)'; if (W - 32 > lastX + 8) c.fillText('4 PM', W, ty); } }
      const Z = [['Asia', 0, 96, '86,112,190'], ['London', 96, 186, '128,140,226'], ['New York', 186, 276, '160,206,250']]; c.textAlign = 'left'; for (const [n, a, b, col] of Z) { const x0 = Math.max(L.x, L.X(a)), x1 = Math.min(W, L.X(b)); if (x1 - x0 < 2) continue; c.fillStyle = rgba(col, .8); c.fillRect(x0, by, x1 - x0 - 2, 2.5); const R = s.ranges[n], t = R ? `${n}, ${R} pts` : n, fit = v => x1 - x0 > c.measureText(v).width + 8; if (fit(n)) { c.fillStyle = '#a8b7d6'; c.fillText(fit(t) ? t : n, x0 + 2, by + 14); } }
      for (const n of s.news) { const X = L.X(n.m / 5); if (X < L.x || X > W) continue; c.fillStyle = '#fff'; c.beginPath(); c.moveTo(X, by - 5); c.lineTo(X + 5, by + 1); c.lineTo(X, by + 7); c.lineTo(X - 5, by + 1); c.fill(); c.fillStyle = 'rgba(255,255,255,.16)'; c.fillRect(X, L.y - 10, 1, by - L.y); }
      if (!rec && not && dh > 10) { c.textAlign = 'left'; const t = 'Bought / sold not recorded here'; if (c.measureText(t).width < L.seam - L.x) { c.fillStyle = '#93a1bf'; c.fillText(t, L.x + 4, yd); } }
      c.restore();
    }
    axis(L) {
      const c = this.c, s = this.s, x = L.x + L.w + 7, q = this.ticks(), used = []; this.font(13, 500); c.textAlign = 'left'; c.textBaseline = 'middle';
      const tag = (p, col, fg, bold, f) => { const y = clamp(this.Y(p), L.y - 4, L.y + L.h + 4); for (const u of used) if (Math.abs(u - y) < 19) return; used.push(y); this.font(13, bold ? 700 : 600); if (col) { c.fillStyle = col; c.beginPath(); c.roundRect(x - 5, y - 10, this.w - x + 2 > 64 ? 62 : this.w - x + 2, 20, 5); c.fill(); } c.fillStyle = fg; c.fillText(G.fmt(p, f || 0), x, y); };
      tag(s.px, '#f4f9ff', '#05070d', true); if (s.cross) tag(s.cross.p, '#2b3558', '#fff', true); if (s.plan && s.plan.entry != null && (s.tab === 'plan' || !L.ghosts)) { const p = s.plan; tag(p.entry, null, '#fff', true); if (p.target != null) tag(p.target, null, '#a9dcff', true); if (p.stop != null) tag(p.stop, null, '#c3a4ff', true); }
      else if (L.ghosts && s.tally && s.ghost == null && L.ahead === G.NB - L.k) tag(s.from + s.tally.mid, null, '#e8f0ff', true);
      for (const l of s.levels) if (l.near && l.taken == null) { const y = this.Y(l.px); if (y > L.y - 4 && y < L.y + L.h + 4) tag(l.px, null, '#c9d6ee'); }
      this.font(13, 500); for (let p = Math.ceil(s.lo / q) * q; p < s.hi; p += q) { const y = this.Y(p); if (used.some(u => Math.abs(u - y) < 19)) continue; c.fillStyle = '#7f8cab'; c.fillText(G.fmt(p, 0), x, y); }
    }
    cross(L) { const c = this.c, k = this.s.cross; c.fillStyle = 'rgba(255,255,255,.55)'; c.fillRect(k.x, L.y - 10, 1, L.h + 24 + L.vol + L.del); c.fillRect(L.x, this.Y(k.p), L.w, 1); }
  };
})(window.Ghosts = window.Ghosts || {});
