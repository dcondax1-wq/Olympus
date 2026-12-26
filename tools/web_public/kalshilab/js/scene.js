/* KALSHI LAB, the floor in 3D. Everything in it is a number of the page: one desk a strategy; its lamp burns when the strategy is in the scanner;
 * the steps beside the screen are its evidence level (0 to 5); the screen shows its tested result against zero, with the 95% range; the wall holds 100
 * bulbs, one for each settled paper bet of the leading desk (blue won, rose lost). Drawn only when something changes, so it costs no battery. */
import * as THREE from '../../jarvis/three.module.min.js';
const BG = 0x0b121b, ICE = 0xa8dcfa, BLUE = 0x3f9fe0, ROSE = 0xe0607c;
const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);

function screen(d, m) {                                    // the range against zero, as the board shows it
  const c = document.createElement('canvas'); c.width = 192; c.height = 112; const g = c.getContext('2d'), on = d.verdict !== 'dead', k = d.running ? 1 : .5;
  g.fillStyle = on ? (d.running ? '#12324a' : '#0f2231') : '#0c151e'; g.fillRect(0, 0, 192, 112);
  if (on) {
    const X = v => 96 + Math.max(-1, Math.min(1, v / m)) * 84, t = d.test;
    g.globalAlpha = k; g.fillStyle = '#8fb4cc'; g.fillRect(95, 58, 2, 42);
    if (t && t.lo !== null && t.hi !== null) { const a = X(t.lo), b = X(t.hi); if (a < 96) { g.fillStyle = '#e0607c'; g.fillRect(a, 66, Math.min(b, 96) - a, 26); } if (b > 96) { g.fillStyle = '#3f9fe0'; g.fillRect(Math.max(a, 96), 66, b - Math.max(a, 96), 26); } }
    if (t) { g.fillStyle = '#eaf2f9'; g.beginPath(); g.arc(X(t.v), 79, 12, 0, 7); g.fill(); g.font = '700 38px -apple-system, "SF Pro Text", "Segoe UI", Inter, sans-serif'; g.textAlign = 'center'; g.fillText(d.big || '', 96, 44); }
    g.globalAlpha = 1;
  }
  const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 4; return x;
}
function glow() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, 'rgba(168,220,250,.62)'); r.addColorStop(.35, 'rgba(120,190,235,.24)'); r.addColorStop(1, 'rgba(90,160,210,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

export function stage(el, onPick) {
  const gl = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'low-power' });         // throws without WebGL: the caller leaves the stage out
  gl.setPixelRatio(Math.min(2, devicePixelRatio || 1)); /* no tone mapping: the far floor must be exactly the page's colour */ gl.setClearColor(BG);
  gl.domElement.setAttribute('aria-hidden', 'true'); el.prepend(gl.domElement);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(44, 1, .1, 120), pool = glow(); scene.fog = new THREE.Fog(BG, 20, 46);
  scene.add(new THREE.HemisphereLight(0xa9cdea, 0x142130, 2.1)); const key = new THREE.DirectionalLight(0xcfe6f8, 1.5); key.position.set(-6, 12, 8); scene.add(key);
  const labels = document.createElement('div'); labels.className = 'st-l'; labels.setAttribute('aria-hidden', 'true'); el.append(labels);
  let world = null, edge = [], hits = [], lamps = [], desks = [], lead = null, size = [0, 0], cols = 0, raf = 0, opened = false, hover = null, focus = new THREE.Vector3(), R = 20, wide = 10, deep = 10;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  function build() {
    if (world) { scene.remove(world); world.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map && o.material.map !== pool) o.material.map.dispose(); o.material.dispose(); } if (o.isInstancedMesh) o.dispose(); }); }
    world = new THREE.Group(); scene.add(world); hits = []; lamps = []; const lit = new THREE.Group(), mirror = new THREE.Group(); world.add(lit, mirror); mirror.scale.y = -1;
    const front = desks.filter(d => d.verdict === 'paper'), rest = desks.filter(d => d.verdict !== 'paper'), rows = [];
    for (const l of [front, rest]) { const n = Math.max(1, Math.ceil(l.length / cols)), per = Math.ceil(l.length / n); for (let i = 0; i < l.length; i += per) rows.push(l.slice(i, i + per)); }
    const GX = 3.1, GZ = 3.3, N = Math.max(3, ...rows.map(r => r.length)); wide = N * GX; deep = rows.length * GZ;
    const place = []; rows.forEach((r, i) => r.forEach((d, j) => place.push([d, (j - (r.length - 1) / 2) * GX, -i * GZ - (i && r[0].verdict !== 'paper' ? .7 : 0)])));
    const std = (c, r = .6, m = .2) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });
    const inst = (geo, mat, at) => { const q = new THREE.InstancedMesh(geo, mat, place.length), o = new THREE.Object3D(); place.forEach(([, x, z], i) => { o.position.set(x + at[0], at[1], z + at[2]); o.updateMatrix(); q.setMatrixAt(i, o.matrix); }); q.computeBoundingSphere(); world.add(q); mirror.add(q.clone()); return q; };
    inst(box(2.1, .08, 1), std(0x2b4257, .38, .3), [0, .8, 0]); inst(box(.07, .8, .9), std(0x182838), [-.95, .4, 0]); inst(box(.07, .8, .9), std(0x182838), [.95, .4, 0]);
    inst(box(.08, .24, .08), std(0x182838), [-.1, .95, -.22]); inst(box(1.18, .7, .05), std(0x14212e, .4, .5), [-.1, 1.38, -.24]);
    inst(box(.62, .09, .58), std(0x1f3345), [-.1, .5, 1]); inst(box(.62, .62, .08), std(0x1f3345), [-.1, .86, 1.3]); inst(box(.08, .5, .08), std(0x182838), [-.1, .25, 1]);
    inst(box(.03, .78, .03), std(0x3a556c), [-.93, 1.2, -.3]); inst(box(.42, .03, .03), std(0x3a556c), [-.74, 1.58, -.3]);
    const m = { c: Math.max(4, ...desks.map(d => d.test && d.test.unit === 'c' ? Math.abs(d.test.v) * 1.8 : 0)), '%': Math.max(10, ...desks.map(d => d.test && d.test.unit === '%' ? Math.abs(d.test.v) * 1.8 : 0)) };
    const glass = new THREE.PlaneGeometry(1.08, .61), shade = new THREE.CylinderGeometry(.07, .16, .13, 20), step = box(.2, .065, .34), soft = new THREE.PlaneGeometry(4.6, 4.6); let lights = 0;
    const both = o => { lit.add(o); const q = o.clone(); mirror.add(q); return q; };
    for (const [d, x, z] of place) {
      const g = new THREE.Mesh(glass, new THREE.MeshBasicMaterial({ map: screen(d, d.test ? m[d.test.unit] : 1), toneMapped: false })); g.position.set(x - .1, 1.38, z - .21); both(g);
      for (let i = 0; i < 5; i++) { const on = d.level !== null && i < d.level, s = new THREE.Mesh(step, new THREE.MeshBasicMaterial({ color: on ? (d.running ? ICE : 0x47718e) : 0x1a2a39 })); s.position.set(x + .76, .88 + i * .1, z - .16); both(s); }
      const bulb = new THREE.Mesh(shade, new THREE.MeshBasicMaterial({ color: d.running ? ICE : 0x22364a })); bulb.position.set(x - .56, 1.52, z - .3); const twin = both(bulb);
      if (d.running) {
        const p = new THREE.Mesh(soft, new THREE.MeshBasicMaterial({ map: pool, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); p.rotation.x = -Math.PI / 2; p.position.set(x, .012, z + .35); lit.add(p);
        const t = new THREE.Mesh(new THREE.PlaneGeometry(2.05, .95), new THREE.MeshBasicMaterial({ map: pool, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); t.rotation.x = -Math.PI / 2; t.position.set(x, .846, z); lit.add(t);
        let L = null; if (lights++ < 6) { L = new THREE.PointLight(0xbfe4ff, 9, 5.5, 1.8); L.position.set(x - .4, 1.9, z + .7); lit.add(L); }
        lamps.push({ L, mats: [p.material, t.material], bulbs: [bulb.material, twin.material] });
      }
      const hit = new THREE.Mesh(box(2.7, 2, 2.9), new THREE.MeshBasicMaterial({ visible: false })); hit.position.set(x, 1, z + .4); hit.userData.d = d; world.add(hit); hits.push(hit);
    }
    /* the wall: 100 bulbs */
    const wz = -deep - .6, ww = Math.max(10.4, wide + 1.2), PR = cols === 4 ? 20 : 25, PL = 100 / PR, gap = (ww - 1.4) / PR; const wall = new THREE.Mesh(box(ww, gap * PL + .9, .2), std(0x142130, .7, .1)); const wy = .9 + (gap * PL + .9) / 2; wall.position.set(0, wy, wz); world.add(wall);
    const off = new THREE.MeshBasicMaterial({ color: 0x33506a }), dots = [], O = new THREE.Object3D(), ball = new THREE.CircleGeometry(gap * .27, 20);
    for (let i = 0; i < 100; i++) dots.push([(i % PR - (PR - 1) / 2) * gap, wy + ((PL - 1) / 2 - Math.floor(i / PR)) * gap, i < lead.length ? lead[i] : null]);
    for (const [q, mat] of [[null, off], [true, new THREE.MeshBasicMaterial({ color: 0x7cc6f5, toneMapped: false })], [false, new THREE.MeshBasicMaterial({ color: ROSE, toneMapped: false })]]) {
      const l = dots.filter(x => x[2] === q); if (!l.length) { mat.dispose(); continue; } const im = new THREE.InstancedMesh(q === null ? new THREE.RingGeometry(gap * .19, gap * .27, 24) : ball, mat, l.length);
      l.forEach((x, i) => { O.position.set(x[0], x[1], wz + .115); O.updateMatrix(); im.setMatrixAt(i, O.matrix); }); im.computeBoundingSphere(); lit.add(im);
    }
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(90, 90), new THREE.MeshStandardMaterial({ color: 0x0c1722, emissive: BG, emissiveIntensity: .82, roughness: .55, metalness: .1, transparent: true, opacity: .84 })); floor.rotation.x = -Math.PI / 2; floor.renderOrder = -1; world.add(floor);
    edge = [[-ww / 2, wy + gap * PL / 2 + .45, wz], [ww / 2, wy + gap * PL / 2 + .45, wz]]; for (const [d, x, z] of place) edge.push([x - 1.15, 0, z + 1.3], [x + 1.15, 0, z + 1.3]); edge.push([0, 0, front.length ? 2.9 : 1.6]);
    focus.set(0, .7, -deep / 2 + GZ / 2 - .2); frame(); tags(place);
  }
  const V = new THREE.Vector3();
  function frame() {                                       // as close as the desks, the names and the wall allow, on any shape of screen
    const [w, h] = size; if (!w) return; cam.aspect = w / h; cam.clearViewOffset(); const tall = w / h < 1.3, up = tall ? .62 : .36, P = [...edge]; let r = 7, a = 0, b = 0;
    for (; r < 60; r += .25) { put(r, up); cam.updateMatrixWorld(); cam.updateProjectionMatrix(); let x = 0; a = 9; b = -9; for (const p of P) { V.set(...p).project(cam); if (V.z > 1) { x = 9; break; } x = Math.max(x, Math.abs(V.x)); a = Math.min(a, V.y); b = Math.max(b, V.y); } if (x < .95 && b - a < 1.84) break; }
    cam.setViewOffset(w, h, 0, -(a + b) / 2 * h / 2, w, h);
    R = r; cam.userData.up = up; scene.fog.near = r + 1; scene.fog.far = r + deep + 26;
  }
  const put = (r, up) => { cam.position.set(0, focus.y + Math.sin(up) * r, focus.z + Math.cos(up) * r); cam.lookAt(focus); };
  function tags(place) {
    labels.replaceChildren(); const named = place.filter(([d]) => d.verdict === 'paper').slice(0, size[0] < 560 ? 3 : 6);
    for (const [d, x, z] of named) { const e = document.createElement('span'); e.textContent = d.short || d.name; e.pos = [x, 0, z + 1.75]; labels.append(e); }
  }
  function tagsAt() {
    const [w, h] = size, used = []; for (const e of labels.children) { V.set(...e.pos).project(cam); const x = (V.x + 1) / 2 * w, y = (1 - V.y) / 2 * h, b = e.offsetWidth / 2, X = Math.max(b + 4, Math.min(w - b - 4, x)), hit = used.some(u => Math.abs(u[0] - X) < u[1] + b + 6 && Math.abs(u[2] - y) < 30);
      e.style.transform = `translate(${X - b}px,${Math.min(h - e.offsetHeight - 2, y)}px)`; e.style.visibility = hit ? 'hidden' : ''; if (!hit) used.push([X, b, y]); }
  }
  const lampAt = k => lamps.forEach((l, i) => { const v = Math.max(0, Math.min(1, k * (lamps.length + 1.5) - i)); if (l.L) l.L.intensity = 9 * v; l.mats.forEach(m => { m.opacity = v; }); l.bulbs.forEach(m => m.color.setHex(0x22364a).lerp(new THREE.Color(ICE), v)); });
  const draw = () => { raf = 0; if (!el.isConnected || !world) return; put(R, cam.userData.up); cam.updateMatrixWorld(); gl.render(scene, cam); tagsAt(); };
  const ask = () => { if (!raf && size[0]) raf = requestAnimationFrame(draw); };
  function open() {                                        // once: walk in, the lamps come on in rank order
    opened = true; labels.style.opacity = 0; const t0 = performance.now(), T = 1700;
    const step = t => { const k = Math.min(1, Math.max(0, (t - t0) / T)), e = 1 - (1 - k) ** 3; put(R * (1.32 - .32 * e), cam.userData.up + .22 * (1 - e)); lampAt(Math.max(0, (k - .25) / .75)); cam.updateMatrixWorld(); gl.render(scene, cam); if (k < 1 && el.isConnected) requestAnimationFrame(step); else { lampAt(1); draw(); labels.style.opacity = 1; } };
    requestAnimationFrame(step);
  }
  const ray = new THREE.Raycaster(), at = new THREE.Vector2();
  const pick = ev => { const b = gl.domElement.getBoundingClientRect(); at.set((ev.clientX - b.left) / b.width * 2 - 1, 1 - (ev.clientY - b.top) / b.height * 2); ray.setFromCamera(at, cam); const x = ray.intersectObjects(hits)[0]; return x ? x.object.userData.d : null; };
  gl.domElement.addEventListener('click', ev => { const d = pick(ev); if (d) onPick(d.id); });
  const tip = document.createElement('div'); tip.className = 'st-tip'; tip.hidden = true; tip.setAttribute('aria-hidden', 'true'); el.append(tip);
  gl.domElement.addEventListener('pointermove', ev => { if (ev.pointerType !== 'mouse') return; const d = pick(ev); if (d !== hover) { hover = d; gl.domElement.style.cursor = d ? 'pointer' : ''; tip.hidden = !d; if (d) tip.replaceChildren(Object.assign(document.createElement('b'), { textContent: d.name }), Object.assign(document.createElement('span'), { textContent: d.tag || '' })); }
    if (d) { const b = el.getBoundingClientRect(); tip.style.transform = `translate(${Math.min(b.width - tip.offsetWidth - 8, ev.clientX - b.left + 14)}px,${Math.max(8, ev.clientY - b.top - 62)}px)`; } });
  gl.domElement.addEventListener('pointerleave', () => { hover = null; tip.hidden = true; });
  new ResizeObserver(() => { const w = el.clientWidth, h = el.clientHeight; if (!w || !h || (w === size[0] && h === size[1])) return; size = [w, h]; gl.setSize(w, h, false); const c = w < 560 ? 4 : 7; if (c !== cols && desks.length) { cols = c; build(); } else { cols = c; frame(); }
    if (!opened && desks.length && !calm) open(); else { opened = true; ask(); } }).observe(el);
  gl.domElement.addEventListener('webglcontextrestored', ask); document.addEventListener('visibilitychange', () => { if (!document.hidden) ask(); });
  let sig = '';
  return { set(l, won) { const q = JSON.stringify([l.map(d => [d.id, d.name, d.verdict, d.running, d.level, d.test]), won]); if (q === sig) return ask(); sig = q; desks = l; lead = won; if (cols) { build(); ask(); } }, ask };
}
