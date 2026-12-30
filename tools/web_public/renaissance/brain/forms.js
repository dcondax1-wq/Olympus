// The shapes of the second brain besides the brain itself: where every note goes. Pure numbers, seeded, the same every time.
// D: { N, grp: which cluster a note is in, rank: its place inside the cluster (0 = most links), when: 0 oldest .. 1 newest, size: notes per cluster, G, tall: a phone held upright }
// -> { pos: Float32Array(3N), labels: [[x,y,z] per cluster], box: [half width, half height], look: { yaw, pitch }, curve, sun, lines: [ax,ay,az,bx,by,bz,light,turn,0,colour,fromA,toB], dust }
const TAU = Math.PI * 2, GOLD = Math.PI * (3 - Math.sqrt(5));
export const FORMS = [['brain', 'Brain'], ['clusters', 'Clusters'], ['timeline', 'Timeline'], ['blocks', 'Blocks'], ['orbs', 'Orbs'], ['sunburst', 'Sunburst'], ['galaxy', 'Galaxy']];
const rnd = (s) => { s = (s * 2654435761) % 2147483647 || 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; };
const fib = (i, n) => { const y = n > 1 ? 1 - 2 * (i + .5) / n : 0, r = Math.sqrt(1 - y * y), a = i * GOLD; return [Math.cos(a) * r, y, Math.sin(a) * r]; };
// a step through n places that visits each one once and never lines up
const gcd = (a, b) => (b ? gcd(b, a % b) : a), step = (n) => { let k = Math.max(1, Math.round(n * .381966)); while (gcd(k, n) > 1) k++; return k; };
/** balls that do not touch, close together: their middles */
function pack(R, tall, gap) {
  const n = R.length, P = R.map((r, i) => { const f = fib(i, n), k = .5 + .9 * (i / n); return [f[0] * k * (tall ? .5 : 1.3), f[1] * k * (tall ? 2.6 : .7), f[2] * k * .8]; });
  for (let t = 0; t < 260; t++) { for (let i = 0; i < n; i++) { const pull = .012; P[i][0] -= P[i][0] * pull * (tall ? 4.2 : .8); P[i][1] -= P[i][1] * pull * (tall ? .75 : 2.4); P[i][2] -= P[i][2] * pull * (tall ? 3 : 1.6);
    for (let j = 0; j < i; j++) { const d = [0, 1, 2].map((k) => P[i][k] - P[j][k]), l = Math.hypot(...d) || 1e-3, need = R[i] + R[j] + gap; if (l < need) { const m = (need - l) / l * .5; for (let k = 0; k < 3; k++) { P[i][k] += d[k] * m * .5; P[j][k] -= d[k] * m * .5; } } } } }
  const c = [0, 1, 2].map((k) => { const v = P.map((p) => p[k]); return (Math.min(...v.map((x, i) => x - R[i])) + Math.max(...v.map((x, i) => x + R[i]))) / 2; }); return P.map((p) => p.map((x, k) => x - c[k]));
}
const box = (pos, N) => { const X = new Float32Array(N), Y = new Float32Array(N); for (let i = 0; i < N; i++) { X[i] = Math.hypot(pos[i * 3], pos[i * 3 + 2]); Y[i] = Math.abs(pos[i * 3 + 1]); } X.sort(); Y.sort(); const q = Math.min(N - 1, Math.floor(N * .985)); return [Math.max(.6, X[q]), Math.max(.6, Y[q])]; };

