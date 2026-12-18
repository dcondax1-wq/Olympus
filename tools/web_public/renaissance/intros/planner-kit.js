/* Planner intros kit (day-1217-intro-planner). Shared by intros/planner-a.html, planner-b.html, planner-c.html: a full-screen film that
 * plays OVER renaissance/planner.html and hands the page back with its last frame landing on the page's own "Today" header.
 *
 * Contract (the lead's brief, 12-17):
 *  - framed (window.parent !== window): {dr:'intro-start'} on the first drawn frame, {dr:'intro-done', id} at the end or on a skip
 *    (targetOrigin location.origin). Standalone: a "Play again" button at the end.
 *  - skip (owner 2026-12-18: "don't have the tap to skip showing ... if I tap 3 times then it skips with no message on the screen"):
 *    nothing on screen says skip; three quick taps (each within 450 ms of the last, all inside 1 s) end it silently, one or two do
 *    nothing; Esc too. The film itself is aria-hidden.
 *  - prefers-reduced-motion: nothing drawn, intro-done at once. No WebGL, or no first frame within 3 s: intro-done.
 *  - ?theme=light|dark (else the framing page's data-theme, else light). ?rec=1 film mode: no rAF, window.F(t) draws exactly time t,
 *    window.READY once fonts + scene are up. Visuals never read Math.random / Date.now / performance.now: the real date is read ONCE
 *    here (or ?at=2026-12-17T10:42 for a fixed film) and handed to the scene with a seeded rng.
 *  - perf: dpr capped at 2 (the words on their own canvas at the screen's own dpr, up to 3, so they are as sharp as the page's). The clock
 *    starts after a warm-up frame (every shader compiled, every target made: no jump at the start) that is timed once to pick the tier
 *    (full; lite = dpr 1.5, no MSAA; lite 2 = dpr 1). A steady 30 fps screen (Low Power Mode) keeps the full tier. Everything disposed at the end.
 * Colour: ColorManagement off and a linear output, so a hex here is the hex on screen (the end frame must equal the page's #FAFAFA).
 */
import * as THREE from '../../jarvis/three.module.min.js';
import { EffectComposer } from '../../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../../olympus/three-addons/RenderPass.js';
import { UnrealBloomPass } from '../../olympus/three-addons/UnrealBloomPass.js';
export { THREE };

THREE.ColorManagement.enabled = false;
const W = window, DOC = document, Q = new URLSearchParams(location.search);
export const REC = Q.has('rec');
const FRAMED = (() => { try { return W.parent && W.parent !== W; } catch (e) { return true; } })();

/* ---------------------------------------------------------------------------------------------------------------- small helpers */
export const K = {
  clamp: (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)),
  lerp: (a, b, k) => a + (b - a) * k,
  /** 0..1 over [a, b] */
  seg: (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a))),
  smooth: (k) => { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); },
  smoother: (k) => { k = Math.max(0, Math.min(1, k)); return k * k * k * (k * (k * 6 - 15) + 10); },
  outCubic: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 3),
  outQuint: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 5),
  outExpo: (k) => { k = Math.max(0, Math.min(1, k)); return k >= 1 ? 1 : 1 - Math.pow(2, -10 * k); },
  inOutCubic: (k) => { k = Math.max(0, Math.min(1, k)); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; },
  inOutQuint: (k) => { k = Math.max(0, Math.min(1, k)); return k < 0.5 ? 16 * k ** 5 : 1 - Math.pow(-2 * k + 2, 5) / 2; },
  inCubic: (k) => { k = Math.max(0, Math.min(1, k)); return k * k * k; },
  /** a soft overshoot (a card settling) */
  outBack: (k, s = 1.2) => { k = Math.max(0, Math.min(1, k)) - 1; return k * k * ((s + 1) * k + s) + 1; },
  /** deterministic random in [0,1) */
  rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; },
  hex: (h) => new THREE.Color(h),
  mix(h1, h2, k) { return '#' + new THREE.Color(h1).lerp(new THREE.Color(h2), K.clamp(k)).getHexString(); },
  rgba(h, a) { const c = new THREE.Color(h); return `rgba(${Math.round(c.r * 255)},${Math.round(c.g * 255)},${Math.round(c.b * 255)},${a})`; },
};

