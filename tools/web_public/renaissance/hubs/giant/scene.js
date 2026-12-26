/* The figure, its nerves, the brain, the city at its feet. All geometry is local; nothing is fetched. */
async function makeScene(canvas, data) {
  const G = makeGL(canvas); if (!G) return null; const { gl, prog, vao } = G;
  // ---- unpack
  const bin = Uint8Array.from(atob(window.FIGURE), (c) => c.charCodeAt(0)); window.FIGURE = null;
  const raw = await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const u = new Uint8Array(raw); let z = 0; while (u[z]) z++; const head = JSON.parse(new TextDecoder().decode(u.subarray(0, z))), buf = raw.slice(z + 1);
  const A = { u2: Uint16Array, i1: Int8Array, u1: Uint8Array }, at = head.at;
  // head[k].d = the figures were stored as steps from one point to the next (d numbers a point; 2-byte ones as all low bytes, then all high): the same mesh in 0.5 MB less
  const get = (k) => {
    const { t, o, n, d } = head[k], T = A[t]; if (!d) return new T(buf, o, n);
    const out = new T(n), b = new Uint8Array(buf, o, t === 'u2' ? 2 * n : n);
    for (let c = 0, i = 0; c < d; c++) for (let j = c, v = 0; j < n; j += d, i++) { if (t === 'u2') { const w = b[i] | b[i + n] << 8; v += (w >>> 1) ^ -(w & 1); } else v += b[i]; out[j] = v; }
    return out;
  };
  const rnd = ((s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; })(20261225);
  const REG = ['tape', 'book', 'levels', 'options', 'clock', 'cross', 'fills', 'risk', 'mind', 'news', 'data', 'memory'];
  const BREATH = `uniform float breath;vec3 br(vec3 p){float k=exp(-pow((p.y-1.30)/.13,2.))*smoothstep(.24,.12,abs(p.x));p.z+=k*breath*.0045*smoothstep(-.05,.10,p.z);p.y+=smoothstep(1.1,1.42,p.y)*breath*.0022;return p;}`;
  // ---- body
  const bP = get('bodyP'), bN = get('bodyN'), bI = get('bodyI'), hb = head.bodyP;
  const bodyVao = vao([{ d: bP, s: 4, t: gl.UNSIGNED_SHORT }, { d: bN, s: 4, t: gl.BYTE, n: 1 }], bI);
  const body = prog(`in vec4 P;in vec4 N;uniform mat4 vp;uniform vec3 lo;uniform float sc;out vec3 q,n;out float ao;${BREATH}
    void main(){q=br(P.xyz/65535.*sc+lo);n=N.xyz;ao=N.w;gl_Position=vp*vec4(q,1);}`,
    `in vec3 q,n;in float ao;uniform vec3 eye,focus;uniform float clear,lit,t;uniform float act[6];out vec4 o;
    void main(){vec3 N=normalize(n),V=normalize(eye-q);float nv=clamp(dot(N,V),0.,1.),f=1.-nv;
      vec3 ice=vec3(.52,.80,1.),vio=vec3(.50,.22,1.),wht=vec3(.86,.90,1.);
      float rim=pow(f,3.4),soft=pow(f,1.5);
      float l1=smoothstep(-.35,1.,dot(N,normalize(vec3(-.80,.42,-.38)))),l2=smoothstep(-.35,1.,dot(N,normalize(vec3(.86,.18,-.42)))),up=smoothstep(-.2,1.,-N.y);
      vec3 c=vec3(.0045,.0030,.0125);
      float A=ao*ao,key=clamp(dot(N,normalize(vec3(-.62,.55,.56)))*.8+.2,0.,1.),fil=clamp(dot(N,normalize(vec3(.85,-.15,.42))),0.,1.);
      float face=smoothstep(1.555,1.585,q.y)*smoothstep(.075,.125,q.z),lowf=face*smoothstep(1.735,1.70,q.y);
      vec3 H=normalize(normalize(vec3(-.55,.35,.62))+V);float spec=pow(clamp(dot(N,H),0.,1.),26.);
      c+=vio*soft*.014*A;                                            // the glass itself
      c+=(vec3(.42,.50,1.)*pow(key,2.6)*.050+vio*pow(fil,2.)*.026)*A*(1.+lowf*2.);
      float kf=clamp(dot(N,normalize(vec3(-.55,.42,.62))),0.,1.),ff=clamp(dot(N,normalize(vec3(.75,-.05,.55))),0.,1.);c+=(vec3(.60,.68,1.)*pow(kf,2.2)*.30+vio*pow(ff,2.5)*.20)*A*A*lowf*(1.-clear);   // the form, like polished stone in the dark
      c+=wht*spec*A*(.022+.16*lowf);
      c+=mix(wht,ice,.55)*rim*l1*1.25*A+vio*rim*l2*1.35*A+vio*rim*.10*A;   // light from behind, both sides
      c+=ice*l1*l1*soft*.060+vio*l2*l2*soft*.085;                     // the form of the muscles
      float low=exp(-max(q.y,0.)*2.3);c+=vio*up*low*.16+vec3(.55,.62,1.)*up*exp(-max(q.y,0.)*7.)*.10; // the city lights it from below
      c+=vio*pow(nv,3.)*.010*smoothstep(1.62,1.2,q.y)*smoothstep(.9,1.2,q.y);
      float a=.90;float near=clear*(1.-smoothstep(.16,.34,distance(q,focus)));  // close to the brain the head turns to clear glass
      c=mix(c,(ice*.32+vio*.4)*pow(f,5.)*.6,near);a*=1.-near*.92;c*=lit;
      float fog=exp(-max(q.y,0.)*16.);c=mix(c,vec3(.010,.007,.026),fog*.6);
      o=vec4(c,a);}`, ['P', 'N']);
  // ---- points of light on the skin
  const SK = 30000, sk = new Float32Array(SK * 7); { const nT = bI.length / 3, cum = new Float32Array(nT), p = (i, k) => bP[i * 4 + k] / 65535 * hb.sc + hb.lo[k]; let s = 0;
    for (let i = 0; i < nT; i++) { const a = [0, 1, 2].map((k) => p(bI[i * 3], k)), b = [0, 1, 2].map((k) => p(bI[i * 3 + 1], k)), c = [0, 1, 2].map((k) => p(bI[i * 3 + 2], k)); s += V3.len(V3.cross(V3.sub(b, a), V3.sub(c, a))) * (a[1] > 1.56 ? 2.4 : 1); cum[i] = s; }
    for (let j = 0; j < SK; j++) { const x = (j + rnd()) / SK * s; let lo = 0, hi = nT - 1; while (lo < hi) { const m = (lo + hi) >> 1; cum[m] < x ? lo = m + 1 : hi = m; } let r = rnd(), q = rnd(); if (r + q > 1) { r = 1 - r; q = 1 - q; } const [a, b, c] = [bI[lo * 3], bI[lo * 3 + 1], bI[lo * 3 + 2]];
      for (let k = 0; k < 3; k++) { sk[j * 7 + k] = p(a, k) * (1 - r - q) + p(b, k) * r + p(c, k) * q; sk[j * 7 + 3 + k] = bN[a * 4 + k] / 127; } sk[j * 7 + 6] = rnd(); } }
  const skinVao = vao([{ d: sk, s: 3, st: 28 }, { d: sk, s: 3, st: 28, o: 12 }, { d: sk, s: 1, st: 28, o: 24 }]);
  const skin = prog(`in vec3 P;in vec3 N;in float R;uniform mat4 vp;uniform vec3 eye,focus;uniform float px,t,lit,clear,still;out vec4 c;${BREATH}
    void main(){vec3 q=br(P)-N*.0004,V=eye-q;float d=length(V);V/=d;float f=1.-clamp(dot(N,V),0.,1.),tw=.72+.28*sin(t*(.4+R*.9)+R*80.);
      float big=step(.965,R),s=(.0007+.0013*big*fract(R*771.))/(px*d);float a=(pow(f,2.2)*.62+.055+big*.10)*tw*lit;a*=1.-clear*(1.-smoothstep(.14,.32,distance(q,focus)))*.93;
      a*=smoothstep(.10,.24,dot(N,V));float m=1.5;a*=min(1.,pow(s/m,1.3))*smoothstep(0.,.10,q.y);gl_PointSize=max(s,m)*2.2;c=vec4(mix(vec3(.55,.34,1.),vec3(.68,.88,1.),step(.45,fract(R*37.))),a);gl_Position=vp*vec4(q,1);gl_Position.z-=.0006*gl_Position.w;}`,
    `in vec4 c;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float g=exp(-dot(p,p)*3.2);o=vec4(c.rgb*c.a*g*1.5,0);}`, ['P', 'N', 'R']);
  // ---- ribbons: every line of light in the picture (nerves, streams, heart line, dendrites, fibres)
  function ribbon(lines) {   // [{p:[[x,y,z]..], r:[..]|n, s:[..], a, b}]
    let n = 0; lines.forEach((l) => { n += l.p.length; }); const v = new Float32Array(n * 2 * 11), ix = new Uint32Array(Math.max(0, (n - lines.length) * 6)); let i = 0, k = 0;
    lines.forEach((l) => { const m = l.p.length; for (let j = 0; j < m; j++) { const a = l.p[Math.max(0, j - 1)], b = l.p[Math.min(m - 1, j + 1)], T = V3.norm(V3.sub(b, a)); for (const sd of [-1, 1]) v.set([...l.p[j], ...T, typeof l.r === 'number' ? l.r : l.r[j], l.s[j], sd, l.a, l.b], (i * 2 + (sd > 0 ? 1 : 0)) * 11); if (j < m - 1) { const q = i * 2; ix.set([q, q + 1, q + 2, q + 1, q + 3, q + 2], k); k += 6; } i++; } });
    const st = 44; return { n: k, v: vao([{ d: v, s: 3, st }, { d: v, s: 3, st, o: 12 }, { d: v, s: 3, st, o: 24 }, { d: v, s: 2, st, o: 36 }], ix) };
  }
  const RV = (body) => `in vec3 P;in vec3 T;in vec3 M;in vec2 I;uniform mat4 vp;uniform vec3 eye;uniform float px,t,rk,minpx;out float x,s,g;flat out vec2 id;out vec3 q;${BREATH}
    void main(){q=br(P);vec3 V=eye-q;float d=length(V);V/=d;vec3 S=cross(T,V);S/=max(length(S),.05);float w=M.x*rk,m=px*d*minpx,W=max(w,m);g=min(1.,pow(w/m,.75));x=M.z;s=M.y;id=I;${body || ''}gl_Position=vp*vec4(q+S*W*M.z*1.7,1);}`;
  const RN = ['P', 'T', 'M', 'I'];
  // nerves
  const nq = get('nerveP'), hn = head.nerveP, ns = get('nerveS'), nl = get('nerveL'), nn = get('nerveN'), chains = []; { let o = 0, i = 0; for (const m of nn) { const p = [], r = [], s = []; for (let j = o; j < o + m; j++) { p.push([0, 1, 2].map((k) => nq[j * 4 + k] / 65535 * hn.sc + hn.lo[k])); r.push(nq[j * 4 + 3] / 65535 * .006); s.push(ns[j] / 65535 * 2.2); } chains.push({ p, r, s, a: nl[o + m - 1], b: Math.max(...r) > .00095 ? 0 : rnd() }); o += m; i++; } }
  const nerveR = ribbon(chains);
  const nerve = prog(RV('g*=mix(.42,1.,smoothstep(-.10,.09,dot(q-vec3(q.x*.96,q.y,.03),V)));'), `in float x,s,g;in vec3 q;flat in vec2 id;uniform float t,gain,still,clear;uniform vec3 eye;uniform float px;uniform float act[6],wl[6];uniform vec4 wave;uniform vec3 focus,heart;out vec4 o;
    float pulse(float dir,float f,float v,float k,float dens){float X=s*f+dir*t*v+k*13.7,c=floor(X),r=fract(X);r=dir>0.?r:1.-r;return step(h21(vec2(c,k*91.+id.x)),dens)*exp(-r*7.)*smoothstep(0.,.05,r);}
    void main(){int L=int(id.x+.5);float A=act[L];float wide=smoothstep(3.,9.,.0026/(px*distance(eye,q)))*(id.y<.0001?1.:0.),core=exp(-x*x*mix(5.,3.2,wide));core*=mix(1.,.30+1.05*pow(abs(cos(x*8.+sin(s*34.)*.9+sin(s*13.)*1.3)),3.),wide);float dir=(L==2||L==3||id.y>.62)?1.:-1.;
      float p=pulse(dir,2.6,.42,id.y,.22+.6*min(A,1.2))+.7*pulse(dir,4.1,.60,id.y+.37,.12+.4*A);
      vec3 vio=vec3(.42,.16,1.),ice=vec3(.45,.80,1.),wht=vec3(.90,.95,1.);
      float trunk=id.y<.0001?1.:0.;
      vec3 c=mix(vio,vec3(.62,.50,1.),trunk*.55)*(.30+trunk*.42)*(1.+.7*A);
      c+=mix(ice,wht,core*.6)*p*(1.0+1.3*trunk)*(.75+.9*A);
      c*=1.-(1.-clear)*.995*smoothstep(1.555,1.58,q.y)*mix(1.,.55,smoothstep(1.70,1.76,q.y));float h=exp(-dot(q-heart,q-heart)/.0022);c+=mix(vio,wht,.35)*h*(.9+2.2*act[0]);
      float w=exp(-pow((s-wave.x)/wave.y,2.))*wave.z*wl[L];c+=mix(ice,wht,core)*w*1.5;
      c*=1.-clear*(1.-smoothstep(.12,.30,distance(q,focus)))*.86;c*=mix(.55,1.,smoothstep(.02,.16,q.y));
      o=vec4(c*core*g*gain,0);}`, RN);
  // data in: strands rise from the city into both palms, finer ones reach the eyes. Decision out: one line from the heart down the avenue
  const streams = [], bez = (a, b, c, d, n) => Array.from({ length: n }, (_, i) => { const t = i / (n - 1), m = 1 - t; return [0, 1, 2].map((k) => m * m * m * a[k] + 3 * m * m * t * b[k] + 3 * m * t * t * c[k] + t * t * t * d[k]); });
  const line = (p, r, a, b, off) => { let s = off || 0; const S = p.map((q, i) => (i ? s += V3.len(V3.sub(q, p[i - 1])) : s)); return { p, r, s: S, a, b }; };
  at.hands.forEach((h, i) => { const sd = i ? -1 : 1; for (let k = 0; k < 74; k++) { const a = rnd() * 6.283, R = .10 + .95 * Math.pow(rnd(), 1.3), g = [h[0] + sd * (.03 + Math.cos(a) * R * (Math.cos(a) < 0 ? .10 : .85)), .002, h[2] - .22 + Math.sin(a) * R * .9]; const e = [h[0] + (rnd() - .5) * .05, h[1] + .012 + rnd() * .02, h[2] + (rnd() - .5) * .05]; streams.push(line(bez(g, [g[0] * .85 + e[0] * .15, .10 + rnd() * .14, g[2] * .85 + e[2] * .15], [e[0] + (rnd() - .5) * .07, e[1] - .30 - rnd() * .2, e[2] + (rnd() - .5) * .07], e, 26), .00022 + .0004 * rnd() * rnd(), 0, rnd())); } });
  at.eyes.forEach((e, i) => { const sd = i ? -1 : 1; for (let k = 0; k < 11; k++) { const g = [sd * (1.5 + rnd() * 1.8), .5 + rnd() * 1.1, -1.2 + rnd() * 1.6], a = [e[0], e[1], e[2] + .012]; streams.push(line(bez(g, [g[0] * .6, g[1] + .3, g[2] * .6 + .1], [e[0] + sd * (.09 + rnd() * .10), e[1] + .015 + rnd() * .05, e[2] + .13 + rnd() * .08], a, 34), .00022, 1, rnd())); } });
  const H = at.heart, land = [.285, .004, .60], out = bez(H, [H[0] + .10, H[1] + .10, H[2] + .34], [.40, .86, .46], land, 110); streams.push(line(out, .0011, 2, 0)); for (let k = 0; k < 6; k++) { const q = rnd() * 6.283; streams.push(line(out.map((p, i) => { const w = .006 * Math.sin(i / 109 * Math.PI); return [p[0] + Math.cos(q + i * .16) * w, p[1] + Math.sin(q + i * .16) * w, p[2]]; }), .00026, 2, .2 + rnd() * .8)); }
  const streamR = ribbon(streams);
  const stream = prog(RV(), `in float x,s,g;in vec3 q;flat in vec2 id;uniform float t,gain,still;uniform vec3 lev;uniform vec4 shot;out vec4 o;
    void main(){float core=exp(-x*x*4.);vec3 vio=vec3(.42,.20,1.),ice=vec3(.45,.80,1.),wht=vec3(.92,.96,1.),c;
      if(id.x<1.5){float X=s*2.4-t*(.34+.22*id.y)+id.y*31.,k=floor(X),r=1.-fract(X);float p=step(h21(vec2(k,id.y*77.)),.55)*exp(-r*5.5)*smoothstep(0.,.05,r);float L=id.x<.5?lev.x:lev.y;
        c=(mix(vio,ice,.35)*.10+mix(ice,wht,core)*p*1.25)*L*(id.x<.5?1.:.42);c*=smoothstep(0.,.05,s);}
      else{float p=exp(-pow((s-shot.x)/shot.y,2.))*shot.z;float X=s*1.5-t*.30,r=1.-fract(X);float q2=exp(-r*6.)*smoothstep(0.,.05,r);c=mix(ice,wht,.6)*(id.y<.001?.40:.10)*lev.z+wht*q2*lev.z*(id.y<.001?.8:.35)+wht*p*5.;}
      o=vec4(c*core*g*gain,0);}`, RN);
  // ---- brain
  const rP = get('brainP'), rN = get('brainN'), rI = get('brainI'), hr = head.brainP, brainVao = vao([{ d: rP, s: 4, t: gl.UNSIGNED_SHORT }, { d: rN, s: 4, t: gl.BYTE, n: 1 }], rI);
  const brain = prog(`in vec4 P;in vec4 N;uniform mat4 vp;uniform vec3 lo;uniform float sc;uniform float reg[12];uniform float sel[12];out vec3 q,n;out float dp,kn,se,ed;${BREATH}
    void main(){q=br(P.xyz/65535.*sc+lo);n=N.xyz;dp=N.w*2.;float R=floor(P.w/256.);ed=(P.w-R*256.)/255.;int i=int(R+.5);kn=reg[i];se=sel[i];gl_Position=vp*vec4(q,1);}`,
    `in vec3 q,n;in float dp,kn,se,ed;uniform vec3 eye;uniform float gain,close,t,dim,xr;out vec4 o;
    float h3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
    float ns(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);vec2 e=vec2(0,1);return mix(mix(mix(h3(i),h3(i+e.yxx),f.x),mix(h3(i+e.xyx),h3(i+e.yyx),f.x),f.y),mix(mix(h3(i+e.xxy),h3(i+e.yxy),f.x),mix(h3(i+e.xyy),h3(i+e.yyy),f.x),f.y),f.z);}
    float fold(vec3 p){vec3 w=vec3(ns(p*70.),ns(p*70.+9.),ns(p*70.+17.))-.5;float a=abs(ns(p*150.+w*2.8)-.5)*2.,b=abs(ns(p*330.+w*5.)-.5)*2.;return smoothstep(0.,.20,a)*.72+smoothstep(0.,.35,b)*.28;}
    void main(){vec3 N=normalize(n),V=normalize(eye-q);float gr=1.;
      if(xr>.5){if(se<.02)discard;float g=1.-abs(dot(N,V));o=vec4((vec3(.10,.42,1.)*.10+vec3(.30,.72,1.)*pow(g,2.4)*.46)*se*gain,0);return;}
      if(close>.01){float e=.0006,a=fold(q);vec3 g=vec3(fold(q+vec3(e,0,0)),fold(q+vec3(0,e,0)),fold(q+vec3(0,0,e)))-a;N=normalize(N-g*.36*close);gr=mix(1.,.42+.58*a,close);}
      float nv=clamp(dot(N,V),0.,1.),f=1.-nv,cre=pow(1.-clamp(dp,0.,1.),1.4);
      vec3 vio=vec3(.40,.15,1.),ice=vec3(.45,.80,1.),wht=vec3(.90,.95,1.);
      float l=smoothstep(-.3,1.,dot(N,normalize(vec3(-.55,.70,.45)))),l2=smoothstep(-.2,1.,dot(N,normalize(vec3(.8,.1,-.5))));
      vec3 col=mix(mix(vio,vec3(.60,.40,1.),l*.5),mix(vec3(.05,.32,1.),vec3(.34,.76,1.),l*l*.8),se);float K=mix(.10,1.,kn*kn);
      col=mix(col,mix(ice,wht,.4),smoothstep(.55,1.,kn)*.45);vec3 c=col*(.03+.34*l*l)*cre*cre*gr*K+vio*.004;
      c+=mix(vio,ice,.55)*pow(f,3.2)*(.40+.4*K)*(.25+.75*cre)+vio*l2*pow(f,2.2)*.28;
      c+=ice*pow(max(dot(reflect(-V,N),normalize(vec3(-.45,.75,.5))),0.),12.)*.075*cre*gr;
      c+=(vec3(.09,.38,1.)*(.05+.62*l*l*l)*cre*cre*gr*gr+ice*pow(f,2.4)*.55*cre*gr)*se;c*=mix(1.,.70,dim*(1.-se));
      c+=mix(vio,ice,se)*(1.-ed)*.10*(1.-dim*.7);
      float up=mix(smoothstep(1.690,1.728,q.y),1.,close);o=vec4(c*gain*up,mix(.40,.95,close)*up);}`, ['P', 'N']);
  const BD = 26000, bd = new Float32Array(BD * 8); for (let i = 0; i < BD; i++) { const T = Math.floor(rnd() * rI.length / 3) * 3, a = rnd(), b = rnd() * (1 - a), w = [a, b, 1 - a - b]; let x = 0, y = 0, z = 0; for (let k = 0; k < 3; k++) { const v = rI[T + k] * 4; x += rP[v] * w[k]; y += rP[v + 1] * w[k]; z += rP[v + 2] * w[k]; } const v = rI[T] * 4; bd.set([x / 65535 * hr.sc + hr.lo[0], y / 65535 * hr.sc + hr.lo[1], z / 65535 * hr.sc + hr.lo[2], rN[v] / 127, rN[v + 1] / 127, rN[v + 2] / 127, rP[v + 3] >> 8, rnd()], i * 8); }
  const dustVao = vao([{ d: bd, s: 3, st: 32 }, { d: bd, s: 3, st: 32, o: 12 }, { d: bd, s: 2, st: 32, o: 24 }]);
  const dust = prog(`in vec3 P;in vec3 N;in vec2 I;uniform mat4 vp;uniform vec3 eye;uniform float px,t,close,dim;uniform float reg[12],sel[12];out vec4 c;${BREATH}
    void main(){vec3 q=br(P)+N*.0003,V=eye-q;float d=length(V);V/=d;float nv=dot(N,V);int g=int(I.x+.5);float R=I.y,tw=.65+.35*sin(t*(.5+R)+R*90.),se=sel[g];float s=(.00028+.0005*step(.94,R))/(px*d),m=1.1;
      float a=smoothstep(.02,.25,nv)*(.16+.5*pow(1.-clamp(nv,0.,1.),1.5))*tw*(.35+.65*reg[g])*mix(1.,.60,dim*(1.-se))*(1.+se*1.6)*(1.+step(.94,R)*1.5);a*=min(1.,s/m+.25)*close;gl_PointSize=max(s,m)*2.3;c=vec4(mix(vec3(.62,.48,1.),vec3(.70,.90,1.),max(se,step(.6,fract(R*41.)))),a);gl_Position=vp*vec4(q,1);gl_Position.z-=.0012*gl_Position.w;}`,
    `in vec4 c;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;o=vec4(c.rgb*c.a*exp(-dot(p,p)*3.),0);}`, ['P', 'N', 'I']);
  // region centres and candidate places for neurons
  const rx = (i) => { const w = rP[i * 4 + 3]; return w >> 8; }, rp = (i) => [0, 1, 2].map((k) => rP[i * 4 + k] / 65535 * hr.sc + hr.lo[k]), byReg = REG.map(() => []); for (let i = 0; i < rP.length / 4; i++) if (rx(i) === 10 || (rN[i * 4 + 3] < 26 && (rP[i * 4 + 3] & 255) > 200)) byReg[rx(i)].push(i);
  // ---- neurons: one per finding, with their own short arms
  const DENS = Math.max(.30, Math.min(1, Math.sqrt(150 / data.regions.reduce((a, r) => a + r.neurons.length, 1)))), neu = [], arms = []; data.regions.forEach((R) => { const g = REG.indexOf(R.id); if (g < 0) return; const c = byReg[g], got = []; const total = R.neurons.length; R.neurons.forEach((nr, j) => { let best = null, bd = -1; for (let k = 0; k < 14; k++) { const v = c[Math.floor(rnd() * c.length)], p = rp(v); const right = j % 2 ? -1 : 1; if (g !== 10 && p[0] * right < 0 && k < 13) continue; let d = 1; for (const q of got) d = Math.min(d, V3.len(V3.sub(p, q.b))); if (d > bd) { bd = d; best = { b: p, v }; } }
      if (!best) return; got.push(best); const nm = [0, 1, 2].map((k) => rN[best.v * 4 + k] / 127), p = V3.add(best.b, V3.mul(nm, .0012 + .0022 * rnd())); const st = nr[2], kind = st === 'kept' ? 3 : st === 'known' ? 2 : st === 'waiting' ? 1 : 0; neu.push([...p, g, kind, rnd()]);
      const m = kind ? 6 : 4; for (let a = 0; a < m; a++) { let q = p.slice(), w = V3.norm(V3.cross(nm, [rnd() - .5, rnd() - .5, rnd() - .5])); const L = [q.slice()]; const len = 5 + Math.floor(rnd() * 5); for (let s = 0; s < len; s++) { w = V3.norm(V3.add(w, [(rnd() - .5) * .9, (rnd() - .5) * .9, (rnd() - .5) * .9])); w = V3.norm(V3.sub(w, V3.mul(nm, V3.dot(w, nm) * .8))); q = V3.add(q, V3.mul(w, .0011)); L.push(q.slice()); } arms.push({ p: L, r: L.map((_, i) => .00022 * (1 - i / L.length * .8)), s: L.map((_, i) => i / (L.length - 1)), a: g, b: kind + rnd() * .9 }); } }); });
  const nf = new Float32Array(neu.flat()), neuVao = vao([{ d: nf, s: 3, st: 24 }, { d: nf, s: 3, st: 24, o: 12 }]);
  const neuron = prog(`in vec3 P;in vec3 I;uniform mat4 vp;uniform vec3 eye;uniform float px,t,close,still;uniform float sel[12];uniform float dim;out vec4 c;out float k;${BREATH}
    void main(){vec3 q=br(P);float d=distance(eye,q);int g=int(I.x+.5);float K=I.y,se=sel[g];k=K;float pu=.5+.5*sin(t*1.1+I.z*6.283);
      float a=(K>2.5?1.6:K>1.5?.72:K>.5?.30+.55*pu:.30)*(g==10?.45:1.)*${DENS.toFixed(3)};a*=mix(1.,.45,dim*(1.-se))*(1.+se*.5)*mix(smoothstep(1.69,1.728,q.y),1.,close);vec3 co=K>2.5?vec3(.96,.98,1.):K>1.5?vec3(.50,.82,1.):K>.5?vec3(.66,.42,1.):vec3(.50,.46,.70);
      float s=(K>2.5?.0034:K>1.5?.0025:K>.5?.0025:.0019)/(px*d);float m=1.3;a*=min(1.,s/m);gl_PointSize=min(max(s,m)*2.4,240.);c=vec4(co,a);gl_Position=vp*vec4(q,1);gl_Position.z-=mix(.002,.006,close)*gl_Position.w;}`,
    `in vec4 c;in float k;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float r=dot(p,p);if(r>1.)discard;float g=exp(-r*26.)*2.4+exp(-r*5.)*.42*(1.-r);o=vec4(c.rgb*c.a*g,0);}`, ['P', 'I']);
  const armR = ribbon(arms);
  const arm = prog(RV('gl_Position=vp*vec4(q,1);'), `in float x,s,g;flat in vec2 id;uniform float t,gain,dim;uniform float sel[12];out vec4 o;void main(){float K=floor(id.y),h=fract(id.y);float se=sel[int(id.x+.5)],core=exp(-x*x*4.);float p=exp(-pow((s-fract(t*.35+h*7.)*1.6+.2)/.16,2.));vec3 c=K>2.5?vec3(.8,.9,1.)*1.1:K>1.5?vec3(.35,.62,1.)*.7:K>.5?vec3(.50,.25,1.)*.65:vec3(.30,.25,.5)*.28;c*=((1.-s*.75)+p*(K>.5?1.4:.2))*${Math.min(1, DENS * 1.7).toFixed(3)};o=vec4(c*core*g*gain*mix(1.,.25,dim*(1.-se)),0);}`, RN);
  // ---- fibres between the regions; the ones between two thinking regions light up
  const cen = at.regions, fib = []; for (let a = 0; a < 12; a++) for (let b = a + 1; b < 12; b++) for (let k = 0; k < 2; k++) { const s1 = rnd() < .5 ? 1 : -1, pick = (g) => { for (let q = 0; q < 12; q++) { const p = rp(byReg[g][Math.floor(rnd() * byReg[g].length)]); if (g === 10 || p[0] * s1 > 0) return p; } return cen[g]; }, p = pick(a), q = pick(b), c = [s1 * (.012 + rnd() * .02), at.brain[1] + .014 + (rnd() - .5) * .03, at.brain[2] + (rnd() - .5) * .04]; const P = bez(p, V3.mix(p, c, .75), V3.mix(q, c, .75), q, 22); fib.push({ p: P, r: .00022, s: P.map((_, i) => i / 21), a: a * 16 + b, b: rnd() }); }
  const fibR = ribbon(fib);
  const fibre = prog(RV(), `in float x,s,g;flat in vec2 id;uniform float t,gain,base;uniform vec4 link;out vec4 o;void main(){float a=floor(id.x/16.),b=id.x-a*16.,core=exp(-x*x*4.);bool f=(a==link.x&&b==link.y),r=(a==link.y&&b==link.x);float S=r?1.-s:s;float p=exp(-pow((S-link.z*1.25+.12-id.y*.08)/.11,2.));float w=exp(-pow((s-fract(t*.11+id.y)*1.4+.2)/.05,2.));
    vec3 c=vec3(.38,.18,1.)*.05*base+vec3(.5,.7,1.)*w*.42*base;if(f||r)c+=(vec3(.45,.78,1.)*.55+vec3(.9,.96,1.)*p*4.)*link.w;o=vec4(c*core*g*gain,0);}`, RN);
  const gs = [...at.eyes.map((e) => [e[0], e[1] - .002, e[2] + .012, .020, 0]), ...at.hands.map((h) => [h[0], h[1] + .012, h[2], .15, 1]), [...at.heart, .17, 2], [at.heart[0], at.heart[1], at.heart[2] + .01, .045, 2], [...land, .10, 3], [...land, .022, 3]], glowV = vao([{ d: new Float32Array(gs.flat()), s: 3, st: 20 }, { d: new Float32Array(gs.flat()), s: 2, st: 20, o: 12 }]);
  const glow = prog(`in vec3 P;in vec2 I;uniform mat4 vp;uniform vec3 eye,lev;uniform float px,clear;out vec4 c;${BREATH}void main(){vec3 q=br(P);float d=distance(eye,q);gl_PointSize=min(I.x/(px*d),1000.);float L=I.y<.5?1.35:I.y<1.5?lev.x*.22:I.y<2.5?lev.z*(I.x<.1?1.1:.26):lev.z*(I.x<.05?1.2:.30);c=vec4(I.y<1.5?vec3(.55,.84,1.):vec3(.80,.78,1.),L*(1.-clear));gl_Position=vp*vec4(q,1);}`,
    `in vec4 c;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float r=dot(p,p);o=vec4(c.rgb*c.a*max(0.,exp(-r*4.5)-.0111),0);}`, ['P', 'I']);
  // ---- city: 1 unit is a kilometre, the figure is 1.8 km tall
  const hash2 = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); }, sm = (x) => x * x * (3 - 2 * x), vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), f = sm(x - i), g = sm(y - j); return (hash2(i, j) * (1 - f) + hash2(i + 1, j) * f) * (1 - g) + (hash2(i, j + 1) * (1 - f) + hash2(i + 1, j + 1) * f) * g; };
  const feet = [[.17, .10], [-.17, .10]], bld = []; for (let X = -60; X <= 60; X++) for (let Z = -84; Z <= 52; Z++) { const x = X * .036 + (X > 0 ? -1 : 1) * 0, zz = Z * .036; if (X === 0) continue; if (feet.some((f) => Math.abs(x - f[0]) < .085 && zz > f[1] - .20 && zz < f[1] + .21)) continue; const d = vn(x * 1.7 + 9, zz * 1.7 + 4), c = vn(x * 5 + 40, zz * 5); if (hash2(X, Z) > .34 + d * .62) continue;
    let h = .005 + .012 * hash2(Z, X) + .085 * Math.pow(Math.max(0, d - .35) * 1.5, 2) * (.3 + c * 1.2) * Math.pow(hash2(X + 7, Z + 3), 2.6) * 3.2; if (zz > .55) h *= Math.max(.22, 1 - (zz - .55) * .75); if (zz < -1.1) h *= 1.25 + Math.min(1.6, -(zz + 1.1) * .8); h = h > .07 ? .07 + (h - .07) * .42 : h; h = Math.min(h, .30); const w = .008 + .006 * hash2(X, Z + 9), e = .008 + .006 * hash2(X + 5, Z); bld.push([x + (hash2(X, Z + 1) - .5) * .006, zz + (hash2(X + 1, Z) - .5) * .006, w, e, h, hash2(X + 3, Z + 5)]); if (h > .03 && hash2(X, Z * 3) > .4) bld.push([x + .001, zz + .001, w * .62, e * .62, h * 1.32, hash2(X + 9, Z + 5)]); }
  bld.sort((a, b) => a[1] - b[1]); let split = bld.findIndex((b) => b[1] > .30); const bf = new Float32Array(bld.flat()), cubeP = [], cubeI = []; const face = (n, a, b, c, d) => { const i = cubeP.length / 6; for (const p of [a, b, c, d]) cubeP.push(...p, ...n); cubeI.push(i, i + 1, i + 2, i, i + 2, i + 3); };
  face([0, 0, 1], [-1, 0, 1], [1, 0, 1], [1, 1, 1], [-1, 1, 1]); face([1, 0, 0], [1, 0, 1], [1, 0, -1], [1, 1, -1], [1, 1, 1]); face([-1, 0, 0], [-1, 0, -1], [-1, 0, 1], [-1, 1, 1], [-1, 1, -1]); face([0, 1, 0], [-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]);
  const cp = new Float32Array(cubeP), ci = new Uint16Array(cubeI), bvao = (from, to) => vao([{ d: cp, s: 3, st: 24 }, { d: cp, s: 3, st: 24, o: 12 }, { d: bf.subarray(from * 6, to * 6), s: 4, st: 24, div: 1 }, { d: bf.subarray(from * 6, to * 6), s: 2, st: 24, o: 16, div: 1 }], ci), farB = bvao(0, split), nearB = bvao(split, bld.length);
  const FOG = `vec3 fogc(float d,vec3 c){return mix(vec3(.0065,.0055,.020),c,exp(-d*.30));}float feet(vec2 p){return exp(-pow(length((p-vec2(.16,.10))*vec2(1.,.7)),1.)*7.)+exp(-pow(length((p-vec2(-.16,.10))*vec2(1.,.7)),1.)*7.);}`;
  const city = prog(`in vec3 P;in vec3 N;in vec4 B;in vec2 H;uniform mat4 vp;out vec3 q,n,l;flat out vec2 h;flat out vec2 sz;void main(){q=vec3(B.x+P.x*B.z,P.y*H.x,B.y+P.z*B.w);n=N;l=vec3(P.x*B.z,P.y*H.x,P.z*B.w);h=H;sz=B.zw;gl_Position=vp*vec4(q,1);}`,
    `in vec3 q,n,l;flat in vec2 h;flat in vec2 sz;uniform vec3 eye;uniform float px,glow,t;out vec4 o;${FOG}
    void main(){float d=distance(eye,q);vec3 c=vec3(.0035,.003,.008);float up=max(n.y,0.);vec3 toF=normalize(vec3(0.,.9,.05)-q);c+=vec3(.30,.16,.8)*max(dot(n,toF),0.)*(.012+feet(q.xz)*.10)*glow;
      if(n.y<.5){vec2 w=vec2(abs(n.x)>.5?l.z:l.x,l.y);float big=step(.80,h11(h.y*57.));vec2 cell=w/mix(vec2(.0019,.0024),vec2(.0030,.0036),big);vec2 id=floor(cell),f=fract(cell);float aa=px*d/.0019;float on=step(mix(.42,.93,h11(h.y*913.)),h21(id+h.y*97.+n.xz*13.));float m=smoothstep(.18,.28+aa*.4,f.x)*smoothstep(.84,.74-aa*.4,f.x)*smoothstep(.22,.32+aa*.4,f.y)*smoothstep(.80,.70-aa*.4,f.y);
        float far=smoothstep(.35,1.1,aa);float win=mix(on*m,.24*(1.-mix(.42,.93,h11(h.y*913.)))+.02,far);vec3 wc=mix(vec3(.62,.80,1.),vec3(.78,.70,1.),h21(id*1.7+h.y));c+=wc*win*(.35+1.6*pow(h21(id+3.3),2.))*mix(1.,.6,big)*mix(1.,.75,far)*step(l.y,h.x*.995);}
      else c+=vec3(.05,.04,.12)*.10;
      o=vec4(fogc(d,c),1);}`, ['P', 'N', 'B', 'H']);
  const gq = new Float32Array([-60, 0, 12, 60, 0, 12, 60, 0, -60, -60, 0, -60]), groundVao = vao([{ d: gq, s: 3 }], new Uint16Array([0, 1, 2, 0, 2, 3]));
  const ground = prog(`in vec3 P;uniform mat4 vp;out vec3 q;void main(){q=P;gl_Position=vp*vec4(P,1);}`, `in vec3 q;uniform vec3 eye;uniform float px,glow,t,halo;out vec4 o;${FOG}
    float road(float x,float w){float f=abs(fract(x/.036+.5)-.5)*.036;return smoothstep(w*1.6,w*.4,f)*min(1.,.0022/w);}
    void main(){float d=distance(eye,q),w=max(.0011,px*d*1.1);float gz=max(.0011,px*d*d/max(eye.y,.02)*1.1);vec2 g=q.xz+vec2(.018,.018);float r=max(road(g.x+.018,w),road(g.y+.018,gz)*.7);float dens=.35+.65*h21(floor(q.xz/.29));
      vec3 c=vec3(.004,.003,.010)+mix(vec3(.20,.24,.52),vec3(.32,.20,.75),h21(floor(q.xz/.5)))*r*1.9*dens*dens*exp(-d*.18)*(.35+.65*smoothstep(.2,.7,h21(floor(q.xz/.036+.5)+3.)));c+=vec3(.30,.13,.85)*feet(q.xz)*.16*glow;
      float ld=length(q.xz-vec2(.285,.60)),rg=fract(t*.16);c+=vec3(.45,.68,1.)*(exp(-ld*16.)*.16+exp(-pow((ld-rg*.55)/.010,2.))*(1.-rg)*(1.-rg)*.20);vec3 dr=q-eye;float L=length(dr),e=dr.y/L;vec3 hz=(vec3(.09,.05,.27)*exp(-abs(e)*22.)*.13+vec3(.20,.26,.60)*exp(-e*e*1600.)*.07)*halo*(1.-exp(-L*.25));o=vec4(fogc(d,c)*mix(1.,.08,1.-exp(-L*.06))+hz,1);}`, ['P']);
  // street lights and far districts
  const LP = 30000, lp = new Float32Array(LP * 5); for (let i = 0; i < LP; i++) { const f = i / LP, dd = f < .35 ? Math.pow(rnd(), .8) * 3.2 : 2.6 + Math.pow(rnd(), 1.7) * 26, z0 = 2 - dd; let x = (rnd() * 2 - 1) * (dd * .62 + .35), zz = z0; if (rnd() < .5) x = Math.round(x / .036) * .036 + .001; else zz = Math.round(zz / .036) * .036 + .001; const k = vn(x * .9 + 30, zz * .9) * .7 + vn(x * 3, zz * 3 + 8) * .3; if (rnd() > Math.pow(k, 1.6) * 2.6) { i--; continue; } lp.set([x, .0012 + rnd() * .0016, zz, rnd(), dd], i * 5); }
  const lightVao = vao([{ d: lp, s: 3, st: 20 }, { d: lp, s: 2, st: 20, o: 12 }]);
  const lights = prog(`in vec3 P;in vec2 I;uniform mat4 vp;uniform vec3 eye;uniform float px,t;out vec4 c;void main(){float d=distance(eye,P),s=(.00115+.0015*step(.93,I.x))/(px*d),m=1.0;float a=min(1.,pow(s/m,1.15));a*=.85+.15*sin(t*.6+I.x*60.);a*=exp(-d*.045)*smoothstep(.25,.9,d);gl_PointSize=max(s,m)*2.4;a*=mix(.55,1.3,step(.5,fract(I.x*17.)));vec3 k=I.x<.55?vec3(.66,.84,1.):I.x<.86?vec3(.60,.42,1.):vec3(1.);c=vec4(k,a*2.0);gl_Position=vp*vec4(P,1);}`,
    `in vec4 c;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;o=vec4(c.rgb*c.a*exp(-dot(p,p)*3.),0);}`, ['P', 'I']);
  // ---- sky: almost black, a thin far glow on the horizon, stars, a breath of light behind the figure
  const sky = prog(`out vec3 r;uniform vec3 bx,by,bz;uniform vec4 fr;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;r=-bz+bx*(p.x+fr.z)*fr.x+by*(p.y+fr.w)*fr.y;gl_Position=vec4(p,1,1);}`,
    `in vec3 r;uniform vec3 eye;uniform float t,halo,px;out vec4 o;
    void main(){vec3 d=normalize(r);float e=d.y;vec3 c=vec3(.0004,.0003,.0011);c+=halo*vec3(.09,.05,.27)*exp(-abs(e)*22.)*.13+halo*vec3(.20,.26,.60)*exp(-e*e*1600.)*.07;
      vec3 to=vec3(0.,clamp(eye.y+d.y/max(length(d.xz),.001)*length(eye.xz),.1,1.62),0.)-eye;float k=1.-dot(normalize(to),d);c+=vec3(.16,.06,.46)*exp(-k*85.)*.022*halo*smoothstep(-.02,.1,e);
      float el=asin(e),ce=cos(el),row=floor(el*70.);vec2 g=vec2(atan(d.x,-d.z)*70.*max(cos((row+.5)/70.),.05),el*70.);vec2 id=floor(g),f=fract(g)-.5;vec2 j=h22(id)-.5;float s=h21(id+7.);float R=length(f-j*.7)/70./px;c+=vec3(.75,.85,1.)*step(.80,s)*exp(-R*R*1.1)*(.10+.9*pow(h21(id+3.),9.))*.42*smoothstep(.05,.45,e);
      o=vec4(c,1);}`);
  // ---- thin clouds that drift across the knees and the chest: they give the figure its size
  const CN = 256, CH = 128, ct = new Uint8Array(CN * CH); for (let y = 0; y < CH; y++) for (let x = 0; x < CN; x++) { let v = 0, a = .5, f = 1; for (let k = 0; k < 6; k++) { v += a * vn(x / 30 * f + k * 17, y / 30 * f + k * 5); a *= .52; f *= 2.05; } const ex = Math.min(1, Math.min(x, CN - 1 - x) / 70), ey = Math.min(1, Math.min(y, CH - 1 - y) / 46); v = Math.max(0, (v - .42) * 2.6) * sm(ex) * sm(ey); ct[y * CN + x] = Math.min(255, v * 255); }
  const ctex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, ctex); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, CN, CH, 0, gl.RED, gl.UNSIGNED_BYTE, ct); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  const cl = [[-.55, .50, -.5, 1.0, .16, .5], [.60, .62, -.6, 1.1, .15, .45], [.1, 1.02, -.7, 1.3, .15, .28], [-.40, .30, .42, .75, .085, .55], [.45, .36, .46, .7, .08, .5], [0, .07, -.35, 1.5, .09, .7], [-.3, .035, .36, .8, .035, .5], [.35, .03, .40, .8, .035, .5]], cf = new Float32Array(cl.flat()), cloudQ = new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), cloudV = (a, b) => vao([{ d: cloudQ, s: 2 }, { d: cf.subarray(a * 6, b * 6), s: 3, st: 24, div: 1 }, { d: cf.subarray(a * 6, b * 6), s: 3, st: 24, o: 12, div: 1 }], new Uint16Array([0, 1, 2, 0, 2, 3])), cloudOrder = { far: cloudV(0, 3), near: cloudV(3, 5), foot: cloudV(5, 8) };
  const cloud = prog(`in vec2 P;in vec3 C;in vec3 S;uniform mat4 vp;uniform vec3 bx;uniform float t;out vec2 uv;out float a;out vec3 q;void main(){q=C+vec3(sin(t*.021+C.y*9.)*.16,0,0)+bx*P.x*S.x+vec3(0,P.y*S.y,0);uv=P*.5+.5;a=S.z;gl_Position=vp*vec4(q,1);}`, `in vec2 uv;in float a;in vec3 q;uniform sampler2D s;uniform float k,t;out vec4 o;void main(){float d=texture(s,uv).r*a*k;float l=exp(-abs(q.x)*2.6);vec3 c=mix(vec3(.010,.010,.026),vec3(.034,.022,.098),l);o=vec4(c*d,d*.55);}`, ['P', 'C', 'S']);

  const on = (n) => gl.enable(n), offf = (n) => gl.disable(n), ADD = () => gl.blendFunc(gl.ONE, gl.ONE), OVER = () => gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA), I32 = gl.UNSIGNED_INT, I16 = gl.UNSIGNED_SHORT;
  const rib = (R) => { gl.bindVertexArray(R.v); gl.drawElements(gl.TRIANGLES, R.n, I32, 0); };
  function draw(S) {   // S: everything the frame needs, see mind.js
    const { vp, eye, px, t } = S, br = { vp, eye, px, t, breath: S.breath, still: S.still ? 1 : 0 }, world = S.world; G.begin(); offf(gl.BLEND); offf(gl.DEPTH_TEST); offf(gl.CULL_FACE); gl.depthMask(false);
    sky.use({ bx: S.bx, by: S.by, bz: S.bz, fr: S.fr, eye, t, halo: S.halo, px }); G.tri(); on(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
    if (world > .01) { gl.depthMask(true); ground.use({ vp, eye, px, t, glow: S.glow, halo: S.halo }); gl.bindVertexArray(groundVao); gl.drawElements(gl.TRIANGLES, 6, I16, 0); on(gl.CULL_FACE); city.use({ vp, eye, px, t, glow: S.glow }); gl.bindVertexArray(farB); gl.drawElementsInstanced(gl.TRIANGLES, 24, I16, 0, split);
      offf(gl.CULL_FACE); gl.depthMask(false); on(gl.BLEND); ADD(); lights.use({ vp, eye, px, t }); gl.bindVertexArray(lightVao); gl.drawArrays(gl.POINTS, 0, LP); OVER(); G.bind(ctex, 0); cloud.use({ vp, bx: S.bx, t, s: 0, k: 1 }); gl.bindVertexArray(cloudOrder.far); gl.drawElementsInstanced(gl.TRIANGLES, 6, I16, 0, 3); }
    // the body: depth first, then the glass
    on(gl.CULL_FACE); gl.depthMask(true); gl.colorMask(false, false, false, false); const bu = Object.assign({ lo: hb.lo, sc: hb.sc, focus: S.focus, clear: S.clear, lit: S.lit, act: S.act }, br); gl.bindVertexArray(bodyVao); body.use(bu); gl.drawElements(gl.TRIANGLES, bI.length, I16, 0); gl.colorMask(true, true, true, true); gl.depthMask(false); on(gl.BLEND); OVER(); gl.drawElements(gl.TRIANGLES, bI.length, I16, 0); offf(gl.CULL_FACE);
    ADD(); skin.use(Object.assign({ focus: S.focus, clear: S.clear, lit: S.lit }, br)); gl.bindVertexArray(skinVao); gl.drawArrays(gl.POINTS, 0, SK);
    offf(gl.DEPTH_TEST); nerve.use(Object.assign({ rk: S.nerveW, minpx: .62, act: S.act, wave: S.wave, wl: S.wl, gain: S.nerve, focus: S.focus, clear: S.clear, heart: at.heart }, br)); rib(nerveR); glow.use(Object.assign({ lev: S.lev, clear: S.clear }, br)); gl.bindVertexArray(glowV); gl.drawArrays(gl.POINTS, 0, gs.length);
    // the brain has its own piece of the depth range, in front of the skin
    on(gl.DEPTH_TEST); gl.depthRange(0, .02); gl.depthMask(true); on(gl.CULL_FACE); OVER(); brain.use(Object.assign({ xr: 0 }, Object.assign({ lo: hr.lo, sc: hr.sc, reg: S.reg, sel: S.sel, gain: S.brain, close: S.close, dim: S.dim }, br)));  gl.bindVertexArray(brainVao); gl.drawElements(gl.TRIANGLES, rI.length, I16, 0); if (S.sel[10] + S.sel[11] > .02) { brain.use(Object.assign({}, Object.assign({ lo: hr.lo, sc: hr.sc, reg: S.reg, sel: S.sel, gain: S.brain, close: S.close, dim: S.dim }, br), { xr: 1, sel: S.sel.map((v, i) => i > 9 ? v : 0) })); offf(gl.DEPTH_TEST); gl.drawElements(gl.TRIANGLES, rI.length, I16, 0); on(gl.DEPTH_TEST); } offf(gl.CULL_FACE); gl.depthMask(false); ADD();
    if (S.close > .02) { dust.use(Object.assign({ reg: S.reg, sel: S.sel, close: S.close, dim: S.dim }, br)); gl.bindVertexArray(dustVao); gl.drawArrays(gl.POINTS, 0, BD); arm.use(Object.assign({ rk: 1, minpx: .55, gain: S.close * .9, sel: S.sel, dim: S.dim }, br)); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-40, -4000); rib(armR); gl.disable(gl.POLYGON_OFFSET_FILL); offf(gl.DEPTH_TEST); fibre.use(Object.assign({ rk: 1, minpx: .5, gain: S.close, base: S.fib, link: S.link }, br)); rib(fibR); on(gl.DEPTH_TEST); }
    neuron.use(Object.assign({ sel: S.sel, dim: S.dim, close: S.close }, br)); gl.bindVertexArray(neuVao); gl.drawArrays(gl.POINTS, 0, neu.length); gl.depthRange(0, 1);
    if (world > .01) { gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); offf(gl.BLEND); on(gl.CULL_FACE); city.use({ vp, eye, px, t, glow: S.glow }); gl.bindVertexArray(nearB); gl.drawElementsInstanced(gl.TRIANGLES, 24, I16, 0, bld.length - split); offf(gl.CULL_FACE); gl.depthMask(false); on(gl.BLEND); ADD(); stream.use(Object.assign({ rk: 1, minpx: .5, gain: S.stream, lev: S.lev, shot: S.shot }, br)); rib(streamR); OVER(); G.bind(ctex, 0); cloud.use({ vp, bx: S.bx, t, s: 0, k: S.cloud }); gl.bindVertexArray(cloudOrder.near); gl.drawElementsInstanced(gl.TRIANGLES, 6, I16, 0, 2); gl.bindVertexArray(cloudOrder.foot); gl.drawElementsInstanced(gl.TRIANGLES, 6, I16, 0, 3); }
    G.end({ seed: S.still ? .5 : (t * 7.3) % 1, bloom: S.bloom, expo: S.expo, foot: S.footShade, fade: S.fade });
  }
  // which region lies under a finger: nearest vertex to the eye within reach
  // where each region is widest on screen: the place its name should point to
  function anchors(vp) { const N = 72, id = new Int16Array(N * N).fill(-1), z = new Float32Array(N * N).fill(1e9), at3 = new Array(N * N), m = vp, X = [], Y = []; let x0 = 9, x1 = -9, y0 = 9, y1 = -9; const out = at.regions.map((c) => c.slice());
    for (let i = 0; i < rP.length; i += 4) { const q = M4.pt(m, [0, 1, 2].map((k) => rP[i + k] / 65535 * hr.sc + hr.lo[k])); X.push(q[0]); Y.push(q[1]); x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); }
    for (let i = 0; i < X.length; i++) { const c = Math.min(N - 1, Math.floor((X[i] - x0) / (x1 - x0) * N)) + N * Math.min(N - 1, Math.floor((Y[i] - y0) / (y1 - y0) * N)), p = [0, 1, 2].map((k) => rP[i * 4 + k] / 65535 * hr.sc + hr.lo[k]), w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]; if (w < z[c]) { z[c] = w; id[c] = rP[i * 4 + 3] >> 8; at3[c] = p; } }
    const score = new Array(12).fill(0); for (let c = 0; c < N * N; c++) { const g = id[c]; if (g < 0) continue; const cx = c % N, cy = (c - cx) / N; let n = 0; for (let b = -5; b <= 5; b++) for (let a = -5; a <= 5; a++) { const u = cx + a, v = cy + b; if (u >= 0 && v >= 0 && u < N && v < N && id[u + v * N] === g) n += 1 / (1 + Math.hypot(a, b)); } if (n > score[g]) { score[g] = n; out[g] = at3[c]; } }
    return out; }
  function pick(vp, x, y, w, h, reach) { let best = -1, bz = 1e9; const m = vp; for (let i = 0; i < rP.length; i += 4) { const a = rP[i] / 65535 * hr.sc + hr.lo[0], b = rP[i + 1] / 65535 * hr.sc + hr.lo[1], c = rP[i + 2] / 65535 * hr.sc + hr.lo[2], W = m[3] * a + m[7] * b + m[11] * c + m[15]; if (W <= 0 || W > bz) continue; const X = ((m[0] * a + m[4] * b + m[8] * c + m[12]) / W * .5 + .5) * w, Y = (.5 - (m[1] * a + m[5] * b + m[9] * c + m[13]) / W * .5) * h; if (Math.abs(X - x) < reach && Math.abs(Y - y) < reach) { bz = W; best = rP[i + 3] >> 8; } } return best; }
  return { G, draw, at, REG, pick, anchors, counts: { bodyTris: bI.length / 3, brainTris: rI.length / 3, nervePoints: nerveR.n / 6, buildings: bld.length, lights: LP, skin: SK, neurons: neu.length } };
}
