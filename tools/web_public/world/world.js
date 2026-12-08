// OLYMPUS HQ (day-olyworld 2026-12-07, owner: "an enormous futuristic financial civilization"): the night metropolis that is the Gateway
// into everything. city.js builds it, post.js finishes it (full tier), worlddata.js is the only source of numbers.
//   full: the whole city, bloom, the cinematic fly-in (~4 s, once per New York day, Skip / a tap ends it), drag to orbit, pinch to zoom,
//         a slow drift when left alone; tap a landmark (or its tag) -> the camera glides in -> a portal of light -> its page.
//   lite: 42% of the towers, no bloom, 30 fps, a fixed camera with a little parallax under the finger.
//   off (reduced motion, effects off, no WebGL): a still poster painted once + the list of places.
// The governor is window.OlyPerf (olympus/perf.js: tier, ONE shared loop that sleeps while hidden, dpr cap, the 2-WebGL-context guard);
// a tiny stand-in keeps the page working where perf.js is not loaded. No requestAnimationFrame of its own; no storage but the intro day.
import * as THREE from '../jarvis/three.module.min.js';
import { buildCity, LANDMARKS } from './city.js?v=1';
import { makePost } from './post.js?v=1';
import { model, load, PLACES, MORE } from './worlddata.js?v=2';
import { paintPoster } from './poster.js?v=1';

const d = document, w = window, root = d.documentElement, $ = (id) => d.getElementById(id);
const Q = new URLSearchParams(w.location.search || '');
const DEMO = Q.get('demo') === '1';

