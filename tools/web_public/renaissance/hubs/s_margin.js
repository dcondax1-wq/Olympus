/* Data hub "Borrowed money" (wave 12-26, lane d-leverage). One iceberg: height of the tip = spare cash at the brokers, depth under the water =
 * what investors borrowed (FINRA margin statistics, nq/hubs/margin.json), one linear scale. The slider walks from 1997 to now and the ice grows
 * and melts; rings mark how deep borrowing went at the three records before a bust and at the latest one. Red inside = grew 30% or more in a year. */
import { boot, json, put, scrub, H, THREE } from './hubs.js?v=10';
import { GLSL, lines, segs, filmed, px } from './filmkit.js?v=4';
import { $, mon, sg, addM, noFile, bars } from './levkit.js?v=1';

const U = 19, HOT = 30;                                       // 1 trillion dollars = 19 units of ice
const T = (b) => (b >= 1000 ? (b / 1000).toFixed(2) + ' trillion' : Math.round(b) + ' billion');
const S = { i: 0, go: null, paint: null };
const at = (D, m) => (+m.slice(0, 4) - +D.from.slice(0, 4)) * 12 + (+m.slice(5, 7) - +D.from.slice(5, 7));

/* did a run of 30% or more end within the last 12 months (or is it still on)? Then its 'next year' is running now */
const fresh = (D) => at(D, D.now.m) - at(D, D.hot[1]) < 12;

