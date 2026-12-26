/* Data hub dollar (wave 12-26, lane d-crypto): NQ as a drop of liquid metal between three magnets, the dollar, the yen and oil.
 * nq/hubs/dollar.json (tools/hubs/dollar_build.py) gives each day's pull: the market's move over 20 days times how NQ answered it in the 120 days before.
 * Pull up = the drop reaches for that magnet and grows spikes; pull down = it caves in there. The filings on the floor lie along the field the three pulls make.
 * The drop floats higher when NQ itself rose over those 20 days. Reads only that one market file. */
import { boot, json, put, H, THREE } from './hubs.js?v=8';
import { GLSL, WVERT, polish, lines, filmed } from './filmkit.js?v=2';
import { el, $, pct, sg, co, day, weekly, say, firstOpen, years, rows } from './cross_kit.js?v=1';

const PHONE = innerWidth < 900, TAU = Math.PI * 2, K = ['usd', 'yen', 'oil'], NAME = ['Dollar', 'Yen', 'Oil'], HEX = ['#7FE8D2', '#FF9AA8', '#AAB2FF'];
const COL = [[0.10, 0.80, 0.62], [1.0, 0.24, 0.34], [0.32, 0.38, 1.0]], RM = 7.5, FLOOR = -4.4;
const pullWord = (v) => (v == null ? '—' : Math.abs(v) < 0.3 ? 'hardly any' : v > 0 ? 'pulls NQ up' : 'pushes NQ down');
const moveWord = (k, v) => (k === 1 ? (v >= 0 ? 'Yen weaker ' : 'Yen stronger ') + Math.abs(v).toFixed(1) + '%' : sg(v));

