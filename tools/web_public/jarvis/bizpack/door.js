// THE DOOR (12-26): the picture of a sales call. A dark street, one shop door, light behind it. How far it stands open IS the owner's mood (0..100 from
// owner.js), nothing else; the light lifts a little with his voice. Raw WebGL2, one triangle, no library. No WebGL, or it is lost: the still stays.
//   const d = mountDoor(canvas, { calm }) -> { warm(0..100, now?), level(0..1), person(female), wide(0..1), stop(), start(), frame() } | null
const FS = `#version 300 es
precision highp float; out vec4 o; uniform vec2 R; uniform float A, L, T, F, Y, D;
const float W=.52, H=2.12; const vec3 ICE=vec3(.60,.83,1.), HOT=vec3(.93,.98,1.);
float hash(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
float rnd(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float n2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); float a=hash(i*1.7), b=hash((i+vec2(1,0))*1.7), c=hash((i+vec2(0,1))*1.7), d=hash((i+1.)*1.7); return mix(mix(a,b,f.x),mix(c,d,f.x),f.y); }
vec2 tip(){ return vec2(-W+2.*W*cos(A), -2.*W*sin(A)); }
// does the line p->q (seen from above) cross the door leaf?
bool leaf(vec2 p, vec2 q){ vec2 a=vec2(-W,0.), r=q-p, s=tip()-a; float k=r.x*s.y-r.y*s.x; if(abs(k)<1e-5) return false; vec2 e=a-p; float t=(e.x*s.y-e.y*s.x)/k, u=(e.x*r.y-e.y*r.x)/k; return t>0.&&t<1.&&u>0.&&u<1.; }
const vec2 MAN=vec2(.15,-1.05);
float see(vec3 p, float j, int n){ // how much of the lit room this point sees through the door
  float s=0.; for(int i=0;i<n;i++){ float u=(float(i)+j)/float(n), v=fract(u*3.7+j); vec3 q=vec3(mix(-1.7,1.9,u), mix(.5,2.6,v), -3.6); float t=p.z/(p.z-q.z); vec3 c=mix(p,q,t);
    if(abs(c.x)>W||c.y>H||c.y<0.) continue; if(leaf(p.xz,q.xz)) continue; vec2 d=q.xz-p.xz; float k=clamp(dot(MAN-p.xz,d)/dot(d,d),0.,1.); float m=length(p.xz+d*k-MAN); if(m<.23&&mix(p.y,q.y,k)<1.76) continue; s+=1.; } return s/float(n); }
float cap(vec2 p, vec2 a, vec2 b, float r){ vec2 e=p-a, d=b-a; return length(e-d*clamp(dot(e,d)/dot(d,d),0.,1.))-r; }
float sm(float a,float b,float k){ float h=clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
float tap(vec2 p, vec2 a, vec2 b, float r, float q){ vec2 e=p-a, d=b-a; float h=clamp(dot(e,d)/dot(d,d),0.,1.); return length(e-d*h)-mix(r,q,h); }
float man(vec2 p){ p.x-=.010*sin(T*.5)*smoothstep(.0,1.6,p.y); float br=.004*sin(T*1.1), g=mix(1.,.88,F);
  float d=length((p-vec2(.006,1.635))*vec2(1.22,.96))-.112; d=sm(d,tap(p,vec2(.0,1.54),vec2(.0,1.44),.050*g,.058*g),.035);                       // head, neck
  float t=sm(tap(p,vec2(-.02,1.455),vec2(-.185*g,1.395+br),.050,.062),tap(p,vec2(.02,1.455),vec2(.185*g,1.405+br),.050,.062),.05);                    // the slope of the shoulders
  t=sm(t,tap(p,vec2(-.07*g,1.33+br),vec2(-.055*g,1.02),.118*g,.098*g),.07); t=sm(t,tap(p,vec2(.07*g,1.33+br),vec2(.055*g,1.02),.118*g,.098*g),.07); t=sm(t,tap(p,vec2(-.055,.93),vec2(.055,.93),mix(.108,.118,F),mix(.108,.118,F)),.05); d=sm(d,t,.04);
  float l=sm(tap(p,vec2(-.082,.90),vec2(-.098,.50),.092,.066),tap(p,vec2(-.098,.50),vec2(-.112,.07),.064,.044),.03), r=sm(tap(p,vec2(.082,.90),vec2(.108,.50),.092,.066),tap(p,vec2(.108,.50),vec2(.135,.07),.064,.044),.03); d=sm(d,min(l,r),.03);   // his weight on one leg
  d=sm(d,tap(p,vec2(-.115,.045),vec2(-.165,.028),.042,.030),.02); d=sm(d,tap(p,vec2(.138,.045),vec2(.192,.028),.042,.030),.02);
  d=sm(d,sm(tap(p,vec2(-.198*g,1.38),vec2(-.265*g,1.13),.058*g,.046*g),tap(p,vec2(-.265*g,1.13),vec2(-.165*g,.93),.046*g,.040*g),.02),.025);              // one hand in the pocket
  d=sm(d,sm(tap(p,vec2(.198*g,1.385),vec2(.335*g,1.185),.058*g,.047*g),tap(p,vec2(.335*g,1.185),vec2(.158,1.545),.045*g,.034*g),.025),.022);              // the other holds the phone
  d=min(d,tap(p,vec2(.128,1.55),vec2(.118,1.665),.024,.022));
  if(F>.5){ d=sm(d,length((p-vec2(.0,1.665))*vec2(1.0,.98))-.125,.03); d=sm(d,tap(p,vec2(-.095,1.60),vec2(-.115,1.42),.045,.030),.03); d=sm(d,length(p-vec2(-.02,1.79))-.045,.02); } return d; }
vec3 room(vec3 p, vec3 v){ float t=(-3.8-p.z)/v.z; vec3 q=p+v*t; float g=exp(-pow(length((q.xy-vec2(.15,1.55))*vec2(.55,.75)),2.)); vec3 c=mix(ICE*.80,HOT*2.6,g); if(q.y<0.){ float k=-p.y/v.y; vec3 f=p+v*k; c=mix(ICE*.34,HOT*1.5,exp(-pow((f.z+2.4)*.75,2.))*exp(-f.x*f.x*.5)); } return c*(.92+.30*L); }
vec3 through(vec3 p, vec3 v){ // past the wall plane at p
  vec2 e=vec2(-W,0.), s=tip()-e, r=v.xz; float k=r.x*s.y-r.y*s.x; vec2 a=e-p.xz; float t=(a.x*s.y-a.y*s.x)/k, u=(a.x*r.y-a.y*r.x)/k;
  if(abs(k)>1e-5&&t>-.08&&u>-.06&&u<1.){ vec3 h=p+v*t; float ea=.9*length(h-vec3(.42,1.34,5.6))/(R.y*D)+.004; float edge=smoothstep(1.-ea*3.,1.,u); float pan=max(abs(u-.5)-.33,abs(h.y-1.45)-.42), pb=max(abs(u-.5)-.33,abs(h.y-.55)-.30); float ln=smoothstep(.012,.0,abs(min(pan,pb))); vec3 c=vec3(.012,.018,.028)*(1.+.8*h.y)+ln*vec3(.012,.020,.030); float kn=length(vec2((u-.90)*2.*W,h.y-1.02)); c+=smoothstep(.034,.026,kn)*vec3(.10,.15,.20); return c+edge*ICE*.55*smoothstep(0.,.1,A); }
  float tm=(MAN.y-p.z)/v.z; vec3 m=p+v*tm; float d=man(vec2(m.x-MAN.x,m.y)); vec3 bg=room(p,v); float w=.006; float in_=smoothstep(w,-w,d); vec3 rim=HOT*exp(-abs(d)*120.)*.55; return mix(bg,vec3(.010,.016,.026)+rim,in_); }
void main(){ vec2 f=gl_FragCoord.xy, uv=(f-vec2(.5*R.x,.5*R.y))/R.y; uv.y-=Y; vec3 ro=vec3(.42,1.34,5.6), ta=vec3(.0,1.02,0.), z=normalize(ta-ro), x=normalize(cross(z,vec3(0,1,0))), y=cross(x,z); float zoom=D; vec3 v=normalize(z*zoom+x*uv.x+y*uv.y);
  float j=rnd(f+vec2(3.,7.)); vec3 c=vec3(0.); float tw=-ro.z/v.z, tf=v.y<0.?-ro.y/v.y:1e5, t=min(tw,tf); vec3 p=ro+v*t;
  if(tw<tf){ float fr=max(abs(p.x)-W,p.y-H), aa=.8*t/(R.y*zoom), k=smoothstep(-aa,aa,fr); vec3 wl=vec3(0.); if(k>0.){ float br=.35+.65*n2(vec2(p.x*7.,p.y*16.)); wl=vec3(.0085,.012,.019)*br*exp(-.05*p.x*p.x); float open=smoothstep(.02,.9,A); wl+=ICE*.09*open*exp(-max(p.y,0.)*1.7)*exp(-p.x*p.x*.35);
      wl=mix(vec3(.020,.029,.043)*(1.+.6*smoothstep(.085,.0,fr)),wl,smoothstep(.085-aa,.085+aa,fr)); wl+=ICE*(exp(-max(fr,0.)*13.)*.20+exp(-max(fr,0.)*3.2)*.045)*open; }
    c=k<1.?mix(through(p,v),wl,k):wl; }
  else { float s=see(p+vec3(0,.002,0),j,30); float fall=1./(1.+p.z*p.z*.16); float tex=.75+.5*n2(p.xz*vec2(3.1,2.3))-.10*n2(p.xz*17.); c=ICE*s*fall*3.4*tex*(.85+.35*L)+vec3(.004,.006,.010);
    vec3 r=reflect(v,vec3(0,1,0)); r.xz+=(vec2(hash(f*1.3),hash(f*1.7))-.5)*.02; float k=-p.z/r.z; vec3 q=p+r*k; float fre=.05+.55*pow(1.-max(-v.y,0.),4.); if(r.z<0.&&abs(q.x)<W&&q.y<H) c+=through(q,normalize(r))*fre*.55; }
  float vol=0.; float m=min(t,9.); for(int i=0;i<9;i++){ float s=(float(i)+rnd(f+float(i)*5.3))/9.*m; vec3 q=ro+v*s; if(q.z<.02) continue; vol+=see(q,fract(j+float(i)*.37),3)*exp(-q.z*.42)*(.65+.7*n2(q.xy*1.4+vec2(T*.03,-T*.02))); }
  c+=ICE*vol/9.*m*.115*(.9+.4*L);
  float du=0.; for(int i=0;i<14;i++){ float a=float(i); vec3 q=vec3(sin(a*7.1+T*.045)*1.0+.3, mod(a*.37+T*.018*(.5+fract(a*.61)),2.3), .3+fract(a*.43)*2.2); vec3 e=q-ro; float zz=dot(e,z); vec2 s=vec2(dot(e,x),dot(e,y))/zz*zoom; float d=length(uv-s)*R.y; du+=smoothstep(1.9,.2,d/(R.y/620.))*see(q,.5,2); } c+=HOT*du*.32;
  c=1.-exp(-c*1.45); c*=1.-.32*dot(uv*vec2(.8,.6),uv*vec2(.8,.6))*2.; c+=(j-.5)/255.*1.6; o=vec4(pow(max(c,0.),vec3(.86)),1.); }`;