/* ---------------------------------------------------------------------------------------------------------------- theme */
function pickTheme() {
  const q = Q.get('theme'); if (q === 'light' || q === 'dark') return q;
  try { const t = W.parent !== W && W.parent.document.documentElement.getAttribute('data-theme'); if (t === 'dark' || t === 'light') return t; } catch (e) { /* */ }
  return 'light';
}
export const THEME = pickTheme();
/* the planner's own colours (wc.css): page, card, ink, the one blue accent. Dark: the dark planner's near-black page (another lane builds
   it; the intro reads its real background from the framing page when it can, so the last frame always equals the page). */
const PALETTES = {
  light: { bg: '#FAFAFA', surface: '#FFFFFF', surface2: '#F3F4F5', text: '#111111', text2: '#60656C', border: '#E1E3E6', hair: '#ECEDEF',
    accent: '#326D98', accentL: '#E4EEF8', accentT: '#24557A', glow: '#4F8FC4', shadow: 'rgba(16,16,16,', green: '#538365', amber: '#B58A42' },
  dark: { bg: '#0B0B0C', surface: '#161618', surface2: '#1E1F22', text: '#F2F2F3', text2: '#A3A8AF', border: '#2A2C30', hair: '#222326',
    accent: '#6FA8D8', accentL: '#16283A', accentT: '#9CC4E6', glow: '#7FB6E6', shadow: 'rgba(0,0,0,', green: '#7FB894', amber: '#D2A863' },
};
export const PAL = Object.assign({}, PALETTES[THEME]);
(function readParentBg() {
  try {
    if (W.parent === W) return;
    const b = W.parent.getComputedStyle(W.parent.document.body).backgroundColor, m = b && b.match(/\d+(\.\d+)?/g);
    if (m && m.length >= 3 && (m[3] == null || +m[3] > 0.99)) PAL.bg = '#' + m.slice(0, 3).map((x) => (+x).toString(16).padStart(2, '0')).join('');
  } catch (e) { /* cross-origin or no page: the palette above */ }
})();

/* ---------------------------------------------------------------------------------------------------------------- the real day (read once) */
function readNow() {
  const at = Q.get('at');
  if (at) { const d = new Date(at.length <= 10 ? at + 'T12:00' : at); if (!isNaN(d)) return d; }
  return new Date();
}
const NOW = readNow();
const WDL = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const WDS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MOL = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const pad = (n) => String(n).padStart(2, '0');
const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const DAY = (() => {
  const dow = NOW.getDay(), monIdx = (dow + 6) % 7, week = [];
  for (let k = 0; k < 7; k++) { const d = new Date(NOW.getFullYear(), NOW.getMonth(), NOW.getDate() - monIdx + k, 12); week.push({ wd: WDS[d.getDay()], wdl: WDL[d.getDay()], d: d.getDate(), mo: MOL[d.getMonth()], key: ymd(d), today: k === monIdx }); }
  return {
    date: NOW, key: ymd(NOW), dow, wdl: WDL[dow], wds: WDS[dow], month: MOL[NOW.getMonth()], d: NOW.getDate(), year: NOW.getFullYear(),
    min: NOW.getHours() * 60 + NOW.getMinutes(), sec: NOW.getSeconds(), weekIdx: monIdx, week,
    /** the planner's own line under "Today" (wcday: weekday, month day) */
    line: `${WDL[dow]}, ${MOL[NOW.getMonth()]} ${NOW.getDate()}`,
  };
})();
export const fmtTime = (min) => { min = ((Math.round(min) % 1440) + 1440) % 1440; const h = Math.floor(min / 60), m = min % 60; return `${(h % 12) || 12}:${pad(m)} ${h < 12 ? 'AM' : 'PM'}`; };

