/* HOME IDEAS PREVIEW (owner 2026-12-19). Nine live Home-screen mockups, one per screen; swipe / arrows / dots between them; a heart
 * per idea saved on this phone (localStorage 'ren.homepicks'), 'Your picks' + Copy ("Home picks: 1, 3, 5"). Only the mockup on
 * screen runs (one rAF loop, sleeps when the tab is hidden); DPR capped at 2; prefers-reduced-motion freezes the ambient motion
 * (gestures still work). Sample text only: no dollar amounts, no account names, no bot names. Preview: not linked from Home. */
import * as THREE from '../../jarvis/three.module.min.js';

const D = document, W = window;
const $ = (id) => D.getElementById(id);
const REDUCE = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })();
const DPR = () => Math.min(2, W.devicePixelRatio || 1);
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const ease = (t) => (t < 0 ? 0 : t > 1 ? 1 : t * t * (3 - 2 * t));
const LOGO = '../assets/emblem-base.webp';
const AREAS = [
  { k: 'Trading', c: '#6CE5D8' }, { k: 'Money', c: '#8CD9AE' }, { k: 'Data', c: '#4C9BFF' },
  { k: 'Plan', c: '#FF6FB0' }, { k: 'Agency', c: '#C084FC' },
];
const hexA = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
const el = (tag, cls, html) => { const e = D.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
const local = (st, e) => { const r = st.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
let PAGED = false;     // the pager turned the page on this gesture: mockups ignore its pointerup
let CLAIM = false;     // a mockup owns this gesture (drag, hold, vertical swipe): the pager leaves it alone

function canvasIn(st) {
  const cv = el('canvas'); st.prepend(cv);
  const g = cv.getContext('2d');
  const o = { cv, g, W: 1, H: 1, fit() {
    const r = st.getBoundingClientRect(), d = DPR();
    o.W = Math.max(1, r.width); o.H = Math.max(1, r.height);
    cv.width = Math.round(o.W * d); cv.height = Math.round(o.H * d); g.setTransform(d, 0, 0, d, 0, 0);
  } };
  return o;
}
function flash(st, text, c) {
  let f = st.querySelector('.m1-flash');
  if (!f) { f = el('div', 'm1-flash'); st.appendChild(f); }
  f.style.setProperty('--c', c || '#A855F7'); f.textContent = text; f.classList.add('on');
  clearTimeout(f._t); f._t = setTimeout(() => f.classList.remove('on'), 900);
}
/* a few drifting stars, shared look for the dark scenes */
function stars(n, seed) {
  let s = seed || 7; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  return Array.from({ length: n }, () => ({ x: r(), y: r(), z: 0.3 + r() * 0.7, p: r() * 6.28 }));
}
function drawStars(g, S, Wd, H, t) {
  for (const s of S) {
    const a = 0.25 + 0.35 * s.z * (0.6 + 0.4 * Math.sin(t * 1.3 + s.p));
    g.fillStyle = `rgba(233,213,255,${a})`;
    g.fillRect(((s.x * Wd + t * 4 * s.z) % Wd), s.y * H, 1.4 * s.z + 0.4, 1.4 * s.z + 0.4);
  }
}
/* a line spider (borrowed from the Hive hub look): body along +x, 8 two-part legs on a walking gait, optional glowing find */
function drawSpider(g, x, y, ang, s, col, ph, carry) {
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s, s);
  g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = col; g.lineWidth = 1.5;
  for (const side of [-1, 1]) for (let i = 0; i < 4; i++) {
    const ax = 3 - i * 2.2, a = side * (Math.PI / 2 - (1.5 - i) * 0.55) + Math.sin(ph + i * 1.57 + (side > 0 ? Math.PI : 0)) * 0.28;
    const kx = ax + Math.cos(a) * 9, ky = Math.sin(a) * 9 + side * -2.5;
    const b = a + side * (i < 2 ? -0.45 : 0.45);
    g.beginPath(); g.moveTo(ax, 0); g.lineTo(kx, ky); g.lineTo(kx + Math.cos(b) * 9, ky + Math.sin(b) * 9); g.stroke();
  }
  g.fillStyle = '#05080A';
  g.beginPath(); g.ellipse(-5, 0, 6.5, 4.8, 0, 0, 6.283); g.fill(); g.stroke();
  g.beginPath(); g.arc(3.5, 0, 3.2, 0, 6.283); g.fill(); g.stroke();
  g.fillStyle = col; g.fillRect(-8, -0.6, 6, 1.2);
  g.fillStyle = '#fff'; g.fillRect(5, -1.6, 1.2, 1.2); g.fillRect(5, 0.5, 1.2, 1.2);
  if (carry) {
    g.globalCompositeOperation = 'lighter';
    const gr = g.createRadialGradient(10, 0, 0, 10, 0, 9);
    gr.addColorStop(0, '#fff'); gr.addColorStop(0.3, carry); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.beginPath(); g.arc(10, 0, 9, 0, 6.283); g.fill();
    g.globalCompositeOperation = 'source-over';
  }
  g.restore();
}

/* ========================================================================== 1 HOLD TO OPEN */
function m1(st) {
  const C = canvasIn(st), S = stars(70, 3);
  const logo = el('img', 'm1-logo'); logo.src = LOGO; logo.alt = ''; st.appendChild(logo);
  const ring = el('div', 'm1-ring'); const core = el('div', 'core'); ring.appendChild(core);
  const pets = AREAS.map((a) => { const p = el('div', 'm1-pet', a.k); p.style.setProperty('--c', a.c); ring.appendChild(p); return p; });
  st.appendChild(ring);
  const ghost = el('div', 'm1-ghost'); st.appendChild(ghost);
  const R = 104; let cx = 0, cy = 0, open = false, lit = -1, timer = 0, down = null, idle = 0, gs = -1, gi = 0;
  function petPos(i) { const a = -Math.PI / 2 + i * (Math.PI * 2 / 5); return { x: cx + Math.cos(a) * R, y: cy + Math.sin(a) * R }; }
  function openAt(x, y) {
    cx = clamp(x, R + 42, C.W - R - 42); cy = clamp(y, R + 50, C.H - R - 50);
    ring.style.setProperty('--x', cx); core.style.left = cx + 'px'; core.style.top = cy + 'px';
    pets.forEach((p, i) => { const q = petPos(i); p.style.left = cx + 'px'; p.style.top = cy + 'px'; p.style.setProperty('--dx', (q.x - cx) + 'px'); p.style.setProperty('--dy', (q.y - cy) + 'px'); });
    open = true; ring.classList.add('open'); try { navigator.vibrate && navigator.vibrate(8); } catch (e) { /* */ }
  }
  function hover(x, y) {
    let best = -1, bd = 52;
    for (let i = 0; i < 5; i++) { const q = petPos(i), d = Math.hypot(q.x - x, q.y - y); if (d < bd) { bd = d; best = i; } }
    if (best !== lit) { lit = best; pets.forEach((p, i) => p.classList.toggle('lit', i === lit)); }
  }
  function release() {
    if (open && lit >= 0) flash(st, 'Opens ' + AREAS[lit].k, AREAS[lit].c);
    open = false; lit = -1; ring.classList.remove('open'); pets.forEach((p) => p.classList.remove('lit'));
  }
  st.addEventListener('pointerdown', (e) => {
    gs = -1; ghost.style.opacity = 0; release(); idle = 0;
    const p = local(st, e); down = p; clearTimeout(timer);
    timer = setTimeout(() => { CLAIM = true; openAt(p.x, p.y); hover(p.x, p.y); }, 350);
  });
  st.addEventListener('pointermove', (e) => {
    if (!down) return; const p = local(st, e);
    if (open) hover(p.x, p.y); else if (Math.hypot(p.x - down.x, p.y - down.y) > 12) clearTimeout(timer);
  });
  const up = () => { clearTimeout(timer); down = null; idle = 0; if (open) release(); };
  st.addEventListener('pointerup', up); st.addEventListener('pointercancel', up);
  st.addEventListener('contextmenu', (e) => e.preventDefault());
  return {
    fit: C.fit,
    frame(t, dt) {
      const g = C.g; g.clearRect(0, 0, C.W, C.H);
      const gr = g.createRadialGradient(C.W / 2, C.H * 0.46, 0, C.W / 2, C.H * 0.46, C.W * 0.7);
      gr.addColorStop(0, 'rgba(88,28,135,0.35)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, C.W, C.H);
      drawStars(g, S, C.W, C.H, t);
      if (down) return;
      idle += dt;                                    // the ghost finger demo after 2.5 s of nobody touching
      if (gs < 0 && idle > 2.5) { gs = 0; gi = (gi + 1) % 5; }
      if (gs >= 0) {
        gs += dt; const x0 = C.W / 2, y0 = C.H * 0.62;
        let gx = x0, gy = y0;
        if (gs > 0.15) ghost.style.opacity = gs < 2.4 ? 1 : 0;
        if (gs > 0.75 && !open && gs < 2.3) { openAt(x0, y0); }
        if (open && gs > 1.1) { const q = petPos(gi), k = ease((gs - 1.1) / 0.6); gx = lerp(cx, q.x, k); gy = lerp(cy, q.y, k); hover(gx, gy); }
        else if (open) { gx = cx; gy = cy; }
        ghost.style.left = gx + 'px'; ghost.style.top = gy + 'px';
        ghost.style.transform = `scale(${gs > 0.4 && gs < 2.3 ? 0.85 : 1})`;
        if (gs > 2.3 && open) release();
        if (gs > 3.6) { gs = -1; idle = 0; }
      }
    },
    stop() { gs = -1; ghost.style.opacity = 0; release(); idle = 0; },
  };
}

/* ========================================================================== 2 THE ORB (three.js) */
function faceTexture(a) {
  const c = el('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const gr = g.createRadialGradient(128, 128, 10, 128, 128, 126);
  gr.addColorStop(0, hexA(a.c, 0.55)); gr.addColorStop(0.7, hexA(a.c, 0.18)); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.beginPath(); g.arc(128, 128, 126, 0, 6.283); g.fill();
  g.strokeStyle = a.c; g.lineWidth = 5; g.beginPath(); g.arc(128, 128, 112, 0, 6.283); g.stroke();
  g.fillStyle = '#fff'; g.font = '700 40px -apple-system, Helvetica, Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(a.k, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function glowTexture() {
  const c = el('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(192,132,252,0.6)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function three(st) {
  const r = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  r.setPixelRatio(DPR()); r.setClearColor(0x000000, 1); st.prepend(r.domElement);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
  const fit = () => { const b = st.getBoundingClientRect(); r.setPixelRatio(DPR()); r.setSize(Math.max(1, b.width), Math.max(1, b.height), false); cam.aspect = b.width / Math.max(1, b.height); cam.updateProjectionMatrix(); };
  const pts = new Float32Array(600 * 3); for (let i = 0; i < pts.length; i++) pts[i] = (Math.random() - 0.5) * 80;
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(pts, 3));
  scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xe9d5ff, size: 0.12, transparent: true, opacity: 0.6 })));
  return { r, scene, cam, fit };
}
function m2(st) {
  const T = three(st), { scene, cam } = T; cam.position.set(0, 0, 6.2);
  const big = el('div', 'm-big'); st.appendChild(big);
  scene.add(new THREE.AmbientLight(0x8866aa, 0.6));
  const pl = new THREE.PointLight(0xc084fc, 40, 30); pl.position.set(3, 4, 5); scene.add(pl);
  const orb = new THREE.Group(); scene.add(orb);
  orb.add(new THREE.Mesh(new THREE.SphereGeometry(1.6, 64, 48), new THREE.MeshPhysicalMaterial({ color: 0x1a0b2e, roughness: 0.15, metalness: 0.1, transparent: true, opacity: 0.55, clearcoat: 1, emissive: 0x2a0d4a, emissiveIntensity: 0.4 })));
  orb.add(new THREE.LineSegments(new THREE.WireframeGeometry(new THREE.IcosahedronGeometry(1.63, 2)), new THREE.LineBasicMaterial({ color: 0xa855f7, transparent: true, opacity: 0.22 })));
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color: 0xa855f7, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false }));
  halo.scale.set(6.5, 6.5, 1); scene.add(halo); halo.renderOrder = -1;
  const faces = AREAS.map((a, i) => {
    const m = new THREE.Mesh(new THREE.CircleGeometry(0.62, 48), new THREE.MeshBasicMaterial({ map: faceTexture(a), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    const ang = i * (Math.PI * 2 / 5); m.position.set(Math.sin(ang) * 1.66, 0, Math.cos(ang) * 1.66); m.lookAt(m.position.clone().multiplyScalar(2));
    orb.add(m); return m;
  });
  let rotY = 0, velY = 0, tilt = 0.15, drag = null, dive = 0, diving = 0, front = 0;
  const wp = new THREE.Vector3();
  st.addEventListener('pointerdown', (e) => { if (diving) return; CLAIM = true; drag = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now() }; velY = 0; st.setPointerCapture && st.setPointerCapture(e.pointerId); });
  st.addEventListener('pointermove', (e) => {
    if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY;
    rotY += dx * 0.011; velY = dx * 0.011; tilt = clamp(tilt + dy * 0.006, -0.6, 0.6);
  });
  const up = (e) => {
    if (!drag) return; const moved = Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0); drag = null;
    if (moved < 9) { diving = 1; dive = 0; big.style.setProperty('--c', AREAS[front].c); big.textContent = 'Opens ' + AREAS[front].k; big.style.opacity = 1; }
  };
  st.addEventListener('pointerup', up); st.addEventListener('pointercancel', () => { drag = null; });
  big.style.opacity = 0;
  return {
    fit: T.fit,
    frame(t, dt, rt) {
      if (!drag) {
        velY *= Math.pow(0.04, dt); rotY += velY;
        if (Math.abs(velY) < 0.004) { const step = Math.PI * 2 / 5, target = Math.round(rotY / step) * step; rotY = lerp(rotY, target, 1 - Math.pow(0.02, dt)); }
        rotY += REDUCE ? 0 : dt * 0.0;
      }
      orb.rotation.set(tilt, rotY, 0);
      let bz = -9; faces.forEach((f, i) => { f.getWorldPosition(wp); if (wp.z > bz) { bz = wp.z; front = i; } });
      faces.forEach((f, i) => { const on = i === front; f.material.opacity = lerp(f.material.opacity, on ? 1 : 0.55, 0.15); const s = lerp(f.scale.x, on ? 1.18 : 0.9, 0.15); f.scale.set(s, s, s); });
      halo.material.opacity = 0.45 + 0.12 * Math.sin(t * 2);
      if (diving) {
        dive += rt; const k = dive < 0.7 ? ease(dive / 0.7) : dive < 1.4 ? 1 : 1 - ease((dive - 1.4) / 0.7);
        cam.position.z = lerp(6.2, 2.05, k); cam.fov = lerp(45, 70, k); cam.updateProjectionMatrix();
        if (dive > 1.3) big.style.opacity = 0;
        if (dive > 2.1) { diving = 0; cam.position.z = 6.2; cam.fov = 45; cam.updateProjectionMatrix(); }
      }
      T.r.render(scene, cam);
    },
  };
}

