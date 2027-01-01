/* Tide (wave 12-26, d-tide). A coast at night, seen along the beach: today is at your feet, every step away is one week back, to 2021.
 * The waterline IS the number: the further the sea reaches up the sand, the more cash the Fed leaves in the system (its assets less the
 * Treasury's cash less the reverse repo). A lamp post stands every 4 weeks, as tall as NQ was; its light is sea green when the cash had risen
 * over 13 weeks, coral when it had fallen. The straight pale line on the sand is the highest the water has been since 2021.
 * Data: nq/hubs/tide.json (Federal Reserve, New York Fed, US Treasury, NQ futures; tools/hubs/tide_build.py). Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { Grade } from './film.js?v=1';
import { table, line, years, sign, box } from './tidekit.js?v=1';

const DZ = 0.2, EVERY = 4, AMP = 2.6, POST = 0.46, TALL = 2.3, IN = '#9BEBD0', OUT = '#FF9A8F', INC = [0.24, 1.0, 0.72], OUTC = [1.0, 0.27, 0.17];
const tr = (v, d = 2) => (v / 1000).toFixed(d) + ' trillion', bn = (v) => H.int(Math.abs(v)) + ' billion', day = (d) => H.md(d) + ', ' + d.slice(0, 4);
const oneIn = (p) => (p >= 0.45 ? 'half the time' : p >= 0.05 ? 'about 1 time in ' + Math.round(1 / p) : 'less than 1 time in 20');
const wk = (n) => n + (n === 1 ? ' week' : ' weeks');

const NOISE = `
  float h2(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }`;
/* the waterline at a depth z: the weeks are read from a small texture, past the chosen week the beach runs on straight */
const SHORE = `
  uniform sampler2D uD; uniform float uN, uI, uIn, uT, uHi;
  vec4 wk(float i){ i = clamp(i, 0., uN - 1.); float a = floor(i), f = i - a; f = f * f * (3. - 2. * f); return mix(texelFetch(uD, ivec2(int(a), 0), 0), texelFetch(uD, ivec2(int(min(a + 1., uN - 1.)), 0), 0), f); }
  float idx(float z){ return min(uI + z / ${DZ.toFixed(3)}, uI); }
  float bed(float u){ return u < 0. ? u * .16 : .055 * u + .30 * smoothstep(1.1, 4.2, u) + .5 * smoothstep(4., 9., u); }`;
const LIGHT = `
  const vec3 MOON = normalize(vec3(-.40, .036, -1.)); const vec3 HAZE = vec3(.0065, .0155, .0185);
  /* the pool of light under each lamp (one every ${EVERY} weeks) */
  vec3 lamps(float u, float z){ float s = ${(DZ * EVERY).toFixed(3)}, i = idx(z), k = uN - 1. - floor((uN - 1. - i) / ${EVERY}. + .5) * ${EVERY}.; if (k > uI + .01) k -= ${EVERY}.; vec4 w = wk(k);
    float dz = z - (k - uI) * ${DZ.toFixed(3)}, d = dot(vec2(u - ${POST}, dz), vec2(u - ${POST}, dz)); vec3 c = w.b > 0. ? vec3(${INC}) : vec3(${OUTC});
    return c * w.a * exp(-d * 15.) * smoothstep(0., .5, uIn * 1.6 - .6 + z * .004); }`;

