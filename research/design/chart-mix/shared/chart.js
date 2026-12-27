/* The shared chart (window.MixChart). One exact map between time / price and pixels, light underneath (WebGL2), sharp ink on top (2D canvas).
   Times are New York wall time as unix seconds, exactly like model.js. Everything drawn is known at ch.T. See CORE_READY.md for the contract. */
(function (root) {
  'use strict';
  const M = root.FrontModel, { clamp, mix, f0, f2 } = M;
  const C = { bg: '#000206', ink: '#eef6ff', soft: '#b4c5da', dim: '#8fa2ba', ice: '#a6e1ff', buy: '#7fd8ff', buyHot: '#e2f7ff', sell: '#ff7a69', sellHot: '#ffd9d1', atlas: '#ffffff', line: '#a8cdf0' };
  const TONE = { ice: '#a6e1ff', ink: C.ink, soft: C.soft, dim: '#9fb1c8', buy: '#9fe3ff', sell: '#ffa294', atlas: '#ffffff', white: '#ffffff' };
  const FONT = '-apple-system,"SF Pro Text",Inter,"Segoe UI",system-ui,sans-serif', font = (z, w) => `${w || 500} ${z}px ${FONT}`;
  const smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  const nice = (r) => { const p = Math.pow(10, Math.floor(Math.log10(r))), m = r / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; };
  /** MNQ contracts of a bar (chart volume). Recorded bars carry it as .micro, because their .v is NQ contracts. */
  const mnq = (b) => { if (b._q != null && !b.forming) return b._q; let q = 0; if (b.part) for (const p of b.part) q += p.micro != null ? p.micro : p.v; else q = b.micro != null ? b.micro : b.v; b._q = q; return q; };

  // ------------------------------------------------------------------ words: no two collide, none sits on a candle
  class Labels {
    constructor(ch) { this.ch = ch; this.q = []; this.box = []; this.mem = new Map(); this.w = new Map(); this.placed = []; }
    begin() { this.q.length = 0; this.box.length = 0; this.placed.length = 0; }
    /** { id, x, y, text, alt (shorter words, used when text finds no room), side:'r' (text starts at x) | 'l' (text ends at x), tone, pri (0..10), size, weight, dy:[..], xs:[..], mid, plate:false } */
    /** { with: 'other id', dir: 1 | -1 } instead of x and y: sits right under (1) or over (-1) that label, same edge, and only shows when that one does (give it a lower pri) */
    put(o) { this.q.push(o); }
    /** keep this rectangle free of words */
    block(x, y, w, h) { this.box.push([x, y, x + w, y + h]); }
    width(t, f) { const k = f + t; let w = this.w.get(k); if (w == null) { const g = this.ch.g; g.font = f; w = g.measureText(t).width; if (this.w.size > 3000) this.w.clear(); this.w.set(k, w); } return w; }
    free(x, y, w, h) {
      const ch = this.ch, P = ch.plot; if (x < P.x + 3 || x + w > P.x + P.w - 2 || y < P.y + 1 || y + h > P.y + P.h - 1) return false;
      for (const b of this.box) if (b[0] < x + w && b[2] > x && b[1] < y + h && b[3] > y) return false;
      const a = Math.max(0, Math.floor(x - 2)), e = Math.min(ch.occN - 1, Math.ceil(x + w + 2)), T = ch.occT, B = ch.occB; for (let i = a; i <= e; i++) if (T[i] < y + h + 2 && B[i] > y - 2) return false; return true;
    }
    draw(g, dt) {
      const ch = this.ch, P = ch.plot, still = ch.still; this.q.sort((a, b) => (b.pri || 0) - (a.pri || 0)); const seen = new Set();
      for (const o of this.q) {
        const q = o.with ? this.placed.find((e) => e.id === o.with) : null; if (o.with && !q) continue; if (q) o.y = q.y + q.h / 2;
        const z = o.size || 13, f = font(z, o.weight || (o.pri >= 8 ? 600 : 500)), pad = o.plate === false ? 2 : 6, h = z + 7, id = o.id || o.text, xs = q ? [o.side === 'l' ? q.x + q.w : q.x] : o.xs || [o.x], dys = q ? [(o.dir || 1) * ((q.h + h) / 2 + 1.5)] : o.dy || (o.mid ? [0] : [-(h / 2 + 3), h / 2 + 3]), m = this.mem.get(id); let at = null, key = null, text = o.text, w = 0;
        const test = (i, j) => { let x = xs[i], y = o.y + dys[j] - h / 2; if (o.side === 'l') x -= w; if (o.keep !== false) x = clamp(x, P.x + 4, Math.max(P.x + 4, P.x + P.w - w - 3)); if (this.free(x, y, w, h)) { at = [x, y]; key = i * 16 + j; return true; } return false; };
        for (let v = 0; v < (o.alt ? 2 : 1) && !at; v++) { if (v) text = o.alt; w = this.width(text, f) + pad * 2; if (!(m && m.i < xs.length && m.j < dys.length && test(m.i, m.j))) { out: for (let j = 0; j < dys.length; j++) for (let i = 0; i < xs.length; i++) if (test(i, j)) break out; } }
        if (!at) continue; seen.add(id); let k = m; if (!k || k.key !== key || ch.frameNo - k.no > 2) { k = { key, i: key >> 4, j: key & 15, a: still ? 1 : 0 }; this.mem.set(id, k); } k.no = ch.frameNo; k.a = still ? 1 : Math.min(1, k.a + dt * 5); if (k.a < 1) ch.busy = true;
        this.box.push([at[0] - 2, at[1] - 1, at[0] + w + 2, at[1] + h + 1]); this.placed.push({ id, x: at[0], y: at[1], w, h, o });
        const al = k.a * (o.alpha == null ? 1 : o.alpha); if (o.plate !== false) { g.globalAlpha = al * .66; g.fillStyle = '#01040a'; g.beginPath(); g.roundRect(at[0], at[1], w, h, 5); g.fill(); }
        g.globalAlpha = al; g.font = f; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = TONE[o.tone] || o.tone || C.ink; g.fillText(text, at[0] + pad, at[1] + h / 2 + .5); g.globalAlpha = 1;
      }
      if (this.mem.size > 400) for (const [k, v] of this.mem) if (ch.frameNo - v.no > 600) this.mem.delete(k);
    }
  }

  // ------------------------------------------------------------------ light: the wall of traded volume and the glow of the candles
  const VS = `#version 300 es
  void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.-1.,0,1); }`;
  const WALL = `#version 300 es
  precision highp float; precision highp sampler2D;
  uniform sampler2D A,B; uniform vec4 box,view; uniform vec2 size; uniform float H,now,tnow,peak,cpeak,ray,dim,dpr,flash; out vec4 o;
  vec4 at(sampler2D S,float c,float r){ return c<0.?vec4(0):texture(S,vec2(r/size.x,(min(c,size.y-1.)+.5)/size.y)); }
  vec3 cool(float h){ vec3 a=mix(vec3(0.,.002,.008),vec3(.004,.030,.085),smoothstep(0.,.22,h)); a=mix(a,vec3(.010,.115,.300),smoothstep(.16,.50,h)); a=mix(a,vec3(.070,.400,.760),smoothstep(.44,.80,h)); return mix(a,vec3(.62,.92,1.),smoothstep(.78,1.18,h)); }
  vec3 warm(float h){ vec3 a=mix(vec3(.004,.001,.002),vec3(.060,.010,.012),smoothstep(0.,.22,h)); a=mix(a,vec3(.300,.045,.040),smoothstep(.16,.50,h)); a=mix(a,vec3(.900,.250,.180),smoothstep(.44,.80,h)); return mix(a,vec3(1.,.82,.76),smoothstep(.78,1.18,h)); }
  void main(){
    vec2 q=vec2(gl_FragCoord.x,H-gl_FragCoord.y); if(q.x<box.x||q.x>box.z||q.y<box.y||q.y>box.w) discard;
    float u=view.x+(q.x-box.x)*view.y, v=view.z+(box.w-q.y)*view.w, c=floor(u), fu=fract(u); bool past=u<now;
    float hw=max(view.w*.5,.0); vec4 a0,a1,b0,b1;
    if(past){ a0=at(A,c-1.,v); a1=at(A,c,v); b0=at(B,c-1.,v); b1=at(B,c,v); } else { a0=a1=at(A,now-1.,v); b0=b1=at(B,now-1.,v); fu=1.; }
    float tot=mix(a0.b,a1.b,fu), sd=mix(a0.a,a1.a,fu), bl=mix(b0.r,b1.r,fu), bs=mix(b0.g,b1.g,fu);
    float k=max(tot/peak,0.), kb=max(bl/peak,0.), edge=clamp((tot-bl)/max(peak*.25,1e-5),-1.,1.);
    float h=pow(k,1.30)*.99+kb*.07;                                                              /* brighter = more contracts traded at that price (evened out over 10 points) */
    float s=bs/max(bl,1e-5), w=smoothstep(.095,.150,-s), wc=1.-smoothstep(.070,.125,-s);          /* the side of a whole 30-point zone: coral where sellers led by 55 to 45 or more, never line by line */
    vec3 col=cool(h)*wc+warm(h*.80)*w; col+=vec3(.01,.07,.09)*smoothstep(.06,.14,s)*h;
    if(past){ float age=now-1.-c, fresh=exp(-age/7.), cell=a1.r/cpeak, cs=a1.g/max(a1.r,1e-5), cw=smoothstep(.10,.26,-cs);
      vec3 hot=cool(clamp(cell*.80,0.,.98))*(1.-cw)+warm(clamp(cell*.80,0.,.98))*cw; col=col*(1.-.18*fresh)+hot*(.10+.72*fresh); }   /* fresh trades are hottest, then they cool into the wall */
    else { float x=(u-tnow)/view.y/dpr, len=ray*min(kb*1.22,1.), m=smoothstep(len+1.5,len-16.,x); float ex=exp(-max(x,0.)/max(ray*.62,1.)), hh=h*(.48+.52*ex); col=cool(hh)*wc+warm(hh*.80)*w+vec3(.01,.07,.09)*smoothstep(.06,.14,s)*hh; col*=.03+.90*m*mix(ex,1.,.50);   /* light fades through its own colour: white, blue, black; never through grey */
      col+=vec3(.42,.80,1.)*(exp(-abs(x-len)*1.1)*.13+exp(-abs(x-len)*.16)*.035)*smoothstep(6.,40.,len)*smoothstep(.12,.6,kb); }
    float e=(u-tnow)/view.y/dpr; col+=vec3(.25,.55,.85)*exp(-abs(e)*.085)*kb*.12*(1.+flash*2.);
    float y0=(q.y-box.y)/dpr,y1=(box.w-q.y)/dpr,x1=(box.z-q.x)/dpr; col*=smoothstep(0.,34.,y0)*smoothstep(0.,16.,y1)*mix(.35,1.,smoothstep(0.,40.,x1))*dim;
    float n=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453); o=vec4(max(col+(n-.5)/255.,0.),1.); }`;
  const GVS = `#version 300 es
  in vec4 r; in vec4 c; uniform vec2 R; uniform float dpr; out vec2 p; out vec4 k; flat out vec2 hs;
  void main(){ vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.; float g=44.; hs=r.zw; p=q*(r.zw+g); k=c; vec2 s=(r.xy+p)*dpr; gl_Position=vec4(s.x/R.x*2.-1.,1.-s.y/R.y*2.,0,1); }`;
  const GFS = `#version 300 es
  precision highp float; in vec2 p; in vec4 k; flat in vec2 hs; out vec4 o;
  vec2 erf2(vec2 x){ vec2 s=sign(x),a=abs(x); x=1.+(.278393+(.230389+.078108*(a*a))*a)*a; x*=x; return s-s/(x*x); }
  float gb(float s){ vec2 a=erf2((p.x+vec2(-hs.x,hs.x))/(1.41421*s)), b=erf2((p.y+vec2(-hs.y,hs.y))/(1.41421*s)); return .25*(a.y-a.x)*(b.y-b.x); }
  void main(){ float l=gb(3.2)*.50+gb(9.)*.34+gb(19.)*.30; float f=smoothstep(44.,30.,max(abs(p.x)-hs.x,abs(p.y)-hs.y)); o=vec4(k.rgb*l*k.a*f,0.); }`;

  class Light {
    constructor(cv) {
      this.cv = cv; const g = this.g = cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: /still|dbg/.test(location.search + location.hash) }); if (!g) return;
      this.wall = this.prog(VS, WALL); this.glow = this.prog(GVS, GFS, ['r', 'c']); this.vao0 = g.createVertexArray(); this.vao1 = g.createVertexArray(); this.vb = g.createBuffer(); this.buf = new Float32Array(8 * 1200);
      g.bindVertexArray(this.vao1); g.bindBuffer(g.ARRAY_BUFFER, this.vb); g.bufferData(g.ARRAY_BUFFER, this.buf.byteLength, g.DYNAMIC_DRAW); for (const i of [0, 1]) { g.enableVertexAttribArray(i); g.vertexAttribPointer(i, 4, g.FLOAT, false, 32, i * 16); g.vertexAttribDivisor(i, 1); } g.bindVertexArray(null);
      cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.lost = true; }); cv.addEventListener('webglcontextrestored', () => location.reload());
    }
    prog(v, f, at) {
      const g = this.g, sh = (t, s) => { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(x)); return x; }, p = g.createProgram(); g.attachShader(p, sh(g.VERTEX_SHADER, v)); g.attachShader(p, sh(g.FRAGMENT_SHADER, f)); (at || []).forEach((n, i) => g.bindAttribLocation(p, i, n)); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw Error(g.getProgramInfoLog(p));
      const u = {}; for (let i = 0, n = g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i < n; i++) { const k = g.getActiveUniform(p, i).name; u[k] = g.getUniformLocation(p, k); } return { p, u };
    }
    /** built once per day: per 5-minute slot and 2-point price: [this bar, its side, so far, side so far], evened out over 10 points for the eye (.raw keeps the plain counts).
        A day whose NQ trades were recorded from its first candle counts those trades alone; else MNQ contracts, where a recorded candle is scaled to its MNQ volume. */
    load(day) {
      const g = this.g, N = day.rows, S = day.slots; this.N = N; this.S = S; const all = new Float32Array(N * S * 4), bl = new Float32Array(N * S * 2), cum = new Float64Array(N), cs = new Float64Array(N); this.peak = new Float32Array(S); this.cp = new Float32Array(S);
      const cell = new Float64Array(N), cd = new Float64Array(N), full = this.full = day.flow0 === day.t0, raw = this.raw = new Float32Array(N * S), even = (a, r, k) => { let x = 0; for (let j = r - k; j <= r + k; j++) if (j >= 0 && j < N) x += a[j]; return x / (2 * k + 1); }; let mi = 0, nq = 0, mq = 0;
      for (let s = 0; s < S; s++) {
        cell.fill(0); cd.fill(0); const b = day.bars[day.slot[s]], t0 = day.t0 + s * 300;
        while (mi < day.mins.length && day.mins[mi].t < t0) mi++;
        if (b && b.f && b.b + b.s > 0) { const q = Math.round((b.k0 - day.k0) / M.BK), u = full ? 1 : b.micro / (b.b + b.s); nq += b.b + b.s; mq += b.micro; for (let j = 0; j < b.f.length; j += 2) { const r = q + j / 2; if (r < 0 || r >= N) continue; cell[r] += (b.f[j] + b.f[j + 1]) * u; cd[r] += (b.f[j] - b.f[j + 1]) * u; } }
        else if (b) for (let i = mi; i < day.mins.length && day.mins[i].t < t0 + 300; i++) { const m = day.mins[i], a = Math.floor((m.l - day.k0) / M.BK), e = Math.floor((m.h - day.k0) / M.BK), v = m.v / (e - a + 1) * (full && mq ? nq / mq : 1); for (let r = a; r <= e; r++) if (r >= 0 && r < N) cell[r] += v; }
        let pk = 0, cp = 0; for (let r = 0; r < N; r++) { cum[r] += cell[r]; cs[r] += cd[r]; raw[s * N + r] = cum[r]; }
        const o = s * N * 4; for (let r = 0; r < N; r++) { const q = o + r * 4, x = even(cum, r, 2), z = even(cell, r, 1); all[q] = z / 1000; all[q + 1] = even(cd, r, 1) / 1000; all[q + 2] = x / 1000; all[q + 3] = even(cs, r, 2) / 1000; pk = Math.max(pk, x); cp = Math.max(cp, z); } this.peak[s] = pk; this.cp[s] = cp;
        this.soft(cum, cs, bl, s * N * 2, N);
      }
      this.cum = all; if (!g) return; if (this.ta) { g.deleteTexture(this.ta); g.deleteTexture(this.tb); }
      const tex = (i, f, d) => { const t = g.createTexture(); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, t); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, false); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); g.texImage2D(g.TEXTURE_2D, 0, i, N, S, 0, f, g.FLOAT, d); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.LINEAR); for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE); return t; };
      this.ta = tex(g.RGBA16F, g.RGBA, all); this.tb = tex(g.RG16F, g.RG, bl);
    }
    soft(t, d, out, o, N) { const R = 7, w = 2 * R + 1; let x = this._x, y = this._y; if (!x || x.length !== N) { x = this._x = new Float64Array(N); y = this._y = new Float64Array(N); } let a = 0, b = 0; for (let k = 0; k < R; k++) { a += t[k]; b += d[k]; } for (let r = 0; r < N; r++) { if (r + R < N) { a += t[r + R]; b += d[r + R]; } if (r - R - 1 >= 0) { a -= t[r - R - 1]; b -= d[r - R - 1]; } x[r] = a / w; y[r] = b / w; }
      a = b = 0; for (let k = 0; k < R; k++) { a += x[k]; b += y[k]; } for (let r = 0; r < N; r++) { if (r + R < N) { a += x[r + R]; b += y[r + R]; } if (r - R - 1 >= 0) { a -= x[r - R - 1]; b -= y[r - R - 1]; } out[o + r * 2] = a / w / 1000; out[o + r * 2 + 1] = b / w / 1000; } }
    /** contracts at price p so far at slot n (closed bars): NQ on a day recorded from its first candle, else MNQ */
    volAt(n, p, day) { const r = Math.floor((p - day.k0) / M.BK); return n < 1 || r < 0 || r >= this.N ? 0 : this.raw[(n - 1) * this.N + r]; }
    reset() { const g = this.g; g.bindFramebuffer(g.FRAMEBUFFER, null); g.viewport(0, 0, this.cv.width, this.cv.height); g.disable(g.DEPTH_TEST); g.disable(g.CULL_FACE); g.disable(g.SCISSOR_TEST); g.disable(g.BLEND); g.colorMask(true, true, true, true); g.depthMask(true); g.activeTexture(g.TEXTURE0); g.bindVertexArray(null); }
  }

  // ------------------------------------------------------------------ the chart
  class MixChart {
    constructor(host, o) {
      o = o || {}; this.host = host; if (getComputedStyle(host).position === 'static') host.style.position = 'relative'; host.style.touchAction = 'none'; host.style.overflow = 'hidden';
      const mk = () => { const c = document.createElement('canvas'); c.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;display:block'; host.appendChild(c); return c; };
      this.cvGL = mk(); this.cv = mk(); this.g = this.cv.getContext('2d'); this.gTop = this.g; this.light = new Light(this.cvGL); this.labels = new Labels(this); this.layers = []; this.gls = []; this.ev = {}; this.opts = { heat: o.heat !== false, candles: true, grid: true, axis: true, glow: true, rays: true, now: true, sessions: true, cross: false };
      this.still = !!o.still; this.tf = o.tf || 5; this.pad = Object.assign({ l: 0, r: 58, t: 6, b: 24 }, o.pad); this.view = { t0: 0, t1: 1, p0: 0, p1: 1 }; this.plot = { x: 0, y: 0, w: 1, h: 1 }; this.follows = true; this.at = o.at || .72; this.keep = null; this.frameNo = 0; this.q = 1; this.slow = 0; this.vis = []; this.tags = []; this.marked = null; this.T = 0; this._m = { a: 0 }; this.occN = 0; this.fade = { heat: 1, rays: 1, candles: 1 }; this.rayDim = 1;
      const bk = this.back = document.createElement('button'); bk.textContent = 'Back to now'; bk.hidden = true; bk.style.cssText = `position:absolute;z-index:4;height:44px;padding:0 15px;border-radius:22px;border:1px solid rgba(166,225,255,.55);background:rgba(4,12,22,.92);color:#eef8ff;font:600 14px ${FONT};box-shadow:0 0 18px rgba(90,185,255,.35);cursor:pointer`; bk.onclick = (e) => { e.stopPropagation(); this.follow(true); this.emit('back', {}); }; host.appendChild(bk);
      this.resize(); if (o.day) this.setDay(o.day, o.T); this.hands();
      if (root.ResizeObserver && o.watch !== false) { this.ro = new ResizeObserver(() => { const r = host.getBoundingClientRect(); if (Math.abs(r.width - this.W) > .5 || Math.abs(r.height - this.H) > .5) this.resize(); }); this.ro.observe(host); }
    }
    // -- time, day, size
    setDay(day, T) { this.away(false); this.day = day; this.light.load(day); this.T = T != null ? T : clamp(this.T || day.t1, day.t0 + 300, day.t1); if (this.T < day.t0 || this.T > day.t1) this.T = day.t1; this._b = null; this.anim = null; this.follows = true; this.snap = true; this.labels.mem.clear(); this.marked = null; for (const l of this.gls) if (l.day) l.day(this.light.g, this); this.need(); return this; }
    setT(T) { T = clamp(T, this.day.t0 + 60, this.day.t1); if (T !== this.T) { this.T = T; this.need(); } return this; }
    setTf(tf) { if (tf !== this.tf) { this.tf = tf; this._b = null; this.sp = null; if (this.follows) this.ease = 1; this.labels.mem.clear(); this.need(); } return this; }
    resize() {
      const r = this.host.getBoundingClientRect(); this.W = Math.max(40, r.width); this.H = Math.max(40, r.height); this.big = this.W > 640; this.dpr = Math.min(3, root.devicePixelRatio || 1); this.pad.r = this.big ? 72 : 58;
      this.plot = { x: this.pad.l, y: this.pad.t, w: this.W - this.pad.l - this.pad.r, h: this.H - this.pad.t - this.pad.b - (this.strip || 0) }; this.stripBox = { x: this.pad.l, y: this.plot.y + this.plot.h + 4, w: this.plot.w, h: Math.max(0, (this.strip || 0) - 6) }; const w = Math.round(this.W * this.dpr), h = Math.round(this.H * this.dpr); if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; if (this.cvTop) { this.cvTop.width = w; this.cvTop.height = h; } }
      this.sizeGL(); this.occN = Math.ceil(this.W) + 2; this.occT = new Float32Array(this.occN); this.occB = new Float32Array(this.occN); this.snap = true; this.need(); return this;
    }
    sizeGL() { this.gdpr = this.dpr * this.q; for (const c of [this.cvGL, this.cvGL2]) if (c) { c.width = Math.round(this.W * this.gdpr); c.height = Math.round(this.H * this.gdpr); } }
    /** keep h css pixels free between the plot and the clock for your own strip: draw in ch.stripBox {x,y,w,h} from a layer with clip:false */
    setStrip(h) { if ((this.strip || 0) !== h) { this.strip = h; this.resize(); } return this; }
    // -- the map
    x(t) { const P = this.plot, v = this.view; return P.x + (t - v.t0) / (v.t1 - v.t0) * P.w; }
    y(p) { const P = this.plot, v = this.view; return P.y + (v.p1 - p) / (v.p1 - v.p0) * P.h; }
    tAt(x) { const P = this.plot, v = this.view; return v.t0 + (x - P.x) / P.w * (v.t1 - v.t0); }
    pAt(y) { const P = this.plot, v = this.view; return v.p1 - (y - P.y) / P.h * (v.p1 - v.p0); }
    get bw() { return this.tf * 60 / (this.view.t1 - this.view.t0) * this.plot.w; }   // pixels per bar
    get last() { return this.day.at(this.T).last; }
    get now() { return Math.min(this.T, this.day.t1); }
    // -- bars of the chosen size known at T, the last one may be forming
    bars(T, tf) {
      T = T == null ? this.T : T; tf = tf || this.tf; if (tf >= 5) return this.day.group(T, tf); const D = this.day, m = D.mins; if (!D._ones) D._ones = m.map((x) => ({ t: x.t, o: x.o, h: x.h, l: x.l, c: x.c, v: x.v, b: null, s: null, d: null }));
      let a = 0, b = m.length; while (a < b) { const q = (a + b) >> 1; if (m[q].t + 60 <= T) a = q + 1; else b = q; } if (!this._o1 || this._o1.n !== a || this._o1.D !== D) this._o1 = { n: a, D, v: D._ones.slice(0, a) }; const x = m[a]; if (!x || x.t >= T) return this._o1.v;
      const s = D.at(T), f = clamp((T - x.t) / 60, 0, 1), up = x.c >= x.o, P = [x.o, up ? x.l : x.h, up ? x.h : x.l], j = Math.min(2, Math.floor(f * 3)); let h = Math.max(x.o, s.last), l = Math.min(x.o, s.last); for (let i = 1; i <= j; i++) { h = Math.max(h, P[i]); l = Math.min(l, P[i]); } return this._o1.v.concat({ t: x.t, o: x.o, h, l, c: s.last, v: x.v * f, b: null, s: null, d: null, forming: true });
    }
    barAt(t) { const B = this.bars(), w = this.tf * 60; for (let i = B.length - 1; i >= 0; i--) if (t >= B[i].t) return t < B[i].t + w ? B[i] : null; return null; }
    // -- the camera
    /** glide to a view and stay there. Missing edges keep their value; prices left out are fitted to the candles. ms 0 = at once */
    fit(v, ms) { this.away(false); const to = Object.assign({}, this.view, v); if (v.p0 == null || v.p1 == null) { const r = this.range(to.t0, to.t1); to.p0 = v.p0 == null ? r[0] : v.p0; to.p1 = v.p1 == null ? r[1] : v.p1; this.autoP = true; } else this.autoP = false; this.follows = false; if (!ms || this.still) { this.view = to; this.anim = null; } else this.anim = { a: Object.assign({}, this.view), b: to, k: 0, ms }; this.need(); return this; }
    /** shows or hides the button "Back to now" (it appears by itself when a finger moved the chart) */
    away(on) { const b = this.back; if (b && b.hidden === !!on) { b.hidden = !on; const P = this.plot; if (on) { b.style.right = this.W - P.x - P.w + 8 + 'px'; b.style.top = P.y + P.h - 52 + 'px'; } } }
    /** keep "now" at 72% of the width. o.span = seconds shown, o.at = where now stands (0..1), o.keep = prices that must stay in view */
    follow(on, o) { o = o || {}; if (on !== false) { this.away(false); if (!this.follows) this.ease = 1; this.follows = true; this.anim = null; } else this.follows = false; if (o.span !== undefined) this.span = o.span; if (o.at) this.at = o.at; if (o.keep !== undefined) this.keep = o.keep; this.need(); return this; }
    wantSpan() { return this.span || this.plot.w / (this.pitch || (this.big ? 11.5 : 8.2)) * this.tf * 60; }
    /** price range of the candles between two times, with air above and below */
    range(t0, t1, extra) {
      const B = this.bars(), w = this.tf * 60; let lo = 1e9, hi = -1e9; for (let i = B.length - 1; i >= 0; i--) { const b = B[i]; if (b.t >= t1) continue; if (b.t + w <= t0) break; if (b.l < lo) lo = b.l; if (b.h > hi) hi = b.h; } if (lo > hi) { lo = hi = this.last; }
      const r0 = Math.max(hi - lo, this.tf === 1 ? 24 : 40); if (extra) for (const p of extra) if (p != null) { lo = Math.min(lo, Math.max(p, lo - r0 * .8)); hi = Math.max(hi, Math.min(p, hi + r0 * .8)); }
      const r = Math.max(hi - lo, r0), mid = (hi + lo) / 2, H = this.plot.h, a = clamp(34 / H, .05, .16); const half = r / 2; return [mid - half - r * a, mid + half + r * a];
    }
    camera(dt) {
      const v = this.view, D = this.day, T = this.now, st = this.still || this.snap; if (this.anim) { const A = this.anim; A.k = Math.min(1, A.k + dt * 1000 / A.ms); const e = A.k * A.k * A.k * (A.k * (A.k * 6 - 15) + 10); for (const k in v) v[k] = mix(A.a[k], A.b[k], e); if (A.k >= 1) this.anim = null; this.busy = true; this.snap = false; return; }
      if (this.follows) {
        const want = this.wantSpan(), k = st ? 1 : 1 - Math.exp(-dt * 5.5); this.sp = this.sp == null || st ? want : Math.exp(mix(Math.log(this.sp), Math.log(want), k)); this.a_ = this.a_ == null || st ? this.at : mix(this.a_, this.at, k); if (Math.abs(this.sp / want - 1) > .002 || Math.abs(this.a_ - this.at) > .001) this.busy = true;
        let t0 = T - this.a_ * this.sp; const min = D.t0 - this.sp * .03; if (t0 < min) t0 = min; const t1 = t0 + this.sp;
        if (this.ease && !st) { this.ease = Math.max(0, this.ease - dt * 2.2); const e = 1 - Math.exp(-dt * 9); v.t0 = mix(v.t0, t0, e); v.t1 = mix(v.t1, t1, e); if (Math.abs(v.t0 - t0) < 2) this.ease = 0; else this.ease = Math.max(this.ease, .01); this.busy = true; } else { v.t0 = t0; v.t1 = t1; this.ease = 0; }
      }
      if (this.follows || this.autoP) {
        const r = this.range(v.t0, v.t1, this.follows ? this.keep : null), k = st ? 1 : 1 - Math.exp(-dt * 4.2); let [lo, hi] = r; const g = this.goal, wide = hi - lo;
        if (g && !st) { const over = lo < g[0] - wide * .015 || hi > g[1] + wide * .015, small = (g[1] - g[0]) > wide * 1.16; if (!over && !small) { lo = g[0]; hi = g[1]; } } this.goal = [lo, hi]; v.p0 = mix(v.p0, lo, k); v.p1 = mix(v.p1, hi, k); if (Math.abs(v.p0 - lo) + Math.abs(v.p1 - hi) > wide * .0015) this.busy = true; else { v.p0 = lo; v.p1 = hi; }
      }
      this.snap = false;
    }
    // -- layers
    addLayer(l) { this.removeLayer(l.id); this.layers.push(l); this.layers.sort((a, b) => (a.z || 0) - (b.z || 0)); this.need(); return this; }
    removeLayer(id) { const i = this.layers.findIndex((l) => l.id === id); if (i >= 0) { this.layers.splice(i, 1); this.need(); } return this; }
    addGL(l) {
      this.removeGL(l.id); const top = (l.z || 0) > 0; if (top && !this.L2) { const mk = (ref) => { const c = document.createElement('canvas'); c.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;display:block;pointer-events:none'; ref.after(c); return c; }; this.cvGL2 = mk(this.cv); this.cvTop = mk(this.cvGL2); this.cvTop.width = this.cv.width; this.cvTop.height = this.cv.height; this.gTop = this.cvTop.getContext('2d'); const g = this.cvGL2.getContext('webgl2', { antialias: false, alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: /still|dbg/.test(location.search + location.hash) }); this.L2 = { g, cv: this.cvGL2, reset: Light.prototype.reset }; this.sizeGL(); }
      const g = top ? this.L2.g : this.light.g; if (!g) return this; try { if (l.init) l.init(g, this); } catch (e) { console.error('GL layer ' + l.id, e); return this; } (top ? this.L2 : this.light).reset(); this.gls.push(l); this.gls.sort((a, b) => (a.z || 0) - (b.z || 0)); this.need(); return this;
    }
    removeGL(id) { const i = this.gls.findIndex((l) => l.id === id); if (i >= 0) { const l = this.gls[i]; this.gls.splice(i, 1); try { if (l.dispose) l.dispose((l.z || 0) > 0 ? this.L2.g : this.light.g); } catch (e) { console.error(e); } this.need(); } return this; }
    /** a price tag on the axis, for this frame only: { p, text, tone, fill } */
    tag(o) { this.tags.push(o); }
    /** point at one candle (a bar from ch.bars()) or null */
    mark(b) { this.marked = b ? { t: b.t, w: this.tf * 60 } : null; this.need(); return this; }
    on(n, f) { (this.ev[n] = this.ev[n] || []).push(f); return this; }
    off(n, f) { this.ev[n] = (this.ev[n] || []).filter((x) => x !== f); return this; }
    emit(n, e) { if (this.opts.cross && (n === 'hover' || n === 'hold')) { const c = e && e.on !== false && e.x != null ? e : null; if (c || this.cross) { this.cross = c; this.need(); } } for (const f of (this.ev[n] || []).slice()) try { f(e); } catch (x) { console.error(x); } }
    need() { if (!this.raf && !this.off_) this.raf = requestAnimationFrame((ms) => this.render(ms)); }

    // -- one picture
    render(ms) {
      if (this.raf) { cancelAnimationFrame(this.raf); this.raf = 0; } if (!this.day || document.hidden && !this.still) { this.ms = 0; return; } ms = ms || performance.now(); const raw = this.ms ? (ms - this.ms) / 1000 : 1 / 60, dt = this.still ? 1 : clamp(raw, .001, .05); this.ms = ms; this.busy = false; this.frameNo++; this.dt = dt;
      this.camera(dt); const st = this.day.at(this.T), v = this.view, w = this.tf * 60, B = this.bars(), vis = this.vis; vis.length = 0; let i = B.length - 1; while (i >= 0 && B[i].t >= v.t1) i--; let j = i; while (j >= 0 && B[j].t + w > v.t0) j--; for (let k = j + 1; k <= i; k++) vis.push(B[k]); this.st = st; this.tags.length = 0; this.labels.begin(); this.occupy();
      if (!this.still && raw < .5) this.adapt(raw);                                /* before the light is drawn: a new size wipes the canvas, and wiped after drawing it was one black frame */
      this.glPass(dt); const g = this.g; g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); g.clearRect(0, 0, this.W, this.H); if (this.gTop !== g) { this.gTop.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); this.gTop.clearRect(0, 0, this.W, this.H); } g.textBaseline = 'middle'; g.lineJoin = 'round';
      this.under(g); this.run(g, dt, -1); if (this.opts.candles) this.candles(g); this.run(g, dt, 1); if (this.opts.now) this.nowMark(g); this.drawMark(g, dt);
      const T = this.gTop; if (this.opts.axis) { const f = font(13, 700), q = this.priceTag(), w = Math.max(44, this.labels.width(q, f) + 12), y = clamp(this.y(this.last), this.plot.y + 10, this.plot.y + this.plot.h - 10); this.labels.block(this.W - w - 5, y - 13, w + 5, 26); } this.labels.draw(T, dt); if (this.opts.axis) { this.axis(T); this.clock(T); } if (this.opts.cross) this.drawCross(T);
      if (this.busy && !this.still) this.need(); else this.ms = 0;
    }
    run(g, dt, side) { const P = this.plot; for (const l of this.layers) { if ((l.z || 0) < 0 !== side < 0) continue; g.save(); if (l.clip !== false) { g.beginPath(); g.rect(P.x, P.y, P.w, P.h); g.clip(); } try { if (l.draw(g, this, dt) === true) this.busy = true; } catch (e) { if (!l.bad) { l.bad = 1; console.error('layer ' + l.id, e); } } g.restore(); g.globalAlpha = 1; } }
    occupy() { const T = this.occT, B = this.occB, n = this.occN; T.fill(1e6); B.fill(-1e6); if (!this.opts.candles) return; const bw = this.bw; for (const b of this.vis) { const x = this.x(b.t), a = Math.max(0, Math.floor(x)), e = Math.min(n - 1, Math.ceil(x + this.slotW(b))), y0 = this.y(b.h) - 4, y1 = this.y(b.l) + 4; for (let i = a; i <= e; i++) { if (y0 < T[i]) T[i] = y0; if (y1 > B[i]) B[i] = y1; } } }
    glPass(dt) {
      const L = this.light, g = L.g; if (!g || L.lost) return; const P = this.plot, v = this.view, D = this.day, d = this.gdpr, st = this.st; L.reset(); g.clearColor(0, 0, 0, 1); g.clear(g.COLOR_BUFFER_BIT);
      const ez = (k, to) => { const f = this.fade; if (this.still) f[k] = to; else if (Math.abs(f[k] - to) > .004) { f[k] = mix(f[k], to, 1 - Math.exp(-dt * 7)); this.busy = true; } else f[k] = to; return f[k]; }, heat = ez('heat', this.opts.heat ? 1 : 0), rays = ez('rays', this.opts.rays ? this.rayDim : 0), cd = ez('candles', this.opts.candles && this.opts.glow ? 1 : 0);
      const n = st.n ? (D.bars[st.n - 1].t - D.t0) / 300 + 1 : 0, s = clamp(n - 1, 0, D.slots - 1); if (heat > .003 && n > 0) {
        const p = L.wall, u = p.u; g.useProgram(p.p); g.bindVertexArray(L.vao0); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, L.ta); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, L.tb); g.uniform1i(u.A, 0); g.uniform1i(u.B, 1);
        const f = st.form ? clamp((this.T - st.form.t) / 300, 0, 1) : 1, k = Math.min(1, f * 5), pk = mix(L.peak[Math.max(0, s - 1)], L.peak[s], k) / 1000; let cp = 0; for (let i = Math.max(0, s - 23); i <= s; i++) cp = Math.max(cp, L.cp[i]); this.cpk = this.still || !this.cpk ? cp : mix(this.cpk, cp, 1 - Math.exp(-dt * 3));
        g.uniform4f(u.box, P.x * d, P.y * d, (P.x + P.w) * d, (P.y + P.h) * d); g.uniform4f(u.view, (v.t0 - D.t0) / 300, (v.t1 - v.t0) / 300 / (P.w * d), (v.p0 - D.k0) / M.BK, (v.p1 - v.p0) / M.BK / (P.h * d)); g.uniform2f(u.size, L.N, L.S); g.uniform1f(u.H, this.cvGL.height); g.uniform1f(u.now, n); g.uniform1f(u.tnow, (this.now - D.t0) / 300); g.uniform1f(u.peak, Math.max(pk, .02)); g.uniform1f(u.cpeak, Math.max(this.cpk / 1000, .02)); g.uniform1f(u.ray, Math.max(20, this.x(v.t1) - this.x(this.now)) * .94 * rays); g.uniform1f(u.dim, heat * (this.heatDim == null ? 1 : this.heatDim)); g.uniform1f(u.dpr, d); g.uniform1f(u.flash, 0); g.drawArrays(g.TRIANGLES, 0, 3); }
      for (const l of this.gls) if ((l.z || 0) < 0) this.oneGL(l, L, dt);
      if (cd > .003) { // every candle gives light: the more it traded for its time of day, the brighter
        let m = 0; const bw = this.bw, wd = this.bodyW(), buf = L.buf, V = this.vis; let ref = 0, k = 0; for (const b of V) ref = Math.max(ref, mnq(b)); ref = ref || 1; for (let i = Math.max(0, V.length - 580); i < V.length; i++) { const b = V[i], up = b.c >= b.o, x = this.cx(b), a = this.y(Math.max(b.o, b.c)), e = this.y(Math.min(b.o, b.c)), hi = this.y(b.h), lo = this.y(b.l), q = Math.sqrt(mnq(b) / ref) * (b.forming ? 1.15 : 1), al = (.22 + .95 * q) * cd * (this.glowAt ? this.glowAt(b) : 1); if (x < P.x - 60 || x > P.x + P.w + 60) continue;
          const c0 = up ? .20 : 1, c1 = up ? .66 : .30, c2 = up ? 1 : .20; buf.set([x, (a + e) / 2, Math.max(this.cw(b, wd) / 2, .8), Math.max((e - a) / 2, .8), c0, c1, c2, al * .60, x, (hi + lo) / 2, .7, Math.max((lo - hi) / 2, .8), c0, c1, c2, al * .55], k); k += 16; m += 2; }
        if (m) { const p = L.glow; g.useProgram(p.p); g.bindVertexArray(L.vao1); g.bindBuffer(g.ARRAY_BUFFER, L.vb); g.bufferSubData(g.ARRAY_BUFFER, 0, buf, 0, k); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); g.enable(g.SCISSOR_TEST); g.scissor(P.x * d, this.cvGL.height - (P.y + P.h) * d, P.w * d, P.h * d); g.uniform2f(p.u.R, this.cvGL.width, this.cvGL.height); g.uniform1f(p.u.dpr, d); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, m); L.reset(); } }
      if (this.L2) { const g2 = this.L2.g; this.L2.reset(); g2.clearColor(0, 0, 0, 0); g2.clear(g2.COLOR_BUFFER_BIT); for (const l of this.gls) if ((l.z || 0) > 0) this.oneGL(l, this.L2, dt); }
    }
    oneGL(l, L, dt) { try { if (l.draw(L.g, this, dt) === true) this.busy = true; } catch (e) { if (!l.bad) { l.bad = 1; console.error('GL layer ' + l.id, e); } } L.reset(); }
    bodyW() { const w = this.bw; return w < 3 ? 1 : clamp(Math.round(w * .62), 1.5, 17); }
    /** how much of its slot a candle fills, its middle and its body width. ch.grow = true (a mode's wish): the running candle ends at now and grows with time, nothing of it stands right of now */
    slotW(b) { return b.forming && this.grow ? clamp(this.x(this.now) - this.x(b.t), 1, this.bw) : this.bw; }
    cx(b) { return this.x(b.t) + this.slotW(b) / 2; }
    cw(b, w) { return b.forming && this.grow ? Math.min(w, Math.max(1.5, this.slotW(b) * .7)) : w; }

    under(g) {
      const P = this.plot, D = this.day; if (!this.opts.grid) return; const st = this.stepT(), x1 = Math.min(P.x + P.w, this.x(this.now)); g.fillStyle = 'rgba(170,205,245,.055)'; for (let t = Math.ceil(this.view.t0 / st) * st; ; t += st) { const x = this.x(t); if (x > x1) break; if (x >= P.x) g.fillRect(Math.round(x), P.y, 1, P.h); }
      const ps = this.stepP(); g.fillStyle = 'rgba(170,205,245,.045)'; for (let p = Math.ceil(this.view.p0 / ps) * ps; p <= this.view.p1; p += ps) g.fillRect(P.x, Math.round(this.y(p)), P.w, 1);
      if (this.opts.sessions) for (const [n, h, e] of M.SESSIONS) { const a = D.d0 + h * 3600, x = this.x(a), xe = this.x(D.d0 + e * 3600); if (a > this.T || xe < P.x + 4) continue; if (x > P.x + 2 && x < P.x + P.w) { const q = g.createLinearGradient(0, P.y, 0, P.y + P.h); q.addColorStop(0, 'rgba(190,222,255,.34)'); q.addColorStop(.35, 'rgba(190,222,255,.06)'); q.addColorStop(1, 'rgba(190,222,255,.20)'); g.fillStyle = q; g.fillRect(Math.round(x), P.y, 1, P.h); }
        const sn = n === 'Asia' ? 'Asia hours' : n === 'London' ? 'London hours' : 'New York hours'; if (Math.min(xe, P.x + P.w) - Math.max(x, P.x) < this.labels.width(sn, font(13, 500)) + 10) continue;
        this.labels.put({ id: 'ses' + n, x: Math.max(P.x + 4, x + 3), y: P.y + 12, mid: true, text: sn, tone: 'dim', pri: 1, plate: false }); }
    }
    stepT() { const px = this.plot.w / (this.view.t1 - this.view.t0); return [300, 600, 900, 1800, 3600, 7200, 10800, 14400, 21600].find((q) => q * px >= (this.big ? 84 : 66)) || 21600; }
    stepP() { return nice((this.big ? 62 : 54) / (this.plot.h / (this.view.p1 - this.view.p0))); }
    candles(g) {
      const P = this.plot, V = this.vis, w0 = this.bodyW(), wick = w0 >= 5 ? 1.5 : 1, thin = w0 < 3; g.save(); g.beginPath(); g.rect(P.x, P.y, P.w, P.h); g.clip();
      const al = this.candleAt;
      if (!thin) { g.fillStyle = 'rgba(0,3,9,.62)'; for (const b of V) { const x = this.cx(b), w = this.cw(b, w0), a = this.y(Math.max(b.o, b.c)), e = this.y(Math.min(b.o, b.c)); g.fillRect(x - w / 2 - 1.2, a - 1.2, w + 2.4, Math.max(1, e - a) + 2.4); } }
      for (const up of [true, false]) { const col = up ? '#b9ebff' : '#ff8674', edge = up ? '#effbff' : '#ffc9bf'; for (const b of V) { if (b.c >= b.o !== up) continue; const x = this.cx(b), w = this.cw(b, w0), a = this.y(Math.max(b.o, b.c)), e = Math.max(a + 1, this.y(Math.min(b.o, b.c))), hi = this.y(b.h), lo = this.y(b.l); if (al) g.globalAlpha = al(b); g.fillStyle = col; if (hi < a) g.fillRect(x - wick / 2, hi, wick, a - hi); if (lo > e) g.fillRect(x - wick / 2, e, wick, lo - e); g.fillRect(x - w / 2, a, w, e - a); if (w >= 5) { g.fillStyle = edge; g.fillRect(x - w / 2, a, 1, e - a); g.fillRect(x - w / 2, up ? a : e - 1, w, 1); } } } g.globalAlpha = 1; g.restore();
    }
    nowMark(g) {
      const P = this.plot, x = this.x(this.now), y = this.y(this.last); if (x < P.x || x > P.x + P.w || y < P.y || y > P.y + P.h) return; g.strokeStyle = 'rgba(236,247,255,.62)'; g.lineWidth = 1; g.setLineDash([1.5, 4]); g.beginPath(); g.moveTo(x + 4, Math.round(y) + .5); g.lineTo(P.x + P.w, Math.round(y) + .5); g.stroke(); g.setLineDash([]);
      const q = g.createRadialGradient(x, y, 0, x, y, 13); q.addColorStop(0, 'rgba(255,255,255,.85)'); q.addColorStop(.25, 'rgba(200,236,255,.34)'); q.addColorStop(1, 'rgba(160,220,255,0)'); g.fillStyle = q; g.fillRect(x - 13, y - 13, 26, 26); g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y, 2.6, 0, 7); g.fill();
    }
    drawMark(g, dt) {
      const k = this._m, on = this.marked; if (on) { k.t = k.t == null || k.a < .05 || this.still ? on.t : mix(k.t, on.t, 1 - Math.exp(-dt * 12)); k.w = on.w; if (Math.abs(k.t - on.t) > 1) this.busy = true; else k.t = on.t; } const to = on ? 1 : 0; k.a = this.still ? to : mix(k.a, to, 1 - Math.exp(-dt * 9)); if (Math.abs(k.a - to) > .01) this.busy = true; else k.a = to; if (k.a < .02) return;
      const b = on && this.vis.find((q) => q.t === on.t), P = this.plot, bw = k.w / (this.view.t1 - this.view.t0) * P.w, x = this.x(k.t); if (x + bw < P.x || x > P.x + P.w) return; const pad = Math.max(3, (12 - bw) / 2), x0 = x - pad, w = bw + pad * 2; g.save(); g.beginPath(); g.rect(P.x, P.y, P.w, P.h); g.clip(); g.globalAlpha = k.a; const q = g.createLinearGradient(0, P.y, 0, P.y + P.h); q.addColorStop(0, 'rgba(190,230,255,0)'); q.addColorStop(.5, 'rgba(190,230,255,.11)'); q.addColorStop(1, 'rgba(190,230,255,0)'); g.fillStyle = q; g.fillRect(x0, P.y, w, P.h);
      if (b) { const a = this.y(b.h) - 7, e = this.y(b.l) + 7, c = Math.min(6, w / 2 - 1); g.strokeStyle = '#fff'; g.lineWidth = 1.5; g.beginPath(); for (const [px, sx] of [[x0, 1], [x0 + w, -1]]) for (const [py, sy] of [[a, 1], [e, -1]]) { g.moveTo(px + sx * c, py); g.lineTo(px, py); g.lineTo(px, py + sy * c); } g.stroke(); } g.restore();
    }
    /** Frames too slow: try the light at half sharpness, then give back as much as still runs smoothly.
        A steady 30 a second even at half sharpness is the screen itself (an iPhone in Low Power Mode), so full sharpness comes back for good. */
    adapt(raw) {
      const at = this.qs || 0; if (at === 9) return; this.slow = (this.slow || 0) * .94 + raw; this.qn = (this.qn || 0) + 1; if (this.qn < 50) return;
      const f = this.slow * 60 / (1 - Math.pow(.94, this.qn)), smooth = f < 21, set = (q, stage) => { this.slow = 0; this.qn = 0; this.qs = stage; if (q !== this.q) { this.q = q; this.sizeGL(); } };
      if (at === 0) { if (f > 27) set(.5, 1); } else if (at === 1) { if (smooth) set(.75, 2); else set(Math.abs(f - 33.4) < 2.5 ? 1 : .5, 9); } else if (at === 2) { if (smooth) set(1, 3); else set(.5, 9); } else if (smooth) { this.qt = (this.qt || 0) + 1; set(1, this.qt < 3 ? 0 : 9); } else set(.75, 9);
    }
    /** opts.cross = true: hair lines with exact price and time under the mouse or a held finger (this.cross = {x, y, t, p}) */
    drawCross(g) {
      const c = this.cross, P = this.plot; if (!c || c.x < P.x || c.x > P.x + P.w || c.y < P.y || c.y > P.y + P.h) return; const w = this.tf * 60, b = this.barAt(c.t), x = Math.round(b ? this.x(b.t) + this.bw / 2 : c.x) + .5, y = Math.round(c.y) + .5, yb = P.y + P.h + (this.strip || 0); g.strokeStyle = 'rgba(206,234,255,.55)'; g.lineWidth = 1; g.setLineDash([2, 4]); g.beginPath(); g.moveTo(x, P.y); g.lineTo(x, yb); g.moveTo(P.x, y); g.lineTo(P.x + P.w, y); g.stroke(); g.setLineDash([]);
      const f = font(13, 650), s = f2(Math.round(c.p * 4) / 4), sw = this.labels.width(s, f) + 12, t = M.hm(b ? b.t : Math.floor(c.t / 60) * 60, true), tw = this.labels.width(t, f) + 14, tx = clamp(x - tw / 2, P.x + 2, P.x + P.w - tw); g.font = f; g.textBaseline = 'middle'; g.fillStyle = '#0b2a40'; g.strokeStyle = 'rgba(166,225,255,.9)'; g.beginPath(); g.roundRect(this.W - sw - 2, clamp(y - 11, P.y, P.y + P.h - 22), sw, 22, 6); g.fill(); g.stroke(); g.beginPath(); g.roundRect(tx, yb + 2, tw, 21, 6); g.fill(); g.stroke(); g.fillStyle = '#effaff'; g.textAlign = 'right'; g.fillText(s, this.W - 8, clamp(y - 11, P.y, P.y + P.h - 22) + 11.5); g.textAlign = 'center'; g.fillText(t, tx + tw / 2, yb + 13); g.textAlign = 'left';
    }
    priceTag() { const p = Math.round(this.last * 4) / 4; return this.big ? f2(p) : f2(p).replace(/\.00$/, ''); }
    axis(g) {
      const P = this.plot, X = P.x + P.w, used = [], ps = this.stepP(), px = Math.round(this.last * 4) / 4, right = this.W - 6; g.textAlign = 'right'; g.textBaseline = 'middle'; const y0 = clamp(this.y(px), P.y + 10, P.y + P.h - 10); used.push(y0);
      const T = this.tags.slice().sort((a, b) => (b.pri || 0) - (a.pri || 0)); for (const t of T) { let y = this.y(t.p); if (y < P.y - 2 || y > P.y + P.h + 2) continue; const y1 = y, hit = (q) => used.some((u) => Math.abs(u - q) < 20); for (let d = 1; hit(y) && d < 48; d++) y = !hit(y1 + d) ? y1 + d : !hit(y1 - d) ? y1 - d : y; if (hit(y) || y < P.y + 8 || y > P.y + P.h - 8) continue; used.push(y); g.font = font(13, 600); const s = t.text || f0(t.p), w = Math.min(this.W - X - 3, this.labels.width(s, font(13, 600)) + 11), c = TONE[t.tone] || t.tone || C.ink;
        g.fillStyle = '#02060c'; g.beginPath(); g.roundRect(this.W - w - 2, y - 9.5, w, 19, 5); g.fill(); g.strokeStyle = c; g.globalAlpha = .75; g.lineWidth = 1; g.beginPath(); g.roundRect(this.W - w - 1.5, y - 9, w - 1, 18, 5); g.stroke(); g.globalAlpha = 1; g.fillStyle = c; g.fillText(s, this.W - 7.5, y + .5); }
      g.font = font(13, 500); for (let p = Math.ceil(this.view.p0 / ps) * ps; p <= this.view.p1; p += ps) { const y = this.y(p); if (y < P.y + 9 || y > P.y + P.h - 7 || used.some((u) => Math.abs(u - y) < 19)) continue; g.fillStyle = 'rgba(170,205,245,.35)'; g.fillRect(X, Math.round(y), 4, 1); g.fillStyle = C.dim; g.fillText(f0(p), right, y + .5); }
      const s = this.big ? f2(px) : f2(px).replace(/\.00$/, ''), f = font(13, 700), w = Math.max(44, this.labels.width(s, f) + 12); g.font = f; g.fillStyle = '#f3faff'; g.beginPath(); g.roundRect(this.W - w - 2, y0 - 11, w, 22, 6); g.fill(); g.fillStyle = '#02060c'; g.fillText(s, this.W - 8, y0 + .5); g.textAlign = 'left';
    }
    clock(g) { const P = this.plot, yb = P.y + P.h + (this.strip || 0), y = yb + 13, st = this.stepT(), cr = this.opts.cross && this.cross, cb = cr && this.barAt(cr.t), cx = cr ? cb ? this.x(cb.t) + this.bw / 2 : cr.x : -1e4; g.font = font(13, 500); g.textAlign = 'center'; for (let t = Math.ceil(this.view.t0 / st) * st; ; t += st) { const x = this.x(t); if (x > P.x + P.w - 4) break; const s = M.hm(t, t % 3600 === 0).replace(':00', ''), w = this.labels.width(s, font(13, 500)) / 2; if (x - w < P.x + 2 || Math.abs(x - cx) < w + 44) continue; g.fillStyle = 'rgba(170,205,245,.35)'; g.fillRect(Math.round(x), yb + 1, 1, 4); g.fillStyle = t > this.T ? '#71849c' : C.dim; g.fillText(s, x, y); } g.textAlign = 'left'; }

    // -- fingers: drag = move, pinch = zoom, tap, double tap = back to now, press and hold = read
    hands() {
      const h = this.host, pts = new Map(); let g0 = null, moved = 0, held = false, timer = 0, tapMs = 0; const at = (e) => { const r = h.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }, info = (q) => { const t = this.tAt(q[0]), p = this.pAt(clamp(q[1], this.plot.y, this.plot.y + this.plot.h)); return { t, p, bar: this.barAt(t), x: q[0], y: q[1] }; };
      const free = () => { if (this.follows || this.anim) { this.follows = false; this.anim = null; this.autoP = true; this.away(true); this.emit('free', {}); } }, bound = () => { const v = this.view, s = v.t1 - v.t0, D = this.day, lo = D.t0 - s * .3, hi = this.now + s * .8; if (v.t0 < lo) { v.t0 = lo; v.t1 = lo + s; } if (v.t1 > hi) { v.t1 = hi; v.t0 = hi - s; } };
      const zoom = (k, x, t) => { const P = this.plot, s = clamp((this.view.t1 - this.view.t0) / k, this.tf * 60 * 8, 86400 * 1.05), f = (x - P.x) / P.w; this.view.t0 = t - f * s; this.view.t1 = this.view.t0 + s; bound(); this.need(); }, grab = () => { const [a, b] = [...pts.values()], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; g0 = { two: true, d: Math.max(24, Math.hypot(a[0] - b[0], a[1] - b[1])), s: this.view.t1 - this.view.t0, t: this.tAt(m[0]) }; };
      h.addEventListener('pointerdown', (e) => { if (e.target.closest('button,a,[data-hand]')) return; try { h.setPointerCapture(e.pointerId); } catch (x) { } const q = at(e); pts.set(e.pointerId, q); clearTimeout(timer); if (pts.size === 1) { moved = 0; held = false; g0 = { q, t0: this.view.t0, t1: this.view.t1 }; timer = setTimeout(() => { if (moved < 8 && pts.size === 1) { held = true; this.emit('hold', Object.assign(info(q), { on: true })); } }, 260); } else if (pts.size === 2) { if (held) { held = false; this.emit('hold', { on: false }); } grab(); } });
      h.addEventListener('pointermove', (e) => { const q = at(e); if (!pts.has(e.pointerId)) { if (e.pointerType === 'mouse') this.emit('hover', info(q)); return; } pts.set(e.pointerId, q); if (!g0) return; if (g0.two) { if (pts.size < 2) return; free(); const [a, b] = [...pts.values()], d = Math.max(24, Math.hypot(a[0] - b[0], a[1] - b[1])); this.view.t1 = this.view.t0 + g0.s; zoom(d / g0.d, (a[0] + b[0]) / 2, g0.t); moved = 99; return; }
        moved = Math.max(moved, Math.hypot(q[0] - g0.q[0], q[1] - g0.q[1])); if (held) { this.emit('hold', Object.assign(info(q), { on: true })); return; } if (moved < 8) return; clearTimeout(timer); free(); const s = g0.t1 - g0.t0, dt = (q[0] - g0.q[0]) / this.plot.w * s; this.view.t0 = g0.t0 - dt; this.view.t1 = g0.t1 - dt; bound(); this.need(); });
      const up = (e) => { if (!pts.delete(e.pointerId)) return; clearTimeout(timer); if (held) { held = false; this.emit('hold', { on: false }); } else if (moved < 8 && e.type === 'pointerup') { const now = e.timeStamp; if (now - tapMs < 300) { tapMs = 0; this.emit('double', info(at(e))); this.follow(true); this.emit('back', {}); } else { tapMs = now; this.emit('tap', info(at(e))); } } g0 = null; if (pts.size === 1) { g0 = { q: [...pts.values()][0], t0: this.view.t0, t1: this.view.t1 }; moved = 99; } };
      h.addEventListener('pointerup', up); h.addEventListener('pointercancel', up); h.addEventListener('pointerleave', () => this.emit('hover', null));
      h.addEventListener('wheel', (e) => { e.preventDefault(); free(); const q = at(e); if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { const d = e.deltaX / this.plot.w * (this.view.t1 - this.view.t0); this.view.t0 += d; this.view.t1 += d; bound(); this.need(); } else zoom(Math.exp(-e.deltaY * .0016), q[0], this.tAt(q[0])); }, { passive: false });
      document.addEventListener('visibilitychange', () => { this.ms = 0; if (!document.hidden) this.need(); });
    }
  }
  Object.assign(MixChart, { C, TONE, FONT, font, smooth, nice, mnq }); root.MixChart = MixChart;
})(window);