/* ---------------------------------------------------------------------------------------------------------------- the page's header (where the film lands) */
const FONT = '"Inter", -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
export const FONT_FAMILY = FONT;
let safeTop = 0;
function probeSafe() {
  const p = DOC.createElement('div'); p.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:env(safe-area-inset-top,0px);visibility:hidden;pointer-events:none';
  DOC.body.appendChild(p); safeTop = p.getBoundingClientRect().height || 0; p.remove();
}
/** { title: {x, y, h, size, weight, color}, sub: {...} } in this window's CSS px: the planner's own boxes when framed (same origin), else
 *  the planner's layout (wc.css: page max 680 wide, 12 px side pad, title 28/38 bold at safe+12, the date 15/21 at +40). */
export function headerTarget(w, h) {
  try {
    if (W.parent !== W) {
      const pd = W.parent.document, t = pd.getElementById('wcTitle'), s = pd.getElementById('wcSub');
      if (t && s) {
        const fr = W.frameElement ? W.frameElement.getBoundingClientRect() : { left: 0, top: 0 };
        const a = t.getBoundingClientRect(), b = s.getBoundingClientRect();
        if (a.width > 0 && a.top > -20 && a.top < h * 0.4) {
          const cs = (el, d) => { try { const c = W.parent.getComputedStyle(el).color; return c && c !== 'rgba(0, 0, 0, 0)' ? c : d; } catch (e) { return d; } };
          return { title: { x: a.left - fr.left, y: a.top - fr.top, h: a.height, size: 28, weight: 700, color: cs(t, PAL.text) },
            sub: { x: b.left - fr.left, y: b.top - fr.top, h: b.height || 21, size: 15, weight: 450, color: cs(s, PAL.text2) }, live: true };
        }
      }
    }
  } catch (e) { /* standalone */ }
  const pw = Math.min(w, 680), x = (w - pw) / 2 + 12, y = safeTop + 12;
  return { title: { x, y, h: 38, size: 28, weight: 700, color: PAL.text }, sub: { x, y: y + 40, h: 21, size: 15, weight: 450, color: PAL.text2 }, live: false };
}
/** baseline (CSS px from the top of a line box) so canvas text sits where the DOM puts it: half-leading + the font's ascent */
export function baselineIn(g, lineH) {
  const m = g.measureText('Hg'), a = m.fontBoundingBoxAscent || m.actualBoundingBoxAscent || 0, d = m.fontBoundingBoxDescent || m.actualBoundingBoxDescent || 0;
  return (lineH - (a + d)) / 2 + a;
}
export const font = (weight, size, italic) => `${italic ? 'italic ' : ''}${weight} ${size}px ${FONT}`;
/** draw the page's header (the landing frame) on a 2D context; k = 0..1 opacity */
export function drawHeader(g, tg, k = 1, opts = {}) {
  if (k <= 0) return;
  g.save(); g.globalAlpha = k; g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  if (opts.title !== false) { g.font = font(700, 28); g.fillStyle = tg.title.color; try { g.letterSpacing = '-0.42px'; } catch (e) { /* */ } g.fillText('Today', tg.title.x, tg.title.y + baselineIn(g, 38)); }
  if (opts.sub !== false) { g.font = font(450, 15); g.fillStyle = tg.sub.color; try { g.letterSpacing = '0px'; } catch (e) { /* */ } g.fillText(DAY.line, tg.sub.x, tg.sub.y + baselineIn(g, 21)); }
  g.restore();
}

