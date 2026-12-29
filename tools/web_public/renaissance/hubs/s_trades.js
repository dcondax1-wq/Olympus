/* Hub `trades` · Growth rings (night-1228, lane looks-a). Twenty local trades as ONE cut trunk (nq/hubs/trades.json: BLS Quarterly Census of
 * Employment and Wages, private employers). Every trade is one side of it. A ring's distance from the middle IS that year's wages bill against
 * 2014 (the pale ring), so a wide ring = a big year; a red ring = the bill shrank that year. The slider grows the trunk year by year. */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { sheet } from './filmkit.js?v=5';
import { studio, Grade, backdrop } from './film.js?v=1';
import { sun, hook, NOISE3 } from './look_kit.js?v=2';
import { list, pct } from './nb_list.js?v=1';

const DOC = document, SHORT = { 'Plumbing, heating, air': 'Plumbing, air', 'Coffee and snacks': 'Coffee', 'Home remodeling': 'Remodeling', 'Hair and beauty': 'Hair', 'Law offices': 'Lawyers' };
const by = (a, k) => a.slice().sort((x, y) => y[k] - x[k]);
const usd = (x) => '$' + H.int(x), dol = (x) => H.int(x) + ' dollars';          // the shared card drops any '$ amount'; these are public wages, so they are spelled out
const GROW = '#7CF2D4';

