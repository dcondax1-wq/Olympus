/* Engine room (wave 12-26, d-mega; rebuilt night-1228, looks-a). A radial aircraft engine cut open: the 15 biggest Nasdaq-100 companies are
 * its cylinders, and all of them drive one crank: NQ. Piston area = the company's share of the index, stroke from its ring = its move that
 * day (outward = up), so the glowing swept volume IS the points it pulled. The lit arc on the hub is NQ's own move, one mark a percent. Data: nq/hubs/engine.json (tools/hubs/engine_build.py). Nothing is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { filmed, labelsOn } from './filmkit.js?v=5';
import { studio, Grade, backdrop } from './film.js?v=1';
import { turn, sun, hook, poster } from './look_kit.js?v=2';

const UP = new THREE.Color(0x4fc0ff), DN = new THREE.Color(0xff5a48);
const TALL = 32, MID = 16, SC = 2.45, MAX = 12.5;      // SC: scene units per 1 % move, the same for every piston
const sg = (x, d = 0) => { if (x == null) return 'no price'; const r = +(+x).toFixed(d); return (r > 0 ? '+' : r < 0 ? '−' : '') + H.pts(Math.abs(r), d); };
const day = (s) => ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][new Date(s + 'T12:00:00Z').getUTCDay()] + ' ' + H.md(s);

function rows(ul, list) {
  const max = Math.max(1, ...list.map((x) => (x.sum ? 0 : Math.abs(x.v || 0)))); ul.textContent = '';
  for (const x of list) {
    const li = document.createElement('li'), n = document.createElement('span'), b = document.createElement('span'), i = document.createElement('i'), v = document.createElement('b');
    li.className = (x.v == null || Math.abs(x.v) < .5 ? 'no' : x.v < 0 ? 'dn' : 'up') + (x.sum ? ' sum' : ''); b.className = 'en-bar'; b.setAttribute('aria-hidden', 'true');
    n.textContent = x.n; v.textContent = x.v == null ? x.why || 'no price' : sg(x.v); i.style.setProperty('--k', ((x.v || 0) / max).toFixed(3)); if (!x.sum) b.append(i); li.append(n, b, v); ul.append(li);
  }
}

const why = (c, r) => (c.t === 'WMT' ? 'no price' : c.in && r.d < c.in ? 'not in yet' : 'no price');
function showDay(d, i) {
  const r = d.days[i], got = r.p.reduce((a, x) => a + (x || 0), 0);
  put('big', sg(r.pts)); put('asof', 'NQ points · ' + day(r.d));
  put('listK', 'Who pulled NQ on ' + day(r.d) + ', in points');
  const l = d.cos.map((c, k) => ({ n: c.name, v: r.p[k], why: why(c, r) })).sort((a, b) => (b.v ?? -1e9) - (a.v ?? -1e9));
  rows(document.getElementById('enDay'), l.concat([{ n: 'All others', v: Math.round((r.pts - got) * 10) / 10, sum: true }, { n: 'NQ', v: r.pts, sum: true }]));
}

/* one stock's jump in NQ points, everything else standing still: share x move x NQ's last level */
function whatIf(d) {
  const co = document.getElementById('enCo'), pcEl = document.getElementById('enPc'), out = document.getElementById('enOut'), say = document.getElementById('enSay'); if (!co) return;
  const L = d.days[d.days.length - 1]; d.cos.forEach((c, i) => { const o = document.createElement('option'); o.value = i; o.textContent = c.name; co.append(o); }); co.value = String(d.lead[0][0]);
  const run = () => {
    const c = d.cos[+co.value], m = +pcEl.value, w = L.w[+co.value] ?? c.w, pts = w / 100 * m / 100 * L.nq, b = document.createElement('b'); out.textContent = sg(m) + '%'; pcEl.setAttribute('aria-valuetext', sg(m) + ' percent');
    b.textContent = 'about ' + sg(Math.round(pts)) + ' NQ points'; say.replaceChildren(c.name + ' ' + (m === 0 ? 'standing still' : (m > 0 ? 'up ' : 'down ') + Math.abs(m) + '%') + ' alone is ', b, ' (' + H.pts(w, 1) + '% of an index at ' + H.int(L.nq) + '). Big moves come together: of the ' + d.jump.n + ' times one of them moved 3% or more in these sessions, NQ went the same way and further ' + d.jump.more + ' times.');
  };
  co.addEventListener('change', run); pcEl.addEventListener('input', run); run();
}

