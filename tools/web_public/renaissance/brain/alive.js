// What makes the second brain live (owner 2027-01-01: "you need to make moving effects. Add a ton of stuff that's going to make it move. I love your current layout, but have like moving parts").
// One law of motion per shape, used twice: here for the notes (so names, links, taps and the picked note follow) and in gl.js for dust, glass and lines. Both read the SAME numbers: every group's
// place, turn and axis are worked out once a picture here and handed to the shaders as a small strip beside the notes (world.band). Everything happens round the places forms.js gives: bounded, or a turn.
// Time is added up, never read from a clock, so a part can slow down (a picked note) and pick up again without a jump. Nothing here makes new objects while it runs.
const { sin, cos, sqrt, exp, abs, min, max, floor, atan2, hypot, PI } = Math, TAU = PI * 2;
export const ID = { brain: 0, clusters: 1, timeline: 2, blocks: 3, orbs: 4, sunburst: 5, galaxy: 6 };
const fr = (x) => x - floor(x), ease = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * x * (x * (x * 6 - 15) + 10)), h1 = (x) => fr(sin(x * 12.9898 + 4.1) * 43758.5453);
// a light that runs towards + with a tail behind it: f grows along the way
const beat = (f, k) => { f = fr(f); return exp(-(1 - f) * k) + exp(-f * k * 5); };
// where the waves of firing go over the brain: front to back, side to side, up from the stem, slantwise ...
const WAYS = [[-1, 0, 0], [0, 0, 1], [.8, .6, 0], [0, -.2, -.98], [-.6, .8, 0], [1, 0, 0], [-.55, .25, .8], [.1, -1, 0]].map((w) => { const l = hypot(...w); return w.map((x) => x / l); });

/** a shape that lives. F: from forms.js, or null for the brain. slot: which strip of the notes picture it writes (0 or 1) */
export function world(F, slot, N) {
  const id = F ? ID[F.name] : 0, G = F ? F.size.length : 0, lay = id === 3 ? F.layers : 0, w = max(1, G, lay);
  const o = { F, id, slot, G, w, band: new Float32Array(w * 16), a: 0, en: 0, am: 0, mo: 1, T: 0, tg: new Float32Array(max(G, 1)), slow: new Float32Array(max(G, 1)).fill(1), all: 1, u: new Float32Array(4), x: 0, y: 0, z: 0, k: 1, yaw: 0, pitch: 0, roll: 0, waves: new Float32Array(12), fall: new Float32Array(2) };
  o.axis = new Float32Array(max(G, 1) * 3); o.sp = new Float32Array(max(G, 1)); for (let g = 0; g < G; g++) { const t = id === 4 ? .42 : .62, a = h1(g + 3) * TAU, s = t * (.35 + .65 * h1(g + 8)), l = hypot(sin(a) * s, 1, cos(a) * s); o.axis[g * 3] = sin(a) * s / l; o.axis[g * 3 + 1] = 1 / l; o.axis[g * 3 + 2] = cos(a) * s / l; o.sp[g] = (.30 + .22 * h1(g + 21)) * (g % 3 === 1 ? -1 : 1); o.tg[g] = h1(g + 5) * 3; }
  if (id === 3) { o.ang = new Float32Array(lay); o.from = new Float32Array(lay); o.go = new Float32Array(lay).fill(-1); o.wait = new Float32Array(G); o.last = new Int32Array(G).fill(-1); o.turns = new Int32Array(G); o.m = new Float32Array(G * 9); for (let g = 0; g < G; g++) o.wait[g] = .25 + 1.9 * h1(g + 40); }
  if (id >= 5) { o.r = new Float32Array(N); o.an = new Float32Array(N); const up = F.up || 1; for (let i = 0; i < N; i++) { const x = F.pos[i * 3], y = id === 5 ? F.pos[i * 3 + 1] / up : F.pos[i * 3 + 2]; o.r[i] = hypot(x, y); o.an[i] = atan2(y, x); } }
  o.seed = new Float32Array(N); for (let i = 0; i < N; i++) o.seed[i] = h1(i * .731 + 1) * TAU; for (let k = 0; k < 3; k++) { o.waves.set(WAYS[k], k * 4); o.waves[k * 4 + 3] = -1.2 - k * 1.25; } o.next = 3;
  return o;
}

