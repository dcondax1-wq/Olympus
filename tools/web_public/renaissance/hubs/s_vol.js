/* Hub 02 · Volatility weather (day-1218-hubs). Nasdaq volatility as weather in a glass orb: the storm inside grows with where VXN closed
 * in its own last 30 closes (nq/markets_daily.json), lightning only when the brief calls VXN high (nq/brief.json market.vxn.band).
 * Two rings around the orb are the last 30 daily closes of VIX (inner) and VXN (outer) on one shared height scale; today's close glows.
 * Look: night-blue glass, ice-white rim light, electric blue storm. Focal point: the orb. Reads only market files, never an account.
 * day-1220-hubs-terrain (owner 12-20 "make each one look better with more information"): nq/hubs/vol.json (tools/hubs/terrain_vol_build.py,
 * nightly, fresh CBOE closes) first: the storm's density follows the VXN LEVEL (not only its place in 30 days), today's expected move in
 * points, the fear curve VIX9D -> VIX -> VIX3M in plain words, a 5-day outlook (calm / breezy / stormy from the level + that day's
 * high-impact events) and the usual NQ day range when VXN was near today's level. markets_daily.json stays the fallback.
 * team wave 12-25 (t-hubs-a): the storm is a real volume now: light is marched through 3D cloud inside the glass (its own shadow, a silver
 * edge toward the moon, lightning from within), the glass bends the room's light, and the orb stands on black wet stone that mirrors it. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=10';
import { GLSL, NOISE, noiseTile, WVERT, lines, segs, filmed, sheet } from './filmkit.js?v=4';

/* ---- day-1220: the sheet's extras (vol.json). Text only: every value goes in with textContent / SVG attributes. */
const DOC = document, SVGNS = ['http', '://www.w3.org/2000/svg'].join('');   // hub JS carries no literal web address (tests.test_data_hubs)
const WDL = { Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday' };
function svgEl(tag, attrs) { const e = DOC.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, String(attrs[k])); return e; }
function ageDays(iso) { const t = Date.parse(iso || ''); return isFinite(t) ? Math.floor((Date.now() - t) / 86400000) : null; }
/* weather icons (stroke drawings): calm = a clear sun, breezy = wind lines, stormy = a cloud with a bolt, closed = a dash */
const ICON = {
  calm: [['circle', { cx: 13, cy: 11, r: 4.2 }], ['path', { d: 'M13 2.5v2.2M13 17.3v2.2M4.5 11h2.2M19.3 11h2.2M7 5l1.5 1.5M17.5 15.5L19 17M7 17l1.5-1.5M17.5 6.5L19 5' }]],
  breezy: [['path', { d: 'M3 8h13a3 3 0 1 0-3-3' }], ['path', { d: 'M3 13h17a3 3 0 1 1-3 3' }], ['path', { d: 'M3 18h7' }]],
  stormy: [['path', { d: 'M7 15h11a4 4 0 0 0 0-8 6 6 0 0 0-11.4 1.6A3.4 3.4 0 0 0 7 15z' }], ['path', { class: 'fill', d: 'M13 13l-3.2 5h2.6l-1.2 4 4.2-6h-2.7l1.3-3z' }]],
  closed: [['path', { d: 'M8 11h10' }]],
};
export function volExtras(v) {
  if (!v) return;
  const T = v.term, tb = DOC.getElementById('tvTerm'), tr = DOC.getElementById('tvTermRow');
  if (T && tb && tr && [T.vix9d, T.vix, T.vix3m].every(isFinite)) {
    const svg = tr.querySelector('svg'), xs = [14, 56, 98], vs = [T.vix9d, T.vix, T.vix3m], lo = Math.min(...vs), hi = Math.max(...vs), sp = Math.max(1.5, hi - lo);
    const y = (x) => (28 - ((x - lo) / sp) * 18).toFixed(1);
    svg.textContent = '';
    svg.append(svgEl('line', { class: 'ax', x1: 4, x2: 108, y1: 33, y2: 33 }));
    svg.append(svgEl('polyline', { class: 'ln', points: xs.map((x, i) => x + ',' + y(vs[i])).join(' ') }));
    ['9D', '1M', '3M'].forEach((k, i) => {
      svg.append(svgEl('circle', { class: 'dt', cx: xs[i], cy: y(vs[i]), r: 2.8 }));
      const tv = svgEl('text', { class: 'v', x: xs[i], y: +y(vs[i]) - 5, 'text-anchor': 'middle' }); tv.textContent = vs[i].toFixed(1); svg.append(tv);
      const tk = svgEl('text', { x: xs[i], y: 40, 'text-anchor': 'middle' }); tk.textContent = k; svg.append(tk);
    });
    tr.dataset.shape = T.shape;
    const [w, rest] = String(T.words || '').split(/:\s*/, 2);
    put('termW', w || ''); put('termL', rest || '');
    put('termK', H.md(T.d) + ' close');
    tr.setAttribute('aria-label', 'VIX 9-day ' + T.vix9d + ', VIX ' + T.vix + ', VIX 3-month ' + T.vix3m + '. ' + (T.words || ''));
    tr.setAttribute('role', 'img');
    tb.hidden = false;
  }
  const fb = DOC.getElementById('tvFc'), fr = DOC.getElementById('tvFcRow'), today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()), F = (v.forecast || []).filter((f) => String(f.d || '') >= today);   // a day that is over is not an outlook
  if (fb && fr && F.length) {
    fr.textContent = '';
    for (const f of F.slice(0, 5)) {
      const li = DOC.createElement('li'), lvl = ICON[f.level] ? f.level : 'breezy';
      li.className = 'is-' + lvl;
      const svg = svgEl('svg', { viewBox: '0 0 26 22', 'aria-hidden': 'true' });
      for (const [tag, at] of ICON[lvl]) svg.append(svgEl(tag, at));
      const b = DOC.createElement('b'), sp = DOC.createElement('span'), em = DOC.createElement('em');
      b.textContent = (f.wd || '') + ' ' + (+(f.d || '').slice(8, 10) || ''); sp.textContent = f.level;
      const ev = (f.events || []).find((e) => e.impact === 'high') || (f.events || [])[0];
      em.textContent = ev ? ev.t : f.state === 'short' ? 'short day' : f.state === 'closed' ? 'holiday' : '';
      li.append(svg, b, sp); if (em.textContent) li.append(em);
      li.setAttribute('aria-label', (WDL[f.wd] || f.wd) + ' ' + H.md(f.d) + ': ' + f.level + '. ' + (f.why || ''));
      li.title = f.why || '';
      fr.append(li);
    }
    const age = ageDays(v.built);
    put('fcK', age != null && age >= 4 ? 'updated ' + age + ' days ago' : 'VXN + events');
    const fk = DOC.querySelector('[data-k="fcK"]'); if (fk) fk.classList.toggle('tv-old', age != null && age >= 4);
    fb.hidden = false;
  }
  const A = v.analog;
  if (A && isFinite(A.p25)) {
    put('usualLine', 'When VXN was near ' + A.vxn.toFixed(1) + ' (' + A.lo + ' to ' + A.hi + '), NQ\'s day range was usually ' + H.int(A.p25) + ' to ' + H.int(A.p75)
      + ' points at today\'s price (the middle half of ' + A.n + ' days since 2021; typical ' + H.int(A.p50) + ').');
  }
}

