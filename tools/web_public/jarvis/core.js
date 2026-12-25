/* JARVIS'S CORE (team wave 12-25): one sphere of living light, the one effect of the JARVIS tab. It replaces the radar, the tick rings, the
 * turning arcs and the four panels that sat on top of them (jarvis/hud.js draws those on the retired full screen only).
 * A small WebGL shader: two shells of light filaments (front and back, so it has depth), a hot heart, a glass rim and highlight.
 *   standing by   a slow breath; dimmer and slower while the PC is off or trading is paused (the page's own live model)
 *   listening     the shell opens and every word the phone hears pulls a ring IN (hear())
 *   thinking      the filaments wind up around the heart
 *   speaking      every word he says pushes a ring OUT (word()); a voice that reports no words gets a syllable rhythm instead
 * Nothing moves behind text: the state word and the greeting sit under the sphere, the numbers in their own grid.
 * Speed: one draw of one quad, 60 frames a second while he listens / thinks / speaks, 30 at rest, none when the page is hidden, the core is off
 * screen or an intro film plays; a slow phone gets fewer pixels, never fewer frames. prefers-reduced-motion = one still picture per state.
 * No WebGL = a still painted sphere. No library, no outside host.
 *
 *   import { mountCore } from './core.js';
 *   const h = mountCore(hostEl, { facts: el });   h.setState('idle'|'listening'|'thinking'|'speaking'), h.setLevel(0..1), h.hear(), h.word(),
 *   h.setData(dataOf(renModel)), h.destroy(), h.frames (frames drawn: tests read it), h.motion ('on' | 'off')
 * Test: tests/test_jarvis_core_live.cjs. */
import { dataOf } from './hud.js?v=11';
export { dataOf };

const VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
const FS = `precision highp float;
uniform vec2 r;uniform float t,l,hs,th,sp,re,w;uniform vec4 ro;uniform vec4 ri;
float h(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
float rg(vec3 p){float s=0.,a=.6;for(int i=0;i<3;i++){float v=1.-abs(2.*n(p)-1.);s+=a*v*v*v;p=p*2.03+7.1;a*=.5;}return s;}
vec3 ry(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(c*p.x+s*p.z,p.y,c*p.z-s*p.x);}
vec3 rx(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(p.x,c*p.y-s*p.z,s*p.y+c*p.z);}
void main(){
 vec2 u=(gl_FragCoord.xy*2.-r)/min(r.x,r.y);float d=length(u);vec2 dir=u/max(d,1e-4);
 float wob=n(vec3(dir*1.7,t*.55))+.5*n(vec3(dir*3.6,t*.9+4.))-.75;
 float R=.585+.010*sin(t*1.1)*(1.-re*.5)+l*.045-th*.03+wob*(.018+l*.17*(hs+sp));
 vec3 deep=vec3(.02,.20,.52),ice=vec3(.27,.76,1.),hot=vec3(.90,.98,1.);vec3 c=vec3(0.);float A=0.;
 if(d<R){float q=d/R,z=sqrt(max(0.,1.-q*q));vec3 N=vec3(u/R,z);
  float tw=th*(2.6-2.2*q);
  vec3 P=rx(ry(N,w+tw),.35),B=rx(ry(vec3(N.xy,-z),w*.7-tw*.6),.35);
  float wp=n(P*1.6+vec3(0.,t*.12,0.));
  float f=rg(P*(1.75+th*.7)+wp*1.1+vec3(0.,0.,t*.10)),b=rg(B*1.9+3.7+n(B*1.5)*1.0-vec3(0.,t*.08,0.));
  float fr=pow(1.-z,2.2);
  float ht=exp(-q*q*(7.5+hs*9.-l*3.));
  c=deep*(.20+.55*fr+.25*(1.-q));
  c+=mix(deep,ice,.45)*b*.55*(.35+.65*z);
  c+=ice*pow(f,1.5)*(1.05+l*.9)*(.35+.75*z);
  c+=hot*pow(max(f-.62,0.),1.6)*2.2;
  c+=mix(ice,hot,.65)*ht*(.62+l*.75+th*.25*(.5+.5*sin(t*5.)));
  c+=ice*fr*(.75+hs*.5);
  c+=hot*pow(max(dot(N,normalize(vec3(-.45,.62,.72))),0.),70.)*.55;
  c+=ice*pow(max(dot(N,normalize(vec3(.5,-.75,.35))),0.),9.)*.10;
  A=smoothstep(R,R-.012,d);c*=A;A*=.96;}
 float o=max(d-R,0.),g=exp(-o*8.5)*(.34+l*.35+hs*.08)*step(R-.012,d);vec3 G=mix(deep,ice,.55)*g;
 for(int i=0;i<4;i++){float a=i==0?ro.x:i==1?ro.y:i==2?ro.z:ro.w;if(a<1.){float x=R+a*.27;G+=ice*exp(-abs(d-x)*(70.-30.*a))*(1.-a)*(1.-a)*.85;}
  float e=i==0?ri.x:i==1?ri.y:i==2?ri.z:ri.w;if(e<1.){float x=R+(1.-e)*.27;G+=ice*exp(-abs(d-x)*(45.+25.*e))*e*(1.-e)*2.6;}}
 G*=smoothstep(.96,.78,d);
 c+=G;c*=1.-re*.34;c=1.-exp(-c*1.55);
 A=max(A,clamp(max(c.r,max(c.g,c.b)),0.,1.));
 gl_FragColor=vec4(c,A);}`;

