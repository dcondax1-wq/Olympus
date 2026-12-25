/* The picture: a head and shoulders of light with a folded brain inside. Plain WebGL2, no library. The shape comes from shape.js (build/pack.py).
 * window.VIEW = make(canvas, brainJson) -> { setMode, pick, ... } used by app.js */
(function () {
'use strict';
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
const rng = (s) => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
/* small matrices, column first */
const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
const persp = (f, asp, n, r) => { const t = 1 / Math.tan(f / 2), k = 1 / (n - r); return new Float32Array([t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (r + n) * k, -1, 0, 0, 2 * r * n * k, 0]); };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], nor = (a) => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const look = (e, t) => { const z = nor(sub(e, t)), x = nor(cross([0, 1, 0], z)), y = cross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]); };

const NEAR = .4, FAR = 24;
const LIB = `
uniform mat4 uV,uP;uniform vec4 uPose;uniform float uT,uPx,uClose,uCalm,uFocus,uBlur;      // uPose: yaw, pitch, breath, roll
mat3 ry(float a){float s=sin(a),c=cos(a);return mat3(c,0,-s,0,1,0,s,0,c);}mat3 rx(float a){float s=sin(a),c=cos(a);return mat3(1,0,0,0,c,s,0,-s,c);}mat3 rz(float a){float s=sin(a),c=cos(a);return mat3(c,s,0,-s,c,0,0,0,1);}
/* the neck: the head turns all the way, the shoulders only a little */
void bend(inout vec3 p,inout vec3 n){float w=smoothstep(-1.62,-.62,p.y),h=smoothstep(-1.30,-.70,p.y);float b=uPose.z;
 p.y+=b*.016*(1.-.25*h);p.z+=b*.030*exp(-pow((p.y+2.0)/.55,2.))*step(0.,n.z+.2);p.x*=1.+b*.006*(1.-h);
 vec3 c=vec3(0,-.78,.05);mat3 m=rz(uPose.w*h)*rx(uPose.y*h);p=m*(p-c)+c;n=m*n;mat3 r=ry(uPose.x*mix(.26,1.,w));vec3 a=vec3(0,0,-.02);p=r*(p-a)+a;n=r*n;}
float h1(float n){return fract(sin(n)*43758.5453);}
uniform float uShow;float behind(float y){return mix(1.,.03,smoothstep(.45,1.,uShow)*smoothstep(-.1,.45,cos(uPose.x))*smoothstep(.24,-.10,y));}
float n3(vec3 x){vec3 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);float n=p.x+p.y*57.+113.*p.z;return mix(mix(mix(h1(n),h1(n+1.),f.x),mix(h1(n+57.),h1(n+58.),f.x),f.y),mix(mix(h1(n+113.),h1(n+114.),f.x),mix(h1(n+170.),h1(n+171.),f.x),f.y),f.z);}
vec3 fl(vec3 p){return vec3(n3(p),n3(p+vec3(3.7,0,9.2)),n3(p+vec3(8.3,2.9,0)))*2.-1.;}
float lin(float d){float z=d*2.-1.;return ${(2 * NEAR * FAR).toFixed(3)}/(${(FAR + NEAR).toFixed(3)}-z*${(FAR - NEAR).toFixed(3)});}
float seen(sampler2D t,vec4 P,float a,float b){vec2 u=P.xy/P.w*.5+.5;float d=lin(texture(t,clamp(u,.001,.999)).r);return 1.-smoothstep(a,b,P.w-d);}
/* one point: how big, how bright, out of focus a little when it is far from what we look at */
float put(vec4 P,float s){gl_Position=P;float c=abs(P.w-uFocus)*uBlur/P.w;float px=s*uPx/P.w;float q=sqrt(px*px+c*c);float g=max(q,1.5);gl_PointSize=min(g,64.);return (px*px)/(g*g);}
`;
const V_SKIN = `#version 300 es
precision highp float;precision highp sampler2D;in vec3 p,d,n;in vec4 a;uniform float Q,DQ,uOpen,uThink;uniform vec3 uGaze,uEl,uEr;uniform sampler2D uD;out vec3 c;` + LIB + `
void main(){int k=int(a.z*255.+.5);float id=float(gl_VertexID),sd=h1(id*.731),cv=a.w*2.-1.;vec3 x=p*Q,x0=x,m=normalize(n);
 if(k>=3&&k<=5){vec3 e=x.x>0.?uEl:uEr;mat3 g=ry(uGaze.x)*rx(uGaze.y);x=g*(x-e)+e;m=g*m;}else x+=d*DQ*uClose;
 float low=smoothstep(-1.45,-2.7,x.y)+smoothstep(1.25,2.2,abs(x.x))*.8;float loose=step(.965,sd)*smoothstep(-.2,-.6,x.z)*step(-.9,x.y);vec3 w=low+loose>0.?fl(x*1.7+vec3(0,uT*.10,0)):vec3(0);x+=w*low*vec3(.20,.16,.20)*(.4+sd);x.y+=low*low*.10*sd;
 float t0=fract(uT*.028+sd*37.);x+=(m*.55+vec3(0,.12,-.25)+w*.22)*loose*t0*.8;
 {float g=1.-uShow;if(g>.002){float a=g*g*(.9+sd*1.6);x+=(fl(x*1.3+sd*3.)*1.3+m*.4+vec3(0,-.6,0))*g*g*(.5+sd);x.xz*=mat2(cos(a),-sin(a),sin(a),cos(a));}}      // at the start: dust that gathers into the person
 bend(x,m);vec4 v=uV*vec4(x,1);vec4 P=uP*v;vec3 e=normalize(-v.xyz),q=mat3(uV)*m;float f=dot(q,e);
 bool ey=k>=3&&k<6;float vis=ey?seen(uD,P,.004,.016):seen(uD,P,.018,.050);
 float key=max(0.,dot(q,normalize(vec3(-.52,.50,.62)))),fill=max(0.,dot(q,normalize(vec3(.75,-.05,.35)))),back=pow(max(0.,dot(q,normalize(vec3(.86,.25,-.42)))),1.4),rim=pow(1.-clamp(f,0.,1.),3.2);
 float ao=a.w,cut=ao*ao*1.12;
 float l=(.045+.95*pow(key,1.5)+.075*fill)*cut;if(k==1)l=l*1.05+.05*ao;
 vec3 col=mix(vec3(.24,.09,.86),vec3(.52,.36,1.),smoothstep(.0,.40,l));col=mix(col,vec3(.80,.77,1.),smoothstep(.36,1.0,l));col*=(l/(1.+.35*l))*1.22;
 col+=vec3(.20,.50,1.)*back*.60*ao+vec3(.42,.30,1.)*rim*.52*ao*ao;
 float ve=a.y*(1.-.55*rim)*(1.-back*.5);col*=1.-ve*.86;
 if(k==1)col*=vec3(1.02,.86,1.08)*1.12;if(k==2)col=mix(col*.25,vec3(.14,.08,.34),.75);
 if(k>=3&&k<6){vec3 e0=x0.x>0.?uEl:uEr;float up=smoothstep(.055,-.02,x0.y-e0.y);if(k==3)col=vec3(.46,.42,.86)*(.05+.30*key)*(.25+.75*up);if(k==4)col=mix(vec3(.08,.12,.42),vec3(.34,.58,1.),up)*a.x*(.30+.70*up)*.62;if(k==5)col=vec3(.004,.006,.02);vec2 gl=x0.xy-e0.xy-vec2(-.017,.022);col+=vec3(.9,.95,1.)*exp(-dot(gl,gl)*16000.)*1.2;}if(k==6)col=vec3(.05,.035,.12);
 float s=k==0?.0056:k==1?.0050:k==2?.0054:k<6?.0062:.0042;s*=ey?1.:.72+.62*sd*sd*sd;
 col*=ey?1.:a.x;col*=ey?vis:mix(.055*(1.-.6*a.y),1.,vis)*(f<-.05?.35:1.)*(1.-.75*loose*t0);
 float sh=.90+.16*sin(uT*1.3+sd*60.)*uCalm;col*=sh*uShow*(ey?1.:.80+.45*h1(id*1.37));
 col*=mix(1.,.10+.30*smoothstep(.9,.2,f),uOpen);col*=1.-smoothstep(uFocus*.62,uFocus*.40,P.w)*uOpen;col*=1.-.18*uThink*(1.-a.y);
 float en=put(P,s);c=col*en*1.20;}`;
