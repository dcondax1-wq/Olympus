// DASH v8 "OLYMPUS BEYOND", lane worlds (2026-12-03): NQ CITY. The session as a 3D city you fly over.
//   skyline   = the session's 5-minute bars in time order (left = the open); a tower's height = the bar's range, colour = its direction
//               (mint up / red down); the street bends back and forth with the close (further = higher price)
//   lakes     = liquidity pools at the levels (prior-day high / low, Globex, session highs / lows): glowing water at that price;
//               taken = a bar traded through it after it formed -> the lake is drained (dark, a spark where it was taken)
//   ships     = our trades: the hull at the entry (time, price), a red beacon at the stop, a gold beacon at the target; closed = faded
//   districts = one per account (from the accounts lane: new accounts appear with no code change); tower height = balance,
//               glow = the bot's state (gold armed / mint on); tap -> the account's numbers
//   day / night by the New York clock (09:30-16:00 = day). Everything that looks like data IS data; demo says DEMO; ages everywhere.
// Data: x-worlds-landm.js city() (the live bars post, else the dated futures file) + x-worlds-m.js accountsPlanets() (accounts snapshot).
// 3D: the ONE shared engine (NQX.gl.view); 3D off -> a 2D poster of the same skyline. Text via textContent only. Sends nothing.
// API: window.NQX.city.mount(el, ctx = { base?, demo? }) -> { refresh(), model(), destroy() }
import * as LAND from './x-worlds-landm.js?v=7';
import * as WM from './x-worlds-m.js?v=17';

const NS = (window.NQX = window.NQX || {});
const DASH = '—';
const COST = { max: 0, frames: 0, plates: 0 };
const tierN = (n) => { const t = NS.gl && NS.gl.tier; return Math.round(n * (t === 'low' ? 0.35 : t === 'mid' ? 0.65 : 1)); };   // gl v8 device tier   // this lane's own work per frame (ms), for the motion budget
const COL = { violet: '#9d59ee', deep: '#3e255e', mid: '#4d2e76', gold: '#4baff1', mint: '#77db89', red: '#ff4d6a', white: '#f6f1ff', mute: '#a89cc0' };
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const px = (p) => (num(p) === null ? DASH : (+p).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const usd = (v) => { const x = num(v); if (x === null) return DASH; return (x < 0 ? '-' : x > 0 ? '+' : '') + '$' + Math.round(Math.abs(x)).toLocaleString('en-US'); };
const ago = (s) => { const v = num(s); if (v === null) return DASH; if (v < 90) return 'just now'; if (v < 3600) return Math.round(v / 60) + 'm ago'; if (v < 172800) return Math.round(v / 3600) + 'h ago'; return Math.round(v / 86400) + 'd ago'; };
function etParts(t) {
  try {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(t * 1000)).map((x) => [x.type, x.value]));
    return { hm: `${p.hour}:${p.minute}`, min: +p.hour * 60 + +p.minute };
  } catch (_) { return { hm: '', min: null }; }
}
/** day = New York cash hours 09:30-16:00 (the sky follows the real clock, not the data) */
export function isDay(t) { const m = etParts(t).min; return m !== null && m >= 570 && m < 960; }

