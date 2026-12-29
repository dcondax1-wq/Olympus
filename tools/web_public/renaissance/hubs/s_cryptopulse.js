/* Data hub cryptopulse (wave 12-26, lane d-crypto): bitcoin and ether circling NQ.
 * The star is NQ. A coin's distance from it = 1 minus how closely its last 30 daily moves matched NQ's (nq/hubs/cryptopulse.json, tools/hubs/cryptopulse_build.py).
 * One lap = one year; ether runs half a lap behind so the two never cover each other. Older laps sink below today. A grain = one day: bright when coin and NQ
 * moved the same way, dim when they did not, bigger on a bigger NQ day. Going back in time lifts the whole spiral. Reads only that one market file. */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { GLSL, WVERT, lines, segs, filmed } from './filmkit.js?v=5';
import { file, el, svg, $, pct, sg, co, day, reg, yearOf, say, firstOpen, odds, years, rows } from './cross_kit.js?v=2';

const PHONE = innerWidth < 900, DROP = 5.2, TAU = Math.PI * 2;                         // how far a year sinks
reg('cryptopulse');
const R = (c) => 3.4 + (1 - c) * 8.2;
const PLACE = `const float TAU = 6.2831853; uniform float uDay; uniform float uLift;
  vec3 spot(float day, float c, float ph){ float a = day * TAU + ph, r = 3.4 + (1. - c) * 8.2; return vec3(cos(a) * r, (day - uDay) * ${DROP.toFixed(1)}, -sin(a) * r); }`;
const word = (c) => (c >= 0.5 ? 'In step' : c >= 0.2 ? 'Loosely together' : c > -0.2 ? 'No real link' : 'Opposite ways');

const line = (b, e, on) => (on ? 'On ' + on + ' bitcoin was ' : 'Bitcoin is ') + (b >= 0.5 ? 'moving in step with NQ' : b >= 0.2 ? 'loosely tied to NQ' : b > -0.2 ? 'going its own way' : 'moving against NQ') + ': ' + (on ? 'the' : 'its') + ' last 30 days match' + (on ? 'ed ' : ' ') + co(b) + ', where 1 is in step and 0 is no link. Ether ' + (on ? 'was' : 'is') + ' at ' + co(e) + '.';

function plot(box, pts, more) {
  if (!box) return; box.textContent = '';
  const X = 10, Y = 2.5, g = svg('svg', { viewBox: '0 0 340 168', role: 'img', 'aria-label': pts.length + ' weekends: bitcoin move against where NQ opened' });
  g.append(svg('line', { x1: 0, x2: 340, y1: 84, y2: 84 }), svg('line', { x1: 170, x2: 170, y1: 0, y2: 168 }));
  for (const p of [...pts].sort((a, b) => Math.abs(a[1]) - Math.abs(b[1]))) g.append(svg('circle', { cx: (170 + 166 * H.clamp(p[1] / X, -1, 1)).toFixed(1), cy: (84 - 80 * H.clamp(p[2] / Y, -1, 1)).toFixed(1), r: 3.5, class: Math.abs(p[1]) >= 3 ? 'big' : '' }));
  const ax = el('div', 'xk-ends'); ax.append(el('span', '', 'Bitcoin −10%'), el('span', '', '+10%')); box.append(g, ax, el('p', '', 'Top edge: NQ opened 2.5% up. Bottom edge: 2.5% down. Bigger moves sit on the edge. ' + more));
}