const V_BRAIN = `#version 300 es
precision highp float;precision highp sampler2D;in vec3 p,n;in vec2 a;uniform float Q,uOpen,uThink,uSel;uniform float uG[12],uA[12];uniform vec3 uC0;uniform sampler2D uD;out vec3 c;` + LIB + `
void main(){int k=int(a.y*255.+.5);float sd=h1(float(gl_VertexID)*.617),h=a.x;vec3 x=p*Q,m=normalize(n);float me=uSel<0.?1.:(abs(float(k)-uSel)<.5?1.:0.),op=uOpen*me*step(0.,uSel);
 float act=uA[k],g=uG[k];x+=m*op*(.012+.004*sin(uT*.9+sd*6.)*uCalm);
 bend(x,m);vec4 v=uV*vec4(x,1);vec4 P=uP*v;vec3 e=normalize(-v.xyz),q=mat3(uV)*m;float f=dot(q,e),vis=seen(uD,P,.016,.045+.05*op);
 float key=max(0.,dot(q,normalize(vec3(-.42,.62,.60)))),rim=pow(1.-clamp(f,0.,1.),2.4);
 float l=(.12+.95*pow(key,1.25)+.10*rim)*(.03+.97*h*h);
 vec3 lo=vec3(.26,.10,.88),mi=vec3(.56,.38,1.),hi=vec3(.84,.84,1.);float know=.62+.50*g;vec3 col=mix(lo,mi,smoothstep(.05,.45,l*know));col=mix(col,hi,smoothstep(.45,1.0,l*know));col*=l*know*1.5;
 float wv=.5+.5*sin(uT*1.1-length(x-uC0)*7.+float(k));col+=vec3(.22,.55,1.)*h*act*(.55+.55*wv)*.85+vec3(.8,.9,1.)*h*h*act*.28;
 col+=vec3(.30,.18,.9)*h*g*.10*(1.+.5*sin(uT*.7+float(k)*2.)*uCalm);
 col*=mix(.050,1.,vis);col*=mix(behind(p.y*Q),1.,uOpen)*smoothstep(-.52,-.20,p.y*Q);col*=mix(1.,.11,uOpen*(1.-me));col*=1.+op*.10;col*=1.-.30*uThink*(1.-act);
 float s=.0056*(.72+.62*sd*sd*sd)*(1.-.18*op);col*=(.92+.14*sin(uT*1.7+sd*50.)*uCalm)*uShow;float en=put(P,s);c=col*en*1.10;}`;