/* ========================================================================== 3 STORIES */
const STORIES = [
  { k: 'Market today', big: 'NQ up 0.8%', s: 'Calm open, buyers in control by lunch. (sample)', c: '#6CE5D8', open: 'Trading' },
  { k: 'Next big event', big: 'Fed decision', s: 'Wednesday 2:00 PM ET. Expect a fast move. (sample)', c: '#FF6FB0', open: 'Plan' },
  { k: "Spiders' best find", big: 'Chip maker raised its outlook', s: 'Found in a 10-Q filing this morning. (sample)', c: '#4C9BFF', open: 'Data' },
  { k: 'Your plan', big: '3 things today', s: 'Review the week · gym · read one chapter. (sample)', c: '#C084FC', open: 'Plan' },
];
function m3(st) {
  const C = canvasIn(st);
  const box = el('div', 'm3'); const bars = el('div', 'm3-bars');
  const bs = STORIES.map(() => { const i = el('i'); const b = el('b'); i.appendChild(b); bars.appendChild(i); return b; });
  const slides = STORIES.map((s) => { const d = el('div', 'm3-slide', `<div class="m3-k">${s.k}</div><div class="m3-big">${s.big}</div><div class="m3-s">${s.s}</div>`); box.appendChild(d); return d; });
  box.appendChild(bars); box.appendChild(el('div', 'm3-up', 'Swipe up to open'));
  const op = el('div', 'm3-open'); box.appendChild(op); st.appendChild(box);
  let cur = 0, p = 0, down = null, hold = false, opening = 0;
  const show = (i) => { cur = (i + STORIES.length) % STORIES.length; p = 0; slides.forEach((s, j) => s.classList.toggle('on', j === cur)); bs.forEach((b, j) => { b.style.width = j < cur ? '100%' : '0%'; }); };
  show(0);
  st.addEventListener('pointerdown', (e) => { down = { ...local(st, e), t: performance.now() }; hold = true; });
  st.addEventListener('pointermove', (e) => { if (!down) return; const q = local(st, e); if (down.y - q.y > 30 && Math.abs(q.x - down.x) < Math.abs(q.y - down.y)) CLAIM = true; });
  st.addEventListener('pointerup', (e) => {
    hold = false; if (!down || PAGED) { down = null; return; }
    const q = local(st, e), dy = down.y - q.y, dx = q.x - down.x; down = null;
    if (dy > 50 && Math.abs(dx) < dy) { op.textContent = 'Opens ' + STORIES[cur].open; op.style.color = STORIES[cur].c; op.classList.add('on'); opening = 1.4; return; }
    if (Math.abs(dx) < 12 && Math.abs(dy) < 12) show(q.x > C.W / 3 ? cur + 1 : cur - 1);
  });
  st.addEventListener('pointercancel', () => { hold = false; down = null; });
  return {
    fit: C.fit,
    frame(t, dt, rt) {
      if (opening > 0) { opening -= rt; if (opening <= 0) op.classList.remove('on'); }
      if (!hold && opening <= 0) { p += rt / 4; if (p >= 1) show(cur + 1); }
      bs[cur].style.width = (p * 100).toFixed(1) + '%';
      const g = C.g, c = STORIES[cur].c; g.fillStyle = '#000'; g.fillRect(0, 0, C.W, C.H);
      g.globalCompositeOperation = 'lighter';
      for (let i = 0; i < 3; i++) {
        const x = C.W * (0.5 + 0.35 * Math.sin(t * 0.4 + i * 2.1)), y = C.H * (0.35 + 0.25 * Math.cos(t * 0.33 + i * 1.7)), rr = C.W * (0.55 + 0.1 * i);
        const gr = g.createRadialGradient(x, y, 0, x, y, rr); gr.addColorStop(0, hexA(i === 1 ? '#A855F7' : c, 0.38)); gr.addColorStop(1, 'rgba(0,0,0,0)');
        g.fillStyle = gr; g.fillRect(0, 0, C.W, C.H);
      }
      g.globalCompositeOperation = 'source-over';
      const gr = g.createLinearGradient(0, C.H * 0.4, 0, C.H); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.75)'); g.fillStyle = gr; g.fillRect(0, 0, C.W, C.H);
    },
    stop() { hold = false; },
  };
}

