/* The tower, part 2: the glass. Raw WebGL2 for light, one 2D canvas for words. World units are CSS pixels.
   Every floor is a flat plate (time across, price into the depth) turned about its own long axis: opened it faces you and is exact, closed it lies down.
   Same time scale and same price scale on all four, so one time or one price is one line of light through the whole building. */
(function (G) {
  'use strict';
  const T = G.TOWER, { TFS, NAMES, clock, fmt, px, usd, merge } = T;
  const VS = `#version 300 es
  in vec2 p; in vec4 c; in vec3 k; uniform vec2 r; out vec4 C; out vec3 K; void main(){ C=c; K=k; gl_Position=vec4(p.x/r.x*2.-1.,1.-p.y/r.y*2.,0.,1.); }`;
  const FS = `#version 300 es
  precision highp float; in vec4 C; in vec3 K; out vec4 o; void main(){ float a=1.; if(K.z>1.5){ float d=dot(K.xy,K.xy); a=exp(-d*4.5)*step(d,1.); } else if(K.z>.5){ a=exp(-K.x*K.x*4.5); } o=C*a; }`;
  const QV = `#version 300 es
  out vec2 u; void main(){ vec2 q=vec2((gl_VertexID<<1)&2,gl_VertexID&2); u=q; gl_Position=vec4(q*2.-1.,0.,1.); }`;
  const BL = `#version 300 es
  precision highp float; in vec2 u; uniform sampler2D s; uniform vec2 d; uniform float cut; out vec4 o; void main(){ vec3 a=vec3(0.); float w=0.; for(int i=-5;i<=5;i++){ float g=exp(-float(i*i)/11.); vec3 x=texture(s,u+d*float(i)).rgb; a+=max(x-cut,0.)*g; w+=g; } o=vec4(a/w,1.); }`;
  const FN = `#version 300 es
  precision highp float; in vec2 u; uniform sampler2D s,b1,b2; uniform vec2 r; out vec4 o; float h(vec2 p){ return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5); }
  void main(){ vec3 c=texture(s,u).rgb; c+=texture(b1,u).rgb*.75+texture(b2,u).rgb*.9; vec2 q=u-.5; c*=1.-.35*dot(q,q)*1.6; c+=(h(u*r)-.5)/255.*2.2; o=vec4(c,1.); }`;
  const ICE = [.50, .82, 1], ICE2 = [.78, .93, 1], VIO = [.60, .40, 1], VIO2 = [.80, .70, 1], WHT = [.95, .98, 1], STL = [.42, .52, .66];
  const mix = (a, b, t) => a + (b - a) * t, cl = (x, a, b) => Math.max(a, Math.min(b, x));
  const nice = (span, n) => { const r = span / n, m = Math.pow(10, Math.floor(Math.log10(r))), k = r / m; return (k < 1.5 ? 1 : k < 3.5 ? 2.5 : k < 7.5 ? 5 : 10) * m; };

  class Scene {
    constructor(cv, tx) {
      this.cv = cv; this.tx = tx; this.g = tx.getContext('2d'); this.buf = new Float32Array(9 * 90000); this.n = 0; this.q = 1; this.lost = false;
      cv.addEventListener('webglcontextlost', e => { e.preventDefault(); this.lost = true; }); cv.addEventListener('webglcontextrestored', () => { this.lost = false; this.init(); this.size(this.W, this.H, this.dpr); this.onrestore && this.onrestore(); });
      this.init();
    }
    init() {
      const gl = this.gl = this.cv.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' }); if (!gl) throw new Error('no webgl2');
      const mk = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); } ['p', 'c', 'k'].forEach((a, i) => gl.bindAttribLocation(p, i, a)); gl.linkProgram(p); const u = {}, m = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < m; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u }; };
      this.P = mk(VS, FS); this.PB = mk(QV, BL); this.PF = mk(QV, FN); this.fb = null;
      this.vao = gl.createVertexArray(); this.vb = gl.createBuffer(); gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.vb); gl.bufferData(gl.ARRAY_BUFFER, this.buf.byteLength, gl.DYNAMIC_DRAW);
      [[0, 2, 0], [1, 4, 8], [2, 3, 24]].forEach(([l, s, o]) => { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, s, gl.FLOAT, false, 36, o); }); this.empty = gl.createVertexArray();
    }
    size(W, H, dpr) {
      this.W = W; this.H = H; this.dpr = dpr; const w = Math.round(W * dpr * this.q), h = Math.round(H * dpr * this.q), gl = this.gl;
      this.cv.width = w; this.cv.height = h; this.tx.width = Math.round(W * dpr); this.tx.height = Math.round(H * dpr); this.w = w; this.h = h;
      if (this.fb) { gl.deleteRenderbuffer(this.rb); for (const f of this.fb) { gl.deleteFramebuffer(f.f); f.t && gl.deleteTexture(f.t); } }
      const tex = (x, y) => { const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, x, y); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w: x, h: y }; };
      this.rb = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, this.rb); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, Math.min(4, gl.getParameter(gl.MAX_SAMPLES)), gl.RGBA8, w, h);
      const ms = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, ms); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, this.rb);
      const a = w >> 2, b = h >> 2, c = w >> 4, d = h >> 4; this.fb = [{ f: ms }, tex(w, h), tex(a, b), tex(a, b), tex(c, d), tex(c, d)];
    }
    // ---- marks
    v(x, y, c, a, add, u, w, k) { const b = this.buf; let i = this.n * 9; if (i > b.length - 9) return; b[i++] = x; b[i++] = y; b[i++] = c[0] * a; b[i++] = c[1] * a; b[i++] = c[2] * a; b[i++] = add ? 0 : a; b[i++] = u; b[i++] = w; b[i] = k; this.n++; }
    quad(P, c, a0, a1 = a0, add = 0) { const [A, B, C, D] = P; this.v(A[0], A[1], c, a0, add, 0, 0, 0); this.v(B[0], B[1], c, a0, add, 0, 0, 0); this.v(C[0], C[1], c, a1, add, 0, 0, 0); this.v(A[0], A[1], c, a0, add, 0, 0, 0); this.v(C[0], C[1], c, a1, add, 0, 0, 0); this.v(D[0], D[1], c, a1, add, 0, 0, 0); }
    rect(x0, y0, x1, y1, c, a0, a1, add) { this.quad([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], c, a0, a1, add); }
    line(a, b, w, c, a0, a1 = a0, add = 0, k = 0) { let dx = b[0] - a[0], dy = b[1] - a[1]; const L = Math.hypot(dx, dy) || 1, nx = -dy / L * w / 2, ny = dx / L * w / 2; const q = [[a[0] + nx, a[1] + ny, 1, a0], [a[0] - nx, a[1] - ny, -1, a0], [b[0] - nx, b[1] - ny, -1, a1], [b[0] + nx, b[1] + ny, 1, a1]]; for (const i of [0, 1, 2, 0, 2, 3]) this.v(q[i][0], q[i][1], c, q[i][3], add, q[i][2], 0, k); }
    glow(a, b, w, c, a0, a1 = a0) { this.line(a, b, w, c, a0, a1, 1, 1); }
    dot(x, y, r, c, a) { for (const [u, w] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) this.v(x + u * r, y + w * r, c, a, 1, u, w, 2); }
    text(s, x, y, o = {}) { const g = this.g; g.font = `${o.w || 500} ${o.s || 13}px Inter,-apple-system,"SF Pro Text",system-ui,sans-serif`; g.textAlign = o.al || 'left'; g.globalAlpha = o.a == null ? 1 : o.a; g.fillStyle = o.c || '#c3d0e4'; g.fillText(s, x, y); g.globalAlpha = 1; }
    tw(s, o = {}) { const g = this.g; g.font = `${o.w || 500} ${o.s || 13}px Inter,-apple-system,"SF Pro Text",system-ui,sans-serif`; return g.measureText(s).width; }
    chip(s, x, y, w, bg, fg, a = 1) { const g = this.g; g.globalAlpha = a; g.fillStyle = bg; g.beginPath(); g.roundRect(x, y - 10, w, 20, 5); g.fill(); g.globalAlpha = 1; this.text(s, x + w - 5, y + 4.6, { al: 'right', c: fg, w: 600, a }); }

    // ---- geometry: view = {x0, x1, V, floors: [{yb, hp, o, fh}], tL, span, pLo, pHi}
    solve(view) {
      this.view = view; const f = this.f = view.f || 900, V = view.V; this.cx = (view.x0 + view.x1) / 2; this.PW = view.x1 - view.x0;
      this.F = view.floors.map(q => {
        let th = 0; if (q.hp < V - .5) { let a = 0, b = Math.PI / 2; for (let i = 0; i < 22; i++) { th = (a + b) / 2; const zn = V / 2 * Math.sin(th), n = (f - zn) / f, h = V / 2 * Math.cos(th) * (1 + n * f / (f + zn)); if (h > q.hp) a = th; else b = th; } }
        const c = Math.cos(th), s = Math.sin(th), n = (f - V / 2 * s) / f; return { ...q, c, s, n, y0: q.yb - V / 2 * c };
      });
    }
    P2(i, u, v) { const F = this.F[i], s = this.f * F.n / (this.f + v * F.s); return [this.cx + u * s, F.y0 - v * F.c * s]; }
    U(t) { const w = this.view; return cl((t - w.tL) / w.span - .5, -.5, .5) * this.PW; }
    Vp(p) { const w = this.view; return cl((p - w.pLo) / (w.pHi - w.pLo) - .5, -.5, .5) * w.V; }
    at(i, t, p) { return this.P2(i, this.U(t), this.Vp(p)); }
    box(i, u0, u1, v0, v1) { return [this.P2(i, u0, v1), this.P2(i, u1, v1), this.P2(i, u1, v0), this.P2(i, u0, v0)]; }
    inv(x, y) { // screen -> {floor, t, p}
      const w = this.view; let i = 3; for (let k = 0; k < 4; k++) if (y < this.F[k].yb + this.F[k].fh + 8) { i = k; break; }
      const F = this.F[i], A = F.y0 - y; let v = A * this.f / (F.c * this.f * F.n - A * F.s); v = cl(v, -w.V / 2, w.V / 2); const s = this.f * F.n / (this.f + v * F.s), u = (x - this.cx) / s;
      return { i, t: w.tL + (u / this.PW + .5) * w.span, p: w.pLo + (v / w.V + .5) * (w.pHi - w.pLo), inside: y > F.yb - F.hp - 6 };
    }

    draw(D, X) { // D = day, X = {T, focus, beams, plan, planA, hold, seg, now}
      if (this.lost) return; this.n = 0; const g = this.g, w = this.view; g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); g.clearRect(0, 0, this.W, this.H); this.chips = []; this.boxes = []; this.drawn = []; this.nums = []; this.zone = null; this.pl = null;
      const top = this.F[0].yb - this.F[0].hp, bot = this.F[3].yb + this.F[3].fh;
      // the room: a well of deep blue light behind the building
      this.dot(this.cx, mix(top, bot, .52), Math.max(this.PW * .95, (bot - top) * .62), [.05, .13, .30], .55);
      this.dot(this.cx, bot + 6, this.PW * .7, [.10, .22, .46], .28);
      this.mullions(D);
      for (let i = 0; i < 4; i++) this.floor(D, X, i);
      this.beams(D, X); this.pillar(D, X); if (X.hold) this.reader(D, X);
      this.labels(D, X); this.flush();
    }
    mullions(D) {
      const w = this.view, H = this.PW / 2, lines = [[-H, 1], [H, 1]];
      for (let i = 0; i < 3; i++) {
        const a = this.F[i], y0 = a.yb + a.fh, y1 = this.F[i + 1].yb - this.F[i + 1].hp;
        for (const v of [-w.V / 2, w.V / 2]) for (const [u] of lines) { const p = this.P2(i, u, v), q = this.P2(i + 1, u, v), dim = v > 0 ? .10 : .26; this.line([p[0], v < 0 ? y0 : p[1]], q, 1, STL, dim, dim); }
        for (const t of [D.london, D.ny]) if (t > w.tL && t < w.tL + w.span) { const u = this.U(t); this.line([this.P2(i, u, -w.V / 2)[0], y0], [this.P2(i + 1, u, w.V / 2)[0], y1], 1, ICE, .16, .05); }
      }
    }
    floor(D, X, i) {
      const w = this.view, F = this.F[i], f = TFS[i], o = F.o, H = this.PW / 2, V2 = w.V / 2, tR = w.tL + w.span, bars = D.bars(f, X.T), s = f * 60, bpx = this.PW * s / w.span;
      // the slab: body, sheen, rims
      this.quad(this.box(i, -H, H, -V2, V2), [.025, .055, .11], .86, .62);
      this.quad(this.box(i, -H, H, 0, V2), [.10, .22, .42], .20, 0, 1); this.quad(this.box(i, -H, H, -V2, -V2 * .55), [.12, .26, .46], 0, .16, 1);
      const sh = this.box(i, -H * .72, -H * .1, -V2, V2); sh[0][0] += H * .34; sh[1][0] += H * .34; this.quad(sh, [.3, .5, .8], .05, .012, 1);
      // sessions: Asia, London, New York as three shades of glass, a lit joint where they meet
      const ses = [[D.t0, D.london, .0], [D.london, D.ny, .05], [D.ny, D.close, .10]]; for (const [a, b, al] of ses) if (al && b > w.tL && a < tR) this.quad(this.box(i, this.U(a), this.U(b), -V2, V2), [.22, .42, .75], al * .5, al, 1);
      for (const t of [D.london, D.ny]) if (t > w.tL && t < tR) { const u = this.U(t); this.line(this.P2(i, u, -V2), this.P2(i, u, V2), 1, ICE, .34, .12); }
      // price joints
      const st = this.pstep = nice(w.pHi - w.pLo, w.V > 330 ? 7 : 5); for (let p = Math.ceil(w.pLo / st) * st; p < w.pHi; p += st) { const v = this.Vp(p); this.line(this.P2(i, -H, v), this.P2(i, H, v), 1, STL, .10 + .05 * o); }
      // volume at price for the day, from the left wall (the opened floor)
      if (o > .02) { const pr = D.profile(X.T), h = T.ROW, pxr = w.V * h / (w.pHi - w.pLo), g = Math.max(1, Math.ceil(2.2 / pxr)); let mx = 0; const R = []; for (let k = 0; k < pr.v.length; k += g) { let q = 0; for (let z = k; z < Math.min(k + g, pr.v.length); z++) q += pr.v[z]; R.push([D.row0 + k * h, q]); mx = Math.max(mx, q); }
        for (const [p, q] of R) { if (p + g * h < w.pLo || p > w.pHi || !q) continue; const inV = p >= pr.lo - 1 && p < pr.hi, L = q / mx * this.PW * .21, a = (inV ? .30 : .13) * o; const B = this.box(i, -H, -H + L, this.Vp(p) + .3, this.Vp(p + g * h) - .3); this.v(...B[0], ICE, a * .55, 0, 0, 0, 0); this.v(...B[1], ICE, a * 1.1, 0, 0, 0, 0); this.v(...B[2], ICE, a * 1.1, 0, 0, 0, 0); this.v(...B[0], ICE, a * .55, 0, 0, 0, 0); this.v(...B[2], ICE, a * 1.1, 0, 0, 0, 0); this.v(...B[3], ICE, a * .55, 0, 0, 0, 0); }
        if (pr.poc > w.pLo && pr.poc < w.pHi) { const v = this.Vp(pr.poc); this.line(this.P2(i, -H, v), this.P2(i, -H + this.PW * .23, v), 1.6, ICE2, .95 * o); }
        this.line(this.P2(i, -H + 1.5, this.Vp(pr.lo)), this.P2(i, -H + 1.5, this.Vp(pr.hi)), 2.4, ICE2, .75 * o); }
      // the other levels, thin
      for (const b of X.beams) if (b.l.px > w.pLo && b.l.px < w.pHi) { const v = this.Vp(b.l.px), u0 = this.U(Math.max(b.l.from, w.tL)); const base = b.k > .02 ? 0 : .22 + .16 * o; if (base) this.line(this.P2(i, u0, v), this.P2(i, H, v), 1, ICE2, base * .5, base);
        if (b.l.taken && b.l.taken > w.tL && b.l.taken < tR && o > .3) { const q = this.P2(i, this.U(b.l.taken), v); this.ring(q, 3.6, ICE2, .8 * o); }
        const age = b.l.taken ? (X.T - b.l.taken) / 900 : -1; if (age > 0 && age < 1 && b.k > .5 && b.l.taken > w.tL) { const q = this.P2(i, this.U(b.l.taken), v), e = 1 - (1 - age) * (1 - age); this.ring(q, 4 + 15 * e, WHT, (1 - age) * .85, Math.max(.3, F.c)); this.pool(q, 8 + 16 * e, ICE2, (1 - age) * .4, F.c); } }
      // plan behind the candles
      if (X.plan && X.planA > .01) this.plan(D, X, i);
      // fair price of the day
      { let prev = null; const n = D.idx(X.T), stp = Math.max(1, Math.round(w.span / 60 / 110)), a = .22 + .38 * o; for (let k = Math.max(0, D.idx(w.tL) - 1); k < n; k += stp) { const p = D.vw[k], on = p > w.pLo && p < w.pHi && D.min[k].t >= w.tL, q = on && this.at(i, D.min[k].t, p); if (q && prev && (k / stp | 0) % 3) this.line(prev, q, 1.1 + .4 * o, WHT, a); prev = q || null; } }
      this.candles(D, X, i, bars, bpx); this.facade(D, X, i, bars, bpx);
      // rims last: the far edge soft, the near edge bright
      const c = this.box(i, -H, H, -V2, V2); this.line(c[0], c[1], 1, ICE, .30, .30); this.line(c[0], c[3], 1, ICE, .16, .42); this.line(c[1], c[2], 1, ICE, .16, .42); this.line(c[3], c[2], 1.4, ICE2, .75); this.glow(c[3], c[2], 9, ICE, .20);
    }
    pool(q, r, c, a, sq) { for (const [u, w] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) this.v(q[0] + u * r, q[1] + w * r * Math.max(.22, sq), c, a, 1, u, w, 2); }
    ring(q, r, c, a, sq = 1) { let p = null; const n = r > 8 ? 28 : 14; for (let k = 0; k <= n; k++) { const t = k / n * Math.PI * 2, x = [q[0] + Math.cos(t) * r, q[1] + Math.sin(t) * r * sq]; if (p) this.line(p, x, 1.2, c, a); p = x; } }
    candles(D, X, i, bars, bpx) {
      const w = this.view, F = this.F[i], o = F.o, f = TFS[i], s = f * 60, tR = w.tL + w.span, inner = o > .6 && f >= 5 ? cl((bpx - 27) / 2, 0, 1) : 0, gap = bpx > 9 ? cl(bpx * .14, 1, 6) : bpx > 3 ? .5 : 0;
      for (const b of bars) {
        if (b.end <= w.tL || b.t >= tR) continue; const up = b.c >= b.o, C = up ? ICE : VIO, C2 = up ? ICE2 : VIO2, u0 = this.U(b.t) + gap, u1 = this.U(b.end) - gap, um = this.U(b.t + s / 2); if (b.h < w.pLo || b.l > w.pHi || u1 <= u0) continue;
        const vh = this.Vp(b.h), vl = this.Vp(b.l), v0 = this.Vp(Math.min(b.o, b.c)), v1 = Math.max(this.Vp(Math.max(b.o, b.c)), v0 + 1.1 / Math.max(.25, F.c)), hot = b.live || b === bars[bars.length - 1];
        if (o < .02 && i === 2) { const A = this.P2(i, u0, vh), B = this.P2(i, u1, vl); this.boxes.push([Math.min(A[0], B[0]), A[1], Math.max(A[0], B[0]), B[1]]); } if (o > .5) { this.drawn.push({ i, t: b.t, x: this.P2(i, um, vh)[0], h: this.P2(i, um, vh)[1], l: this.P2(i, um, vl)[1], o: this.at(i, b.t, b.o)[1], c: this.at(i, b.t, b.c)[1], live: b.live, bar: b }); const A = this.P2(i, u0, vh), B = this.P2(i, u1, vl); this.boxes.push([A[0], A[1], B[0], B[1]]); }
        const cut = b.t + s / 2 < w.tL || b.t + s / 2 > tR, num = inner > .5 && D.cells[Math.floor(b.t / 300) * 300]; if (!cut && !num) this.line(this.P2(i, um, vl), this.P2(i, um, vh), bpx > 24 ? 1.6 : bpx > 3 ? 1.1 : .9, C2, .85);
        if (bpx < 2.4) { this.line(this.P2(i, um, v0), this.P2(i, um, v1), Math.max(1.1, bpx * .95), up ? ICE : VIO, .95); continue; }
        if (inner > 0 && D.cells[Math.floor(b.t / 300) * 300] && b.rec) { if (cut) { this.quad(this.box(i, u0, u1, v0, v1), C, .35); continue; } const ue = u0 + 5; this.quad(this.box(i, u0, ue, v0, v1), C, .95); this.cellsIn(D, X, i, b, ue + 3, u1, inner, f, cl((bpx - 74) / 8, 0, 1)); if (inner < 1) this.quad(this.box(i, u0, u1, v0, v1), C, .5 * (1 - inner)); continue; }
        const B = this.box(i, u0, u1, v0, v1);
        if (up) this.quad(B, C, bpx > 14 ? .92 : .95, bpx > 14 ? .42 : .7); else this.quad(B, [.26, .15, .55], .92, .82);
        if (bpx > 4.5) { const e = up ? .95 : .9; this.line(B[0], B[1], 1, C2, e); this.line(B[3], B[2], 1, C2, e * .7); this.line(B[0], B[3], 1, C2, e * .75); this.line(B[1], B[2], 1, C2, e * .75); }
        if (bpx > 14) { const m = u0 + (u1 - u0) * .22, z = this.box(i, u0 + 1, m, v0, v1); this.quad(z, WHT, .20, .05, 1); }
        if (hot) this.glow(B[0], B[3], 14, C, .22);
      }
    }
    /* close up: bought and sold at every price inside a candle */
    cellsIn(D, X, i, b, u0, u1, a, f, ta) {
      if (b.live && f === 5) return; let L = []; for (let t = b.t; t < b.end && t + 300 <= X.T; t += 300) if (D.cells[t]) L = L.concat(D.cells[t]); if (!L.length) return;
      const w = this.view, ppx = w.V / (w.pHi - w.pLo); let g = 2; for (const q of [2, 4, 10, 20, 50, 100]) { g = q; if (q * ppx >= (ta ? 15 : 5)) break; }
      const R = merge(L, g); let mx = 1, mt = R[0]; for (const r of R) { mx = Math.max(mx, r[1], r[2]); if (r[1] + r[2] > mt[1] + mt[2]) mt = r; }
      const um = (u0 + u1) / 2; for (const r of R) { if (r[0] < w.pLo || r[0] + g > w.pHi) continue; const v0 = this.Vp(r[0]) + .6, v1 = this.Vp(r[0] + g) - .6;
        const hw = (u1 - u0) / 2 - .5; this.quad(this.box(i, u0, u1, v0, v1), STL, .10 * a); this.quad(this.box(i, um - .5 - hw * r[2] / mx, um - .5, v0, v1), [.42, .26, .86], (.88 - .28 * ta) * a); this.quad(this.box(i, um + .5, um + .5 + hw * r[1] / mx, v0, v1), [.24, .56, .86], (.88 - .32 * ta) * a);
        if (ta && hw > 30) this.nums.push([b.t, f, g, r[0], r[1], r[2]]); const q = this.P2(i, um, (v0 + v1) / 2), sb = r[1] > 3 * r[2] && r[1] > 40, ss = r[2] > 3 * r[1] && r[2] > 40; if (r === mt) { const B = this.box(i, u0, u1, v0, v1); for (let k = 0; k < 4; k++) this.line(B[k], B[(k + 1) % 4], 1.2, WHT, .9 * a); }
        if (ta && hw > 30) this.text(r[2], q[0] - 4, q[1] + 4.6, { al: 'right', a: ta, c: ss ? '#fff' : '#e2d8ff', w: ss ? 750 : 500 }); if (ta && hw > 30) this.text(r[1], q[0] + 4, q[1] + 4.6, { a: ta, c: sb ? '#fff' : '#d6eeff', w: sb ? 750 : 500 }); }
    }
    /* the front of the slab: every candle's contracts as a lit window. Up = bought, down = sold, the bright tip = by how much one side led */
    facade(D, X, i, bars, bpx) {
      const w = this.view, F = this.F[i], y0 = F.yb + 1, y1 = F.yb + F.fh, ym = (y0 + y1) / 2, h = (y1 - y0) / 2 - 1, x0 = w.x0, s = TFS[i] * 60, tR = w.tL + w.span; this.rect(x0, F.yb, w.x1, y1, [.02, .05, .10], .96, .96); this.rect(x0, F.yb, w.x1, y1, [.10, .24, .44], .26, .02, 1);
      let mx = 1; for (const b of bars) if (b.end > w.tL && b.t < tR) mx = Math.max(mx, b.v); const gap = bpx > 5 ? 1 : bpx > 2.4 ? .4 : 0;
      for (const b of bars) { if (b.end <= w.tL || b.t >= tR || !b.v) continue; const a = this.cx + this.U(b.t) + gap, c = this.cx + this.U(b.end) - gap; if (c <= a) continue; const L = b.v / mx * h * 2, B5 = TFS[i] === 1 ? D.flow[Math.floor(b.t / 300) * 300] : b.rec ? [b.b, b.s] : null;
        if (B5 && B5[0] + B5[1] && (TFS[i] > 1 || Math.floor(b.t / 300) * 300 + 300 <= X.T)) { const sh = B5[0] / (B5[0] + B5[1]), up = L * sh / 1, dn = L - up, m = Math.min(up, dn); this.rect(a, ym - Math.min(m, h), c, ym, [.20, .40, .60], .75, .75); this.rect(a, ym, c, ym + Math.min(m, h), [.34, .24, .62], .75, .75); if (up > dn) this.rect(a, ym - Math.min(up, h), c, ym - m, ICE2, 1, 1); else this.rect(a, ym + m, c, ym + Math.min(dn, h), VIO2, 1, 1); }
        else { this.rect(a, ym - L / 2, c, ym + L / 2, [.34, .44, .58], .62, .62); } }
      this.line([x0, ym], [w.x1, ym], 1, STL, .4 * (.4 + F.o)); this.line([x0, y1], [w.x1, y1], 1, ICE, .5); this.line([x0, y0], [x0, y1], 1, ICE, .4); this.line([w.x1, y0], [w.x1, y1], 1, ICE, .4);
      for (const [t] of D.news) if (t > w.tL && t < tR) { const x = this.cx + this.U(t); this.line([x, y0], [x, y1], 1, WHT, .45); this.quad([[x, F.yb - 4.5], [x + 4.5, F.yb], [x, F.yb + 4.5], [x - 4.5, F.yb]], WHT, .6 + .4 * F.o); }
    }
    /* the watched level: one line on every floor, light between floors that agree, a broken shaft where they do not */
    beams(D, X) {
      const w = this.view, H = this.PW / 2, V2 = w.V / 2;
      for (const b of X.beams) { if (b.k <= .02) continue; const k = b.k, inR = b.l.px > w.pLo && b.l.px < w.pHi; if (!inR) continue; const v = this.Vp(b.l.px), u0 = this.U(Math.max(b.l.from, w.tL)), L = [0, 1, 2, 3].map(i => [this.P2(i, u0, v), this.P2(i, H, v)]), Xb = this.xb = Math.min(...L.map(q => q[1][0])) - 9, M = L.map(q => [Xb, q[0][1]]);
        for (let i = 0; i < 4; i++) { this.line(L[i][0], L[i][1], 1.2, WHT, .45 * k, .9 * k); this.glow(L[i][0], L[i][1], 10, ICE, .08 * k, .24 * k); }
        for (let i = 0; i < 3; i++) { const g = b.seg[i] * k, A = [L[i][0], M[i]], B = [L[i + 1][0], M[i + 1]];   // g: 1 agree .. 0 broken
          const cu = (t0, t1, a0, a1) => { const m = (P, Q, t) => [mix(P[0], Q[0], t), mix(P[1], Q[1], t)]; const P = [m(A[0], B[0], t0), m(A[1], B[1], t0), m(A[1], B[1], t1), m(A[0], B[0], t1)]; for (const [z, al] of [[0, a0 * .15], [1, a0], [2, a1], [0, a0 * .15], [2, a1], [3, a1 * .15]]) this.v(P[z][0], P[z][1], [.30, .56, .95], al, 1, 0, 0, 0); };
          cu(0, .5, .20 * g, .07 * g); cu(.5, 1, .07 * g, .20 * g);
          const a = A[1], c = B[1]; if (g > .01) { this.line(a, c, 1.7, WHT, .95 * g); this.glow(a, c, 12, ICE, .55 * g); this.glow(a, c, 46, ICE, .15 * g); }
          const q = (1 - b.seg[i]) * k; if (q > .01) { const at = t => [mix(a[0], c[0], t), mix(a[1], c[1], t)]; for (const [p, e] of [[a, .34], [c, .66]]) { this.line(p, at(e), 1.7, VIO2, .95 * q, 0); this.glow(p, at(e), 13, VIO, .7 * q, 0); }
            [[.40, -4, 3], [.47, 5, -4], [.54, -3, -3], [.61, 4, 4]].forEach(([t, dx, sk]) => { const m = at(t), l = Math.min(5, Math.abs(c[1] - a[1]) * .03); this.line([m[0] + dx - sk * .5, m[1] - l], [m[0] + dx + sk * .5, m[1] + l], 1.6, VIO2, .85 * q); this.dot(m[0] + dx, m[1], 8, VIO, .4 * q); }); } }
        for (let i = 0; i < 4; i++) { this.dot(M[i][0], M[i][1], 9, ICE2, .75 * k); this.dot(M[i][0], M[i][1], 3, WHT, 1 * k); this.pool(M[i], 34, ICE, .30 * k * (1 - .5 * this.F[i].o), this.F[i].c); } }
    }
    /* now: the same price at the same second on four floors */
    pillar(D, X) {
      const w = this.view, p = X.price, t = Math.min(X.T, D.end); if (t < w.tL || t > w.tL + w.span) return; const Q = [0, 1, 2, 3].map(i => this.at(i, t, p));
      for (let i = 0; i < 3; i++) { this.line(Q[i], Q[i + 1], 1, WHT, .55); this.glow(Q[i], Q[i + 1], 8, ICE2, .20); } for (let i = 0; i < 4; i++) { this.dot(Q[i][0], Q[i][1], 10, WHT, .7); this.dot(Q[i][0], Q[i][1], 3, WHT, 1); const F = this.F[i]; if (F.o > .3) { const R = this.at(i, w.tL + w.span, p); for (let x = Q[i][0] + 6; x < R[0] - 3; x += 6) this.line([x, R[1]], [x + 2, R[1]], 1, WHT, .5 * F.o); } }
    }
    plan(D, X, i) {
      const w = this.view, F = this.F[i], all = 1 - Math.min(1, this.F.reduce((a, f) => a + f.o, 0)), o = i === 2 ? Math.max(F.o, all * .8) : F.o, m = X.plan, A = X.planA, H = this.PW / 2, on = m.tOn != null, t0 = Math.min(X.T, D.end), dr = m.side === 'long' ? 1 : -1, a0 = on ? m.tOn : t0 + w.span * .055, end = m.state === 'won' || m.state === 'lost' ? m.tEnd : null, u0 = this.U(a0), u1 = end ? this.U(Math.max(end, a0 + w.span * .04)) : H - this.PW * .115, dim = A * (end ? .75 : 1) * (.45 + .55 * o); if (u1 - u0 < 1) return;
      const e = this.Vp(m.entry), s = this.Vp(m.stop), g = this.Vp(m.target), up = (a, b) => [Math.min(a, b), Math.max(a, b)];
      const gb = this.box(i, u0, u1, ...up(e, g)), sb = this.box(i, u0, u1, ...up(e, s)), flat = dr > 0;
      this.quad(gb, [.18, .46, .78], (flat ? .42 : .14) * dim, (flat ? .14 : .42) * dim); this.quad(sb, [.40, .22, .85], (flat ? .22 : .46) * dim, (flat ? .46 : .22) * dim);
      const outl = (B, c, a) => { for (let k = 0; k < 4; k++) this.line(B[k], B[(k + 1) % 4], 1, c, a); }; outl(gb, ICE, .7 * dim); outl(sb, VIO2, .6 * dim);
      const n = Math.floor((u1 - u0) / 7); for (let k = 0; k <= n; k++) { const uu = u0 + k * 7, [va, vb] = up(e, s), q0 = this.P2(i, uu, va), q1 = this.P2(i, Math.min(uu + 5, u1), vb); this.line(q0, q1, 1, VIO2, .18 * dim * (.3 + .7 * o)); }
      const el = this.P2(i, u0, e), er = this.P2(i, u1, e); this.line(el, er, 1.8, WHT, .95 * dim); this.glow(el, er, 10, ICE2, .3 * dim);
      // both roads, as wide and as bright as this setup's own record
      if (m.odds && m.odds.ok && !end) { const pw = m.odds.won / m.odds.n, pr = this.Vp(X.price), us = this.U(t0), ue = on ? us : u0 + (u1 - u0) * .30, pre = [[us, pr], [mix(us, ue, .55), e - dr * Math.abs(e - s) * .55], [ue, e]];
        const bez = (P, c, w0, a) => { let q = null; for (let k = 0; k <= 22; k++) { const t = k / 22, r = 1 - t, u = r * r * P[0][0] + 2 * r * t * P[1][0] + t * t * P[2][0], v = r * r * P[0][1] + 2 * r * t * P[1][1] + t * t * P[2][1], x = this.P2(i, u, v); if (q && k % 3) this.line(q, x, w0, c, a); q = x; } };
        const c0 = on ? [us, pr] : [ue, e], ut = u1 - (u1 - ue) * .1; if (!on) bez(pre, WHT, 1.4, .75 * dim); const wd = q => (1 + 8 * q) * (.4 + .6 * o); bez([c0, [mix(c0[0], ut, .5), mix(c0[1], g, .15)], [ut, g]], ICE2, wd(pw), (.45 + .5 * pw) * dim); bez([c0, [mix(c0[0], ut, .45), mix(c0[1], s, .2)], [mix(c0[0], ut, .8), s]], VIO2, wd(1 - pw), (.45 + .5 * (1 - pw)) * dim); }
      if (end) { const q = this.at(i, m.tEnd, m.state === 'won' ? m.target : m.stop); this.dot(q[0], q[1], 12, m.state === 'won' ? ICE : VIO, .5 * A * (.4 + .6 * o)); this.ring(q, 4.5, WHT, A); }
      if (F.o > .5 || (i === 2 && all > .5)) { const a = (Math.max(F.o, all) - .5) * 2 * A, room = u1 - u0; const inr = p => p > w.pLo && p < w.pHi; if (on || end) for (let k = 0; k < 1; k++) this.zone = [Math.max(gb[0][0], this.at(i, t0, X.price)[0]), Math.min(gb[0][1], sb[0][1]), gb[1][0], Math.max(gb[2][1], sb[2][1])]; else this.zone = [gb[0][0], Math.min(gb[0][1], sb[0][1]), gb[1][0], Math.max(gb[2][1], sb[2][1])]; this.pl = { gi: inr(m.target), si: inr(m.stop), a, x0: gb[0][0], x1: gb[1][0], g: this.P2(i, u0, g)[1], s: this.P2(i, u0, s)[1], e: el[1], dr, room }; }
    }
    reader(D, X) {
      const w = this.view, t = X.hold.t, V2 = w.V / 2; for (let i = 0; i < 4; i++) { const b = X.hold.bars[i], u = this.U(t), a = this.P2(i, u, -V2), c = this.P2(i, u, V2); this.line(a, c, 1, WHT, .9, .6); this.glow(a, c, 9, ICE2, .25); const F = this.F[i]; this.line([a[0], F.yb], [a[0], F.yb + F.fh], 1, WHT, .9); if (i < 3) this.line([a[0], F.yb + F.fh], this.P2(i + 1, u, V2), 1, WHT, .35, .35);
        if (b) { const B = this.box(i, this.U(b.t), this.U(b.end), this.Vp(b.l), this.Vp(b.h)); this.quad(B, WHT, .10, .10, 1); for (let k = 0; k < 4; k++) this.line(B[k], B[(k + 1) % 4], 1.1, WHT, .75); } }
      const i = X.hold.i, y = this.at(i, t, X.hold.p); this.line(this.P2(i, -this.PW / 2, this.Vp(X.hold.p)), this.P2(i, this.PW / 2, this.Vp(X.hold.p)), 1, WHT, .5); this.dot(y[0], y[1], 9, WHT, .8);
    }
    free(x, y, wd, h = 16) { const a = [x - 3, y - h + 2, x + wd + 3, y + 5]; if (a[0] < this.view.x0 || a[2] > this.view.x1 + 1) return false; for (const b of this.boxes) if (b[0] < a[2] && b[2] > a[0] && b[1] < a[3] && b[3] > a[1]) return false; return a; }
    labels(D, X) {
      const w = this.view, wide = this.W > 900, op = this.F.findIndex(f => f.o > .5), ax = w.x1 + 6, aw = 77, tR = w.tL + w.span, fb = X.beams.find(b => b.k > .5);
      const used = [], put = (y, h = 19) => { if (used.some(q => Math.abs(q - y) < h)) return false; used.push(y); return true; };
      // floor names above each slab, and what each floor says about the watched level
      for (let i = 0; i < 4; i++) { const F = this.F[i], y = F.yb - F.hp - 7; const nw = F.o > .5 ? 650 : 550; this.text(NAMES[i], w.x0, y, { w: nw, c: F.o > .5 ? '#fff' : '#b9c7dc' }); if (X.votes && X.votes[i].b) { const s = 'closed ' + px(X.votes[i].b.c), x = w.x0 + this.tw(NAMES[i], { w: nw }) + 10, lim = i === 0 && op < 0 && fb && this.xb ? Math.min(this.xb + 6, w.x1) - this.tw(fb.l.name, { w: 650 }) - 12 : w.x1; if (x + this.tw(s) < lim) this.text(s, x, y, { c: '#8fa2bf' }); } if (fb && X.votes) { const v = X.votes[i]; if (v.b) { const s = v.v > 0 ? 'above' : v.v < 0 ? 'under' : 'on it', c = v.v > 0 ? '#bfe6ff' : '#d5c6ff', x = ax + aw - 5; this.text(s, x, y, { al: 'right', c, w: 550 }); const xx = x - this.tw(s, { w: 550 }) - 9, d = v.v > 0 ? -1 : 1; this.quad([[xx - 4.5, y - 4.5 - d * 3], [xx + 4.5, y - 4.5 - d * 3], [xx, y - 4.5 + d * 4], [xx, y - 4.5 + d * 4]], v.v > 0 ? ICE2 : VIO2, 1); } } }
      if (fb && this.xb) { const o = Math.max(...this.F.map(f => f.o)), F = this.F[0]; if (o < .5) this.text(fb.l.name, Math.min(this.xb + 6, w.x1), F.yb - F.hp - 7, { al: 'right', w: 650, c: '#fff', a: 1 - o * 2 }); }
      if (op < 0) { // the whole tower: the now price at the foot, the level at the top
        for (let i = 0; i < 4; i++) { const F = this.F[i], yy = p => this.at(i, tR, p)[1]; used.length = 0; used.push(F.yb - F.hp - 12); if (i === 3) { put(yy(X.price)); this.chip(px(X.price), ax, yy(X.price), aw, '#eaf6ff', '#06101f'); } else if (fb && i === 0) { put(yy(fb.l.px)); this.chip(px(fb.l.px), ax, yy(fb.l.px), aw, 'rgba(70,120,190,.55)', '#fff', fb.k); }
          for (let p = Math.ceil(w.pLo / this.pstep) * this.pstep; p < w.pHi; p += this.pstep) if (put(yy(p), 20)) this.text(px(p), ax + aw - 5, yy(p) + 4.6, { al: 'right', c: '#8497b3' }); }
        this.planWords(X, this.F[2], 1); this.times(D, 3, X); return; }
      const F = this.F[op], a = cl((F.o - .5) * 2, 0, 1), yOf = p => this.P2(op, this.PW / 2, this.Vp(p))[1], inR = p => p >= w.pLo && p <= w.pHi;
      // the price scale: now first, then the plan, the level, then round numbers
      if (X.hold && X.hold.i === op) { const y = yOf(X.hold.p); put(y); this.chip(px(Math.round(X.hold.p * 4) / 4), ax, y, aw, '#0a1424', '#fff', a); this.g.strokeStyle = '#dff1ff'; this.g.beginPath(); this.g.roundRect(ax, y - 10, aw, 20, 5); this.g.stroke(); }
      if (put(yOf(X.price))) this.chip(px(X.price), ax, yOf(X.price), aw, '#eaf6ff', '#06101f', a);
      if (X.plan && X.planA > .3) for (const [p, bg] of [[X.plan.entry, 'rgba(120,150,190,.45)'], [X.plan.target, 'rgba(40,110,180,.75)'], [X.plan.stop, 'rgba(96,56,200,.8)']]) if (inR(p) && put(yOf(p))) this.chip(px(p), ax, yOf(p), aw, bg, '#fff', a * X.planA);
      if (fb && inR(fb.l.px) && put(yOf(fb.l.px))) this.chip(px(fb.l.px), ax, yOf(fb.l.px), aw, 'rgba(70,120,190,.55)', '#fff', a * fb.k);
      for (let p = Math.ceil(w.pLo / this.pstep) * this.pstep; p < w.pHi; p += this.pstep) { const y = yOf(p); if (y > F.yb - F.hp + 6 && put(y, 21)) this.text(px(p), ax + aw - 5, y + 4.6, { al: 'right', c: '#8fa2bf', a }); }
      this.planWords(X, F, a);
      // plan words, in the free air right of the candles
      if (this.zone && X.planA > .3) this.boxes.push(this.zone); if (fb && this.xb) this.boxes.push([this.xb - 4, F.yb - F.hp, this.xb + 4, F.yb]);
      for (let k = Math.max(0, D.idx(w.tL)), n = D.idx(X.T), st = Math.max(1, w.span / 60 / 40 | 0); k < n; k += st) { const q = this.at(op, D.min[k].t, D.vw[k]); this.boxes.push([q[0] - 4, q[1] - 1, q[0] + 4, q[1] + 1]); }
      // names of levels: only where no candle is
      const pr = D.profile(X.T), names = [...X.beams.slice().sort((p, q) => q.k - p.k || Math.abs(p.l.px - X.price) - Math.abs(q.l.px - X.price)).map(b => [b.l.name, b.l.px, b.k > .5, b.l.taken]), ]; names.splice(2, 0, ['Most traded price', pr.poc], ['Fair price', D.vwap(X.T), 0, 0, 1]); let shown = 0; { const q = this.at(op, Math.min(X.T, D.end), X.price); this.boxes.push([q[0] - 3, F.yb - F.hp, q[0] + 3, F.yb]); }
      for (const [s, p, main, tk, end] of names) { if (!inR(p) || shown > (wide ? 10 : 6)) continue; const y = yOf(p), full = tk && tk > w.tL ? `${s}, taken ${clock(tk)}` : s, opt = { w: main ? 650 : 500 }; let done = false; for (const str of [full, s]) { const n = this.tw(str, opt); for (const [x, yy] of [[w.x0 + 10, y - 5], [w.x0 + 10, y + 15], [w.x1 - n - 14, y - 5], [w.x1 - n - 14, y + 15], ...[.3, .45, .6].map(k => [mix(w.x0, w.x1, k), y - 5])]) { if (end && x < w.x0 + 20) continue; if (yy - 14 < F.yb - F.hp || yy > F.yb - 4) continue; const f = this.free(x, yy, n); if (!f) continue; this.boxes.push(f); this.text(str, x, yy, { ...opt, c: main ? '#fff' : '#b4c4db', a: a * (main ? 1 : .95) }); done = true; break; } if (done) break; } if (done) shown++; }
      for (const [t, nm] of D.news) if (t > w.tL && t < tR) { const x = this.cx + this.U(t), n = this.tw(nm); for (const [xx, yy] of [[x + 7, F.yb - 8], [x - n - 7, F.yb - 8], [x + 7, F.yb - F.hp + 16], [x - n - 7, F.yb - F.hp + 16]]) { const f = this.free(xx, yy, n); if (f) { this.boxes.push(f); this.text(nm, xx, yy, { c: '#e6f1ff', a }); break; } } }
      this.times(D, op, X, a);
    }
    planWords(X, F, a) {
      const w = this.view;
      const L = this.pl; if (L && X.plan && L.a > .02 && !X.hold) { const m = X.plan, mid = (L.x0 + L.x1) / 2, up = L.dr > 0, W = L.x1 - L.x0, lab = (s, y, c) => { const n = this.tw(s, { w: 600 }); let x = Math.max(w.x0 + 4, Math.min(mid - n / 2, w.x1 - n - 6)); const f = y > F.yb - F.hp + 8 && y < F.yb - 3 && this.free(x, y, n); if (f) { this.boxes.push(f); this.text(s, x, y, { c, w: 600, a: L.a }); } };
        if (L.gi) lab('goal ' + (W > 92 ? '+' : '') + usd(m.win), up ? L.g - 6 : L.g + 16, '#cdebff'); if (L.si) lab('risk ' + usd(m.risk), up ? L.s + 16 : L.s - 6, '#ddd0ff');
        if (m.odds && m.odds.ok && W > 60 && m.tOn == null) { const h1 = Math.abs(L.g - L.e), h2 = Math.abs(L.s - L.e); if (h1 > 40) lab(`${m.odds.won} won`, up ? L.g + 18 : L.g - 9, '#e8f6ff'); if (h2 > 40) lab(`${m.odds.n - m.odds.won} lost`, up ? L.s - 8 : L.s + 17, '#efe8ff'); } }
    }
    times(D, i, X, a = 1) {
      const w = this.view, F = this.F[i], y = F.yb + F.fh + 16, st = [5, 10, 15, 30, 60, 120, 180, 240].find(m => m * 60 / w.span * this.PW > (m < 60 ? 78 : 60)) || 360, off = 5 * 3600; let last = -99;
      for (let t = Math.ceil((w.tL - off) / (st * 60)) * st * 60 + off; t < w.tL + w.span; t += st * 60) { const x = this.cx + this.U(t), s = st < 60 ? clock(t) : clock(t).replace(':00', ''), n = this.tw(s); if (x - n / 2 < w.x0 - 2 || x + n / 2 > w.x1 + 4 || x - n / 2 < last + 8) continue; if (this.xb && Math.abs(x - this.xb) < n / 2 + 8 || X.T && Math.abs(x - this.at(i, Math.min(X.T, D.end), X.price)[0]) < n / 2 + 8) { this.g.fillStyle = 'rgba(3,7,16,.9)'; this.g.beginPath(); this.g.roundRect(x - n / 2 - 5, y - 13, n + 10, 18, 5); this.g.fill(); } this.text(s, x, y, { al: 'center', c: '#93a5c0', a }); last = x + n / 2; this.line([x, F.yb + F.fh], [x, F.yb + F.fh + 4], 1, STL, .7 * a); }
    }
    flush() {
      const gl = this.gl, F = this.fb, dr = (P, set) => { gl.useProgram(P.p); set(P.u); gl.bindVertexArray(this.empty); gl.drawArrays(gl.TRIANGLES, 0, 3); }, use = (f, w, h) => { gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.viewport(0, 0, w, h); }, tx = (n, t) => { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, t); };
      use(F[0].f, this.w, this.h); gl.clearColor(.008, .012, .024, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(this.P.p); gl.uniform2f(this.P.u.r, this.W, this.H); gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.vb); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.buf.subarray(0, this.n * 9)); gl.drawArrays(gl.TRIANGLES, 0, this.n); gl.disable(gl.BLEND);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, F[0].f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, F[1].f); gl.blitFramebuffer(0, 0, this.w, this.h, 0, 0, this.w, this.h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      const pass = (a, b, dx, dy, cut) => { use(b.f, b.w, b.h); tx(0, a.t); dr(this.PB, u => { gl.uniform1i(u.s, 0); gl.uniform2f(u.d, dx, dy); gl.uniform1f(u.cut, cut); }); };
      pass(F[1], F[2], 1 / F[2].w, 0, .42); pass(F[2], F[3], 0, 1 / F[3].h, 0); pass(F[3], F[4], 1 / F[4].w, 0, 0); pass(F[4], F[5], 0, 1 / F[5].h, 0);
      use(null, this.w, this.h); tx(0, F[1].t); tx(1, F[3].t); tx(2, F[5].t); dr(this.PF, u => { gl.uniform1i(u.s, 0); gl.uniform1i(u.b1, 1); gl.uniform1i(u.b2, 2); gl.uniform2f(u.r, this.w, this.h); });
    }
  }
  G.TowerScene = Scene;
})(window);