const V_NEU = `#version 300 es
precision highp float;precision highp sampler2D;in vec3 p,n;in vec4 a;uniform float uOpen,uThink,uSel;uniform float uA[12];uniform sampler2D uD;out vec3 c;` + LIB + `
/* a: region, kind (0 in use, 1 known, 2 waiting, 3 dropped), seed, light */
void main(){int k=int(a.x+.5);float me=uSel<0.?0.:(abs(a.x-uSel)<.5?1.:0.),op=uOpen*me;vec3 x=p,m=n;x+=m*(.012+op*(.030+.075*a.z));bend(x,m);vec4 v=uV*vec4(x,1);vec4 P=uP*v;float vis=seen(uD,P,.02,.09);
 float pu=.5+.5*sin(uT*1.6+a.z*6.283)*uCalm;vec3 col=a.y<.5?vec3(2.4,2.7,3.2):a.y<1.5?vec3(1.,1.,2.):a.y<2.5?vec3(.5,1.3,2.4)*(.25+1.0*pu):vec3(.50,.26,1.10);
 float s=(a.y<.5?.022:a.y<1.5?.016:a.y<2.5?.020:.013)*mix(1.,1.15,op)*a.w;col*=mix(.10,1.,vis)*mix(.55,.80,op)*mix(1.,.10,uOpen*(1.-me));col*=1.+1.4*uA[k];col*=mix(behind(p.y),1.,uOpen);float en=put(P,s);c=col*en*uShow;}`;
const V_FIB = `#version 300 es
precision highp float;precision highp sampler2D;in vec3 A,B,C;in vec4 a;uniform float uOpen,uThink,uSel;uniform vec4 uGo;uniform float uA[12];out vec3 c;` + LIB + `
/* a: t, seed, from, to. uGo: from, to, how far, how strong */
void main(){float t=a.x,sp=.035+.03*a.y;t=fract(t+uT*sp*.35*uCalm);vec3 x=mix(mix(A,C,t),mix(C,B,t),t);x+=fl(x*5.+a.y*20.)*.018;float y0=x.y;vec3 m=vec3(0,0,1);bend(x,m);vec4 v=uV*vec4(x,1);vec4 P=uP*v;
 float ends=smoothstep(0.,.10,t)*smoothstep(1.,.90,t),pu=fract(t-uT*(.10+.07*a.y)*uCalm-a.y*7.);float sig=exp(-pow((pu-.5)*10.,2.))*step(.74,fract(a.y*13.7));
 bool f=abs(a.z-uGo.x)<.5&&abs(a.w-uGo.y)<.5,r=abs(a.w-uGo.x)<.5&&abs(a.z-uGo.y)<.5;float s=f?t:1.-t,on=(f||r)?1.:0.;float dd=s-uGo.z*1.25;float run=on*uGo.w*(exp(-dd*dd*90.)*1.9+.42*step(s,uGo.z*1.25)*exp(dd*2.2));
 float tie=uSel<0.?0.:(abs(a.z-uSel)<.5||abs(a.w-uSel)<.5?1.:0.);
 vec3 col=vec3(.26,.15,.85)*.050+vec3(.25,.62,1.)*sig*.26+vec3(.42,.78,1.)*run*.62;col*=mix(1.,.25+.9*tie,uOpen);col*=ends*uShow*mix(behind(y0),1.,uOpen);float en=put(P,.0058+.0035*run+.003*sig);c=col*en;}`;
