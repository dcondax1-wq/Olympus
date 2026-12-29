/* Storm (wave 12-26, d-fear). 36 years of the VIX as ONE hurricane seen from space. Time winds inward: 1990 is the rim, one full turn is one
 * year (January at the far side, then clockwise), and the eye is today. Cloud height and whiteness ARE the number: the highest VIX close of that
 * week. Below about 13 there is no cloud at all and you see the dark sea. Data: nq/hubs/storm.json (FRED VIXCLS; tools/hubs/storm_build.py). */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { table, box, pct, long } from './fearkit.js?v=1';

const R0 = 5, RE = 0.95, YR = 52.1775, UP = 1.75, TAU = Math.PI * 2;
const tall = (v) => Math.pow(Math.max(0, (v - 11) / 72), 0.9) * UP;
const day = (d) => H.md(d) + ', ' + d.slice(0, 4);

const COMMON = `
  uniform sampler2D uD; uniform float uN, uI, uDR;
  float wk(float i){ if (i < -.5 || i > uI + .5) return 9.; i = clamp(i, 0., uN - 1.); float a = floor(i); return mix(texelFetch(uD, ivec2(int(a), 0), 0).r, texelFetch(uD, ivec2(int(min(a + 1., uN - 1.)), 0), 0).r, i - a); }
  float vix(vec2 p){ float r = length(p), f = atan(p.x, -p.y) / ${TAU.toFixed(6)}; f = f < 0. ? f + 1. : f; float t = (${R0.toFixed(1)} - r) / uDR - f, k = floor(t), m = t - k; m = m * m * (3. - 2. * m);
    return mix(wk((k + f) * ${YR}), wk((k + 1. + f) * ${YR}), m); }
  float tall(float v){ return pow(max(0., (v - 11.) / 72.), .9) * ${UP}; }
  float h2(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
  /* cloud grain, combed along the turn of the storm */
  vec2 comb(vec2 p){ float r = length(p), a = .42 * r, c = cos(a), s = sin(a); return mat2(c, -s, s, c) * p; }`;