const HUB = {
  id: 'margin', still: 6, clear: 0x02070C, bloom: { strength: 0.42, radius: 0.7, threshold: 0.62 }, oneK: 'Now',
  orbit: { yaw: 0.5, pitch: 0.13, dist: 78, minPitch: -0.25, maxPitch: 0.7, minDist: 34, maxDist: 130, drift: 0.1 },
  data: () => json('../../nq/hubs/margin.json').catch(noFile),

  one: (D) => 'Investors owe their brokers ' + T(D.now.debt) + ' dollars, ' + (D.now.below > 0.5 ? D.now.below.toFixed(0) + '% under the ' + mon(D.record.m) + ' record' : 'a new record')
    + '. ' + (fresh(D) ? 'It grew 30% or more a year until ' + mon(D.hot[1]) + '. In the past, the year after that' : 'It grew ' + D.now.yoy.toFixed(0) + '% in a year. In the past, the year after 30% or more') + ' averaged ' + sg(D.followed.rows[3].mean) + '% for the Nasdaq.',
  text(D) {
    const F = D.followed, r = F.rows[3], N = D.debt.length, big = D.busts;
    S.i = N - 1;
    put('span', 'FINRA, month end, ' + D.from.slice(0, 4) + ' to ' + mon(D.now.m)); put('yoy', sg(D.now.yoy, 0) + '%'); put('below', D.now.below.toFixed(0) + '%'); put('belowK', 'below the ' + mon(D.record.m) + ' record'); put('per', D.per_cash.now.toFixed(1) + ' dollars');
    put('warn', 'A little. In a normal year the Nasdaq made ' + sg(F.all.mean) + '% on average. In the year after borrowing had grown 30% or more it made ' + sg(r.mean) + '%, and only ' + r.up + ' of 100 were up. Borrowing is growing ' + D.now.yoy.toFixed(0) + '% now' + (D.bucket < 3 ? ', but it was over that line ' + (D.hot[2] > 1 ? 'for ' + D.hot[2] + ' months until ' : 'in ') + mon(D.hot[1]) + (fresh(D) ? ', so that next year is running now.' : '.') : ', over that line since ' + mon(D.hot[0]) + '.'));
    bars($('after'), F, ['Borrowing fell', 'Grew 0 to 15%', 'Grew 15 to 30%', 'Grew 30% or more'], D.bucket);
    put('warnN', 'Average Nasdaq move over the next 12 months, ' + F.all.n + ' months from ' + mon(F.from) + '. The upright line is any month. Neighboring months share the same year, so the ' + r.n + ' months of 30% or more are only ' + r.spells
      + ' separate times. Luck gives a next year this weak about ' + Math.round(100 * F.luck_top) + ' times in 100, but the 30% line was drawn after seeing the data, and over all months the link is no better than luck (' + Math.round(100 * F.luck) + ' in 100). A lead, not a rule.');
    put('bustLine', big.length + ' times since 1997 borrowing fell 30% or more from its record. The Nasdaq fell with it each time. Tap one to see the ice.');
    for (const b of big) {
      const e = document.createElement('button'); e.type = 'button'; e.innerHTML = '<em style="font-style:normal"></em><b></b><span></span>';
      e.children[0].textContent = mon(b.top) + ' to ' + mon(b.low); e.children[1].textContent = 'Nasdaq ' + sg(b.nasdaq) + '%'; e.children[2].textContent = 'Borrowing fell ' + b.fell + '% from ' + T(b.borrowed) + (b.back ? ', record again in ' + mon(b.back) : ', not back yet');
      e.addEventListener('click', () => { if (S.go) S.go(at(D, b.low)); const m = document.querySelector('.hub-more[aria-expanded="true"]'); if (m && innerWidth < 900) m.click(); }); $('busts').appendChild(e);
    }
    put('share', 'It is high. The loans equal ' + D.now.share + '% of all the money in the US (M2). The most ever was ' + D.share_record.v + '% in ' + mon(D.share_record.m) + '; it was ' + D.share_2000 + '% at the 2000 top and ' + D.share_2007 + '% in 2007. High is not the same as about to break: it has been a sign of size, not of timing.');
    put('means', 'Borrowed money makes falls faster: when prices drop, brokers ask for cash and holders must sell. With this much of it, expect bigger days once a fall starts. The number comes out about three weeks after the month ends, so it is background for the year, not a signal for the day.');
    put('src', 'Source: ' + D.source + '. Checked monthly. Loans and Nasdaq moved together month by month over a year: ' + D.together + ' out of 1.');
    const show = () => { put('big', (D.debt[S.i] / 1000).toFixed(2) + 'T'); put('asof', 'borrowed, ' + mon(addM(D.from, S.i))); };
    let sl = null; S.go = (i) => { S.i = H.clamp(i, 0, N - 1); if (sl) { const q = document.querySelector('.hub-scrub input'); q.value = S.i; q.dispatchEvent(new Event('input')); } else show(); };
    sl = scrub({ label: 'Walk', n: N, walk: true, fmt: (i) => mon(addM(D.from, i)), on: (i) => { S.i = i; show(); if (S.paint) S.paint(); } });
    show();
  },

  build(ctx, D) {
    const { tag, lite } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(34, 1, 0.5, 600), N = D.debt.length, rnd = H.rng(11);
    const up = { value: 1 }, dn = { value: 1 }, hot = { value: 0 }, time = { value: 0 };
    const val = (i) => ({ u: D.cash[i] / 1000 * U, d: D.debt[i] / 1000 * U, h: H.clamp(((D.yoy[i] ?? 0) - HOT + 6) / 12, 0, 1) });

    /* the berg: s in -1 (keel) .. 1 (tip) around it; the outline is fixed, its height and depth are the data */
    const A = lite ? 72 : 120, R = lite ? 90 : 150, lobe = [0, 1, 2, 3, 4].map(() => [rnd() * 6.28, rnd()]);
    const nz = (x, y, z) => { const q = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return q - Math.floor(q); };
    const vn = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = [x - i, y - j, z - k].map((t) => t * t * (3 - 2 * t)); let s = 0; for (let c = 0; c < 8; c++) { const a = c & 1, b = (c >> 1) & 1, d = c >> 2; s += nz(i + a, j + b, k + d) * (a ? f[0] : 1 - f[0]) * (b ? f[1] : 1 - f[1]) * (d ? f[2] : 1 - f[2]); } return s; };
    const wide = (s) => (s >= 0 ? Math.pow(1 - s, 0.72) * 0.86 : Math.pow(1 + s, 0.62) * (0.86 + 0.75 * Math.sin(Math.min(1, -s * 1.5) * Math.PI * 0.62)));
    const pos = [], idx = [];
    for (let j = 0; j <= R; j++) {
      const s = 1 - 2 * j / R, w = wide(s);
      for (let i = 0; i <= A; i++) {
        const a = (i % A) / A * Math.PI * 2, cx = Math.cos(a), cz = Math.sin(a), sy = s * 5;
        let r = w * (1 + 0.13 * Math.cos(2 * a + lobe[0][0] + s) + 0.09 * Math.cos(3 * a + lobe[1][0] - s * 2));
        const c1 = vn(cx * 2.1 + 9, sy * 0.9, cz * 2.1 + 9), c2 = vn(cx * 5 + 9, sy * 2.3, cz * 5 + 9), c3 = vn(cx * 11 + 19, sy * 5, cz * 11 + 9);
        r *= 0.62 + 0.52 * c1 + 0.26 * c2 + 0.09 * c3;
        pos.push(cx * r, s, cz * r);
      }
    }
    for (let j = 0; j < R; j++) for (let i = 0; i < A; i++) { const a = j * (A + 1) + i, b = a + A + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3)); g.setIndex(idx);
    { const h = g.clone(); h.scale(1, 2, 1); h.computeVertexNormals(); const q = h.attributes.normal; for (let j = 0; j <= R; j++) { const a = j * (A + 1), b = a + A; for (const k of ['X', 'Y', 'Z']) { const v = q['get' + k](a) + q['get' + k](b); q['set' + k](a, v); q['set' + k](b, v); } } g.setAttribute('normal', q); h.dispose(); }      // soft normals, no seam
    const shape = `uniform float uUp; uniform float uDn; vec3 berg(vec3 p){ float k = 3.4 + uDn * .33 + uUp * .12; return vec3(p.x * k, p.y > 0. ? p.y * uUp : p.y * uDn, p.z * k); }`;
    const ice = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, extensions: { derivatives: true }, uniforms: { uUp: up, uDn: dn, uHot: hot, uT: time },
      vertexShader: shape + 'varying vec3 vW; varying vec3 vP; varying vec3 vM; void main(){ vP = position; vec3 p = berg(position); vW = p; float k = 3.4 + uDn * .33 + uUp * .12; vM = normalize(vec3(normal.x / k, normal.y * 2. / (position.y > 0. ? uUp : uDn), normal.z / k)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }',
      fragmentShader: GLSL + `uniform float uHot; uniform float uT; uniform float uDn; varying vec3 vW; varying vec3 vP; varying vec3 vM;
        void main(){ vec3 V = normalize(cameraPosition - vW), n = normalize(cross(dFdx(vW), dFdy(vW))), m = normalize(vM); if (dot(n, V) < 0.) n = -n; if (dot(m, V) < 0.) m = -m; n = normalize(mix(m, n, .22));
          float a = atan(vW.z, vW.x), gr = fbm2(vec2(a * 5., vW.y * .55)), fine = fbm2(vec2(a * 16., vW.y * 1.9));
          n = normalize(n + (vec3(fine, gr, fine * gr) - .42) * .34);
          float nv = max(dot(n, V), 0.), fr = pow(1. - nv, 3.), y = vW.y, un = smoothstep(.12, -.12, y);
          vec3 L = normalize(vec3(-.55, .72, .42)), R = reflect(-V, n);
          /* above: snow and blue shade. below: light comes down through the water and out of the ice */
          vec3 snow = mix(vec3(.018,.050,.095), vec3(.46,.56,.64), smoothstep(-.05, .95, dot(n, L))) * (.55 + .75 * gr) + studio(R, vec3(.55,.85,1.), .35) * .10;
          float dep = max(0., -y), fall = exp(-dep * .050);
          vec3 deep = mix(vec3(.003,.030,.075), vec3(.022,.20,.29), fall);
          vec3 wet = deep * (.42 + .95 * max(dot(n, L), 0.) + .28 * (.5 + .5 * n.y)) * (.55 + .9 * gr);
          float vein = pow(1. - abs(2. * fbm2(vec2(a * 3.2 + vW.y * .11, vW.y * .30)) - .92), 14.);
          wet += vec3(.20,.72,.86) * (vein * .30 * fall + fr * (.10 + .34 * fall));
          float ca = pow(n2(vec2(a * 9. + uT * .25, y * .9 + uT * .5)) * n2(vec2(a * 7. - uT * .3, y * 1.3)), 2.) * exp(-dep * .22); wet += vec3(.55,.95,1.) * ca * .45;
          vec3 red = vec3(1.,.17,.15); wet = mix(wet, wet * vec3(1.15,.45,.45) + red * (.045 + .42 * vein + .20 * fr) * (.45 + .55 * smoothstep(0., .8, dep / uDn)), uHot * smoothstep(.02, .5, dep / uDn));
          vec3 col = mix(snow, wet, un); col += vec3(.75,.97,1.) * exp(-abs(y) * 6.) * .22;
          gl_FragColor = vec4(film(col), 1.); }` }));
    ice.frustumCulled = false; scene.add(ice);

    /* sea and night: one big ball round the scene, dark above, blue below, light shafts under the surface */
    const ball = new THREE.Mesh(new THREE.SphereGeometry(260, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { uT: time },
      vertexShader: 'varying vec3 vW; void main(){ vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + `uniform float uT; varying vec3 vW; void main(){ vec3 d = normalize(vW - cameraPosition); float a = atan(d.z, d.x);
        /* where the look leaves the water: the depth it reaches 70 units out */
        float y = cameraPosition.y + d.y * 90., b = max(0., -y); vec3 sea = mix(vec3(.0030,.030,.050), vec3(.0002,.0014,.0042), 1. - exp(-b * .040));
        float sh = pow(n2(vec2(a * 14. + d.y * 5., uT * .06)), 3.) * exp(-b * .06) * smoothstep(0., 6., b); sea += vec3(.012,.07,.09) * sh;
        vec3 sky = vec3(.0008,.0016,.0034) + vec3(.004,.014,.026) * exp(-max(0., y) * .07);
        gl_FragColor = vec4(film(mix(sky, sea, smoothstep(.25, -.25, y))), 1.); }` })); ball.renderOrder = -2; scene.add(ball);
    const sea = new THREE.Mesh(new THREE.CircleGeometry(120, 96), new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, depthWrite: false, uniforms: { uT: time },
      vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `uniform float uT; varying vec3 vW; void main(){ float r = length(vW.xz); vec3 V = normalize(cameraPosition - vW); vec2 p = vW.xz * .55; float e = .12;
        float a = fbm2(p + uT * .10), b = fbm2(p + vec2(e, 0.) + uT * .10), c = fbm2(p + vec2(0., e) + uT * .10); vec3 n = normalize(vec3((a - b) / e * .22, 1., (a - c) / e * .22));
        float f = pow(1. - abs(dot(V, n)), 3.); vec3 col = vec3(.003,.020,.032) + studio(reflect(-V, n), vec3(.45,.85,1.), .25) * f * .30;
        gl_FragColor = vec4(film(col), (.16 + .55 * f) * smoothstep(95., 25., r)); }` })); sea.rotation.x = -Math.PI / 2; sea.renderOrder = 3; scene.add(sea);

    /* specks in the water: a slow drift, the one ambient motion */
    const M = lite ? 160 : 420, sp = new Float32Array(M * 3); for (let i = 0; i < M; i++) { const a = rnd() * 6.28, r = 8 + rnd() * 32; sp.set([Math.cos(a) * r, -1 - rnd() * 44, Math.sin(a) * r], 3 * i); }
    const sg3 = new THREE.BufferGeometry(); sg3.setAttribute('position', new THREE.BufferAttribute(sp, 3));
    const dots = new THREE.Points(sg3, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: time, uD: px.DPR },
      vertexShader: 'uniform float uT; uniform float uD; varying float vA; void main(){ vec3 p = position; p.y = -1. - mod(-p.y - 1. + uT * .22, 44.); p.x += sin(uT * .13 + p.z) * .6; vA = exp(p.y * .05); vec4 m = viewMatrix * vec4(p, 1.); gl_PointSize = uD * clamp(70. / -m.z, 1., 3.2); gl_Position = projectionMatrix * m; }',
      fragmentShader: 'varying float vA; void main(){ float d = length(gl_PointCoord - .5); gl_FragColor = vec4(vec3(.45,.80,.88) * smoothstep(.5, .1, d) * vA * .5, 1.); }' })); dots.frustumCulled = false; scene.add(dots);

    /* rings: how deep borrowing went at each record */
    const tags = [], rings = [], marks = [...D.busts.map((b) => ({ m: b.top, v: b.borrowed, b })), { m: D.record.m, v: D.record.debt, rec: true }].filter((x, i, a) => a.findIndex((y) => y.m === x.m) === i);
    const kOf = (d, u) => 3.4 + d * 0.33 + u * 0.12;
    marks.forEach((x) => {
      const q = []; for (let i = 0; i < 128; i++) q.push(Math.cos(i / 128 * 6.2832), 0, Math.sin(i / 128 * 6.2832));
      const c = new THREE.Color(x.rec ? 0xDDF6FF : 0xFF7E76), l = lines(segs(q, true), c, 1.8, { a: 1, solid: true }); l.mesh.renderOrder = 4; scene.add(l.mesh);
      const t = { el: tag('<b>' + mon(x.m) + '</b>', x.rec ? '#E9FBFF' : '#FFB3AC', 'r'), p: new THREE.Vector3(), key: x.rec || x.v > 800 }; tags.push(t); rings.push({ x, l, t, y: -x.v / 1000 * U });
    });
    const tU = { el: tag('<b></b>', '#EAF7FF'), p: new THREE.Vector3(), key: true }, tD = { el: tag('<b></b>', '#8BE3F5'), p: new THREE.Vector3(), key: true }; tags.push(tU, tD);

    let live = false, to = val(N - 1); up.value = to.u; dn.value = to.d; hot.value = to.h;
    S.paint = () => {
      to = val(S.i); tU.el.querySelector('b').textContent = 'Cash ' + (D.cash[S.i] / 1000).toFixed(2) + 'T'; tD.el.querySelector('b').textContent = 'Borrowed ' + (D.debt[S.i] / 1000).toFixed(2) + 'T'; tU.w = tD.w = null;
      if (ctx.still && live) { up.value = to.u; dn.value = to.d; hot.value = to.h; ctx.redraw(); }
    };
    S.paint(); live = true;
    if (window.HUB) window.HUB.go = (i) => S.go(i < 0 ? N - 1 : i);                           // test hook

    const max = Math.max(...D.debt) / 1000 * U, top = Math.max(...D.cash) / 1000 * U;
    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, (top - max) / 2, 0), tags,
      picks: () => rings.map((r) => ({ p: r.t.p, title: mon(r.x.m) + ' record', kick: 'Margin loans', color: r.x.rec ? '#E9FBFF' : '#FF9C94',
        rows: r.x.b ? [['Borrowed', T(r.x.v)], ['Then fell', r.x.b.fell + '% by ' + mon(r.x.b.low)], ['Nasdaq, same months', sg(r.x.b.nasdaq) + '%']] : [['Borrowed', T(r.x.v)], ['Now', T(D.now.debt)], ['Below the record', D.now.below + '%']], note: 'The highest month end before borrowing turned down.' })),
      update(t, dt, camera) {
        time.value = t; const k = dt ? 1 - Math.exp(-dt * 5) : 1; up.value += (to.u - up.value) * k; dn.value += (to.d - dn.value) * k; hot.value += (to.h - hot.value) * k;
        const K = kOf(dn.value, up.value), yaw = Math.atan2(camera.position.x, camera.position.z), rx = Math.cos(yaw), rz = -Math.sin(yaw);
        for (const r of rings) { const s = H.clamp(-r.y / dn.value, 0, 1), rad = Math.max(2.4, wide(-Math.min(0.995, s)) * K * 1.16 + 0.8); r.l.mesh.position.y = r.y; r.l.mesh.scale.set(rad, 1, rad); r.t.p.set(-rx * rad, r.y, -rz * rad); }
        tU.p.set(rx * 2.2, up.value * 0.82, rz * 2.2); tD.p.set(rx * K * 1.1, -dn.value * 0.55, rz * K * 1.1);
      },
    };
    return filmed(B, { hw: 18.6, hh: (max + top) / 2 + 2, dist: 78, redraw: ctx.redraw });
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
