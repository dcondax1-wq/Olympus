// shape.js: the second brain as a cloud of points (brain, spine, body shell). Plain numbers, no imports.
// y up, front of the brain at -x, z = left and right. Everything is seeded, so the model is the same on every visit.
const PI = Math.PI, TAU = PI * 2;
export const TIP = -5.9, CROWN = 0.67;
const HALF = 0.84;                       // half the brain's width (z)
const { sin, cos, sqrt, abs, exp, max, min, floor, pow, atan2, hypot } = Math;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const smooth = (a, b, v) => { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); };
const mix = (a, b, t) => a + (b - a) * t;

function rng(seed) {
  let a = (seed * 2654435761) >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const gauss = r => sqrt(-2 * Math.log(1 - r())) * cos(TAU * r());

// a list of [x, y, x, y ...] pairs read as a smooth curve y(x), as a table of n + 1 values between a and b
function table(list, a, b, n, soft) {
  let t = new Float32Array(n + 1), k = 0;
  for (let i = 0; i <= n; i++) {
    const x = a + (b - a) * i / n;
    while (k + 4 < list.length && x > list[k + 2]) k += 2;
    t[i] = mix(list[k + 1], list[k + 3], clamp((x - list[k]) / (list[k + 2] - list[k]), 0, 1));
  }
  for (let p = 0; p < soft; p++) {
    const q = t.slice();
    for (let i = 1; i < n; i++) q[i] = (t[i - 1] + 2 * t[i] + t[i + 1]) / 4;
    t = q;
  }
  return t;
}
const read = (t, f) => { f = clamp(f, 0, 1) * (t.length - 1); const i = min(floor(f), t.length - 2); return mix(t[i], t[i + 1], f - i); };

/* ---------- the outline of the brain from the side, as a radius for every direction ---------- */
const OUT = [-1, -.055, -.965, .14, -.885, .3, -.75, .44, -.6, .54, -.41, .62, -.2, .652, .05, .666, .28, .645, .48, .57, .64, .455, .78, .32, .9, .185,
  .985, .03, 1, -.14, .965, -.31, .9, -.45, .8, -.535, .62, -.572, .46, -.6, .29, -.645, .1, -.655, -.13, -.64, -.39, -.58, -.6, -.525, -.78, -.465, -.895, -.39, -.965, -.27, -1, -.16];
const RAD = (() => {
  const n = 256, pts = [];
  for (let i = 0; i < OUT.length; i += 2) pts.push([(atan2(OUT[i + 1], OUT[i]) + TAU) % TAU, hypot(OUT[i], OUT[i + 1])]);
  pts.sort((a, b) => a[0] - b[0]);
  const f = pts[0], l = pts[pts.length - 1];
  const flat = [l[0] - TAU, l[1]].concat(...pts, [f[0] + TAU, f[1]]);
  let t = table(flat, 0, TAU, n, 0);
  for (let p = 0; p < 14; p++) { const q = t.slice(); for (let i = 0; i < n; i++) q[i] = (t[(i + n - 1) % n] + 2 * t[i] + t[(i + 1) % n]) / 4; q[n] = q[0]; t = q; }
  return t;
})();

/* ---------- a grid of points that is a surface: normals, then an even scatter over it ---------- */
function normals(P, nu, nv, wrap, N) {
  for (let i = 0; i < nu; i++) {
    const a = wrap ? (i + nu - 1) % nu : max(i - 1, 0), b = wrap ? (i + 1) % nu : min(i + 1, nu - 1);
    for (let j = 0; j < nv; j++) {
      const c = max(j - 1, 0), d = min(j + 1, nv - 1), k = (i * nv + j) * 3;
      const A = (a * nv + j) * 3, B = (b * nv + j) * 3, C = (i * nv + c) * 3, D = (i * nv + d) * 3;
      const ux = P[B] - P[A], uy = P[B + 1] - P[A + 1], uz = P[B + 2] - P[A + 2];
      const vx = P[D] - P[C], vy = P[D + 1] - P[C + 1], vz = P[D + 2] - P[C + 2];
      let x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
      const l = sqrt(x * x + y * y + z * z) || 1;
      N[k] = x / l; N[k + 1] = y / l; N[k + 2] = z / l;
    }
  }
}
// G: {P, N, A (own light), W (how crowded), nu, nv, wrap, flip}
function scatter(G, count, r, put) {
  const { P, N, A, W, nu, nv, wrap, flip } = G, rows = wrap ? nu : nu - 1;
  const cell = new Float32Array(rows * (nv - 1));
  let sum = 0, c = 0;
  for (let i = 0; i < rows; i++) for (let j = 0; j < nv - 1; j++, c++) {
    const a = i * nv + j, b = ((i + 1) % nu) * nv + j, w = W[a] + W[b] + W[a + 1] + W[b + 1];
    if (w <= 0) continue;
    const a3 = a * 3, b3 = b * 3;
    const px = P[b3 + 3] - P[a3], py = P[b3 + 4] - P[a3 + 1], pz = P[b3 + 5] - P[a3 + 2];
    const qx = P[a3 + 3] - P[b3], qy = P[a3 + 4] - P[b3 + 1], qz = P[a3 + 5] - P[b3 + 2];
    const x = py * qz - pz * qy, y = pz * qx - px * qz, z = px * qy - py * qx;
    sum += cell[c] = sqrt(x * x + y * y + z * z) * w;
  }
  const step = sum / count, s = flip ? -1 : 1;
  let next = r() * step, at = 0, made = 0; c = 0;
  for (let i = 0; i < rows; i++) for (let j = 0; j < nv - 1; j++, c++) {
    at += cell[c];
    while (at > next && made < count) {
      next += step; made++;
      const u = r(), v = r(), a = i * nv + j, b = ((i + 1) % nu) * nv + j;
      const w0 = (1 - u) * (1 - v), w1 = u * (1 - v), w2 = (1 - u) * v, w3 = u * v, a3 = a * 3, b3 = b * 3;
      const nx = N[a3] * w0 + N[b3] * w1 + N[a3 + 3] * w2 + N[b3 + 3] * w3;
      const ny = N[a3 + 1] * w0 + N[b3 + 1] * w1 + N[a3 + 4] * w2 + N[b3 + 4] * w3;
      const nz = N[a3 + 2] * w0 + N[b3 + 2] * w1 + N[a3 + 5] * w2 + N[b3 + 5] * w3, l = (sqrt(nx * nx + ny * ny + nz * nz) || 1) * s;
      put(P[a3] * w0 + P[b3] * w1 + P[a3 + 3] * w2 + P[b3 + 3] * w3,
        P[a3 + 1] * w0 + P[b3 + 1] * w1 + P[a3 + 4] * w2 + P[b3 + 4] * w3,
        P[a3 + 2] * w0 + P[b3 + 2] * w1 + P[a3 + 5] * w2 + P[b3 + 5] * w3,
        nx / l, ny / l, nz / l, A[a] * w0 + A[b] * w1 + A[a + 1] * w2 + A[b + 1] * w3);
    }
  }
}

/* ---------- folds: waves of one length from every side, their zero lines wind like the furrows of a brain ---------- */
function waves(count, k, seed) {
  const r = rng(seed), w = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    const z = 1 - 2 * (i + .5) / count, a = i * 2.39996 + r() * .6, q = sqrt(1 - z * z), l = k * (.88 + .24 * r());
    w[i * 4] = q * cos(a) * l; w[i * 4 + 1] = z * l; w[i * 4 + 2] = q * sin(a) * l; w[i * 4 + 3] = r() * TAU;
  }
  const g = sqrt(2 / count);
  return (x, y, z) => { let s = 0; for (let i = 0; i < w.length; i += 4) s += cos(x * w[i] + y * w[i + 1] + z * w[i + 2] + w[i + 3]); return s * g; };
}