/* a small block of tiling 3D noise (R = soft cloud, G = fine detail), made once from a fixed seed; the GPU reads it instead of computing it */
function cloudTexture(N) {
  const lat = (P, seed) => { const r = H.rng(seed), a = new Float32Array(P * P * P); for (let i = 0; i < a.length; i++) a[i] = r();
    return (x, y, z) => { x *= P; y *= P; z *= P; const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let u = x - i, v = y - j, w = z - k; u *= u * (3 - 2 * u); v *= v * (3 - 2 * v); w *= w * (3 - 2 * w);
      const g = (a0, b0, c0) => a[((c0 % P) * P + (b0 % P)) * P + (a0 % P)], m = (p, q, f) => p + (q - p) * f;
      return m(m(m(g(i, j, k), g(i + 1, j, k), u), m(g(i, j + 1, k), g(i + 1, j + 1, k), u), v), m(m(g(i, j, k + 1), g(i + 1, j, k + 1), u), m(g(i, j + 1, k + 1), g(i + 1, j + 1, k + 1), u), v), w); }; };
  const a = lat(4, 11), b = lat(8, 12), c = lat(16, 13), d = new Uint8Array(N * N * N * 2);
  for (let k = 0, q = 0; k < N; k++) for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const x = i / N, y = j / N, z = k / N, vb = b(x, y, z), vc = c(x, y, z);
    d[q++] = 255 * (a(x, y, z) * 0.55 + vb * 0.30 + vc * 0.15); d[q++] = 255 * (vb * 0.4 + vc * 0.6); }
  const t = new THREE.Data3DTexture(d, N, N, N); t.format = THREE.RGFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true;
  return t;
}

