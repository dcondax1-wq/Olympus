/* JARVIS'S RINGS (home wave 12-25): the six machined rings and the glass core his film ends on, still turning, on the JARVIS home screen.
 * The picture is OURS, ray traced (tools/films/intros/jarvis_loop.py): every frame exists twice, the machine at rest (top half of the file)
 * and the same machine fully lit (bottom half). This shader decides, per point, how much of the lit one shows. So a voice does not play an
 * effect over a picture: it moves real light over real metal.
 *   standing by   a slow breath in the core (dimmer while the PC is off or trading is paused)
 *   listening     every word the phone hears pulls a wave of light IN from the outer ring (hear())
 *   thinking      the light runs round the rings, each its own way
 *   speaking      every word he says sends a wave OUT from the core (word()); a voice without word events gets a syllable rhythm
 * Seen first: the still (webp). Then the loop (one hidden video, one canvas). A phone that refuses video gets the same rings from the packed
 * still, light and all; no WebGL = the still. Nothing runs off screen, in the background, under a film; Reduce Motion = one picture per state.
 *   mountRings(host, { view, facts, base }) -> H   the same handle as jarvis/core.js: setState, setLevel, hear, word, setData, destroy, frames, motion
 * Test: tests/test_jarvis_core_live.cjs, tests/test_jarvis_hud.py. */
import { dataOf } from '../jarvis/hud.js?v=11';
export { dataOf };
const VS = 'attribute vec2 a;varying vec2 v;uniform vec4 c;void main(){v=c.xy+(a*.5+.5)*c.zw;gl_Position=vec4(a,0.,1.);}';
/* v = place in the picture (0..1, y down). q = the same measured from the core, 1 = the outer ring */
const FS = `precision highp float;varying vec2 v;uniform sampler2D s;uniform float rest,amp,hs,th,spin,sd,zm;uniform vec4 ro,ri;
float wave(float r,float a,float w){float d=(r-a)/w;return exp(-d*d);}
void main(){vec2 q=(v-vec2(.5,.452))*vec2(1.,1.3481)/.408;float r=length(q),an=atan(q.y,q.x);
 vec2 u=(v-vec2(.5,.452))*(1.-amp*.010*exp(-r*r))+vec2(.5,.452);u.y=clamp(u.y,.001,.999);
 vec3 A=texture2D(s,vec2(u.x,u.y*.5)).rgb,B=texture2D(s,vec2(u.x,.5+u.y*.5)).rgb;
 float k=rest+amp*(.95*exp(-r*r*3.2)+.16);
 for(int i=0;i<4;i++){float a=i==0?ro.x:i==1?ro.y:i==2?ro.z:ro.w;if(a<1.)k+=wave(r,.18+a*1.15,.10+.10*a)*(1.-a)*1.15;
  float e=i==0?ri.x:i==1?ri.y:i==2?ri.z:ri.w;if(e<1.)k+=wave(r,1.12-e*.98,.15-.05*e)*(.35+.65*e)*(1.-e*e*e)*1.25;}
 k+=hs*(.20*smoothstep(.55,1.,r)*smoothstep(1.35,1.,r)-.05);
 float ring=floor(clamp(r,0.,1.05)*6.),dir=mod(ring,2.)<1.?1.:-1.;
 float sw=.5+.5*cos(an*dir-spin*(1.+ring*.17)+ring*1.7);k+=th*(pow(sw,7.)*1.1*smoothstep(.22,.34,r)*smoothstep(1.2,1.02,r)+.30*exp(-r*r*9.)-.10);
 k=clamp(k,0.,1.3);vec3 c=A+(B-A)*k;
 c+=vec3(.16,.34,.72)*exp(-r*r*7.)*max(amp-.25,0.)*.30;
 c*=mix(1.,smoothstep(0.,.10,v.x)*smoothstep(1.,.90,v.x)*step(0.,v.y)*smoothstep(1.,.86,v.y),zm);float n=fract(sin(dot(gl_FragCoord.xy+sd,vec2(12.9898,78.233)))*43758.5453);gl_FragColor=vec4(c+(n-.5)/255.,1.);}`;