// the big furrows everybody knows, on the side of the brain laid out flat: [x, y] polylines
const FURROW = [[-.72, -.36, -.5, -.29, -.22, -.17, .04, -.06, .28, .06, .44, .2], [-.12, -.02, -.05, .22, .04, .5, .1, .8, .2, 1.15],
  [-.5, -.56, -.15, -.42, .15, -.32, .45, -.2, .7, -.12], [-.3, .02, -.24, .3, -.16, .56, -.1, .84], [.16, .16, .2, .42, .28, .66], [.62, .62, .74, .34, .86, .1]];
const DISC = 168, SPAN = 1.56;            // the flat map: DISC x DISC, from -SPAN to SPAN
function boxBlur(a, b, n, r) {              // a -> b, both ways, running sums
  const t = new Float32Array(n * n), k = 1 / (2 * r + 1);
  for (let y = 0; y < n; y++) { const o = y * n; let s = 0; for (let x = -r; x <= r; x++) s += a[o + clamp(x, 0, n - 1)]; for (let x = 0; x < n; x++) { t[o + x] = s * k; s += a[o + min(x + r + 1, n - 1)] - a[o + max(x - r, 0)]; } }
  for (let x = 0; x < n; x++) { let s = 0; for (let y = -r; y <= r; y++) s += t[clamp(y, 0, n - 1) * n + x]; for (let y = 0; y < n; y++) { b[y * n + x] = s * k; s += t[min(y + r + 1, n - 1) * n + x] - t[max(y - r, 0) * n + x]; } }
}
// folds grow the way a leopard gets its spots: every place copies its near neighbours and does the opposite of the far ones,
// so noise settles into winding ridges of one width that follow the big furrows. -1 in a furrow .. 1 on a ridge
function folds(seed) {
  const n = DISC, r = rng(seed), hold = new Float32Array(n * n), near = new Float32Array(n * n), far = new Float32Array(n * n);
  let u = new Float32Array(n * n);
  for (let i = 0; i < n * n; i++) u[i] = r() - .5;
  for (const f of FURROW) for (let i = 0; i + 3 < f.length; i += 2) {
    const ax = f[i], ay = f[i + 1], dx = f[i + 2] - ax, dy = f[i + 3] - ay, q = n / (2 * SPAN), R = .09;
    const x0 = floor((min(ax, ax + dx) - R + SPAN) * q), x1 = floor((max(ax, ax + dx) + R + SPAN) * q), y0 = floor((min(ay, ay + dy) - R + SPAN) * q), y1 = floor((max(ay, ay + dy) + R + SPAN) * q);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const X = x / q - SPAN - ax + .035 * sin(y * .17), Y = y / q - SPAN - ay + .035 * sin(x * .15 + 1), t = clamp((X * dx + Y * dy) / (dx * dx + dy * dy), 0, 1), d = hypot(X - dx * t, Y - dy * t);
      hold[y * n + x] = max(hold[y * n + x], exp(-d * d / .0011));
    }
  }
  const r1 = 1, r2 = 6, STEPS = 22;
  for (let k = 0; k < STEPS; k++) {
    boxBlur(u, near, n, r1); boxBlur(near, near, n, r1);
    boxBlur(near, far, n, r2); boxBlur(far, far, n, r2 - 1);
    for (let i = 0; i < n * n; i++) { const v = 4 * (near[i] - far[i]) + .04 - 1.5 * hold[i]; u[i] = v / sqrt(1 + v * v); }
  }
  boxBlur(u, near, n, 1);
  return (x, y) => {
    x = clamp((x + SPAN) / (2 * SPAN) * n, 0, n - 1.001); y = clamp((y + SPAN) / (2 * SPAN) * n, 0, n - 1.001);
    const i = floor(x), j = floor(y), p = x - i, q = y - j, k = j * n + i;
    return mix(mix(near[k], near[k + 1], p), mix(near[k + n], near[k + n + 1], p), q);
  };
}

