/* Data hub "Expiry record" (wave 12-26, lane d-expiry; picture rebuilt night-1228, looks-a). A black vinyl on a steel deck: the groove is every NQ session since
 * 2021, oldest at the rim, newest at the label, one turn = one month, the third Friday always half way round, month end always at the seam. How high a stretch of
 * groove stands IS the size of that day against a normal one (the fine line cut in its wall). Pick a kind of day and its stretches light up: a real effect would be
 * one straight, tall, single-coloured line from the rim to the label. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=10';
import { studio, Grade, backdrop } from './film.js?v=1';
import { turn, sun, hook, poster, RoundedBox } from './look_kit.js?v=2';

const TAU = Math.PI * 2, r0 = Math.round;
const NAME = { opex: 'Expiry Friday', quad: 'Quarter expiry', vixexp: 'VIX settlement', monthend: 'Month end', quarterend: 'Quarter end', first: 'First of month', prehol: 'Before a holiday', posthol: 'After a holiday', opexweek: 'Expiry week', after: 'Week after' };
const LONG = { opex: 'Monthly expiry Fridays', quad: 'Quarterly expiry Fridays', vixexp: 'VIX settlement days', monthend: 'Last days of a month', quarterend: 'Last days of a quarter', first: 'First days of a month', prehol: 'Days before a holiday', posthol: 'Days after a holiday', opexweek: 'Expiry weeks', after: 'Weeks after expiry' };
const sg = (x, d) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(d);
const pc = (p) => (p < 0.01 ? 'less than once' : r0(100 * p) === 1 ? 'once' : r0(100 * p) + ' times') + ' in 100';
export const verdict = (k) => { const v = [k.way.v2, k.size.v2]; return v.includes('real') ? 'Held up' : v.includes('once') ? 'Did not repeat' : v.includes('maybe') ? 'Not proven' : 'Luck'; };
const S = { i: -1, paint: null }, phone0 = typeof innerWidth !== 'undefined' && innerWidth < 900;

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
      put('s1', H.int(D.sessions)); put('s1K', 'sessions on the record'); put('s2', D.all.up + '%'); put('s2K', 'of all days closed up'); put('s3', '$' + H.int(D.all.range_pts * 2)); put('s3K', 'a normal day now, high to low, one micro');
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
  id: 'expiry', still: 9, clear: 0x010203, bloom: { strength: 0.32, radius: 0.5, threshold: 0.8 }, oneK: 'Found',
  orbit: { yaw: 0.12, pitch: phone0 ? 0.92 : 0.7, dist: 46, minPitch: 0.12, maxPitch: 1.45, drift: 0.05 },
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
    const { lite, tag, still } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, 1, 400), root = new THREE.Group(), phone = innerWidth < 900; scene.add(root);
    backdrop(scene, 0x05080e, 0x000000); scene.environment = studio(ctx.renderer, { keyK: 7, rim: 0xc4dcff, rimK: 13, fill: 0x5f7fb0, fillK: 1.1, room: 0x04060a });
    const key = sun(ctx.renderer, scene, { from: [-13, 13, -9], size: 15, k: 2.1, map: lite ? 1024 : 2048, soft: 2.5, nb: 0.02, bias: -0.0005 });
    const steel = (c, rough, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: 1, ...o }), mesh = (g, m, into = scene) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = true; into.add(x); return x; };
    const T = D.tower, N = T.length, M = T[N - 1][0] + 1, OUT = 9.75, IN = 3.55, PIT = (OUT - IN) / M, K = 0.4, rad = (m, u) => OUT - (m + u) * PIT, ang = (u) => -TAU * u - Math.PI / 2 + Math.PI, hOf = (i) => Math.max(0.05, Math.min(2.6, T[i][2]) * K);

    /* the groove: one stretch per session, baked into one mesh; which ones are lit lives in a small texture */
    const TW = 64, TH = Math.ceil(N / TW), lit = new Float32Array(TW * TH), goal = new Float32Array(TW * TH), tex = new THREE.DataTexture(lit, TW, TH, THREE.RedFormat, THREE.FloatType); tex.needsUpdate = true;
    const P = [], Nn = [], A = [], I = [], seg = lite ? 5 : 8, half = [];
    for (let i = 0; i < N; i++) { const u = T[i][1], pv = i && T[i - 1][0] === T[i][0] ? u - T[i - 1][1] : 1, nx = i < N - 1 && T[i + 1][0] === T[i][0] ? T[i + 1][1] - u : 1; half.push(Math.min(0.026, pv / 2, nx / 2)); }
    for (let i = 0; i < N; i++) {
      const [m, u] = T[i], h = hOf(i), w0 = PIT * 0.47, w1 = PIT * 0.2, up = T[i][3] >= 0 ? 1 : -1, prof = [[w0, 0, 1, .22], [w1, h, 1, .22], [w1, h, 0, 1], [-w1, h, 0, 1], [-w1, h, -1, .22], [-w0, 0, -1, .22]], base = P.length / 3, h2 = half[i] * 0.94;
      for (let k = 0; k <= seg; k++) { const v = u + (k / seg * 2 - 1) * h2, a = ang(v), c = Math.cos(a), s = -Math.sin(a), r = rad(m, v); for (const [dr, y, nr, ny] of prof) { P.push(c * (r + dr), y, s * (r + dr)); Nn.push(c * nr, ny, s * nr); A.push(i, up, y / h, h); } }
      for (let k = 0; k < seg; k++) for (const q of [0, 2, 4]) { const x = base + k * 6 + q; I.push(x, x + 1, x + 6, x + 1, x + 7, x + 6); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Nn, 3)); g.setAttribute('aD', new THREE.Float32BufferAttribute(A, 4)); g.setIndex(I);
    const U = { uLit: { value: tex }, uSel: { value: 0 }, uUp: { value: new THREE.Color(0x00d07c) }, uDn: { value: new THREE.Color(0xff1f4a) } };
    const vinyl = hook(new THREE.MeshStandardMaterial({ color: 0x0d0f13, roughness: .26, metalness: .5, side: THREE.DoubleSide }), { u: U, vHead: `attribute vec4 aD; varying vec4 vD; varying float vL; uniform sampler2D uLit;`, vMain: `vD = aD; vL = texture2D(uLit, vec2((mod(aD.x, ${TW}.) + .5) / ${TW}., (floor(aD.x / ${TW}.) + .5) / ${TH}.)).r;`,
      fHead: 'varying vec4 vD; varying float vL; uniform float uSel; uniform vec3 uUp; uniform vec3 uDn;',
      fColor: `float y = vD.z * vD.w, nl = 1. - smoothstep(.012, .026, abs(y - ${K.toFixed(2)})); float on = mix(1., vL, uSel); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.4,.48,.6), nl * .35 * mix(1., .25 + vL, uSel));`,
      fGlow: 'vec3 tn = vD.y > 0. ? uUp : uDn; float tip = smoothstep(vD.w - .05, vD.w - .012, vD.z * vD.w), rest = (1. - uSel) * tip * .36; totalEmissiveRadiance += tn * tn * (rest + uSel * (vL * (.16 + .3 * vD.z + .75 * tip) + .035 * tip));' });
    const rec = mesh(g, vinyl, root); rec.position.y = 0.06;
    /* the disc under it, the paper label, the spindle, the platter with its strobe dots */
    mesh(turn([[0, -0.16], [OUT + 0.35, -0.16], [OUT + 0.42, -0.06], [OUT + 0.42, 0.02], [OUT + 0.3, 0.07], [0, 0.07]], lite ? 96 : 180, 0, TAU, { open: true }), new THREE.MeshStandardMaterial({ color: 0x0b0d11, roughness: .24, metalness: .4 }), root);
    const cv = document.createElement('canvas'); cv.width = cv.height = 512; { const c = cv.getContext('2d'); c.fillStyle = '#020c3a'; c.fillRect(0, 0, 512, 512); c.translate(256, 256); c.strokeStyle = 'rgba(120,150,235,.8)'; c.lineWidth = 4; c.beginPath(); c.arc(0, 0, 238, 0, TAU); c.stroke(); c.lineWidth = 2; c.beginPath(); c.arc(0, 0, 92, 0, TAU); c.stroke(); c.fillStyle = '#C9D8FF'; c.textAlign = 'center'; c.font = '700 74px Inter, Arial, sans-serif'; c.fillText('NQ', 0, -122); c.font = '600 34px Inter, Arial, sans-serif'; c.fillText(D.from.slice(0, 4) + ' to ' + D.asof_et.slice(0, 4), 0, 146); c.font = '500 25px Inter, Arial, sans-serif'; c.fillText('one turn, one month', 0, 188); }
    const lt = new THREE.CanvasTexture(cv); lt.anisotropy = 4; mesh(new THREE.CircleGeometry(3.05, 72).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: lt, roughness: .62 }), root).position.y = 0.085;
    mesh(turn([[0.24, 0], [0.24, 0.5], [0.17, 0.66], [0, 0.7]], 28, 0, TAU, { open: true }), steel(0xdbe5ee, .16)).position.y = 0.08;
    const plat = mesh(turn([[OUT - 0.4, -0.95], [OUT + 0.75, -0.95], [OUT + 0.85, -0.85], [OUT + 0.85, -0.28], [OUT + 0.75, -0.18], [OUT - 0.4, -0.18]], lite ? 96 : 180), steel(0x7f8b98, .36), root); void plat;
    { const n = 132, o = new THREE.Object3D(), d = new THREE.InstancedMesh(new RoundedBox(0.2, 0.2, 0.08, 0.03, 2), steel(0x8d98a4, .55, { envMapIntensity: .6 }), n); for (let i = 0; i < n; i++) { const a = i / n * TAU; o.position.set(Math.sin(a) * (OUT + 0.86), -0.56, Math.cos(a) * (OUT + 0.86)); o.rotation.y = a; o.updateMatrix(); d.setMatrixAt(i, o.matrix); } root.add(d); }
    mesh(new RoundedBox(27, 1.7, 25.4, 0.5), new THREE.MeshStandardMaterial({ color: 0x030406, roughness: .22, metalness: .2, envMapIntensity: .55 })).position.set(1.4, -1.95, -0.2);
    /* the arm: the needle rides the newest groove, so it lifts with the days that pass under it */
    const pv = new THREE.Vector3(11.6, 1.15, -8.6), na = -0.72, nr0 = rad(M - 1, 0.6), tip = new THREE.Vector3(Math.cos(na) * nr0, 0.5, Math.sin(na) * nr0), arm = new THREE.Group(), L = Math.hypot(tip.x - pv.x, tip.z - pv.z); arm.position.copy(pv); arm.rotation.order = 'YXZ'; arm.rotation.y = Math.atan2(tip.x - pv.x, tip.z - pv.z); scene.add(arm);
    { const c = new THREE.CatmullRomCurve3([new THREE.Vector3(0, 0, -2.6), new THREE.Vector3(0, 0, 0), new THREE.Vector3(0.5, 0, L * 0.35), new THREE.Vector3(0.62, 0, L * 0.62), new THREE.Vector3(0.1, -0.02, L - 1.3), new THREE.Vector3(0, -0.05, L - 0.9)]); mesh(new THREE.TubeGeometry(c, 60, 0.13, 14), steel(0xd6e0ea, .15), arm); }
    mesh(new RoundedBox(0.62, 0.34, 1.5, 0.09), steel(0x2a3038, .3), arm).position.set(0, -0.08, L - 0.3); mesh(new THREE.ConeGeometry(0.07, 0.42, 12).rotateX(Math.PI), steel(0xe8f0f8, .15), arm).position.set(0, -0.42, L);
    mesh(turn([[0, -0.75], [0.78, -0.75], [0.86, -0.66], [0.86, 0.66], [0.78, 0.75], [0, 0.75]], 40, 0, TAU, { open: true }).rotateX(Math.PI / 2), steel(0x9ba7b4, .22), arm).position.z = -3;
    mesh(turn([[0, -2.2], [1.7, -2.2], [1.75, -2.1], [1.75, -1.75], [1.6, -1.6], [0.7, -1.6], [0.62, -1.5], [0.62, 0.32], [0.5, 0.42], [0, 0.42]], 48, 0, TAU, { open: true }), steel(0x8a96a3, .22)).position.copy(pv);

    /* labels: the two landmarks ride on the rim, the years stand along one radius */
    const tags = [], rim = (html, u) => { const a = ang(u), q = { el: tag(html, '#EAF1FF'), l: new THREE.Vector3(Math.cos(a) * (OUT + 0.3), 0.3, -Math.sin(a) * (OUT + 0.3)), p: new THREE.Vector3() }; tags.push(q); };
    rim('Expiry Friday', 0.5); rim('Month end', 0.005);
    const y0 = +D.from.slice(0, 4), m0 = +D.from.slice(5, 7) - 1; for (let y = y0 + 1; y <= +D.asof_et.slice(0, 4); y++) if (!phone || (y - y0) % 2) tags.push({ el: tag('<i>' + y + '</i>', '#DDE8FF'), r: rad((y - y0) * 12 - m0, 0), p: new THREE.Vector3() });
    let turnA = 0.5, to = null; const lead = -0.32;
    S.paint = () => {
      const bit = S.i < 0 ? 0 : 1 << S.i; let sx = 0, sz = 0;
      T.forEach((s, i) => { const on = bit && (s[4] & bit) ? 1 : 0; goal[i] = on; if (on) { const a = ang(s[1]); sx += Math.cos(a); sz += -Math.sin(a); } });
      if (bit) { to = lead - Math.atan2(sx, sz); to = turnA + Math.atan2(Math.sin(to - turnA), Math.cos(to - turnA)); } else to = null;
      if (still) { lit.set(goal); tex.needsUpdate = true; if (to != null) turnA = to; U.uSel.value = bit ? 1 : 0; if (S.up) ctx.redraw(); }
    };
    let calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
    const fresh = !still && !calm && !(window.OlyOnce && !window.OlyOnce.first('hub-expiry-rise')); S.paint();
    const days = T.map((s, i) => { const d = s[5], kk = D.order.filter((n, j) => (s[4] >> j) & 1), a = ang(s[1]), r = rad(s[0], s[1]), l = new THREE.Vector3(Math.cos(a) * r, 0.06 + hOf(i), -Math.sin(a) * r);
      return { bits: s[4], at: () => l.clone().applyMatrix4(root.matrixWorld), kick: 'One session', title: H.MON[+d.slice(2, 4) - 1] + ' ' + +d.slice(4) + ', 20' + d.slice(0, 2), rows: [['Close to close', sg(s[3], 1) + '%'], ['Size', s[2].toFixed(2) + ' of a normal day'], ['Calendar', kk.map((n) => NAME[n]).join(', ') || 'Ordinary day']], color: s[3] >= 0 ? '#2FE0A0' : '#FF5A7C',
        note: (s[2] >= 1.3 ? 'A big day' : s[2] <= 0.7 ? 'A quiet day' : 'A normal-sized day') + (s[3] > 0 ? ' that closed higher.' : s[3] < 0 ? ' that closed lower.' : ' that closed flat.') }; });
    let nl2 = 0.4, last = 9, v = 0; const right = new THREE.Vector3();
    S.up = true;
    return {
      scene, camera: cam, target: new THREE.Vector3(phone ? 0 : 0.6, 0.1, phone ? -0.2 : 0).add(new THREE.Vector3(0, poster(-2), 0)), tags, picks: () => (S.i < 0 ? days : days.filter((x) => (x.bits >> S.i) & 1)), frame: { w: phone ? 10.3 : 12.4, h: phone ? 7.6 : 8.4 }, passes: [new Grade({ exposure: 1.2 })],
      update(t, dt, c) {
        const k = calm ? 1 : 1 - Math.exp(-(dt || 0) * 4.5), up = fresh ? H.ease(H.clamp(t / 1.1, 0, 1)) : 1; rec.scale.y = Math.max(0.02, up);
        if (dt) {
          if (to == null) { v += ((calm ? 0 : 0.11 + (fresh && t < 1.2 ? 1.2 * (1 - t / 1.2) : 0)) - v) * (1 - Math.exp(-dt * 3)); turnA += v * dt; } else { v = 0; turnA += (to - turnA) * k; }
          U.uSel.value += ((S.i < 0 ? 0 : 1) - U.uSel.value) * k; let mv = false; for (let i = 0; i < N; i++) { const d = goal[i] - lit[i]; if (d) { lit[i] = Math.abs(d) < 0.01 ? goal[i] : lit[i] + d * k; mv = true; } } if (mv) tex.needsUpdate = true;
        }
        root.rotation.y = turnA; root.updateMatrixWorld();
        /* what is under the needle: the day whose angle has come round to it */
        const u = ((((-(-na + turnA) - Math.PI / 2 + Math.PI) / TAU) % 1) + 1) % 1; let hb = 0; for (let i = N - 42; i < N; i++) if (T[i][0] === M - 2 && Math.abs(T[i][1] - u) < 0.028) hb = hOf(i); nl2 += ((hb || 0.1) - nl2) * (dt ? 1 - Math.exp(-dt * 7) : 1); arm.rotation.x = Math.asin(H.clamp((pv.y - (nl2 * up + 0.72 + (fresh ? 1.4 * (1 - H.smooth(0.4, 1.1, t)) : 0))) / L, -1, 1));
        if (Math.abs(turnA - last) > 0.006 || t < 1.4) { last = turnA; key.call(); }
        const q = (c || cam).position, az = Math.atan2(q.x, q.z); right.set(-Math.cos(az), 0, Math.sin(az)); for (const g2 of tags) { if (g2.l) { g2.p.copy(g2.l).applyMatrix4(root.matrixWorld); g2.hide = t < 1 || g2.p.x * Math.sin(az) + g2.p.z * Math.cos(az) < -2; } else { g2.p.copy(right).multiplyScalar(g2.r).setY(0.5); g2.hide = t < 1; } }
      },
    };
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
