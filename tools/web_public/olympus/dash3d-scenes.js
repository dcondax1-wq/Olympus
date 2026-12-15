// OLYMPUS DASH 3D scenes (tools/web_public/olympus/dash3d-scenes.js, night-dash3dB 2026-12-07). ES module, three r160 (../jarvis/three.module.min.js),
// imported ONLY by olympus/dash3d.js after the first paint, when its host nears the screen and the look allows 3D. OLYMPUS NIGHT: black, violet
// #7a7d80 glow, gold #f1c14b, mint #77db89. Every number drawn comes from dash3d-data.js (the JSON / the numbers the page already has).
//
//   mount(el, ctx) -> { info(), dispose() } | null (no WebGL context: the loader draws the 2D picture)
//   one renderer per host (alpha, low-power, pixel ratio <= 1.75, 2 on ULTRA); the loop sleeps while the host is off screen, the tab is hidden or
//   the kit says covered / idle gap (OLYMPUS.frameGap); reduced motion = drawn once and still (a tap redraws).
//   step-down on slow frames: < 24 fps over 2 s -> pixel ratio 1 + half the particles -> 30 fps cap -> the 2D picture (ctx.fallback('slow'))
//   taps: drag turns the scene, a short tap picks (raycast) and the caption (.d3-cap) names the thing with its real numbers + an Open link
import * as THREE from '../jarvis/three.module.min.js';
import * as DATA from './dash3d-data.js';

const C = DATA.COLORS;
const col = (h) => new THREE.Color(h);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

// ------------------------------------------------------------------------------------------------ small shared pieces
let glowTex = null;
function glow() {
  if (glowTex) return glowTex;
  const n = 64, c = document.createElement('canvas'); c.width = c.height = n;
  const g = c.getContext('2d'), gr = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, n, n);
  glowTex = new THREE.CanvasTexture(c); glowTex.colorSpace = THREE.SRGBColorSpace;
  return glowTex;
}
const ADD = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };

/** a text label as a sprite (canvas texture), height in scene units */
function label(text, o) {
  o = o || {};
  const fs = 44, pad = 18, c = document.createElement('canvas'), g = c.getContext('2d');
  const font = `${o.weight || 600} ${fs}px -apple-system, system-ui, "Segoe UI", Roboto, sans-serif`;
  g.font = font; const tw = Math.ceil(g.measureText(text).width);
  c.width = Math.min(1024, tw + pad * 2); c.height = fs + pad * 1.4;
  g.font = font; g.textBaseline = 'middle';
  if (o.bg !== false) { g.fillStyle = 'rgba(6,9,12,.72)'; roundRect(g, 1, 1, c.width - 2, c.height - 2, 16); g.fill(); g.strokeStyle = o.line || 'rgba(122,125,128,.7)'; g.lineWidth = 2; g.stroke(); }
  g.fillStyle = o.color || C.ink; g.fillText(text, pad, c.height / 2 + 1);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 2;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, depthTest: o.depthTest !== false }));
  const h = o.h || 0.32; s.scale.set(h * c.width / c.height, h, 1); s.renderOrder = 5;
  return s;
}
function roundRect(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }

/** a drifting particle field (one draw): n points in a shell, violet with a little gold; setLevel(q) halves it on slow phones */
function field(n, r0, r1, seed) {
  let s = seed || 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const pos = new Float32Array(n * 3), cl = new Float32Array(n * 3), v = col(C.violet), gd = col(C.gold), w = col('#bfc2c5');
  for (let i = 0; i < n; i++) {
    const u = rnd() * 2 - 1, a = rnd() * Math.PI * 2, r = r0 + (r1 - r0) * Math.cbrt(rnd()), q = Math.sqrt(1 - u * u);
    pos[i * 3] = r * q * Math.cos(a); pos[i * 3 + 1] = r * u * 0.6; pos[i * 3 + 2] = r * q * Math.sin(a);
    const c = rnd() < 0.15 ? gd : rnd() < 0.3 ? w : v, k = 0.35 + rnd() * 0.65;
    cl[i * 3] = c.r * k; cl[i * 3 + 1] = c.g * k; cl[i * 3 + 2] = c.b * k;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(cl, 3));
  const pts = new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.09, map: glow(), vertexColors: true, sizeAttenuation: true, ...ADD }));
  pts.userData.setLevel = (q) => geo.setDrawRange(0, q >= 1 ? Math.floor(n / 2) : n);
  return pts;
}

function caption(el, o) {
  const cap = el.querySelector('.d3-cap'); if (!cap) return;
  cap.textContent = '';
  if (!o) { cap.removeAttribute('data-on'); return; }
  cap.setAttribute('data-on', '1');
  const t = document.createElement('b'); t.textContent = o.title; cap.appendChild(t);
  if (o.line) { const s = document.createElement('span'); s.textContent = o.line; cap.appendChild(s); }
  if (o.href || o.onOpen) {
    const a = document.createElement('a'); a.className = 'd3-open'; a.textContent = (o.open || 'Open') + ' ›';
    a.href = o.href || '#';
    if (o.onOpen) a.addEventListener('click', (e) => { e.preventDefault(); o.onOpen(); });
    cap.appendChild(a);
  }
}
function summary(el, text) {
  let s = el.querySelector('.d3-sum');
  if (!s) { s = document.createElement('p'); s.className = 'd3-sum'; el.insertBefore(s, el.querySelector('.d3-cap')); }
  s.textContent = text;
}

