/* The mountain range, part 2: raw WebGL2. The ground is the chart: price across, time in depth, candles painted ON the land by exact price and time.
   Seen from straight above with the land pressed flat the projection is exactly linear, so the same marks are the flat exact chart. */
(function (G) {
  'use strict';
  const CAM = `uniform vec4 uA;uniform vec4 uB;uniform vec4 uC;uniform vec2 uD;
vec4 cam(vec3 w){ // w = price, bar time, height in units
 float X=(w.x-uA.x)*uA.z, Z=(w.y-uA.y)*uA.w; float Y=w.z;
 float r=X*uB.x+Z*uB.y, a=X*uB.y-Z*uB.x; float u=a*uB.w+Y*uB.z, d=a*uB.z-Y*uB.w;
 float q=max(1.+d/uD.x,.02); vec2 s=vec2(uC.x+r/q, uC.y-u/q);
 vec2 n=vec2(s.x/uC.z*2.-1., 1.-s.y/uC.w*2.); return vec4(n*q, (q*1.03-.206)/.97, q); }`;
  const HT = `uniform sampler2D uH;uniform vec4 uG; // p0, 1/(cols*2), 1/rows, height units
vec4 land(vec2 w){return texture(uH,vec2((w.x-uG.x)*uG.y,(w.y+.5)*uG.z));}`;
  const VS_LAND = `#version 300 es
precision highp float;layout(location=0)in vec2 g;${CAM}${HT}uniform vec2 uT;out vec3 w;out float vd;
void main(){float t=clamp(g.y,uT.x,uT.y);float p=uG.x+g.x;float y=land(vec2(p,t)).r*uG.w;w=vec3(p,t,y);gl_Position=cam(w);vd=gl_Position.w;}`;
  const FS_LAND = `#version 300 es
precision highp float;precision highp sampler2D;in vec3 w;in float vd;out vec4 o;${HT}
uniform vec4 uA;uniform vec2 uT;uniform vec4 uL;uniform vec4 uM;uniform float uF;uniform sampler2D uBars;uniform vec4 uV;uniform float uAlive;uniform vec4 uK;
// uL = light price, time, strength, vwap on | uM = price grid step, hour offset (bars), candle ink, detail | uV = value area lo, hi, top, on | uK = group size, reader price, reader time, reader on
float h1(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}
float vn(vec2 p){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float ln(float d,float wd,float px){return clamp((wd*.5+.5*px-abs(d))/px,0.,1.)*min(1.,wd/px+.0);}
void main(){
 float p=w.x,t=w.y; vec2 fw=vec2(fwidth(p),fwidth(t))+1e-6; vec2 e=vec2(2.,.6);
 vec4 L=land(w.xy); float h=L.r;
 float hx=(land(w.xy+vec2(e.x,0)).r-land(w.xy-vec2(e.x,0)).r)*uG.w/(2.*e.x*uA.z), hz=(land(w.xy+vec2(0,e.y)).r-land(w.xy-vec2(0,e.y)).r)*uG.w/(2.*e.y*uA.w);
 float D3=1.-uF;
 vec2 rp=vec2(p*uA.z,t*uA.w); float far=smoothstep(1.,2.4,vd);
 float n1=vn(rp*.22)+.5*vn(rp*.51)+.25*vn(rp*1.1), n2=vn(rp*.22+vec2(.35,0))+.5*vn(rp*.51+vec2(.35,0))+.25*vn(rp*1.1+vec2(.35,0)), n3=vn(rp*.22+vec2(0,.35))+.5*vn(rp*.51+vec2(0,.35))+.25*vn(rp*1.1+vec2(0,.35));
 float rough=(1.-.7*far)*1.5*smoothstep(.02,.3,h)*D3; // rock grain: light only, never height
 vec3 N=normalize(vec3(-hx-(n2-n1)*rough,1.,-hz-(n3-n1)*rough));
 vec3 key=normalize(vec3(-.70,.50,-.34)), fil=normalize(vec3(.55,.45,.62)); float df=max(dot(N,key),0.), ff=max(dot(N,fil),0.), sky=.5+.5*N.y;
 vec3 ice=vec3(.30,.76,1.), vio=vec3(.60,.38,1.), slate=vec3(.30,.52,.92);
 float tint=L.g; vec3 hue=mix(slate,tint>0.?ice:vio,smoothstep(.03,.6,abs(tint)));
 float up=smoothstep(.0,.9,h);
 vec3 rock=vec3(.010,.016,.032)*sky+hue*(df*(.16+.75*up)+pow(df,5.)*.35*up)+vec3(.24,.22,.62)*ff*(.05+.20*up)+hue*.05*up;
 rock+=vec3(.78,.92,1.)*smoothstep(.55,.95,h+n1*.06*D3)*(.05+.80*df+.22*ff);                         // the snow: where most contracts traded
 // a line every step of height: the map maker's contour
 float c=h*14.,cf=fwidth(c)+1e-5; float iso=(1.-smoothstep(0.,1.4,abs(fract(c-.5)-.5)/cf))*smoothstep(.9,.25,cf)*smoothstep(.03,.12,h);
 rock+=hue*iso*(.10+.22*h);
 // the light price carries
 vec2 q=(w.xy-uL.xy)*uA.zw; float r2=dot(q,q)+pow((1.-h)*20.,2.); rock+=(hue*.6+vec3(.35,.45,.55))*uL.z*(900./(900.+r2))*(.10+.75*max(0.,dot(N,normalize(vec3(-q.x,34.,-q.y)))))*.9;
 // from above: the same land as a quiet heat map
 vec3 flat_=hue*(pow(h,1.35)*.23);
 vec3 col=mix(rock,flat_,uF);
 float inT=step(uT.x,t)*step(t,uT.y+.0005);
 // hours and prices, so every spot can be read
 float hr=(t-uM.y)/12.; float lh=ln((hr-floor(hr+.5))*12.,1.1*fw.y,fw.y); col+=vec3(.42,.56,.80)*lh*mix(.10,.09,uF)*mix(1.,.6,far);
 float gp=p/uM.x; float lg=ln((gp-floor(gp+.5))*uM.x,1.1*fw.x,fw.x); col+=vec3(.42,.56,.80)*lg*mix(.13,.13,uF)*mix(1.,.5,far);
 // value area: a soft shoulder, the most traded price: a thread
 float va=smoothstep(uV.x-fw.x,uV.x+fw.x,p)*(1.-smoothstep(uV.y-fw.x,uV.y+fw.x,p))*uV.w; col+=vec3(.10,.17,.30)*va*mix(.10,.16,uF);
 // fair price of the day
 int bi=int(floor(t)); ivec2 bs=textureSize(uBars,0); 
 if(uL.w>0.){float a=texelFetch(uBars,ivec2(clamp(int(floor(t-.5)),0,bs.x-1),1),0).r,b=texelFetch(uBars,ivec2(clamp(int(floor(t-.5))+1,0,bs.x-1),1),0).r; float v=mix(a,b,fract(t-.5)); float dv=(b-a);
  float ds=(p-v)/sqrt(1.+dv*dv*fw.x*0.+pow(dv*fw.y/fw.x,2.)*.0); float g=length(vec2(1.,dv*fw.y/fw.x)); float dash=smoothstep(.0,.12,abs(fract(t*.5)-.5)-.12); col+=vec3(.80,.88,1.)*ln((p-v)/g,1.5*fw.x,fw.x)*dash*.62*uL.w;}
 // candles, painted by exact price and time
 float gs=uK.x; float gi=floor(t/gs); vec4 B=texelFetch(uBars,ivec2(clamp(int(gi*gs),0,bs.x-1),0),0); float ft=t-(gi+.5)*gs+.43*gs*uM.w;
 if(B.y>0.){ bool up=B.w>=B.x; float bl=min(B.x,B.w),bh=max(B.x,B.w); float mid=bh-bl<fw.x*1.2?(bl+bh)*.5:0.; if(mid>0.){bl=mid-fw.x*.6;bh=mid+fw.x*.6;}
  float hw=mix(.36,.05,uM.w)*gs; float ax=smoothstep(-.5,.5,(hw-abs(ft))/fw.y), ay=smoothstep(-.5,.5,(p-bl)/fw.x)*smoothstep(-.5,.5,(bh-p)/fw.x); float body=ax*ay;
  float ww=max(.07*gs,1.3*fw.y); float wick=ln(ft,ww,fw.y)*smoothstep(-.5,.5,(p-B.z)/fw.x)*smoothstep(-.5,.5,(B.y-p)/fw.x);
  float ix=smoothstep(-.5,.5,(hw-1.5*fw.y-abs(ft))/fw.y)*smoothstep(-.5,.5,(p-bl-1.5*fw.x)/fw.x)*smoothstep(-.5,.5,(bh-1.5*fw.x-p)/fw.x);
  vec3 cu=vec3(.56,.88,1.),cd=vec3(.68,.50,1.); vec3 cc=up?cu:cd; float hollow=up?0.:ix*.72; float k=max(body*(1.-hollow),wick*(1.-body)*.85)*uM.z;
  col=mix(col,col*.25,ix*(up?0.:1.)*uM.z*.8); 
  float near3=mix(mix(.92,.42,far),1.,uF); col=mix(col,cc*mix(.80+.35*df,1.,uF),k*near3); col+=cc*exp(-pow(abs(ft)/(hw*1.5),2.))*smoothstep(B.z-8.,B.z,p)*(1.-smoothstep(B.y,B.y+8.,p))*.07*D3*(1.-far); }
 if(uK.w>0.){ col+=vec3(.8,.92,1.)*(ln(p-uK.y,1.2*fw.x,fw.x)+ln(t-uK.z,1.2*fw.y,fw.y))*.55*uK.w; }
 float fog=exp(-pow(max(0.,vd-1.),1.35)*.62*D3); vec3 air=vec3(.010,.018,.038);
 col=mix(air*D3,col,fog); 
 float ed=smoothstep(0.,14.,(p-uG.x))*smoothstep(0.,14.,(uG.x+1./uG.y-p)); col*=mix(ed*smoothstep(0.,6.,t-uT.x),1.,uF);
 col=col/(1.+max(0.,max(col.r,max(col.g,col.b))-.8)*.45);
 o=vec4(col+(h1(gl_FragCoord.xy)-.5)/255.,1.);}`;
  const VS_TRI = `#version 300 es
precision highp float;layout(location=0)in vec4 a;layout(location=1)in vec4 c;${CAM}${HT}out vec4 k;out vec3 w;void main(){float y=a.z+(a.w>0.?land(a.xy).r*uG.w*a.w:0.);k=c;w=vec3(a.xy,y);gl_Position=cam(w);gl_Position.z-=.002*gl_Position.w;}`;
  const FS_TRI = `#version 300 es
precision highp float;in vec4 k;in vec3 w;out vec4 o;void main(){o=vec4(k.rgb*k.a,0.);}`;
  const FS_CUT = `#version 300 es
precision highp float;in vec4 k;in vec3 w;out vec4 o;${HT}uniform vec4 uA;void main(){float h=land(w.xy).r*uG.w,d=h-w.z,f=fwidth(d)+1e-4;vec3 hue=k.rgb;float s=fract(w.z/9.);float fs=fwidth(w.z/9.);
 vec3 c=hue*(.045+.05*fs*0.+.50*exp(-d*.07))+hue*.20*(1.-smoothstep(0.,1.3,abs(s-.5)/fs))+hue*1.0*(1.-smoothstep(.6,1.9,d/f))*.8;c*=smoothstep(0.,1.5,h);o=vec4(c,k.a);}`;
  const VS_LINE = `#version 300 es
precision highp float;layout(location=0)in vec2 q;layout(location=1)in vec4 a;layout(location=2)in vec4 b;layout(location=3)in vec4 ca;layout(location=4)in vec4 cb;layout(location=5)in vec3 s;${CAM}${HT}out vec4 k;out vec2 e;flat out vec2 wd;out float al;
vec4 P(vec4 v){return cam(vec3(v.xy,v.z+(v.w>0.?land(v.xy).r*uG.w*v.w:0.)));}
void main(){vec4 A=P(a),B=P(b);vec2 sa=A.xy/A.w*uC.zw*.5,sb=B.xy/B.w*uC.zw*.5;vec2 d=sb-sa;float L=length(d);d=L>1e-4?d/L:vec2(1,0);vec2 n=vec2(-d.y,d.x);vec4 C=mix(A,B,q.x);float per=mix(1.,1./C.w,s.y>0.?1.:0.);float r=(s.x*.5+7.)*per;
 vec2 off=n*q.y*r;C.xy+=off/(uC.zw*.5)*C.w;C.z-=.004*C.w;gl_Position=C;k=mix(ca,cb,q.x);e=vec2(q.y*r,0.);wd=vec2(s.x*per,s.z);al=0.;}`;
  const FS_LINE = `#version 300 es
precision highp float;in vec4 k;in vec2 e;flat in vec2 wd;in float al;out vec4 o;void main(){float d=abs(e.x),w=wd.x*.5;float core=smoothstep(w+.55,w-.45,d);float x=max(0.,d-w);float halo=exp(-x*x*.10)*.22*wd.y;o=vec4(k.rgb*k.a*(core+halo),0.);}`;
  const VS_DOT = `#version 300 es
precision highp float;layout(location=0)in vec2 q;${CAM}${HT}uniform vec4 uP;uniform float uR;out vec2 e;void main(){vec4 c=cam(vec3(uP.xy,uP.z+land(uP.xy).r*uG.w*uP.w));e=vec2(q.x*2.-1.,q.y);c.xy+=e*uR/(uC.zw*.5)*c.w;c.z-=.03*c.w;gl_Position=c;}`;
  const FS_DOT = `#version 300 es
precision highp float;in vec2 e;uniform vec4 uCol;uniform float uR;out vec4 o;void main(){float r=length(e)*uR;float c=smoothstep(5.4,4.2,r);float g=exp(-r*r/90.)*.8+exp(-r/ (uR*.17))*.30*(1.-smoothstep(.6,1.,r/uR));o=vec4(vec3(1.)*c+uCol.rgb*g*uCol.a,0.);}`;

  class GL {
    constructor(cv) {
      const g = this.g = cv.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' }); if (!g) throw new Error('This browser has no WebGL2.');
      this.cv = cv; const mk = (v, f) => { const p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, v], [g.FRAGMENT_SHADER, f]]) { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(x)); g.attachShader(p, x); } g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i < n; i++) { const q = g.getActiveUniform(p, i).name; u[q] = g.getUniformLocation(p, q); } return { p, u }; };
      this.pL = mk(VS_LAND, FS_LAND); this.pT = mk(VS_TRI, FS_TRI); this.pC = mk(VS_TRI, FS_CUT); this.pN = mk(VS_LINE, FS_LINE); this.pD = mk(VS_DOT, FS_DOT);
      this.vL = g.createVertexArray(); this.bL = g.createBuffer(); this.iL = g.createBuffer(); this.bT = g.createBuffer(); this.vT = g.createVertexArray();
      g.bindVertexArray(this.vT); g.bindBuffer(g.ARRAY_BUFFER, this.bT); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 4, g.FLOAT, false, 32, 0); g.enableVertexAttribArray(1); g.vertexAttribPointer(1, 4, g.FLOAT, false, 32, 16);
      this.vN = g.createVertexArray(); this.bQ = g.createBuffer(); this.bN = g.createBuffer(); g.bindVertexArray(this.vN); g.bindBuffer(g.ARRAY_BUFFER, this.bQ); g.bufferData(g.ARRAY_BUFFER, new Float32Array([0, -1, 1, -1, 0, 1, 1, 1]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
      g.bindBuffer(g.ARRAY_BUFFER, this.bN); [[1, 4, 0], [2, 4, 16], [3, 4, 32], [4, 4, 48], [5, 3, 64]].forEach(([l, n, o]) => { g.enableVertexAttribArray(l); g.vertexAttribPointer(l, n, g.FLOAT, false, 76, o); g.vertexAttribDivisor(l, 1); }); g.bindVertexArray(null);
    }
    setDay(D) {
      const g = this.g, C = D.cols, R = D.n + 1; this.D = D;
      if (this.tH) g.deleteTexture(this.tH), g.deleteTexture(this.tB);
      this.tH = g.createTexture(); g.bindTexture(g.TEXTURE_2D, this.tH); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA16F, C, R, 0, g.RGBA, g.FLOAT, D.tex); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v);
      this.tB = g.createTexture(); g.bindTexture(g.TEXTURE_2D, this.tB); this.bw = D.n; this.bd = new Float32Array(D.n * 8); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA32F, D.n, 2, 0, g.RGBA, g.FLOAT, this.bd); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.NEAREST);
      const v = new Float32Array(C * R * 2), ix = new Uint32Array((C - 1) * (R - 1) * 6); let o = 0;
      for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) { v[o++] = c * 2 + 1; v[o++] = r; } o = 0; for (let r = 0; r < R - 1; r++) for (let c = 0; c < C - 1; c++) { const a = r * C + c; ix[o++] = a; ix[o++] = a + 1; ix[o++] = a + C; ix[o++] = a + 1; ix[o++] = a + C + 1; ix[o++] = a + C; }
      g.bindVertexArray(this.vL); g.bindBuffer(g.ARRAY_BUFFER, this.bL); g.bufferData(g.ARRAY_BUFFER, v, g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, this.iL); g.bufferData(g.ELEMENT_ARRAY_BUFFER, ix, g.STATIC_DRAW); g.bindVertexArray(null); this.C = C; this.R = R;
    }
    row(r) { const g = this.g, C = this.C; g.bindTexture(g.TEXTURE_2D, this.tH); g.texSubImage2D(g.TEXTURE_2D, 0, 0, r, C, 1, g.RGBA, g.FLOAT, this.D.tex.subarray(r * C * 4, (r + 1) * C * 4)); }
    bars(list, vw) { const g = this.g, d = this.bd; d.fill(0); for (const b of list) if (b) { const o = b.i * 4; d[o] = b.o; d[o + 1] = b.h; d[o + 2] = b.l; d[o + 3] = b.c; } for (let i = 0; i < this.bw; i++) d[(this.bw + i) * 4] = vw[i]; g.bindTexture(g.TEXTURE_2D, this.tB); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, this.bw, 2, g.RGBA, g.FLOAT, d); }
    /* F = { cam, f, u, u0, tri, cut, lines, dot, ... } */
    draw(F) {
      const g = this.g, c = F.cam, W = this.cv.width, H = this.cv.height; g.viewport(0, 0, W, H); g.clearColor(.0, .0, .0, 1); g.enable(g.DEPTH_TEST); g.depthMask(true); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, this.tH); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, this.tB); g.activeTexture(g.TEXTURE0);
      const use = P => { const u = P.u; g.useProgram(P.p); g.uniform4f(u.uA, c.pc, c.tc, c.kp, c.kt); g.uniform4f(u.uB, c.cy, c.sy, c.cp, c.sp); g.uniform4f(u.uC, c.x, c.y, c.W, c.H); g.uniform2f(u.uD, c.D, 0); g.uniform1i(u.uH, 0); g.uniform4f(u.uG, this.D.p0, 1 / (this.C * 2), 1 / this.R, c.hs); return u; };
      g.disable(g.BLEND); let u = use(this.pL); g.uniform1i(u.uBars, 1); g.uniform2f(u.uT, F.u0, F.u); g.uniform4f(u.uL, F.light[0], F.light[1], F.light[2], F.vwap); g.uniform4f(u.uM, F.step, F.hour, F.ink, F.slim); g.uniform4f(u.uV, F.va[0], F.va[1], F.va[2], F.va[3]); g.uniform1f(u.uF, F.f); g.uniform4f(u.uK, F.gs, F.read ? F.read[0] : 0, F.read ? F.read[1] : 0, F.read ? 1 : 0);
      g.bindVertexArray(this.vL); g.drawElements(g.TRIANGLES, (this.C - 1) * (this.R - 1) * 6, g.UNSIGNED_INT, 0);
      const tri = (P, d) => { if (!d.length) return; use(P); g.bindVertexArray(this.vT); g.bindBuffer(g.ARRAY_BUFFER, this.bT); g.bufferData(g.ARRAY_BUFFER, new Float32Array(d), g.DYNAMIC_DRAW); g.drawArrays(g.TRIANGLES, 0, d.length / 8); };
      tri(this.pC, F.cut);
      g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.depthMask(false); tri(this.pT, F.tri);
      const ln = d => { if (!d.length) return; use(this.pN); g.bindVertexArray(this.vN); g.bindBuffer(g.ARRAY_BUFFER, this.bN); g.bufferData(g.ARRAY_BUFFER, new Float32Array(d), g.DYNAMIC_DRAW); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, d.length / 19); };
      ln(F.lines); g.disable(g.DEPTH_TEST); ln(F.over);
      if (F.dot) { u = use(this.pD); g.uniform4f(u.uP, F.dot[0], F.dot[1], F.dot[2], F.dot[3]); g.uniform1f(u.uR, F.dot[4]); g.uniform4f(u.uCol, .55, .82, 1, F.dot[5]); g.bindVertexArray(this.vN); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); }
      g.bindVertexArray(null);
    }
  }
  G.GL = GL;
  /* the same camera in plain numbers, for labels and fingers */
  G.cam = function (c) { c.cy = Math.cos(c.yaw); c.sy = Math.sin(c.yaw); c.cp = Math.cos(c.pitch); c.sp = Math.sin(c.pitch); return c; };
  G.to = function (c, p, t, y) { const X = (p - c.pc) * c.kp, Z = (t - c.tc) * c.kt, r = X * c.cy + Z * c.sy, a = X * c.sy - Z * c.cy, u = a * c.sp + y * c.cp, d = a * c.cp - y * c.sp, q = Math.max(1 + d / c.D, .02); return [c.x + r / q, c.y - u / q, q]; };
  G.from = function (c, sx, sy, y) { const k = c.y - sy, a = (k - k * y * c.sp / c.D - y * c.cp) / (c.sp - k * c.cp / c.D), q = 1 + (a * c.cp - y * c.sp) / c.D, r = (sx - c.x) * q; return [c.pc + (r * c.cy + a * c.sy) / c.kp, c.tc + (r * c.sy - a * c.cy) / c.kt, q]; };
})(window.Peaks = window.Peaks || {});