const WORDS = { idle: 'Standing by', listening: 'Listening', thinking: 'Thinking', speaking: 'Speaking', alert: 'Check this' };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

function glOf(cv) {
  const g = cv.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, powerPreference: 'low-power' }); if (!g) return null;
  const sh = (ty, src) => { const s = g.createShader(ty); g.shaderSource(s, src); g.compileShader(s); return g.getShaderParameter(s, g.COMPILE_STATUS) ? s : null; };
  const v = sh(g.VERTEX_SHADER, VS), f = sh(g.FRAGMENT_SHADER, FS); if (!v || !f) return null;
  const p = g.createProgram(); g.attachShader(p, v); g.attachShader(p, f); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) return null;
  g.useProgram(p); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
  const a = g.getAttribLocation(p, 'a'); g.enableVertexAttribArray(a); g.vertexAttribPointer(a, 2, g.FLOAT, false, 0, 0);
  const U = {}; ['r', 't', 'l', 'hs', 'th', 'sp', 're', 'w', 'ro', 'ri'].forEach((k) => { U[k] = g.getUniformLocation(p, k); });
  return { g, U };
}

export function mountCore(host, opts) {
  const o = opts || {}; if (!host || typeof document === 'undefined') return null;
  host.classList.add('jhud', 'jcore'); host.textContent = '';
  const stage = el('div', 'jcore-stage'); let cv = el('canvas', 'jhud-cv'); cv.setAttribute('aria-hidden', 'true'); stage.append(cv);
  const word = el('p', 'jcore-s jhud-mid'), boot = el('p', 'jcore-b jhud-bt'); word.setAttribute('role', 'status');
  host.append(stage, word, boot);
  // the numbers: their own quiet grid (o.facts), never on top of the light
  const fh = o.facts || null, P = {};
  if (fh) { fh.textContent = ''; for (const k of ['z', 'a', 'b', 'n', 'p']) { const p = el('div', 'jhud-p jcore-f'); p.dataset.k = k; const l = el('span', 'jhud-pl'), v = el('b', 'jhud-pv'), s = el('span', 'jhud-ps'); p.append(l, v, s); if (k === 'p') p.hidden = true; fh.append(p); P[k] = { p, l, v, s }; } }
  const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.fx === 'off'; } catch (e) { return false; } };
  const H = { frames: 0, motion: reduced() ? 'off' : 'on', state: 'idle', level: 0, data: null, gl: false, setState, setLevel, setData, hear, word: say, destroy, draw: () => paint(performance.now()) };
  let G = null; try { G = glOf(cv); } catch (e) { G = null; }
  if (!G) { const c2 = el('canvas', 'jhud-cv'); c2.setAttribute('aria-hidden', 'true'); cv.replaceWith(c2); cv = c2; }
  H.gl = !!G;
  const mix = { hs: 0, th: 0, sp: 0, re: 0 }, out = [9, 9, 9, 9], inn = [9, 9, 9, 9];
  let raf = 0, last = 0, T = 3.7, spin = 0.6, amp = 0, on = true, dead = false, scale = 1, slow = 0, seen = 0, lastWord = 0, rest = 0, io = null, ro = null, mo = null, mq = null, fit = true;
  const active = () => H.state !== 'idle' || out.some((x) => x < 1) || inn.some((x) => x < 1) || amp > 0.03;

  function size() {
    const b = stage.getBoundingClientRect(), k = Math.min(2, window.devicePixelRatio || 1) * scale, W = Math.max(64, Math.round(b.width * k)), Q = Math.max(64, Math.round(b.height * k));
    if (cv.width !== W || cv.height !== Q) { cv.width = W; cv.height = Q; } fit = false;
  }
  function still() {                                                // no WebGL: the same sphere, painted once per state
    const c = cv.getContext('2d'); if (!c) return; const W = cv.width, Q = cv.height, m = Math.min(W, Q) / 2, R = m * 0.585; c.clearRect(0, 0, W, Q); c.save(); c.translate(W / 2, Q / 2);
    const k = 1 - rest * 0.3, glow = c.createRadialGradient(0, 0, R * 0.9, 0, 0, m * 0.98); glow.addColorStop(0, `rgba(42,168,255,${0.4 * k})`); glow.addColorStop(1, 'rgba(42,168,255,0)'); c.fillStyle = glow; c.beginPath(); c.arc(0, 0, m, 0, 7); c.fill();
    const b = c.createRadialGradient(0, 0, 0, 0, 0, R); b.addColorStop(0, '#e6faff'); b.addColorStop(H.state === 'listening' ? 0.12 : 0.26, '#5fd6ff'); b.addColorStop(0.62, '#0b4f8a'); b.addColorStop(0.9, '#06304f'); b.addColorStop(1, '#5fd6ff'); c.globalAlpha = k; c.fillStyle = b; c.beginPath(); c.arc(0, 0, R, 0, 7); c.fill();
    if (H.state !== 'idle') { c.strokeStyle = 'rgba(95,214,255,.6)'; c.lineWidth = Math.max(1, m * 0.012); c.beginPath(); c.arc(0, 0, R * 1.22, 0, 7); c.stroke(); }
    c.restore();
  }
  function paint(now) {
    if (dead) return; if (fit) size();
    const dt = clamp((now - (last || now)) / 1000, 0, 0.1), move = H.motion === 'on'; last = now;
    const to = { hs: H.state === 'listening' ? 1 : 0, th: H.state === 'thinking' ? 1 : 0, sp: H.state === 'speaking' ? 1 : 0, re: H.state === 'idle' ? rest : 0 };
    for (const k in to) mix[k] = move ? mix[k] + (to[k] - mix[k]) * (1 - Math.exp(-dt * 6)) : to[k];
    if (move) {
      if (H.state === 'speaking' && now - seen > 700 && now - lastWord > 260 + 130 * Math.abs(Math.sin(now * 0.0031))) { say(true); }   // a voice with no word events
      amp += (Math.max(H.level, 0) - amp) * (1 - Math.exp(-dt * (H.level > amp ? 22 : 7))); H.level *= Math.exp(-dt * 5.5);
      T += dt * (1 - mix.re * 0.45); spin += dt * (0.16 + mix.th * 1.7 + mix.sp * 0.22 + amp * 0.3) * (1 - mix.re * 0.4);
      for (let i = 0; i < 4; i++) { if (out[i] < 1) out[i] += dt / 1.05; if (inn[i] < 1) inn[i] += dt / 0.7; }
    } else amp = H.state === 'speaking' || H.state === 'listening' ? 0.35 : 0;
    if (G) { const { g, U } = G; g.viewport(0, 0, cv.width, cv.height); g.uniform2f(U.r, cv.width, cv.height); g.uniform1f(U.t, T); g.uniform1f(U.l, amp); g.uniform1f(U.hs, mix.hs); g.uniform1f(U.th, mix.th); g.uniform1f(U.sp, mix.sp); g.uniform1f(U.re, mix.re); g.uniform1f(U.w, spin);
      g.uniform4f(U.ro, out[0], out[1], out[2], out[3]); g.uniform4f(U.ri, inn[0], inn[1], inn[2], inn[3]); g.drawArrays(g.TRIANGLES, 0, 3); } else still();
    H.frames++;
  }
  // the page's one shared frame loop when it is there (olympus/perf.js); a plain frame before that
  const nextF = (f) => { const L = window.OlyPerf; return L && L.frame ? L.frame(f, host) : requestAnimationFrame(f); };
  const held = () => document.documentElement.classList.contains('oly-intro-on');
  const can = () => !dead && H.motion === 'on' && !!G && !document.hidden && on;
  function loop(now) {
    raf = 0; if (!can()) { last = 0; return; }
    const busy = active(), gap = now - last;
    if (busy || !last || gap >= 30) {
      if (busy && last && gap < 100) { slow = slow * 0.94 + gap * 0.06; if (slow > 23 && scale > 0.5) { scale = Math.max(0.5, scale * 0.78); slow = 14; fit = true; } }
      paint(now);
    }
    if (H.frames && held()) { last = 0; return; }                  // a film is over the page: one frame, then still (mo below starts it again)
    raf = nextF(loop);
  }
  const kick = () => { if (!raf && can()) { last = 0; raf = nextF(loop); } };
  const redraw = () => { if (can()) kick(); else paint(performance.now()); };
  function ring(set) { let k = 0; for (let i = 1; i < 4; i++) if (set[i] > set[k]) k = i; set[k] = 0; }
  /** the phone heard a word (speech recognition) */
  function hear() { if (H.state !== 'listening') return; H.level = Math.min(1, 0.55 + H.level * 0.5); ring(inn); redraw(); }
  /** JARVIS said a word (the voice's own word event; guess = the syllable rhythm of a voice that sends none) */
  function say(guess) { const now = performance.now(); if (guess !== true) seen = now; if (now - lastWord > 230) { ring(out); lastWord = now; } H.level = Math.min(1, 0.5 + 0.4 * Math.abs(Math.sin(now * 0.013))); if (guess !== true) redraw(); }
  function setLevel(v) { H.level = clamp(+v || 0, 0, 1); redraw(); }
  function setState(s) {
    const was = H.state; H.state = WORDS[s] ? s : 'idle'; host.dataset.state = H.state; word.textContent = WORDS[H.state];
    if (H.state === 'idle') H.level = 0; if (H.state === 'speaking' && was !== 'speaking') { seen = 0; ring(out); } redraw();
  }
  function setData(d) {
    if (!d || !Array.isArray(d.arcs)) return; H.data = d;
    for (const a of d.arcs) { const p = P[a.k]; if (!p) continue; p.l.textContent = a.label; p.v.textContent = a.big; p.s.textContent = a.sub; p.p.dataset.tone = a.tone;
      if (a.k === 'b') rest = a.tone === 'off' || /PAUSED|OFF|CLOSED/.test(a.big) ? 1 : 0; }
    if (P.p) { P.p.p.hidden = !d.price || d.price === '—'; P.p.l.textContent = 'NQ'; P.p.v.textContent = d.price; P.p.s.textContent = 'last price from the PC'; P.p.p.dataset.tone = 'ice'; }
    boot.textContent = d.boot; host.dataset.level = d.level; host.dataset.live = d.has ? '1' : '0'; host.dataset.rest = String(rest); redraw();
  }
  const onData = (e) => { try { setData(dataOf(e.detail)); } catch (err) { /* the last numbers stay */ } };
  function destroy() { dead = true; if (typeof raf === 'function') raf(); else if (raf) cancelAnimationFrame(raf); removeEventListener('ren:data', onData); document.removeEventListener('visibilitychange', kick); [io, ro, mo].forEach((x) => { if (x) x.disconnect(); }); if (G) { const x = G.g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); } }
  addEventListener('ren:data', onData); document.addEventListener('visibilitychange', kick);
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (dead) return; G = null; }, false);
  cv.addEventListener('webglcontextrestored', () => { try { G = glOf(cv); } catch (e) { G = null; } fit = true; redraw(); }, false);
  try { io = new IntersectionObserver((es) => { on = es[es.length - 1].isIntersecting; kick(); }); io.observe(host); } catch (e) { on = true; }
  try { ro = new ResizeObserver(() => { fit = true; redraw(); }); ro.observe(stage); } catch (e) { /* fixed size */ }
  try { mo = new MutationObserver(kick); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* stays */ }
  try { mq = matchMedia('(prefers-reduced-motion: reduce)'); mq.addEventListener('change', () => { H.motion = reduced() ? 'off' : 'on'; host.dataset.motion = H.motion; redraw(); }); } catch (e) { /* old Safari */ }
  host.dataset.motion = H.motion; host.dataset.gl = G ? '1' : '0'; setState('idle');
  const M0 = window.REN && window.REN.last ? window.REN.last.m : null; setData(dataOf(M0 || null));
  return H;
}
