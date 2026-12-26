/* JARVIS HOLOGRAMS, the shared 3D: a scene is plain numbers (faces, lines, lights, labels), so the room's monitor, a page and the full-screen stage
 * all show the same thing.   scene() -> S { q, l, d, t, box, floor, fit }      camera(S, cam, area) -> P(point) = [x px, y px, near, scale]
 *   draw2(g, S, P, col, o)   paints it on any 2D canvas with additive light          place(S, P, area, width) -> the labels, none over another
 * x right, y up, z towards him. Hue: 0 ice, 1 violet, 2 the dim grid (3 = ice inside glass, deeper than its edges). No DOM, no network. Test: tests/test_w26_j_visual.mjs */
export const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), lerp = (a, b, t) => a + (b - a) * t;
export const seq = (t, i, n, s = .55) => { const x = cl((t - (n > 1 ? i / (n - 1) : 0) * (1 - s)) / s); return x * x * (3 - 2 * x); };

export function scene() {
  const S = { F: [], L: [], D: [], T: [], B: [], mirror: null };
  /** a pane of light: a, b its lower edge (light ab), c, d its upper edge (light cd) */
  S.q = (a, b, c, d, h, ab, cd = ab) => { if (ab > .003 || cd > .003) S.F.push([a, b, c, d, h, ab, cd]); };
  S.l = (a, b, h, ia, ib = ia, w = 1) => { if (ia > .004 || ib > .004) S.L.push([a, b, h, ia, ib, w]); };
  S.d = (p, r, h, a) => { if (a > .004 && r > 0) S.D.push([p, r, h, a]); };
  S.t = (p, t, o = {}) => { if (t != null && t !== '') S.T.push({ p, t: String(t), z: 15, w: 500, a: .9, al: 'center', dx: 0, dy: 0, ...o }); };
  S.fit = (...P) => { S.B.push(...P); };
  /** a glass block with light in it: brighter at the top edge, its edges drawn */
  S.box = (x0, x1, y0, y1, z0, z1, h, a, o = {}) => {
    if (Math.abs(y1 - y0) < 1e-4) return; const lo = a * (o.lo == null ? .28 : o.lo), e = o.edge == null ? .8 : o.edge, w = o.w || 1, C = [[x0, z1], [x1, z1], [x1, z0], [x0, z0]];
    for (let i = 0; i < 4; i++) { const [p, q] = [C[i], C[(i + 1) % 4]], f = i === 0 ? 1 : i === 1 ? .62 : .3; S.q([p[0], y0, p[1]], [q[0], y0, q[1]], [q[0], y1, q[1]], [p[0], y1, p[1]], h, lo * f, a * f);
      S.l([p[0], y1, p[1]], [q[0], y1, q[1]], h, e * (i < 2 ? 1 : .55), undefined, w); S.l([p[0], y0, p[1]], [p[0], y1, p[1]], h, e * .28 * (i === 3 ? .4 : 1), e * .8 * (i === 3 ? .5 : 1), w * .8); if (i < 2) S.l([p[0], y0, p[1]], [q[0], y0, q[1]], h, e * .32, undefined, w * .8); }
    S.q([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], h, a * (o.cap == null ? .9 : o.cap), a * (o.cap == null ? .9 : o.cap) * .7);
  };
  S.floor = (x0, x1, z0, z1, nx, nz, y = 0, a = .5) => { for (let i = 0; i <= nx; i++) { const x = lerp(x0, x1, i / nx); S.l([x, y, z1], [x, y, z0], 2, a, a * .35, 1); } for (let j = 0; j <= nz; j++) { const z = lerp(z1, z0, j / nz), f = lerp(1, .35, j / nz); S.l([x0, y, z], [x1, y, z], 2, a * f, a * f, 1); } };
  S.arc = (r, a0, a1, y, n, h, a, w = 1, cx = 0, cz = 0, up = false) => { let p = null; for (let i = 0; i <= n; i++) { const q = lerp(a0, a1, i / n), k = up ? [cx + Math.cos(q) * r, y + Math.sin(q) * r, cz] : [cx + Math.cos(q) * r, y, cz + Math.sin(q) * r]; if (p) S.l(p, k, h, a, a, w); p = k; } };
  return S;
}

