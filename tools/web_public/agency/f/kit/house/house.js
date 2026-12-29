// The cut-open house. Three rendered pictures (cold night, warm night, July) are mixed room by room on the graphics chip.
// One number runs it: 0..1 the heat walks through the house, 1..2 winter turns to July, 2..3 the cool air walks through.
// One kit for every heating draft: <section class="hero" data-season="heat|year" data-say="hot|"> says if July belongs to it and if hot water comes first.
const KIT = new URL('.', import.meta.url).href, $ = s => document.querySelector(s), hero = $('.hero'), dial = $('.dial'), cv = $('.stage canvas'), still = $('.still'), YEAR = hero.dataset.season === 'year', MAX = YEAR ? 3 : 1, HOT = hero.dataset.say === 'hot'
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sm = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x) }
// house metres -> picture (0..1, from the bottom left), printed by agency/demos_home/climate.py
const CAM = { wide: { ar: 1.6, u: [.62598, .04398], v: [.27324, .07037] }, tall: { ar: 1200 / 2160, u: [.4865, .08335], v: [.35856, .04631] } }
// room: x0,x1,z0,z1, when its heat arrives, where its vent is
const ROOMS = [['Basement', -4.6, 4.6, -2.95, -.17, .02, -3.1, -1.4], ['Living room', -4.6, 0, -.17, 2.71, .17, -2, 0], ['Kitchen', 0, 4.6, -.17, 2.71, .32, 2.4, 0], ['Main bedroom', -4.6, 0, 2.71, 5.47, .47, -2.15, 2.87], ['Attic', -5.3, 5.3, 5.47, 9.2, .62, 1.4, 5.6], ["Kid's room", 0, 4.6, 2.71, 5.47, .77, 3.1, 2.87]]
let p = calm ? .5 : 0, goal = p, touched = false, visible = true, view = 'wide'

/* ---- thermostat face ---- */
const svg = $('.dial svg'), P = (a, r) => { a = (a - 90) * Math.PI / 180; return [120 + r * Math.cos(a), 120 + r * Math.sin(a)].map(n => n.toFixed(1)) }
const arc = (a, b, r) => `M${P(a, r)}A${r} ${r} 0 ${b - a > 180 ? 1 : 0} 1 ${P(b, r)}`, A0 = -150, SPAN = 300
let t = ''; for (let i = 0; i <= 60; i++) { const a = A0 + SPAN * i / 60, big = i % 20 === 0; t += `<path d="M${P(a, big ? 88 : 92)}L${P(a, 100)}" stroke="#fff" stroke-opacity="${big ? .95 : .38}" stroke-width="${big ? 2.6 : 1.4}"/>` }
svg.innerHTML = `<defs><linearGradient id="r" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4f7fa"/><stop offset=".48" stop-color="#8f9ba6"/><stop offset=".55" stop-color="#d9e0e6"/><stop offset="1" stop-color="#5c6873"/></linearGradient><radialGradient id="f" cx=".5" cy=".32" r=".8"><stop offset="0" stop-color="#24384c"/><stop offset="1" stop-color="#0a1624"/></radialGradient></defs>
<circle cx="120" cy="120" r="119" fill="url(#r)"/><circle cx="120" cy="120" r="107" fill="url(#f)"/>${t}
<path d="${arc(A0, A0 + (YEAR ? 98 : 300), 113)}" stroke="#ff9a3d" stroke-width="6" fill="none"/>${YEAR ? '' : '<!--'}<path d="${arc(A0 + 102, A0 + 198, 113)}" stroke="#ffe27a" stroke-width="6" fill="none"/><path d="${arc(A0 + 202, A0 + 300, 113)}" stroke="#58b4ff" stroke-width="6" fill="none"/>${YEAR ? '' : '-->'}
<g class="nd"><path d="M120 6l9 17h-18z" fill="#fff"/><circle cx="120" cy="29" r="4" fill="#fff"/></g>`
const nd = svg.querySelector('.nd'), num = $('.dial b'), unit = $('.dial i'), line = $('.say .line'), out = $('.say .out'), tb = $('.temps')
const tags = ROOMS.map(r => { const s = document.createElement('span'); tb.append(s); return s })

