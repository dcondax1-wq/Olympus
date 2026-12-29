/* Gale & Daughters: the roof you lay with your finger. Rendered pictures, one small WebGL program; without it the page still works. */
(() => {
const $ = s => document.querySelector(s), pin = $('#pin'), hero = $('#hero'), cv = $('#roof'), still = $('#still'), done = $('#done-still'), nEl = $('#n'), ofEl = $('#of');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, tallQ = matchMedia('(max-aspect-ratio: 1/1)');
let view = tallQ.matches ? 'phone' : 'wide', gl, S = [], lit = 0, fin = false, total = 0, laid = 0, lastTouch = 0, visible = true, raf = 0, ready = false;
const load = src => new Promise((ok, no) => { const i = new Image(); i.decoding = 'async'; i.onload = () => (i.decode ? i.decode().catch(() => {}) : Promise.resolve()).then(() => ok(i)); i.onerror = no; i.src = src; });

const VS = 'attribute vec2 p;varying vec2 v;uniform vec4 fit;void main(){vec2 s=p*.5+.5;v=vec2(s.x,1.-s.y)*fit.xy+fit.zw;gl_Position=vec4(p,0.,1.);}';
const NOISE = 'float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}';
const FS = `precision highp float;varying vec2 v;uniform sampler2D A,B,C,SA,SC,M;uniform float t,lit,flash,rdy;uniform vec2 win;uniform float asp,hor;${NOISE}
vec3 sky(sampler2D s,vec2 u,float sp){float d=clamp((hor-u.y)/hor,0.,1.);vec2 w=vec2(.035*sp,-.022*sp*d)*(.25+d);
 w+=(vec2(n(u*vec2(5.,9.)+t*.03),n(u*vec2(5.,9.)+7.-t*.03))-.5)*.05*d;
 float a=fract(t*.045),b=fract(t*.045+.5);vec2 lim=vec2(.002,.998);
 vec3 x=texture2D(s,clamp(u-w*(a-.5),lim.x,lim.y)).rgb,y=texture2D(s,clamp(u-w*(b-.5),lim.x,lim.y)).rgb;return mix(x,y,abs(a-.5)*2.);}
void main(){vec3 a=texture2D(A,v).rgb,b=texture2D(B,v).rgb;vec4 m=texture2D(M,v);float d=distance(v*vec2(asp,1.),win*vec2(asp,1.));
 float l=smoothstep(0.,1.,lit*2.7-d*1.2);
 float wet=(1.-l)*(1.-m.g);float run=pow(n(vec2(v.x*150.,v.y*7.-t*.5)),5.)*smoothstep(hor+.12,hor+.4,v.y);
 vec3 c=a+run*wet*vec3(.10,.13,.15);
 c+=c*flash*(.55+.8*m.g);
 vec3 s=sky(SA,v,1.);s+=s*flash*1.5*smoothstep(.6,.0,distance(v,vec2(.72,.12)));
 c=mix(c,s,m.g);
 if(rdy>.5&&l>0.){vec3 e=mix(b,sky(SC,v,.6),m.g);c=mix(c,e,l);}
 gl_FragColor=vec4(c,1.);}`;
const VT = 'attribute vec2 p;attribute vec2 uv;attribute vec2 k;varying vec2 v;varying vec2 q;uniform vec4 fit;void main(){vec2 s=(p-fit.zw)/fit.xy;v=uv;q=k;gl_Position=vec4(s.x*2.-1.,1.-s.y*2.,0.,1.);}';
const FT = `precision highp float;varying vec2 v;varying vec2 q;uniform sampler2D B,C,M;uniform float lit,flash,asp;uniform vec2 win;void main(){float m=texture2D(M,v).r;if(q.y<0.){gl_FragColor=vec4(.02,.03,.035,q.x*m);return;}
 vec3 c=texture2D(B,v).rgb;c+=c*(flash*.55+q.y*.5);if(lit>0.){float d=distance(v*vec2(asp,1.),win*vec2(asp,1.));c=mix(c,texture2D(C,v).rgb,smoothstep(0.,1.,lit*2.7-d*1.2));}gl_FragColor=vec4(c,q.x*m);}`;
const FR = `precision highp float;varying vec2 v;uniform float t,wet,asp,hor,px;${NOISE}
float rain(vec2 u,float w,float len,float sp,float th){u.x+=u.y*.09;float c=floor(u.x/w);float o=h(vec2(c,9.));u.y=u.y/len-t*sp*(.8+.5*h(vec2(c,3.)))+o*50.;float r=floor(u.y);vec2 f=vec2(fract(u.x/w),fract(u.y));float k=h(vec2(c,r));float x=.15+.7*h(vec2(k,c));
 return step(.62,k)*smoothstep(th,0.,abs(f.x-x)*w)*smoothstep(0.,.5,f.y)*smoothstep(1.,.92,f.y);}
void main(){vec2 u=vec2(gl_FragCoord.x,-gl_FragCoord.y)/px;float r=rain(u,7.,90.,7.5,.8)*.16+rain(u+31.,16.,170.,5.6,1.1)*.22+rain(u+77.,46.,300.,4.2,1.7)*.22;
 vec2 g=v*vec2(asp,1.)*vec2(46.,64.);vec2 i=floor(g);float ph=t*1.7+h(i)*20.;vec2 o=vec2(h(i+floor(ph)),h(i+floor(ph)+4.))*.6+.2;float e=fract(ph);float dd=length((fract(g)-o)*vec2(1.,1.6));
 float sp=smoothstep(.05,.0,abs(dd-e*.26))*(1.-e)*step(.72,h(i+floor(ph)+8.))*smoothstep(hor+.2,hor+.5,v.y);
 gl_FragColor=vec4(vec3(.80,.89,.93),(r+sp*.30)*wet);}`;

const HOR = { phone: .33, wide: .24 }, FOCUS = { phone: [.5, .22], wide: [.5, .3] };
let P = {}, U = {}, tex = {}, buf, qbuf, data, imgA, fit = [1, 1, 0, 0], win = [.7, .5], asp = 1, flash = 0, nextFlash = 2.6;

function prog(vs, fs) { const p = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const h = gl.createShader(k); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw gl.getShaderInfoLog(h); gl.attachShader(p, h); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw 'link'; const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); } return { p, u }; }
function texture(unit, img) { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t); for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img); return t; }
function size() {
  const w = pin.clientWidth, h = pin.clientHeight, r = Math.min(devicePixelRatio || 1, 2, Math.sqrt(3.2e6 / (w * h)));
  cv.width = w * r; cv.height = h * r; if (!imgA) return;
  const ia = imgA.width / imgA.height, sa = w / h, f = FOCUS[view]; asp = ia;
  const fx = sa > ia ? 1 : sa / ia, fy = sa > ia ? ia / sa : 1; fit = [fx, fy, (1 - fx) * f[0], (1 - fy) * f[1]];
  // only shingles you can see count
  total = 0; for (const s of S) { s.on = s.cx > fit[2] - .02 && s.cx < fit[2] + fx + .02 && s.y0 < fit[3] + fy && s.cy > fit[3]; if (s.on) total++; else if (s.st < 0) { s.st = 0; s.t = 1; } }
  laid = S.reduce((a, s) => a + (s.on && s.st >= 0 ? 1 : 0), 0); say();
}
const say = () => { nEl.textContent = laid; ofEl.textContent = 'of ' + total + ' laid'; };
let now = 0, last = 0;
function lay(s, delay) { if (s.st >= 0) return; s.st = now + (delay || 0); s.t = 0; if (s.on) laid++; }
function brush(x, y, r) { // picture coordinates
  let k = 0; for (const s of S) if (s.st < 0) { const dx = (s.cx - x) * asp, dy = (s.cy - y) * 1.5, d = Math.hypot(dx, dy); if (d < r * (.55 + s.cy * .75)) { lay(s, d * .9 + Math.random() * .05); k++; } } if (k) say(); return k; }
