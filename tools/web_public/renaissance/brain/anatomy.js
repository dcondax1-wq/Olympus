// The second brain's real anatomy (owner 2026-12-30: "Needs more. Better quality, visual imagery lock in"): a scanned human brain with every fold, one sculpted vertebra (anatomy.bin,
// made by tools/films/brain_model/), and everything that grows out of them here: nerve fibres, the cord, ribs of light, the glass body, the places of the notes on the ridges.
// Brain: "Colin 27 Average Brain", Copyright (C) 1993-2009 Louis Collins, McConnell Brain Imaging Centre, Montreal Neurological Institute, McGill University. Permission to use, copy,
// modify, and distribute for any purpose and without fee is granted, provided that this notice appears in all copies. Provided "as is", without warranty.
import { region, spineAt, shellAt, shellNormal, ANCHOR, TIP, CROWN } from './shape.js?v=2';
const { sin, cos, sqrt, abs, exp, max, min, floor, hypot, PI } = Math, TAU = PI * 2, R = 1.25;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v), smooth = (a, b, v) => { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
const rng = (s) => () => (s = (s * 16807) % 2147483647) / 2147483647, bell = (r) => sqrt(-2 * Math.log(1 - r())) * cos(TAU * r());

const read = async (url) => { const a = await fetch(url); if (!a.ok || !self.DecompressionStream) throw new Error('no anatomy'); return new Response(a.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };
/** pieces of a packed file: pos, nor (Float32 x3), light (Uint8 x3: open, ridge, little brain), idx (Uint16) */
function unpack(b, o, sizes) {
  const out = []; for (const [n, t] of sizes) {
    const d = new Int16Array(b.slice(o, o + n * 6)); o += n * 6; const m = new Int8Array(b, o, n * 3); o += n * 3; const l = new Uint8Array(b, o, n * 3); o += n * 3; const z = new Uint16Array(b.slice(o, o + t * 6)); o += t * 6;
    const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), light = new Uint8Array(n * 3), idx = new Uint16Array(t * 3); for (let c = 0; c < 3; c++) { let v = 0; for (let i = 0; i < n; i++) { v = (v + d[c * n + i]) << 16 >> 16; pos[i * 3 + c] = v / 32767 * R; nor[i * 3 + c] = m[c * n + i] / 127; light[i * 3 + c] = l[c * n + i]; } }
    let hi = 0; for (let i = 0; i < idx.length; i++) { idx[i] = hi - z[i]; if (!z[i]) hi++; } out.push({ n, t, pos, nor, light, idx });
  } return out;
}
export async function fetchAnatomy(url) { const b = await read(url), h = new Uint32Array(b, 4, 5), [brain, bone] = unpack(b, 24, [[h[0], h[1]], [h[2], h[3]]]); return { brain, bone }; }
/** the same brain with more than twice the folds, for looking close: only fetched when he does. Its area weights are worked out a slice at a time, so nothing stops while he zooms */
export async function fetchFine(url, rest = () => new Promise((r) => setTimeout(r, 0))) {
  const b = await read(url), k = new Uint32Array(b, 4, 1)[0], h = new Uint32Array(b, 24, k * 2), sizes = []; for (let i = 0; i < k; i++) sizes.push([h[i * 2], h[i * 2 + 1]]); const L = unpack(b, 24 + k * 8, sizes); await rest(); const J = beside(rng(4711), 10);
  for (const q of L) { q.weights = new Uint8Array(q.n * 8); for (let i = 0; i < q.n; i += 1500) { weigh(q.pos, q.weights, J, i, min(q.n, i + 1500)); await rest(); } } return L;
}
// which area a place belongs to, softly: asked ten times a little beside it
const beside = (r, n) => Array.from({ length: n }, () => [bell(r) * .045, bell(r) * .045, bell(r) * .045]);
function weigh(P, W, J, from, to, own) { const w = [0, 0, 0, 0, 0, 0, 0]; for (let i = from; i < to; i++) { const k = i * 3; w.fill(0); for (const j of J) w[region(P[k] + j[0], P[k + 1] + j[1], P[k + 2] + j[2])]++; let b = 0; for (let q = 0; q < 7; q++) { W[i * 8 + q] = w[q] * 255 / J.length; if (w[q] > w[b]) b = q; } if (own) own[i] = b; } }

const BONES = 34;
/** everything the light needs, from the raw anatomy */
export function grow(raw, { fibres = 1, dust = 30000 } = {}) {
  const B = raw.brain, r = rng(4711), P = B.pos, Nn = B.nor, n = B.n, W = new Uint8Array(n * 8), own = new Uint8Array(n), pick = Array.from({ length: 7 }, () => []);
  weigh(P, W, beside(r, 10), 0, n, own); for (let i = 0; i < n; i++) if (B.light[i * 3] > 90 && B.light[i * 3 + 1] > 60) pick[own[i]].push(i);

  // points of light along the ridges
  const pos = new Float32Array(dust * 3), nor = new Float32Array(dust * 3), part = new Uint8Array(dust), amp = new Float32Array(dust), rise = new Float32Array(dust); let m = 0;
  for (let q = 0; m < dust && q < dust * 30; q++) { const t = floor(r() * B.t) * 3, a = B.idx[t], b = B.idx[t + 1], c = B.idx[t + 2], g = B.light[a * 3 + 1] / 255, o = B.light[a * 3] / 255; if (g * g * o < r() * .9) continue; let u = r(), v = r(); if (u + v > 1) { u = 1 - u; v = 1 - v; } const w = 1 - u - v, k = m * 3;
    for (let c3 = 0; c3 < 3; c3++) { nor[k + c3] = Nn[a * 3 + c3] * w + Nn[b * 3 + c3] * u + Nn[c * 3 + c3] * v; pos[k + c3] = P[a * 3 + c3] * w + P[b * 3 + c3] * u + P[c * 3 + c3] * v + nor[k + c3] * .004; } part[m] = own[a]; amp[m] = (.16 + .5 * r() * r() + (r() < .025 ? 1.1 : 0)) * (.4 + .6 * g); rise[m] = clamp((pos[k + 1] - TIP) / (CROWN - TIP), 0, 1); m++; }

  // lines: [from 3, to 3, normal 3, area from, area to, light from, light to, way from, way to, chance]
  const S = []; const put = (pts, steps, a, b, light, N0, calm = 0) => { // a smooth way through the points
    const at = (t, o) => { const x = t * (pts.length - 1), i = min(floor(x), pts.length - 2), f = x - i, p0 = pts[max(i - 1, 0)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[min(i + 2, pts.length - 1)]; for (let c = 0; c < 3; c++) o[c] = .5 * (2 * p1[c] + (p2[c] - p0[c]) * f + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * f * f + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * f * f * f); return o; };
    const chance = r() * .999 + (calm ? 1.0005 : 0), A = [0, 0, 0], Z = [0, 0, 0]; at(0, A); for (let i = 1; i <= steps; i++) { const t0 = (i - 1) / steps, t1 = i / steps; at(t1, Z); const N = N0 ? N0(t0) : [0, 0, 0]; S.push(A[0], A[1], A[2], Z[0], Z[1], Z[2], N[0], N[1], N[2], a, b, light(t0), light(t1), t0, t1, chance); A[0] = Z[0]; A[1] = Z[1]; A[2] = Z[2]; }
  };
  const V = (i) => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], any = () => { for (;;) { const i = floor(r() * n); if (B.light[i * 3 + 1] > 110 && B.light[i * 3 + 2] < 60 && P[i * 3 + 1] > -.62) return i; } }, near = (p, d) => [p[0] + bell(r) * d, p[1] + bell(r) * d, p[2] + bell(r) * d], to = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)], F = (k) => floor(k * fibres);
  for (let i = 0; i < F(430); i++) { const v = any(), p = V(v), s = p[2] < 0 ? -1 : 1, hub = near([-.02 + p[0] * .22, -.06, s * .19], .035), b = r(); put([p, to(p, [hub[0], hub[1] + .16, hub[2]], .5), hub, near([.13, -.40, s * .07], .016), near([.19, -.68, s * .025], .012), spineAt(.975)], 26, own[v], 5, (t) => (.22 + 1.1 * b * b * b) * (1 - .90 * smooth(.18, .55, t)) * smooth(0, .08, t)); }        // down to the spine
  for (let i = 0; i < F(330); i++) { const v = any(), p = V(v), b = r(); if (p[1] < -.25 || abs(p[2]) < .1) { i--; continue; } const x = clamp(p[0] * .5, -.36, .42), y = .10 - .35 * x * x, j = bell(r) * .015; put([p, [mix(p[0], x, .55), mix(p[1], y + .1, .55), p[2] * .55], [x, y + j, p[2] * .12], [x, y + j, -p[2] * .12], [mix(p[0], x, .55), mix(p[1], y + .1, .55), -p[2] * .55], [p[0], p[1], -p[2]]], 28, own[v], own[v], (t) => (.16 + .95 * b * b * b) * (.22 + .78 * abs(t * 2 - 1)) * smooth(0, .06, min(t, 1 - t))); }   // over to the other half
  for (let i = 0; i < F(520); i++) { const v = any(), p = V(v), s = p[2] < 0 ? -1 : 1; let w = -1; for (let k = 0; k < 40; k++) { const c = any(), q = V(c), d = hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]); if (q[2] * s > 0 && d > .3 && d < 1.5) { w = c; break; } } if (w < 0) continue; const q = V(w), d = hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]), c = near(to(to(p, q, .5), [0, -.04, s * .26], .25 + .35 * d), .02), b = r(); put([p, to(p, c, .62), c, to(q, c, .62), q], 22, own[v], own[w], (t) => (.22 + 1.2 * b * b * b) * smooth(0, .07, min(t, 1 - t)) * (.55 + .45 * abs(t * 2 - 1))); }   // from area to area
  const low = []; for (let i = 0; i < n; i++) if (B.light[i * 3 + 2] > 190 && B.light[i * 3] > 80) low.push(i); for (let i = 0; i < F(190); i++) { const v = low[floor(r() * low.length)], p = V(v), s = p[2] < 0 ? -1 : 1, c = near([.46, -.66, s * .13], .03), b = r(); put([p, to(p, c, .6), c, near([.27, -.62, s * .05], .02)], 14, own[v], own[v], (t) => (.4 + .8 * b * b) * (1 - .6 * t) * smooth(0, .1, t)); }
  const first = S.length / 16;
  for (let i = 0; i < 26; i++) { const a = i * 2.39996, w = .006 + .020 * sqrt(i / 26), tw = 5 + 3 * r(), b = r(); const pts = []; for (let k = 0; k <= 36; k++) { const t = k / 36 * .985, p = spineAt(t), q = a + tw * t * 3, f = w * (.45 + .55 * smooth(0, .25, t)); pts.push([p[0] + .055 * smooth(0, .3, t) + cos(q) * f, p[1], sin(q) * f]); } put(pts, 84, 8, 8, () => .06 + .10 * b); }     // the cord
  const cord = S.length / 16;
  const p3 = [0, 0, 0], n3 = [0, 0, 0], skin = (s, a, f) => { shellAt(clamp(s, 0, .996), a, p3); return f === 1 ? p3.slice() : [mix(.3, p3[0], f), p3[1], p3[2] * f]; };
  // the inside of the body as his recording has it: hundreds of short level strokes, broken and uneven, thick near the spine and the edges, and a few long threads down the skin
  const patch = (s, a) => clamp(.5 + .5 * sin(s * 23 + sin(a * 3) * 1.7) * sin(a * 5 + s * 9) + .35 * sin(s * 61 + a * 2), 0, 1);
  for (let i = 0; i < 4200; i++) { const s = .015 + .93 * pow1(r(), .92), a = r() * TAU, p = patch(s, a); if (r() > .22 + .78 * p) continue; const len = (.10 + .55 * r() * r()) * (1 - .25 * s), deep = r() < .30 ? .55 + .4 * r() : .985, b = r(), fall = bell(r) * .005, pts = []; for (let k = 0; k <= 4; k++) { const q = k / 4; pts.push(skin(s + fall * q + .0010 * sin(q * 9 + i), a + len * (q - .5), deep)); } put(pts, 5, 8, 8, (t) => (.06 + .52 * b * b * b) * smooth(0, .35, t) * smooth(0, .35, 1 - t) * (.35 + .65 * p), deep > .98 ? () => { const n = shellNormal(min(s, .985), a, n3); return [n[0] * .82, n[1] * .82, n[2] * .82]; } : null, 1); }
  for (let i = 0; i < BONES; i++) { const t = (i + .35) / BONES * .965, p = spineAt(t), s = (p[1] + 2.02) / (-5.86 + 2.02); if (s < .01 || s > .97) continue; for (const g of [-1, 1]) for (let e = 0; e < 3; e++) { const l = (.10 + .24 * r()) * mix(1, .45, s), y = bell(r) * .018, x = (r() - .5) * .16; put([[p[0] + x * .2, p[1] + y, g * .035], [p[0] + x * .6, p[1] + y - .008, g * (.035 + l * .5)], [p[0] + x, p[1] + y - .022, g * (.035 + l)]], 4, 8, 8, (q) => .42 * (1 - q) ** 1.3, null, 1); } }   // what grows out of each bone, both sides
  for (let i = 0; i < 150; i++) { const a = r() * TAU, long = r() < .22, s0 = long ? .004 + .02 * r() : .25 + .6 * sqrt(r()), s1 = long ? .985 : min(.985, s0 + .10 + .30 * r()), sway = bell(r) * .16, wob = r() * TAU, b = r(), ph = r() * 9; const go = (t) => { const s = mix(s0, s1, t); return [s, a + sway * t * t + .035 * sin(wob + t * 7) * (1 - s)]; }, pts = []; for (let k = 0; k <= 16; k++) { const [s, q] = go(k / 16); pts.push(skin(s, q, 1)); } put(pts, 40, 8, 8, (t) => (.04 + .30 * b * b) * (long ? .5 : 1) * smooth(0, .15, t) * smooth(0, .2, 1 - t) * (.25 + .75 * clamp(.5 + sin(t * 31 + ph) * .8, 0, 1)), (t) => { const [s, q] = go(t); return shellNormal(min(s, .985), q, n3).slice(); }); }  // threads down the skin
  for (const [s, l] of [[.001, .15], [.012, .05]]) { const pts = []; for (let k = 0; k <= 48; k++) pts.push(skin(s, k / 48 * TAU, 1)); put(pts, 96, 8, 8, () => l * .5); }

  // the glass body: one closed sheet
  const nu = 128, nv = 72, shell = { pos: new Float32Array(nu * nv * 3), nor: new Float32Array(nu * nv * 3), idx: new Uint16Array(nu * (nv - 1) * 6) }; let q = 0;
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const k = (i * nv + j) * 3, s = Math.pow(j / (nv - 1), .92) * .998, a = i / nu * TAU; shellAt(s, a, p3); shell.pos.set(p3, k); shellNormal(min(s, .985), a, n3); shell.nor.set(n3, k); if (j < nv - 1) { const x = i * nv + j, y = ((i + 1) % nu) * nv + j; shell.idx.set([x, y, x + 1, y, y + 1, x + 1], q); q += 6; } }

  const bones = new Float32Array(BONES * 8); for (let i = 0; i < BONES; i++) { const t = (i + .35) / BONES * .965, p = spineAt(t), a = spineAt(min(t + .012, 1)), b = spineAt(max(t - .012, 0)), l = hypot(a[0] - b[0], a[1] - b[1]), size = mix(.34, 1, smooth(0, .26, t)) * mix(.66, 1, smooth(1, .7, t)); bones.set([p[0], p[1], p[2], .262 * size, (a[0] - b[0]) / l, (a[1] - b[1]) / l, (r() - .5) * .10, clamp((p[1] - TIP) / (CROWN - TIP), 0, 1)], i * 8); }

  const anchor = ANCHOR.map((a, q) => { let best = 9, o = a; for (const i of pick[q]) { const d = hypot(P[i * 3] - a[0], P[i * 3 + 1] - a[1], (P[i * 3 + 2] - a[2]) * .6); if (d < best) { best = d; o = V(i); } } return o; });
  return { brain: B, weights: W, own, bone: raw.bone, bones, shell, strands: new Float32Array(S), first, cord, points: { n: m, pos: pos.subarray(0, m * 3), nor: nor.subarray(0, m * 3), part: part.subarray(0, m), amp: amp.subarray(0, m), rise: rise.subarray(0, m) }, anchor,
    // each new note takes the free ridge furthest from the ones already taken: the first n places never move when a note is added
    seats(q, count, seed = 1) { const L = pick[q].length ? pick[q] : pick[0], g = rng(seed * 977 + 13), M = min(9000, max(L.length, count + 1)), at3 = new Float32Array(M * 3), far = new Float32Array(M).fill(9), out = new Float32Array(count * 3); for (let i = 0; i < M; i++) { const v = L[L.length > M ? floor(g() * L.length) : i % L.length] * 3, deep = g() < .16 ? .10 + .30 * g() : 0, h = deep ? 0 : .010 + (i >= L.length ? .02 * g() : 0); for (let c = 0; c < 3; c++) at3[i * 3 + c] = P[v + c] * (1 - deep) + Nn[v + c] * h; }
      let at = 0; for (let i = 0; i < count; i++) { const x = out[i * 3] = at3[at * 3], y = out[i * 3 + 1] = at3[at * 3 + 1], z = out[i * 3 + 2] = at3[at * 3 + 2]; let best = -1; for (let j = 0, k = 0; j < M; j++, k += 3) { const a = at3[k] - x, b = at3[k + 1] - y, c = at3[k + 2] - z, d = a * a + b * b + c * c; if (d < far[j]) far[j] = d; if (far[j] > best) { best = far[j]; at = j; } } } return out; } };
}
const pow1 = (v, p) => Math.pow(max(0, v), p);