const hub = {
  id: 'engine', still: 14, clear: 0x020304,
  bloom: { strength: 0.42, radius: 0.55, threshold: 0.55 },
  orbit: { yaw: 0.36, pitch: 0.16, dist: 330, minPitch: -0.5, maxPitch: 1.2, drift: 0.06 },
  data: () => json('../../nq/hubs/engine.json'),
  one: (d) => d.headline,
  text(d) {
    const n = d.days.length, b = d.breadth, f = d.fit, base = Math.round(b.base.up / b.base.n * 100), wt = Math.round(d.w15);
    showDay(d, n - 1);
    put('monthK', 'Last ' + d.month_n + ' sessions together, in points');
    rows(document.getElementById('enMonth'), d.month.filter((m) => m.n).map((m) => ({ n: d.cos[m.i].name, v: m.pts })));
    const l0 = d.lead[0];
    put('means', `NQ is not 100 equal companies: ${wt}% of it is these 15. ${d.cos[l0[0]].name} was the strongest single pull on ${l0[1]} of the last ${n} sessions, so its news matters most. `
      + `It is no forecast: after a rise carried by fewer than half of them, NQ was up the next day ${b.narrow.up} of ${b.narrow.n} times; after a broad rise ${b.broad.up} of ${b.broad.n}. Any day: ${b.base.up} of ${b.base.n} (${base}%). Both gaps are the size of luck.`);
    put('cannot', `Why a stock moved, or what comes next. The pulls are estimates: company prices come from a small round-the-clock market that follows the shares, and Walmart has no free price there. `
      + `On ${f.same} of the last ${f.n} sessions the pistons and NQ went the same way; the points were off by about ${f.err} a day, which includes the ${100 - wt}% of NQ not shown.`);
    put('source', d.source); whatIf(d);
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 1, 2600), N = d.cos.length, nD = d.days.length, r3 = ctx.renderer;
    const wmax = Math.max(...d.cos.map((c) => c.w)), tags = [], pist = [], lite = ctx.lite, SEG = lite ? 26 : 44;
    backdrop(scene, 0x05090d, 0x000000).scale.setScalar(6);
    scene.environment = studio(r3, { keyK: 7, rim: 0xcfe6ff, rimK: 10, fill: 0x5f8fb8, fillK: 1.4, room: 0x05080c });
    const key = sun(r3, scene, { from: [-70, 95, 120], size: 82, k: 1.7, map: lite ? 1024 : 2048, soft: 4, nb: 0.25 });
    const steel = (c, rough, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: 1, ...o });
    const put3 = (g, m, sh = 3) => { const x = new THREE.Mesh(g, m); x.castShadow = !!(sh & 1); x.receiveShadow = !!(sh & 2); scene.add(x); return x; };
    const inst = (g, m, n, sh = 3) => { const x = new THREE.InstancedMesh(g, m, n); x.frustumCulled = false; x.castShadow = !!(sh & 1); x.receiveShadow = !!(sh & 2); scene.add(x); return x; };

    /* the seats: round the crankcase clockwise from the top, the biggest share first, each as wide as its share */
    const Rk = d.cos.map((c) => 8.3 * Math.sqrt(c.w / wmax)), FIN = 1.24, gap = 1.1, round = Rk.reduce((a, r) => a + 2 * FIN * r + gap, 0), R0 = round / (Math.PI * 2) * 1.015;
    const th = []; { let a = -(2 * FIN * Rk[0] + gap) / 2; Rk.forEach((r) => { const w = 2 * FIN * r + gap; th.push((a + w / 2) / round * Math.PI * 2); a += w; }); }
    const out3 = (k, y, z = 0) => new THREE.Vector3(Math.sin(th[k]) * (R0 + y), Math.cos(th[k]) * (R0 + y), z);
    const o = new THREE.Object3D(), pose3 = (m, k, y, sx, sy, sz, z = 0) => { o.position.copy(out3(k, y, z)); o.rotation.set(0, 0, -th[k]); o.scale.set(sx, sy, sz); o.updateMatrix(); m.setMatrixAt(k, o.matrix); };

    /* the barrel: a bored steel sleeve with cooling fins, cut open toward you like a museum engine */
    const nf = 13, prof = [[1, -1], [1, TALL], [1.13, TALL]], OPEN = 1.08; { const st = (TALL - 3) / nf; for (let i = nf - 1; i >= 0; i--) { const y = 2 + i * st; prof.push([1.09, y + st], [1.09, y + st * .45], [FIN, y + st * .41], [FIN, y + st * .06], [1.09, y]); } } prof.push([1.09, 1.6], [1.3, 1.5], [1.3, -1]);
    const barG = turn(prof.reverse(), SEG, OPEN, Math.PI * 2 - OPEN, { inner: [prof.length - 2] });
    const aL = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); aL.setUsage(THREE.DynamicDrawUsage); barG.setAttribute('aL', aL);          // x: piston, y: lit 0..1, z: up / down, w: dimmed
    const U = { uT: { value: 0 }, uUp: { value: UP }, uDn: { value: DN } };
    const GL = `vec3 gasC = vL.z > 0. ? uUp : uDn; float lo = min(${MID.toFixed(1)}, vL.x), hi = max(${MID.toFixed(1)}, vL.x);`;
    const barM = hook(steel(0x8b98a6, .34), { u: U, vHead: 'attribute float aSide; attribute vec4 aL; varying float vS; varying vec4 vL; varying vec3 vQ;', vMain: 'vS = aSide; vL = aL; vQ = position;',
      fHead: 'varying float vS; varying vec4 vL; varying vec3 vQ; uniform vec3 uUp; uniform vec3 uDn;',
      fColor: 'if (vS > 1.5) diffuseColor.rgb *= .26; else if (vS > .5) diffuseColor.rgb = vec3(.50,.56,.62); else diffuseColor.rgb *= mix(.30, 1., smoothstep(1.09, 1.24, length(vQ.xz)));',
      fRough: 'if (vS > .5 && vS < 1.5) roughnessFactor = .5;',
      fGlow: GL + ` float d = max(max(lo - vQ.y, vQ.y - hi), 0.), wall = vS > 1.5 ? 1. : vS > .5 ? .30 : 0.; float in_ = (1. - smoothstep(0., .25, d)) * 1.1 + exp(-d * .5) * .22;
        totalEmissiveRadiance += gasC * gasC * wall * in_ * vL.y * vL.w; float zr = smoothstep(.34, .22, abs(vQ.y - ${MID.toFixed(1)})) * (vS > 1.5 ? 1. : 0.); totalEmissiveRadiance += vec3(.8,.92,1.) * zr * .9 * vL.w; diffuseColor.rgb *= mix(.35, 1., vL.w);` });
    const bar = inst(barG, barM, N);
    /* the head: a finned cap, a spark plug standing out of it */
    const hp = [[0, 0], [1.13, 0]]; for (let i = 0; i < 5; i++) { const r = 1.3 - i * .11, y = .25 + i * 1.15; hp.push([r - .16, y], [r, y + .05], [r, y + .5], [r - .16, y + .55]); } hp.push([.5, 6.1], [.3, 6.3], [0, 6.3]);
    const head = inst(turn(hp.reverse().map((p) => [p[0], p[1]]), SEG, 0, Math.PI * 2, { open: true }), hook(steel(0x5e6974, .42), { vHead: 'varying vec3 vQ;', vMain: 'vQ = position;', fHead: 'varying vec3 vQ;', fColor: 'diffuseColor.rgb *= mix(.4, 1., smoothstep(.8, 1.2, length(vQ.xz) + vQ.y * .1));' }), N);
    const plug = inst(turn([[0, 9.4], [.28, 9.4], [.28, 8.6], [.5, 8.5], [.62, 7], [.62, 6.9], [.95, 6.9], [.95, 5.8], [0, 5.8]], 14, 0, Math.PI * 2, { open: true }), new THREE.MeshStandardMaterial({ color: 0xc8d2dc, roughness: .3, metalness: .2 }), N);
    /* the piston: three ring grooves, a rounded crown, the pin; the rod is an I-beam that runs to the crank */
    const pp = [[0, 2], [.8, 2], [.92, 1.88], [.975, 1.6], [.975, .9], [.9, .88], [.9, .6], [.975, .58], [.975, .2], [.9, .18], [.9, -.1], [.975, -.12], [.975, -.5], [.9, -.52], [.9, -.8], [.975, -.82], [.975, -3.6], [.88, -3.8], [0, -3.8]];
    const pisG = turn(pp, SEG, 0, Math.PI * 2, { open: true }), aP = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); aP.setUsage(THREE.DynamicDrawUsage); pisG.setAttribute('aL', aP);
    const pis = inst(pisG, hook(steel(0xc3ced9, .24), { u: U, vHead: 'attribute vec4 aL; varying vec4 vL; varying vec3 vQ;', vMain: 'vL = aL; vQ = position;', fHead: 'varying vec4 vL; varying vec3 vQ; uniform vec3 uUp; uniform vec3 uDn;',
      fColor: 'if (length(vQ.xz) < .93 && vQ.y < 1.5 && vQ.y > -3.) diffuseColor.rgb *= .12; diffuseColor.rgb *= mix(.4, 1., vL.w);',
      fGlow: 'vec3 g = vL.z > 0. ? uUp : uDn; float k = vL.z > 0. ? smoothstep(1., -4., vQ.y) : smoothstep(-1., 2., vQ.y); totalEmissiveRadiance += g * g * k * vL.y * vL.w * .55;' }), N);
    const rs = new THREE.Shape(); for (const [i, p] of [[-.5, 0], [.5, 0], [.5, .16], [.17, .24], [.17, .76], [.5, .84], [.5, 1], [-.5, 1], [-.5, .84], [-.17, .76], [-.17, .24], [-.5, .16]].entries()) (i ? rs.lineTo(p[0], p[1] - .5) : rs.moveTo(p[0], p[1] - .5));
    const rodG = new THREE.ExtrudeGeometry(rs, { depth: 1, bevelEnabled: false }); rodG.rotateX(-Math.PI / 2); rodG.translate(0, -.5, 0); rodG.rotateY(Math.PI / 2);           // the I runs along y, its web faces you
    const rod = inst(rodG, steel(0xaab6c2, .28), N);
    /* light in the opening itself: the swept volume, thicker toward the ends */
    const gasG = new THREE.CylinderGeometry(.985, .985, 1, SEG, 1, false), aG = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); aG.setUsage(THREE.DynamicDrawUsage); gasG.setAttribute('aL', aG);
    const gas = inst(gasG, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: U,
      vertexShader: 'attribute vec4 aL; varying vec4 vL; varying float vY; varying vec3 vN; varying vec3 vV; void main(){ vL = aL; vY = position.y + .5; vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vN = normalize(mat3(instanceMatrix) * normal); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'uniform vec3 uUp; uniform vec3 uDn; uniform float uT; varying vec4 vL; varying float vY; varying vec3 vN; varying vec3 vV; void main(){ vec3 g = vL.z > 0. ? uUp : uDn; float t = vL.z > 0. ? vY : 1. - vY, c = abs(dot(normalize(vN), normalize(vV))); float fl = .94 + .06 * sin(uT * 2.1 + vL.x * 3.); gl_FragColor = vec4(g * g * (.22 + .75 * t * t) * (.25 + .75 * c * c) * vL.y * vL.w * fl, 1.); }' }), N, 0); gas.renderOrder = 4;

    /* the crankcase: a deep machined ring, open at the front, so the rods are seen running to the crank */
    const Z = 11, caseIn = R0 - 5.2, C = [[caseIn, -Z], [R0 - 1.4, -Z], [R0 - .4, -Z + 1], [R0 - .4, Z - 1], [R0 - 1.4, Z], [caseIn + 1.4, Z], [caseIn + 1.4, Z - 1.1], [caseIn, Z - 1.1]];
    const toZ = (g) => { g.rotateX(Math.PI / 2); return g; };
    put3(toZ(turn(C, lite ? 90 : 150)), steel(0x4a545f, .36));
    put3(toZ(turn([[0, -Z + 1.2], [caseIn + .2, -Z + 1.2], [caseIn + .2, -Z], [0, -Z]], 80)), steel(0x1b2229, .5));
    const bolts = 30, bg = toZ(new THREE.CylinderGeometry(.95, .95, 1.5, 6)), bo = inst(bg, steel(0xd3dde6, .24), bolts); for (let i = 0; i < bolts; i++) { const a = i / bolts * 6.2832 + .1; o.position.set(Math.sin(a) * (R0 - 2.6), Math.cos(a) * (R0 - 2.6), Z + .5); o.rotation.set(0, 0, i * 1.7); o.scale.setScalar(1); o.updateMatrix(); bo.setMatrixAt(i, o.matrix); }
    /* behind it: the exhaust ring and a pipe from every head, blued by heat */
    const blue = hook(steel(0x55708c, .3), { vHead: 'varying vec3 vQ;', vMain: 'vQ = position;', fHead: 'varying vec3 vQ;', fColor: 'diffuseColor.rgb = mix(vec3(.10,.17,.27), vec3(.30,.35,.40), .5 + .5 * sin(atan(vQ.y, vQ.x) * 30.));' });
    put3(new THREE.TorusGeometry(R0 + 12, 2.6, lite ? 10 : 16, lite ? 80 : 130), blue).position.z = -Z - 4;
    const pg = new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[0, TALL + 2.5, 0], [0, TALL + 1.5, -8], [0, TALL - 5, -13.5], [0, 16, -Z - 4], [0, 11, -Z - 4]].map((p) => new THREE.Vector3(...p))), 22, 1.7, 9), pipe = inst(pg, steel(0x6a7c8e, .32), N);

    /* the crank hub: NQ. The lit arc is its move that day: from the top, to the right = up, to the left = down, one mark = 1 % */
    const H0 = 13.5, hubM = steel(0x6d7986, .3), hubP = [[0, 7.2], [3.2, 7.2], [3.6, 6.8], [3.6, 5.2], [H0 - 5.4, 4.6], [H0 - 5, 4], [H0 - .5, 4], [H0, 3.4], [H0, -4], [0, -4]];
    put3(toZ(turn(hubP, 90, 0, Math.PI * 2, { open: true })), hubM);
    const crank = new THREE.Group(); scene.add(crank);
    { const g = toZ(turn([[0, 9.6], [1.7, 9.6], [2, 9.3], [2, 7], [0, 7]], 6, 0, Math.PI * 2, { open: true })), m = new THREE.Mesh(g, steel(0xcfd9e2, .2)); m.castShadow = true; crank.add(m);
      const lg = toZ(new THREE.CylinderGeometry(.62, .62, 1, 6)), lm = new THREE.InstancedMesh(lg, steel(0xcfd9e2, .22), 6); for (let i = 0; i < 6; i++) { const a = i / 6 * 6.2832; o.position.set(Math.sin(a) * 5.6, Math.cos(a) * 5.6, 5.1); o.rotation.set(0, 0, 0); o.scale.setScalar(1); o.updateMatrix(); lm.setMatrixAt(i, o.matrix); } lm.castShadow = true; crank.add(lm); }
    const gU = { uP: { value: 0 }, uUp: U.uUp, uDn: U.uDn, uT: U.uT }, gauge = new THREE.Mesh(new THREE.RingGeometry(H0 - 4.7, H0 - .7, 128), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: gU,
      vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform float uP; uniform vec3 uUp; uniform vec3 uDn; varying vec2 vP; void main(){ float a = atan(vP.x, vP.y), r = length(vP), k = a / .6283, s = sign(uP) * k, w = fwidth(k) * 1.2;
        float in_ = step(0., s) * (1. - smoothstep(abs(uP) - w, abs(uP) + w, s)); vec3 g = uP >= 0. ? uUp : uDn; float band = smoothstep(${(H0 - 4.3).toFixed(2)}, ${(H0 - 4.1).toFixed(2)}, r) * smoothstep(${(H0 - 1.1).toFixed(2)}, ${(H0 - 1.3).toFixed(2)}, r);
        float tk = smoothstep(.10 / r + .02, .02, abs(k - floor(k + .5))) * smoothstep(${(H0 - 3).toFixed(2)}, ${(H0 - 2.8).toFixed(2)}, r) * step(abs(k), 4.6);
        vec3 c = vec3(.006,.010,.016) * (1. - band) + g * g * band * in_ * 1.7 + vec3(.55,.66,.76) * tk * band * (1. - in_ * .7); gl_FragColor = vec4(c, .96); }` })); gauge.position.z = 4.12; scene.add(gauge);

    d.cos.forEach((c, i) => {
      const R = Rk[i]; pose3(bar, i, 0, R, 1, R); pose3(head, i, TALL, R, 1, R); pose3(plug, i, TALL, 1.5, 1, 1.5); pose3(pipe, i, 0, Math.min(1, R / 6), 1, 1);
      const tip = out3(i, TALL + 8, 0), el = ctx.tag('<b>' + c.name + '</b> <i></i>', '#7FD4FF', tip.x < -8 ? 'r' : 'l'); tip.x *= .94; tip.y += tip.y > -20 ? 10 : -4; const tg = { el, p: tip, key: false, hide: true, own: true }; tags.push(tg);
      pist.push({ c, R, tg, num: el.querySelector('i') });
    });
    const cur = new Float32Array(N), tgt = new Float32Array(N), kOn = new Float32Array(N), kTo = new Float32Array(N), dim = new Float32Array(N).fill(1); let plate = 0, plateT = 0;
    const nqEl = ctx.tag('<b>NQ</b> <i></i>', '#F4F6F8'), nqT = { el: nqEl, p: new THREE.Vector3(0, -H0 - 3, Z), key: true, own: true }; tags.push(nqT);

    let at = -1, picked = null;
    const setDay = (i) => {
      i = H.clamp(i, 0, nD - 1); if (i === at) return; at = i; const r = d.days[i], best = r.p.map((v, k) => [Math.abs(v || 0), k]).sort((a, b) => b[0] - a[0]).slice(0, 3).map((x) => x[1]);
      pist.forEach((q, k) => {
        const m = r.m[k]; tgt[k] = m == null ? 0 : H.clamp(m * SC, -MAX, MAX); kTo[k] = m == null ? 0 : 1;
        q.num.textContent = r.p[k] == null ? why(q.c, r) : sg(r.p[k]); q.tg.key = best.includes(k); q.tg.w = null; q.el = null;
        q.tg.el.style.setProperty('--tag-c', m == null ? '#8B95A3' : m < 0 ? '#FF8A7A' : '#7FD4FF');
      });
      plateT = H.clamp(r.pct, -4.6, 4.6); nqEl.querySelector('i').textContent = sg(r.pts) + ' (' + sg(r.pct, 1) + '%)'; nqT.w = null;
      nqEl.style.setProperty('--tag-c', r.pts < 0 ? '#FF8A7A' : '#7FD4FF');
      showDay(d, i);
    };
    const pose = (k, dt) => {
      const q = pist[k], y = MID + cur[k], up = cur[k] >= 0, h = Math.max(.02, Math.abs(cur[k])), a = Math.min(1, h / 1.5) * kOn[k]; dim[k] += ((picked == null || picked === k ? 1 : .22) - dim[k]) * (dt ? 1 - Math.exp(-dt * 9) : 1);
      pose3(pis, k, y - 2, q.R, 1, q.R); pose3(gas, k, MID + cur[k] / 2, q.R, h, q.R);
      const y0 = H0 - 1 - R0, y1 = y - 4.4, w = Math.max(2.2, q.R * .62); pose3(rod, k, (y0 + y1) / 2, w, 1, 1); o.scale.set(w * .8, y1 - y0, w * .8); o.updateMatrix(); rod.setMatrixAt(k, o.matrix);
      for (const A of [aL, aP, aG]) A.setXYZW(k, y, a, up ? 1 : -1, dim[k]);
    };
    const moved = () => { for (const m of [pis, gas, rod]) m.instanceMatrix.needsUpdate = true; for (const A of [aL, aP, aG]) A.needsUpdate = true; };
    let all = false, still0 = true;
    ctx.scrub({ label: 'Day', walk: true, n: nD, value: nD - 1, fmt: (i) => day(d.days[i].d), on: (i) => { setDay(i); if (ctx.still || !ctx.redraw) { snap(); ctx.redraw && ctx.redraw(); } } });
    const snap = () => { cur.set(tgt); kOn.set(kTo); plate = plateT; };
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches || !!(window.OlyOnce && window.OlyOnce.instant); setDay(nD - 1); if (ctx.still || calm) snap();

    const picks = () => pist.map((q, k) => {
      const r = d.days[at];
      return { k, at: () => out3(k, MID + cur[k], 2), kick: day(r.d), title: q.c.name, color: r.p[k] == null ? '#8B95A3' : r.p[k] < 0 ? '#FF8A7A' : '#7FD4FF',
        rows: [['Pulled NQ', r.p[k] == null ? why(q.c, r) : sg(r.p[k]) + ' points'], ['Its own move', r.m[k] == null ? '—' : sg(r.m[k], 2) + '%'], ['Share of NQ', H.pts(r.w[k] ?? q.c.w, 1) + '%'], ['Last ' + d.month_n + ' sessions', (() => { const m = d.month.find((x) => x.i === k); return m && m.n ? sg(m.pts) + ' points' : '—'; })()]],
        note: q.c.t === 'WMT' ? 'No free price for this one, so its piston rests.' : q.c.in && r.d < q.c.in ? 'It joined the Nasdaq-100 on ' + H.md(q.c.in) + '.' : r.p[k] == null ? '' : Math.abs(r.p[k]) < .5 ? 'It barely moved NQ that day.' : q.c.name + (r.p[k] > 0 ? ' alone lifted NQ about ' : ' alone took about ') + H.int(Math.abs(r.p[k])) + (Math.round(Math.abs(r.p[k])) === 1 ? ' point' : ' points') + (r.p[k] > 0 ? '.' : ' off NQ.') };
    });
    return filmed({
      scene, camera, target: new THREE.Vector3(0, poster(-24), 0), passes: [new Grade({ exposure: 1.15 })], tags, picks, onPick(it) { picked = it ? it.k : null; },
      update(t, dt) {
        const k = dt ? 1 - Math.exp(-dt * 9) : 1;
        for (let i = 0; i < N; i++) { if (t < .15 + i * .04 && !ctx.still && !calm) continue; cur[i] += (tgt[i] - cur[i]) * k;      // on opening they fire once round the ring, all home in about a second
          kOn[i] += (kTo[i] - kOn[i]) * k; }
        plate += (plateT - plate) * k; let mv = still0; for (let i = 0; i < N; i++) { if (Math.abs(tgt[i] - cur[i]) > .01) mv = true; pose(i, dt); } moved(); if (mv) key.call(); still0 = false;
        U.uT.value = t; gU.uP.value = plate; crank.rotation.z = -t * .22; nqT.hide = false;
        const more = labelsOn(); if (more !== all) { all = more; document.body.classList.toggle('en-all', more); for (const q of pist) { q.tg.el.querySelector('b').textContent = more ? q.c.t : q.c.name; q.tg.w = null; } }      // all 15 at once: the short names
        for (const q of pist) q.tg.hide = !(more || q.tg.key);
      },
    }, { redraw: ctx.redraw, dist: 330, hw: R0 + TALL + 10, hh: R0 + TALL + 10 });
  },
};
boot(hub);
