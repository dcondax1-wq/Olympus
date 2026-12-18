/* JARVIS intros kit (day-1217-intro-jarvis, owner 12-17: "we need a really well made one for planner, Jarvis, and trading").
 * Shared by intros/jarvis-a.html (Reactor boot), jarvis-b.html (Voice) and jarvis-c.html (Neural link). Each page calls
 *   run({ id, length, bloom, build(ctx) }) ; build returns { scene, camera?, update(t, ctx), dispose? }.
 * The kit owns: ONE three.js renderer + EffectComposer (RenderPass + UnrealBloomPass, MSAA on WebGL2), the perf tiers (below), the
 * clock (seconds since the first moving frame), the Skip button, tap to
 * skip, the parent messages ({dr:'intro-start'} / {dr:'intro-done', id}), the end (a 350 ms fade; light theme: a wipe through the light
 * page colour first, around the page's dark HUD card), "Play again" when not framed, reduced motion (nothing drawn, done at once), the safety exits (no WebGL, no first
 * frame in 3 s) and the film mode (?rec=1: no requestAnimationFrame; window.F(t) draws exactly time t; window.READY once ready).
 * Visuals never call Math.random / Date.now / performance.now: kit.rng(seed) and the t they are given. The real time is read ONCE.
 * REAL DATA ONLY: renaissance/ren-live.js load() + model() (1.2 s limit) and jarvis/hud.js dataOf() (the HUD's own words); a number
 * that is missing is never drawn. No account ids, no owner name, never the hidden paper bot.
 * World units = CSS pixels on the z = 0 plane (x right, y up, origin at the screen centre), so a scene can land exactly on the HUD.
 * Perf (12-18, owner: "a little laggy, quality could be better"): the clock starts after a warm-up frame (every shader compiled, every
 * target made: no jump at the start), timed once to pick the tier (full: dpr 2 + MSAA; lite: dpr 1.5; lite 2: dpr 1). A steady 30 fps
 * screen (Low Power Mode) keeps the full tier. Framed over a page that runs ren-live.js, its numbers are used (never a second load here).
 */
import * as THREE from '../../jarvis/three.module.min.js';
import { EffectComposer } from '../../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../../olympus/three-addons/RenderPass.js';
import { UnrealBloomPass } from '../../olympus/three-addons/UnrealBloomPass.js';
export { THREE };

const W = window, DOC = document, Q = new URLSearchParams(location.search);
export const REC = Q.has('rec');
const FRAMED = (() => { try { return W.parent && W.parent !== W; } catch (e) { return true; } })();
const NOW = Date.now();                                         // the real time, read once (greeting, data age)
export const THEME = Q.get('theme') === 'light' ? 'light' : 'dark';
/* the page colours the intro ends into: the JARVIS HUD is black; its light mode (another lane, 12-17) a pale cool grey */
const PARENT_BG = (() => {   // framed over the page: end on the page's own colour, read from it (same origin), so the last frame equals the page
  try { if (!(W.parent && W.parent !== W)) return null; const c = getComputedStyle(W.parent.document.body).backgroundColor;
    const m = /rgba?\((\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,\s/]+([\d.]+))?\)/.exec(c || ''); if (!m || (m[4] !== undefined && +m[4] < 0.99)) return null;
    return '#' + [m[1], m[2], m[3]].map((v) => ('0' + (+v).toString(16)).slice(-2)).join(''); } catch (e) { return null; }
})();
export const PAGE_BG = { dark: '#000000', light: (THEME === 'light' && PARENT_BG) || (Q.get('on') === 'more' ? '#ffffff' : '#eef2f6') };   // the JARVIS tab (more.html) is white in light mode, the full app #eef2f6

/* ------------------------------------------------------------------ helpers */
export const K = {
  clamp: (x, a, b) => Math.max(a, Math.min(b, x)),
  lerp: (a, b, k) => a + (b - a) * k,
  /** 0..1 of t across [a, b] */
  k: (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a))),
  smooth: (t, a, b) => { const k = Math.max(0, Math.min(1, (t - a) / (b - a))); return k * k * (3 - 2 * k); },
  out3: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 3),
  out5: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 5),
  outExpo: (k) => (k >= 1 ? 1 : 1 - Math.pow(2, -10 * Math.max(0, k))),
  inOut: (k) => { k = Math.max(0, Math.min(1, k)); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; },
  /** deterministic random in [0,1) */
  rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; },
  TAU: Math.PI * 2,
};

/* soft round sprite texture for points */
let _dot = null;
K.dotTex = () => {
  if (_dot) return _dot;
  const c = DOC.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.25, 'rgba(255,255,255,.8)'); r.addColorStop(0.55, 'rgba(255,255,255,.18)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64); _dot = new THREE.CanvasTexture(c); return _dot;
};

