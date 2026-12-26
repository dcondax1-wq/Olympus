/* FILM ENGINE for client heroes (agency/kit/film, w26 a-film 2026-12-26). No library, no pictures, no video file: every frame is drawn on the
   phone's graphics chip from maths, so a hero costs about 15 KB instead of 5 MB of video, is sharp on any screen and loops without a seam.

   One line on a client site:
     <script type="module" src="film.js"></script>
     <film-hero scene="water" look="blue" poster="water.webp"><h1>...</h1></film-hero>
   Or by hand:  const f = await createFilm(canvas, { scene: 'water', look: 'blue' }); f.play(); f.pause(); f.seek(0.25); f.destroy();

   A scene is a pure function of the loop position P in 0..1, and P = 1 is the same picture as P = 0. Rules it keeps by itself: it stops when it is off the
   screen or the tab is hidden, it lowers its own resolution when a phone cannot hold the frame rate, "reduce motion" gives one still frame,
   and without WebGL2 the poster (or the plain colour) stays. Words never sit on a moving picture: `calm` fades the text side to a flat colour. */

export const SCENES = ['water', 'steam', 'steel', 'wood', 'cocoa', 'bulbs', 'flame', 'embers', 'grass', 'silk', 'beads', 'rain', 'pole', 'bubbles', 'paint', 'donut', 'snow', 'window'];

const HEAD = `#version 300 es
precision highp float; precision highp int;
out vec4 O;
uniform vec2 uR, uF; uniform float uP, uZ, uCalm, uT; uniform int uS;
uniform vec3 uA, uB, uC, uL; uniform vec4 uV;
const float PI = 3.14159265, TAU = 6.2831853;
float sat(float x){ return clamp(x, 0., 1.); }
mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
uint uh(uvec3 v){ v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; return v.x ^ (v.x >> 15u); }
float h3(vec3 p){ return float(uh(uvec3(ivec3(p) + 9000)) & 0xffffffu) / 16777215.; }
float h1(float n){ return h3(vec3(n, 7., 3.)); }
float q1(float n){ n = fract(n * .1031); n *= n + 33.33; n *= n + n; return fract(n); }   /* the cheap one, for lists of sparks and lights */
float h2(vec2 p){ return h3(vec3(p, 11.)); }
/* value noise that repeats every per.x / per.y / per.z cells: a moving noise with a whole number of cells per loop has no seam */
float pn(vec3 p, vec3 per){ vec3 i = floor(p), f = p - i; f = f*f*f*(f*(f*6. - 15.) + 10.); vec3 a = mod(i, per), b = mod(i + 1., per);
  return mix(mix(mix(h3(a), h3(vec3(b.x,a.y,a.z)), f.x), mix(h3(vec3(a.x,b.y,a.z)), h3(vec3(b.xy,a.z)), f.x), f.y),
             mix(mix(h3(vec3(a.xy,b.z)), h3(vec3(b.x,a.y,b.z)), f.x), mix(h3(vec3(a.x,b.yz)), h3(b), f.x), f.y), f.z); }
float ns(vec2 p){ return pn(vec3(p, 0.), vec3(4096.)); }
float fb(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * ns(p); p = p * 2.03 + 17.; a *= .5; } return s; }
float wave(float k, float o){ return sin(TAU * (uP * k + o)); }   /* k whole turns per loop */
/* the photographer's room: one big soft light above, one long strip at the side, a dark floor */
vec3 room(vec3 d){ float top = smoothstep(.45, .95, d.y) ; float strip = smoothstep(.16, .05, abs(d.x*.8 + d.z*.35 - .42)) * smoothstep(-.15, .25, d.y);
  float side = smoothstep(.10, .02, abs(d.x + .72)) * smoothstep(-.3, .1, d.y);
  return uL * (top * .9 + strip * 1.5 + side * .7) + mix(uA * .35, uA * 1.3, sat(d.y * .5 + .5)); }
vec3 tone(vec3 x){ x *= .82; return clamp((x*(2.51*x + .03)) / (x*(2.43*x + .59) + .14), 0., 1.); }
vec3 film(vec2 p);
`;
const FOOT = `
void main(){
  float m = min(uR.x, uR.y); vec2 uv = gl_FragCoord.xy / uR;
  float w = uCalm <= 0. ? 0. : uR.x > uR.y * 1.15 ? smoothstep(.70, .43, uv.x) : smoothstep(.47, .66, uv.y); vec3 c = vec3(0.);
  if (w < 1.) {                                       /* the quiet side costs nothing */
    for (int s = 0; s < uS; s++) { vec2 j = uS == 1 ? vec2(0.) : uS == 2 ? vec2(float(s) - .5) * .5 : vec2(s == 0 ? .375 : s == 1 ? -.375 : s == 2 ? .125 : -.125, s == 0 ? .125 : s == 1 ? -.125 : s == 2 ? -.375 : .375);
      vec3 k = film(((gl_FragCoord.xy + j) * 2. - uR) / m / uZ - uF / uZ); k *= 1. - .22 * dot(uv - .5, uv - .5) * 2.; c += pow(tone(k), vec3(1. / 2.2)); }
    c /= float(uS); }
  if (uCalm > 0.) {                                   /* the words' side: one flat colour, nothing moves there */
    vec3 flat_ = pow(tone(uA * .55), vec3(1. / 2.2));     c = mix(c, flat_, w * uCalm);
  }
  O = vec4(c + (h2(gl_FragCoord.xy) - .5) / 200., 1.);
}`;

