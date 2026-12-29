/* Data hub skyline (wave 12-26, lane d-profile): five years of NQ volume at price as a night city he can fly through.
 * A building = one 100-point price block in one month (nq/hubs/skyline.json, tools/hubs/skyline_build.py): left to right is price, front to
 * back is time (newest in front), height is the contracts traded there. The streets bend because price moved. The row at the far end is all five years added up.
 * The lights are the age of the trade: the newest month is lit, old ones go dark. The light on the ground is the monthly close.
 * Play flies the price path from October 2021 to today; a drag gives the city back. Reads only that one market file. */
import { boot, json, put, H, THREE } from './hubs.js?v=12';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=6';
import { el, svg, pairs, pct, reg, day, ask, firstOpen } from './price_kit.js?v=3';

const PHONE = innerWidth < 900, DZ = 2.7, FLY = 46;                                     // a month of street; seconds for the whole flight
reg('skyline');
const k1 = (x) => H.int(x), rng = (a) => k1(a) + ' to ' + k1(a + 100);

const VERT = `attribute vec4 iP; attribute vec4 iQ; uniform float uMir; uniform float uGrow; varying vec3 vW; varying vec3 vL; varying vec3 vN; varying vec4 vQ; varying float vH;
  void main(){ float g = smoothstep(0., 1., clamp(uGrow * 2.2 - (1. - iQ.x) * 1.2, 0., 1.)); vec3 p = position; float h = max(iP.z * g, .02);
    p.x *= iP.w; p.z *= iQ.w; p.y = (p.y + .5) * h; vL = p; vH = h; vN = normal; vQ = iQ; p.x += iP.x; p.z += iP.y; if (uMir > .5) p.y = -p.y; vW = p;
    gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`;
/* iQ: x = newness 0..1, y = seed, z = 1 landmark / 2 the five-year row (3 = inside the 70%), w = depth */
const FRAG = GLSL + `uniform float uMir; uniform float uFly; uniform vec3 uFog; uniform float uFar; varying vec3 vW; varying vec3 vL; varying vec3 vN; varying vec4 vQ; varying float vH;
  void main(){ float nw = vQ.x, big = step(1.5, vQ.z), y = vL.y; vec3 V = cameraPosition - vW; float dist = length(V); V /= dist;
    vec3 c = vec3(.0035,.006,.012) * (1. + .8 * max(dot(vN, normalize(vec3(.5,.3,.8))), 0.));
    vec3 cold = mix(vec3(.10,.17,.62), vec3(.24,.52,1.), smoothstep(.2, .8, nw)), lit = mix(cold, vec3(.62,.88,1.), smoothstep(.72, 1., nw));
    if (big > .5) lit = mix(vec3(.16,.13,.46), vec3(.52,.44,1.), step(2.5, vQ.z));
    if (abs(vN.y) < .5) {
      float u = abs(vN.x) > .5 ? vL.z : vL.x; vec2 s = big > .5 ? vec2(.30, .62) : vec2(.135, .27), q = vec2(u + 9., y) / s, id = floor(q), f = fract(q), w = fwidth(q);
      float share = big > .5 ? .30 + .22 * step(2.5, vQ.z) : .16 + .52 * nw * nw + .14 * uFly * (1. - nw), r = h21(id + vQ.y * 91.7 + vN.x * 17.);
      float on = step(1. - share, r) * (.45 + .55 * h21(id * 1.7 + vQ.y * 33.)), pane = smoothstep(.16, .24, f.x) * smoothstep(.84, .76, f.x) * smoothstep(.2, .3, f.y) * smoothstep(.86, .76, f.y);
      float far = smoothstep(.35, 1.1, max(w.x, w.y)); float g = mix(on * pane, share * .27, far);
      c += lit * g * (big > .5 ? 2.6 : .7 + 1.5 * nw + uFly * 1.1 * (1. - nw)) * smoothstep(0., .25, y);
      c += lit * .035 * exp(-y * .7) * (.3 + nw);                                                  /* the street's own glow on the lower floors */
      float ed = smoothstep(.0, .06, vH - y); c += lit * (1. - ed) * (.3 + .8 * nw + step(.5, vQ.z) * 1.2);     /* the roof line */
    } else { c += lit * (.012 + .014 * nw); }
    if (vQ.z > .5 && vQ.z < 1.5) c += vec3(.25,.75,1.) * (abs(vN.y) > .5 ? .06 : .03 + .3 * smoothstep(vH - 1.2, vH, y));
    float fg = 1. - exp(-pow(dist / uFar, 2.)); c = mix(c, uFog, big > .5 ? fg * .55 : fg);
    if (uMir > .5) c *= .42 * exp(-y * .10);
    gl_FragColor = vec4(film(c), 1.); }`;

