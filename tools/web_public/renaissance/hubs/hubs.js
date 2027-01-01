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
import { strip } from './strip.js?v=4';             // day-1220-hubs-rates: the shared strip (freshness, how right, what it means)
export { THREE };

THREE.ColorManagement.enabled = false;            // colours are display values, written as they are (as brainview.js)

const W = window, DOC = document, Q = new URLSearchParams(location.search);
const P = () => W.OlyPerf || null;
export const tier = () => Q.get('tier') || (P() && P().tier) || 'full';
const reduced = () => { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const held = () => DOC.documentElement.classList.contains('oly-intro-on');
/* owner 12-19 PM: "Use the best quality you can get ... all the data hubs, it should have that type of quality": a hub draws at the
   screen's own sharpness (a phone up to 3x, a computer up to 2x) with edge smoothing and full glow. Only a weak or slow device gets the
   lighter look, never the reduce-motion switch (that only calms the motion); slow frames still step the sharpness down (tune). */
const phone = () => { try { return W.matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 600; } catch (e) { return false; } };
const dprMax = (lite) => (lite ? 1.5 : phone() ? 3 : 2);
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
  W.HUB = { id: mod.id, ready: false, frames: 0, error: '', probe: () => probe(S), info: () => { const r = S.renderer; if (!r) return null; const i = r.info; i.autoReset = false; i.reset(); S.composer.render(0.016); const o = { calls: i.render.calls, tris: i.render.triangles, heap: S.heap || 0, most: S.most || 0 }; i.autoReset = true; return o; } };
  // owner 12-19: the OS "reduce motion" switch only calms a hub (it still moves, at full quality: 12-19 PM); Olympus's own effects-off or ?still=1 stops it
  const calm = reduced() || (tier() === 'off' && (P() && P().why) === 'reduced-motion');
  // 01-01: "hold still" in Settings is HIS word, not the computer's: a hub stands then too
  const still = (W.OlyMotion && W.OlyMotion.still) || (tier() === 'off' && !calm) || Q.get('still') === '1';
  const lite = tier() === 'lite';
  S.still = still; S.lite = lite; first(S, mod.id);

  (async () => {
    let data;
    try { data = await mod.data(); } catch (e) { W.HUB.error = String(e && e.message || e); DOC.body.classList.add('hub-nodata'); fail('The numbers did not load. This is an older picture. Check the signal and open the page again.'); return; }
    if (mod.text) { try { mod.text(data); } catch (e) { /* the sheet keeps its plain words */ } }
    if (mod.one) { try { W.HUB.oneK = mod.oneK || ''; oneLine(mod.one(data)); } catch (e) { /* no takeaway: the sheet still reads */ } }      // day-1219-hubplus
    if (mod.scout) scoutStrip(mod.scout);
    fold(S);                                                            // team-1225: a phone shows one sentence first, the rest behind More
    if (!Q.get('peek') && !Q.get('poster')) import('./rail.js?v=3').then((m) => m.rail(), () => {});   // d-wall 12-26: before / favorite / next, from the wall's own list
    strip(mod.id);                                                      // day-1220-hubs-rates: freshness dot, 'how right', 'what it means'
    const ctx = (P() && P().gl) ? P().gl(canvas, { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false })
      : (canvas.getContext('webgl2') || canvas.getContext('webgl'));
    if (!ctx) { fail('3D is resting on this phone right now'); W.HUB.ready = true; return; }
    try {
      const r = new THREE.WebGLRenderer({ canvas, context: ctx, antialias: false, alpha: false, powerPreference: 'high-performance' });
      r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.setClearColor(mod.clear || 0x000000, 1);
      S.renderer = r;
      const want = Math.min(W.devicePixelRatio || 1, dprMax(lite));          // at 3x the pixels are fine enough that 2 samples smooth the edges
      const gl2 = r.capabilities.isWebGL2, msaa = !lite && gl2 ? Math.min(want > 2.2 ? 2 : 4, r.capabilities.maxSamples || 0) : 0;
      const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: msaa });
      S.composer = new EffectComposer(r, rt);
      S.built = mod.build({ THREE, H, renderer: r, lite, still, tag, glowTexture, scrub, safe, redraw: () => { if (S.still && S.composer && S.built) draw(S, S.t, 0); } }, data);
      S.composer.addPass(new RenderPass(S.built.scene, S.built.camera));
      const b = mod.bloom || {};
      S.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), (b.strength || 1) * (lite ? 0.85 : 1), b.radius ?? 0.6, b.threshold ?? 0.1);
      const ss = S.bloom.setSize.bind(S.bloom), k = lite ? 0.35 : 0.5;
      S.bloom.setSize = (w, h) => ss(Math.max(4, Math.round(w * k)), Math.max(4, Math.round(h * k)));
      if (b.strength !== 0) S.composer.addPass(S.bloom);      // strength 0 = no glow pass at all (gamma): it costs a sixth of a frame
      for (const p of S.built.passes || []) { S.composer.addPass(p); if (p.takeGlow && b.strength !== 0) p.takeGlow(S.bloom); }       // team-1225: a film scene's own grade (hubs/film.js)
    } catch (e) { W.HUB.error = String(e && e.message || e); fail('3D could not start on this phone'); W.HUB.ready = true; return; }

    orbitSetup(S, canvas, mod.orbit || {});
    if (S.built.picks) pickSetup(S);
    resize(S); addEventListener('resize', () => { resize(S); if (still) draw(S, S.t); });
    if (W.visualViewport) W.visualViewport.addEventListener('resize', () => resize(S));

    const t0 = performance.now();
    if (still) {
      S.t = mod.still || 8; draw(S, S.t, 0); W.HUB.ready = true; live(S); hint(false);
      if (DOC.fonts && DOC.fonts.ready) DOC.fonts.ready.then(() => draw(S, S.t, 0));
      return;
    }
    let last = 0;
    const frame = (now) => {
      if (S.dead) return false;
      if (held()) { last = 0; return; }                       // an intro film is over the page: nobody sees this frame
      const tt = Math.max(0, (now - t0) / 1000), dt = last ? Math.min(0.1, tt - last) : 1 / 60; last = tt;
      S.t = tt; draw(S, tt, dt);
      if (!W.HUB.ready && S.frames > 2) { W.HUB.ready = true; live(S); hint(true); }
    };
    S.stop = P() && P().raf ? P().raf(frame, { el: canvas, always: calm }) : (() => { let on = true; const f = (n) => { if (!on) return; if (frame(n) !== false) requestAnimationFrame(f); }; requestAnimationFrame(f); return () => { on = false; }; })();
  })();

  addEventListener('pagehide', () => dispose(S));
  addEventListener('pageshow', (e) => { if (e.persisted && S.dead) location.reload(); });
  return S;
}

