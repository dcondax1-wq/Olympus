// THE THERMOSTAT ON THE WALL (Agency tab, night 12-28). One quad, one shader, no pictures: steel ring, black glass, sixty lights, the wall
// behind it and the light that falls through a window. The page gives it real things only:
//   heat 0..1  calls logged today out of the day's goal      turn  which shop is picked (the ring turns with it)
//   day 0/1    light or dark page                            hour  0..1 where the window's light stands (morning left, evening right)
//   snow, rain 0..1  the weather outside right now (shadows falling through the window light)
// It draws when something changes, and all the time only while snow or rain falls (30 a second), never off screen or in the background.
// No WebGL: mount() returns null and the page keeps its still picture (assets/agency-dial-*.webp, made from this very shader).
const FS = `
precision highp float;
uniform vec2 R,C,tilt; uniform float S,T,day,heat,turn,snow,rain,hour,press,wake;
#define PI 3.14159265
float h1(vec2 a){a=fract(a*vec2(123.34,456.21));a+=dot(a,a+45.32);return fract(a.x*a.y);}
float ns(vec2 a){vec2 i=floor(a),f=fract(a);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float rb(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
const vec3 HOT=vec3(1.,.150,.092);
// where on the scale: 0 at the bottom left, clockwise to 1 at the bottom right; the gap is at the bottom
float scale(vec2 p){return (fract(-atan(p.x,-p.y)/(2.*PI))-.0833)/.8334;}
float cyc(float x){return abs(mod(x+.6,1.2)-.6);}
float lit(float u,float s){float d=(u>=0.&&u<=heat)?0.:min(cyc(u),cyc(u-heat));return exp(-d*d/(s*s))*smoothstep(0.,.035,heat);}
vec3 env(vec3 d,float soft){
  float up=d.y*.5+.5;
  vec3 c=mix(mix(vec3(.004,.005,.008),vec3(.020,.026,.037),up),mix(vec3(.055,.058,.066),vec3(.50,.52,.55),smoothstep(.15,.95,up)),day);
  vec2 w=vec2(d.x,d.y)/max(.05,d.z+.35)+vec2(.95,-.55);
  float s=.05+soft*.35,win=smoothstep(s,-s,abs(w.x)-.42)*smoothstep(s,-s,abs(w.y)-.55);
  float k=(1.-soft)*.9,b=(1.-(1.-smoothstep(.02,.05+soft*.2,abs(w.x)))*k)*(1.-(1.-smoothstep(.02,.05+soft*.2,abs(w.y-.05)))*k);
  c+=win*b*mix(vec3(.62,.76,1.)*1.35,vec3(1.7,1.7,1.72),day);
  c+=smoothstep(.34+soft*.2,0.,abs(d.x-.82))*smoothstep(-.6,.4,d.y+.3)*mix(vec3(.15,.18,.23),vec3(.62),day);
  return c;
}
vec2 body(vec3 p){
  float r=length(p.xy),a=atan(p.y,p.x);
  float base=rb(vec2(r,p.z)-vec2(0.,.05),vec2(.955,.05),.02);
  float kn=.0042*cos(180.*(a-turn))*smoothstep(.965,.99,r)*smoothstep(.17,.2,p.z)*smoothstep(.40,.37,p.z);
  float ring=rb(vec2(r-kn,p.z)-vec2(.925,.29),vec2(.075,.145),.034);
  float glass=rb(vec2(r,p.z)-vec2(0.,.25),vec2(.862,.158-.03*r*r),.01);
  vec2 m=vec2(base,1.);if(ring<m.x)m=vec2(ring,2.);if(glass<m.x)m=vec2(glass,3.);return m;
}
vec3 nrm(vec3 p){vec2 e=vec2(.0012,0.);return normalize(vec3(body(p+e.xyy).x-body(p-e.xyy).x,body(p+e.yxy).x-body(p-e.yxy).x,body(p+e.yyx).x-body(p-e.yyx).x));}
float fall(vec2 q){                                             // what falls outside, as soft shadows in the window's light
  float f=0.;
  if(snow>.01)for(int i=0;i<3;i++){float z=1.+float(i)*.55;vec2 g=q*2.7*z+vec2(sin(T*.42+q.y*1.7+float(i)*2.)*.28+T*.09,T*(.80-.16*float(i)));vec2 ce=floor(g),fr=fract(g)-.5,o=(vec2(h1(ce+float(i)*17.),h1(ce+31.+float(i)))-.5)*.5;float rr=.13+.12*h1(ce+5.);f+=smoothstep(rr,0.,length(fr-o))*step(.42,h1(ce+77.))*(.62-.13*float(i))*snow;}
  if(rain>.01){vec2 g=vec2(q.x*15.+q.y*.8,q.y*1.5+T*5.2);g.y+=h1(vec2(floor(g.x),3.))*9.;vec2 fr=fract(g)-.5;f+=smoothstep(.34,0.,abs(fr.x))*smoothstep(.5,.1,abs(fr.y))*step(.62,h1(floor(g)))*.55*rain;}
  return clamp(f,0.,.8);
}
vec3 wall(vec2 p){
  float r=length(p);
  vec2 k=p*62.,o=vec2(.4,.3);float bump=ns(k+o)-ns(k)+.55*(ns((k+o)*2.1+7.)-ns(k*2.1+7.));
  vec2 q=p;q.x+=q.y*mix(-.34,.40,hour);q-=vec2(mix(-.98,.98,hour),.70);
  float s=.10,win=smoothstep(s,-s,abs(q.x)-.86)*smoothstep(s,-s,abs(q.y)-1.22);
  win*=(1.-.9*(1.-smoothstep(.02,.13,abs(q.x))))*(1.-.9*(1.-smoothstep(.02,.13,abs(q.y-.1))));
  if(win>.004)win*=1.-fall(q);
  vec2 so=mix(vec2(.13,-.24),vec2(-.13,-.24),hour);
  float sh=smoothstep(.46,-.24,length(p-so)-1.)*.62+smoothstep(.13,-.03,r-1.)*.45;
  float u=scale(p),g=exp(-max(r-.97,0.)*5.5)*.66+exp(-max(r-.97,0.)*1.55)*.30;
  float on=lit(u,.05+.17*max(r-1.,0.));
  float warm=g*on+exp(-r*1.15)*.22*heat*heat;                    // and with the scale full the whole wall is a little warm
  if(day<.5){
    vec3 alb=vec3(.185,.205,.255);
    vec3 c=alb*vec3(.034,.042,.060)*(1.+bump*.30)+alb*vec3(.20,.30,.50)*.66*win*(1.+bump*.80);
    c*=1.-sh*.8;
    return c+vec3(.36,.62,1.)*g*(1.-on)*.0035*wake+HOT*warm*.30*(1.+bump*.5)*wake;
  }
  vec3 c=vec3(.945,.950,.962)*(1.+bump*.012)+vec3(.055,.050,.038)*win*(1.+bump*.10);
  c*=1.-sh*vec3(.30,.285,.265);
  return mix(c,vec3(1.,.44,.33),clamp(warm*.92,0.,.86)*wake);
}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
vec3 shade(vec2 px){
  vec2 p=(px-C)/S;p.y=-p.y;p/=1.-press*.014;
  vec3 ro=vec3(tilt*3.2,7.2),rd=normalize(vec3(p,.40)-ro),pos;float m=0.;
  if(length(p)<1.24){float t=(.47-ro.z)/rd.z;for(int i=0;i<52;i++){pos=ro+rd*t;vec2 b=body(pos);if(b.x<.0008){m=b.y;break;}t+=b.x*.9;if(pos.z<0.)break;}}
  if(m<.5){vec3 c=wall((ro-rd*(ro.z/rd.z)).xy);return day>.5?c:pow(aces(c*2.),vec3(1./2.2));}
  vec3 n=nrm(pos),col;float r=length(pos.xy),u=scale(pos.xy);vec3 rr=vec3(pos.xy/max(r,.001),0.);
  float on=lit(u,.035)*wake*smoothstep(-.03,0.,u)*smoothstep(1.03,1.,u);
  if(m<1.5)return pow(aces(mix(vec3(.004),vec3(.05),day)+HOT*on*.7*smoothstep(.8,.955,r)),vec3(1./2.2));
  if(m<2.5){                                                      // steel turned on a lathe: the grooves run round, the light runs across them
    vec3 refl=vec3(0.);float side=smoothstep(.35,.0,n.z);
    for(int i=0;i<7;i++){float s=(float(i)-3.)*.085;refl+=env(reflect(rd,normalize(n+mix(rr*s,vec3(0.,0.,s*.6),1.-side))),.55);}
    float an=atan(pos.y,pos.x)-turn,gr=.90+.20*ns(vec2(r*420.,an*3.));
    col=refl/7.*mix(vec3(.90,.94,1.),vec3(.94,.95,.97),day)*gr*mix(1.30,1.,day);
    col*=mix(1.,.5+.8*(.5+.5*cos(180.*an)),side*step(.93,r));
    col*=1.-.55*smoothstep(.872,.858,r);
    float am=mod(an-PI*.5+PI,2.*PI)-PI,mk=smoothstep(.014,.009,abs(am)*r)*smoothstep(.876,.884,r)*smoothstep(.972,.964,r)*step(.9,n.z);
    col=mix(col,mix(vec3(.95),vec3(.02),day),mk);
    col+=HOT*on*side*smoothstep(.36,.14,pos.z)*.8;
  }else{                                                           // black glass, the scale under it
    float fr=.045+.955*pow(1.-max(dot(n,-rd),0.),5.);
    col=vec3(.0022,.0028,.0045)+env(reflect(rd,normalize(n+vec3(pos.xy*.05,0.))),.10)*fr*mix(.75,.20,day);
    float c=u*60.,id=floor(c),x=abs(fract(c)-.5),aa=.75*60./(2.*PI*.757*.8334)/S,in01=step(0.,u)*step(u,1.);
    float bar=smoothstep(.14+aa,.14-aa,x)*smoothstep(.716,.722,r)*smoothstep(.802,.796,r)*in01;
    float l=clamp(heat*60.-id,0.,1.)*wake,tip=smoothstep(7.,0.,heat*60.-id);
    vec3 cold=mix(vec3(.050,.066,.098),vec3(.075,.080,.092),day);
    col+=bar*mix(cold*(.35+.65*wake),mix(vec3(.80,.070,.040),vec3(1.05,.26,.185),tip),l);
    col+=HOT*exp(-abs(r-.759)*19.)*on*.085;
  }
  return pow(aces(col*1.9),vec3(1./2.2));
}
void main(){
  vec2 px=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y);float r=length(px-C)/S,e=3.5/S;
  vec3 c=shade(px);
  if((abs(r-1.)<.055)||(abs(r-.862)<.016)){c+=shade(px+vec2(.33,.12))+shade(px+vec2(-.12,.33))+shade(px+vec2(-.33,-.12))+shade(px+vec2(.12,-.33));c/=5.;}
  c+=(h1(px*.7+fract(T))-.5)*mix(.012,.004,day);
  gl_FragColor=vec4(c,1.);
}`;
const NAMES = ['R', 'C', 'tilt', 'S', 'T', 'day', 'heat', 'turn', 'snow', 'rain', 'hour', 'press', 'wake'];