// ------------------------------------------------------------------------------------------------ the core every scene shares
function core(el, ctx, opt) {
  const stage = el.querySelector('.d3-stage'); if (!stage) return null;
  const O = ctx.O || window.OLYMPUS || null;
  // day-olyperf: OlyPerf (olympus/perf.js) caps the pixel ratio by tier and the loop rides its ONE shared loop (never while hidden / off screen)
  const PF = window.OlyPerf, NEXT = PF && PF.frame ? (f) => PF.frame(f, stage) : (f) => requestAnimationFrame(f);
  let pr = Math.min(window.devicePixelRatio || 1, ctx.ultra ? 2 : 1.75, PF ? PF.dpr() : 9);
  const canvas = document.createElement('canvas'); canvas.className = 'd3-cv'; canvas.setAttribute('aria-hidden', 'true');
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, antialias: pr < 2, alpha: true, powerPreference: 'low-power' }); } catch (e) { return null; }
  if (!renderer || !renderer.getContext()) return null;
  renderer.setPixelRatio(pr); renderer.setClearColor(0x000000, 0); renderer.outputColorSpace = THREE.SRGBColorSpace;
  stage.appendChild(canvas);
  const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x05030a, opt.fog || 0.03);
  const camera = new THREE.PerspectiveCamera(opt.fov || 40, 1, 0.1, 200);
  const root = new THREE.Group(); scene.add(root);
  const still = !!ctx.still, ticks = [], picks = [];
  let w = 0, h = 0, raf = 0, last = 0, onScreen = true, dead = false, dirty = true, minGap = 0, quality = 0;
  let yaw = 0, yawV = 0, drag = null, frames = 0, winT = 0, slowWins = 0, drawn = 0;

  function size() {
    const r = stage.getBoundingClientRect(), nw = Math.max(1, Math.round(r.width)), nh = Math.max(1, Math.round(r.height));
    if (nw === w && nh === h) return;
    w = nw; h = nh; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
    if (opt.onSize) opt.onSize(w, h);
    dirty = true; kick();
  }
  const ro = window.ResizeObserver ? new ResizeObserver(size) : null; if (ro) ro.observe(stage); else window.addEventListener('resize', size);
  const io = window.IntersectionObserver ? new IntersectionObserver((es) => { onScreen = es[es.length - 1].isIntersecting; kick(); }) : null;
  if (io) io.observe(stage);

  // ---- touch: drag turns, a short tap picks
  const ray = new THREE.Raycaster(); ray.params.Points.threshold = opt.pointHit || 0.22;
  const ndc = new THREE.Vector2();
  function pick(x, y) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hits = ray.intersectObjects(picks, true);
    if (opt.onPick) opt.onPick(hits);
    dirty = true; kick();
  }
  canvas.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, x0: e.clientX, t: performance.now(), moved: 0 }; });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x; drag.x = e.clientX; drag.moved = Math.max(drag.moved, Math.abs(e.clientX - drag.x0), Math.abs(e.clientY - drag.y));
    if (drag.moved > 6) { yaw += dx * 0.009; yawV = dx * 0.009; dirty = true; kick(); }
  });
  const up = (e) => { if (!drag) return; const d = drag; drag = null; if (d.moved <= 8 && performance.now() - d.t < 600) pick(e.clientX, e.clientY); };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', () => { drag = null; });
  canvas.style.touchAction = 'pan-y';
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (!dead) ctx.fallback('context lost'); });

  // ---- the loop
  function hidden() { try { return (O && O.hidden && O.hidden()) || document.hidden; } catch (e) { return document.hidden; } }
  function kick() { if (!raf && !dead) raf = NEXT(frame); }
  function frame(now) {
    raf = 0; if (dead) return;
    if (still) { if (dirty) { size(); run(0, now / 1000); renderer.render(scene, camera); dirty = false; drawn++; } return; }
    if (!onScreen || hidden()) return;          // woken again by the observer / visibilitychange
    kitGap = 0; try { if (O && O.frameGap) kitGap = O.frameGap() || 0; } catch (e) { /* kit optional */ }
    const gap = Math.max(minGap, kitGap);
    if (gap && now - last < gap - 2) { raf = NEXT(frame); return; }
    const dt = last ? Math.min(0.1, (now - last) / 1000) : 0.016; last = now;
    run(dt, now / 1000);
    renderer.render(scene, camera); drawn++;
    watch(dt);
    raf = NEXT(frame);
  }
  function run(dt, t) {
    if (!drag) { yawV *= 0.92; yaw += yawV * 0.2; }
    for (let i = 0; i < ticks.length; i++) ticks[i](dt, t, yaw);
  }
  let kitGap = 0;
  function watch(dt) {                           // the step-down: 2 s windows, judged against the frame rate the kit asked for
    frames++; winT += dt;
    if (winT < 2) return;
    const fps = frames / winT, gapAll = Math.max(minGap, kitGap), expect = gapAll ? 1000 / gapAll : 60;
    frames = 0; winT = 0;
    if (drag || fps >= Math.min(24, expect * 0.75)) { slowWins = 0; return; }
    if (++slowWins < 2) return;
    slowWins = 0; quality++;
    const q = api.onQuality || opt.onQuality;
    if (quality === 1) { pr = 1; renderer.setPixelRatio(1); w = 0; size(); if (q) q(1); }
    else if (quality === 2) { minGap = 33; if (q) q(2); }
    else if (!ctx.keep3d) ctx.fallback('slow');
    el.setAttribute('data-d3-q', String(quality));
  }
  const vis = () => kick(); document.addEventListener('visibilitychange', vis);

  const api = {
    THREE, scene, camera, root, renderer, picks, still,
    tick(fn) { ticks.push(fn); },
    redraw() { dirty = true; kick(); },
    /** a world point -> page coordinates (the tests tap a building / a card where it really is) */
    where(v) { const q = v.clone().project(camera), r = canvas.getBoundingClientRect(); return { x: r.left + (q.x + 1) / 2 * r.width, y: r.top + (1 - q.y) / 2 * r.height, front: q.z < 1 }; },
    start() { size(); dirty = true; kick(); },
    info() { return { w, h, pr, quality, drawn, still, calls: renderer.info.render.calls, tris: renderer.info.render.triangles }; },
    dispose() {
      dead = true; if (raf) { if (typeof raf === 'function') raf(); else cancelAnimationFrame(raf); } raf = 0;
      if (ro) ro.disconnect(); if (io) io.disconnect(); document.removeEventListener('visibilitychange', vis);
      scene.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        const m = o.material; (Array.isArray(m) ? m : m ? [m] : []).forEach((x) => { if (x.map && x.map !== glowTex) x.map.dispose(); x.dispose(); });
      });
      renderer.dispose(); try { renderer.forceContextLoss(); } catch (e) { /* gone */ }
      canvas.remove(); if (opt.onDispose) opt.onDispose();
    }
  };
  return api;
}