/* ========================================================================== 4 ELEVATOR */
const FLOORS = [
  { n: '01', k: 'Trading', s: 'Charts, the bots, the market', c: '#6CE5D8' },
  { n: '02', k: 'Money', s: 'Accounts, payouts, taxes', c: '#8CD9AE' },
  { n: '03', k: 'Data', s: 'The 10 data hubs', c: '#4C9BFF' },
  { n: '04', k: 'Plan', s: 'Your week and goals', c: '#FF6FB0' },
  { n: '05', k: 'Agency', s: 'Websites and clients', c: '#C084FC' },
];
function floorScene(g, i, Wd, H, t, c) {
  g.fillStyle = '#000'; g.fillRect(0, 0, Wd, H);
  const bg = g.createRadialGradient(Wd * 0.3, H * 0.3, 0, Wd * 0.3, H * 0.3, H * 0.8); bg.addColorStop(0, hexA(c, 0.22)); bg.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = bg; g.fillRect(0, 0, Wd, H);
  g.strokeStyle = hexA(c, 0.8); g.fillStyle = hexA(c, 0.8); g.lineWidth = 1.5;
  if (i === 0) {                         // Trading: a live price line with candles
    for (let k = 0; k < 3; k++) {
      g.globalAlpha = k === 0 ? 1 : 0.25; g.beginPath();
      for (let x = 0; x <= Wd; x += 6) { const v = Math.sin(x * 0.02 + t * (1 + k * 0.3)) * 30 + Math.sin(x * 0.051 - t * 1.7) * 14 + Math.sin(x * 0.007 + t * 0.2) * 50; g.lineTo(x, H * 0.42 + v + k * 26); }
      g.stroke();
    }
    g.globalAlpha = 1;
    for (let x = 18; x < Wd; x += 22) { const o = Math.sin(x * 0.3 + Math.floor(t * 2)) * 18, hgt = 10 + Math.abs(Math.sin(x + t)) * 22; g.fillStyle = o > 0 ? hexA(c, 0.7) : 'rgba(240,150,143,.7)'; g.fillRect(x, H * 0.68 - hgt + o * 0.3, 8, hgt); }
  } else if (i === 1) {                  // Money: rising bars
    const n = 9, bw = Wd / (n * 1.6);
    for (let k = 0; k < n; k++) { const hgt = H * (0.12 + 0.05 * k) * (0.85 + 0.15 * Math.sin(t * 1.5 + k)); g.fillStyle = hexA(c, 0.25 + k * 0.07); g.fillRect(bw * 0.6 + k * bw * 1.6, H * 0.72 - hgt, bw, hgt); }
  } else if (i === 2) {                  // Data: a network that pulses
    const pts = []; for (let k = 0; k < 18; k++) pts.push([Wd * (0.1 + 0.8 * ((k * 0.618) % 1)) + Math.sin(t + k) * 8, H * (0.12 + 0.62 * ((k * 0.382 + 0.1) % 1)) + Math.cos(t * 0.8 + k) * 8]);
    g.lineWidth = 1;
    for (let a = 0; a < pts.length; a++) for (let b = a + 1; b < pts.length; b++) { const d = Math.hypot(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]); if (d < Wd * 0.3) { g.globalAlpha = 0.5 * (1 - d / (Wd * 0.3)); g.beginPath(); g.moveTo(pts[a][0], pts[a][1]); g.lineTo(pts[b][0], pts[b][1]); g.stroke(); } }
    g.globalAlpha = 1; pts.forEach((p, k) => { g.beginPath(); g.arc(p[0], p[1], 3 + 2 * Math.max(0, Math.sin(t * 3 + k)), 0, 6.283); g.fill(); });
  } else if (i === 3) {                  // Plan: a week of blocks filling in
    const cw = (Wd - 40) / 7;
    for (let d = 0; d < 7; d++) for (let h = 0; h < 6; h++) { const on = (Math.sin(d * 3.1 + h * 1.7) > 0.1); const a = on ? 0.25 + 0.35 * Math.max(0, Math.sin(t * 1.2 - d * 0.5 - h * 0.3)) : 0.06; g.fillStyle = hexA(c, a); g.fillRect(20 + d * cw + 2, H * 0.14 + h * 44, cw - 4, 38); }
  } else {                               // Agency: orbit rings
    for (let k = 0; k < 4; k++) { g.globalAlpha = 0.7 - k * 0.12; g.beginPath(); g.ellipse(Wd * 0.55, H * 0.38, 40 + k * 34, 16 + k * 14, -0.3, 0, 6.283); g.stroke(); const a = t * (1.2 - k * 0.2) + k; g.beginPath(); g.arc(Wd * 0.55 + Math.cos(a) * (40 + k * 34), H * 0.38 + Math.sin(a) * (16 + k * 14), 4, 0, 6.283); g.fill(); }
    g.globalAlpha = 1;
  }
}
function m4(st) {
  const C = canvasIn(st);
  const ind = el('div', 'm4-ind'), lbl = el('div', 'm4-lbl'), panel = el('div', 'm4-panel');
  const btns = FLOORS.map((f, i) => { const b = el('button', '', f.n); b.type = 'button'; b.setAttribute('aria-label', 'Floor ' + f.n + ' ' + f.k); b.style.setProperty('--c', f.c); b.addEventListener('click', () => go(i)); panel.appendChild(b); return b; }).reverse();
  btns.forEach((b) => panel.appendChild(b));
  st.append(ind, lbl, panel);
  let pos = 0, target = 0, down = null;
  function go(i) { target = clamp(i, 0, FLOORS.length - 1); }
  function label(i) { const f = FLOORS[i]; st.style.setProperty('--c', f.c); lbl.innerHTML = `<div class="n">${f.n}</div><div class="t">${f.k}</div><div class="s">${f.s}</div>`; ind.textContent = (target > pos + 0.01 ? '▲ ' : target < pos - 0.01 ? '▼ ' : '● ') + f.n; btns.forEach((b) => b.classList.toggle('on', FLOORS.length - 1 - btns.indexOf(b) === i)); }
  st.addEventListener('pointerdown', (e) => { if (e.target.closest('button')) return; down = local(st, e); });
  st.addEventListener('pointermove', (e) => { if (!down) return; const q = local(st, e); if (Math.abs(q.y - down.y) > 14 && Math.abs(q.y - down.y) > Math.abs(q.x - down.x)) CLAIM = true; });
  st.addEventListener('pointerup', (e) => { if (!down) return; const q = local(st, e), dy = q.y - down.y; down = null; if (PAGED) return; if (Math.abs(dy) > 40) go(target + (dy < 0 ? 1 : -1)); });
  label(0);
  return {
    fit: C.fit,
    frame(t, dt, rt) {
      pos = lerp(pos, target, 1 - Math.pow(0.002, rt)); if (Math.abs(pos - target) < 0.002) pos = target;
      const g = C.g, base = Math.floor(pos), f = pos - base;
      g.save(); g.translate(0, f * C.H); floorScene(g, base, C.W, C.H, t, FLOORS[base].c); g.restore();
      if (f > 0.001 && base + 1 < FLOORS.length) { g.save(); g.translate(0, (f - 1) * C.H); floorScene(g, base + 1, C.W, C.H, t, FLOORS[base + 1].c); g.restore(); g.fillStyle = '#A855F7'; g.fillRect(0, f * C.H - 1, C.W, 2); }
      label(Math.round(pos));
    },
  };
}

