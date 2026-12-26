/* Data hub "Short side" (wave 12-26, d-short). Seventeen icebergs in a polar sea at night: the ice UNDER the water is the share of the day's
 * trading that was sold short (FINRA daily short sale volume), the ice above it is the rest, both to the same scale. The big berg is the plain
 * average of the 15 biggest names, the ring of small ones is QQQ and each name. The bright ring on a berg is its own usual share (the year before that day).
 * The slider walks 1,500 trading days; every height on the screen is that day's number. Data: nq/hubs/shortside.json. Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=8';
import { GLSL, NOISE, noiseTile, filmed, sheet } from './filmkit.js?v=2';
import { $, el, day, made, follow, luck, shorten, svg } from './s_shortkit.js?v=1';

const TALL = 92, SMALL = 0.4, RAD = 40, LOOK = 252;
const p1 = (x) => (x / 10).toFixed(1) + '%', p0 = (x) => Math.round(x / 10) + '%';
const place = (x, u) => { const d = x - u; return Math.abs(d) < 15 ? 'about usual' : Math.abs(d / 10).toFixed(1) + ' points ' + (d > 0 ? 'above' : 'below') + ' usual'; };

/** the mean of the year before day i (never the day itself) */
function usualOf(a) {
  const s = new Float64Array(a.length + 1), n = new Uint32Array(a.length + 1);
  a.forEach((v, i) => { s[i + 1] = s[i] + (v || 0); n[i + 1] = n[i] + (v == null ? 0 : 1); });
  return (i) => { const j = Math.max(0, i - LOOK), k = n[i] - n[j]; return k > 20 ? (s[i] - s[j]) / k : null; };
}

/* one berg: rings of points round an axis, y in -1..1 (0 = the waterline); the shader stretches the two halves to the day's shares */
const prof = (t) => (t > 0 ? 0.86 * Math.pow(1 - t, 0.72) * (1 - 0.18 * Math.sin(t * 9)) : (1 + 0.16 * Math.sin(-t * 3.4)) * Math.pow(1 + t, 0.42));
function berg(seed) {
  const NA = 30, NY = 34, pos = [], idx = [], r = (k) => { const x = Math.sin(seed * 91.7 + k * 12.99) * 43758.5; return x - Math.floor(x); };
  const ph = [0, 1, 2, 3, 4, 5].map((k) => r(k) * 6.283), lean = (r(7) - 0.5) * 0.5, peak = 2 + Math.floor(r(8) * 2);
  for (let j = 0; j <= NY; j++) {
    const t = -1 + (2 * j) / NY;
    for (let i = 0; i <= NA; i++) {
      const a = ((i % NA) / NA) * 6.28319;
      const crag = 0.15 * Math.sin(peak * a + ph[0] + t * 2.2) + 0.1 * Math.sin(3 * a + ph[1] - t * 5) + 0.07 * Math.sin(5 * a + ph[2] + t * 8) + 0.05 * Math.sin(9 * a + ph[3] + t * 13) + 0.05 * (r(20 + (i % NA) * 41 + j) - 0.5);
      const q = Math.max(0.012, prof(t) * (1 + crag)), sh = t > 0 ? lean * t * t : 0;
      const jag = Math.abs(t) > 0.97 || Math.abs(t) < 0.02 ? 0 : 0.018 * (r(900 + (i % NA) * 17 + j * 5) - 0.5);
      pos.push(Math.cos(a) * q + sh, t + jag, Math.sin(a) * q * 0.86);
    }
  }
  for (let j = 0; j < NY; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, d = c + 1; if ((i + j) % 2) idx.push(a, c, b, b, c, d); else idx.push(a, c, d, a, d, b); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3)); g.setIndex(idx);
  return g;
}

const ICE_V = `uniform float uUp; uniform float uDn; uniform float uR; varying vec3 vW; varying float vT;
void main(){ vT = position.y; vec3 p = vec3(position.x * uR, position.y > 0. ? position.y * uUp : position.y * uDn, position.z * uR);
  vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const ICE_F = GLSL + NOISE + `uniform float uHot; uniform float uTime; uniform float uSeed; uniform float uIn; varying vec3 vW; varying float vT;