const WALL = 5;                           // the first rows go down into the long fissure between the halves
let halves = null;
const brain = () => { if (!halves) { const f = folds(11); halves = [cerebrum(1, f), cerebrum(-1, f)]; } return halves; };   // both halves share the folds, so seen from the side the near and the far ones lie on each other
function cerebrum(side, fold) {
  const nu = 236, nv = 74, n = nu * nv, P = new Float32Array(n * 3), N = new Float32Array(n * 3), A = new Float32Array(n), W = new Float32Array(n);
  const E = 2 / 2.3;
  for (let i = 0; i < nu; i++) {
    const th = i / nu * TAU, R = read(RAD, i / nu), c = cos(th), s = sin(th), crown = smooth(.1, .75, s);
    for (let j = 0; j < nv; j++) {
      const wall = j < WALL ? 1 - j / WALL : 0, al = max(j - WALL, 0) / (nv - 1 - WALL) * PI / 2;
      const w = j <= WALL ? 0 : pow(sin(al), E), q = al >= PI / 2 - 1e-6 ? 0 : pow(cos(al), E);
      const z = .008 + .012 * (1 - wall) + (HALF - .02) * w;
      let m = q * R * (1 - mix(.035, .115, crown) * exp(-z * z / mix(.004, .026, crown))) * (1 - .3 * wall);
      m *= 1 - .1 * smooth(-.1, -.5, s * R) * exp(-z * z / .05);
      const x = .07 * w + m * c, y = -.05 * w + m * s, k = (i * nv + j) * 3;
      const belly = smooth(.0, -.3, y) * smooth(-.68, -.4, x) * smooth(.75, .4, x);   // temporal lobe stands out a little
      P[k] = x; P[k + 1] = y - .02 * belly * w; P[k + 2] = side * z * (1 + .05 * belly);
    }
  }
  normals(P, nu, nv, true, N);
  const o = side > 0 ? -1 : 1;
  for (let i = 0; i < nu; i++) {
    const c = cos(i / nu * TAU), s = sin(i / nu * TAU);
    let far = 0, lx = 0, ly = 0, lz = 0;
    for (let j = nv - 1; j >= 0; j--) {                              // from the side of the head towards the middle, measuring the way
      const v = i * nv + j, k = v * 3;
      if (j < nv - 1) far += hypot(P[k] - lx, P[k + 1] - ly, P[k + 2] - lz);
      lx = P[k]; ly = P[k + 1]; lz = P[k + 2];
      const g = smooth(-.75, .7, fold(far * c, far * s)), wall = j < WALL ? 1 - j / WALL : 0, h = .024 * (g - .6) * (1 - wall);
      const lip = 1 - .75 * exp(-lz * lz / .006) * (1 - .5 * smooth(.3, .6, s));
      A[v] = (.03 + 1.05 * g * g) * lip * (1 - .5 * wall);
      W[v] = (.14 + .86 * g) * (wall ? (ly > .1 ? .5 : 0) : 1);
      N[k] *= o * h; N[k + 1] *= o * h; N[k + 2] *= o * h;
    }
  }
  for (let k = 0; k < n * 3; k++) P[k] += N[k];
  normals(P, nu, nv, true, N);
  return { P, N, A, W, nu, nv, wrap: true, flip: side < 0 };
}