// ------------------------------------------------------------------------------------------------ DATA CITY: every live feed a building
async function city(el, ctx) {
  const K = core(el, ctx, { fov: 38, fog: 0.028, onPick: (h) => pickBuilding(h) });
  if (!K) return null;
  const { scene, camera, root } = K;
  scene.add(new THREE.HemisphereLight(0xb9a6ff, 0x120a1c, 1.1));
  const sun = new THREE.DirectionalLight(0xffe2a8, 1.3); sun.position.set(5, 9, 4); scene.add(sun);
  camera.position.set(0, 8.4, 14.6); camera.lookAt(0, 0.6, 0);
  const D = await DATA.feeds(ctx.base);
  if (!D.rows.length) { caption(el, { title: 'No feeds', line: D.err || 'No status card could be read.' }); }
  summary(el, `${D.rows.length} feeds in ${D.districts.length} districts · ${D.fresh} inside their fresh window · taller = fresher · tap a building`);
  // the ground: a dark disc, a violet polar grid, a gold rim
  const ground = new THREE.Mesh(new THREE.CircleGeometry(7.4, 64), new THREE.MeshLambertMaterial({ color: 0x0b0712 }));
  ground.rotation.x = -Math.PI / 2; root.add(ground);
  const grid = new THREE.PolarGridHelper(7.2, 12, 6, 64, 0x3e255e, 0x2a1940); grid.position.y = 0.01; root.add(grid);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(7.4, 0.035, 6, 96), new THREE.MeshBasicMaterial({ color: col(C.gold) }));
  rim.rotation.x = Math.PI / 2; root.add(rim);
  // the buildings: one InstancedMesh (body) + one for the glowing roofs; districts on a ring, each a little grid
  const rows = D.rows, n = Math.max(1, rows.length);
  const body = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0), new THREE.MeshLambertMaterial({ color: 0xffffff }), n);
  const roof = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 0.06, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, ...ADD, opacity: 0.95 }), n);
  const spots = [], m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(), p = new THREE.Vector3(), tmp = new THREE.Color();
  const nd = Math.max(1, D.districts.length), R = nd === 1 ? 0 : 4.0;
  D.districts.forEach((name, k) => {
    const list = rows.filter((r) => r.district === name), cols = Math.ceil(Math.sqrt(list.length)), a = (k / nd) * Math.PI * 2 - Math.PI / 2;
    const cx = R * Math.cos(a), cz = R * Math.sin(a), gap = 0.62;
    list.forEach((r, j) => {
      const gx = (j % cols) - (cols - 1) / 2, gz = Math.floor(j / cols) - (Math.ceil(list.length / cols) - 1) / 2;
      spots.push({ r, x: cx + gx * gap, z: cz + gz * gap, h: r.h, cur: ctx.still ? r.h : 0.01 });
    });
    const tag = label(name, { h: 0.34, color: C.gold, line: 'rgba(241,193,75,.6)' });
    tag.position.set(cx * 1.12, 1.1 + Math.ceil(list.length / cols) * 0.1, cz * 1.12); root.add(tag);
  });
  const place = () => {
    spots.forEach((s, i) => {
      p.set(s.x, 0, s.z); sc.set(0.44, Math.max(0.01, s.cur), 0.44); m4.compose(p, q, sc); body.setMatrixAt(i, m4);
      p.set(s.x, Math.max(0.01, s.cur), s.z); sc.set(0.46, 1, 0.46); m4.compose(p, q, sc); roof.setMatrixAt(i, m4);
    });
    body.instanceMatrix.needsUpdate = true; roof.instanceMatrix.needsUpdate = true;
  };
  spots.forEach((s, i) => {
    const c = DATA.levelColor(s.r.level);
    tmp.set(c).lerp(col('#131619'), s.r.fresh === null ? 0.75 : 0.55 - 0.35 * s.r.fresh); body.setColorAt(i, tmp);
    tmp.set(c).multiplyScalar(s.r.live ? 1 : 0.45); roof.setColorAt(i, tmp);
  });
  body.count = roof.count = spots.length; place();
  if (body.instanceColor) body.instanceColor.needsUpdate = true; if (roof.instanceColor) roof.instanceColor.needsUpdate = true;
  root.add(body, roof); K.picks.push(body);
  // the live feeds breathe: motes rise from every building still inside its fresh window
  const live = spots.filter((s) => s.r.live), M = Math.min(240, live.length * 14), mp = new Float32Array(M * 3), seed = new Float32Array(M);
  let motes = null;
  if (M) {
    for (let i = 0; i < M; i++) { const s = live[i % live.length]; mp[i * 3] = s.x + (Math.random() - 0.5) * 0.4; mp[i * 3 + 2] = s.z + (Math.random() - 0.5) * 0.4; seed[i] = Math.random(); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(mp, 3));
    motes = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.12, map: glow(), color: col(C.mint), ...ADD, opacity: 0.8 }));
    root.add(motes);
  }
  const sky = field(ctx.ultra ? 700 : 420, 9, 16, 3); scene.add(sky);
  // the pick marker: a gold ring under the chosen building + a beam
  const mark = new THREE.Mesh(new THREE.RingGeometry(0.36, 0.46, 32), new THREE.MeshBasicMaterial({ color: col(C.gold), ...ADD, side: THREE.DoubleSide }));
  mark.rotation.x = -Math.PI / 2; mark.visible = false; root.add(mark);
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1, 8, 1, true).translate(0, 0.5, 0), new THREE.MeshBasicMaterial({ color: col(C.gold), ...ADD, opacity: 0.5 }));
  beam.visible = false; root.add(beam);
  let chosen = -1;
  function pickBuilding(hits) {
    const hit = hits.find((x) => x.object === body && x.instanceId != null);
    if (!hit) { chosen = -1; mark.visible = beam.visible = false; caption(el, null); return; }
    chosen = hit.instanceId; const s = spots[chosen], r = s.r;
    mark.position.set(s.x, 0.02, s.z); mark.visible = true; beam.position.set(s.x, s.h, s.z); beam.scale.y = 1.6; beam.visible = true;
    const k = r.kpis.length ? ' · ' + r.kpis.map((x) => `${x.label} ${x.value}`).join(' · ') : '';
    caption(el, { title: `${r.label} · ${r.district}`, line: `Updated ${DATA.ageWords(r.age)}${r.live ? ' (fresh)' : ''} · ${r.status}${k}`, href: r.href, open: 'Open ' + r.name });
  }
  let grow = ctx.still ? 1 : 0;
  K.tick((dt, t, yaw) => {
    root.rotation.y = yaw + (ctx.still ? 0.35 : t * 0.05);
    if (grow < 1) { grow = Math.min(1, grow + dt * 0.7); const e = 1 - Math.pow(1 - grow, 3); spots.forEach((s) => { s.cur = s.h * e; }); place(); }
    if (motes) {
      for (let i = 0; i < M; i++) { const s = live[i % live.length], y = ((t * 0.35 + seed[i]) % 1); mp[i * 3 + 1] = s.h + y * 1.6; }
      motes.geometry.attributes.position.needsUpdate = true; motes.material.opacity = 0.55 + 0.25 * Math.sin(t * 2);
    }
    sky.rotation.y = t * 0.01; rim.material.color.setHSL(0.12, 0.85, 0.55 + 0.08 * Math.sin(t));
    if (beam.visible) beam.scale.y = 1.4 + 0.3 * Math.sin(t * 4);
  });
  K.onQuality = (q2) => sky.userData.setLevel(q2);
  K.start();
  const wp = new THREE.Vector3();
  return { info: () => Object.assign(K.info(), { kind: 'city', feeds: rows.length, districts: D.districts.length, fresh: D.fresh }), dispose: K.dispose,
    where: (i) => { const sp = spots[i]; if (!sp) return null; wp.set(sp.x, sp.cur * 0.6, sp.z); root.localToWorld(wp); return Object.assign(K.where(wp), { label: sp.r.label, href: sp.r.href }); } };
}

