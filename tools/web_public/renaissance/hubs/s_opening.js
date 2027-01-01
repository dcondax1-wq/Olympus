/* Data hub "The first 30 minutes" (wave 12-26, lane d-river). Every full trading day since 2021 is one strand of light (nq/hubs/opening.json,
 * tools/hubs/opening_build.py). Out from the middle = time: 9:30 in the centre, 10 AM where all strands pass one ring of glass, 4 PM at the
 * rim. Up and down = NQ against its own 10 AM price, in opening ranges (the high minus the low of that day's first 30 minutes). Five petals =
 * five kinds of open, each as wide as it is common, its days sorted by how they ended: the part of a petal above the glass IS the share of
 * days that went higher. So five petals that look alike mean the kind of open says little. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=13';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=7';

const NAME = ['Straight up', 'Straight down', 'Turned up', 'Turned down', 'No winner'], COL = [0x2FA8FF, 0xFF3B55, 0x35D08E, 0xF068BE, 0x98A4BA], TXT = ['#58C7FF', '#FF6478', '#6FE3B4', '#F59AD0', '#B4BCCB'];
const WHAT = ['It opened near the low of its first 30 minutes and stood near the high at 10 AM.', 'It opened near the high of its first 30 minutes and stood near the low at 10 AM.', 'It dipped first, then climbed near the high by 10 AM.', 'It rose first, then sank near the low by 10 AM.', 'At 10 AM price stood in the middle of its first 30 minutes.'];
const TAU = Math.PI * 2, R0 = 2.2, R1 = 13, R2 = 44, UP = 5, GAP = 0.10;
const iso = (d) => '20' + d.slice(0, 2) + '-' + d.slice(2, 4) + '-' + d.slice(4), day = (d) => H.md(iso(d)) + ', 20' + d.slice(0, 2);
const sgn = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.int(Math.abs(x)), usd = (x) => (x < 0 ? '−$' : '$') + H.int(Math.abs(x));
const S = { k: 0, i: 0, paint: null, sc: null, redraw: null };

/** one day's line: NQ from its open, in opening ranges */
export function path(D, i) {
  const s = D.paths[i], o = []; for (let q = 0; q < s.length; q += 2) o.push((D.abc.indexOf(s[q]) * 90 + D.abc.indexOf(s[q + 1])) / 8099 * 2 * D.lim - D.lim); return o;
}
/** kind of open and typical day size for an opening of x points, against the last 20 openings */
export const sizeOf = (D, x) => D.width[x < D.lately / 1.3 ? 0 : x > D.lately * 1.3 ? 2 : 1];

const bar = (box, name, v, txt, o = {}) => {
  const d = document.createElement('div'); d.innerHTML = '<span></span><span class="dr-tr"><i></i></span><span></span>';
  d.children[0].textContent = name; d.children[2].textContent = txt; const t = d.children[1], f = t.firstChild; if (o.from != null) f.style.left = Math.min(o.from, v) + '%'; f.style.width = (o.from != null ? Math.abs(v - o.from) : v) + '%'; if (o.c) t.style.setProperty('--dr-c', o.c);
  if (o.ci) { const e = document.createElement('em'); e.style.left = o.ci[0] + '%'; e.style.width = (o.ci[1] - o.ci[0]) + '%'; t.appendChild(e); }
  if (o.at != null) { const u = document.createElement('u'); u.style.left = o.at + '%'; t.appendChild(u); }
  box.appendChild(d);
};

