/* Try machine (wave 12-26, d-odds). 10,000 made-up tries at an MFFU evaluation rain through a glass machine. A ball is one try: how far right
 * it hangs = where its money is between the loss limit (left wall) and the goal (right wall), how far it has fallen = trading days. It drops into
 * the column of the wall it touches; each column is a scale, full height = all 10,000. The white line on the right column is the same size with no
 * edge at all. Rules: nq/hubs/evals.json. The simulation: evals_sim.js. No account is read here. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { studio, Grade, backdrop } from './film.js?v=1';
import { many, wobble, coin, PASS, FAIL } from './evals_sim.js?v=1';

const DOC = document, $ = (id) => DOC.getElementById(id), N = 10000, DAYS = 60, COST = 0.03;
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const usd = (v) => '$' + Math.round(v).toLocaleString('en-US'), pc = (p) => (p > 0 && p < 0.01 ? 'under 1' : String(Math.round(p * 100))) + '%';
const table = (head, rows) => { const t = el('table', 'od-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); if (head.length) t.append(h);
  for (const r of rows) { const tr = el('tr'); r.forEach((x) => { const td = el('td'); if (Array.isArray(x)) { td.append(x[0]); if (x[1]) td.append(el('small', '', x[1])); } else td.textContent = x; tr.append(td); }); t.append(tr); } return t; };
const swap = (id, node) => { const b = $(id); b.textContent = ''; b.append(node); };

const S = { plan: 0, win: 40, step: 0, rr: 1.5, per: 2, seed: 1226, D: null, res: null, base: null, on: null };
const risk = () => S.step * S.D.plans[S.plan].eval.dd / 40, opt = (o = {}) => ({ win: S.win / 100, rr: S.rr, risk: risk(), per: S.per, cost: COST, days: DAYS, ...o });

function play() {
  const P = S.D.plans[S.plan]; S.res = many(P.eval, opt(), N, S.seed, true);
  S.base = many(P.eval, opt({ win: coin(S.rr) }), N, S.seed + 1);
}
function say(full) {
  const P = S.D.plans[S.plan], R = S.res, r = risk(), c = coin(S.rr) * 100, flat = Math.abs(S.win - c) < 0.75;
  $('oWin').textContent = S.win + ' of 100'; $('oRisk').textContent = usd(r); $('oRr').textContent = usd(r * S.rr) + ' (' + S.rr + ' to 1)'; $('oPer').textContent = String(S.per);
  $('iWin').setAttribute('aria-valuetext', S.win + ' of 100 trades won'); $('iRisk').setAttribute('aria-valuetext', usd(r)); $('iRr').setAttribute('aria-valuetext', S.rr + ' to 1');
  put('big', pc(R.p)); DOC.querySelector('.hub-one b').textContent = flat ? 'No edge' : S.win > c ? 'With an edge' : 'Losing';
  put('one', flat ? 'Wins and losses cancel out here, yet ' + H.int(R.pass) + ' of 10,000 made-up tries still pass. One pass proves nothing.'
    : H.int(R.pass) + ' of 10,000 made-up tries pass' + (R.days ? ', half of them by day ' + R.days : '') + '. Pure luck at this size: ' + H.int(S.base.pass) + '.');
  if (!full) return;
  put('span', 'rules read ' + H.md(S.D.checked) + ', ' + S.D.checked.slice(0, 4));
  put('cap', 'One ball is one made-up try. It hangs further right as the money nears the goal and further left as it nears the loss limit, and it falls one step a trading day, ' + DAYS + ' at most. The two columns are scales: full to the top is all 10,000. The white line is luck alone.');
  const f = many(P.pay, opt({ days: 120 }), N, S.seed + 2), both = R.p * f.p, m = Math.round(both * 1000), fees = 1000 * P.price, back = m * P.first * P.split;
  put('road', 'After a pass the count starts again at zero with the same loss limit, and the first payout needs ' + usd(P.pay.target) + ' in it. Of 1,000 made-up tries, ' + Math.round(R.p * 1000) + ' pass and ' + m + ' ever see a first payout.');
  swap('evRoad', table(['1,000 made-up tries', ''], [['Fees at ' + '$' + P.price.toFixed(2) + ' each', usd(fees)], ['First payouts, ' + m + ' at ' + usd(P.first * P.split), usd(back)], ['Fees for each first payout', m ? usd(fees / m) : 'none came']]));
  put('roadN', 'The first payout is counted at its minimum, after MFFU keeps ' + Math.round((1 - P.split) * 100) + '%. Later payouts are not counted. The fee is the 40%-off price seen on ' + H.md(S.D.prices) + '; the list price is ' + usd(P.list) + '.');
  rules(P);
  put('means', 'With no edge, a bigger size passes more often on the Builder plans, because luck gets to decide sooner. With a real edge it turns around: a moderate size passes most often and a big one throws the edge away. So a quick pass at a big size says nothing about the trading, and one fail at a fair size says little too. What moves the number most is the share of trades won against what a winner makes.');
}
function rules(P) {
  const e = P.eval; swap('evRules', table(['', P.name], [['Goal', usd(e.target)], ['Loss limit', [usd(e.dd), 'follows the best close, stops at +' + usd(e.lock)]], ['Daily stop', e.dll ? [usd(e.dll), 'ends the day, not the try'] : 'none'], ['Fewest days', String(e.min)], ['Best day', e.cons ? 'at most ' + Math.round(e.cons * 100) + '% of the total' : 'no limit']]));
  put('rulesN', 'Costs take ' + Math.round(COST * 100) + '% of the size on every trade, about one micro’s fee and one tick on a 40-point stop. No try trades longer than ' + DAYS + ' days.');
}
/** pass rate by win rate and size, in small slices so the picture never stops */
let job = 0;
function grid() {
  const id = ++job, P = S.D.plans[S.plan], c = Math.round(coin(S.rr) * 100), W = [c - 5, c, c + 5, c + 10, c + 15], Z = [2, 4, 6, 10, 16], n = 2000, t = el('table', 'ev-g'), h = el('tr'); h.append(el('th', '', 'Won'));
  Z.forEach((z) => h.append(el('th', '', usd(z * P.eval.dd / 40)))); t.append(h); const L = [];
  W.forEach((w) => { const tr = el('tr'); tr.append(el('th', '', w + '%')); Z.forEach((z) => { const td = el('td', '', '·'); td.style.setProperty('--a', '0'); tr.append(td); L.push([w, z, td]); }); t.append(tr); });
  swap('evGrid', t); let k = 0;
  const go = () => { if (id !== job) return; const [w, z, td] = L[k], q = many(P.eval, opt({ win: w / 100, risk: z * P.eval.dd / 40 }), n, 77 + k); td.textContent = pc(q.p).replace('under ', '<'); td.style.setProperty('--a', (q.p * 0.85).toFixed(2)); td.classList.toggle('is-d', q.p > 0.62); td.classList.toggle('is-me', w === S.win && z === S.step);
    if (++k < L.length) setTimeout(go, 12); };
  setTimeout(go, 60);
  put('grid', 'Share of made-up tries that pass, by trades won (down) and dollars lost on a losing trade (across), with a winner paying ' + S.rr + ' to 1.');
  put('gridN', c + '% is no edge before costs. Each box is 2,000 tries of its own, 50,000 in all, so a box can be off by 2 points. The best box is the best of 25 looks at invented trades: a map, not a plan.');
}

