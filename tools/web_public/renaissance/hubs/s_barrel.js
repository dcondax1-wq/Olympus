/* Barrel (wave 12-26, d-consumer). An open oil storage tank at night, cut away so you look in. The oil stands as high as the crude the US holds.
 * The wall is the chart: one turn from left to right is the last 52 weeks, the bright line is what storage held, the pale band is the lowest to
 * the highest of the same week in the 5 years before. The oil mirrors the wall. Marks on the left are million barrels (the wall does not start at 0).
 * Data: nq/hubs/barrel.json (US Energy Information Administration, NQ futures; tools/hubs/barrel_build.py). Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { Grade } from './film.js?v=1';
import { table, line, years, sign, box } from './shopkit.js?v=1';

const N = 53, R = 3, TALL = 2.5, ARC = 3.3, MID = 0.6, ACC = '#8FF0F2';
const day = (d) => H.md(d) + ', ' + d.slice(0, 4), mb = (v, d = 0) => v.toFixed(d) + ' million', pc = (v) => (v == null ? '—' : sign(v, 2, '%'));

const WALL = `
  uniform sampler2D uD; uniform float uCur, uIn, uLv; const float PI = 3.14159265;
  float h1(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
  vec4 wk(float i){ i = clamp(i, 0., ${N - 1}.); float a = floor(i); return mix(texelFetch(uD, ivec2(int(a), 0), 0), texelFetch(uD, ivec2(int(min(a + 1., ${N - 1}.)), 0), 0), i - a); }
  /* the inside of the tank at a point: painted steel plates, the 5-year band, the line of the year. soft = blur for the mirror in the oil */
  vec3 wall(vec3 p, float soft){
    float th = atan(p.x, -p.z), i = (th / ${ARC.toFixed(2)} + ${MID}) * ${N - 1}.; float y = p.y, on = smoothstep(-.6, .2, i) * smoothstep(${N}. - .4, ${N}. - 1.2, i);
    float seg = th * 14. / PI, row = floor(y / .5), jx = abs(fract(seg + .5 * mod(row, 2.)) - .5), jy = abs(fract(y / .5) - .5); float w = .006 + soft * .02;
    float plate = h1(vec2(floor(seg + .5 * mod(row, 2.)), row)); float grime = n2(vec2(th * 9., y * 1.2)) * .5 + n2(vec2(th * 40., y * 2.)) * .5;
    vec3 c = vec3(.020, .029, .034) * (.65 + .5 * plate) * (.6 + .7 * grime); c *= .35 + .9 * smoothstep(0., ${TALL.toFixed(2)}, y); 
    float weld = smoothstep(.5 - w * 2.2, .5 - w * .4, jx) + smoothstep(.5 - w * 2.6, .5 - w * .5, jy); c += vec3(.030, .043, .048) * min(weld, 1.);
    vec4 k = wk(i); float draw = smoothstep(uIn * 60. , uIn * 60. - 3., i), e = .012 + soft * .05;
    float band = smoothstep(k.r - e, k.r + e, y) * smoothstep(k.g + e, k.g - e, y) * on * draw; c += vec3(.030, .078, .098) * band * (.75 + .5 * smoothstep(k.r, k.g, y));
    c += vec3(.05, .13, .15) * on * draw * (smoothstep(.014 + soft * .05, 0., abs(y - k.r)) + smoothstep(.014 + soft * .05, 0., abs(y - k.g)));
    float slope = (wk(i + .5).b - wk(i - .5).b) / (${(ARC / (N - 1) * R).toFixed(4)}); float d = abs(y - k.b) / sqrt(1. + slope * slope); float seen = step(i, uCur + .02) * draw * on;
    c += vec3(.55, 1.55, 1.6) * seen * smoothstep(.030 + soft * .05, .010, d) + vec3(.05, .20, .22) * seen * exp(-d * 9.);
    return c; }`;

const hub = {
  id: 'barrel', still: 9, clear: 0x000000,
  bloom: { strength: 0.42, radius: 0.6, threshold: 0.9 },
  orbit: { yaw: 0.0, pitch: 0.5, dist: 11, minPitch: 0.3, maxPitch: 1.35, drift: 0.06 },
  oneK: 'Now',
  one({ r }) { const s = r.study.size, l = r.study.looks[1]; return 'The Wednesday oil report does not move NQ. Its first 5 minutes travel ' + s.day.toFixed(0) + ' points, the days beside it ' + s.near.toFixed(0) + ' (' + s.n + ' reports). An hour later NQ was up ' + l.all.up + '% of the time.'; },
  async data() {
    const r = await json('../../nq/hubs/barrel.json').catch(() => { throw new Error('the oil figures did not load. Check the signal and open this page again.'); });
    if (!r.weeks || r.weeks.length < 300) throw new Error('the oil figures are not on file yet');
    const b = r.band.slice(-N), W = r.weeks.slice(-N).map((w, i) => ({ d: w[0], v: w[1], lo: b[i][0], mid: b[i][1], hi: b[i][2] }));
    W.forEach((w, i) => { w.ch = w.v - r.weeks[r.weeks.length - N + i - 1][1]; });
    return { r, W };
  },
  text({ r, W }) {
    const L = W[N - 1], st = r.study, l = st.looks, s = st.size, all = r.weeks, top = all.reduce((a, b) => (b[1] > a[1] ? b : a));
    put('span', 'week to ' + day(L.d)); put('big', L.v.toFixed(0));
    put('cap', r.headline + ' You are looking into a storage tank that is cut open. The oil stands as high as the crude in storage. The wall is the last year, left to right: the bright line is what storage held, the pale band is the lowest to the highest of the same week in the 5 years before. The marks on the left are million barrels, and the wall does not start at zero.');
    put('find', 'No. After more oil than the season NQ was higher an hour later ' + l[1].up.up + '% of the time (' + l[1].up.n + ' reports), after less oil ' + l[1].dn.up + '% (' + l[1].dn.n + '), any report ' + l[1].all.up + '%. Luck alone makes a gap like that ' + Math.round(l[1].p * 100) + '% of the time.');
    box('brTab').append(table(['NQ after 10:30 AM', 'More oil', 'Less oil', 'Any', 'Luck'], l.map((q) => ({ c: [q.k, [q.up.up + '%', pc(q.up.avg)], [q.dn.up + '%', pc(q.dn.avg)], [q.all.up + '%', pc(q.all.avg)], q.p.toFixed(2)] }))));
    put('findN', 'Share of times NQ was higher, and its average move, ' + day(st.from) + ' to ' + day(st.to) + '. More or less oil = the week’s change against the usual change of that week in the 5 years before. Luck = how often shuffled reports split NQ as well. None of the four looks counts after allowing for trying four. The report minute is not wilder either: a typical ' + s.day.toFixed(1) + ' points from high to low in 5 minutes, ' + s.near.toFixed(1) + ' on the Tuesday and Thursday beside it.');
    box('brLast').append(table(['Report', 'Oil, million', 'NQ 5 min', '1 hour', 'to 4 PM'], st.last.slice().reverse().map((q) => ({ c: [H.md(q.d), [sign(q.ch, 1), sign(q.vs, 1) + ' vs usual'], pc(q.m5), pc(q.h1), pc(q.day)] }))));
    put('lastN', 'A dash means NQ’s bars for that afternoon are not on file yet.');
    line(box('brLine'), { v: all.filter((_x, i) => i % 4 === (all.length - 1) % 4).map((x) => x[1]), name: 'Crude in storage', last: mb(L.v), h: 140, marks: years(all.filter((_x, i) => i % 4 === (all.length - 1) % 4).map((x) => x[0]), 10), label: 'Crude oil in storage from ' + mb(all[0][1]) + ' in 1982 to ' + mb(L.v) + ' now' });
    put('longN', 'The most ever was ' + mb(top[1]) + ' in ' + H.md(top[0]).split(' ')[0] + ' ' + top[0].slice(0, 4) + '. The emergency reserve is not counted here.');
    put('next', H.md(r.next.d) + (r.next.usual ? ', 10:30 AM New York time.' : ' is a holiday week, so the report comes out later than Wednesday 10:30 AM.') + ' Usual for this time of year: ' + (r.now.season_ch < 0 ? 'storage falls' : 'storage rises') + ' by about ' + mb(Math.abs(r.now.season_ch), 1) + ' in a week. The last one: ' + sign(r.now.ch, 1) + ' million.');
    put('means', 'You do not have to plan around Wednesday 10:30 AM. It is not a news minute for NQ the way inflation or jobs are. A long slide in storage can lift oil and gas prices, and that reaches NQ slowly, through inflation.');
    put('cannot', 'Traders react to the gap against Wall Street’s forecast, and no free record of those forecasts exists, so this compares with the season instead. The price of oil itself is not on this page. Weeks with a holiday from Monday to Wednesday are left out, because the report moves. NQ bars on file start in October 2021.');
    put('src', 'Source: ' + r.src + '. Report out ' + day(r.out) + '.');
  },
  build(ctx, { W }) {
    const scene = new THREE.Scene(), phone = innerWidth < 900, camera = new THREE.PerspectiveCamera(phone ? 36 : 32, 1, 0.1, 200);
    const lo0 = Math.min(...W.map((w) => Math.min(w.lo, w.v))), hi0 = Math.max(...W.map((w) => Math.max(w.hi, w.v))), base = Math.floor((lo0 - 32) / 10) * 10, top = Math.ceil((hi0 + 6) / 10) * 10, Y = (v) => (v - base) / (top - base) * TALL;
    const D = new Float32Array(N * 4); W.forEach((w, i) => D.set([Y(w.lo), Y(w.hi), Y(w.v), 1], i * 4));
    const tex = new THREE.DataTexture(D, N, 1, THREE.RGBAFormat, THREE.FloatType); tex.needsUpdate = true;
    const U = { uD: { value: tex }, uCur: { value: N - 1 }, uIn: { value: 0 }, uLv: { value: 0 }, uT: { value: 0 } };
    const VS = 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }';
    const cyl = (r0, h, side) => { const g = new THREE.CylinderGeometry(r0, r0, h, 160, 1, true); g.translate(0, h / 2, 0); return g; };
    const wall = new THREE.Mesh(cyl(R, TALL), new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, vertexShader: VS, fragmentShader: 'varying vec3 vP;' + WALL + 'void main(){ vec3 c = wall(vP, 0.); c *= 1. - .75 * exp(-max(vP.y - uLv, 0.) * 7.) * .6; gl_FragColor = vec4(c, 1.); }' }));
    scene.add(wall);
    /* the oil: black, slow, and a mirror of the wall above it, with the faint rainbow a film of oil has */
    const oil = new THREE.Mesh(new THREE.CircleGeometry(R - 0.004, 128).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: U, vertexShader: 'varying vec3 vP; uniform float uLv; void main(){ vP = vec3(position.x, uLv, position.z); gl_Position = projectionMatrix * modelViewMatrix * vec4(vP, 1.); }', fragmentShader: 'varying vec3 vP; uniform float uT;' + WALL + `
      void main(){ vec2 p = vP.xz; float r = length(p); vec3 V = normalize(cameraPosition - vP);
        vec2 q = p * 1.1 + vec2(uT * .05, -uT * .035); float e = .08; float a = n2(q) + .4 * n2(q * 2.6 + uT * .09); vec2 g = vec2(n2(q + vec2(e, 0)) + .4 * n2((q + vec2(e, 0)) * 2.6 + uT * .09) - a, n2(q + vec2(0, e)) + .4 * n2((q + vec2(0, e)) * 2.6 + uT * .09) - a) / e;
        float rim = smoothstep(.16, 0., ${R.toFixed(2)} - r); vec3 N = normalize(vec3(-g.x * .020 - p.x / max(r, .01) * rim * .5, 1., -g.y * .020 - p.y / max(r, .01) * rim * .5)); vec3 Rr = reflect(-V, N);
        float b = dot(p, Rr.xz), k = dot(Rr.xz, Rr.xz), t = (-b + sqrt(max(b * b - k * (r * r - ${(R * R).toFixed(2)}), 0.))) / max(k, 1e-4); vec3 hit = vP + Rr * t;
        float f = .10 + .90 * pow(1. - max(dot(N, V), 0.), 3.2);
        vec3 sky = vec3(.010, .017, .021) + vec3(.55, .72, .76) * smoothstep(.985, .999, dot(Rr, normalize(vec3(-.42, .86, -.30)))) * .55 + vec3(.05, .07, .08) * pow(max(dot(Rr, normalize(vec3(-.42, .86, -.30))), 0.), 14.);
        vec3 m = hit.y < ${TALL.toFixed(2)} ? wall(hit, .35) * 1.25 : sky; vec3 c = vec3(.0016, .0022, .0026) + m * f * 1.9;
        float film = n2(p * .8 + vec2(uT * .02, 3.)) * 5. + dot(N, V) * 6. + a * 1.5; vec3 hue = .5 + .5 * cos(film + vec3(0., 2.1, 4.2)); float patch_ = smoothstep(.52, .82, n2(p * .65 + vec2(7., uT * .015)));
        c += (hue * .55 + .25) * vec3(.012, .036, .044) * patch_ * (.25 + f);
        c += vec3(.10, .24, .25) * smoothstep(.035, .0, abs(${R.toFixed(2)} - r - .015)); gl_FragColor = vec4(c, 1.); }` }));
    oil.frustumCulled = false; scene.add(oil);
    /* the near side is glass: you see the body of the oil through it, black with a little light at the edges */
    const glass = new THREE.Mesh(cyl(R + 0.012, TALL), new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, side: THREE.FrontSide, vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 vP;' + WALL + `
      void main(){ vec3 N = normalize(vec3(vP.x, 0., vP.z)), V = normalize(cameraPosition - vP); float e = 1. - max(dot(N, V), 0.), f = pow(e, 3.), w = smoothstep(.006, -.006, vP.y - uLv); vec3 L = normalize(vec3(-.52, .1, .85));
        float s = pow(max(dot(N, L), 0.), 60.) * .8 + pow(max(dot(N, normalize(vec3(.72, .1, .69))), 0.), 160.) * .5; s *= .6 + .4 * smoothstep(0., 1.6, vP.y);
        vec3 body = mix(vec3(.0008, .0016, .0020), vec3(.0026, .0095, .0115), smoothstep(uLv - .6, uLv, vP.y)); vec3 c = mix(vec3(.03, .05, .055) * f, body, w) + vec3(.045, .11, .12) * s + vec3(.02, .062, .07) * f;
        float ln = smoothstep(.022, .0, abs(vP.y - uLv)); c += vec3(.16, .48, .50) * ln; gl_FragColor = vec4(c, max(max(w * .93, f * .55), max(s * .5, ln))); }` })); glass.renderOrder = 3; scene.add(glass);
    /* the rim (a walkway with a rail), the outside of the tank that stays low in front, the ground */
    const steel = (k) => new THREE.ShaderMaterial({ uniforms: { uK: { value: k } }, vertexShader: 'varying vec3 vN, vP; void main(){ vN = normalize(mat3(modelMatrix) * normal); vP = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.); }',
      fragmentShader: 'varying vec3 vN, vP; uniform float uK; void main(){ vec3 N = normalize(vN), V = normalize(cameraPosition - vP); float l = max(dot(N, normalize(vec3(-.42, .86, -.30))), 0.), s = pow(max(dot(reflect(-V, N), normalize(vec3(-.42, .86, -.30))), 0.), 24.); gl_FragColor = vec4((vec3(.030, .040, .045) * (.25 + l) + vec3(.30, .38, .40) * s) * uK, 1.); }' });
    const ring = (r0, y, th, k) => { const m = new THREE.Mesh(new THREE.TorusGeometry(r0, th, 10, 200).rotateX(Math.PI / 2), steel(k)); m.position.y = y; scene.add(m); return m; };
    const deck = new THREE.Mesh(new THREE.RingGeometry(R, R + 0.2, 160).rotateX(-Math.PI / 2), steel(1.5)); deck.position.y = TALL; scene.add(deck);
    ring(R, TALL, 0.022, 3); ring(R + 0.2, TALL, 0.018, 2.4); ring(R + 0.2, TALL + 0.26, 0.012, 3);
    const nP = 48, posts = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.009, 0.009, 0.26, 6), steel(2), nP), O = new THREE.Object3D(); for (let i = 0; i < nP; i++) { const a = i / nP * Math.PI * 2; O.position.set(Math.sin(a) * (R + 0.2), TALL + 0.13, Math.cos(a) * (R + 0.2)); O.updateMatrix(); posts.setMatrixAt(i, O.matrix); } scene.add(posts);

    const ang = (i) => (i / (N - 1) - MID) * ARC, at = (i, y, r0 = R - 0.03) => new THREE.Vector3(Math.sin(ang(i)) * r0, y, -Math.cos(ang(i)) * r0);
    let cur = N - 1, goal = N - 1, sel = -1;
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.06, 20, 14), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.3, 2.6, 2.7) })); scene.add(dot);
    const T = (h, c, s) => ctx.tag('<span class="dc-tag">' + h + '</span>', c, s), now = T('<b></b><i></i>', ACC), nb = now.querySelector('b'), ni = now.querySelector('i');
    const tags = [{ el: now, p: new THREE.Vector3(), key: true }], step = (top - base > 90 ? 20 : 10) * (phone ? 2 : 1);
    for (let v = base + step; v < top - 3; v += step) tags.push({ el: T('<b>' + v + '</b>', '#C5D0D8'), p: at(-2.4, Y(v)), g: true });
    W.forEach((w, i) => { if (i && ['01', '04', '07', '10'].includes(w.d.slice(5, 7)) && w.d.slice(5, 7) !== W[i - 1].d.slice(5, 7) && i < N - 3) tags.push({ el: T('<b>' + H.md(w.d).split(' ')[0] + '</b>', '#C5D0D8'), p: at(i, TALL + 0.42, R + 0.2) }); });
    const label = () => { const i = Math.round(cur), w = W[i]; if (label.i !== i) { label.i = i; nb.textContent = mb(w.v); ni.textContent = H.md(w.d); tags[0].w = null; } };
    ctx.scrub({ label: 'Walk the year', walk: true, n: N, value: N - 1, fmt: (i) => H.md(W[i].d), on: (i) => { goal = i; put('big', W[i].v.toFixed(0)); put('bigK', i === N - 1 ? 'million barrels' : 'million, ' + H.md(W[i].d)); if (ctx.still) cur = i; if (ctx.redraw) ctx.redraw(); } });
    const one = document.querySelector('.hub-card > .hub-one'), sl = document.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    const picks = () => W.map((w, i) => ({ kick: 'Week to ' + day(w.d), title: mb(w.v, 1) + ' barrels', color: ACC, i, p: at(i, Y(w.v)), rows: [['Change in the week', sign(w.ch, 1) + ' million'], ['Same week, 5 years before', w.lo.toFixed(0) + ' to ' + w.hi.toFixed(0)], ['Middle of those', mb(w.mid)]], note: 'Out the next Wednesday, 10:30 AM New York time.' })).filter((q) => q.i <= cur + 0.5);
    return {
      scene, camera, target: new THREE.Vector3(0, phone ? 1.0 : 1.1, 0), tags, picks, passes: [new Grade({ exposure: 2.7, vignette: 0.26 })], frame: phone ? { w: 3.62, h: 3.0 } : { w: 4.2, h: 2.9 },
      onPick: (it) => { sel = it ? it.i : -1; },
      update(t, dt) {
        cur += (goal - cur) * (dt ? 1 - Math.exp(-dt * 7) : 1); if (Math.abs(goal - cur) < 0.01) cur = goal;
        const k = H.ease(t / 2.4), i = H.clamp(cur, 0, N - 1), a = Math.floor(i), b = Math.min(N - 1, a + 1), y = D[a * 4 + 2] + (D[b * 4 + 2] - D[a * 4 + 2]) * (i - a);
        U.uT.value = t; U.uIn.value = k; U.uCur.value = i; U.uLv.value = 0.04 + (y - 0.04) * k; dot.position.copy(at(i, y)); dot.visible = k > 0.9;
        tags[0].p.copy(at(i, y + 0.34)); tags[0].hide = k < 0.95; label();
      },
    };
  },
};
boot(hub);