/* ========================================================================== 5 DAY CLOCK */
function etOffsetMin() {   // local minutes minus New York minutes (sample events are New York times)
  try {
    const now = new Date(), p = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(now);
    const h = +p.find((x) => x.type === 'hour').value, m = +p.find((x) => x.type === 'minute').value;
    let d = now.getHours() * 60 + now.getMinutes() - (h * 60 + m); if (d > 720) d -= 1440; if (d < -720) d += 1440; return d;
  } catch (e) { return 0; }
}
function m5(st) {
  const C = canvasIn(st), pop = el('div', 'm5-pop'); st.appendChild(pop);
  const off = etOffsetMin(), L = (h, m) => (((h * 60 + m + off) % 1440) + 1440) % 1440;
  const SEG = [
    { k: 'Market open', a: L(9, 30), b: L(16, 0), r: 1.0, w: 14, c: '#6CE5D8' },
    { k: 'Bots on (sample)', a: L(9, 35), b: L(11, 30), r: 0.84, w: 10, c: '#C084FC' },
    { k: 'Fed decision', a: L(14, 0), r: 1.16, mark: 1, c: '#FF6FB0' },
    { k: 'Earnings after close', a: L(16, 5), r: 1.16, mark: 1, c: '#4C9BFF' },
  ];
  const fmt = (m) => { const h = Math.floor(m / 60), mm = m % 60, ap = h >= 12 ? 'PM' : 'AM'; return `${((h + 11) % 12) + 1}:${String(mm).padStart(2, '0')} ${ap}`; };
  const ang = (m) => (m / 1440) * Math.PI * 2 - Math.PI / 2;
  let popT = 0, geo = { cx: 0, cy: 0, R: 1 };
  st.addEventListener('pointerup', (e) => {
    if (PAGED) return; const q = local(st, e), dx = q.x - geo.cx, dy = q.y - geo.cy, d = Math.hypot(dx, dy) / geo.R;
    let m = ((Math.atan2(dy, dx) + Math.PI / 2) / (Math.PI * 2)) * 1440; m = (m + 1440) % 1440;
    let hit = null, best = 1e9;
    for (const s of SEG) {
      const dr = Math.abs(d - s.r); if (dr > 0.14) continue;
      const inside = s.mark ? Math.min(Math.abs(m - s.a), 1440 - Math.abs(m - s.a)) < 40 : (s.a < s.b ? m >= s.a && m <= s.b : m >= s.a || m <= s.b);
      if (inside && dr < best) { best = dr; hit = s; }
    }
    if (!hit) { pop.classList.remove('on'); return; }
    pop.style.setProperty('--c', hit.c); pop.textContent = hit.k + ' · ' + fmt(hit.a) + (hit.b != null ? ' to ' + fmt(hit.b) : '');
    pop.style.left = q.x + 'px'; pop.style.top = q.y + 'px'; pop.classList.add('on'); popT = 2.6;
  });
  return {
    fit: C.fit,
    frame(t, dt, rt) {
      if (popT > 0) { popT -= rt; if (popT <= 0) pop.classList.remove('on'); }
      const g = C.g, Wd = C.W, H = C.H; g.fillStyle = '#000'; g.fillRect(0, 0, Wd, H);
      const cx = Wd / 2, cy = H * 0.47, R = Math.min(Wd, H) * 0.36; geo = { cx, cy, R };
      const now = new Date(), nm = now.getHours() * 60 + now.getMinutes() + now.getSeconds() / 60;
      const gl = g.createRadialGradient(cx, cy, R * 0.2, cx, cy, R * 1.5); gl.addColorStop(0, 'rgba(88,28,135,0.35)'); gl.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gl; g.fillRect(0, 0, Wd, H);
      g.strokeStyle = 'rgba(168,85,247,0.35)'; g.lineWidth = 1; g.beginPath(); g.arc(cx, cy, R * 1.0, 0, 6.283); g.stroke();
      for (let h = 0; h < 24; h++) {
        const a = ang(h * 60), big = h % 3 === 0;
        g.strokeStyle = big ? 'rgba(233,213,255,0.8)' : 'rgba(233,213,255,0.3)'; g.lineWidth = big ? 2 : 1;
        g.beginPath(); g.moveTo(cx + Math.cos(a) * R * 0.66, cy + Math.sin(a) * R * 0.66); g.lineTo(cx + Math.cos(a) * R * (big ? 0.72 : 0.69), cy + Math.sin(a) * R * (big ? 0.72 : 0.69)); g.stroke();
        if (big) { g.fillStyle = 'rgba(233,213,255,0.7)'; g.font = '600 11px -apple-system, Helvetica, Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(h), cx + Math.cos(a) * R * 0.58, cy + Math.sin(a) * R * 0.58); }
      }
      g.lineCap = 'round';
      for (const s of SEG) {
        const pulse = 0.75 + 0.25 * Math.sin(t * 2.4 + s.r * 5);
        if (s.mark) {
          const a = ang(s.a), x = cx + Math.cos(a) * R * s.r, y = cy + Math.sin(a) * R * s.r;
          g.fillStyle = hexA(s.c, 0.25 * pulse); g.beginPath(); g.arc(x, y, 14, 0, 6.283); g.fill();
          g.fillStyle = s.c; g.beginPath(); g.arc(x, y, 6, 0, 6.283); g.fill();
        } else {
          g.strokeStyle = hexA(s.c, 0.25); g.lineWidth = s.w + 10; g.beginPath(); g.arc(cx, cy, R * s.r, ang(s.a), ang(s.b)); g.stroke();
          g.strokeStyle = hexA(s.c, pulse); g.lineWidth = s.w; g.beginPath(); g.arc(cx, cy, R * s.r, ang(s.a), ang(s.b)); g.stroke();
        }
      }
      const a = ang(nm);                       // the hand at the real local time
      g.strokeStyle = '#fff'; g.lineWidth = 3; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a) * R * 1.08, cy + Math.sin(a) * R * 1.08); g.stroke();
      g.fillStyle = '#A855F7'; g.beginPath(); g.arc(cx + Math.cos(a) * R * 1.08, cy + Math.sin(a) * R * 1.08, 5, 0, 6.283); g.fill();
      g.fillStyle = '#000'; g.beginPath(); g.arc(cx, cy, R * 0.47, 0, 6.283); g.fill();
      g.strokeStyle = 'rgba(168,85,247,0.6)'; g.lineWidth = 1.5; g.stroke();
      let nx = null, nd = 1e9;                  // next event
      for (const s of SEG) { let d = s.a - nm; if (d < 0) d += 1440; if (d < nd) { nd = d; nx = s; } }
      const hh = Math.floor(nd / 60), mm = Math.floor(nd % 60);
      g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillStyle = 'rgba(233,213,255,0.7)'; g.font = '600 12px -apple-system, Helvetica, Arial, sans-serif'; g.fillText('NEXT', cx, cy - R * 0.2);
      g.fillStyle = nx.c; g.font = '700 16px -apple-system, Helvetica, Arial, sans-serif'; g.fillText(nx.k.replace(' (sample)', ''), cx, cy - R * 0.02);
      g.fillStyle = '#fff'; g.font = '800 26px -apple-system, Helvetica, Arial, sans-serif'; g.fillText(`in ${hh}h ${String(mm).padStart(2, '0')}m`, cx, cy + R * 0.2);
      g.fillStyle = 'rgba(233,213,255,0.85)'; g.font = '700 30px -apple-system, Helvetica, Arial, sans-serif';
      g.fillText(now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }), cx, H * 0.1 + 16);
      g.font = '500 12px -apple-system, Helvetica, Arial, sans-serif'; g.fillStyle = 'rgba(233,213,255,0.6)';
      let ly = cy + R * 1.38;
      const leg = [['#6CE5D8', 'Market'], ['#C084FC', 'Bots on'], ['#FF6FB0', 'Fed'], ['#4C9BFF', 'Earnings']];
      leg.forEach(([c, k], i) => { const x = Wd / 2 + (i - 1.5) * 78; g.fillStyle = c; g.beginPath(); g.arc(x - 22, ly, 4, 0, 6.283); g.fill(); g.fillStyle = 'rgba(233,213,255,0.75)'; g.textAlign = 'left'; g.fillText(k, x - 14, ly); });
    },
  };
}