const WORDS = { idle: 'Standing by', listening: 'Listening', thinking: 'Thinking', speaking: 'Speaking', alert: 'Check this' };
const PW = 1080, PH = 1456, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const el = (tag, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; return e; };

function glOf(cv) {
  const g = cv.getContext('webgl', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'low-power' }); if (!g) return null;
  const sh = (ty, src) => { const s = g.createShader(ty); g.shaderSource(s, src); g.compileShader(s); return g.getShaderParameter(s, g.COMPILE_STATUS) ? s : null; };
  const v = sh(g.VERTEX_SHADER, VS), f = sh(g.FRAGMENT_SHADER, FS); if (!v || !f) return null;
  const p = g.createProgram(); g.attachShader(p, v); g.attachShader(p, f); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) return null;
  g.useProgram(p); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
  const a = g.getAttribLocation(p, 'a'); g.enableVertexAttribArray(a); g.vertexAttribPointer(a, 2, g.FLOAT, false, 0, 0);
  const U = {}; ['c', 's', 'rest', 'amp', 'hs', 'th', 'spin', 'sd', 'zm', 'ro', 'ri'].forEach((k) => { U[k] = g.getUniformLocation(p, k); });
  g.bindTexture(g.TEXTURE_2D, g.createTexture()); [[g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE], [g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR]].forEach((x) => g.texParameteri(g.TEXTURE_2D, x[0], x[1]));
  return { g, U };
}