// ------------------------------------------------------------------------------------------------ the governor (or a stand-in)
const Perf = w.OlyPerf || (function () {
  const subs = [], loop = [];
  let running = false;
  const reduced = (() => { try { return w.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })();
  const forced = (/[?&]oly-tier=(full|lite|off)\b/.exec(w.location.search || '') || [])[1];
  const tier = forced || (reduced ? 'off' : 'full');
  const hidden = () => d.hidden === true || d.visibilityState === 'hidden';
  function tick(t) { running = false; if (hidden()) return; const L = loop.slice(); for (const s of L) { if (s.gap && s.last && t - s.last < s.gap - 2) continue; const dt = s.last ? t - s.last : 16.7; s.last = t; try { if (s.fn(t, dt) === false) s.stop(); } catch (e) { s.stop(); } } if (loop.length) { running = true; w.requestAnimationFrame(tick); } }
  function wake() { if (!running && loop.length && !hidden()) { running = true; w.requestAnimationFrame(tick); } }
  d.addEventListener('visibilitychange', wake);
  return {
    tier, why: forced ? 'forced' : reduced ? 'reduced-motion' : '', stand_in: true,
    on(fn, now) { subs.push(fn); if (now) fn(tier, ''); return () => {}; },
    raf(fn, o) { const s = { fn, gap: o && o.fps ? 1000 / o.fps : 0, last: 0 }; s.stop = () => { const i = loop.indexOf(s); if (i >= 0) loop.splice(i, 1); }; loop.push(s); wake(); return s.stop; },
    dpr() { return Math.min(w.devicePixelRatio || 1, tier === 'full' ? 2 : tier === 'lite' ? 1.25 : 1); },
    gl(c, a) { try { return c.getContext('webgl2', a) || c.getContext('webgl', a); } catch (e) { return null; } },
    fps() { return 0; }, hidden, stats() { return { tier, stand_in: true }; },
  };
})();

// ------------------------------------------------------------------------------------------------ state
const S = {
  tier: Perf.tier, mode: '', M: null, src: null, busy: false, intro: null, dataAt: 0,
  rig: { tx: 0, ty: 40, tz: -430, yaw: 0.32, pitch: 0.78, dist: 1150 }, vel: { yaw: 0, pitch: 0 }, par: { x: 0, y: 0 }, lastInput: 0,
  frames: 0, firstFrameMs: null, frameCost: [], stop: null, t0: 0,
};
const HOME_RIG = { tx: 0, ty: 40, tz: -430, yaw: 0.32, pitch: 0.78, dist: 1150 };
const API = w.OlyWorld = w.OlyWorld || {};
Object.assign(API, { state: S, places: PLACES, version: 'w1' });

let renderer = null, scene = null, camera = null, city = null, post = null, ray = null, canvas = $('wdCanvas');

// ------------------------------------------------------------------------------------------------ helpers
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const easeOut = (x) => 1 - Math.pow(1 - x, 3);
function etDay() { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()); } catch (e) { return new Date().toISOString().slice(0, 10); } }
function lsGet(k) { try { return w.localStorage.getItem(k); } catch (e) { return null; } }
function lsSet(k, v) { try { w.localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
function el(tag, cls, text) { const e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function placeOf(id) { return PLACES.find((p) => p.id === id); }

// ------------------------------------------------------------------------------------------------ tags + list (DOM, filled from the model)
const TAGS = {};
function buildTags() {
  const box = $('wdTags'); box.textContent = '';
  PLACES.forEach((p) => {
    const b = el('button', 'wd-tag'); b.type = 'button'; b.setAttribute('data-place', p.id);
    const n = el('span', 'wd-tag-n'); n.append(p.name + ' '); n.appendChild(el('em', '', '· ' + p.job));
    const v = el('b', 'wd-tag-v', '…'), s = el('span', 'wd-tag-s', 'reading');
    b.append(n, v, s);
    b.addEventListener('click', (e) => { e.stopPropagation(); go(p.id); });
    box.appendChild(b);
    TAGS[p.id] = { b, v, s, w: 120, h: 60, x: -999, y: -999 };
  });
}
function fillTags(M) {
  PLACES.forEach((p) => {
    const T = TAGS[p.id], m = (M && M.places[p.id]) || { wait: true, s: 'waiting for data' };
    if (!T) return;
    T.v.textContent = m.wait ? 'waiting for data' : m.v;
    T.s.textContent = m.wait ? (m.s && m.s !== 'waiting for data' ? m.s : 'calm until the numbers come') : m.s;
    if (m.tone) T.v.setAttribute('data-tone', m.tone); else T.v.removeAttribute('data-tone');
    T.b.setAttribute('data-wait', m.wait ? '1' : '0');
    T.b.setAttribute('aria-label', p.name + ', ' + p.job + ': ' + (m.wait ? 'waiting for data' : m.v + ' ' + m.s) + '. ' + (p.id === 'gateway' ? 'Opens the list of every place.' : 'Opens ' + p.what + '.'));
    T.w = T.b.offsetWidth || 120; T.h = T.b.offsetHeight || 60;
  });
  measureBand();
}
function buildList() {
  const ul = $('wdPlaces'), more = $('wdMore'); ul.textContent = ''; more.textContent = '';
  PLACES.forEach((p) => {
    if (p.id === 'gateway') return;
    const li = el('li'), a = el('a'); a.href = p.href; a.setAttribute('data-place', p.id);
    const n = el('span', 'wd-pl-n'); n.appendChild(el('em', '', p.name)); n.append(p.job);
    const v = el('span', 'wd-pl-v', '…'); v.id = 'wdPl-' + p.id;
    a.append(n, v, el('span', 'wd-pl-j', p.what));
    a.addEventListener('click', (e) => { if (S.mode === 'scene' && !e.metaKey && !e.ctrlKey) { e.preventDefault(); closeList(); go(p.id); } });
    li.appendChild(a); ul.appendChild(li);
  });
  MORE.forEach((p) => { const li = el('li'), a = el('a'); a.href = p.href; const n = el('span', 'wd-pl-n', p.name); a.append(n, el('span', 'wd-pl-j', p.job)); li.appendChild(a); more.appendChild(li); });
}
function fillList(M) {
  PLACES.forEach((p) => {
    const v = $('wdPl-' + p.id); if (!v) return;
    const m = (M && M.places[p.id]) || { wait: true };
    v.textContent = m.wait ? 'waiting for data' : m.v;
    if (!m.wait) { const sm = el('small', '', m.s); v.appendChild(sm); }
    v.setAttribute('data-wait', m.wait ? '1' : '0');
    if (m.tone) v.setAttribute('data-tone', m.tone); else v.removeAttribute('data-tone');
  });
  $('wdNote').textContent = DEMO ? 'SAMPLE numbers (?demo=1): not the real accounts.' : 'Numbers: the PC’s last report and the site’s research files. Nothing here places an order.';
}
function openList() { const L = $('wdList'); L.hidden = false; $('wdPlacesBtn').setAttribute('aria-expanded', 'true'); }
function closeList() { if (S.mode === 'poster') return; $('wdList').hidden = true; $('wdPlacesBtn').setAttribute('aria-expanded', 'false'); }

function applyModel(M) {
  S.M = M; API.model = M;
  const st = $('wdStatus');
  st.textContent = (DEMO ? 'SAMPLE · ' : '') + M.status;
  const lv = M.bots.level; st.setAttribute('data-tone', lv === 'trade' || lv === 'scan' || lv === 'idle' ? 'up' : lv === 'quiet' ? 'warn' : lv === 'unknown' ? '' : 'down');
  fillTags(M); fillList(M);
  if (city) { city.setActivity(M.activity); PLACES.forEach((p) => city.setPlace(p.id, M.places[p.id])); }
  root.setAttribute('data-wd-data', M.has ? 'ready' : 'waiting');
}
async function refresh() {
  try {
    const src = await load({ demo: DEMO });
    S.src = src; S.dataAt = Date.now();
    applyModel(model({ home: src.home, hub: src.hub, now: src.now }));
  } catch (e) { applyModel(model({})); }
}

// ------------------------------------------------------------------------------------------------ the scene
function rigToCamera(r, par) {
  const yaw = r.yaw + (par ? par.x : 0), pitch = clamp(r.pitch + (par ? par.y : 0), 0.08, 1.45);
  const cp = Math.cos(pitch);
  camera.position.set(r.tx + r.dist * Math.sin(yaw) * cp, r.ty + r.dist * Math.sin(pitch), r.tz + r.dist * Math.cos(yaw) * cp);
  camera.lookAt(r.tx, r.ty, r.tz);
}
function size() {
  if (!renderer) return;
  const W = w.innerWidth, H = w.innerHeight, dpr = Perf.dpr();
  renderer.setPixelRatio(dpr); renderer.setSize(W, H, false);
  camera.aspect = W / H; camera.fov = W < H ? 64 : 50; camera.updateProjectionMatrix();
  if (post) post.setSize(Math.round(W * dpr), Math.round(H * dpr));
  if (city) city.shared.uPx.value = dpr * Math.min(1.4, H / 800);
  measureBand();
}
// the band the tags may use: under the top bar, above the bottom hint (safe areas included). Read on resize / data, never per frame.
function measureBand() {
  const H = w.innerHeight, hud = $('wdHud'), leg = $('wdLegend');
  const top = hud ? hud.getBoundingClientRect().bottom : 60, bot = leg && leg.offsetParent !== null ? leg.getBoundingClientRect().top : H - 30;
  S.band = { top: Math.round(top + 6), bottom: Math.round(Math.min(H, bot) - 6) };
}
function startScene() {
  const lite = S.tier === 'lite';
  const ctx = Perf.gl(canvas, { antialias: false, alpha: false, depth: true, stencil: false, powerPreference: 'high-performance', premultipliedAlpha: true, preserveDrawingBuffer: false });
  if (!ctx) return false;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, context: ctx, antialias: false });
  } catch (e) { return false; }
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.setClearColor(0x03050a, 1);
  renderer.info.autoReset = false;
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(60, 1, 6, 14000);
  city = buildCity(scene, { lite });
  post = makePost(renderer, { samples: renderer.capabilities.isWebGL2 ? 4 : 0 });
  post.bloom = !lite;
  ray = new THREE.Raycaster();
  size();
  rigToCamera(S.rig);
  S.mode = 'scene';
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); stopLoop(); poster('context lost'); });
  return true;
}
function stopLoop() { if (S.stop) { S.stop(); S.stop = null; } }
function startLoop() {
  stopLoop(); S.lastTms = 0; S.slow = 0;
  S.stop = Perf.raf(frame, { el: canvas, fps: S.tier === 'lite' ? 30 : 60 });
}
let lastT = 0;
function frame(tms, dtms) {
  if (S.mode !== 'scene') return false;
  const c0 = performance.now();
  const t = tms / 1000, dt = Math.min(0.1, (dtms || 16.7) / 1000);
  if (!S.t0) S.t0 = t;
  const T = t - S.t0;
  // camera: the intro, a glide, the finger's inertia, the slow drift
  if (S.intro) stepIntro(dt);
  else if (S.glide) stepGlide(dt);
  else {
    if (S.tier === 'full') {
      S.rig.yaw += S.vel.yaw * dt; S.rig.pitch = clamp(S.rig.pitch + S.vel.pitch * dt, 0.18, 1.32);
      const k = Math.pow(0.04, dt); S.vel.yaw *= k; S.vel.pitch *= k;
      if (!S.drag && Date.now() - S.lastInput > 7000) S.rig.yaw += dt * 0.018;            // left alone: a slow orbit
    } else if (!S.drag) { S.par.x *= Math.pow(0.02, dt); S.par.y *= Math.pow(0.02, dt); }
  }
  rigToCamera(S.rig, S.tier === 'lite' ? S.par : null);
  city.update(T, dt);
  renderer.info.reset();
  post.render(scene, camera, T);
  placeTags();
  S.frames++;
  if (S.firstFrameMs == null) { S.firstFrameMs = Math.round(performance.now()); root.classList.remove('wd-boot'); root.setAttribute('data-wd-frame', '1'); }
  if (S.fadeIn != null) { S.fadeIn = Math.min(1, S.fadeIn + dt / 0.9); post.comp.uniforms.uFade.value = easeOut(S.fadeIn); if (S.fadeIn >= 1) S.fadeIn = null; }
  const cost = performance.now() - c0; S.frameCost.push(cost); if (S.frameCost.length > 240) S.frameCost.shift();
  lastT = T;
  stallGuard(tms);
  return true;
}
// the stall guard: OlyPerf reads a frame gap over 250 ms as a hitch and skips it, so a phone that only manages a few frames a second
// would keep the full city for good. 5 such frames in a row (after the first 3, while shaders compile) = this page goes lite itself.
// Not when the tier is forced (?oly-tier=, jfx=ultra); the count restarts when the loop restarts or the page comes back from hidden.
const FORCED = /[?&]oly-tier=(full|lite|off)\b/.test(w.location.search || '') || lsGet('jfx') === 'ultra';
function stallGuard(tms) {
  const gap = S.lastTms ? tms - S.lastTms : 0; S.lastTms = tms;
  if (S.tier !== 'full' || FORCED || S.frames <= 3 || d.hidden) { S.slow = 0; return; }
  S.slow = gap > 250 ? (S.slow || 0) + 1 : 0;
  if (S.slow >= 5) { S.slow = 0; S.selfLite = true; applyTier('lite'); }
}