/** cam { yaw, pitch, d }, area { x, y, w, h, l, r, t, b (free edges in px, for words) }. `from` = the pose the size was fitted in, so turning it never makes it jump */
export function camera(S, cam, area, from) {
  const B = S.B.length ? S.B : [[-1, 0, 0], [1, 1, 0]], c = [0, 1, 2].map((i) => (Math.min(...B.map((p) => p[i])) + Math.max(...B.map((p) => p[i]))) / 2), rad = Math.max(...B.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1], p[2] - c[2]))) || 1, D = rad * (cam.d || 4.2);
  if (cam.ob) { const x0 = Math.min(...B.map((p) => p[0])), y1 = Math.max(...B.map((p) => p[1])), a = { l: 0, r: 0, t: 0, b: 0, ...area }, k = (a.w - a.l - a.r) / (Math.max(...B.map((p) => p[0])) - x0 || 1), P = (p) => [a.x + a.l + (p[0] - x0 - p[2] * cam.ob[0]) * k, a.y + a.t + (y1 - p[1] + p[2] * cam.ob[1]) * k, .4, 1]; P.k = k; return P; }     // a list: laid out in the pane's own px, only its depth leans away
  const at = (q) => { const ca = Math.cos(q.yaw || 0), sa = Math.sin(q.yaw || 0), cp = Math.cos(q.pitch || 0), sp = Math.sin(q.pitch || 0); return (p) => { const x = p[0] - c[0], y = p[1] - c[1], z = p[2] - c[2], x1 = x * ca + z * sa, z1 = z * ca - x * sa, y1 = y * cp - z1 * sp, z2 = y * sp + z1 * cp, s = D / Math.max(D * .12, D - z2); return [x1 * s, -y1 * s, z2 / rad, s]; }; };
  const f0 = at(from || cam), Q = B.map(f0), a = { l: 0, r: 0, t: 0, b: 0, ...area }, x0 = Math.min(...Q.map((q) => q[0])), x1 = Math.max(...Q.map((q) => q[0])), y0 = Math.min(...Q.map((q) => q[1])), y1 = Math.max(...Q.map((q) => q[1])), w = Math.max(20, a.w - a.l - a.r), h = Math.max(20, a.h - a.t - a.b), k = Math.min(w / (x1 - x0 || 1), h / (y1 - y0 || 1)) * (cam.zoom || 1);
  const ox = a.x + a.l + w / 2 - (x0 + x1) / 2 * k, oy = (a.sit === 'b' ? a.y + a.h - a.b - (y1 * k) : a.y + a.t + h / 2 - (y0 + y1) / 2 * k), f = at(cam), P = (p) => { const q = f(p); return [ox + q[0] * k, oy + q[1] * k, q[2], q[3]]; };
  P.k = k; P.c = c; P.D = D; P.rad = rad; P.o = [ox, oy]; return P;
}

/** the labels: the ones that must stand first, then the rest where there is room. None over another or over `taken` (the still words), none outside. `width(t, size, weight)` in px */
export function place(S, P, area, width, taken = []) {
  const out = [], hit = (r) => [...out, ...taken].some((q) => r.x < q.x + q.w + 5 && r.x + r.w + 5 > q.x && r.y < q.y + q.h + 1 && r.y + r.h + 1 > q.y), T = S.T.map((t, i) => ({ t, i })).sort((a, b) => (a.t.opt ? 1 : 0) - (b.t.opt ? 1 : 0) || a.i - b.i), X0 = area.x + 2, X1 = area.x + area.w - 2, Y0 = area.y, Y1 = area.y + area.h;
  for (const { t } of T) {
    const p = P(t.p), L = t.sub ? [[t.t, t.z, t.w], [t.sub, t.sz || 13, 500]] : [[t.t, t.z, t.w]], w = Math.max(...L.map((l) => width(l[0], l[1], l[2]))), h = L.reduce((a, l) => a + l[1] * 1.22, 0), bx = p[0] + t.dx - (t.al === 'center' ? w / 2 : t.al === 'right' ? w : 0), by = p[1] + t.dy - (t.va === 'top' ? 0 : t.va === 'mid' ? h / 2 : h);
    if (t.opt && (bx < X0 - 2 || bx + w > X1 + 2)) continue; const x = cl(bx, X0, Math.max(X0, X1 - w)), step = 6; let best = null;
    const V = t.fix ? [0] : t.opt ? [0, -8, 8] : [0, ...Array.from({ length: 60 }, (_, i) => (i % 2 ? 1 : -1) * (1 + (i >> 1)) * step)];
    for (const v of V) { const r = { x, y: cl(by + v, Y0, Math.max(Y0, Y1 - h)), w, h }; if (!hit(r)) { best = r; best.off = Math.abs(r.y - by); break; } }
    if (!best) { if (t.opt || !t.fix) { out.lost = (out.lost || []).concat(t.opt ? [] : t.t); if (t.opt) continue; } best = { x, y: cl(by, Y0, Math.max(Y0, Y1 - h)), w, h, off: 0 }; }
    out.push({ ...best, t, L, p });
  }
  return out;
}
export function drawLabels(I, L, k = 1, back) {
  for (const q of L) { const { t } = q; if (back) back(q.x - 3, q.y, q.w + 6, q.h + 2, k); if (q.off > 12 && !t.nolead) I.line([q.p[0], q.p[1], q.x + (t.al === 'left' ? -2 : q.w / 2), q.y + (q.y > q.p[1] ? 0 : q.h)], 'r', .3 * k, 1);
    let y = q.y; q.L.forEach(([s, z, w], i) => { I.text(s, t.al === 'left' ? q.x : t.al === 'right' ? q.x + q.w : q.x + q.w / 2, y + z * .95, z, t.h === 1 ? 'b' : 'r', (i ? .7 : t.a) * k, w, t.al === 'center' ? 'center' : t.al); y += z * 1.22; }); }
}