const hub = {
  id: 'storm', still: 9, clear: 0x000000,
  bloom: { strength: 0.32, radius: 0.6, threshold: 0.86 },
  orbit: { yaw: 0.32, pitch: innerWidth < 900 ? 1.02 : 0.86, dist: 13, minPitch: 0.28, maxPitch: 1.45, drift: 0.05 },
  oneK: 'So',
  one({ r }) { const s = r.s30; const o = s.once; return 'Calm is no warning and panic is no signal. Count each storm once, from the first close above 30: the Nasdaq was higher a year later ' + o.ups + ' of ' + o.y1.n + ' times (' + o.y1.up + '%). From any day: ' + r.all.y1.up + '%.'; },
  async data() {
    const r = await json('../../nq/hubs/storm.json').catch(() => { throw new Error('the VIX history did not load. Check the signal and open this page again.'); });
    if (!r.week || r.week.length < 1000 || !r.storms) throw new Error('the VIX history is not on file yet');
    return { r };
  },
  text({ r }) {
    const s = r.s30, a = r.all, f = r.first, se = r.season, M = H.MON;
    put('span', 'close of ' + day(r.asof)); put('big', r.last.toFixed(1)); put('bigK', 'VIX, close of ' + H.md(r.asof));
    put('cap', r.band + ': fear was higher than this on ' + r.calmer_than + '% of days since 1990. The storm winds in from 1990 at the rim to today at the eye, one turn a year. The taller the cloud, the higher the VIX.');
    put('find', 'Days above 30 look like a gift: ' + pct(s.y1.avg) + ' in a year, normally ' + pct(a.y1.avg) + '. It is mostly an illusion. Long crashes hand you many days near the bottom. Count each storm once, from its first close above 30, and the year after made ' + pct(s.once.y1.avg) + ' (' + s.once.ups + ' of ' + s.once.y1.n + ' up): no better than any day.');
    box('stBands').append(table(['VIX close', 'Days', '1 month', '1 year', 'Up in a year'], [...r.bands.map((b) => ({ hot: b.name === r.band, c: [[b.name + (b.name === r.band ? ', now' : ''), b.hi ? b.lo + ' to ' + b.hi : b.lo + ' and up'], H.int(b.days), pct(b.m1.avg), pct(b.y1.avg), b.y1.up + '%'] })), { c: ['Any day', H.int(a.m1.n), pct(a.m1.avg), pct(a.y1.avg), a.y1.up + '%'] }]));
    put('findN', 'Nasdaq Composite, price only, average move after the close. The days overlap: ' + H.int(s.days) + ' days above 30 are only ' + s.spells + ' storms, so the Storm and Hurricane rows look better than they are.');
    put('calm', 'No, the opposite. After a VIX under 13 a close above 30 came within three months ' + r.to_storm.Glassy + '% of the time. For any day it is ' + r.to_storm.all + '%. Storms grow out of rough weather, not out of calm.');
    box('stTurn').append(table(['VIX close', 'Above 30 within 3 months'], [...r.bands.slice(0, 4).map((b) => ({ hot: b.name === r.band, c: [b.name + ', ' + b.lo + ' to ' + b.hi, r.to_storm[b.name] + '%'] })), { c: ['Any day', r.to_storm.all + '%'] }]));
    put('listP', 'Counted from the first close above 35, the day you could have known. ' + f.up + ' of ' + f.n + ' were higher a year later, the middle one ' + pct(f.mid) + ' (any day: ' + a.y1.up + '% higher). The worst fell another ' + Math.abs(f.worst_more) + '% first.');
    box('stList').append(table(['First close above 35', 'Peak', 'Fell further', '1 year on'], [...r.storms].reverse().map((z) => ({ c: [[z.name, H.md(z.first) + ', ' + z.first.slice(0, 4)], z.vix.toFixed(1), z.f12 == null && !z.more ? 'not so far' : z.more ? pct(z.more) : 'no', z.f12 == null ? 'too early' : pct(z.f12)] }))));
    put('listN', se.k + ' of the ' + se.n + ' peaked from ' + M[se.from - 1] + ' to ' + M[se.to - 1] + ', the cloudier side of the picture. Random dates bunch up that much ' + Math.round(100 * se.luck) + '% of the time, so do not lean on it.');
    const q = r.nq.rows;
    put('means', 'The VIX tells you how far NQ will travel, not where. With the VIX under 17 NQ moved ' + q[0].day + '% a day, above 22 it moved ' + q[2].day + '%. So the same stop, in points, is a tighter stop when the VIX is high.');
    box('stNq').append(table(['VIX close', 'NQ, a day', 'NQ, a month', 'Days'], [...q.map((z) => ({ c: [z.name, z.day + '%', pct(z.m1.avg), H.int(z.m1.n)] })), { c: ['Any day', r.nq.all.day + '%', pct(r.nq.all.m1.avg), H.int(r.nq.all.m1.n)] }]));
    put('nqN', 'NQ futures, ' + long(r.nq.from) + ' to ' + long(r.nq.to) + ', close to close. "A day" is the average size of the next move, up or down.');
    put('cannot', 'When a storm ends. Every peak here was only a peak afterwards. The Nasdaq rose about ' + Math.round(a.y1.avg) + '% a year in these 36 years, so buying almost anything looked clever. A market that does not come back, like Japan after 1989, is not in this data.');
    put('src', 'Source: Cboe VIX and Nasdaq Composite closes from the St. Louis Fed, ' + day(r.from) + ' to ' + day(r.asof) + '. The picture uses the highest close of each week.');
  },
  build(ctx, { r }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.1, 200), V = r.week, n = V.length, T = n / YR, DR = (R0 - RE) / T, w0 = Date.parse(r.w0 + 'T00:00:00Z');
    const yr0 = (w0 - Date.parse('1990-01-01T00:00:00Z')) / 864e5 / 365.25 * 1;                       // the first week starts a day or two early
    const at = (i, lift = 0) => { const t = i / YR + yr0, a = t * TAU, q = R0 - t * DR; return new THREE.Vector3(q * Math.sin(a), tall(V[Math.round(H.clamp(i, 0, n - 1))]) + lift, -q * Math.cos(a)); };
    const D = new Float32Array(n * 4); V.forEach((v, i) => { D[i * 4] = v; });
    const tex = new THREE.DataTexture(D, n, 1, THREE.RGBAFormat, THREE.FloatType); tex.needsUpdate = true;
    const U = { uD: { value: tex }, uN: { value: n }, uI: { value: n - 1 }, uDR: { value: DR }, uFlash: { value: 0 }, uHit: { value: new THREE.Vector2(99, 99) } };
    /* a polar sheet, denser than the turns */
    const nr = ctx.lite ? 130 : 210, na = ctx.lite ? 300 : 520, pos = new Float32Array((nr + 1) * na * 3), ix = [];
    for (let j = 0; j <= nr; j++) for (let i = 0; i < na; i++) { const q = j / nr * (R0 + 1.5), a = i / na * TAU, k = (j * na + i) * 3; pos[k] = q * Math.sin(a); pos[k + 2] = -q * Math.cos(a); }
    for (let j = 0; j < nr; j++) for (let i = 0; i < na; i++) { const a = j * na + i, b = j * na + (i + 1) % na; ix.push(a, a + na, b, b, a + na, b + na); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(ix);
    /* the cloud is worked out ONCE per date into a square picture seen from above (r VIX, g cloud top, b shadow): a frame only reads it, so a phone keeps its speed.
       While the date is walking a small picture is enough, the sharp one is made when it stops. */
    const HALF = R0 + 1.5, SUNV = 'const vec3 SUN = normalize(vec3(-.70, .62, .36));', rt = (px) => { const q = new THREE.WebGLRenderTarget(px, px, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, stencilBuffer: false, generateMipmaps: false }); return q; };
    const small = rt(ctx.lite ? 512 : 768), sharp = rt(ctx.lite ? 1024 : 1536), bakeCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), bakeScene = new THREE.Scene();
    const bakeM = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: U, depthTest: false, depthWrite: false, blending: THREE.NoBlending, vertexShader: 'varying vec2 vP; void main(){ vP = position.xy * ' + HALF.toFixed(2) + '; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: COMMON + SUNV + `varying vec2 vP; float puff(vec2 q){ return 1. - abs(2. * ns(q) - 1.); }
      void main(){ vec2 p = vP, c = comb(p); float v = vix(p), h = tall(v) * (.82 + .36 * ns(c * 4.2)) + smoothstep(11., 24., v) * (.10 * puff(c * 3.6) + .045 * puff(c * 9. + 3.) + .016 * puff(c * 22. + 9.));
        /* the shadow a taller cloud throws on its neighbour */
        float sh = 0.; for (int i = 1; i <= 5; i++){ float s = float(i) * .09; sh = max(sh, tall(vix(p + SUN.xz * s)) - tall(v) - s * .5); } sh = 1. - smoothstep(0., .34, sh) * .62;
        gl_FragColor = vec4(v, h, sh, ns(c * 2.3 + 5.) * .42 + ns(c * 6.1) * .30 + ns(c * 15.) * .16 + ns(p * 34.) * .12); }` }));
    bakeM.frustumCulled = false; bakeScene.add(bakeM); U.uMap = { value: sharp.texture }; let baked = -1, fine = false;
    const bake = (q) => { const R = ctx.renderer, was = R.getRenderTarget(); U.uMap.value = null; R.setRenderTarget(q); R.render(bakeScene, bakeCam); R.setRenderTarget(was); U.uMap.value = q.texture; };
    const LOOK = 'uniform sampler2D uMap; vec4 mp(vec2 p){ return texture2D(uMap, p / ' + (HALF * 2).toFixed(2) + ' + .5); }';
    const mat = new THREE.ShaderMaterial({ uniforms: { uMap: U.uMap, uFlash: U.uFlash, uHit: U.uHit }, side: THREE.DoubleSide,
      vertexShader: LOOK + 'varying vec3 vW; void main(){ vW = vec3(position.x, mp(position.xz).g, position.z); gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }',
      fragmentShader: LOOK + SUNV + `uniform float uFlash; uniform vec2 uHit; varying vec3 vW;
      void main(){ vec2 p = vW.xz; float r = length(p), e = .03; vec4 m = mp(p); float v = m.r, h = m.g, sh = m.b, f = m.a, hx = mp(p + vec2(e, 0.)).g, hz = mp(p + vec2(0., e)).g; vec3 N = normalize(vec3(-(hx - h) / e, 2.1, -(hz - h) / e));
        /* cloud scatters light: the terminator is soft, the dark side is blue, never black */
        float den = smoothstep(.0, 1., (v - 11.5) / 11. + (f - .5) * 2.1), lit = smoothstep(-.35, 1., dot(N, SUN)) * sh, hi = smoothstep(18., 46., v);
        vec3 V = normalize(cameraPosition - vW); float rim = pow(1. - max(V.y, 0.), 3.);
        vec3 sea = vec3(.004, .012, .028) + vec3(.014, .034, .062) * rim + vec3(.06, .10, .15) * pow(max(dot(reflect(-SUN, vec3(0., 1., 0.)), V), 0.), 14.);
        vec3 cl = mix(vec3(.075, .10, .165), vec3(.13, .17, .30), hi) * (.6 + .7 * f) + mix(vec3(.50, .57, .68), vec3(.86, .91, .99), hi) * lit * lit * (.46 + .85 * f);
        /* deep towers are lit from inside, the colour of lightning */
        cl += vec3(.30, .36, 1.0) * smoothstep(32., 78., v) * (.05 + .42 * (1. - lit)) * (.35 + f);
        float d = length(p - uHit); cl += vec3(.62, .70, 1.25) * uFlash * exp(-d * d * 7.) * (.35 + f);
        vec3 col = mix(sea, cl, den); float edge = smoothstep(${(R0 + 1.35).toFixed(2)}, ${(R0 + 0.1).toFixed(2)}, r); col *= edge; gl_FragColor = vec4(pow(col, vec3(.88)), 1.); }` });
    const sheet = new THREE.Mesh(g, mat); sheet.frustumCulled = false; scene.add(sheet);
    /* the eye: a bead on the newest week, and a hairline up from each named storm */
    const bead = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xB9C8FF, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending })); bead.scale.setScalar(0.62); scene.add(bead);
    const idx = r.storms.map((z) => H.clamp(Math.floor((Date.parse(z.d + 'T00:00:00Z') - w0) / 6048e5), 0, n - 1)), phone = innerWidth < 900;
    const named = r.storms.map((z, k) => ({ z, i: idx[k] })).sort((a, b) => b.z.vix - a.z.vix).filter((a, k, all) => all.slice(0, k).every((b) => at(a.i).distanceTo(at(b.i)) > 1.35)).slice(0, phone ? 3 : 7).sort((a, b) => a.i - b.i);
    const lp = []; named.forEach(({ i }) => { const a = at(i), b = at(i, 0.42); lp.push(a.x, a.y, a.z, b.x, b.y, b.z); });
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3)); const pins = new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0xB9C8FF, transparent: true, opacity: 0.6 })); scene.add(pins);
    const mk = (a, b, bare) => ctx.tag((bare ? '<span class="fr-tag is-bare">' : '<span class="fr-tag">') + (a ? '<b></b>' : '') + (b ? '<i></i>' : '') + '</span>', '#B9C8FF');
    const fill = (el, a, b) => { const x = el.querySelector('b'), y = el.querySelector('i'); if (x) x.textContent = a; if (y) y.textContent = b; return el; };
    const S = { at: n - 1, held: false, shown: 0 }, tags = named.map(({ z, i }) => ({ el: fill(mk(1, 1), z.name, z.d.slice(0, 4) + ' · ' + Math.round(z.vix)), p: at(i, 0.62), i, hide: false }));
    const now = fill(mk(1, 1), 'Today', r.last.toFixed(1)), nowP = new THREE.Vector3(); tags.push({ el: now, p: nowP });
    [['Jan', 0], ['Apr', 0.25], ['Jul', 0.5], ['Oct', 0.75]].forEach(([k, f]) => tags.push({ el: fill(mk(0, 1, true), '', k), p: new THREE.Vector3((R0 + 0.42) * Math.sin(f * TAU), 0, -(R0 + 0.42) * Math.cos(f * TAU)) }));
    const dOf = (i) => new Date(w0 + i * 6048e5 + 6 * 864e5).toISOString().slice(0, 10);
    ctx.scrub({ label: 'Walk 36 years', n, value: n - 1, walk: true, fmt: (i) => H.MON[+dOf(i).slice(5, 7) - 1] + ' ' + dOf(i).slice(0, 4) + ' · ' + (i === n - 1 ? r.last.toFixed(1) : Math.round(V[i])), on: (i, held) => { S.at = i; S.held = held !== false; ctx.redraw(); } });
    { const one = document.querySelector('.hub-card > .hub-one'), sl = document.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl); }      // the slider sits above the bottom row, as on every hub
    const hit = { t: -9 }, strike = (i, t) => { const a = at(i); U.uHit.value.set(a.x, a.z); hit.t = t; };
    let clock = 0, next = 0;
    return {
      scene, camera, target: new THREE.Vector3(0, 0.1, 0), frame: phone ? { w: R0 * 0.94, h: R0 * 0.8 } : { w: R0 * 1.12, h: R0 * 0.98 }, tags,
      picks: r.storms.map((z, k) => ({ p: at(idx[k], 0.1), k, title: z.name, kick: 'Peak ' + day(z.d), rows: [['VIX at the peak', z.vix.toFixed(1)], ['Nasdaq off its high', Math.abs(z.fall) + '%'], ['Days above 30', String(z.days30)], ['Back under 20 after', z.calm_days == null ? 'not yet' : z.calm_days + ' days'], ['A year after it first hit 35', z.f12 == null ? 'too early' : pct(z.f12)]], color: '#B9C8FF' })),
      dispose() { small.dispose(); sharp.dispose(); tex.dispose(); },
      onPick(it) { if (it && it.k != null) strike(idx[it.k], clock); },
      update(t) {
        clock = t; const calm = ctx.still, k = calm ? 1 : H.smooth(0.2, 5.2, t);
        /* the opening walks the storm in from 1990; a big one flashes once as it forms */
        const i = S.held ? S.at : S.at === n - 1 ? k * (n - 1) : S.at; U.uI.value = i;
        if (!calm && k < 1) while (next < named.length && named.some((q) => !q.done && q.i <= i)) { const q = named.find((z) => !z.done && z.i <= i); q.done = true; next++; strike(q.i, t); }
        const move = Math.abs(i - baked) > 0.01; if (move) { bake(calm ? sharp : small); baked = i; fine = !!calm; } else if (!fine) { bake(sharp); fine = true; }
        for (const g of tags) if (g.i != null) g.hide = g.i > i + 0.5 || (Math.abs(g.i - i) < 40 && i < n - 2);
        lg.setDrawRange(0, 2 * named.filter((q) => q.i <= i + 0.5).length);
        const f = t - hit.t; U.uFlash.value = f >= 0 && f < 1.1 && !calm ? Math.exp(-f * 4.2) * H.smooth(0, 0.06, f) * 1.3 : 0;
        const a = at(i); bead.position.copy(a).y += 0.06; nowP.copy(a).y += 0.12; const e = Math.round(i); fill(now, e >= n - 2 ? 'Today' : dOf(e).slice(0, 4), e >= n - 2 ? r.last.toFixed(1) : String(Math.round(V[e]))); pins.material.opacity = 0.6 * k;
      },
    };
  },
};
boot(hub);
