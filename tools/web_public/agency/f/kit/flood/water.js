// The flood. The kitchen is a rendered picture plus its depth; the water is worked out for every pixel: where the line of sight meets the
// front of the water or its surface, how far it travels under water, how it bends. The red valve sets the level.
// One kit for every plumber draft: <section class="flood" data-room="blue" data-wheel="orange"> says which room and what colour the wheel is.
const KIT = new URL('.', import.meta.url).href, $ = s => document.querySelector(s), sec = $('.flood'), ROOM = sec.dataset.room, WHEEL = sec.dataset.wheel, cv = $('.stage canvas'), valve = $('.valve'), wheel = $('.wheel'), msg = $('.msg p')
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
// cameras from agency/demos_home/pipes.py; f = the plane where the water begins (metres into the room)
const CAM = { wide: { ar: 1.6, c: [0, -3.6, 1.5], k: 36 / 27, s: .035, f: .62 }, tall: { ar: 1200 / 2160, c: [.62, -3.6, 1.5], k: 36 / 62, s: .17, f: -.06 } }
const TOP = 1.74, TURNS = 1.6
let view = 'wide', pipeZ = 0, box = {}, turn = 0, goal = 0, vel = 0, level = calm ? TOP : 1.35, lv = 0, touched = false, visible = true, stir = 0
const FS = `precision highp float;varying vec2 q;uniform sampler2D I,D,O;uniform vec4 bx;uniform vec2 res,cam;uniform vec3 C;uniform float t,lev,F,stir,run;uniform vec4 ob[5];uniform vec4 oc[5];
float h(vec2 a){a=fract(a*vec2(123.34,456.21));a+=dot(a,a+45.32);return fract(a.x*a.y);}
float n(vec2 a){vec2 i=floor(a),f=fract(a);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
vec3 L(vec3 c){return pow(c,vec3(2.2));}
vec2 pr(vec3 w){vec3 d=w-C;return vec2(.5+d.x/d.y/cam.x,.5+(d.z/d.y/cam.x-cam.y)*bx.z/bx.w);}
float hgt(vec2 p){float a=(.55+stir*2.2);return a*(.012*sin(p.x*3.1+t*1.5+p.y)+.007*sin(p.x*7.3-t*2.1+p.y*3.)+.010*(n(vec2(p.x*2.6+t*.5,p.y*3.4-t*.8))-.5)+.006*(n(p*9.+vec2(-t*1.1,t*1.3))-.5));}
vec2 grad(vec2 p){float e=.03;float a=hgt(p);return vec2(hgt(p+vec2(e,0.))-a,hgt(p+vec2(0.,e))-a)/e;}
float ca(vec2 p){float s=0.;vec2 z=p*3.2;for(int i=0;i<3;i++){float f=float(i);vec2 g=z*(1.+f*.35)+vec2(t*.33+f*2.,-t*.27);g+=.55*vec2(sin(g.y*1.3+t*.7),cos(g.x*1.5-t*.6));s+=pow(1.-abs(sin(g.x)*.5+sin(g.y+g.x*.4)*.5),7.);}return s;}
vec3 at(vec2 u){return L(texture2D(I,clamp(u,.001,.999)).rgb);}
float dep(vec2 u){return texture2D(D,clamp(u,.001,.999)).r*3.;}
vec3 under(vec2 u,vec3 dir,vec3 p0,vec2 bend){vec2 v=u+bend;float y=dep(v);y=max(y,p0.y+.01);vec3 w=C+dir*((y-C.y)/dir.y);float len=length(w-p0);vec3 c=at(v);
 float below=max(lev-w.z,0.);float cs=ca(vec2(w.x+w.z*.35,w.y+w.z*.55));c*=1.+(cs*.62-.22)*smoothstep(0.,.12,below)*exp(-below*.35);
 vec3 T=exp(-vec3(.40,.095,.115)*(len+below*.55));vec3 fog=vec3(.016,.24,.27)*(1.-.32*below);
 return c*T+fog*(1.-exp(-.34*len))*1.05;}
void main(){vec2 s=vec2(q.x*res.x,(1.-q.y)*res.y);vec2 u=(s-bx.xy)/bx.zw;u.y=1.-u.y;
 vec3 dir=normalize(vec3((u.x-.5)*cam.x,1.,((u.y-.5)*bx.w/bx.z+cam.y)*cam.x));
 vec3 p0=C+dir*((F-C.y)/dir.y);float hf=lev+hgt(p0.xy);vec3 col=at(u);float edge=p0.z-hf;float px=(F-C.y)*cam.x/bx.z;
 float yS=dep(u);bool wet=lev>.012;
 if(wet&&edge<0.){vec2 g=vec2(n(p0.xz*3.+vec2(t*.4,-t*.6))-.5,n(p0.xz*3.+vec2(9.-t*.5,t*.4))-.5);float nr=exp(edge*7.);
  col=under(u,dir,p0,g*(.004+.010*nr+.012*stir));
  // the underside of the surface, a silver band under the line
  float up=smoothstep(-.10,0.,edge);col=mix(col,vec3(.50,.86,.86)*(.55+.5*n(vec2(p0.x*7.+t*.8,edge*16.+t*.3))),up*up*.55);
  // light coming down in shafts
  float sh=pow(n(vec2(p0.x*2.3+p0.z*1.3+t*.13,t*.11)),2.)*exp(edge*1.1);col+=vec3(.16,.30,.27)*sh*.55;
  // bubbles from the split pipe
  if(run>.01){for(int i=0;i<14;i++){float f=float(i);float ph=fract(t*(.22+.12*h(vec2(f,2.)))+h(vec2(f,7.)));vec2 b=vec2(.95+(h(vec2(f,3.))-.5)*.35+.07*sin(t*3.+f*2.)*ph+ph*(h(vec2(f,5.))-.5)*.9,.25+ph*lev);if(b.y<lev-.02){vec3 w=C+(vec3(b.x,1.9,b.y)-C)*((F-C.y)/(1.9-C.y));float r=.007+.012*h(vec2(f,11.))+ph*.006;float d=length(p0.xz-w.xz);col+=run*vec3(.6,.95,.95)*(smoothstep(r,r*.75,d)*(.18+.9*smoothstep(r*.55,r,d))+smoothstep(r*.35,0.,length(p0.xz-w.xz-vec2(-r*.35,r*.35))));}}}
 }else if(wet&&dir.z<0.){float ts=(lev-C.z)/dir.z;vec3 p=C+dir*ts;if(p.y>F&&p.y<yS){vec2 g=grad(p.xy)*.9;vec3 N=normalize(vec3(-g,1.));vec3 R=reflect(dir,N);R.z=abs(R.z);
   // mirror of the room: walk the bounced line to the back wall or the ceiling
   float a=(2.55-p.y)/max(R.y,.02),b2=(3.8-p.z)/R.z;vec3 m=p+R*min(a,b2);vec3 rf=at(pr(m));float fr=.03+.97*pow(1.-clamp(dot(-dir,N),0.,1.),4.);fr=clamp(fr,0.,.86);
   vec3 rd=under(u,dir,p,-g*vec2(.03,.05));col=mix(rd,rf,fr);float sp=pow(max(dot(R,normalize(vec3(.35,.86,.42))),0.),90.);col+=vec3(1.,.93,.8)*sp*.5;}}
 // things that float, in front of it all
 for(int i=0;i<5;i++){vec4 o=ob[i];vec2 e=p0.xz-o.xy;float cs=cos(o.w),sn=sin(o.w);e=mat2(cs,-sn,sn,cs)*e;vec2 v=e/o.z+.5;if(v.x>0.&&v.x<1.&&v.y>0.&&v.y<1.){vec4 k=oc[i];vec4 x=texture2D(O,(k.xy+v)*.5);if(x.a>.01){vec3 c=L(x.rgb/max(x.a,.001))*1.02;if(wet&&edge<0.){float b=-edge;c=c*exp(-vec3(1.4,.25,.3)*(b*1.4+.12))+vec3(.01,.12,.13)*(1.-exp(-b*3.))+c*(ca(p0.xz*1.3)*.2);}col=mix(col,c,x.a);}}}
 // the line itself: a bright lip with a dark one under it
 if(wet){float l=abs(edge)/px;col=mix(col,vec3(.93,1.,.99),smoothstep(3.2,.6,l)*.85);col*=1.-.35*smoothstep(5.,0.,abs(edge+px*5.)/px)*step(edge,0.);}
 gl_FragColor=vec4(pow(max(col,0.),vec3(1./2.2)),1.);}`
