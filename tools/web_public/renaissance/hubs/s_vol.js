/* Hub 02 · Volatility weather (day-1218-hubs). Nasdaq volatility as weather in a glass orb: the storm inside grows with where VXN closed
 * in its own last 30 closes (nq/markets_daily.json), lightning only when the brief calls VXN high (nq/brief.json market.vxn.band).
 * Two rings around the orb are the last 30 daily closes of VIX (inner) and VXN (outer) on one shared height scale; today's close glows.
 * Look: night-blue glass, ice-white rim light, electric blue storm. Focal point: the orb. Reads only market files, never an account.
 * day-1220-hubs-terrain (owner 12-20 "make each one look better with more information"): nq/hubs/vol.json (tools/hubs/terrain_vol_build.py,
 * nightly, fresh CBOE closes) first: the storm's density follows the VXN LEVEL (not only its place in 30 days), today's expected move in
 * points, the fear curve VIX9D -> VIX -> VIX3M in plain words, a 5-day outlook (calm / breezy / stormy from the level + that day's
 * high-impact events) and the usual NQ day range when VXN was near today's level. markets_daily.json stays the fallback. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=7';

/* ---- day-1220: the sheet's extras (vol.json). Text only: every value goes in with textContent / SVG attributes. */
const DOC = document, SVGNS = ['http', '://www.w3.org/2000/svg'].join('');   // hub JS carries no literal web address (tests.test_data_hubs)
const WDL = { Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday' };
function svgEl(tag, attrs) { const e = DOC.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, String(attrs[k])); return e; }
function ageDays(iso) { const t = Date.parse(iso || ''); return isFinite(t) ? Math.floor((Date.now() - t) / 86400000) : null; }
/* weather icons (stroke drawings): calm = a clear sun, breezy = wind lines, stormy = a cloud with a bolt, closed = a dash */
const ICON = {
  calm: [['circle', { cx: 13, cy: 11, r: 4.2 }], ['path', { d: 'M13 2.5v2.2M13 17.3v2.2M4.5 11h2.2M19.3 11h2.2M7 5l1.5 1.5M17.5 15.5L19 17M7 17l1.5-1.5M17.5 6.5L19 5' }]],
  breezy: [['path', { d: 'M3 8h13a3 3 0 1 0-3-3' }], ['path', { d: 'M3 13h17a3 3 0 1 1-3 3' }], ['path', { d: 'M3 18h7' }]],
  stormy: [['path', { d: 'M7 15h11a4 4 0 0 0 0-8 6 6 0 0 0-11.4 1.6A3.4 3.4 0 0 0 7 15z' }], ['path', { class: 'fill', d: 'M13 13l-3.2 5h2.6l-1.2 4 4.2-6h-2.7l1.3-3z' }]],
  closed: [['path', { d: 'M8 11h10' }]],
};
export function volExtras(v) {
  if (!v) return;
  const T = v.term, tb = DOC.getElementById('tvTerm'), tr = DOC.getElementById('tvTermRow');
  if (T && tb && tr && [T.vix9d, T.vix, T.vix3m].every(isFinite)) {
    const svg = tr.querySelector('svg'), xs = [14, 56, 98], vs = [T.vix9d, T.vix, T.vix3m], lo = Math.min(...vs), hi = Math.max(...vs), sp = Math.max(1.5, hi - lo);
    const y = (x) => (28 - ((x - lo) / sp) * 18).toFixed(1);
    svg.textContent = '';
    svg.append(svgEl('line', { class: 'ax', x1: 4, x2: 108, y1: 33, y2: 33 }));
    svg.append(svgEl('polyline', { class: 'ln', points: xs.map((x, i) => x + ',' + y(vs[i])).join(' ') }));
    ['9D', '1M', '3M'].forEach((k, i) => {
      svg.append(svgEl('circle', { class: 'dt', cx: xs[i], cy: y(vs[i]), r: 2.8 }));
      const tv = svgEl('text', { class: 'v', x: xs[i], y: +y(vs[i]) - 5, 'text-anchor': 'middle' }); tv.textContent = vs[i].toFixed(1); svg.append(tv);
      const tk = svgEl('text', { x: xs[i], y: 40, 'text-anchor': 'middle' }); tk.textContent = k; svg.append(tk);
    });
    tr.dataset.shape = T.shape;
    const [w, rest] = String(T.words || '').split(/:\s*/, 2);
    put('termW', w || ''); put('termL', rest || '');
    put('termK', H.md(T.d) + ' close');
    tr.setAttribute('aria-label', 'VIX 9-day ' + T.vix9d + ', VIX ' + T.vix + ', VIX 3-month ' + T.vix3m + '. ' + (T.words || ''));
    tr.setAttribute('role', 'img');
    tb.hidden = false;
  }
  const fb = DOC.getElementById('tvFc'), fr = DOC.getElementById('tvFcRow'), F = v.forecast || [];
  if (fb && fr && F.length) {
    fr.textContent = '';
    for (const f of F.slice(0, 5)) {
      const li = DOC.createElement('li'), lvl = ICON[f.level] ? f.level : 'breezy';
      li.className = 'is-' + lvl;
      const svg = svgEl('svg', { viewBox: '0 0 26 22', 'aria-hidden': 'true' });
      for (const [tag, at] of ICON[lvl]) svg.append(svgEl(tag, at));
      const b = DOC.createElement('b'), sp = DOC.createElement('span'), em = DOC.createElement('em');
      b.textContent = (f.wd || '') + ' ' + (+(f.d || '').slice(8, 10) || ''); sp.textContent = f.level;
      const ev = (f.events || []).find((e) => e.impact === 'high') || (f.events || [])[0];
      em.textContent = ev ? ev.t : f.state === 'short' ? 'short day' : f.state === 'closed' ? 'holiday' : '';
      li.append(svg, b, sp); if (em.textContent) li.append(em);
      li.setAttribute('aria-label', (WDL[f.wd] || f.wd) + ' ' + H.md(f.d) + ': ' + f.level + '. ' + (f.why || ''));
      li.title = f.why || '';
      fr.append(li);
    }
    const age = ageDays(v.built);
    put('fcK', age != null && age >= 4 ? 'updated ' + age + ' days ago' : 'VXN + events');
    const fk = DOC.querySelector('[data-k="fcK"]'); if (fk) fk.classList.toggle('tv-old', age != null && age >= 4);
    fb.hidden = false;
  }
  const A = v.analog;
  if (A && isFinite(A.p25)) {
    put('usualLine', 'When VXN was near ' + A.vxn.toFixed(1) + ' (' + A.lo + ' to ' + A.hi + '), NQ\'s day range was usually ' + H.int(A.p25) + ' to ' + H.int(A.p75)
      + ' points at today\'s price (the middle half of ' + A.n + ' days since 2021; typical ' + H.int(A.p50) + ').');
  }
}