function fail(msg) {
  DOC.body.classList.add('hub-nogl');
  const f = DOC.getElementById('hubFallback'); if (f) f.textContent = msg;
  const id = (location.pathname.match(/(\w+)\.html$/) || [])[1];
  DOC.body.classList.remove('hub-wait'); const f1 = DOC.querySelector('.hub-first'); if (f1) f1.remove();
  if (id) { const p = new Image(); p.className = 'hub-still'; p.alt = ''; p.onerror = () => p.remove(); p.src = 'poster-' + id + '.jpg'; DOC.body.prepend(p); }      // no 3D here: its still picture instead of a black screen
}
/* n2-looks-b 12-29: the hint speaks once, in the top line where the hub's subtitle sits (never on the picture), for five seconds or until the
   first touch; a hub he has opened before on this device keeps quiet. */
const HK = 'olympus.hubhint', seenHints = () => { try { return (localStorage.getItem(HK) || '').split(' '); } catch (e) { return []; } };
function hint(on) {
  const h = DOC.getElementById('hubHint'); if (!h || Q.has('poster')) return;
  const id = W.HUB && W.HUB.id, seen = seenHints(); if (on && seen.includes(id)) on = false;
  h.classList.toggle('is-on', on); h.classList.toggle('is-gone', !on); DOC.body.classList.toggle('hint-on', on);
  if (on) { try { localStorage.setItem(HK, seen.concat(id).join(' ').trim()); } catch (e) { /* private mode */ } setTimeout(() => hint(false), 5000); }
}
/* the first second: the hub's still picture stands dim in the free room until the 3D view draws, then the view fades in over it. No black flash */
function first(S, id) {
  const st = DOC.querySelector('.hub-stage'); if (!st || Q.has('poster') || Q.get('peek')) return;
  const p = S.still0 = new Image(); p.className = 'hub-first'; p.alt = ''; p.decoding = 'async'; p.onerror = () => p.remove(); p.src = 'poster-' + id + '.jpg'; st.prepend(p); DOC.body.classList.add('hub-wait');
}
function live(S) { DOC.body.classList.add('hub-live'); if (S.still0) setTimeout(() => { S.still0.remove(); S.still0 = null; }, 1200); }

function resize(S) {
  if (!S.renderer) return;
  const vv = W.visualViewport;
  S.w = Math.max(1, Math.round(vv ? vv.width : innerWidth)); S.h = Math.max(1, Math.round(innerHeight));
  S.dpr = Math.min(W.devicePixelRatio || 1, dprMax(S.lite), S.dprCap || 3);
  S.renderer.setPixelRatio(S.dpr); S.renderer.setSize(S.w, S.h, false);
  S.composer.setPixelRatio(S.dpr); S.composer.setSize(S.w, S.h);
  const cam = S.built.camera; cam.aspect = S.w / S.h;
  S.hb = null; S.view = room(S, true); aim(S);
  if (S.built.resize) S.built.resize(S.w, S.h, S.dpr);
}

/* team-1225: the part of the screen the sheet leaves free. The scene sits in the middle of it and glides when the sheet opens or closes.
   frame: { w, h } (world half sizes that must fit) from build() = the runtime also picks the distance; a scene with its own shift() keeps
   it, scaled by the sheet's real height. */