// ------------------------------------------------------------------------------------------------ WEBSITES: the pipeline funnel, leads as particles
async function funnel(el, ctx) {
  let stages = DATA.pipe(el.getAttribute('data-d3-read'), document), sh = DATA.shares(stages);
  const K = core(el, ctx, { fov: 36, fog: 0.02, onPick: (h) => pickRing(h) });
  if (!K) return null;
  const { scene, camera, root } = K;
  camera.position.set(0, 1.2, 10.4); camera.lookAt(0, -0.2, 0);
  const NS = Math.max(1, stages.length), top = 2.2, step = 4.4 / Math.max(1, NS - 1);
  const yOf = (k) => top - k * step, rOf = (k) => 2.1 - k * (1.35 / Math.max(1, NS - 1));
  const tints = [C.violet, '#95989b', C.gold, C.mint];
  const tint = (k) => col(k === NS - 1 ? C.mint : tints[Math.min(k, tints.length - 2)]);
  // the funnel skin: a lathe through the rings, faint violet
  const prof = []; for (let k = 0; k < NS; k++) prof.push(new THREE.Vector2(rOf(k), yOf(k)));
  prof.reverse();
  if (prof.length > 1) {
    const skin = new THREE.Mesh(new THREE.LatheGeometry(prof, 48), new THREE.MeshBasicMaterial({ color: col(C.violet), transparent: true, opacity: 0.07, side: THREE.DoubleSide, depthWrite: false }));
    const wire = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.LatheGeometry(prof, 24), 1), new THREE.LineBasicMaterial({ color: 0x5b3a8a, transparent: true, opacity: 0.35 }));
    root.add(skin, wire);
  }
  const rings = [], tags = [];
  for (let k = 0; k < NS; k++) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(rOf(k), 0.06, 10, 72), new THREE.MeshBasicMaterial({ color: tint(k) }));
    ring.rotation.x = Math.PI / 2; ring.position.y = yOf(k); ring.userData.k = k; rings.push(ring); root.add(ring); K.picks.push(ring);
    const hitbox = new THREE.Mesh(new THREE.CylinderGeometry(rOf(k) + 0.2, rOf(k) + 0.2, 0.6, 24, 1, true), new THREE.MeshBasicMaterial({ visible: false }));
    hitbox.position.y = yOf(k); hitbox.userData.k = k; root.add(hitbox); K.picks.push(hitbox);
  }
  const tagGroup = new THREE.Group(); scene.add(tagGroup);
  root.position.x = -0.85;    // the funnel left of centre: its labels sit on the right, never cut
  function drawTags() {
    tags.forEach((t) => { tagGroup.remove(t); t.material.map.dispose(); t.material.dispose(); });
    tags.length = 0;
    stages.forEach((s, k) => {
      const t = label(`${s.label} ${s.n == null ? '-' : s.n}`, { h: 0.36, color: k === NS - 1 ? C.mint : k >= NS - 2 ? C.gold : C.ink });
      t.position.set(root.position.x + rOf(k) + 0.3 + t.scale.x / 2, yOf(k), 0.4); tags.push(t); tagGroup.add(t);
    });
  }
  drawTags();
  // the leads: N points spiralling down; each one stops (fades) at the last stage its share reaches
  const N = ctx.ultra ? 420 : 300, pos = new Float32Array(N * 3), cl = new Float32Array(N * 3), P = [];
  for (let i = 0; i < N; i++) P.push({ ph: Math.random(), a: Math.random() * Math.PI * 2, sp: 0.06 + Math.random() * 0.05, u: Math.random(), wob: Math.random() * 0.25 });
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); pg.setAttribute('color', new THREE.BufferAttribute(cl, 3));
  const pts = new THREE.Points(pg, new THREE.PointsMaterial({ size: 0.16, map: glow(), vertexColors: true, ...ADD })); root.add(pts);
  const sky = field(320, 7, 13, 11); scene.add(sky); K.onQuality = (q2) => { sky.userData.setLevel(q2); if (q2 >= 1) pg.setDrawRange(0, Math.floor(live / 2)); };
  let live = 0;                                 // how many particles flow: the first stage's count (none when there are no leads)
  function limits() {
    live = stages[0] && stages[0].n > 0 ? Math.min(N, Math.max(24, stages[0].n * 10)) : 0;
    P.forEach((p) => { let last = 0; for (let k = 1; k < NS; k++) if (p.u < sh[k]) last = k; p.last = last; });
    pg.setDrawRange(0, live);
    if (!live) caption(el, { title: 'No leads yet', line: 'The funnel fills as the pipeline above does.' });
  }
  limits();
  const ca = new THREE.Color(), cb = new THREE.Color();
  function place(t, dt) {
    for (let i = 0; i < live; i++) {
      const p = P[i]; p.ph = (p.ph + dt * p.sp) % 1;
      const end = NS > 1 ? p.last / (NS - 1) : 0, f = p.ph * Math.max(0.0001, end + 0.12);   // travel to its last stage and a little beyond, fading
      const x = clamp(f, 0, 1) * (NS - 1), k = Math.min(NS - 2, Math.floor(x)), fr = x - k;
      const y = NS > 1 ? yOf(k) + (yOf(k + 1) - yOf(k)) * fr : top, r = (NS > 1 ? rOf(k) + (rOf(k + 1) - rOf(k)) * fr : rOf(0)) * (0.55 + p.wob);
      const a = p.a + t * (0.6 + p.sp * 4) + f * 6;
      pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = y + 0.35; pos[i * 3 + 2] = Math.sin(a) * r;
      const fade = f > end ? clamp(1 - (f - end) / 0.12, 0, 1) : clamp(p.ph * 8, 0, 1);
      ca.copy(tint(Math.min(NS - 1, Math.round(x)))); if (p.last === NS - 1 && x > NS - 1.6) ca.lerp(cb.set(C.gold), 0.4);
      cl[i * 3] = ca.r * fade; cl[i * 3 + 1] = ca.g * fade; cl[i * 3 + 2] = ca.b * fade;
    }
    pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
  }
  function pickRing(hits) {
    const h = hits.find((x) => x.object.userData.k != null);
    rings.forEach((r) => r.scale.setScalar(1));
    if (!h) { caption(el, live ? null : { title: 'No leads yet', line: 'The funnel fills as the pipeline above does.' }); return; }
    const k = h.object.userData.k, s = stages[k], first = stages[0] && stages[0].n ? stages[0].n : 0;
    rings[k].scale.setScalar(1.08);
    const pct = first && s.n != null ? ` (${Math.round((s.n / first) * 100)}% of leads)` : '';
    caption(el, { title: `${s.label}: ${s.n == null ? 'no number yet' : s.n}`, line: k ? `${s.n == null ? '' : s.n + ' of ' + first + ' leads'}${pct}` : 'Every lead in your list', href: el.getAttribute('data-d3-go') || '#pipeH', open: 'Open the pipeline' });
  }
  // the page redraws its numbers (the CRM loads, a stage changes): the funnel follows
  const mo = new MutationObserver(() => {
    const next = DATA.pipe(el.getAttribute('data-d3-read'), document);
    if (JSON.stringify(next.map((x) => x.n)) === JSON.stringify(stages.map((x) => x.n))) return;
    stages = next; sh = DATA.shares(stages); drawTags(); limits(); if (live) caption(el, null); K.redraw();
  });
  stages.forEach((s) => { const e = document.querySelector(s.sel); if (e) mo.observe(e, { childList: true, characterData: true, subtree: true }); });
  K.tick((dt, t, yaw) => {
    root.rotation.y = yaw + (ctx.still ? 0.4 : t * 0.12);
    rings.forEach((r, k) => { r.material.color.copy(tint(k)).multiplyScalar(0.85 + 0.25 * Math.sin(t * 2 - k)); });
    place(ctx.still ? 3 : t, ctx.still ? 0 : dt); sky.rotation.y = -t * 0.015;
  });
  if (ctx.still) place(3, 0);
  K.start();
  return { info: () => Object.assign(K.info(), { kind: 'funnel', stages: stages.map((s) => s.n), flowing: live }), dispose: () => { mo.disconnect(); K.dispose(); } };
}