const V_DUST = `#version 300 es
precision highp float;in vec4 a;out vec3 c;` + LIB + `
void main(){vec3 x=a.xyz;x+=fl(x*.6+uT*.03)*.35;x.y=mod(x.y+uT*.012*(1.+a.w)+3.,6.)-3.;vec4 P=uP*uV*vec4(x,1);float en=put(P,.006+.006*a.w);c=vec3(.30,.26,.85)*(.10+.25*a.w)*en*uShow*smoothstep(.6,2.,P.w);}`;
const F_PT = `#version 300 es
precision mediump float;in vec3 c;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;o=vec4(c*exp(-d*2.4)*1.35,1);}`;
const V_MESH = `#version 300 es
precision highp float;precision highp sampler2D;in vec3 p,d;uniform float Q,DQ;` + LIB + `void main(){vec3 x=p*Q+d*DQ*uClose,n=vec3(0,0,1);bend(x,n);gl_Position=uP*uV*vec4(x,1);}`;
const F_NONE = `#version 300 es
precision mediump float;void main(){}`;
const V_FULL = `#version 300 es
out vec2 u;void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);u=p*.5+.5;gl_Position=vec4(p,0,1);}`;
const F_DOWN = `#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D s;uniform vec2 px;void main(){vec3 c=texture(s,u).rgb*4.;c+=texture(s,u+px*vec2(1,1)).rgb+texture(s,u+px*vec2(-1,1)).rgb+texture(s,u+px*vec2(1,-1)).rgb+texture(s,u+px*vec2(-1,-1)).rgb;o=vec4(c/8.,1);}`;
const F_UP = `#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D s;uniform vec2 px;uniform float k;void main(){vec3 c=vec3(0);for(int i=0;i<4;i++){float a=float(i)*1.5708;c+=texture(s,u+px*2.*vec2(cos(a),sin(a))).rgb+2.*texture(s,u+px*1.414*vec2(cos(a+.785),sin(a+.785))).rgb;}o=vec4(c/12.*k,1);}`;
const F_END = `#version 300 es
precision highp float;in vec2 u;out vec4 o;uniform sampler2D s,b;uniform vec2 res;uniform float uB;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){vec3 c=texture(s,u).rgb+texture(b,u).rgb*uB;vec2 e=smoothstep(vec2(0),vec2(.10,.05),u)*smoothstep(vec2(0),vec2(.10,.04),1.-u);c*=mix(.55,1.,e.x)*e.y;c=c*(1.+c*.12)/(1.+c*.72);c=pow(max(c,0.),vec3(1./1.55));
 c+=(h(gl_FragCoord.xy)+h(gl_FragCoord.xy+17.3)-1.)/255.;o=vec4(max(c,0.),1);}`;