function cerebellum() {
  const nu = 210, nv = 56, n = nu * nv, P = new Float32Array(n * 3), N = new Float32Array(n * 3), A = new Float32Array(n), W = new Float32Array(n);
  const f = waves(8, 9, 31);
  for (let i = 0, v = 0; i < nu; i++) for (let j = 0; j < nv; j++, v++) {
    const a = i / nu * TAU, b = (j / (nv - 1) - .5) * PI, k = v * 3;
    const zz = sin(b), q = pow(cos(b), .8), notch = 1 - .08 * exp(-zz * zz / .012);
    const x = .625 + .4 * q * notch * cos(a), y = -.715 + .235 * q * notch * sin(a) + .03 * zz * zz, z = .53 * zz * (1 - .1 * cos(a));
    const lat = y - .16 * zz * zz + .05 * (x - .6) + .006 * f(x, y, z), s = .5 + .5 * cos(lat * TAU / .056);
    P[k] = x + .012 * s * q * cos(a); P[k + 1] = y + .012 * s * q * sin(a); P[k + 2] = z;
    A[v] = .06 + .86 * s * s; W[v] = (.16 + .84 * s) * smooth(-.5, -.56, y);
  }
  normals(P, nu, nv, true, N);
  return { P, N, A, W, nu, nv, wrap: true, flip: false };
}

function stem() {
  const nu = 40, nv = 30, n = nu * nv, P = new Float32Array(n * 3), N = new Float32Array(n * 3), A = new Float32Array(n), W = new Float32Array(n).fill(1);
  for (let i = 0, v = 0; i < nu; i++) for (let j = 0; j < nv; j++, v++) {
    const a = i / nu * TAU, t = j / (nv - 1), r = .075 + .055 * exp(-pow((t - .25) / .22, 2)), k = v * 3;
    P[k] = .22 - .02 * t + r * cos(a) - .03 * exp(-pow((t - .25) / .22, 2)); P[k + 1] = -.5 - .5 * t; P[k + 2] = r * 1.15 * sin(a);
    A[v] = .5 * (.6 + .4 * cos(t * 40)) * (1 - .7 * t);
  }
  normals(P, nu, nv, true, N);
  return { P, N, A, W, nu, nv, wrap: true, flip: false };
}

/* ---------- which area a point of the brain belongs to ---------- */
export function region(x, y, z) {
  let dx = x + .47, dy = y + .33, dz = z - .6;
  if (dx * dx + dy * dy + dz * dz < .04) return 3;
  dx = x + .3; dy = y - .6; dz = z - .16;
  if (dx * dx + dy * dy + dz * dz < .04) return 4;
  if (y < -.42 && x > .02 && x < .5 && abs(z) < .3) return 5;
  if (y < -.3 - .1 * (.9 - x) && x > .26) return 1;
  if (x > .58 - .15 * y && y < .3) return 2;
  if (x > .16 - .35 * y && y > -.22) return 6;
  return 0;
}

