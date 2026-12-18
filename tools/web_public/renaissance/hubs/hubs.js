/* Data hubs (day-1218-hubs). The owner, 12-18: "After the data intro I want multiple data hubs ... Each data hub should look unique, and
 * have maximum effects, 3D and top tier quality. The effects should not show any of my live balances / to pass numbers."
 *
 * The shared runtime of hubs/*.html: ONE WebGL view (OlyPerf.gl budget of 2), bloom at half resolution, a slow camera drift + touch
 * orbit (drag = turn, pinch / wheel = zoom), HTML tags pinned to 3D points, a still frame for reduced motion and the 'off' tier, the loop
 * held while an intro film plays (html.oly-intro-on), everything disposed on pagehide.
 *
 * A scene module (hubs/s_*.js) exports default { id, still, bloom: {strength, radius, threshold}, orbit: {yaw, pitch, dist, ...},
 * async data(), build(ctx, data) -> { scene, camera, target, update(t, dt), tags?, fit?(aspect), dispose? } }.
 * Data: the site's own market and research files only (nq/dataroom.json, nq/markets_daily.json, nq/brief.json market + news,
 * nq/news_week.json, renaissance/kgraph.json). Never an account file: no balance, profit, room or to-pass number is read or drawn here.
 * Scenes use H.rng(seed), never an unseeded random, so a hub looks the same on every open.
 */
import * as THREE from '../../jarvis/three.module.min.js';
import { EffectComposer } from '../../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../../olympus/three-addons/RenderPass.js';
import { UnrealBloomPass } from '../../olympus/three-addons/UnrealBloomPass.js';
export { THREE };

THREE.ColorManagement.enabled = false;            // colours are display values, written as they are (as brainview.js)

const W = window, DOC = document, Q = new URLSearchParams(location.search);
const P = () => W.OlyPerf || null;
export const tier = () => Q.get('tier') || (P() && P().tier) || 'full';
const reduced = () => { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const held = () => DOC.documentElement.classList.contains('oly-intro-on');
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export const H = {
  clamp: (x, a, b) => Math.max(a, Math.min(b, x)),
  lerp: (a, b, k) => a + (b - a) * k,
  smooth: (e0, e1, x) => { const k = Math.max(0, Math.min(1, (x - e0) / (e1 - e0))); return k * k * (3 - 2 * k); },
  ease: (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 3),
  rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; },
  pts: (x, d = 2) => (x == null || !isFinite(x) ? '—' : (+x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })),
  int: (x) => (x == null || !isFinite(x) ? '—' : Math.round(x).toLocaleString('en-US')),
  md(s) { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || ''); return m ? MON[+m[2] - 1] + ' ' + (+m[3]) : ''; },
  MON,
};

export async function json(url) {
  const r = await fetch(url, { cache: 'no-cache' });
  if (!r.ok) throw new Error(url + ': ' + r.status);
  return r.json();
}
export async function maybe(url) { try { return await json(url); } catch (e) { return null; } }

/** write a text into every [data-k=key] */
export function put(key, text) { DOC.querySelectorAll('[data-k="' + key + '"]').forEach((el) => { el.textContent = text; }); }