/** shape.js -> its bytes (they are gzip inside) */
window.unpackShape = async () => { const s = window.SHAPE, z = Uint8Array.from(atob(s.data), (c) => c.charCodeAt(0)); s.data = null; s.bin = new Uint8Array(await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); };
window.makeView = function (cv, data, opt) {
  const gl = cv.getContext('webgl2', { alpha: false, antialias: false, depth: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!opt.keep }); if (!gl) return null;
  const SH = window.SHAPE, bin = SH.bin; const TY = { i16: Int16Array, u16: Uint16Array, i8: Int8Array, u8: Uint8Array }, arr = (k) => { const [t, o, n] = SH.b[k]; return new TY[t](bin.buffer, o, n); };
  const hdr = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float'); const IDS = SH.ids, still = opt.still;
  /* programs */
  function prog(v, f) {
    const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); const U = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i), k = a.name.replace('[0]', ''); U[k] = gl.getUniformLocation(p, a.name); } return { p, U };
  }
  const TN = { Int16Array: gl.SHORT, Int8Array: gl.BYTE, Uint8Array: gl.UNSIGNED_BYTE, Float32Array: gl.FLOAT };
  function geo(pr, at, ix) { const v = gl.createVertexArray(); gl.bindVertexArray(v); for (const k in at) { const [d, n] = at[k], l = gl.getAttribLocation(pr.p, k); if (l < 0) continue; gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, TN[d.constructor.name], !(d instanceof Float32Array), 0, 0); } if (ix) { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW); } gl.bindVertexArray(null); return { v, n: ix ? ix.length : 0 }; }
  const pad3 = (a) => a; // three bytes / shorts a point: WebGL allows it
  const P = { skin: prog(V_SKIN, F_PT), brain: prog(V_BRAIN, F_PT), neu: prog(V_NEU, F_PT), fib: prog(V_FIB, F_PT), dust: prog(V_DUST, F_PT), mesh: prog(V_MESH, F_NONE), down: prog(V_FULL, F_DOWN), up: prog(V_FULL, F_UP), end: prog(V_FULL, F_END) };
  const hp = arr('hp'), bp = arr('bp'), bn = arr('bn'), ba = arr('ba'), NS = hp.length / 3, NB = bp.length / 3, q = SH.q / 32767;
  const gSkin = geo(P.skin, { p: [hp, 3], d: [arr('hd'), 3], n: [arr('hn'), 3], a: [arr('ha'), 4] }), gBrain = geo(P.brain, { p: [bp, 3], n: [bn, 3], a: [ba, 2] });
  const gHead = geo(P.mesh, { p: [arr('mp'), 3], d: [arr('md'), 3] }, arr('mi')), gCore = geo(P.mesh, { p: [arr('np'), 3] }, arr('ni')), none = gl.createVertexArray();

  /* ---- what is where in the brain */
  const r = rng(41), where = IDS.map(() => []); for (let i = 0; i < NB; i++) if (ba[i * 2] > 150) where[ba[i * 2 + 1]].push(i);
  const bpos = (i) => [bp[i * 3] * q, bp[i * 3 + 1] * q, bp[i * 3 + 2] * q], bnor = (i) => nor([bn[i * 3], bn[i * 3 + 1], bn[i * 3 + 2]]), brain = SH.brain, C0 = [brain[3], brain[4], brain[5]];
  const mid = IDS.map((id, k) => { // the middle of a region on the right half, pushed out to its surface
    const w = where[k].filter((i) => bp[i * 3] >= 0 || id === 'options'); let c = [0, 0, 0], n = [0, 0, 0]; for (const i of w) { const a = bpos(i), b = bnor(i); for (let j = 0; j < 3; j++) { c[j] += a[j] / w.length; n[j] += b[j] / w.length; } } if (id === 'options') { c[0] = 0; n = [.25, -.1, 1]; }
    let far = 0; for (const i of w) far = Math.max(far, Math.hypot(...sub(bpos(i), c))); return { c, n: nor(n), far }; });
  /* neurons: every finding is one, on both halves; far from each other inside its region */
  const KIND = { kept: 0, known: 1, waiting: 2, rejected: 3 }, reg = {}; data.regions.forEach((x) => { reg[x.id] = x; });
  { const p = [], n = [], a = [], few = clamp(Math.sqrt(190 / data.regions.reduce((t, x) => t + (x.neurons || []).length, 1)), .55, 1); // many findings: smaller lights
    IDS.forEach((id, k) => { const L = (reg[id] && reg[id].neurons) || [], w = where[k].filter((i) => bp[i * 3] >= 0 && (id === 'options' ? 1 : bp[i * 3] * q > .05)), used = [];
      L.forEach((f) => { let best = -1, bd = -1; for (let t = 0; t < 26; t++) { const i = w[Math.floor(r() * w.length)], x = bpos(i); let d = 9; for (const u of used) d = Math.min(d, Math.hypot(...sub(x, u))); d *= .7 + .3 * r(); const out = Math.hypot(...sub(x, mid[k].c)); if (out > mid[k].far * .82) d *= .4; if (d > bd) { bd = d; best = i; } } const x = bpos(best), m = bnor(best); used.push(x); const s = r(); for (const sx of [1, -1]) { p.push(x[0] * sx, x[1], x[2]); n.push(m[0] * sx, m[1], m[2]); a.push(k, KIND[f[2]] ?? 1, s, (f[1] === 'A' ? 1.35 : f[1] === 'B' ? .92 : .74) * few); } }); });
    var gNeu = geo(P.neu, { p: [new Float32Array(p), 3], n: [new Float32Array(n), 3], a: [new Float32Array(a), 4] }), NN = a.length / 4; }
  /* fibres: bundles from region to region through the white middle */
  const ORDER = ['data', 'tape', 'book', 'levels', 'cross', 'options', 'clock', 'news', 'memory', 'mind', 'risk', 'fills'], ix = (s) => IDS.indexOf(s);
  { const pairs = ORDER.slice(1).map((b, i) => [ORDER[i], b]).concat([['tape', 'fills'], ['data', 'levels'], ['cross', 'mind'], ['memory', 'levels'], ['news', 'mind'], ['clock', 'options'], ['data', 'memory'], ['book', 'cross'], ['risk', 'mind'], ['tape', 'mind']]).map((x) => x.map(ix)); const A = [], B = [], C = [], a = [], ST = 15, PT = 44;
    for (const [i, j] of pairs) for (const sd of [1, -1]) { const w1 = where[i].filter((k) => bp[k * 3] * sd >= 0), w2 = where[j].filter((k) => bp[k * 3] * sd >= 0); for (let s = 0; s < ST; s++) { const inn = (x, k) => x.map((v, d) => v + (C0[d] + (d === 0 ? sd * .13 : 0) - v) * k), x = inn(bpos(w1[Math.floor(r() * w1.length)]), .10), y = inn(bpos(w2[Math.floor(r() * w2.length)]), .10), m = [(x[0] + y[0]) / 2, (x[1] + y[1]) / 2, (x[2] + y[2]) / 2], c = inn(m, .72).map((v) => v + (r() - .5) * .10), se = r(); for (let k = 0; k < PT; k++) { A.push(...x); B.push(...y); C.push(...c); a.push((k + r()) / PT, se, i, j); } } }
    for (let s = 0; s < 90; s++) { const k = ['mind', 'cross', 'fills', 'tape', 'book', 'data'][s % 6], w = where[ix(k)].filter((i) => bp[i * 3] > 0), x = bpos(w[Math.floor(r() * w.length)]), se = r(); x[0] *= .55; for (let k2 = 0; k2 < PT; k2++) { A.push(...x); B.push(-x[0], x[1], x[2]); C.push(0, C0[1] - .02 + .05 * r(), C0[2] + (x[2] - C0[2]) * .5); a.push((k2 + r()) / PT, se, 20, 20); } }
    var gFib = geo(P.fib, { A: [new Float32Array(A), 3], B: [new Float32Array(B), 3], C: [new Float32Array(C), 3], a: [new Float32Array(a), 4] }), NF = a.length / 4; }
  { const a = []; for (let i = 0; i < 700; i++) a.push((r() - .5) * 6, (r() - .5) * 6, (r() - .5) * 6 - .6, r() ** 3); var gDust = geo(P.dust, { a: [new Float32Array(a), 4] }), ND = 700; }
  const know = IDS.map((id) => { const x = reg[id]; if (!x) return 0; const s = x.status; return (s.kept || 0) * 2 + (s.known || 0) * 1.3 + (s.waiting || 0) * .8 + (s.rejected || 0) * .5; }), top = Math.max(...know, 1), glow = new Float32Array(know.map((v) => Math.sqrt(v / top)));

  /* ---- targets */
  let W = 0, H = 0, scale = 1, T = {}; const kill = () => { for (const k in T) { const t = T[k]; gl.deleteTexture(t.x); gl.deleteFramebuffer(t.f); } T = {}; };
  function tex(w, h, depth) { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); if (depth) gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, w, h, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, hdr ? gl.RGBA16F : gl.RGBA8, w, h, 0, gl.RGBA, hdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE, null);
    const m = depth ? gl.NEAREST : gl.LINEAR; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, m); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, m); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); if (depth) { gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, x, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); } else gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); return { x, f, w, h }; }
  function size() { const b = cv.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 3) * scale, w = Math.max(2, Math.round(b.width * d)), h = Math.max(2, Math.round(b.height * d)); if (w === W && h === H) return; W = cv.width = w; H = cv.height = h; kill(); T.main = tex(w, h); const dw = Math.min(w, 720), dh = Math.round(h * dw / w); T.dh = tex(dw, dh, 1); T.db = tex(dw, dh, 1); let a = w, c = h; for (let i = 0; i < 5; i++) { a = Math.max(2, a >> 1); c = Math.max(2, c >> 1); T['b' + i] = tex(a, c); } }

  /* ---- life */
  const S = { t: 40, yaw: .62, pitch: .02, wantYaw: .62, wantPitch: .02, vy: 0, vp: 0, gaze: [0, 0], close: still ? .17 : 0, wantClose: .17, open: 0, wantOpen: 0, sel: -1, think: 0, wantThink: 0, act: new Float32Array(12), wantAct: new Float32Array(12), go: [-9, -9, 0, 0], show: still ? 1 : 0, cam: null, touch: 0, idle: 9, blink: 3, blinkAt: 9, frames: 0, low: 0 };
  const base = () => { const asp = W / H, wide = asp > .8; const f = .42; const need = wide ? 3.15 : Math.max(2.02 / asp, 3.6), d = need / (2 * Math.tan(f / 2)); const tw = Math.sin(S.yaw), far = wide ? 1 : 1 + .13 * tw * tw; /* turned to the side a head is longer: step back and keep the whole profile in the picture */ return { t: [tw * (wide ? .1 : .25), wide ? -.32 : 1.30 - need * .5 + (opt.top || .30), 0], a: 0, e: wide ? .02 : .05, d: d * far, f }; };
  function goal() { const b = base(); if (S.wantOpen < .5 || S.sel < 0) return b; const m = mid[S.sel], side = S.side, id = IDS[S.sel], n = [m.n[0] * side, m.n[1], m.n[2]], c = [m.c[0] * side, m.c[1], m.c[2]]; const A = ({ memory: [1.42, -.16], news: [1.50, .02], levels: [1.95, .22] })[id]; let a = A ? A[0] * side : Math.atan2(n[0], n[2]), e = A ? A[1] : clamp(Math.asin(clamp(n[1], -1, 1)), -.35, .75); if (id !== 'options' && Math.abs(a) < .5) a = .5 * side; const asp = W / H, d = clamp((m.far * 2 + .34) / Math.min(asp, .9) / (2 * Math.tan(b.f / 2)) * 1.4, 2.4, 5.4); const p = c; return { t: [p[0], p[1] - d * (asp < .8 ? .115 : .03), p[2]], a, e, d, f: b.f, x: asp < .8 ? 0 : d * .19 }; }
  function bendJ(p) { let [x, y, z] = p; const b = S.breath || 0; y += b * .012; const c = [0, -.78, .05]; let Y = y - c[1], Z = z - c[2]; const s = Math.sin(S.pitch), k = Math.cos(S.pitch); y = Y * k - Z * s + c[1]; z = Y * s + Z * k + c[2] + .02; const s2 = Math.sin(S.yaw), k2 = Math.cos(S.yaw); return [x * k2 + z * s2, y, -x * s2 + z * k2 - .02]; }
  const nrmJ = (n) => { const s = Math.sin(S.pitch), k = Math.cos(S.pitch), y = n[1] * k - n[2] * s, z = n[1] * s + n[2] * k, s2 = Math.sin(S.yaw), k2 = Math.cos(S.yaw); return [n[0] * k2 + z * s2, y, -n[0] * s2 + z * k2]; };
  let VPm = null, Vm = null, eyeAt = [0, 0, 1];
  function step(dt) {
    const k = (s) => still ? 1 : 1 - Math.exp(-dt * s); S.t += dt; S.idle += dt; S.breath = still ? .3 : Math.sin(S.t * 1.05) * .5 + .5;
    const free = S.wantOpen < .5; let y = S.wantYaw, p = S.wantPitch; if (free && !still) { const f = ease((S.idle - 1.5) / 5); y += Math.sin(S.t * .23) * .13 * f; p += Math.sin(S.t * .31 + 1) * .025 * f; } if (!free) { y = 0; p = 0; }
    if (still) { S.yaw = y; S.pitch = p; } else { const w = free ? 4.2 : 3.2; S.vy += ((y - S.yaw) * w * w - 2 * w * S.vy) * dt; S.vp += ((p - S.pitch) * w * w - 2 * w * S.vp) * dt; S.yaw += S.vy * dt; S.pitch += S.vp * dt; }
    S.open = mix(S.open, S.wantOpen, k(3)); S.think = mix(S.think, S.wantThink, k(1.6)); S.show = Math.min(1, S.show + (still ? 1 : dt / 3.4)); for (let i = 0; i < 12; i++) S.act[i] = mix(S.act[i], S.wantAct[i], k(S.wantAct[i] > S.act[i] ? 3.5 : .9));
    let c = S.wantThink > .5 ? 1 : S.wantClose; if (!still && S.wantThink < .5) { S.blinkAt -= dt; if (S.blinkAt < 0) { S.blink = 0; S.blinkAt = 4 + 4.5 * Math.random(); } } S.close = mix(S.close, c, k(2.2)); S.blink += dt; const bl = S.blink < .42 ? Math.sin(Math.PI * clamp(S.blink / .42)) ** 1.5 : 0; S.lid = Math.max(S.close, bl);
    const gx = clamp(S.wantYaw - S.yaw, -.3, .3) - S.yaw * .12, gy = clamp(S.wantPitch - S.pitch, -.2, .2); S.gaze[0] = mix(S.gaze[0], gx, k(9)); S.gaze[1] = mix(S.gaze[1], gy, k(9));
    const g = goal(), m = S.cam || (S.cam = { ...g, t: g.t.slice(), x: g.x || 0 }), q2 = k(2.5); for (let i = 0; i < 3; i++) m.t[i] = mix(m.t[i], g.t[i], q2); m.a = mix(m.a, g.a, q2); m.e = mix(m.e, g.e, q2); m.d = mix(m.d, g.d, q2); m.x = mix(m.x, g.x || 0, q2); m.f = g.f;
    const dir = [Math.sin(m.a) * Math.cos(m.e), Math.sin(m.e), Math.cos(m.a) * Math.cos(m.e)], rt = [Math.cos(m.a), 0, -Math.sin(m.a)], tg = [m.t[0] + rt[0] * m.x, m.t[1], m.t[2] + rt[2] * m.x]; eyeAt = [tg[0] + dir[0] * m.d, tg[1] + dir[1] * m.d, tg[2] + dir[2] * m.d]; Vm = look(eyeAt, tg); S.Pm = persp(m.f, W / H, NEAR, FAR); VPm = mul(S.Pm, Vm);
  }
  function use(p) { gl.useProgram(p.p); const U = p.U, f1 = (k, v) => U[k] && gl.uniform1f(U[k], v); U.uV && gl.uniformMatrix4fv(U.uV, false, Vm); U.uP && gl.uniformMatrix4fv(U.uP, false, S.Pm); U.uPose && gl.uniform4f(U.uPose, S.yaw, S.pitch, S.breath, 0); f1('uT', still ? 40 : S.t); f1('uPx', H / (2 * Math.tan(S.cam.f / 2)) * 1.42); f1('uClose', S.lid); f1('uCalm', still ? 0 : 1); f1('uFocus', S.cam.d - mix(.45, .02, S.open)); f1('uBlur', H * mix(.0022, .010, S.open)); f1('Q', SH.q); f1('DQ', SH.dq); f1('uOpen', S.open); f1('uThink', S.think); f1('uSel', S.sel); f1('uShow', ease(S.show)); U.uG && gl.uniform1fv(U.uG, glow); U.uA && gl.uniform1fv(U.uA, S.act); U.uGo && gl.uniform4fv(U.uGo, S.go); U.uGaze && gl.uniform3f(U.uGaze, S.gaze[0], S.gaze[1], 0); U.uEl && gl.uniform3fv(U.uEl, SH.eye[0]); U.uEr && gl.uniform3fv(U.uEr, SH.eye[1]); U.uC0 && gl.uniform3fv(U.uC0, C0); return p; }
  const bind = (t, u, loc) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, t.x); gl.uniform1i(loc, u); };
  function draw() {
    gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); use(P.mesh); for (const [t, g] of [[T.dh, gHead], [T.db, gCore]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.viewport(0, 0, t.w, t.h); gl.clear(gl.DEPTH_BUFFER_BIT); gl.bindVertexArray(g.v); gl.uniform1f(P.mesh.U.uClose, g === gHead ? S.lid : 0); gl.drawElements(gl.TRIANGLES, g.n, gl.UNSIGNED_SHORT, 0); }
    gl.disable(gl.DEPTH_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, T.main.f); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); let p; const less = S.low ? .72 : 1;
    p = use(P.dust); gl.bindVertexArray(gDust.v); gl.drawArrays(gl.POINTS, 0, ND);
    p = use(P.brain); bind(T.db, 0, p.U.uD); gl.bindVertexArray(gBrain.v); gl.drawArrays(gl.POINTS, 0, NB); use(P.fib); gl.bindVertexArray(gFib.v); gl.drawArrays(gl.POINTS, 0, NF);
    p = use(P.neu); bind(T.db, 0, p.U.uD); gl.bindVertexArray(gNeu.v); gl.drawArrays(gl.POINTS, 0, NN); p = use(P.skin); bind(T.dh, 0, p.U.uD); gl.bindVertexArray(gSkin.v); gl.drawArrays(gl.POINTS, 0, Math.round(NS * less));
    gl.disable(gl.BLEND); gl.bindVertexArray(none); let s = T.main; p = P.down; gl.useProgram(p.p); for (let i = 0; i < 5; i++) { const t = T['b' + i]; gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.viewport(0, 0, t.w, t.h); bind(s, 0, p.U.s); gl.uniform2f(p.U.px, 1 / s.w, 1 / s.h); gl.drawArrays(gl.TRIANGLES, 0, 3); s = t; }
    gl.enable(gl.BLEND); p = P.up; gl.useProgram(p.p); for (let i = 3; i >= 0; i--) { const t = T['b' + i], u = T['b' + (i + 1)]; gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.viewport(0, 0, t.w, t.h); bind(u, 0, p.U.s); gl.uniform2f(p.U.px, 1 / u.w, 1 / u.h); gl.uniform1f(p.U.k, .85); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.disable(gl.BLEND); p = P.end; gl.useProgram(p.p); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); bind(T.main, 0, p.U.s); bind(T.b0, 1, p.U.b); gl.uniform2f(p.U.res, W, H); gl.uniform1f(p.U.uB, .085); gl.drawArrays(gl.TRIANGLES, 0, 3); S.frames++;
  }
  /** a place in the head -> where it is on the page (css px), and how much it faces us */
  function proj(p, n) { const x = bendJ(p), w = VPm[3] * x[0] + VPm[7] * x[1] + VPm[11] * x[2] + VPm[15], b = cv.getBoundingClientRect(); const u = (VPm[0] * x[0] + VPm[4] * x[1] + VPm[8] * x[2] + VPm[12]) / w, v = (VPm[1] * x[0] + VPm[5] * x[1] + VPm[9] * x[2] + VPm[13]) / w; return [(u * .5 + .5) * b.width, (.5 - v * .5) * b.height, w, n ? dot(nrmJ(n), nor(sub(eyeAt, x))) : 1]; }
  /** which region is under the finger (-1: none) */
  function pick(px, py) { let best = -1, bw = 1e9; const face = Math.cos(S.yaw) > .3; for (let i = 0; i < NB; i += 3) { if (face && bp[i * 3 + 1] * q < .04) continue; const s = proj(bpos(i), bnor(i)); if (s[3] < .05) continue; const d = Math.hypot(s[0] - px, s[1] - py); if (d < 13) { const w = s[2] + d * .025; if (w < bw) { bw = w; best = ba[i * 2 + 1]; } } } return best; }
  return { S, IDS, ORDER, mid, know: glow, counts: { skin: NS, brain: NB, fibres: NF, neurons: NN, dust: ND, total: NS + NB + NF + NN + ND }, size, step, draw, proj, pick, gl, setScale(s) { scale = s; W = 0; size(); }, get scale() { return scale; }, px: () => [W, H],
    open(k, side) { S.sel = k; S.side = side || (S.yaw > 0 ? -1 : 1); S.wantOpen = 1; }, close() { S.wantOpen = 0; } };
};
})();