/* ========================================================================== 6 SOLAR SYSTEM (three.js) */
function m6(st) {
  const T = three(st), { scene, cam } = T;
  const card = el('div', 'm-card'); st.appendChild(card);
  const labels = AREAS.map((a) => { const l = el('div', 'm-label', a.k); l.style.color = a.c; st.appendChild(l); return l; });
  const sys = new THREE.Group(); scene.add(sys);
  const tl = new THREE.TextureLoader(); const sunT = tl.load(LOGO); sunT.colorSpace = THREE.SRGBColorSpace;
  const glow = glowTexture();
  const sunG = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0xa855f7, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false })); sunG.scale.set(5, 5, 1); sys.add(sunG);
  const sun = new THREE.Sprite(new THREE.SpriteMaterial({ map: sunT, transparent: true, depthWrite: false })); sun.scale.set(2.1, 2.1, 1); sys.add(sun);
  const PL = AREAS.map((a, i) => {
    const rad = 2.4 + i * 1.05, size = [0.32, 0.36, 0.42, 0.3, 0.34][i], speed = [0.55, 0.42, 0.3, 0.24, 0.18][i];
    const ring = new THREE.Mesh(new THREE.RingGeometry(rad - 0.008, rad + 0.008, 128), new THREE.MeshBasicMaterial({ color: 0xa855f7, transparent: true, opacity: 0.35, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; sys.add(ring);
    const m = new THREE.Mesh(new THREE.SphereGeometry(size, 32, 24), new THREE.MeshStandardMaterial({ color: a.c, emissive: a.c, emissiveIntensity: 0.55, roughness: 0.5 }));
    const g2 = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: a.c, blending: THREE.AdditiveBlending, transparent: true, opacity: 0.7, depthWrite: false })); g2.scale.set(size * 5, size * 5, 1); m.add(g2);
    sys.add(m);
    const moons = [];
    if (a.k === 'Data') for (let k = 0; k < 10; k++) { const mo = new THREE.Mesh(new THREE.SphereGeometry(0.06, 12, 8), new THREE.MeshBasicMaterial({ color: 0xdbeafe })); m.add(mo); moons.push({ mo, r: 0.62 + (k % 3) * 0.14, s: 1.2 + k * 0.17, p: k * 0.63, tilt: (k % 4) * 0.4 - 0.6 }); }
    return { a, m, rad, speed, ph: i * 2.4, moons };
  });
  scene.add(new THREE.AmbientLight(0xffffff, 0.35)); const pl = new THREE.PointLight(0xe9d5ff, 60, 40); scene.add(pl);
  let rotY = 0, tilt = 0.55, drag = null, focus = -1, fk = 0, ft = 0, vel = 0;
  const base = new THREE.Vector3(), wp = new THREE.Vector3(), ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  st.addEventListener('pointerdown', (e) => { CLAIM = true; drag = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY }; vel = 0; });
  st.addEventListener('pointermove', (e) => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; rotY += dx * 0.008; vel = dx * 0.008; tilt = clamp(tilt + dy * 0.004, 0.1, 1.25); });
  st.addEventListener('pointerup', (e) => {
    if (!drag) return; const moved = Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0); drag = null; if (moved > 9) return;
    const b = st.getBoundingClientRect(); ndc.set(((e.clientX - b.left) / b.width) * 2 - 1, -((e.clientY - b.top) / b.height) * 2 + 1);
    ray.setFromCamera(ndc, cam);
    let hit = -1, bd = 1e9; PL.forEach((p, i) => { p.m.getWorldPosition(wp); const d = ray.ray.distanceToPoint(wp); if (d < Math.max(0.7, p.m.geometry.parameters.radius * 2.2) && d < bd) { bd = d; hit = i; } });
    if (hit < 0 || hit === focus) { focus = -1; card.classList.remove('on'); return; }
    focus = hit; ft = 0; const a = PL[hit].a;
    card.style.setProperty('--c', a.c);
    card.innerHTML = `<div class="k">Planet ${hit + 1}</div><div class="t">${a.k}</div><div class="s">${a.k === 'Data' ? 'The 10 moons are the 10 data hubs. Tap again to zoom out.' : 'Tap it again to zoom out, or it opens here in the real app.'}</div>`;
    card.classList.add('on');
  });
  st.addEventListener('pointercancel', () => { drag = null; });
  return {
    fit: T.fit,
    frame(t, dt, rt) {
      if (!drag) { vel *= Math.pow(0.05, rt); rotY += vel + (REDUCE ? 0 : dt * 0.05); }
      sys.rotation.y = rotY;
      PL.forEach((p) => { const a = p.ph + t * p.speed; p.m.position.set(Math.cos(a) * p.rad, 0, Math.sin(a) * p.rad); p.moons.forEach((o) => { const b = o.p + t * o.s; o.mo.position.set(Math.cos(b) * o.r, Math.sin(b) * o.r * o.tilt, Math.sin(b) * o.r); }); });
      fk = lerp(fk, focus >= 0 ? 1 : 0, 1 - Math.pow(0.03, rt));
      const far = 15 * Math.max(1, 0.85 / cam.aspect); base.set(0, Math.sin(tilt) * far, Math.cos(tilt) * far);
      if (focus >= 0) { ft += rt; PL[focus].m.getWorldPosition(wp); }
      const look = new THREE.Vector3().copy(wp).multiplyScalar(fk);
      const out = new THREE.Vector3(wp.x, 0, wp.z).normalize(); const close = new THREE.Vector3().copy(wp).addScaledVector(out, 2.6).add(new THREE.Vector3(0, 1.5, 0));
      cam.position.copy(base).lerp(close, fk); cam.lookAt(look);
      const b = st.getBoundingClientRect();
      PL.forEach((p, i) => { p.m.getWorldPosition(wp); wp.project(cam); const l = labels[i]; const vis = wp.z < 1 && (focus < 0 || focus === i); l.style.opacity = vis ? 1 : 0; l.style.left = ((wp.x + 1) / 2 * b.width) + 'px'; l.style.top = ((1 - wp.y) / 2 * b.height + 22) + 'px'; });
      T.r.render(scene, cam);
    },
    stop() { focus = -1; card.classList.remove('on'); },
  };
}