function room(S, measure) {
  if (measure || !S.rect) {
    const c = DOC.querySelector('.hub-card'), t = DOC.querySelector('.hub-top'), b = c && c.getBoundingClientRect(), wide = S.w >= 900;
    if (b && b.height) { const z = DOC.body.style; z.setProperty('--sheet-top', (S.w >= 900 ? S.h : b.top).toFixed(1) + 'px'); z.setProperty('--card-r', b.right.toFixed(1) + 'px'); }
    S.rect = { top: t ? t.getBoundingClientRect().bottom : 60, bottom: !wide && b && b.height ? b.top : S.h, left: wide && b ? b.right : 0 };
  }
  const R = S.rect, B = S.built, a = S.w / S.h;
  if (B.frame) {
    const top = R.top, fw = Math.max(80, S.w - R.left), fh = Math.max(120, R.bottom - top);
    return { x: -(R.left + fw / 2 - S.w / 2), y: S.h / 2 - (top + fh / 2), fw, fh };
  }
  if (R.sh == null) R.sh = B.shift ? B.shift(a) : 0;                    // asked once per measure, never per frame
  if (S.w < 900 && B.shift && DOC.body.classList.contains('sheet-open')) return { x: 0, y: S.h / 2 - (R.top + R.bottom) / 2 };   // open sheet: the scene sits in the strip above it
  return { x: 0, y: S.h * R.sh * (S.w < 900 ? H.clamp((S.h - R.bottom) / (S.h * 0.54), 0, 1.1) : 1) };
}
function aim(S) {
  const cam = S.built.camera, v = S.view;
  if (v.x || v.y) cam.setViewOffset(S.w, S.h, v.x, v.y, S.w, S.h); else cam.clearViewOffset();
  cam.updateProjectionMatrix();
}
function glide(S, dt) {
  const to = room(S), v = S.view; if (!v) return;
  const k = dt ? 1 - Math.exp(-dt * 7) : 1; let move = false;
  for (const p in to) { const d = to[p] - v[p]; if (Math.abs(d) > 0.4) { v[p] += d * k; move = true; } else v[p] = to[p]; }
  if (move) aim(S);
}

/* touch orbit: drag turns, pinch / wheel zooms, a flick keeps turning and slows down; the drift runs on top, slow */
function orbitSetup(S, el, o) {
  const O = S.orbit = { yaw: o.yaw || 0, pitch: o.pitch ?? 0.3, dist: o.dist || 10, vy: 0, vp: 0, minP: o.minPitch ?? 0.05, maxP: o.maxPitch ?? 1.3,
    minD: o.minDist || (o.dist || 10) * 0.55, maxD: o.maxDist || (o.dist || 10) * 1.6, drift: o.drift ?? 0.12, spin: o.spin || 0, down: new Map(), pinch: 0, touched: false };
  const pts = () => [...O.down.values()];
  el.addEventListener('pointerdown', (e) => { try { el.setPointerCapture(e.pointerId); } catch (x) { /* */ } O.down.set(e.pointerId, { x: e.clientX, y: e.clientY }); O.tap = O.down.size === 1 ? { x: e.clientX, y: e.clientY, t: performance.now(), id: e.pointerId } : null; O.vy = O.vp = 0; O.pinch = 0; if (!O.touched) { O.touched = true; hint(false); } });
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
  const up = (e) => {
    const tp = O.tap; O.tap = null;
    if (e.type === 'pointerup' && tp && tp.id === e.pointerId && O.down.size === 1 && performance.now() - tp.t < 450 && Math.hypot(e.clientX - tp.x, e.clientY - tp.y) < 9 && S.onTap) {
      O.vy = O.vp = 0; S.onTap(e.clientX, e.clientY);                // day-1219-hubplus: a short still touch is a tap (detail card), not a turn
    }
    O.down.delete(e.pointerId); O.pinch = 0;
  };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('lostpointercapture', up);
  el.addEventListener('wheel', (e) => { e.preventDefault(); O.dist = H.clamp(O.dist * (1 + H.clamp(e.deltaY, -60, 60) * 0.0015), O.minD, O.maxD); }, { passive: false });
}

/* the distance at which the scene's half sizes fill the free part of the screen */
function frameDist(S) {
  const f = S.built.frame, k = Math.tan(S.built.camera.fov * Math.PI / 360) * 2 / S.h, v = S.view;
  return Math.max(2 * f.w / (v.fw * k), 2 * f.h / (v.fh * k));
}

const _v = new THREE.Vector3();
function draw(S, t, dt) {
  const B = S.built, O = S.orbit, cam = B.camera;
  if (dt) {
    if (!O.down.size) { O.yaw += O.vy; O.pitch = H.clamp(O.pitch + O.vp, O.minP, O.maxP); O.vy *= 0.93; O.vp *= 0.9; }
    O.yaw += O.spin * dt;
  }
  glide(S, dt);
  const fit = B.frame ? frameDist(S) / (B.frame.dist0 || (B.frame.dist0 = O.dist)) : B.fit ? B.fit(cam.aspect) : 1;
  const yaw = O.yaw + Math.sin(t * 0.07) * O.drift, pitch = H.clamp(O.pitch + Math.sin(t * 0.05 + 1.3) * O.drift * 0.25, O.minP, O.maxP);
  const d = O.dist * fit, tg = B.target;
  cam.position.set(tg.x + d * Math.cos(pitch) * Math.sin(yaw), tg.y + d * Math.sin(pitch), tg.z + d * Math.cos(pitch) * Math.cos(yaw));
  if (d * 1.8 > cam.far) { cam.far = d * 2.4; cam.updateProjectionMatrix(); }      // an open sheet pulls the camera back: the scene must not fall behind its far limit (insiders went black)
  cam.lookAt(tg);
  B.update(t, dt || 0, cam);
  S.composer.render(dt || 0.016);
  S.frames++; W.HUB.frames = S.frames;
  if (B.tags) place(S, B.tags, cam, dt);
  if (S.sel) placeSel(S, cam);
  if (dt) tune(S, dt);
}

/* THE LABELS (n2-looks-b 12-29), one system for every hub. A label sits at its point; when that place is taken it steps to the other side or up
   and down in rows, a hairline leads back to the point it names; when no place is free the least important one waits. Important = g.key first,
   then the order the scene lists them. Nothing touches: 6 px between labels, 12 px to the screen edge, clear of the top line, the sheet and
   the round buttons. A label keeps its place while it is free (no flicker) and glides to a new one. */