const roomHeat = (i, T) => sm(ROOMS[i][5], ROOMS[i][5] + .2, T)
const deg = i => { const base = [47, 51, 50, 48, 41, 44][i], hot = [78, 86, 88, 91, 104, 93][i], s = sm(1, 2, p); return (base + ([66, 70, 70, 69, 64, 69][i] - base) * roomHeat(i, p)) * (1 - s) + s * (hot + ([70, 72, 72, 72, 80, 72][i] - hot) * roomHeat(i, p - 2)) }
let lastLine = ''
function words() {
  const d = ROOMS.map((_, i) => deg(i)), avg = (d[1] + d[2] + d[3] + d[5]) / 4, o = Math.round(9 + 88 * sm(1, 2, p))
  num.textContent = Math.round(avg); nd.setAttribute('transform', `rotate(${A0 + SPAN * p / MAX} 120 120)`)
  unit.textContent = p < 1.02 ? 'heating' : p < 1.95 ? 'off' : 'cooling'
  d.forEach((x, i) => { tags[i].textContent = Math.round(x) + '°' })
  let l = HOT ? (p < .04 ? 'Turn the dial. No hot water, no heat.' : p < .17 ? 'The water heater first.' : p < .32 ? 'Then the living room.' : p < .47 ? 'Hot water at the kitchen tap.' : p < .62 ? 'The bedroom next.' : p < .77 ? "The kid's room is still cold." : p < .97 ? "And now the kid's room too." : 'Warm house, hot shower.') : p < .04 ? 'Turn the dial. The house is freezing.' : p < .17 ? 'The furnace lights.' : p < .32 ? 'First the living room.' : p < .47 ? 'Then the kitchen.' : p < .62 ? 'The bedroom next.' : p < .77 ? "The kid's room is still cold." : p < .97 ? "And now the kid's room too." : p < 1.12 ? (YEAR ? 'Warm everywhere. Keep turning.' : 'Warm everywhere.') : p < 1.9 ? 'Here comes July.' : p < 2.1 ? 'Too hot to sleep. Turn it on.' : p < 2.75 ? 'Cool air, room by room.' : 'Every room, all year.'
  if (l !== lastLine) line.textContent = lastLine = l
  out.textContent = HOT ? `Hot water ${Math.round(48 + 72 * sm(.03, .34, p))}°` : `Outside ${o}°`; hero.classList.toggle('sum', p > 1.45)
  dial.setAttribute('aria-valuenow', Math.round(p * 100)); dial.setAttribute('aria-valuetext', `Inside ${Math.round(avg)} degrees, outside ${o}. ${l}`)
}

/* ---- where the picture sits (cover) ---- */
let box = { x: 0, y: 0, w: 1, h: 1 }
function place() {
  const W = hero.clientWidth, H = hero.clientHeight; view = W <= H ? 'tall' : 'wide'; const c = CAM[view], w = Math.max(W, H * c.ar), h = w / c.ar
  box = { W, H, w, h, x: (W - w) / 2, y: (H - h) / 2 }
  ROOMS.forEach((r, i) => { const x = i === 4 ? -.3 : r[1] + (r[1] < 0 ? .36 : .2), z = i === 4 ? 7.05 : i ? r[4] - .3 : -.95; tags[i].style.left = box.x + box.w * (c.u[0] + c.u[1] * x) + 'px'; tags[i].style.top = box.y + box.h * (1 - c.v[0] - c.v[1] * z) + 'px' })
}