void main(){
  vec3 n = normalize(cross(dFdx(vW), dFdy(vW))), V = normalize(cameraPosition - vW); if (dot(n, V) < 0.) n = -n;
  vec4 nz = nt(vW.xy * .16 + uSeed), nb = nt(vW.zy * .42 + uSeed * 3.);
  n = normalize(n + vec3(nz.y, nb.z * .4, nb.y) * .22);
  vec3 L = normalize(vec3(-.5, .74, .42)); float d = max(dot(n, L), 0.), nv = max(dot(n, V), 0.), rim = pow(1. - nv, 3.);
  vec3 col;
  if (vW.y > 0.) {                                          /* snow and wind-cut ice under a cold moon */
    float snow = smoothstep(.15, .62, n.y + nz.x * .35 - .12);
    vec3 ice = mix(vec3(.10,.26,.36), vec3(.42,.66,.78), nz.x);
    col = mix(ice, vec3(.66,.79,.90), snow) * (d * .80 + .08 + .09 * n.y);
    col += vec3(.24,.52,.64) * rim * .55;
    col += vec3(.02,.20,.27) * exp(-vW.y * .35);           /* light coming up out of the water */
  } else {                                                  /* the part nobody sees: lit from above, swallowed with depth */
    float k = -vW.y, fall = exp(-k * .040);
    float web = pow(nt(vW.xz * .22 + vec2(uTime * .05, -uTime * .035)).a, 1.2) * exp(-k * .11) * max(n.y + .55, 0.);
    vec3 deep = mix(vec3(.004,.040,.085), vec3(.03,.34,.46), fall);
    col = deep * (.42 + d * .75 + .45 * nz.x) + vec3(.10,.72,.86) * rim * (.10 + .62 * fall) + vec3(.35,.95,1.) * web * .75;
    col += vec3(.02,.17,.22) * nb.a * fall;
    col += vec3(.05,.55,.70) * uHot * (.10 + rim * .8);
  }
  col += vec3(.5,.9,1.) * exp(-abs(vW.y) * 1.7) * .24;      /* the wet line */
  gl_FragColor = vec4(film(col * uIn), 1.); }`;

const SEA_V = 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const SEA_F = GLSL + NOISE + `uniform float uTime; uniform vec4 uB[17]; varying vec3 vW;
void main(){
  vec3 V = normalize(cameraPosition - vW); float r = length(vW.xz);
  vec3 a = nt(vW.xz * .055 + vec2(uTime * .012, uTime * .02)).xyz, b = nt(vW.xz * .19 - vec2(uTime * .03, uTime * .016)).xyz;
  vec3 n = normalize(vec3((a.y * .5 + b.y * .35) * .16, 1., (a.z * .5 + b.z * .35) * .16));
  float fr = .03 + .97 * pow(1. - max(dot(n, V), 0.), 4.);
  vec3 R = reflect(-V, n), M = normalize(vec3(-.42, .30, -.86));
  vec3 sky = mix(vec3(.012,.034,.055), vec3(.004,.010,.022), clamp(R.y * 2., 0., 1.));
  float gl = pow(max(dot(R, M), 0.), 260.) * 1.5 + pow(max(dot(R, M), 0.), 30.) * .05;
  vec3 col = sky * fr * 1.6 + vec3(.72,.90,1.) * gl; float al = clamp(fr * .42 + gl, 0., .8);
  for (int i = 0; i < 17; i++) { float d = length(vW.xz - uB[i].xy) - uB[i].z, w = uB[i].w;      /* light the ice throws on the water, and the swash round it */
    float ring = exp(-max(d, 0.) * (7. / w)) , f = smoothstep(.0, .5, sin(d * (9. / w) - uTime * .9 + b.x * 5.) ) * exp(-max(d, 0.) * (4. / w));
    col += vec3(.10,.46,.58) * ring * .16 + vec3(.22,.50,.58) * f * .10; al += ring * .10 + f * .09; }
  float edge = smoothstep(150., 70., r); gl_FragColor = vec4(film(col), clamp(al, 0., .85) * edge); }`;

const SKY_F = GLSL + `uniform float uTime; varying vec3 vP;
void main(){ vec3 d = normalize(vP); vec3 col; float az = atan(d.x, -d.z);
  if (d.y > 0.) { col = mix(vec3(.006,.024,.042), vec3(.0008,.0016,.005), smoothstep(0., .42, d.y));
    float c = fbm2(vec2(az * 2.6 + uTime * .008, d.y * 1.4)), band = exp(-pow((d.y - .20 - c * .13) * 8., 2.));
    col += mix(vec3(.004,.060,.055), vec3(.006,.030,.070), c) * band * (.35 + fbm2(vec2(az * 22., d.y * 2. - uTime * .02)));
    vec2 q = vec2(az * 170., d.y * 170.); vec2 ic = floor(q); float s = h21(ic); col += vec3(.7,.85,1.) * step(.988, s) * smoothstep(.28, .0, length(fract(q) - .5)) * (s - .98) * 24. * smoothstep(.04, .2, d.y);
  } else { float k = -d.y; col = mix(vec3(.004,.030,.046), vec3(.0006,.003,.008), smoothstep(0., .5, k));
    float sh = fbm2(vec2(az * 7. + k * 1.6, uTime * .03)); col += vec3(.006,.050,.066) * pow(sh, 3.) * 3.4 * exp(-k * 4.); }
  gl_FragColor = vec4(film(col), 1.); }`;

const hub = {
  id: 'shortside', still: 9, clear: 0x01060b,
  bloom: { strength: 0.42, radius: 0.55, threshold: 0.72 },
  orbit: { yaw: 0.3, pitch: 0.11, dist: 250, minPitch: 0.05, maxPitch: 0.85, drift: 0.1 },
  async data() {
    const d = await json('../../nq/hubs/shortside.json');
    if (!d || d.id !== 'shortside' || !d.days || d.days.length < 30) throw new Error('nq/hubs/shortside.json has no days');
    d.n = d.days.length - 1; d.names = { ...d.names, QQQ: 'QQQ fund' };
    d.use = { big: usualOf(d.big) }; for (const t of d.order) d.use[t] = usualOf(d.r[t]);
    return d;
  },
  one(d) { sheet(''); return line(d, d.n); },
  text(d) { words(d, d.n); reading(d); },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(24, 1, 5, 900), tex = noiseTile(ctx.renderer), T = { value: 0 }, N = { value: tex };
    const sky = new THREE.Mesh(new THREE.SphereGeometry(500, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { uTime: T },
      vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: SKY_F }));
    sky.renderOrder = -2; scene.add(sky);
    const ids = ['big', ...d.order], bergs = [], uB = [];
    const ringM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } }, vertexShader: 'void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: 'uniform float uA; void main(){ gl_FragColor = vec4(vec3(.62,.95,1.) * uA, 1.); }' });
    ids.forEach((id, i) => {
      const hero = !i, k = hero ? 1 : SMALL, a = ((i - 1) / d.order.length) * 6.28319 + 0.2, x = hero ? 0 : Math.sin(a) * RAD, z = hero ? 0 : Math.cos(a) * RAD;
      const U = { uUp: { value: 0.01 }, uDn: { value: 0.01 }, uR: { value: (hero ? 19 : 14.5 * SMALL) }, uHot: { value: 0 }, uTime: T, uSeed: { value: i * 0.37 }, uIn: { value: 0 }, uNt: N };
      const m = new THREE.Mesh(berg(i + 3), new THREE.ShaderMaterial({ uniforms: U, vertexShader: ICE_V, fragmentShader: ICE_F, side: THREE.DoubleSide }));
      m.position.set(x, 0, z); m.rotation.y = i * 1.7; m.frustumCulled = false; scene.add(m);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(1, hero ? 0.011 : 0.02, 6, 72), ringM); ring.rotation.x = Math.PI / 2; ring.position.set(x, 0, z); scene.add(ring);
      uB.push(new THREE.Vector4(x, z, U.uR.value * 0.9, hero ? 7 : 3.4));
      bergs.push({ id, k, U, x, z, ring, up: 0, dn: 0, us: 0, R: U.uR.value });
    });
    const sea = new THREE.Mesh(new THREE.CircleGeometry(150, 96), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uTime: T, uB: { value: uB }, uNt: N }, vertexShader: SEA_V, fragmentShader: SEA_F }));
    sea.rotation.x = -Math.PI / 2; sea.renderOrder = 2; scene.add(sea);
    /* a little snow in the water: depth, and it moves slower than the eye */
    const NP = ctx.lite ? 160 : 420, pp = new Float32Array(NP * 3); for (let i = 0; i < NP; i++) { const q = (k) => { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5; return v - Math.floor(v); }; pp.set([(q(1) - 0.5) * 170, -q(2) * 58, (q(3) - 0.5) * 170], i * 3); }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3));
    scene.add(new THREE.Points(pg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: T },
      vertexShader: 'uniform float uTime; varying float vA; void main(){ vec3 p = position; p.y = -mod(-p.y + uTime * .35, 58.); p.x += sin(uTime * .1 + p.z) * 1.5; vA = smoothstep(-58., -30., p.y) * smoothstep(0., -5., p.y); vec4 m = modelViewMatrix * vec4(p, 1.); gl_PointSize = 620. / -m.z; gl_Position = projectionMatrix * m; }',
      fragmentShader: 'varying float vA; void main(){ float r = length(gl_PointCoord - .5); gl_FragColor = vec4(vec3(.20,.42,.48) * vA * smoothstep(.5, .0, r) * .5, 1.); }' })));

    let cur = d.n; const aim = () => bergs.forEach((b) => {
      const s = b.id === 'big' ? d.big[cur] : d.r[b.id][cur], u = d.use[b.id](cur); b.s = s; b.u = u; const h = TALL * b.k;
      b.tu = s == null ? 0.01 : h * (1 - s / 1000); b.td = s == null ? 0.01 : h * s / 1000; b.ts = u == null ? 0 : h * u / 1000; b.hot = s != null && u != null ? H.clamp((s - u) / 120, 0, 1) : 0;
    }); aim();
    const V = (x, y, z) => new THREE.Vector3(x, y, z), tags = [];
    const hero = bergs[0], tS = { el: ctx.tag('', '#8FE3FF', 'l'), p: V(0, 0, 0), key: 1 }, tU = { el: ctx.tag('', '#CFF6FF', 'r'), p: V(0, 0, 0), key: 1 }; tags.push(tS, tU);
    for (const b of bergs.slice(1)) { b.tag = { el: ctx.tag(b.id), p: V(b.x, 4, b.z) }; tags.push(b.tag); }
    const label = () => {
      tS.el.firstChild.textContent = p1(hero.s) + ' sold short'; tU.el.firstChild.textContent = hero.u == null ? '' : p0(hero.u) + ' is usual'; tU.hide = hero.u == null; tS.w = tU.w = null;
      const far = bergs.slice(1).filter((b) => b.s != null && b.u != null).sort((p, q) => Math.abs(q.s - q.u) - Math.abs(p.s - p.u)).slice(0, 3);       // always named: the three furthest from their own usual
      for (const b of bergs.slice(1)) { b.tag.key = far.includes(b) ? 1 : 0; b.tag.hide = b.s == null; }
    }; label();
    ctx.scrub({ label: 'Walk through the days', n: d.days.length, value: d.n, walk: true, fmt: (i) => day(d.days[i]).slice(4) + ' ' + String(d.days[i]).slice(0, 4), on: (i) => { cur = i; aim(); label(); words(d, i); if (ctx.still) ctx.redraw(); } });
    const picks = () => bergs.filter((b) => b.s != null).map((b) => ({ at: () => V(b.x, -b.dn * 0.3, b.z), kick: day(d.days[cur], true), title: b.id === 'big' ? 'The 15 biggest names' : d.names[b.id] + ' (' + b.id.replace('QQQ', 'Nasdaq-100') + ')', color: '#8FE3FF',
      rows: [['Sold short', p1(b.s)], ['Usual', b.u == null ? '' : p1(b.u)], ['Against usual', b.u == null ? '' : place(b.s, b.u)], ...openRow(d, b.id, cur)] }));
    let grown = ctx.still ? 1 : 0;
    const B = {
      scene, camera, target: V(0, 3, 0), tags, picks,
      update(t, dt) {
        T.value = t; grown = ctx.still ? 1 : Math.min(1, grown + dt / 1.6); const g = H.ease(grown), k = ctx.still || !dt ? 1 : 1 - Math.exp(-dt * 7);
        for (const b of bergs) {
          b.up += (b.tu - b.up) * k; b.dn += (b.td - b.dn) * k; b.us += (b.ts - b.us) * k; b.h = (b.h || 0) + (b.hot - (b.h || 0)) * k;
          b.U.uUp.value = Math.max(0.01, b.up * g); b.U.uDn.value = Math.max(0.01, b.dn * g); b.U.uHot.value = b.h; b.U.uIn.value = H.smooth(0, 0.5, grown);
          const rr = b.R * 0.95; b.ring.scale.set(rr, rr, rr); b.ring.position.y = -b.us * g; b.ring.visible = b.us > 0.1;
          if (b.tag) b.tag.p.set(b.x, b.up * g + 1.5, b.z);
        }
        ringM.uniforms.uA.value = 0.85 * H.smooth(0.6, 1, grown);
        tS.p.set(0, -hero.dn * g, 0); const c = camera.position, L = Math.hypot(c.x, c.z) || 1; tU.p.set(-hero.ring.scale.x * c.z / L, hero.ring.position.y, hero.ring.scale.x * c.x / L);
      },
      dispose() { tex.dispose(); },
    };
    return filmed(B, { hw: 46, hh: 47, dist: 250, redraw: ctx.redraw });
  },
};

/** the one sentence, for any day of the walk */
function line(d, i) {
  const b = d.big[i], u = d.use.big(i), rk = d.rank[i], when = day(d.days[i], String(d.days[i]).slice(0, 4) !== String(d.days[d.n]).slice(0, 4)); if (b == null) return 'No number for ' + when + '.';
  const how = rk == null ? '' : rk >= 80 ? ', more than on ' + rk + '% of days in the year before' : rk <= 20 ? ', less than on ' + (100 - rk) + '% of days in the year before' : '. That is a normal day: ' + p0(u) + ' is usual';
  return p0(b) + ' of the trading in the 15 biggest names was sold short on ' + when + how + '.';
}
const openAt = (d, i) => { const o = d.open.days; let k = -1; while (k + 1 < o.length && o[k + 1] <= d.days[i]) k++; return k; };
function openRow(d, t, i) { const o = d.open.t[t], k = openAt(d, i); return !o || k < 0 || o.m[k] == null ? [] : [['Still open', o.m[k].toFixed(1) + ' million shares']]; }

/** what changes with the slider: the number on top and the bars by name */
function words(d, i) {
  put('big', d.big[i] == null ? '—' : p1(d.big[i])); put('asof', 'sold short · 15 biggest names'); const o = document.querySelector('.hub-one'); if (o && o.lastChild) o.lastChild.nodeValue = line(d, i);
  const box = $('skNames'); if (!box) return;
  if (!box.firstChild) {
    const ul = el('ul', 'sk-rows'); box.append(ul);
    d.rows = d.order.map((t) => { const li = el('li'), b = el('span', 'sk-bar m'), f = el('i'), u = el('u'), v = el('span', 'v'); b.append(f, u); li.append(el('span', '', d.names[t].replace(' fund', '')), b, v); ul.append(li); return { t, li, f, u, v }; });
  }
  const now = performance.now(); if (i !== d.n && d.shown && now - d.shown < 90) return; d.shown = now;      // the walk moves 250 days a second: the words keep up at a readable pace
  for (const r of d.rows) {
    const s = d.r[r.t][i], u = d.use[r.t](i); r.li.hidden = s == null; if (s == null) continue;
    r.f.style.width = Math.min(100, s / 8) + '%'; r.u.style.left = u == null ? '-9px' : Math.min(100, u / 8) + '%'; r.v.textContent = p1(s);
    r.li.setAttribute('aria-label', d.names[r.t] + ': ' + p1(s) + (u == null ? '' : ', usual ' + p1(u)));
  }
}

/** what does not change: history, open bets, what NQ did next, the plain verdict, source */
function reading(d) {
  const W = 1000, HH = 128, lo = 300, hi = 600, wk = []; for (let i = 4; i <= d.n; i += 5) { const a = d.big.slice(i - 4, i + 1).filter((x) => x != null); if (a.length) wk.push([i, a.reduce((x, y) => x + y, 0) / a.length]); }
  const s = svg('svg', { class: 'sk-hist', viewBox: `0 0 ${W} ${HH}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': 'Weekly average share sold short in the 15 biggest names since ' + String(d.days[0]).slice(0, 4) });
  const X = (i) => (W * i) / d.n, Y = (v) => HH - (HH * (v - lo)) / (hi - lo), line = wk.map(([i, v], k) => (k ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join('');
  for (const v of [400, 500]) s.append(svg('line', { x1: 0, x2: W, y1: Y(v), y2: Y(v) }));
  s.append(svg('path', { d: line + `L${W} ${HH}L0 ${HH}Z`, class: 'a' }), svg('path', { d: line }));
  const top = wk.reduce((a, b) => (b[1] > a[1] ? b : a)), low = wk.reduce((a, b) => (b[1] < a[1] ? b : a)), ax = el('div', 'sk-ax'); ax.append(el('span', '', String(d.days[0]).slice(0, 4)), el('span', '', 'lines at 40% and 50%'), el('span', '', 'now'));
  const box = $('skHist'); if (box) box.append(s, ax, Object.assign(el('p', 'sk-p sk-note', 'Highest week: ' + p0(top[1]) + ' (' + day(d.days[top[0]], true).slice(4) + '). Lowest: ' + p0(low[1]) + ' (' + day(d.days[low[0]], true).slice(4) + ').')));

  const ob = $('skOpen'), rows = d.order.filter((t) => d.open.t[t]).map((t) => ({ t, ...d.open.t[t] })).sort((a, b) => (b.d2c || 0) - (a.d2c || 0));
  if (ob && rows.length) {
    const t = el('table', 'sk-t'), h = el('tr'); h.append(el('th', '', 'Position on ' + day(d.open.days[d.open.days.length - 1]).slice(4)), el('th', '', 'Days to close'), el('th', '', 'Against a year ago')); t.append(h);
    for (const r of rows) { const e = el('tr'), n = el('td', '', d.names[r.t].replace(' fund', '')); n.append(el('small', '', r.m[r.m.length - 1].toFixed(1) + ' million shares')); e.append(n, el('td', '', r.d2c == null ? '—' : r.d2c.toFixed(1)), el('td', '', r.yr == null ? '—' : (r.yr > 0 ? '+' : r.yr < 0 ? '−' : '') + Math.abs(r.yr) + '%')); t.append(e); }
    ob.append(shorten(t, 6));
  }
  const N3 = [['high', 'After heavy short days'], ['low', 'After light short days'], ['all', 'After any day']], nx = $('skNext'), qx = $('skNextQ');
  follow(nx, d.follow, N3, [1, 5, 20]); follow(qx, d.followQ, N3, [1, 5, 20]);
  const L = [luck(d.follow), luck(d.followQ)].filter(Boolean).sort((x, y) => x.p - y.p)[0], lucky = !L || L.p > 0.05 / 12;      // twelve cells were looked at, so the bar is twelve times higher
  if (qx && L) qx.append(el('p', 'sk-p sk-note', 'Heavy = in the top fifth of the year before it, light = in the bottom fifth. Counted ' + d.follow.from.slice(0, 4) + ' to ' + d.follow.to.slice(0, 4) + ' on NQ futures closes. The best of the twelve cells is matched by ' + (100 * L.p).toFixed(L.p < 0.1 ? 1 : 0) + '% of random shifts of the calendar, ' + (lucky ? 'and with twelve tries that is luck until proven otherwise.' : 'which is rare even with twelve tries: worth watching, not proven.')));
  const lq = d.followQ && d.followQ.spans && d.followQ.spans[5], yr = d.lightQ || [];
  if (qx && lq && lq.low && yr.length) { const w = yr.filter((y) => y[2] < y[3]).length;
    qx.append(el('p', 'sk-p', 'The closest thing to a pattern: after a light day in QQQ, NQ was higher five days on ' + lq.low.up + '% of ' + lq.low.n + ' times against ' + lq.all.up + '% after any day. It did worse than its own average in ' + w + ' of ' + yr.length + ' years. On the latest day QQQ was ' + (d.rk.QQQ <= 20 ? 'light.' : d.rk.QQQ >= 80 ? 'heavy.' : 'in its normal range.') + ' Not proven, so nothing to trade on.')); }
  const m = $('skMeans'), f = d.follow.spans && d.follow.spans[5];
  const odd = d.order.filter((t) => d.r[t][d.n] != null && d.use[t](d.n) != null).map((t) => [t, d.r[t][d.n], d.use[t](d.n)]).sort((x, y) => Math.abs(y[1] - y[2]) - Math.abs(x[1] - x[2])).slice(0, 2);
  if (m) m.textContent = f && f.high ? 'A high number does not mean big money is betting against tech. Five days after a heavy short day NQ was higher ' + f.high.up + '% of the time, after any day ' + f.all.up + '%. ' + (lucky ? 'So it is no signal on its own. ' : '') + 'What it does show is who is not acting like themselves: on the latest day ' + odd.map(([t, x, u]) => d.names[t] + ' (' + p0(x) + ', usually ' + p0(u) + ')').join(' and ') + '.' : 'Not enough history yet to say.';
  const src = $('skSrc'); if (src) src.textContent = 'Source: ' + d.source + '. Trading day ' + day(d.asof, true) + ', read ' + made(d.built) + '. Heavy and light days are compared with NQ futures (data to ' + day(d.follow.to, true) + ').';
}
boot(hub);