// tags follow their landmark; the nearer one wins a crowded spot (the other moves above / below / aside, or hides)
const V3 = new THREE.Vector3();
function placeTags() {
  const W = w.innerWidth, H = w.innerHeight, rects = [], B = S.band || { top: 66, bottom: H - 40 };
  const order = PLACES.map((p) => { const L = LANDMARKS[p.id]; V3.set(L.x, L.top, L.z); return { p, dist: V3.distanceTo(camera.position), x: L.x, y: L.top, z: L.z }; }).sort((a, b) => a.dist - b.dist);
  for (const o of order) {
    const T = TAGS[o.p.id]; if (!T) continue;
    V3.set(o.x, o.y, o.z).project(camera);
    const on = V3.z < 1 && V3.x > -1.25 && V3.x < 1.25 && V3.y > -1.1 && V3.y < 1.2;
    if (!on || B.bottom - T.h < B.top) { if (T.on !== false) { T.b.setAttribute('data-on', '0'); T.on = false; } continue; }
    const sx = (V3.x * 0.5 + 0.5) * W, sy = (-V3.y * 0.5 + 0.5) * H;
    const lead = 16;
    const x0 = clamp(sx - T.w / 2, 6, W - T.w - 6), y0 = clamp(sy - T.h - lead, B.top, B.bottom - T.h);
    const free = (xx, yy) => { const r = [xx, yy, xx + T.w, yy + T.h]; return !rects.some((q) => !(r[2] < q[0] || r[0] > q[2] || r[3] < q[1] || r[1] > q[3])); };
    // a crowded spot: lift the farther tag above (or drop it below, or beside) the nearer one; no room at all = it hides (never two tags
    // drawn on top of each other: the landmark stays tappable and the Places list has every number)
    let x = x0, y = y0;
    if (!free(x0, y0)) {
      const side = x0 + T.w / 2 < W / 2 ? 1 : -1;
      const tries = [[x0, y0 - T.h - 8], [x0, y0 + T.h + 8], [x0 + side * (T.w + 8), y0], [x0 - side * (T.w + 8), y0], [x0, y0 - 2 * (T.h + 8)]]
        .filter(([xx, yy]) => yy >= B.top && yy <= B.bottom - T.h && xx >= 6 && xx <= W - T.w - 6);
      const ok = tries.find(([xx, yy]) => free(xx, yy));
      if (!ok) { if (T.on !== false) { T.b.setAttribute('data-on', '0'); T.on = false; } continue; }
      x = ok[0]; y = ok[1];
    }
    rects.push([x, y, x + T.w, y + T.h]);
    if (T.on !== true) { T.b.setAttribute('data-on', '1'); T.on = true; }
    if (T.x == null || Math.abs(T.x - x) > 0.3 || Math.abs(T.y - y) > 0.3) { T.b.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px,0)'; T.x = x; T.y = y; }
    const ld = x === x0 ? Math.max(0, Math.min(400, sy - (y + T.h))) : 0;   // a tag moved aside has no leader line
    if (Math.abs((T.ld || 0) - ld) > 0.5) { T.b.style.setProperty('--lead', ld.toFixed(0) + 'px'); T.ld = ld; }
  }
}