function upto(f) { const need = Math.floor(f * total); if (laid >= need) return; let k = need - laid, i = 0; for (const s of S) { if (k <= 0) break; if (s.on && s.st < 0) { lay(s, i++ * .012); k--; } } say(); }
let rest = 0; function layRest() { if (rest) return; rest = 1; let i = 0; const left = total - laid; for (const s of S) if (s.st < 0) lay(s, (s.on ? i++ : 0) * Math.min(.012, 1.7 / Math.max(1, left))); say(); }
function finish() { if (fin) return; fin = true; pin.classList.add('fin'); const h = $('h1'); h.children[0].setAttribute('aria-hidden', 'true'); h.children[1].removeAttribute('aria-hidden'); }

function draw(ms) {
  raf = 0; if (!visible) return; const t = ms / 1000; let dt = Math.min(.05, t - last); last = t; now += dt;
  // scrolling lays the roof too
  const range = hero.offsetHeight - pin.offsetHeight; if (range > 40 && scrollY > 4) { const f = scrollY / range; if (f > .02) upto(Math.min(1, f * 1.25)); }
  if (!rest && laid > total * .62 && now - lastTouch > .5) layRest();
  let air = 0, out = 0, v = 0; const F = 24; // floats: 6 verts * 6 = 36 per quad, shadow + face
  const push = (s, ox, oy, sc, a, g) => { const p = s.p, c = [0, 1, 2, 0, 2, 3]; for (const i of c) { const x = p[i * 2], y = p[i * 2 + 1]; data[v++] = s.cx + (x - s.cx) * sc + ox + (y - s.cy) * s.r * (sc - 1); data[v++] = s.cy + (y - s.cy) * sc + oy + (x - s.cx) * s.r * (sc - 1); data[v++] = x; data[v++] = y; data[v++] = a; data[v++] = g; } };
  for (const s of S) { if (s.st < 0) { if (s.on) air++; continue; } if (s.st > now) { if (s.on) air++; continue; }
    if (s.t >= 1) { push(s, 0, 0, 1, 1, 0); continue; } air++; s.t = Math.min(1, (now - s.st) / .34); const e = 1 - s.t * s.t * (1.6 - .6 * s.t);
    push(s, 0, e * .012, 1 + e * .04, .55 * s.t, -1); push(s, e * s.r * .02, -e * .085 * (.4 + s.cy), 1 + e * .35, Math.min(1, s.t * 3.5), s.t > .82 ? (s.t - .82) * 1.6 : 0); }
  if (total && !air && laid >= total && ready) finish();
  if (fin && lit < 1) lit = Math.min(1, lit + dt / 3);
  if (now > nextFlash && !fin) { flash = Math.max(flash, .5); nextFlash = now + 8 + Math.random() * 6; } flash *= Math.exp(-dt * 3.2); if (fin) flash *= .9;
  gl.viewport(0, 0, cv.width, cv.height); gl.disable(gl.BLEND);
  const set = (o) => { gl.useProgram(o.p); const u = o.u; u.fit && gl.uniform4fv(u.fit, fit); u.t && gl.uniform1f(u.t, now); u.lit && gl.uniform1f(u.lit, lit); u.flash && gl.uniform1f(u.flash, flash); u.asp && gl.uniform1f(u.asp, asp); u.hor && gl.uniform1f(u.hor, HOR[view]); u.win && gl.uniform2fv(u.win, win); u.rdy && gl.uniform1f(u.rdy, ready ? 1 : 0);
    for (const [n, i] of [['A', 0], ['C', 2], ['SA', 3], ['SC', 4], ['M', 5]]) u[n] && gl.uniform1i(u[n], i); u.B && gl.uniform1i(u.B, o === P.bg ? 2 : 1); };
  const full = o => { gl.bindBuffer(gl.ARRAY_BUFFER, qbuf); const l = gl.getAttribLocation(o.p, 'p'); gl.disableVertexAttribArray(1); gl.disableVertexAttribArray(2); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  set(P.bg); full(P.bg);
  gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  if (v && ready) { set(P.sh); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, data.subarray(0, v), gl.DYNAMIC_DRAW); ['p', 'uv', 'k'].forEach((n, i) => { const l = gl.getAttribLocation(P.sh.p, n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, F, i * 8); }); gl.drawArrays(gl.TRIANGLES, 0, v / 6); }
  const wet = 1 - Math.min(1, lit * 1.8); if (wet > 0) { set(P.rn); gl.uniform1f(P.rn.u.wet, wet); gl.uniform1f(P.rn.u.px, cv.width / pin.clientWidth); full(P.rn); }
  raf = requestAnimationFrame(draw);
}
const wake = () => { if (gl && P.bg && !raf && visible) { last = performance.now() / 1000; raf = requestAnimationFrame(draw); } };

