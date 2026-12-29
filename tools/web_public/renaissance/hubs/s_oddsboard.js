/* Odds board (wave 12-26, d-odds). A concert hall at night: six balconies, one question each, 100 people a balcony holding up a lit card. Ice blue =
 * lower (or a cut), white = the same, coral = higher (or a hike): the number of cards is the price the crowd on Kalshi pays, in 100. The strip of light
 * on the balcony's front is how often it really went that way before. The slider walks through the last 90 days and the cards turn.
 * Data: nq/hubs/oddsboard.json (tools/hubs/oddsboard_build.py). Read only, nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { studio, Grade, backdrop } from './film.js?v=1';

const DOC = document, $ = (id) => DOC.getElementById(id), NS = ['http', '://www.w3.org/2000/svg'].join('');
const COL = [[0.02, 0.50, 0.92], [0.52, 0.58, 0.64], [1.0, 0.105, 0.10]], CSS = ['#7CE9FF', '#C5D0D8', '#FF9A8F'], LONG = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const mon = (m) => LONG[+m.slice(5, 7) - 1], top = (v) => v.indexOf(Math.max(...v)), num = (x) => (x < 0 ? '−' : '') + H.int(Math.abs(x)), pct = (x) => Math.round(100 * x) + '%';
const table = (head, rows) => { const t = el('table', 'od-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); t.append(h);
  for (const r of rows) { const tr = el('tr'); r.forEach((x) => { const td = el('td'); if (Array.isArray(x)) { td.append(x[0]); if (x[1]) td.append(el('small', '', x[1])); if (x[2]) td.className = x[2]; } else td.textContent = x; tr.append(td); }); t.append(tr); } return t; };
/** shares -> whole people that add up to 100 */
export function people(v) { const f = v.map((x) => x * 100), o = f.map(Math.floor); let left = 100 - o.reduce((a, b) => a + b, 0); f.map((x, i) => [x - o[i], i]).sort((a, b) => b[0] - a[0]).forEach(([, i]) => { if (left > 0) { o[i]++; left--; } }); return o; }

/** a question in the reader's words: title, the three answers, the short label in the hall */
function words(a) {
  const x = a.last && a.last.x;
  if (a.q === 'fed') return { t: 'Fed, ' + mon(a.m), w: ['cut', 'hold', 'hike'], s: ['cut', 'hold', 'hike'], b: 'meetings since ' + a.base.from.slice(0, 4) };
  if (a.q === 'cpi') return { t: 'Inflation, ' + mon(a.m), w: ['under ' + x.toFixed(1) + '%', 'still ' + x.toFixed(1) + '%', 'over ' + x.toFixed(1) + '%'], s: ['lower', 'same', 'higher'], b: 'months since ' + a.base.from.slice(0, 4) };
  if (a.q === 'u3') return { t: 'Unemployment, ' + mon(a.m), w: ['under ' + x.toFixed(1) + '%', 'still ' + x.toFixed(1) + '%', 'over ' + x.toFixed(1) + '%'], s: ['lower', 'same', 'higher'], b: 'months since ' + a.base.from.slice(0, 4) };
  if (a.q === 'jobs') return { t: 'Jobs added, ' + mon(a.m), w: ['fewer than ' + num((x - 25) * 1000), 'close to ' + num(x * 1000), 'more than ' + num((x + 25) * 1000)], s: ['fewer', 'same', 'more'], b: 'months since ' + a.base.from.slice(0, 4) };
  return { t: 'Nasdaq-100, ' + H.md(a.m), w: ['under ' + H.int(x * 0.99), 'within 1% of ' + H.int(x), 'over ' + H.int(x * 1.01)], s: ['lower', 'same', 'higher'], b: a.base.days + '-day stretches since 2021' };
}
/** the market shuts one minute before the news */
function when(a) { const q = +a.close.slice(11, 13) * 60 + +a.close.slice(14, 16), z = q % 60 === 59 || q % 60 === 29 ? q + 1 : q, h = Math.floor(z / 60), m = String(z % 60).padStart(2, '0'); return H.md(a.close) + ', ' + (h % 12 || 12) + ':' + m + (h < 12 ? ' AM' : ' PM') + ' ET'; }