/** one step of time. mo: how much motion (0 still, 1 normal); calm: 1 free .. 0 he reads; only: the group he picked (-1 none) */
export function tick(o, dt, mo, calm, only) {
  const e = 1 - exp(-dt * 2.6), F = o.F, id = o.id, B = o.band, w = o.w; o.mo = mo; o.en = min(1, o.en + dt / 1.8); o.all += (calm - o.all) * e; const am = o.am = mo > 0 ? ease(o.en) * min(1.25, .5 + .5 * mo) : 0, dT = dt * mo * o.all, T = o.T += dT, u = o.u;
  o.yaw = o.pitch = o.roll = 0;
  if (!id) {
    o.yaw = am * (.13 * sin(T * .31) + .035 * sin(T * .83)); o.pitch = am * (.045 * sin(T * .23 + .6) - .025);
    for (let k = 0; k < 3; k++) { const q = k * 4 + 3; o.waves[q] += dT * (k === 1 ? .62 : k ? .95 : .78); if (o.waves[q] > 2.5) { const d = WAYS[o.next++ % WAYS.length]; o.waves[q - 3] = d[0]; o.waves[q - 2] = d[1]; o.waves[q - 1] = d[2]; o.waves[q] = -1.55; } }
    o.fall[0] = -.35 - 6.4 * fr(T * .17); o.fall[1] = -.35 - 6.4 * fr(T * .17 + .46); return;
  }
  for (let g = 0; g < o.G; g++) { const to = only < 0 ? 1 : g === only ? .05 : .5; o.slow[g] += (to - o.slow[g]) * e; o.tg[g] += dt * mo * o.slow[g]; }
  u[2] = F.H || 0; u[3] = F.up || F.turns || 1;
  if (id === 2) { u[0] = T * .21; u[1] = -.16 + 1.32 * fr(T * .115); return groups(o); }
  if (id === 5) { u[0] = am * (.13 * sin(T * .24) + .05 * sin(T * .61)); u[1] = T; }
  if (id === 6) { u[0] = T * .085; u[1] = T; o.pitch = am * .10 * sin(T * .29); o.roll = am * .075 * sin(T * .21 + .4); o.yaw = 0; }
  if (id === 1 || id === 4) { o.pitch = am * .05 * sin(T * .27); }
  if (id === 3) { o.yaw = am * .10 * sin(T * .22); cubes(o, dt, am); }
  groups(o);
}
/** the strip the shaders read: row 0 = place now + turn, 1 = home + radius, 2 = axis + own time, 3 = layers of a block (turn, shift, light) */
function groups(o) {
  const F = o.F, B = o.band, w = o.w * 4, C = F.C, am = o.am, T = o.T, id = o.id, all = id === 1 ? am * .15 * sin(T * .21) : id === 4 ? am * .10 * sin(T * .24) : 0, ca = cos(all), sa = sin(all);
  for (let g = 0; g < o.G; g++) { const j = g * 3, k = g * 4, t = o.tg[g], p = g * 2.4; let x = C[j], y = C[j + 1], z = C[j + 2], th = 0;
    if (id === 1 || id === 4) { const d = id === 1 ? 1 : .62, qx = x * ca - z * sa; z = x * sa + z * ca; x = qx; x += am * d * (.055 * sin(t * .47 + p) + .02 * sin(t * 1.1 + p * 2)); y += am * d * (.085 * sin(t * .39 + p * 1.7) + .02 * sin(t * .93 + p)); z += am * d * .13 * sin(t * .43 + p * .6); th = t * o.sp[g] * (id === 4 ? 1.15 : 1); }
    else if (id === 3) { x += am * .022 * sin(t * .61 + p); y += am * (.034 * sin(t * .74 + p * 1.3) + .010 * sin(t * 1.7 + p)); z += am * .08 * sin(t * .52 + p * .8); }
    else if (id === 5) { B[k] = am * (.075 * sin(t * .95 + p * 1.1) + .045 * sin(t * 1.71 + p * 2.3) + .025 * sin(t * 2.9 + p)); B[k + 3] = 0; B[w + k + 3] = F.R[g]; B[w * 2 + k + 3] = t; continue; }
    B[k] = x; B[k + 1] = y; B[k + 2] = z; B[k + 3] = th; B[w + k] = C[j]; B[w + k + 1] = C[j + 1]; B[w + k + 2] = C[j + 2]; B[w + k + 3] = F.R[g];
    if (id === 3) { B[w * 2 + k] = am * (.22 * sin(t * .44 + p) + .05 * sin(t * 1.02 + p)); B[w * 2 + k + 1] = am * .10 * sin(t * .57 + p * 1.9); B[w * 2 + k + 2] = am * .055 * sin(t * .49 + p * .7); } else { B[w * 2 + k] = o.axis[j]; B[w * 2 + k + 1] = o.axis[j + 1]; B[w * 2 + k + 2] = o.axis[j + 2]; } B[w * 2 + k + 3] = t; }
  if (id === 3) { const M = o.m; for (let g = 0; g < o.G; g++) { const k = w * 2 + g * 4, a = cos(B[k]), b = sin(B[k]), c = cos(B[k + 1]), d = sin(B[k + 1]), e = cos(B[k + 2]), f = sin(B[k + 2]), m = g * 9;   // z, then x, then y: the same order as in gl.js
    M[m] = a * e + b * d * f; M[m + 1] = -a * f + b * d * e; M[m + 2] = b * c; M[m + 3] = c * f; M[m + 4] = c * e; M[m + 5] = -d; M[m + 6] = -b * e + a * d * f; M[m + 7] = b * f + a * d * e; M[m + 8] = a * c; } }
}
/** blocks: one layer at a time turns a quarter (and then fits the grid again), and now and then all layers slide apart and close */
function cubes(o, dt, am) {
  const F = o.F, B = o.band, r3 = o.w * 12;
  for (let g = 0; g < o.G; g++) { const s = F.side[g], at = F.first[g], sl = o.slow[g] * o.all, t = o.tg[g], open = s > 1 ? am * ease(sin(t * .41 + g * 1.9) * 1.7 - .72) * min(.05, .2 / (s - 1)) : 0; let busy = false;
    for (let k = 0; k < s; k++) { const q = at + k; if (q >= o.w) break; if (o.go[q] >= 0) { busy = true; o.go[q] += dt * o.mo / (.9 + .13 * s); const dir = (o.turns[g] + k) % 2 ? 1 : -1; if (o.go[q] >= 1) { o.go[q] = -1; o.ang[q] = o.from[q] = fr((o.from[q] + dir * PI / 2) / TAU + 1e-7) * TAU; o.turns[g] += 1; } else o.ang[q] = o.from[q] + dir * PI / 2 * ease(o.go[q]); }
      const j = r3 + q * 4; B[j] = o.ang[q]; B[j + 1] = (k - (s - 1) / 2) * open; B[j + 2] = o.go[q] >= 0 ? 4 * o.go[q] * (1 - o.go[q]) : 0; B[j + 3] = open * 22; }
    if (!busy && (o.wait[g] -= dt * o.mo * sl) < 0 && sl > .4) { let k = floor(h1(o.tg[g] * 7.7 + g) * s); if (k === o.last[g]) k = (k + 1) % s; o.last[g] = k; if (at + k < o.w) o.go[at + k] = 1e-4; o.wait[g] = .25 + 1.3 * h1(o.tg[g] * 3.1 + g * 5); } }
}

