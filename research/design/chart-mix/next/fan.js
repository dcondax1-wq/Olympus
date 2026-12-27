/* What happens next, part 2: the light (WebGL2). All past cases together are one soft glow; a few dozen real days, picked evenly from the worst to the best hour,
   are drawn on it as clear thin threads with a bright tip. Every thread leaves the point where the level was touched and runs through its real 5-minute closes in straight pieces.
     const fan = new NextFan();  chart.addGL(fan.layer)
     fan.show(key, { y, idx, pick, share })    a set of cases: y = 13 distances per case (+ = past the level), idx = all of them, pick = the ones drawn as threads, share = part that went past. null = nothing
     fan.at = { t0, m0, up, px, now, dim, win, done, hit }   every frame: where the hour starts, minutes from the touch to that start (negative), side and price of the level
     fan.veil = 0..1                           how far the heat wall steps back while a fan is open (the red goes out of it too, so that red stays with the candles) */
(function (root) {
  'use strict';
  const HEAD = `uniform float q,m0; float ez(float x){ x=clamp(x,0.,1.); float r=1.-x; return 1.-r*r*sqrt(r); } float headOf(float r){ return m0+(63.-m0)*ez(q*1.6-r*.6); }`;
  const LEFT = `uniform float now,done; float left(float m){ return mix(mix(.07,1.,smoothstep(now-13.,now+.5,m)),.62,done); }`;     // left of now the fan melts away; when the hour is over the whole of it comes back
  const EDGE = `uniform vec2 yy; uniform float H,dpr; float edge(){ float y=(H-gl_FragCoord.y)/dpr; return smoothstep(yy.x,yy.x+34.,y)*smoothstep(yy.y,yy.y-30.,y); }`;
  const VS = `#version 300 es
  in vec4 a; in vec4 b; uniform vec4 map; uniform vec2 R; uniform float dpr,hw; ${HEAD} out vec2 v; flat out vec4 c; flat out float hd;
  float mx(float j){ return j<.5?m0:(j-1.)*5.; } vec2 pt(float j,float y){ return vec2(map.x+mx(j)*map.y,map.z-y*map.w); }
  void main(){
    float s=float(gl_VertexID&1)*2.-1., e=float(gl_VertexID>>1), j=b.x; vec2 p1=pt(j,a.y), p2=pt(j+1.,a.z), d=normalize(p2-p1), k=d;
    if(e<.5){ if(j>.5) k=normalize(p1-pt(j-1.,a.x)); } else if(j<11.5) k=normalize(pt(j+2.,a.w)-p2);
    vec2 n=vec2(-d.y,d.x), t=d+k; float L=length(t); vec2 w=L>.01?vec2(-t.y,t.x)/L:n; float cs=dot(w,n); vec2 p=(e<.5?p1:p2)+(cs<.35?n:w/cs)*s*hw;      /* joined at the half angle; a very sharp turn is cut square, else the strip would shrink to a hair */
    v=vec2(s,mix(mx(j),mx(j+1.),e)); c=b; hd=headOf(b.w); gl_Position=vec4(p.x*dpr/R.x*2.-1.,1.-p.y*dpr/R.y*2.,0.,1.); }`;
  const FS = `#version 300 es
  precision highp float; in vec2 v; flat in vec4 c; flat in float hd; uniform float hw,al; uniform vec3 A,B; uniform vec2 gain; ${LEFT} ${EDGE} out vec4 o;
  void main(){ float d=abs(v.x)*hw, m=v.y, core=exp(-d*d*2.1), halo=(exp(-d*.95)-exp(-hw*.95))*.17, tip=exp(-max(hd-m,0.)*.20), grow=1.-step(62.9,hd);
    float l=(core+halo)*(1.-smoothstep(hd-.7,hd,m))*mix(.40,1.,smoothstep(0.,58.,m))*(1.+tip*(.35+grow*1.5));
    o=vec4(mix(B,A,c.y)*l*c.z*al*left(m)*edge()*mix(gain.y,gain.x,c.y),0.); }`;
  const DV = `#version 300 es
  in vec4 a; uniform vec4 map; uniform vec2 R; uniform float dpr; ${HEAD} out vec2 p; flat out vec3 c;
  void main(){ vec2 z=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.; p=z*7.; c=vec3(a.y,a.z,smoothstep(58.,62.5,headOf(a.w))); vec2 s=vec2(map.x+60.*map.y,map.z-a.x*map.w)+p; gl_Position=vec4(s.x*dpr/R.x*2.-1.,1.-s.y*dpr/R.y*2.,0.,1.); }`;
  const DF = `#version 300 es
  precision highp float; in vec2 p; flat in vec3 c; uniform vec3 A,B; uniform float al; uniform vec2 gain; ${EDGE} out vec4 o;
  void main(){ float d=length(p), l=smoothstep(2.1,1.3,d)+.42*exp(-d*d*.16)*smoothstep(7.,5.,d); vec3 k=mix(B,A,c.x); o=vec4(mix(k,vec3(.9,1.,1.),smoothstep(1.6,.4,d)*.55)*l*c.y*c.z*al*edge()*mix(gain.y,gain.x,c.x),0.); }`;
  const GV = `#version 300 es
  uniform vec4 map; uniform vec2 R,ext; uniform float dpr,m0; out vec2 u;
  void main(){ vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1); float m=mix(m0,60.,q.x); u=vec2(m,q.y); vec2 p=vec2(map.x+m*map.y,map.z-mix(-ext.x,ext.x,q.y)*map.w); gl_Position=vec4(p.x*dpr/R.x*2.-1.,1.-p.y*dpr/R.y*2.,0.,1.); }`;
  const GF = `#version 300 es
  precision highp float; in vec2 u; uniform sampler2D S; uniform vec3 A,B; uniform float al; uniform vec2 gain; ${HEAD} ${LEFT} ${EDGE} out vec4 o;
  void main(){ float m=u.x, x=(m-m0)/(60.-m0); vec2 d=texture(S,vec2((x*48.+.5)/49.,u.y)).rg; float hd=headOf(.45);
    vec3 c=A*pow(d.r,.72)*gain.x+B*pow(d.g,.72)*gain.y; c*=1.-smoothstep(hd-26.,hd,m-3.*step(62.9,hd)); c*=mix(1.,.55,smoothstep(34.,60.,m))*left(m)*edge();
    float n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453); o=vec4(max(c*al+(n-.5)/255.,0.),0.); }`;
  const WV = `#version 300 es
  void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.-1.,0.,1.); }`;
  const WF = `#version 300 es
  precision highp float; uniform float k,xn,w,dpr; out vec4 o;                       /* multiplies what is there: the wall at about a third, without its red, and it melts into the fan */
  void main(){ float x=gl_FragCoord.x/dpr, f=smoothstep(xn-w,xn,x); o=vec4(mix(vec3(1.),vec3(.05,.33,.40)*mix(1.,.30,f),k),1.); }`;
  const A = [.27, 1, .67], B = [.56, .70, .84], K = 48;                              // went past = mint, came back = slate. For highs and lows alike, and no candle has these colours

  class NextFan {
    constructor() { this.sets = []; this.at = { t0: 0, m0: -2.5, px: 0, now: 0, up: true }; this.veil = 0; this.vk = null; const me = this; this.layer = { id: 'next-fan', z: -2, init(g, ch) { me.init(g, ch); }, draw(g, ch, dt) { return me.draw(g, ch, dt); }, dispose(g) { me.free(g); } }; }
    prog(v, f, at) { const g = this.g, sh = (t, s) => { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(x)); return x; }, p = g.createProgram(); g.attachShader(p, sh(g.VERTEX_SHADER, v)); g.attachShader(p, sh(g.FRAGMENT_SHADER, f)); at.forEach((n, i) => g.bindAttribLocation(p, i, n)); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw Error(g.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i < n; i++) { const k = g.getActiveUniform(p, i).name; u[k] = g.getUniformLocation(p, k); } return { p, u }; }
    init(g) { this.g = g; this.P = this.prog(VS, FS, ['a', 'b']); this.Q = this.prog(DV, DF, ['a']); this.G = this.prog(GV, GF, []); this.W = this.prog(WV, WF, []); this.v0 = g.createVertexArray(); for (const s of this.sets) s.vao = null; }
    free(g) { for (const s of this.sets) this.drop(s); this.sets = []; if (this.P) { for (const p of [this.P, this.Q, this.G, this.W]) g.deleteProgram(p.p); g.deleteVertexArray(this.v0); this.P = null; } this.g = null; }
    drop(s) { const g = this.g; if (!g || !s.vao) return; g.deleteVertexArray(s.vao); g.deleteVertexArray(s.dots); g.deleteBuffer(s.b1); g.deleteBuffer(s.b2); g.deleteTexture(s.tex); s.vao = null; }
    /** the wanted set. The old one fades while the new one grows out of the level. null = nothing */
    show(key, o) { const cur = this.cur; if ((cur ? cur.key : null) === key) return false; if (cur) cur.out = true; if (key == null) return true; let s = this.sets.find((x) => x.key === key); if (s) s.out = false; else { s = Object.assign({ key, a: 0, q: 0, re: 0, gn: [1, 1], out: false }, o); this.sets.push(s); } return true; }
    get cur() { return this.sets.find((s) => !s.out) || null; }
    /** 0..1: how far the newest fan has opened */
    get open() { const s = this.cur; return s ? s.q * s.a : 0; }
    /** buffers and one small picture per set, built once */
    build(s) {
      const g = this.g, y = s.y, n = s.pick.length, V = new Float32Array(n * 13 * 8), E = new Float32Array(n * 4), rnd = (i) => { const x = Math.sin((i + 1) * 127.1) * 43758.5453; return x - Math.floor(x); }; let k = 0;
      for (let i = 0; i < n; i++) { const o = s.pick[i] * 13, past = y[o + 12] > 0 ? 1 : 0, r = rnd(s.pick[i] % 9973), br = (past ? .62 : .60) + .40 * r * r, at = (j) => (j < 1 ? 0 : y[o + Math.min(12, j - 1)]);      // point 0 = the touch itself, on the level; points 1 to 13 = the real closes
        for (let j = 0; j < 13; j++) { V[k] = at(j - 1); V[k + 1] = at(j); V[k + 2] = at(j + 1); V[k + 3] = at(j + 2); V[k + 4] = j; V[k + 5] = past; V[k + 6] = br; V[k + 7] = r; k += 8; } E.set([y[o + 12], past, br, r], i * 4); }
      // the glow: where all the days were, minute by minute (49 columns from the touch to one hour later x 160 prices, one channel for each outcome), split past / back like the count
      const N = s.idx.length, ends = Float32Array.from(s.idx, (i) => Math.abs(y[i * 13 + 12])).sort(), ext = s.ext = Math.max(16, ends[Math.floor((N - 1) * .9)] || 16) * 1.9, GW = 49, GH = 160, T = new Float32Array(GW * GH * 2), per = 2 * ext / GH, past = s.idx.reduce((a, i) => a + (y[i * 13 + 12] > 0 ? 1 : 0), 0), share = s.share == null ? past / N : s.share, wt = [past ? share * N / past : 0, N - past ? (1 - share) * N / (N - past) : 0], c0 = new Float32Array(GH), m0 = -2.5;
      for (let i = 0; i < N; i++) { const o = s.idx[i] * 13, e = y[o + 12] > 0 ? 0 : 1; for (let x = 0; x < GW; x++) { const m = m0 + (60 - m0) * x / 48, v = m < 0 ? y[o] * (m - m0) / -m0 : (() => { const j = Math.min(11, Math.floor(m / 5)), f = m / 5 - j; return y[o + j] + (y[o + j + 1] - y[o + j]) * f; })(), r = Math.round((v + ext) / per - .5); if (r >= 0 && r < GH) T[(r * GW + x) * 2 + e] += wt[e]; } }
      const sig = 5.2, rr = 14, ker = []; for (let q = -rr; q <= rr; q++) ker.push(Math.exp(-q * q / (2 * sig * sig))); for (const e of [0, 1]) for (let x = 0; x < GW; x++) { for (let r = 0; r < GH; r++) { let v = 0; for (let q = -rr; q <= rr; q++) if (r + q >= 0 && r + q < GH) v += T[((r + q) * GW + x) * 2 + e] * ker[q + rr]; c0[r] = v; } for (let r = 0; r < GH; r++) T[(r * GW + x) * 2 + e] = c0[r]; }
      let mx = 0; for (let r = 0; r < GH; r++) for (let x = 14; x < GW; x++) mx = Math.max(mx, T[(r * GW + x) * 2], T[(r * GW + x) * 2 + 1]); for (let i = 0; i < T.length; i++) T[i] = Math.min(1.5, T[i] / (mx || 1));
      s.tex = g.createTexture(); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, s.tex); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, false); g.texImage2D(g.TEXTURE_2D, 0, g.RG16F, GW, GH, 0, g.RG, g.FLOAT, T); for (const t of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, t, g.LINEAR); for (const t of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, t, g.CLAMP_TO_EDGE);
      s.n = n; s.vao = g.createVertexArray(); s.dots = g.createVertexArray(); s.b1 = g.createBuffer(); s.b2 = g.createBuffer(); g.bindVertexArray(s.vao); g.bindBuffer(g.ARRAY_BUFFER, s.b1); g.bufferData(g.ARRAY_BUFFER, V, g.STATIC_DRAW); for (const i of [0, 1]) { g.enableVertexAttribArray(i); g.vertexAttribPointer(i, 4, g.FLOAT, false, 32, i * 16); g.vertexAttribDivisor(i, 1); }
      g.bindVertexArray(s.dots); g.bindBuffer(g.ARRAY_BUFFER, s.b2); g.bufferData(g.ARRAY_BUFFER, E, g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 4, g.FLOAT, false, 16, 0); g.vertexAttribDivisor(0, 1); g.bindVertexArray(null);
    }
    draw(g, ch, dt) {
      if (!this.P) return false; const P = ch.plot, v = ch.view, d = ch.gdpr, still = ch.still, X = (t) => P.x + (t - v.t0) / (v.t1 - v.t0) * P.w, ky = P.h / (v.p1 - v.p0), kx = 60 / (v.t1 - v.t0) * P.w; let busy = false; const go = (o, k, to, r) => { const x = o[k]; if (x === to) return; if (still || x == null || Math.abs(x - to) < .006) o[k] = to; else { o[k] = x + (to - x) * (1 - Math.exp(-dt * r)); busy = true; } };
      g.enable(g.BLEND); g.enable(g.SCISSOR_TEST); g.scissor(P.x * d, g.canvas.height - (P.y + P.h) * d, P.w * d, P.h * d); go(this, 'vk', this.veil, 4.5);
      if (this.vk > .003) { const p = this.W, u = p.u; g.blendFunc(g.ZERO, g.SRC_COLOR); g.useProgram(p.p); g.bindVertexArray(this.v0); g.uniform1f(u.k, this.vk); g.uniform1f(u.dpr, d); g.uniform1f(u.xn, X(ch.now)); g.uniform1f(u.w, Math.min(150, kx * 22)); g.drawArrays(g.TRIANGLES, 0, 3); }
      g.blendFunc(g.ONE_MINUS_DST_COLOR, g.ONE);
      for (const s of this.sets) {
        go(s, 'a', s.out ? 0 : 1, s.out ? 6 : 9); if (still) s.q = 1; else if (!s.out && s.q < 1) { s.q = Math.min(1, s.q + dt / 1.9); busy = true; } if (s.a < .01 || !s.idx.length) continue; if (!s.vao) this.build(s);
        const at = s.out ? s.at || this.at : (s.at = Object.assign(s.at || {}, this.at)), win = at.win || 0, m0 = Math.min(-.5, at.m0), gw = at.hit ? [.38, .38] : win > 0 ? [1.45, .42] : win < 0 ? [.42, 1.45] : [1, 1]; go(s, 're', at.done ? 1 : 0, 3); go(s.gn, 0, gw[0], 4); go(s.gn, 1, gw[1], 4); s.dm = s.dm == null ? at.dim : s.dm; go(s, 'dm', at.dim, 4);
        const map = [X(at.t0), kx, P.y + (v.p1 - at.px) * ky, ky * (at.up ? 1 : -1)], k = s.a * s.dm, few = Math.min(1.35, .80 + 5 / (s.n + 6)), al = .80 * few * k;
        const set = (p) => { const u = p.u; g.useProgram(p.p); g.uniform4f(u.map, map[0], map[1], map[2], map[3]); g.uniform2f(u.R, g.canvas.width, g.canvas.height); g.uniform1f(u.dpr, d); g.uniform1f(u.H, g.canvas.height); g.uniform2f(u.yy, P.y, P.y + P.h); g.uniform3f(u.A, A[0], A[1], A[2]); g.uniform3f(u.B, B[0], B[1], B[2]); g.uniform2f(u.gain, s.gn[0], s.gn[1]); g.uniform1f(u.q, s.q); g.uniform1f(u.m0, m0); if (u.now) g.uniform1f(u.now, at.now); if (u.done) g.uniform1f(u.done, s.re); return u; };
        if (s.n >= 12) { const u = set(this.G); g.bindVertexArray(this.v0); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, s.tex); g.uniform1i(u.S, 0); g.uniform2f(u.ext, s.ext, 0); g.uniform1f(u.al, .30 * k); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); }
        { const u = set(this.P); g.bindVertexArray(s.vao); g.uniform1f(u.hw, 5.5); g.uniform1f(u.al, al); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, s.n * 13); }
        { const u = set(this.Q); g.bindVertexArray(s.dots); g.uniform1f(u.al, Math.min(1, al * 1.15)); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, s.n); }
      }
      g.bindVertexArray(null); const gone = this.sets.filter((s) => s.out && s.a <= .01); if (gone.length) { gone.forEach((s) => this.drop(s)); this.sets = this.sets.filter((s) => !gone.includes(s)); } return busy;
    }
  }
  NextFan.K = K; NextFan.A = A; NextFan.B = B; root.NextFan = NextFan;
})(window);
