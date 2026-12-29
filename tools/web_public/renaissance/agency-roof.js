// THE ROOF ON THE AGENCY TAB (night 12-28): one quad, one fragment shader, no picture files, no library. Every call he logs lays one shingle:
// 15 make a course (a day), 14 courses reach the ridge (the plan's calls for a first client). mount(cv, box) draws it into the canvas; the box
// says where the roof lies (its bottom is the eave, its width one course). It draws on demand and then stops; only rain or snow keeps it going,
// 30 a second. On a phone that cannot keep up it uses fewer pixels. Without WebGL it returns null and the plain roof in agency-one.css stays.
export const COURSE = 15, COURSES = 14, FULL = COURSE * COURSES;
/** how high a course stands on the screen, counted in course heights above the eave */
export const rise = (y) => y / (1 + PER * y);
const PER = .047;
export const RT = 14.4 / (1 + PER * 14.4);      // the lean of the roof, and how many course heights the ridge stands above the eave on the screen
const FS = `precision highp float;
uniform vec2 R;uniform float S,PX,PW,X0,YB,RT,SPX,T,day,N,N0,NG,chalk,fly,hit,hour,rain,snow,lx,ly,wake;
#define PI 3.14159265
float h1(vec2 a){a=fract(a*vec2(123.34,456.21));a+=dot(a,a+45.32);return fract(a.x*a.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y);}
const float PER=.047;
// piece of a course: x = index, y = 0..1 across it
vec2 piece(vec2 p){float r=floor(p.y),x=p.x/PW,i=floor(x),f=x-i;float a=(h1(vec2(i,r)+3.7)-.5)*.46,b=1.+(h1(vec2(i+1.,r)+3.7)-.5)*.46;
 if(f<a){b=a;i-=1.;f+=1.;a=(h1(vec2(i,r)+3.7)-.5)*.46;b+=1.;}else if(f>b){a=b-1.;i+=1.;f-=1.;b=1.+(h1(vec2(i+1.,r)+3.7)-.5)*.46;}
 return vec2(i,(f-a)/(b-a));}
float laid(float i,float r){if(r<0.)return 0.;return step(r*15.+clamp(i,-.4,14.4)+.5,N);}
float tab(vec2 id){return step(.45,h1(id+vec2(1.7,2.)));}
// height above the deck; m: 0 felt, 1 shingle face, 2 the part of a course the next one will cover
float H(vec2 p,out float m,out vec2 id){
 float r=floor(p.y),f=p.y-r;vec2 q=piece(p);float on=laid(q.x,r);id=vec2(q.x,r);
 if(on>.5){m=1.;float k=tab(id);
  float gap=smoothstep(.0,.03,min(q.y,1.-q.y)*PW);
  float cut=mix(.13,.0,k)+.05*h1(id+4.4);return mix(.030,.050+.060*k,smoothstep(cut-.012,cut+.012,f))*(1.-.66*f)*(.30+.70*gap);}
 vec2 u=vec2(p.x,p.y-1.);vec2 w=piece(u);
 if(laid(w.x,r-1.)>.5){m=2.;id=vec2(w.x,r-1.);return .030*(1.-.5*f)*step(f,.94);}
 m=0.;return 0.;}
vec3 felt(vec2 p,float fw,out float cap){
 vec3 c=mix(vec3(.128,.128,.132),vec3(.705,.708,.715),day);
 float wv=(h1(floor(p*vec2(64.,64.)))-.5)*smoothstep(.03,.008,fw);c*=1.+wv*.10;
 float wr=vn(p*vec2(.55,1.6))+.5*vn(p*vec2(1.7,4.)+4.);c*=.93+.09*wr;
 float ln=abs(fract(p.y+.5)-.5);c=mix(c,mix(vec3(.17,.20,.26),vec3(.62,.65,.70),day),smoothstep(fw*1.6+.012,.006,ln)*.55);           // the printed lines
 float sm=abs(fract(p.y/5.+.28)-.5)*5.;c*=1.-.20*smoothstep(.10,.0,sm)*step(.5,fract(p.y/5.+.28));
 vec2 g=vec2(p.x/(PW*3.)+.5*mod(floor(p.y/2.5),2.)+.25,p.y/2.5+.31),d=(fract(g)-.5)*vec2(PW*3.,2.5);float l=length(d);cap=smoothstep(.115+fw,.115,l);
 c=mix(c,mix(vec3(.23,.085,.070),vec3(.86,.43,.36),day)*(.75+.5*smoothstep(-.12,.12,d.y-d.x))*(1.-.35*smoothstep(.03,.0,abs(l-.055))),cap);
 c*=1.-.35*smoothstep(.20,.11,length(d+vec2(-.02,.035)))*(1.-cap);
 return c;}
// the sky, and Frederick on the skyline: hills, trees, the clustered spires
float spire(vec2 q,float x,float w,float h,float t){q.x-=x;float e=1.2/S,b=smoothstep(w+e,w-e,abs(q.x))*step(q.y,h*t),k=w*1.25*(1.-(q.y-h*t)/(h*(1.-t)));return max(b,smoothstep(k+e,k-e,abs(q.x))*step(h*t,q.y)*step(q.y,h*1.02));}
vec3 sky(vec2 px){float ry=YB-RT*S,g=clamp((ry-px.y)/ry,0.,1.);
 vec3 nt=mix(vec3(.93,.40,.30),vec3(.46,.19,.17),smoothstep(0.,.17,g));nt=mix(nt,vec3(.070,.085,.125),smoothstep(.10,.42,g));nt=mix(nt,vec3(.010,.018,.036),smoothstep(.34,.86,g));
 vec3 dy=mix(vec3(.985,.945,.93),vec3(.80,.865,.945),smoothstep(0.,.42,g));dy=mix(dy,vec3(.655,.765,.915),smoothstep(.4,1.,g));
 vec2 u=vec2((px.x-R.x*.5)/S,(ry-px.y)/S);
 float cl=vn(vec2(u.x*.16+T*.004,u.y*.9))*.6+vn(vec2(u.x*.42-T*.006,u.y*2.1)+9.)*.4;cl=smoothstep(.48,.86,cl)*smoothstep(.02,.14,g)*(1.-smoothstep(.30,.62,g));
 nt=mix(nt,vec3(.62,.27,.22),cl*.42);dy=mix(dy,vec3(1.),cl*.75);
 float st=max(rain,snow*.8);vec3 gn=mix(vec3(.205,.215,.245),vec3(.030,.036,.050),smoothstep(0.,.62,g))+cl*.035,gd=mix(vec3(.815,.835,.865),vec3(.660,.700,.755),smoothstep(0.,.8,g))+cl*.05;
 vec3 c=mix(mix(nt,gn,st*.88),mix(dy,gd,st*.9),day);
 float hill=1.05+.75*vn(vec2(u.x*.14+2.,1.))+.12*vn(vec2(u.x*.9,3.));c=mix(c,mix(mix(vec3(.19,.095,.100),vec3(.090,.098,.118),st),vec3(.72,.77,.85)*(1.-.12*st),day),smoothstep(.05,-.05,u.y-hill)*.92);
 vec2 q=u;q.x-=SPX;float sp=max(max(spire(q,-1.9,.20,2.9,.46),spire(q,-.75,.26,3.7,.44)),max(max(spire(q,.55,.21,2.7,.48),spire(q,1.5,.27,3.95,.43)),spire(q,2.5,.19,2.55,.5)));
 vec3 tw=mix(vec3(.040,.036,.046),vec3(.50,.55,.64),day);c=mix(c,tw,sp);
 vec2 wq=q-vec2(0.,.95);float wn=max(max(step(abs(wq.x+1.9),.055),step(abs(wq.x+.75),.07)),max(max(step(abs(wq.x-.55),.055),step(abs(wq.x-1.5),.07)),step(abs(wq.x-2.5),.05)))*step(abs(wq.y),.20);c=mix(c,mix(vec3(1.,.56,.46),vec3(.36,.41,.50),day),wn*.95);
 float tr=.42+.42*vn(vec2(u.x*1.3,7.))+.20*vn(vec2(u.x*4.2,2.));c=mix(c,mix(vec3(.018,.021,.030),vec3(.36,.43,.47),day),smoothstep(.05,-.05,u.y-tr));
 return c;}
vec3 ridge(vec3 c,vec2 p,float tp){float i=floor(p.x/(PW*.9)),f=fract(p.x/(PW*.9));vec3 a=mix(vec3(.050,.055,.075),vec3(.30,.31,.34),day)*(.8+.4*h1(vec2(i,77.)));a*=1.-.5*smoothstep(.10,.0,f);a*=.75+.5*smoothstep(0.,.4,tp);float on=step(209.5,N);return mix(mix(vec3(.07,.075,.10),vec3(.52,.53,.55),day),a,on)*(1.-.0*snow)+snow*mix(.10,.35,day);}
vec3 shade(vec2 px){
 float y=(YB-px.y)/S,yy=y/(1.-PER*min(y,20.)),sc=1.+PER*max(yy,-6.);vec2 p=vec2(((px.x-R.x*.5)/S)*(1.+PX*max(yy,-6.))+(R.x*.5-X0)/S,yy);
 float fw=sc/S;
 vec3 bg=mix(vec3(0.),vec3(1.),day);if((YB-px.y)/S>RT+.05)return sky(px);
 float m;vec2 id;float h=H(p,m,id);
 float gr=h1(floor(p*86.)),gs=h1(floor(p*43.)+7.),fine=smoothstep(.034,.012,fw);
 vec3 alb;float rough=0.,cap=0.;
 if(m>.5){float a=h1(id+21.),b=h1(id*1.7+2.),f=fract(p.y);
  alb=mix(vec3(.150,.158,.176),vec3(.232,.240,.262),a);alb=mix(alb,vec3(.258,.244,.248),step(.86,b)*.7);alb=mix(alb,vec3(.120,.134,.165),step(b,.18)*.7);
  float k=tab(id);alb*=mix(.80,1.06,k);
  alb*=mix(1.06,.62,smoothstep(.30,1.,f));
  alb*=1.+((gr-.5)*.46+(gs-.5)*.30)*fine;alb+=step(.972,gr)*.07*fine;alb=mix(alb,vec3(dot(alb,vec3(.34))),.42*(1.-day));
  float now=step(N0-.5,id.y*15.+clamp(id.x,0.,14.))*step(m,1.5);alb=mix(alb,mix(vec3(.46,.150,.110),vec3(.52,.185,.135),a)*mix(.80,1.06,k)*(1.+(gr-.5)*.5*fine),now*.62);
  if(m>1.5){alb*=.62;alb=mix(alb,vec3(.03),smoothstep(.05,.03,abs(f-.16))*step(.35,fract(p.x*3.2))*.75);}
  alb*=mix(1.35,1.45,day);
 }else alb=felt(p,fw,cap);
 // light: by day the sun crosses the roof, by night one work lamp stands where the next shingle goes
 vec2 lp=vec2(lx,ly)-p;float ld=length(lp*vec2(1.,1.15));
 vec2 sd=normalize(vec2(mix(-1.25,1.25,hour),1.));
 vec2 dir=mix(normalize(lp+1e-4),sd,day);float slope=mix(1.25/(ld+.9),.50,day);
 float sh=0.;float m2;vec2 i2;
 for(int k=1;k<8;k++){float s=float(k)*.034*(1.+float(k)*.16);float o=H(p+dir*s,m2,i2)-h-slope*s;sh=max(sh,smoothstep(.0,.022,o)*(1.-float(k)*.07));}
 // the butt edge that faces us, and the dark line under it
 float e=max(fw*1.1,.02);float up=H(p+vec2(0.,e),m2,i2),dn=H(p-vec2(0.,e),m2,i2),lf=H(p-vec2(e,0.),m2,i2),rt=H(p+vec2(e,0.),m2,i2);
 vec3 nn=normalize(vec3((lf-rt)/(2.*e)*.5,(dn-up)/(2.*e)*.5,1.));nn.xy+=(vec2(gr,gs)-.5)*.34*fine*step(.5,m);nn=normalize(nn);
 float ao=1.-.55*clamp((up-h)*9.,0.,1.)-.25*clamp((max(lf,rt)-h)*9.,0.,1.);
 vec3 L=normalize(vec3(dir,slope)),V=normalize(vec3(0.,-.45,1.));float di=max(dot(nn,L),0.),sp=pow(max(dot(nn,normalize(L+V)),0.),26.);
 float wet=max(rain,snow*.4);alb*=1.-.42*wet*step(.5,m);
 vec3 moon=vec3(.36,.58,.86)*(.50+.55*nn.y+.42*nn.z)*.80;
 float fall=1./(1.+ld*ld*.060);fall*=fall;
 vec3 lamp=mix(vec3(1.,.36,.25),vec3(1.,.67,.58),smoothstep(5.,.3,ld))*fall*6.2*wake;
 vec3 nt=alb*(moon*ao+lamp*di*(1.-sh*.92)*ao)+lamp*sp*(.012+.20*wet)*step(.5,m)*(1.-sh);
 vec3 dy=alb*(vec3(.52,.57,.66)*ao+vec3(.98,.95,.93)*di*1.12*(1.-sh*.80))+vec3(1.)*sp*(.02+.2*wet)*step(.5,m)*(1.-sh);
 vec3 c=mix(nt,dy,day);
 // snow lies on it, thinner under each edge; rain only wets it
 float cv=.34+.42*vn(p*vec2(.8,1.3))+.30*(1.-fract(p.y))*step(.5,m),sn=snow*mix(cv,smoothstep(-.10,.10,cv-gr*.75-gs*.25),fine)*smoothstep(-.01,.05,p.y);c=mix(c,mix(vec3(.19,.23,.31)+lamp*.15,vec3(.90,.925,.96),day),sn*.86);
 // chalk: today's line, today's shingles still to lay, and the next one
 float row=floor(N/15.),nx=N-row*15.,dust=vn(p*vec2(26.,60.))*.7+.5*h1(floor(p*50.)),top=floor((max(NG,N+1.)-1.)/15.)+1.;
 vec3 ch=mix(vec3(1.,.50,.42),vec3(.74,.22,.13),day);
 for(int k=0;k<2;k++){float y=top-float(k);if(y>row+.5){float g=chalk>.999?1.:step(p.x,(nx+chalk*18.)*PW);c=mix(c,ch,(smoothstep(fw*1.2+.026,.004,abs(p.y-y))*clamp(dust,0.,1.)*.92+smoothstep(.16,0.,abs(p.y-y))*.10)*g*(1.-step(.5,m)*.35));}}
 {float r0=floor(p.y);vec2 q=piece(p);float n=r0*15.+q.x;if(r0>=0.&&q.x>-.5&&q.x<14.5&&n>N-.5&&n<max(NG,N+1.)-.5){
  float nxt=step(abs(n-N),.1),b=min(min(q.y,1.-q.y)*PW,min(fract(p.y),1.-fract(p.y))),on=smoothstep(0.,1.,chalk*18.-(n-N));
  c=mix(c,ch,max(smoothstep(mix(.050,.080,nxt)+fw,mix(.030,.045,nxt),b)*mix(.62*clamp(dust+.15,0.,1.),.96,nxt),.14*nxt)*on);}}
 // the shingle in the air, its shadow, and the dust when it lands
 vec2 cn=vec2((nx+.5)*PW,row+.5);
 if(fly>0.){float l=1.-fly;vec2 d=abs(p-cn-vec2(l*.35,-l*.25))-vec2(PW*.5,.5);c*=1.-.62*smoothstep(.05+l*.7,-.05-l*.25,max(d.x,d.y));
  vec2 u=p-cn-vec2(0.,l*2.5);float an=l*.34;u=mat2(cos(an),-sin(an),sin(an),cos(an))*u/(1.+l*.8);float b=max(abs(u.x)-PW*.5,abs(u.y)-.5);
  float g2=h1(floor(u*86.+40.));vec3 f=mix(vec3(.46,.150,.110),vec3(.52,.185,.135),.5)*(1.+(g2-.5)*.6*fine)*mix(1.1,.75,u.y+.5)*mix(vec3(1.05,1.10,1.15),vec3(1.75),day);f+=.10*smoothstep(.05,.0,abs(u.y+.47));c=mix(c,f,smoothstep(fw,-fw,b));}
 if(hit>0.){float hr=floor((N-1.)/15.);vec2 d=p-vec2((N-1.-hr*15.+.5)*PW,hr+.5);float rr=length(d*vec2(.8,1.)),w=(1.-hit)*2.6;c+=ch*(smoothstep(.45,0.,abs(rr-w))*.55*dust+smoothstep(1.2,.0,rr)*.30)*hit*hit*mix(1.,-.35,day);}
 // the eave
 if(p.y<0.){float q=-p.y;vec3 mt=mix(vec3(.30,.34,.42),vec3(.93,.94,.96),day);vec3 ev=mt*(q<.10?.95:q<.30?.52+.4*smoothstep(.30,.10,q):mix(.12,.62,day));ev=mix(ev,ev+lamp*.10*(q<.30?1.:.2),1.-day);ev=mix(ev,bg,smoothstep(.30,mix(.75,.62,day),q));c=ev;}
 // the ridge and the sky behind it
 float tp=p.y-14.;if(tp>0.){c=mix(ridge(c,p,tp),sky(px),smoothstep(.40,.40+fw*2.,tp));}
 return c;}
float fall(vec2 u,float sp,float ln,float th,float seed){u.x+=u.y*.10;vec2 g=vec2(u.x,u.y*ln-T*sp);vec2 i=floor(g);g.y+=h1(vec2(i.x,seed))*7.;i=floor(g);vec2 f=fract(g);float a=h1(i+seed);return step(.80,a)*smoothstep(th,0.,abs(f.x-.2-.6*h1(i.yx+seed)))*smoothstep(0.,.25,f.y)*smoothstep(1.,.45,f.y);}
float flake(vec2 u,float sp,float seed){u.y-=T*sp;u.x+=.35*sin(u.y*.8+seed);vec2 i=floor(u),f=fract(u)-.5-.6*(vec2(h1(i+seed),h1(i.yx+seed*2.))-.5);return step(.62,h1(i+seed*3.))*smoothstep(.115,.03,length(f));}
void main(){vec2 px=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y);vec3 c=shade(px);
 float U=R.x/max(390.,R.x/2.6),fd=smoothstep(YB+S*.2,YB-S*1.2,px.y);vec2 w=px/U;
 if(rain>.01)c+=(fall(w/13.,9.,.09,.075,3.)+.6*fall(w/8.,13.,.07,.09,11.))*rain*fd*mix(vec3(.17,.19,.22),vec3(-.16,-.14,-.11),day);
 if(snow>.01)c=mix(c,mix(vec3(.80,.84,.92),vec3(1.),day),clamp(flake(w/24.,1.5,2.)+.7*flake(w/15.,1.9,5.)+.45*flake(w/10.,2.2,9.),0.,1.)*snow*fd*mix(.62,.95,day));
 c=max(c,0.);c=mix(c/(1.+max(c-.72,0.)*1.1),c,day);c=min(c,1.);c=mix(c,c*c*(3.-2.*c),.35*(1.-day));
 c=pow(max(c,0.),vec3(mix(.80,.92,day)));
 c+=(h1(px*.7+fract(T))-.5)*mix(.014,.006,day);
 gl_FragColor=vec4(c,1.);}`;