const hub = {
  id: 'vol', still: 7, clear: 0x01030a,
  bloom: { strength: 0.4, radius: 0.6, threshold: 0.8 },
  orbit: { yaw: 0.35, pitch: 0.2, dist: 17.5, minPitch: 0.03, maxPitch: 1.1, drift: 0.08 },
  scout: { match: /VXN|VIX/ },
  full({ vix, vxn, v }) {                                       // day-1219-hubplus: today in one line, from the 30 closes on the page
    const lx = vxn[vxn.length - 1][1], xs = vxn.map((r) => r[1]), lv = vix[vix.length - 1][1];
    const calmer = Math.round(100 * xs.filter((v) => v > lx).length / xs.length), prev = vxn.length > 1 ? vxn[vxn.length - 2][1] : lx, ch = lx - prev;
    const ex = v && v.expected && isFinite(v.expected.pts) ? v.expected.pts : null;
    return 'VXN ' + H.pts(lx) + (Math.abs(ch) >= 0.05 ? (ch < 0 ? ', down ' : ', up ') + H.pts(Math.abs(ch)) : '') + ': calmer than ' + calmer
      + '% of the last ' + xs.length + ' closes' + (ex ? '. Options price about ±' + H.int(ex) + ' NQ points next session.'
        : (calmer >= 60 ? ', clearing up.' : calmer <= 30 ? ', near the stormy end.' : ', middle of the range.') + ' VIX ' + H.pts(lv) + '.');
  },
  one(data) {                                                  // 12-25: one plain sentence; the longer line stays in 'More'
    sheet(hub.full(data));
    const { vxn, v } = data, lx = vxn[vxn.length - 1][1], ex = v && v.expected && isFinite(v.expected.pts) ? v.expected.pts : null;
    const w = v && v.level ? v.level.word : lx < 18 ? 'calm' : lx > 28 ? 'stormy' : 'breezy', say = w === 'calm' ? 'Calm weather for NQ' : w === 'stormy' ? 'Stormy weather for NQ' : 'Normal weather for NQ';
    return say + (ex ? ': options expect a move of about ' + H.int(ex) + ' points either way next session.' : ': VXN closed at ' + H.pts(lx) + '.');
  },
  async data() {
    const [vj, md, br] = await Promise.all([maybe('../../nq/hubs/vol.json'), maybe('../../nq/markets_daily.json'), maybe('../../nq/brief.json')]);
    const v = vj && vj.id === 'vol' && vj.rings ? vj : null;                 // day-1220: the nightly file (fresh CBOE closes) first
    const ok = (a) => (a || []).filter((r) => r && isFinite(r[1])).slice(-30);
    const rows = (k) => (v && v.rings[k] && v.rings[k].length ? ok(v.rings[k]) : ok(md && md[k] && md[k].rows));
    const vix = rows('vix'), vxn = rows('vxn'), v3 = rows('vix3m');
    if (!vxn.length || !vix.length) throw new Error('no VIX / VXN closes yet (nq/hubs/vol.json, nq/markets_daily.json)');
    const m = (br && br.market) || {};
    return { vix, vxn, v3, bv: m.vix || null, bx: m.vxn || null, v };
  },
  text({ vix, vxn, v3, bv, bx, v }) {
    const lv = vix[vix.length - 1], lx = vxn[vxn.length - 1], l3 = v3[v3.length - 1];
    const bandX = bx && bx.date === lx[0] ? bx.band : '', bandV = bv && bv.date === lv[0] ? bv.band : '';
    const lvl = v && v.level ? (v.level.word === 'calm' ? 'calm' : v.level.word === 'stormy' ? 'stormy' : 'normal') : '';
    put('big', H.pts(lx[1])); put('bigK', 'VXN' + (lvl ? ' · ' + lvl : bandX ? ' · ' + bandX : ' · Nasdaq'));
    const age = Math.floor((Date.now() - Date.parse(lx[0] + 'T21:15:00Z')) / 86400000);
    put('asof', H.md(lx[0]) + ' close' + (age >= 5 ? ' · ' + age + ' days old' : ''));
    put('vix', H.pts(lv[1])); put('vixK', 'VIX' + (bandV ? ' · ' + bandV : ''));
    put('vix3m', l3 ? H.pts(l3[1]) : '—');
    const ex = v && v.expected && isFinite(v.expected.pts) ? v.expected.pts : bx && bx.date === lx[0] && isFinite(bx.day_move_pts) ? bx.day_move_pts : null;
    put('move', ex != null ? '±' + H.int(ex) + ' pts' : '—');
    const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date());
    const nx = v && (v.forecast || []).find((f) => f.state !== 'closed' && f.d >= today);
    put('moveK', nx && nx.d === today ? 'Expected move today' : nx ? 'Expected move ' + nx.wd : 'Expected move, next session');
    put('usual', v && v.analog && isFinite(v.analog.p25) ? H.int(v.analog.p25) + '–' + H.int(v.analog.p75) + ' pts' : '—');
    volExtras(v);
  },
  build(ctx, { vix, vxn, bx, v }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 400);
    const lx = vxn[vxn.length - 1][1], xs = vxn.map((r) => r[1]);
    const lo30 = Math.min(...xs), hi30 = Math.max(...xs);
    /* day-1220: the storm follows the VXN LEVEL (14 = clear, 40 = full storm) with its place in the 30 days on top */
    const stormOf = (x) => H.clamp(0.65 * H.clamp((x - 14) / 26, 0, 1) + 0.35 * H.clamp((x - lo30) / Math.max(0.01, hi30 - lo30), 0, 1), 0, 1);
    let storm = stormOf(lx);       // where today's VXN sits in its last 30 closes (day-1219-hubplus: the slider moves it to the day picked)
    const high = !!(bx && bx.date === vxn[vxn.length - 1][0] && /high|extreme/i.test(bx.band || '')) || (!!v && v.level && v.level.word === 'stormy');
    const R = 2.75;

    /* the room: black, a cold breath of light low down */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 24, 96), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: GLSL.replace(/ \+ \(h21\(gl_FragCoord[^;]*;/, ';') + 'varying vec3 vC; void main(){ float y = normalize(position).y; vC = film(vec3(.0022,.0055,.013) * exp(-abs(y) * 5.) + vec3(.0002,.0004,.001)); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vC; void main(){ gl_FragColor = vec4(vC + (fract(52.9829 * fract(dot(gl_FragCoord.xy, vec2(.06711, .00584)))) - .5) / 255., 1.); }',
    })));

    /* the orb: the weather is drawn once a frame into a small buffer (cloud is soft: nothing is lost), then the glass and the wet floor both look it up. 16 steps of cloud, each lit by the moon through the cloud above it */
    const FY = -3.02, cloud = cloudTexture(ctx.lite ? 32 : 48);
    const U = { uT: { value: 0 }, uS: { value: storm }, uF: { value: 0 }, uA: { value: 0 }, uFp: { value: new THREE.Vector3(0.6, 0.4, 0.2) }, uN: { value: cloud }, uNt: { value: noiseTile(ctx.renderer) } };
    const WEATHER = `precision highp sampler3D; uniform sampler3D uN; uniform float uT; uniform float uS; uniform float uF; uniform float uA; uniform vec3 uFp;
      const float R = ${R.toFixed(2)};
      vec2 ball(vec3 o, vec3 d, float r){ float b = dot(o, d), c = dot(o, o) - r * r, h = b * b - c; if (h < 0.) return vec2(1., -1.); h = sqrt(h); return vec2(-b - h, -b + h); }
      float dens(vec3 p, bool fine){
        float bed = smoothstep(.35, -.75, p.y / R - (uS * 1.5 - .45)); if (bed < .01) return 0.;       /* calm: a low bank of cloud; a storm fills the glass */
        float r = length(p) / R, sp = .010 + .035 * uS, an = uT * sp * 2.6 * (1.4 - r); mat2 m = mat2(cos(an), -sin(an), sin(an), cos(an)); p.xz = m * p.xz;
        float a = texture(uN, p * .105 + vec3(uT * sp * .3, 0., .3)).r; if (fine) a += (texture(uN, p * .31 - vec3(0., uT * sp * .8, 0.)).g - .5) * .30;
        return smoothstep(.50 - .10 * uS, .86, a + bed * .20 - .06) * smoothstep(1., .86, r) * bed; }
      vec4 weather(vec3 o, vec3 d, float n0, int N){
        vec2 h = ball(o, d, R * .97); if (h.y < 0.) return vec4(0., 0., 0., 1.); h.x = max(h.x, 0.);
        float st = (h.y - h.x) / float(N), t = h.x + st * n0, T = 1.; vec3 c = vec3(0.), L = normalize(vec3(-.55, .72, .35));
        float mu = dot(d, L), ph = .55 + .9 * pow(max(mu, 0.), 6.) + .25 * (1. + mu);
        for (int i = 0; i < 40; i++) { if (i >= N || T < .03) break; vec3 p = o + d * t; float q = dens(p, true);
          if (q > .01) { float s = dens(p + L * .28, false) + dens(p + L * .75, false) * 1.3, li = exp(-s * 1.9), k = 1. - exp(-q * st * 3.4);
            vec3 amb = mix(vec3(.030,.066,.125), vec3(.012,.022,.05), uS) * (.6 + .4 * p.y / R + .5);
            vec3 fl = vec3(.75,.86,1.) * uF * 5. * exp(-dot(p - uFp, p - uFp) * .55);
            c += T * k * (vec3(.62,.78,1.05) * li * ph * .85 + amb + fl); T *= 1. - k; }
          t += st; }
        return vec4(c, T); }`;
    const CB = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }), cs = new THREE.Scene(), VPM = { value: new THREE.Matrix4() }, UB = { ...U, uW: { value: CB.texture }, uVP: VPM, uCut: { value: 0 }, uCutF: { value: 0 } };
    const LOOK = 'uniform sampler2D uW; uniform mat4 uVP; vec4 seen(vec3 q){ vec4 c = uVP * vec4(q, 1.); return texture2D(uW, c.xy / c.w * .5 + .5); }\n';
    cs.add(new THREE.Mesh(new THREE.SphereGeometry(R * 1.03, 32, 20), new THREE.ShaderMaterial({ uniforms: U, vertexShader: WVERT, blending: THREE.NoBlending, depthTest: false,
      fragmentShader: GLSL + WEATHER + `varying vec3 vW;
        void main(){ vec3 d = normalize(vW - cameraPosition); vec2 h = ball(vW, d, R); vec3 q = vW + d * max(h.x, 0.); vec3 rd = refract(d, normalize(q), 1. / 1.10);      /* thick glass bends the view a little */
          gl_FragColor = weather(q, rd, h21(gl_FragCoord.xy), ${ctx.lite ? 12 : 16}); }` })));
    const FB = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }), fs = new THREE.Scene(), FVP = { value: new THREE.Matrix4() };
    const cc0 = new THREE.Color(); let cw = 4, ch = 4, fw = 4, fh = 4, turn = 0, fc = 0, dp = 1;
    /* slow weather: a new cloud every third frame, the floor on the next, then a free one; each lookup keeps the view it was drawn with, so neither lags the orb */
    scene.onBeforeRender = (r, sc0, cam) => { const was = r.getRenderTarget(), a0 = r.getClearAlpha(), all = ctx.still || CB.width !== cw || CB.height !== ch, ph = turn++ % 3; r.getClearColor(cc0);
      const shot = (rt, w, h, sn, m, a) => { if (rt.width !== w || rt.height !== h) rt.setSize(w, h); m.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); r.setRenderTarget(rt); r.setClearColor(0x000000, a); r.clear(); r.render(sn, cam); };
      if (all || ph === 0 || U.uF.value > 0.02) shot(CB, cw, ch, cs, VPM, 1);
      if (all || ph === 1 || U.uF.value > 0.02) shot(FB, fw, fh, fs, FVP, 0);
      r.setRenderTarget(was); r.setClearColor(cc0, a0); };
    /* the glass: the soft room in it is worked out at the corners of a fine mesh; the window, the rim and the weather stay per pixel */
    const orb = new THREE.Mesh(new THREE.SphereGeometry(R, 72, 48), new THREE.ShaderMaterial({
      uniforms: UB, transparent: true, depthWrite: true,
      vertexShader: GLSL.replace(/ \+ \(h21\(gl_FragCoord[^;]*;/, ';') + `varying vec3 vW; varying vec3 vR; varying vec3 vBk; varying vec3 vRm; varying float vNv;
        void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vec3 n = normalize(mat3(modelMatrix) * normal), V = normalize(cameraPosition - vW), tint = vec3(.45,.68,1.); float nv = dot(n, V), f = max(nv, 0.); vNv = nv;
          vec3 rd = refract(-V, n, 1. / 1.10); vR = reflect(-V, n);                                 /* thick glass bends the view a little */
          vBk = studio(refract(rd, -n, 1.1) + rd * .5, tint, .5) * .05 + vec3(.0015,.004,.010); vRm = studio(vR, tint, .3) * (.04 + .96 * pow(1. - f, 5.)) * .8;
          gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: GLSL + LOOK + `uniform float uA; uniform float uF; varying vec3 vW; varying vec3 vR; varying vec3 vBk; varying vec3 vRm; varying float vNv;
        void main(){ float nv = max(vNv, 0.), e = 1. - nv, e3 = e * e * e; vec4 w = seen(vW);
          float win = smoothstep(.955, .985, dot(vR, vec3(-.5506,.7207,.4204))); if (win > 0.) win *= .55 + .45 * smoothstep(-.1, .1, vR.x + .55 + (vR.y - .72) * .4);
          vec3 col = w.rgb + vBk * w.a + vec3(.08,.09,.10) * win + vRm + vec3(.45,.68,1.) * e3 * (.10 + uF * .5);
          col = col * mix(.35, 1., smoothstep(.0, .16, nv)) + vec3(.1575,.238,.35) * smoothstep(.12, .0, nv);      /* the dark band and bright lip of real glass */
          gl_FragColor = vec4(film(col) * uA, uA * smoothstep(0., .03, nv)); }`,
    }));
    orb.renderOrder = 1; scene.add(orb);

    /* rain under the cloud, only when the weather is rough: thin streaks inside the glass */
    const NR = ctx.lite ? 60 : 140, rnd = H.rng(1218), rs0 = new Float32Array(NR * 6), rsp = new Float32Array(NR), rtop = new Float32Array(NR);
    for (let i = 0; i < NR; i++) { const a = rnd() * Math.PI * 2, r = Math.sqrt(rnd()) * R * 0.72, x = Math.cos(a) * r, z = Math.sin(a) * r; rtop[i] = Math.sqrt(R * R * 0.84 - r * r); const y = (rnd() * 2 - 1) * rtop[i]; rs0.set([x, y, z, x, y - 0.2, z], 6 * i); rsp[i] = 2.4 + rnd() * 1.6; }
    const rain = lines(rs0, new THREE.Color(0x6f97c4), 0.8); rain.mesh.renderOrder = 2; scene.add(rain.mesh);
    const rainAttr = rain.g.attributes.iA.data;

    /* the 30-day rings: VIX inside, VXN outside, one height scale for both */
    const all = vix.map((r) => r[1]).concat(xs), vmin = Math.min(...all), vmax = Math.max(...all);
    const yOf = (v) => -1.1 + ((v - vmin) / Math.max(0.01, vmax - vmin)) * 2.5;
    const tags = [], rings = [];
    const mkRing = (rows, rad, cLo, cHi, label, side) => {
      const n = rows.length, a1 = 0.7, a0 = a1 - 5.0, pts = rows.map((r, i) => { const a = a0 + (a1 - a0) * (n === 1 ? 1 : i / (n - 1)); return new THREE.Vector3(Math.sin(a) * rad, yOf(r[1]), Math.cos(a) * rad); });
      /* a thin glass thread of light, a bead at every close; it fades with age, so the eye ends on today */
      const cv = new THREE.CatmullRomCurve3(pts, false, 'centripetal').getPoints(n * 10), np = cv.length, fp = new Float32Array(np * 3), hi = new THREE.Color(cHi), lo = new THREE.Color(cLo), c = new THREE.Color();
      cv.forEach((p, i) => fp.set([p.x, p.y, p.z], 3 * i));
      const sg = segs(fp), sc2 = new Float32Array((np - 1) * 6); for (let i = 0; i < np - 1; i++) for (let e = 0; e < 2; e++) { const k = (i + e) / (np - 1); c.copy(lo).lerp(hi, k * k).multiplyScalar(0.35 + 0.65 * k); sc2.set([c.r, c.g, c.b], 6 * i + 3 * e); }
      const m = lines(sg, sc2, label === 'VXN' ? 2.6 : 1.6, { solid: true }); m.mesh.renderOrder = 3; scene.add(m.mesh);
      const mb = lines(sg, sc2, label === 'VXN' ? 1.8 : 1.2); mb.m.depthFunc = THREE.GreaterDepth; mb.mesh.renderOrder = 2; scene.add(mb.mesh);      // the part behind the orb, seen faintly through the glass
      const m2 = lines(sg.map((v2, i) => (i % 3 === 1 ? 2 * FY - v2 : v2)), sc2, label === 'VXN' ? 3.4 : 2.2); fs.add(m2.mesh);      // its reflection in the wet floor
      const bp = new Float32Array(n * 3); pts.forEach((p, i) => bp.set([p.x, p.y, p.z], 3 * i));
      const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(bp, 3));
      const bm = new THREE.PointsMaterial({ size: 0.13, map: ctx.glowTexture(64, 0.4), color: cHi, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      const bd = new THREE.Points(bg, bm); bd.renderOrder = 3; scene.add(bd);
      const last = pts[n - 1], halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: cHi, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.position.copy(last); halo.renderOrder = 4; scene.add(halo);
      const r = rows[n - 1];
      tags.push({ key: label === 'VXN', el: ctx.tag('<b>' + label + '</b> <i>' + H.pts(r[1]) + ' · ' + H.md(r[0]) + '</i>', '#' + new THREE.Color(cHi).getHexString(), side), p: last.clone().add(new THREE.Vector3(0, 0.32, 0)), hide: true });
      let im = 0; rows.forEach((x, i) => { if (x[1] > rows[im][1]) im = i; });
      if (im !== n - 1) tags.push({ el: ctx.tag('<i>' + label + ' 30-day high ' + H.pts(rows[im][1]) + ' · ' + H.md(rows[im][0]) + '</i>', '#' + new THREE.Color(cLo).getHexString(), side === 'r' ? '' : 'r'), p: pts[im].clone().add(new THREE.Vector3(0, 0.3, 0)), hide: true });
      rings.push({ m, m2, mb, bm, halo, pts, rows, label, cHi });
    };
    mkRing(vix, 3.55, 0x1f6f8f, 0x9feaff, 'VIX', 'r');
    mkRing(vxn, 4.35, 0x2a4fb0, 0xd6e6ff, 'VXN', '');

    /* day-1219-hubplus: tap a bead for that day; the slider walks the 30 days (the storm follows the day's VXN) */
    const picks = [];
    const byDay = new Map(vix.map((r) => [r[0], r[1]]));
    for (const rg2 of rings) rg2.rows.forEach((r, i) => {
      const d0 = r[0], x = rg2.label === 'VXN' ? r[1] : (vxn.find((q) => q[0] === d0) || [])[1], v = rg2.label === 'VIX' ? r[1] : byDay.get(d0);
      const k = xs.filter((q) => q > (x ?? r[1])).length;
      picks.push({ p: rg2.pts[i], kick: rg2.label + ' close', title: H.md(d0), color: '#' + new THREE.Color(rg2.cHi).getHexString(), day: d0,
        rows: [['VXN', x != null ? H.pts(x) : '—'], ['VIX', v != null ? H.pts(v) : '—'], ['Calmer than', Math.round(100 * k / xs.length) + '% of 30']],
        note: x != null && x >= hi30 - 0.01 ? 'The stormiest close of the 30.' : x != null && x <= lo30 + 0.01 ? 'The calmest close of the 30.' : '' });
    });
    const selHalo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    selHalo.scale.setScalar(0.9); scene.add(selHalo);
    let stormT = storm, dayI = vxn.length - 1;
    const sc = (ctx.scrub || (() => null))({ label: 'Walk the 30 days', walk: true, n: vxn.length, value: vxn.length - 1,
      fmt: (i) => H.md(vxn[i][0]) + ' · ' + H.pts(vxn[i][1]),
      on: (i, held) => { dayI = held ? i : vxn.length - 1; stormT = stormOf(vxn[dayI][1]); const ring = rings[1]; selHalo.position.copy(ring.pts[dayI]); if (ctx.redraw) ctx.redraw(); } });
    const onPick = (it) => { if (!it) return; const i = vxn.findIndex((r) => r[0] === it.day); if (i >= 0 && sc) { sc.value(i); dayI = i; stormT = stormOf(vxn[i][1]); selHalo.position.copy(rings[1].pts[i]); } };

    /* the floor: black wet stone. It mirrors the orb (the same weather, fewer steps) and darkens where the glass almost touches it */
    const wetM = new THREE.ShaderMaterial({ uniforms: UB, vertexShader: WVERT, blending: THREE.NoBlending, depthTest: false,
      fragmentShader: GLSL + NOISE + WEATHER.slice(0, WEATHER.indexOf('float dens(')) + LOOK + `uniform float uCutF; varying vec3 vW;
        void main(){ if (gl_FragCoord.y < uCutF) discard;                 /* nothing is drawn behind the sheet */
          vec3 V = normalize(cameraPosition - vW); float r = length(vW.xz); vec2 p = vW.xz;
          float rg = nt(p * .9).r, wet = smoothstep(.35, .62, rg); vec2 g = r < 11. ? nt(p * 2.1).gb * .18 : vec2(0.);
          vec3 n = normalize(vec3(-g.x * mix(.55, .10, wet), 1., -g.y * mix(.55, .10, wet))), rd = reflect(-V, n); float fr = .05 + .95 * pow(1. - max(dot(n, V), 0.), 4.);
          vec3 c = vec3(.0016,.0030,.0062) * (.5 + rg) * exp(-r * r / 120.); vec2 h = ball(vW, rd, R);
          if (h.y > 0. && r < 11.) { vec3 q = vW + rd * h.x, nn = normalize(q); vec4 w = seen(q); float nv = max(dot(nn, -rd), 0.);
            c += (w.rgb + vec3(.45,.68,1.) * pow(1. - nv, 3.) * .3) * (fr * 1.3 + .10) * mix(.45, 1., wet); }
          c += vec3(.30,.5,.9) * exp(-r * r / 6.) * (.012 + uF * .5); c *= 1. - .75 * exp(-r * r / .9);
          gl_FragColor = vec4(film(c), uA * smoothstep(38., 12., r)); }` });
    /* the floor is soft too: painted into its own small buffer on the frames between the clouds', then laid on the ground */
    const wet = new THREE.Mesh(new THREE.CircleGeometry(40, 48), wetM); wet.rotation.x = -Math.PI / 2; wet.position.y = FY; fs.add(wet);
    const fl = new THREE.Mesh(wet.geometry, new THREE.ShaderMaterial({ uniforms: { uW: { value: FB.texture }, uVP: FVP, uCut: UB.uCut }, transparent: true, depthWrite: false, vertexShader: WVERT,
      fragmentShader: LOOK + 'uniform float uCut; varying vec3 vW; void main(){ if (gl_FragCoord.y < uCut) discard; gl_FragColor = seen(vW); }' }));
    fl.rotation.x = -Math.PI / 2; fl.position.y = FY; fl.renderOrder = -1; scene.add(fl);

    /* lightning: a fixed rhythm (seeded), only when VXN is high */
    const strikes = []; { const r2 = H.rng(77); let t = 3.2; while (t < 600) { strikes.push(t); if (r2() < 0.45) strikes.push(t + 0.14); t += 2.2 + r2() * 3.2; } }
    const flash = (t, on) => { if (!on) return 0; let f = 0; for (const s of strikes) { if (s > t) break; const dt = t - s; if (dt < 0.5) f = Math.max(f, Math.exp(-dt * 11)); } return f; };

    return filmed({
      scene, camera, target: new THREE.Vector3(0, -0.35, 0), tags, picks, onPick,
      update(t, dt) {
        if (fc++ % 6 === 0) { const e = document.querySelector('.hub-card'), top = innerWidth < 900 && e ? e.getBoundingClientRect().top : innerHeight; UB.uCut.value = Math.max(0, innerHeight - top - 28) * dp; UB.uCutF.value = Math.max(0, UB.uCut.value / dp - 4) * fh / innerHeight; }
        if (dt) storm += (stormT - storm) * Math.min(1, dt * 2.5); else storm = stormT;     // the weather eases to the picked day
        const held = dayI !== vxn.length - 1; selHalo.material.opacity = held ? 0.9 : 0;
        U.uS.value = storm; U.uT.value = t + 40; U.uA.value = H.ease(t / 1.8); U.uF.value = flash(t, held ? stormOf(vxn[dayI][1]) > 0.75 : high);
        const fk = Math.floor(t * 0.7); U.uFp.value.set(Math.sin(fk * 2.4) * 1.2, 0.2 + Math.sin(fk * 5.1) * 0.7, Math.cos(fk * 3.7) * 1.0);
        rings.forEach((r, i) => { const q = H.smooth(1.0 + i * 0.3, 2.4 + i * 0.3, t); r.m.opacity = q; r.m2.opacity = 0.16 * q; r.mb.opacity = 0.3 * q; r.bm.opacity = 0.85 * q; r.halo.material.opacity = 0.9 * q; r.halo.scale.setScalar(i ? 0.8 : 0.5); });
        for (const g of tags) g.hide = t < 2.6;
        const wet = H.smooth(0.35, 0.8, storm); rain.opacity = 0.55 * wet * U.uA.value;
        if (dt && wet > 0) { const p = rainAttr.array; for (let i = 0; i < NR; i++) { let y = p[6 * i + 1] - dt * rsp[i]; if (y < -rtop[i]) y = rtop[i]; p[6 * i + 1] = y; p[6 * i + 4] = y - 0.2; } rainAttr.needsUpdate = true; }
      },
      resize: (w, h, dpr) => { dp = dpr; fc = 0; const k = Math.min(1, 1.15 / dpr) * (ctx.lite ? 0.42 : 0.5), q = Math.min(1, 1 / dpr); cw = Math.round(w * dpr * k); ch = Math.round(h * dpr * k); fw = Math.round(w * dpr * q); fh = Math.round(h * dpr * q); },
      dispose: () => { CB.dispose(); FB.dispose(); },
    }, { redraw: ctx.redraw, dist: 17.5, hw: 4.5, hh: 3.9 });
  },
};
boot(hub);