/* ---- graphics ---- */
const FS = `precision highp float;varying vec2 q;uniform sampler2D A,B,C,F;uniform vec4 bx;uniform vec2 res,cu,cv;uniform float p,t,loaded;uniform vec4 rb[6];uniform vec3 rv[6];
float h(vec2 a){a=fract(a*vec2(123.34,456.21));a+=dot(a,a+45.32);return fract(a.x*a.y);}
float n(vec2 a){vec2 i=floor(a),f=fract(a);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 a){float s=0.,k=.5;for(int i=0;i<5;i++){s+=k*n(a);a=mat2(1.6,1.2,-1.2,1.6)*a;k*=.5;}return s;}
vec3 L(vec3 c){return c*c;}
float heat(vec2 w,int id,float T){for(int i=0;i<6;i++){if(i==id){vec4 r=rb[i];vec3 v=rv[i];float d=length((w-v.yz)/vec2(4.6,2.9));return smoothstep(0.,1.,(T-v.x-d*.11+.03*(fb(w*2.+t*.2)-.5))/.085);}}return 0.;}
float rect(vec2 w,float a,float b,float c,float d,float s){vec2 e=max(vec2(a,c)-w,w-vec2(b,d));return smoothstep(s,0.,max(e.x,e.y));}
void main(){vec2 s=vec2(q.x*res.x,(1.-q.y)*res.y);vec2 u=(s-bx.xy)/bx.zw;u.y=1.-u.y;vec2 w=vec2((u.x-cu.x)/cu.y,(u.y-cv.x)/cv.y);
 float season=smoothstep(1.,2.,p),T=clamp(p,0.,1.2),K=p-2.;int id=-1;
 float roof=8.75-abs(w.x)*.728;
 for(int i=0;i<6;i++){vec4 r=rb[i];if(w.x>r.x&&w.x<r.y&&w.y>r.z&&w.y<r.w)id=i;}
 bool inh=id>=0&&(id!=4||w.y<roof);if(!inh)id=-1;
 float hot=season*(1.-smoothstep(.0,.9,K));
 vec2 sh=vec2(n(vec2(w.x*3.,w.y*5.-t*1.7))-.5,n(vec2(w.x*4.+7.,w.y*4.-t*1.3))-.5)*season*(inh?.0009*hot:.0013);
 vec2 uu=u+sh;
 vec3 a=L(texture2D(A,uu).rgb),b=L(texture2D(B,uu).rgb),c=L(texture2D(C,uu).rgb);
 float wm=0.,cl=0.;
 if(inh){wm=heat(w,id,T);cl=heat(w,id,K);}
 else{float m=0.;for(int i=0;i<6;i++){float hh=smoothstep(rv[i].x+.03,rv[i].x+.15,T);vec4 r=rb[i];vec2 ctr=vec2((r.x+r.y)*.5,(r.z+r.w)*.5);float g=exp(-dot(w-ctr,w-ctr)*.05);m+=hh*g;cl+=g;}wm=clamp(m/max(cl,.001),0.,1.);cl=0.;}
 vec3 night=mix(a,b,wm);
 if(inh){float fr=wm*(1.-wm)*4.;night+=vec3(1.,.42,.1)*fr*.055;}
 // July: white hot, then cool
 vec3 jh=c*vec3(1.55,1.18,.74)+vec3(.10,.052,.006);jh=mix(jh,vec3(dot(jh,vec3(.33)))*vec3(1.18,1.02,.8),.22);
 vec3 jc=c*vec3(1.02,1.07,1.12);vec3 jo=c*vec3(1.22,1.14,1.)+.02;
 vec3 jul=inh?mix(jh,jc,cl)+vec3(.12,.42,.75)*cl*(1.-cl)*.5:jo;
 float k=smoothstep(0.,1.,season*1.7-.7*fb(w*.55+3.));
 vec3 col=mix(night,jul,k);
 // the ducts carry it
 float dt=rect(w,-3.4,3.5,-.74,-.38,.03),dr=rect(w,-.085,.085,-.4,5.5,.03),d1=rect(w,-2.3,3.3,2.6,2.81,.03),d2=rect(w,0.,1.5,5.37,5.57,.03),dp=rect(w,-3.42,-2.8,-1.24,-.7,.03);
 float path=min(min(mix(9.,abs(w.x+3.1)*.03,max(dt,dp)),mix(9.,.1+(w.y+.5)*.075,dr)),min(mix(9.,.33+abs(w.x)*.05,d1),mix(9.,.55+abs(w.x)*.04,d2)));
 float dm=max(max(max(dt,dr),max(d1,d2)),dp),pulse=.65+.35*sin(path*60.-t*3.2);
 float dh=smoothstep(path,path+.07,T-.02)*(1.-smoothstep(1.02,1.2,p)),dc=smoothstep(path,path+.07,K-.0);
 float lu=dot(col,vec3(.3,.5,.2));col+=dm*(vec3(1.,.36,.06)*dh*(.08+4.*min(lu,.3))+vec3(.1,.5,1.)*dc*(.05+.7*min(lu,.45)))*pulse;
 // air lifting out of the vents while a room is changing
 for(int i=1;i<6;i++){vec3 v=rv[i];vec2 e=w-v.yz;if(e.y>0.&&e.y<2.2&&id==i){float wd=.16+e.y*.42;float g=exp(-e.x*e.x/(wd*wd))*smoothstep(2.2,.2,e.y);float st=pow(fb(vec2(e.x*3.2/(.4+e.y),e.y*1.5-t*.95)+float(i)*9.),2.2)*3.;
  float on=smoothstep(v.x-.01,v.x+.05,T)*(1.-smoothstep(v.x+.22,v.x+.5,T)*.75)*(1.-smoothstep(1.,1.15,p)),oc=smoothstep(v.x-.01,v.x+.05,K)*(1.-smoothstep(v.x+.22,v.x+.6,K)*.6);
  col+=g*st*(vec3(1.,.5,.18)*on*.10+vec3(.45,.8,1.)*oc*.16);}}
 // breath over the beds while it is cold
 if(id==5||id==3){for(int j=0;j<3;j++){vec2 o=j==0?vec2(2.05,3.72):j==1?vec2(-2.62,3.68):vec2(-1.76,3.68);float ph=fract(t*.23+float(j)*.37);vec2 e=w-o-vec2(ph*.34,ph*.62);float r=.07+ph*.32;float a0=exp(-dot(e,e)/(r*r))*smoothstep(0.,.12,ph)*(1.-ph)*(1.-ph);col+=vec3(.62,.78,.95)*a0*(.25+.9*fb(w*7.-vec2(0.,t*.4)))*.42*(1.-wm)*(1.-k);}}
 // chimney
 {vec2 e=w-vec2(1.96,9.34);if(e.y>0.){float x=e.x-e.y*.35-(fb(vec2(e.y*.8-t*.35,3.))-.5)*e.y*1.1;float wd=.18+e.y*.28;float g=exp(-x*x/(wd*wd))*smoothstep(0.,.25,e.y)*exp(-e.y*.42);col=mix(col,vec3(.30,.38,.5),g*fb(vec2(e.x*1.6,e.y*1.6-t*.7))*.85*smoothstep(.02,.16,T)*(1.-season));}}
 // snow: three depths, never indoors
 float ins=inh?0.:1.;if(w.y<-.05||(abs(w.x)<4.62&&w.y<5.4))ins=0.;
 if(ins>0.&&season<1.){float fl=0.;for(int i=0;i<3;i++){float z=1.+float(i)*.75;vec2 g=vec2(w.x*.95/z*2.2+sin(t*.35+w.y*.5/z+float(i))*.35+t*.12,w.y*1./z*2.2+t*(.75-.13*float(i))*1.5/z);g*=1.+float(i)*.5;vec2 ce=floor(g),f=fract(g)-.5;vec2 of=(vec2(h(ce+float(i)*17.),h(ce+31.+float(i)))-.5)*.7;float r=.035+.05*h(ce+5.);fl+=smoothstep(r,r*.25,length(f-of))*step(.45,h(ce+77.))*(.85-.2*float(i));}col=mix(col,vec3(.72,.82,.95),clamp(fl,0.,1.)*.62*(1.-season));}
 // frost on the glass you look through
 float cold=1.-smoothstep(.0,.85,p);if(cold>0.){float mn=min(res.x,res.y);vec2 m=min(s,res-s)/(mn*(.34+.36*cold));float f=0.,fr=0.;if(m.x<1.&&m.y<1.){fr=texture2D(F,vec2(m.x,1.-m.y)).r;f=smoothstep(0.,.7,fr)*smoothstep(1.,.35,max(m.x,m.y))*smoothstep(0.,.25,cold);}
  float side=mix(.55,1.,step(res.x*.5,s.x));col=mix(col,vec3(.50,.66,.84),f*(.35+.65*fr)*side*.8);}
 // a little shade where the words sit
 col*=1.-.30*smoothstep(.62,1.,q.y)*(1.-season);col*=mix(1.,.72,smoothstep(.22,.0,q.y));
 col+=(h(s+fract(t))-.5)*.006;
 gl_FragColor=vec4(sqrt(max(col,0.)),1.);}`