let gl, U = {}, ready = false, seen = ''
const load = s => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = s })
function boot() {
  gl = cv.getContext('webgl', { antialias: false, alpha: false }); if (!gl) return false
  if (!gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT).precision) return false
  const pr = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, 'attribute vec2 a;varying vec2 q;void main(){q=a*.5+.5;gl_Position=vec4(a,0,1);}'], [gl.FRAGMENT_SHADER, FS]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) { console.error(gl.getShaderInfoLog(o)); return false } gl.attachShader(pr, o) }
  gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return false; gl.useProgram(pr)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const al = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(al); gl.vertexAttribPointer(al, 2, gl.FLOAT, false, 0, 0)
  for (const n of ['I', 'D', 'O', 'bx', 'res', 'cam', 'C', 't', 'lev', 'F', 'stir', 'run', 'ob', 'oc']) U[n] = gl.getUniformLocation(pr, n)
  ;['I', 'D', 'O'].forEach((n, i) => { gl.uniform1i(U[n], i); gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, b) })
  cv.addEventListener('webglcontextlost', () => { gl = null; document.documentElement.classList.remove('gl') }); return true
}
async function pictures() {
  const v = view; if (seen === v) return; seen = v
  const [a, b, c] = await Promise.all([load(`${KIT}${ROOM}-${v}.webp`), load(`${KIT}${sec.dataset.depth}-${v}.webp`), load(`${KIT}${sec.dataset.things}.webp`)]); if (seen !== v || !gl) return
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); [a, b, c].forEach((im, i) => { gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, i === 2); gl.activeTexture(gl.TEXTURE0 + i); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im) })
  ready = true; draw(performance.now()); document.documentElement.classList.add('gl')
}
let dpr = Math.min(devicePixelRatio || 1, 2), slow = 0
function size() {
  const W = sec.clientWidth, H = sec.clientHeight; view = W <= H ? 'tall' : 'wide'; const c = CAM[view], w = Math.max(W, H * c.ar), h = w / c.ar; box = { W, H, w, h, x: (W - w) / 2, y: (H - h) / 2 }
  const top = $('.copper').getBoundingClientRect().top - sec.getBoundingClientRect().top; pipeZ = c.c[2] + ((.5 - (top - box.y) / h) * h / w + c.s) * c.k * (c.f - c.c[1])   // height of the copper pipe, for the duck
  if (gl) { const k = Math.min(dpr, 2200 / W, Math.sqrt(2.2e6 / W / H)); cv.width = W * k; cv.height = H * k; gl.viewport(0, 0, cv.width, cv.height); pictures() }
}
// duck, lemons, bowl, spoon: where across the screen, size in metres, how deep they sit, drift speed, cell in float.webp
let duckX = -.6
const RIDE = sec.dataset.ride.split(',').map(Number)   // how high the first thing and the last two ride on the water, and how it sits on the pipe
const T = [[.30, .62, .10, .05, 0, 1], [.62, .17, .0, .09, 1, 1], [.47, .15, .0, -.07, 1, 1], [.80, .50, .03, .04, 0, 0], [.10, .50, .0, -.05, 1, 0]]
function draw(now) {
  if (!gl || !ready) return; const c = CAM[view], t = calm ? 4 : now / 1000 % 1000, D = c.f - c.c[1], half = D * c.k / 2 * Math.min(1, box.W / box.w), ob = [], oc = [], tall = view === 'tall'
  T.forEach((o, i) => { let x = o[0] + Math.sin(t * o[3] * 1.7 + i * 2) * .06; if (tall) x = [.27, .70, .54, .86, .12][i] + Math.sin(t * o[3] * 1.7 + i) * .05; const s = o[1] * (tall ? .74 : 1); let X = c.c[0] + (x * 2 - 1) * half; const f = Math.sin(t * 1.5 + X * 3.1), l = Math.max(level, .05), land = pipeZ + s * RIDE[2], z = l + s * (i === 0 ? RIDE[0] : i > 2 ? RIDE[1] : .0) - o[2] * .3 + .014 * f * (1 + stir * 2), sits = i === 0 && z < land, bob = level > .03 && !sits ? 1 : 0; if (sits) X = duckX; else if (i === 0) duckX = X; ob.push(X, sits ? land : z, s, bob * (.07 * Math.sin(t * 1.3 + i * 1.7) * (1 + stir * 2) + lv * .1)); oc.push(o[4], o[5], 0, 0) })
  gl.uniform4f(U.bx, box.x, box.y, box.w, box.h); gl.uniform2f(U.res, box.W, box.H); gl.uniform2f(U.cam, c.k, c.s); gl.uniform3f(U.C, ...c.c); gl.uniform1f(U.F, c.f); gl.uniform1f(U.t, t); gl.uniform1f(U.lev, level); gl.uniform1f(U.stir, stir); gl.uniform1f(U.run, clamp(1 - turn * 1.02)); gl.uniform4fv(U.ob, ob); gl.uniform4fv(U.oc, oc); gl.drawArrays(gl.TRIANGLES, 0, 3)
}
let raf = 0, last = 0, lastMsg = '', lastF = -1
function face() {
  const a = ((turn * TURNS * 360) % 72 + 72) % 72, k = Math.floor(a / 6) % 12, rest = a - k * 6
  if (k !== lastF) { lastF = k; wheel.style.backgroundPosition = `${k % 4 * 100 / 3}% ${(k / 4 | 0) * 50}%` } wheel.style.transform = `rotate(${rest}deg)`
  const shut = turn > .985, m = shut ? (level > .05 ? 'Closed. Watch it go.' : 'Now call. The pipe is next.') : turn < .04 ? `Turn the ${WHEEL} valve to the right` : turn < .5 ? 'It\u2019s slowing down' : 'Nearly there. Tighter.'
  if (m !== lastMsg) msg.textContent = lastMsg = m
  sec.classList.toggle('off', turn > .97 && level < .9); valve.setAttribute('aria-valuenow', Math.round(turn * 100)); valve.setAttribute('aria-valuetext', m)
}
function tick(now) {
  raf = 0; const gap = now - last, dt = Math.min(.05, gap / 1000 || .016); last = now
  if (calm) { turn = goal; level = TOP * (1 - turn) } else {
    vel += ((goal - turn) * 90 - vel * 17) * dt; turn += vel * dt
    const want = TOP * Math.pow(clamp(1 - turn), .85), d = want - level, l0 = level; level += clamp(d * 1.5, -.62, .5) * dt; if (level < .012 && want < .01) level = 0
    lv = (level - l0) / dt; stir += (clamp(Math.abs(lv) * 1.5 + Math.abs(vel) * .12) - stir) * dt * 3
  }
  face(); draw(now); sec.style.setProperty('--lv', level / TOP * .47)
  if (gl && gap > 40 && gap < 400) { if (++slow > 25 && dpr > .8) { dpr *= .75; slow = 0; size(); draw(now) } } else slow = Math.max(0, slow - 1)
  if (visible && (!calm || Math.abs(goal - turn) > .001)) wake()
}
const wake = () => { if (!raf) raf = requestAnimationFrame(tick) }
if (!boot()) gl = null
size(); addEventListener('resize', () => { size(); draw(performance.now()); wake() }); new IntersectionObserver(e => { visible = e[0].isIntersecting; if (visible) wake() }).observe(sec); wake()
// a nudge: the wheel gives a little and springs back, once
if (!calm) setTimeout(() => { if (!touched) { goal = .07; wake(); setTimeout(() => { if (!touched) goal = 0 }, 520) } }, 1700)