// ------------------------------------------------------------------------------------------------ the layout (pure, shared by 3D + poster)
const LEN = 20, DX = 7, Z0 = 4;   // the street: time runs into the distance (the open far away at z = Z0 - LEN, now at z = Z0); price = left -> right
/** city data -> world positions: towers [{x (price), z (time), h, up, f (0..1 time), p (-0.5..0.5 price)}], lakes, ships, zT(i), xP(price) */
export function layout(C) {
  const B = C.bars, n = B.length;
  let lo = Infinity, hi = -Infinity, rmax = 0;
  for (const b of B) { if (b[3] < lo) lo = b[3]; if (b[2] > hi) hi = b[2]; rmax = Math.max(rmax, b[2] - b[3]); }
  // critic live r3: one stray print (a gap, a roll, a bad tick) must not squeeze the city into a corner: the street spans the
  // 2nd-98th percentile of the closes, anything beyond leans to the edge; the camera then aims at the towers' own centre
  const cl = B.map((b) => b[4]).sort((a2, b2) => a2 - b2), q = (f) => cl[Math.min(cl.length - 1, Math.max(0, Math.round(f * (cl.length - 1))))];
  const qlo = q(0.02), qhi = q(0.98), span = Math.max(1, qhi - qlo) * 1.08, mid = (qhi + qlo) / 2;
  const pf0 = (p) => (p - mid) / span, pf = (p) => { const v = pf0(p); return Math.abs(v) <= 0.5 ? v : Math.sign(v) * (0.5 + Math.min(0.25, (Math.abs(v) - 0.5) * 0.25)); };
  const xP = (p) => pf(p) * DX;                                        // higher price = further right
  const fT = (i) => (n === 1 ? 1 : i / (n - 1));
  const zT = (i) => Z0 - LEN + fT(i) * LEN;                            // the open far away, now close to the camera
  const iOf = (t) => { let k = 0; for (let i = 0; i < n; i += 1) if (B[i][0] <= t) k = i; return k; };
  const towers = B.map((b, i) => ({ i, x: xP(b[4]), z: zT(i), f: fT(i), p: pf(b[4]), h: 0.15 + (b[2] - b[3]) / (rmax || 1) * 3.2, up: b[4] >= b[1], t: b[0] }));
  const lakes = C.levels.map((L) => { const q = pf(L.price), out = Math.abs(q) > 0.75; const qc = Math.max(-0.75, Math.min(0.75, q));
    return { ...L, p: qc, x: qc * DX, out, ix: L.at ? iOf(L.at) : null }; });
  const ships = C.trades.map((T) => { const i = iOf(T.t); return { ...T, i, f: fT(i), x: xP(T.e), z: zT(i), xs: T.sl === null ? null : xP(T.sl), xt: T.tp === null ? null : xP(T.tp) }; });
  let sx = 0; for (const t of towers) sx += t.x; const cx = towers.length ? sx / towers.length : 0;
  return { towers, lakes, ships, lo, hi, zT, xP, n, cx, bw: Math.max(0.04, LEN / Math.max(1, n) * 0.8) };
}

// ------------------------------------------------------------------------------------------------ the poster (3D off): the same city, 2D
function poster(host, C, Lo, PL) {
  host.textContent = '';
  const cv = document.createElement('canvas'), W = Math.max(300, host.clientWidth || 360), H = Math.max(260, host.clientHeight || 420), d = Math.min(2, window.devicePixelRatio || 1);
  cv.width = W * d; cv.height = H * d; cv.style.width = '100%'; cv.style.height = '100%'; cv.className = 'xc-poster-cv';
  cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', `NQ City: ${C.bars.length} bars as towers, ${C.levels.length} liquidity lakes, ${C.trades.length} trades`);
  const x = cv.getContext('2d'); x.scale(d, d);
  const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#0b0616'); g.addColorStop(0.6, '#1a0d33'); g.addColorStop(1, '#050309'); x.fillStyle = g; x.fillRect(0, 0, W, H);
  // a pseudo-3D: x = time, y = price (from the ground line up), towers rise from their close
  const top = H * 0.14, bot = H * 0.86, sx = (f) => 18 + f * (W - 36), sy = (p) => bot - (p + 0.5) * (bot - top);
  for (const L of Lo.lakes) { x.strokeStyle = L.taken ? 'rgba(168,156,192,.35)' : L.side > 0 ? 'rgba(75,175,241,.75)' : 'rgba(119,219,137,.75)'; x.lineWidth = L.taken ? 1 : 3; x.setLineDash(L.taken ? [4, 4] : []);
    x.beginPath(); x.moveTo(12, sy(L.p)); x.lineTo(W - 12, sy(L.p)); x.stroke(); x.setLineDash([]);
    x.fillStyle = '#f6f1ff'; x.font = "600 10px 'JetBrains Mono', ui-monospace, monospace"; x.fillText(`${L.label} ${px(L.price)}${L.taken ? ' · taken' : ''}`, 14, sy(L.p) - 4); }
  const bw = Math.max(1, (W - 36) / Lo.towers.length * 0.8);
  for (const T of Lo.towers) { const y = sy(T.p), h = T.h * 12; x.fillStyle = T.up ? 'rgba(119,219,137,.85)' : 'rgba(255,77,106,.85)'; x.fillRect(sx(T.f) - bw / 2, y - h / 2, bw, h); }
  for (const S of Lo.ships) { x.fillStyle = S.side > 0 ? COL.gold : COL.red; x.beginPath(); x.arc(sx(S.f), sy((S.x / DX)), 5, 0, Math.PI * 2); x.fill(); }
  host.appendChild(cv);
}

// ------------------------------------------------------------------------------------------------ the 3D city
const TOWER_V = 'attribute float aH; attribute vec3 aC; varying vec3 vC; varying vec2 vUv; varying float vH; varying float vY; varying vec3 vN;'
  + 'void main(){ vC = aC; vUv = uv; vH = aH; vY = position.y + 0.5; vN = normal; vec4 p = instanceMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * modelViewMatrix * p; }';
