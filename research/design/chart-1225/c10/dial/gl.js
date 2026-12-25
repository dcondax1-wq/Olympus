/* Day dial, part 2: light. Raw WebGL2. Everything is given in dial coordinates (x along the ring, y outward, CSS px at the time ring)
   and bent on the graphics chip: curvature 1/R = the dial, 0 = the flat chart. */
(function (G) {
  'use strict';
  const BEND = `uniform vec2 uRes,uOrg;uniform float uK;
  float snc(float a){return abs(a)<1e-3?1.-a*a/6.:sin(a)/a;}
  vec2 bend(vec2 p){float t=p.x*uK,h=t*.5;return uOrg+vec2(p.y*sin(t)+p.x*snc(t),-(p.y*cos(t)-p.x*sin(h)*snc(h)));}
  vec4 clip(vec2 s){return vec4(s.x/uRes.x*2.-1.,1.-s.y/uRes.y*2.,0.,1.);}`;
  /* kind 0: box x0,y0,x1,y1 in dial coordinates (follows the curve); 1: straight segment between two dial points */
  const VS = `#version 300 es
  precision highp float;${BEND}
  layout(location=0)in vec2 q;layout(location=1)in vec4 a;layout(location=2)in vec4 col;layout(location=3)in vec4 m; // m: kind, width or radius, glow px, dash
  out vec2 vP;out vec2 vH;out vec4 vC;out vec3 vM;
  void main(){vC=col;float pad=m.z+1.;
    if(m.x<.5){vec2 c=(a.xy+a.zw)*.5,h=abs(a.zw-a.xy)*.5;float s=1.+c.y*uK;s=max(s,.05);vec2 hp=vec2(h.x*s,h.y);vec2 e=hp+pad;vec2 o=q*e;vP=o;vH=hp;vM=vec3(min(m.y,min(hp.x,hp.y)),m.z,m.w);
      gl_Position=clip(bend(c+vec2(o.x/s,o.y)));}
    else{vec2 A=bend(a.xy),B=bend(a.zw),d=B-A;float L=max(length(d),1e-4);d/=L;vec2 n=vec2(-d.y,d.x);vec2 h=vec2(L*.5+m.y,m.y);vec2 o=q*(h+pad);vP=o;vH=h;vM=vec3(m.y,m.z,m.w);
      gl_Position=clip((A+B)*.5+d*o.x+n*o.y);}}`;
  const FS = `#version 300 es
  precision highp float;in vec2 vP;in vec2 vH;in vec4 vC;in vec3 vM;out vec4 o;uniform float uPx;
  void main(){vec2 d=abs(vP)-vH+vM.x;float s=length(max(d,0.))+min(max(d.x,d.y),0.)-vM.x;
    float cov=clamp(.5-s/uPx,0.,1.);cov*=min(1.,min(vH.x,vH.y)*2./uPx);
    if(vM.z>0.){float u=mod(vP.x+vH.x,vM.z);cov*=smoothstep(0.,.6,u)*(1.-smoothstep(vM.z*.55,vM.z*.55+.6,u));}
    float g=vM.y>0.?exp(-max(s,0.)*3.2/vM.y)*.42*step(s,vM.y+1.):0.;
    float al=vC.a*max(cov,g);o=vec4(vC.rgb*vC.a*(cov+g*(1.-cov)),al*cov);}`;
  /* the plate: volume by price as engraved rings of light, the lit past, brushed metal so faint it is felt more than seen */
  const PV = `#version 300 es
  layout(location=0)in vec2 q;void main(){gl_Position=vec4(q,0.,1.);}`;
  const PF = `#version 300 es
  precision highp float;uniform vec2 uRes,uOrg;uniform float uK,uDpr,uT,uFlat,uLean;uniform vec4 uBand;uniform vec4 uY;uniform vec4 uX;uniform vec4 uV;uniform sampler2D uProf;out vec4 o; // uBand: price y0,y1, plate y0,y1; uY: tex map; uX: x0,x1,now; uV: value lo,hi, most, on
  float h2(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
  void main(){vec2 s=vec2(gl_FragCoord.x,uRes.y*uDpr-gl_FragCoord.y)/uDpr-uOrg;float x,y,th=0.;
    if(uK>1e-6){float R=1./uK;vec2 c=s-vec2(0.,R);float r=length(c);y=r-R;th=atan(c.x,-c.y);float P=6.2831853;float mid=(uX.x+uX.y)*.5*uK;th=th+P*floor((mid-th)/P+.5);x=th*R;}
    else{x=s.x;y=-s.y;}
    vec3 col=vec3(.012,.016,.026);
    float in1=smoothstep(uX.x-1.,uX.x+1.,x)*(1.-smoothstep(uX.y-1.,uX.y+1.,x));
    float past=1.-smoothstep(uX.z-1.,uX.z+1.,x);
    float plate=smoothstep(uBand.w+1.,uBand.w-1.,y);
    // brushed sheen: two soft lobes that turn with the light
    float a=atan(s.x,-(s.y-(uK>1e-6?1./uK:0.)));float sh=pow(abs(cos(a*1.-uLean)),14.)+.55*pow(abs(cos(a+.95-uLean)),22.);
    float gr=h2(vec2(floor(a*900.),1.))*.5+h2(vec2(floor(a*331.),2.))*.5;
    float dial=1.-uFlat;
    col+=dial*plate*(vec3(.008,.012,.02)+vec3(.05,.062,.085)*sh*(.55+.45*gr)*smoothstep(uBand.z-40.,uBand.w,y));
    // engraved volume
    float py=(y-uBand.x)/(uBand.y-uBand.x);
    if(py>=0.&&py<=1.){float v=texture(uProf,vec2(uY.x+py*uY.y,.5)).r;float e=smoothstep(0.,.02,py)*smoothstep(1.,.98,py);
      float va=smoothstep(uV.x-.7,uV.x+.7,y)*(1.-smoothstep(uV.y-.7,uV.y+.7,y));
      float inn=in1*mix(.33,1.,past);
      col+=e*inn*(vec3(.12,.24,.42)*pow(v,1.35)*mix(.62,.5,uFlat)+vec3(.014,.02,.034)*va);}
    col+=(h2(gl_FragCoord.xy)-.5)*.007;
    o=vec4(col,1.);}`;
  function prog(gl, v, f) {
    const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS) && !gl.isContextLost()) throw Error(gl.getShaderInfoLog(x)); gl.attachShader(p, x); }
    gl.linkProgram(p); const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0; for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u };
  }
  const FL = 12;
  class List { constructor() { this.a = new Float32Array(FL * 1024); this.n = 0; }
    add(x0, y0, x1, y1, c, al, kind, w, glow, dash) { if (this.n * FL + FL > this.a.length) { const b = new Float32Array(this.a.length * 2); b.set(this.a); this.a = b; } const i = this.n++ * FL, a = this.a; a[i] = x0; a[i + 1] = y0; a[i + 2] = x1; a[i + 3] = y1; a[i + 4] = c[0]; a[i + 5] = c[1]; a[i + 6] = c[2]; a[i + 7] = al; a[i + 8] = kind; a[i + 9] = w; a[i + 10] = glow || 0; a[i + 11] = dash || 0; } }
  class Light {
    constructor(cv) { this.cv = cv; this.short = new List(); this.long = new List(); this._init(); cv.addEventListener('webglcontextlost', e => { e.preventDefault(); this.lost = true; }); cv.addEventListener('webglcontextrestored', () => { this._init(); this.lost = false; this.onback && this.onback(); }); }
    _init() {
      const gl = this.gl = this.cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!gl) throw Error('no WebGL2');
      this.A = prog(gl, VS, FS); this.P = prog(gl, PV, PF); this.buf = gl.createBuffer(); this.vs = this._strip(1); this.vl = this._strip(180);
      this.vq = gl.createVertexArray(); gl.bindVertexArray(this.vq); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      this.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.tex); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    }
    _strip(n) {
      const gl = this.gl, v = gl.createVertexArray(), d = new Float32Array((n + 1) * 4); for (let i = 0; i <= n; i++) { const x = i / n * 2 - 1; d.set([x, -1, x, 1], i * 4); }
      gl.bindVertexArray(v); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      const ib = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, ib); for (let k = 0; k < 3; k++) { gl.enableVertexAttribArray(k + 1); gl.vertexAttribPointer(k + 1, 4, gl.FLOAT, false, FL * 4, k * 16); gl.vertexAttribDivisor(k + 1, 1); } gl.bindVertexArray(null); return { v, ib, n: (n + 1) * 2 };
    }
    begin() { this.short.n = this.long.n = 0; }
    box(x0, y0, x1, y1, c, al, r, glow, dash) { (Math.abs(x1 - x0) > 14 ? this.long : this.short).add(x0, y0, x1, y1, c, al, 0, r || 0, glow, dash); }
    seg(x0, y0, x1, y1, c, al, w, glow, dash) { this.short.add(x0, y0, x1, y1, c, al, 1, w / 2, glow, dash); }
    size(w, h, dpr) { this.w = w; this.h = h; this.dpr = dpr; const W = Math.round(w * dpr), H = Math.round(h * dpr); if (this.cv.width !== W || this.cv.height !== H) { this.cv.width = W; this.cv.height = H; } }
    draw(V, prof) {
      if (this.lost) return; const gl = this.gl, { A, P } = this; gl.viewport(0, 0, this.cv.width, this.cv.height); gl.disable(gl.BLEND);
      gl.useProgram(P.p); gl.bindVertexArray(this.vq); gl.bindTexture(gl.TEXTURE_2D, this.tex); if (prof) { gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, prof.length, 1, 0, gl.RED, gl.UNSIGNED_BYTE, prof); }
      gl.uniform2f(P.u.uRes, this.w, this.cv.height / this.dpr); gl.uniform2f(P.u.uOrg, V.ox, V.oy); gl.uniform1f(P.u.uK, V.k); gl.uniform1f(P.u.uDpr, this.dpr); gl.uniform1f(P.u.uFlat, V.flat); gl.uniform1f(P.u.uLean, V.lean); gl.uniform4fv(P.u.uBand, V.band); gl.uniform4fv(P.u.uY, V.tex); gl.uniform4fv(P.u.uX, V.xs); gl.uniform4fv(P.u.uV, V.va); gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(A.p); gl.uniform2f(A.u.uRes, this.w, this.cv.height / this.dpr); gl.uniform2f(A.u.uOrg, V.ox, V.oy); gl.uniform1f(A.u.uK, V.k); gl.uniform1f(A.u.uPx, 1 / this.dpr);
      for (const [L, s] of [[this.long, this.vl], [this.short, this.vs]]) { if (!L.n) continue; gl.bindVertexArray(s.v); gl.bindBuffer(gl.ARRAY_BUFFER, s.ib); gl.bufferData(gl.ARRAY_BUFFER, L.a.subarray(0, L.n * FL), gl.DYNAMIC_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, s.n, L.n); }
    }
  }
  G.Light = Light;
  /* the same bend for words and fingers */
  G.bend = (V, x, y) => { const t = x * V.k, h = t / 2, sc = a => Math.abs(a) < 1e-3 ? 1 - a * a / 6 : Math.sin(a) / a; return [V.ox + y * Math.sin(t) + x * sc(t), V.oy - (y * Math.cos(t) - x * Math.sin(h) * sc(h)), t]; };
  G.unbend = (V, sx, sy) => { const u = sx - V.ox, v = sy - V.oy; if (V.k < 1e-6) return [u, -v]; const R = 1 / V.k, r = Math.hypot(u, v - R), P = 2 * Math.PI, mid = (V.xs[0] + V.xs[1]) / 2 * V.k; let t = Math.atan2(u, -(v - R)); t += P * Math.floor((mid - t) / P + .5); return [t * R, r - R]; };
})(window.Dial = window.Dial || {});