function sheet(D) {
  const btn = [...document.querySelectorAll('#kinds button')], what = document.getElementById('what'), of = D.k.split('').map(Number), base = Math.round(D.all.higher.p);
  const show = () => {
    const k = S.k, T = D.kinds[k], up = Math.round(T.higher.p), low = 100 - up, c = 'var(--dr-k' + k + ')';
    btn.forEach((b, i) => b.setAttribute('aria-pressed', String(i === k)));
    put('big', up + '%'); put('asof', 'higher at 4 PM than at 10');
    for (const q of ['above', 'inside', 'below']) put(q, Math.round(T[q].p) + '%');
    const real = T.higher.ci[0] > D.all.higher.p || T.higher.ci[1] < D.all.higher.p;
    oneLine(k === 1 || !real ? NAME[k] + ': after 10 AM NQ went ' + (k === 1 || k === 3 ? 'lower on ' + low + ' of 100 days. Any day: ' + (100 - base) + '.' : 'higher on ' + up + ' of 100 days. Any day: ' + base + '.') + (real ? ' A small tilt.' : ' No real edge.') : NAME[k] + ': higher on ' + up + ' of 100 days. Any day: ' + base + '. A small tilt.');
    put('kindT', NAME[k]); put('kindWhat', WHAT[k] + ' It happens on ' + Math.round(100 * T.n / D.n) + ' of 100 days.');
    what.textContent = '';
    for (const [n, q] of [['High breaks', 'hiBroke'], ['Low breaks', 'loBroke'], ['Both break', 'both'], ['Ends higher', 'higher']]) bar(what, n, T[q].p, Math.round(T[q].p) + '%', { c, ci: T[q].ci, at: T[q].luck });
    const other = k === 1 || k === 3 ? ['high', T.hiBroke] : ['low', T.loBroke];
    put('kindN', (k < 4 ? 'The ' + other[0] + ' of the first 30 minutes is no safe line: it still broke on ' + Math.round(other[1].p) + ' of 100 of these days. ' : '') + 'A side close to price breaks often by itself, so read each bar against its mark. ' + T.n + ' days; the thin line is the likely range.');
    const i = S.i, r = D.r[i], e = ['below its opening range', 'inside its opening range', 'above its opening range'][+D.e[i]];
    put('oneT', day(D.days[i])); put('oneLine2', NAME[of[i]] + '. The first 30 minutes covered ' + H.int(r) + ' points, from 10 AM to 4 PM NQ went ' + sgn(D.rest[i]) + ' points and closed ' + e + '.');
    if (S.paint) S.paint(); if (S.redraw) S.redraw();
  };
  S.pick = (i, quiet) => { S.i = i; S.k = of[i]; if (S.sc && !quiet) S.sc.value(i); show(); };
  S.i = D.n - 1; S.k = of[S.i];
  btn.forEach((b, k) => b.addEventListener('click', () => S.pick(D.k.lastIndexOf(String(k)))));
  S.sc = scrub({ label: 'Walk the days', n: D.n, value: D.n - 1, fmt: (i) => H.md(iso(D.days[i])) + ' ’' + D.days[i].slice(0, 2), on: (i) => { S.walking = true; S.pick(i, true); S.walking = false; } });          // the flower turns once the slider rests
  { const b = document.querySelector('.hub-scrub-b'); if (b) b.remove(); }

  const inp = document.getElementById('sz'); let x = Math.round(D.lately / 5) * 5;
  const size = (w) => {
    const W = sizeOf(D, x), p = W.size.map((v) => v * x); if (w !== false) inp.value = String(+x.toFixed(2));
    put('szLine', 'A day that opens like that usually covers about ' + H.int(p[1]) + ' points from its low to its high, ' + usd(p[1] * 2) + ' on one micro. 8 in 10 land between ' + H.int(p[0]) + ' and ' + H.int(p[2]) + '.');
    put('szN', { narrow: 'A narrow opening', usual: 'A usual opening', wide: 'A wide opening' }[W.k] + ' next to the last 20 (their middle: ' + H.int(D.lately) + ' points). ' + H.int(W.n) + ' days like it, ' + W.size[1].toFixed(1) + ' times the opening. The whole day, the part before 10 AM too. Checked on ' + D.check.size.n + ' later days: ' + D.check.size.in + ' in 100 landed inside, 80 was the aim.');
  };
  const set = (v, w) => { x = H.clamp(v, 1, 5000); size(w); };
  document.getElementById('szDn').addEventListener('click', () => set(Math.round(x) - 10)); document.getElementById('szUp').addEventListener('click', () => set(Math.round(x) + 10));
  inp.addEventListener('focus', () => inp.select()); inp.addEventListener('input', () => { const v = parseFloat(inp.value.replace(',', '.')); if (isFinite(v) && v > 0) set(v, false); }); inp.addEventListener('change', () => set(x));
  size(); show();
}