const TOWER_F = 'uniform float uNight; uniform float uT; varying vec3 vC; varying vec2 vUv; varying float vH; varying float vY; varying vec3 vN;'
  + 'void main(){ float side = abs(vN.y) < 0.5 ? 1.0 : 0.0; vec2 w = vec2(fract(vUv.x * 3.0), fract(vY * vH * 5.0));'
  + ' float win = side * step(0.25, w.x) * step(w.x, 0.75) * step(0.3, w.y) * step(w.y, 0.8);'
  + ' float lit = step(0.35, fract(sin(floor(vY * vH * 5.0) * 12.9898 + floor(vUv.x * 3.0) * 78.233 + vH * 3.1) * 43758.5453));'
  + ' vec3 base = vC * (0.1 + 0.18 * vY) * mix(1.0, 0.7, uNight);'
  + ' vec3 c = base + vC * win * lit * mix(0.28, 0.7, uNight) + vC * smoothstep(0.93, 1.0, vY) * 0.45 * side + vC * (1.0 - side) * step(0.5, vN.y) * 0.5;'
  + ' gl_FragColor = vec4(c, 1.0); }';
const LAKE_F = 'uniform vec3 uC; uniform float uOn; uniform float uT; varying vec2 vUv;'
  + 'void main(){ float e = smoothstep(0.0, 0.18, vUv.y) * smoothstep(1.0, 0.82, vUv.y) * smoothstep(0.0, 0.03, vUv.x) * smoothstep(1.0, 0.97, vUv.x);'
  + ' float wav = 0.6 + 0.4 * sin(vUv.x * 90.0 - uT * 1.6 + sin(vUv.y * 9.0) * 2.0);'
  + ' float rim = smoothstep(0.35, 0.0, abs(vUv.y - 0.5) - 0.32);'
  + ' float near = smoothstep(0.0, 0.45, vUv.x);' + ' gl_FragColor = vec4(uC * (e * wav * 0.26 * uOn + rim * (0.08 + 0.22 * uOn)) * near, (e * 0.5 * uOn + rim * 0.3) * near); }';
const SKY_F = 'uniform float uNight; uniform float uT; varying vec3 vP;'
  + 'float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }'
  + 'void main(){ vec3 d = normalize(vP); float y = d.y;'
  + ' vec3 day = mix(vec3(0.42, 0.24, 0.62), vec3(0.09, 0.05, 0.2), smoothstep(0.0, 0.6, y)) + vec3(0.30, 0.69, 0.95) * pow(max(dot(d, normalize(vec3(0.6, 0.18, -1.0))), 0.0), 24.0) * 0.9;'
  + ' vec3 night = mix(vec3(0.12, 0.05, 0.2), vec3(0.01, 0.005, 0.03), smoothstep(-0.05, 0.5, y));'
  + ' vec3 c = mix(day, night, uNight); vec3 q = floor(d * 220.0); float s = step(0.996, h(q)) * smoothstep(0.0, 0.2, y) * uNight * (0.6 + 0.4 * sin(uT * 2.0 + h(q) * 40.0));'
  + ' gl_FragColor = vec4(c + vec3(s), 1.0); }';

