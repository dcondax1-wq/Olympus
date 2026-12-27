/* Data hub "Expiry tower" (wave 12-26, lane d-expiry). A spiral staircase of time: one plate = one NQ session since 2021, one turn = one month,
 * the third Friday always half way round, month end always at the seam. How far a plate sticks out IS the size of that day against a normal one
 * (the thin spiral line). Pick a kind of day and its plates light up one above the other: a real effect would be a ridge on the tower. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=10';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=4';

const TAU = Math.PI * 2, r0 = Math.round;
const NAME = { opex: 'Expiry Friday', quad: 'Quarter expiry', vixexp: 'VIX settlement', monthend: 'Month end', quarterend: 'Quarter end', first: 'First of month', prehol: 'Before a holiday', posthol: 'After a holiday', opexweek: 'Expiry week', after: 'Week after' };
const LONG = { opex: 'Monthly expiry Fridays', quad: 'Quarterly expiry Fridays', vixexp: 'VIX settlement days', monthend: 'Last days of a month', quarterend: 'Last days of a quarter', first: 'First days of a month', prehol: 'Days before a holiday', posthol: 'Days after a holiday', opexweek: 'Expiry weeks', after: 'Weeks after expiry' };
const sg = (x, d) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(d);
const pc = (p) => (p < 0.01 ? 'less than once' : r0(100 * p) === 1 ? 'once' : r0(100 * p) + ' times') + ' in 100';
export const verdict = (k) => { const v = [k.way.v2, k.size.v2]; return v.includes('real') ? 'Held up' : v.includes('once') ? 'Did not repeat' : v.includes('maybe') ? 'Not proven' : 'Luck'; };
const S = { i: -1, paint: null };

/** one plain sentence for a kind of day */
export function sentence(D, n) {
  const k = D.kinds[n], u = k.unit === 'week' ? 'weeks' : 'days', z = r0((k.size.v / k.size.base - 1) * 100);
  let t = LONG[n] + ' closed up ' + k.up + ' times in 100, ordinary ' + u + ' ' + k.up_base + '. ';
  t += Math.abs(z) < 4 ? 'Same size as any other.' : r0(Math.abs(z)) + '% ' + (z > 0 ? 'bigger' : 'smaller') + ' than usual.';
  const v = verdict(k);
  return t + (v === 'Held up' ? ' Beyond luck.' : v === 'Did not repeat' ? ' Looked real, then failed on ' + D.older[n].n + ' earlier ones.' : v === 'Not proven' ? ' Close, but not proven.' : ' That is luck.');
}
function sheet(D) {
  const O = D.order, list = document.getElementById('list'), held = O.filter((n) => verdict(D.kinds[n]) === 'Held up').length;
  const say = () => {
    if (S.i < 0) {
      put('big', held + ' of ' + O.length); put('asof', 'calendar days that held up');
      oneLine(held ? held + ' of the ' + O.length + ' calendar days move NQ beyond luck.' : 'No calendar day moves NQ in a way that held up: not expiry, not month end, not holidays.');
      put('s1', H.int(D.sessions)); put('s1K', 'sessions on the tower'); put('s2', D.all.up + '%'); put('s2K', 'of all days closed up'); put('s3', '$' + H.int(D.all.range_pts * 2)); put('s3K', 'a normal day now, high to low, one micro');
    } else {
      const n = O[S.i], k = D.kinds[n];
      put('big', sg(k.way.v, 2) + '%'); put('asof', 'average, ' + k.n + ' ' + k.unit + 's'); oneLine(sentence(D, n));
      put('s1', sg(k.way.base, 2) + '%'); put('s1K', 'an ordinary ' + k.unit + ' of the same year'); put('s2', sg(k.half[0].way[0], 2) + ' / ' + sg(k.half[1].way[0], 2)); put('s2K', 'older half / newer half, %'); put('s3', k.size.v.toFixed(2) + '×'); put('s3K', 'the size of a normal day, usual ' + k.size.base.toFixed(2));
    }
    [...list.children].forEach((b, i) => b.setAttribute('aria-pressed', String(i === S.i))); if (S.paint) S.paint();
  };
  O.forEach((n, i) => {
    const k = D.kinds[n], b = document.createElement('button'); b.type = 'button';
    b.innerHTML = '<span class="dx-n">' + NAME[n] + '<small>up ' + k.up + ' in 100, usual ' + k.up_base + '</small></span><span class="dx-bar"><i style="width:' + k.up + '%"></i><u style="left:' + k.up_base + '%"></u></span><span class="dx-v">' + verdict(k) + '<br>' + k.n + ' ' + k.unit + 's</span>';
    b.addEventListener('click', () => { S.i = S.i === i ? -1 : i; sc.value(S.i + 1); say(); }); list.appendChild(b);
  });
  const nx = document.getElementById('next'), today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date());
  O.filter((n) => D.next[n] >= today && D.kinds[n].unit === 'day').sort((a, b) => D.next[a].localeCompare(D.next[b])).slice(0, 6).forEach((n) => { const d = document.createElement('div'); d.innerHTML = '<span>' + NAME[n] + '</span><b>' + H.md(D.next[n]) + '</b>'; nx.appendChild(d); });
  if (!nx.children.length) nx.closest('section').hidden = true;
  const sc = scrub({ label: 'Light up', n: O.length + 1, value: 0, fmt: (i) => (i ? NAME[O[i - 1]] : 'All days'), on: (i) => { S.i = i - 1; say(); } });
  const p = document.querySelector('.hub-scrub-b'); if (p) p.remove(); say();
}