let prev = null, moved = 0; const ang = e => { const r = valve.getBoundingClientRect(); return Math.atan2(e.clientY - r.top - r.height / 2, e.clientX - r.left - r.width / 2) * 180 / Math.PI }
const set = v => { touched = true; goal = clamp(v); wake() }
valve.addEventListener('pointerdown', e => { valve.setPointerCapture(e.pointerId); prev = ang(e); moved = 0; touched = true })
valve.addEventListener('pointermove', e => { if (prev === null) return; let a = ang(e), d = a - prev; if (d > 180) d -= 360; if (d < -180) d += 360; prev = a; moved += Math.abs(d); set(goal + d / 360 / TURNS) })
const up = e => { if (prev !== null && moved < 5 && e.type === 'pointerup') set(goal > .985 ? 0 : goal + .34); if (goal > .93) goal = 1; prev = null }
valve.addEventListener('pointerup', up); valve.addEventListener('pointercancel', up)
valve.addEventListener('keydown', e => { const k = { ArrowRight: .1, ArrowUp: .1, ArrowLeft: -.1, ArrowDown: -.1, Enter: .34, ' ': .34 }[e.key]; if (k) { e.preventDefault(); set(goal + k) } else if (e.key === 'End') { e.preventDefault(); set(1) } else if (e.key === 'Home') { e.preventDefault(); set(0) } })
window.__level = v => { touched = true; turn = goal = v; vel = 0; level = TOP * Math.pow(1 - v, .85); wake() }   // for the picture taker