const HUB = {
  id: 'opening', still: 6, bloom: { strength: 0.5, radius: 0.55, threshold: 0.45 },
  orbit: { yaw: 0, pitch: 0.52, dist: 190, minPitch: -0.3, maxPitch: 1.5, minDist: 50, maxDist: 330, drift: 0.12 },
  data: () => json('../../nq/hubs/opening.json').catch(() => { document.body.classList.add('dr-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),

  text(D) {
    put('span', H.int(D.n) + ' full days, ' + H.md(D.from) + ' ' + D.from.slice(0, 4) + ' to ' + H.md(D.to) + ' ' + D.to.slice(0, 4));
    const M = D.trade, box = document.getElementById('money'), mx = 60, at = (v) => 50 + H.clamp(v, -mx, mx) / mx * 50;
    const good = M.kinds.map((t, i) => ({ t, i })).filter((q) => q.t.ci[0] > 0);
    put('moLine', good.length ? NAME[good[0].i] + ' made ' + usd(good[0].t.avg) + ' a day on one micro. Four kinds were tried, so treat it as a lead, not a plan.' : 'Not proven. Going with the opening from 10 AM to 4 PM on one micro: none of the four kinds beat zero for sure. The best, ' + NAME[M.kinds.reduce((b, t, i) => (t.avg > M.kinds[b].avg ? i : b), 0)].toLowerCase() + ', made ' + usd(Math.max(...M.kinds.map((t) => t.avg))) + ' a day and could still be luck.');
    M.kinds.forEach((t, i) => bar(box, NAME[i], at(t.avg), usd(t.avg) + ' a day', { from: 50, at: 50, c: 'var(--dr-k' + i + ')' }));
    bar(box, 'Buy every day', at(M.hold.avg), usd(M.hold.avg) + ' a day', { from: 50, at: 50, c: 'var(--dr-k4)' });
    put('moN', 'A count of past days, not trades anyone made. Buy after an up open, sell after a down open, no stop, ' + usd(M.cost).replace(/\d+$/, M.cost.toFixed(2)) + ' of costs a trip. Likely range for straight down: ' + usd(M.kinds[1].ci[0]) + ' to ' + usd(M.kinds[1].ci[1]) + ' a day, with a worst losing stretch of ' + usd(M.kinds[1].dd) + '.');
    const L = M.stop[1], lb = document.getElementById('lead'), top = Math.max(...L.years.map((y) => Math.abs(y[1]))), plus = L.years.filter((y) => y[1] > 0).length;
    const A = M.again || {}, e = A.es, bad = [A.nq && A.nq.h2.n && A.nq.h2.net <= 0 ? 'lost ' + usd(Math.abs(A.nq.h2.net)) + ' on NQ since July 2026' : '', e && e.all.avg < 5 ? 'made ' + usd(e.all.avg) + ' a day on ES (' + e.all.n + ' days since ' + H.md(e.from) + ' ' + e.from.slice(0, 4) + ')' : ''].filter(Boolean);
    put('leLine', (bad.length ? 'It did not hold up: it ' + bad.join(' and ') + '. ' : '') + 'Straight down, sold at 10 AM with a stop just above the high of the first 30 minutes: ' + usd(L.avg) + ' a day on one micro, ' + plus + ' of ' + L.years.length + ' years up, ' + L.win + ' winners in 100. The other three kinds made ' + [0, 2, 3].map((i) => usd(M.stop[i].avg)).join(', ') + '.');
    for (const [y, v] of L.years) bar(lb, String(y), 50 + v / top * 48, usd(v), { from: 50, at: 50, c: 'var(--dr-k1)' });
    put('leN', L.n + ' days, costs in. It won ' + L.pf.toFixed(2) + ' for every 1.00 it lost. Likely range ' + usd(L.ci[0]) + ' to ' + usd(L.ci[1]) + ' a day, worst losing stretch ' + usd(L.dd) + '. It is the best of eight things counted here, so some of it is luck. ' + (bad.length ? 'Tested and set aside.' : 'Not a plan.') + ' 2021 is only ten weeks.');
    const C = D.check, hb = document.getElementById('hold'), d = C.halves.map((h, j) => h.map((q) => q.higher - C.base[j])), keep = NAME.filter((_, i) => { const t = D.kinds[i].higher; return Math.sign(d[0][i]) === Math.sign(d[1][i]) && (t.ci[0] > D.all.higher.p || t.ci[1] < D.all.higher.p); });
    put('hoLine', keep.length ? keep.join(' and ') + ' is the only tilt that shows in both halves. The others change sides or sit inside plain luck.' : 'No kind of open leaned the same way in both halves.');
    NAME.forEach((n, i) => bar(hb, n, C.halves[1][i].higher, Math.round(C.halves[0][i].higher) + '% / ' + Math.round(C.halves[1][i].higher) + '%', { c: 'var(--dr-k' + i + ')', at: C.base[1] }));
    put('hoN', 'Days that ended higher than 10 AM: before July 2024 / after. The bar is the newer half, its mark is any day (' + Math.round(C.base[1]) + '%). Five kinds were tried, so one small tilt can still be chance.');
    put('src', 'Source: ' + D.source + '. Near the low / high means the bottom or top 30% of the first 30 minutes; with 25% or 35% every share moves less than 4 points. The coin toss flips every later 5-minute bar at random. Built ' + D.made.slice(0, 10) + '.');
    sheet(D);
  },

  build(ctx, D) {
    const { lite, tag } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, 0.1, 1200), G = new THREE.Group(); scene.add(G);
    const n = D.n, of = D.k.split('').map(Number), time = { value: 0 }, sel = { value: S.k }, amt = { value: 0 };
    const rad = D.at.map((a) => (a <= 5 ? R0 + (R1 - R0) * (a + 1) / 6 : R1 + (R2 - R1) * (a - 5) / 72)), P = D.paths.map((_, i) => path(D, i)), TEN = D.at.indexOf(5);
    const ang = new Float32Array(n), mid = [], arc = []; let a0 = 0; const free = TAU - 5 * GAP;
    for (let k = 0; k < 5; k++) { const ids = []; for (let i = 0; i < n; i++) if (of[i] === k) ids.push(i); ids.sort((p, q) => (P[p].at(-1) - P[p][TEN]) - (P[q].at(-1) - P[q][TEN])); const w = free * ids.length / n; ids.forEach((i, j) => { ang[i] = a0 + w * (j + 0.5) / ids.length; }); mid.push(a0 + w / 2); arc.push([a0, a0 + w]); a0 += w + GAP; }
    const hgt = (v) => UP * Math.sign(v) * Math.pow(Math.abs(v), 0.82), pos = (i, j, o) => { const r = rad[j], f = ang[i]; return o.set(Math.sin(f) * r, hgt(P[i][j] - P[i][TEN]), Math.cos(f) * r); };

    /* the strands: one instanced strip a piece, its kind and its time along for the shader */
    const J = rad.length, ns = n * (J - 1), A = new Float32Array(ns * 6), Kd = new Float32Array(ns * 4), v = new THREE.Vector3(); let q = 0;
    for (let i = 0; i < n; i++) for (let j = 0; j < J - 1; j++, q++) { pos(i, j, v); A.set([v.x, v.y, v.z], q * 6); pos(i, j + 1, v); A.set([v.x, v.y, v.z], q * 6 + 3); Kd.set([of[i], j / (J - 1), (j + 1) / (J - 1), i / n], q * 4); }
    const g = new THREE.InstancedBufferGeometry(), ib = new THREE.InstancedInterleavedBuffer(A, 6); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('iA', new THREE.InterleavedBufferAttribute(ib, 3, 0)); g.setAttribute('iB', new THREE.InterleavedBufferAttribute(ib, 3, 3)); g.setAttribute('iK', new THREE.InstancedBufferAttribute(Kd, 4)); g.instanceCount = ns;
    const vp = { value: new THREE.Vector2(400, 800) }, cols = { value: COL.map((c) => new THREE.Color(c)) }, grow = { value: 0 };
    const U = { uVP: vp, uC: cols, uT: time, uS: sel, uA: amt, uG: grow, uE: { value: lite ? 0.8 : 1 } };
    const strands = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: U,
      vertexShader: `attribute vec3 iA; attribute vec3 iB; attribute vec4 iK; uniform vec2 uVP; uniform vec3 uC[5]; uniform float uT; uniform float uS; uniform float uA; varying vec3 vC; varying float vS; varying float vP; varying float vY; varying float vD;
        void main(){ vec4 a = projectionMatrix * modelViewMatrix * vec4(iA, 1.), b = projectionMatrix * modelViewMatrix * vec4(iB, 1.); vec2 d = (b.xy / b.w - a.xy / a.w) * uVP; float L = length(d); d = L > 1e-4 ? d / L : vec2(1., 0.);
          float me = 1. - step(.5, abs(iK.x - uS)), hw = 1.15; vec4 p = mix(a, b, position.x); p.xy += vec2(-d.y, d.x) * position.y * hw / uVP * 2. * p.w;
          int k = int(iK.x + .5); vC = uC[k] * mix(1., mix(.16, 1.35, me), uA); vS = position.y; vP = mix(iK.y, iK.z, position.x); vY = mix(iA.y, iB.y, position.x); vD = iK.w; gl_Position = p; }`,
      fragmentShader: GLSL + `uniform float uT; uniform float uG; uniform float uE; varying vec3 vC; varying float vS; varying float vP; varying float vY; varying float vD;
        void main(){ if (vP > uG) discard; float e = 1. - abs(vS); float run = fract(vP - uT * .09 + h11(vD * 977.)); run = pow(run, 40.);
          float under = smoothstep(-.4, .6, vY), rim = smoothstep(.55, 1., vP); vec3 c = vC * mix(vec3(.42,.36,.50), vec3(1.), under);
          float a = e * (.13 + .30 * rim * rim) * uE * mix(.10, 1., smoothstep(.0, .30, vP)); c = c * a + mix(vC, vec3(1.), .5) * run * e * .55 * smoothstep(.12, .3, vP); gl_FragColor = vec4(c, 1.); }` }));
    strands.frustumCulled = false; strands.renderOrder = 3; G.add(strands);

    /* the rim: where each day ended */
    const ep = new Float32Array(n * 3), ek = new Float32Array(n * 2); for (let i = 0; i < n; i++) { pos(i, J - 1, v); ep.set([v.x, v.y, v.z], i * 3); ek.set([of[i], i / n], i * 2); }
    const eg = new THREE.BufferGeometry(); eg.setAttribute('position', new THREE.BufferAttribute(ep, 3)); eg.setAttribute('aK', new THREE.BufferAttribute(ek, 2)); const psz = { value: 6 };
    const ends = new THREE.Points(eg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...U, uP: psz },
      vertexShader: 'attribute vec2 aK; uniform vec3 uC[5]; uniform float uS; uniform float uA; uniform float uP; varying vec3 vC; void main(){ float me = 1. - step(.5, abs(aK.x - uS)); vC = uC[int(aK.x + .5)] * mix(1., mix(.18, 1.2, me), uA); vec4 p = modelViewMatrix * vec4(position, 1.); gl_PointSize = uP / -p.z; gl_Position = projectionMatrix * p; }',
      fragmentShader: 'uniform float uG; varying vec3 vC; void main(){ float d = length(gl_PointCoord - .5) * 2.; float a = smoothstep(1., .55, d) * .75 + smoothstep(.5, .0, d) * .5; gl_FragColor = vec4((vC + .25 * smoothstep(.5, 0., d)) * a * smoothstep(.96, 1., uG), 1.); }' })); ends.renderOrder = 4; G.add(ends);

    /* the glass: the 10 AM price, with a ring for every hour */
    const glass = new THREE.Mesh(new THREE.RingGeometry(R0, R2 + 1.2, lite ? 96 : 180, 1).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: {}, vertexShader: 'varying vec3 vW; varying vec3 vP; void main(){ vP = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `varying vec3 vW; varying vec3 vP; void main(){ vec3 V = normalize(cameraPosition - vW); vec3 n = vec3(0., V.y > 0. ? 1. : -1., 0.); float r = length(vP.xz), f = pow(1. - abs(V.y), 3.); vec3 s = studio(reflect(-V, n), vec3(.4,.6,1.), .1);
        float h = (r - ${R1.toFixed(1)}) / ${((R2 - R1) / 12).toFixed(5)} - 0., k = abs(fract((h + 1.) / 2. + .5) - .5) * 2. * ${((R2 - R1) / 12).toFixed(5)}, w = fwidth(r) * 1.2, ring = (1. - smoothstep(w * .5, w * 1.2, k)) * step(${(R1 + 0.5).toFixed(1)}, r);
        float ten = 1. - smoothstep(.06 + w, .16 + w, abs(r - ${R1.toFixed(1)})), rim = 1. - smoothstep(.04 + w, .10 + w, abs(r - ${R2.toFixed(1)}));
        gl_FragColor = vec4(film(vec3(.005,.009,.018) + s * (.012 + .2 * f)) + vec3(.16,.20,.27) * ring * .45 + vec3(.75,.85,1.) * ten * .7 + vec3(.40,.48,.60) * rim, .62); }` })); glass.renderOrder = 1; G.add(glass);

    /* the picked day */
    const one = lines(new Float32Array((J - 1) * 6), new THREE.Color(0xffffff), 2.2, { a: 1, solid: true, depthTest: false }); one.mesh.renderOrder = 6; G.add(one.mesh);
    const bead = new THREE.Mesh(new THREE.SphereGeometry(0.55, 20, 14), new THREE.MeshBasicMaterial({ color: 0xffffff })); bead.renderOrder = 7; G.add(bead);
    const tags = [], local = [], mk = (html, x, y, z, key, c) => { const t = { el: tag(html, c || '#DDE6F2'), p: new THREE.Vector3(), key }; tags.push(t); local.push(new THREE.Vector3(x, y, z)); return t; };
    const cT = mk('<b></b> <i></i>', 0, 0, 0, true, '#FFFFFF');
    NAME.forEach((t, k) => mk('<b>' + t + '</b> <i>' + Math.round(D.kinds[k].higher.p) + '% higher</i>', Math.sin(mid[k]) * (R2 + 3), 0, Math.cos(mid[k]) * (R2 + 3), false, TXT[k]));
    let yaw = 0, to = 0, want = 0;
    let wait = 0; const face = () => { const d = -mid[S.k]; to = yaw + Math.atan2(Math.sin(d - yaw), Math.cos(d - yaw)); };
    mk('10 AM', 0, 0, 0, false); mk('4 PM', 0, 0, 0, false);
    S.redraw = ctx.redraw;
    S.paint = () => {
      const i = S.i, f = []; for (let j = 0; j < J; j++) { pos(i, j, v); f.push(v.x, v.y, v.z); } const a = one.g.attributes.iA.data; a.array.set(segs(f)); a.needsUpdate = true; pos(i, J - 1, bead.position);
      local[0].copy(bead.position).multiplyScalar(1.02); cT.el.querySelector('b').textContent = H.md(iso(D.days[i])) + ' ’' + D.days[i].slice(0, 2); cT.el.querySelector('i').textContent = sgn(D.rest[i]) + ' pts after 10'; cT.w = null;
      local[6].set(Math.sin(arc[S.k][0] - GAP / 2) * R1, 0, Math.cos(arc[S.k][0] - GAP / 2) * R1); local[7].set(Math.sin(arc[S.k][0] - GAP / 2) * R2, 0, Math.cos(arc[S.k][0] - GAP / 2) * R2);
      sel.value = S.k; want = 1; clearTimeout(wait); if (S.walking) wait = setTimeout(face, 320); else face(); if (ctx.still) { yaw = to; amt.value = 1; }
    };
    S.paint(); yaw = to;
    const quick = ctx.still || (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })();
    const up = new THREE.Vector3(0, 1, 0);
    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, 0, 0), tags,
      picks: () => { const o = []; for (let i = 0; i < n; i++) if (of[i] === S.k) o.push({ at: () => pos(i, J - 1, new THREE.Vector3()).applyAxisAngle(up, yaw), i, color: TXT[of[i]], kick: NAME[of[i]], title: day(D.days[i]),
        rows: [['First 30 minutes', H.int(D.r[i]) + ' points'], ['10 AM to 4 PM', sgn(D.rest[i]) + ' points'], ['Closed', ['below the opening', 'inside the opening', 'above the opening'][+D.e[i]]]] }); return o; },
      onPick(it) { if (it) S.pick(it.i); },
      resize(w, h, dpr) { vp.value.set(w, h); psz.value = h * dpr * 1.05; },
      update(t, dt) {
        time.value = quick ? 0 : t; grow.value = quick ? 1.01 : 1.01 * H.ease(H.clamp((t - 0.2) / 2.4, 0, 1));
        yaw += (to - yaw) * (dt ? 1 - Math.exp(-dt * 3.2) : 1); amt.value += (want * 0.92 - amt.value) * (dt ? Math.min(1, dt * 3) : 1); G.rotation.y = yaw;
        bead.visible = one.mesh.visible = grow.value >= 1;
        for (let i = 0; i < tags.length; i++) tags[i].p.copy(local[i]).applyAxisAngle(up, yaw); cT.hide = grow.value < 1;
      },
    };
    return filmed(B, { hw: 47, hh: 34, dist: 190, redraw: ctx.redraw });
  },
};

if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
export default HUB;