/** a soft round glow (points, halos): white centre, smooth falloff */
export function glowTexture(size = 128, core = 0.18) {
  const c = DOC.createElement('canvas'); c.width = c.height = size;
  const g = c.getContext('2d'), r = size / 2, gr = g.createRadialGradient(r, r, 0, r, r, r);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(core, 'rgba(255,255,255,0.85)');
  gr.addColorStop(0.45, 'rgba(255,255,255,0.22)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c); t.needsUpdate = true; return t;
}

/** a pinned HTML tag: { el, p: Vector3, side: 'l'|'r' } */
export function tag(html, color, side) {
  const el = DOC.createElement('div');
  el.className = 'hub-tag' + (side === 'r' ? ' is-r' : '');
  el.innerHTML = '<span>' + html + '</span>';
  if (color) el.style.setProperty('--tag-c', color);
  const box = DOC.getElementById('hubTags'); if (box) box.appendChild(el);
  return el;
}

/* ------------------------------------------------------------------------------------------------ the runtime */
export function boot(mod) {
  const canvas = DOC.getElementById('hubGl');
  const S = { mod, renderer: null, composer: null, bloom: null, built: null, stop: null, dead: false, frames: 0, t: 0, w: 1, h: 1, dpr: 1 };
  W.HUB = { id: mod.id, ready: false, frames: 0, error: '', probe: () => probe(S) };
  const still = reduced() || tier() === 'off' || Q.get('still') === '1';
  const lite = tier() === 'lite';
  S.still = still;

  (async () => {
    let data;
    try { data = await mod.data(); } catch (e) { W.HUB.error = String(e && e.message || e); fail('Waiting for data: ' + W.HUB.error); return; }
    if (mod.text) { try { mod.text(data); } catch (e) { /* the sheet keeps its plain words */ } }
    const ctx = (P() && P().gl) ? P().gl(canvas, { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false })
      : (canvas.getContext('webgl2') || canvas.getContext('webgl'));
    if (!ctx) { fail('3D is resting on this phone right now'); W.HUB.ready = true; return; }
    try {
      const r = new THREE.WebGLRenderer({ canvas, context: ctx, antialias: false, alpha: false, powerPreference: 'high-performance' });
      r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.setClearColor(mod.clear || 0x000000, 1);
      S.renderer = r;
      const gl2 = r.capabilities.isWebGL2, msaa = !lite && gl2 ? Math.min(4, r.capabilities.maxSamples || 0) : 0;
      const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: msaa });
      S.composer = new EffectComposer(r, rt);
      S.built = mod.build({ THREE, H, renderer: r, lite, still, tag, glowTexture }, data);
      S.composer.addPass(new RenderPass(S.built.scene, S.built.camera));
      const b = mod.bloom || {};
      S.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), (b.strength || 1) * (lite ? 0.85 : 1), b.radius ?? 0.6, b.threshold ?? 0.1);
      const ss = S.bloom.setSize.bind(S.bloom), k = lite ? 0.35 : 0.5;
      S.bloom.setSize = (w, h) => ss(Math.max(4, Math.round(w * k)), Math.max(4, Math.round(h * k)));
      S.composer.addPass(S.bloom);
    } catch (e) { W.HUB.error = String(e && e.message || e); fail('3D could not start on this phone'); W.HUB.ready = true; return; }

    orbitSetup(S, canvas, mod.orbit || {});
    resize(S); addEventListener('resize', () => { resize(S); if (still) draw(S, S.t); });
    if (W.visualViewport) W.visualViewport.addEventListener('resize', () => resize(S));

    const t0 = performance.now();
    if (still) {
      S.t = mod.still || 8; draw(S, S.t, 0); W.HUB.ready = true; hint(false);
      if (DOC.fonts && DOC.fonts.ready) DOC.fonts.ready.then(() => draw(S, S.t, 0));
      return;
    }
    let last = 0;
    const frame = (now) => {
      if (S.dead) return false;
      if (held()) { last = 0; return; }                       // an intro film is over the page: nobody sees this frame
      const tt = (now - t0) / 1000, dt = last ? Math.min(0.1, tt - last) : 1 / 60; last = tt;
      S.t = tt; draw(S, tt, dt);
      if (!W.HUB.ready && S.frames > 2) W.HUB.ready = true;
    };
    S.stop = P() && P().raf ? P().raf(frame, { el: canvas }) : (() => { let on = true; const f = (n) => { if (!on) return; if (frame(n) !== false) requestAnimationFrame(f); }; requestAnimationFrame(f); return () => { on = false; }; })();
    setTimeout(() => hint(false), 6000);
  })();

  addEventListener('pagehide', () => dispose(S));
  addEventListener('pageshow', (e) => { if (e.persisted && S.dead) location.reload(); });
  return S;
}