let gl, U = {}, tex = [], have = {}, seen = ''
const load = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => (i.decode ? i.decode() : Promise.resolve()).then(() => ok(i), () => ok(i)); i.onerror = no; i.src = src })
function boot() {
  gl = cv.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'high-performance' }); if (!gl) return false
  if (!gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT).precision) return gl = null, false
  const pr = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, 'attribute vec2 a;varying vec2 q;void main(){q=a*.5+.5;gl_Position=vec4(a,0,1);}'], [gl.FRAGMENT_SHADER, FS]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) { console.error(gl.getShaderInfoLog(o)); gl = null; return false } gl.attachShader(pr, o) }
  gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { gl = null; return false } gl.useProgram(pr)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.bindAttribLocation(pr, 0, 'a'); const al = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(al); gl.vertexAttribPointer(al, 2, gl.FLOAT, false, 0, 0)
  for (const n of ['A', 'B', 'C', 'F', 'bx', 'res', 'cu', 'cv', 'p', 't', 'rb', 'rv']) U[n] = gl.getUniformLocation(pr, n)
  gl.uniform4fv(U.rb, new Float32Array(ROOMS.flatMap(r => r.slice(1, 5)))); gl.uniform3fv(U.rv, new Float32Array(ROOMS.flatMap(r => [r[5], r[6], r[7]])))
  ;['A', 'B', 'C', 'F'].forEach((n, i) => { gl.uniform1i(U[n], i); tex[i] = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex[i]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array(i === 3 ? [0, 0, 0] : [10, 25, 45])); for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, b) })
  cv.addEventListener('webglcontextlost', () => { gl = null; document.documentElement.classList.remove('gl'); plain() }); return true
}
async function pictures() {
  const v = view; if (seen === v) return; seen = v
  const put = (i, im) => { if (seen !== v || !gl) return; gl.activeTexture(gl.TEXTURE0 + i); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im) }
  const [a, b] = await Promise.all([load(`${KIT}cold-${v}.webp`), load(`${KIT}warm-${v}.webp`)]); put(0, a); put(1, b); put(2, a); document.documentElement.classList.add('gl'); have.go = true; draw(performance.now())
  load(KIT + 'frost.webp').then(i => put(3, i)); if (YEAR) put(2, await load(`${KIT}july-${v}.webp`)); have.july = true
}
// no WebGL: the same three pictures, cross-faded
let plainOn = false; function plain() { if (!plainOn) { plainOn = true; for (const n of ['warm', YEAR ? 'july' : 'warm']) { const i = new Image(); i.alt = ''; i.src = `${KIT}${n}-${view}.webp`; i.className = 'alt'; cv.before(i) } } const [w, j] = document.querySelectorAll('.alt'), c = CAM[view], z = p < .02 ? -3 : -.17 + 9.4 * sm(.1, 1, p), y = box.y + box.h * (1 - c.v[0] - c.v[1] * z); w.style.clipPath = `inset(${Math.max(0, y).toFixed(1)}px 0 0 0)`; j.style.opacity = sm(1, 2, p) }
let dpr = Math.min(devicePixelRatio || 1, 2), slow = 0
function size() { place(); if (gl) { const k = Math.min(dpr, 2400 / box.W, Math.sqrt(2.2e6 / box.W / box.H)); cv.width = Math.round(box.W * k); cv.height = Math.round(box.H * k); gl.viewport(0, 0, cv.width, cv.height); pictures() } words() }
let last = 0
function draw(now) {
  if (!gl || !have.go) return; const c = CAM[view]
  gl.uniform4f(U.bx, box.x, box.y, box.w, box.h); gl.uniform2f(U.res, box.W, box.H); gl.uniform2f(U.cu, ...c.u); gl.uniform2f(U.cv, ...c.v); gl.uniform1f(U.p, p); gl.uniform1f(U.t, calm ? 8 : now / 1000 % 900); gl.drawArrays(gl.TRIANGLES, 0, 3)
}
let raf = 0
function tick(now) {
  raf = 0; const dt = Math.min(.05, (now - last) / 1000 || .016), gap = now - last; last = now
  const d = goal - p; p += calm ? d : d * (1 - Math.exp(-dt * (touched ? 7 : 1.15))); if (Math.abs(d) > .0004) words()
  draw(now); if (!gl && plainOn) plain()
  // too slow for this phone: fewer pixels, same picture
  if (gl && have.july && gap > 40 && gap < 400) { if (++slow > 25 && dpr > .8) { dpr *= .75; slow = 0; size(); draw(now) } } else slow = Math.max(0, slow - 1)
  if (visible && (!calm || Math.abs(d) > .0004)) wake()
}
const wake = () => { if (!raf) raf = requestAnimationFrame(tick) }
if (!boot()) { gl = null; place(); plain() }
size(); let wk = innerWidth; addEventListener('resize', () => { size(); if (gl) draw(performance.now()); else plain(); wake() })
new IntersectionObserver(e => { visible = e[0].isIntersecting; if (visible) wake() }).observe(hero)
if (!calm) setTimeout(() => { if (!touched) { goal = YEAR ? .52 : .3; wake() } }, 900)
wake()