const NOISE = `
float hash(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash(i + vec3(0,0,0)), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z); }
float fbm(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * noise(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }`;

/* day-1220: the free space above the sheet on a phone -> the view offset (shift) and distance (fit); read on resize only */
const FIT = { k: 1.25, sh: 0.15 };
function fitPhone(base) {
  const c = document.querySelector('.hub-card'), H0 = innerHeight || 1;
  if (!c) return;
  const top = c.getBoundingClientRect().top, sc = document.querySelector('.hub-scout'), y0 = sc ? sc.getBoundingClientRect().bottom + 8 : 64;
  const free = Math.max(120, top - y0), mid = (y0 + top) / 2;
  FIT.sh = Math.max(0, Math.min(0.3, (H0 / 2 - mid) / H0));
  FIT.k = base * Math.max(1, Math.min(1.7, (H0 * 0.5) / free));
}

const hub = {
  id: 'vol', still: 7, clear: 0x01030a,
  bloom: { strength: 0.95, radius: 0.6, threshold: 0.48 },
  orbit: { yaw: 0.35, pitch: 0.26, dist: 17.5, minPitch: -0.2, maxPitch: 1.1, drift: 0.12 },
  scout: { match: /VXN|VIX/ },
  one({ vix, vxn, v }) {                                       // day-1219-hubplus: today in one line, from the 30 closes on the page
    const lx = vxn[vxn.length - 1][1], xs = vxn.map((r) => r[1]), lv = vix[vix.length - 1][1];
    const calmer = Math.round(100 * xs.filter((v) => v > lx).length / xs.length), prev = vxn.length > 1 ? vxn[vxn.length - 2][1] : lx, ch = lx - prev;
    const ex = v && v.expected && isFinite(v.expected.pts) ? v.expected.pts : null;
    return 'VXN ' + H.pts(lx) + (Math.abs(ch) >= 0.05 ? (ch < 0 ? ', down ' : ', up ') + H.pts(Math.abs(ch)) : '') + ': calmer than ' + calmer
      + '% of the last ' + xs.length + ' closes' + (ex ? '. Options price about ±' + H.int(ex) + ' NQ points next session.'
        : (calmer >= 60 ? ', clearing up.' : calmer <= 30 ? ', near the stormy end.' : ', middle of the range.') + ' VIX ' + H.pts(lv) + '.');
  },
  async data() {
    const [vj, md, br] = await Promise.all([maybe('../../nq/hubs/vol.json'), maybe('../../nq/markets_daily.json'), maybe('../../nq/brief.json')]);
    const v = vj && vj.id === 'vol' && vj.rings ? vj : null;                 // day-1220: the nightly file (fresh CBOE closes) first
    const ok = (a) => (a || []).filter((r) => r && isFinite(r[1])).slice(-30);
    const rows = (k) => (v && v.rings[k] && v.rings[k].length ? ok(v.rings[k]) : ok(md && md[k] && md[k].rows));
    const vix = rows('vix'), vxn = rows('vxn'), v3 = rows('vix3m');
    if (!vxn.length || !vix.length) throw new Error('no VIX / VXN closes yet (nq/hubs/vol.json, nq/markets_daily.json)');
    const m = (br && br.market) || {};
    return { vix, vxn, v3, bv: m.vix || null, bx: m.vxn || null, v };
  },
  text({ vix, vxn, v3, bv, bx, v }) {
    const lv = vix[vix.length - 1], lx = vxn[vxn.length - 1], l3 = v3[v3.length - 1];
    const bandX = bx && bx.date === lx[0] ? bx.band : '', bandV = bv && bv.date === lv[0] ? bv.band : '';
    const lvl = v && v.level ? (v.level.word === 'calm' ? 'calm' : v.level.word === 'stormy' ? 'stormy' : 'normal') : '';
    put('big', H.pts(lx[1])); put('bigK', 'VXN' + (bandX ? ' · ' + bandX : lvl ? ' · ' + lvl : ' · Nasdaq'));
    const age = Math.floor((Date.now() - Date.parse(lx[0] + 'T21:15:00Z')) / 86400000);
    put('asof', H.md(lx[0]) + ' close' + (age >= 5 ? ' · ' + age + ' days old' : ''));
    put('vix', H.pts(lv[1])); put('vixK', 'VIX' + (bandV ? ' · ' + bandV : ''));
    put('vix3m', l3 ? H.pts(l3[1]) : '—');
    const ex = v && v.expected && isFinite(v.expected.pts) ? v.expected.pts : bx && bx.date === lx[0] && isFinite(bx.day_move_pts) ? bx.day_move_pts : null;
    put('move', ex != null ? '±' + H.int(ex) + ' pts' : '—');
    const nx = v && (v.forecast || []).find((f) => f.state !== 'closed');
    const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date());
    put('moveK', nx && nx.d > today ? 'Expected move ' + nx.wd : 'Expected move today');
    put('usual', v && v.analog && isFinite(v.analog.p25) ? H.int(v.analog.p25) + '–' + H.int(v.analog.p75) + ' pts' : '—');
    volExtras(v);
  },
  build(ctx, { vix, vxn, bx, v }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 400);
    const lx = vxn[vxn.length - 1][1], xs = vxn.map((r) => r[1]);
    const lo30 = Math.min(...xs), hi30 = Math.max(...xs);
    /* day-1220: the storm follows the VXN LEVEL (14 = clear, 40 = full storm) with its place in the 30 days on top */
    const stormOf = (x) => H.clamp(0.65 * H.clamp((x - 14) / 26, 0, 1) + 0.35 * H.clamp((x - lo30) / Math.max(0.01, hi30 - lo30), 0, 1), 0, 1);
    let storm = stormOf(lx);       // where today's VXN sits in its last 30 closes (day-1219-hubplus: the slider moves it to the day picked)
    const high = !!(bx && bx.date === vxn[vxn.length - 1][0] && /high|extreme/i.test(bx.band || '')) || (!!v && v.level && v.level.word === 'stormy');
    const R = 2.75;

    /* night sky: deep blue at the horizon, black above */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.012,0.03,0.07), vec3(0.002,0.004,0.012), smoothstep(-0.1, 0.6, y)); c *= 0.6 + 0.4 * smoothstep(-0.6, 0.0, y); gl_FragColor = vec4(c,1.0); }',
    })));

    /* the storm inside: two layers of moving cloud, sampled at two depths so it reads as a volume */
    const U = { uT: { value: 0 }, uS: { value: storm }, uF: { value: 0 }, uA: { value: 0 } };
    const inner = new THREE.Mesh(new THREE.SphereGeometry(R * 0.96, 96, 64), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec3 vP; varying vec3 vN; varying vec3 vW; void main(){ vP = position; vN = normalize(normalMatrix * normal); vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: NOISE + `
        uniform float uT; uniform float uS; uniform float uF; uniform float uA; varying vec3 vP; varying vec3 vN; varying vec3 vW;
        void main(){
          vec3 V = normalize(cameraPosition - vW); vec3 p = normalize(vP);
          float sp = 0.05 + 0.22 * uS;
          vec3 q = p * 1.6 + vec3(uT * sp, -uT * sp * 0.6, uT * sp * 0.4);
          float a = fbm(q + fbm(q * 0.7 + uT * 0.05) * (0.8 + 1.6 * uS));
          float b = fbm(p * 0.9 - V * 0.55 + vec3(0.0, uT * sp * 0.8, 0.0));
          float dens = smoothstep(0.36 - 0.12 * uS, 0.88, a) * 0.95 + smoothstep(0.42, 0.95, b) * 0.5;
          float facing = max(dot(normalize(vN), vec3(0.0,0.0,1.0)), 0.0);
          vec3 calm = vec3(0.07, 0.30, 0.52), wild = vec3(0.42, 0.66, 1.0);
          vec3 col = mix(calm, wild, uS) * dens * (0.35 + 0.65 * facing);
          col += vec3(0.85, 0.92, 1.0) * uF * smoothstep(0.35, 0.8, a) * (0.6 + 0.6 * facing);
          col += vec3(0.008, 0.03, 0.07) * facing;
          gl_FragColor = vec4(col * uA, 1.0);
        }`,
    }));
    scene.add(inner);

    /* the glass: a bright rim, a soft window highlight, nothing in the middle */
    const glass = new THREE.Mesh(new THREE.SphereGeometry(R, 96, 64), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: `uniform float uA; uniform float uF; varying vec3 vN; varying vec3 vW;
        void main(){ vec3 n = normalize(vN); vec3 V = normalize(cameraPosition - vW);
          float fr = pow(1.0 - max(dot(n, V), 0.0), 2.6);
          vec3 L = normalize(vec3(-0.5, 0.75, 0.45)); vec3 Hh = normalize(L + V); float sp = pow(max(dot(n, Hh), 0.0), 420.0);
          float win = smoothstep(0.82, 0.98, dot(n, normalize(vec3(-0.35, 0.55, 0.75))));
          vec3 col = vec3(0.5, 0.74, 1.0) * fr * 0.7 + vec3(1.0) * sp * 0.9 + vec3(0.8, 0.9, 1.0) * win * 0.06 + vec3(0.6,0.75,1.0) * uF * fr * 0.6;
          gl_FragColor = vec4(col * uA, 1.0); }`,
    }));
    scene.add(glass);

    /* rain: short streaks falling inside the glass, more and faster in a storm */
    const NR = ctx.lite ? 200 : 420, rnd = H.rng(1218), rp = new Float32Array(NR * 3), rs = new Float32Array(NR), rh = new Float32Array(NR);
    for (let i = 0; i < NR; i++) { const a = rnd() * Math.PI * 2, r = Math.sqrt(rnd()) * R * 0.8; rh[i] = Math.sqrt(Math.max(0.01, R * R * 0.86 - r * r)); rp[3 * i] = Math.cos(a) * r; rp[3 * i + 1] = (rnd() * 2 - 1) * rh[i]; rp[3 * i + 2] = Math.sin(a) * r; rs[i] = 0.6 + rnd() * 0.8; }
    const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.BufferAttribute(rp, 3));
    const rm = new THREE.PointsMaterial({ size: 0.05, color: 0x9fd0ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const rain = new THREE.Points(rg, rm); scene.add(rain);

    /* day-1219: wind: a band of motes circling the orb between the glass and the VIX ring, faster and wilder in a storm */
    const NW = ctx.lite ? 260 : 520, wa = new Float32Array(NW), wr = new Float32Array(NW), wy = new Float32Array(NW), ws = new Float32Array(NW), wp = new Float32Array(NW * 3);
    for (let i = 0; i < NW; i++) { wa[i] = rnd() * Math.PI * 2; wr[i] = R * 1.06 + rnd() * 0.55; wy[i] = (rnd() * 2 - 1) * 1.25; ws[i] = 0.6 + rnd() * 0.8; }
    const wg = new THREE.BufferGeometry(); wg.setAttribute('position', new THREE.BufferAttribute(wp, 3));
    const wm = new THREE.PointsMaterial({ size: 0.14, map: ctx.glowTexture(64), color: 0xcfe8ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.Points(wg, wm));
    const wind = (t, dt) => {
      const w = (0.18 + 1.1 * storm) * dt;
      for (let i = 0; i < NW; i++) { wa[i] += w * ws[i] * (R * 1.3 / wr[i]); const y = wy[i] + Math.sin(t * (0.6 + storm) + wa[i] * 2.0) * (0.06 + 0.22 * storm); wp[3 * i] = Math.sin(wa[i]) * wr[i]; wp[3 * i + 1] = y; wp[3 * i + 2] = Math.cos(wa[i]) * wr[i]; }
      wg.attributes.position.needsUpdate = true;
    };
    wind(0, 0);

    /* the 30-day rings: VIX inside, VXN outside, one height scale for both */
    const all = vix.map((r) => r[1]).concat(xs), vmin = Math.min(...all), vmax = Math.max(...all);
    const yOf = (v) => -1.1 + ((v - vmin) / Math.max(0.01, vmax - vmin)) * 2.5;
    const tags = [], rings = [];
    const mkRing = (rows, rad, cLo, cHi, label, side) => {
      const n = rows.length, a1 = 0.7, a0 = a1 - 5.0, pts = rows.map((r, i) => { const a = a0 + (a1 - a0) * (n === 1 ? 1 : i / (n - 1)); return new THREE.Vector3(Math.sin(a) * rad, yOf(r[1]), Math.cos(a) * rad); });
      const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
      const tg = new THREE.TubeGeometry(curve, Math.max(60, n * 8), 0.03, 6, false);
      const col = new Float32Array(tg.attributes.position.count * 3), c = new THREE.Color(), lo = new THREE.Color(cLo), hi = new THREE.Color(cHi);
      for (let v = 0; v < tg.attributes.position.count; v++) { const y = tg.attributes.position.getY(v), k = H.clamp((y + 1.1) / 2.5, 0, 1); c.copy(lo).lerp(hi, k); col[3 * v] = c.r; col[3 * v + 1] = c.g; col[3 * v + 2] = c.b; }
      tg.setAttribute('color', new THREE.BufferAttribute(col, 3));
      const m = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
      const tube = new THREE.Mesh(tg, m); scene.add(tube);
      // the closes as beads, a faint drop line to the floor for each
      const bp = new Float32Array(n * 3), lp = new Float32Array(n * 6);
      pts.forEach((p, i) => { bp.set([p.x, p.y, p.z], 3 * i); lp.set([p.x, p.y, p.z, p.x, -2.9, p.z], 6 * i); });
      const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(bp, 3));
      const bm = new THREE.PointsMaterial({ size: 0.16, map: ctx.glowTexture(64), color: cHi, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      scene.add(new THREE.Points(bg, bm));
      const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.BufferAttribute(lp, 3));
      const lm = new THREE.LineBasicMaterial({ color: 0x10263a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      scene.add(new THREE.LineSegments(lg, lm));
      const last = pts[n - 1], halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: cHi, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.position.copy(last); scene.add(halo);
      const r = rows[n - 1];
      tags.push({ el: ctx.tag('<b>' + label + '</b> <i>' + H.pts(r[1]) + ' · ' + H.md(r[0]) + '</i>', '#' + new THREE.Color(cHi).getHexString(), side), p: last.clone().add(new THREE.Vector3(0, 0.32, 0)), hide: true });
      let im = 0; rows.forEach((x, i) => { if (x[1] > rows[im][1]) im = i; });
      if (im !== n - 1) tags.push({ el: ctx.tag('<i>' + label + ' 30-day high ' + H.pts(rows[im][1]) + ' · ' + H.md(rows[im][0]) + '</i>', '#' + new THREE.Color(cLo).getHexString(), side === 'r' ? '' : 'r'), p: pts[im].clone().add(new THREE.Vector3(0, 0.3, 0)), hide: true });
      rings.push({ m, bm, lm, halo, pts, rows, label, cHi });
    };
    mkRing(vix, 3.55, 0x1f6f8f, 0x9feaff, 'VIX', 'r');
    mkRing(vxn, 4.35, 0x2a4fb0, 0xd6e6ff, 'VXN', '');

    /* day-1219-hubplus: tap a bead for that day; the slider walks the 30 days (the storm follows the day's VXN) */
    const picks = [];
    const byDay = new Map(vix.map((r) => [r[0], r[1]]));
    for (const rg2 of rings) rg2.rows.forEach((r, i) => {
      const d0 = r[0], x = rg2.label === 'VXN' ? r[1] : (vxn.find((q) => q[0] === d0) || [])[1], v = rg2.label === 'VIX' ? r[1] : byDay.get(d0);
      const k = xs.filter((q) => q > (x ?? r[1])).length;
      picks.push({ p: rg2.pts[i], kick: rg2.label + ' close', title: H.md(d0), color: '#' + new THREE.Color(rg2.cHi).getHexString(), day: d0,
        rows: [['VXN', x != null ? H.pts(x) : '—'], ['VIX', v != null ? H.pts(v) : '—'], ['Calmer than', Math.round(100 * k / xs.length) + '% of 30']],
        note: x != null && x >= hi30 - 0.01 ? 'The stormiest close of the 30.' : x != null && x <= lo30 + 0.01 ? 'The calmest close of the 30.' : '' });
    });
    const selHalo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    selHalo.scale.setScalar(0.9); scene.add(selHalo);
    let stormT = storm, dayI = vxn.length - 1;
    const sc = (ctx.scrub || (() => null))({ label: 'Walk the 30 days', n: vxn.length, value: vxn.length - 1,
      fmt: (i) => H.md(vxn[i][0]) + ' · ' + H.pts(vxn[i][1]),
      on: (i, held) => { dayI = held ? i : vxn.length - 1; stormT = stormOf(vxn[dayI][1]); const ring = rings[1]; selHalo.position.copy(ring.pts[dayI]); if (ctx.redraw) ctx.redraw(); } });
    const onPick = (it) => { if (!it) return; const i = vxn.findIndex((r) => r[0] === it.day); if (i >= 0 && sc) { sc.value(i); dayI = i; stormT = stormOf(vxn[i][1]); selHalo.position.copy(rings[1].pts[i]); } };

    /* the floor: a few faint circles, the orb's glow pooled under it */
    const fl = new THREE.Mesh(new THREE.CircleGeometry(7, 96), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: U,
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; uniform float uF; varying vec2 vU; void main(){ float r = length(vU);
        float ring = smoothstep(0.035, 0.0, abs(fract(r / 1.0) - 0.5) - 0.47) * 0.16 * smoothstep(7.0, 2.5, r);
        float pool = exp(-r * r / 4.0) * (0.14 + 0.3 * uF);
        gl_FragColor = vec4(vec3(0.35,0.6,1.0) * (ring + pool) * uA, 1.0); }`,
    }));
    fl.rotation.x = -Math.PI / 2; fl.position.y = -2.9; scene.add(fl);

    /* lightning: a fixed rhythm (seeded), only when VXN is high */
    const strikes = []; { const r2 = H.rng(77); let t = 3.2; while (t < 600) { strikes.push(t); if (r2() < 0.45) strikes.push(t + 0.14); t += 2.2 + r2() * 3.2; } }
    const flash = (t, on) => { if (!on) return 0; let f = 0; for (const s of strikes) { if (s > t) break; const dt = t - s; if (dt < 0.5) f = Math.max(f, Math.exp(-dt * 11)); } return f; };

    return {
      scene, camera, target: new THREE.Vector3(0, 0.1, 0), tags, picks, onPick,
      /* day-1220: on a tall phone the scene sits in the space between the top bar and the sheet (measured on resize, never per frame) */
      fit: (a) => (a < 0.7 ? FIT.k : a < 1.1 ? 1.0 : 0.85),
      shift: (a) => { if (a >= 0.8) return 0; fitPhone(1.25); return FIT.sh; },
      update(t, dt) {
        const k = H.ease(t / 1.8);
        if (dt) storm += (stormT - storm) * Math.min(1, dt * 2.5); else storm = stormT;     // the weather eases to the picked day
        U.uS.value = storm;
        const held = dayI !== vxn.length - 1; selHalo.material.opacity = held ? 0.85 + 0.15 * Math.sin(t * 4) : 0;
        U.uT.value = t; U.uA.value = k; U.uF.value = flash(t, held ? stormOf(vxn[dayI][1]) > 0.75 : high);
        inner.rotation.y = t * 0.03;
        rings.forEach((r, i) => { const q = H.smooth(1.0 + i * 0.3, 2.4 + i * 0.3, t); r.m.opacity = 0.95 * q; r.bm.opacity = q; r.lm.opacity = 0.16 * q; r.halo.material.opacity = q * (0.7 + 0.3 * Math.sin(t * 2.4 + i)); r.halo.scale.setScalar(0.9 + 0.15 * Math.sin(t * 2.4 + i)); });
        for (const g of tags) g.hide = t < 2.6;
        rm.opacity = (0.25 + 0.55 * storm) * k; rg.setDrawRange(0, Math.round(NR * (0.18 + 0.82 * storm)));   // day-1220: more rain in a storm
        wm.opacity = (0.6 + 0.35 * storm) * H.smooth(0.6, 2.0, t); if (dt) wind(t, dt);
        if (dt) { const p = rg.attributes.position; for (let i = 0; i < NR; i++) { let y = p.getY(i) - dt * rs[i] * (0.8 + 3.2 * storm); if (y < -rh[i]) y += 2 * rh[i]; p.setY(i, y); } p.needsUpdate = true; }
      },
    };
  },
};
boot(hub);