/** soft additive points: pos xyz, col rgb (0..1, linear) per point, size px per point; uniforms uOpacity, uPx (the kit keeps it at dpr) */
K.points = (pos, col, size, ctx) => {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { uTex: { value: K.dotTex() }, uOpacity: { value: 1 }, uPx: { value: ctx ? ctx.dpr : 1 }, uD: { value: 800 } },
    vertexShader: `attribute float aSize; varying vec3 vC; uniform float uPx; uniform float uD;
      void main(){ vC = color; vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv;
        gl_PointSize = max(1., aSize * uPx * uD / max(1., -mv.z)); }`,
    fragmentShader: `uniform sampler2D uTex; uniform float uOpacity; varying vec3 vC;
      void main(){ float a = texture2D(uTex, gl_PointCoord).a * uOpacity; gl_FragColor = vec4(vC * a, a); }`,
    vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
  });
  if (ctx) ctx.pxMats.add(m);
  const p = new THREE.Points(g, m); p.frustumCulled = false; return p;
};

/** flat ring strip between radii r0..r1 over angles a0..a1 (radians, CCW), as positions for a merged geometry (z = 0) */
K.arcStrip = (r0, r1, a0, a1, segs) => {
  const n = Math.max(2, segs || Math.ceil(Math.abs(a1 - a0) / (K.TAU / 256))), P = [], I = [];
  for (let i = 0; i <= n; i++) { const a = a0 + (a1 - a0) * i / n, c = Math.cos(a), s = Math.sin(a); P.push(c * r0, s * r0, 0, c * r1, s * r1, 0); }
  for (let i = 0; i < n; i++) { const b = i * 2; I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); }
  return { P, I, n: (n + 1) * 2 };
};

/** Collects strips into one BufferGeometry with per-vertex extra attributes (each a fixed-size array per piece). */
export class Batch {
  constructor(attrs) { this.P = []; this.I = []; this.n = 0; this.A = {}; this.sz = attrs; for (const k in attrs) this.A[k] = []; }
  add(strip, vals) {
    const base = this.n; for (const v of strip.P) this.P.push(v); for (const i of strip.I) this.I.push(base + i);
    for (const k in this.sz) { const v = vals[k], s = this.sz[k]; for (let j = 0; j < strip.n; j++) { if (s === 1) this.A[k].push(typeof v === 'function' ? v(j) : v); else for (let q = 0; q < s; q++) this.A[k].push(v[q]); } }
    this.n += strip.n;
  }
  geometry() {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3));
    for (const k in this.sz) g.setAttribute(k, new THREE.Float32BufferAttribute(this.A[k], this.sz[k]));
    g.setIndex(this.I); return g;
  }
}