const hub = {
  id: 'cryptopulse', still: 6, clear: 0x000002, oneK: 'Now',
  bloom: { strength: 0.38, radius: 0.7, threshold: 0.62 },
  orbit: { yaw: 0.5, pitch: 0.52, dist: 62, minPitch: 0.08, maxPitch: 1.45, minDist: 16, maxDist: 120, drift: 0.12, spin: 0.012 },
  data: () => file(json, 'cryptopulse'),
  one: (d) => line(d.now.btc, d.now.eth),
  text(d) {
    const s = d.same, w = d.weekend, c = d.crash;
    put('big', co(d.now.btc)); put('bigK', 'bitcoin with NQ, 30 days'); put('asof', day(d.asof));
    put('same', pct(s.btc.hit)); put('usual', co(d.all.btc)); put('beta', d.beta.btc.toFixed(1) + '%');
    put('mean1', 'The weekend is the useful part. Bitcoin trades while NQ is closed, and NQ tends to open on Sunday the way bitcoin leaned, most of all after a big weekend. It held in both halves of the record: ' + w.half.map((h) => pct(h[1]) + ' ' + h[0]).join(' and ') + '.');
    odds($('cpWeek'), [
      { k: 'NQ opened the same way', n: w.gap.n + ' weekends', v: w.gap.hit, base: w.gap.base },
      { k: 'After a 3% bitcoin weekend', n: w.big.n + ' weekends, give or take ' + Math.round(w.big.pm * 100) + ' points', v: w.big.hit, base: w.big.base },
      { k: 'NQ kept going that way to Monday 4 PM', n: w.rest.n + ' weekends', v: w.rest.hit, base: w.rest.base }], [['', 'How often'], ['u', 'Plain luck', 'by luck']]);
    const nt = d.night, luck = Math.abs(w.rest.hit - w.rest.base) <= w.rest.pm;
    put('mean2', 'The lean is already in the Sunday opening price. ' + (luck ? 'What follows is close to luck. ' : 'Some of it carried on. ')
      + 'On weekdays, bitcoin\'s move overnight matched NQ\'s day ' + pct(nt.hit) + ' of the time (luck: ' + pct(nt.base) + ', ' + H.int(nt.n) + ' days), so it is no signal for the day.');
    plot($('cpPlot'), w.pts, 'After a 3% drop NQ opened ' + sg(w.bigavg[0], 2) + ' on average (' + w.bign[0] + ' weekends), after a 3% rise ' + sg(w.bigavg[1], 2) + ' (' + w.bign[1] + ').');
    const ld = d.lead, none = ld && Math.max(Math.abs(ld.btc), Math.abs(ld.nq)) < 0.05;
    if (ld) { put('lead', none ? 'Neither. They move in the same hour, and an hour later nothing is left. Bitcoin\'s last hour called NQ\'s next hour ' + (ld.hit.hit * 100).toFixed(1) + '% of the time; luck is ' + (ld.hit.base * 100).toFixed(1) + '%.' : 'There is a small lead. See the numbers below.');
      rows($('cpLead'), [['Same hour', co(ld.same), H.int(ld.n) + ' hours, 1 is in step'], ['Bitcoin first, NQ an hour later', co(ld.btc), '0 is no link'], ['NQ first, bitcoin an hour later', co(ld.nq), '0 is no link']]); }
    years($('cpYears'), d.years.map((y) => ({ y: y[0], v: [y[1], y[2]] })), [{ c: 'c1', t: 'Bitcoin' }, { c: 'c2', t: 'Ether' }]);
    put('mean3', 'NQ usually moved the same way in the same 24 hours. The next 24 hours were back near normal.');
    rows($('cpBig'), [
      ['Bitcoin down 5% or more', sg(c.dn.avg, 2), c.dn.n + ' days, NQ up on ' + pct(c.dn.up)], ['The day after', sg(c.dn1.avg, 2), 'NQ up on ' + pct(c.dn1.up)],
      ['Bitcoin up 5% or more', sg(c.up.avg, 2), c.up.n + ' days, NQ up on ' + pct(c.up.up)], ['The day after', sg(c.up1.avg, 2), 'NQ up on ' + pct(c.up1.up)], ['Any day', sg(c.dn.bavg, 2), 'NQ up on ' + pct(c.dn.base) + ' of ' + H.int(c.dn.bn) + ' days']]);
    put('cant', 'Which one moves first inside the hour, or why. Thirty days is a small sample: today\'s ' + co(d.now.btc) + ' could honestly be anything from ' + co(d.nowci.btc[0]) + ' to ' + co(d.nowci.btc[1]) + '. Moving together is not one causing the other.');
    put('src', d.src + '. ' + H.int(d.n) + ' sessions, ' + day(d.since) + ' to ' + day(d.asof) + ', both read at 4 PM New York. The drawn path is eased over nine days, the numbers are not. Weekends run Friday 5 PM to Sunday 6 PM. Coins last read ' + day(d.read) + ', ' + d.read.slice(11) + '.'
      + (d.after ? ' Since the last NQ mark, bitcoin is ' + sg(d.after.btc * 100) + ' and ether ' + sg(d.after.eth * 100) + '.' : ''));
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(38, 1, 0.5, 900);
    const D = d.days.filter((r) => r[1] != null).map((r) => ({ d: r[0], t: yearOf(r[0]), c: [r[1], r[2]], nq: r[3], m: [r[4], r[5]] })), N = D.length, T1 = D[N - 1].t;
    /* the drawn path is eased over nine days (weights 1 to 5 to 1), so the line reads; every number shown is the day's own */
    D.forEach((r, i) => { r.s = [0, 1].map((k) => { let v = 0, w = 0; for (let a = -4; a <= 4; a++) { const o = D[i + a]; if (o) { v += o.c[k] * (5 - Math.abs(a)); w += 5 - Math.abs(a); } } return v / w; }); });
    const U = { uDay: { value: T1 }, uLift: { value: 1 }, uTime: { value: 0 }, uNear: { value: 1 } };
    const COL = [new THREE.Color(1.0, 0.26, 0.34), new THREE.Color(0.34, 0.40, 1.0)], HEX = ['#FF8A9A', '#A9B2FF'], NAME = ['Bitcoin', 'Ether'], PH = [0, Math.PI];
    const spot = (i, k, out) => { const a = Math.floor(H.clamp(i, 0, N - 1)), b = Math.min(N - 1, a + 1), f = H.clamp(i, 0, N - 1) - a, t = H.lerp(D[a].t, D[b].t, f), r = R(H.lerp(D[a].s[k], D[b].s[k], f)), an = t * TAU + PH[k]; return out.set(Math.cos(an) * r, (t - U.uDay.value) * DROP, -Math.sin(an) * r); };

    /* the two trails: a tube through every day, all placed in the shader so time can slide */
    const SEG = 8, SUB = 1;
    for (let k = 0; k < 2; k++) {
      const M = (N - 1) * SUB + 1, A = new Float32Array(M * SEG * 4), I = [];
      for (let i = 0; i < M; i++) { const q = i / SUB, a = Math.floor(q), b = Math.min(N - 1, a + 1), f = q - a, t = H.lerp(D[a].t, D[b].t, f), c = H.lerp(D[a].s[k], D[b].s[k], f);
        for (let j = 0; j < SEG; j++) { A.set([t, c, j / SEG * TAU, k], 4 * (i * SEG + j)); if (i < M - 1) { const n = (j + 1) % SEG, p = i * SEG; I.push(p + j, p + n, p + SEG + j, p + n, p + SEG + n, p + SEG + j); } } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(M * SEG * 3), 3)); g.setAttribute('iD', new THREE.BufferAttribute(A, 4)); g.setIndex(I);
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, side: THREE.DoubleSide, uniforms: { ...U, uC: { value: COL[k] }, uP: { value: PH[k] } },
        vertexShader: PLACE + `attribute vec4 iD; uniform float uP; varying float vAge; varying vec3 vN; varying vec3 vW; varying float vC; varying float vT;
          void main(){ vec3 p = spot(iD.x, iD.y, uP), o = normalize(vec3(p.x, 0., p.z)); vAge = uDay - iD.x; vT = iD.x; vC = iD.y; vN = o * cos(iD.z) + vec3(0., sin(iD.z), 0.);
            float w = .16 + .12 * exp(-max(vAge, 0.) * 2.); vW = p + vN * w; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`,
        fragmentShader: GLSL + `uniform vec3 uC; uniform float uTime; uniform float uLift; varying float vAge; varying vec3 vN; varying vec3 vW; varying float vC; varying float vT;
          void main(){ if (vAge < 0. || vAge > uLift * 6.) discard; vec3 V = normalize(cameraPosition - vW); float nv = abs(dot(normalize(vN), V)), old = exp(-vAge * .62);
            float run = pow(.5 + .5 * sin(vT * 88. - uTime * 1.1), 24.) * .5 * old;                     /* light running toward today */
            vec3 hot = mix(uC, vec3(.75,.93,1.), smoothstep(.35, .85, vC) * .6);
            vec3 c = hot * (.05 + .50 * old) * (.4 + .6 * nv) + hot * run + vec3(1.) * pow(nv, 10.) * old * .10;
            gl_FragColor = vec4(film(c * .8), .25 + .75 * old); }` })); m.frustumCulled = false; m.renderOrder = 2; scene.add(m);
    }

    /* the days: grains round the trails, lit when both went the same way */
    const rnd = H.rng(2612), PER = ctx.lite ? 5 : 11, gp = [], gq = [];
    for (let i = 0; i < N; i++) for (let k = 0; k < 2; k++) { const same = D[i].nq * D[i].m[k] > 0 ? 1 : 0, big = Math.min(1, Math.abs(D[i].nq) / 3);
      for (let j = 0; j < PER; j++) { const u = rnd() * TAU, r = Math.pow(rnd(), 0.6) * (0.55 + 1.5 * big); gp.push(D[i].t + (rnd() - 0.5) / 260, D[i].s[k], PH[k]); gq.push(Math.cos(u) * r, Math.sin(u) * r * 0.55, same, 0.35 + big * (0.5 + rnd())); } }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(gp), 3)); pg.setAttribute('iQ', new THREE.BufferAttribute(new Float32Array(gq), 4)); 
    const dust = new THREE.Points(pg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...U, uPx: { value: 1 } },
      vertexShader: PLACE + `attribute vec4 iQ; uniform float uPx; varying vec3 vC; void main(){ vec3 p = spot(position.x, position.y, position.z), o = normalize(vec3(p.x, 0., p.z)); p += o * iQ.x + vec3(0., iQ.y, 0.); float age = uDay - position.x;
        vec4 e = viewMatrix * vec4(p, 1.); gl_Position = age < 0. || age > uLift * 6. ? vec4(2., 2., 2., 1.) : projectionMatrix * e; gl_PointSize = clamp(uPx * (.5 + iQ.w * 1.4) / -e.z, 1., 40.);
        vec3 coin = position.z < 1. ? vec3(1.,.22,.30) : vec3(.36,.40,1.); vC = mix(coin * .10, mix(coin, vec3(.62,.9,1.), .55) * .34, iQ.z) * exp(-age * .55) * (.5 + .5 * iQ.w); }`,
      fragmentShader: `varying vec3 vC; void main(){ float r = length(gl_PointCoord - .5) * 2.; float a = pow(max(0., 1. - r), 1.7); gl_FragColor = vec4(vC * a, 1.); }` })); dust.frustumCulled = false; dust.renderOrder = 3; scene.add(dust);

    /* NQ: a star with a boiling skin, its corona, and the light it drops through the older years */
    const star = new THREE.Mesh(new THREE.SphereGeometry(1.7, 64, 48), new THREE.ShaderMaterial({ uniforms: U, vertexShader: WVERT,
      fragmentShader: GLSL + `uniform float uTime; varying vec3 vW; varying vec3 vN; varying vec3 vP;
        float n3(vec3 p){ return mix(n2(p.xy + floor(p.z) * 17.3), n2(p.xy + (floor(p.z) + 1.) * 17.3), smoothstep(0., 1., fract(p.z))); }
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW), p = normalize(vP) * 3.; float w = n3(p * 1.4 + uTime * .08), a = n3(p * 2.2 + w * 2.4 - uTime * .05), b = n3(p * 5. + a * 3. + uTime * .07), nv = max(dot(n, V), 0.);
          float cell = pow(1. - abs(2. * b - 1.), 3.); vec3 c = mix(vec3(.02,.14,.42), vec3(.20,.62,1.), smoothstep(.25, .75, a)) + vec3(.55,.85,1.) * cell * .9;
          c = c * (.55 + .7 * nv) + vec3(.35,.75,1.) * pow(1. - nv, 2.5) * 1.6; gl_FragColor = vec4(film(c * .62), 1.); }` })); scene.add(star);
    const corona = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: U,
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy * 2.; vec4 e = viewMatrix * vec4(0., 0., 0., 1.); e.xy += position.xy * 13.; gl_Position = projectionMatrix * e; }',
      fragmentShader: GLSL + `uniform float uTime; varying vec2 vU; void main(){ float r = length(vU), a = atan(vU.y, vU.x); float k = .262; if (r < k * .9) discard; float e = max(r - k, 0.);
        float ray = .5 + .5 * n2(vec2(a * 3.2 + 9., r * 2. - uTime * .10)) + .5 * n2(vec2(a * 9. + 40., r * 3. - uTime * .16)); ray *= smoothstep(3.14, 2.6, abs(a)) * .6 + .4;
        float g = exp(-e * 11.) * .42 * ray + exp(-e * 4.) * .09; g *= smoothstep(1., .5, r); gl_FragColor = vec4(vec3(.22,.62,1.) * g, 1.); }` })); corona.frustumCulled = false; corona.renderOrder = 1; scene.add(corona);
    const beamN = 40, bs = new Float32Array(beamN * 6), bc = new Float32Array(beamN * 6); for (let i = 0; i < beamN; i++) { const y = (q) => -1.7 - q / beamN * 26, f = (q) => Math.pow(1 - q / beamN, 1.6); bs.set([0, y(i), 0, 0, y(i + 1), 0], 6 * i); for (const [o, q] of [[0, i], [3, i + 1]]) bc.set([0.2 * f(q), 0.6 * f(q), 1 * f(q)], 6 * i + o); }
    const beam = lines(bs, bc, 5, { a: 0.5 }); scene.add(beam.mesh);

    /* the rings: how far is 'in step', 'half', 'no link' */
    const ring = (c, a, dash) => { const p = new Float32Array(180 * 3), r = R(c); for (let i = 0; i < 180; i++) { const u = i / 180 * TAU; p.set([Math.cos(u) * r, 0, -Math.sin(u) * r], 3 * i); } let s = segs(p, true); if (dash) { const k = []; for (let i = 0; i < 180; i += 2) k.push(...s.subarray(6 * i, 6 * i + 6)); s = new Float32Array(k); } const l = lines(s, new THREE.Color(0.35, 0.62, 0.85), 1.2, { a }); l.mesh.renderOrder = 1; scene.add(l.mesh); return l; };
    ring(1, 0.34); ring(0.5, 0.26, true); ring(0, 0.5);

    /* the coins themselves */
    const body = (k) => { const b = k === 0 ? new THREE.SphereGeometry(1.02, 48, 32) : new THREE.OctahedronGeometry(1.35, 0); if (k) b.scale(0.8, 1.2, 0.8); const g = b;
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: { ...U, uC: { value: COL[k] }, uK: { value: k } }, vertexShader: WVERT,
        fragmentShader: GLSL + `uniform vec3 uC; uniform float uK; uniform float uTime; varying vec3 vW; varying vec3 vN; varying vec3 vP;
          void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW), L = normalize(-vW); float nv = max(dot(n, V), 0.), sun = max(dot(n, L), 0.);
            float cr = uK < .5 ? pow(1. - abs(2. * fbm2(vP.xy * 2.6 + vP.z * 1.7 + uTime * .03) * 1.05 - 1.), 7.) : 0.;                    /* bitcoin: hot cracks; ether: a cut stone */
            vec3 c = uK < .5 ? uC * uC * (.05 + .5 * sun) + mix(uC, vec3(1.,.75,.7), cr) * cr * 1.5 : uC * (.10 + .6 * sun) + studio(reflect(-V, n), vec3(.6,.66,1.), .15) * .8;
            c += uC * pow(1. - nv, 2.5) * 1.1; gl_FragColor = vec4(film(c), 1.); }` })); scene.add(m);
      const h = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: COL[k], transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending })); h.scale.setScalar(5.2); h.renderOrder = 3; scene.add(h);
      const leg = new Float32Array(6), l = lines(leg, COL[k].clone().lerp(new THREE.Color(1, 1, 1), 0.25), 1.6, { a: 0.6 }); l.mesh.renderOrder = 3; scene.add(l.mesh); return { m, h, l, leg, p: new THREE.Vector3() }; };
    const B = [body(0), body(1)];

    /* far stars */
    const sg2 = new THREE.BufferGeometry(), sp = [], sc2 = []; for (let i = 0; i < 1100; i++) { const u = rnd() * TAU, v = Math.acos(2 * rnd() - 1), r = 260 + rnd() * 120, b = 0.08 + 0.5 * Math.pow(rnd(), 5); sp.push(r * Math.sin(v) * Math.cos(u), r * Math.cos(v), r * Math.sin(v) * Math.sin(u)); sc2.push(b * 0.8, b * 0.9, b); }
    sg2.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3)); sg2.setAttribute('color', new THREE.Float32BufferAttribute(sc2, 3)); scene.add(new THREE.Points(sg2, new THREE.PointsMaterial({ size: 1.6, map: ctx.glowTexture(32, 0.3), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })));

    /* labels and taps */
    const tags = [], picks = [], tg = [0, 1].map((k) => { const e = ctx.tag('<b>' + NAME[k] + '</b> <i>—</i>', HEX[k]), v = e.querySelector('i'); const t = { key: 1, el: e, p: new THREE.Vector3(), v }; tags.push(t); return t; });
    tags.push({ key: 1, el: ctx.tag('<b>NQ</b>', '#8FD3FF'), p: new THREE.Vector3(0, 2.6, 0) });
    const RT = [[1, 'in step'], [0.5, 'half'], [0, 'no link']].map(([c, t]) => { const g = { el: ctx.tag('<i>' + t + '</i>', '#6FA8CC'), p: new THREE.Vector3(), r: R(c), key: c === 0 ? 1 : 0 }; tags.push(g); return g; });
    const Y = []; for (let y = Math.ceil(D[0].t); y <= T1; y++) { const i = D.findIndex((r) => r.t >= y); if (i >= 0) { const g = { el: ctx.tag('<i>Jan ' + y + '</i>', HEX[0]), p: new THREE.Vector3(), i }; tags.push(g); Y.push(g); } }
    const info = (i, k, kick) => ({ kick, title: NAME[k] + ', ' + day(D[i].d), color: HEX[k], rows: [['Match with NQ, 30 days', co(D[i].c[k])], [NAME[k] + ' that day', sg(D[i].m[k])], ['NQ that day', sg(D[i].nq)]], note: word(D[i].c[k]) + '.' });
    const S = { i: N - 1, goal: N - 1 };
    for (let k = 0; k < 2; k++) {
      let hi = 0, lo = 0; D.forEach((r, i) => { if (r.c[k] > D[hi].c[k]) hi = i; if (r.c[k] < D[lo].c[k]) lo = i; });
      const v = new THREE.Vector3(); picks.push({ at: () => B[k].p, get title() { return info(Math.round(S.i), k).title; }, get rows() { return info(Math.round(S.i), k).rows; }, get note() { return info(Math.round(S.i), k).note; }, kick: 'Where it is', color: HEX[k] });
      for (const [i, w] of [[hi, 'Closest to NQ since 2021'], [lo, 'Farthest from NQ since 2021']]) picks.push({ at: () => (i > S.i ? v.set(0, 9999, 0) : spot(i, k, v)), ...info(i, k, w) });
      for (let i = 10; i < N; i += 21) picks.push({ at: () => (i > S.i ? v.set(0, 9999, 0) : spot(i, k, v)), ...info(i, k, 'That day') });
    }
    ctx.scrub({ label: 'Back in time', walk: true, n: N, value: N - 1, fmt: (i) => day(D[i].d), on: (i) => { S.goal = i; if (ctx.redraw) ctx.redraw(); } });
    const intro = !ctx.still && firstOpen('cryptopulse'); let t0 = null, seen = -1;
    window.HUB.cp = S;
    return filmed({ scene, camera, target: new THREE.Vector3(0, PHONE ? -8 : -8, 0), tags, picks,
      resize(w, h, dpr) { dust.material.uniforms.uPx.value = h * dpr * 0.36; },
      update(t, dt, cam) {
        if (t0 == null) t0 = t; const tt = t - t0;
        S.i += (S.goal - S.i) * (dt ? 1 - Math.exp(-dt * 7) : 1); if (Math.abs(S.goal - S.i) < 0.02) S.i = S.goal;
        const a = Math.floor(S.i), f = S.i - a; U.uDay.value = H.lerp(D[a].t, D[Math.min(N - 1, a + 1)].t, f); U.uTime.value = t;
        const q = intro ? H.smooth(0, 2.6, tt) : 1; U.uLift.value = Math.max(0.001, q);
        for (let k = 0; k < 2; k++) { const b = B[k]; spot(S.i, k, b.p); b.m.position.copy(b.p); b.h.position.copy(b.p); b.m.rotation.y = t * (k ? 0.35 : 0.12); b.leg.set([0, 0, 0, b.p.x, b.p.y, b.p.z]); b.l.g.attributes.iA.data.needsUpdate = true; tg[k].p.copy(b.p); tg[k].p.y += 1.7; tg[k].hide = q < 0.6; }
        const r = Math.round(S.i); if (r !== seen) { seen = r; for (let k = 0; k < 2; k++) { tg[k].v.textContent = co(D[r].c[k]); tg[k].w = null; } put('big', co(D[r].c[0])); put('bigK', r === N - 1 ? 'bitcoin with NQ, 30 days' : 'bitcoin, ' + day(D[r].d)); say(line(D[r].c[0], D[r].c[1], r === N - 1 ? '' : day(D[r].d))); }
        const ya = Math.atan2(cam.position.x, cam.position.z) + 0.95; for (const g of RT) { g.p.set(Math.sin(ya) * g.r, 0, Math.cos(ya) * g.r); g.hide = false; }
        for (const g of Y) { g.hide = g.i > S.i; spot(g.i, 0, g.p); }
      } }, { redraw: ctx.redraw, dist: 62, hw: PHONE ? 13.5 : 20, hh: PHONE ? 15.5 : 14 });
  },
};
boot(hub);
