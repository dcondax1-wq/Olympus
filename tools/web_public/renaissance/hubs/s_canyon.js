/* Data hub "The canyon" (wave 12-26, lane d-history). 55 years of Nasdaq Composite closes cut into one block of rock: along the canyon runs time
 * (far end 1971, front today), its depth at every week IS how far the index stood below its record (nq/hubs/canyon.json), one pale line for
 * every 10%. The river on the floor is the index. The slider walks through the years and the ground opens as it goes; 'Fly the canyon' takes
 * the camera down to the water. Side walls are the same steepness everywhere, so a deep fall is also a wide one. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=12';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=6';

const L = 170, HALF = 34, DEEP = 0.40, STEEP = 1.9, ICE = 0x6FD6FF;           // 1% below the record = 0.40 units down
const DAY = 864e5, day = (s) => Date.parse(s + 'T00:00:00Z');
const my = (s) => H.MON[+s.slice(5, 7) - 1] + ' ' + s.slice(0, 4);
const r0 = (x) => Math.round(x);
export function span(d) { if (d < 60) return d + ' days'; if (d < 700) return r0(d / 30.44) + ' months'; const y = d / 365.25; return (y < 10 ? y.toFixed(1).replace('.0', '') : r0(y)) + ' years'; }
export const reached = (D, p) => D.drops.filter((x) => x.d >= p).length;
const weekOf = (D, s) => H.clamp(Math.ceil((day(s) - day(D.week0)) / (7 * DAY)), 0, D.wk.length - 1);
const dateOf = (D, i) => new Date(Math.min(day(D.week0) + i * 7 * DAY, day(D.asof_et))).toISOString().slice(0, 10);
const FALLS = [5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 78];
const CALL = { '1973-01-11': 'Oil shock', '1987-08-26': 'Black Monday', '2000-03-10': 'Dot-com', '2020-02-19': 'Covid', '2021-11-19': 'Rate rises' };

const S = { i: 0, go: null, paint: null };

/** everything in the sheet: it needs the numbers only, so it works on a phone that cannot draw the 3D view */
function sheet(D) {
  const $ = (id) => document.getElementById(id), N = D.wk.length, big = D.drops.length, n20 = reached(D, 20);
  S.i = N - 1;
  const show = () => {
    const x = D.wk[S.i] / 10, when = dateOf(D, S.i), last = S.i === N - 1;
    if (last) { put('big', D.now.d > 0 ? '−' + D.now.d + '%' : 'Record'); put('asof', 'below the record, ' + H.md(D.asof_et)); }
    else { put('big', x ? '−' + (x < 10 ? x.toFixed(1) : r0(x)) + '%' : 'Record'); put('asof', x ? 'below the record, ' + my(when) : 'high, ' + my(when)); }
    const f = D.drops.find((d) => d.top <= when && (!d.back || d.back >= when));
    if (last) oneLine(D.one);
    else oneLine(f ? (CALL[f.top] ? CALL[f.top] + ': ' : '') + (CALL[f.top] ? 'down ' : 'Down ') + r0(f.d) + '% in ' + span(f.down) + (f.back ? ', then ' + span(f.up) + ' to climb out.' : ', still open.') : x >= 5 ? 'A smaller fall: under 10%, it left only a dent.' : 'Flat ground: at the record or close to it.');
    if (S.paint) S.paint();
  };
  const sc = scrub({ label: 'Walk through the years', n: N, value: N - 1, walk: true, fmt: (i) => my(dateOf(D, i)), on: (i) => { S.i = i; show(); } });
  S.go = (i) => { S.i = H.clamp(r0(i), 0, N - 1); if (sc) sc.value(S.i); show(); };
  show();

  /* what a fall costs: points and dollars from NQ's own record close */
  let k = FALLS.indexOf(20); const c = $('fUsd');
  const cost = () => {
    const p = FALLS[k], pts = D.nq.record * p / 100, n = reached(D, p);
    $('fv').textContent = p + '%'; c.children[0].textContent = '−$' + H.int(pts * 2); c.children[1].textContent = 'on one micro held all the way';
    put('costLine', 'That is ' + H.int(pts) + ' points from NQ’s record close, down to about ' + H.int(D.nq.record - pts) + '. ' + (p < 10 ? 'Falls this small happen most years.' : n + ' of the ' + big + ' falls since 1971 got that deep.'));
  };
  $('fDn').addEventListener('click', () => { k = Math.max(0, k - 1); cost(); }); $('fUp').addEventListener('click', () => { k = Math.min(FALLS.length - 1, k + 1); cost(); }); cost();
  const P = D.nq.pts, w = P.reduce((a, b) => (b.pts > a.pts ? b : a));
  put('costN', 'What a buyer of one micro really sat through since 2021: ' + P.map((x) => my(x.top) + ' −\u2060$' + H.int(x.pts * 2)).join(', ') + '. The biggest in dollars was the one from ' + my(w.top) + ': NQ is higher now, so the same percent costs more.');

  const bar = (box, a, b, pct, at) => { const d = document.createElement('div'); d.innerHTML = '<span></span><span class="hs-tr"><i></i></span><span></span>'; d.children[0].textContent = a; d.children[2].textContent = b; d.querySelector('i').style.width = pct + '%'; if (at != null) { const u = document.createElement('u'); u.style.left = at + '%'; d.children[1].appendChild(u); } box.appendChild(d); };
  const lad = D.ladder.find((x) => x.at === 10); bar($('lad'), 'Past 10%', lad.n + ' falls', 100); for (const b of [15, 20, 30, 40, 50]) bar($('lad'), 'Past ' + b + '%', lad.to[b] + ' of ' + lad.n, 100 * lad.to[b] / lad.n);
  D.after.slice(1).forEach((x) => bar($('aft'), x.k[1] === 100 ? 'Over ' + x.k[0] + '%' : x.k[0] ? x.k[0] + ' to ' + x.k[1] + '%' : 'At the record', x.up + '% up', x.up, D.after[0].up));

  const list = $('drops'), all = [...D.drops].reverse();
  const fill = (n) => { list.textContent = ''; all.slice(0, n).forEach((x) => { const b = document.createElement('button'); b.type = 'button'; b.innerHTML = '<span></span><span></span><span></span>'; b.children[0].textContent = '−' + x.d + '%'; b.children[1].textContent = CALL[x.top] || 'From ' + my(x.top); b.children[2].textContent = span(x.down) + ' down, ' + (x.back ? span(x.up) + ' up' : 'not out yet'); if (CALL[x.top]) b.children[1].textContent += ', ' + x.top.slice(0, 4); b.addEventListener('click', () => { S.go(weekOf(D, x.low)); const m = document.querySelector('.hub-more'); if (m && m.getAttribute('aria-expanded') === 'true') m.click(); }); list.appendChild(b); }); };
  fill(6); $('dropsAll').textContent = 'Show all ' + big; $('dropsAll').addEventListener('click', (e) => { fill(big); e.target.remove(); });
}