function fail(msg) {
  DOC.body.classList.add('hub-nogl');
  const f = DOC.getElementById('hubFallback'); if (f) f.textContent = msg;
}
function hint(on) { const h = DOC.getElementById('hubHint'); if (h) h.classList.toggle('is-gone', !on); }

function resize(S) {
  if (!S.renderer) return;
  const vv = W.visualViewport;
  S.w = Math.max(1, Math.round(vv ? vv.width : innerWidth)); S.h = Math.max(1, Math.round(innerHeight));
  S.dpr = Math.min(W.devicePixelRatio || 1, P() && P().dpr ? P().dpr() : 2, 2);
  S.renderer.setPixelRatio(S.dpr); S.renderer.setSize(S.w, S.h, false);
  S.composer.setPixelRatio(S.dpr); S.composer.setSize(S.w, S.h);
  const cam = S.built.camera; cam.aspect = S.w / S.h;
  const sh = S.built.shift ? S.built.shift(cam.aspect) : 0;          // lift the scene above the plain-words sheet on a tall phone
  if (sh) cam.setViewOffset(S.w, S.h, 0, S.h * sh, S.w, S.h); else cam.clearViewOffset();
  cam.updateProjectionMatrix();
  if (S.built.resize) S.built.resize(S.w, S.h, S.dpr);
}

/* touch orbit: drag turns, pinch / wheel zooms, a flick keeps turning and slows down; the drift runs on top, slow */
function orbitSetup(S, el, o) {
  const O = S.orbit = { yaw: o.yaw || 0, pitch: o.pitch ?? 0.3, dist: o.dist || 10, vy: 0, vp: 0, minP: o.minPitch ?? 0.05, maxP: o.maxPitch ?? 1.3,
    minD: o.minDist || (o.dist || 10) * 0.55, maxD: o.maxDist || (o.dist || 10) * 1.6, drift: o.drift ?? 0.12, spin: o.spin || 0, down: new Map(), pinch: 0, touched: false };
  const pts = () => [...O.down.values()];
  el.addEventListener('pointerdown', (e) => { try { el.setPointerCapture(e.pointerId); } catch (x) { /* */ } O.down.set(e.pointerId, { x: e.clientX, y: e.clientY }); O.vy = O.vp = 0; O.pinch = 0; if (!O.touched) { O.touched = true; hint(false); } });
  el.addEventListener('pointermove', (e) => {
    const p = O.down.get(e.pointerId); if (!p) return;
    const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
    if (O.down.size === 1) { const k = 4.2 / Math.max(320, S.w); O.yaw -= dx * k; O.pitch = H.clamp(O.pitch + dy * k * 0.8, O.minP, O.maxP); O.vy = -dx * k; O.vp = dy * k * 0.8; }
    else if (O.down.size === 2) {
      const [a, b] = pts(), d = Math.hypot(a.x - b.x, a.y - b.y);
      if (O.pinch) O.dist = H.clamp(O.dist * O.pinch / d, O.minD, O.maxD);
      O.pinch = d;
    }
    if (S.still) draw(S, S.t, 0);
  });
  const up = (e) => { O.down.delete(e.pointerId); O.pinch = 0; };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('lostpointercapture', up);
  el.addEventListener('wheel', (e) => { e.preventDefault(); O.dist = H.clamp(O.dist * (1 + H.clamp(e.deltaY, -60, 60) * 0.0015), O.minD, O.maxD); }, { passive: false });
}

const _v = new THREE.Vector3();
function draw(S, t, dt) {
  const B = S.built, O = S.orbit, cam = B.camera;
  if (dt) {
    if (!O.down.size) { O.yaw += O.vy; O.pitch = H.clamp(O.pitch + O.vp, O.minP, O.maxP); O.vy *= 0.93; O.vp *= 0.9; }
    O.yaw += O.spin * dt;
  }
  const fit = B.fit ? B.fit(cam.aspect) : 1;
  const yaw = O.yaw + Math.sin(t * 0.07) * O.drift, pitch = H.clamp(O.pitch + Math.sin(t * 0.05 + 1.3) * O.drift * 0.25, O.minP, O.maxP);
  const d = O.dist * fit, tg = B.target;
  cam.position.set(tg.x + d * Math.cos(pitch) * Math.sin(yaw), tg.y + d * Math.sin(pitch), tg.z + d * Math.cos(pitch) * Math.cos(yaw));
  cam.lookAt(tg);
  B.update(t, dt || 0, cam);
  S.composer.render(dt || 0.016);
  S.frames++; W.HUB.frames = S.frames;
  if (B.tags) place(S, B.tags, cam);
}