// ------------------------------------------------------------------------------------------------ ARENAS / A to Z: apps as a carousel or a constellation
function appCard(a) {
  const c = document.createElement('canvas'); c.width = 320; c.height = 208; const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, c.height); gr.addColorStop(0, '#181b1e'); gr.addColorStop(1, '#080b0e');
  roundRect(g, 3, 3, c.width - 6, c.height - 6, 26); g.fillStyle = gr; g.fill(); g.lineWidth = 4; g.strokeStyle = 'rgba(122,125,128,.85)'; g.stroke();
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = a.colour || C.violet; g.font = '600 78px Inter, -apple-system, BlinkMacSystemFont, system-ui, Roboto, Arial, sans-serif'; g.fillText(a.glyph || '◆', c.width / 2, 78);
  g.fillStyle = C.ink; g.font = '600 30px -apple-system, system-ui, sans-serif';
  let t = a.label || a.name; while (g.measureText(t).width > c.width - 30 && t.length > 4) t = t.slice(0, -2);
  if (t !== (a.label || a.name)) t = t.replace(/.$/, '…');
  g.fillText(t, c.width / 2, 156);
  g.fillStyle = C.gold; g.fillRect(c.width / 2 - 26, 182, 52, 3);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 2;
  return tex;
}
async function ring(el, ctx) {
  const arena = el.getAttribute('data-d3-arena') || (/[?&]a=([a-z]+)/.exec(location.search) || [])[1] || 'nq';
  const K = core(el, ctx, { fov: 40, fog: 0.02, pointHit: 0.3, onPick: (h) => pickApp(h) });
  if (!K) return null;
  const { scene, camera, root } = K;
  const D = await DATA.apps(arena, ctx.base), rows = D.rows, n = rows.length;
  const constel = n > 18;
  summary(el, n ? `${n} ${arena === 'az' ? 'live apps' : 'app' + (n === 1 ? '' : 's') + (D.name ? ' in ' + D.name : '')} · ${constel ? 'a constellation: each star an app, tap one' : 'spin it, tap a card'}` : (D.err || 'No apps here yet.'));
  const items = [];
  const sky = field(ctx.ultra ? 600 : 380, 7, 14, 5); scene.add(sky); K.onQuality = (q2) => sky.userData.setLevel(q2);
  if (!constel) {
    const R = Math.max(2.1, (n * 1.45) / (Math.PI * 2));
    camera.position.set(0, 1.1, R + 5.2); camera.lookAt(0, 0, 0);
    const geo = new THREE.PlaneGeometry(1.6, 1.04);
    rows.forEach((a, i) => {
      const ang = (i / n) * Math.PI * 2, m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: appCard(a), transparent: true, side: THREE.DoubleSide }));
      m.position.set(Math.sin(ang) * R, 0, Math.cos(ang) * R); m.rotation.y = ang; m.userData.i = i; root.add(m); K.picks.push(m); items.push(m);
    });
    const halo = new THREE.Mesh(new THREE.TorusGeometry(R, 0.02, 6, 96), new THREE.MeshBasicMaterial({ color: col(C.gold), ...ADD, opacity: 0.6 }));
    halo.rotation.x = Math.PI / 2; halo.position.y = -0.72; root.add(halo);
  } else {
    camera.position.set(0, 0.6, 9.2); camera.lookAt(0, 0, 0);
    // each group (an arena's section, or a first letter on A to Z) is a small cluster; the clusters sit on a sphere (golden spiral)
    const pos = new Float32Array(n * 3), cl = new Float32Array(n * 3), R = 2.9, ga = Math.PI * (3 - Math.sqrt(5)), tmp = new THREE.Color();
    const groups = []; rows.forEach((a) => { if (groups.indexOf(a.section) < 0) groups.push(a.section); });
    const G = groups.length, cen = groups.map((_, j) => {
      const y = G === 1 ? 0 : 1 - (j / (G - 1)) * 2, r = Math.sqrt(1 - y * y), th = ga * j;
      return new THREE.Vector3(Math.cos(th) * r * R, y * R * 0.78, Math.sin(th) * r * R);
    });
    const seen = {};
    rows.forEach((a, i) => {
      const j = groups.indexOf(a.section), k = seen[j] = (seen[j] || 0) + 1, cnt = rows.filter((x) => x.section === a.section).length;
      const rr = cnt === 1 ? 0 : 0.32 + 0.07 * cnt, an = (k / cnt) * Math.PI * 2;
      pos[i * 3] = cen[j].x + Math.cos(an) * rr; pos[i * 3 + 1] = cen[j].y + Math.sin(an) * rr * 0.8; pos[i * 3 + 2] = cen[j].z + Math.sin(an * 2) * 0.12;
      tmp.set(a.colour || C.violet).lerp(col(C.violet), 0.25); cl[i * 3] = tmp.r; cl[i * 3 + 1] = tmp.g; cl[i * 3 + 2] = tmp.b;
    });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(cl, 3));
    const stars = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.5, map: glow(), vertexColors: true, ...ADD }));
    stars.userData.stars = true; root.add(stars); K.picks.push(stars);
    rows.forEach((a, i) => {   // each star wears its app's glyph, in its own colour
      const gs = label(a.glyph || '◆', { h: 0.36, bg: false, color: a.colour || C.violet, weight: 600 });
      gs.position.set(pos[i * 3], pos[i * 3 + 1] + 0.28, pos[i * 3 + 2]); root.add(gs);
    });
    const seg = [];   // a group's stars joined in a ring, like a constellation
    groups.forEach((gname) => {
      const ids = rows.map((x, i) => (x.section === gname ? i : -1)).filter((i) => i >= 0);
      if (ids.length < 2) return;
      ids.forEach((i, q) => { const o = ids[(q + 1) % ids.length]; if (ids.length === 2 && q === 1) return; seg.push(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2], pos[o * 3], pos[o * 3 + 1], pos[o * 3 + 2]); });
    });
    if (seg.length) { const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(seg, 3)); root.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0x6a44a8, transparent: true, opacity: 0.55 }))); }
    const core3 = new THREE.Mesh(new THREE.IcosahedronGeometry(0.7, 1), new THREE.MeshBasicMaterial({ color: col(C.violet), wireframe: true, transparent: true, opacity: 0.5 }));
    root.add(core3); items.core = core3;
  }
  const marker = label('', { h: 0.4 }); marker.visible = false; scene.add(marker);
  let chosen = -1;
  function pickApp(hits) {
    let i = -1;
    const h = hits[0];
    if (h && h.object.userData.i != null) i = h.object.userData.i;
    else if (h && h.object.userData.stars && h.index != null) i = h.index;
    items.forEach((m) => { if (m.scale) m.scale.setScalar(1); });
    marker.visible = false; chosen = i;
    if (i < 0) { caption(el, null); return; }
    const a = rows[i];
    if (!constel && items[i]) items[i].scale.setScalar(1.12);
    else { const m2 = label(`${a.glyph} ${a.label}`, { h: 0.42, depthTest: false }); marker.material.map.dispose(); marker.material.dispose(); marker.material = m2.material; marker.scale.copy(m2.scale); marker.visible = true; }
    caption(el, { title: a.label + (a.name && a.name !== a.label ? ' (' + a.name + ')' : ''), line: a.line || a.section || '', href: a.href, open: 'Open' });
  }
  const wp = new THREE.Vector3();
  K.tick((dt, t, yaw) => {
    root.rotation.y = yaw + (ctx.still ? 0 : t * (constel ? 0.07 : 0.16));
    if (!constel) items.forEach((m, i) => { m.position.y = Math.sin(t * 1.2 + i) * 0.08; });
    else { if (items.core) { items.core.rotation.x = t * 0.2; items.core.rotation.z = t * 0.13; }
      if (marker.visible && chosen >= 0) { const a = root.children.find((x) => x.userData.stars); wp.fromBufferAttribute(a.geometry.attributes.position, chosen); a.localToWorld(wp); marker.position.copy(wp).add(new THREE.Vector3(0, 0.45, 0)); } }
    sky.rotation.y = t * 0.012;
  });
  K.start();
  return { info: () => Object.assign(K.info(), { kind: 'ring', arena, apps: n, layout: constel ? 'constellation' : 'carousel' }), dispose: K.dispose,
    where: (i) => { if (!rows[i]) return null; const v = constel ? new THREE.Vector3().fromBufferAttribute(root.children.find((x) => x.userData.stars).geometry.attributes.position, i) : items[i].position.clone(); root.localToWorld(v); return Object.assign(K.where(v), { label: rows[i].label, href: rows[i].href }); } };
}

