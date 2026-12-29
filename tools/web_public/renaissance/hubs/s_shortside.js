/* Data hub "Short side" (wave 12-26, d-short). A wall of analog gauges, one for each name: the needle points at the share of that day's OFF-EXCHANGE
 * trading that was sold short (FINRA daily short sale volume: what dealers report to FINRA, not the exchanges' own trades), 0 to 100% round the dial.
 * The white notch is the name's own usual share (the year before that day), the bright piece of the arc is the gap between the two. The big dial is the plain average
 * of 15 of the biggest names. Needles are sprung: a new day swings them there. The slider walks 1,500 trading days. Data: nq/hubs/shortside.json. Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { GLSL, NOISE, noiseTile, polish, filmed, sheet } from './filmkit.js?v=5';
import { $, el, day, made, follow, luck, shorten, svg, rested } from './s_shortkit.js?v=1';

const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches, LOOK = 252, SWEEP = 4.18879;           // 240 degrees from 0 to 100%
const p1 = (x) => (x / 10).toFixed(1) + '%', p0 = (x) => Math.round(x / 10) + '%';
const place = (x, u) => { const d = x - u; return Math.abs(d) < 15 ? 'about usual' : Math.abs(d / 10).toFixed(1) + ' points ' + (d > 0 ? 'above' : 'below') + ' usual'; };

/** the mean of the year before day i (never the day itself) */
function usualOf(a) {
  const s = new Float64Array(a.length + 1), n = new Uint32Array(a.length + 1);
  a.forEach((v, i) => { s[i + 1] = s[i] + (v || 0); n[i + 1] = n[i] + (v == null ? 0 : 1); });
  return (i) => { const j = Math.max(0, i - LOOK), k = n[i] - n[j]; return k > 20 ? (s[i] - s[j]) / k : null; };
}

const HERO = 14.4, FUND = 11, SMALL = 6.35, PX = 14.7, PY = 13.9;      // dial radii and the 4 x 4 grid, in scene units

/** the words on the dials: one row of digits, one cell for each ticker, drawn once */
function letters(ids) {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 768; const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 768); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = '600 104px Inter, system-ui, -apple-system, "Segoe UI", sans-serif'; [...'0123456789%'].forEach((ch, i) => g.fillText(ch, i * 80 + 40, 68, 78));
  g.font = '600 92px Inter, system-ui, -apple-system, "Segoe UI", sans-serif'; ids.forEach((t, i) => g.fillText(t === 'big' ? 'AVERAGE' : t, (i % 4) * 256 + 128, 128 + Math.floor(i / 4) * 128 + 68, 250));
  const t = new THREE.CanvasTexture(c); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; return t;
}