// ------------------------------------------------------------------------------------------------ the intro fly-in
function wantIntro() {
  if (Q.get('intro') === '0') return false;
  if (Q.get('intro') === '1') return true;
  if (S.tier !== 'full' || (w.navigator && w.navigator.webdriver)) return false;
  return lsGet('oly.world.intro') !== etDay();
}
function startIntro() {
  lsSet('oly.world.intro', etDay());
  S.intro = { el: 0, dur: 4.2, from: { tx: -60, ty: 0, tz: -620, yaw: -0.85, pitch: 0.64, dist: 2500 }, to: Object.assign({}, HOME_RIG) };
  root.classList.add('wd-intro-on');
  $('wdSkip').hidden = false;
  setTimeout(() => $('wdIntro').classList.add('on'), 250);
  API.introRunning = true;
}
function stepIntro(dt) {
  const I = S.intro;
  if (S.frames >= 2 && I.pin == null) I.el += dt;                 // its own clock (dt is capped): a slow first frame never eats the film
  const k = I.pin != null ? I.pin : clamp(I.el / I.dur, 0, 1), e = I.skip ? easeOut(k) : ease(k);
  for (const key of ['tx', 'ty', 'tz', 'yaw', 'pitch', 'dist']) S.rig[key] = I.from[key] + (I.to[key] - I.from[key]) * e;
  if (k > 0.62) $('wdIntro').classList.remove('on');
  if (k >= 1) endIntro();
}
function skipIntro() {
  const I = S.intro; if (!I || I.skip) return;
  I.from = Object.assign({}, S.rig); I.el = 0; I.pin = null; I.dur = 0.5; I.skip = true;
}
function endIntro() {
  S.intro = null; API.introRunning = false;
  root.classList.remove('wd-intro-on'); $('wdIntro').classList.remove('on'); $('wdSkip').hidden = true;
}