async function start() {
  const b = `p/${view}-`; const lost = () => { pin.classList.remove('gl'); gl = null; };
  $('#lay').onclick = () => { if (gl && ready) { lastTouch = now; layRest(); } else plain(); };
  if (calm) return;
  gl = cv.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'high-performance' }); if (!gl) return;
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); cancelAnimationFrame(raf); raf = 0; lost(); });
  try {
    const [a, m, sa, j] = await Promise.all([load(b + 'bare.webp'), load(b + 'mask.webp'), load(b + 'sky.webp'), fetch(b + 'shingles.json').then(r => r.json())]);
    imgA = a; win = j.win; S = j.s.map(q => { const p = q.slice(0, 8); return { p, k: q[8], cx: (p[0] + p[2] + p[4] + p[6]) / 4, cy: (p[1] + p[3] + p[5] + p[7]) / 4, y0: Math.min(p[5], p[7]), st: -1, t: 0, r: Math.random() * 2 - 1, on: false }; });
    data = new Float32Array(S.length * 72); P = { bg: prog(VS, FS), sh: prog(VT, FT), rn: prog(VS, FR) };
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    texture(0, a); texture(5, m); texture(3, sa); const black = document.createElement('canvas'); black.width = black.height = 2; for (const u of [1, 2, 4]) texture(u, black);
    buf = gl.createBuffer(); qbuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, qbuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    size(); wake(); pin.classList.add('gl');
    const [sh, li, sl] = await Promise.all([load(b + 'new.webp'), load(b + 'lit.webp'), load(b + 'skylit.webp')]); if (!gl) return;
    texture(1, sh); texture(2, li); texture(4, sl); ready = true;
    // the crew starts the first courses, so the idea is clear before a word is read
    setTimeout(() => { if (laid < 3) { let i = 0; const c = Math.min(...S.filter(s => s.on && s.cy < fit[3] + fit[1] * (view === 'phone' ? .80 : .97)).map(s => s.k)); for (const s of S) if (s.on && s.k <= c + 2) lay(s, i++ * .035); say(); } }, 500);
  } catch (e) { console.warn('roof', e); lost(); }
}
function plain() { done.src = `p/${view}-lit.webp`; done.hidden = false; done.onload = () => { requestAnimationFrame(() => done.classList.add('on')); finish(); }; }