/* ------------------------------------------------------------------ real data (ren-live + the HUD's dataOf), 1.2 s limit */
function etHour(ms) { try { return +new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', hour12: false }).format(new Date(ms)) % 24; } catch (e) { return new Date(ms).getHours(); } }
export const GREET = (() => { const h = etHour(NOW); return h < 5 ? 'Good evening' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening'; })();
const numOk = (v) => typeof v === 'number' && Number.isFinite(v);

/* Order: (1) framed over a dashboard that runs ren-live.js (window.parent.REN, same origin): its live model, the very numbers its HUD
   shows, at once when it has them, else as soon as it does (<= ms); never a second load in this frame (importing ren-live.js here started
   the whole load again, and wrote the kept copy to storage, while the film played); (2) not framed: ren-live.js here (it draws this
   phone's kept copy first), waiting for REN.last.m at most `ms`. Nothing in time = null (the intro shows no number). */
async function loadData(ms) {
  let HUD = null; try { HUD = await import('../../jarvis/hud.js'); } catch (e) { /* the HUD's words: optional */ }
  const mk = (m) => { try { return facts(m, HUD ? HUD.dataOf(m) : null); } catch (e) { return null; } };
  /* framed over a page that runs ren-live.js (same origin): its numbers (window.REN, once its module is in), never a second load in here */
  let pageRuns = false, R = null;
  try { pageRuns = FRAMED && !!(W.parent.REN || W.parent.document.querySelector('script[src*="ren-live"]')); } catch (e) { /* other origin */ }
  if (!pageRuns) { try { await import('../ren-live.js'); R = W.REN; } catch (e) { return null; } if (!R || !R.last) return null; }
  const lastOf = () => { try { const X = pageRuns ? W.parent.REN : R; return X ? X.last : null; } catch (e) { return null; } };
  return new Promise((res) => {
    let n = 0; const lim = Math.ceil(ms / 50);
    const tick = () => { const L0 = lastOf(), m = L0 && L0.m; if (m) res(mk(m)); else if (++n > lim) res(null); else setTimeout(tick, 50); };
    tick();
  });
}
/** the few real facts an intro may show; null fields are never drawn */
function facts(m, d) {
  const F = { has: !!(m && m.has), boot: null, systems: null, bot: null, armed: null, price: null, arcs: [], lit: null, atlas: null, age: null };
  if (!m) return F;
  F.boot = d && d.boot ? String(d.boot) : null;
  const ops = m.ops || {};
  if (ops.has) {
    F.bot = ops.bot && ops.bot.text ? String(ops.bot.text) : null;
    const a = ops.armed || {};
    if (numOk(a.n) && numOk(a.of) && a.of > 0) F.armed = { n: a.n, of: a.of, text: `${a.n} of ${a.of} armed` };
    F.bars = ops.bars && ops.bars.text ? String(ops.bars.text) : null;
    F.systems = [F.bot, F.armed && F.armed.text].filter(Boolean).join(' · ') || null;
    F.down = !(ops.bot && ops.bot.ok);
  }
  if (m.nq && numOk(m.nq.price)) F.price = m.nq.price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (m.pc && numOk(m.pc.age)) F.age = m.pc.age;
  if (d && Array.isArray(d.arcs)) F.arcs = d.arcs.map((a) => ({ k: a.k, v: numOk(a.v) ? a.v : 0, tone: a.tone, mark: numOk(a.mark) ? a.mark : null, off: a.tone === 'off' }));
  if (m.lit && numOk(m.lit.balance)) F.lit = { balance: m.lit.balance, toGo: numOk(m.lit.toGo) ? m.lit.toGo : null };
  if (m.atlas && numOk(m.atlas.profit)) F.atlas = { profit: m.atlas.profit, toGo: numOk(m.atlas.toGo) ? m.atlas.toGo : null };
  return F;
}
export const usd = (x, sign) => { if (!numOk(x)) return ''; const a = Math.round(Math.abs(x)); return (x < 0 && a ? '−' : sign && x > 0 && a ? '+' : '') + '$' + a.toLocaleString('en-US'); };

/* ------------------------------------------------------------------ where the HUD's reactor is (the hand-off target) */
function hudTarget(w, h) {
  /* framed over jarvis/index.html (same origin): the HUD's own canvas, boot line and NQ readout, live */
  try {
    if (FRAMED) {
      const pd = W.parent.document, cv = pd.querySelector('#jhudHost .jhud-cv, .jhud .jhud-cv');
      if (cv) {
        const r = cv.getBoundingClientRect();
        if (r.width > 100 && r.bottom > 0 && r.top < h) {
          const rb = pd.querySelector('#jhudHost .jhud-boot, .jhud .jhud-boot'), rm = pd.querySelector('#jhudHost .jhud-v, .jhud .jhud-v');
          const bb = rb && rb.getBoundingClientRect(), mb = rm && rm.getBoundingClientRect();
          return { cx: r.left + r.width / 2, cy: r.top + r.height / 2, R: Math.min(r.width, r.height) / 2,
            bootY: bb ? bb.top + bb.height / 2 : r.bottom + 15, midY: mb ? mb.top + mb.height / 2 : r.top + r.height * 0.69, live: true };
        }
      }
    }
  } catch (e) { /* not reachable: the layout below */ }
  /* standalone ?on=more: the JARVIS tab's compact HUD (renaissance/more.html, measured 12-17: 390 x 844 -> canvas 300 x 438 at top 165) */
  if (Q.get('on') === 'more') { const cw = Math.min(w - 72, 300), top = 165, ch = cw * 1.46; return { cx: w / 2, cy: top + ch / 2, R: cw / 2, bootY: top + ch + 15, midY: top + ch * 0.705, live: false }; }
  /* the HUD's layout (jarvis/index.html + jarvis/hud.css, measured 12-17: 390 x 844 -> canvas 336 x 457 at top 124) */
  const cw = Math.min(w - 54, 440), top = h > 700 ? 124 : Math.max(16, (h - cw * 1.36) / 2);
  return { cx: w / 2, cy: top + cw * 1.36 / 2, R: cw / 2, bootY: top + cw * 1.36 + 15, midY: top + cw * 1.36 * 0.69, live: false };
}

/* the light ending's wipe goes to the page colour everywhere EXCEPT over a dark card the HUD sits in (the JARVIS tab keeps its HUD card
   black in light mode): there it leaves a hole of the card's own shape, so the reactor dissolves straight into the HUD on black and
   nothing flashes white over the card. Above the tab bar only (the bar is light). { x, y, w, h, r } in this window's px, or null. */
function darkCard(w, h) {
  try {
    if (FRAMED) {
      const pd = W.parent.document, cv = pd.querySelector('#jhudHost .jhud-cv, .jhud .jhud-cv'), card = cv && cv.closest('section, .card');
      if (card) {
        const cs = W.parent.getComputedStyle(card), m = /rgba?\((\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,\s/]+([\d.]+))?\)/.exec(cs.backgroundColor || '');
        const dark = m && (m[4] === undefined || +m[4] > 0.9) && (+m[1] + +m[2] + +m[3]) < 60;
        const fr = W.frameElement ? W.frameElement.getBoundingClientRect() : { left: 0, top: 0 }, r = card.getBoundingClientRect();
        if (dark && r.width > 100 && r.top < h) {
          const bar = pd.querySelector('nav.tabbar'), bt = bar ? bar.getBoundingClientRect().top - fr.top : h;
          return { x: r.left - fr.left, y: r.top - fr.top, w: r.width, h: Math.min(r.bottom - fr.top, bt > 0 ? bt : h) - (r.top - fr.top), r: parseFloat(cs.borderTopLeftRadius) || 0, cut: r.bottom - fr.top > bt };
        }
      }
      return null;
    }
  } catch (e) { return null; }
  /* standalone ?on=more: the JARVIS tab's card (measured 12-18: 390 x 844 -> 20 px sides, top 152, radius 20; the tab bar from 790) */
  if (Q.get('on') === 'more') return { x: 20, y: 152, w: w - 40, h: Math.max(0, h - 54 - 152), r: 20, cut: true };
  return null;
}

/* ------------------------------------------------------------------ page chrome */
const CSS = `
@font-face { font-family: 'JOrbitron'; src: url('../../jarvis/orbitron.woff2') format('woff2'); font-weight: 400 900; font-display: block; }
@font-face { font-family: 'JRajdhani'; src: url('../../jarvis/rajdhani-500.woff2') format('woff2'); font-weight: 500; font-display: block; }
@font-face { font-family: 'JRajdhani'; src: url('../../jarvis/rajdhani-600.woff2') format('woff2'); font-weight: 600; font-display: block; }
@font-face { font-family: 'JRajdhani'; src: url('../../jarvis/rajdhani-700.woff2') format('woff2'); font-weight: 700; font-display: block; }
html, body { margin: 0; padding: 0; height: 100%; overflow: hidden; background: transparent; -webkit-tap-highlight-color: transparent; }
html.standalone, html.standalone body { background: ${PAGE_BG[THEME]}; }
#jx { position: fixed; inset: 0; width: 100vw; height: 100vh; height: 100dvh; background: #000; overflow: hidden; touch-action: none;
  -webkit-user-select: none; user-select: none; cursor: pointer; }
#jx.is-out { transition: opacity var(--fade, .35s) cubic-bezier(.4, 0, .2, 1); opacity: 0; pointer-events: none; }
#jx canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
#jxText { position: absolute; inset: 0; pointer-events: none; color: #e6f7ff; font-family: 'JRajdhani', 'Inter', system-ui, sans-serif; }
.jt { position: absolute; left: 0; top: 0; white-space: pre; will-change: transform, opacity; transform-origin: 50% 50%; }
.jt.c { text-align: center; }
.jt-k { font-family: 'JOrbitron', 'Inter', sans-serif; font-size: 13px; font-weight: 600; letter-spacing: .34em; color: #9fe6ff; }
.jt-g { font-family: 'JOrbitron', 'Inter', sans-serif; font-size: 21px; font-weight: 600; letter-spacing: .06em; color: #f2fbff;
  text-shadow: 0 0 14px rgba(95, 214, 255, .55), 0 0 2px rgba(255, 255, 255, .6); }
.jt-s { font-size: 16px; font-weight: 600; letter-spacing: .1em; color: #8fe0ff; text-shadow: 0 0 10px rgba(42, 168, 255, .45); }
.jt-m { font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 13px; letter-spacing: .04em; color: #9fdcf2; }
.jt-n { font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 17px; font-weight: 600; letter-spacing: .04em; color: #d8f4ff; }
.jt-l { font-family: 'JOrbitron', 'Inter', sans-serif; font-size: 13px; font-weight: 600; letter-spacing: .2em; color: #e8f8ff; text-shadow: 0 0 10px rgba(95, 214, 255, .6); }
.jt-hi { color: #cfefff; letter-spacing: .22em; }
.jt-gold { color: #f6cf62; text-shadow: 0 0 10px rgba(241, 193, 75, .55); }
.caret::after { content: ''; display: inline-block; width: .5em; height: 1em; margin-left: .18em; vertical-align: -.14em; background: #f1c14b; }
#jxWipe { position: absolute; inset: 0; pointer-events: none; opacity: 0; background: ${PAGE_BG.light}; }
#jxWipe.hole { inset: auto; background: transparent; box-shadow: 0 0 0 200vmax ${PAGE_BG.light}; }
.jx-btn { position: fixed; left: 50%; transform: translateX(-50%); bottom: calc(env(safe-area-inset-bottom, 0px) + 22px); z-index: 5; min-width: 96px; min-height: 44px;
  padding: 0 22px; border-radius: 22px; border: 1px solid rgba(216, 244, 255, .5); background: rgba(0, 10, 18, .62); color: #f2fbff;
  font: 600 15px/1 'JRajdhani', 'Inter', system-ui, sans-serif; letter-spacing: .16em; text-transform: uppercase; cursor: pointer;
  -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); }
@media (min-width: 700px) and (min-aspect-ratio: 1/1) { .jx-btn { left: auto; right: calc(env(safe-area-inset-right, 0px) + 24px); transform: none; } }
.jx-btn:focus-visible { outline: 2px solid #f1c14b; outline-offset: 3px; }
#jxAgain { display: none; }
html.ended #jxAgain { display: block; }
html.rec .jx-btn { display: none !important; }
html.ended #jxSkip { display: none; }
html.light-end.ended.standalone, html.light-end.ended.standalone body { background: ${PAGE_BG.light}; }
html.light-end.ended #jxAgain { background: #ffffff; color: #0b2233; border-color: #5a7486; }
`;

function chrome() {
  const st = DOC.createElement('style'); st.textContent = CSS; DOC.head.appendChild(st);
  if (!FRAMED) DOC.documentElement.classList.add('standalone');
  if (REC) DOC.documentElement.classList.add('rec');
  const root = DOC.createElement('div'); root.id = 'jx'; root.setAttribute('aria-hidden', 'true');
  const cv = DOC.createElement('canvas');
  const text = DOC.createElement('div'); text.id = 'jxText';
  const wipe = DOC.createElement('div'); wipe.id = 'jxWipe';
  root.append(cv, text, wipe); DOC.body.appendChild(root);
  const skip = DOC.createElement('button'); skip.type = 'button'; skip.id = 'jxSkip'; skip.className = 'jx-btn'; skip.textContent = 'Skip';
  skip.setAttribute('aria-label', 'Skip the JARVIS intro');
  const again = DOC.createElement('button'); again.type = 'button'; again.id = 'jxAgain'; again.className = 'jx-btn'; again.textContent = 'Play again';
  DOC.body.append(skip, again);
  return { root, cv, text, wipe, skip, again };
}

/* ------------------------------------------------------------------ run */
export async function run(def) {
  const id = def.id, LEN = def.length;
  const say = (m) => { if (!FRAMED) return; try { W.parent.postMessage(m === 'intro-done' ? { dr: m, id } : { dr: m }, location.origin); } catch (e) { /* */ } };
  const rm = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (rm && !REC) { DOC.documentElement.style.background = 'transparent'; say('intro-done'); return; }

  const UI = chrome();
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas: UI.cv, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: REC }); }
  catch (e) { finishNow(); return; }
  if (!renderer.getContext()) { finishNow(); return; }
  function finishNow() { UI.root.remove(); UI.skip.remove(); say('intro-done'); if (!FRAMED) { DOC.documentElement.classList.add('ended'); } }

  renderer.setClearColor(0x000000, 1); renderer.outputColorSpace = THREE.SRGBColorSpace;
  /* tiers: 0 full (dpr <= 2, MSAA), 1 lite (dpr <= 1.5, no MSAA, smaller bloom), 2 lite 2 (dpr 1, quarter bloom: software GL) */
  const TIER_DPR = [2, 1.5, 1], TIER_BLOOM = [0.5, 0.35, 0.25];
  let tier = Q.get('tier') === 'lite2' ? 2 : Q.get('tier') === 'lite' ? 1 : 0, lite = tier > 0;
  const isGL2 = renderer.capabilities.isWebGL2;
  const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: isGL2 && !lite ? 4 : 0 });
  const composer = new EffectComposer(renderer, rt);
  const rp = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
  composer.addPass(rp);
  const bl = def.bloom || {};
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), bl.strength == null ? 1.2 : bl.strength, bl.radius == null ? 0.55 : bl.radius, bl.threshold == null ? 0.12 : bl.threshold);
  const bss = bloom.setSize.bind(bloom); bloom.setSize = (w, h) => { const k = TIER_BLOOM[tier] || 0.25; bss(Math.max(4, Math.round(w * k)), Math.max(4, Math.round(h * k))); };
  composer.addPass(bloom);

  const ctx = {
    THREE, K, REC, THEME, lite, w: 1, h: 1, dpr: 1, data: null, greet: GREET, length: LEN, textLayer: UI.text, renderer,
    target: null, pxMats: new Set(),
    /** a DOM text line (aria-hidden layer): returns the element; place with ctx.place(el, x, y, opts) in screen px */
    text(cls, s) { const e = DOC.createElement('div'); e.className = 'jt ' + (cls || ''); if (s != null) e.textContent = s; UI.text.appendChild(e); return e; },
    place(e, x, y, o = {}) {
      /* only what changed is written (every line is placed every frame; most sit still or hidden): fewer style recalcs per frame */
      const ax = o.ax == null ? 0.5 : o.ax, ay = o.ay == null ? 0.5 : o.ay;
      const op = o.a == null ? '' : String(Math.max(0, Math.min(1, o.a)).toFixed(3));
      if (e._op !== op) { e._op = op; e.style.opacity = op; }
      if (op === '0.000' && e._tf) return;                              // hidden: placed again when it shows
      const tf = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) translate(${-ax * 100}%, ${-ay * 100}%)` + (o.s && o.s !== 1 ? ` scale(${o.s.toFixed(3)})` : '');
      if (e._tf !== tf) { e._tf = tf; e.style.transform = tf; }
      const fl = o.blur && o.blur >= 0.05 ? `blur(${o.blur.toFixed(1)}px)` : '';
      if ((e._fl || '') !== fl) { e._fl = fl; e.style.filter = fl; }
    },
    /** typewriter: text revealed by k (0..1), with a caret while typing */
    type(e, s, k, caret) { const n = Math.round(s.length * Math.max(0, Math.min(1, k))), v = s.slice(0, n); if (e.textContent !== v) e.textContent = v; e.classList.toggle('caret', !!caret && k > 0 && k < 1.15); },
    /** a camera whose z = 0 plane maps 1 unit to 1 CSS px */
    camera(fov = 38) { const c = new THREE.PerspectiveCamera(fov, 1, 1, 20000); c.userData.px = true; return c; },
    /** distance where the z = 0 plane is 1 unit per px for this camera */
    dist(cam) { return ctx.h / 2 / Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2); },
    /** screen px (from the top-left) -> world (z = 0) */
    sx: (x) => x - ctx.w / 2, sy: (y) => ctx.h / 2 - y,
    fadeAt: LEN - 0.35, wipeAt: THEME === 'light' ? LEN - 0.75 : LEN - 0.35,
  };

  /* the clock + end */
  let built = null, t0 = 0, ended = false, started = false, frames = 0, lastNow = 0;
  function size() {
    const vv = W.visualViewport, w = Math.max(1, Math.round(innerWidth)), h = Math.max(1, Math.round(innerHeight));
    ctx.w = w; ctx.h = h; ctx.target = hudTarget(w, h);
    const dpr = REC ? Math.min(2, W.devicePixelRatio || 1) : Math.min(W.devicePixelRatio || 1, TIER_DPR[tier] || 1);
    ctx.dpr = dpr; renderer.setPixelRatio(dpr); renderer.setSize(w, h, false);
    const n = lite || !isGL2 ? 0 : 4;
    for (const t of [composer.renderTarget1, composer.renderTarget2]) if (t.samples !== n) { t.samples = n; t.dispose(); }
    composer.setPixelRatio(dpr); composer.setSize(w, h);
    if (THEME === 'light') hole();
    for (const m of ctx.pxMats) if (m.uniforms && m.uniforms.uPx) m.uniforms.uPx.value = dpr;
    if (built && built.camera && built.camera.userData.px) { const c = built.camera; c.aspect = w / h; c.updateProjectionMatrix(); }
    if (built && built.resize) built.resize(ctx);
  }

  /* the light ending's hole: the page's dark HUD card (read again just before the wipe: the page may still be building under the film) */
  let holeAgain = THEME === 'light';
  function hole() {
    const hc = darkCard(ctx.w, ctx.h);
    UI.wipe.classList.toggle('hole', !!hc);
    if (hc) { const st = UI.wipe.style; st.left = hc.x + 'px'; st.top = hc.y + 'px'; st.width = hc.w + 'px'; st.height = hc.h + 'px'; st.borderRadius = hc.cut ? `${hc.r}px ${hc.r}px 0 0` : hc.r + 'px'; }
  }
  function draw(t) {
    if (holeAgain && t >= ctx.wipeAt - 0.25) { holeAgain = false; hole(); }
    try { built.update(t, ctx); } catch (e) { if (!built._err) { built._err = 1; console.error('jarvis intro: update', e); } }
    rp.scene = built.scene; rp.camera = built.camera;
    const b = built.bloom || {};
    bloom.strength = (b.strength == null ? (bl.strength == null ? 1.2 : bl.strength) : b.strength) * (lite ? 0.8 : 1);
    if (b.radius != null) bloom.radius = b.radius; if (b.threshold != null) bloom.threshold = b.threshold;
    composer.render(1 / 60);
    /* the end: the light theme wipes through the page colour, then the whole overlay fades (or holds the colour in film mode) */
    const wk = THEME === 'light' ? K.smooth(t, ctx.wipeAt, ctx.fadeAt) : 0, wv = wk ? wk.toFixed(3) : '0';
    if (UI.wipe._op !== wv) { UI.wipe._op = wv; UI.wipe.style.opacity = wv; }
    const sv = wk ? (1 - wk).toFixed(3) : '';                           // Skip goes with the light wipe (a grey pill over the page colour else)
    if (UI.skip._op !== sv) { UI.skip._op = sv; UI.skip.style.opacity = sv; }
    if (REC) UI.root.style.opacity = String((1 - K.smooth(t, ctx.fadeAt, LEN)).toFixed(3));
  }

  function end(skipped) {
    if (ended) return; ended = true;
    UI.root.style.setProperty('--fade', skipped ? '.25s' : '.35s');
    UI.root.classList.add('is-out');
    if (THEME === 'light') DOC.documentElement.classList.add('light-end');
    say('intro-done');
    setTimeout(() => {
      DOC.documentElement.classList.add('ended');
      cleanup();
      if (!FRAMED) UI.again.focus({ preventScroll: true });
    }, skipped ? 260 : 380);
  }
  function cleanup() {
    try { built && built.dispose && built.dispose(); } catch (e) { /* */ }
    try {
      built && built.scene && built.scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => { for (const k in m) if (m[k] && m[k].isTexture) m[k].dispose(); if (m.uniforms) for (const k in m.uniforms) { const v = m.uniforms[k].value; if (v && v.isTexture) v.dispose(); } m.dispose(); }); });
      composer.dispose && composer.dispose(); rt.dispose(); bloom.dispose && bloom.dispose(); renderer.dispose(); renderer.forceContextLoss && renderer.forceContextLoss();
    } catch (e) { /* */ }
    built = null; UI.text.textContent = '';
  }
  UI.skip.addEventListener('click', (e) => { e.stopPropagation(); end(true); });
  UI.root.addEventListener('pointerdown', () => end(true));
  DOC.addEventListener('keydown', (e) => { if (!ended && (e.key === 'Escape' || e.key === ' ' || e.key === 'Enter')) { if (DOC.activeElement !== UI.skip) e.preventDefault(); end(true); } });
  UI.again.addEventListener('click', () => location.reload());

  /* data: film mode waits (<= 1.2 s) so every frame is the same; live mode starts at once and uses the facts when they land */
  const dataP = loadData(1200).then((d) => { ctx.data = d || { has: false, arcs: [] }; return ctx.data; });
  size();
  W.addEventListener('resize', () => { if (!ended) size(); });

  /* the fonts, loaded up front (a face is only fetched once used, and words are measured on the first frame) */
  const fontsP = Promise.all(['600 21px JOrbitron', '500 16px JRajdhani', '600 16px JRajdhani', '700 16px JRajdhani'].map((f) => DOC.fonts.load(f).catch(() => null))).catch(() => null);
  if (REC) {
    await dataP; try { await fontsP; await DOC.fonts.ready; } catch (e) { /* */ }
    built = def.build(ctx); size();
    W.F = (t) => { if (built) draw(Math.max(0, t)); };
    W.FILM = { id, secs: LEN };
    W.READY = true;
    return;
  }

  /* safety: nothing drawn in 3 s = give the page back */
  const safety = setTimeout(() => { if (!started) { finishNow(); ended = true; } }, 3000);
  await Promise.race([fontsP, new Promise((r) => setTimeout(r, 700))]);
  if (ended) return;
  try { built = def.build(ctx); size(); } catch (e) { console.error('jarvis intro: build', e); clearTimeout(safety); finishNow(); return; }
  try { renderer.compile(built.scene, built.camera); } catch (e) { /* compiles on the warm-up frame */ }
  /* the warm-up: the film's first frame, before the clock starts. Every program links, every texture and target is made here (it used to
     happen on the first moving frame, which then jumped ahead); one more frame is timed with a GPU sync and picks the tier, once */
  try {
    const px = new Uint8Array(4), gl = renderer.getContext(), sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
    ctx.warm = true; draw(0); sync(); ctx.warm = false;               // every layer drawn once (a scene may skip the ones at zero after)
    if (tier < 2 && !Q.has('tier')) {
      const a = performance.now(); draw(0); sync(); const ms = performance.now() - a, k = ms <= 12 ? 0 : ms <= 30 ? 1 : 2;
      ctx.warmMs = Math.round(ms);
      if (k > tier) { tier = k; lite = ctx.lite = true; size(); draw(0); sync(); }
    }
  } catch (e) { /* the loop draws anyway */ }
  let judged = tier >= 2 || Q.has('tier'); const dts = [];
  const loop = (now) => {
    if (ended || !built) return;
    /* the clock starts NOW (performance.now), not at this frame's rAF time stamp: after a long task (the warm-up) that stamp is the frame's
       begin time from before it, and the film would jump ahead by the warm-up's length on its second frame */
    if (!started) { started = true; t0 = performance.now(); lastNow = now; clearTimeout(safety); W.__intro = { t0, tier, warmMs: ctx.warmMs }; say('intro-start'); }
    const t = Math.max(0, (now - t0) / 1000), dt = now - lastNow; lastNow = now;
    /* the safety net while it plays: a median frame over 40 ms (under 25 fps) between 0.2 s and 1.2 s -> one tier down, once. A steady
       30 fps screen (33 ms: Low Power Mode) keeps its tier: fewer pixels would not make it faster, only softer. */
    if (!judged && dt > 0 && t > 0.2) {
      dts.push(dt);
      if (dts.length >= 16 || t > 1.2) { judged = true; dts.sort((a, b) => a - b); if (dts[dts.length >> 1] > 40) { tier++; lite = ctx.lite = true; size(); W.__intro.tier = tier; } }
    }
    frames++;
    draw(Math.min(t, LEN));
    if (t >= ctx.fadeAt) { end(false); return; }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}

/** The HUD's still rings at unit radius (jarvis/hud.js layout: ticks 0.955 with gold every 45th, trace 0.985, 12 segments 0.843, grid
 *  0.22-0.62, the four live tracks 0.70, the core's ten cells + gold ring). One mesh; uniforms uRing / uCore = brightness 0..1. */
K.hudRings = () => {
  const ICE = '#5fd6ff', DEEP = '#2aa8ff', GOLD = '#f1c14b', TAU = K.TAU, col = (h, k) => new THREE.Color(h).multiplyScalar(k);
  const P = [], I = [], C = [], A = []; let nv = 0;
  const put = (s, c, core) => { for (const v of s.P) P.push(v); for (const i of s.I) I.push(nv + i); for (let j = 0; j < s.n; j++) { C.push(c.r, c.g, c.b); A.push(core); } nv += s.n; };
  for (let i = 0; i < 180; i++) { const a = i / 180 * TAU, long = i % 15 === 0, gold = i % 45 === 0, ro = 0.955, ri = ro - (long ? 0.05 : 0.022), wA = long ? 0.0062 : 0.0034; put(K.arcStrip(ri, ro, a - wA, a + wA, 1), gold ? col(GOLD, 1.8) : col(ICE, long ? 1.0 : 0.45), 0); }
  put(K.arcStrip(0.982, 0.988, 0, TAU, 256), col(ICE, 0.4), 0);
  for (let i = 0; i < 12; i++) { const big = i % 3 === 0, a0 = i / 12 * TAU + 0.05, a1 = a0 + (big ? 0.42 : 0.24), hw = big ? 0.0155 : 0.0095; put(K.arcStrip(0.843 - hw, 0.843 + hw, a0, a1), big ? col(ICE, 1.2) : col(DEEP, 0.9), 0); }
  for (let i = 0; i < 90; i++) { const a0 = i / 90 * TAU; put(K.arcStrip(0.781, 0.787, a0, a0 + 0.022, 2), col(ICE, 0.45), 0); }
  for (const r of [0.22, 0.38, 0.5, 0.62]) put(K.arcStrip(r - 0.0025, r + 0.0025, 0, TAU, 160), col(ICE, 0.22), 0);
  const Q = TAU / 4, gap = 0.16, w = 0.035;
  for (let i = 0; i < 4; i++) { const a0 = -Math.PI * 0.75 + i * Q - (Q - gap) / 2, a1 = a0 + Q - gap; put(K.arcStrip(0.7 - w / 2, 0.7 + w / 2, -a1, -a0), col(ICE, 0.2), 0); put(K.arcStrip(0.7 + w * 0.9 - 0.003, 0.7 + w * 0.9 + 0.003, -a1, -a0), col(ICE, 0.6), 0); }
  for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; put(K.arcStrip(0.126, 0.168, a + 0.07, a + TAU / 10 - 0.07, 12), col(ICE, 1.2), 1); }
  put(K.arcStrip(0.183, 0.19, 0, TAU, 128), col(GOLD, 1.8), 1);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aC', new THREE.Float32BufferAttribute(C, 3));
  g.setAttribute('aCore', new THREE.Float32BufferAttribute(A, 1)); g.setIndex(I);
  const m = new THREE.ShaderMaterial({ uniforms: { uRing: { value: 0 }, uCore: { value: 0 } },
    vertexShader: 'attribute vec3 aC; attribute float aCore; varying vec3 vC; varying float vCore; void main(){ vC = aC; vCore = aCore; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform float uRing; uniform float uCore; varying vec3 vC; varying float vCore; void main(){ gl_FragColor = vec4(vC * (vCore > .5 ? uCore : uRing), 1.); }',
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; return mesh;
};

/** a soft additive glow quad (size units), uniform uA */
K.glow = (color, soft, size) => {
  const m = new THREE.ShaderMaterial({ uniforms: { uA: { value: 0 }, uC: { value: color } },
    vertexShader: 'varying vec2 vU; void main(){ vU = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform float uA; uniform vec3 uC; varying vec2 vU; void main(){ float d = length(vU); float g = exp(-d * d * ${soft.toFixed(1)}) - exp(-${soft.toFixed(1)}); gl_FragColor = vec4(uC * max(0., g) * uA, 1.); }`,
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending });
  return new THREE.Mesh(new THREE.PlaneGeometry(size, size), m);
};