const GAP = 6;
function measure(g) {                                                   // the chip's box from the tag's own corner (a centred tag has no width of its own)
  const e = g.el, c = e.firstElementChild, r = e.getBoundingClientRect(), q = c ? c.getBoundingClientRect() : r, own = r.width > 1 && q.left >= r.left - 1 && q.right <= r.right + 1, u = own ? r : q, z = r.width && e.offsetWidth ? r.width / e.offsetWidth : 1;
  g.w = e.offsetWidth || 0; g.h = e.offsetHeight || 20; g.Lbx = (u.left - r.left) / z; g.Lby = (u.top - r.top) / z; g.Lbw = u.width / z; g.Lbh = u.height / z || 20; g.Lmid = !own;
}
const clash = (a, b, m) => a.x < b.x + b.w + m && b.x < a.x + a.w + m && a.y < b.y + b.h + m && b.y < a.y + a.h + m;
function place(S, tags, cam, dt) {
  const R = S.rect || { top: 60, bottom: S.h, left: 0 }, L = R.left ? R.left + 16 : 12, now = performance.now(), on = [];
  tags.forEach((g, i) => {
    let vis = !g.hide;
    if (vis) {
      _v.copy(g.p).project(cam);
      vis = _v.z < 1 && Math.abs(_v.x) < 1.8 && Math.abs(_v.y) < 1.05;                             // a little off the side: held at the edge, like a price axis
      if (vis) { g.Lpx = (_v.x * 0.5 + 0.5) * S.w; g.Lpy = (-_v.y * 0.5 + 0.5) * S.h; vis = g.Lpy < R.bottom - 10 && g.Lpy > R.top - 4; }
    }
    if (vis) { if (g.w == null || g.Lbw == null) measure(g); on.push(g); g.Li = i; } else { if (g.on) { g.el.classList.remove('is-on'); g.on = false; } g.Lc = null; }
  });
  on.sort((a, b) => (b.key ? 1 : 0) - (a.key ? 1 : 0) || a.Li - b.Li);
  /* a phone with labels in a heap (three or more pairs would touch where they belong): the four most important stay, the rest answer a tap */
  if (S.w < 600 && dt && now - (S.crowdAt || 0) > 700) {
    S.crowdAt = now; let k = 0; const own = on.map((g) => ({ x: (g.el.classList.contains('is-r') ? g.Lpx - g.w + 3 : g.Lpx - 3) + g.Lbx, y: g.Lpy - 7 + g.Lby, w: g.Lbw, h: g.Lbh }));
    for (let i = 0; i < own.length; i++) for (let j = 0; j < i; j++) if (clash(own[i], own[j], 0)) k++;
    S.heap = k; S.most = on.length > 4 && k >= (S.most ? 2 : 3) && !DOC.querySelector('.fk-lab[aria-pressed="true"]') ? 4 : 0;
  } else if (S.w >= 600) S.most = 0;
  const keep = buttons(S).map((k) => ({ x: k.l, y: k.t, w: k.r - k.l, h: k.b - k.t })), done = []; let d = '';
  for (const k of [hintBox(S), askBox(S)]) if (k) keep.push({ x: k.l, y: k.t, w: k.r - k.l, h: k.b - k.t });
  for (const g of on) {
    const right = g.el.classList.contains('is-r'), hx = (right ? g.Lpx - g.w + 3 : g.Lpx - 3) + g.Lbx, hy = g.Lpy - 7 + g.Lby, w = g.Lbw, h = g.Lbh, fx = right ? g.Lpx - 3 : g.Lpx - w + 3, row = h + GAP;
    const spot = (c) => { const k = c >> 1, x = c & 1 ? (g.Lmid ? g.Lpx + (k & 1 ? -1 : 1) * (w / 2 + 14) - w / 2 : fx) : hx, y = hy + (k ? (k & 1 ? -1 : 1) * Math.ceil(k / 2) * row : 0);
      return { x: H.clamp(x, L, S.w - w - 12), y: H.clamp(y, R.top + 2, R.bottom - h - 8), w, h }; };
    const free = (q, m) => !done.some((o) => clash(q, o, m)) && !keep.some((o) => clash(q, o, 2));
    const m = g.under ? GAP + 6 : GAP; let c = g.Lc, q = c == null ? null : spot(c);
    if (q && !free(q, GAP - 3)) q = null;
    if (q && c && now - g.LcAt > 1500) { const p = spot(0); g.LcAt = now; if (free(p, GAP + 4)) { q = p; c = 0; } }
    if (S.most && done.length >= S.most) q = null; else for (let k = 0; !q && k < 12; k++) { const p = spot(k); if (free(p, m)) { q = p; c = k; g.LcAt = now; } }
    const under = !q;
    if (q) {
      g.Lc = c; done.push(q);
      const ox = q.x - hx, oy = q.y - hy, k = dt && g.on && !g.under ? 1 - Math.exp(-dt * 9) : 1; g.Lox = (g.Lox || 0) + (ox - (g.Lox || 0)) * k; g.Loy = (g.Loy || 0) + (oy - (g.Loy || 0)) * k;
      const bx = hx + g.Lox, by = hy + g.Loy; g.el.style.transform = 'translate3d(' + (bx - g.Lbx).toFixed(1) + 'px,' + (by - g.Lby).toFixed(1) + 'px,0)';
      const nx = H.clamp(g.Lpx, bx, bx + w), ny = H.clamp(g.Lpy, by, by + h);
      if (c > 1 && Math.hypot(nx - g.Lpx, ny - g.Lpy) > 7) d += 'M' + g.Lpx.toFixed(1) + ' ' + g.Lpy.toFixed(1) + 'L' + nx.toFixed(1) + ' ' + ny.toFixed(1) + 'M' + (g.Lpx - 1.5).toFixed(1) + ' ' + g.Lpy.toFixed(1) + 'h3';
    } else g.Lc = null;
    if (!g.on) { g.el.classList.add('is-on'); g.on = true; }
    if (under !== !!g.under) { g.el.classList.toggle('is-under', under); g.under = under; }
  }
  if (d !== S.leadD) {
    if (!S.lead) { const b = DOC.getElementById('hubTags'); if (!b) return; const s = DOC.createElement('div'); s.className = 'hub-leads'; s.innerHTML = '<svg aria-hidden="true"><path fill="none"/></svg>'; b.prepend(s); S.lead = s.querySelector('path'); }
    S.leadD = d; S.lead.setAttribute('d', d);
  }
}
/* the JARVIS button's box while it shows (it settles by itself, so it is measured again twice a second): a label half under it waits */
function askBox(S) {
  const now = performance.now(); if (S.jb && now - S.jb.at < 500) return S.jb.on ? S.jb : null;
  const J = W.JARVIS_ANY, b = J && J.root && J.root.querySelector('.b'), r = b && b.getBoundingClientRect(), on = !!(r && r.width && !J.root.host.hasAttribute('data-away'));
  S.jb = { at: now, on, l: on ? r.left : 0, r: on ? r.right : 0, t: on ? r.top : 0, b: on ? r.bottom : 0 };
  return on ? S.jb : null;
}
/* the buttons that float over the scene on a phone, measured at most twice a second (they follow the card's top edge) */
function buttons(S) {
  const now = performance.now(); if (S.bt && now - S.bt.t < 500) return S.bt.r;
  const out = [], any = DOC.getElementById('jarvis-any'), root = W.JARVIS_ANY && W.JARVIS_ANY.root, sheet = DOC.querySelector('.hub-sheet');
  const add = (e) => { if (!e || !e.getBoundingClientRect) return; const r = e.getBoundingClientRect(); if (r.width > 20 && r.width < 220 && r.height > 20 && r.height < 90 && getComputedStyle(e).visibility !== 'hidden') out.push({ l: r.left - 2, r: r.right + 2, t: r.top - 2, b: r.bottom + 2 }); };
  const deep = any && any.shadowRoot || (root && root.querySelector ? root : null); if (deep) deep.querySelectorAll('button').forEach(add); else add(any);
  if (sheet) for (const e of sheet.children) if (e.tagName === 'BUTTON') add(e);
  S.bt = { t: now, r: out }; return out;
}
/* the hint's box (6 px margin) while it is showing, else null; measured once per layout */
function hintBox(S) {
  const h = DOC.getElementById('hubHint');
  if (!h || !h.classList.contains('is-on') || DOC.body.classList.contains('hub-nogl')) return null;
  if (!S.hb || S.hb.w !== S.w || S.hb.hs !== DOC.body.classList.contains('has-scout')) {
    const r = h.getBoundingClientRect();
    S.hb = { w: S.w, hs: DOC.body.classList.contains('has-scout'), l: r.left - 6, r: r.right + 6, t: r.top - 6, b: r.bottom + 6 };
  }
  return S.hb.r > S.hb.l + 12 ? S.hb : null;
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

/* ------------------------------------------------------------------------------------------------ day-1219-hubplus (additive)
 * The owner, 12-19: "Lock in with all of the data ports ... get more data hubs and the ones we currently have made stronger."
 * A scene module MAY now also export:
 *   one(data) -> string          'Today in one line': a plain-words takeaway computed from the hub's own data (shown under the title)
 *   scout: { match, prefer, kind } the newest Scout lesson for this hub (nq/hubs/crawler.json memory; RegExp on src + text); tap -> scout.html
 * and build() MAY return:
 *   picks: [{ p | at(), title, rows: [[k, v]], note, color }] or a function returning them: a tap near one opens its detail card
 *   onPick(item | null)           the scene's own highlight for the picked thing
 * ctx also carries scrub({ label, n, value, fmt, on }) (a time slider in the sheet) and safe(text) (null when a text may not be shown). */

const BAD = /\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|…/i;
const BOTS = /\b(LIT|ATLAS|Zlarior|Rapid|EMA)\b/;   // the hidden bot is never named here: the public build already scrubs it from the data
/** a text the hubs may show: null when it carries an account word, a '$' amount or a bot name (the hubs never show those) */
export function safe(s) { s = String(s == null ? '' : s).trim(); return !s || BAD.test(s) || BOTS.test(s) ? null : s; }

function card() { return DOC.querySelector('.hub-card'); }
function afterRow(el) { const c = card(); if (!c) return; const row = c.querySelector('.hub-row'); if (row && row.nextSibling) c.insertBefore(el, row.nextSibling); else c.appendChild(el); }

/** 'Today in one line' under the hub's title */
export function oneLine(text) {
  const t = safe(text); if (!t) return '';
  let el = DOC.querySelector('.hub-one');
  if (!el) { el = DOC.createElement('p'); el.className = 'hub-one'; afterRow(el); }
  el.innerHTML = '<b></b> '; el.firstChild.textContent = (W.HUB && W.HUB.oneK) || 'Today'; el.appendChild(DOC.createTextNode(t));
  DOC.body.classList.add('has-one');                       // on a phone the 'how to read' caption folds to 2 lines; a tap opens it
  const cap = DOC.querySelector('.hub-card .hub-cap');
  if (cap && !cap.dataset.fold) { cap.dataset.fold = '1'; cap.addEventListener('click', () => cap.classList.toggle('is-open')); }
  if (W.HUB) W.HUB.one = t;
  return t;
}

/** team-1225, the folded sheet (a phone): More / Less in the middle of the hub arrows; calm.css hides the rest while it is closed */
function fold(S) {
  const c = card(), nav = c && c.querySelector('.hub-nav'); if (!nav || c.querySelector('.hub-more')) return;
  const b = DOC.createElement('button'); b.type = 'button'; b.className = 'hub-more'; b.setAttribute('aria-expanded', 'false');
  b.innerHTML = '<span>More</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>';
  nav.insertBefore(b, nav.lastElementChild); DOC.body.classList.add('has-fold');
  const kick = c.querySelector('.hub-kick'), one = c.querySelector('.hub-one') || c.querySelector('.hub-row');
  if (kick && one && W.matchMedia('(max-width: 899px)').matches) one.after(kick);       // the source line opens under the sentence: the title never jumps
  let an = null; pull(S, c, b);
  b.addEventListener('click', () => {
    const h0 = c.offsetHeight, on = !c.classList.contains('is-open');
    if (an) an.cancel();
    c.classList.toggle('is-open', on); c.scrollTop = 0; DOC.body.classList.toggle('sheet-open', on);
    b.setAttribute('aria-expanded', String(on)); b.firstChild.textContent = on ? 'Less' : 'More';
    const h1 = c.offsetHeight;
    const d = DOC.querySelector('.hub-detail'); if (on && d && !d.hidden) { const x = d.querySelector('.hub-detail-x'); if (x) x.click(); }
    if (c.animate && !reduced() && h0 !== h1) { an = c.animate([{ height: h0 + 'px' }, { height: h1 + 'px' }], { duration: 280, easing: 'cubic-bezier(.2,.8,.2,1)' }); }
    if (S.still && S.composer) { S.rect = null; draw(S, S.t, 0); }
  });
  /* the 3D view re-centres in whatever room the sheet leaves (also when a line wraps or a list opens); never measured inside a frame */
  /* the round JARVIS button follows the card's top edge (12-26): it loads late and only looks when told */
  let jt = 0; const orb = () => { clearTimeout(jt); jt = setTimeout(() => { if (W.JARVIS_ANY && W.JARVIS_ANY.place) W.JARVIS_ANY.place(); }, 340); };
  if (W.ResizeObserver) new ResizeObserver(() => { if (W.JARVIS_ANY && W.JARVIS_ANY.card) W.JARVIS_ANY.card(c); else orb(); }).observe(c);
  let looks = 0; const wait = setInterval(() => { if ((W.JARVIS_ANY && W.JARVIS_ANY.place && W.HUB && W.HUB.ready) || ++looks > 40) { clearInterval(wait); orb(); setTimeout(orb, 1200); } }, 400);
  if (W.ResizeObserver) new ResizeObserver(() => { if (S.built && S.renderer) { room(S, true); if (S.still) draw(S, S.t, 0); } }).observe(c);
}

/* the sheet under a finger: up opens it, down closes it (from its top), sideways goes to the hub before or after; the picture leans along */
function pull(S, c, b) {
  let a = null; const pic = () => [DOC.querySelector('.hub-stage'), DOC.getElementById('hubTags')], lean = (x) => pic().forEach((e) => { if (e) { e.style.transition = x == null ? 'transform .28s cubic-bezier(.2,.8,.2,1)' : 'none'; e.style.transform = x ? 'translate3d(' + x.toFixed(1) + 'px,0,0)' : ''; } });
  const own = (e) => { for (let n = e; n && n !== c; n = n.parentElement) { if (/^(INPUT|CANVAS|SVG|TEXTAREA|SELECT)$/i.test(n.tagName) && !n.closest('a,button')) return true; if (n.scrollWidth > n.clientWidth + 2 && /auto|scroll/.test(getComputedStyle(n).overflowX)) return true; } return false; };
  c.addEventListener('touchstart', (e) => { const t = e.touches[0]; a = e.touches.length === 1 && !own(e.target) && S.w < 900 ? { x: t.clientX, y: t.clientY, top: c.scrollTop, t: performance.now(), k: '' } : null; }, { passive: true });
  c.addEventListener('touchmove', (e) => {
    if (!a) return; const t = e.touches[0], dx = t.clientX - a.x, dy = t.clientY - a.y; if (!a.k && Math.hypot(dx, dy) > 10) a.k = Math.abs(dx) > Math.abs(dy) * 1.4 ? 'x' : 'y'; a.dx = dx; a.dy = dy;
    if (a.k === 'x' && !reduced()) lean(dx * 0.22);
  }, { passive: true });
  const up = (e) => {
    const s = a; a = null; if (!s || !s.k) return; const open = c.classList.contains('is-open');
    if (s.k === 'x') { const l = c.querySelectorAll('.hub-nav a'), go = e.type === 'touchend' && Math.abs(s.dx) > 64 && c.querySelector('.hub-nav').dataset.rail ? l[s.dx < 0 ? l.length - 1 : 0] : null; if (go) go.click(); else lean(null); return; }
    if (e.type !== 'touchend') return; if (!open && s.dy < -36) b.click(); else if (open && s.dy > 56 && s.top <= 0 && c.scrollTop <= 0) b.click();
  };
  c.addEventListener('touchend', up); c.addEventListener('touchcancel', up); addEventListener('pageshow', () => lean(0));
}

/** pick the newest fitting lesson from the Scout's memory (crawler.json); null when none fits or none may be shown */
export function scoutPick(mem, o) {
  const ok = (m) => m && safe(m.t) && (!o.kind || m.k === o.kind) && (!o.match || o.match.test((m.src || '') + ' ' + m.t));
  const rows = (mem || []).map((m, i) => ({ m, i })).filter((x) => ok(x.m));
  if (!rows.length) return null;
  const score = (x) => (o.prefer && o.prefer.test(x.m.t) ? 1 : 0);
  rows.sort((a, b) => String(b.m.d || '').localeCompare(String(a.m.d || '')) || score(b) - score(a) || String(b.m.first || '').localeCompare(String(a.m.first || '')) || a.i - b.i);
  return rows[0].m;
}

/** the 'Scout found' strip: the newest lesson the crawler learned that belongs to this hub; tap = the crawler (hub 08) */
export async function scoutStrip(o) {
  const cr = await maybe('../../nq/hubs/crawler.json');
  const m = cr && scoutPick(cr.memory, o || {});
  if (!m) return null;
  const a = DOC.createElement('a');
  a.className = 'hub-scout'; a.href = 'scout.html';
  const src = safe(m.src) || 'Scout', when = H.md(m.d) || '';
  a.setAttribute('aria-label', 'Scout found, ' + src + ': ' + m.t + '. Open the Scout');
  a.innerHTML = '<span class="hub-scout-k"><i aria-hidden="true"></i>Scout found · <b></b><em></em></span><span class="hub-scout-t"></span>';
  a.querySelector('b').textContent = src; a.querySelector('em').textContent = when ? ' · ' + when : '';
  a.querySelector('.hub-scout-t').textContent = m.t;
  const c = card(), nav = c && c.querySelector('.hub-nav');
  if (nav) c.insertBefore(a, nav); else DOC.body.appendChild(a);    // inside the sheet, under More (n2-looks-b: on a computer too, never over the picture)
  DOC.body.classList.add('has-scout');
  if (W.HUB) W.HUB.scout = { id: m.id, src: m.src, t: m.t, d: m.d };
  return m;
}

/** a time slider in the sheet: on(i) runs on every move; value(i) / auto() from the scene */
export function scrub(o) {
  const c = card(); if (!c) return null;
  const n = Math.max(2, o.n | 0), box = DOC.createElement('div');
  box.className = 'hub-scrub';
  box.innerHTML = '<button type="button" class="hub-scrub-b" aria-label="Play"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z" fill="currentColor"/></svg></button>'
    + '<label><span class="hub-scrub-k"></span><input type="range" min="0" step="1"></label><output></output>';
  box.querySelector('.hub-scrub-k').textContent = o.label || 'Scrub';
  const inp = box.querySelector('input'), out = box.querySelector('output'), btn = box.querySelector('button');
  inp.max = String(n - 1); inp.value = String(o.value == null ? n - 1 : o.value); inp.setAttribute('aria-label', o.label || 'Scrub');
  const st = { held: false, i: +inp.value };
  const show = (i) => { out.textContent = o.fmt ? o.fmt(i) : String(i); };
  /* the round button (team-1225): one honest toggle, pause icon while something moves, play icon while it rests. Three kinds: a loop that runs from the
     start (the terrain), a replay the scene runs once (the liquidity map), a walk over days to today that runs here in 6 s. Reduced motion: no button, the slider does it. */
  const last = o.value == null || +o.value === n - 1, walks = o.walk == null ? /^Walk/.test(o.label || '') : !!o.walk; let loops = !walks && !last;
  let raf = 0; st.run = loops;
  const setBtn = () => {
    box.classList.toggle('is-held', st.held); btn.setAttribute('aria-label', st.run ? 'Pause' : 'Play');
    btn.querySelector('path').setAttribute('d', st.run ? 'M7 5h4v14H7zM13 5h4v14h-4z' : 'M8 5v14l11-7z');
  };
  const halt = () => { if (raf) cancelAnimationFrame(raf); raf = 0; st.run = false; };
  const walk = () => {
    const a = st.i >= n - 1 ? 0 : st.i, ms = Math.max(400, 6000 * (n - 1 - a) / (n - 1)); let t0 = 0;
    const step = (t) => {
      if (!t0) t0 = t;
      const k = Math.min(1, (t - t0) / ms), i = Math.round(a + (n - 1 - a) * k);
      if (i !== st.i || !k) { st.i = i; inp.value = String(i); show(i); if (o.on) o.on(i, true); }
      if (k < 1) raf = requestAnimationFrame(step); else { halt(); st.held = false; setBtn(); if (o.on) o.on(st.i, false); }
    };
    raf = requestAnimationFrame(step);
  };
  inp.addEventListener('input', () => { halt(); st.held = true; st.i = +inp.value; show(st.i); setBtn(); if (o.on) o.on(st.i, true); });
  btn.addEventListener('click', () => {
    if (st.run) { halt(); st.held = true; setBtn(); if (o.on) o.on(st.i, true); return; }
    st.run = true; st.held = walks; setBtn();
    if (walks) walk(); else if (o.on) o.on(st.i, false);
  });
  try { btn.hidden = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* shown */ }
  const stats = c.querySelector('.hub-stats'); const at = stats || c.querySelector('.dc-box') || c.querySelector('.hub-nav');
  const one = c.querySelector('.hub-one'); if (one && one.parentNode === c) one.after(box); else if (at && at.parentNode === c) c.insertBefore(box, at); else c.appendChild(box);      // never under the bar with the hub arrows
  show(st.i); setBtn();
  return {
    get held() { return st.held; },
    get i() { return st.i; },
    value(i) { i = H.clamp(Math.round(i), 0, n - 1); if (!walks && !st.run && !st.held && i < n - 1) { loops = st.run = true; setBtn(); }      // the scene moves it by itself: a loop
      if (!walks && !loops && st.run && i === n - 1) { st.run = false; setBtn(); } if (i !== st.i) { st.i = i; inp.value = String(i); show(i); } },
  };
}

/* the detail card: a tap near a picked thing opens it; a tap on empty space, the x or Escape closes it */
function pickSetup(S) {
  const box = DOC.createElement('div'); box.className = 'hub-detail'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-live', 'polite'); box.hidden = true;
  DOC.body.appendChild(box);
  const ring = DOC.createElement('div'); ring.className = 'hub-sel'; ring.setAttribute('aria-hidden', 'true');
  const tags = DOC.getElementById('hubTags'); (tags || DOC.body).appendChild(ring);
  const close = () => { box.hidden = true; ring.classList.remove('is-on'); if (S.sel && S.built.onPick) S.built.onPick(null); S.sel = null; if (S.still) draw(S, S.t, 0); };
  const open = (it) => {
    S.sel = it; box.hidden = false; box.style.setProperty('--d-c', it.color || 'var(--hub-acc)');
    box.innerHTML = '<button type="button" class="hub-detail-x" aria-label="Close"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button><p class="hub-detail-k"></p><h2></h2><dl></dl><p class="hub-detail-n"></p>';
    box.querySelector('.hub-detail-k').textContent = it.kick || 'Detail';
    box.querySelector('h2').textContent = safe(it.title) || 'Detail';
    const dl = box.querySelector('dl');
    for (const [k, v] of it.rows || []) { const sv = safe(v); if (!sv) continue; const dt = DOC.createElement('dt'), dd = DOC.createElement('dd'); dt.textContent = k; dd.textContent = sv; dl.append(dt, dd); }
    const nt = safe(it.note); box.querySelector('.hub-detail-n').textContent = nt || ''; box.querySelector('.hub-detail-n').hidden = !nt;
    box.querySelector('.hub-detail-x').addEventListener('click', close);
    if (S.built.onPick) S.built.onPick(it);
    if (W.HUB) W.HUB.picked = it.title;
    if (S.still) draw(S, S.t, 0);
  };
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && !box.hidden) close(); });
  S.onTap = (x, y) => {
    const it = nearest(S, x, y, 34);
    if (it) open(it); else close();
  };
  if (W.HUB) W.HUB.tapAt = (x, y) => S.onTap(x, y);
  if (W.HUB) W.HUB.pickables = () => { const cam = S.built.camera, out = []; for (const it of list(S)) { const p = at(it); _v.copy(p).project(cam); if (_v.z < 1 && Math.abs(_v.x) < 1 && Math.abs(_v.y) < 1) out.push([(_v.x * 0.5 + 0.5) * S.w, (-_v.y * 0.5 + 0.5) * S.h]); } return out; };
}
const list = (S) => (typeof S.built.picks === 'function' ? S.built.picks() : S.built.picks) || [];
const at = (it) => (it.at ? it.at() : it.p);
function nearest(S, x, y, maxPx) {
  const cam = S.built.camera; let best = null, bd = maxPx * maxPx;
  for (const it of list(S)) {
    _v.copy(at(it)).project(cam); if (_v.z >= 1) continue;
    const sx = (_v.x * 0.5 + 0.5) * S.w, sy = (-_v.y * 0.5 + 0.5) * S.h, d = (sx - x) * (sx - x) + (sy - y) * (sy - y);
    if (d < bd) { bd = d; best = it; }
  }
  return best;
}
function placeSel(S, cam) {
  const ring = DOC.querySelector('.hub-sel'); if (!ring) return;
  _v.copy(at(S.sel)).project(cam);
  const vis = _v.z < 1 && Math.abs(_v.x) < 1.05 && Math.abs(_v.y) < 1.05;
  ring.classList.toggle('is-on', vis);
  if (vis) { ring.style.setProperty('--d-c', S.sel.color || 'var(--hub-acc)'); ring.style.transform = 'translate3d(' + ((_v.x * 0.5 + 0.5) * S.w).toFixed(1) + 'px,' + ((-_v.y * 0.5 + 0.5) * S.h).toFixed(1) + 'px,0)'; }
}

/* smoother: after the opening, if frames run slow (under ~40 fps) the pixel ratio steps down (3 -> 2.65 -> 2.3, 2 -> 1.65 -> 1.3), at most twice */
function tune(S, dt) {
  if (S.t < 4 || (S.tuned || 0) >= 2 || Q.has('poster')) return;      // the poster render (tools/hubs/hub_posters.py) keeps full sharpness
  S.acc = (S.acc || 0) + dt; S.nf = (S.nf || 0) + 1;
  if (S.nf < 90) return;
  const avg = S.acc / S.nf; S.acc = 0; S.nf = 0;
  if (avg > 0.025 && S.dpr > 1.3) { S.dprCap = Math.max(1.3, S.dpr - 0.35); S.tuned = (S.tuned || 0) + 1; resize(S); }
  else S.tuned = 2;
}