/** where note i is now: o.x, o.y, o.z = how far from its home, o.k = how much brighter than usual. hx.. = its home */
export function place(o, i, hx, hy, hz) {
  const am = o.am, F = o.F, T = o.T, s = o.seed[i], id = o.id; o.k = 1; if (!am) { o.x = o.y = o.z = 0; return; }
  if (id === 0) { const W = o.waves; let k = 0; for (let q = 0; q < 12; q += 4) { const d = W[q + 3] - (hx * W[q] + hy * W[q + 1] + hz * W[q + 2]); if (d > -.3 && d < 1) k += d > 0 ? exp(-d * 4.2) : exp(d * 15); } o.k = 1 + k * 1.5 * am; const a = am * .020; o.x = a * sin(T * .8 + s); o.y = a * sin(T * .67 + s * 1.9); o.z = a * sin(T * .73 + s * 2.7); return; }
  const g = F.grp[i], B = o.band, w = o.w * 4, k = g * 4;
  if (id === 1 || id === 4) { const ox = hx - B[w + k], oy = hy - B[w + k + 1], oz = hz - B[w + k + 2], j = g * 3, ax = o.axis[j], ay = o.axis[j + 1], az = o.axis[j + 2]; let a = B[k + 3];
    if (id === 1) a = F.rank[i] ? a * (1.65 - .9 * min(1.3, sqrt(ox * ox + oy * oy + oz * oz) / B[w + k + 3])) : am * .30 * sin(o.tg[g] * .6 + g);
    const c = cos(a), n = sin(a), d = (ax * ox + ay * oy + az * oz) * (1 - c); o.x = B[k] + ox * c + (ay * oz - az * oy) * n + ax * d - hx; o.y = B[k + 1] + oy * c + (az * ox - ax * oz) * n + ay * d - hy; o.z = B[k + 2] + oz * c + (ax * oy - ay * ox) * n + az * d - hz; o.k = 1 + .35 * am * sin(o.tg[g] * 1.3 + s); return; }
  if (id === 2) { const a = o.u[0], t = hy / F.H + .5, q = 1 + .07 * am * sin(T * .7 + s), c = cos(a) * q, n = sin(a) * q, d = (o.u[1] - t) * 15; o.x = hx * c - hz * n - hx; o.z = hx * n + hz * c - hz; o.y = .035 * am * sin(T * .6 + s * 1.7); o.k = 1 + am * 1.5 * (d > 0 ? exp(-d * .9) : exp(d * 5)); return; }
  if (id === 3) { const l = F.lay[i], j = o.w * 12 + l * 4, M = o.m, m = g * 9, c = cos(B[j]), n = sin(B[j]), ox = hx - B[w + k], oz = hz - B[w + k + 2], x = ox * c + oz * n, z = -ox * n + oz * c, y = hy - B[w + k + 1] + B[j + 1]; o.x = B[k] + M[m] * x + M[m + 1] * y + M[m + 2] * z - hx; o.y = B[k + 1] + M[m + 3] * x + M[m + 4] * y + M[m + 5] * z - hy; o.z = B[k + 2] + M[m + 6] * x + M[m + 7] * y + M[m + 8] * z - hz;
    o.k = 1 + am * (1.25 * beat(F.cell[i] - o.tg[g] * (g % 3 === 2 ? .13 : .30), g % 3 === 2 ? 11 : 6) + .8 * B[j + 2] - .12); return; }
  if (id === 5) { const r = o.r[i], a = o.an[i] + o.u[0] + am * (.07 + .42 * exp(-r * 3.2)) * sin(r * 5.2 - T * .62), q = r * (1 + B[k] * min(1, max(0, (r - .3) / .7))); o.x = cos(a) * q - hx; o.y = sin(a) * q * F.up - hy; o.z = am * .07 * sin(r * 4.6 - T * 1.3); o.k = 1 + am * 1.25 * wave(r, T, g); return; }
  const r = o.r[i], far = r > 1.2, a = o.an[i] + o.u[0] * (far ? 1.9 / r : 1) + am * (.05 + .30 * exp(-r * 2.2)) * sin(T * .33 + r * 6), q = r * (1 + .016 * am * sin(T * .6 + s)); o.x = cos(a) * q - hx; o.z = sin(a) * q - hz; o.y = am * (far ? .09 * r * sin(a + s) : .012 * sin(T * .8 + s)); o.k = 1 + .6 * am * beat(r * 1.1 - T * .16 + s * .02, 5);
}
// sunburst: a wave of light that leaves the middle and runs out along every ray
const wave = (r, T, g) => { const f = fr(r * .55 - T * .30 + g * .37); return exp(-(1 - f) * 5) + exp(-f * 25); };
/** a name goes with its group: where it stands now (o.x, o.y, o.z = the place itself) */
export function nameAt(o, g, at) {
  const B = o.band, k = g * 4, w = o.w * 4, id = o.id, am = o.am; if (!am) { o.x = at[0]; o.y = at[1]; o.z = at[2]; return; }
  if (id === 1 || id === 4) { o.x = at[0] + B[k] - B[w + k]; o.y = at[1] + B[k + 1] - B[w + k + 1]; o.z = at[2] + B[k + 2] - B[w + k + 2]; return; }
  if (id === 3) { o.x = at[0] + B[k] - B[w + k]; o.y = at[1] + B[k + 1] - B[w + k + 1] + B[o.w * 12 + min(o.w - 1, o.F.first[g] + o.F.side[g] - 1) * 4 + 1]; o.z = at[2] + B[k + 2] - B[w + k + 2]; return; }
  if (id === 2 || id === 6) { const r = hypot(at[0], at[2]), a = atan2(at[2], at[0]) + o.u[0] * (id === 6 && r > 1.2 ? 1.9 / r : 1) + (id === 6 ? am * (.05 + .30 * exp(-r * 2.2)) * sin(o.T * .33 + r * 6) : 0); o.x = cos(a) * r; o.y = at[1]; o.z = sin(a) * r; return; }
  const r = hypot(at[0], at[1] / o.F.up), a = atan2(at[1] / o.F.up, at[0]) + o.u[0] + am * (.07 + .42 * exp(-r * 3.2)) * sin(r * 5.2 - o.T * .62), q = r * (1 + B[k]); o.x = cos(a) * q; o.y = sin(a) * q * o.F.up; o.z = at[2];
}