const hub = {
  id: 'trades', still: 12, clear: 0x000000, bloom: { strength: 0.42, radius: 0.55, threshold: 0.6 },
  orbit: { yaw: 0, pitch: 0.98, dist: 16, minPitch: 0.3, maxPitch: 1.45, drift: 0.07 },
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
    const { lite, still } = ctx, phone = innerWidth < 900, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 0.5, 260), Y = d.years, n = Y.length, tags = [], picks = [];
    let calm = still; try { calm = calm || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
    const T = by(d.trades.map((t) => ({ ...t, r: t.wages_m.map((w) => w / t.wages_m[0]), x: t.wages_m[n - 1] / t.wages_m[0] })), 'x'), N = T.length, A = phone ? 360 : 480, ST = Math.PI * 2 / N, A0 = phone ? 0.42 : 0.95, HT = 1.25;
    /* one trunk, twenty sides: the trade that grew most in front, the next ones left and right of it in turn, the slowest at the back. One unit = the wages of 2014 */
    T.forEach((t, i) => { t.a = A0 + (i & 1 ? 1 : -1) * Math.ceil(i / 2) * ST; }); const ring = T.slice().sort((p, q) => p.a - q.a), a0 = ring[0].a;
    const rad = (a, y) => { const u = (((a - a0) / ST) % N + N) % N, k = Math.floor(u) % N, f = u - Math.floor(u), e = f * f * (3 - 2 * f); return ring[k].r[y] + (ring[(k + 1) % N].r[y] - ring[k].r[y]) * e; };      // true at the middle of a side, eased to the next one
    backdrop(scene, 0x04080a, 0x000000); scene.environment = studio(ctx.renderer, { keyK: 3.4, rim: 0xc6f4ea, rimK: 7, fill: 0x5f8f8a, fillK: .4, room: 0x04070a });
    const key = sun(ctx.renderer, scene, { from: [-9, 13, 3], size: 7, k: 1.5, map: lite ? 1024 : 2048, soft: 4, nb: 0.02, bias: -0.0004 });

    /* the rings for the shader: across = the way round, down = the years */
    const rt = new Float32Array(A * n * 4); for (let y = 0; y < n; y++) for (let i = 0; i < A; i++) rt[(y * A + i) * 4] = rad(i / A * Math.PI * 2, y);
    const tex = new THREE.DataTexture(rt, A, n, THREE.RGBAFormat, THREE.FloatType); tex.needsUpdate = true;
    const U = { uR: { value: tex }, uY: { value: n - 1 }, uP: { value: -1 }, uSel: { value: new THREE.Vector2(0, 0) }, uK: { value: 1 } };

    /* the cut face and the bark are one skin: a sawn top with a small bevel, then rough bark down to the foot. The outline is the year's wages */
    const rows = [[0, 0], [1, 0], [1, 0.035], [1, 0.14], [1, 0.34], [1, 0.6], [1, 0.86], [1, HT]], RW = rows.length, pos = new Float32Array((A + 1) * RW * 3), nor = new Float32Array(pos.length), idx = [];
    const h1 = (x) => { const q = Math.sin(x * 127.1) * 43758.5453; return q - Math.floor(q); }, vn = (x, w) => { const i = Math.floor(x), f = x - i, e = f * f * (3 - 2 * f); return h1(((i % w) + w) % w + w * 7.3) * (1 - e) + h1((((i + 1) % w) + w) % w + w * 7.3) * e; };
    const rough = rows.map(([, y], k) => Array.from({ length: A + 1 }, (_, i) => { const u = (i % A) / A; return k < 2 ? 0 : k === 2 ? 0.02 : 0.05 + 0.085 * Math.pow(vn(u * 74 + Math.sin(y * 5) * 0.35, 74), 1.6) + 0.05 * vn(u * 160 + y * 3, 160) + (k === RW - 1 ? 0.05 : 0); }));
    for (let k = 0; k < RW - 1; k++) for (let i = 0; i < A; i++) { const a = k * (A + 1) + i, b = a + A + 1; if (k) idx.push(a, b, a + 1); idx.push(a + 1, b, b + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setIndex(idx);
    const edge = new Float32Array(A + 1), dir = Array.from({ length: A + 1 }, (_, i) => { const a = i / A * Math.PI * 2; return [Math.sin(a), Math.cos(a)]; });
    const shape = (y) => {
      const a = Math.floor(y), b = Math.min(n - 1, a + 1), k = y - a;
      for (let i = 0; i <= A; i++) { const q = i % A; let e = 0; for (let c = 0; c <= a; c++) e = Math.max(e, rt[(c * A + q) * 4]); edge[i] = e + (Math.max(e, rt[(b * A + q) * 4]) - e) * k + 0.03; }
      for (let r = 0; r < RW; r++) for (let i = 0; i <= A; i++) { const o = (r * (A + 1) + i) * 3, R = rows[r][0] ? edge[i] + rough[r][i] - (r === 1 ? 0.012 : 0) : 0; pos[o] = dir[i][0] * R; pos[o + 1] = -rows[r][1]; pos[o + 2] = dir[i][1] * R; }
      for (let r = 0; r < RW; r++) for (let i = 0; i <= A; i++) { const o = (r * (A + 1) + i) * 3; if (r < 2) { nor[o] = 0; nor[o + 1] = 1; nor[o + 2] = 0; continue; }
        const p = (i + A - 1) % A, q = (i + 1) % A, w = r * (A + 1), R = Math.hypot(pos[o], pos[o + 2]), dR = (Math.hypot(pos[(w + q) * 3], pos[(w + q) * 3 + 2]) - Math.hypot(pos[(w + p) * 3], pos[(w + p) * 3 + 2])) / (4 * Math.PI / A), up = r === 2 ? 0.75 : 0.12, l = Math.hypot(R, dR), nx = (dir[i][0] * R - dir[i][1] * dR) / l, nz = (dir[i][1] * R + dir[i][0] * dR) / l, m = Math.hypot(1, up); nor[o] = nx / m; nor[o + 1] = up / m; nor[o + 2] = nz / m; }
      g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true;
    };
    const wood = hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5, metalness: 0 }), { u: U, vHead: 'varying vec3 vQ;', vMain: 'vQ = position;',
      fHead: `varying vec3 vQ; uniform sampler2D uR; uniform float uY; uniform float uP; uniform vec2 uSel; uniform float uK; ${NOISE3}
        float rr(float u, int y){ float x = u * ${A.toFixed(1)}, i = floor(x); int a = int(i) % ${A}, b = (a + 1) % ${A}; return mix(texelFetch(uR, ivec2(a, y), 0).r, texelFetch(uR, ivec2(b, y), 0).r, x - i); } vec3 gGlow; float gRough;`,
      fColor: `gGlow = vec3(0.); gRough = .82; { float top = step(-.02, vQ.y), r = length(vQ.xz), an = atan(vQ.x, vQ.z), u = fract(an / 6.2831853 + 1.), px = fwidth(r) * .8 + .0012; vec3 dir = vec3(vQ.xz / max(r, .001), 0.);
          if (top > .5) {
            float ray = k3(vec3(dir.xy * 46., r * .9)), fib = k3(vec3(vQ.xz * 60., 1.)), warp = (k3(vec3(vQ.xz * 2.6, 4.)) - .5) * .05; float q = r;
            vec3 c = mix(vec3(.060, .036, .026), vec3(.022, .014, .012), smoothstep(.2, 1., ray) * .7) * (.7 + .6 * fib); gRough = .42 + .25 * fib;
            float a = rr(u, 0), core = smoothstep(a, a * .1, q); c = mix(c, vec3(.075, .044, .030) * (.7 + .5 * ray), step(q, a)); float cr = .5 + .5 * cos((q + warp) * 58.); c *= 1. - .35 * cr * step(q, a) * smoothstep(1.4, .4, fwidth(q * 58.));
            gGlow += vec3(.10, .75, .58) * core * core * .03; float l0 = smoothstep(px * 2.2, 0., abs(q - a)); gGlow += vec3(.75, 1., .95) * l0 * .7; c *= 1. - l0;
            for (int i = 1; i < ${n}; i++) { float on = clamp(uY - float(i) + 1., 0., 1.); if (on <= 0.) break; float b = rr(u, i), lo = min(a, b), hi = max(a, b), w = clamp((b - a) / .24, 0., 1.), in1 = smoothstep(lo - px, lo + px, q) * smoothstep(hi + px, hi - px, q), f = clamp((q - lo) / max(hi - lo, .001), 0., 1.);
              float ln = smoothstep(px * 2., 0., abs(q - b)), pu = exp(-pow((float(i) - uP) * 1.1, 2.));
              if (b >= a) { c = mix(c, mix(c, vec3(.018, .085, .070), .2 + .6 * w) * (.35 + .9 * f), in1 * on); gGlow += vec3(.02, .40, .30) * in1 * f * f * f * f * (.03 + .34 * w) * on * (1. + pu * .8); gGlow += vec3(.28, 1., .80) * ln * (.22 + .62 * w) * on * (1. + pu); }
              else { gGlow += vec3(1., .07, .14) * (in1 * .10 + smoothstep(px * 3., 0., abs(q - b)) * 1.2) * on; }
              a = b; }
            float sec = abs(fract((an - ${a0.toFixed(4)}) / ${ST.toFixed(5)} + .5 + ${N}.) - .0); sec = min(sec, 1. - sec) * ${ST.toFixed(5)} * r; float cut = smoothstep(px * 1.8, px * .3, sec) * step(1., r / rr(u, 0)); c *= 1. - .75 * cut; gGlow *= 1. - .6 * cut;
            if (uSel.y > 0.) { float da = abs(mod(an - uSel.x + 9.42477796, 6.2831853) - 3.14159265); float keep = smoothstep(${(ST * 0.54).toFixed(4)}, ${(ST * 0.48).toFixed(4)}, da); c *= mix(1., mix(.3, 1.25, keep), uSel.y); gGlow *= mix(1., mix(.16, 1.5, keep), uSel.y); }
            diffuseColor.rgb = c;
          } else { float v = k3(vec3(dir.xy * 30., vQ.y * 2.4)), f = k3(vec3(dir.xy * 95., vQ.y * 9.)), e = smoothstep(-.12, -.02, vQ.y); diffuseColor.rgb = mix(vec3(.014, .012, .012), vec3(.080, .058, .048), v * v) * (.55 + .8 * f); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.10, .062, .044), e * .7); gGlow += vec3(.10, .75, .58) * e * .10; } }`,
      fRough: 'roughnessFactor = gRough;', fGlow: 'totalEmissiveRadiance += gGlow * uK;' });
    const trunk = new THREE.Mesh(g, wood); trunk.castShadow = trunk.receiveShadow = true; trunk.frustumCulled = false; scene.add(trunk);

    /* the bench: black stone that takes the shadow and a little of the light */
    const floor = new THREE.Mesh(new THREE.CircleGeometry(40, 64).rotateX(-Math.PI / 2), hook(new THREE.MeshStandardMaterial({ color: 0x030505, roughness: 0.6, metalness: 0.1, envMapIntensity: 0.12 }), { vHead: 'varying vec3 vQ;', vMain: 'vQ = position;', fHead: 'varying vec3 vQ; ' + NOISE3, fColor: 'diffuseColor.rgb *= (.8 + .4 * k3(vQ * 70.)) * smoothstep(9., 2., length(vQ.xz));' }));
    floor.position.y = -HT; floor.receiveShadow = true; scene.add(floor);

    const at = (t, y, f = 1) => { const r = t.r[y] * f; return new THREE.Vector3(Math.sin(t.a) * r, 0.02, Math.cos(t.a) * r); }, logs = [];
    T.forEach((t, i) => {
      const sh = SHORT[t.k] || t.k, el = ctx.tag('', GROW, Math.sin(t.a) > 0.2 ? 'r' : ''), tg = { el, p: at(t, n - 1, 0.94), key: i < 3, hide: true }; el.firstChild.textContent = sh + ' ×' + t.x.toFixed(1); tags.push(tg); logs.push({ t, tg, sh });
      for (const f of [0.55, 0.78, 0.97]) picks.push({ i, p: at(t, n - 1, f), kick: 'Shops with staff, ' + Y[n - 1], title: t.k, color: GROW, note: 'Wages are not sales or profit.',
        rows: [['Shops', H.int(t.shops[n - 1]) + ', ' + pct(t.shops_since19) + ' since 2019'], ['Pay a worker', dol(t.pay) + ' a year'], ['Workers a shop', t.workers_shop.toFixed(1)], ['Wages, all shops', '×' + t.x.toFixed(2) + ' since ' + Y[0]], ['Wages, one average shop', dol(t.wages_shop) + ' a year'], ['In Maryland', t.md_shops ? H.int(t.md_shops) + ' shops' : 'no data'],
          [d.price.name + ', first year', (100 * d.price.first_year / t.wages_shop).toFixed(1) + '% of one shop’s wages']] });
    });
    { const el = ctx.tag(String(Y[0]), '#D8FFF6', ''); tags.push({ el, p: new THREE.Vector3(-Math.sin(A0) * 1, 0.02, -Math.cos(A0) * 1), key: true }); }

    let yr = n - 1, cur = 0, user = false, was = -1, sel = null;
    const label = () => logs.forEach((l) => { l.tg.el.firstChild.textContent = l.sh + ' ×' + l.t.r[yr].toFixed(1); l.tg.w = null; l.tg.p.copy(at(l.t, yr, 0.94)); });
    ctx.scrub({ label: 'Walk the years', n, value: n - 1, fmt: (i) => String(Y[i]), on(i) { user = true; yr = i; label(); put('big', H.int(d.trades.reduce((a, t) => a + t.shops[i], 0))); put('asof', 'shops with staff, 20 trades, ' + Y[i]); if (still) ctx.redraw(); } });
    let zx = 0, zz = 0; for (let i = 0; i < A; i++) { const r = rad(i / A * Math.PI * 2, n - 1); zx = [Math.min(zx[0] ?? 0, dir[i][0] * r), Math.max(zx[1] ?? 0, dir[i][0] * r)]; zz = [Math.min(zz[0] ?? 0, dir[i][1] * r), Math.max(zz[1] ?? 0, dir[i][1] * r)]; }
    const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    return {
      scene, camera, target: new THREE.Vector3((zx[0] + zx[1]) / 2, -0.35, (zz[0] + zz[1]) / 2), tags, picks, passes: [new Grade({ exposure: 1.2 })],
      frame: { w: (zx[1] - zx[0]) / 2 + (phone ? 0.25 : 0.6), h: (zz[1] - zz[0]) / 2 * 0.9 + (phone ? 0.65 : 0.9) },
      onPick(it) { sel = it ? T[it.i] : null; if (sel) U.uSel.value.x = sel.a; },
      update(t, dt) {
        const want = user ? yr : (calm ? n - 1 : (n - 1) * H.smooth(0.05, 1.15, t)); cur = dt && user ? cur + (want - cur) * (1 - Math.exp(-dt * 9)) : want; if (Math.abs(cur - want) < 0.002) cur = want;
        if (Math.abs(cur - was) > 1e-4) { was = cur; U.uY.value = cur; shape(H.clamp(cur, 0, n - 1)); key.call(); }
        const s = U.uSel.value, to = sel ? 1 : 0; s.y += (to - s.y) * (dt ? 1 - Math.exp(-dt * 9) : 1); if (!sel && s.y < 0.004) s.y = 0;
        U.uP.value = calm ? -9 : (t % 7) / 7 * 26 - 4;                                    // the one living thing: a slow light walks out through the years
        for (const q of logs) q.tg.hide = (!calm && t < 1) || (!q.tg.key && sel !== q.t); 
      },
      dispose() { tex.dispose(); g.dispose(); },
    };
  },
};
boot(hub);