/** the data can stop in the middle of a day: then it is a price at a time, not a close */
const ny = (d, o) => new Date(d.asof_t * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', ...o });
const at4 = (d) => /^(16|17):/.test(ny(d, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })), when = (d) => ny(d, { month: 'short', day: 'numeric' }) + (at4(d) ? '' : ', ' + ny(d, { hour: 'numeric', minute: '2-digit' }));
const hub = {
  id: 'skyline', still: 6, clear: 0x01030a, oneK: 'Now',
  bloom: { strength: 0.5, radius: 0.62, threshold: 0.55 },
  orbit: { yaw: 0.8, pitch: PHONE ? 0.4 : 0.31, dist: PHONE ? 142 : 124, minPitch: 0.06, maxPitch: 1.25, minDist: 26, maxDist: 260, drift: 0.05 },
  async data() { const d = await json('../../nq/hubs/skyline.json'); if (!d.cells || !d.cells.length) throw new Error('no volume in skyline.json'); return d; },
  one: (d) => { const r = d.rank / d.blocks; return 'NQ sits in a ' + (r > 0.6 ? 'quiet' : r > 0.3 ? 'normal' : 'busy') + ' part of town: number ' + d.rank + ' of ' + d.blocks + ' price blocks by volume since 2021. The busiest is ' + rng(d.total.reduce((a, b) => (b[1] > a[1] ? b : a))[0] * 100) + '.'; },
  text(d) {
    const top = d.total.reduce((a, b) => (b[1] > a[1] ? b : a)), s = d.tests.speed, p = d.tests.pull;
    put('big', H.pts(d.now)); put('bigK', (at4(d) ? 'close · ' : 'last price · ') + when(d)); put('asof', day(d.asof));
    put('busy', k1(top[0] * 100)); put('area', k1(d.area[0]) + '–' + k1(d.area[1])); put('above', pct(d.above));
    put('mean1', 'NQ moves a little faster where little has traded. A 5-minute bar in the thinnest third of prices was ' + Math.abs(s.more * 100).toFixed(0) + '% ' + (s.more >= 0 ? 'wider' : 'narrower')
      + ' than one in the busiest third (honest range ' + (s.lo * 100).toFixed(0) + '% to ' + (s.hi * 100).toFixed(0) + '%). ' + (s.lo > 0 ? 'Small, and not steady' : 'That could be luck') + ': it did not hold in ' + (s.by.filter((y) => y[1] <= y[2]).map((y) => y[0]).join(' or ') || 'no year') + '.');
    put('mean2', 'Is a busy price a magnet? ' + (p.hit - p.base > p.pm ? 'It was reached more often than' : 'Not proven. It was reached about as often as') + ' a price just as far on the other side of the open (give or take ' + Math.round(p.pm * 100) + ' points, ' + p.n + ' days).');
    put('src', d.src + '. ' + H.int(d.sessions) + ' sessions, ' + day(d.since) + ' to ' + day(d.asof) + '. Real printed prices, contract rolls taken out. Tests use only what was known the evening before.');
    const x = (v) => v.toFixed(2) + 'x';
    pairs(document.getElementById('skSpeed'), s.by.map((y) => ({ k: String(y[0]), a: y[1], b: y[2], fmt: x })), ['Thin prices', 'Busy prices, against a usual bar']);
    pairs(document.getElementById('skPull'), [{ k: 'Reached that day', n: 'n ' + p.n, a: p.hit, b: p.base }], ['Nearest busy price', 'Same distance, other side', 1]);
    ask(document.getElementById('skAsk'), d.now, 100, (v) => {
      const r = d.total.find((x) => x[0] === Math.floor(v / 100)); if (!r) return ['Never traded', 'No contract has changed hands at ' + k1(v) + ' since October 2021.'];
      const rk = 1 + d.total.filter((x) => x[1] > r[1]).length, w = rk / d.blocks;
      return [(w < 1 / 3 ? 'Busy' : w < 2 / 3 ? 'Normal' : 'Thin') + ', number ' + rk + ' of ' + d.blocks, rng(r[0] * 100) + ': ' + r[1].toFixed(1) + ' million contracts on ' + H.int(r[2]) + ' days, last on ' + day(r[3]) + '.']; });
    const box = document.getElementById('skProf'), seg = document.getElementById('skSeg'); if (!box || !seg) return;
    const V = [{ name: '5 years', step: 100, lo: d.total[0][0] * 100, v: d.total.map((r) => r[1]), area: d.area, busy: top[0] * 100, all: true }, ...d.win];
    const show = (w) => {
      box.textContent = ''; const n = w.v.length, mx = Math.max(...w.v), g = svg('svg', { viewBox: '0 0 ' + n + ' 100', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
      w.v.forEach((v, i) => { const p = w.lo + i * w.step, hh = 100 * v / mx; g.append(svg('rect', { x: i, width: 0.8, y: 100 - hh, height: hh, class: p >= w.area[0] && p < w.area[1] ? 'in' : '' })); });
      const x = (d.now - w.lo) / w.step; g.append(svg('line', { x1: x, x2: x, y1: 0, y2: 100 }));
      const ax = el('div', 'pk-ax'); ax.append(el('span', '', k1(w.lo)), el('span', '', k1(w.lo + n * w.step))); const inn = d.now >= w.area[0] && d.now < w.area[1];
      box.append(g, ax, el('p', '', 'Busiest: ' + k1(w.busy) + ' to ' + k1(w.busy + w.step) + '. 70% of the trading: ' + k1(w.area[0]) + ' to ' + k1(w.area[1]) + '. Price now is ' + (inn ? 'inside it' : d.now < w.area[0] ? 'below it' : 'above it') + (w.all ? '. Prices as printed on the day.' : '. Prices as on the NQ1! chart today, ' + w.n + ' sessions since ' + day(w.since) + '.')));
      [...seg.children].forEach((b, i) => b.setAttribute('aria-pressed', String(V[i] === w)));
    };
    for (const w of V) { const b = el('button', '', w.name); b.type = 'button'; b.addEventListener('click', () => show(w)); seg.append(b); } show(V[0]);
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(42, 1, 0.3, 900), N = d.months;
    const kc = d.now / 100, X = (px) => px / 100 - kc, Z = (m) => (m - (N - 1)) * DZ;
    const vmax = Math.max(...d.cells.map((c) => c[2])), HK = 17 / vmax, tmax = Math.max(...d.total.map((r) => r[1])), TK = 34 / tmax, ZT = Z(0) - 20;
    const moName = (m) => { const a = d.m0 + m; return H.MON[a % 12] + ' ' + Math.floor(a / 12); };
    const FOG = new THREE.Vector3(0.0016, 0.0032, 0.0095);

    /* the buildings: every number straight from the file */
    const rnd = H.rng(1226), tops = [...d.cells].sort((a, b) => b[2] - a[2]), mark = new Set(); const lm = [];
    for (const c of tops) { if (lm.length >= 7) break; if (lm.every((q) => Math.abs(q[0] - c[0]) > 5)) { lm.push(c); mark.add(c); } }
    const n = d.cells.length + d.total.length, A = new Float32Array(n * 4), B = new Float32Array(n * 4); let i = 0;
    const hAt = new Map();
    for (const c of d.cells) { const h = c[2] * HK; hAt.set(c[0] * 1000 + c[1], h); A.set([c[1] + 0.5 - kc, Z(c[0]), h, 0.8], 4 * i); B.set([c[0] / (N - 1), rnd(), mark.has(c) ? 1 : 0, DZ * 0.7], 4 * i++); }
    for (const r of d.total) { const inn = r[0] * 100 >= d.area[0] && r[0] * 100 < d.area[1]; A.set([r[0] + 0.5 - kc, ZT, r[1] * TK, 0.84], 4 * i); B.set([0.9, rnd(), inn ? 3 : 2, 3.4], 4 * i++); }
    const box = new THREE.BoxGeometry(1, 1, 1), g = new THREE.InstancedBufferGeometry(); g.index = box.index; g.attributes.position = box.attributes.position; g.attributes.normal = box.attributes.normal;
    g.setAttribute('iP', new THREE.InstancedBufferAttribute(A, 4)); g.setAttribute('iQ', new THREE.InstancedBufferAttribute(B, 4)); g.instanceCount = n;
    const U = { uGrow: { value: 1 }, uFly: { value: 0 }, uFog: { value: FOG }, uFar: { value: 230 } };
    const mk = (mir) => { const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: mir ? THREE.BackSide : THREE.FrontSide, uniforms: { ...U, uMir: { value: mir } }, vertexShader: VERT, fragmentShader: FRAG })); m.frustumCulled = false; scene.add(m); return m; };
    mk(0); mk(1);

    /* wet ground: the mirrored city shows through; a street line every 1,000 points, a cross street every January */
    const jan = ((12 - (d.m0 % 12)) % 12);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uK: { value: kc }, uJ: { value: Z(jan) - DZ / 2 }, uFog: U.uFog, uFar: U.uFar, uZ: { value: new THREE.Vector2(ZT - 3, 6) } },
      vertexShader: 'varying vec3 vW; void main(){ vW = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }',
      fragmentShader: GLSL + `uniform float uK; uniform float uJ; uniform vec3 uFog; uniform float uFar; uniform vec2 uZ; varying vec3 vW;
        float ln(float x, float w){ float f = fwidth(x), d = abs(fract(x - .5) - .5); return smoothstep(f * 1.6 + w, w, d) * min(1., .05 / max(f, .001) + .15); }
        void main(){ float dist = length(cameraPosition - vW), wet = smoothstep(.35, .65, fbm2(vW.xz * .16)); vec3 c = vec3(.0012,.0024,.006);
          float on = smoothstep(uZ.x - 1., uZ.x, vW.z) * smoothstep(uZ.y, uZ.y - 1., vW.z);
          c += vec3(.10,.26,.55) * ln((vW.x + uK) / 10., .0012) * on * .16; c += vec3(.10,.20,.5) * ln((vW.z - uJ) / ${(12 * DZ).toFixed(1)}, .0012) * on * .2;
          float fg = 1. - exp(-pow(dist / uFar, 2.)); gl_FragColor = vec4(film(mix(c, uFog, fg)), mix(mix(.86, .6, wet), 1., fg)); }` }));
    floor.rotation.x = -Math.PI / 2; floor.renderOrder = 1; scene.add(floor);
    const sky = new THREE.Mesh(new THREE.SphereGeometry(700, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { uFog: U.uFog },
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + `uniform vec3 uFog; varying vec3 vD; void main(){ vec3 d = normalize(vD); float h = exp(-max(d.y, 0.) * 7.); vec3 c = mix(vec3(.0003,.0005,.0016), uFog, h) + vec3(.012,.010,.040) * h * pow(max(dot(normalize(vec3(d.x, 0., d.z) + 1e-4), vec3(-.58,0.,-.81)), 0.), 6.);
        vec2 q = vec2(atan(d.x, d.z) * 70., d.y * 90.), id = floor(q); float r = h21(id); c += vec3(.6,.75,1.) * step(.955, r) * smoothstep(.08, .0, length(fract(q) - .5 - (vec2(h21(id + 7.), h21(id + 3.)) - .5) * .7)) * smoothstep(.08, .4, d.y) * .5;
        gl_FragColor = vec4(film(c), 1.); }` })); scene.add(sky);

    /* the price path on the ground: the monthly closes, and cars of light driving it toward today */
    const P = d.path.map((p) => new THREE.Vector3(X(p[1]), 0.12, Z(p[0]))), curve = new THREE.CatmullRomCurve3(P, false, 'centripetal'), M = 500, cp = curve.getPoints(M), flat = new Float32Array((M + 1) * 3);
    cp.forEach((p, j) => flat.set([p.x, p.y, p.z], 3 * j));
    const road = lines(segs(flat), new THREE.Color(0x6fd8ff), 2.4, { a: 0.8 }); road.mesh.renderOrder = 3; scene.add(road.mesh);
    const NC = ctx.lite ? 30 : 70, cars = new Float32Array(NC * 3), cs = Array.from({ length: NC }, () => [rnd(), 0.006 + rnd() * 0.006]), cg = new THREE.BufferGeometry(); cg.setAttribute('position', new THREE.BufferAttribute(cars, 3));
    const cm = new THREE.Points(cg, new THREE.PointsMaterial({ size: 1.1, map: ctx.glowTexture(64, 0.25), color: 0xcdf3ff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); cm.frustumCulled = false; cm.renderOrder = 3; scene.add(cm);

    /* price now: one beam */
    const nowP = new THREE.Vector3(0, 27, Z(N - 1)), beam = lines(new Float32Array([0, 0, nowP.z, 0, 27, nowP.z]), new Float32Array([0.9, 1, 1, 0.25, 0.55, 0.7]), 3.2, { a: 0.95, depthTest: false }); beam.mesh.renderOrder = 5; scene.add(beam.mesh);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xbff2ff, transparent: true, opacity: 0.75, depthWrite: false, blending: THREE.AdditiveBlending })); halo.scale.setScalar(5); halo.position.set(0, 0.4, nowP.z); halo.renderOrder = 4; scene.add(halo);

    const top = d.total.reduce((a, b) => (b[1] > a[1] ? b : a)), tags = [], picks = [];
    tags.push({ key: 1, el: ctx.tag('<b>Last</b> <i>' + H.pts(d.now) + '</i>', '#CFF6FF'), p: nowP });
    const TP = (r) => new THREE.Vector3(r[0] + 0.5 - kc, r[1] * TK + 0.6, ZT);
    tags.push({ key: 1, el: ctx.tag('<b>' + k1(top[0] * 100) + '</b> <i>busiest</i>', '#A89BFF'), p: TP(top) });
    for (let y = 0; y < 6; y++) { const m = jan + 12 * y; if (m < N) { const p = d.path[m]; tags.push({ el: ctx.tag('<i>' + moName(m) + '</i>', '#6FD8FF', 'r'), p: new THREE.Vector3(X(p[2]) - 2, 0.4, Z(m)) }); } }
    for (let q = Math.ceil(d.total[0][0] / 20) * 20; q <= d.total[d.total.length - 1][0]; q += 20) tags.push({ el: ctx.tag('<i>' + k1(q * 100) + '</i>', '#8FD3FF'), p: new THREE.Vector3(q - kc, 0.3, 5) });
    for (const r of d.total) { const pk = d.peaks.includes(r[0]); if (!pk && r[0] % 5) continue;
      const rk = 1 + d.total.filter((x) => x[1] > r[1]).length;
      picks.push({ p: TP(r), kick: 'All five years', title: rng(r[0] * 100), color: '#A89BFF', rows: [['Contracts', r[1].toFixed(1) + ' million'], ['Rank', rk + ' of ' + d.blocks], ['Days traded', H.int(r[2])], ['Last visit', day(r[3])]], note: pk ? 'One of the busiest parts of the whole map.' : '' }); }
    for (const c of lm) picks.push({ p: new THREE.Vector3(c[1] + 0.5 - kc, c[2] * HK + 0.5, Z(c[0])), kick: 'One of the tallest months', title: rng(c[1] * 100) + ' in ' + moName(c[0]), color: '#8FD3FF', rows: [['Contracts', H.int(c[2] * 1000)]], note: 'Price sat here long enough for this much to trade in one month.' });
    d.path.forEach((p) => picks.push({ p: new THREE.Vector3(X(p[1]), 0.3, Z(p[0])), kick: 'Month', title: moName(p[0]), color: '#6FD8FF', rows: [['Last price', k1(p[1])], ['Low', k1(p[2])], ['High', k1(p[3])]] }));

    /* the flight: over the rooftops along the path, never through a wall */
    const roof = P.map((p, m) => { let h = 2; const c = Math.floor(p.x + kc); for (let a = -1; a <= 3; a++) for (let b = -7; b <= 7; b++) h = Math.max(h, hAt.get((m + a) * 1000 + c + b) || 0); return h; });
    const roofS = roof.map((_, m) => { let s = 0, w = 0; for (let a = -4; a <= 4; a++) { const v = roof[H.clamp(m + a, 0, N - 1)], q = 5 - Math.abs(a); s += v * q; w += q; } return s / w; }), alt = roofS.map((v, m) => Math.max(v + 3.5, roof[m] + 1.6));
    const at = (u, out) => { const q = H.clamp(u, 0, N - 1), a = Math.floor(q), f = q - a, j = Math.min(N - 1, a + 1), p0 = P[Math.max(0, a - 1)], p1 = P[a], p2 = P[j], p3 = P[Math.min(N - 1, j + 1)];
      const c = (w, x, y, z) => 0.5 * (2 * x + (y - w) * f + (2 * w - 5 * x + 4 * y - z) * f * f + (3 * x - w - 3 * y + z) * f * f * f); const s = f * f * (3 - 2 * f);
      return out.set(c(p0.x, p1.x, p2.x, p3.x), alt[a] + (alt[j] - alt[a]) * s, Z(0) + q * DZ); };
    const F = { on: false, run: false, u: N - 1, goal: N - 1, k: 0, eye: new THREE.Vector3(), look: new THREE.Vector3(), a: new THREE.Vector3(), b: new THREE.Vector3(), q: new THREE.Quaternion(), m: new THREE.Matrix4(), init: false };
    const sc = ctx.scrub({ label: 'Fly through time', walk: false, n: N, value: N - 1, fmt: (m) => moName(m) + ' · ' + k1(d.path[m][1]),
      on: (m, held) => { if (held) { F.run = false; F.on = true; F.goal = m; } else { if (F.u >= N - 1.01 || !F.on) { F.u = m >= N - 1 ? 0 : m; } F.goal = F.u; F.run = F.on = true; if (F.k < 0.02) F.init = false; } if (ctx.redraw) ctx.redraw(); } });
    const cv = document.getElementById('hubGl');
    cv.addEventListener('pointerdown', () => { if (F.run) { const b = document.querySelector('.hub-scrub-b'); if (b) b.click(); } F.on = false; });
    const intro = !ctx.still && firstOpen('skyline'); let t0 = null;
    window.HUB.fly = F;

    return filmed({ scene, camera, target: PHONE ? new THREE.Vector3(-14, 2, -26) : new THREE.Vector3(-14, 4, -34), tags, picks,
      update(t, dt, cam) {
        if (t0 == null) t0 = t; const tt = t - t0;
        U.uGrow.value = intro ? H.clamp(tt / 2.6, 0, 1) : 1;
        const q = intro ? H.smooth(1.8, 3, tt) : 1; road.opacity = 0.8 * q; beam.opacity = 0.95 * q; halo.material.opacity = 0.75 * q; cm.material.opacity = q; for (const g2 of tags) g2.hide = q < 0.9 || F.k > 0.35 ;
        for (let j = 0; j < NC; j++) { const s = ((cs[j][0] + t * cs[j][1]) % 1) * M, a = Math.floor(s), f = s - a, p = cp[a], p2 = cp[Math.min(M, a + 1)]; cars[3 * j] = p.x + (p2.x - p.x) * f; cars[3 * j + 1] = 0.25; cars[3 * j + 2] = p.z + (p2.z - p.z) * f; } cg.attributes.position.needsUpdate = true;
        if (F.run) { F.u = Math.min(N - 1, F.u + dt * (N - 1) / FLY); F.goal = F.u; if (sc) sc.value(Math.round(F.u)); if (F.u >= N - 1) { F.run = false; F.on = false; } }
        else if (F.on) F.u += (F.goal - F.u) * (dt ? 1 - Math.exp(-dt * 5) : 1);
        F.k = H.clamp(F.k + (F.on ? 1 : -1) * (dt ? dt / 1.8 : 1), 0, 1);
        U.uFly.value = F.k;                                                /* down in the streets the old districts keep a few more lamps on */
        if (F.k > 0) {
          at(F.u - 1.8, F.a); at(F.u + 3.6, F.b); if (F.u < 1.8) F.a.z = Z(0) + (F.u - 1.8) * DZ; if (F.u + 3.6 > N - 1) F.b.z = Z(0) + (F.u + 3.6) * DZ; F.b.y -= 3.6;
          const e = dt && F.init ? 1 - Math.exp(-dt * 2.6) : 1; F.eye.lerp(F.a, e); F.look.lerp(F.b, e); F.init = true;
          const k = F.k * F.k * (3 - 2 * F.k); F.m.lookAt(F.eye, F.look, cam.up); F.q.setFromRotationMatrix(F.m); cam.position.lerp(F.eye, k); cam.quaternion.slerp(F.q, k); cam.updateMatrixWorld();
        } else F.init = false;
      } }, { redraw: ctx.redraw, dist: PHONE ? 142 : 124, hw: PHONE ? 25 : 46, hh: PHONE ? 26 : 30 });
  },
};
boot(hub);