/* ---------- the body shell ---------- */
const YT = -1.9, YB = -5.86, ROW = 160;
const down = list => { const o = []; for (let i = 0; i < list.length; i += 2) o.push(-list[i], list[i + 1]); return table(o, -YT, -YB, ROW, 3); };
const FRONT = down([-1.9, -.44, -2.2, -.56, -2.66, -.7, -3.1, -.755, -3.44, -.715, -3.75, -.64, -3.95, -.53, -4.57, -.21, -5.09, -.01, -5.5, .11, -5.86, .205]);
const BACK = down([-1.9, .76, -2.0, .82, -2.35, .97, -2.97, 1.1, -3.33, 1.165, -3.75, 1.125, -4.05, 1.03, -4.4, .87, -4.88, .67, -5.34, .43, -5.86, .215]);
const WIDE = down([-1.9, .93, -2.1, 1.05, -2.4, 1.2, -2.66, 1.31, -3.08, 1.41, -3.44, 1.48, -3.75, 1.52, -3.9, 1.47, -4.35, 1.17, -4.68, .91, -5.07, .6, -5.4, .33, -5.7, .1, -5.86, .005]);
const rim = a => -2.1 + .11 * cos(a);
// s: 0 at the open top .. 1 at the tip; a: 0 = back, PI = front
export function shellAt(s, a, o) {
  const top = rim(a), y = top + (YB - top) * s, f = (YT - y) / (YT - YB), c = cos(a), q = read(FRONT, f), p = read(BACK, f);
  const g = 1 - .2 * smooth(.42, .66, s) * exp(-pow((a - PI) / .32, 2));   // a shallow crease down the front
  const k = .3 + .32 * smooth(.4, .6, s);                          // seen from above: a rounded triangle, broad at the back, its point in front
  o[0] = (q + p) / 2 + (p - q) / 2 * c * g; o[1] = y; o[2] = read(WIDE, f) * sin(a) * (1 + k * c) / (1 + .37 * k * k);
  return o;
}
const _a = [0, 0, 0], _b = [0, 0, 0], _c = [0, 0, 0];
export function shellNormal(s, a, o) {
  const e = .004, t = min(s, .992);
  shellAt(t, a, _a); shellAt(t + e, a, _b); shellAt(t, a + .01, _c);
  const ux = _b[0] - _a[0], uy = _b[1] - _a[1], uz = _b[2] - _a[2], vx = _c[0] - _a[0], vy = _c[1] - _a[1], vz = _c[2] - _a[2];
  let x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
  const l = (hypot(x, y, z) || 1) * (x * cos(a) + z * sin(a) < 0 ? -1 : 1);
  o[0] = x / l; o[1] = y / l; o[2] = z / l; return o;
}