const hub = {
  id: 'evals', still: 40, clear: 0x000000,
  bloom: { strength: 0.32, radius: 0.5, threshold: 0.95 },
  orbit: { yaw: -0.16, pitch: 0.13, dist: 20, minPitch: 0.0, maxPitch: 0.9, drift: 0.08 },
  async data() {
    S.D = await json('../../nq/hubs/evals.json').catch(() => { throw new Error('the rules did not load. Check the signal and open this page again.'); });
    S.step = 6; play(); return S.D;
  },
  text() {
    DOC.body.classList.add('has-one'); say(true); grid();
    put('cannot', 'Real trades are not coin tosses: they come in streaks, stops slip, and a person changes size after a loss. A trade’s dip on the way to its goal can also touch the loss limit, and this machine does not see dips. Read every number here as kinder than life.');
    put('src', 'Rules: ' + S.D.src + ', read ' + S.D.checked + '. The simulation repeats itself exactly for the same settings; 95 of 100 fresh runs land within ' + (100 * wobble(S.res.p, N)).toFixed(1) + ' points of this one.');
    const box = $('evPlans'), rows = [['iWin', 'win'], ['iRisk', 'step'], ['iRr', 'rr'], ['iPer', 'per']];
    S.D.plans.forEach((p, i) => { const b = el('button', '', p.name); b.type = 'button'; b.setAttribute('aria-pressed', String(i === S.plan)); b.addEventListener('click', () => { S.plan = i; [...box.children].forEach((q, j) => q.setAttribute('aria-pressed', String(j === i))); play(); say(true); grid(); if (S.on) S.on(true); }); box.append(b); });
    for (const [id, k] of rows) { const e = $(id); e.value = String(S[k]);
      e.addEventListener('input', () => { S[k] = +e.value; play(); say(false); if (S.on) S.on(false); });
      e.addEventListener('change', () => { say(true); grid(); if (S.on) S.on(true); }); }
    const g = el('button', 'ev-go'); g.type = 'button'; g.setAttribute('aria-label', 'Drop 10,000 new tries'); g.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.6-5.9M20 3v4.5h-4.5"/></svg>'; g.addEventListener('click', () => { S.seed += 10; play(); say(true); if (S.on) S.on(true); }); DOC.querySelector('.hub-row h1').after(g);
  },
  build(ctx) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, 1, 0.1, 400), phone = innerWidth < 900;
    backdrop(scene, 0x070b11, 0x010203);
    scene.environment = studio(ctx.renderer, { keyK: 11, rim: 0xcfe6ff, rimK: 11, fill: 0x7f9db8, fillK: 2.4, room: 0x090d12 });
    const HT = 5.6, FW = 2.7, CW = 0.9, DP = 0.9, GAPX = 0.1, CX = FW / 2 + GAPX + CW / 2, NX = 12, NZ = 12, CELL = CW / NX, LAY = HT / (N / (NX * NZ)), RB = CELL * 0.54, MX = Math.floor(FW / CELL);
    /* ---- the frame: brushed steel posts and rails, a dark etched back with one line every 10 trading days */
    const steel = new THREE.MeshStandardMaterial({ color: 0xaeb9c4, metalness: 1, roughness: 0.28 }), box = new THREE.BoxGeometry(1, 1, 1), rig = new THREE.Group(); scene.add(rig);
    const bar = (x, y, z, sx, sy, sz, m = steel) => { const b = new THREE.Mesh(box, m); b.position.set(x, y, z); b.scale.set(sx, sy, sz); rig.add(b); return b; };
    const X = [-CX - CW / 2, -FW / 2, FW / 2, CX + CW / 2], T = 0.035, zf = DP / 2 + T, zb = -DP / 2 - T;
    for (const x of [X[0] - T / 2, X[3] + T / 2]) for (const z of [zf, zb]) bar(x, HT / 2, z, T, HT + 0.12, T);
    for (const s of [-1, 1]) for (const z of [zf, zb]) bar(s * (FW / 2 + GAPX / 2), HT / 2, z, T * 0.8, HT + 0.12, T);
    for (const y of [-0.04, HT + 0.04]) for (const z of [zf, zb]) bar(0, y, z, X[3] - X[0] + T * 2, T * 1.4, T);
    for (const y of [-0.04, HT + 0.04]) for (const x of [X[0] - T / 2, X[3] + T / 2]) bar(x, y, 0, T, T * 1.4, DP + T * 2);
    const wall = (x, c) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(DP, HT), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color(c) } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: 'uniform vec3 c; varying vec2 vUv; void main(){ float e = smoothstep(.06, 0., min(vUv.x, 1. - vUv.x)); gl_FragColor = vec4(c, .07 + .5 * e); }' })); m.rotation.y = Math.PI / 2; m.position.set(x, HT / 2, 0); m.renderOrder = 4; rig.add(m); };
    wall(-FW / 2 - GAPX / 2, 0xd8503f); wall(FW / 2 + GAPX / 2, 0x3fc4e6);
    const back = new THREE.Mesh(new THREE.PlaneGeometry(X[3] - X[0], HT), new THREE.ShaderMaterial({ uniforms: { uF: { value: FW / 2 / (X[3] - X[0]) }, uD: { value: DAYS / 10 } }, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform float uF; uniform float uD; varying vec2 vUv; void main(){ float x = abs(vUv.x - .5); float inF = step(x, uF); float k = mix(10., uD, inF); float y = vUv.y * k; float d = abs(fract(y + .5) - .5) / fwidth(y); float l = (1. - smoothstep(.4, 1.4, d)) * step(.02, vUv.y) * step(vUv.y, .98);
        vec3 c = mix(vec3(.006, .009, .013), vec3(.0015, .0022, .0032), smoothstep(.0, .5, x)); gl_FragColor = vec4(c + l * vec3(.035, .05, .062), 1.); }` }));
    back.position.set(0, HT / 2, zb - 0.02); rig.add(back);
    /* the funnel over the starting point, and the mark of luck on the right column */
    const hop = new THREE.Mesh(new THREE.LatheGeometry([[0.12, 0], [0.12, 0.16], [0.44, 0.52], [0.47, 0.52], [0.47, 0.55], [0.42, 0.55], [0.1, 0.18], [0.1, 0]].map((p) => new THREE.Vector2(p[0], p[1])), 48), new THREE.MeshStandardMaterial({ color: 0xc8d2dc, metalness: 1, roughness: 0.2, side: THREE.DoubleSide })); hop.position.y = HT + 0.09; rig.add(hop);
    const mark = new THREE.Mesh(box, new THREE.MeshBasicMaterial({ color: new THREE.Color(1.5, 1.55, 1.6) })); mark.scale.set(CW + 0.1, 0.014, 0.014); rig.add(mark);
    /* ---- the balls: one point each, shaded as steel in the fragment */
    const pos = new Float32Array(N * 3), tone = new Float32Array(N), geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage)); geo.setAttribute('aT', new THREE.BufferAttribute(tone, 1).setUsage(THREE.DynamicDrawUsage));
    const U = { uR: { value: RB }, uH: { value: 800 } };
    const mat = (mir) => new THREE.ShaderMaterial({ uniforms: { ...U, uM: { value: mir } }, transparent: !!mir, depthWrite: !mir, alphaToCoverage: !mir,
      vertexShader: 'attribute float aT; uniform float uR; uniform float uH; uniform float uM; varying float vT; varying float vZ; varying float vY; void main(){ vT = aT; vec3 p = position; vZ = p.z; vY = p.y; if (uM > .5) p.y = -p.y - .12; vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v; gl_PointSize = uH * uR * 2. * projectionMatrix[1][1] / -v.z * .5; if (position.y < -50.) gl_PointSize = 0.; }',
      fragmentShader: `uniform float uM; varying float vT; varying float vZ; varying float vY; void main(){ vec2 q = gl_PointCoord * 2. - 1.; q.y = -q.y; float r2 = dot(q, q); if (r2 > 1.) discard; vec3 n = vec3(q, sqrt(1. - r2));
        vec3 st = vec3(.34, .38, .42), lo = vec3(.78, .115, .07), hi = vec3(.05, .47, .68); vec3 c = vT < 0. ? mix(st, lo, -vT) : mix(st, hi, vT);
        float key = max(dot(n, normalize(vec3(-.45, .75, .5))), 0.), fil = max(dot(n, normalize(vec3(.8, .1, .5))), 0.); vec3 rf = reflect(vec3(0., 0., -1.), n);
        float soft = smoothstep(.80, .93, dot(rf, normalize(vec3(-.5, .72, .45)))), rim = pow(1. - n.z, 3.);
        vec3 o = c * (.10 + .95 * key + .22 * fil) + soft * mix(vec3(1.), c + .3, .35) * .85 + rim * vec3(.10, .15, .20); o *= mix(.35, 1., smoothstep(-.45, .4, vZ));
        float a = 1.; if (uM > .5) { a = .28 * exp(-vY * 2.2); } else { a = 1. - smoothstep(.86, 1., r2) * .75; } gl_FragColor = vec4(o, a); }` });
    const balls = new THREE.Points(geo, mat(0)), twin = new THREE.Points(geo, mat(1)); balls.frustumCulled = twin.frustumCulled = false; twin.renderOrder = 1; scene.add(balls, twin);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(30, 64), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'varying vec3 vW; void main(){ float r = length(vW.xz); gl_FragColor = vec4(vec3(.010, .015, .020) * exp(-r * r * .06), 1. - smoothstep(8., 26., r)); }' })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.07; scene.add(floor);

    /* the long exposure: the tracks of the first 900 tries, drawn as the rain passes */
    const LN = ctx.lite ? 500 : 900, lp = new Float32Array(LN * DAYS * 6), lc = new Float32Array(LN * DAYS * 6), lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.BufferAttribute(lp, 3)); lg.setAttribute('color', new THREE.BufferAttribute(lc, 3));
    const LU = { uA: { value: 0 } }, lines = new THREE.LineSegments(lg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: LU, vertexColors: true, vertexShader: 'varying vec3 vC; void main(){ vC = color; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform float uA; varying vec3 vC; void main(){ gl_FragColor = vec4(vC * uA, 1.); }' })); lines.frustumCulled = false; scene.add(lines);
    const trace = () => { let k = 0; const c = [[0.10, 0.12, 0.14], [0.012, 0.115, 0.17], [0.20, 0.026, 0.016]]; for (let i = 0; i < LN; i++) { const D = R.day[i], q = c[R.end[i]], o = i * R.W, z = -DP / 2 + 0.02 + (i % 9) * 0.004; for (let d = 0; d < D; d++) { for (const e of [d, d + 1]) { lp[k] = -FW / 2 + RB + (FW - 2 * RB) * R.path[o + e]; lp[k + 1] = HT - e / DAYS * HT; lp[k + 2] = z; const w = Math.min(1, (e + 1.5) / 18) * 0.42; lc[k] = q[0] * w; lc[k + 1] = q[1] * w; lc[k + 2] = q[2] * w; k += 3; } } } lg.setDrawRange(0, k / 3); lg.attributes.position.needsUpdate = lg.attributes.color.needsUpdate = true; };

    /* ---- the plan of one rain: when each ball is let go, and its seat in the pile (first come, first at the bottom) */
    const go = new Float32Array(N), jz = new Float32Array(N), jx = new Float32Array(N), rx = new Float32Array(N), ry = new Float32Array(N), rz = new Float32Array(N), DT = 0.085, WIN = 9, ord = new Uint32Array(N), arr = new Float32Array(N), jit = new Float32Array(N);
    { const r = H.rng(9); for (let i = 0; i < N; i++) { go[i] = r() * WIN; jz[i] = (r() - 0.5) * (DP - 0.12); jx[i] = (r() - 0.5) * 0.05; jit[i] = r() * 2 - 1; } }
    const slow = matchMedia('(prefers-reduced-motion: reduce)').matches;      // no rain: the balls are simply in their seats
    let R = null, clock = 0, calm = slow ? 1 : 0, rest = 0, nP = 0, nF = 0, nO = 0, lastEnd = 0;
    const seat = () => {
      R = S.res; for (let i = 0; i < N; i++) { arr[i] = go[i] + R.day[i] * DT; ord[i] = i; } ord.sort((a, b) => arr[a] - arr[b]); lastEnd = arr[ord[N - 1]] + 1.6;
      const c = [0, 0, 0]; for (let k = 0; k < N; k++) { const i = ord[k], e = R.end[i], n = c[e]++, nx = e ? NX : MX, per = nx * NZ, a = n % per, l = Math.floor(n / per), w = e ? CW : FW, q = (a * (e ? 89 : 265)) % per, off = l % 2 ? 0.25 : -0.25;
        rx[i] = (e === PASS ? CX : e === FAIL ? -CX : 0) - w / 2 + ((q % nx) + 0.5 + off * 0.8) * (w / nx); rz[i] = -DP / 2 + (Math.floor(q / nx) + 0.5 - off * 0.8) * (DP / NZ); ry[i] = RB + l * LAY + jit[i] * LAY * 0.22; rx[i] += jit[(i * 31) % N] * CELL * 0.16; rz[i] += jit[(i * 17) % N] * CELL * 0.16; }
      mark.position.set(CX, Math.max(0.02, S.base.p * HT), zf + 0.02);
      hop.position.x = -FW / 2 + FW * R.s0; trace();
    };
    const put3 = (i, x, y, z, t) => { const j = i * 3; pos[j] = x; pos[j + 1] = y; pos[j + 2] = z; tone[i] = t; };
    const paint = (dt) => {
      const T0 = HT, days = R.W - 1; nP = nF = nO = 0; const k = 1 - Math.exp(-dt * 11);
      for (let i = 0; i < N; i++) {
        const e = R.end[i], fin = e === PASS ? 1 : e === FAIL ? -1 : 0;
        if (calm) { const j = i * 3; if (pos[j + 1] < -50) { put3(i, rx[i], ry[i], rz[i], fin); } else put3(i, pos[j] + (rx[i] - pos[j]) * k, pos[j + 1] + (ry[i] - pos[j + 1]) * k, pos[j + 2] + (rz[i] - pos[j + 2]) * k, tone[i] + (fin * 0.95 - tone[i]) * k); if (e === PASS) nP++; else if (e === FAIL) nF++; else nO++; continue; }
        const a = clock - go[i]; if (a < 0) { pos[i * 3 + 1] = -99; continue; }
        const d = a / DT, D = R.day[i];
        if (d < D) { const n = Math.floor(d), f = d - n, s = R.path[i * R.W + n], q = R.path[i * R.W + n + 1], v = s + (q - s) * f * f * (3 - 2 * f); put3(i, -FW / 2 + RB + (FW - 2 * RB) * v + jx[i] * (1 - Math.abs(2 * v - 1)), T0 - d / days * T0, jz[i], v < 0.4 ? (v / 0.4 - 1) * 0.8 : (v - 0.4) / 0.6 * 0.8); continue; }
        const b = a - D * DT, y0 = T0 - D / days * T0, thru = Math.min(1, b / 0.22), h = Math.max(0, b - 0.1), drop = y0 - 4.6 * h * h, up = ry[i] > y0, y = up ? y0 + (ry[i] - y0) * Math.min(1, b / 0.4) : Math.max(ry[i], drop);
        const x0 = e === PASS ? FW / 2 : e === FAIL ? -FW / 2 : -FW / 2 + FW * R.path[i * R.W + D], m = thru * thru * (3 - 2 * thru); put3(i, x0 + (rx[i] - x0) * m, y, jz[i] + (rz[i] - jz[i]) * m, fin * 0.95 * m + (1 - m) * fin * 0.8);
        if (y <= ry[i] + 0.3 || up) { if (e === PASS) nP++; else if (e === FAIL) nF++; else nO++; }
      }
      geo.attributes.position.needsUpdate = geo.attributes.aT.needsUpdate = true;
    };
    S.on = (rain) => { seat(); rest = 0; if (ctx.still) { calm = 1; paint(9); if (ctx.redraw) ctx.redraw(); return; } if (rain && !slow) { calm = 0; clock = 0; for (let i = 0; i < N; i++) pos[i * 3 + 1] = -99; } else calm = 1; };
    seat(); for (let i = 0; i < N; i++) pos[i * 3 + 1] = -99;
    const mk = (cls, c) => { const e = ctx.tag('<span class="od-tag is-two is-mid ' + cls + '"><b></b><i></i></span>', c, ''); return { el: e, b: e.querySelector('b'), i: e.querySelector('i'), key: true, p: new THREE.Vector3() }; };
    const tF = mk('', '#FF9A8F'), tP = mk('', '#7CE9FF'), tO = mk('', '#C5D0D8'), tL = mk('', '#F4F6F8'); tF.b.textContent = 'Failed'; tP.b.textContent = 'Passed'; tO.b.textContent = 'Still going'; tL.b.textContent = 'Luck'; const tags = [tF, tP, tO, tL];
    const set = (g, v, x, y) => { const s = H.int(v); if (g.s !== s) { if (!g.s || g.s.length !== s.length) g.w = null; g.s = s; g.i.textContent = s; } g.p.set(x, y, zf); };
    return {
      scene, camera, target: new THREE.Vector3(0, HT * 0.5 + 0.12, 0), tags, passes: [new Grade({ exposure: 1.35, vignette: 0.3 })], frame: { w: phone ? 2.62 : 3.1, h: HT / 2 + (phone ? 0.55 : 0.75) },
      resize: (w, h, dpr) => { U.uH.value = h * dpr; },
      update(t, dt) {
        if (ctx.still) { calm = 1; paint(9); } else { clock += dt; if (!calm && clock > lastEnd) calm = 1; rest = calm ? rest + dt : 0; if (rest < 2.5) paint(dt); }
        LU.uA.value += ((calm ? 1 : Math.min(1, clock / WIN) * 0.3) - LU.uA.value) * (ctx.still ? 1 : Math.min(1, dt * 3)); const hy = (n) => n / N * HT; set(tF, nF, -CX, Math.min(HT - 0.2, hy(nF) + 0.5)); set(tP, nP, CX, Math.min(HT - 0.2, hy(nP) + 0.5)); set(tO, nO, 0, nO / (MX * NZ) * LAY + 0.42); tO.hide = nO < 60 || !calm;
        const near = Math.abs(S.base.p - R.p) < 0.075 || !calm; tL.hide = near; set(tL, S.base.pass, CX, S.base.p * HT + (S.base.p < R.p ? -0.02 : 0.1));
      },
      dispose() { S.on = null; job++; },
    };
  },
};
boot(hub);