/* ---- turning it ---- */
const set = v => { touched = true; goal = clamp(v, 0, MAX); wake() }
let prev = null; const ang = e => { const r = dial.getBoundingClientRect(); return Math.atan2(e.clientY - r.top - r.height / 2, e.clientX - r.left - r.width / 2) * 180 / Math.PI }
dial.addEventListener('pointerdown', e => { dial.setPointerCapture(e.pointerId); prev = ang(e); dial._m = 0; goal = p; touched = true })
dial.addEventListener('pointermove', e => { if (prev === null) return; const a = ang(e); let d = a - prev; if (d > 180) d -= 360; if (d < -180) d += 360; prev = a; dial._m += Math.abs(d); set(goal + d / SPAN * MAX) })
const up = e => { if (prev !== null && dial._m < 4 && e.type === 'pointerup') { let a = ang(e) + 90; if (a > 180) a -= 360; set((a - A0) / SPAN * MAX) } prev = null }
dial.addEventListener('pointerup', up); dial.addEventListener('pointercancel', up)
dial.addEventListener('wheel', e => { e.preventDefault(); set(goal + e.deltaY * .0016) }, { passive: false })
dial.addEventListener('keydown', e => { const k = { ArrowRight: .08, ArrowUp: .08, ArrowLeft: -.08, ArrowDown: -.08, PageUp: .5, PageDown: -.5 }[e.key]; if (k) { e.preventDefault(); set(goal + k) } else if (e.key === 'Home') { e.preventDefault(); set(0) } else if (e.key === 'End') { e.preventDefault(); set(MAX) } })
window.__house = v => { touched = true; p = goal = v; words(); wake() }   // for the picture taker