/** the light itself. col(h, a) gives a fill; far things are dimmer; with S.mirror = y the glass floor shows a faint reflection */
/** the reflection under the glass: strongest at the floor, gone half a height below it */
export const mirrorFade = (S) => { const Y = S.B.map((p) => p[1]), h = (Math.max(...Y) - S.mirror) * .5 || 1; return (y) => .17 * Math.max(0, 1 - (y - S.mirror) / h); };
export function draw2(g, S, P, col, o = {}) {
  const px = o.px || 1, dim = (z) => cl(.8 + z * .24, .42, 1.06), mf = S.mirror != null ? mirrorFade(S) : null, pass = (R, m) => { let k = 1;
    for (const [a, b, c, d, h, i0, i1] of S.F) { if (m) k = m((a[1] + c[1]) / 2); const A = P(R(a)), B = P(R(b)), C = P(R(c)), E = P(R(d)), f = dim((A[2] + B[2] + C[2] + E[2]) / 4) * k; if (i0 * f < .004 && i1 * f < .004) continue; g.beginPath(); g.moveTo(A[0], A[1]); g.lineTo(B[0], B[1]); g.lineTo(C[0], C[1]); g.lineTo(E[0], E[1]); g.closePath(); const hf = h === 0 ? 3 : h; if (Math.abs(i0 - i1) < .015) g.fillStyle = col(hf, cl(i0 * f)); else { const G = g.createLinearGradient((A[0] + B[0]) / 2, (A[1] + B[1]) / 2, (C[0] + E[0]) / 2, (C[1] + E[1]) / 2); G.addColorStop(0, col(hf, cl(i0 * f))); G.addColorStop(1, col(hf, cl(i1 * f))); g.fillStyle = G; } g.fill(); }
    for (const [a, b, h, i0, i1, w] of S.L) { if (m) k = m((a[1] + b[1]) / 2); const A = P(R(a)), B = P(R(b)), f = dim((A[2] + B[2]) / 2) * k; if (Math.abs(A[0] - B[0]) + Math.abs(A[1] - B[1]) < .05) continue; let s = col(h, cl((i0 + i1) / 2 * f)); if (Math.abs(i0 - i1) > .12) { const G = g.createLinearGradient(A[0], A[1], B[0], B[1]); G.addColorStop(0, col(h, cl(i0 * f))); G.addColorStop(1, col(h, cl(i1 * f))); s = G; } g.beginPath(); g.moveTo(A[0], A[1]); g.lineTo(B[0], B[1]); if (w > 1.7 && !m) { g.strokeStyle = col(h, cl(Math.max(i0, i1) * .13)); g.lineWidth = w * 4.6 * px; g.stroke(); g.strokeStyle = col(h, cl(Math.max(i0, i1) * .16)); g.lineWidth = w * 2.4 * px; g.stroke(); } g.strokeStyle = s; g.lineWidth = w * px; g.stroke(); }
    for (const [p, r, h, a] of S.D) { if (m) k = m(p[1]); const q = P(R(p)), f = dim(q[2]) * k * a, z = r * q[3] * px; if (z > 1.6 && !m) { const G = g.createRadialGradient(q[0], q[1], 0, q[0], q[1], z * 3.6); G.addColorStop(0, col(h, cl(f * .5))); G.addColorStop(.35, col(h, cl(f * .15))); G.addColorStop(1, col(h, 0)); g.fillStyle = G; g.beginPath(); g.arc(q[0], q[1], z * 3.6, 0, 7); g.fill(); } g.fillStyle = col(h, cl(f)); g.beginPath(); g.arc(q[0], q[1], z, 0, 7); g.fill(); }
  };
  if (mf) pass((p) => [p[0], 2 * S.mirror - p[1], p[2]], mf); pass((p) => p, null);
}
