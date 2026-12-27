/* Hub `newbiz` · New shops (lane d-newbiz, 12-26). Applications to start a business in the last four weeks, by state (nq/hubs/newbiz.json: US Census
 * Business Formation Statistics). The view IS the data: every grain of light is 25 applications, poured on its own state, so a heap's volume is
 * its count. Green grains = the ones Census calls likely to hire. The slider pours three years of four-week heaps. After the first pour a thin
 * rain goes on at the real pace, one second = one hour. Nothing here is typed in but state names. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { GLSL, lines, filmed, sheet } from './filmkit.js?v=4';
import { list, pct } from './nb_list.js?v=1';

const PER = 25, GR = 0.235, STEEP = 2.5;                       // applications a grain, grain spacing, heap height / radius
const NAME = { AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut', DE: 'Delaware', DC: 'Washington DC', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire', NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming' };
const MAIL = ['WY', 'DE'];                                   // many companies only register there: never called a hot spot
const BASE = '#8FB2FF', HIRE = '#6CF0AE';
const when = (y, w) => 'week ' + w + ', ' + y;
const by = (a, k) => a.slice().sort((x, y) => y[k] - x[k]);

const hub = {
  id: 'newbiz', still: 12, clear: 0x020409, bloom: { strength: 0.34, radius: 0.5, threshold: 0.55 },
  orbit: { yaw: 0, pitch: 0.66, dist: 60, minPitch: 0.3, maxPitch: 1.35, drift: 0.05 },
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
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.5, 300), S = d.states, n = S.length, F = d.frames, rnd = H.rng(1226), geo = S.map((s) => d.geo[s.s]);
    /* the ground: every state a dark plate, a little lighter where filings grew most over the year */
    const pos = [], col = [], sg = [], c0 = new THREE.Color('#0B1322'), c1 = new THREE.Color('#1E3A6B'), c2 = new THREE.Color('#1B1520'), tmp = new THREE.Color();
    S.forEach((s, i) => {
      if (s.yoy >= 0) tmp.copy(c0).lerp(c1, H.clamp(s.yoy / 30, 0, 1)); else tmp.copy(c0).lerp(c2, H.clamp(-s.yoy / 15, 0, 1));
      for (const r of geo[i].r) {
        const P = []; for (let k = 0; k < r.length; k += 2) P.push(new THREE.Vector2(r[k], r[k + 1]));
        if (P.length > 3 && P[0].distanceTo(P[P.length - 1]) < 1e-3) P.pop();
        for (const t of THREE.ShapeUtils.triangulateShape(P, [])) for (const k of t) { pos.push(P[k].x, 0, -P[k].y); col.push(tmp.r, tmp.g, tmp.b); }
        for (let k = 0; k < P.length; k++) { const a = P[k], b = P[(k + 1) % P.length]; sg.push(a.x, 0.02, -a.y, b.x, 0.02, -b.y); }
      }
    });
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); pg.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    scene.add(new THREE.Mesh(pg, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })));
    const bl = lines(new Float32Array(sg), new THREE.Color('#24406E'), 1, { a: 0.5 }); scene.add(bl.mesh);
    const ringG = new THREE.RingGeometry(0.94, 1, 72).rotateX(-Math.PI / 2), ring = new THREE.Mesh(ringG, new THREE.MeshBasicMaterial({ color: HIRE, transparent: true, opacity: 0.9, side: THREE.DoubleSide, depthTest: false })); ring.visible = false; scene.add(ring);

    /* the grains: grain number k of a state sits on the heap's surface when the heap holds k grains, so any count makes a full heap */
    const max = S.map((s, i) => Math.ceil(Math.max(...F.map((f) => f.n[i])) / PER)), N = max.reduce((a, b) => a + b, 0), RAIN = 60;
    const gp = new Float32Array((N + RAIN) * 3), gi = new Float32Array((N + RAIN) * 4);
    let q = 0;
    const R1 = (k) => GR * Math.cbrt(k * 3 / (Math.PI * STEEP));
    S.forEach((s, i) => {
      const [cx, cy] = geo[i].c;
      for (let k = 0; k < max[i]; k++, q++) {
        const r = R1(k + 0.6), u = Math.sqrt(rnd()), a = rnd() * 6.2832;
        gp.set([cx + Math.cos(a) * u * r, 0.06 + (1 - u) * r * STEEP, -cy + Math.sin(a) * u * r], q * 3); gi.set([i, k, rnd(), rnd()], q * 4);
      }
    });
    const tot = d.us.now, pick1 = () => { let x = rnd() * tot, i = 0; while (i < n - 1 && (x -= S[i].now) > 0) i++; return i; };
    for (let k = 0; k < RAIN; k++, q++) { const i = pick1(), r = R1(S[i].now / PER) * 0.4, a = rnd() * 6.2832; gp.set([geo[i].c[0] + Math.cos(a) * r, 0.1, -geo[i].c[1] + Math.sin(a) * r], q * 3); gi.set([i, -1, rnd(), rnd()], q * 4); }
    const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.BufferAttribute(gp, 3)); gg.setAttribute('aI', new THREE.BufferAttribute(gi, 4));
    const cnt = new Float32Array(n), shr = new Float32Array(n);
    const gm = new THREE.ShaderMaterial({ transparent: true, depthWrite: true,
      uniforms: { uN: { value: cnt }, uS: { value: shr }, uT: { value: 0 }, uPx: { value: 400 }, uA: { value: new THREE.Color(BASE) }, uB: { value: new THREE.Color(HIRE) }, uPick: { value: -1 }, uTop: { value: new Float32Array(max) } },
      vertexShader: `attribute vec4 aI; uniform float uN[${n}]; uniform float uS[${n}]; uniform float uTop[${n}]; uniform float uT; uniform float uPx; uniform float uPick; varying float vB; varying float vD; varying float vH;
        void main(){ int s = int(aI.x + .5); vec3 p = position; float n = uN[s], fall, size = .165; vD = uPick < -.5 || abs(uPick - aI.x) < .5 ? 1. : .3; vB = step(aI.z, uS[s]);
          if (aI.y < 0.) { float k = fract(uT / 2.5 + aI.w); fall = 1. - k; float on = smoothstep(4.4, 5., uT); p.y = 1.5 + fall * 9.; size *= on * smoothstep(0., .15, k) * smoothstep(1., .92, k); vH = 1.; }
          else { float at = .3 + 3.4 * pow(aI.y / max(uTop[s], 1.), .8) + aI.w * .35, k = clamp((uT - at) / .7, 0., 1.); p.y += (1. - k * k) * 11.; size *= step(.001, k) * smoothstep(n + .5, n - .5, aI.y); vH = smoothstep(.55, 1., aI.y / max(n, 1.)); }
          vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = size > .001 ? projectionMatrix * v : vec4(2., 2., 2., 1.); gl_PointSize = max(1.2, uPx * size / -v.z); }`,
      fragmentShader: GLSL + `uniform vec3 uA; uniform vec3 uB; varying float vB; varying float vD; varying float vH;
        void main(){ vec2 c = gl_PointCoord * 2. - 1.; c.y = -c.y; float r = dot(c, c); if (r > 1.) discard; vec3 N = vec3(c, sqrt(1. - r)), L = vec3(-.5506,.7207,.4204);
          vec3 b = mix(uA, uB, vB); float df = max(dot(N, L), 0.), sp = pow(max(dot(reflect(-L, N), vec3(0., 0., 1.)), 0.), 24.);
          vec3 x = b * b * (.16 + 1.15 * df) * (.6 + .4 * vH) + vec3(.55) * sp; gl_FragColor = vec4(film(x) * vD, 1.); }` });
    const pts = new THREE.Points(gg, gm); pts.frustumCulled = false; scene.add(pts);

    /* labels + taps */
    const top = by(S, 'now').slice(0, innerWidth < 900 ? 1 : 3).map((s) => s.s).concat('MD'), tags = [], picks = [];
    let fi = F.length - 1;
    const hOf = (i) => R1(cnt[i] || 1) * STEEP;
    S.forEach((s, i) => {
      const [x, y] = geo[i].c, key = top.includes(s.s), el = ctx.tag('', key ? BASE : '#5F7FB8', x > 12 ? 'r' : 'l'), sea = s.s === 'FL', t = { el, p: new THREE.Vector3(x, 0, -y + (sea ? 5.2 : 0)), key, i, sea, hide: true };
      tags.push(t);
      picks.push({ i, p: new THREE.Vector3(x, 0.2 + R1(s.now / PER) * STEEP * 0.4, -y), kick: 'Last 52 weeks', title: NAME[s.s], color: BASE, note: MAIL.includes(s.s) ? 'Most likely many companies that only register here.' : 'A filing is not an open shop yet.',
        rows: [['Filings', H.int(s.year)], ['Against the year before', pct(s.yoy, 1)], ['Per 1,000 people', s.per1000.toFixed(1) + ' (country ' + d.us.per1000 + ')'], ['Last 4 weeks', H.int(s.now) + (s.yoy4 == null ? '' : ', ' + pct(s.yoy4) + ' on a year before')], ['Likely to hire', H.int(s.likely) + ' of them']] });
    });
    const write = () => tags.forEach((t) => { t.el.firstChild.textContent = (t.key ? NAME[S[t.i].s] + ' ' : S[t.i].s + ' ') + H.int(F[fi].n[t.i]); t.w = null; });
    const snap = (k) => { for (let i = 0; i < n; i++) { const c = F[fi].n[i] / PER, h = F[fi].h[i] / F[fi].n[i]; cnt[i] += (c - cnt[i]) * k; shr[i] += (h - shr[i]) * k; } };
    snap(1); write();
    ctx.scrub({ label: 'Walk three years', n: F.length, value: fi, fmt: (i) => 'Wk ' + F[i].w + ', ' + F[i].y, on(i) {
      fi = i; write(); const sum = F[i].n.reduce((a, b) => a + b, 0); put('big', H.int(sum)); put('asof', 'filings, 4 weeks to ' + when(F[i].y, F[i].w)); if (ctx.still) { snap(1); ctx.redraw(); } } });
    const B = {
      scene, camera, target: new THREE.Vector3(0.2, 1.2, 1.2), tags, picks,
      onPick(it) { gm.uniforms.uPick.value = it ? it.i : -1; ring.visible = !!it; if (it) { ring.position.set(it.p.x, 0.05, it.p.z); ring.scale.setScalar(R1(cnt[it.i]) + 0.35); } },
      resize(w, h, dpr) { gm.uniforms.uPx.value = h * dpr / (2 * Math.tan(camera.fov * Math.PI / 360)); },
      update(t, dt) {
        gm.uniforms.uT.value = t; if (dt) snap(1 - Math.exp(-dt * 6));
        for (const g of tags) { g.p.y = g.sea ? 0 : hOf(g.i) + (g.key ? (S[g.i].s === 'MD' ? 5.5 : 1.2) : 0.35); g.hide = t < 3.6; }
      },
    };
    return filmed(B, { redraw: ctx.redraw, dist: 60, hw: innerWidth < 700 ? 20.4 : 23.6, hh: 15 });
  },
};
boot(hub);