/* ========================================================================== 7 THE HIVE */
const FINDS = [
  { t: 'Fed minutes mention a pause', to: 'Data' }, { t: 'Chip maker raised its outlook in a 10-Q', to: 'Data' },
  { t: 'Big jobs report Friday 8:30 AM', to: 'Plan' }, { t: 'NQ swept the overnight high', to: 'Trading' },
  { t: 'Payout window opens next week', to: 'Money' }, { t: 'Treasury yields fell for 3 days', to: 'Trading' },
  { t: 'New client asked for a quote', to: 'Plan' }, { t: 'Volatility index at a 2-month low', to: 'Trading' },
];
const SP_COL = ['#6CE5D8', '#FF9F1C', '#FF4D5E', '#E9D5FF', '#4C9BFF', '#8CD9AE'];
function hive(C, withDoors) {
  const DOORS = withDoors ? ['Trading', 'Money', 'Data', 'Plan'].map((k) => ({ k, c: AREAS.find((a) => a.k === k).c, pulse: 0 })) : [];
  let fi = 0;
  const spawn = (s, first) => {
    s.x = first ? Math.random() * C.W : Math.random() * C.W; s.y = first ? Math.random() * C.H * 0.7 : -20;
    s.find = FINDS[fi++ % FINDS.length]; s.door = withDoors ? DOORS.findIndex((d) => d.k === s.find.to) : -1;
    s.wx = Math.random() * C.W; s.wy = Math.random() * C.H; s.ang = Math.PI / 2; s.ph = Math.random() * 6;
  };
  const SP = SP_COL.map((c, i) => { const s = { c, sz: [1.25, 0.9, 1.0, 1.15, 0.85, 1.05][i], v: [38, 62, 80, 44, 70, 52][i] }; spawn(s, true); return s; });
  const doorPos = (i) => ({ x: C.W * (0.14 + i * 0.24), y: C.H - 70 });
  return {
    SP, DOORS, doorPos,
    step(t, dt) {
      const g = C.g;
      for (const s of SP) {
        let tx = s.wx, ty = s.wy;
        if (s.door >= 0) { const p = doorPos(s.door); tx = p.x; ty = p.y; } else if (Math.hypot(tx - s.x, ty - s.y) < 30) { s.wx = 30 + Math.random() * (C.W - 60); s.wy = 60 + Math.random() * (C.H - 140); }
        const want = Math.atan2(ty - s.y, tx - s.x) + Math.sin(t * 1.7 + s.ph) * 0.5;
        let da = want - s.ang; while (da > Math.PI) da -= 2 * Math.PI; while (da < -Math.PI) da += 2 * Math.PI;
        s.ang += da * Math.min(1, dt * 3); s.x += Math.cos(s.ang) * s.v * dt; s.y += Math.sin(s.ang) * s.v * dt; s.ph += dt * s.v * 0.22;
        if (s.door >= 0 && Math.hypot(tx - s.x, ty - s.y) < 16) { DOORS[s.door].pulse = 1; spawn(s, false); }
        if (s.x < -40 || s.x > C.W + 40 || s.y > C.H + 40) spawn(s, false);
      }
      DOORS.forEach((d, i) => {
        const p = doorPos(i); d.pulse = Math.max(0, d.pulse - dt * 1.5);
        g.strokeStyle = hexA(d.c, 0.5 + d.pulse * 0.5); g.lineWidth = 1.5 + d.pulse * 2; g.fillStyle = hexA(d.c, 0.08 + d.pulse * 0.3);
        g.beginPath(); g.roundRect(p.x - 34, p.y - 30, 68, 62, [30, 30, 8, 8]); g.fill(); g.stroke();
        g.fillStyle = '#fff'; g.font = '700 11.5px -apple-system, Helvetica, Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(d.k, p.x, p.y + 4);
      });
      for (const s of SP) {
        g.strokeStyle = hexA(s.c, 0.12); g.lineWidth = 1; g.beginPath(); g.moveTo(s.x, s.y); g.lineTo(s.x - Math.cos(s.ang) * 40, s.y - Math.sin(s.ang) * 40); g.stroke();
        drawSpider(g, s.x, s.y, s.ang, s.sz * 1.6, s.c, s.ph, withDoors ? s.c : null);
      }
    },
  };
}
function m7(st) {
  const C = canvasIn(st), S = stars(40, 9); let H = null;
  const card = el('div', 'm-card'); st.appendChild(card); let cardT = 0;
  st.addEventListener('pointerup', (e) => {
    if (PAGED || !H) return; const q = local(st, e);
    let hit = null, bd = 40; for (const s of H.SP) { const d = Math.hypot(s.x - q.x, s.y - q.y); if (d < bd) { bd = d; hit = s; } }
    if (!hit) { card.classList.remove('on'); return; }
    card.style.setProperty('--c', hit.c);
    card.innerHTML = `<div class="k">Spider find · going to ${hit.find.to}</div><div class="t">${hit.find.t}</div><div class="s">Sample find. In the real Home the card opens the full source.</div>`;
    card.classList.add('on'); cardT = 3.5;
  });
  return {
    get spiders() { return H ? H.SP : []; },
    fit() { C.fit(); if (!H) H = hive(C, true); },
    frame(t, dt, rt) {
      if (cardT > 0) { cardT -= rt; if (cardT <= 0) card.classList.remove('on'); }
      const g = C.g; g.fillStyle = '#000'; g.fillRect(0, 0, C.W, C.H);
      g.strokeStyle = 'rgba(168,85,247,0.08)'; g.lineWidth = 1;           // a faint web behind
      const cx = C.W / 2, cy = C.H * 0.35;
      for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a) * C.H, cy + Math.sin(a) * C.H); g.stroke(); }
      for (let r = 40; r < C.H; r += 46) { g.beginPath(); g.arc(cx, cy, r, 0, 6.283); g.stroke(); }
      drawStars(g, S, C.W, C.H, t);
      H.step(t, dt);
    },
  };
}