/* ---------------------------------------------------------------------------------------------------------------- GL helpers */
/** a camera whose z=0 plane maps 1:1 to CSS px (x right from the centre, y up) */
export function pxCamera(w, h, fov = 32) {
  const cam = new THREE.PerspectiveCamera(fov, w / h, 1, 20000);
  pxCameraFit(cam, w, h); return cam;
}
export function pxCameraFit(cam, w, h) {
  cam.aspect = w / h; cam.position.set(0, 0, (h / 2) / Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)));
  cam.lookAt(0, 0, 0); cam.near = 1; cam.far = cam.position.z * 6; cam.updateProjectionMatrix();
}
/** a rounded-rect canvas texture (crisp at dpr) drawn by fn(g, w, h) in CSS px */
export function canvasTex(w, h, dpr, fn) {
  const c = DOC.createElement('canvas'); c.width = Math.max(2, Math.round(w * dpr)); c.height = Math.max(2, Math.round(h * dpr));
  const g = c.getContext('2d'); g.scale(dpr, dpr); fn(g, w, h);
  const t = new THREE.CanvasTexture(c); t.anisotropy = 4; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  t.userData = { canvas: c, g }; return t;
}
export function rrect(g, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2); g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
/** soft blurred shadow texture (cached) */
let _sh = null;
export function shadowTex() {
  if (_sh) return _sh;
  const c = DOC.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, 'rgba(0,0,0,1)'); r.addColorStop(0.5, 'rgba(0,0,0,.5)'); r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r; g.fillRect(0, 0, 128, 128); _sh = new THREE.CanvasTexture(c); return _sh;
}
let _glow = null;
export function glowTex() {
  if (_glow) return _glow;
  const c = DOC.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.2, 'rgba(255,255,255,.8)'); r.addColorStop(0.5, 'rgba(255,255,255,.18)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64); _glow = new THREE.CanvasTexture(c); return _glow;
}

/* ---------------------------------------------------------------------------------------------------------------- the stage + the clock */
const CSS = `
.pi-root{position:fixed;left:0;top:0;width:100vw;height:100vh;height:100dvh;z-index:2147483000;overflow:hidden;background:var(--pi-bg);
  transition:opacity .32s cubic-bezier(.215,.61,.355,1);-webkit-tap-highlight-color:transparent;touch-action:manipulation}
.pi-root.is-out{opacity:0;pointer-events:none}
.pi-root canvas{position:absolute;left:0;top:0;width:100%;height:100%;display:block}
.pi-again{position:absolute;left:50%;transform:translateX(-50%);bottom:calc(env(safe-area-inset-bottom,0px) + 22px);min-width:88px;min-height:44px;
  padding:0 20px;border-radius:22px;font:500 15px/1 ${FONT};letter-spacing:0;cursor:pointer;border:1px solid var(--pi-btn-line);
  background:var(--pi-btn-bg);color:var(--pi-btn-ink);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);
  transition:opacity .3s ease}
.pi-again:focus-visible{outline:2px solid var(--pi-accent);outline-offset:3px}
.pi-again{z-index:2}
.pi-done-note{position:absolute;left:0;right:0;bottom:calc(env(safe-area-inset-bottom,0px) + 80px);text-align:center;font:450 15px/21px ${FONT};color:var(--pi-text2)}
`;
/**
 * boot({ id, dur, bloom, build }) : build(ctx) returns { frame(t, dt), resize?(w, h), dispose?() } and may return a Promise.
 * ctx: { THREE, K, PAL, THEME, DAY, w, h, dpr, lite, scene, camera(set it), renderer, overlay (2D ctx in CSS px), target (headerTarget),
 *        rng(seed), setBloom({strength, radius, threshold}) }
 */