function scene3d(view, C, Lo, PL, demo, onPick) {
  const G = NS.gl; if (!G || typeof G.view !== 'function') return null;
  const picks = [];
  const drag = { yaw: 0, v: 0, down: false, x0: 0 };
  const par = { tx: 0, ty: 0, x: 0, y: 0, sc: 0 };   // parallax: phone tilt (where the browser gives it without a prompt) + the card's scroll position
  const onTilt = (e) => { if (e.gamma == null) return; par.tx = Math.max(-1, Math.min(1, e.gamma / 30)); par.ty = Math.max(-1, Math.min(1, ((e.beta || 45) - 45) / 30)); };
  const onScroll = () => { const b = view.getBoundingClientRect(), vh = window.innerHeight || 800; par.sc = Math.max(-1, Math.min(1, (b.top + b.height / 2 - vh / 2) / vh)); };
  const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } };
  if (!calm()) { window.addEventListener('deviceorientation', onTilt, { passive: true }); window.addEventListener('scroll', onScroll, { passive: true }); onScroll(); }
  const v = G.view(view, (c) => {
    const T = c.THREE, h = c.h, S = c.scene, cam = c.camera; COST.plates = 0; const s0 = performance.now();
    cam.fov = 42; cam.near = 0.1; cam.far = 200; cam.updateProjectionMatrix();
    const night = isDay(Date.now() / 1000) ? 0 : 1;
    // sky dome + ground
    const sky = new T.Mesh(new T.SphereGeometry(80, 32, 16), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: { uNight: { value: night }, uT: { value: 0 } },
      vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: SKY_F }));
    S.add(sky);
    const ground = new T.Mesh(new T.PlaneGeometry(80, 80), new T.MeshBasicMaterial({ color: night ? 0x07040d : 0x120a22 })); ground.rotation.x = -Math.PI / 2; ground.position.y = -0.01; S.add(ground);
    const grid = new T.GridHelper(40, 40, h.color('violetMid'), h.color('violetDeep')); grid.material.transparent = true; grid.material.opacity = 0.35; grid.material.depthWrite = false; S.add(grid);
    // the street: a faint violet ribbon along the closes
    const street = new T.Line(new T.BufferGeometry().setFromPoints(Lo.towers.map((t) => new T.Vector3(t.x, 0.03, t.z))), new T.LineBasicMaterial({ color: h.color('violet'), transparent: true, opacity: 0.8 })); S.add(street);
    // skyline (one InstancedMesh)
    const n = Lo.towers.length, bw = Lo.bw;
    const geo = new T.BoxGeometry(1, 1, 1); geo.translate(0, 0.5, 0);
    const aH = new Float32Array(n), aC = new Float32Array(n * 3), mint = h.color('mint'), red = h.color('red');
    const mesh = new T.InstancedMesh(geo, new T.ShaderMaterial({ vertexShader: TOWER_V, fragmentShader: TOWER_F, uniforms: { uNight: { value: night }, uT: { value: 0 } } }), n);
    const m4 = new T.Matrix4(), q0 = new T.Quaternion(), sc = new T.Vector3(), ps = new T.Vector3();
    Lo.towers.forEach((t, i) => { ps.set(t.x, 0, t.z); sc.set(0.22, 0.001, bw); m4.compose(ps, q0, sc); mesh.setMatrixAt(i, m4); aH[i] = t.h; const k = t.up ? mint : red; aC[i * 3] = k.r; aC[i * 3 + 1] = k.g; aC[i * 3 + 2] = k.b; });
    geo.setAttribute('aH', new T.InstancedBufferAttribute(aH, 1)); geo.setAttribute('aC', new T.InstancedBufferAttribute(aC, 3));
    mesh.frustumCulled = false; S.add(mesh);
    let rise = 0;   // the city grows out of the ground on arrival (0 -> 1), tower by tower from the open to now
    // lakes
    let lk = 0;
    const lakes = [], ships = [], dists = [], JOBS = [], PLATES = [];
    const lakeJob = (L) => {
      const col = h.color(L.side > 0 ? 'gold' : 'mint');
      const mat = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { uC: { value: col }, uOn: { value: L.taken ? 0.12 : 1 }, uT: { value: 0 } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv.yx; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: LAKE_F });
      const lake = new T.Mesh(new T.PlaneGeometry(0.32, LEN + 1.5), mat); lake.rotation.x = -Math.PI / 2; lake.position.set(L.x, 0.03, Z0 - LEN / 2); S.add(lake);
      if (!L.taken) {   // only the full pools get a plate in the sky (the drained ones are in the strip below): staggered, never stacked
        const lab = WM.plate(T, L.label.split(' / ')[0].replace(' (part)', ''), px(L.price), L.side > 0 ? COL.gold : COL.mint);
        lab.scale.multiplyScalar(1.9); lab.position.set(L.x, 2.4, Z0 - LEN * (0.3 + 0.16 * lk)); lk += 1; S.add(lab); COST.plates += 1; PLATES.push(lab);
      }
      let spark = null, em = null;
      if (L.taken && L.ix !== null) {
        spark = h.glowSprite(L.side > 0 ? 'gold' : 'mint', 1.1); spark.position.set(L.x, 0.25, Lo.zT(L.ix)); S.add(spark);
        if (typeof h.emitter === 'function') {   // gl v8: the drained pool's liquidity pours up where it was taken (a real sweep, not decoration)
          try { em = h.emitter({ preset: 'liquidity', max: tierN(260), color: L.side > 0 ? 'gold' : 'mint', shape: 'ring', at: [L.x, 0.1, Lo.zT(L.ix)], radius: 0.35, rate: tierN(22) }); S.add(em); } catch (_) { em = null; }
        }
      }
      return { mat, spark };
    };
    Lo.lakes.forEach((L) => JOBS.push(() => lakes.push(lakeJob(L))));
    // ships + beacons
    const shipJob = (s) => {
      const tw = Lo.towers[s.i], fly = (tw ? tw.h : 1) + 1.2;
      const g = new T.Group(); g.position.set(s.x, fly, s.z); g.userData.fly = fly;
      const trail = new T.Mesh(new T.CylinderGeometry(0.02, 0.02, fly, 6), new T.MeshBasicMaterial({ color: h.color(s.side > 0 ? 'mint' : 'red'), transparent: true, opacity: 0.5, blending: T.AdditiveBlending, depthWrite: false }));
      trail.position.set(s.x, fly / 2, s.z); S.add(trail);
      const hull = new T.Mesh(new T.ConeGeometry(0.28, 0.8, 4), new T.MeshBasicMaterial({ color: h.color(s.side > 0 ? 'mint' : 'red'), transparent: true, opacity: s.open ? 1 : 0.45 }));
      hull.rotation.z = s.side > 0 ? -Math.PI / 2 : Math.PI / 2; g.add(hull);   // long points right (up in price), short left
      const gl = h.glowSprite(s.side > 0 ? 'mint' : 'red', 1.8); gl.material.opacity = s.open ? 0.8 : 0.3; g.add(gl); S.add(g);
      const beacon = (z, col) => { if (z === null) return null; const b = new T.Mesh(new T.CylinderGeometry(0.05, 0.05, 3.2, 8), new T.MeshBasicMaterial({ color: h.color(col), transparent: true, opacity: s.open ? 0.85 : 0.25, blending: T.AdditiveBlending, depthWrite: false }));
        b.position.set(z, 1.6, s.z); S.add(b); const tip = h.glowSprite(col, 0.6); tip.position.set(z, 3.25, s.z); S.add(tip); return b; };
      beacon(s.xs, 'red'); beacon(s.xt, 'gold');
      const lab = h.textSprite(s.open ? `${s.side > 0 ? 'LONG' : 'SHORT'} ${px(s.e)}` : `${usd(s.usd)}`, { height: 0.4, color: s.open ? 'white' : s.usd > 0 ? 'mint' : 'red', weight: 700 });
      lab.position.set(s.x, fly + 0.75, s.z); S.add(lab); PLATES.push(lab);   // the trade label is clamped like the plates
      if (!s.open && s.usd > 0 && typeof h.emitter === 'function') {   // a winning closed trade: a money burst at its exit, now and every 9 s
        try { const em = h.emitter({ preset: 'money', max: tierN(200), shape: 'sphere', at: [s.x, fly, s.z], radius: 0.3, rate: 0 }); S.add(em); g.userData.money = em; } catch (_) { /* no particles */ }
      }
      return { g, s };
    };
    Lo.ships.forEach((s2) => JOBS.push(() => ships.push(shipJob(s2))));
    // districts: one per account, behind the skyline
    const nD = PL.length, dz = Z0 - LEN - 3.5, dw = Math.min(5.5, 14 / Math.max(1, nD));
    const topH = Math.max(0.6, ...PL.map((P) => (P.size === null ? 0.6 : 0.8 + P.size * 3.2)));
    const distJob = (P, i) => {
      const g = new T.Group(), x0 = (nD === 1 ? 0 : (i / (nD - 1) - 0.5) * (14 - dw)); g.position.set(x0, 0, dz); g.scale.setScalar(1.25);
      const hgt = P.size === null ? 0.6 : 0.8 + P.size * 3.2, col = P.armed === 'armed' ? 'gold' : P.armed === 'on' ? 'mint' : 'violet';
      let seed = 0; for (const ch of P.key || P.name) seed = (seed * 31 + ch.charCodeAt(0)) % 9973;
      const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
      for (let k = 0; k < 7; k += 1) {
        const hh = hgt * (k === 3 ? 1 : 0.35 + rnd() * 0.5), b = new T.Mesh(new T.BoxGeometry(0.42, hh, 0.42), new T.MeshBasicMaterial({ color: 0x1a0f30 }));
        b.position.set((k - 3) * dw * 0.13, hh / 2, (rnd() - 0.5) * 0.9); g.add(b);
        const e = new T.LineSegments(new T.EdgesGeometry(b.geometry), new T.LineBasicMaterial({ color: h.color(col), transparent: true, opacity: k === 3 ? 0.95 : 0.5 }));
        e.position.copy(b.position); g.add(e);
      }
      const glow = h.glowSprite(col, hgt * 1.4); glow.material.opacity = P.armed === 'armed' || P.armed === 'on' ? 0.45 : 0.15; glow.position.y = hgt * 0.6; g.add(glow);
      const lab = WM.plate(T, P.name, P.bal.usd === null ? 'not reported' : P.bal.text, P.bal.usd === null ? COL.mute : P.funded ? COL.gold : COL.mint);
      lab.scale.multiplyScalar(nD > 4 ? 2.2 : 2.5); lab.position.set(0, (nD > 3 ? topH * 0.55 + 0.4 : hgt + 1.3) + (nD > 3 && i % 2 ? 1.4 : 0), 0); g.add(lab); COST.plates += 1; PLATES.push(lab);   // 4+ accounts: two even rows over the tallest district, never stacked
      S.add(g); return { g, P, hgt };
    };
    PL.forEach((P, i) => JOBS.push(() => dists.push(distJob(P, i))));
    const tmp = new T.Vector3(), right = new T.Vector3(), up2 = new T.Vector3(), fwd = new T.Vector3(), wsc = new T.Vector3(); let t0 = null; COST.setup = performance.now() - s0;
    return {
      update(dt, t) {
        if (JOBS.length) { const j0 = performance.now(); while (JOBS.length && performance.now() - j0 < 6) JOBS.shift()(); COST.jobMax = Math.max(COST.jobMax || 0, performance.now() - j0); c.invalidate(400); }   // build the rest in <= 6 ms slices (one job may run past)
        const c0 = performance.now();
        if (t0 === null) t0 = t;
        const k = Math.min(1, (t - t0) / 1.8), e = 1 - Math.pow(1 - k, 3);   // the arrival flight (1.8 s)
        if (rise < 1) {
          rise = Math.min(1, rise + dt / 1.4);
          Lo.towers.forEach((tw, i) => { const f = Math.max(0, Math.min(1, rise * 1.6 - i / Math.max(1, n) * 0.6)); ps.set(tw.x, 0, tw.z); sc.set(0.22, Math.max(0.001, tw.h * (1 - Math.pow(1 - f, 3))), bw); m4.compose(ps, q0, sc); mesh.setMatrixAt(i, m4); });
          mesh.instanceMatrix.needsUpdate = true;
        }
        if (!drag.down) { drag.v *= Math.pow(0.04, dt); drag.yaw += drag.v * dt; drag.yaw *= Math.pow(0.35, dt); }   // springy: flicks coast, then settle home
        par.x += (par.tx - par.x) * Math.min(1, dt * 4); par.y += (par.ty + par.sc - par.y) * Math.min(1, dt * 4);
        const yaw = Math.sin(t * 0.06) * 0.22 + drag.yaw + par.x * 0.18, dist = 18 - 5 * e, ht = 16 - 6.5 * e + par.y * 1.6, cz = Z0 - LEN * 0.35;   // fly in from high above, then a slow drift
        cam.position.set(Lo.cx + Math.sin(yaw) * dist, ht, cz + Math.cos(yaw) * dist); cam.lookAt(Lo.cx, 0, cz - 7.5);
        sky.material.uniforms.uT.value = t; mesh.material.uniforms.uT.value = t;
        lakes.forEach((L, i) => { L.mat.uniforms.uT.value = t; if (L.spark) L.spark.material.opacity = 0.5 + 0.4 * Math.sin(t * 3 + i); });
        ships.forEach((S2, i) => {
          S2.g.position.y = S2.g.userData.fly + Math.sin(t * 1.4 + i) * 0.08;
          const em = S2.g.userData.money; if (em && t - (S2.g.userData.last || -99) > 9) { S2.g.userData.last = t; try { em.burst(tierN(90)); } catch (_) { /* fine */ } }
        });
        picks.length = 0; const w = view.clientWidth, hh = view.clientHeight;
        dists.forEach((D) => { tmp.set(D.g.position.x, D.hgt * 0.75, D.g.position.z).project(cam); picks.push({ x: (tmp.x + 1) / 2 * w, y: (1 - tmp.y) / 2 * hh, r: 40, i: D.P.i }); });
        // critic v8 r2: every plate stays 12 px inside the card on BOTH sides (its anchor slides along the plate, toward the centre)
        const vw = view.clientWidth || 1; let out = 0;
        cam.matrixWorld.extractBasis(right, up2, fwd);
        for (const pl of PLATES) {
          pl.getWorldPosition(tmp); pl.getWorldScale(wsc);
          const a = tmp.clone().project(cam), b2 = tmp.addScaledVector(right, wsc.x).project(cam);
          const sx = (a.x + 1) / 2 * vw, wp = Math.abs(b2.x - a.x) / 2 * vw;
          let cx = 0.5;
          if (wp > 1 && wp < vw - 24) { const lo = 1 - (vw - 12 - sx) / wp, hi = (sx - 12) / wp; cx = Math.max(lo, Math.min(hi, 0.5)); }
          pl.center.x += (Math.max(-1.5, Math.min(2.5, cx)) - pl.center.x) * Math.min(1, dt * 8);
          const L0 = sx - pl.center.x * wp; if (a.z < 1 && (L0 < 11 || L0 + wp > vw - 11)) out += 1;
        }
        COST.platesOut = out;
        const ms = performance.now() - c0; COST.frames += 1; if (ms > COST.max) COST.max = ms;
      },
      resize() {},
    };
  }, { host: view.closest('.xc-stage') || view, poster: () => () => {}, still: false, backdrop: 'opaque', fx: { bloom: 0.45, threshold: 0.8 } });   // gl 37079bd3: the world stays behind the stage
  const pd = (e) => { drag.down = true; drag.x0 = e.clientX; drag.v = 0; drag.moved = 0; };
  const pm = (e) => { if (!drag.down) return; const dx = (e.clientX - drag.x0) / Math.max(1, view.clientWidth); drag.x0 = e.clientX; drag.yaw -= dx * 2.4; drag.v = -dx * 2.4 * 60; drag.moved += Math.abs(dx); };
  const pu = (e) => {
    const was = drag.down; drag.down = false; if (!was || drag.moved > 0.02) return;
    const b = view.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
    let best = null, bd = Infinity; for (const p of picks) { const d = Math.hypot(p.x - x, p.y - y); if (d < p.r && d < bd) { bd = d; best = p; } }
    if (best) onPick(best.i);
  };
  view.addEventListener('pointerdown', pd); window.addEventListener('pointermove', pm); window.addEventListener('pointerup', pu);
  return { v, destroy() { window.removeEventListener('deviceorientation', onTilt); window.removeEventListener('scroll', onScroll); view.removeEventListener('pointerdown', pd); window.removeEventListener('pointermove', pm); window.removeEventListener('pointerup', pu); try { v.remove(); } catch (_) { /* gone */ } } };
}