const hub = {
  id: 'dollar', still: 6, clear: 0x000101, oneK: 'Now',
  bloom: { strength: 0.42, radius: 0.6, threshold: 0.6 },
  orbit: { yaw: -2.02, pitch: 0.36, dist: 46, minPitch: 0.02, maxPitch: 1.4, minDist: 13, maxDist: 90, drift: 0.16 },
  async data() { const d = await json('../../nq/hubs/dollar.json'); if (!d.days || d.days.length < 150) throw new Error('no days in dollar.json'); return d; },
  one: (d) => d.one,
  text(d) {
    const L = d.days[d.days.length - 1], u = d.f.usd;
    put('big', pct(L[7])); put('bigK', 'of NQ\'s days explained'); put('asof', day(d.asof));
    K.forEach((k, i) => put('s_' + k, sg(L[4 + i])));
    weekly(d.asof, 'Fed rates come once a week', 12);
    put('mean1', 'The dollar is the one to know. On its ' + u.up.n + ' biggest up days NQ rose only ' + pct(u.up.up) + ' of the time, against ' + pct(u.up.base) + ' on any day. But that is the same 24 hours: the day after was close to normal.');
    put('mean2', 'Treat all three as background, not a signal. Over five years they explain ' + pct(d.r2) + ' of NQ\'s daily moves, and ' + pct(d.r2new) + ' on days the sum had not seen. The rest is something else.');
    const seg = $('dpSeg'), box = $('dpBig');
    const show = (i) => { const f = d.f[K[i]], a = Math.abs(f.cut[0]).toFixed(1), b = Math.abs(f.cut[1]).toFixed(1), W = i === 1 ? ['Yen weaker by ' + b + '% or more', 'Yen stronger by ' + a + '% or more'] : [NAME[i] + ' up ' + b + '% or more', NAME[i] + ' down ' + a + '% or more'];
      const r = (x) => 'NQ up on ' + pct(x.up) + ' of ' + x.n + ' days';
      rows(box, [[W[0], sg(f.up.avg, 2), r(f.up)], ['The day after', sg(f.up1.avg, 2), r(f.up1)], [W[1], sg(f.dn.avg, 2), r(f.dn)], ['The day after', sg(f.dn1.avg, 2), r(f.dn1)], ['Any day', sg(f.up.bavg, 2), 'NQ up on ' + pct(f.up.base) + ' of ' + H.int(f.up.bn) + ' days. Give or take ' + Math.round(f.up.pm * 100) + ' points on the rows above']]);
      [...seg.children].forEach((e, j) => e.setAttribute('aria-pressed', String(j === i))); };
    if (seg && box) { NAME.forEach((n, i) => { const e = el('button', '', n); e.type = 'button'; e.addEventListener('click', () => show(i)); seg.append(e); }); show(0); }
    years($('dpYears'), d.f.usd.years.map((y, j) => ({ y: y[0], v: K.map((k) => d.f[k].years[j][1]) })), [{ c: 'c4', t: 'Dollar' }, { c: 'c1', t: 'Yen per dollar' }, { c: 'c2', t: 'Oil' }]);
    rows($('dpNow'), [...K.map((k, i) => [NAME[i] + ' ' + pullWord(L[4 + i]), sg(L[4 + i]), (i === 1 ? moveWord(1, L[9 + i]) : 'Moved ' + sg(L[9 + i])) + ' in 20 days']), ['What NQ really did', sg(L[8]), 'the same 20 days']]);
    put('cant', 'What moves NQ next, or which market leads. The pull is an estimate from the last 120 days and it changes. The dollar and the yen overlap, so part of one can show up in the other. News, rates and big tech are not in here.');
    put('src', d.src + '. ' + H.int(d.n) + ' days, ' + day(d.since) + ' to ' + day(d.asof) + '. The Fed publishes these rates about a week late. The oil price has no published clock time, so its link may read a little low. Read ' + day(d.read) + ', ' + d.read.slice(11) + '.');
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(36, 1, 0.5, 400);
    const D = d.days.filter((r) => r[4] != null), N = D.length, rnd = H.rng(77);
    const AN = [Math.PI / 2, Math.PI / 2 + TAU / 3, Math.PI / 2 - TAU / 3], HY = [0.5, 0.5, 2.8];                    // the dollar left, the yen right, oil at the back and a little higher
    const MP = AN.map((a, i) => new THREE.Vector3(Math.cos(a) * RM, HY[i], -Math.sin(a) * RM));
    const U = { uP: { value: new THREE.Vector3() }, uM: { value: MP }, uTime: { value: 0 }, uY: { value: 0 }, uC: { value: COL.map((c) => new THREE.Vector3(...c)) }, uIn: { value: 1 } };

    /* the drop: broad reach or cave per magnet, plus the spikes a magnetic liquid grows (their places are fixed, their height is the pull) */
    const wS = ctx.lite ? 200 : 360, hS = ctx.lite ? 130 : 230, g = new THREE.SphereGeometry(1, wS, hS), P = g.attributes.position, NV = P.count, SP = 150, ga = Math.PI * (3 - Math.sqrt(5)), cs = [];
    for (let i = 0; i < SP; i++) { const y = 1 - 2 * (i + 0.5) / SP, r = Math.sqrt(1 - y * y); cs.push([Math.cos(i * ga) * r, y, Math.sin(i * ga) * r]); }
    const S = new Float32Array(NV * 4), w0 = Math.sqrt(4 * Math.PI / SP) * 0.60, span = 34;
    for (let v = 0; v < NV; v++) { const x = P.getX(v), y = P.getY(v), z = P.getZ(v), i0 = Math.round((1 - y) / 2 * SP - 0.5); let b = 9, c = null;
      for (let i = Math.max(0, i0 - span); i <= Math.min(SP - 1, i0 + span); i++) { const q = cs[i], e = (x - q[0]) ** 2 + (y - q[1]) ** 2 + (z - q[2]) ** 2; if (e < b) { b = e; c = q; } }
      const r = Math.sqrt(b), s = Math.max(0, 1 - r / w0), h = s * s * (1 + 0.6 * r / w0), dh = r > 1e-5 ? (-2 * s * (1 + 0.6 * r / w0) + s * s * 0.6) / w0 : 0;      // a cone with a soft foot, and its slope
      S.set([h, r > 1e-5 ? dh * (x - c[0]) / r : 0, r > 1e-5 ? dh * (y - c[1]) / r : 0, r > 1e-5 ? dh * (z - c[2]) / r : 0], 4 * v); }
    g.setAttribute('iS', new THREE.BufferAttribute(S, 4));
    const RS = 2.7, drop = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: U,
      vertexShader: `attribute vec4 iS; uniform vec3 uP; uniform vec3 uM[3]; uniform float uTime; uniform float uY; uniform float uIn; varying vec3 vW; varying vec3 vN; varying float vS;
        void main(){ vec3 n = position; float f = 0.; vec3 gr = vec3(0.); float sp = 0.; vec3 gs = vec3(0.);
          for (int k = 0; k < 3; k++) { float p = (k == 0 ? uP.x : k == 1 ? uP.y : uP.z) * uIn; vec3 m = normalize(uM[k] - vec3(0., uY, 0.)); float c = dot(n, m), h = max(c, 0.); vec3 t = m - c * n;
            float up = max(p, 0.), dn = max(-p, 0.);
            f += up * (1.25 * pow(h, 7.) + .30 * h * h) - dn * .95 * pow(h, 3.); gr += t * (up * (8.75 * pow(h, 6.) + .6 * h) - dn * 2.85 * h * h);
            float w = smoothstep(.35, .95, c), x = clamp((c - .35) / .6, 0., 1.); sp += up * w; gs += t * up * 6. * x * (1. - x) / .6; }
          float wob = .035 * sin(n.y * 3. + uTime * .9) * sin(n.x * 2.6 - uTime * .7); float a = 1.55 * sp;
          f += a * iS.x + wob; gr += a * iS.yzw + 1.55 * gs * iS.x; gr -= n * dot(gr, n);
          float r = ${RS.toFixed(1)} + f; vS = iS.x * min(1., sp); vN = normalize(n * r - gr); vW = n * r + vec3(0., uY, 0.); gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`,
      fragmentShader: GLSL + `uniform vec3 uP; uniform vec3 uM[3]; uniform vec3 uC[3]; varying vec3 vW; varying vec3 vN; varying float vS;
        /* a dark room with two long lamps and a low horizon: liquid metal is only what it mirrors */
        float lamp(vec3 d, vec3 c, vec3 u, float w, float h){ vec3 v = cross(c, u); float z = dot(d, c); vec2 q = vec2(dot(d, u), dot(d, v)) / max(z, .05); float a = smoothstep(w, w * .72, abs(q.x)) * smoothstep(h, h * .8, abs(q.y)) * step(.05, z); return a * (.45 + .55 * smoothstep(-w, w, q.x)); }
        vec3 room(vec3 d){ vec3 c = mix(vec3(.004,.007,.010), vec3(.020,.045,.065), smoothstep(-.05, .25, d.y)) * smoothstep(1.3, .1, d.y + .1);
          vec3 a = normalize(vec3(-.75,.62,-.10)), b = normalize(vec3(.10,.95,.35)), e = normalize(vec3(.55,.30,.80));
          c += vec3(.80,.95,1.) * lamp(d, a, normalize(cross(a, vec3(0.,1.,0.))), .16, .95) * 1.25; c += vec3(.70,.88,1.) * lamp(d, b, normalize(cross(b, vec3(0.,0.,1.))), .14, .7) * .8; c += vec3(.5,.75,1.) * lamp(d, e, normalize(cross(e, vec3(0.,1.,0.))), .10, .8) * .5; return c; }
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW), R = reflect(-V, n); float nv = max(dot(n, V), 0.), F = .42 + .58 * pow(1. - nv, 4.);
          vec3 c = room(R) * F + vec3(.35,.6,.75) * pow(1. - nv, 3.) * .10 + vec3(.004,.007,.009);
          for (int k = 0; k < 3; k++) { float p = abs(k == 0 ? uP.x : k == 1 ? uP.y : uP.z); vec3 l = normalize(uM[k] - vW); float s = max(dot(R, l), 0.); c += uC[k] * (pow(s, 90.) * 3.2 + pow(s, 9.) * .30 + .10 * max(dot(n, l), 0.)) * (.35 + .9 * min(p, 1.2)); }
          float dn = smoothstep(${(FLOOR + 4).toFixed(1)}, ${FLOOR.toFixed(1)}, vW.y); c *= 1. - .4 * dn; gl_FragColor = vec4(film(c), 1.); }` }));
    drop.frustumCulled = false; scene.add(drop);

    /* the magnets: a steel core, a dark coil, a lit face toward NQ; the face is as bright as the pull */
    const steel = polish({ color: 0x9aa4ac, metal: 1, rough: 0.22, tint: 0xbfe0ff }), coil = polish({ color: 0x14181c, metal: 0.6, rough: 0.35, tint: 0x9fc4d8 }), faces = [];
    MP.forEach((p, k) => {
      const G = new THREE.Group(); G.position.copy(p); G.lookAt(0, p.y * 0.4, 0); scene.add(G);
      const core = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.95, 3.2, 48), steel); core.rotation.x = Math.PI / 2; core.position.z = -0.6; G.add(core);
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.35, 0.32, 48), steel); cap.rotation.x = Math.PI / 2; cap.position.z = -2.3; G.add(cap);
      for (let i = 0; i < 7; i++) { const t = new THREE.Mesh(new THREE.TorusGeometry(1.08, 0.15, 12, 48), coil); t.position.z = -1.9 + i * 0.31; G.add(t); }
      const fm = new THREE.ShaderMaterial({ transparent: true, uniforms: { uK: { value: new THREE.Vector3(...COL[k]) }, uS: { value: 0 }, uTime: U.uTime }, vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: GLSL + 'uniform vec3 uK; uniform float uS; uniform float uTime; varying vec2 vU; void main(){ float r = length(vU) / .95, a = abs(uS), q = fract(r * 3. - sign(uS) * uTime * .35), l = smoothstep(.0, .4, q) * smoothstep(1., .6, q); vec3 c = uK * (.06 + a * (.35 + .9 * l) * (1.1 - r * .5)) + vec3(1.) * a * .35 * exp(-r * r * 5.); gl_FragColor = vec4(film(c), smoothstep(1., .97, r)); }' });
      const face = new THREE.Mesh(new THREE.CircleGeometry(0.95, 48), fm); face.position.z = 1.02; G.add(face); 
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.98, 0.055, 10, 64), new THREE.MeshBasicMaterial({ color: new THREE.Color(...COL[k]) })); rim.position.z = 1.02; G.add(rim);
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: new THREE.Color(...COL[k]), transparent: true, opacity: 0.3, depthWrite: false, blending: THREE.AdditiveBlending })); halo.scale.setScalar(6); halo.position.set(0, 0, 1.3); G.add(halo);
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.10, p.y - FLOOR - 0.9, 16), steel); leg.position.set(p.x, (p.y - 0.9 + FLOOR) / 2, p.z).addScaledVector(new THREE.Vector3(p.x, 0, p.z).normalize(), 0.7); scene.add(leg);
      faces.push({ fm, halo, rim });
    });

    /* the filings: each needle lies along the field of the three pulls */
    const NF = ctx.lite ? 3200 : 9000, fp = new Float32Array(NF * 4), box = new THREE.BoxGeometry(1, 1, 1), fg = new THREE.InstancedBufferGeometry(); fg.index = box.index; fg.attributes.position = box.attributes.position; fg.attributes.normal = box.attributes.normal;
    for (let i = 0; i < NF; i++) { const r = Math.sqrt((i + 0.5) / NF) * 15.5, a = i * ga; fp.set([Math.cos(a) * r + (rnd() - 0.5) * 0.12, Math.sin(a) * r + (rnd() - 0.5) * 0.12, rnd(), r / 15.5], 4 * i); }
    fg.setAttribute('iF', new THREE.InstancedBufferAttribute(fp, 4)); fg.instanceCount = NF;
    const fil = new THREE.Mesh(fg, new THREE.ShaderMaterial({ uniforms: U,
      vertexShader: `attribute vec4 iF; uniform vec3 uP; uniform vec3 uM[3]; uniform vec3 uC[3]; uniform float uIn; varying vec3 vN; varying vec3 vW; varying vec3 vC;
        void main(){ vec2 x = iF.xy; vec2 E = vec2(0.); vec3 tint = vec3(0.); float up = 0.; float sum = uP.x + uP.y + uP.z;
          for (int k = 0; k < 3; k++) { float p = (k == 0 ? uP.x : k == 1 ? uP.y : uP.z); vec2 q = x - uM[k].xz * .86; float r2 = dot(q, q) + .5; float s = abs(p) / r2; E -= p * q / (r2 * sqrt(r2)) * 6.; tint += uC[k] * s * 14.; up += s * 5.; }
          float c2 = dot(x, x) + 1.5; E += sum * x / (c2 * sqrt(c2)) * 6.;
          float L = length(E), st = 1. - exp(-L * 5.); float a0 = (iF.z - .5) * 6.28 , a = atan(E.y, E.x); vec2 d = normalize(mix(vec2(cos(a0), sin(a0)) * .5, vec2(cos(a), sin(a)), st * uIn) + 1e-4);
          float tilt = clamp(up, 0., 1.) * .95, len = .16 + .30 * st; vec3 ax = normalize(vec3(d.x, tilt, d.y)), sd = normalize(cross(ax, vec3(0., 1., 0.)) + 1e-4), tp = cross(sd, ax);
          vec3 p = ax * position.x * len + sd * position.z * .030 + tp * position.y * .030; vN = normalize(ax * normal.x + sd * normal.z + tp * normal.y);
          vW = vec3(x.x, ${FLOOR.toFixed(1)} + .03 + .5 * len * tilt, x.y) + p; vC = tint * (.15 + .85 * st) ; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.);
          vC += vec3(.05,.07,.08); vC *= smoothstep(1., .72, iF.w); }`,
      fragmentShader: GLSL + `varying vec3 vN; varying vec3 vW; varying vec3 vC; void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); vec3 c = studio(reflect(-V, n), vec3(.6,.75,.85), .4) * .22 * min(vC.r + vC.g + vC.b, 1.) + vC * (.10 + .30 * max(n.y, 0.)); gl_FragColor = vec4(film(c), 1.); }` })); fil.frustumCulled = false; scene.add(fil);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(60, 64), new THREE.ShaderMaterial({ uniforms: U, vertexShader: WVERT,
      fragmentShader: GLSL + `uniform vec3 uP; uniform vec3 uM[3]; uniform vec3 uC[3]; varying vec3 vW; void main(){ vec3 c = vec3(.0014,.0022,.0026) * smoothstep(34., 4., length(vW.xz)); for (int k = 0; k < 3; k++) { float p = abs(k == 0 ? uP.x : k == 1 ? uP.y : uP.z); vec2 q = vW.xz - uM[k].xz * .86; c += uC[k] * .035 * min(p + .08, 1.) * exp(-dot(q, q) * .09); }
        c *= 1. - .75 * exp(-dot(vW.xz, vW.xz) * .10); gl_FragColor = vec4(film(c), 1.); }` })); floor.rotation.x = -Math.PI / 2; floor.position.y = FLOOR; scene.add(floor);

    /* the pull itself: threads of light from the drop to a magnet that lifts, from the magnet into the drop when it pushes down */
    const TH = 7, SG = 28, fl = K.map((_, k) => { const sgm = new Float32Array(TH * SG * 6), col = new Float32Array(TH * SG * 6), l = lines(sgm, col, 1.6, { a: 0.9 }); l.mesh.renderOrder = 4; scene.add(l.mesh); return { sgm, col, l, rn: Array.from({ length: TH }, (_, i) => [i / TH * TAU, 0.5 + rnd() * 0.9, rnd()]) }; });
    const a0 = new THREE.Vector3(), a1 = new THREE.Vector3(), sd = new THREE.Vector3(), upv = new THREE.Vector3(), pt = new THREE.Vector3(), dir = new THREE.Vector3();
    const cur = [0, 0, 0], squash = (v) => (v >= 0 ? 1.35 * Math.tanh(v / 5) : -1.15 * Math.tanh(-v / 5));
    const threads = (k, t) => { const o = fl[k], p = cur[k], s = Math.min(1, Math.abs(p)); if (s < 0.03) { o.l.opacity = 0; return; } o.l.opacity = 1;
      dir.copy(MP[k]); dir.y -= U.uY.value; dir.normalize(); a0.copy(dir).multiplyScalar(p > 0 ? 2.9 + p * 1.8 : 2.8 + p); a0.y += U.uY.value; a1.copy(MP[k]).addScaledVector(dir, -1.0); sd.set(-dir.z, 0, dir.x).normalize(); upv.crossVectors(sd, dir);
      for (let i = 0; i < TH; i++) { const [an, sp, ph] = o.rn[i], cx = Math.cos(an) * 0.75, cy = Math.sin(an) * 0.75; const at = (u) => { const b = Math.sin(u * Math.PI) * sp * 1.1 + 0.5; return pt.copy(a0).lerp(a1, u).addScaledVector(sd, cx * b).addScaledVector(upv, cy * b); };
        for (let j = 0; j < SG; j++) { const n = 6 * (i * SG + j); at(j / SG); o.sgm[n] = pt.x; o.sgm[n + 1] = pt.y; o.sgm[n + 2] = pt.z; at((j + 1) / SG); o.sgm[n + 3] = pt.x; o.sgm[n + 4] = pt.y; o.sgm[n + 5] = pt.z;
          for (const e of [0, 1]) { const u = (j + e) / SG, w = (((p > 0 ? u : 1 - u) - t * 0.28 - ph) % 1 + 2) % 1, q = (0.10 + 0.9 * Math.pow(w, 9)) * s * Math.min(1, 6 * u, 6 * (1 - u)); for (let c = 0; c < 3; c++) o.col[n + 3 * e + c] = (COL[k][c] * 0.9 + 0.25 * w ** 9) * q; } } }
      o.l.g.attributes.iA.data.needsUpdate = true; o.l.g.attributes.cA.data.needsUpdate = true; };

    /* labels, taps, time */
    const tags = [], nqT = { key: 1, el: ctx.tag('<b>NQ</b> <i>—</i>', '#CFE8F6'), p: new THREE.Vector3() }; tags.push(nqT);
    const mt = K.map((_, k) => { const g2 = { key: 1, el: ctx.tag('<b>' + NAME[k] + '</b> <i>—</i>', HEX[k], k === 1 ? 'r' : ''), p: MP[k].clone().add(new THREE.Vector3(0, k === 2 ? 1.9 : -1.75, 0)) }; tags.push(g2); return g2; });
    const st = { i: N - 1, goal: N - 1, nq: 0 }, row = () => D[H.clamp(Math.round(st.i), 0, N - 1)];
    const picks = K.map((k, j) => ({ p: MP[j], kick: 'The pull over 20 days', color: HEX[j], title: NAME[j], get rows() { const r = row(); return [['Day', day(r[0])], ['It moved', moveWord(j, r[9 + j])], ['Worth in NQ', sg(r[4 + j])], ['Link with NQ, 120 days', co(r[1 + j])]]; }, get note() { return 'It ' + (Math.abs(row()[4 + j]) < 0.3 ? 'hardly pulls at NQ' : pullWord(row()[4 + j])) + ' here.'; } }));
    picks.push({ at: () => nqT.p, kick: 'The drop', title: 'NQ', color: '#CFE8F6', get rows() { const r = row(); return [['Day', day(r[0])], ['NQ over 20 days', sg(r[8])], ['The three pulls together', sg(r[4] + r[5] + r[6])], ['Explained by all three', pct(r[7])]]; }, note: 'The rest of the move came from something else.' });
    ctx.scrub({ label: 'Back in time', walk: true, n: N, value: N - 1, fmt: (i) => day(D[i][0]), on: (i) => { st.goal = i; if (ctx.redraw) ctx.redraw(); } });
    const intro = !ctx.still && firstOpen('dollar'); let t0 = null, seen = -1; window.HUB.dp = st;
    return filmed({ scene, camera, target: new THREE.Vector3(0, -0.8, 0), tags, picks,
      update(t, dt) {
        if (t0 == null) t0 = t; st.i += (st.goal - st.i) * (dt ? 1 - Math.exp(-dt * 7) : 1); const r = row(), e = dt ? 1 - Math.exp(-dt * 6) : 1, q = intro ? H.smooth(0.3, 2.4, t - t0) : 1;
        for (let k = 0; k < 3; k++) { cur[k] += (squash(r[4 + k]) * q - cur[k]) * e; faces[k].fm.uniforms.uS.value = cur[k]; faces[k].halo.material.opacity = 0.05 + 0.32 * Math.min(1, Math.abs(cur[k])); }
        st.nq += (H.clamp(r[8] / 10, -1, 1) * 1.6 - st.nq) * e; U.uP.value.set(cur[0], cur[1], cur[2]); U.uY.value = st.nq + (dt ? Math.sin(t * 0.8) * 0.06 : 0); U.uTime.value = t;
        for (let k = 0; k < 3; k++) threads(k, t); nqT.p.set(0, U.uY.value + 3.2, 0);
        const i = Math.round(st.i); if (i !== seen) { seen = i; nqT.el.querySelector('i').textContent = sg(r[8]); nqT.w = null; mt.forEach((m, k) => { m.el.querySelector('i').textContent = sg(r[4 + k]); m.w = null; }); K.forEach((k, j) => put('s_' + k, sg(r[4 + j]))); put('big', pct(r[7])); put('bigK', i === N - 1 ? 'of NQ\'s days explained' : 'explained, ' + day(r[0]));
          const a = [0, 1, 2].reduce((x, y) => (Math.abs(r[4 + y]) > Math.abs(r[4 + x]) ? y : x)), v = r[4 + a];
          say(i === N - 1 ? d.one : 'On ' + day(r[0]) + ' ' + ['the dollar', 'the yen', 'oil'][a] + ' pulled hardest: worth about ' + Math.abs(v).toFixed(1) + '% ' + (v > 0 ? 'up' : 'down') + ' in NQ over 20 days. NQ itself ' + (r[8] >= 0 ? 'rose ' : 'fell ') + Math.abs(r[8]).toFixed(1) + '%.'); }
      } }, { redraw: ctx.redraw, dist: 46, hw: PHONE ? 10.1 : 14, hh: PHONE ? 9 : 8.4 });
  },
};
boot(hub);