// ------------------------------------------------------------------------------------------------ the glide into a landmark + the portal
function stepGlide(dt) {
  const G = S.glide;
  G.el = (G.el || 0) + dt;
  const k = clamp(G.el / G.dur, 0, 1), e = ease(k);
  for (const key of ['tx', 'ty', 'tz', 'yaw', 'pitch', 'dist']) S.rig[key] = G.from[key] + (G.to[key] - G.from[key]) * e;
  if (k >= 1) { S.glide = null; G.done(); }
}
function screenOf(id) {
  const L = LANDMARKS[id]; if (!camera) return [w.innerWidth / 2, w.innerHeight / 2];
  V3.set(L.x, L.top * 0.6, L.z).project(camera);
  return [(V3.x * 0.5 + 0.5) * w.innerWidth, (-V3.y * 0.5 + 0.5) * w.innerHeight];
}
function portal(id, then) {
  const p = $('wdPortal'), xy = screenOf(id);
  p.style.setProperty('--px', xy[0].toFixed(0) + 'px'); p.style.setProperty('--py', xy[1].toFixed(0) + 'px');
  p.classList.remove('on'); void p.offsetWidth; p.classList.add('on');
  setTimeout(then, 600);
}
function go(id) {
  const P = placeOf(id); if (!P || S.busy) return;
  API.lastGo = id;
  if (S.intro) endIntro();
  const open = () => {
    if (id === 'gateway') { S.busy = false; openList(); return; }
    w.location.href = P.href;
  };
  if (S.mode !== 'scene' || S.tier !== 'full') {
    S.busy = id !== 'gateway';
    if (S.mode === 'scene' && id !== 'gateway') portal(id, open); else open();
    return;
  }
  S.busy = true;
  const L = LANDMARKS[id], from = Object.assign({}, S.rig);
  // arrive facing the landmark from the side the camera is on, low and close
  let yaw = Math.atan2(camera.position.x - L.x, camera.position.z - L.z);
  while (yaw - from.yaw > Math.PI) yaw -= Math.PI * 2;
  while (yaw - from.yaw < -Math.PI) yaw += Math.PI * 2;
  // a low landmark (Aegis, Athena, Reactor) is seen from higher up, so the camera never ends inside the towers around it
  const to = { tx: L.x, ty: L.top * 0.62, tz: L.z, yaw, pitch: id === 'gateway' ? 0.12 : L.top < 250 ? 0.58 : 0.26, dist: id === 'gateway' ? 520 : L.top < 250 ? 360 + L.top : 170 + L.top * 0.75 };
  S.glide = { t0: null, dur: 1.15, from, to, done: () => {
    if (id === 'gateway') { S.busy = false; openList(); S.glide = { t0: null, dur: 1.4, from: Object.assign({}, S.rig), to: Object.assign({}, HOME_RIG, { yaw: S.rig.yaw }), done: () => {} }; return; }
    portal(id, open);
  } };
}
API.go = go;
/** where a landmark is on screen (CSS px), for the tests' taps */
API.screenOf = (id) => (S.mode === 'scene' ? screenOf(id) : null);
/** the screenshot suite: hold the fly-in at k (0..1) */
API.pinIntro = (k) => { if (!S.intro && S.mode === 'scene') startIntro(); if (S.intro) S.intro.pin = clamp(+k || 0, 0, 1); };
w.addEventListener('pageshow', (e) => { if (e.persisted) { $('wdPortal').classList.remove('on'); S.busy = false; S.glide = null; Object.assign(S.rig, HOME_RIG); } });