/* ========================================================================== 8 ASK BAR */
const CHIPS = {
  morning: ["Today's plan", 'When does NQ open?', 'News overnight'],
  market: ['Open Trading', 'How is NQ doing?', 'Next event today'],
  evening: ['How did today go?', "Tomorrow's events", 'Write in journal'],
};
const ANSWERS = [
  [/trad/i, 'Opening Trading…'], [/nq.*(do|doing)|how is nq/i, 'NQ is up 0.8% today (sample).'], [/fed/i, 'Next Fed day: Wednesday, 2:00 PM ET (sample).'],
  [/plan/i, "Today's plan: 3 things (sample)."], [/open/i, 'NQ opens at 9:30 AM ET.'], [/news/i, '2 big stories overnight (sample).'],
  [/today go/i, 'A calm day. 1 trade, rules kept (sample).'], [/tomorrow/i, 'Tomorrow: jobs report 8:30 AM ET (sample).'], [/journal/i, 'Opening the journal…'],
  [/event/i, 'Next: Fed decision at 2:00 PM ET (sample).'],
];
function m8(st) {
  const C = canvasIn(st), S = stars(60, 5);
  const now = new Date().getHours(), def = now < 9 ? 'morning' : now < 16 ? 'market' : 'evening';
  const box = el('div', 'm8', `<div class="m8-hi">Olympus</div>
    <label class="m8-bar"><input class="m8-txt" aria-label="Ask Olympus" placeholder="What do you need?" autocomplete="off" enterkeyhint="go" style="background:transparent;border:0;outline:0;color:#F7F2FF;font:inherit;font-size:18px;min-width:0"><span class="m8-car"></span></label>
    <div class="m8-ans" aria-live="polite"></div><div class="m8-chips"></div>`);
  const tog = el('div', 'm8-tog'); ['morning', 'market', 'evening'].forEach((k) => { const b = el('button', '', k[0].toUpperCase() + k.slice(1)); b.type = 'button'; b.dataset.k = k; tog.appendChild(b); });
  st.append(box, tog);
  const inp = box.querySelector('input'), ans = box.querySelector('.m8-ans'), chips = box.querySelector('.m8-chips');
  let set = def, demo = 0, typing = null, focusing = false;
  const DEMO = ['open trading', 'how did NQ do?', 'next Fed day?'];
  function setChips(k) { set = k; tog.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.k === k)); chips.innerHTML = ''; CHIPS[k].forEach((c) => { const b = el('button', '', c); b.type = 'button'; b.addEventListener('click', () => { typeIt(c, true); }); chips.appendChild(b); }); }
  function answer(q) { const a = ANSWERS.find(([r]) => r.test(q)); ans.textContent = a ? a[1] : 'I would look that up for you (preview).'; if (/^Opening/.test(ans.textContent)) flash(st, ans.textContent.replace('…', ''), '#A855F7'); }
  function typeIt(text, user) { typing = { text, i: 0, t: 0, hold: 0, user }; ans.textContent = ''; inp.value = ''; }
  tog.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setChips(b.dataset.k); });
  inp.addEventListener('focus', () => { focusing = true; typing = null; inp.value = ''; ans.textContent = ''; });
  inp.addEventListener('blur', () => { focusing = false; });
  inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { answer(inp.value); inp.blur(); } e.stopPropagation(); });
  setChips(def);
  let wait = 0.6;
  return {
    fit: C.fit,
    frame(t, dt, rt) {
      const g = C.g; g.fillStyle = '#000'; g.fillRect(0, 0, C.W, C.H);
      const gr = g.createRadialGradient(C.W / 2, C.H / 2, 0, C.W / 2, C.H / 2, C.W * 0.8); gr.addColorStop(0, 'rgba(88,28,135,0.28)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, C.W, C.H);
      drawStars(g, S, C.W, C.H, t);
      if (focusing) return;
      if (!typing) { wait -= rt; if (wait <= 0) { typeIt(DEMO[demo++ % DEMO.length], false); } return; }
      typing.t += rt;
      if (typing.i < typing.text.length) { if (typing.t > 0.07) { typing.t = 0; typing.i++; inp.value = typing.text.slice(0, typing.i); if (typing.i === typing.text.length) answer(typing.text); } }
      else { typing.hold += rt; if (typing.hold > 2.6) { typing = null; inp.value = ''; ans.textContent = ''; wait = 0.5; } }
    },
  };
}