const hub = {
  id: 'tide', still: 9, clear: 0x000000,
  bloom: { strength: 0.5, radius: 0.55, threshold: 0.95 },
  orbit: { yaw: 0.36, pitch: 0.2, dist: 12, minPitch: 0.09, maxPitch: 1.15, drift: 0.05 },
  oneK: 'Now',
  one({ r, now13 }) { const l = r.study.looks.find((q) => q.back === 13 && q.fwd === 13), w = now13 >= 0 ? l.rise : l.fall;
    return 'Cash is ' + (now13 >= 0 ? 'up ' : 'down ') + bn(now13) + ' in 13 weeks. No proven edge in that: NQ was higher 13 weeks later ' + w.up + '% of the time, normally ' + l.all.up + '%, but luck alone does as well ' + oneIn(l.apart.p) + '.'; },
  async data() {
    const r = await json('../../nq/hubs/tide.json').catch(() => { throw new Error('the Fed figures did not load. Check the signal and open this page again.'); });
    const W = (r.weeks || []).map((a) => Object.fromEntries(r.cols.map((c, i) => [c, a[i]]))); if (W.length < 100) throw new Error('the Fed figures are not on file yet');
    W.forEach((w, i) => { w.nq = r.nq[i]; w.c13 = i >= 13 ? w.net - W[i - 13].net : null; });
    return { r, W, now13: W[W.length - 1].c13 };
  },
  text({ r, W }) {
    const L = W[W.length - 1], P = W[W.length - 14], st = r.study, best = st.looks.find((q) => q.back === 13 && q.fwd === 13), s = st.same;
    put('span', 'to ' + day(L.d)); put('big', '$' + (L.net / 1000).toFixed(2) + ' trillion');
    put('cap', r.headline + ' You are standing at the newest week and looking back along the beach to 2021. The further the sea comes up the sand, the more cash there is. There is a lamp every four weeks, as tall as NQ was; it burns green when the cash had grown over 13 weeks and coral when it had shrunk. The pale line is the high-water mark of ' + W.reduce((a, b) => (b.net > a.net ? b : a)).d.slice(0, 4) + '. The waterline is drawn smoothed over about a month; every number is the exact one.');
    put('find', 'Not proven. Six looks, and luck explains them all. The widest gap: after 13 weeks of rising cash NQ was higher 13 weeks later ' + best.rise.up + '% of the time (' + best.rise.n + ' weeks), after falling cash ' + best.fall.up + '% (' + best.fall.n + '). Any week: ' + best.all.up + '%. But that is only ' + best.apart.n + ' separate quarters, and on those luck alone does as well ' + oneIn(best.apart.p) + '.');
    box('tdTab').append(table(['Cash over, NQ after', 'Rising', 'Falling', 'Any', 'Luck'], st.looks.map((q) => ({ hot: q === best, c: [[q.back + ' weeks', 'then ' + wk(q.fwd)], [q.rise.up + '%', sign(q.rise.avg, 1, '%')], [q.fall.up + '%', sign(q.fall.avg, 1, '%')], [q.all.up + '%', sign(q.all.avg, 1, '%')], q.apart.p.toFixed(2)] }))));
    put('findN', 'Share of times NQ was higher, and its average move, ' + day(st.from) + ' to now. Luck = how often shuffled weeks, none overlapping, give a gap as wide; under 0.05 would be a start, and with six looks it should be under 0.01. A looser test that lets the weeks overlap says ' + best.slide_p.toFixed(3) + ' for the last row, but it counts the same months many times: do not believe that one.');
    const m = years(W.map((w) => w.d)), i0 = W.findIndex((w) => w.nq != null);
    line(box('tdLine'), { v: W.map((w) => w.net), name: 'Cash in the system', last: tr(L.net), label: 'Cash in the system from ' + tr(W[0].net) + ' in 2021 to ' + tr(L.net) + ' now' });
    line(box('tdLine'), { v: W.map((w) => w.nq), cls: 'b', name: 'NQ', last: H.int(L.nq), marks: m, h: 132, label: 'NQ from ' + H.int(W[i0].nq) + ' in October 2021 to ' + H.int(L.nq) });
    const yr = Object.entries(s.years).map(([y, v]) => y + ' ' + sign(v, 2)).join(', ');
    put('same', 'The famous chart says NQ follows this cash. Since October 2021 the two levels went opposite ways (link ' + sign(s.level, 2) + '): NQ climbed while the cash stood still. Over 13-week steps they lean the same way (' + sign(s.chg13, 2) + '), but unevenly: ' + yr + '. 1 = always together, 0 = nothing.');
    const row = (n, k, q) => { const a = L[k], c = q * (a - P[k]); return { c: [n, a < 1 ? 'under 1 billion' : a < 1000 ? bn(a) : tr(a), [sign(c) + ' billion', '', c > 0.5 ? 'up' : c < -0.5 ? 'dn' : '']] }; };
    box('tdWhy').append(table(['', 'Now', 'Effect, 13 weeks'], [row('Fed assets', 'fed', 1), row('Treasury’s cash', 'tga', -1), row('Reverse repo', 'rrp', -1), { hot: true, ...row('Cash in the system', 'net', 1) }]));
    put('now', (r.now ? 'Newer daily figures: the Treasury held ' + bn(r.now.tga) + ' on ' + H.md(r.now.tga_d) + ', so the cash is now about ' + tr(r.now.net) + ' (estimate, the Fed’s own total is from ' + H.md(L.d) + '). ' : '') + 'When the Treasury fills its account, or money parks in the reverse repo, that cash leaves the market. Bank reserves: ' + tr(L.res) + '.');
    const q = (r.cal || []).find((x) => x.k === 'quarter'), t = (r.cal || []).find((x) => x.k === 'april');
    put('next', (q ? H.md(q.d) + ' is a quarter end: money parks at the Fed for a few days. The reverse repo rose into ' + q.up + ' of the last ' + q.n + ' quarter ends, typically by ' + bn(q.med) + ', then it comes back. ' : '') + (t ? 'Tax time in ' + (t.d.slice(0, 4)) + ': between April 10 and 30 the Treasury’s cash grew in ' + t.up + ' of ' + t.n + ' years, typically by ' + bn(t.med) + '. That is the biggest regular ebb of the year.' : '') || 'No dates on file.');
    put('means', 'It is a slow background, not a signal for a day or a week. NQ did better in quarters after the cash rose, but too few quarters are on file to tell that from luck. Use it to understand the news, not to pick a side.');
    put('cannot', 'NQ prices on file start in October 2021, so this is one cycle: one bear market and one long climb. The Fed publishes on Thursday afternoon for the Wednesday before, so the newest days are missing. “Cash in the system” is a trader’s sum, not an official Fed number.');
    put('src', 'Source: ' + r.src + '. NQ is entered at the first close after publication, never earlier.');
  },
  build(ctx, { W }) {
    const scene = new THREE.Scene(), phone = innerWidth < 900, camera = new THREE.PerspectiveCamera(phone ? 40 : 34, 1, 0.1, 400), n = W.length;
    const net = W.map((w) => w.net), lo = Math.min(...net), hi = Math.max(...net), mid = (lo + hi) / 2, X = (v) => (v - mid) / ((hi - lo) / 2) * AMP * 0.5, top = Math.max(...W.map((w) => w.nq || 0)), Y = (v) => v / top * TALL;
    /* the drawn waterline is the weekly figure smoothed over about a month (a beach has no spikes); every number on the page is the exact one */
    const soft = net.map((_v, i) => { let a = 0, b = 0; for (let k = -6; k <= 6; k++) { const j = i + k; if (j < 0 || j >= n) continue; const g = Math.exp(-k * k / 6); a += net[j] * g; b += g; } return a / b; });
    const D = new Float32Array(n * 4); W.forEach((w, i) => D.set([X(soft[i]), w.nq ? Y(w.nq) : 0, w.c13 == null ? 1 : Math.sign(w.c13) || 1, w.nq ? 1 : 0], i * 4));
    const tex = new THREE.DataTexture(D, n, 1, THREE.RGBAFormat, THREE.FloatType); tex.needsUpdate = true;
    const U = { uD: { value: tex }, uN: { value: n }, uI: { value: n - 1 }, uIn: { value: 0 }, uT: { value: 0 }, uHi: { value: X(Math.max(...soft)) } };
    const shoreAt = (i) => { i = H.clamp(i, 0, n - 1); const a = Math.floor(i), b = Math.min(n - 1, a + 1), f = i - a, k = f * f * (3 - 2 * f); return D[a * 4] + (D[b * 4] - D[a * 4]) * k; };
    const bed = (u) => (u < 0 ? u * 0.16 : 0.055 * u + 0.30 * H.smooth(1.1, 4.2, u) + 0.5 * H.smooth(4, 9, u));
    /* one strip that hugs the waterline: u = metres up the beach, z = weeks. Dense near the water and near you. */
    const strip = (us, zs) => { const p = [], ix = [], m = us.length; for (const z of zs) for (const u of us) p.push(u, 0, z); for (let j = 0; j < zs.length - 1; j++) for (let i = 0; i < m - 1; i++) { const a = j * m + i; ix.push(a, a + 1, a + m, a + 1, a + m + 1, a + m); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); return g; };
    const zs = []; for (let z = 14; z > -72; z -= z > -16 ? 0.17 : 0.34) zs.push(z);
    const VS = (y) => SHORE + 'varying vec3 vW; varying float vU; void main(){ float u = position.x, z = position.z; vec4 w = wk(idx(z)); vec3 p = vec3(w.r - 2.2 * pow(1. - uIn, 2.) + u, ' + y + ', z); vU = u; vW = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }';
    const COMMON = 'varying vec3 vW; varying float vU;' + NOISE + SHORE + LIGHT + `
      float swash(float zz){ return .16 + .13 * sin(uT * .55 + ns(vec2(zz * .35, 3.)) * 9.) + .10 * (ns(vec2(zz * 1.7, uT * .05)) - .5) + .05 * ns(vec2(zz * 6., 1.)); }`;
    const sand = new THREE.Mesh(strip([-3, -1.2, -0.5, -0.2, 0, 0.2, 0.45, 0.7, 1, 1.4, 1.9, 2.5, 3.2, 4, 5, 6.5, 9, 14, 24], zs), new THREE.ShaderMaterial({ uniforms: U, side: THREE.DoubleSide, vertexShader: VS('bed(u)'), fragmentShader: COMMON + `
      void main(){ float zz = vW.z - uI * ${DZ.toFixed(3)}; vec2 p = vec2(vW.x, zz); float dist = length(cameraPosition - vW), near = exp(-dist * .075); vec3 V = normalize(cameraPosition - vW);
        float s = swash(zz), wet = 1. - smoothstep(s, s + .75 + .3 * ns(vec2(zz * .8, 7.)), vU);
        /* wind ripples in the dry sand, drawn by the low moon */
        float a = p.x * 5.5 + 2.4 * ns(p * vec2(.9, .7)) + zz * 1.1, dry = smoothstep(.5, 1.5, vU); vec2 g = vec2(cos(a * 2.), .35 * cos(a * 2. + 1.)) * .32 * dry * near + (vec2(ns(p * 2.3 + 4.), ns(p * 2.3 + 11.)) - .5) * .7;
        vec3 N = normalize(vec3(-g.x * .8, 1., -g.y * .8)); float dif = max(dot(N, normalize(vec3(-.62, .42, -.45))), 0.); float grain = .84 + .32 * h2(floor(p * 90.)) * near;
        vec3 c = vec3(.060, .072, .078) * (.10 + dif * .95) * grain; c = mix(c, c * .30, wet);
        vec3 R = reflect(-V, normalize(vec3(g * .05 * vec2(1., 1.), 1.).xzy)); float f = pow(1. - max(V.y, 0.), 3.);
        c += wet * (HAZE * 1.5 + vec3(.012, .030, .030)) * (.25 + f) + wet * vec3(.55, .80, .78) * pow(max(dot(R, MOON), 0.), 60.) * .16;
        vec3 L = lamps(vU, vW.z); c += L * (.10 + .60 * wet) * .42 * grain;
        float hw = abs(vW.x - uHi) ; c += vec3(.20, .30, .29) * (1. - smoothstep(.008, .030 + dist * .0012, hw)) * (.45 + .55 * ns(vec2(zz * 9., 2.))) * step(vU, 5.) * smoothstep(.05, .4, vU);
        c = mix(c, HAZE * .8, 1. - exp(-dist * dist * .00055)); gl_FragColor = vec4(c, 1.); }` }));
    const sea = new THREE.Mesh(strip([-60, -30, -16, -9, -6, -4, -2.8, -2, -1.4, -1, -0.7, -0.45, -0.25, -0.1, 0, 0.1, 0.2, 0.32, 0.46], zs), new THREE.ShaderMaterial({ uniforms: U, transparent: true, side: THREE.DoubleSide, vertexShader: VS('max(0., bed(u)) + .006 + .03 * sin(u * 2.2 + uT * .8 + z * .5) * smoothstep(-.6, -2.5, u)'), fragmentShader: COMMON + `
      void main(){ float zz = vW.z - uI * ${DZ.toFixed(3)}, u = vU, d = -u; float s = swash(zz); if (u > s) discard; float dist = length(cameraPosition - vW), near = exp(-dist * .05); vec3 V = normalize(cameraPosition - vW); vec2 p = vec2(vW.x, zz);
        vec2 q = p * vec2(2.6, 1.9) + vec2(uT * .16, uT * .05); float e = .12, a0 = ns(q) + .5 * ns(q * 2.7 + uT * .22), ax = ns(q + vec2(e, 0)) + .5 * ns((q + vec2(e, 0)) * 2.7 + uT * .22), az = ns(q + vec2(0, e)) + .5 * ns((q + vec2(0, e)) * 2.7 + uT * .22);
        float calm = smoothstep(-.1, 1.4, d); vec3 N = normalize(vec3(-(ax - a0) * 1.5 * calm, 1., -(az - a0) * 1.1 * calm)); vec3 R = reflect(-V, N); float f = .03 + .97 * pow(1. - max(dot(N, V), 0.), 4.);
        vec3 c = vec3(.0010, .0042, .0052) + vec3(.007, .036, .032) * exp(-max(d, 0.) * .95); c += mix(vec3(.001, .003, .005), HAZE * 1.9, exp(-max(R.y, 0.) * 5.)) * f * 1.3;
        float m = max(dot(R, MOON), 0.); c += vec3(.70, .95, .92) * (pow(m, 420.) * 1.7 + pow(m, 40.) * .035);
        c += lamps(${POST} - (u - ${POST}) * .28, vW.z) * .20 * smoothstep(-2.6, .1, u) * a0 * .8;
        /* breakers: thin crests that walk in and lie along the beach */
        float w = d * .62 + uT * .055 + 1.1 * ns(vec2(zz * .16, 1.)), ph = fract(w), id = floor(w), pat = ns(vec2(zz * .55 + id * 17., 5.)), env = smoothstep(3.6, .4, d) * smoothstep(-.1, .25, d);
        float lace = ns(p * vec2(9., 6.)) * .6 + ns(p * 21.) * .4, crest = smoothstep(.80, .985, ph) * smoothstep(1., .985, ph) + .35 * smoothstep(.25, .0, ph) * smoothstep(.45, .75, lace); crest *= .25 + 1.1 * smoothstep(.34, .66, lace); float foam = crest * env * smoothstep(.36, .72, pat) * .7;
        /* the edge of the water: a bright lip and the lace it leaves behind. This line is the number. */
        float eg = s - u; foam += smoothstep(.075, .0, eg) * (.75 + .4 * lace) + smoothstep(.55, .0, eg) * smoothstep(.42, .72, lace) * .55; foam = min(foam, 1.25);
        c = mix(c, vec3(.42, .60, .57), clamp(foam, 0., 1.)); c += lamps(u, vW.z) * foam * .16;
        c = mix(c, HAZE * .95, 1. - exp(-dist * dist * .00050)); float al = mix(.35, 1., smoothstep(s, s - .5, u)); al = max(al, clamp(foam, 0., 1.)); gl_FragColor = vec4(c, al); }` }));
    sea.renderOrder = 2; sand.frustumCulled = sea.frustumCulled = false; scene.add(sand, sea);
    /* the sky: a low moon behind thin haze, up the coast */
    const sky = new THREE.Mesh(new THREE.SphereGeometry(180, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec3 vD;' + NOISE + `void main(){ vec3 d = normalize(vD); vec3 M = normalize(vec3(-.40, .036, -1.)); float m = max(dot(d, M), 0.), y = max(d.y, 0.); float cl = ns(vec2(atan(d.x, -d.z) * 5., d.y * 26.)) * .6 + ns(vec2(atan(d.x, -d.z) * 13., d.y * 60.)) * .4;
        vec3 c = vec3(.0012, .0022, .0034) + vec3(.0065, .0155, .0185) * exp(-y * 9.); c += vec3(.045, .075, .075) * pow(m, 90.) * (.4 + .8 * cl) + vec3(.010, .020, .021) * pow(m, 12.) * cl; c += vec3(1.05, 1.18, 1.16) * smoothstep(.99976, .99985, m) * (.72 + .4 * ns(d.xy * 90.));
        vec2 g = vec2(atan(d.x, -d.z), d.y) * 110.; float st = h2(floor(g)); c += vec3(.5, .6, .62) * step(.9965, st) * smoothstep(.4, .0, length(fract(g) - .5)) * smoothstep(.05, .35, d.y) * (1. - smoothstep(.0, .5, pow(m, 20.))); gl_FragColor = vec4(c, 1.); }` }));
    sky.renderOrder = -1; sky.frustumCulled = false; scene.add(sky);

    /* the lamps and the wire that joins them: NQ */
    const posts = []; for (let i = n - 1; i >= 0; i -= EVERY) if (W[i].nq) posts.push(i); posts.reverse();
    const cut = 'if (vZ > .09) discard;', row = new THREE.Group(); scene.add(row);
    const poleM = new THREE.ShaderMaterial({ vertexShader: 'varying float vZ, vY; varying vec3 vN, vC; void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vZ = w.z; vY = position.y; vN = normal; vC = instanceColor; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'varying float vZ, vY; varying vec3 vN, vC; void main(){ ' + cut + ' float l = .25 + .75 * max(dot(normalize(vN), normalize(vec3(-.7, .3, .5))), 0.); vec3 c = vec3(.055, .075, .080) * l + vC * .55 * pow(vY, 14.) + vC * .05 * (1. - vY); gl_FragColor = vec4(c * exp(vZ * .028), 1.); }' });
    const pg = new THREE.CylinderGeometry(0.016, 0.026, 1, 8, 6); pg.translate(0, 0.5, 0); const poles = new THREE.InstancedMesh(pg, poleM, posts.length);
    const bulbM = new THREE.ShaderMaterial({ uniforms: { uSel: { value: -1 } }, vertexShader: 'varying float vZ; varying vec3 vC; void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vZ = w.z; vC = instanceColor; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: 'varying float vZ; varying vec3 vC; void main(){ ' + cut + ' gl_FragColor = vec4((vC * 2.0 + .35) * exp(vZ * .012), 1.); }' });
    const bulbs = new THREE.InstancedMesh(new THREE.SphereGeometry(0.052, 14, 10), bulbM, posts.length); poles.frustumCulled = bulbs.frustumCulled = false; row.add(poles, bulbs);
    const pts = []; for (let i = 0; i < n; i++) if (W[i].nq) pts.push(new THREE.Vector3(D[i * 4] + POST, bed(POST) + D[i * 4 + 1], i * DZ));
    const wire = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), pts.length * 2, 0.011, 5), new THREE.ShaderMaterial({ vertexShader: 'varying float vZ; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vZ = w.z; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: 'varying float vZ; void main(){ ' + cut + ' gl_FragColor = vec4(vec3(.36, .46, .47) * exp(vZ * .035), 1.); }' }));
    wire.frustumCulled = false; row.add(wire);
    const O = new THREE.Object3D(), col = new THREE.Color(); let sel = -1;
    const light = () => posts.forEach((i, k) => { const c = D[i * 4 + 2] > 0 ? INC : OUTC, on = sel < 0 ? 1 : sel === i ? 1.7 : 0.35; col.setRGB(c[0] * on, c[1] * on, c[2] * on); poles.setColorAt(k, col); bulbs.setColorAt(k, col); });
    const seat = (t) => { posts.forEach((i, k) => { const up = H.ease((t - 0.5 - (n - 1 - i) / n * 1.2) / 0.7), h = Math.max(0.001, D[i * 4 + 1] * up), y = bed(POST) - 0.02; O.scale.set(1, h, 1); O.position.set(D[i * 4] + POST, y, i * DZ); O.updateMatrix(); poles.setMatrixAt(k, O.matrix); O.scale.setScalar(Math.max(0.001, up)); O.position.y = y + h; O.updateMatrix(); bulbs.setMatrixAt(k, O.matrix); }); poles.instanceMatrix.needsUpdate = bulbs.instanceMatrix.needsUpdate = true; };
    light();

    let goal = n - 1, cur = n - 1, seated = false;
    const T = (h, c, s) => ctx.tag('<span class="dc-tag">' + h + '</span>', c, s);
    const tn = T('<b>NQ</b><i></i>', '#E8F1F0'), tw = T('<b>Cash</b><i></i>', IN), tags = [{ el: tn, p: new THREE.Vector3(), key: true }, { el: tw, p: new THREE.Vector3(), key: true }], iN = tn.querySelector('i'), iW = tw.querySelector('i');
    { const p = new THREE.Vector3(U.uHi.value, bed(U.uHi.value - D[(n - 13) * 4]) + 0.05, phone ? -0.9 : -2.2); tags.push({ el: T('<b>' + W.reduce((a, b) => (b.net > a.net ? b : a)).d.slice(0, 4) + ' high</b>', '#C5D0D8'), p, fix: true }); }
    for (const y of ['2025', '2024', '2023', '2022']) { const i = W.findIndex((w) => w.d.slice(0, 4) === y); tags.push({ el: T('<b>' + y + '</b>', '#C5D0D8'), p: new THREE.Vector3(), i }); }
    const V = new THREE.Vector3(), label = (t, cam) => { const i = Math.round(cur), w = W[i], c = w.c13 == null || w.c13 >= 0 ? IN : OUT; if (label.i !== i) { label.i = i; iN.textContent = w.nq ? H.int(w.nq) : 'from Oct 2021'; iW.textContent = '$' + (w.net / 1000).toFixed(2) + ' trillion'; tw.style.setProperty('--tag-c', c); tags[0].w = tags[1].w = null; }
      tags[0].p.set(shoreAt(cur) + POST, bed(POST) + (w.nq ? D[i * 4 + 1] : 0.4) + 0.42, 0); tags[1].p.set(shoreAt(cur - 5) - (phone ? 0.3 : 0.55), 0.02, phone ? -1.5 : -1.0);
      for (const g of tags) { if (g.fix) { g.hide = t < 1.6; g.p.y = bed(Math.max(0, U.uHi.value - shoreAt(cur - (phone ? 4 : 11)))) + 0.05; continue; } if (g.i == null) { g.hide = t < 1.6; continue; } const z = (g.i - cur) * DZ; g.hide = t < 1.6 || z > -5 || z < -36; g.p.set(shoreAt(g.i) + 1.7, 0.55, z); if (!g.hide && cam) g.hide = V.copy(g.p).project(cam).x > (phone ? 0.84 : 0.95); } };
    ctx.scrub({ label: 'Walk the beach', walk: true, n, value: n - 1, fmt: (i) => H.md(W[i].d).split(' ')[0] + ' ' + W[i].d.slice(0, 4), on: (i) => { goal = i; put('big', '$' + (W[i].net / 1000).toFixed(2) + ' trillion'); put('bigK', i === n - 1 ? 'cash in the system' : 'cash in ' + H.md(W[i].d).split(' ')[0] + ' ' + W[i].d.slice(0, 4)); if (ctx.still) { cur = i; label.i = -1; } if (ctx.redraw) ctx.redraw(); } });
    const one = document.querySelector('.hub-card > .hub-one'), sl = document.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    const picks = () => posts.filter((i) => i <= cur + 0.2 && i > cur - 190).map((i) => { const w = W[i], f = W[i + 13]; return { kick: 'Week of ' + day(w.d), title: 'NQ ' + H.int(w.nq), color: D[i * 4 + 2] > 0 ? IN : OUT, i, p: new THREE.Vector3(D[i * 4] + POST, bed(POST) + D[i * 4 + 1], (i - cur) * DZ),
      rows: [['Cash in the system', tr(w.net)], ['Its 13-week change', w.c13 == null ? '—' : sign(w.c13) + ' billion'], ['Fed assets', tr(w.fed)], ['Treasury’s cash', bn(w.tga)], ['Reverse repo', w.rrp < 1 ? 'under 1 billion' : bn(w.rrp)]].concat(f && f.nq ? [['NQ 13 weeks later', H.int(f.nq)]] : []), note: 'NQ is the price that really traded that day.' }; });
    return {
      scene, camera, target: new THREE.Vector3(phone ? -0.45 : 0.1, 0.95, -2.2), tags, picks, passes: [new Grade({ exposure: 1.75, vignette: 0.3 })], frame: phone ? { w: 1.75, h: 2.2 } : { w: 3.0, h: 2.1 },
      onPick: (it) => { sel = it ? it.i : -1; light(); poles.instanceColor.needsUpdate = bulbs.instanceColor.needsUpdate = true; },
      update(t, dt, cam) {
        cur += (goal - cur) * (dt ? 1 - Math.exp(-dt * 6) : 1); if (Math.abs(goal - cur) < 0.01) cur = goal;
        U.uI.value = cur; U.uT.value = t; U.uIn.value = H.ease(t / 2.2); row.position.z = -cur * DZ;
        if (!seated) { seat(t); seated = t > 3; } label(t, cam);
      },
    };
  },
};
boot(hub);
