/* Data hub "The flood" (wave 12-26, lane d-leverage). A spiral of glass tubes, one a year from 1971 (outside) to today (the middle). Water = the
 * money supply M2, the light = the Nasdaq Composite, both as a multiple of February 1971 on one doubling scale (nq/hubs/flood.json), so a light
 * under the water is a year in which the Nasdaq had grown less than the money. Tapping a tube or moving the slider picks the year. */
import { boot, json, put, scrub, glowTexture, H, THREE } from './hubs.js?v=12';
import { GLSL, bake, lines, segs, filmed, px } from './filmkit.js?v=6';
import { $, mon, sg, noFile, bars } from './levkit.js?v=3';

const DB = 2.35, BASE = 1.9, lift = (x) => BASE + Math.log2(x) * DB, X = (v) => '×' + (v < 10 ? v.toFixed(1) : Math.round(v));   // one doubling = 2.35 units
const S = { i: 0, go: null, paint: null };

const HUB = {
  id: 'flood', still: 6, clear: 0x01040A, bloom: { strength: 0.55, radius: 0.65, threshold: 0.5 }, oneK: 'Now',
  orbit: { yaw: 0.35, pitch: 0.5, dist: 74, minPitch: 0.1, maxPitch: 1.35, minDist: 26, maxDist: 120, drift: 0.12 },
  data: () => json('../../nq/hubs/flood.json').catch(noFile),

  one: (D) => 'There is ' + Math.round(D.now.m2) + ' times the money of 1971, and the Nasdaq is ' + D.now.nq + ' times higher. But fast money growth did not lift the next year: it averaged ' + sg(D.followed.rows[3].mean) + '%, against ' + sg(D.followed.all.mean) + '% normally.',
  text(D) {
    const F = D.followed, hi = F.rows[3], lo = F.rows[0], Q = D.shrank, N = D.years.length; S.i = N - 1;
    put('span', 'Federal Reserve and Nasdaq, ' + D.from.slice(0, 4) + ' to ' + mon(D.now.m)); put('m2x', X(D.now.m2)); put('nqx', X(D.now.nq)); put('px', X(D.prices));
    put('lift', 'Not in the way people say. When money had grown 10% or more in a year, the next year made ' + sg(hi.mean) + '% on average. When it had grown less than 4%, or shrank, ' + sg(lo.mean) + '%. Money is growing ' + D.now.g + '% now.');
    bars($('after'), F, ['Money grew under 4%', 'Grew 4 to 7%', 'Grew 7 to 10%', 'Grew 10% or more'], D.bucket);
    put('liftN', 'Average Nasdaq move over the next 12 months, ' + F.all.n + ' months since ' + mon(F.from) + '. The upright line is any month. The ' + hi.n + ' months of 10% or more are only ' + hi.spells + ' separate times; the longest were ' + D.fast.slice(0, 3).map((q) => q[0].slice(0, 4) + ' to ' + q[1].slice(0, 4)).sort().join(', ') + '. The 10% line was drawn after a first look at the data. Over all months the link could be luck ('
      + Math.round(100 * F.luck) + ' in 100). In the same year the two have almost nothing to do with each other: ' + D.same_year + ' out of 1.');
    if (Q) put('shrank', 'It has happened once since 1971: from ' + mon(Q.from) + ' to ' + mon(Q.to) + ' there was less money than a year before, down ' + Math.abs(Q.low) + '% at the lowest. In those ' + Q.n + ' months the Nasdaq rose ' + Q.nasdaq + '%. One case is not a rule, but it broke the saying.');
    put('ratio', 'For ' + D.under.pct + '% of all months since 1971 the Nasdaq had grown less than the money: the lights under the water. The last one was ' + mon(D.under.last) + '. Now it has grown ' + D.now.ratio + ' times as much, above the 2000 top (' + D.ratio_2000.v + '). The most ever was ' + D.ratio_max.v + ' in ' + mon(D.ratio_max.m) + '. In 2000 that height ended in a long fall. It is a sign of a high price, not of when it ends.');
    put('means', 'Do not read a money headline as a reason for NQ to go up or down soon. Over decades more money goes with higher prices everywhere; over a year it said almost nothing. The number comes out once a month, about four weeks late.');
    put('src', 'Source: ' + D.source + '. Shop prices to ' + mon(D.prices_m) + '. Nasdaq without dividends.');
    const show = () => { const y = D.years[S.i]; put('big', X(y.nq)); put('asof', 'Nasdaq, end of ' + (S.i === N - 1 ? mon(y.at) : y.y)); };
    let sl = null; S.go = (i) => { S.i = H.clamp(i, 0, N - 1); if (sl) { const q = document.querySelector('.hub-scrub input'); q.value = S.i; q.dispatchEvent(new Event('input')); } else show(); };
    sl = scrub({ label: 'Walk', n: N, walk: true, fmt: (i) => String(D.years[i].y), on: (i) => { S.i = i; show(); if (S.paint) S.paint(); } });
    show();
  },

  build(ctx, D) {
    const { tag, lite } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, 1, 0.5, 400), Y = D.years, N = Y.length, time = { value: 0 }, sel = { value: N - 1 };
    /* the spiral: equal steps along the curve, 1971 outside, today at the centre */
    const RO = 16.5, TURN = 2.9, run = (len) => { const q = []; let th = 0; for (let i = 0; i < N; i++) { const r = Math.max(0, RO * (1 - th / (TURN * 2 * Math.PI))); q.push([Math.cos(2.2 - th) * r, Math.sin(2.2 - th) * r, r]); th += len / Math.max(2.1, r); } return q; };
    let la = 0.5, lb = 6; for (let k = 0; k < 40; k++) { const m = (la + lb) / 2; if (run(m)[N - 1][2] > 0.02) la = m; else lb = m; } const P = run(la);          // the last tube lands in the middle
    const RAD = 0.70, water = Y.map((y) => lift(y.m2)), bead = Y.map((y) => lift(y.nq)), roof = Y.map((_, i) => Math.max(water[i], bead[i]) + 1.1);
    const cyl = (r, seg, open) => { const c = new THREE.CylinderGeometry(r, r, 1, seg, 1, open); c.translate(0, 0.5, 0); return c; };
    const inst = (g, m, h) => { const q = new THREE.InstancedMesh(g, m, N), M = new THREE.Matrix4(); for (let i = 0; i < N; i++) q.setMatrixAt(i, M.makeScale(1, h[i], 1).setPosition(P[i][0], 0, P[i][1])); const a = new Float32Array(N * 4); for (let i = 0; i < N; i++) a.set([i, H.clamp((Y[i].g - 3) / 12, -0.4, 1), bead[i], water[i]], i * 4); g.setAttribute('aI', new THREE.InstancedBufferAttribute(a, 4)); q.frustumCulled = false; scene.add(q); return q; };
    const V = 'attribute vec4 aI; varying vec4 vI; varying vec3 vW; varying vec3 vN; void main(){ vI = aI; vec4 w = instanceMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(normal); gl_Position = projectionMatrix * viewMatrix * w; }';
    /* water: lit from within by the light that floats in it; colour = how fast money grew that year */
    inst(cyl(RAD * 0.86, lite ? 20 : 32, false), new THREE.ShaderMaterial({ uniforms: { uT: time, uS: sel }, vertexShader: V,
      fragmentShader: GLSL + `uniform float uT; uniform float uS; varying vec4 vI; varying vec3 vW; varying vec3 vN;
        void main(){ vec3 n = normalize(vN), E = normalize(cameraPosition - vW); float nv = max(dot(n, E), 0.), h = vW.y / vI.w, me = 1. - smoothstep(.5, 1.6, abs(vI.x - uS)), g = vI.y;
          vec3 slow = vec3(.006,.040,.19), fast = vec3(.014,.26,.44), c = mix(slow, fast, smoothstep(-.1, .9, g)); if (g < -.3) c = vec3(.085,.045,.20);
          float w = fbm2(vec2(atan(n.z, n.x) * 1.4 + vI.x * 3., vW.y * .7 - uT * .10)), top = smoothstep(.9, 1., n.y);
          vec3 col = c * (.30 + .75 * h * h + .55 * w) * (.45 + .75 * nv) + fast * pow(1. - nv, 3.) * .30 + studio(reflect(-E, n), vec3(.5,.8,1.), .2) * (.10 + .25 * pow(1. - nv, 4.));
          float d = vW.y - vI.z; col += vec3(.45,1.,.82) * exp(-d * d * 7.) * .85 * step(vI.z, vI.w) * (.35 + .65 * nv);                                  /* the drowned light shines through */
          col = mix(col, c * 1.2 + vec3(.030,.095,.14) * (.6 + .5 * w), top);
          col += vec3(.45,.85,1.) * exp(-abs(vI.w - vW.y) * 9.) * .16; float st = (vW.y - ${BASE.toFixed(2)}) / ${DB.toFixed(2)}; col += vec3(.30,.62,.85) * smoothstep(.030, .012, abs(fract(st + .5) - .5)) * step(-.2, st) * .16; col *= .80 + .9 * me;
          col *= smoothstep(-.4, 3., vW.y) * .55 + .45; gl_FragColor = vec4(film(col), 1.); }` }), water);
    /* glass */
    const glass = inst(cyl(RAD, lite ? 20 : 32, true), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uS: sel }, vertexShader: V,
      fragmentShader: GLSL + `uniform float uS; varying vec4 vI; varying vec3 vW; varying vec3 vN; void main(){ vec3 n = normalize(vN), E = normalize(cameraPosition - vW); float nv = abs(dot(n, E)), me = 1. - smoothstep(.5, 1.6, abs(vI.x - uS));
          vec3 col = vec3(.35,.62,.9) * pow(1. - nv, 3.2) * (.22 + .8 * me) + studio(reflect(-E, n * sign(dot(n, E))), vec3(.6,.85,1.), .08) * .10;
          float rim = exp(-abs(max(vI.z, vI.w) + 1.1 - vW.y) * 16.); col += vec3(.5,.8,1.) * rim * (.45 + me); gl_FragColor = vec4(col, 1.); }` }), roof); glass.renderOrder = 3;
    /* the lights */
    const M = new THREE.Matrix4(), bg = new THREE.SphereGeometry(RAD * 0.56, 24, 16), bm = new THREE.InstancedMesh(bg, new THREE.MeshBasicMaterial({ color: 0xE4FFF3 }), N); for (let i = 0; i < N; i++) bm.setMatrixAt(i, M.makeTranslation(P[i][0], bead[i], P[i][1])); bm.frustumCulled = false; scene.add(bm);
    const gp = new THREE.BufferGeometry(); gp.setAttribute('position', new THREE.BufferAttribute(new Float32Array(Y.flatMap((_, i) => [P[i][0], bead[i], P[i][1]])), 3)); gp.setAttribute('aK', new THREE.BufferAttribute(new Float32Array(Y.map((_, i) => i)), 1));
    const halo = new THREE.Points(gp, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uG: { value: glowTexture() }, uS: sel, uVP: px.VP, uD: px.DPR },
      vertexShader: 'attribute float aK; uniform float uS; uniform vec2 uVP; uniform float uD; varying float vM; void main(){ vM = 1. - smoothstep(.5, 1.6, abs(aK - uS)); vec4 m = viewMatrix * vec4(position, 1.); gl_PointSize = uVP.y * uD * (2.0 + 1.6 * vM) / -m.z * 1.74; gl_Position = projectionMatrix * m; }',
      fragmentShader: 'uniform sampler2D uG; varying float vM; void main(){ gl_FragColor = vec4(vec3(.30,1.,.74) * texture2D(uG, gl_PointCoord).a * (.42 + .5 * vM), 1.); }' })); halo.renderOrder = 4; halo.frustumCulled = false; scene.add(halo);
    /* one thread from light to light: the Nasdaq's path */
    const th = []; for (let i = 0; i < N; i++) th.push(P[i][0], bead[i], P[i][1]); const path = lines(segs(th), new THREE.Color(0x7DF5CB), 1.6, { a: 0.42 }); path.mesh.renderOrder = 4; scene.add(path.mesh);
    /* the wet floor: a dark mirror with the glow of the tubes, and circles where the path runs */
    const base = new Float32Array(N * 3); Y.forEach((y, i) => base.set([P[i][0], P[i][1], H.clamp((y.g - 2) / 12, 0.1, 1)], i * 3));
    /* its light never changes: drawn once into a picture (56 tubes a pixel is too much for a phone at 60 frames) */
    const lit = bake(ctx.renderer, lite ? 256 : 512, `uniform vec3 uB[${N}]; void main(){ vec2 p = (vUv - .5) * 92.; float g = 0., c = 0.; for (int i = 0; i < ${N}; i++) { vec2 d = p - uB[i].xy; float q = dot(d, d); g += exp(-q * .55); c += exp(-q * .16) * uB[i].z; } gl_FragColor = vec4(min(g, 1.), min(c, 2.2) / 2.2, 0., 1.); }`,
      { uniforms: { uB: { value: Array.from({ length: N }, (_, i) => new THREE.Vector3(base[3 * i], base[3 * i + 1], base[3 * i + 2])) } } });
    const floor = new THREE.Mesh(new THREE.CircleGeometry(46, 80), new THREE.ShaderMaterial({ transparent: true, uniforms: { uT: time, uL: { value: lit } },
      vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `uniform float uT; uniform sampler2D uL; varying vec3 vW; void main(){ vec2 p = vW.xz + (n2(vW.xz * .9 + uT * .08) - .5) * .8, v = texture2D(uL, p / 92. + .5).rg;
          vec3 col = vec3(.004,.010,.022) + vec3(.02,.10,.26) * v.g * .66 + vec3(.06,.30,.50) * v.r * .35; gl_FragColor = vec4(film(col), smoothstep(40., 14., length(vW.xz))); }` })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.02; scene.add(floor);

    const tags = [], tSel = { el: tag('<b></b>', '#C9FFE9'), p: new THREE.Vector3(), key: true }; tags.push(tSel);
    const call = { 1974: 'Nasdaq under water', 1999: 'Dot-com', 2020: 'Covid money' };
    Y.forEach((y, i) => { if ([1971, 1980, 1990, 2010].includes(y.y) || call[y.y]) tags.push({ el: tag('<b>' + y.y + '</b>' + (call[y.y] ? ' ' + call[y.y] : ''), call[y.y] ? '#A9D2FF' : '#93A9C2', i % 2 ? 'r' : ''), p: new THREE.Vector3(P[i][0], roof[i] + 0.5, P[i][1]), key: y.y === 1971 || y.y === 1974 || y.y === 1999, i }); });

    let live = false;
    S.paint = () => { const y = Y[S.i]; tSel.p.set(P[S.i][0], roof[S.i] + 0.9, P[S.i][1]); tSel.el.querySelector('b').textContent = y.y + ': Nasdaq ' + X(y.nq) + ', money ' + X(y.m2); tSel.w = null; if (ctx.still && live) { sel.value = S.i; ctx.redraw(); } };
    S.paint(); live = true; if (window.HUB) window.HUB.go = (i) => S.go(i < 0 ? N - 1 : i);              // test hook
    const top = Math.max(...roof);
    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, top * 0.40, 0), tags,
      picks: () => Y.map((y, i) => ({ p: new THREE.Vector3(P[i][0], Math.max(water[i], bead[i]) * 0.8, P[i][1]), i, title: String(y.y), kick: 'Counted from February 1971', color: '#7DF5CB',
        rows: [['Money', X(y.m2)], ['Money grew that year', sg(y.g, 1) + '%'], ['Nasdaq', X(y.nq)], ['Nasdaq that year', sg(y.r) + '%']], note: y.nq < y.m2 ? 'Under the water: the Nasdaq had grown less than the money.' : 'Above the water: the Nasdaq had grown ' + (y.nq / y.m2).toFixed(1) + ' times as much as the money.' })),
      onPick(it) { if (it) S.go(it.i); },
      update(t, dt) { time.value = t; sel.value += (S.i - sel.value) * (dt ? 1 - Math.exp(-dt * 9) : 1); for (const g of tags) if (g.i != null) g.hide = Math.abs(g.i - S.i) < 2; },
    };
    return filmed(B, { hw: innerWidth < 900 ? 16.4 : 18.6, hh: 17.6, dist: 74, redraw: ctx.redraw });
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