// ------------------------------------------------------------------------------------------------ touch: orbit, pinch, tap
const ptrs = new Map();
let gesture = null;
function pick(cx, cy) {
  if (!ray || !camera) return null;
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera({ x: ((cx - r.left) / r.width) * 2 - 1, y: -((cy - r.top) / r.height) * 2 + 1 }, camera);
  const hits = ray.intersectObjects(city.hit.children, false);
  if (hits.length) return hits[0].object.userData.place;
  // near a tag's anchor (a small finger on a far landmark)
  let best = null, bd = 44;
  PLACES.forEach((p) => { const L = LANDMARKS[p.id]; V3.set(L.x, L.top * 0.6, L.z).project(camera); if (V3.z > 1) return; const sx = (V3.x * 0.5 + 0.5) * r.width, sy = (-V3.y * 0.5 + 0.5) * r.height, dd = Math.hypot(sx - (cx - r.left), sy - (cy - r.top)); if (dd < bd) { bd = dd; best = p.id; } });
  return best;
}
function onDown(e) {
  canvas.setPointerCapture && canvas.setPointerCapture(e.pointerId);
  ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: performance.now() });
  S.lastInput = Date.now(); S.drag = true; S.vel.yaw = 0; S.vel.pitch = 0;
  if (S.intro) { skipIntro(); gesture = { skipped: true }; return; }
  if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; gesture = { pinch: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, dist: S.rig.dist }; }
  else gesture = { moved: 0 };
}
function onMove(e) {
  const p = ptrs.get(e.pointerId); if (!p || !gesture || gesture.skipped) return;
  const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
  S.lastInput = Date.now();
  if (S.glide || S.busy) return;
  if (ptrs.size >= 2 && gesture.pinch) {
    const [a, b] = [...ptrs.values()], dd = Math.hypot(a.x - b.x, a.y - b.y);
    if (S.tier === 'full') {
      S.rig.dist = clamp(gesture.dist * gesture.pinch / Math.max(20, dd), 420, 2900);
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, k = S.rig.dist / 900;
      const px = (mx - gesture.mx) * k, pz = (my - gesture.my) * k; gesture.mx = mx; gesture.my = my;
      S.rig.tx = clamp(S.rig.tx - px * Math.cos(S.rig.yaw) - pz * Math.sin(S.rig.yaw), -1400, 1400);
      S.rig.tz = clamp(S.rig.tz + px * Math.sin(S.rig.yaw) - pz * Math.cos(S.rig.yaw), -1500, 1200);
    }
    gesture.moved += 99;
    return;
  }
  gesture.moved += Math.abs(dx) + Math.abs(dy);
  if (S.tier === 'full') {
    S.rig.yaw -= dx * 0.0055; S.rig.pitch = clamp(S.rig.pitch + dy * 0.0042, 0.18, 1.32);
    S.vel.yaw = -dx * 0.0055 * 60 * 0.6; S.vel.pitch = dy * 0.0042 * 60 * 0.4;
  } else {
    S.par.x = clamp(S.par.x - dx * 0.0016, -0.1, 0.1); S.par.y = clamp(S.par.y + dy * 0.0012, -0.06, 0.06);
  }
}
function onUp(e) {
  const p = ptrs.get(e.pointerId); ptrs.delete(e.pointerId);
  if (!ptrs.size) S.drag = false;
  if (!p || !gesture) return;
  if (!gesture.skipped && !ptrs.size && gesture.moved < 10 && performance.now() - p.t0 < 450) {
    const id = pick(e.clientX, e.clientY);
    if (id) go(id);
  }
  if (!ptrs.size) gesture = null;
}
function onWheel(e) { e.preventDefault(); if (S.tier !== 'full' || S.glide) return; S.rig.dist = clamp(S.rig.dist * Math.exp(e.deltaY * 0.001), 420, 2900); S.lastInput = Date.now(); }

