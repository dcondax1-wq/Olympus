// The shapes of the second brain besides the brain itself: where every note goes. Pure numbers, seeded, the same every time.
// D: { N, grp: which cluster a note is in, rank: its place inside the cluster (0 = most links), when: 0 oldest .. 1 newest, size: notes per cluster, G, tall: a phone held upright }
// -> { pos: Float32Array(3N), labels: [[x,y,z] per cluster], box: [half width, half height], look: { yaw, pitch, roll }, curve, sun, lines: [ax,ay,az,bx,by,bz,light,turn,0,colour,fromA,toB], dust: grains, orbs: [x,y,z,radius,colour], blocks: [x,y,z,half,colour,cells] }
const TAU = Math.PI * 2, GOLD = Math.PI * (3 - Math.sqrt(5));
export const FORMS = [['brain', 'Brain'], ['clusters', 'Clusters'], ['timeline', 'Timeline'], ['blocks', 'Blocks'], ['orbs', 'Orbs'], ['sunburst', 'Sunburst'], ['galaxy', 'Galaxy']];
const rnd = (s) => { s = (s * 2654435761) % 2147483647 || 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; };
const fib = (i, n) => { const y = n > 1 ? 1 - 2 * (i + .5) / n : 0, r = Math.sqrt(1 - y * y), a = i * GOLD; return [Math.cos(a) * r, y, Math.sin(a) * r]; };
// a step through n places that visits each one once and never lines up
const gcd = (a, b) => (b ? gcd(b, a % b) : a), step = (n) => { let k = Math.max(1, Math.round(n * .381966)); while (gcd(k, n) > 1) k++; return k; };
/** balls that do not touch, close together: their middles */
function pack(R, tall, gap, thin = 1) {
  const n = R.length, P = R.map((r, i) => { const f = fib(i, n), k = .5 + .9 * (i / n); return [f[0] * k * (tall ? .5 : 1.3), f[1] * k * (tall ? 2.6 : .7), f[2] * k * .8]; });
  for (let t = 0; t < 260; t++) { for (let i = 0; i < n; i++) { const pull = .012; P[i][0] -= P[i][0] * pull * (tall ? (thin > 1 ? 2.6 : 4.2) : .8); P[i][1] -= P[i][1] * pull * (tall ? .75 : 2.4); P[i][2] -= P[i][2] * pull * (tall ? 3 : 1.6) * thin;
    for (let j = 0; j < i; j++) { const d = [0, 1, 2].map((k) => P[i][k] - P[j][k]), l = Math.hypot(...d) || 1e-3, need = R[i] + R[j] + gap; if (l < need) { const m = (need - l) / l * .5; for (let k = 0; k < 3; k++) { P[i][k] += d[k] * m * .5; P[j][k] -= d[k] * m * .5; } } } } }
  const c = [0, 1, 2].map((k) => { const v = P.map((p) => p[k]); return (Math.min(...v.map((x, i) => x - R[i])) + Math.max(...v.map((x, i) => x + R[i]))) / 2; }); return P.map((p) => p.map((x, k) => x - c[k]));
}
const box = (pos, N) => { const X = new Float32Array(N), Y = new Float32Array(N); for (let i = 0; i < N; i++) { X[i] = Math.hypot(pos[i * 3], pos[i * 3 + 2]); Y[i] = Math.abs(pos[i * 3 + 1]); } X.sort(); Y.sort(); const q = Math.min(N - 1, Math.floor(N * .985)); return [Math.max(.6, X[q]), Math.max(.6, Y[q])]; };