function body(count, r, put) {
  const f = waves(9, 4.2, 41), f2 = waves(9, 12, 43), p = [0, 0, 0], m = [0, 0, 0];
  const nSkin = floor(count * .42), nCloud = floor(count * .05), nRing = floor(count * .06), nFlow = floor(count * .17), nFleck = count - nSkin - nCloud - nRing - nFlow;
  // the skin itself: a haze that only shows where we look along it, so the edge draws itself as one line
  const nu = 120, nv = 80, n = nu * nv, P = new Float32Array(n * 3), N = new Float32Array(n * 3), A = new Float32Array(n), W = new Float32Array(n), A2 = new Float32Array(n), W2 = new Float32Array(n);
  for (let i = 0, v = 0; i < nu; i++) for (let j = 0; j < nv; j++, v++) {
    const a = i / nu * TAU, s = j / (nv - 1), k = v * 3, low = smooth(.42, .8, s), ca = cos(a), sa = sin(a);
    shellAt(s, a, p); const x = p[0], y = p[1], z = p[2]; P[k] = x; P[k + 1] = y; P[k + 2] = z;
    // clouds: smears that lie across in the upper half and turn into long streaks that run down to the tip
    const up = f2(x * .75, y * 1.7 + .5 * x, z * .75), dn = f2(ca * 1.1 + s, s * 1.1, sa * 1.1 + s), far = f(x * 1.2, y * 1.2, z * 1.2);
    const c = mix(smooth(-.3, 1.3, up) * smooth(-.7, .8, far) * 1.5, smooth(-.7, 1.2, dn) * smooth(-1.4, .4, far) * 1.1, low), q = c;
    A[v] = mix(1.4, 1.2, low) * (.85 + .2 * q) * mix(.3, 1, smooth(0, .1, s)); W[v] = mix(1.4, 1.7, low) * (.8 + .2 * q);
    A2[v] = (.1 + .34 * q) * mix(.5, 1, smooth(0, .1, s)); W2[v] = q * mix(.8, 1.9, low) * mix(mix(.45, 1, .5 + .5 * ca), 1, low);
  }
  normals(P, nu, nv, true, N);
  const G = { P, N, A, W, nu, nv, wrap: true, flip: false };
  scatter(G, nSkin, r, (x, y, z, nx, ny, nz, a) => put(x, y, z, nx, ny, nz, 8, a * (.75 + .5 * r())));
  G.A = A2; G.W = W2;
  scatter(G, nCloud, r, (x, y, z, nx, ny, nz, a) => put(x, y, z, 0, 0, 0, 8, a * (.4 + .7 * r())));
  // rings: thin lines round the body, lower in front; they come and go, and make the beads where they meet the rim
  const RINGS = 9;
  for (let i = 0; i < nRing;) {
    const q = floor(r() * RINGS), a = r() * TAU, c = cos(a);
    const s = q === 0 ? .003 * r() : .015 + q * .058 + .012 * sin(q * 2.3) + (.5 - .5 * c) * (.004 + .008 * (q % 4)) + .009 * sin(a * 2 + q * 1.7) + .0012 * gauss(r);
    shellAt(s, a, p);
    if (.4 + .6 * f2(p[0] * .3 + q, p[1] * .1, p[2] * .3 - q) < r()) continue;
    shellNormal(s, a, m);
    const plain = q === 0 || r() < .4 ? 0 : 1;
    put(p[0], p[1], p[2], m[0] * plain, m[1] * plain, m[2] * plain, 8, (plain ? 1.45 : .2) * (.6 + .7 * r()) * mix(q ? 1 : .35, .6, q / RINGS)); i++;
  }
  // threads that run down and gather in the tip
  for (let i = 0; i < nFlow;) {
    const a = r() * TAU, s0 = .4 + .48 * sqrt(r()), len = min(.06 + .2 * r(), .99 - s0), k = 8 + floor(170 * len), sway = (r() - .5) * .3, b = .35 + .65 * r(), dim = r() < .4 ? 1 : 0;
    for (let j = 0; j < k && i < nFlow; j++, i++) {
      const t = r(), s = min(s0 + len * t, .996), q = a + sway * t * t + .005 * gauss(r);
      shellAt(s, q, p); if (j === 0) shellNormal(s, q, m);
      put(p[0], p[1], p[2], m[0] * dim, m[1] * dim, m[2] * dim, 8, (dim ? 1.3 : .46) * b * (.3 + 2.8 * t * (1 - t)));
    }
  }
  // strokes: short, a little bent, combed one way with their neighbours: across (lower in front) in the upper half, down in the lower
  for (let i = 0; i < nFleck;) {
    let s = .01 + .95 * pow(r(), 1.15), a = r() * TAU;
    shellAt(s, a, p);
    const back = .5 + .5 * cos(a), low = smooth(.4, .72, s), drift = .5 + .75 * f(p[0] * 1.3, p[1] * 1.3, p[2] * 1.3);
    if ((drift + .12) * mix(mix(.6, 1, back), 1, low) + .15 * low < r() * .95 + .03) continue;
    shellNormal(s, a, m);
    const len = mix(.05 + .24 * r() * r(), .1 + .3 * r() * r(), low), k = 5 + floor(len * 140), dim = r() < .3 ? 1 : 0, b = mix(.36, .3, low) + .75 * r() * r();
    const comb = f2(p[0] * .3 + 3, p[1] * .3, p[2] * .3), lay = (a < PI ? 1 : -1) * .16 + .34 * comb;
    let go = r() < .12 ? gauss(r) : mix(lay, PI / 2 + .3 * comb, low) + .16 * gauss(r); const bend = gauss(r) * 3.4, step = len / k;
    for (let j = 0; j < k && i < nFleck; j++, i++) {
      const wide = max(hypot(p[0] - .2, p[2]), .12), t = j / k * 2 - 1, u = .008 * (r() - .5);
      s = clamp(s + sin(go) * step / (YT - YB), .002, .996); a += cos(go) * step / wide; go += bend * step;
      shellAt(s, a, p);
      put(p[0] + u, p[1] + .008 * (r() - .5), p[2] + u, m[0] * dim, m[1] * dim, m[2] * dim, 8, (dim ? 1.45 : .5) * b * (1.05 - .85 * t * t));
    }
  }
}

// the faint skin of the neck, from the base of the skull out to the shoulders
function neck(count, r, put) {
  const nu = 64, nv = 30, n = nu * nv, P = new Float32Array(n * 3), N = new Float32Array(n * 3), A = new Float32Array(n), W = new Float32Array(n).fill(1);
  for (let i = 0, v = 0; i < nu; i++) for (let j = 0; j < nv; j++, v++) {
    const a = i / nu * TAU, t = j / (nv - 1), k = v * 3, e = t * t * t, y = mix(-.82, rim(a) + .02, t);
    P[k] = .21 + mix(.27, .5, e) * cos(a) + .03 * t; P[k + 1] = y; P[k + 2] = mix(.3, .86, e) * sin(a);
    A[v] = .16 * (.5 + .5 * sin(t * PI)) ;
  }
  normals(P, nu, nv, true, N);
  scatter({ P, N, A, W, nu, nv, wrap: true, flip: false }, count, r, (x, y, z, nx, ny, nz, a) => put(x, y, z, nx, ny, nz, 9, a * (.5 + r())));
}