/* ========================================================================== 9 LIVE WALLPAPER + DOCK */
const ICONS = {
  Trading: '<path d="M3 17l5-5 4 4 8-9"/><path d="M15 7h5v5"/>',
  Money: '<rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/>',
  Data: '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6"/><path d="M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6"/>',
  Plan: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
};
function m9(st) {
  const C = canvasIn(st); let H = null, mode = 'terrain';
  const clock = el('div', 'm9-clock', '<div class="d"></div><div class="t"></div>');
  const dock = el('div', 'm9-dock');
  ['Trading', 'Money', 'Data', 'Plan'].forEach((k) => {
    const c = AREAS.find((a) => a.k === k).c, b = el('button', '', `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[k]}</svg>`);
    b.type = 'button'; b.setAttribute('aria-label', k); b.style.setProperty('--c', c); b.addEventListener('click', () => { if (!PAGED) flash(st, 'Opens ' + k, c); }); dock.appendChild(b);
  });
  const sw = el('button', 'm9-sw', 'Wallpaper: lines'); sw.type = 'button';
  sw.addEventListener('click', () => { mode = mode === 'terrain' ? 'spiders' : 'terrain'; sw.textContent = 'Wallpaper: ' + (mode === 'terrain' ? 'lines' : 'spiders'); });
  st.append(clock, dock, sw);
  const dEl = clock.querySelector('.d'), tEl = clock.querySelector('.t'); let lastMin = -1;
  return {
    fit() { C.fit(); H = hive(C, false); },
    frame(t, dt) {
      const now = new Date();
      if (now.getMinutes() !== lastMin) { lastMin = now.getMinutes(); dEl.textContent = now.toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' }); tEl.textContent = now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }).replace(/\s?[AP]M/i, ''); }
      const g = C.g; g.fillStyle = '#000'; g.fillRect(0, 0, C.W, C.H);
      if (mode === 'terrain') {
        for (let k = 0; k < 22; k++) {        // NQ terrain: stacked ridge lines flowing right, nearer = brighter
          const y0 = C.H * 0.38 + k * (C.H * 0.028), amp = 10 + k * 2.2, z = k / 22;
          g.strokeStyle = k % 5 === 0 ? `rgba(108,229,216,${0.15 + z * 0.5})` : `rgba(168,85,247,${0.12 + z * 0.55})`; g.lineWidth = 0.8 + z * 1.2;
          g.beginPath();
          for (let x = -10; x <= C.W + 10; x += 8) { const v = Math.sin(x * 0.012 + t * 0.6 + k * 0.35) * amp + Math.sin(x * 0.033 - t * 0.9 + k) * amp * 0.35 + Math.sin(x * 0.004 + k * 0.2) * amp * 1.4; x === -10 ? g.moveTo(x, y0 - v) : g.lineTo(x, y0 - v); }
          g.stroke();
        }
      } else { H.step(t, dt); }
      const gr = g.createLinearGradient(0, 0, 0, C.H * 0.35); gr.addColorStop(0, 'rgba(0,0,0,0.6)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, C.W, C.H * 0.35);
    },
  };
}

/* ========================================================================== THE PAGER */
const IDEAS = [
  { name: 'Hold to Open', line: 'A black screen and the logo. Hold anywhere, slide to an area, let go.', hint: 'Press and hold anywhere', make: m1 },
  { name: 'The Orb', line: 'A glass ball with the 5 areas. Spin it; tap the glowing face.', hint: 'Drag to spin · tap to dive in', make: m2 },
  { name: 'Stories', line: 'Your day as 4 full-screen stories that play by themselves.', hint: '', make: m3 },
  { name: 'Elevator', line: 'One tall tower, one floor per area. Swipe up and down.', hint: 'Swipe up / down · or tap a floor', make: m4 },
  { name: 'Day Clock', line: 'One 24-hour dial: market hours, events, a countdown.', hint: 'Tap a colored ring or dot', make: m5 },
  { name: 'Solar System', line: 'The logo is the sun; the areas orbit. Data has 10 moons.', hint: 'Drag to turn · tap a planet', make: m6 },
  { name: 'The Hive', line: 'Spiders carry what they find into the area doors.', hint: 'Tap a spider to see its find', make: m7 },
  { name: 'Ask Bar', line: 'Just one line: type or tap what you need.', hint: 'Tap a chip, or type', make: m8 },
  { name: 'Live Wallpaper', line: 'A living lock screen: clock, date, 4 icons. Tap an icon.', hint: '', make: m9 },
];
const HEART = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 20s-7-4.4-9.2-9A5 5 0 0 1 12 6a5 5 0 0 1 9.2 5C19 15.6 12 20 12 20z"/></svg>';
const KEY = 'ren.homepicks';
let picks = []; try { picks = JSON.parse(localStorage.getItem(KEY) || '[]').filter((n) => n >= 1 && n <= 9); } catch (e) { picks = []; }
const track = $('track'), dots = $('dots'), pager = $('pager');
const views = IDEAS.map((idea, i) => {
  const n = i + 1, s = el('section', 'hi-slide');
  s.setAttribute('aria-roledescription', 'slide'); s.setAttribute('aria-label', `${n} of 9: ${idea.name}`);
  s.innerHTML = `<header class="hi-head"><div class="hi-num">${n}</div><div class="hi-tt"><h2>${idea.name}</h2><p>${idea.line}</p></div>
    <button type="button" class="hi-heart" aria-pressed="false" aria-label="Heart idea ${n}">${HEART}</button></header>
    <div class="hi-stage" data-i="${i}"><span class="hi-tag">Preview · sample text</span>${idea.hint ? `<span class="hi-hint">${idea.hint}</span>` : ''}</div>`;
  track.appendChild(s);
  const d = el('button', 'hi-dot'); d.type = 'button'; d.setAttribute('role', 'tab'); d.setAttribute('aria-label', `Idea ${n}: ${idea.name}`); d.addEventListener('click', () => go(i)); dots.appendChild(d);
  s.querySelector('.hi-heart').addEventListener('click', () => toggle(n));
  return { s, st: s.querySelector('.hi-stage'), m: null, dot: d, heart: s.querySelector('.hi-heart'), fitted: false };
});
function toggle(n) {
  picks = picks.includes(n) ? picks.filter((x) => x !== n) : [...picks, n].sort((a, b) => a - b);
  try { localStorage.setItem(KEY, JSON.stringify(picks)); } catch (e) { /* private mode: still works for this visit */ }
  paintPicks();
}
function paintPicks() {
  views.forEach((v, i) => { const on = picks.includes(i + 1); v.heart.setAttribute('aria-pressed', on); v.dot.classList.toggle('fav', on); });
  $('picks').textContent = picks.length ? picks.join(', ') : 'none yet: tap ♡';
  $('copy').disabled = !picks.length;
}
function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('on'), 1600); }
$('copy').addEventListener('click', async () => {
  const text = 'Home picks: ' + picks.join(', ');
  let ok = false;
  try { await navigator.clipboard.writeText(text); ok = true; } catch (e) {
    try { const ta = el('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0'; D.body.appendChild(ta); ta.select(); ok = D.execCommand('copy'); ta.remove(); } catch (e2) { ok = false; }
  }
  toast(ok ? 'Copied: ' + text : text);
});
paintPicks();

let cur = -1;
function ensure(i) {
  const v = views[i]; if (!v) return null;
  if (!v.m) { try { v.m = IDEAS[i].make(v.st); } catch (e) { console.warn('mockup', i + 1, e); v.m = { frame() {}, fit() {} }; } }
  if (!v.fitted) { v.m.fit(); v.fitted = true; }
  return v.m;
}
function go(i, instant) {
  i = clamp(i, 0, views.length - 1);
  if (cur >= 0 && cur !== i && views[cur].m && views[cur].m.stop) views[cur].m.stop();
  cur = i; track.classList.toggle('drag', !!instant); track.style.transform = `translateX(${-i * 100}vw)`;
  views.forEach((v, j) => { v.dot.classList.toggle('on', j === i); v.dot.setAttribute('aria-selected', j === i); v.s.setAttribute('aria-hidden', j !== i); });
  $('prev').disabled = i === 0; $('next').disabled = i === views.length - 1;
  ensure(i);
  try { history.replaceState(null, '', '#' + (i + 1)); } catch (e) { /* */ }
}
$('prev').addEventListener('click', () => go(cur - 1));
$('next').addEventListener('click', () => go(cur + 1));
W.addEventListener('keydown', (e) => { if (e.target.closest && e.target.closest('input')) return; if (e.key === 'ArrowRight') go(cur + 1); if (e.key === 'ArrowLeft') go(cur - 1); });

/* swipe: anywhere, unless the mockup claimed the gesture (spin, hold, vertical swipe) */
let sw = null;
pager.addEventListener('pointerdown', (e) => { CLAIM = false; PAGED = false; if (e.target.closest('button,input')) { sw = null; return; } sw = { x: e.clientX, y: e.clientY, t: performance.now(), on: false, id: e.pointerId }; }, true);
pager.addEventListener('pointermove', (e) => {
  if (!sw || CLAIM || e.pointerId !== sw.id) return; const dx = e.clientX - sw.x, dy = e.clientY - sw.y;
  if (!sw.on && Math.abs(dx) > 14 && Math.abs(dx) > Math.abs(dy) * 1.3) sw.on = true;
  if (sw.on) { track.classList.add('drag'); const edge = (cur === 0 && dx > 0) || (cur === views.length - 1 && dx < 0) ? 0.3 : 1; track.style.transform = `translateX(calc(${-cur * 100}vw + ${dx * edge}px))`; }
}, true);
const end = (e) => {
  if (!sw || e.pointerId !== sw.id) return; const dx = e.clientX - sw.x, fast = Math.abs(dx) / Math.max(1, performance.now() - sw.t) > 0.5;
  track.classList.remove('drag');
  if (sw.on && !CLAIM && (Math.abs(dx) > W.innerWidth * 0.22 || (fast && Math.abs(dx) > 40))) { PAGED = true; go(cur + (dx < 0 ? 1 : -1)); }
  else if (sw.on) { PAGED = true; go(cur); }
  sw = null;
};
pager.addEventListener('pointerup', end, true);
pager.addEventListener('pointercancel', (e) => { if (sw) { track.classList.remove('drag'); go(cur); sw = null; } }, true);

W.addEventListener('resize', () => { views.forEach((v) => { v.fitted = false; }); ensure(cur); go(cur, true); });

/* one loop, only the mockup on screen; ambient time frozen under reduced motion (rt = real time, for gestures) */
let last = performance.now(), T = 0, raf = 0;
function loop(now) {
  raf = requestAnimationFrame(loop);
  const rt = Math.min(0.05, (now - last) / 1000); last = now; T += REDUCE ? 0 : rt;
  const v = views[cur]; if (v && v.m) { try { v.m.frame(T, REDUCE ? 0 : rt, rt); } catch (e) { console.warn(e); } }
}
D.addEventListener('visibilitychange', () => { if (D.hidden) { cancelAnimationFrame(raf); raf = 0; } else if (!raf) { last = performance.now(); raf = requestAnimationFrame(loop); } });
const start = clamp((parseInt(location.hash.slice(1), 10) || 1) - 1, 0, 8);
go(start, true);
raf = requestAnimationFrame(loop);
W.HOMEIDEAS = { go, get cur() { return cur; }, views, get picks() { return picks.slice(); } };