// fine grains of light: a list that grows, then becomes what the light engine draws
const bell = (q) => Math.sqrt(-2 * Math.log(1 - q())) * Math.cos(TAU * q());
function grains(n) { const o = { n: 0, pos: new Float32Array(n * 3), nor: new Float32Array(n * 3), part: new Uint8Array(n), amp: new Float32Array(n) }; return { o, add(x, y, z, colour, light) { if (o.n >= n) return; o.pos.set([x, y, z], o.n * 3); o.part[o.n] = colour; o.amp[o.n++] = light; } }; }
const curve = (lines, p, steps, light, turn, colour, fade) => { for (let s = 0; s < steps; s++) { const a = s / steps, b = (s + 1) / steps; lines.push(...p(a), ...p(b), light, turn, 0, colour, fade ? fade(a) : 1, fade ? fade(b) : 1); } };

const MAKE = {
  // loose swarms, one per folder, thick in the middle and thin outside; the most linked note a little out in front, so its links fan into the swarm. Fine grains fill each swarm
  clusters(D) {
    const R = D.size.map((n) => .13 + .085 * Math.cbrt(n)), C = pack(R, D.tall, .10, 9), pos = new Float32Array(D.N * 3), dust = grains(26000);
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], n = D.size[g], k = D.rank[i], q = rnd(i + 11), c = C[g]; let f = fib((k * step(n)) % n, n), r = R[g] * Math.pow((k + .6) / n, .42) * (.70 + .46 * q()); f = f.map((x) => x + bell(q) * .16); if (k === 0 && n > 5) { f = [-c[0] * .8, -Math.abs(c[1]) * .5 - .4, .7]; const l = Math.hypot(...f) || 1; f = f.map((x) => x / l); r = R[g] * 1.02; } for (let a = 0; a < 3; a++) pos[i * 3 + a] = c[a] + f[a] * r; }
    D.size.forEach((n, g) => { const q = rnd(g + 91), m = Math.round(26000 * (.25 / D.G + .75 * n / D.N)); for (let i = 0; i < m; i++) { const r = R[g] * .52; dust.add(C[g][0] + bell(q) * r, C[g][1] + bell(q) * r, C[g][2] + bell(q) * r, D.hue[g], .07 + .34 * q() ** 3); } });
    return { pos, labels: C.map((c, g) => [c[0], c[1] + R[g] + .07, c[2]]), dust: dust.o, look: { yaw: .3, pitch: .1 } };
  },
  // a rising thread of time: oldest at the foot, newest on top; two strands of light with rungs between them, each folder keeps its own side
  timeline(D) {
    const H = D.tall ? 5 : 3.1, pos = new Float32Array(D.N * 3), lines = [], turns = 3.2, near = [], first = D.size.map(() => null), dust = grains(22000), q0 = rnd(404);
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], q = rnd(i + 5), t = D.when[i], a = g / D.G * TAU + t * turns * TAU * .5 + (q() - .5) * .5, r = .42 + .30 * Math.pow(q(), .8) + (D.rank[i] === 0 ? .22 : 0); pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = (t - .5) * H + (q() - .5) * .05; pos[i * 3 + 2] = Math.sin(a) * r; (near[g] = near[g] || []).push([t, i]); }
    const at = (t, r, a0) => { const a = a0 + t * turns * TAU * .5; return [Math.cos(a) * r, (t - .5) * H, Math.sin(a) * r]; };
    for (const o of [0, Math.PI]) for (let k = 0; k < 7; k++) { const ph = k * TAU / 7, w = k ? .020 + .006 * (k % 3) : 0; curve(lines, (t) => { const p = at(t, .90 + w * Math.cos(ph + t * 74), o + w * 1.1 * Math.sin(ph + t * 74)); return p; }, 240, k ? .11 : .34, 0, 7); }          // each strand is a braid
    for (let i = 0; i <= 96; i++) { const t = i / 96, a = at(t, .885, 0), b = at(t, .885, Math.PI), big = i % 8 === 0; curve(lines, (x) => a.map((v, c) => v + (b[c] - v) * x), 6, big ? .22 : .07, 0, 7, (x) => .25 + .75 * Math.abs(x * 2 - 1) ** 1.5); }
    curve(lines, (t) => [0, (t - .5) * H, 0], 40, .22, 0, 7);
    for (let i = 0; i < 22000; i++) { const t = q0(), o = q0() < .5 ? 0 : Math.PI, w = q0(); if (w < .62) { const p = at(t, .90 + bell(q0) * .030, o + bell(q0) * .035); dust.add(p[0], p[1] + bell(q0) * .02, p[2], 7, .08 + .5 * q0() ** 4); } else { const p = at(t, .2 + .75 * q0(), o + (q0() - .5) * 1.3), z = D.near ? D.near(t) : 7; dust.add(p[0], p[1], p[2], z, .05 + .22 * q0() ** 3); } }
    D.size.forEach((_, g) => { const L = (near[g] || []).sort((x, y) => x[0] - y[0]), m = L[Math.floor(L.length / 2)], i = m ? m[1] : 0, r = Math.hypot(pos[i * 3], pos[i * 3 + 2]) || 1; first[g] = [pos[i * 3] / r * .95, pos[i * 3 + 1], pos[i * 3 + 2] / r * .95]; });
    return { pos, labels: first, lines, dust: dust.o, look: { yaw: .2, pitch: .08 }, ends: [[0, H / 2 + .08, 0], [0, -H / 2 - .08, 0]], box: [1.05, H / 2 + .16] };
  },
  // every folder a glass block, its notes in the cells inside
  blocks(D) {
    const order = D.size.map((n, g) => [n, g]).sort((a, b) => b[0] - a[0]).map((x) => x[1]), gap = .072, side = D.size.map((n) => Math.max(1, Math.ceil(Math.cbrt(n) - 1e-6))), wide = (g) => side[g] * gap + .24, C = [], pos = new Float32Array(D.N * 3), room = (D.tall ? 2.05 : 4.4) * wide(order[0]); let y = 0;
    for (let k = 0; k < order.length;) { const row = []; let all = 0; while (k < order.length && (!row.length || all + wide(order[k]) <= room)) { all += wide(order[k]); row.push(order[k++]); } const h = Math.max(...row.map((g) => side[g] * gap)); let x = -(all - .24) / 2; for (const g of row) { C[g] = [x + side[g] * gap / 2, y - h / 2, 0]; x += wide(g); } y -= h + .27; }
    const mid = (y + .27) / 2; C.forEach((c) => { c[1] -= mid; });
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], s = side[g], n = D.rank[i], e = [n % s, Math.floor(n / s) % s, Math.floor(n / s / s)]; for (let a = 0; a < 3; a++) pos[i * 3 + a] = C[g][a] + ((a === 1 ? s - 1 - e[a] : e[a]) - (s - 1) / 2) * gap; }
    const blocks = []; C.forEach((c, g) => blocks.push(...c, side[g] * gap / 2 + .035, D.hue[g], side[g]));
    return { pos, labels: C.map((c, g) => [c[0], c[1] + side[g] * gap / 2 + .1, c[2]]), blocks, look: { yaw: .55, pitch: .28 }, box: [Math.max(...C.map((c, g) => Math.abs(c[0]) + wide(g) / 2)) * .98, -mid + .22] };
  },
  // every folder a sphere of glass, its notes on the skin, a grain of light at its heart
  orbs(D) {
    const R = D.size.map((n) => .15 + .024 * Math.sqrt(n)), C = pack(R, D.tall, .05, 14), pos = new Float32Array(D.N * 3), orbs = [], dust = grains(15000);
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], f = fib((D.rank[i] * step(D.size[g])) % D.size[g], D.size[g]); for (let a = 0; a < 3; a++) pos[i * 3 + a] = C[g][a] + f[a] * R[g]; }
    C.forEach((c, g) => { orbs.push(...c, R[g] * 1.035, D.hue[g]); const q = rnd(g + 31), m = Math.round(15000 * (.3 / D.G + .7 * D.size[g] / D.N)); for (let i = 0; i < m; i++) { const z = q() * 2 - 1, a = q() * TAU, s = Math.sqrt(1 - z * z), r = R[g] * (q() < .5 ? .30 * Math.abs(bell(q)) : Math.cbrt(q()) * .96); dust.add(c[0] + Math.cos(a) * s * r, c[1] + z * r, c[2] + Math.sin(a) * s * r, D.hue[g], .05 + .30 * q() ** 3); } });
    return { pos, labels: C.map((c, g) => [c[0], c[1] + R[g] + .08, c[2]]), orbs, dust: dust.o, look: { yaw: .4, pitch: .12 } };
  },
  // every folder a ray of a slightly domed disc, facing him; the most linked notes sit in the middle and send their links out. Tall screens get a tall burst
  sunburst(D) {
    const w = D.size.map((n) => .30 + Math.pow(n, .55)), all = w.reduce((a, b) => a + b, 0), pos = new Float32Array(D.N * 3), labels = [], up = D.tall ? 1.42 : 1, dust = grains(12000); let a0 = .35;
    const row = D.size.map((n, g) => { const span = w[g] / all * TAU, o = { a: a0, span, at: [] }; a0 += span; let r = .62, k = 1; const step = Math.max(.052, .15 - .0045 * Math.sqrt(n)); while (k < n) { const m = Math.max(1, Math.floor(r * span * .82 / step)); for (let j = 0; j < m && k < n; j++, k++) o.at[k] = [r, (m === 1 ? .5 : (j + .5 + (o.at.rows % 2 ? .25 : -.25)) / m)]; o.at.rows = (o.at.rows || 0) + 1; r += step * .92; } o.far = r; return o; });
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], s = row[g], q = rnd(i + 3), e = D.rank[i] === 0 ? [.10 + .16 * (g % 3), .5] : s.at[D.rank[i]] || [.6, .5], a = s.a + s.span * (.09 + .82 * e[1]), r = e[0]; pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = Math.sin(a) * r * up; pos[i * 3 + 2] = .42 - .16 * r * r + (q() - .5) * .16; }
    row.forEach((s, g) => { const a = s.a + s.span / 2, r = s.far + .16, q = rnd(g + 61), m = Math.round(12000 * D.size[g] / D.N); labels.push([Math.cos(a) * r, Math.sin(a) * r * up, .42 - .16 * r * r]); for (let i = 0; i < m; i++) { const x = .15 + (s.far - .1) * Math.sqrt(q()), b = s.a + s.span * (.06 + .88 * q()); dust.add(Math.cos(b) * x, Math.sin(b) * x * up, .42 - .16 * x * x + bell(q) * .06, D.hue[g], .05 + .28 * q() ** 3); } });
    return { pos, labels, dust: dust.o, look: { yaw: 0, pitch: 0 }, flat: true };
  },
  // a leaning disc round a white star: a bright rim of notes, folders as arms that wind inwards, silk between them, long beams through the poles, loose notes far out on their own orbits
  galaxy(D) {
    const pos = new Float32Array(D.N * 3), lines = [], order = D.size.map((n, g) => [n, g]).sort((a, b) => b[0] - a[0]), rim = [], w = D.size.map((n) => Math.pow(n, .5) + 2), all = w.reduce((a, b) => a + b, 0), wind = (r) => 1.9 * (1.05 - Math.min(r, 1.05)); let a0 = 0; const arc = []; for (const [, g] of order) { arc[g] = [a0, w[g] / all * TAU]; a0 += w[g] / all * TAU; }
    for (let i = 0; i < D.N; i++) { const g = D.grp[i], k = D.rank[i], n = D.size[g], q = rnd(i + 17), out = (n < 40 || k > n * .955) && !(D.deg && D.deg[i] > 40), r = k === 0 && !out ? 1.06 : out ? [1.42, 1.74, 2.1, 2.45][Math.floor(q() * 4)] : q() < .40 ? 1 + bell(q) * .022 : .20 + .78 * Math.pow(q(), .62), a = out ? q() * TAU : arc[g][0] + arc[g][1] * (k === 0 ? .5 : .02 + .96 * ((k * .618034) % 1)) + wind(r) + (n < 40 ? 9 * q() : 0); pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = bell(q) * (out ? .06 : .020 + .06 * Math.exp(-r * 2.6)); pos[i * 3 + 2] = Math.sin(a) * r; }
    const q = rnd(77), hueAt = (a) => { a = ((a % TAU) + TAU) % TAU; for (const [, g] of order) if (a >= arc[g][0] && a < arc[g][0] + arc[g][1]) return D.hue[g]; return D.hue[order[0][1]]; }, dust = grains(34000);
    for (let i = 0; i < 34000; i++) { const z = q(); if (z < .70) { const r = .10 + .98 * Math.pow(q(), .58), arm = q() < .62 ? Math.round(q() * 4) * TAU / 4 + bell(q) * .26 : q() * TAU, a = arm + 2.6 * (1 - r); dust.add(Math.cos(a) * r, bell(q) * (.012 + .07 * Math.exp(-r * 4)), Math.sin(a) * r, q() < .16 ? 7 : hueAt(a - wind(r)), .04 + .30 * q() ** 3.6); } else if (z < .86) { const r = .03 + .22 * Math.abs(bell(q)), a = q() * TAU; dust.add(Math.cos(a) * r, bell(q) * .05, Math.sin(a) * r, 7, .10 + .40 * q() ** 3); } else { const r = 1.12 + 1.5 * q(), a = q() * TAU; dust.add(Math.cos(a) * r, bell(q) * .035, Math.sin(a) * r, q() < .5 ? 7 : hueAt(a), .05 + .30 * q() ** 4); } }
    for (let k = 0; k < 46; k++) { const inner = k < 14, r = inner ? .985 + .05 * q() : 1.14 + 1.6 * Math.pow(q(), .8), from = q() * TAU, len = (inner ? 1.4 : .8) + 2.6 * q(), y = (q() - .5) * (inner ? .03 : .22), tilt = (q() - .5) * (inner ? .02 : .12), turn = (.05 + .07 * q()) / r, l = inner ? .16 + .2 * q() : .07 + .34 * q() * q(); curve(lines, (t) => { const a = from + len * t; return [Math.cos(a) * r, y + Math.sin(a) * r * tilt, Math.sin(a) * r]; }, 44, l, turn, k % 3 ? 7 : D.hue[order[k % Math.min(6, order.length)][1]], (t) => t * t * 1.6 * (t > .985 ? 1.6 : 1)); }
    for (let k = 0; k < 18; k++) { const a = q() * TAU, wide = .04 + .62 * Math.pow(q(), 1.5), x = Math.cos(a) * wide, z = Math.sin(a) * wide * .6, l = .04 + .17 * q() ** 2, H = 4.6; for (const s of [1, -1]) curve(lines, (t) => [x * (.05 + t), s * H * t, z * (.05 + t)], 5, l, .015, 7, (t) => (1 - t) ** 1.2 * (.35 + .65 * Math.min(1, t * 6))); }
    order.forEach(([n, g]) => { const a = arc[g][0] + arc[g][1] / 2, r = n < 40 ? 1.75 : 1.06; rim[g] = [Math.cos(a) * r, .11, Math.sin(a) * r]; }); return { pos, labels: rim, lines, dust: dust.o, curve: 1, sun: 1, look: { yaw: .5, pitch: D.tall ? .56 : .34, roll: D.tall ? -.52 : -.22 }, box: [D.tall ? .98 : 1.42, D.tall ? 1.3 : .84], turn: 1.4 };
  },
};
export function shape(name, D) { const o = MAKE[name](D); if (!o.box) { o.box = box(o.pos, D.N); if (o.flat) o.box = [0, 1].map((c) => Array.from({ length: D.N }, (_, i) => Math.abs(o.pos[i * 3 + c])).sort((a, b) => a - b)[Math.floor(D.N * .985)] || 1); } return o; }