/** cv: the canvas; face: the element that lies on the glass (its box says where the thermostat is and how big). -> {set, to, draw, size} or null */
export function mount(cv, face, o = {}) {
  const calm = !!o.calm, held = o.held || (() => document.hidden);
  let gl = null; try { gl = cv.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!o.keep }); } catch (_) { /* no WebGL */ }
  if (!gl || !gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT).precision) return null;
  const pr = gl.createProgram();
  for (const [k, s] of [[gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'], [gl.FRAGMENT_SHADER, FS]]) { const q = gl.createShader(k); gl.shaderSource(q, s); gl.compileShader(q); gl.attachShader(pr, q); }
  gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { if (o.log) o.log(gl.getProgramInfoLog(pr) + pr); return null; }
  gl.useProgram(pr); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const at = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
  const U = Object.fromEntries(NAMES.map((n) => [n, gl.getUniformLocation(pr, n)]));
  // value now, value wanted, speed (how much of the gap closes in a second)
  const V = { heat: [0, 0, 2.2], turn: [0, 0, 13], press: [0, 0, 22], tx: [.10, .10, 3], ty: [-.08, -.08, 3], wake: [1, 1, 3.2], hour: [.3, .3, 2], day: [0, 0, 99], snow: [0, 0, 1.5], rain: [0, 0, 1.5] };
  let dpr = Math.min(window.devicePixelRatio || 1, o.dpr || 2.5), W = 0, H = 0, cx = 0, cy = 0, rad = 1, raf = 0, last = 0, t = o.t || 40, seen = true, slow = 0, dead = false, shown = false;
  function size() {
    const a = cv.getBoundingClientRect(), b = face.getBoundingClientRect();
    if (!a.width) return;
    W = a.width; H = a.height; cx = b.left - a.left + b.width / 2; cy = b.top - a.top + b.height / 2; rad = b.width / 2;
    const k = Math.min(dpr, 2600 / W), w = Math.round(W * k), h = Math.round(H * k);
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    gl.viewport(0, 0, w, h); draw();
  }
  function draw() {
    if (dead || !W) return;
    const k = cv.width / W, v = (n) => V[n][0];
    gl.uniform2f(U.R, cv.width, cv.height); gl.uniform2f(U.C, cx * k, cy * k); gl.uniform2f(U.tilt, v('tx'), v('ty')); gl.uniform1f(U.S, rad * k); gl.uniform1f(U.T, t % 600);
    for (const n of ['day', 'heat', 'turn', 'snow', 'rain', 'hour', 'press', 'wake']) gl.uniform1f(U[n], v(n));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!shown) { shown = true; cv.classList.add('on'); }
  }
  const falling = () => !calm && V.snow[0] + V.rain[0] + V.snow[1] + V.rain[1] > .02;
  function step(now) {
    raf = 0;
    if (held() || !seen) { last = 0; return; }
    const gap = last ? now - last : 16, dt = Math.min(.05, gap / 1000);
    let moving = false;
    for (const x of Object.values(V)) { const d = x[1] - x[0]; if (!d) continue; if (calm || Math.abs(d) < .0004) x[0] = x[1]; else { x[0] += d * (1 - Math.exp(-dt * x[2])); moving = true; } }
    if (!moving && gap < 30) { raf = requestAnimationFrame(step); return; }          // only the weather moves: 30 a second is plenty
    last = now; t += dt; draw();
    if (gap > 45 && gap < 500) { if (++slow > 14 && dpr > .9) { dpr *= .78; slow = 0; size(); } } else slow = Math.max(0, slow - 1);   // too much for this phone: fewer pixels, same picture
    if (moving || falling()) raf = requestAnimationFrame(step); else last = 0;
  }
  const go = () => { if (!raf && !dead) { raf = requestAnimationFrame(step); } };
  cv.addEventListener('webglcontextlost', () => { dead = true; cv.classList.remove('on'); });
  try { new ResizeObserver(size).observe(cv); } catch (_) { addEventListener('resize', size); }
  try { new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; if (seen) go(); }).observe(cv); } catch (_) { /* it simply keeps drawing */ }
  document.addEventListener('visibilitychange', go);
  return { size, draw, go,
    /** set({heat: .4}) glides there; to({...}) is there at once */
    set(x) { for (const k in x) if (V[k] && Number.isFinite(x[k])) V[k][1] = x[k]; go(); },
    to(x) { for (const k in x) if (V[k] && Number.isFinite(x[k])) V[k][0] = V[k][1] = x[k]; if (W) draw(); go(); },
    /** one picture, drawn now: the values, and where the dial stands (the intro moves the camera with it) */
    frame(x, at) { for (const k in x) if (V[k]) V[k][0] = V[k][1] = x[k]; if (at) [cx, cy, rad] = at; draw(); },
    sharp(k) { dpr = k; const at = [cx, cy, rad]; size(); [cx, cy, rad] = at; },
    get: (k) => V[k][0], get alive() { return !dead; } };
}