const HUB = {
  id: 'expiry', still: 9, bloom: { strength: 0.4, radius: 0.5, threshold: 0.6 }, oneK: 'Found',
  orbit: { yaw: 0, pitch: 0.24, dist: 150, minPitch: -0.5, maxPitch: 1.35, minDist: 30, maxDist: 230, drift: 0.16 },
  data: () => json('../../nq/hubs/expiry.json').catch(() => { document.body.classList.add('dx-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),
  text(D) {
    const v = D.kinds.vixexp, o = D.older, w = v.way;
    put('span', H.md(D.from) + ', ' + D.from.slice(0, 4) + ' to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4));
    put('fool', 'VIX settlement days closed at ' + sg(w.v, 2) + '% on average, other days like them at ' + sg(w.base, 2) + '%. Luck does that ' + pc(w.p) + '. So we asked ' + o.vixexp.n + ' older ones, ' + o.from.slice(0, 4) + ' to ' + o.to.slice(0, 4) + ', on the Nasdaq Composite: ' + sg(o.vixexp.way.v, 2) + '% against ' + sg(o.vixexp.way.base, 2) + '%, up ' + o.vixexp.up + ' times in 100. ' + (w.v2 === 'real' ? 'It was there too.' : 'Nothing there. A rule that works in only one stretch is not a rule.'));
    put('means', 'Expiry Friday, month end and the day before a holiday are ordinary days for direction. No reason to skip them, no reason to trade them. The nearest thing to a pattern is size: days before a holiday run ' + r0((1 - D.kinds.prehol.size.v / D.kinds.prehol.size.base) * 100) + '% smaller, so a far target is reached less often. Even that is not proven with ' + D.kinds.prehol.n + ' of them.');
    put('src', D.source + ', to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4) + '. Luck: each date swapped ' + H.int(D.shuffles) + ' times for a random ordinary one of the same year and weekday. ' + D.tests + ' questions at once, so one has to pass a ' + D.tests + ' times harder bar. Older days: ' + o.source + '.');
    sheet(D);
  },
  build(ctx, D) {
    const { lite, tag } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, 1, 700), root = new THREE.Group(); scene.add(root);
    const T = D.tower, N = T.length, M = T[N - 1][0] + 1, PIT = 1.02, R0 = 6, K = 4.2, hy = (m, u) => (m + u - M / 2) * PIT;
    const ang = (u) => -TAU * u - Math.PI / 2 + Math.PI, UP = new THREE.Color(0x2FD6A0), DN = new THREE.Color(0xFF4F74), ACC = new THREE.Color(0x8FB4FF);
    const box = new THREE.BoxGeometry(1, 1, 1, 3, 1, 1), g = new THREE.InstancedBufferGeometry(); g.index = box.index; g.setAttribute('position', box.attributes.position); g.setAttribute('normal', box.attributes.normal);
    const pos = new Float32Array(N * 4), col = new Float32Array(N * 3), lit = new Float32Array(N), goal = new Float32Array(N);
    T.forEach((s, i) => { pos.set([ang(s[1]), hy(s[0], s[1]), Math.min(2.6, s[2]) * K, i / N], 4 * i); const c = s[3] >= 0 ? UP : DN; col.set([c.r, c.g, c.b], 3 * i); });
    g.setAttribute('aP', new THREE.InstancedBufferAttribute(pos, 4)); g.setAttribute('aC', new THREE.InstancedBufferAttribute(col, 3)); const aL = new THREE.InstancedBufferAttribute(lit, 1); aL.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aL', aL); g.instanceCount = N;
    const m = new THREE.ShaderMaterial({ uniforms: { uG: { value: 1 }, uSel: { value: 0 } },
      vertexShader: `attribute vec4 aP; attribute vec3 aC; attribute float aL; uniform float uG; varying vec3 vW; varying vec3 vN; varying vec3 vC; varying float vL; varying vec2 vE;
        void main(){ float k = smoothstep(aP.w * .8, aP.w * .8 + .2, uG), a = aP.x - position.x * .245, y = position.z + .5, r = ${R0.toFixed(1)} + y * aP.z * k; vec2 d = vec2(cos(a), sin(a));
          vec3 p = vec3(d.x * r, aP.y + position.y * .34, -d.y * r); vec3 q = vec3(d.x * normal.z + d.y * normal.x, normal.y, -d.y * normal.z + d.x * normal.x);
          vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * q); vC = aC; vL = aL; vE = vec2((1. - y) * aP.z, .5 - abs(position.x)); gl_Position = projectionMatrix * viewMatrix * w; if (k < .001) gl_Position = vec4(2., 2., 2., 1.); }`,
      fragmentShader: GLSL + `uniform float uSel; varying vec3 vW; varying vec3 vN; varying vec3 vC; varying float vL; varying vec2 vE;
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); if (dot(n, V) < 0.) n = -n; float nv = max(dot(n, V), 0.), on = mix(1., vL, uSel); vec3 b = mix(vec3(.10, .13, .20), vC * vC, .12 + .88 * on);
          vec3 F = mix(vec3(.05), b, .5) + .6 * pow(1. - nv, 5.); vec3 c = studio(reflect(-V, n), mix(vec3(1.), vC, .3), .3) * F * (.16 + .16 * on) + b * (.10 + .42 * max(dot(n, vec3(-.55, .72, .42)), 0.) + .16 * max(n.y, 0.)) * (.35 + .45 * on);
          float tip = smoothstep(.55, .0, vE.x); c += vC * vC * tip * (.06 + .16 * on) * (1. - .75 * uSel * (1. - vL)); c += vC * vC * vL * uSel * (.42 + .35 * tip); gl_FragColor = vec4(film(c), 1.); }`, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; root.add(mesh);
    /* the normal day: one thin line up the whole tower */
    const h = [], st = lite ? 40 : 72; for (let i = 0; i <= M * st; i++) { const u = i / st, a = ang(u % 1); h.push(Math.cos(a) * (R0 + K), hy(0, u), -Math.sin(a) * (R0 + K)); }
    const nl = lines(segs(h), new THREE.Color(0xDDE8FF), 1.1, { a: 0.34 }); root.add(nl.mesh);
    const core = new THREE.Mesh(new THREE.CylinderGeometry(R0 * 0.985, R0 * 0.985, M * PIT + 0.6, 64, 1), new THREE.ShaderMaterial({ vertexShader: 'varying vec3 vN; varying vec3 vW; void main(){ vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + 'varying vec3 vN; varying vec3 vW; void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); gl_FragColor = vec4(film(studio(reflect(-V, n), vec3(.6,.75,1.), .18) * (.05 + .5 * pow(1. - max(dot(n, V), 0.), 5.))), 1.); }' })); root.add(core);
    const tags = [], add = (html, c, m0, u, r, key) => { const a = ang(u), q = { el: tag(html, c), l: new THREE.Vector3(Math.cos(a) * r, hy(m0, u), -Math.sin(a) * r), p: new THREE.Vector3(), key }; tags.push(q); return q; };
    const y0 = +D.from.slice(0, 4), m0 = +D.from.slice(5, 7) - 1;
    for (let y = y0 + 1; y <= +D.asof_et.slice(0, 4); y++) add(String(y), '#DDE8FF', (y - y0) * 12 - m0, 0.02, R0 + K * 1.9, true).yr = true;
    let turn = 0, to = 0;
    S.paint = () => {
      const bit = S.i < 0 ? 0 : 1 << S.i; let sx = 0, sy = 0;
      T.forEach((s, i) => { const on = bit && (s[4] & bit) ? 1 : 0; goal[i] = on; if (on) { const a = ang(s[1]); sx += Math.cos(a); sy += -Math.sin(a); } });
      to = bit ? Math.atan2(-sx, sy) + 0.95 : 0; to = turn + Math.atan2(Math.sin(to - turn), Math.cos(to - turn)); if (ctx.still) { lit.set(goal); aL.needsUpdate = true; turn = to; m.uniforms.uSel.value = bit ? 1 : 0; if (S.up) ctx.redraw(); }
    };
    const fresh = !ctx.still && !(window.OlyOnce && !window.OlyOnce.first('hub-expiry-rise')), calm = matchMedia('(prefers-reduced-motion: reduce)').matches; S.paint();
    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, 0, 0), tags,
      picks: () => T.map((s, i) => ({ p: null, i, s })).filter((x) => S.i < 0 || (x.s[4] >> S.i) & 1).map(({ i, s }) => {
        const d = s[5], kk = D.order.filter((n, j) => (s[4] >> j) & 1), r = R0 + pos[4 * i + 2]; const l = new THREE.Vector3(Math.cos(pos[4 * i]) * r, pos[4 * i + 1], -Math.sin(pos[4 * i]) * r);
        return { at: () => l.clone().applyMatrix4(root.matrixWorld), kick: 'One session', title: H.MON[+d.slice(2, 4) - 1] + ' ' + +d.slice(4) + ', 20' + d.slice(0, 2), rows: [['Close to close', sg(s[3], 1) + '%'], ['Size', s[2].toFixed(2) + ' of a normal day'], ['Calendar', kk.map((n) => NAME[n]).join(', ') || 'Ordinary day']], color: s[3] >= 0 ? '#4FE0B0' : '#FF6A88' };
      }).filter((x) => x.at().z > 0),
      update(t, dt) {
        m.uniforms.uG.value = fresh && !calm ? H.ease(t / 2.2) * 1.0 : 1; nl.opacity = 0.34 * (fresh && !calm ? H.smooth(1.2, 2.4, t) : 1);
        const k = calm ? 1 : 1 - Math.exp(-(dt || 0) * 5); if (dt) { turn += (to - turn) * k; m.uniforms.uSel.value += ((S.i < 0 ? 0 : 1) - m.uniforms.uSel.value) * k; let mv = false; for (let i = 0; i < N; i++) { const d = goal[i] - lit[i]; if (d) { lit[i] = Math.abs(d) < 0.01 ? goal[i] : lit[i] + d * k; mv = true; } } if (mv) aL.needsUpdate = true; }
        root.rotation.y = turn; root.updateMatrixWorld(); for (const q of tags) { q.p.copy(q.l).applyMatrix4(root.matrixWorld); if (q.yr) { q.p.set(0, q.l.y, 0).addScaledVector(new THREE.Vector3(1, 0, 0).applyQuaternion(cam.quaternion), R0 + K * 2.1); } }
      },
      dispose() { box.dispose(); },
    };
    S.up = true; return filmed(B, { hw: 17, hh: M * PIT / 2 + 4, dist: 150, redraw: ctx.redraw });
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