const FLAT = 'varying vec2 vP; varying vec3 vW; void main(){ vP = position.xy; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const FACE = GLSL + `uniform sampler2D uTx; uniform float uV; uniform float uU; uniform float uN; uniform float uCell; uniform float uBig; uniform float uLit; uniform float uNo; varying vec2 vP; varying vec3 vW;
float cov(float d){ float w = fwidth(d); return smoothstep(w * .75, -w * .75, d); }
float cell(vec2 p, vec2 c, vec2 h, vec2 o, vec2 s){ vec2 q = (p - c) / h * .5 + .5; if (q.x < 0. || q.x > 1. || q.y < 0. || q.y > 1.) return 0.; return texture2D(uTx, vec2(o.x + q.x * s.x, 1. - (o.y + (1. - q.y) * s.y))).r; }
float digit(vec2 p, float x, float y, float h, float k){ return cell(p, vec2(x, y), vec2(h * .3, h * .5), vec2(k * 80. / 1024., 8. / 768.), vec2(80. / 1024., 120. / 768.)); }
void main(){ vec2 p = vP; float r = length(p), a = atan(p.x, p.y), f = (a + ${(SWEEP / 2).toFixed(5)}) / ${SWEEP.toFixed(5)};
  float in1 = step(0., f) * step(f, 1.);
  vec3 col = mix(vec3(.018,.023,.030), vec3(.0045,.006,.009), smoothstep(.1, 1., r)) * (1. + .55 * dot(p, vec3(-.55,.75,0.).xy));
  col *= .35 + .65 * smoothstep(1.02, .80, length(p - vec2(.05, -.09)));                                          /* the rim's shadow falls in from the top left */
  float nM = uBig > .5 ? 50. : 10., t10 = abs(fract(f * 10. + .5) - .5) / 10. * ${SWEEP.toFixed(4)} * r, tM = abs(fract(f * nM + .5) - .5) / nM * ${SWEEP.toFixed(4)} * r;
  float ink = cov(max(t10 - .010, abs(r - .765) - .055)) + uBig * .45 * cov(max(tM - .004, abs(r - .79) - .03)); col += vec3(.42,.50,.58) * ink * in1 * .55;
  float band = cov(abs(r - .90) - .035), lit = smoothstep(uV + .002, uV - .002, f), lo = min(uV, uU), hi = max(uV, uU), gap = smoothstep(lo - .002, lo + .002, f) * smoothstep(hi + .002, hi - .002, f) * step(0., uU);
  vec3 ice = vec3(.10,.50,.80);
  col += band * in1 * (vec3(.022,.032,.042) + ice * lit * .42 + (uV > uU ? vec3(.40,1.05,1.35) * gap * 1.05 : vec3(.16,.26,.34) * gap * step(.42, fract(f * 60.)) * .9));
  col += ice * .10 * exp(-abs(r - .90) * 16.) * lit * in1 * (1. + 1.4 * uLit);
  if (uU >= 0.) { float w = abs(f - uU) * ${SWEEP.toFixed(4)} * r; col = mix(col, vec3(.95), cov(max(w - (r - .555) * .42, max(.56 - r, r - .685)))); }      /* the notch: what is usual */
  vec2 d = vec2(sin((uN - .5) * ${SWEEP.toFixed(4)}), cos((uN - .5) * ${SWEEP.toFixed(4)})), q = p - vec2(.045, -.075); float al = clamp(dot(q, d), -.14, .80);
  col *= 1. - .62 * smoothstep(.075, .0, length(q - d * al));                                                      /* the needle's shadow */
  float nb = floor(uNo + .5), y = uBig > .5 ? -.62 : -.70, h = uBig > .5 ? .30 : .40, tx = 0.;
  if (uNo >= 0.) { tx += digit(p, -h * .54, y, h, floor(nb / 10.)) + digit(p, -h * .02, y, h, mod(nb, 10.)) + digit(p, h * .62, y, h, 10.); }
  col += mix(vec3(.55,.86,1.), vec3(.80,1.05,1.2), uLit) * tx * .85;
  vec2 cx = vec2(mod(uCell, 4.) * .25, (128. + floor(uCell / 4.) * 128. + 8.) / 768.), hh = uBig > .5 ? vec2(.26, .122) : vec2(.40, .1875);
  col += vec3(.72,.77,.82) * cell(p, vec2(0., uBig > .5 ? -.36 : -.355), hh, cx, vec2(.25, 120. / 768.)) * .75;
  gl_FragColor = vec4(film(col), 1.); }`;

/* the panel: dark brushed steel, one raking light, soft shade where the dials sit in it */
const WALL = GLSL + NOISE + `uniform vec3 uG[17]; uniform float uLit[17]; uniform vec2 uH; varying vec2 vP; varying vec3 vW;
void main(){ vec2 q = abs(vP) - uH + 3.; float e = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - 3.; if (e > 0.) discard;
  vec3 V = normalize(cameraPosition - vW); float br = nt(vec2(vP.x * .12, vP.y * 7.)).x + .5 * nt(vec2(vP.x * .31 + 3., vP.y * 23.)).x;
  vec3 n = normalize(vec3(0., (br - .7) * .22, 1.)), L = normalize(vec3(-22., 46., 26.) - vW), hv = normalize(L + V); float an = pow(max(1. - abs(dot(hv, vec3(1., 0., 0.))) , 0.), 3.) ;
  vec3 col = vec3(.010,.0125,.016) * (.7 + br * .5) + vec3(.030,.040,.052) * an * pow(max(dot(n, hv), 0.), 14.) * (.6 + br * .7) + vec3(.012,.017,.023) * exp(-length(vP - vec2(-16., 30.)) * .035);
  float sh = 1.; for (int i = 0; i < 17; i++) { vec2 g = vP - uG[i].xy; float d = length(g - vec2(.05, -.07) * uG[i].z) - uG[i].z * 1.05, d0 = length(g) - uG[i].z * 1.08; sh *= 1. - .72 * exp(-max(d, 0.) * (7. / uG[i].z)); col += vec3(.10,.55,.85) * uLit[i] * exp(-max(d0, 0.) * (9. / uG[i].z)) * .20; }
  col *= sh; for (int i = 0; i < 17; i++) { float d0 = length(vP - uG[i].xy) - uG[i].z * 1.08; col += vec3(.05,.30,.46) * uLit[i] * exp(-max(d0, 0.) * (9. / uG[i].z)) * .22; }
  col += vec3(.20,.26,.32) * smoothstep(.35, .0, abs(e + .25)) * (.35 + .65 * smoothstep(-uH.y, uH.y, vP.y)); gl_FragColor = vec4(film(col), 1.); }`;

const GLASS = GLSL + `varying vec3 vW; varying vec3 vN; void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float nv = max(dot(n, V), 0.), fr = .04 + .96 * pow(1. - nv, 5.);
  vec3 c = studio(reflect(-V, n), vec3(.55,.80,1.), .10) * fr * 1.5; gl_FragColor = vec4(pow(c, vec3(.4545)) * .55, 1.); }`;

function needleGeo() {
  const y = [-0.17, -0.14, 0, 0.8], w = [0.034, 0.05, 0.042, 0.007], z = [0.02, 0.03, 0.045, 0.014], P = [], I = [];
  y.forEach((v, i) => P.push(-w[i], v, 0, 0, v, z[i], w[i], v, 0, 0, v, -0.01));
  for (let i = 0; i < 3; i++) for (let k = 0; k < 4; k++) { const a = i * 4 + k, b = i * 4 + ((k + 1) % 4); I.push(a, b, a + 4, b, b + 4, a + 4); }
  let g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); g = g.toNonIndexed(); g.computeVertexNormals(); return g;
}

const hub = {
  id: 'shortside', still: 9, clear: 0x000000,
  bloom: { strength: 0.38, radius: 0.5, threshold: 0.7 },
  orbit: { yaw: 0.2, pitch: -0.06, dist: 250, minPitch: -0.5, maxPitch: 0.6, drift: 0.16 },
  async data() {
    const d = await json('../../nq/hubs/shortside.json');
    if (!d || d.id !== 'shortside' || !d.days || d.days.length < 30) throw new Error('nq/hubs/shortside.json has no days');
    d.n = d.days.length - 1; d.names = { ...d.names, QQQ: 'QQQ fund' };
    try { await document.fonts.load('600 92px Inter'); } catch (e) { /* the system face draws the dials */ }
    d.use = { big: usualOf(d.big) }; for (const t of d.order) d.use[t] = usualOf(d.r[t]);
    return d;
  },
  one(d) { sheet(''); return line(d, d.n); },
  text(d) { words(d, d.n); reading(d); },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(24, 1, 5, 3000), tex = noiseTile(ctx.renderer), V = (x, y, z) => new THREE.Vector3(x, y, z);
    const ids = ['big', ...d.order], TX = { value: letters(ids) }, HW = 2 * PX + 1.6, HH = 46.8, uG = [], lit = { value: new Array(17).fill(0) };
    const top = HH - 2.6 - HERO * 1.08, first = top - HERO * 1.08 - 1.5 - SMALL * 1.08;
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(2 * HW, 2 * HH), new THREE.ShaderMaterial({ uniforms: { uG: { value: uG }, uLit: lit, uH: { value: new THREE.Vector2(HW, HH) }, uNt: { value: tex } }, vertexShader: FLAT, fragmentShader: WALL }));
    /* one of each shape, used 17 times */
    const lathe = (pts, n) => { const g = new THREE.LatheGeometry(pts.map((p) => new THREE.Vector2(p[0], p[1])), n); g.rotateX(Math.PI / 2); return g; };
    const gBez = lathe([[0.985, -0.02], [0.985, 0.12], [1.0, 0.165], [1.03, 0.18], [1.06, 0.165], [1.085, 0.11], [1.09, 0]], 96), gFace = new THREE.CircleGeometry(1, 72), gNeed = needleGeo();
    const gCap = lathe([[0, 0.125], [0.05, 0.12], [0.085, 0.095], [0.095, 0.05], [0.095, 0]], 40), gGlass = lathe([[0, 0.24], [0.3, 0.232], [0.6, 0.208], [0.85, 0.17], [0.985, 0.14]], 64);
    const mBez = polish({ color: 0x8d99a6, metal: 1, rough: 0.24, tint: 0x9fc4e6 }), mCap = polish({ color: 0x59636e, metal: 1, rough: 0.3, tint: 0x9fc4e6 }), mNeed = polish({ color: 0xf2f7fb, metal: 0, rough: 0.35, emi: 0xe8f6ff, emiK: 0.75 });
    const mGlass = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'varying vec3 vW; varying vec3 vN; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: GLASS });
    mBez.side = mCap.side = THREE.DoubleSide;
    /* the big dial, the fund beside it, 15 names on a 4 x 4 grid: the last place stays free for the JARVIS button */
    const dials = ids.map((id, i) => {
      const big = !i, fund = i === 1, R = big ? HERO : fund ? FUND : SMALL, k = i - 2, x = big ? -HW + 2 + HERO * 1.09 : fund ? HW - 2 - FUND * 1.09 : ((k % 4) - 1.5) * PX, y = i < 2 ? top : first - Math.floor(k / 4) * PY; uG.push(V(x, y, R));
      const U = { uTx: TX, uV: { value: 0 }, uU: { value: -1 }, uN: { value: 0 }, uCell: { value: i }, uBig: { value: big ? 1 : 0 }, uLit: { value: 0 }, uNo: { value: -1 } };
      const g = new THREE.Group(); g.position.set(x, y, 0); g.scale.setScalar(R);
      const face = new THREE.Mesh(gFace, new THREE.ShaderMaterial({ uniforms: U, vertexShader: FLAT, fragmentShader: FACE })); face.position.z = 0.012;
      const need = new THREE.Mesh(gNeed, mNeed), cap = new THREE.Mesh(gCap, mCap), glass = new THREE.Mesh(gGlass, mGlass); need.position.z = 0.07; glass.renderOrder = 3;
      g.add(new THREE.Mesh(gBez, mBez), face, need, cap, glass); scene.add(g);
      return { id, U, x, y, R, need, n: 0, v: 0 };
    });
    scene.add(wall);

    let cur = d.n;
    const aim = () => {
      for (const b of dials) { b.s = b.id === 'big' ? d.big[cur] : d.r[b.id][cur]; b.u = d.use[b.id](cur); b.to = (b.s || 0) / 1000; b.off = b.s == null || b.u == null ? 0 : Math.abs(b.s - b.u); b.U.uNo.value = b.s == null ? -1 : b.s / 10; }
      const far = dials.slice(1).sort((p, q) => q.off - p.off).slice(0, 3); for (const b of dials) b.hot = far.includes(b) && b.off > 40 ? 1 : 0;      // a light behind the three furthest from their own usual
    }; aim();
    const tU = { el: ctx.tag('', '#EAF6FF', 'l'), p: V(0, 0, 0), key: 1 };
    const label = () => { const h = dials[0]; tU.hide = h.u == null; if (h.u == null) return; tU.el.firstChild.textContent = p0(h.u) + ' is usual'; tU.w = null; }; label();
    ctx.scrub({ label: 'Walk through the days', n: d.days.length, value: d.n, walk: true, fmt: (i) => day(d.days[i]).slice(4) + ' ' + String(d.days[i]).slice(0, 4), on: (i) => { cur = i; aim(); label(); words(d, i); if (ctx.still) ctx.redraw(); } });
    const picks = () => dials.filter((b) => b.s != null).map((b) => ({ at: () => V(b.x, b.y, b.R * 0.1), kick: day(d.days[cur], true), title: b.id === 'big' ? 'Average of 15 of the biggest names' : d.names[b.id] + ' (' + b.id.replace('QQQ', 'Nasdaq-100') + ')', color: '#8FE3FF',
      rows: [['Sold short, off-exchange', p1(b.s)], ['Usual', b.u == null ? '' : p1(b.u)], ['Against usual', b.u == null ? '' : place(b.s, b.u)], ...openRow(d, b.id, cur)] }));
    const T0 = V(0, 0, 0), rest = rested(); let age = 0; if (rest) { age = 9; for (const b of dials) b.n = b.to; }
    const B = {
      scene, camera, target: T0, tags: [tU], picks,
      update(t, dt, cam) {
        /* the wall has a front only: turning it swings it, it never shows its back */
        const c = cam.position, L = c.length(), yaw = 0.62 * Math.sin(Math.atan2(c.x, c.z)), pi = Math.asin(H.clamp(c.y / L, -1, 1)); c.set(L * Math.cos(pi) * Math.sin(yaw), L * Math.sin(pi), L * Math.cos(pi) * Math.cos(yaw)); cam.lookAt(T0); cam.updateMatrixWorld();
        const calm = ctx.still || !dt; age += dt; dials.forEach((b, i) => {
          const to = calm || age > 0.25 + i * 0.035 ? b.to : 0;                                     // the opening: the wall wakes dial by dial, once
          if (calm || (rest && REDUCED)) { b.n = to; b.v = 0; } else { let left = Math.min(dt, 0.1); while (left > 0) { const h = Math.min(left, 1 / 120); b.v += ((to - b.n) * 150 - b.v * 15) * h; b.n += b.v * h; left -= h; } }      // a sprung needle: a little past, and back
          const k = calm ? 1 : 1 - Math.exp(-dt * 8), U = b.U; U.uV.value = H.clamp(b.n, 0, 1); U.uN.value = b.n; U.uU.value = b.u == null ? -1 : (U.uU.value < 0 ? b.u / 1000 : U.uU.value + (b.u / 1000 - U.uU.value) * k);
          b.need.rotation.z = -(b.n - 0.5) * SWEEP; lit.value[i] += (b.hot - lit.value[i]) * k; U.uLit.value = lit.value[i];
        });
        const h = dials[0], a = (h.U.uU.value - 0.5) * SWEEP; tU.p.set(h.x + Math.sin(a) * h.R * 0.6, h.y + Math.cos(a) * h.R * 0.6, h.R * 0.03);
      },
      dispose() { tex.dispose(); TX.value.dispose(); },
    };
    return filmed(B, { hw: HW - 0.6, hh: HH - 0.6, dist: 250, redraw: ctx.redraw });
  },
};

/** the one sentence, for any day of the walk */
function line(d, i) {
  const b = d.big[i], u = d.use.big(i), rk = d.rank[i], when = day(d.days[i], String(d.days[i]).slice(0, 4) !== String(d.days[d.n]).slice(0, 4)); if (b == null) return 'No number for ' + when + '.';
  const how = rk == null ? '' : rk >= 80 ? ', more than on ' + rk + '% of days in the year before' : rk <= 20 ? ', less than on ' + (100 - rk) + '% of days in the year before' : ', a normal day';
  return 'In the average big name, ' + p0(b) + ' of off-exchange trading was sold short on ' + when + how + '. Mostly dealers at work, not bets.';
}
const openAt = (d, i) => { const o = d.open.days; let k = -1; while (k + 1 < o.length && o[k + 1] <= d.days[i]) k++; return k; };
function openRow(d, t, i) { const o = d.open.t[t], k = openAt(d, i); return !o || k < 0 || o.m[k] == null ? [] : [['Still open', o.m[k].toFixed(1) + ' million shares']]; }

/** what changes with the slider: the number on top and the bars by name */
function words(d, i) {
  put('big', d.big[i] == null ? '—' : p1(d.big[i])); put('asof', 'average of 15, off-exchange'); const o = document.querySelector('.hub-one'); if (o && o.lastChild) o.lastChild.nodeValue = line(d, i);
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
  const s = svg('svg', { class: 'sk-hist', viewBox: `0 0 ${W} ${HH}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': 'Share sold short in the average big name, week by week since ' + String(d.days[0]).slice(0, 4) });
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
  const N3 = [['high', 'Heavy short days'], ['low', 'Light short days'], ['all', 'Any day']], nx = $('skNext'), qx = $('skNextQ');
  follow(nx, d.follow, N3, [1, 5, 20]); follow(qx, d.followQ, N3, [1, 5, 20]);
  const L = [luck(d.follow), luck(d.followQ)].filter(Boolean).sort((x, y) => x.p - y.p)[0], lucky = !L || L.p > 0.05 / 12;      // twelve cells were looked at, so the bar is twelve times higher
  if (qx && L) qx.append(el('p', 'sk-p sk-note', 'Heavy = in the top fifth of the year before it, light = in the bottom fifth. Counted ' + d.follow.from.slice(0, 4) + ' to ' + d.follow.to.slice(0, 4) + ' on NQ futures closes. The best of the twelve cells is matched by ' + (100 * L.p).toFixed(L.p < 0.1 ? 1 : 0) + '% of random shifts of the calendar, ' + (lucky ? 'and with twelve tries that is luck until proven otherwise.' : 'which is rare even with twelve tries: worth watching, not proven.')));
  const lq = d.followQ && d.followQ.spans && d.followQ.spans[5], yr = d.lightQ || [];
  if (qx && lq && lq.low && yr.length) { const w = yr.filter((y) => y[2] < y[3]).length;
    qx.append(el('p', 'sk-p', 'The closest thing to a pattern: after a light day in QQQ, NQ was higher five days on ' + lq.low.up + '% of ' + lq.low.n + ' times against ' + lq.all.up + '% after any day. It did worse than its own average in ' + w + ' of ' + yr.length + ' years. On the latest day QQQ was ' + (d.rk.QQQ <= 20 ? 'light.' : d.rk.QQQ >= 80 ? 'heavy.' : 'in its normal range.') + ' Not proven, so nothing to trade on.')); }
  const m = $('skMeans'), f = d.follow.spans && d.follow.spans[5];
  const odd = d.order.filter((t) => d.r[t][d.n] != null && d.use[t](d.n) != null).map((t) => [t, d.r[t][d.n], d.use[t](d.n)]).sort((x, y) => Math.abs(y[1] - y[2]) - Math.abs(x[1] - x[2])).slice(0, 2);
  if (m) m.textContent = f && f.high ? 'A high number does not mean big money is betting against tech: most of these short sales are dealers filling somebody\'s buy order. Five days after a heavy short day NQ was higher ' + f.high.up + '% of the time, after any day ' + f.all.up + '%. ' + (lucky ? 'So it is no signal on its own. ' : '') + 'What it does show is who is not acting like themselves: on the latest day ' + odd.map(([t, x, u]) => (t === 'QQQ' ? 'the QQQ fund' : d.names[t]) + ' (' + p0(x) + ', usually ' + p0(u) + ')').join(' and ') + '.' : 'Not enough history yet to say.';
  const src = $('skSrc'); if (src) src.textContent = 'How it is counted: every name counts the same, the big number is the plain average of the 15 shares.' + (d.together ? ' With all their shares in one pot the latest day was ' + p1(d.together) + ', because the busiest names weigh more there.' : '') + ' Source: ' + d.source + '. Trading day ' + day(d.asof, true) + ', read ' + made(d.built) + '. Heavy and light days are compared with NQ futures (data to ' + day(d.follow.to, true) + ').';
}
boot(hub);