export function boot(opts) {
  const id = opts.id, DUR = opts.dur;
  const say = (m) => { if (!FRAMED) return; try { W.parent.postMessage(m, location.origin); } catch (e) { /* */ } };
  let doneSent = false;
  const done = () => { if (doneSent) return; doneSent = true; say({ dr: 'intro-done', id }); };
  const rm = !REC && W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (rm) { DOC.documentElement.style.background = PAL.bg; done(); return; }

  const st = DOC.createElement('style'); st.textContent = CSS; DOC.head.appendChild(st);
  const root = DOC.createElement('div'); root.className = 'pi-root';
  const dark = THEME === 'dark';
  root.style.setProperty('--pi-bg', opts.startBg || PAL.bg);
  root.style.setProperty('--pi-btn-bg', dark ? 'rgba(22,22,24,.72)' : 'rgba(255,255,255,.82)');
  root.style.setProperty('--pi-btn-line', dark ? 'rgba(255,255,255,.18)' : 'rgba(16,16,16,.14)');
  root.style.setProperty('--pi-btn-ink', dark ? '#F2F2F3' : '#111111');
  root.style.setProperty('--pi-accent', PAL.accent); root.style.setProperty('--pi-text2', PAL.text2);
  const glc = DOC.createElement('canvas'), ovc = DOC.createElement('canvas');
  glc.setAttribute('aria-hidden', 'true'); ovc.setAttribute('aria-hidden', 'true');
  root.append(glc, ovc);
  DOC.body.appendChild(root);
  DOC.documentElement.style.background = opts.startBg || PAL.bg;
  probeSafe();

  /* renderer */
  let renderer = null;
  try {
    renderer = new THREE.WebGLRenderer({ canvas: glc, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: REC });
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  } catch (e) { console.warn('planner intro: no WebGL', e); root.remove(); done(); return; }
  /* tiers: 0 full (dpr <= 2, MSAA), 1 lite (dpr <= 1.5, no MSAA, smaller bloom), 2 lite 2 (dpr 1, quarter bloom: software GL) */
  const TIER_DPR = [2, 1.5, 1], TIER_BLOOM = [0.5, 0.35, 0.25], TIER_TEXT = [3, 2, 1.5];
  const S = { w: 1, h: 1, dpr: 1, tier: Q.get('tier') === 'lite2' ? 2 : Q.get('tier') === 'lite' ? 1 : 0, get lite() { return this.tier > 0; },
    composer: null, bloom: null, rp: null, ended: false, t0: 0, last: 0, first: false, raf: 0 };
  const og = ovc.getContext('2d');
  const ctx = { THREE, K, PAL, THEME, DAY, REC, renderer, overlay: og, scene: null, camera: null, w: 1, h: 1, dpr: 1, lite: S.lite, target: null, rng: K.rng };
  const bloomOn = !!opts.bloom;
  let bloomSet = { strength: 0.9, radius: 0.55, threshold: 0.6 };
  ctx.setBloom = (b) => { bloomSet = Object.assign({}, bloomSet, b); if (S.bloom) { S.bloom.strength = bloomSet.strength * (S.lite ? 0.85 : 1); S.bloom.radius = bloomSet.radius; S.bloom.threshold = bloomSet.threshold; } };
  function mkComposer() {
    if (!bloomOn) return;
    const samples = renderer.capabilities.isWebGL2 && !S.lite ? 4 : 0;
    const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples });
    S.composer = new EffectComposer(renderer, rt);
    S.rp = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
    S.composer.addPass(S.rp);
    S.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), bloomSet.strength, bloomSet.radius, bloomSet.threshold);
    const ss = S.bloom.setSize.bind(S.bloom); S.bloom.setSize = (w, h) => { const k = TIER_BLOOM[S.tier] || 0.25; ss(Math.max(4, Math.round(w * k)), Math.max(4, Math.round(h * k))); };
    S.composer.addPass(S.bloom); ctx.setBloom({});
  }
  function resize() {
    S.w = Math.max(1, Math.round(W.innerWidth)); S.h = Math.max(1, Math.round(W.innerHeight));
    S.dpr = REC ? Math.min(2, W.devicePixelRatio || 1) : Math.min(W.devicePixelRatio || 1, TIER_DPR[S.tier] || 1);
    renderer.setPixelRatio(S.dpr); renderer.setSize(S.w, S.h, false);
    if (S.composer) {
      const n = S.tier > 0 ? 0 : (renderer.capabilities.isWebGL2 ? 4 : 0);
      for (const t of [S.composer.renderTarget1, S.composer.renderTarget2]) if (t.samples !== n) { t.samples = n; t.dispose(); }
      S.composer.setPixelRatio(S.dpr); S.composer.setSize(S.w, S.h);
    }
    /* the words: the screen's own dpr (up to 3 on a phone), so the last frame's "Today" is as sharp as the page's own and nothing sharpens
       at the hand-off */
    const od = REC ? S.dpr : Math.min(W.devicePixelRatio || 1, TIER_TEXT[S.tier] || 1.5);
    ovc.width = Math.round(S.w * od); ovc.height = Math.round(S.h * od); og.setTransform(od, 0, 0, od, 0, 0);
    Object.assign(ctx, { w: S.w, h: S.h, dpr: S.dpr, odpr: od, lite: S.lite, target: headerTarget(S.w, S.h) });
    if (S.film && S.film.resize) S.film.resize(S.w, S.h);
  }
  mkComposer(); resize();

  function draw(t, dt) {
    og.setTransform(ctx.odpr, 0, 0, ctx.odpr, 0, 0); og.clearRect(0, 0, S.w, S.h);
    S.film.frame(t, dt);
    if (!ctx.scene || !ctx.camera) return;
    if (S.composer && S.bloom && S.bloom.strength > 0.001) { S.rp.scene = ctx.scene; S.rp.camera = ctx.camera; S.composer.render(dt); }
    else renderer.render(ctx.scene, ctx.camera);
  }
  function dispose() {
    try { if (S.film && S.film.dispose) S.film.dispose(); } catch (e) { /* */ }
    try {
      if (ctx.scene) ctx.scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); const ms = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
        ms.forEach((m) => { for (const k in m) { const v = m[k]; if (v && v.isTexture) v.dispose(); } if (m.uniforms) for (const k in m.uniforms) { const v = m.uniforms[k].value; if (v && v.isTexture) v.dispose(); } m.dispose(); }); });
      if (S.composer) { S.composer.renderTarget1.dispose(); S.composer.renderTarget2.dispose(); S.bloom.dispose(); }
      renderer.dispose(); renderer.forceContextLoss();
    } catch (e) { /* */ }
    ctx.scene = null;
  }
  /** the end (or a skip): fade the stage (the page under it shows), tell the page, free the GPU */
  function finish(skipped) {
    if (S.ended) return; S.ended = true;
    if (S.raf) cancelAnimationFrame(S.raf);
    if (!skipped && S.film) draw(DUR, 0);               // the landing frame exactly
    root.classList.add('is-out');
    done();
    setTimeout(() => {
      dispose();
      if (!FRAMED) {
        /* standalone: the page under the film is this blank page; offer the film again */
        root.classList.remove('is-out'); glc.style.opacity = '0'; root.style.cursor = 'default';
        root.style.setProperty('--pi-bg', PAL.bg); DOC.documentElement.style.background = PAL.bg;
        og.setTransform(ctx.odpr, 0, 0, ctx.odpr, 0, 0); og.clearRect(0, 0, S.w, S.h); drawHeader(og, ctx.target, 1);   // the page's header, as it lands
        const again = DOC.createElement('button'); again.type = 'button'; again.className = 'pi-again'; again.textContent = 'Play again';
        again.addEventListener('click', (e) => { e.stopPropagation(); location.reload(); });
        root.appendChild(again); again.focus();
      } else root.remove();
    }, 360);
  }

  (async () => {
    try { await Promise.race([Promise.all([DOC.fonts.load(font(700, 28)), DOC.fonts.load(font(450, 15)), DOC.fonts.load(font(300, 40)), ...(opts.fonts || []).map((f) => DOC.fonts.load(f))]), new Promise((r) => setTimeout(r, 1500))]); } catch (e) { /* */ }
    try { S.film = await opts.build(ctx); } catch (e) { console.error('planner intro: build failed', e); root.remove(); done(); return; }
    resize();
    if (ctx.scene && ctx.camera) { try { renderer.compile(ctx.scene, ctx.camera); } catch (e) { /* */ } }
    if (REC) {
      DOC.documentElement.classList.add('pi-film');
      W.FILM = { id, secs: DUR }; W.F = (t) => draw(Math.max(0, Math.min(DUR, t)), 1 / 60); W.READY = true; return;
    }
    /* the warm-up: the film's first frame, before the clock starts. Every program links, every texture and target is made here (it used to
       happen on the first moving frame, which then jumped ahead); one more frame is timed with a GPU sync and picks the tier, once */
    try {
      const px = new Uint8Array(4), gl = renderer.getContext(), sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      draw(0, 1 / 60); sync();
      if (S.tier < 2 && !Q.has('tier')) {
        const a = performance.now(); draw(0, 1 / 60); sync(); const ms = performance.now() - a, k = ms <= 12 ? 0 : ms <= 30 ? 1 : 2;
        S.warmMs = Math.round(ms);
        if (k > S.tier) { S.tier = k; resize(); ctx.setBloom({}); draw(0, 1 / 60); sync(); }
      }
    } catch (e) { /* the loop draws anyway */ }
    const safety = setTimeout(() => { if (!S.first) finish(true); }, 3000);
    /* three quick taps skip (owner 12-18): each within 450 ms of the last, all inside 1 s; one or two do nothing */
    let taps = [];
    root.addEventListener('pointerdown', (e) => {
      if (S.ended || e.isPrimary === false) return;
      const n = e.timeStamp || performance.now();
      if (taps.length && n - taps[taps.length - 1] > 450) taps = [];
      taps.push(n);
      while (n - taps[0] > 1000) taps.shift();
      if (taps.length >= 3) { taps = []; finish(true); }
    });
    DOC.addEventListener('keydown', (e) => { if (!S.ended && (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); finish(true); } });
    W.addEventListener('resize', resize);
    let judged = S.tier >= 2 || Q.has('tier'); const dts = [];
    const loop = (now) => {
      if (S.ended) return;
      /* the clock starts NOW (performance.now), not at this frame's rAF time stamp: after a long task (the warm-up) that stamp is the
         frame's begin time from before it, and the film would jump ahead by the warm-up's length on its second frame */
      if (!S.t0) { S.t0 = performance.now(); W.__intro = { t0: S.t0, tier: S.tier, warmMs: S.warmMs }; }
      const gap = S.last ? now - S.last : 0, dt = S.last ? Math.min(0.1, gap / 1000) : 1 / 60; S.last = now;
      const t = Math.max(0, (now - S.t0) / 1000);
      if (t >= DUR) { finish(false); return; }
      /* the safety net while it plays: a median frame over 40 ms (under 25 fps) between 0.2 s and 1.2 s -> one tier down, once. A steady
         30 fps screen (33 ms: Low Power Mode) keeps its tier: fewer pixels would not make it faster, only softer. */
      if (!judged && gap && t > 0.2) {
        dts.push(gap);
        if (dts.length >= 16 || t > 1.2) { judged = true; dts.sort((a, b) => a - b); if (dts[dts.length >> 1] > 40) { S.tier++; resize(); ctx.setBloom({}); W.__intro.tier = S.tier; } }
      }
      draw(t, dt);
      if (!S.first) { S.first = true; clearTimeout(safety); say({ dr: 'intro-start', id }); }
      S.raf = requestAnimationFrame(loop);
    };
    S.raf = requestAnimationFrame(loop);
  })();
}