// ------------------------------------------------------------------------------------------------ poster (off / no WebGL)
function poster(why) {
  S.mode = 'poster'; S.posterWhy = why || S.tier;
  root.classList.add('wd-poster'); root.classList.remove('wd-boot'); root.classList.remove('wd-intro-on');
  $('wdLegend').hidden = true; $('wdSkip').hidden = true; $('wdTags').hidden = true;
  const c = d.createElement('canvas'); c.id = 'wdPoster'; c.setAttribute('aria-hidden', 'true'); c.className = canvas.className;
  c.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block';
  canvas.replaceWith(c); canvas = c;
  const dpr = Math.min(2, w.devicePixelRatio || 1);
  c.width = Math.round(w.innerWidth * dpr); c.height = Math.round(w.innerHeight * dpr);
  try { paintPoster(c, { dpr }); } catch (e) { /* the gradient behind stays */ }
  root.setAttribute('data-wd-frame', '1');
  openList();
}

// ------------------------------------------------------------------------------------------------ boot
function boot() {
  buildTags(); buildList();
  $('wdPlacesBtn').addEventListener('click', () => { if ($('wdList').hidden) openList(); else closeList(); });
  $('wdListX').addEventListener('click', closeList);
  $('wdSkip').addEventListener('click', (e) => { e.stopPropagation(); skipIntro(); });
  root.setAttribute('data-wd-tier', S.tier);
  if (S.tier === 'off' || !startScene()) { poster(S.tier === 'off' ? 'off' : 'no-webgl'); refresh(); return; }
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);
  canvas.addEventListener('wheel', onWheel, { passive: false });
  w.addEventListener('resize', size);
  S.fadeIn = 0; post.comp.uniforms.uFade.value = 0;
  if (wantIntro()) startIntro();
  startLoop();
  applyModel(model({}));      // calm first: "waiting for data" until the files answer
  refresh();
  setInterval(() => { if (!d.hidden && Date.now() - S.dataAt > 55000) refresh(); }, 15000);
  // the governor changed its mind (frames too slow / settings): rebuild the tier's look in place
  Perf.on((tier) => applyTier(tier === 'full' && S.selfLite ? 'lite' : tier));
  d.addEventListener('visibilitychange', () => { S.lastTms = 0; S.slow = 0; });
}
function applyTier(tier) {
  if (tier === S.tier) return;
  const was = S.tier; S.tier = tier; root.setAttribute('data-wd-tier', tier);
  if (tier === 'off') { stopLoop(); poster('off'); return; }
  if (S.mode !== 'scene') return;
  city.setCount(tier === 'lite'); post.bloom = tier !== 'lite';
  if (tier === 'lite' && S.intro) endIntro();
  if (tier === 'lite') { S.glide = S.glide || { t0: null, dur: 1.0, from: Object.assign({}, S.rig), to: Object.assign({}, HOME_RIG), done: () => {} }; }
  size(); startLoop();
  API.tierChanges = (API.tierChanges || []).concat([was + '>' + tier + (S.selfLite && tier === 'lite' ? ' (stall guard)' : '')]);
}
API.stats = () => {
  const fc = S.frameCost.slice().sort((a, b) => a - b);
  return { tier: S.tier, mode: S.mode, frames: S.frames, firstFrameMs: S.firstFrameMs, fps: Perf.fps ? Perf.fps() : 0, cpuMsMedian: fc.length ? +fc[fc.length >> 1].toFixed(2) : null,
    cpuMsP90: fc.length ? +fc[Math.floor(fc.length * 0.9)].toFixed(2) : null, buildings: city ? city.drawn() : 0, bloom: post ? post.bloom : false, perf: Perf.stats ? Perf.stats() : null,
    calls: renderer ? renderer.info.render.calls : 0, tris: renderer ? renderer.info.render.triangles : 0, posterWhy: S.posterWhy || '', selfLite: !!S.selfLite };
};
boot();
