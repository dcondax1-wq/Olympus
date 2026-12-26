/* Hub `trades` · Growth rings (lane d-newbiz, 12-26). Twenty local trades as twenty cut logs of glass (nq/hubs/trades.json: BLS Quarterly Census of
 * Employment and Wages, private employers). A ring's distance from the middle IS that year's wages bill against 2014 (the bright core), so a wide
 * ring = a big year; a red ring = the bill shrank that year. A log's height = wages paid by one average shop. The slider grows them year by year. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { GLSL, WVERT, filmed, sheet } from './filmkit.js?v=4';
import { list, pct } from './nb_list.js?v=1';

const CORE = 0.36, UP = 1.9e-6, SHORT = { 'Plumbing, heating, air': 'Plumbing, air', 'Coffee and snacks': 'Coffee', 'Home remodeling': 'Remodeling', 'Hair and beauty': 'Hair', 'Law offices': 'Lawyers' };
const by = (a, k) => a.slice().sort((x, y) => y[k] - x[k]);
const usd = (x) => '$' + H.int(x), dol = (x) => H.int(x) + ' dollars';          // the shared card drops any '$ amount'; these are public wages, so they are spelled out
const GROW = '#7CF2D4', FELL = '#FF6B81';

const hub = {
  id: 'trades', still: 12, clear: 0x03060A, bloom: { strength: 0.3, radius: 0.5, threshold: 0.62 },
  orbit: { yaw: 0, pitch: 1.02, dist: 30, minPitch: 0.35, maxPitch: 1.4, drift: 0.07 },
  data: () => json('../../nq/hubs/trades.json'),
  oneK: 'Since 2019',
  one(d) {
    const g = by(d.trades, 'shops_since19'), w = by(d.trades, 'shops_net19');
    return g[0].k + ' grew the most: ' + Math.round(g[0].shops_since19) + '% more shops with staff than in 2019. The most new doors in plain numbers: ' + w[0].k.toLowerCase() + ', ' + H.int(w[0].shops_net19) + ' more.';
  },
  text(d) {
    const p = d.price, T = d.trades, y = d.years[d.years.length - 1], pay = by(T, 'pay');
    put('big', H.int(T.reduce((a, t) => a + t.shops[t.shops.length - 1], 0))); put('asof', 'shops with staff, 20 trades, ' + y);
    put('pay', usd(pay[0].pay)); put('payK', 'Pay a worker, highest: ' + pay[0].k.toLowerCase()); put('low', usd(pay[pay.length - 1].pay)); put('lowK', 'Lowest: ' + pay[pay.length - 1].k.toLowerCase());
    put('site', usd(p.first_year)); put('siteK', p.name + ', first year');
    sheet('For the website business: ' + p.name + ' costs ' + usd(p.setup) + ' plus ' + usd(p.monthly) + ' a month, ' + usd(p.first_year) + ' in the first year. Even in hair and beauty, among the smallest shops here, that is '
      + (100 * p.first_year / T.find((t) => t.id === '812112').wages_shop).toFixed(1) + '% of what one average shop pays in wages. Wages are not sales or profit, so this shows size, not what they would pay.');
    list({ h: 'Most new shops since 2019', p: 'Shops with staff, whole country, ' + y + '. Site = first-year price against the wages of one average shop.', head: ['Trade', 'New shops', 'Growth', 'Site'], rows: by(T, 'shops_net19').map((t) => [t.k, (t.shops_net19 > 0 ? '+' : '−') + H.int(Math.abs(t.shops_net19)), pct(t.shops_since19), (100 * p.first_year / t.wages_shop).toFixed(1) + '%']) });
    list({ h: 'Pay and size', p: 'Pay = average for one worker in a year. Wages = what one average shop pays all its workers.', head: ['Trade', 'Pay', 'Workers', 'Wages'], rows: by(T, 'pay').map((t) => [t.k, usd(t.pay), t.workers_shop.toFixed(1), usd(Math.round(t.wages_shop / 1000)) + 'k']) });
    list({ h: 'Maryland', p: 'Shops with staff in ' + y + ', where the lead list is.', head: ['Trade', 'Shops', 'Pay'], rows: by(T.filter((t) => t.md_shops), 'md_shops').map((t) => [t.k, H.int(t.md_shops), t.md_pay ? usd(t.md_pay) : 'hidden by BLS']) });
    list({ h: 'What it cannot tell', p: 'Owners who work alone are not counted, and barbers, hair and cleaning have many. Wages are in the money of each year, so part of every ring is inflation. Nothing here says who already has a website. For NQ: nothing was tested, so nothing is claimed.' });
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.5, 200), T = by(d.trades.map((t) => ({ ...t, x: t.wages_m[t.wages_m.length - 1] / t.wages_m[0] })), 'x'), Y = d.years, n = Y.length;
    const wide = innerWidth >= 900, C = wide ? 5 : 4, R = Math.ceil(T.length / C), DX = 2.72, DZ = 2.9, tags = [], picks = [], logs = [];
    const top = new Set(T.slice(0, 3).map((t) => t.id));
    const disc = new THREE.RingGeometry(0.0001, 1, 128, 1).rotateX(-Math.PI / 2), wall = new THREE.CylinderGeometry(1, 1, 1, 128, 1, true).translate(0, 0.5, 0);
    const BARK = `float bark(float a, float s){ return 1. + .030 * sin(a * 3. + s) + .018 * sin(a * 7. + s * 2.3) + .008 * sin(a * 17. + s * 5.1); }`;
    T.forEach((t, i) => {
      const r = t.wages_m.map((w) => CORE * w / t.wages_m[0]), h = t.wages_shop * UP, x = (i % C - (C - 1) / 2) * DX, z = (Math.floor(i / C) - (R - 1) / 2) * DZ, g = new THREE.Group(); g.position.set(x, 0, z); scene.add(g);
      const U = { uR: { value: new Float32Array(r) }, uY: { value: 0 }, uE: { value: CORE }, uS: { value: i * 1.7 }, uD: { value: 1 }, uG: { value: new THREE.Color(GROW) }, uF: { value: new THREE.Color(FELL) }, uH: { value: h } };
      const vs = `uniform float uE; uniform float uS; uniform float uH; varying vec3 vW; varying vec3 vN; varying float vA; varying float vQ; varying float vY; ${BARK}
        void main(){ vA = atan(position.z, position.x); vQ = length(position.xz) * uE; vY = position.y; vec3 p = vec3(position.xz * uE * bark(vA, uS), 0.).xzy; p.y = position.y * uH; vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; vN = normal; gl_Position = projectionMatrix * viewMatrix * w; }`;
      const cap = new THREE.Mesh(disc, new THREE.ShaderMaterial({ uniforms: U, side: THREE.DoubleSide, vertexShader: vs,
        fragmentShader: GLSL + `uniform float uR[${n}]; uniform float uY; uniform float uD; uniform vec3 uG; uniform vec3 uF; uniform float uE; varying vec3 vW; varying float vA; varying float vQ;
          void main(){ float px = fwidth(vQ) * .9 + .0025; vec3 g = uG * uG, x = vec3(.012, .03, .034); float core = smoothstep(uR[0], uR[0] * .2, vQ); x += g * (.03 + .42 * core * core) * step(vQ, uR[0]);
            for (int i = 1; i < ${n}; i++) { float on = clamp(uY - float(i) + 1., 0., 1.), a = uR[i-1], b = uR[i]; if (on <= 0.) break;
              if (b >= a) { float w = clamp((b - a) / .11, 0., 1.), in1 = smoothstep(a - px, a + px, vQ) * smoothstep(b + px, b - px, vQ); x = mix(x, mix(vec3(.006, .022, .030), g * .30, w * w), in1 * on); x += mix(vec3(.03, .22, .30), g * .95, w) * smoothstep(px * 1.6, 0., abs(vQ - b)) * on; }
              else { x = mix(x, uF * uF * .30, smoothstep(b - px, b + px, vQ) * smoothstep(a + px, a - px, vQ) * on); x += uF * uF * 1.6 * smoothstep(px * 2.2, 0., abs(vQ - b)) * on; } }
            float gr = n2(vec2(vA * 26., vQ * 5.)); x *= .82 + .3 * gr; vec3 V = normalize(cameraPosition - vW); x += studio(reflect(-V, vec3(0., 1., 0.)), vec3(.5, .9, .85), .3) * .05;
            gl_FragColor = vec4(film(x) * uD, 1.); }` }));
      cap.position.y = h; cap.scale.y = 0; cap.frustumCulled = false;
      const side = new THREE.Mesh(wall, new THREE.ShaderMaterial({ uniforms: U, vertexShader: vs,
        fragmentShader: GLSL + `uniform vec3 uG; uniform float uD; uniform float uH; varying vec3 vW; varying vec3 vN; varying float vA; varying float vY;
          void main(){ vec3 N = normalize(vN), V = normalize(cameraPosition - vW), g = uG * uG; float gr = n2(vec2(vA * 22., vY * uH * 2.2)), nv = max(dot(N, V), 0.);
            vec3 x = g * (.008 + .03 * gr * gr) + studio(reflect(-V, normalize(N + vec3(gr - .5, 0., gr - .5) * .5)), vec3(.4, .8, .78), .35) * .16 + g * pow(1. - nv, 3.) * .12; x += g * .30 * smoothstep(1. - .03 / max(uH, .1), 1., vY); x *= .25 + .75 * vY;
            gl_FragColor = vec4(film(x) * uD, 1.); }` }));
      side.frustumCulled = false; g.add(cap, side);
      const sh = SHORT[t.k] || t.k, el = ctx.tag('', t.x >= 2 ? GROW : '#6FA9A6'), tg = { el, p: new THREE.Vector3(x - 0.42, h * 0.55, z + CORE * t.x * 0.98), key: top.has(t.id), hide: true }; el.firstChild.textContent = sh + ' ×' + t.x.toFixed(1); tags.push(tg);
      logs.push({ t, U, r, h, i, tg, sh });
      picks.push({ i, p: new THREE.Vector3(x, h, z), kick: 'Shops with staff, ' + Y[n - 1], title: t.k, color: GROW, note: 'Wages are not sales or profit.',
        rows: [['Shops', H.int(t.shops[n - 1]) + ', ' + pct(t.shops_since19) + ' since 2019'], ['Pay a worker', dol(t.pay) + ' a year'], ['Workers a shop', t.workers_shop.toFixed(1)], ['Wages, all shops', '×' + t.x.toFixed(2) + ' since ' + Y[0]], ['In Maryland', t.md_shops ? H.int(t.md_shops) + ' shops' : 'no data'],
          [d.price.name + ', first year', (100 * d.price.first_year / t.wages_shop).toFixed(1) + '% of one shop’s wages']] });
    });
    /* a black mirror-like floor with a soft pool of light under each log */
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: { uP: { value: logs.map((l) => new THREE.Vector3(((l.i % C) - (C - 1) / 2) * DX, CORE * l.t.x, (Math.floor(l.i / C) - (R - 1) / 2) * DZ)) }, uG: { value: new THREE.Color(GROW) }, uK: { value: 0 } }, vertexShader: WVERT,
      fragmentShader: GLSL + `uniform vec3 uP[${T.length}]; uniform vec3 uG; uniform float uK; varying vec3 vW; void main(){ float s = 0.; for (int i = 0; i < ${T.length}; i++) { float q = max(length(vW.xz - uP[i].xz) - uP[i].y, 0.); s += exp(-q * 3.2) * .16; } gl_FragColor = vec4(film(uG * uG * s * uK * .22 + vec3(.0012, .0022, .003)), 1.); }` }));
    fl.position.y = -0.01; scene.add(fl);

    let yr = n - 1, cur = 0, user = false;
    const label = () => logs.forEach((l) => { l.tg.el.firstChild.textContent = l.sh + ' ×' + (l.t.wages_m[yr] / l.t.wages_m[0]).toFixed(1); l.tg.w = null; });
    ctx.scrub({ label: 'Walk the years', n, value: n - 1, fmt: (i) => String(Y[i]), on(i) { user = true; yr = i; label(); put('big', H.int(d.trades.reduce((a, t) => a + t.shops[i], 0))); put('asof', 'shops with staff, 20 trades, ' + Y[i]); if (ctx.still) ctx.redraw(); } });
    const set = (y) => { const a = Math.floor(y), b = Math.min(n - 1, a + 1), k = y - a; fl.material.uniforms.uK.value = 0.3 + 0.7 * y / (n - 1);
      for (const l of logs) { let e = 0; for (let q = 0; q <= a; q++) e = Math.max(e, l.r[q]); l.U.uE.value = (e + (Math.max(e, l.r[b]) - e) * k) + 0.012; l.U.uY.value = y; } };
    return filmed({
      scene, camera, target: new THREE.Vector3(0, 0.4, 0), tags, picks,
      onPick(it) { for (const l of logs) l.U.uD.value = !it || it.i === l.i ? 1 : 0.3; },
      update(t, dt) {
        const want = user ? yr : (n - 1) * H.smooth(0.5, 4.8, t); cur = dt && user ? cur + (want - cur) * (1 - Math.exp(-dt * 9)) : want; set(H.clamp(cur, 0, n - 1));
        for (const g of tags) g.hide = t < 4.4;
      },
    }, { redraw: ctx.redraw, dist: 30, hw: C * DX / 2 + 0.35, hh: (R * DZ / 2) * 0.92 + 0.8 });
  },
};
boot(hub);
