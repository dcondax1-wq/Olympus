/* Data hub "Round numbers" (wave 12-26, lane d-expiry; picture rebuilt night-1228, looks-a). A pane of armour glass on a test stand = the
 * price level. Every steel ball is one time NQ reached it: an hour in, two hours out, its distance from the pane = the distance from the
 * level in quarter days (nq/hubs/roundnum.json, thinned evenly over the years, older left, newer right). Blue = it turned back and left a
 * crater, red = it went through and left a hole. The second pane is random prices: the eye finds no difference, and neither does the test. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=13';
import { GLSL, filmed } from './filmkit.js?v=7';
import { studio, Grade, backdrop } from './film.js?v=1';
import { sun, hook, poster, RoundedBox } from './look_kit.js?v=2';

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
  id: 'roundnum', still: 9, bloom: { strength: 0.2, radius: 0.55, threshold: 0.85 }, oneK: 'Found',
  orbit: { yaw: -0.9, pitch: 0.17, dist: 92, minPitch: -0.05, maxPitch: 1.1, minDist: 26, maxDist: 150, drift: 0.08 },
  data: () => json('../../nq/hubs/roundnum.json').catch(() => { document.body.classList.add('dx-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),
  text(D) {
    const F = D.family['500'], G = D.family['100'], usd = D.quarter_day_pts * 2;
    put('span', H.md(D.from) + ', ' + D.from.slice(0, 4) + ' to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4));
    put('means', 'A round number alone is no wall and no magnet. It held ' + pct(F.hold.v) + ' times in 100, so leaning on it is a coin flip that risks about $' + H.int(usd) + ' on one micro each time. The 100s say the same: ' + pct(G.hold.v) + ' in 100 on ' + H.int(G.n) + ' touches. A level needs another reason than its zeros.');
    put('src', D.source + ', to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4) + '. Held = a quarter of a normal day back before the same distance through. Luck: each level swapped ' + H.int(D.shuffles) + ' times for a random price nearby. Balls: ' + D.paths.length + ' of the ' + H.int(F.n) + ' touches, spread evenly over the years.');
    sheet(D);
  },
  build(ctx, D) {
    const { tag } = ctx, lite = ctx.lite, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, 1, 700), root = new THREE.Group(); scene.add(root);
    const HB = new THREE.Color(0x46B8FF), BR = new THREE.Color(0xFF3B48), W = 31, HH = 33, TK = 2.3, NP = MIN.length, QD = 4.4;      // QD: scene units for a quarter of a normal day
    backdrop(scene, 0x04080c, 0x000000).scale.setScalar(3);
    scene.environment = studio(ctx.renderer, { keyK: 7, rim: 0xcfe6ff, rimK: 9, fill: 0x5f8fb8, fillK: 1.2, room: 0x04070a });
    const key = sun(ctx.renderer, scene, { from: [-34, 50, 60], size: 32, k: 1.6, map: lite ? 1024 : 2048, soft: 4, nb: 0.06 });

    /* the marks: a picture sheet drawn once. Top row = a hole punched clean through, bottom row = a crater that held. r = cracks, g = hole, b = frost */
    const CV = document.createElement('canvas'), CN = 4, CP = lite ? 128 : 256; CV.width = CN * CP; CV.height = 2 * CP;
    { const g = CV.getContext('2d'), rnd = H.rng(500); g.globalCompositeOperation = 'lighter'; g.lineCap = 'round';
      for (let row = 0; row < 2; row++) for (let i = 0; i < CN; i++) {
        g.save(); g.beginPath(); g.rect(i * CP, row * CP, CP, CP); g.clip(); g.translate((i + .5) * CP, (row + .5) * CP); const u = CP / 256, thru = row === 0, n = thru ? 11 + i : 15, ends = [];
        for (let k = 0; k < n; k++) { let a = (k + rnd() * .7) / n * 6.2832, r = (thru ? 20 : 13) * u, len = (thru ? 62 + rnd() * 60 : 18 + rnd() * 26) * u, x = Math.cos(a) * r, y = Math.sin(a) * r; const pts = [[x, y, r]];
          for (let q = 0; q < 6; q++) { a += (rnd() - .5) * .34; r += len / 6; x = Math.cos(a) * r; y = Math.sin(a) * r; pts.push([x, y, r]); }
          for (let q = 1; q < pts.length; q++) { const f = 1 - q / pts.length; g.strokeStyle = 'rgba(255,0,0,' + (.35 + .6 * f).toFixed(2) + ')'; g.lineWidth = (thru ? 3.4 : 2) * u * (.35 + f); g.beginPath(); g.moveTo(pts[q - 1][0], pts[q - 1][1]); g.lineTo(pts[q][0], pts[q][1]); g.stroke(); }
          ends.push(pts); }
        if (thru) for (const at of [2, 3, 4]) for (let k = 0; k < n; k++) if (rnd() < .62) { const p = ends[k][at], q = ends[(k + 1) % n][at]; g.strokeStyle = 'rgba(255,0,0,.55)'; g.lineWidth = 1.7 * u; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo((p[0] + q[0]) * .47, (p[1] + q[1]) * .47); g.lineTo(q[0], q[1]); g.stroke(); }
        const fr = g.createRadialGradient(0, 0, 0, 0, 0, (thru ? 46 : 40) * u); fr.addColorStop(0, 'rgba(0,0,255,1)'); fr.addColorStop(thru ? .5 : .62, 'rgba(0,0,255,.8)'); fr.addColorStop(1, 'rgba(0,0,255,0)'); g.fillStyle = fr; g.beginPath(); g.arc(0, 0, 46 * u, 0, 7); g.fill();
        if (thru) { g.fillStyle = '#0f0'; g.beginPath(); for (let k = 0; k <= 22; k++) { const a = k / 22 * 6.2832, r = (20 + (k === 22 ? 0 : rnd() * 5)) * u; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); } g.fill(); }
        else for (let k = 0; k < 60; k++) { const a = rnd() * 6.2832, r = rnd() * 34 * u; g.fillStyle = 'rgba(255,0,0,.5)'; g.beginPath(); g.arc(Math.cos(a) * r, Math.sin(a) * r, (.6 + rnd() * 1.8) * u, 0, 7); g.fill(); }
        g.restore(); } }
    const sheetT = new THREE.CanvasTexture(CV); sheetT.anisotropy = 8;

    /* every touch has its own place on the pane: older left, newer right, up and down only so that they do not cover each other */
    const spot = (i, n) => { const v = (i * 0.6180339887 + .31) % 1; return [(-.5 + (i + .5) / n) * (W - 3.4), (v - .5) * (HH - 4)]; };
    const markG = () => { const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.attributes.position = q.attributes.position; g.attributes.uv = q.attributes.uv; return g; };
    const U = { uHit: { value: 0 }, uT: { value: 0 }, uUp: { value: HB }, uDn: { value: BR }, tS: { value: sheetT } }, set = {}, o = new THREE.Object3D(), rnd = H.rng(27500);
    const ballG = new THREE.SphereGeometry(.5, lite ? 12 : 20, lite ? 8 : 14), rodG = new THREE.CylinderGeometry(.055, .055, 1, 6); rodG.rotateX(Math.PI / 2);
    for (const k of ['paths', 'random']) {
      const P = D[k], n = P.length, XY = P.map((_, i) => spot(i, n)), g = markG(), aP = new Float32Array(n * 4), aQ = new Float32Array(n * 2), aK = new THREE.InstancedBufferAttribute(new Float32Array(n).fill(1), 1); aK.setUsage(THREE.DynamicDrawUsage);
      P.forEach((p, i) => { aP.set([XY[i][0], XY[i][1], p.r > 0 ? 1 : 0, rnd() * 6.2832], 4 * i); aQ.set([i % CN, .86 + rnd() * .3], 2 * i); });
      g.setAttribute('aP', new THREE.InstancedBufferAttribute(aP, 4)); g.setAttribute('aQ', new THREE.InstancedBufferAttribute(aQ, 2)); g.setAttribute('aK', aK); g.instanceCount = n;
      const uK = { value: 0 }, mk = (z, back) => { const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...U, uZ: { value: z }, uB: { value: back }, uK },
        vertexShader: `attribute vec4 aP; attribute vec2 aQ; attribute float aK; uniform float uZ; uniform float uHit; varying vec2 vUv; varying float vH; varying float vK; varying vec2 vR; varying vec2 vPP; void main(){ float s = 4.3 * aQ.y * mix(.55, 1., uHit), c = cos(aP.w), n = sin(aP.w); vec2 p = mat2(c, n, -n, c) * position.xy * s;
          vUv = vec2((aQ.x + uv.x) / ${CN}., (uv.y + (1. - aP.z)) * .5); vH = aP.z; vK = aK; vPP = aP.xy + p; vR = normalize(p + 1e-4); vec4 w = modelMatrix * vec4(aP.xy + p, uZ, 1.); gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: `uniform sampler2D tS; uniform vec3 uUp; uniform vec3 uDn; uniform float uHit; uniform float uB; uniform float uK; varying vec2 vUv; varying float vH; varying float vK; varying vec2 vR; varying vec2 vPP;
          void main(){ if (abs(vPP.x) > 15.50 || abs(vPP.y) > 16.50) discard; vec3 s = texture2D(tS, vUv).rgb; vec3 g = mix(uDn, uUp, vH); g *= g; float lit = .55 + .45 * dot(vR, normalize(vec2(-.6, .8))), k = vK * uK * uHit;
            lit = pow(clamp(lit, 0., 1.), 1.7); float rim = smoothstep(.5, .92, s.b); vec3 c = vec3(.70,.86,.94) * s.r * (.35 + lit) * .8 + g * rim * (vH > .5 ? .16 + .5 * lit : .35 + 1.1 * lit) + vec3(.42,.56,.64) * s.b * lit * (vH > .5 ? .40 : .05); float hole = s.g; c = mix(c, g * .03, hole);
            float a = max(clamp(s.r * .72 + s.b * (vH > .5 ? .5 : .45), 0., 1.), hole * .97) * k; c = mix(c, c * .5, uB); gl_FragColor = vec4(c, a * mix(1., .55, uB)); }` })); m.frustumCulled = false; m.renderOrder = back ? 2 : 6; root.add(m); return m; };
      const marks = [mk(TK / 2 + .03, 0), mk(-TK / 2 - .03, 1)];
      const bm = hook(new THREE.MeshStandardMaterial({ color: 0xcfd8e0, metalness: 1, roughness: .3 }), { vHead: 'attribute float aK; attribute float aH; varying float vK; varying float vH;', vMain: 'vK = aK; vH = aH;', u: U, fHead: 'varying float vK; varying float vH; uniform vec3 uUp; uniform vec3 uDn;',
        fColor: 'vec3 tint = mix(uDn, uUp, vH); diffuseColor.rgb = mix(diffuseColor.rgb, tint, .38) * mix(.25, 1., vK);', fGlow: 'totalEmissiveRadiance += tint * tint * .16 * vK;' });
      const aH = new THREE.InstancedBufferAttribute(new Float32Array(P.map((p) => (p.r > 0 ? 1 : 0))), 1), bg = ballG.clone(), rg = rodG.clone(); for (const x of [bg, rg]) { x.setAttribute('aK', aK); x.setAttribute('aH', aH); }
      const balls = new THREE.InstancedMesh(bg, bm, n), rods = new THREE.InstancedMesh(rg, bm, n); for (const m of [balls, rods]) { m.frustumCulled = false; m.renderOrder = 3; root.add(m); } balls.castShadow = true;
      set[k] = { P, n, XY, marks, balls, rods, aK, uK, k: k === 'paths' ? 1 : 0 };
    }

    /* the pane: thick armour glass in a steel test frame. Its faces take the studio's light, its cut edge gathers it */
    const paneG = new THREE.BoxGeometry(W, HH, TK), faceM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uT: U.uT, uS: { value: new THREE.Vector2(W, HH) } },
      vertexShader: 'varying vec3 vW; varying vec3 vN; varying vec3 vP; void main(){ vP = position; vN = normal; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `uniform float uT; uniform vec2 uS; varying vec3 vW; varying vec3 vN; varying vec3 vP; void main(){ vec3 V = normalize(cameraPosition - vW), n = normalize(vN); if (dot(n, V) < 0.) discard; float f = pow(1. - max(dot(n, V), 0.), 4.);
        vec3 r = studio(reflect(-V, n), vec3(.55,.85,1.), .22); vec2 e2 = uS * .5 - abs(vP.xy); float e = min(e2.x, e2.y);
        if (abs(n.z) > .5) { float sw = vP.x + vP.y * .45 + 26. - mod(uT * 3.2, 110.) ; float gl = exp(-sw * sw * .05) * .055 + exp(-pow(sw - 6., 2.) * .5) * .03; vec3 c = vec3(.010,.030,.040) + r * (.035 + .4 * f) + vec3(.10,.45,.50) * exp(-e * .9) * .32 + vec3(.6,.9,1.) * gl; gl_FragColor = vec4(c, .50 + .3 * f); }
        else { float q = abs(vP.z) / ${(TK / 2).toFixed(2)}; vec3 c = vec3(.10,.52,.56) * (.34 + .5 * q * q) + r * .35 + vec3(.5,.95,1.) * smoothstep(.93, .99, q) * .5; gl_FragColor = vec4(c, .93); } }` });
    const pane = new THREE.Mesh(paneG, faceM); pane.renderOrder = 4; root.add(pane);
    const st = new THREE.MeshStandardMaterial({ color: 0x59646f, metalness: 1, roughness: .34 }), dk = new THREE.MeshStandardMaterial({ color: 0x05070a, metalness: .2, roughness: .5 });
    const box = (x, y, z, sx, sy, sz, m) => { const q = new THREE.Mesh(new RoundedBox(sx, sy, sz, .28), m || st); q.position.set(x, y, z); q.castShadow = q.receiveShadow = true; root.add(q); return q; };
    for (const sx of [-1, 1]) for (const y of [-HH / 2 + 4.2, HH / 2 - 4.2]) { box(sx * (W / 2 + .35), y, 0, 2.5, 4.6, TK + 1.7);
      const bt = new THREE.Mesh(new THREE.CylinderGeometry(.5, .5, .6, 6).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0xd6dfe7, metalness: 1, roughness: .2 })); bt.position.set(sx * (W / 2 + .35), y, TK / 2 + 1.05); bt.castShadow = true; root.add(bt); }
    for (const sx of [-1, 1]) box(sx * (W / 2 + 1.9), -1.2, -.1, 1.5, HH + 4.6, 2.2);
    box(0, -HH / 2 - 2.6, 0, W + 5.4, 2, 5.6, new THREE.MeshStandardMaterial({ color: 0x20272e, metalness: .9, roughness: .62 }));
    const floor = new THREE.Mesh(new THREE.CircleGeometry(70, 64), dk); floor.rotation.x = -Math.PI / 2; floor.position.y = -HH / 2 - 3.6; floor.receiveShadow = true; root.add(floor);
    hook(dk, { vHead: 'varying vec2 vF;', vMain: 'vF = position.xy;', fHead: 'varying vec2 vF;', fColor: 'float ff = 1. - smoothstep(12., 46., length(vF)); diffuseColor.rgb *= ff;', fRough: 'float fk = ff;', fGlow: '' }); dk.envMapIntensity = .12;

    const tags = [], add = (h, c, x, y, z, k) => { const q = { el: tag(h, c), p: new THREE.Vector3(x, y, z), key: k }; tags.push(q); return q; };
    const lvl = add('Round number', '#BFE9F2', -W / 2 + 1, HH / 2 + 2.6, 0, true); add('In front: turned back', '#6FD0FF', -W / 2 - 1, -HH / 2 + 1.5, 9, false); add('Behind: went through', '#FF8A8C', W / 2 - 4, HH / 2 - 4, -11, false);
    add(D.paths[0].d.slice(0, 4), '#9FB4C6', -W / 2, -HH / 2 - 1.2, 3, false); add(D.paths[D.paths.length - 1].d.slice(0, 4), '#9FB4C6', W / 2 - 3, -HH / 2 - 1.2, 3, false);
    const yAt = (y, m) => { const f = H.clamp((m + 60) / 15, 0, NP - 1), j = Math.min(NP - 2, Math.floor(f)); return H.lerp(y[j], y[j + 1], f - j); };
    /* every ball comes from the front: from above or from below is turned the same way round; the card still tells which */
    const zAt = (p, m) => { const v = yAt(p.y, m) * p.s * QD; return v + Math.sign(v || p.r) * (TK / 2 + .3); };
    const heads = () => { const m = S.m - 60; U.uHit.value = H.clamp(m / 4, 0, 1); for (const k in set) { const q = set[k]; if (q.k < .01 && k !== S.set) continue; for (let i = 0; i < q.n; i++) { const z = zAt(q.P[i], m), [x, y] = q.XY[i]; o.position.set(x, y, z); o.scale.setScalar(1); o.updateMatrix(); q.balls.setMatrixAt(i, o.matrix); o.position.z = z / 2; o.scale.set(1, 1, Math.max(.01, Math.abs(z))); o.updateMatrix(); q.rods.setMatrixAt(i, o.matrix); } q.balls.instanceMatrix.needsUpdate = q.rods.instanceMatrix.needsUpdate = true; } key.call(); };
    let hot = -1; const colors = () => { for (const k in set) { const q = set[k]; q.P.forEach((p, i) => { q.aK.array[i] = (S.L && p.L !== S.L) || (hot >= 0 && k === S.set && i !== hot) ? .13 : 1; }); q.aK.needsUpdate = true; } };
    const fade = (k) => { for (const n in set) { const q = set[n]; q.k += ((n === S.set ? 1 : 0) - q.k) * k; q.uK.value = q.k; q.balls.visible = q.rods.visible = q.k > .5; for (const m of q.marks) m.visible = q.k > .01; } };
    let L0 = -1, s0 = S.set;
    S.paint = () => { if (s0 !== S.set) { s0 = S.set; hot = -1; L0 = -1; } heads(); if (L0 !== S.L) { L0 = S.L; hot = -1; colors(); } lvl.el.firstChild.textContent = S.set === 'random' ? 'Random prices' : S.L ? H.int(S.L) : 'Round number'; lvl.w = null; if (ctx.still) { fade(1); if (S.up) ctx.redraw(); } };
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches; let run = !ctx.still && !calm && !(window.OlyOnce && !window.OlyOnce.first('hub-roundnum-run')); S.paint(); if (run) { S.m = 20; heads(); }
    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, -1 + poster(-7), 0), tags, passes: [new Grade({ exposure: 1.2 })],
      picks: () => { const q = set[S.set], m = S.m - 60; return q.P.map((p, i) => ({ i, p: new THREE.Vector3(q.XY[i][0], q.XY[i][1], zAt(p, m)), kick: 'One touch', title: S.set === 'random' ? 'A random price' : H.int(p.L), rows: [['When', H.MON[+p.d.slice(5) - 1] + ' ' + p.d.slice(0, 4)], ['Came from', p.s > 0 ? 'above' : 'below'], ['Then', p.r > 0 ? 'held' : 'broke'], ['Two hours later', (Math.abs(p.y[NP - 1]) * 0.25).toFixed(2) + ' of a normal day ' + (p.y[NP - 1] >= 0 ? 'above' : 'below')]],
        note: p.r > 0 ? 'The price turned back here first, so the ball left a crater.' : 'The price went through here first, so the ball left a hole.', color: p.r > 0 ? '#6FD0FF' : '#FF7A7E' })).filter((_, i) => !S.L || q.P[i].L === S.L); },
      onPick(it) { hot = it ? it.i : -1; colors(); },
      update(t, dt) { U.uT.value = t; if (run) { const v = r0(20 + 160 * H.ease((t - 0.15) / 1.05)); if (S.sc && S.sc.held) run = false; else { S.m = v; heads(); if (S.sc) S.sc.value(v); if (v >= 180) run = false; } } if (dt) fade(calm ? 1 : 1 - Math.exp(-dt * 9)); },
    };
    S.up = true; return filmed(B, { hw: 23, hh: innerWidth < 900 ? 21.5 : 24, dist: 92, redraw: ctx.redraw });
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
