/* Hub `newbiz` · New shops (lane d-newbiz, 12-26). Applications to start a business in the last four weeks, by state (nq/hubs/newbiz.json: US Census
 * Business Formation Statistics). The view IS the data (rebuilt night-1228, looks-a): the country at night as a city model, every state a
 * tower in its own outline, one lit floor = 1,000 applications. Green windows = the share Census calls likely to hire. The slider walks three
 * years of four-week counts. A thin rain of lights falls at the real pace, one second = one hour. Nothing here is typed in but state names. */
import { boot, json, put, H, THREE } from './hubs.js?v=12';
import { filmed, sheet } from './filmkit.js?v=6';
import { studio, Grade, backdrop, mirror } from './film.js?v=1';
import { sun, hook, poster } from './look_kit.js?v=2';
import { list, pct } from './nb_list.js?v=1';

const FLOOR = 0.36, WIN = 0.4;                              // one lit floor = 1,000 filings; the width of a window
const NAME = { AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut', DE: 'Delaware', DC: 'Washington DC', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire', NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming' };
const MAIL = ['WY', 'DE'];                                   // many companies only register there: never called a hot spot
const BASE = '#8FB2FF';
const when = (y, w) => 'week ' + w + ', ' + y;
const by = (a, k) => a.slice().sort((x, y) => y[k] - x[k]);

const hub = {
  id: 'newbiz', still: 12, clear: 0x020409, bloom: { strength: 0.3, radius: 0.55, threshold: 0.7 },
  orbit: { yaw: 0.16, pitch: 0.78, dist: 74, minPitch: 0.16, maxPitch: 1.35, drift: 0.06 },
  data: () => json('../../nq/hubs/newbiz.json'),
  oneK: 'Right now',
  one(d) {
    const g = d.us;
    return H.int(g.now) + ' filings to start a business in the last four weeks of data' + (g.ago ? ', ' + Math.abs(Math.round(100 * (g.now / g.ago - 1))) + '% ' + (g.now < g.ago ? 'fewer' : 'more') + ' than a year before' : '')
      + '. Few become real shops: about ' + Math.round(d.formed.pct) + ' in 100 had a payroll within a year.';
  },
  text(d) {
    const u = d.us, md = d.states.find((s) => s.s === 'MD'), real = d.states.filter((s) => !MAIL.includes(s.s));
    put('big', H.int(u.now)); put('asof', 'filings, 4 weeks to ' + when(...d.week));
    put('yr', pct(100 * (u.year / u.year_before - 1), 1)); put('hire', Math.round(100 * u.likely / u.now) + '%'); put('formed', d.formed.pct + '%');
    put('formedK', 'Had a payroll within a year (' + d.formed.year + ' filings)');
    sheet('For the website business: a filing can mean someone who will soon need a name, a logo and a site; it is not an open shop. The likely-to-hire ones (green) are the better list: about ' + Math.round(d.formed.likely_pct)
      + ' payrolls within a year for every 100 of them. For NQ: nothing here was tested, so nothing is claimed.');
    const row = (s) => [NAME[s.s], H.int(s.year), pct(s.yoy, 1), s.per1000.toFixed(1)];
    list({ h: 'Growing fastest', p: 'Last 52 weeks against the 52 before.', head: ['State', 'Filings', 'Change', 'Per 1,000 people'], rows: by(real, 'yoy').slice(0, 6).map(row) });
    list({ h: 'Most for their size', p: 'Wyoming (' + d.states.find((s) => s.s === 'WY').per1000 + ') and Delaware (' + d.states.find((s) => s.s === 'DE').per1000 + ') are left out: most likely companies that only register there.', head: ['State', 'Filings', 'Change', 'Per 1,000 people'], rows: by(real, 'per1000').slice(0, 6).map(row) });
    if (d.md) list({ h: 'Maryland, county by county', p: 'Where the lead list is. The state: ' + H.int(md.year) + ' filings in 52 weeks, ' + pct(md.yoy, 1) + '. Counties: full year ' + d.md.year + '.', head: ['County', 'Filings', 'Since 2019'], rows: d.md.rows.slice(0, 12).map((r) => [r.k, H.int(r.n), pct(r.since19)]) });
    list({ h: 'What kind of business', p: 'Whole country, 12 months to ' + H.MON[+d.kinds.to.slice(5) - 1] + ' ' + d.kinds.to.slice(0, 4) + '.', head: ['Kind', 'Filings', 'Change'], rows: d.kinds.rows.map((r) => [r.k, H.int(r.n), pct(r.yoy, 1)]) });
    list({ h: 'What it cannot tell', p: 'Names, addresses or who already has a website: Census never gives those. A filing is a request for a tax number, and some are made only for tax or bank reasons. Weekly counts are raw: holidays and seasons move them, so compare with the same weeks a year before.' });
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.5, 400), S = d.states, n = S.length, F = d.frames, rnd = H.rng(1226), geo = S.map((s) => d.geo[s.s]), lite = ctx.lite, phone = innerWidth < 900;
    backdrop(scene, 0x070c16, 0x000000);
    scene.environment = studio(ctx.renderer, { keyK: 5, rim: 0xbfdcff, rimK: 9, fill: 0x4f78b0, fillK: 1.1, room: 0x04060b });
    const key = sun(ctx.renderer, scene, { from: [-26, 34, 16], to: [0, 0, 0], size: 24, k: 1.5, map: lite ? 1024 : 2048, soft: 3, nb: 0.05, bias: -0.0004 });
    const big = new Float32Array(n), cnt = new Float32Array(n), shr = new Float32Array(n);

    /* the country as a city model: every state a solid block of black glass in its own outline, y = 1 is its roof. The outline is drawn in a
       hair so that neighbours keep a seam between them, and the roof edge is a thin lit line */
    const P = [], N3 = [], A = [], I = [];                                        // A: state, along the wall, part (0 wall, 1 roof, 2 roof edge), growth
    const v = (x, y, z, nx, ny, nz, i, u, part, g) => { P.push(x, y, z); N3.push(nx, ny, nz); A.push(i, u, part, g); return P.length / 3 - 1; };
    S.forEach((s, i) => {
      const g = H.clamp(s.yoy / 30, -1, 1);
      for (const r of geo[i].r) {
        const R = []; for (let k = 0; k < r.length; k += 2) { const q = new THREE.Vector2(r[k], r[k + 1]); if (!R.length || q.distanceTo(R[R.length - 1]) > 0.02) R.push(q); }
        if (R.length > 3 && R[0].distanceTo(R[R.length - 1]) < 0.02) R.pop(); if (R.length < 3) continue; if (THREE.ShapeUtils.isClockWise(R)) R.reverse();
        const m = R.length, size = Math.sqrt(Math.abs(THREE.ShapeUtils.area(R))), inn = (d0) => R.map((q, k) => { const a = R[(k + m - 1) % m], b = R[(k + 1) % m], t = b.clone().sub(a).normalize(); return new THREE.Vector2(q.x - t.y * d0, q.y + t.x * d0); });
        const O = inn(Math.min(0.045, size * 0.05)), E = inn(Math.min(0.15, size * 0.16)); let u = 0;
        for (let k = 0; k < m; k++) {                                              // walls: one hard face per edge
          const a = O[k], b = O[(k + 1) % m], L = a.distanceTo(b) || 1e-4, nx = (b.y - a.y) / L, nz = (b.x - a.x) / L;
          const q = [v(a.x, 0, -a.y, nx, 0, nz, i, u, 0, g), v(b.x, 0, -b.y, nx, 0, nz, i, u + L, 0, g), v(b.x, 1, -b.y, nx, 0, nz, i, u + L, 0, g), v(a.x, 1, -a.y, nx, 0, nz, i, u, 0, g)]; I.push(q[0], q[1], q[2], q[0], q[2], q[3]); u += L;
          const e0 = E[k], e1 = E[(k + 1) % m], w = [v(a.x, 1, -a.y, 0, 1, 0, i, 0, 2, g), v(b.x, 1, -b.y, 0, 1, 0, i, 0, 2, g), v(e1.x, 1, -e1.y, 0, 1, 0, i, 1, 2, g), v(e0.x, 1, -e0.y, 0, 1, 0, i, 1, 2, g)]; I.push(w[0], w[1], w[2], w[0], w[2], w[3]);
        }
        const base = E.map((q) => v(q.x, 1, -q.y, 0, 1, 0, i, 0, 1, g)); for (const t of THREE.ShapeUtils.triangulateShape(E, [])) I.push(base[t[0]], base[t[1]], base[t[2]]);
      }
    });
    const g3 = new THREE.BufferGeometry(); g3.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g3.setAttribute('normal', new THREE.Float32BufferAttribute(N3, 3)); g3.setAttribute('aS', new THREE.Float32BufferAttribute(A, 4)); g3.setIndex(I);
    const U = { uH: { value: big }, uShr: { value: shr }, uPick: { value: -1 }, uT: { value: 0 } };
    const vHead = `attribute vec4 aS; uniform float uH[${n}]; uniform float uShr[${n}]; varying vec4 vS; varying float vY; varying float vTop; varying float vShr;`, vMain = `int si = int(aS.x + .5); float hh = uH[si]; transformed.y = position.y * hh; vS = aS; vY = transformed.y; vTop = hh; vShr = uShr[si];`;
    /* one lit floor = 1,000 filings; the green windows are the share Census calls likely to hire */
    const mat = hook(new THREE.MeshStandardMaterial({ color: 0x10161f, metalness: .75, roughness: .3, side: THREE.FrontSide }), { u: U, vHead, vMain,
      fHead: `varying vec4 vS; varying float vY; varying float vTop; varying float vShr; uniform float uPick; uniform float uT; float hw(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }`,
      fColor: `float dimS = uPick < -.5 || abs(uPick - vS.x) < .5 ? 1. : .16; if (vS.z > .5 && vS.z < 1.5) diffuseColor.rgb = vS.w >= 0. ? mix(vec3(.05,.075,.11), vec3(.11,.24,.46), vS.w) : mix(vec3(.05,.075,.11), vec3(.16,.06,.09), -vS.w); diffuseColor.rgb *= mix(.4, 1., dimS);`,
      fRough: 'if (vS.z > .5 && vS.z < 1.5) roughnessFactor = .42;',
      fGlow: `if (vS.z < .5) { float fy = vY / ${FLOOR.toFixed(3)}, fx = vS.y / ${WIN.toFixed(3)}; vec2 id = vec2(floor(fx), floor(fy)), f = vec2(fract(fx), fract(fy)); vec2 w2 = max(fwidth(vec2(fx, fy)), 1e-4); float far = clamp(max(w2.x, w2.y) * 1.1 - .2, 0., 1.);
          vec2 a2 = smoothstep(vec2(.16, .22) - w2, vec2(.16, .22) + w2, f) * smoothstep(vec2(.84, .80) + w2, vec2(.84, .80) - w2, f); float pane = mix(a2.x * a2.y, .40, far);
          float r1 = hw(id + vS.x * 17.3), r2 = hw(id * 1.7 + vS.x * 5.1 + 40.); float hire = step(r1, vShr); vec3 lamp = mix(vec3(.30,.56,1.), vec3(.0,.80,.28), mix(hire, vShr, far * .6));
          float on = mix(.16 + 1.5 * r2 * r2 * r2 + .3 * step(.93, r2), .52, far * .7) * (.55 + .45 * smoothstep(0., 5., vY)); float tw = .92 + .08 * sin(uT * (.6 + r2) + r1 * 40.); float cut = step(vY, vTop - .01) ; totalEmissiveRadiance += lamp * pane * on * tw * cut * dimS * 1.35; totalEmissiveRadiance += vec3(.45,.7,1.) * smoothstep(.09, .0, vTop - vY) * dimS * .7; }
        else if (vS.z > 1.5) totalEmissiveRadiance += vec3(.42,.68,1.) * dimS * (uPick > -.5 && dimS > .5 ? 1.8 : .62) * (1. - vS.y * .8);` });
    const city = new THREE.Mesh(g3, mat); city.frustumCulled = false; city.castShadow = city.receiveShadow = true;
    const dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); dm.onBeforeCompile = (s) => { s.uniforms.uH = U.uH; s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 aS; uniform float uH[${n}];`).replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed.y = position.y * uH[int(aS.x + .5)];'); }; city.customDepthMaterial = dm;
    const all = new THREE.Group(); all.add(city); scene.add(all);
    const mir = mirror(scene, all, { y: -0.02, r: 80, color: 0x010204, keep: 0.95, fade: 34 });
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(90, 70).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: .5 })); sea.receiveShadow = true; sea.position.y = -0.01; sea.renderOrder = 1.5; scene.add(sea);

    /* the living part: one falling light = one filing, at the real pace, one second = one hour */
    const RAIN = 60, gp = new Float32Array(RAIN * 3), gi = new Float32Array(RAIN * 3), tot = d.us.now;
    const pick1 = () => { let x = rnd() * tot, i = 0; while (i < n - 1 && (x -= S[i].now) > 0) i++; return i; };
    for (let k = 0; k < RAIN; k++) { const i = pick1(), a = rnd() * 6.2832, r = Math.sqrt(rnd()) * .5; gp.set([geo[i].c[0] + Math.cos(a) * r, 0, -geo[i].c[1] + Math.sin(a) * r], k * 3); gi.set([i, rnd(), rnd()], k * 3); }
    const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.BufferAttribute(gp, 3)); gg.setAttribute('aI', new THREE.BufferAttribute(gi, 3));
    const rain = new THREE.Points(gg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...U, uPx: { value: 400 } },
      vertexShader: `attribute vec3 aI; uniform float uH[${n}]; uniform float uT; uniform float uPx; varying float vG; varying float vA; void main(){ int s = int(aI.x + .5); vec3 p = position; float k = fract(uT / 2.5 + aI.y); p.y = uH[s] + (1. - k) * 7.; vG = step(aI.z, .28); vA = smoothstep(1.5, 2.2, uT) * smoothstep(0., .25, k) * smoothstep(1., .97, k); vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v; gl_PointSize = max(2., uPx * .17 / -v.z) * (.6 + .4 * vA); }`,
      fragmentShader: 'varying float vG; varying float vA; void main(){ vec2 c = gl_PointCoord * 2. - 1.; float r = dot(c, c); if (r > 1.) discard; gl_FragColor = vec4(mix(vec3(.45,.7,1.), vec3(.1,1.,.5), vG) * (1. - r) * vA * 1.4, 1.); }' })); rain.frustumCulled = false; rain.renderOrder = 5; scene.add(rain);

    /* labels + taps */
    const top = by(S, 'now').slice(0, phone ? 2 : 3).map((s) => s.s).concat('MD'), tags = [], picks = [];
    const named = new Set(by(S, 'now').slice(0, phone ? 14 : 22).map((s) => s.s));            // 'Labels' names the biggest; the small ones answer to a tap
    let fi = F.length - 1;
    const hOf = (i) => cnt[i] / 1000 * FLOOR;
    S.forEach((s, i) => {
      const [x, y] = geo[i].c, isKey = top.includes(s.s), el = ctx.tag('', isKey ? '#BFD6FF' : '#5F7FB8', x > 8 ? 'r' : 'l'), t = { el, p: new THREE.Vector3(x, 0, -y), key: isKey, i, hide: true };
      tags.push(t);
      const it = { i, kick: 'Last 52 weeks', title: NAME[s.s], color: BASE, note: NAME[s.s] + ' had ' + H.int(s.now) + ' filings in the last four weeks. ' + (MAIL.includes(s.s) ? 'Most likely many are companies that only register here.' : 'A filing is not an open shop yet.'),
        rows: [['Filings', H.int(s.year)], ['Against the year before', pct(s.yoy, 1)], ['Per 1,000 people', s.per1000.toFixed(1) + ' (country ' + d.us.per1000 + ')'], ['Last 4 weeks', H.int(s.now) + (s.yoy4 == null ? '' : ', ' + pct(s.yoy4) + ' on a year before')], ['Likely to hire', H.int(s.likely) + ' of them']] };
      for (const f of s.now > 9000 ? [1, .66, .33] : [1]) picks.push({ ...it, at: () => new THREE.Vector3(x, hOf(i) * f, -y) });            // a tall one can be tapped anywhere on its wall
    });
    const write = () => tags.forEach((t) => { t.el.firstChild.textContent = (t.key ? NAME[S[t.i].s] + ' ' : S[t.i].s + ' ') + H.int(F[fi].n[t.i]); t.w = null; });
    const snap = (k) => { let mv = 0; for (let i = 0; i < n; i++) { const c = F[fi].n[i], h = F[fi].h[i] / F[fi].n[i]; mv = Math.max(mv, Math.abs(c - cnt[i])); cnt[i] += (c - cnt[i]) * k; shr[i] += (h - shr[i]) * k; } return mv > 20; };
    snap(1); write(); const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    ctx.scrub({ label: 'Walk three years', n: F.length, value: fi, fmt: (i) => 'Wk ' + F[i].w + ', ' + F[i].y, on(i) {
      fi = i; write(); const sum = F[i].n.reduce((a, b) => a + b, 0); put('big', H.int(sum)); put('asof', 'filings, 4 weeks to ' + when(F[i].y, F[i].w)); if (ctx.still) { snap(1); ctx.redraw(); } } });
    const B = {
      scene, camera, target: new THREE.Vector3(-0.4, (phone ? 3 : 3.4) + poster(-6), 0.6), tags, picks, passes: [new Grade({ exposure: 1.15 })],
      onPick(it) { U.uPick.value = it ? it.i : -1; },
      resize(w, h, dpr) { rain.material.uniforms.uPx.value = h * dpr / (2 * Math.tan(camera.fov * Math.PI / 360)); },
      update(t, dt) {
        U.uT.value = calm ? 0 : t; let mv = dt ? snap(1 - Math.exp(-dt * 6)) : false;
        for (let i = 0; i < n; i++) { const g = ctx.still || calm ? 1 : H.ease((t - .1 - (geo[i].c[0] + 18) / 36 * .45) / .65); if (g < 1) mv = true; big[i] = Math.max(.03, hOf(i) * g); }      // the country rises once, west to east
        if (mv || t < 1.4) key.call();
        for (const g of tags) { g.p.y = hOf(g.i) + .25; g.hide = t < 1.2 || !(g.key || named.has(S[g.i].s)); }
      },
    };
    void mir; return filmed(B, { redraw: ctx.redraw, dist: 74, hw: phone ? 20.6 : 22, hh: phone ? 15 : 15 });
  },
};
boot(hub);