/** said against happened: the diagonal is a perfect crowd */
function calChart(cal) {
  const W = 360, Hh = 250, L = 40, B = 40, T = 12, R = 8, x = (v) => L + v * (W - L - R), y = (v) => T + (1 - v) * (Hh - T - B), s = DOC.createElementNS(NS, 'svg');
  const add = (t, a, txt) => { const e = DOC.createElementNS(NS, t); for (const k in a) e.setAttribute(k, String(a[k])); if (txt != null) e.textContent = txt; s.append(e); };
  s.setAttribute('viewBox', '0 0 ' + W + ' ' + Hh); s.setAttribute('class', 'od-c'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', 'What the crowd said against what happened: ' + cal.map((c) => pct(c.said) + ' said, ' + pct(c.was) + ' happened').join('; '));
  for (const v of [0, 0.5, 1]) { add('line', { class: 'ax', x1: L, x2: W - R, y1: y(v), y2: y(v) }); add('text', { x: L - 8, y: y(v) + 5, 'text-anchor': 'end' }, v * 100); add('text', { x: x(v), y: Hh - 22, 'text-anchor': v === 1 ? 'end' : 'middle' }, v * 100); }
  add('line', { class: 'dg', x1: x(0), y1: y(0), x2: x(1), y2: y(1) }); add('path', { d: cal.map((c, i) => (i ? 'L' : 'M') + x(c.said).toFixed(1) + ' ' + y(c.was).toFixed(1)).join('') });
  for (const c of cal) add('circle', { cx: x(c.said), cy: y(c.was), r: Math.max(3.5, Math.min(9, Math.sqrt(c.n) * 0.7)) });
  add('text', { x: x(0.5), y: Hh - 3, 'text-anchor': 'middle' }, 'crowd said, in 100'); add('text', { x: L + 8, y: T + 24 }, 'happened, in 100'); return s;
}

const hub = {
  id: 'oddsboard', still: 9, clear: 0x000000,
  bloom: { strength: 0.4, radius: 0.55, threshold: 0.9 },
  orbit: { yaw: 0.0, pitch: 0.06, dist: 26, minPitch: -0.02, maxPitch: 0.6, drift: 0.09 },
  oneK: 'Now', one({ r }) { return r.headline; },
  async data() { const r = await json('../../nq/hubs/oddsboard.json').catch(() => { throw new Error('the crowd’s prices did not load. Check the signal and open this page again.'); }); if (!r.ask || r.ask.length < 3) throw new Error('no prices on file yet'); return { r, A: r.ask.map((a) => ({ ...a, k: words(a) })) }; },
  text({ r, A }) {
    const f = A[0], n = people(f.v), i = top(n), c = r.record, W = { fed: 'Fed', cpi: 'Inflation', u3: 'Unemployment', jobs: 'Jobs' }, hh = +r.asof.slice(11, 13);
    put('span', 'prices of ' + H.md(r.asof) + ', ' + (hh % 12 || 12) + ':' + r.asof.slice(14, 16) + (hh < 12 ? ' AM' : ' PM') + ' ET'); put('big', n[i]); put('bigK', 'in 100 say ' + f.k.s[i] + ', ' + mon(f.m));
    put('cap', 'One balcony is one question, one lit card is one chance in 100. Ice blue says lower or a cut, white the same, coral higher or a hike, measured against the last number. The strip of light on the balcony’s front is how often it really went that way before. The slider goes back 90 days.');
    const box = $('odQ');
    for (const a of A) { const p = people(a.v), b = people(a.base.v), q = el('div', 'od-q', a.k.t); q.append(el('small', '', when(a)));
      const g = el('div', 'od-bar'); [['Crowd', p, ''], ['Before', b, 'is-old']].forEach(([nm, v, cl]) => { g.append(el('span', '', nm)); const d = el('div', cl); d.setAttribute('role', 'img'); d.setAttribute('aria-label', nm + ': ' + v.map((x, j) => a.k.w[j] + ' ' + x).join(', ')); v.forEach((x, j) => { if (!x) return; const s = el('i', 'leh'[j], !cl && x >= 9 ? String(x) : ''); s.style.flex = String(x); d.append(s); }); g.append(d); });
      const j = top(p); box.append(q, g, el('p', 'od-n', p[j] + ' in 100 say ' + a.k.w[j] + '. Before: ' + Math.round(a.base.v[j] * a.base.n).toLocaleString('en-US') + ' of ' + H.int(a.base.n) + ' ' + a.k.b + ' (' + pct(a.base.v[j]) + ').')); }
    put('qN', 'Before = the same step from one number to the next, as first published. It ignores what is known today, so a gap to the crowd is news the crowd has, not a mistake.');
    const ago = (a, k) => { const d = new Date(Date.parse(r.asof.slice(0, 10) + 'T12:00Z') - k * 864e5).toISOString().slice(0, 10), q = a.days.filter((x) => x[0] <= d).slice(-1)[0]; return q ? people(q.slice(1)) : null; };
    const mv = A.map((a) => { const n0 = people(a.v), j = top(n0), w = ago(a, 7), m = ago(a, 30); return { a, j, n: n0[j], w: w && w[j], m: m && m[j], d: w ? Math.abs(n0[j] - w[j]) : -1 }; }), big = mv.reduce((x, y) => (y.d > x.d ? y : x));
    put('mv', big.d > 2 ? 'The biggest move in 7 days: ' + big.a.k.t + '. ' + big.a.k.w[big.j][0].toUpperCase() + big.a.k.w[big.j].slice(1) + ' went from ' + big.w + ' to ' + big.n + ' in 100.' : 'Nothing moved by more than 2 in 100 in the last 7 days.');
    $('odMv').append(table(['Top answer', 'Now', '7 days ago', '30 days ago'], mv.map((x) => [[x.a.k.t, x.a.k.w[x.j]], String(x.n), x.w == null ? '—' : String(x.w), x.m == null ? '—' : String(x.m)])));
    const nx = A.find((a) => a.rng && a.base.q);
    if (nx) { const h = nx.base.q.map((v) => nx.last.x * (1 + v / 100)); put('rng', 'For ' + H.md(nx.close) + ' the crowd puts 8 in 10 chances between ' + H.int(nx.rng[0]) + ' and ' + H.int(nx.rng[1]) + '. NQ’s own ' + nx.base.days + '-day moves since 2021 would say ' + H.int(h[0]) + ' to ' + H.int(h[1]) + ', so the crowd expects ' + (nx.rng[1] - nx.rng[0] > (h[1] - h[0]) * 1.1 ? 'more' : nx.rng[1] - nx.rng[0] < (h[1] - h[0]) * 0.9 ? 'less' : 'about the usual') + ' movement' + (nx.rng[1] - nx.rng[0] > (h[1] - h[0]) * 1.1 || nx.rng[1] - nx.rng[0] < (h[1] - h[0]) * 0.9 ? ' than usual.' : '.'));
      put('rngN', 'Index points, counted from the ' + H.md(nx.last.m) + ' close of ' + H.int(nx.last.x) + '. ' + H.int(nx.base.n) + ' stretches of ' + nx.base.days + ' trading days; they overlap. Kalshi sells this in 500-point steps, so its range is rough and a little too wide.'); }
    const B = Object.entries(c.by), tot = B.reduce((s, [, x]) => s + x.n, 0), hit = B.reduce((s, [, x]) => s + x.hit, 0), said = B.reduce((s, [, x]) => s + x.said * x.n, 0) / Math.max(1, tot);
    const gap = hit / tot - said, luckGap = 2 * Math.sqrt(said * (1 - said) / tot), fd = c.by.fed;
    put('rec', 'The night before the news, the crowd’s top answer was right ' + hit + ' of ' + tot + ' times (' + pct(hit / tot) + '). It had given itself ' + pct(said) + ', ' + (Math.abs(gap) < luckGap ? 'so it knows how sure it should be.' : gap < 0 ? 'so it is too sure of itself.' : 'so it is better than it thinks.') + (fd && fd.hit === fd.n ? ' On the Fed it has not missed once in ' + fd.n + ' meetings; the misses are all in the numbers.' : ''));
    if (c.cal.length > 2) $('odCal').append(calChart(c.cal));
    $('odRec').append(table(['Night before', 'Right', 'It said'], B.map(([k, x]) => [W[k], [x.hit + ' of ' + x.n, pct(x.hit / x.n)], pct(x.said)])));
    put('recN', H.int(c.prices) + ' prices from ' + c.events + ' settled questions since ' + new Date(c.from * 1000).getUTCFullYear() + ', taken at midnight ET before each release. A bigger dot is more prices. Prices of one release move together, so they count for less than their number.');
    const q = r.nq, row = (nm, x) => [[nm, x.n + ' days'], x.n ? [x.up5 + '%', (x.avg5 > 0 ? '+' : x.avg5 < 0 ? '−' : '') + Math.abs(x.avg5).toFixed(2) + '%'] : '—', x.n ? [x.upd + '%', (x.avgd > 0 ? '+' : x.avgd < 0 ? '−' : '') + Math.abs(x.avgd).toFixed(2) + '%'] : '—'];
    const luck = (p) => (p == null ? 'an unknown number of' : p < 0.001 ? 'under 1 in 1,000' : Math.max(1, Math.round(p * 100)) + ' in 100');
    if (q && q.cpi && q.cpi.above.n && q.cpi.below.n) {
      put('nq', 'Inflation above the crowd’s top answer: NQ was up in the first 5 minutes ' + q.cpi.above.up5 + '% of the time. Below it: ' + q.cpi.below.up5 + '%. On ordinary mornings: ' + q.usual.up5 + '%.');
      $('odNq').append(table(['NQ up from 8:30 ET', 'to 8:35', 'to 4 PM'], [row('Inflation above', q.cpi.above), row('Inflation as said', q.cpi.in), row('Inflation below', q.cpi.below), row('Jobs above', q.jobs.above), row('Jobs as said', q.jobs.in), row('Jobs below', q.jobs.below), row('Other days', q.usual)]));
      put('nqN', 'The small number is the average move. Chance alone would split above and below this far ' + luck(q.cpi.p) + ' times for inflation and ' + luck(q.jobs.p) + ' for jobs (first 5 minutes). Few days: read it as a direction, not a rate.');
      const w = q.cpi, ns = w.above.n + w.below.n, sz = (w.above.n * w.above.size5 + w.below.n * w.below.size5) / ns;
      put('means', 'Inflation mornings are fast even when the crowd is right: NQ moved ' + w.in.size5.toFixed(2) + '% on average in the first 5 minutes, against ' + q.usual.size5.toFixed(2) + '% on an ordinary morning. When the crowd was wrong it moved ' + sz.toFixed(2) + '% (' + ns + ' releases), and the side of the miss set the direction: colder went up, hotter mostly went down. It is over in minutes and nobody knows the miss beforehand, so the use is knowing which release is still open, not betting on it.');
    }
    put('cannot', 'Kalshi’s crowd is small next to the futures market, and its thin questions jump around: a price here can be off by several points. A quote wider than 8 cents is left out. The chances are what people pay, not what will happen.');
    put('src', 'Source: ' + r.src + '. Read ' + r.asof.replace('T', ' ') + ' ET. Nothing here places a bet.');
  },
  build(ctx, { A }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(24, 1, 0.1, 400), phone = innerWidth < 900, NB = A.length, ROW = 4, PER = 25, N = NB * 100;
    backdrop(scene, 0x06090e, 0x010203); scene.environment = studio(ctx.renderer, { keyK: 5, rim: 0xcfe0f4, rimK: 6, fill: 0x6a86a4, fillK: 1.6, room: 0x070a0f });
    const RAD = 9, STEP = 0.0231, RISE = 0.185, DEEP = 0.2, FL = 1.36, HALF = PER / 2 * STEP + 0.034, y0 = (b) => (NB - 1 - b) * FL;
    /* a curved bar: an arc from angle a to b, radius r0 to r1, height h0 to h1. The hall curves toward you, its centre is furthest away */
    const arc = (a, b, r0, r1, h0, h1, seg = 48) => { const P = [], I = [], ring = [[r0, h0], [r0, h1], [r1, h1], [r1, h0]];
      for (let f = 0; f < 4; f++) { const p = ring[f], q = ring[(f + 1) % 4], base = P.length / 3; for (let i = 0; i <= seg; i++) { const t = a + (b - a) * i / seg; for (const c of [p, q]) P.push(Math.sin(t) * c[0], c[1], RAD - Math.cos(t) * c[0]); if (i < seg) { const k = base + i * 2; I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); return g; };
    const lac = new THREE.MeshStandardMaterial({ color: 0x24303d, metalness: 0.7, roughness: 0.3, side: THREE.DoubleSide }), wallM = new THREE.MeshStandardMaterial({ color: 0x080b10, metalness: 0, roughness: 0.95, side: THREE.DoubleSide }), stepM = new THREE.MeshStandardMaterial({ color: 0x0c1118, metalness: 0.2, roughness: 0.7, side: THREE.DoubleSide }), rail = new THREE.MeshStandardMaterial({ color: 0xb9c6d2, metalness: 1, roughness: 0.2, side: THREE.DoubleSide });
    const front = RAD - 0.16, hist = [], glow = [];
    for (let b = 0; b < NB; b++) { const y = y0(b), add = (g, m) => { const o = new THREE.Mesh(g, m); o.position.y = y; scene.add(o); return o; };
      add(arc(-HALF, HALF, front, front + 0.05, -0.2, 0.06), lac); add(arc(-HALF, HALF, front - 0.03, front + 0.06, 0.06, 0.085), rail); add(arc(-HALF, HALF, front, front + 1.1, -0.24, -0.2), lac); const wm = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color(0, 0, 0) } }, vertexShader: 'varying float vY; varying float vX; void main(){ vY = position.y; vX = position.x; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform vec3 c; varying float vY; varying float vX; void main(){ float p = .55 + .45 * smoothstep(.42, .5, abs(fract(vX * 2.6) - .5)); float g = exp(-pow((vY - .62) * 2.1, 2.)); gl_FragColor = vec4(vec3(.0025, .0036, .005) + c * g * .075 * p, 1.); }' }); glow.push(wm.uniforms.c.value); add(arc(-HALF, HALF, front + 1.02, front + 1.03, -0.24, FL - 0.24), wm);
      for (const s of [-1, 1]) add(arc(s > 0 ? HALF : -HALF - 0.012, s > 0 ? HALF + 0.012 : -HALF, front - 0.02, front + 1.1, -0.24, FL - 0.24, 2), lac);
      for (let r = 0; r < ROW; r++) add(arc(-HALF, HALF, front + 0.1 + r * DEEP, front + 0.1 + (r + 1) * DEEP, -0.2, 0.01 + r * RISE * 0.97), stepM);
      let a = -HALF; A[b].base.v.forEach((v, j) => { const e = a + v * 2 * HALF; if (v > 0.004) { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(...COL[j]).multiplyScalar(j === 1 ? 0.34 : 0.55), side: THREE.DoubleSide }); add(arc(a + 0.0015, e - 0.0015, front - 0.02, front - 0.008, -0.13, -0.085, 24), m); hist.push(m); } a = e; }); }
    /* ---- the people: dark figures lit by their own cards */
    const body = new THREE.LatheGeometry([[0.0, 0], [0.07, 0], [0.078, 0.05], [0.066, 0.1], [0.03, 0.13], [0.022, 0.15], [0.04, 0.165], [0.046, 0.195], [0.036, 0.228], [0, 0.24]].map((p) => new THREE.Vector2(p[0], p[1])), ctx.lite ? 8 : 12);
    const men = new THREE.InstancedMesh(body, new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.1, roughness: 0.62 }), N), card = new THREE.PlaneGeometry(0.168, 0.128);
    const cards = new THREE.InstancedMesh(card, new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying vec2 vUv; varying vec3 vC; void main(){ vUv = uv; vC = instanceColor; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec2 vUv; varying vec3 vC; void main(){ vec2 p = abs(vUv - .5) * vec2(.168, .128) - vec2(.066, .046); float d = length(max(p, 0.)) - .016; if (d > 0.) discard; float e = smoothstep(-.012, 0., d); float g = .8 + .35 * vUv.y; vec3 c = gl_FrontFacing ? vC * g * (1. - .3 * e) : vC * .12; gl_FragColor = vec4(c, 1.); }' }), N);
    men.frustumCulled = cards.frustumCulled = false; for (const m of [men, cards]) { m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); for (let i = 0; i < N; i++) m.setColorAt(i, new THREE.Color(0, 0, 0)); scene.add(m); }
    const rnd = H.rng(26), P = []; for (let b = 0; b < NB; b++) for (let i = 0; i < 100; i++) { const c = Math.floor(i / ROW), r = i % ROW, a = (c - (PER - 1) / 2) * STEP + (r % 2 ? STEP * 0.25 : -STEP * 0.25), R = front + 0.2 + r * DEEP;
      P.push({ b, i, x: Math.sin(a) * R, y: y0(b) + 0.045 + r * RISE, z: RAD - Math.cos(a) * R, ry: -a, h: 0.94 + rnd() * 0.12, tl: (rnd() - 0.5) * 0.14, ph: rnd() * 6.28, sp: 0.5 + rnd() * 0.5, on: -1, to: -1, k: 1, wait: 0 }); }
    /* ---- the days: all 90, and today as the last step */
    const last = A.map((a) => new Map(a.days.map((d) => [d[0], d.slice(1)]))), all = [...new Set(A.flatMap((a) => a.days.map((d) => d[0])))].sort(), D = all.concat(['now']), now = A.map((a) => people(a.v)); let cur = now.map((x) => x), day = D.length - 1, hot = -1, start = false; const slow = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const at = (i) => A.map((a, b) => { if (D[i] === 'now') return now[b]; const v = last[b].get(D[i]); return v ? people(v) : null; });
    const aim = (wave) => { for (const p of P) { const n = cur[p.b], j = !n ? -1 : p.i < n[0] ? 0 : p.i < n[0] + n[1] ? 1 : 2; if (j !== p.to) { p.to = j; p.k = 0; p.wait = wave ? 0.5 + (NB - 1 - p.b) * 0.16 + Math.floor(p.i / ROW) * 0.028 : Math.floor(p.i / ROW) * 0.006; } } };
    const O = new THREE.Object3D(), Q = new THREE.Object3D(), c = new THREE.Color(), dim = new THREE.Color(0x0b1016);
    const paint = (t, dt) => { for (let i = 0; i < N; i++) { const p = P[i];
        if (p.k < 1) { if (p.wait > 0) p.wait -= dt; else { p.k = Math.min(1, p.k + dt * 3.2); if (p.k >= 0.5) p.on = p.to; } }
        const up = p.k < 1 && p.wait <= 0 ? Math.sin(p.k * Math.PI) : 0, sway = Math.sin(t * p.sp + p.ph) * 0.035, half = p.k < 0.5 ? p.k * 2 : 2 - p.k * 2, sh = hot < 0 || hot === p.b ? 1 : 0.22;
        O.position.set(p.x, p.y, p.z); O.rotation.set(0, p.ry, sway * 0.5); O.scale.set(1, p.h, 1); O.updateMatrix(); men.setMatrixAt(i, O.matrix);
        const lit = p.on >= 0; Q.position.set(p.x - Math.sin(p.ry) * -0.085, p.y + (lit ? 0.095 : 0.02) + up * 0.07, p.z + Math.cos(p.ry) * 0.085); Q.rotation.set(-0.12 + (p.k < 1 ? half * 1.5 : 0) + (lit ? 0 : -1.2), p.ry, p.tl + sway); Q.updateMatrix(); cards.setMatrixAt(i, Q.matrix);
        if (lit) c.setRGB(...COL[p.on]).multiplyScalar((p.on === 1 ? 0.85 : 1.15) * sh); else c.set(0x10161d); cards.setColorAt(i, c); c.multiplyScalar(0.2).add(dim); men.setColorAt(i, c); }
      for (let b = 0; b < NB; b++) { const n = cur[b], g = glow[b], e = dt ? Math.min(1, dt * 4) : 1, s = hot < 0 || hot === b ? 1 : 0.25; for (let k = 0; k < 3; k++) { const v = n ? s * (n[0] * COL[0][k] + n[1] * COL[1][k] + n[2] * COL[2][k]) / 100 : 0, q = 'rgb'[k]; g[q] += (v - g[q]) * e; } }
      men.instanceMatrix.needsUpdate = cards.instanceMatrix.needsUpdate = men.instanceColor.needsUpdate = cards.instanceColor.needsUpdate = true; };
    const tags = A.map((a, b) => { const e = ctx.tag('<span class="od-tag"><b></b> <i></i></span>', CSS[1], ''), y = y0(b); e.querySelector('b').textContent = a.k.t; return { el: e, i: e.querySelector('i'), b, p: new THREE.Vector3(Math.sin(-HALF) * front + 0.02, y - 0.17, RAD - Math.cos(HALF) * front + 0.05) }; });
    const label = () => tags.forEach((g) => { const n = cur[g.b], j = n ? top(n) : 1, s = n ? n[j] + ' ' + A[g.b].k.s[j] : 'not open yet'; if (g.s !== s) { g.s = s; g.i.textContent = s; g.el.style.setProperty('--tag-c', CSS[j]); g.w = null; } });
    const picks = () => A.flatMap((a, b) => { const n = cur[b], h = a.base, past = D[day] !== 'now', it = { b, kick: (past ? 'Prices of ' + H.md(D[day]) + ', known ' : 'Known ') + when(a), title: a.k.t, color: CSS[n ? top(n) : 1], rows: !n ? [['That day', 'not open yet']] : a.k.w.map((w, j) => [w[0].toUpperCase() + w.slice(1), n[j] + ' in 100, before ' + pct(h.v[j])]).concat(past ? [] : [['Contracts traded', H.int(a.traded)]]), note: 'Before = ' + H.int(h.n) + ' ' + a.k.b + '.' };
      return [-0.8, -0.5, -0.2, 0.1, 0.4, 0.7].flatMap((u) => [0.1, 0.5].map((h2) => ({ ...it, p: new THREE.Vector3(Math.sin(u * HALF) * (front + 0.3), y0(b) + h2, RAD - Math.cos(u * HALF) * (front + 0.3)) }))); });
    ctx.scrub({ label: 'Day', walk: true, n: D.length, value: D.length - 1, fmt: (i) => (D[i] === 'now' ? 'Now' : H.md(D[i])), on: (i) => { cur = at(i); day = i; aim(false); { const n = cur[0], j = n ? top(n) : 1; put('big', n ? n[j] : '…'); put('bigK', n ? 'in 100 say ' + A[0].k.s[j] + (D[i] === 'now' ? ', ' + mon(A[0].m) : ', on ' + H.md(D[i])) : 'not open on ' + H.md(D[i])); } if (ctx.still || slow) { for (const p of P) { p.k = 1; p.on = p.to; } if (ctx.redraw) ctx.redraw(); } } });
    const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    return {
      scene, camera, target: new THREE.Vector3(0, (NB - 1) * FL / 2 + (phone ? 0.3 : 0.4), 0.4), tags, picks, passes: [new Grade({ exposure: 1.5, vignette: 0.3 })], frame: { w: phone ? 2.9 : 3.5, h: NB * FL / 2 + (phone ? 0.16 : 0.3) },
      onPick: (it) => { hot = it ? it.b : -1; },
      update(t, dt) { if (!start) { start = true; aim(true); if (ctx.still || slow) for (const p of P) { p.k = 1; p.on = p.to; } } paint(ctx.still || slow ? 0 : t, dt || 0); label(); },
    };
  },
};
boot(hub);