let px = null; const at = e => { const r = pin.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * fit[0] + fit[2], (e.clientY - r.top) / r.height * fit[1] + fit[3]]; };
const stroke = e => { if (!ready || fin) return; const q = at(e), r = view === 'phone' ? .075 : .09; if (px) { const n = Math.ceil(Math.hypot((q[0] - px[0]) * asp, q[1] - px[1]) / .03); for (let i = 1; i < n; i++) brush(px[0] + (q[0] - px[0]) * i / n, px[1] + (q[1] - px[1]) * i / n, r); } const k = brush(q[0], q[1], r); px = q; lastTouch = now; if (k && e.pointerType === 'touch' && navigator.vibrate) navigator.vibrate(5); };
pin.addEventListener('pointerdown', e => { if (e.target.closest('button')) return; if (!gl) return plain(); px = null; stroke(e); });
pin.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' || e.buttons || e.pressure) stroke(e); });
for (const n of ['pointerup', 'pointercancel', 'pointerleave']) pin.addEventListener(n, () => { px = null; });
let atBook = false; const bar = () => $('.bar').classList.toggle('on', !visible && !atBook);
new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) wake(); bar(); }).observe(pin);
new IntersectionObserver(es => { atBook = es[0].isIntersecting; bar(); }, { rootMargin: '0px 0px -25% 0px' }).observe($('#book'));
document.addEventListener('visibilitychange', () => { if (!document.hidden) wake(); });
let rs; addEventListener('resize', () => { clearTimeout(rs); rs = setTimeout(() => { if (tallQ.matches !== (view === 'phone')) { location.reload(); return; } if (gl) size(); }, 120); });
start();

/* the rest of the page */
const pair = $('[data-pair]'), flip = $('.flip'); flip.onclick = () => { const w = pair.classList.toggle('was'); flip.setAttribute('aria-pressed', w); flip.firstElementChild.textContent = w ? 'Show it finished' : 'Show how we found it'; };
const fp = $('#fp'), nf = new Intl.NumberFormat('en-US'); const words = ['', 'One', 'Two', 'Three', 'Four'];
function calc() { const f = +fp.value, k = +document.querySelector('[name=pitch]:checked').value, sq = Math.ceil(f * 1.12 * k * 1.1 / 100), d = Math.max(1, Math.ceil(sq / 28)); $('#fpv').textContent = nf.format(f) + ' sq ft'; $('#sq').textContent = sq;
  $('#stack').innerHTML = '<i></i>'.repeat(sq); $('#more').textContent = `About ${nf.format(sq * 3)} bundles and ${nf.format(sq * 480)} nails. ${words[d]} ${d > 1 ? 'days' : 'day'} for our crew.`; }
$('.calc').addEventListener('input', calc); calc();
const days = $('#days'), dn = new Intl.DateTimeFormat('en-US', { weekday: 'long', month: 'short', day: 'numeric' }); for (let i = 1, k = 0; k < 4; i++) { const d = new Date(); d.setDate(d.getDate() + i); if (!d.getDay()) continue; const l = document.createElement('label'); l.innerHTML = `<input type="radio" name="day" ${k ? '' : 'checked'}><span></span>`; l.firstChild.value = l.lastChild.textContent = dn.format(d); days.append(l); k++; }
$('#bookf').addEventListener('submit', e => { e.preventDefault(); const f = new FormData(e.target); $('#ok').textContent = `${f.get('day')}, for ${f.get('what')}. This is a sample, so nothing was sent. On your site this lands on your phone.`; });
})();
