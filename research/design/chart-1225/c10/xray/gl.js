/* The X-ray, part 2: the light table. Draws lists of soft shapes with WebGL2 and develops them like a film (glow, grain, falloff). Knows nothing about markets.
   const T = new XRAY.Table(canvas); T.size(w, h, dpr); T.begin(); T.shell(...) / T.rib(...) / T.box(...) / T.dash(...) / T.glow(...) / T.field(...); T.end(); all in CSS pixels. */
(function (root) {
  'use strict';
  const X = root.XRAY = root.XRAY || {}, F = 16, MAX = 9000;
  const VS = `#version 300 es
layout(location=0) in vec2 q; layout(location=1) in vec4 r; layout(location=2) in vec4 c; layout(location=3) in vec4 p; layout(location=4) in vec4 e;
uniform vec2 u; out vec2 v; flat out vec4 C,P,E; flat out vec2 H;
void main(){ float pad=e.w; H=r.zw; v=q*(r.zw+pad); C=c; P=p; E=e; vec2 s=(r.xy+v)/u*2.-1.; gl_Position=vec4(s.x,-s.y,0.,1.); }`;
  const FS = `#version 300 es
precision highp float; in vec2 v; flat in vec4 C,P,E; flat in vec2 H; out vec4 o; uniform float px;
float box(vec2 p, vec2 b, float r){ vec2 d=abs(p)-b+r; return length(max(d,0.))+min(max(d.x,d.y),0.)-r; }
void main(){ int k=int(E.x+.5); vec3 col=C.rgb; float a=C.a;
 if(k==0){                                                             // a candle: P = xray 0..1, up 1 / down 0, light, radius
  float d=box(v,H,min(P.w,min(H.x,H.y))), m=clamp(.5-d/px,0.,1.); float n=clamp(abs(v.x)/max(H.x,.5),0.,1.), ny=clamp(abs(v.y)/max(H.y,.5),0.,1.);
  float tube=sqrt(max(0.,1.-n*n)), side=v.x/max(H.x,.5);
  float spec=exp(-pow((side+.38)/.17,2.))*.55+exp(-pow((side-.62)/.1,2.))*.14;
  float rim=clamp(1.+d/1.25,0.,1.), wide=smoothstep(1.4,4.,H.x);
  vec3 up=col*(.26+.7*tube)+vec3(.9,.97,1.)*spec*.55*wide+col*rim*.3*wide;
  vec3 dn=mix(col*.92,col*(.14+.16*tube)+col*spec*.25,wide)+col*rim*.95*wide;
  vec3 solid=mix(dn,up,P.y);
  float in1=max(0.,-d), top=.55+.45*abs(side), shell=exp(-in1/.8)*.62*top+exp(-in1/4.)*.17+exp(-in1/16.)*.10;
  vec3 ghost=mix(col,vec3(.9,.96,1.),exp(-in1/.8)*.45)*shell+col*.03+vec3(.8,.9,1.)*exp(-pow((side+.9)/.05,2.))*.12;
  float x=P.x; o=vec4(mix(solid,ghost,x)*P.z*a,mix(1.,.16,x)*a)*m; return; }
 if(k==1){                                                             // a rib of contracts: grows from the spine to its tip. P = side, strength, flag
  float d=box(v,H,min(H.y,H.x)), m=clamp(.5-d/px,0.,1.); float t=clamp((v.x*P.x+H.x)/max(2.*H.x,1.),0.,1.); float y=v.y/max(H.y,.5);
  float bone=.42+.58*sqrt(max(0.,1.-y*y)); float tip=exp(-(1.-t)*2.*H.x/2.2);
  float g=mix(.62,.3,t)+tip*.75; vec3 q=mix(col,vec3(.93,.97,1.),clamp(tip*.35+P.z*.45,0.,1.));
  o=vec4(q*g*bone*P.y*a*(1.+P.z*.5),.35*a)*m; return; }
 if(k==2){ float d=box(v,H,min(P.x,min(H.x,H.y))), m=clamp(.5-d/px,0.,1.); o=vec4(col*a,P.y*a)*m; return; }        // a flat box: P = radius, cover
 if(k==3){ float t=v.x*P.x+v.y*(1.-P.x)+P.z; float s=P.y>0.?smoothstep(.0,.8,min(mod(t,P.y*2.),P.y*2.-mod(t,P.y*2.))-P.y*.5+.4):1.; float d=box(v,H,0.); o=vec4(col*a,0.)*s*clamp(.5-d/px,0.,1.)*mix(1.,smoothstep(1.,.2,abs(v.x)/H.x),P.w); return; }  // a line, dashed
 if(k==4){ float d=length(v/H); o=vec4(col*a*pow(max(0.,1.-d),P.x),0.); return; }                                  // a soft light
 if(k==5){ float f=(v.x+H.x)/(2.*H.x), y=(v.y*P.y+H.y)/(2.*H.y);                                                    // the plan's field: P = kind (0 goal ribs, 1 risk hatch), way, shade
  float s=P.x<.5?abs(fract(v.y/5.)-.5)*2.:abs(fract((v.x+v.y)/6.)-.5)*2.; s=smoothstep(.62,.95,s);
  float fade=smoothstep(0.,.25,f)*(1.-.55*f); o=vec4(col*a*(s*.34+.13+.3*pow(y,3.))*fade*P.z,.12*a*fade); return; }
 if(k==6){ float y=1.-abs(v.x)/H.x, z=1.-pow(abs(v.y)/H.y,6.); o=vec4(col*a*pow(y,P.x)*z,0.); return; }             // the film plate: a column of light
}`;
  const VQ = `#version 300 es
layout(location=0) in vec2 q; out vec2 t; void main(){ t=q*.5+.5; gl_Position=vec4(q,0.,1.); }`;
  const FB = `#version 300 es
precision highp float; in vec2 t; out vec4 o; uniform sampler2D s; uniform vec2 d; uniform float cut;
void main(){ vec3 a=vec3(0.); float w[5]=float[](.204,.180,.124,.066,.028); for(int i=-4;i<=4;i++){ vec3 c=texture(s,t+d*float(i)).rgb; a+=max(c-cut,0.)*w[abs(i)]; } o=vec4(a,1.); }`;
  const FC = `#version 300 es
precision highp float; in vec2 t; out vec4 o; uniform sampler2D s,b1,b2; uniform vec2 u; uniform float glow;
float h(vec2 p){ p=fract(p*vec2(.1031,.11369)); p+=dot(p,p.yx+19.19); return fract((p.x+p.y)*p.x*47.); }
void main(){ vec3 c=texture(s,t).rgb+glow*(texture(b1,t).rgb*.55+texture(b2,t).rgb*.75); vec2 q=t-.5; float g=h(floor(t*u))-.5;
 c=c+vec3(.006,.009,.015)*(1.-dot(q,q)*2.2); c+=g*(.014+.05*sqrt(max(c.g,0.))*.35); c=c/(1.+max(max(c.r,max(c.g,c.b))-.92,0.)); o=vec4(c,1.); }`;
  X.Table = class {
    constructor(cv) {
      const g = this.g = cv.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!g) throw new Error('no WebGL2');
      this.cv = cv; this.d = new Float32Array(MAX * F); this.n = 0; this.glow_ = 1;
      const sh = (t, s) => { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(x)); return x; };
      const pr = (a, b) => { const p = g.createProgram(); g.attachShader(p, sh(g.VERTEX_SHADER, a)); g.attachShader(p, sh(g.FRAGMENT_SHADER, b)); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(p)); return new Proxy({}, { get: (o, k) => k === 'p' ? p : k in o ? o[k] : (o[k] = g.getUniformLocation(p, k)) }); };
      this.ps = pr(VS, FS); this.pb = pr(VQ, FB); this.pc = pr(VQ, FC);
      this.va = g.createVertexArray(); g.bindVertexArray(this.va); const q = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, q); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
      this.vb = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, this.vb); g.bufferData(g.ARRAY_BUFFER, this.d.byteLength, g.DYNAMIC_DRAW);
      for (let i = 0; i < 4; i++) { g.enableVertexAttribArray(i + 1); g.vertexAttribPointer(i + 1, 4, g.FLOAT, false, F * 4, i * 16); g.vertexAttribDivisor(i + 1, 1); }
      this.tex = []; this.w = this.h = 0;
    }
    size(w, h, dpr) {
      const g = this.g, W = Math.round(w * dpr), H = Math.round(h * dpr); if (this.cv.width === W && this.cv.height === H && this.tex.length) return; this.cv.width = W; this.cv.height = H; this.w = w; this.h = h; this.dpr = dpr;
      this.tex.forEach(t => { g.deleteTexture(t.t); g.deleteFramebuffer(t.f); });
      const mk = (a, b) => { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, a, b, 0, g.RGBA, g.UNSIGNED_BYTE, null); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v); const f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0); return { t, f, w: a, h: b }; };
      const s = n => [Math.max(2, W / n | 0), Math.max(2, H / n | 0)]; this.tex = [mk(W, H), mk(...s(3)), mk(...s(3)), mk(...s(9)), mk(...s(9))];
    }
    begin() { this.n = 0; this.cuts = []; }
    /** from here on draw only between two heights (null = everywhere) */
    clip(y0, y1) { this.cuts.push([this.n, y0, y1]); }
    add(k, x, y, w, h, c, a, p0, p1, p2, p3, pad) { if (this.n >= MAX) return; const d = this.d, i = this.n++ * F; d[i] = x; d[i + 1] = y; d[i + 2] = w; d[i + 3] = h; d[i + 4] = c[0]; d[i + 5] = c[1]; d[i + 6] = c[2]; d[i + 7] = a; d[i + 8] = p0; d[i + 9] = p1; d[i + 10] = p2; d[i + 11] = p3; d[i + 12] = k; d[i + 15] = pad; }
    shell(x, y0, y1, hw, c, a, xray, up, light, r) { this.add(0, x, (y0 + y1) / 2, hw, Math.max(.5, Math.abs(y1 - y0) / 2), c, a, xray, up ? 1 : 0, light, r, 1); }
    rib(x0, x1, y, hh, c, a, force, flag) { this.add(1, (x0 + x1) / 2, y, Math.abs(x1 - x0) / 2, hh, c, a, x1 > x0 ? 1 : -1, force, flag || 0, 0, 1); }
    box(x0, y0, x1, y1, c, a, r, cover) { this.add(2, (x0 + x1) / 2, (y0 + y1) / 2, Math.abs(x1 - x0) / 2, Math.abs(y1 - y0) / 2, c, a, r || 0, cover || 0, 0, 0, 1); }
    hline(x0, x1, y, w, c, a, dash, ends) { if (x1 > x0) this.add(3, (x0 + x1) / 2, y, (x1 - x0) / 2, w / 2, c, a, 1, dash || 0, (x0 + x1) / 2, ends || 0, 1); }
    vline(x, y0, y1, w, c, a, dash) { this.add(3, x, (y0 + y1) / 2, w / 2, Math.abs(y1 - y0) / 2, c, a, 0, dash || 0, 0, 0, 1); }
    glow(x, y, rx, ry, c, a, pow) { this.add(4, x, y, rx, ry, c, a, pow || 2, 0, 0, 0, 0); }
    field(x0, y0, x1, y1, c, a, kind, way, shade) { this.add(5, (x0 + x1) / 2, (y0 + y1) / 2, Math.abs(x1 - x0) / 2, Math.max(.5, Math.abs(y1 - y0) / 2), c, a, kind, way, shade == null ? 1 : shade, 0, 0); }
    plate(x, y0, y1, hw, c, a, pow) { this.add(6, x, (y0 + y1) / 2, hw, (y1 - y0) / 2, c, a, pow || 1, 0, 0, 0, 0); }
    end(clip) {
      const g = this.g, T = this.tex; g.bindFramebuffer(g.FRAMEBUFFER, T[0].f); g.viewport(0, 0, T[0].w, T[0].h); g.disable(g.SCISSOR_TEST); g.clearColor(0, 0, 0, 1); g.clear(g.COLOR_BUFFER_BIT);
      g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.useProgram(this.ps.p); g.uniform2f(this.ps.u, this.w, this.h); g.uniform1f(this.ps.px, 1 / this.dpr); g.bindVertexArray(this.va); g.bindBuffer(g.ARRAY_BUFFER, this.vb); g.bufferSubData(g.ARRAY_BUFFER, 0, this.d.subarray(0, this.n * F)); 
      const C = [[0, null], ...this.cuts, [this.n, null]]; for (let i = 0; i < C.length - 1; i++) { const a = C[i][0], n = C[i + 1][0] - a; if (n < 1) continue; if (C[i][1] == null) g.disable(g.SCISSOR_TEST); else { g.enable(g.SCISSOR_TEST); g.scissor(0, Math.round((this.h - C[i][2]) * this.dpr), T[0].w, Math.round((C[i][2] - C[i][1]) * this.dpr)); }
        for (let k = 0; k < 4; k++) g.vertexAttribPointer(k + 1, 4, g.FLOAT, false, F * 4, a * F * 4 + k * 16); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, n); }
      g.disable(g.SCISSOR_TEST);
      g.disable(g.BLEND);
      const blur = (a, b, x, y, cut) => { g.bindFramebuffer(g.FRAMEBUFFER, b.f); g.viewport(0, 0, b.w, b.h); g.useProgram(this.pb.p); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, a.t); g.uniform1i(this.pb.s, 0); g.uniform2f(this.pb.d, x / b.w, y / b.h); g.uniform1f(this.pb.cut, cut); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); };
      if (this.glow_) { blur(T[0], T[1], 1, 0, .16); blur(T[1], T[2], 0, 1, 0); blur(T[2], T[3], 1.3, 0, 0); blur(T[3], T[4], 0, 1.3, 0); }
      g.bindFramebuffer(g.FRAMEBUFFER, null); g.viewport(0, 0, T[0].w, T[0].h); g.useProgram(this.pc.p); [T[0], T[2], T[4]].forEach((t, i) => { g.activeTexture(g.TEXTURE0 + i); g.bindTexture(g.TEXTURE_2D, t.t); }); g.uniform1i(this.pc.s, 0); g.uniform1i(this.pc.b1, 1); g.uniform1i(this.pc.b2, 2); g.uniform2f(this.pc.u, T[0].w, T[0].h); g.uniform1f(this.pc.glow, this.glow_ ? 1 : 0); g.drawArrays(g.TRIANGLE_STRIP, 0, 4);
    }
  };
})(window);