// ------------------------------------------------------------------------------------------------ THE HEADER EMBLEM: every app gets something moving
function glyphTex(glyph, colour) {
  const c = document.createElement('canvas'); c.width = c.height = 160; const g = c.getContext('2d');
  const gr = g.createRadialGradient(80, 80, 10, 80, 80, 78); gr.addColorStop(0, '#171a1d'); gr.addColorStop(1, 'rgba(3,6,9,.95)');
  g.beginPath(); g.arc(80, 80, 76, 0, Math.PI * 2); g.fillStyle = gr; g.fill(); g.lineWidth = 5; g.strokeStyle = C.gold; g.stroke();
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = colour || C.violet; g.font = '600 84px Inter, -apple-system, BlinkMacSystemFont, system-ui, Roboto, Arial, sans-serif';
  g.fillText(glyph || '◆', 80, 86);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
async function emblem(el, ctx) {
  const app = el.getAttribute('data-d3-app') || (ctx.O && ctx.O.app) || '';
  const url = el.getAttribute('data-d3-json') || '';
  const K = core(el, ctx, { fov: 34, fog: 0.04, onPick: (h) => pickSat(h) });
  if (!K) return null;
  const { scene, camera, root } = K;
  camera.position.set(0, 0.25, 7.4); camera.lookAt(0, 0, 0);
  const A = await DATA.card(url, app, ctx.base, { name: el.getAttribute('data-d3-name') || '', glyph: el.getAttribute('data-d3-glyph') || '' }), tone = col(A.level ? DATA.levelColor(A.level) : C.violet);
  // the emblem: a violet wire icosahedron, a gold gyroscope ring, the app's glyph medallion facing you, a status halo
  const ico = new THREE.Mesh(new THREE.IcosahedronGeometry(1.05, 1), new THREE.MeshBasicMaterial({ color: col(C.violet), wireframe: true, transparent: true, opacity: 0.55 }));
  const gyro = new THREE.Mesh(new THREE.TorusGeometry(1.45, 0.03, 8, 96), new THREE.MeshBasicMaterial({ color: col(C.gold) }));
  const gyro2 = new THREE.Mesh(new THREE.TorusGeometry(1.62, 0.015, 6, 96), new THREE.MeshBasicMaterial({ color: col(C.violet), ...ADD, opacity: 0.8 }));
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow(), color: tone, ...ADD, opacity: 0.55 })); halo.scale.set(4.2, 4.2, 1);
  const medal = new THREE.Sprite(new THREE.SpriteMaterial({ map: glyphTex(A.glyph, A.colour), transparent: true, depthWrite: false })); medal.scale.set(1.25, 1.25, 1); medal.userData.core = true;
  const hub = new THREE.Group(); hub.add(halo, ico, gyro, gyro2, medal); root.add(hub); K.picks.push(medal);
  // satellites: the app's own status-card numbers (kpis), one each, on tilted orbits
  const sats = A.kpis.map((k, i) => {
    const s = new THREE.Mesh(new THREE.SphereGeometry(0.13, 16, 12), new THREE.MeshBasicMaterial({ color: i % 2 ? col(C.gold) : tone }));
    const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow(), color: i % 2 ? col(C.gold) : tone, ...ADD, opacity: 0.8 })); gl.scale.set(0.7, 0.7, 1); s.add(gl);
    const orb = { r: 2.1 + i * 0.32, sp: 0.55 - i * 0.08, tilt: -0.5 + i * 0.35, ph: (i / Math.max(1, A.kpis.length)) * Math.PI * 2 };
    s.userData.kpi = k; s.userData.orb = orb; root.add(s); K.picks.push(s);
    const path = new THREE.Mesh(new THREE.TorusGeometry(orb.r, 0.006, 4, 96), new THREE.MeshBasicMaterial({ color: 0x4d2e76, transparent: true, opacity: 0.6 }));
    path.rotation.x = Math.PI / 2 + orb.tilt; root.add(path);
    return s;
  });
  const sky = field(ctx.ultra ? 520 : 320, 3.2, 9, 9); scene.add(sky); K.onQuality = (q2) => sky.userData.setLevel(q2);
  const when = A.t ? ' · updated ' + DATA.ageWords(Date.now() / 1000 - A.t) : '';
  const rest = () => caption(el, A.status ? { title: A.name + ': ' + A.status, line: (A.kpis.length ? 'Tap a moon for its number' : '') + when } : null);
  rest();
  function pickSat(hits) {
    const h = hits.find((x) => x.object.userData.kpi || x.object.userData.core);
    if (!h) { rest(); return; }
    if (h.object.userData.core) { caption(el, { title: A.name, line: (A.status ? A.status : 'No status card') + when }); gyroKick = 1; return; }
    const k = h.object.userData.kpi; caption(el, { title: `${k.label}: ${k.value}`, line: `From ${A.name}'s status card${when}` });
  }
  let gyroKick = 0;
  K.tick((dt, t, yaw) => {
    const tt = ctx.still ? 1.2 : t;
    gyroKick *= 0.95;
    ico.rotation.set(tt * 0.3, tt * 0.45 + yaw, 0); gyro.rotation.set(Math.PI / 2.4 + Math.sin(tt * 0.5) * 0.3, tt * (0.8 + gyroKick * 6), 0);
    gyro2.rotation.set(Math.PI / 2 - 0.4, -tt * 0.5, tt * 0.2); halo.material.opacity = 0.42 + 0.14 * Math.sin(tt * 1.6);
    sats.forEach((s) => { const o = s.userData.orb, a = o.ph + tt * o.sp + yaw; s.position.set(Math.cos(a) * o.r, Math.sin(a) * o.r * Math.sin(o.tilt) * 0.9, Math.sin(a) * o.r * Math.cos(o.tilt)); });
    sky.rotation.y = tt * 0.02 + yaw * 0.3;
  });
  K.start();
  return { info: () => Object.assign(K.info(), { kind: 'emblem', app: A.id, kpis: A.kpis.length, status: A.status }), dispose: K.dispose };
}

const KINDS = { city, funnel, ring, emblem };
export async function mount(el, ctx) {
  const f = KINDS[ctx.kind] || emblem;
  return f(el, ctx);
}