const NAMES = ['R', 'S', 'PX', 'PW', 'X0', 'YB', 'RT', 'SPX', 'T', 'day', 'N', 'N0', 'NG', 'chalk', 'fly', 'hit', 'hour', 'rain', 'snow', 'lx', 'ly', 'wake'];

/** cv: the canvas; box: the element that lies on the roof. -> {set, to, lay, frame, size, get, alive} or null */
export function mount(cv, box, o = {}) {
  const calm = !!o.calm, held = o.held || (() => document.hidden);
  let gl = null; try { gl = cv.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!o.keep }); } catch (_) { /* no WebGL */ }
  if (!gl || !gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT).precision) return null;
  const pr = gl.createProgram();
  for (const [k, s] of [[gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'], [gl.FRAGMENT_SHADER, FS]]) { const q = gl.createShader(k); gl.shaderSource(q, s); gl.compileShader(q); gl.attachShader(pr, q); if (o.log && !gl.getShaderParameter(q, gl.COMPILE_STATUS)) o.log(gl.getShaderInfoLog(q)); }
  gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
  gl.useProgram(pr); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const at = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
  const U = Object.fromEntries(NAMES.map((n) => [n, gl.getUniformLocation(pr, n)]));
  // value now, value wanted, speed (how much of the gap closes in a second)
  const V = { n: [0, 0, 99], n0: [0, 0, 99], goal: [COURSE, COURSE, 99], chalk: [1, 1, 3], fly: [0, 0, 99], hit: [0, 0, 5], lx: [0, 0, 9], ly: [1.7, 1.7, 9], wake: [1, 1, 5], hour: [.3, .3, 2], day: [0, 0, 99], snow: [0, 0, 1.5], rain: [0, 0, 1.5] };
  let dpr = Math.min(Math.max(window.devicePixelRatio || 1, 1.5), o.dpr || 2.5), W = 0, H = 0, x0 = 0, yb = 0, s = 1, rw = 1, raf = 0, last = 0, t = o.t || 40, seen = true, slow = 0, dead = false, shown = false, job = null;
  const lampTo = (n, now) => { const all = n >= FULL, r = all ? 5 : Math.floor(n / COURSE), x = all ? rw / 2 / s : (n - r * COURSE + 1.6) * rw / COURSE / s, y = all ? 6 : r + 1.7; V.lx[1] = x; V.ly[1] = y; if (now) { V.lx[0] = x; V.ly[0] = y; } };
  function size() {
    const a = cv.getBoundingClientRect(), b = box.getBoundingClientRect(); if (!a.width) return;
    W = a.width; H = a.height; x0 = b.left - a.left; yb = b.bottom - a.top; s = b.height / RT; rw = b.width; lampTo(V.n[1], true);
    const k = Math.min(dpr, 2600 / W), w = Math.round(W * k), h = Math.round(H * k); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    gl.viewport(0, 0, w, h); draw();
  }
  function draw() {
    if (dead || !W) return; const k = cv.width / W, v = (n) => V[n][0], n = Math.floor(v('n') + 1e-3);
    gl.uniform2f(U.R, cv.width, cv.height);
    for (const [q, x] of [['S', s * k], ['PX', Math.min(PER, .40 * 2 * s / W)], ['PW', rw / COURSE / s], ['X0', x0 * k], ['YB', yb * k], ['RT', RT], ['SPX', W < 700 ? 2.9 : rw * .3 / s], ['T', t % 600], ['N', n], ['N0', Math.min(v('n0'), n)], ['NG', Math.min(FULL, v('n0') + v('goal'))], ['chalk', v('chalk')], ['fly', v('fly')], ['hit', v('hit')], ['lx', v('lx')], ['ly', v('ly')], ['wake', v('wake')], ['hour', v('hour')], ['day', v('day')], ['rain', v('rain')], ['snow', v('snow')]]) gl.uniform1f(U[q], x);
    gl.drawArrays(gl.TRIANGLES, 0, 3); if (!shown) { shown = true; cv.classList.add('on'); }
  }
  const falling = () => !calm && V.snow[0] + V.rain[0] + V.snow[1] + V.rain[1] > .02;
  function step(now) {
    raf = 0; if (held() || !seen) { last = 0; return; }
    const gap = last ? now - last : 16, dt = Math.min(.05, gap / 1000); let moving = false;
    if (job) { if (job.at == null) job.at = now; if (job.run(now - job.at)) moving = true; else { const d = job.done; job = null; d(); moving = true; } }
    for (const x of Object.values(V)) { const d = x[1] - x[0]; if (!d) continue; if (calm || x[2] >= 99 || Math.abs(d) < .0004) x[0] = x[1]; else { x[0] += d * (1 - Math.exp(-dt * x[2])); moving = true; } }
    if (!moving && gap < 30) { raf = requestAnimationFrame(step); return; }          // only the weather moves: 30 a second is plenty
    last = now; t += dt; draw();
    if (gap > 45 && gap < 500) { if (++slow > 14 && dpr > .9) { dpr *= .78; slow = 0; size(); } } else slow = Math.max(0, slow - 1);   // too much for this phone: fewer pixels, same picture
    if (moving || falling()) raf = requestAnimationFrame(step); else last = 0;
  }
  const go = () => { if (!raf && !dead) raf = requestAnimationFrame(step); };
  const put = (n) => { V.n[0] = V.n[1] = n; V.fly[0] = V.fly[1] = 0; lampTo(n); };
  cv.addEventListener('webglcontextlost', () => { dead = true; cv.classList.remove('on'); });
  try { new ResizeObserver(size).observe(cv); } catch (_) { addEventListener('resize', size); }
  try { new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; if (seen) go(); }).observe(cv); } catch (_) { /* it simply keeps drawing */ }
  document.addEventListener('visibilitychange', go);
  return { size, draw, go,
    /** set({rain: 1}) glides there; to({...}) is there at once */
    set(x) { for (const k in x) if (V[k] && Number.isFinite(x[k])) V[k][1] = x[k]; if ('n' in x) { job = null; put(x.n); } go(); },
    to(x) { for (const k in x) if (V[k] && Number.isFinite(x[k])) V[k][0] = V[k][1] = x[k]; if ('n' in x) { job = null; put(x.n); lampTo(x.n, true); } if (W) draw(); go(); },
    /** one more shingle: it drops, it lands, the dust jumps. n = how many lie there when it is done. land() is called on the knock */
    lay(n, land = () => {}) {
      if (calm || dead) { put(n); go(); land(); return; } put(Math.max(0, n - 1)); lampTo(n - 1, true);
      job = { run: (ms) => { const k = Math.min(1, ms / 330); V.fly[0] = V.fly[1] = Math.max(.001, k * k); return k < 1; }, done: () => { V.n[0] = V.n[1] = n; V.fly[0] = V.fly[1] = 0; V.hit[0] = 1; V.hit[1] = 0; setTimeout(() => { lampTo(n); go(); }, 190); land(); } }; go(); },
    /** the whole roof, course by course: a client signed */
    finish(ms = 1900, done = () => {}) { if (calm || dead) { V.n0[0] = V.n0[1] = FULL; put(FULL); go(); done(); return; } const a = V.n[0], b = V.n0[0]; V.fly[0] = V.fly[1] = V.hit[0] = V.hit[1] = 0; V.goal[0] = V.goal[1] = 0;
      job = { run: (q) => { const k = Math.min(1, q / ms), e = k * k * (3 - 2 * k), n = Math.floor(a + (FULL + 20 - a) * e); V.n[0] = V.n[1] = Math.min(FULL, n); V.n0[0] = V.n0[1] = Math.max(b, n - 20); lampTo(V.n[0], true); return k < 1; }, done: () => { put(FULL); done(); } }; go(); },
    /** one picture, drawn now: the values, and where the roof stands (the intro moves the camera with it) */
    frame(x, at) { for (const k in x) if (V[k]) V[k][0] = V[k][1] = x[k]; if (at) [x0, yb, s, rw] = at; if (!('lx' in x)) lampTo(V.n[0], true); draw(); },
    sharp(k) { const q = [x0, yb, s, rw]; dpr = k; size(); [x0, yb, s, rw] = q; }, get where() { return [x0, yb, s, rw]; }, get: (k) => V[k][0], get alive() { return !dead; } };
}