const HUB = {
  id: 'canyon', still: 6, bloom: { strength: 0.4, radius: 0.55, threshold: 0.72 }, oneK: 'Now',
  orbit: { yaw: 0.03, pitch: 0.84, dist: 150, minPitch: 0.18, maxPitch: 1.35, minDist: 40, maxDist: 260, drift: 0.05 },
  data: () => json('../../nq/hubs/canyon.json').catch(() => { document.body.classList.add('hs-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),

  text(D) {
    const big = D.drops.length, n20 = reached(D, 20), f = D.drops[big - 1], open = !f.back, T = D.typical, Hf = D.half_up, U = D.luck, lad = D.ladder.find((x) => x.at === 10);
    D.one = open ? 'The Nasdaq fell ' + r0(f.d) + '% from its ' + H.md(f.top) + ' record and is ' + D.now.d + '% below it now. Of ' + big + ' falls past 10% since 1971, ' + n20 + ' went past 20%.'
      : D.now.d ? 'No big fall is open: the Nasdaq is ' + D.now.d + '% below its record. It has fallen 10% or more ' + big + ' times since 1971.' : 'At the record. It has fallen 10% or more ' + big + ' times since 1971.';
    put('span', D.from.slice(0, 4) + ' to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4)); put('n', String(big)); put('n20', n20 + ' of ' + big); put('b10', D.time.b10 + '%');
    put('nowLine', open ? 'Record on ' + H.md(f.top) + ', lowest close on ' + H.md(f.low) + ' (−' + f.d + '%), now −' + D.now.d + '%. NQ itself went deeper: −' + D.nq.deep + '% at its lowest 4 PM price.' : 'The last big fall ended on ' + H.md(f.back) + ', ' + f.back.slice(0, 4) + '.');
    put('halfLine', (Hf.now ? 'On ' + H.md(Hf.now) + ' it had climbed back half of the fall. ' : 'When a fall has climbed back half: ') + 'Of ' + Hf.n + ' earlier times, ' + Hf.deeper + ' still made a deeper low. In the other ' + (Hf.n - Hf.deeper) + ' the record came back after about ' + span(Hf.back) + '.');
    put('ladLine', 'Once it is down 10%, it goes on to 20% in ' + lad.to['20'] + ' of ' + lad.n + ' cases and to 30% in ' + lad.to['30'] + '. More than half stop before 20%.');
    put('ladN', 'The same in both halves: ' + D.halves.map((h) => h.n20 + ' of ' + h.n + ' went past 20% in ' + h.k).join(', ') + '. A fall runs from one record close to the next.');
    put('climb', 'Falls of 10 to 20% (' + T.small.n + '): about ' + span(T.small.down) + ' down and ' + span(T.small.up) + ' back up. Falls past 20% (' + T.big.n + '): ' + span(T.big.down) + ' down, ' + span(T.big.up) + ' back. The one from 2000 took ' + span(D.drops.reduce((a, b) => (b.d > a.d ? b : a)).up) + ' to climb out.');
    const A = D.after; put('aftLine', 'On any day since 1971 the index was higher a year later ' + A[0].up + ' times in 100. From 10 to 20% below the record it was ' + A.find((x) => x.k[0] === 10).up + ' in 100, from over 35% ' + A[A.length - 1].up + '. Deep falls did not make the next year clearly safer.');
    put('aftN', 'The upright line is every day, whatever the depth (' + H.int(A[0].n) + ' days). Neighboring days share almost the same year, so these are far fewer separate cases than days.');
    put('luckLine', 'The same daily moves in a random order, ' + H.int(U.n) + ' times: the deepest canyon is usually ' + U.deep[0] + ' to ' + U.deep[2] + '% deep. The real one is ' + r0(U.real) + '%, which luck gives ' + (100 * U.p < 1 ? 'less than once' : r0(100 * U.p) + ' times') + ' in 100. Bad days came in rows. But a fall of about ' + U.deep[1] + '% needs no crash story at all: 55 years of ordinary days are enough.');
    put('means', 'NQ moves almost as one with the Composite (' + D.nq.corr + ' out of 1, ' + H.int(D.nq.n) + ' days), so these depths are a fair guide. A 10% fall is ordinary: about one every ' + (D.wk.length / 52.18 / big).toFixed(1).replace('.0', '') + ' years. Fast falls also mean bigger days in both directions, so the same stop gets hit more often.');
    put('src', 'Source: ' + D.source + ', ' + D.from + ' to ' + D.asof_et + '. Only how far it stood below its record is stored here, no closing prices. NQ: own futures bars, 4 PM prices, ' + D.nq.from + ' to ' + D.nq.to + ', in points because old contracts are joined by shifting prices. Dollars: one micro is $2 a point, before costs.');
    sheet(D);
  },

  build(ctx, D) {
    const { tag, lite } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, 1, 1, 2600), N = D.wk.length;
    const zOf = (i) => -L / 2 + L * i / (N - 1), W2 = (z) => 5.5 * Math.sin(z * 0.047 - 2.6) + 2.6 * Math.sin(z * 0.113 + 2.1);
    const now = { value: L }, sel = { value: L }, time = { value: 0 }, fly = { value: 0 }, camD = { value: 150 };

    /* depth of the floor on a grid along time: the deepest week in each cell, then worn a little so that a thin cut has sloping ends */
    const NZ = lite ? 700 : 1300, EXT = 8, z0 = -L / 2 - EXT, zl = L + 2 * EXT, dz = zl / (NZ - 1), raw = new Float32Array(NZ);
    for (let i = 0; i < N; i++) { const j = Math.round((zOf(i) - z0) / dz), d = D.wk[i] / 10 * DEEP; if (d > raw[j]) raw[j] = d; }
    const NX = lite ? 88 : 150, SX = 9, reach = Math.ceil(17 / SX / dz);                 // along time the walls are SX steep, so dates stay honest
    const floorAt = (z) => { const f = H.clamp((z - z0) / dz, 0, NZ - 1.001), j = f | 0; return H.lerp(raw[j], raw[j + 1], f - j); };
    const nz = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
    const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return H.lerp(H.lerp(nz(i, j), nz(i + 1, j), a), H.lerp(nz(i, j + 1), nz(i + 1, j + 1), a), b); };
    const fb = (x, y) => vn(x, y) * 0.55 + vn(x * 2.1 + 5, y * 2.1) * 0.3 + vn(x * 4.3, y * 4.3 + 9) * 0.15;
    const cut = (r, j, z, side) => {                                                       // how deep the rock is cut r units beside the river
      let m = 0; const rr = r * (0.72 + 0.62 * fb(z * 0.16 + side * 40, r * 0.12 + 3));
      for (let q = Math.max(0, j - reach); q <= Math.min(NZ - 1, j + reach); q++) { if (raw[q] <= m) continue; const a = rr * STEEP, b = (q - j) * dz * SX, d = raw[q] - Math.sqrt(a * a + b * b); if (d > m) m = d; }
      const st = 10 * DEEP / 2, g = m / st, f = g - Math.floor(g), ter = (Math.floor(g) + H.smooth(0.35, 0.95, f)) * st;      // two ledges for every 10%
      return H.lerp(m, ter, 0.8 * H.smooth(0.2, 1.4, r));
    };
    const pos = new Float32Array(NX * NZ * 3), aux = new Float32Array(NX * NZ * 2);
    for (let j = 0; j < NZ; j++) {
      const z = z0 + j * dz, c = W2(z);
      for (let i = 0; i < NX; i++) {
        const s = i / (NX - 1) * 2 - 1, r = Math.pow(Math.abs(s), 1.75) * (HALF + 8), x = c + Math.sign(s) * r, m = cut(r, j, z, s > 0 ? 1 : 0), k = j * NX + i;
        pos[3 * k] = x; pos[3 * k + 1] = -m + (fb(x * 0.09, z * 0.09) - 0.5) * 1.1 * H.smooth(1.5, 9, r) * H.smooth(1.2, 0, m); pos[3 * k + 2] = z;
        aux[2 * k] = r; aux[2 * k + 1] = floorAt(z);
      }
    }
    const idx = new Uint32Array((NX - 1) * (NZ - 1) * 6); let q = 0;
    for (let j = 0; j < NZ - 1; j++) for (let i = 0; i < NX - 1; i++) { const a = j * NX + i; idx.set([a, a + NX, a + 1, a + 1, a + NX, a + NX + 1], q); q += 6; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aux', new THREE.BufferAttribute(aux, 2)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals();
    const CARVE = 'float carve(float z, float n){ return 1. - smoothstep(n - .2, n + 2.2, z); }';
    const rock = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uNow: now, uSel: sel, uT: time, uFly: fly, uCam: camD, uIce: { value: new THREE.Color(ICE) } },
      vertexShader: CARVE + `attribute vec2 aux; uniform float uNow; varying vec3 vW; varying vec3 vN; varying vec3 vA; varying float vD;
        void main(){ vec3 p = position; float k = carve(p.z, uNow); vD = -p.y; p.y *= p.y < 0. ? k : 1.; vN = normalize(mix(vec3(0.,1.,0.), normal, k)); vW = p; vA = vec3(aux, k); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
      fragmentShader: GLSL + `#define TRI(S, Y) (fbm2(vec2(vW.x, vW.y * Y) * S) * tw.z + fbm2(vec2(vW.z, vW.y * Y) * S) * tw.x + fbm2(vW.xz * S) * tw.y)\nuniform float uSel; uniform float uNow; uniform float uT; uniform float uFly; uniform float uCam; uniform vec3 uIce; varying vec3 vW; varying vec3 vN; varying vec3 vA; varying float vD;
        void main(){ vec3 n = normalize(vN); if (n.y < 0.) n = -n; vec3 V = cameraPosition - vW; float dist = length(V); V /= dist;
          float a = fbm2(vW.xz * .55 + vW.y * .9), b = fbm2(vec2(vW.x + vW.z, vW.y * 3.) * .9), fine; vec3 tw = pow(abs(n), vec3(4.)); tw /= tw.x + tw.y + tw.z; fine = TRI(1.7, 2.6);
          n = normalize(n + vec3(a - .5, 0., b - .5) * .55);
          float dep = max(0., -vW.y), lay = dep / ${(10 * DEEP).toFixed(2)} + (b - .5) * .10, f = fract(lay * 2.);
          /* the beds: slate on top, rose clay and wine red below, thin pale seams */
          vec3 slate = vec3(.155,.195,.245), clay = vec3(.40,.165,.150), wine = vec3(.225,.075,.105), pale = vec3(.42,.36,.37);
          float bed = h11(floor(lay * 2.) + 3.); vec3 c = mix(slate, mix(clay, wine, bed), smoothstep(.15, 1.1, dep));
          c = mix(c, pale, .55 * smoothstep(.74, .80, f) * smoothstep(.93, .88, f) * smoothstep(.3, 1.2, dep)); c *= .72 + .56 * fine; if (uFly > .01) c *= 1. + uFly * (TRI(6.5, 1.5) - .5) * .8;
          float up = smoothstep(.55, .95, n.y); c = mix(c, c * .75 + vec3(.05,.055,.065), up * .5); c *= mix(.52, 1., smoothstep(.1, .9, dep));
          vec3 K = normalize(vec3(-.62,.58,.34)), F2 = normalize(vec3(.7,.35,-.45));
          float ao = 1. / (1. + dep * .085), sky = .5 + .5 * n.y;
          vec3 col = c * (2.9 * max(dot(n, K), 0.) * mix(1., ao, .75) * vec3(1.,.95,.93) + .42 * max(dot(n, F2), 0.) * vec3(.55,.75,1.) + .50 * sky * ao * vec3(.62,.78,1.));
          /* the water lights the walls */
          float h = max(0., vA.y * vA.z + vW.y), lit = exp(-vA.x * .34 - h * .28) * vA.z * smoothstep(.5, 3., vA.y);
          col += uIce * uIce * lit * mix(1., .42 * smoothstep(2., 18., dist), uFly) * (.50 + .10 * sin(vW.z * 1.3 - uT * .8)) * (.4 + .6 * c / .3);
          /* one pale line for every 10% */
          float g10 = dep / ${(10 * DEEP).toFixed(2)}, w = fwidth(g10) * 1.1, ln = (1. - smoothstep(0., w, abs(fract(g10 + .5) - .5))) * step(.5, g10) * (1. - smoothstep(.25, .8, w));
          col += vec3(.62,.80,.95) * ln * .34;
          float rim = smoothstep(.55, .0, abs(dep - .12)) * smoothstep(1., .3, n.y) * vA.z; col += vec3(.8,.88,1.) * rim * .18;
          float edge = smoothstep(${(HALF).toFixed(1)}, ${(HALF * 0.55).toFixed(1)}, vA.x) * smoothstep(${(L / 2 + EXT).toFixed(1)}, ${(L / 2 + 1).toFixed(1)}, abs(vW.z));
          float haze = mix(smoothstep(uCam + 125., uCam - 55., dist), smoothstep(92., 8., dist), uFly);
          col = mix(vec3(.010,.022,.034) * uFly, col, haze) * edge;
          float ah = smoothstep(uSel, uSel + 1.2, vW.z) * (1. - uFly); col = mix(col, vec3(dot(col, vec3(.3,.5,.2))) * vec3(.30,.36,.44), ah * .86);      // the years after the chosen one: grey and quiet
          gl_FragColor = vec4(film(col * .88), 1.); }` }));
    rock.frustumCulled = false; scene.add(rock);

    /* the river: the index itself, at the exact depth of every week */
    const rp = new Float32Array(NZ * 2 * 3), ru = new Float32Array(NZ * 2), ri = [];
    for (let j = 0; j < NZ; j++) { const z = H.clamp(z0 + j * dz, -L / 2, L / 2), c = W2(z), wd = 0.26 + 0.034 * raw[j]; for (const s of [0, 1]) { rp.set([c + (s ? wd : -wd), -raw[j] + 0.16, z], (j * 2 + s) * 3); ru[j * 2 + s] = s * 2 - 1; } if (j) ri.push(j * 2 - 2, j * 2, j * 2 - 1, j * 2 - 1, j * 2, j * 2 + 1); }
    const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.BufferAttribute(rp, 3)); rg.setAttribute('aS', new THREE.BufferAttribute(ru, 1)); rg.setIndex(ri);
    const river = new THREE.Mesh(rg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uNow: sel, uT: time, uFly: fly, uCam: camD, uC: { value: new THREE.Color(ICE) } },
      vertexShader: 'attribute float aS; varying float vS; varying vec3 vW; void main(){ vS = aS; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + `uniform float uNow; uniform float uT; uniform float uFly; uniform float uCam; uniform vec3 uC; varying float vS; varying vec3 vW;
        void main(){ if (vW.z > uNow) discard; float a = smoothstep(1., .35, abs(vS)), w = n2(vec2(vS * 2., vW.z * 1.4 - uT * 1.1)), hd = exp(-(uNow - vW.z) * .55), D = length(cameraPosition - vW);
          vec3 c = uC * uC * (.95 + .8 * w) + vec3(.9,.97,1.) * (pow(w, 4.) * .5 + hd); float hz = mix(smoothstep(uCam + 135., uCam - 45., D), smoothstep(90., 10., D), uFly);
          gl_FragColor = vec4(c * a * hz * mix(1.1, .40 * smoothstep(1., 16., D) + .06, uFly), 1.); }` })); river.frustumCulled = false; river.renderOrder = 2; scene.add(river);

    /* the gauge at the chosen week: a post from the water up to the level of the record */
    const post = lines(new Float32Array([0, -1, 0, 0, 0, 0]), new THREE.Color(0xF2FAFF), 2, { a: 0.95, depthTest: false }); post.mesh.renderOrder = 5; scene.add(post.mesh);
    const bead = new THREE.Mesh(new THREE.SphereGeometry(0.62, 24, 16), new THREE.MeshBasicMaterial({ color: 0xF4FCFF })); scene.add(bead);
    /* the year scale on the rim */
    const yz = (y) => zOf((day(y + '-01-01') - day(D.week0)) / (7 * DAY)), RIM = -21, tick = [];
    for (let y = 1972; y <= +D.asof_et.slice(0, 4); y++) { const z = yz(y), t = y % 10 === 0 ? 3 : y % 5 === 0 ? 1.8 : 0.8; tick.push(W2(z) + RIM, 0.75, z, W2(z) + RIM - t, 0.75, z); }
    const rail = []; for (let j = 0; j <= 200; j++) { const z = -L / 2 + L * j / 200; rail.push(W2(z) + RIM, 0.75, z); }
    const tk = lines(new Float32Array(tick), new THREE.Color(0x9FB6C8), 1.4, { a: 0.55 }), rl = lines(segs(rail), new THREE.Color(0x9FB6C8), 1.1, { a: 0.35 }); scene.add(tk.mesh, rl.mesh);

    const tags = [], tNow = { el: tag('<b></b>', '#DDF4FF'), p: new THREE.Vector3(), key: true }; tags.push(tNow);
    for (const y of [1975, 1980, 1990, 2000, 2010, 2020]) tags.push({ el: tag('<b>' + y + '</b>', '#AFC4D4', 'r'), p: new THREE.Vector3(W2(yz(y)) + RIM - 3.6, 0.8, yz(y)), key: y % 10 === 0 && y !== 1980, yr: true });
    const P = D.drops.map((x) => { const i = weekOf(D, x.low), z = zOf(i); return { x, i, p: new THREE.Vector3(W2(z), -x.d * DEEP, z) }; });
    for (const o of P) if (CALL[o.x.top]) tags.push({ el: tag('<b>' + CALL[o.x.top] + '</b> −' + r0(o.x.d) + '%', '#FFB9AE'), p: new THREE.Vector3(o.p.x + 3 + o.x.d * DEEP * 0.42, 0.6, o.p.z), key: o.x.d > 45, i: o.i });

    let to = 0, busy = true;
    S.paint = () => {
      const x = S.i === N - 1 ? D.now.d : D.wk[S.i] / 10; to = S.i === N - 1 ? L / 2 + 6 : zOf(S.i);
      const z = zOf(S.i), y = -x * DEEP; post.mesh.position.set(W2(z), 0, z); post.mesh.scale.set(1, Math.max(0.001, -y), 1); bead.position.set(W2(z), y + 0.3, z); tNow.p.set(W2(z) + 0.4, 2.2, z);
      tNow.el.querySelector('b').textContent = my(dateOf(D, S.i)) + (x >= 0.1 ? ' −' + (x < 10 ? x.toFixed(1) : r0(x)) + '%' : ' record'); tNow.w = null; busy = true;
      if (ctx.still) { sel.value = to; ctx.redraw(); }
    };
    S.paint(); sel.value = to;
    /* once per app open the ground opens from 1971 to today */
    let open = 1; try { if (!ctx.still && !matchMedia('(prefers-reduced-motion: reduce)').matches && window.OlyOnce && window.OlyOnce.first('hub.canyon.open')) open = 0; } catch (e) { /* shown open */ }
    if (!open) now.value = sel.value = -L / 2;

    /* the flight: down at the water, from 1971 to today */
    /* it dives only where the canyon is wide enough: the shallowest floor within two years, then smoothed; it glides over the thin cuts */
    const smooth = (a, w) => { const R = Math.max(1, Math.round(w / dz)), o = new Float32Array(NZ); for (let j = 0; j < NZ; j++) { let v = 0, n = 0; for (let k = -R; k <= R; k++) { const q = 1 - Math.abs(k) / (R + 1); v += q * a[H.clamp(j + k, 0, NZ - 1)]; n += q; } o[j] = v / n; } return o; };
    const er = new Float32Array(NZ), Re = Math.round(3.2 / dz), rs = smooth(raw, 0.5); for (let j = 0; j < NZ; j++) { let m = 1e9; for (let k = -Re; k <= Re; k++) m = Math.min(m, rs[H.clamp(j + k, 0, NZ - 1)]); er[j] = m; }
    const dive = smooth(er, 3), wide = smooth(raw, 6), roof = (z, a = dive) => { const f = H.clamp((z - z0) / dz, 0, NZ - 1.001), j = f | 0; return H.lerp(a[j], a[j + 1], f - j); };
    const calm = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })();
    const fb2 = document.createElement('button'); fb2.type = 'button'; fb2.className = 'hs-fly'; fb2.textContent = 'Fly the canyon'; fb2.hidden = calm || ctx.still;
    document.querySelector('.hub-sheet').appendChild(fb2);
    let on = false, fz = 0; const eye = new THREE.Vector3(), look = new THREE.Vector3(), qa = new THREE.Quaternion(), pa = new THREE.Vector3(), mt = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0);
    const setFly = (v) => { on = v; fb2.textContent = v ? 'Climb out' : 'Fly the canyon'; document.body.classList.toggle('is-flying', v); if (v) { fz = -L / 2 + 1; open = 1; now.value = L; } else S.go(N - 1); };
    fb2.addEventListener('click', () => setFly(!on));

    if (window.HUB) window.HUB.fly = (u) => { setFly(true); fz = -L / 2 + L * u; fly.value = 1; };        // test hook: into the canyon at a share of the way
    const B = {
      scene, camera: cam, target: new THREE.Vector3(-1, -5, 15), tags,
      picks: () => (on ? [] : P.map((o) => ({ p: o.p, i: o.i, title: (CALL[o.x.top] ? CALL[o.x.top] + ', ' : '') + '−' + o.x.d + '%', kick: 'Nasdaq Composite', color: '#6FD6FF',
        rows: [['Record', H.md(o.x.top) + ', ' + o.x.top.slice(0, 4)], ['Lowest close', H.md(o.x.low) + ', ' + o.x.low.slice(0, 4)], ['Way down', span(o.x.down)], ['Way back up', o.x.back ? span(o.x.up) : 'not out yet']],
        note: reached(D, o.x.d) + ' of ' + D.drops.length + ' falls since 1971 went this deep or deeper.' }))),
      onPick(it) { if (it) S.go(it.i); },
      update(t, dt, camera) {
        time.value = t; camD.value = camera.position.distanceTo(B.target); if (open < 1) { open = Math.min(1, open + dt / 1.5); now.value = -L / 2 + (L + 8) * H.smooth(0, 1, open); sel.value = Math.min(to, now.value); if (open === 1) now.value = L; } else if (dt) sel.value += (to - sel.value) * (1 - Math.exp(-dt * 6));
        const go = on ? 1 : 0; fly.value += (go - fly.value) * Math.min(1, (dt || 1) * 2.2); if (Math.abs(go - fly.value) < 0.002) fly.value = go;
        const k = fly.value;
        if (on) { fz += dt * L / 34 * H.smooth(0.3, 1, k); const i = Math.min(N - 1, r0((fz + L / 2) / L * (N - 1))); if (i !== S.i) S.go(i); sel.value = to = L; if (fz >= L / 2 - 1) setFly(false); }
        if (k > 0.001) {
          pa.copy(camera.position); qa.copy(camera.quaternion); const a = fz, b = Math.min(L / 2 + 14, fz + 13);
          eye.set(W2(a), 4.6 - roof(a), a); look.set(W2(b), H.lerp(eye.y - 2.5, 1.5 - roof(b, wide), 0.6), b); const e = H.smooth(0, 1, k), fv = H.lerp(32, camera.aspect < 1 ? 66 : 50, e);
          if (Math.abs(camera.fov - fv) > 0.05) { camera.fov = fv; camera.updateProjectionMatrix(); }
          camera.position.lerpVectors(pa, eye, e); mt.lookAt(eye, look, UP); camera.quaternion.slerpQuaternions(qa, camera.quaternion.setFromRotationMatrix(mt).clone(), e); camera.updateMatrixWorld();
        } else if (camera.fov !== 32) { camera.fov = 32; camera.updateProjectionMatrix(); }
        post.mesh.visible = bead.visible = k < 0.3 && open === 1; tk.mesh.visible = rl.mesh.visible = k < 0.5;
        for (const g2 of tags) g2.hide = k > 0.3 || (g2 === tNow && S.i === N - 1) || (g2.i != null && (Math.abs(g2.i - S.i) < 40 || g2.p.z > now.value));
      },
    };
    return filmed(B, { hw: 29, hh: 61, dist: 150, redraw: ctx.redraw });
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