/* ---------- the spine ---------- */
const SPX = table([0, .21, .076, .23, .175, .31, .284, .45, .41, .6, .49, .61, .61, .49, .755, .3, .838, .185, .952, .19, 1, .2], 0, 1, 105, 24);
export function spineAt(t) { return [read(SPX, t), mix(TIP, -.65, t), 0]; }

function spine(count, r, put) {
  const V = 39, cord = floor(count * .2);
  for (let i = 0; i < cord; i++) {                                    // the thread through all of them
    const t = r(), p = spineAt(t), w = mix(.018, .01, smooth(.5, .05, t));
    put(p[0] + gauss(r) * w, p[1], gauss(r) * w, 0, 0, 0, 7, (.09 + .13 * r()) * (1 + .9 * smooth(.4, .08, t)));
  }
  const size = i => { const t = (i + .5) / V; return mix(.4, 1, smooth(0, .24, t)) * mix(.6, 1, smooth(1, .72, t)); };   // from the tip up
  let all = 0; const each = [];
  for (let i = 0; i < V; i++) all += each[i] = .35 + .65 * size(i);
  let left = count - cord;
  for (let i = 0; i < V; i++) {
    const t = (i + .5) / V, p = spineAt(t), q = spineAt(min(t + .01, 1)), o = spineAt(max(t - .01, 0));
    let tx = q[0] - o[0], ty = q[1] - o[1]; const l = hypot(tx, ty); tx /= l; ty /= l;      // up along the spine
    const bx = ty, by = -tx, S = size(i), m = i === V - 1 ? left : min(left, floor((count - cord) * each[i] / all)); left -= m;
    const spin = (.05 + .1 * r()) * S, drop = (.02 + .11 * r()) * S, glow = .17 + .2 * r();
    const arm = [(.07 + .11 * r()) * S, (.07 + .11 * r()) * S], dip = [(.09 * r() - .03) * S, (.09 * r() - .03) * S], lean = [(.1 * r() - .03) * S, (.1 * r() - .03) * S];
    for (let j = 0; j < m; j++) {
      const k = r(); let b, u, z, a;                                // back, up, side, light
      if (k < .38) {                                                 // the bone itself: small, brightest in its heart
        b = gauss(r) * .012 * S - .004; z = gauss(r) * .022 * S; u = gauss(r) * .026 * (.6 + .4 * S); a = .5 + .6 * r();
      } else if (k < .6) {                                           // the thorn that points back and down
        const v = pow(r(), .8); b = .026 + spin * v + gauss(r) * .004; u = -.008 - drop * v * (.7 + .3 * v) + gauss(r) * .006 * (1.2 - v); z = gauss(r) * .005; a = (.95 - .6 * v) * (.6 + .7 * r());
      } else if (k < .88) {                                          // two arms
        const v = pow(r(), .85), e = r() < .5 ? 0 : 1; z = (e ? 1 : -1) * (.022 + arm[e] * v); b = .012 + lean[e] * v + gauss(r) * .005; u = .01 - dip[e] * v + gauss(r) * .006 * (1.2 - v); a = (.85 - .55 * v) * (.6 + .7 * r());
      } else {                                                       // small joints behind it
        const s = r() < .5 ? -1 : 1, v = r() - .5; z = s * .03 * S + gauss(r) * .004; b = .036 * S + .024 * v; u = v * .08; a = .4 + .3 * r();
      }
      put(p[0] + bx * b + tx * u, p[1] + by * b + ty * u, z, 0, 0, 0, 7, a * glow);
    }
  }
}