/** lights that travel along his real links, note to note: each hop hands over to a second light, so the tail of the first runs out while the next one leaves. rows: [from, to, how far, how bright] */
export function couriers(most) { const n = most * 2, c = { most, n, rows: new Float32Array(n * 4), rate: new Float32Array(n), hops: new Int32Array(n), left: new Uint8Array(n), wait: new Float32Array(most), s: 77 }; for (let i = 0; i < most; i++) c.wait[i] = .1 + i * .13; return c; }
const dice = (c) => (c.s = (c.s * 16807) % 2147483647) / 2147483647, TAIL = .5;
function leave(c, q, a, b, hops, P) { const j = a * 3, k = b * 3, l = hypot(P[j] - P[k], P[j + 1] - P[k + 1], P[j + 2] - P[k + 2]), r = c.rows; r[q * 4] = a; r[q * 4 + 1] = b; r[q * 4 + 2] = 0; r[q * 4 + 3] = .55 + .45 * dice(c); c.rate[q] = 1 / (.62 + .95 * min(2.6, l)); c.hops[q] = hops; c.left[q] = 0; }
/** many: how many travel now; pool: links they may start on (first n of it); next(b, a): where to go from b, or -1 */
export function carry(c, dt, many, pool, n, E, next, P, flare) {
  const r = c.rows; for (let i = 0; i < c.most; i++) { let busy = false; for (let s = 0; s < 2; s++) { const q = i + s * c.most, j = q * 4; if (r[j + 3] <= 0) continue; busy = true; const t = r[j + 2] += dt * c.rate[q], b = r[j + 1]; if (t > .82 && t < 1.06) flare[b] = max(flare[b], min(1, (t - .82) / .18));
      if (t >= 1 && !c.left[q]) { c.left[q] = 1; if (c.hops[q] > 0) { const to = next(b, r[j]); if (to >= 0) leave(c, i + (1 - s) * c.most, b, to, c.hops[q] - 1, P); } } if (t > 1 + TAIL) r[j + 3] = 0; }
    if (!busy && i < many && n && (c.wait[i] -= dt) < 0) { const k = pool[floor(dice(c) * n)], f = dice(c) < .5 ? 0 : 1; c.wait[i] = .1 + .9 * dice(c); leave(c, i, E[k * 2 + f], E[k * 2 + 1 - f], floor(dice(c) * 6), P); } }
}