const MAKE = {
  // loose swarms, one per folder, the most linked note of each a little out in front so its links fan into it
  clusters(D) {
    const R = D.size.map((n) => .13 + .085 * Math.cbrt(n)), C = pack(R, D.tall, .13), pos = new Float32Array(D.N * 3);
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], n = D.size[g], k = D.rank[i], q = rnd(i + 11), c = C[g]; let f = fib((k * step(n)) % n, n), r = R[g] * Math.cbrt((k + .6) / n) * (.86 + .28 * q()); if (k === 0 && n > 5) { f = [-c[0] * .8, -Math.abs(c[1]) * .5 - .4, .7]; const l = Math.hypot(...f) || 1; f = f.map((x) => x / l); r = R[g] * .95; } for (let a = 0; a < 3; a++) pos[i * 3 + a] = c[a] + f[a] * r + (q() - .5) * .03; }
    return { pos, labels: C.map((c, g) => [c[0], c[1] + R[g] + .07, c[2]]), look: { yaw: .3, pitch: .1 } };
  },
  // a rising thread of time: oldest at the foot, newest on top; each folder keeps its own side
  timeline(D) {
    const H = D.tall ? 5 : 3.1, pos = new Float32Array(D.N * 3), lines = [], line = (a, b, l, x, y) => lines.push(...a, ...b, l, 0, 0, 7, x, y), turns = 3.2, near = [], first = D.size.map(() => null);
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], q = rnd(i + 5), t = D.when[i], a = g / D.G * TAU + t * turns * TAU * .5 + (q() - .5) * .5, r = .42 + .30 * Math.pow(q(), .8) + (D.rank[i] === 0 ? .22 : 0); pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = (t - .5) * H + (q() - .5) * .05; pos[i * 3 + 2] = Math.sin(a) * r; (near[g] = near[g] || []).push([t, i]); }
    const at = (t, r, a0) => { const a = a0 + t * turns * TAU * .5; return [Math.cos(a) * r, (t - .5) * H, Math.sin(a) * r]; }, S = 150; for (let i = 0; i < S; i++) { const a = i / S, b = (i + 1) / S; line([0, (a - .5) * H, 0], [0, (b - .5) * H, 0], .5, 1, 1); for (const o of [0, Math.PI]) line(at(a, .88, o), at(b, .88, o), .32, 1, 1); if (i % 5 === 0) line(at(a, .88, 0), at(a, .88, Math.PI), .13, 1, 1); }
    D.size.forEach((_, g) => { const L = (near[g] || []).sort((x, y) => x[0] - y[0]), m = L[Math.floor(L.length / 2)], i = m ? m[1] : 0, r = Math.hypot(pos[i * 3], pos[i * 3 + 2]) || 1; first[g] = [pos[i * 3] / r * .95, pos[i * 3 + 1], pos[i * 3 + 2] / r * .95]; });
    return { pos, labels: first, lines, look: { yaw: .2, pitch: .08 }, ends: [[0, H / 2 + .08, 0], [0, -H / 2 - .08, 0]], box: [1.05, H / 2 + .16] };
  },
  // every folder a glass block, its notes on a grid inside
  blocks(D) {
    const order = D.size.map((n, g) => [n, g]).sort((a, b) => b[0] - a[0]).map((x) => x[1]), gap = .072, side = D.size.map((n) => Math.max(1, Math.ceil(Math.cbrt(n) - 1e-6))), wide = (g) => side[g] * gap + .24, C = [], pos = new Float32Array(D.N * 3), lines = [], room = (D.tall ? 2.05 : 4.4) * wide(order[0]); let y = 0;
    for (let k = 0; k < order.length;) { const row = []; let all = 0; while (k < order.length && (!row.length || all + wide(order[k]) <= room)) { all += wide(order[k]); row.push(order[k++]); } const h = Math.max(...row.map((g) => side[g] * gap)); let x = -(all - .24) / 2; for (const g of row) { C[g] = [x + side[g] * gap / 2, y - h / 2, 0]; x += wide(g); } y -= h + .27; }
    const mid = (y + .27) / 2; C.forEach((c) => { c[1] -= mid; });
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], s = side[g], n = D.rank[i], e = [n % s, Math.floor(n / s) % s, Math.floor(n / s / s)]; for (let a = 0; a < 3; a++) pos[i * 3 + a] = C[g][a] + ((a === 1 ? s - 1 - e[a] : e[a]) - (s - 1) / 2) * gap; }
    C.forEach((c, g) => { const h = side[g] * gap / 2 + .035, v = (i) => [0, 1, 2].map((a) => c[a] + (i >> a & 1 ? h : -h)); for (let i = 0; i < 8; i++) for (let a = 0; a < 3; a++) if (!(i >> a & 1)) lines.push(...v(i), ...v(i | 1 << a), .34, 0, 0, D.hue[g], 1, 1); });
    return { pos, labels: C.map((c, g) => [c[0], c[1] + side[g] * gap / 2 + .1, c[2]]), lines, look: { yaw: .55, pitch: .28 }, box: [Math.max(...C.map((c, g) => Math.abs(c[0]) + wide(g) / 2)) * .98, -mid + .22] };
  },
  // every folder a hollow sphere of fine dust, its notes on the skin
  orbs(D) {
    const R = D.size.map((n) => .15 + .024 * Math.sqrt(n)), C = pack(R, D.tall, .09), pos = new Float32Array(D.N * 3), per = D.size.map((n) => Math.round(Math.min(2600, 260 + n * 7))), n = per.reduce((a, b) => a + b, 0), d = { n, pos: new Float32Array(n * 3), nor: new Float32Array(n * 3), part: new Uint8Array(n), amp: new Float32Array(n) };
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], f = fib((D.rank[i] * step(D.size[g])) % D.size[g], D.size[g]); for (let a = 0; a < 3; a++) pos[i * 3 + a] = C[g][a] + f[a] * R[g]; }
    let k = 0; per.forEach((m, g) => { const q = rnd(g + 31); for (let i = 0; i < m; i++, k++) { const z = q() * 2 - 1, a = q() * TAU, s = Math.sqrt(1 - z * z), f = [Math.cos(a) * s, z, Math.sin(a) * s]; for (let j = 0; j < 3; j++) { d.pos[k * 3 + j] = C[g][j] + f[j] * R[g] * 1.02; d.nor[k * 3 + j] = f[j]; } d.part[k] = D.hue[g]; d.amp[k] = .28 + .3 * q(); } });
    return { pos, labels: C.map((c, g) => [c[0], c[1] + R[g] + .08, c[2]]), dust: d, look: { yaw: .4, pitch: .12 } };
  },
  // every folder a ray of a slightly domed disc, facing him; the most linked notes sit in the middle and send their links out
  sunburst(D) {
    const w = D.size.map((n) => .30 + Math.pow(n, .55)), all = w.reduce((a, b) => a + b, 0), pos = new Float32Array(D.N * 3), labels = []; let a0 = .35;
    const row = D.size.map((n, g) => { const span = w[g] / all * TAU, o = { a: a0, span, at: [] }; a0 += span; let r = .62, k = 1; const step = Math.max(.052, .15 - .0045 * Math.sqrt(n)); while (k < n) { const m = Math.max(1, Math.floor(r * span * .82 / step)); for (let j = 0; j < m && k < n; j++, k++) o.at[k] = [r, (m === 1 ? .5 : (j + .5 + (o.at.rows % 2 ? .25 : -.25)) / m)]; o.at.rows = (o.at.rows || 0) + 1; r += step * .92; } o.far = r; return o; });
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], s = row[g], q = rnd(i + 3), e = D.rank[i] === 0 ? [.10 + .16 * (g % 3), .5] : s.at[D.rank[i]] || [.6, .5], a = s.a + s.span * (.09 + .82 * e[1]), r = e[0]; pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = Math.sin(a) * r; pos[i * 3 + 2] = .42 - .16 * r * r + (q() - .5) * .10; }
    row.forEach((s) => { const a = s.a + s.span / 2, r = s.far + .16; labels.push([Math.cos(a) * r, Math.sin(a) * r, .42 - .16 * r * r]); }); return { pos, labels, look: { yaw: 0, pitch: 0 }, flat: true };
  },
  // a tilted disc round a white star: folders share the inner rings, loose notes ride the far orbits, links bend like orbits, thin beams through the poles
  galaxy(D) {
    const pos = new Float32Array(D.N * 3), lines = [], order = D.size.map((n, g) => [n, g]).sort((a, b) => b[0] - a[0]), rim = [], w = D.size.map((n) => Math.pow(n, .5) + 2), all = w.reduce((a, b) => a + b, 0); let a0 = 0; const arc = []; for (const [, g] of order) { arc[g] = [a0, w[g] / all * TAU]; a0 += w[g] / all * TAU; }
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], k = D.rank[i], n = D.size[g], q = rnd(i + 17), out = n < 40 || k > n * .93; const a = out ? q() * TAU : arc[g][0] + arc[g][1] * (k === 0 ? .5 : .04 + .92 * ((k * .618034) % 1)), r = k === 0 && !out ? 1.12 : out ? [1.42, 1.74, 2.1, 2.45][Math.floor(q() * 4)] : (q() < .42 ? 1 + (q() - .5) * .09 : .26 + .78 * Math.sqrt(q())); pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = (q() - .5) * (out ? .22 : .075); pos[i * 3 + 2] = Math.sin(a) * r; }
    const q = rnd(77), seg = 34; for (let k = 0; k < 34; k++) { const r = 1.18 + 1.55 * Math.pow(q(), .8), from = q() * TAU, len = .7 + 2.4 * q(), y = (q() - .5) * .28, tilt = (q() - .5) * .10, turn = (.05 + .07 * q()) / r, l = .10 + .32 * q() * q(), p = (t) => { const a = from + len * t; return [Math.cos(a) * r, y + Math.sin(a) * r * tilt, Math.sin(a) * r]; }; for (let s = 0; s < seg; s++) { const a = s / seg, b = (s + 1) / seg; lines.push(...p(a), ...p(b), l, turn, 0, k % 4 ? 7 : D.hue[order[k % order.length][1]], a * a * 1.6, b * b * 1.6); } }
    for (let k = 0; k < 11; k++) { const x = (q() - .5) * .34, z = (q() - .5) * .34, l = .10 + .26 * q(), L = 2.6 + 1.2 * q(); for (const s of [1, -1]) { lines.push(x * .06, 0, z * .06, x * .55, s * L * .45, z * .55, l, .02, 0, 7, .2, 1); lines.push(x * .55, s * L * .45, z * .55, x, s * L, z, l, .02, 0, 7, 1, 0); } }
    order.forEach(([n, g]) => { const a = arc[g][0] + arc[g][1] / 2, r = n < 40 ? 1.75 : 1.06; rim[g] = [Math.cos(a) * r, .11, Math.sin(a) * r]; }); return { pos, labels: rim, lines, curve: 1, sun: 1, look: { yaw: .5, pitch: D.tall ? .60 : .42 }, box: [D.tall ? 1.42 : 1.75, D.tall ? 1.3 : .95], turn: 1.4 };
  },
};
export function shape(name, D) { const o = MAKE[name](D); if (!o.box) { o.box = box(o.pos, D.N); if (o.flat) { const v = Array.from({ length: D.N }, (_, i) => Math.hypot(o.pos[i * 3], o.pos[i * 3 + 1])).sort((a, b) => a - b), r = v[Math.floor(D.N * .975)] || 1; o.box = [r, r]; } } return o; }