/* ---------- everything together ---------- */
// only: just the skin of the body and the neck (the real anatomy, anatomy.js, brings the brain and the bones)
export function model({ shell = 60000, body: skin = 34000, spine: bones = 12000, seed = 7, only = false } = {}) {
  if (only) shell = bones = 0;
  const n = shell + skin + bones, pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), part = new Uint8Array(n), amp = new Float32Array(n), rise = new Float32Array(n);
  const r = rng(seed);
  let i = 0;
  const put = (x, y, z, a, b, c, p, l) => {
    if (i >= n) return;
    const k = i * 3; pos[k] = x; pos[k + 1] = y; pos[k + 2] = z; nor[k] = a; nor[k + 1] = b; nor[k + 2] = c;
    part[i] = p; amp[i] = clamp(l, 0, 1.5); rise[i] = clamp((y - TIP) / (CROWN - TIP), 0, 1); i++;
  };
  const nStem = floor(shell * .02), nLow = floor(shell * .13), nTop = shell - nStem - nLow, L = floor(nTop / 2);
  const own = l => l * (.45 + 1.0 * r() + (r() < .02 ? .8 : 0));
  // two in five shine the same from every side, a little under the surface: it fills the middle, where the skin itself is dim
  const top = (x, y, z, a, b, c, l) => {
    const q = region(x + gauss(r) * .035, y + gauss(r) * .035, z + gauss(r) * .035);
    if (r() < .4) { const d = .05 * r() * r(); put(x - a * d, y - b * d, z - c * d, 0, 0, 0, q, .36 * own(l)); } else put(x, y, z, a, b, c, q, .78 * own(l));
  };
  if (!only) {
    const [left, right] = brain();
    scatter(left, L, r, top);
    scatter(right, nTop - L, r, top);
    scatter(cerebellum(), nLow, r, (x, y, z, a, b, c, l) => put(x, y, z, a, b, c, 1, own(l)));
    scatter(stem(), nStem, r, (x, y, z, a, b, c, l) => put(x, y, z, a, b, c, 5, own(l)));
  }
  const nNeck = floor(skin * .07);
  body(skin - nNeck, r, put);
  neck(nNeck, r, put);
  if (!only) spine(bones, r, put);
  const cut = (a, k) => i < n ? a.slice(0, i * k) : a;
  return { n: i, pos: cut(pos, 3), nor: cut(nor, 3), part: cut(part, 1), amp: cut(amp, 1), rise: cut(rise, 1) };
}

/* ---------- places for the notes ---------- */
const pools = {};
function pool(q, seed) {
  const key = q + ':' + seed;
  if (pools[key]) return pools[key];
  const r = rng(seed * 97 + q * 13 + 3), size = 9000, o = new Float32Array(size * 3);
  let i = 0;
  // on the skin or up to a quarter of the way in, never outside: drawn towards the middle of its own part
  let cx = 0, cy = 0;
  const add = (x, y, z) => {
    const f = r() < .25 ? .76 + .14 * r() : .93 + .045 * r();
    o[i++] = cx + (x - cx) * f; o[i++] = cy + (y - cy) * f; o[i++] = z * f;
  };
  const only = G => {                       // the same surface, but only where it belongs to this area
    const W = new Float32Array(G.W.length);
    for (let v = 0; v < W.length; v++) if (v % G.nv >= WALL && region(G.P[v * 3], G.P[v * 3 + 1], G.P[v * 3 + 2]) === q) W[v] = 1;
    return { ...G, W };
  };
  const extra = q === 1 ? floor(size * .55) : q === 5 ? floor(size * .4) : 0, main = size - extra, [left, right] = brain();
  scatter(only(left), q === 3 ? main : floor(main / 2), r, add);
  if (q !== 3) scatter(only(right), main - floor(main / 2), r, add);
  if (q === 1) { cx = .625; cy = -.715; scatter(cerebellum(), extra, r, add); }
  if (q === 5) { cx = .21; cy = -.7; scatter(stem(), extra, r, add); }
  return pools[key] = o.subarray(0, i);
}
// each new seat is the free place furthest from the seats already taken, so the first n seats never move when a note is added
export function seats(q, count, seed = 1) {
  const o = pool(q, seed), n = o.length / 3, far = new Float32Array(n).fill(9), out = new Float32Array(count * 3);
  let at = 0;
  for (let i = 0; i < count; i++) {
    const x = out[i * 3] = o[at * 3], y = out[i * 3 + 1] = o[at * 3 + 1], z = out[i * 3 + 2] = o[at * 3 + 2];
    let best = -1;
    for (let j = 0, k = 0; j < n; j++, k += 3) {
      const a = o[k] - x, b = o[k + 1] - y, c = o[k + 2] - z, d = a * a + b * b + c * c;
      if (d < far[j]) far[j] = d;
      if (far[j] > best) { best = far[j]; at = j; }
    }
  }
  return out;
}

export const ANCHOR = [[-0.939, 0.104, 0.219], [1.024, -0.731, 0.119], [0.992, -0.019, 0.253], [-0.533, -0.346, 0.694], [-0.292, 0.615, 0.157], [0.238, -0.864, 0.078], [0.48, 0.546, 0.207]];