const hex = h => { const n = parseInt(h.slice(1), 16); return [n >> 16, n >> 8 & 255, n & 255].map(v => Math.pow(v / 255, 2.2)); };
/* the client's own colour on the part that can carry it (the caliper, the wall paint, the silk, the water); a scene without `tint` keeps its own */
const mixHex = (a, b, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
export function branded(scene, look, color) {
  if (!scene.tint || !/^#[0-9a-f]{6}$/i.test(color || '')) return look; const [main, light] = scene.tint, c = look.c.slice(); c[main] = color; if (light >= 0) c[light] = mixHex(color, '#ffffff', .72); if (light >= 0) c[0] = mixHex(color, '#04060a', .86); return { ...look, c };
}
const cache = new Map();
export function loadScene(id) {
  if (!SCENES.includes(id)) return Promise.reject(new Error('no such scene: ' + id));
  if (!cache.has(id)) cache.set(id, import(`./scenes/${id}.js?v=1`).then(m => m.default));
  return cache.get(id);
}
export function source(scene) { return HEAD + scene.glsl + FOOT; }

function compile(gl, scene) {
  const mk = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
  const vs = mk(gl.VERTEX_SHADER, '#version 300 es\nin vec2 q;void main(){gl_Position=vec4(q,0.,1.);}'), fs = mk(gl.FRAGMENT_SHADER, source(scene));
  const pr = gl.createProgram(); gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.bindAttribLocation(pr, 0, 'q'); gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(scene.id + ': ' + (gl.getShaderInfoLog(fs) || gl.getProgramInfoLog(pr)));
  const u = {}; for (const k of ['uR', 'uF', 'uP', 'uZ', 'uCalm', 'uT', 'uS', 'uA', 'uB', 'uC', 'uL', 'uV']) u[k] = gl.getUniformLocation(pr, k);
  gl.deleteShader(vs); gl.deleteShader(fs);
  return { pr, u };
}

/* One painter = one WebGL context that can draw any scene and look. Used by the live hero, the thumbnails and the exporter. */
export function createPainter(canvas) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, preserveDrawingBuffer: false, powerPreference: 'high-performance' });
  if (!gl) return null;
  let progs = new Map(), buf = null;
  const setup = () => { progs = new Map(); buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); };
  setup();
  canvas.addEventListener('webglcontextlost', e => e.preventDefault());
  canvas.addEventListener('webglcontextrestored', setup);
  return {
    gl, canvas,
    draw(scene, look, P, o = {}) {
      if (gl.isContextLost()) return false; look = branded(scene, look, o.color);
      let g = progs.get(scene.id); if (!g) { g = compile(gl, scene); progs.set(scene.id, g); }
      const w = canvas.width, h = canvas.height, wide = w > h * 1.15, tall = h > w * 1.15, u = g.u, calm = o.calm ? 1 : 0;
      const fr = scene.frame || {}, base = calm ? (wide ? [w / h * .46, 0] : [0, -h / w * .42]) : [0, 0];
      const own = (calm ? (wide ? fr.wide : fr.tall) : (tall ? fr.fullTall : fr.full)) || [0, 0, 1];
      gl.viewport(0, 0, w, h); gl.useProgram(g.pr);
      gl.uniform2f(u.uR, w, h); gl.uniform2f(u.uF, base[0] + own[0] + (o.x || 0), base[1] + own[1] + (o.y || 0));
      gl.uniform1f(u.uZ, own[2] * (look.zoom || 1) * (o.zoom || 1)); gl.uniform1f(u.uP, ((P % 1) + 1) % 1); gl.uniform1f(u.uCalm, calm); gl.uniform1f(u.uT, scene.loop); gl.uniform1i(u.uS, o.samples || 1);
      gl.uniform3fv(u.uA, hex(look.c[0])); gl.uniform3fv(u.uB, hex(look.c[1])); gl.uniform3fv(u.uC, hex(look.c[2])); gl.uniform3fv(u.uL, hex(look.c[3]));
      gl.uniform4fv(u.uV, look.v || [0, 0, 0, 0]);
      gl.drawArrays(gl.TRIANGLES, 0, 3); return true;
    },
    destroy() { progs.forEach(g => gl.deleteProgram(g.pr)); gl.deleteBuffer(buf); const x = gl.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); },
  };
}