// ------------------------------------------------------------------------------------------------ mount
export function mount(host, ctx) {
  const Cx = ctx && typeof ctx === 'object' ? ctx : {}, base = Cx.base ? new URL(Cx.base, location.href).href : new URL('./', import.meta.url).href;
  host.classList.add('xc', 'x-root'); host.textContent = '';
  const head = el('div', 'xc-head'), h2 = el('h2', 'xc-title', 'NQ City'), chip = el('span', 'xc-chip', 'loading');
  head.append(h2, chip);
  const bar = el('div', 'xc-bar'), nq = el('span', 'xc-nq', `NQ ${DASH}`), info = el('button', 'xc-info', 'i');
  info.type = 'button'; info.setAttribute('aria-expanded', 'false'); info.setAttribute('aria-label', 'How to read NQ City');
  bar.append(nq, info);
  const more = el('div', 'xc-more'); more.hidden = true;
  more.append(el('p', 'xc-more-p', 'Towers = the session\'s 5-minute bars (height = the bar\'s range, mint up / red down), left = the open; further back = higher price.'),
    el('p', 'xc-more-p', 'Lakes = liquidity at the levels (gold = highs, mint = lows); a drained lake was taken, the spark marks where.'),
    el('p', 'xc-more-p', 'Ships = our trades: red beacon = stop, gold beacon = target. Districts = your accounts (tower height = balance, glow = armed). Drag to turn; tap a district.'));
  info.addEventListener('click', () => { more.hidden = !more.hidden; info.setAttribute('aria-expanded', String(!more.hidden)); });
  const stage = el('div', 'xc-stage'), view = el('div', 'xc-view'), post = el('div', 'xc-poster'), sky = el('span', 'xc-sky');
  view.setAttribute('aria-hidden', 'true'); stage.append(post, view, sky);
  const lakesEl = el('div', 'xc-lakes'), distEl = el('div', 'xc-dists'); distEl.setAttribute('role', 'list');
  host.append(head, bar, more, stage, lakesEl, distEl);
  try { if (NS.design && NS.design.holo) NS.design.holo(stage, { z: 2 }); } catch (_) { /* plain */ }
  let alive = true, demo = !!Cx.demo, s3 = null, sheet = null, sig = '', PL = [], C = null, Lo = null, timer = 0, tries = 0;

  const pick = (i) => { const P = PL[i]; if (!P) return; if (!sheet) sheet = WM.makeSheet(); sheet.open(P.name + (P.stageText ? ' · ' + P.stageText : ''), WM.rows(P, demo)); };
  const words = () => {
    const L = LAND.state(), now = Date.now() / 1000;
    nq.textContent = L.last ? `NQ ${px(L.last.px)} · ${ago(now - L.last.t)}${L.last.src === 'pc' ? ' · PC' : L.last.src === 'file' ? ` · ${String(L.session || '').slice(5)} file` : ''}${C && C.demo ? ' · DEMO' : ''}` : `NQ ${DASH}`;
    sky.textContent = `${isDay(now) ? 'DAY' : 'NIGHT'} · ${etParts(now).hm} ET`;
    chip.textContent = C && C.demo ? 'DEMO' : C ? `${C.bars.length} bars · ${C.levels.length} lakes · ${C.trades.length} ships` : DASH;
    chip.dataset.lvl = C && C.demo ? 'demo' : C ? 'ok' : 'none';
  };
  const drawLists = () => {
    lakesEl.textContent = '';
    for (const L of (Lo ? Lo.lakes : [])) {
      const r = el('span', 'xc-lake'); r.dataset.side = L.side > 0 ? 'hi' : 'lo'; r.dataset.taken = L.taken ? '1' : '0';
      r.textContent = `${L.label} ${px(L.price)} · ${L.taken ? `taken ${L.at ? etParts(L.at).hm : ''}` : 'full'}`; lakesEl.appendChild(r);
    }
    if (Lo && !Lo.lakes.length) lakesEl.appendChild(el('span', 'xc-lake', 'No levels in this data yet'));
    else if (Lo && !Lo.lakes.some((L) => L.taken)) lakesEl.appendChild(el('span', 'xc-lake xc-lake-none', 'No pool taken yet this session'));
    distEl.textContent = '';
    PL.forEach((P) => {
      const b = el('button', 'xc-dist'); b.type = 'button'; b.setAttribute('role', 'listitem'); b.dataset.key = P.key; b.dataset.armed = P.armed;
      b.append(el('span', 'xc-dn', P.name), el('b', 'xc-dv', P.bal.usd === null ? 'not reported' : P.bal.text));
      try { if (NS.design && NS.design.age) { const a = NS.design.age(P.age.s === null ? null : Date.now() - P.age.s * 1000, { fresh: 120, stale: 1800, demo }); const nd = a && a.el ? a.el : a; if (nd && nd.nodeType === 1) b.appendChild(nd); } } catch (_) { /* no chip */ }
      b.setAttribute('aria-label', `${P.name} district: ${P.bal.text}, ${P.armedText}. Open its numbers`);
      b.addEventListener('click', () => pick(P.i)); distEl.appendChild(b);
    });
  };
  const draw = () => {
    words(); drawLists();
    host.dataset.state = (C && C.demo) || demo ? 'demo' : 'live';
    if (!C) { post.textContent = ''; post.appendChild(el('p', 'xc-empty', `${DASH} no NQ bars yet: the city is still dark`)); return; }
    const nsig = JSON.stringify([C.t, C.bars.length, C.levels.map((l) => [l.price, l.taken]), C.trades.length, PL.map((P) => [P.key, P.bal.text, P.armed])]);
    if (nsig === sig) return; sig = nsig;
    const p0 = performance.now(); try { poster(post, C, Lo, PL); } catch (_) { /* the 3D still comes */ } COST.poster = performance.now() - p0;
    if (s3) { s3.destroy(); s3 = null; stage.classList.remove('xc-3d'); }
    if (!seen) { want3d = true; return; }   // motion: the city builds only when its stage is on (or near) the screen
    s3 = scene3d(view, C, Lo, PL, demo, pick); if (s3) stage.classList.add('xc-3d');
  };
  let seen = typeof IntersectionObserver !== 'function', want3d = false;
  const io = seen ? null : new IntersectionObserver((es) => {
    if (!es.some((e) => e.isIntersecting) || seen) return; seen = true; io.disconnect();
    if (want3d && alive && C) { want3d = false; s3 = scene3d(view, C, Lo, PL, demo, pick); if (s3) stage.classList.add('xc-3d'); }
  }, { rootMargin: '200px 0px' });
  if (io) io.observe(stage);
  const refresh = async () => {
    const A = await WM.accountsPlanets(base, { demo }); if (!alive) return;
    if (A) { PL = A.PL; demo = demo || A.demo; }
    if (!demo) LAND.refreshPrice();
    C = LAND.city(); Lo = C ? layout(C) : null; draw();
    if ((!C || !PL.some((P) => P.bal.usd !== null)) && tries < 6) { tries += 1; setTimeout(() => { if (alive) refresh(); }, 2500); }
  };
  const onLand = () => { const c2 = LAND.city(); if (c2 && (!C || c2.t !== C.t || c2.bars.length !== C.bars.length)) { C = c2; Lo = layout(C); draw(); } else words(); };
  window.addEventListener('nqw-land', onLand);
  LAND.start(demo ? { demo: true, base } : { base });
  refresh();
  timer = setInterval(() => { if (!document.hidden) { words(); if (!Cx.demo) refresh(); } }, 60000);
  return {
    refresh, model: () => ({ city: C, layout: Lo, districts: PL, demo: !!((C && C.demo) || demo) }),
    destroy() { alive = false; if (io) io.disconnect(); clearInterval(timer); window.removeEventListener('nqw-land', onLand); if (s3) s3.destroy(); if (sheet) sheet.close(); host.textContent = ''; host.classList.remove('xc'); },
  };
}

NS.city = Object.assign(NS.city || {}, { mount, layout, isDay, cost: () => ({ ...COST }) });
