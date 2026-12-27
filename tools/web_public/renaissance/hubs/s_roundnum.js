/* Data hub "Round numbers" (wave 12-26, lane d-expiry). One pane of glass = the price level. Every thread is one time NQ reached it: an hour in,
 * two hours out, height = distance from the level in quarter days (nq/hubs/roundnum.json, thinned evenly over the years, newest in front).
 * Blue came back, pink went through. The second floor shows the same for random prices: the eye finds no difference, and neither does the test. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=10';
import { GLSL, lines, filmed } from './filmkit.js?v=4';

const r0 = Math.round, MIN = [-60, -45, -30, -15, 0, 15, 30, 45, 60, 75, 90, 105, 120], X = (m) => m / 60 * 7.2 - 3.6, Y = 2.7;
const pct = (v) => r0(100 * v), S = { set: 'paths', L: 0, m: 180, paint: null };
const clock = (m) => (m === 0 ? 'the touch' : Math.abs(m) + ' min ' + (m < 0 ? 'before' : 'after'));

function sheet(D) {
  const F = D.family['500'], $ = (i) => document.getElementById(i), usd = D.quarter_day_pts * 2;
  const say = () => {
    const R = S.L && D.levels.find((x) => x.L === S.L);
    if (S.set === 'random') { put('big', pct(F.hold.luck) + '%'); put('asof', 'of touches held, random prices'); oneLine('Random prices hold ' + pct(F.hold.luck) + ' times in 100, round ones ' + pct(F.hold.v) + '. No difference you could trade.'); }
    else if (R) { put('big', R.held + ' of ' + R.n); put('asof', 'touches of ' + H.int(R.L) + ' held'); oneLine(H.int(R.L) + ' was reached ' + R.n + ' times and held ' + R.held + '. ' + (R.n < 20 ? 'Too few to say more.' : 'A random price would hold about ' + r0(R.n * F.hold.luck) + '.')); }
    else { put('big', pct(F.hold.v) + '%'); put('asof', 'of touches held, every 500 points'); oneLine('NQ treats 27,500 like any other price. Round levels held ' + pct(F.hold.v) + ' times in 100, random prices ' + pct(F.hold.luck) + '.'); }
    for (const b of $('floor').children) b.setAttribute('aria-pressed', String(b.dataset.v === S.set)); for (const b of $('levels').children) b.setAttribute('aria-pressed', String(+b.dataset.l === S.L)); if (S.paint) S.paint();
  };
  $('floor').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { S.set = b.dataset.v; S.L = 0; say(); } });
  put('s1', H.int(F.n)); put('s1K', 'touches of ' + F.levels + ' levels'); put('s2', D.wait_min + ' min'); put('s2K', 'until half of them were settled'); put('s3', '$' + H.int(usd)); put('s3K', 'a quarter of a normal day, one micro');
  const T = [['hold', 'Does it hold more often?', (v) => pct(v) + '%', 0.4, 0.6], ['move', 'Is the hour after it wilder?', (v) => '$' + H.int(v * usd) + ' away', 0.6, 0.9], ['near', 'Does price stick to it?', (v) => v.toFixed(2) + '×', 0.75, 1.25], ['turn', 'Do days top or bottom there?', (v) => v.toFixed(2) + '×', 0.75, 1.25]];
  for (const [k, q, f, a, b] of T) { const x = F[k], at = (v) => (100 * H.clamp((v - a) / (b - a), 0, 1)).toFixed(1) + '%', d = document.createElement('div');
    d.innerHTML = '<p><span>' + q + '</span><b>' + (x.real ? 'Yes' : 'No') + '</b></p><div class="dx-luck"><i style="left:' + at(x.band[0]) + ';right:calc(100% - ' + at(x.band[1]) + ')"></i><u style="left:' + at(x.v) + '"></u></div>Round ' + f(x.v) + ', random ' + f(x.luck) + '. Luck does as much ' + r0(100 * x.p) + ' times in 100.'; $('tests').appendChild(d); }
  const box = $('levels'), order = [...D.levels].sort((a, b) => Math.abs(a.L - D.now[1]) - Math.abs(b.L - D.now[1]) || a.L - b.L), nx = Math.max(...D.levels.map((r) => r.n));
  const fill = (all) => { box.textContent = ''; for (const r of (all ? order : order.slice(0, 5)).sort((a, b) => b.L - a.L)) { const b = document.createElement('button'); b.type = 'button'; b.dataset.l = r.L; b.setAttribute('aria-pressed', String(r.L === S.L));
    b.innerHTML = H.int(r.L) + '<span class="dx-bar"><i style="width:' + (96 * r.held / nx).toFixed(1) + '%"></i><i style="width:' + (96 * (r.n - r.held) / nx).toFixed(1) + '%"></i></span><small>' + r.held + ' held, ' + (r.n - r.held) + ' broke</small>'; b.addEventListener('click', () => { S.set = 'paths'; S.L = S.L === r.L ? 0 : r.L; say(); }); box.appendChild(b); } };
  fill(false); $('lvAll').addEventListener('click', () => { fill(true); $('lvAll').hidden = true; });
  const sc = scrub({ label: 'Follow them', n: 181, value: 180, walk: true, fmt: (i) => clock(i - 60), on: (i) => { S.m = i; if (S.paint) S.paint(); } }); S.sc = sc;
  const sl = document.querySelector('.hub-scrub'); say(); const one = document.querySelector('.hub-card > .hub-one'); if (one) one.after($('floor')); if (sl) $('floor').after(sl);
}

const HUB = {
  id: 'roundnum', still: 9, bloom: { strength: 0.34, radius: 0.5, threshold: 0.55 }, oneK: 'Found',
  orbit: { yaw: -0.36, pitch: 0.16, dist: 80, minPitch: -1.2, maxPitch: 1.3, minDist: 22, maxDist: 140, drift: 0.14 },
  data: () => json('../../nq/hubs/roundnum.json').catch(() => { document.body.classList.add('dx-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),
  text(D) {
    const F = D.family['500'], G = D.family['100'], usd = D.quarter_day_pts * 2;
    put('span', H.md(D.from) + ', ' + D.from.slice(0, 4) + ' to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4));
    put('means', 'A round number alone is no wall and no magnet. It held ' + pct(F.hold.v) + ' times in 100, so leaning on it is a coin flip that risks about $' + H.int(usd) + ' on one micro each time. The 100s say the same: ' + pct(G.hold.v) + ' in 100 on ' + H.int(G.n) + ' touches. A level needs another reason than its zeros.');
    put('src', D.source + ', to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4) + '. Held = a quarter of a normal day back before the same distance through. Luck: each level swapped ' + H.int(D.shuffles) + ' times for a random price nearby. Threads: ' + D.paths.length + ' of the ' + H.int(F.n) + ' touches, spread evenly over the years.');
    sheet(D);
  },
  build(ctx, D) {
    const { tag } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, 1, 1, 500), root = new THREE.Group(); scene.add(root);
    const HB = new THREE.Color(0x6FD0FF), BR = new THREE.Color(0xFF6E92), DIM = new THREE.Color(0x26384A), Z = 19, NP = MIN.length;
    const time = { value: 180 }, set = {};
    for (const key of ['paths', 'random']) {
      const P = D[key], n = P.length, seg = new Float32Array(n * (NP - 1) * 6), zz = P.map((_, i) => -Z + 2 * Z * i / Math.max(1, n - 1));
      P.forEach((p, i) => { for (let j = 0; j < NP - 1; j++) seg.set([X(MIN[j]), p.y[j] * Y, zz[i], X(MIN[j + 1]), p.y[j + 1] * Y, zz[i]], 6 * (i * (NP - 1) + j)); });
      const col = new Float32Array(seg.length), L = lines(seg, col, 1.5, { a: 0.5, solid: true });
      L.m.uniforms.uX = time;                                                        // a thread is drawn up to the minute of the slider
      L.m.vertexShader = L.m.vertexShader.replace('varying float vH;', 'varying float vH; varying float vX;').replace('gl_Position = p; }', 'vX = mix(iA.x, iB.x, position.x); gl_Position = p; }');
      L.m.fragmentShader = L.m.fragmentShader.replace('varying float vH;', 'varying float vH; varying float vX; uniform float uX;').replace('* uA;', '* uA * step(vX, uX) * clamp(max(vC.r, vC.b) * 2.6, 0., 1.); if (a < .003) discard;');
      root.add(L.mesh);
      const hg = new THREE.BufferGeometry(), hp = new Float32Array(n * 3), hc = new Float32Array(n * 3); hg.setAttribute('position', new THREE.BufferAttribute(hp, 3)); hg.setAttribute('color', new THREE.BufferAttribute(hc, 3));
      const pt = new THREE.Points(hg, new THREE.PointsMaterial({ size: 0.9, map: ctx.glowTexture(64, 0.25), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); pt.frustumCulled = false; root.add(pt);
      set[key] = { P, n, zz, L, col, hp, hc, hg, pt, k: key === 'paths' ? 1 : 0 };
    }
    /* the glass: a dark clear sheet with a lit rim; rings where a thread met it */
    const W = X(120) - X(-60) + 2, gm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uS: { value: new THREE.Vector2(W, 2 * Z + 2) }, uK: { value: 1 } },
      vertexShader: 'varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `uniform vec2 uS; uniform float uK; varying vec2 vUv; varying vec3 vW; void main(){ vec2 p = vUv * uS, e = min(p, uS - p); float d = min(e.x, e.y), rim = smoothstep(.14, .0, d) + .28 * exp(-d * 1.1); vec3 V = normalize(cameraPosition - vW); float f = pow(1. - abs(V.y), 4.);
        float hour = smoothstep(.05, .0, abs(p.x - 1. - 7.2)) ; vec3 r = studio(reflect(-V, vec3(0., sign(V.y), 0.)), vec3(.5, .85, 1.), .1); vec3 c = vec3(.35, .85, 1.) * (rim * .8 + hour * .7) + r * (.04 + .3 * f); float a = clamp(.26 + rim * .5 + f * .25 + hour * .5, 0., .9); gl_FragColor = vec4(film(c), a); }` });
    const glass = new THREE.Mesh(new THREE.PlaneGeometry(W, 2 * Z + 2), gm); glass.rotation.x = -Math.PI / 2; glass.position.set((X(120) + X(-60)) / 2, 0, 0); root.add(glass);
    const tags = [], add = (h, c, x, y, z, key) => { const q = { el: tag(h, c), p: new THREE.Vector3(x, y, z), key }; tags.push(q); return q; };
    const lvl = add('Round number', '#7FE3F0', X(-60) - 0.6, 0, Z + 1, true); add('1 h before', '#9FB4C6', X(-60), -Y * 2.4, Z, false); add('2 h after', '#9FB4C6', X(120), -Y * 2.4, Z, false);
    add('held', '#6FD0FF', X(120), Y * 1.5, Z, false); add('quarter day', '#9FB4C6', X(120) + 1, Y, -Z, false); add(D.paths[0].d.slice(0, 4), '#9FB4C6', X(-60), 0, -Z, false);
    const yAt = (y, x) => { const f = H.clamp((x + 60) / 15, 0, NP - 1), j = Math.min(NP - 2, Math.floor(f)); return H.lerp(y[j], y[j + 1], f - j); };
    const heads = () => { const mn = S.m - 60; time.value = X(mn) + 0.001; for (const k in set) { const o = set[k]; for (let i = 0; i < o.n; i++) o.hp.set([X(mn), yAt(o.P[i].y, mn) * Y, o.zz[i]], 3 * i); o.hg.attributes.position.needsUpdate = true; } };
    const colors = () => { const c = new THREE.Color(); for (const k in set) { const o = set[k]; o.P.forEach((p, i) => { const off = S.L && p.L !== S.L; for (let j = 0; j < NP - 1; j++) for (const e of [0, 1]) { const m = MIN[j + e]; c.copy(p.r > 0 ? HB : BR); if (m < 0) c.lerp(DIM, 0.75); if (off) c.copy(DIM).multiplyScalar(0.35); o.col.set([c.r, c.g, c.b], 6 * (i * (NP - 1) + j) + 3 * e); } c.copy(p.r > 0 ? HB : BR); if (off) c.setRGB(0, 0, 0); o.hc.set([c.r, c.g, c.b], 3 * i); });
      o.L.g.attributes.cA.data.needsUpdate = true; o.hg.attributes.color.needsUpdate = true; } };
    let L0 = -1; const fade = (k) => { for (const q in set) { const o = set[q]; o.k += ((q === S.set ? 1 : 0) - o.k) * k; o.L.opacity = (S.L ? 0.95 : innerWidth < 700 ? 0.17 : 0.42) * o.k; o.pt.material.opacity = 0.4 * o.k; o.pt.visible = o.k > 0.01; } };
    S.paint = () => { heads(); if (L0 !== S.L) { L0 = S.L; colors(); } lvl.el.firstChild.textContent = S.set === 'random' ? 'Random prices' : S.L ? H.int(S.L) : 'Round number'; lvl.w = null; if (ctx.still) { fade(1); if (S.up) ctx.redraw(); } };
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches; let run = !ctx.still && !calm && !(window.OlyOnce && !window.OlyOnce.first('hub-roundnum-run')); S.paint(); if (run) { S.m = 0; heads(); }
    const B = {
      scene, camera: cam, target: new THREE.Vector3((X(120) + X(-60)) / 2, 0, 0), tags,
      picks: () => { const o = set[S.set], m = S.m - 60, x = m < 15 ? m : Math.min(m, 90); return o.P.map((p, i) => ({ p: new THREE.Vector3(X(x), yAt(p.y, x) * Y, o.zz[i]), kick: 'One touch', title: S.set === 'random' ? 'A random price' : H.int(p.L), rows: [['When', H.MON[+p.d.slice(5) - 1] + ' ' + p.d.slice(0, 4)], ['Came from', p.s > 0 ? 'above' : 'below'], ['Then', p.r > 0 ? 'held' : 'broke'], ['Two hours later', (Math.abs(p.y[NP - 1]) * 0.25).toFixed(2) + ' of a normal day ' + (p.y[NP - 1] >= 0 ? 'above' : 'below')]], color: p.r > 0 ? '#6FD0FF' : '#FF6E92' })).filter((_, i) => !S.L || o.P[i].L === S.L); },
      update(t, dt) { if (run) { const v = r0(180 * H.clamp((t - 0.5) / 4.5, 0, 1)); if (S.sc && S.sc.held) run = false; else { S.m = v; heads(); if (S.sc) S.sc.value(v); if (S.sc && v >= 180) { run = false; } } } if (dt) fade(calm ? 1 : 1 - Math.exp(-dt * 6)); },
    };
    S.up = true; return filmed(B, { hw: 18, hh: 17.5, dist: 80, redraw: ctx.redraw });
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