export async function createFilm(canvas, opt = {}) {
  let scene = await loadScene(opt.scene || 'water'), look = scene.looks[opt.look] || Object.values(scene.looks)[0];
  const paint = createPainter(canvas); if (!paint) return null;
  const mq = matchMedia('(prefers-reduced-motion: reduce)');
  let o = { calm: true, samples: (devicePixelRatio || 1) < 1.5 ? 2 : 1, ...opt }, P = opt.at ?? scene.still, last = 0, raf = 0, want = true, seen = true, dead = false, q = 1, slow = 0, fast = 0, frames = 0, first = null;
  const size = () => { const r = canvas.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, o.maxDpr || 2), cap = Math.sqrt((o.maxPixels || (matchMedia('(pointer: coarse)').matches ? 9e5 : 1.6e6)) / Math.max(1, r.width * r.height * d * d));
    const k = d * Math.min(1, cap) * q, w = Math.max(2, Math.round(r.width * k)), h = Math.max(2, Math.round(r.height * k));
    if (w !== canvas.width || h !== canvas.height) { canvas.width = w; canvas.height = h; } };
  const once = () => { if (dead) return; size(); if (paint.draw(scene, look, P, o)) { frames++; if (first) { first(); first = null; } } };
  const tick = t => {
    raf = 0; if (dead) return;
    const dt = last ? Math.min(100, t - last) : 16; last = t; P = (P + dt / 1000 / scene.loop * (o.speed || 1)) % 1;
    if (frames > 8) { if (dt > 22) { slow++; fast = 0; } else { fast++; slow = Math.max(0, slow - .25); }
      if (slow > 14 && o.samples > 1) { o.samples = 1; slow = 0; } else if (slow > 14 && q > .4) { q = Math.max(.4, q * .8); slow = 0; } else if (fast > 600 && q < 1) { q = Math.min(1, q * 1.12); fast = 0; } }
    once(); run();
  };
  const run = () => { if (!raf && !dead && want && seen && !document.hidden && !mq.matches) raf = requestAnimationFrame(tick); };
  const halt = () => { if (raf) cancelAnimationFrame(raf); raf = 0; last = 0; };
  const vis = () => document.hidden ? halt() : run();
  const io = new IntersectionObserver(e => { seen = e[e.length - 1].isIntersecting; seen ? run() : halt(); }, { rootMargin: '80px' }); io.observe(canvas);
  const ro = new ResizeObserver(() => { if (!raf) once(); }); ro.observe(canvas);
  const mot = () => { halt(); if (mq.matches) { P = scene.still; once(); } else run(); };
  document.addEventListener('visibilitychange', vis); mq.addEventListener('change', mot); canvas.addEventListener('webglcontextrestored', () => { once(); run(); });
  const ready = new Promise(r => { first = r; });
  once(); run();
  return {
    ready, canvas, get scene() { return scene; }, get look() { return look; }, get at() { return P; }, get playing() { return want && !mq.matches; }, get quality() { return q; }, get frames() { return frames; },
    play() { want = true; run(); }, pause() { want = false; halt(); }, seek(p) { P = ((p % 1) + 1) % 1; once(); },
    async set(n = {}) { const id = n.scene || scene.id; const s = await loadScene(id); if (dead) return; if (s !== scene) { scene = s; P = s.still; q = 1; frames = 0; slow = 0; }
      o = { ...o, ...n }; look = scene.looks[n.look] || (n.scene ? Object.values(scene.looks)[0] : look); once(); run(); },
    destroy() { dead = true; halt(); io.disconnect(); ro.disconnect(); document.removeEventListener('visibilitychange', vis); mq.removeEventListener('change', mot); paint.destroy(); },
  };
}

/* <film-hero scene look poster calm="off">words</film-hero> */
if (typeof customElements !== 'undefined' && !customElements.get('film-hero')) customElements.define('film-hero', class extends HTMLElement {
  static observedAttributes = ['scene', 'look'];
  connectedCallback() {
    if (this.cv) return; const st = this.style; if (getComputedStyle(this).position === 'static') st.position = 'relative'; if (getComputedStyle(this).display === 'inline') st.display = 'block'; st.overflow = 'hidden'; st.isolation = 'isolate';
    const fill = 'position:absolute;inset:0;width:100%;height:100%;z-index:-1;object-fit:cover;', cv = this.cv = document.createElement('canvas'), ps = this.getAttribute('poster');
    cv.setAttribute('aria-hidden', 'true'); cv.style.cssText = fill + 'opacity:0;transition:opacity .5s';
    if (ps) { const im = new Image(); im.alt = ''; im.src = ps; im.style.cssText = fill; this.prepend(im); }
    this.append(cv);
    const go = () => createFilm(cv, { scene: this.getAttribute('scene') || 'water', look: this.getAttribute('look'), calm: this.getAttribute('calm') !== 'off', color: this.getAttribute('color') })
      .then(f => { if (!f) return; if (!this.isConnected) return f.destroy(); this.film = f; f.ready.then(() => { cv.style.opacity = 1; this.dispatchEvent(new Event('film-ready')); }); }).catch(() => { /* the poster stays */ });
    'requestIdleCallback' in window ? requestIdleCallback(go, { timeout: 600 }) : setTimeout(go, 60);   /* the words paint first */
  }
  attributeChangedCallback() { if (this.film) this.film.set({ scene: this.getAttribute('scene'), look: this.getAttribute('look') }); }
  disconnectedCallback() { if (this.film) this.film.destroy(); this.film = null; if (this.cv) this.cv.remove(); this.cv = null; }
});