/* tags follow their 3D point; a tag behind the camera or off screen fades out */
function place(S, tags, cam) {
  const on = [];
  for (const g of tags) {
    if (g.hide) { if (g.on) { g.el.classList.remove('is-on'); g.on = false; } continue; }
    _v.copy(g.p).project(cam);
    const vis = _v.z < 1 && Math.abs(_v.x) < 1.8 && Math.abs(_v.y) < 1.05;   // a little off the side: held at the edge (like a price axis)
    if (vis) {
      const x = (_v.x * 0.5 + 0.5) * S.w, y = (-_v.y * 0.5 + 0.5) * S.h;
      if (g.w == null) { g.w = g.el.offsetWidth || 0; g.h = g.el.offsetHeight || 20; }
      const w = g.w, xx = H.clamp(g.el.classList.contains('is-r') ? x - w + 3 : x - 3, 16, S.w - w - 16);   // every label stays 16 px inside the screen
      on.push({ g, x: xx, y: y - 7 });
    }
    if (vis !== !!g.on) { g.el.classList.toggle('is-on', vis); g.on = vis; }
  }
  /* two tags that would touch (VAH and POC a few points apart, NOW next to a release) step apart like a price axis: top to bottom, a tag
     that overlaps one already placed moves just below it (3 px gap) */
  on.sort((a, b) => a.y - b.y);
  for (let i = 0; i < on.length; i++) {
    const a = on[i];
    for (let pass = 0, moved = true; moved && pass < 4; pass++) {
      moved = false;
      for (let j = 0; j < i; j++) {
        const b = on[j];
        if (a.x < b.x + b.g.w && b.x < a.x + a.g.w && a.y < b.y + b.g.h + 3 && a.y + a.g.h > b.y) { a.y = b.y + b.g.h + 3; moved = true; }
      }
    }
    a.g.el.style.transform = 'translate3d(' + a.x.toFixed(1) + 'px,' + a.y.toFixed(1) + 'px,0)';
  }
}

/* test hook: render once and count the lit pixels of a 24 x 24 sample grid (the drawing buffer is still intact right after render) */
function probe(S) {
  if (!S.renderer) return { lit: 0, n: 0 };
  S.composer.render(0.016);
  const gl = S.renderer.getContext(), wv = gl.drawingBufferWidth, hv = gl.drawingBufferHeight, px = new Uint8Array(4);
  let lit = 0, n = 0;
  for (let i = 1; i < 24; i++) for (let j = 1; j < 24; j++) {
    gl.readPixels(Math.floor(wv * i / 24), Math.floor(hv * j / 24), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); n++;
    if (px[0] + px[1] + px[2] > 24) lit++;
  }
  return { lit, n };
}

function dispose(S) {
  if (S.dead) return; S.dead = true;
  try { if (S.stop) S.stop(); } catch (e) { /* */ }
  try {
    if (S.built && S.built.dispose) S.built.dispose();
    if (S.built && S.built.scene) S.built.scene.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      const ms = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
      for (const m of ms) { for (const k in m) { const v = m[k]; if (v && v.isTexture) v.dispose(); } if (m.uniforms) for (const k in m.uniforms) { const v = m.uniforms[k].value; if (v && v.isTexture) v.dispose(); } m.dispose(); }
    });
    if (S.composer) { S.composer.renderTarget1.dispose(); S.composer.renderTarget2.dispose(); }
    if (S.bloom) S.bloom.dispose();
    if (S.renderer) { S.renderer.dispose(); S.renderer.forceContextLoss(); }
  } catch (e) { /* the page is going away */ }
}