export function mountDoor(cv, opt) {
  const o = opt || {}, gl = cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'default', preserveDrawingBuffer: !!o.keep }); if (!gl) return null;
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; }, pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, '#version 300 es\nvoid main(){ vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.); gl_Position=vec4(p,0.,1.); }')); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null; gl.useProgram(pr); const U = {}; 'R A L T F Y D'.split(' ').forEach((k) => { U[k] = gl.getUniformLocation(pr, k); });
  let want = 0.3, a = o.warm != null ? open(o.warm) : 0.05, va = 0, lv = 0, lw = 0, fem = 0, yy = 0.02, wy = 0.02, dd = 1.55, wd = 1.55, on = false, id = 0, last = 0, t0 = 0, slow = 0, q = 1, dead = false;
  function open(w) { return 0.045 + 1.33 * Math.pow(Math.max(0, Math.min(100, w)) / 100, 1.25); }
  const size = () => { const r = cv.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1) * 0.9 * q, w = Math.max(2, Math.round(r.width * dpr)), h = Math.max(2, Math.round(r.height * dpr)); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } };
  const draw = () => { size(); gl.viewport(0, 0, cv.width, cv.height); gl.uniform2f(U.R, cv.width, cv.height); gl.uniform1f(U.A, a); gl.uniform1f(U.L, lv); gl.uniform1f(U.T, t0); gl.uniform1f(U.F, fem); gl.uniform1f(U.Y, yy); gl.uniform1f(U.D, dd); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  const tick = (ts) => { if (!on || dead) return; id = requestAnimationFrame(tick); const busy = Math.abs(want - a) > 0.002 || lw > 0.01 || lv > 0.01 || Math.abs(wy - yy) > 0.001; if (!busy && ts - last < 32) return; const raw = last ? ts - last : 16, dt = Math.min(0.05, raw / 1000); last = ts;
    const heavy = raw > 90; if ((busy && raw > 24 || heavy) && raw < 4000) { slow += heavy ? 7 : 1; if (slow > 20) { slow = 0; if (q > 0.55) q -= 0.15; else if (heavy) { on = false; dead = true; cancelAnimationFrame(id); cv.dispatchEvent(new Event('door:lost')); return; } } } else   // a computer without 3D drawing keeps the still picture
      slow = Math.max(0, slow - 1);
    va += ((want - a) * 26 - va * 10.4) * dt; a += va * dt; lv += (lw - lv) * Math.min(1, dt * 7); yy += (wy - yy) * Math.min(1, dt * 5); dd += (wd - dd) * Math.min(1, dt * 5); t0 += dt; draw(); };
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); dead = true; cv.dispatchEvent(new Event('door:lost')); });
  const api = { warm(w, now) { want = open(w); if (now || o.calm) { a = want; va = 0; if (!on) draw(); } }, level(x) { lw = Math.max(0, Math.min(1, x)); }, person(f) { fem = f ? 1 : 0; if (!on) draw(); }, place(y, d, now) { wy = y; wd = d; if (now || o.calm) { yy = y; dd = d; if (!on) draw(); } },
    start() { if (on || dead) return; if (o.calm) { draw(); return; } on = true; last = 0; id = requestAnimationFrame(tick); }, stop() { on = false; cancelAnimationFrame(id); }, frame: draw, get dead() { return dead; }, get angle() { return a; } };
  return api;
}