export function mountRings(host, opts) {
  const o = opts || {}, view = o.view; if (!host || !view || typeof document === 'undefined') return null;
  const base = o.base || 'assets/hs-jarvis', D = document, root = D.documentElement;
  host.classList.add('jhud', 'jcore');
  const word = host.querySelector('.jcore-s'), boot = host.querySelector('.jcore-b');
  const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || root.dataset.fx === 'off'; } catch (e) { return false; } };
  const cv = el('canvas', 'jhud-cv'); cv.setAttribute('aria-hidden', 'true'); cv.style.opacity = '0'; view.append(cv);
  const fh = o.facts || null, P = {};                               // the numbers: their own quiet grid, folded
  if (fh) { fh.textContent = ''; for (const k of ['z', 'a', 'b', 'n', 'p']) { const p = el('div', 'jhud-p'); p.dataset.k = k; const l = el('span', 'jhud-pl'), v = el('b', 'jhud-pv'), s = el('span', 'jhud-ps'); p.append(l, v, s); if (k === 'p') p.hidden = true; fh.append(p); P[k] = { p, l, v, s }; } }
  const H = { frames: 0, motion: reduced() ? 'off' : 'on', state: 'idle', level: 0, data: null, gl: false, src: '', setState, setLevel, setData, hear, word: say, setSmall, hold: (v) => { quiet = !!v; kick(); }, destroy };
  let G = null; try { G = glOf(cv); } catch (e) { G = null; } H.gl = !!G;
  const mix = { hs: 0, th: 0 }, out = [9, 9, 9, 9], inn = [9, 9, 9, 9];
  let small = 0, zoom = 0, raf = 0, last = 0, T = 0, spin = 0, amp = 0, on = true, dead = false, seen = 0, lastWord = 0, rest = 0, fit = true, slow = 0, heavy = 0, scale = 1, vid = null, tex = false, fresh = false, io = null, ro = null, mo = null;
  let quiet = false;                                                 // something else stands in their place (jarvis-mind.js)
  const held = () => quiet || D.hidden || root.classList.contains('oly-intro-on') || root.classList.contains('forge-on');
  const active = () => H.state !== 'idle' || out.some((x) => x < 1) || inn.some((x) => x < 1) || amp > 0.03 || Math.abs(zoom - goal()) > 0.002;
  const goal = () => (small ? 0.72 : home);                          // an answer is on the page: the rings step back, still whole, still alive
  let home = 0.92, mid = 0;                                          // home = how big, mid = where the core sits (px): the whole outer ring between the top line and the words
  const TOP = 50, SAY = 186, CORE = 0.452, RING = 0.816;            // px kept for the top line and for the words; the core's place and the outer ring's width in the picture
  /** the rings' place for this screen, for the canvas (home, mid), the still under it, and the film's end (css: .hs-view under html.oly-intro-on) */
  function place(w, h) {
    const iw = Math.max(w, h * PW / PH), ih = iw * PH / PW, room = h - TOP - SAY; home = clamp(room / (RING * iw), 0.6, 0.96); mid = TOP + room / 2;
    const st = view.style, d = RING * iw * home; st.setProperty('--jr-s', home.toFixed(4)); st.setProperty('--jr-y', (mid - (CORE * ih - (ih - h) * 0.3) * home).toFixed(1) + 'px');
    st.setProperty('--jr-core', mid.toFixed(1) + 'px'); st.setProperty('--jr-fs', (0.95 * Math.min(w, innerHeight * 402 / 874) / d).toFixed(4)); st.setProperty('--jr-fy', (innerHeight / 2 - mid).toFixed(1) + 'px');
  }

  function size() {
    const b = { width: view.offsetWidth, height: view.offsetHeight }, k = Math.min(3, window.devicePixelRatio || 1) * scale, W = Math.max(64, Math.round(Math.min(1206, b.width * k))), Q = Math.max(64, Math.round(W * b.height / Math.max(1, b.width)));
    if (cv.width !== W || cv.height !== Q) { cv.width = W; cv.height = Q; } place(b.width, b.height); if (!zoom) zoom = goal(); fit = false;
  }
  function upload(src) { try { G.g.texImage2D(G.g.TEXTURE_2D, 0, G.g.RGB, G.g.RGB, G.g.UNSIGNED_BYTE, src); tex = true; return true; } catch (e) { return false; } }
  function paint(now) {
    if (dead) return; if (fit) size();
    const dt = clamp((now - (last || now)) / 1000, 0, 0.1), move = H.motion === 'on'; last = now;
    const to = { hs: H.state === 'listening' ? 1 : 0, th: H.state === 'thinking' ? 1 : 0 }; for (const k in to) mix[k] = move ? mix[k] + (to[k] - mix[k]) * (1 - Math.exp(-dt * 6)) : to[k];
    zoom = move ? zoom + (goal() - zoom) * (1 - Math.exp(-dt * 9)) : goal();
    if (move) {
      if (H.state === 'speaking' && now - seen > 700 && now - lastWord > 260 + 130 * Math.abs(Math.sin(now * 0.0031))) say(true);   // a voice with no word events
      amp += (H.level - amp) * (1 - Math.exp(-dt * (H.level > amp ? 20 : 6))); H.level *= Math.exp(-dt * 5);
      T += dt; spin += dt * 3.4;
      for (let i = 0; i < 4; i++) { if (out[i] < 1) out[i] += dt / 0.95; if (inn[i] < 1) inn[i] += dt / 0.75; }
    } else { amp = H.state === 'speaking' ? 0.8 : H.state === 'listening' ? 0.3 : 0; spin = 1; }
    H.frames++; if (!G || !tex && !vid) return;
    if (vid && fresh && vid.readyState >= 2) { fresh = !vid.requestVideoFrameCallback; const t0 = performance.now(); if (!upload(vid)) { noVideo(); return; }
      heavy = performance.now() - t0 > 24 ? heavy + 1 : 0; if (heavy > 11) noVideo(); }   // a phone that copies video frames slowly (12 in a row) gets the still: same light, no stutter
    if (!tex) return;
    const { g, U } = G, sr = cv.width / cv.height, pr = PW / PH; let w = 1, h = 1; if (sr > pr) h = pr / sr; else w = sr / pr;
    g.viewport(0, 0, cv.width, cv.height); const ih = Math.max(view.offsetWidth * PH / PW, view.offsetHeight), m = clamp((home - zoom) / Math.max(0.01, home - 0.72), 0, 1), up = CORE - mid / (ih * zoom), top = home > 0.725 ? up + ((1 - h) * 0.216 - up) * m : small ? (1 - h) * 0.216 : up; g.uniform4f(U.c, 0.5 - w / zoom / 2, top + h / zoom, w / zoom, -h / zoom); g.uniform1f(U.zm, Math.min(1, (1 - zoom) * 40));
    g.uniform1f(U.rest, (rest ? 0.34 : 0.46) + (move ? 0.07 * Math.sin(T * 1.15) : 0)); g.uniform1f(U.amp, amp); g.uniform1f(U.hs, mix.hs); g.uniform1f(U.th, mix.th); g.uniform1f(U.spin, spin); g.uniform1f(U.sd, (H.frames % 61) * 1.7);
    g.uniform4f(U.ro, out[0], out[1], out[2], out[3]); g.uniform4f(U.ri, inn[0], inn[1], inn[2], inn[3]); g.drawArrays(g.TRIANGLES, 0, 3); cv.style.opacity = '1';
  }
  /* the picture itself: the loop, or (video refused / not playable / Reduce Motion) the packed still */
  let packed = false;
  function noVideo() {
    if (vid) { try { vid.pause(); vid.removeAttribute('src'); vid.load(); vid.remove(); } catch (e) { /* gone */ } vid = null; } if (packed || !G) return; packed = true;
    const im = new Image(); im.onload = () => { if (dead || !G) return; if (upload(im)) { H.src = 'still'; H.im = im; redraw(); } }; im.src = base + '-lit.webp?v=1';
  }
  function video() {
    vid = el('video'); vid.muted = true; vid.loop = true; vid.playsInline = true; vid.preload = 'auto'; vid.setAttribute('muted', ''); vid.setAttribute('playsinline', ''); vid.setAttribute('aria-hidden', 'true'); vid.tabIndex = -1; vid.className = 'jr-src';
    const V = vid; V.addEventListener('error', noVideo);
    V.addEventListener('playing', () => { H.src = 'loop'; fresh = true; kick(); });
    if (V.requestVideoFrameCallback) { const f = () => { if (vid !== V) return; fresh = true; V.requestVideoFrameCallback(f); }; V.requestVideoFrameCallback(f); }
    V.src = base + '-loop.mp4?v=1'; view.append(V);
  }
  function drive() { if (!vid) return; const go = on && !held() && H.motion === 'on' && !dead; if (go && vid.paused) { let p; try { p = vid.play(); } catch (e) { /* */ } if (p && p.catch) p.catch((e) => { if (e && e.name === 'NotAllowedError') noVideo(); }); } else if (!go && !vid.paused) vid.pause(); }
  const can = () => !dead && H.motion === 'on' && on && !held();
  function loop(now) {
    raf = 0; if (!can()) { last = 0; return; } const busy = active(), gap = now - last;
    if (busy || fresh || !last || gap >= 30) {
      if (busy && last && gap < 100) { slow = slow * 0.94 + gap * 0.06; if (slow > 23 && scale > 0.5) { scale = Math.max(0.5, scale * 0.8); slow = 14; fit = true; } }   // a slow phone gets fewer pixels, not fewer frames
      paint(now);
    }
    raf = requestAnimationFrame(loop);
  }
  function kick() { drive(); if (!raf && can()) { last = 0; raf = requestAnimationFrame(loop); } }
  const redraw = () => { if (can()) kick(); else paint(performance.now()); };
  function ring(set) { let k = 0; for (let i = 1; i < 4; i++) if (set[i] > set[k]) k = i; set[k] = 0; }
  /** the phone heard a word (speech recognition) */
  function hear() { if (H.state !== 'listening') return; H.level = Math.min(0.8, 0.45 + H.level * 0.5); ring(inn); redraw(); }
  /** JARVIS said a word (guess = the syllable rhythm of a voice that reports none) */
  function say(guess) { const now = performance.now(); if (guess !== true) seen = now; if (now - lastWord > 230) { ring(out); lastWord = now; } H.level = Math.min(1, 0.55 + 0.4 * Math.abs(Math.sin(now * 0.013))); if (guess !== true) redraw(); }
  function setLevel(v) { H.level = clamp(+v || 0, 0, 1); redraw(); }
  function setSmall(on2) { small = on2 ? 1 : 0; redraw(); }
  function setState(s) {
    const was = H.state; H.state = WORDS[s] ? s : 'idle'; host.dataset.state = H.state; if (word) word.textContent = WORDS[H.state];
    if (H.state === 'idle') H.level = 0; if (H.state === 'speaking' && was !== 'speaking') { seen = 0; ring(out); } redraw();
  }
  function setData(d) {
    if (!d || !Array.isArray(d.arcs)) return; H.data = d;
    for (const a of d.arcs) { const p = P[a.k]; if (p) { p.l.textContent = a.label; p.v.textContent = a.big; p.s.textContent = a.sub; p.p.dataset.tone = a.tone; } if (a.k === 'b') rest = a.tone === 'off' || /PAUSED|OFF|CLOSED/.test(a.big) ? 1 : 0; }
    if (P.p) { P.p.p.hidden = !d.price || d.price === '—'; P.p.l.textContent = 'NQ'; P.p.v.textContent = d.price; P.p.s.textContent = 'last price from the PC'; P.p.p.dataset.tone = 'ice'; }
    if (boot && !host.dataset.said) boot.textContent = d.boot; host.dataset.level = d.level; host.dataset.live = d.has ? '1' : '0'; host.dataset.rest = String(rest); redraw();
  }
  const onData = (e) => { try { setData(dataOf(e.detail)); } catch (err) { /* the last numbers stay */ } };
  function destroy() { dead = true; if (raf) cancelAnimationFrame(raf); removeEventListener('ren:data', onData); D.removeEventListener('visibilitychange', kick); [io, ro, mo].forEach((x) => { if (x) x.disconnect(); }); if (vid) { vid.pause(); vid.remove(); vid = null; } if (G) { const x = G.g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); } }
  addEventListener('ren:data', onData); addEventListener('pageshow', kick); D.addEventListener('visibilitychange', kick);
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); G = null; tex = false; cv.style.opacity = '0'; }, false);
  cv.addEventListener('webglcontextrestored', () => { if (dead) return; try { G = glOf(cv); } catch (e) { G = null; } fit = true; fresh = true; if (H.im && G) upload(H.im); redraw(); }, false);
  try { io = new IntersectionObserver((es) => { on = es[es.length - 1].isIntersecting; kick(); }); io.observe(view); } catch (e) { on = true; }
  try { ro = new ResizeObserver(() => { fit = true; redraw(); }); ro.observe(view); } catch (e) { /* fixed size */ }
  try { mo = new MutationObserver(kick); mo.observe(root, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* stays */ }
  try { matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', () => { H.motion = reduced() ? 'off' : 'on'; host.dataset.motion = H.motion; redraw(); }); } catch (e) { /* old Safari */ }
  size(); host.dataset.motion = H.motion; host.dataset.gl = G ? '1' : '0'; setState('idle');
  setData(dataOf(window.REN && window.REN.last ? window.REN.last.m : null));
  if (G) { if (H.motion === 'on') { video(); drive(); setTimeout(() => { if (!dead && vid && !tex && !held()) noVideo(); }, 6000); } else noVideo(); }
  return H;
}
