/* SUIT UP (owner 2026-12-31: "like in Iron Man"): the dark, then his reactor builds itself out of its own parts: the lines it is built on, the shells, 140 plates that fly in and
 * lock into the three rings, the light. Then the real reactor stands exactly where the drawing stood, and the drawing is gone.
 *   playSuit(host, { at(), still, onLight(k), onLock(i, n), onEnd() }) -> { hurry(), end(), t, done, stats }      at() = { x, y, d } the core's place and width in px, read every frame
 *   LONG = its length in seconds; parts(t) = what is drawn at that moment, pure (tests/test_jarvis_look.cjs)
 * The drawing is the same object as ../jarvis/core-visual.js 'nexus' (camera 30 degrees at 0, 2.2, 17.8; rings 3.04, 2.42, 3.40 with 40, 64 and 36 plates; shells 1.5, 1.87, 2.3; the ball .955):
 * its sizes, tilts, the bright plates and the light from above are copied, not guessed. That file draws the reactor, this one never touches it.
 * One canvas of its own, there only while the scene runs. The clock is the time that passed, so a slow phone shows fewer pictures and never a longer scene. Violet and lilac light only. */
export const LONG = 3.3;
const TAU = Math.PI * 2, cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), mix = (a, b, t) => a + (b - a) * t, sm = (a, b, x) => { const u = cl((x - a) / (b - a)); return u * u * (3 - 2 * u); };
const out3 = (t) => 1 - (1 - cl(t)) ** 3, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a) => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
/* the camera: x to the right, y up, z to him, all in the core's own units */
const EYE = Math.hypot(2.2, 17.8), ZOOM = 1 / Math.tan(Math.PI / 12), UP = unit([0, 17.8, -2.2]), BACK = unit([0, 2.2, 17.8]), cam = (p) => [p[0], dot(p, UP), dot(p, BACK)], world = (p) => [p[0], p[1] * UP[1] + p[2] * BACK[1], p[1] * UP[2] + p[2] * BACK[2]];
/** the turn that takes the z axis onto n (as three.js does it), then the ring's own turn a: its two directions in the camera's frame */
function plane(n, a) {
  const w = unit(world(n)), v = [-w[1], w[0], 0], c = w[2], k = 1 / (1 + c), R = (p) => { const x = cross(v, p), y = cross(v, x); return [p[0] + x[0] + y[0] * k, p[1] + x[1] + y[1] * k, p[2] + x[2] + y[2] * k]; };
  return { u: cam(R([Math.cos(a), Math.sin(a), 0])), v: cam(R([-Math.sin(a), Math.cos(a), 0])), k: cam(w) };
}
/* r, half its width, half its height, how round (1) or flat, plates, dark glass or satin, the bright plates, the grey ones, tilt, turn; from, to = when its plates fly */
const RINGS = [
  { r: 3.04, w: .15, h: .15, p: 1, n: 40, dark: 1, hi: [2, 5, 23, 36], lo: [3, 22, 35, 24], ...plane([-.839, .213, .5], .4), from: .90, to: 1.62 },
  { r: 2.42, w: .10, h: .08, p: .8, n: 64, dark: 1, hi: [16, 18, 20, 24], lo: [22, 26, 32, 34], ...plane([.12, -.2, .97], .2), from: .74, to: 1.4 },
  { r: 3.40, w: .24, h: .16, p: .62, n: 36, dark: 0, hi: [18, 32, 34], lo: [33], ...plane([.16, .876, .455], 0), from: 1.08, to: 1.92 }];
const FLY = .42, FIRE = 2.42, LAMP = unit([0, .86, .5]);
const spot = (o, a, r = o.r, z = 0) => { const c = Math.cos(a) * r, s = Math.sin(a) * r; return [o.u[0] * c + o.v[0] * s + o.k[0] * z, o.u[1] * c + o.v[1] * s + o.k[1] * z, o.u[2] * c + o.v[2] * s + o.k[2] * z]; };
/* the section of a ring: 10 points, with the way each side looks */
const pw = (v, k) => Math.sign(v) * Math.pow(Math.abs(v), k), SIDES = 10;
for (const o of RINGS) { o.sec = Array.from({ length: SIDES }, (_, j) => { const b = (j + .5) / SIDES * TAU; return [o.w * pw(Math.cos(b), o.p), o.h * pw(Math.sin(b), o.p)]; }); o.nor = o.sec.map((s, j) => { const q = o.sec[(j + 1) % SIDES], du = q[0] - s[0], dz = q[1] - s[1], l = Math.hypot(du, dz) || 1; return [dz / l, -du / l]; }); }
/** when plate i of ring o arrives: the two halves close from behind, the last ones meet in front */
function dock(o, i) { const mid = spot(o, (i + .5) / o.n * TAU), z = mid[2] / o.r; return mix(o.from, o.to, cl((z + 1) / 2)); }
for (const o of RINGS) o.at = Array.from({ length: o.n }, (_, i) => dock(o, i));
const LOCKS = RINGS.flatMap((o) => o.at.map((a) => a + FLY)).sort((a, b) => a - b);
export function parts(t) { return { plates: LOCKS.filter((x) => x <= t).length, all: LOCKS.length, light: sm(FIRE, FIRE + .30, t), draw: 1 - sm(FIRE + .06, FIRE + .34, t) }; }

/* a ball of 20 faces, each cut in four: the same facets as the shells of the core */
const ICO = (() => { const g = (1 + Math.sqrt(5)) / 2, V = [[-1, g, 0], [1, g, 0], [-1, -g, 0], [1, -g, 0], [0, -1, g], [0, 1, g], [0, -1, -g], [0, 1, -g], [g, 0, -1], [g, 0, 1], [-g, 0, -1], [-g, 0, 1]].map(unit), F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]], O = [];
  for (const f of F) { const [a, b, c] = f.map((i) => V[i]), m = (p, q) => unit([p[0] + q[0], p[1] + q[1], p[2] + q[2]]), x = m(a, b), y = m(b, c), z = m(c, a); O.push([a, x, z], [x, b, y], [z, y, c], [x, y, z]); } return O; })();
const turned = (p, x, y, z) => { let [a, b, c] = p, k = Math.cos(z), s = Math.sin(z); [a, b] = [a * k - b * s, a * s + b * k]; k = Math.cos(y); s = Math.sin(y); [a, c] = [a * k + c * s, c * k - a * s]; k = Math.cos(x); s = Math.sin(x); [b, c] = [b * k - c * s, b * s + c * k]; return [a, b, c]; };
const SHELL = [{ r: 1.5, t: [.1, 0, .2], c: [255, 140, 250], from: .50 }, { r: 1.87, t: [.4, .7, .2], c: [178, 120, 255], from: .62 }].map((s) => ({ ...s, f: ICO.map((q) => { const P = q.map((p) => cam(turned(p, ...s.t))), m = unit([P[0][0] + P[1][0] + P[2][0], P[0][1] + P[1][1] + P[2][1], P[0][2] + P[1][2] + P[2][2]]); return { P: P.map((p) => p.map((v) => v * s.r)), m, d: .34 * (1 - (m[1] + 1) / 2) }; }) }));

export function playSuit(host, o = {}) {
  const D = document, cv = D.createElement('canvas'), g = cv.getContext('2d'); cv.className = 'rx-suit'; cv.setAttribute('aria-hidden', 'true'); host.append(cv);
  let raf = 0, t = 0, last = 0, first = 0, fast = 1, locked = 0, frames = 0, spent = 0, worst = 0, over = false, W = 0, Hh = 0, K = 1, C = { x: 0, y: 0, d: 1 }; const u0 = () => C.d / 2;
  const px = (p) => { const k = ZOOM / (EYE - p[2]) * u0(); return [C.x + p[0] * k, C.y - p[1] * k]; };
  const wire = (P, c, a, w = 1) => { if (a <= .01 || P.length < 2) return; g.strokeStyle = `rgba(${c},${cl(a).toFixed(3)})`; g.lineWidth = w; g.beginPath(); P.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.stroke(); };
  const glow = (x, y, r, c, a) => { if (a <= .005 || r <= 0) return; const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${c},${a.toFixed(3)})`); q.addColorStop(.4, `rgba(${c},${(a * .34).toFixed(3)})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); };

  /* 1. the lines it is built on: the axes, the three circles drawn with their scale, the disc below */
  function lines(A) {
    const a = sm(.10, .5, t) * (1 - sm(1.75, 2.35, t)) * A; if (a > .01) {
      const s = u0(), R = s * .98 * out3((t - .08) / .6); g.setLineDash([]); for (const [dx, dy] of [[1, 0], [0, 1]]) { wire([[C.x - dx * R, C.y - dy * R], [C.x - dx * s * .06, C.y - dy * s * .06]], '169,92,255', a * .5); wire([[C.x + dx * s * .06, C.y + dy * s * .06], [C.x + dx * R, C.y + dy * R]], '169,92,255', a * .5); for (let i = 2; i <= 12; i++) { const q = i / 12 * R, l = i % 3 ? 3 : 7; for (const e of [-1, 1]) wire([[C.x + e * dx * q - dy * l, C.y + e * dy * q - dx * l], [C.x + e * dx * q + dy * l, C.y + e * dy * q + dx * l]], '197,139,255', a * .55); } }
      RINGS.forEach((o, k) => { const v = out3((t - .16 - k * .09) / .75), n = 96, L = [], a0 = Math.PI * (.5 + k * .4); for (let i = 0; i <= n * v; i++) L.push(px(spot(o, a0 + i / n * TAU))); wire(L, '197,139,255', a * .85, 1); const T = [[], []]; for (let i = 0; i < 72 * v; i++) { const q = a0 + i / 72 * TAU, big = !(i % 6), p = px(spot(o, q, o.r + o.w + .05)), e = px(spot(o, q, o.r + o.w + (big ? .24 : .13))); T[big ? 1 : 0].push(p, e); }
        T.forEach((S, i) => { g.strokeStyle = `rgba(197,139,255,${(a * (i ? .8 : .36)).toFixed(3)})`; g.lineWidth = 1; g.beginPath(); for (let j = 0; j < S.length; j += 2) { g.moveTo(...S[j]); g.lineTo(...S[j + 1]); } g.stroke(); }); if (v > 0 && v < 1 && L.length) glow(...L[L.length - 1], 12, '241,230,255', a); });
    }
    const v = out3((t - .3) / .9), b = sm(.3, .7, t) * A; if (b > .01) { const L = [], c = Math.cos(.165), s = Math.sin(.165), n = Math.floor(45 * v); for (let i = -n; i <= n; i++) { const q = Math.PI / 2 + i / 45 * Math.PI, z = Math.sin(q) * 3; L.push(px(cam([Math.cos(q) * 3, -3.92 + z * s, z * c]))); } wire(L, '214,190,255', b * .7, 1.2); }
  }
  /* 2. the shells: every facet comes from outside and closes */
  function shells(A) {
    for (const s of SHELL) { const c = s.c.join(), near = [[], []]; for (const f of s.f) { const u = cl((t - s.from - f.d) / .55); if (u <= 0) continue; const e = out3(u), off = (1 - e) * 2.6, k = mix(.35, 1, e), M = f.m.map((v) => v * s.r); const P = f.P.map((p) => px([M[0] + (p[0] - M[0]) * k + f.m[0] * off, M[1] + (p[1] - M[1]) * k + f.m[1] * off, M[2] + (p[2] - M[2]) * k + f.m[2] * off])), front = f.m[2] > 0, new1 = 1 - cl((u - .8) / .2); near[front ? 1 : 0].push(P);
        if (front) { g.fillStyle = `rgba(${c},${(A * cl(u * 2) * (.05 + .12 * (1 - f.m[2]) + .20 * new1 * (u > .5 ? 1 : 0))).toFixed(3)})`; g.beginPath(); g.moveTo(...P[0]); g.lineTo(...P[1]); g.lineTo(...P[2]); g.closePath(); g.fill(); } }
      near.forEach((L, i) => { g.strokeStyle = `rgba(${c},${(A * sm(s.from, s.from + .3, t) * (i ? .72 : .18)).toFixed(3)})`; g.lineWidth = i ? 1.1 : .8; g.beginPath(); for (const P of L) { g.moveTo(...P[0]); g.lineTo(...P[1]); g.lineTo(...P[2]); g.closePath(); } g.stroke(); }); }
  }
  /* 3. the plates. One plate: its sides that look at him, lit from above like the real metal, light at its joints while it locks */
  function plate(o, i, A) {
    const t0 = o.at[i], u = cl((t - t0) / FLY); if (u <= 0) return null; const e = 1 - (1 - u) ** 2.6, far = 1 - e, a0 = i / o.n * TAU, arc = TAU / o.n, lock = u >= 1 ? 1 - cl((t - t0 - FLY) / .26) : 0, side = i % 2 ? 1 : -1, sw = far * .85 * (o.dark ? -1 : 1), up = far * side * 1.5, r = o.r + far * 3.1, a = A * cl(u * 2.4);
    const at = (q, s, k = 1) => spot(o, a0 + sw + q * arc, r + s[0] * k, s[1] * k + up), mid = at(.5, [0, 0]); return { z: mid[2], draw() {
      const G = o.hi.includes(i) ? 1 : o.lo.includes(i) ? 2 : 0, cut = .035, Q = o.n > 50 ? [cut, 1 - cut] : [cut, .5, 1 - cut], m = a0 + sw + arc * .5, cu = Math.cos(m), su = Math.sin(m);
      for (let j = 0; j < SIDES; j++) { const nr = o.nor[j], N = [0, 1, 2].map((k) => (o.u[k] * cu + o.v[k] * su) * nr[0] + o.k[k] * nr[1]), s = o.sec[j], q = o.sec[(j + 1) % SIDES], P0 = at(.5, [(s[0] + q[0]) / 2, (s[1] + q[1]) / 2]), V = unit([-P0[0], -P0[1], EYE - P0[2]]), f = dot(N, V); if (f <= 0) continue;
        const k = dot(N, LAMP), lit = sm(.12, .62, k); let c; if (o.dark) { const h = .35 + .85 * f ** 1.4, z = Math.max(k - .3, 0); c = [.17 * h + z * .42 + .10 * lit, .115 * h + z * .36 + .06 * lit, .245 * h + z * .52 + .16 * lit]; if (G) { const w = (G === 1 ? 1 : .62) * (.42 + .62 * Math.max(k, 0)); c = [.55 * w, .48 * w, .68 * w]; } } else { const w = .24 + .56 * k, low = [.13, .07, .22]; c = [.76, .68, .85].map((v, n) => mix(low[n], v * w * 1.08, lit)); if (G) { const w2 = .5 + .48 * lit; c = G === 1 ? [.93 * w2, .86 * w2, .98 * w2] : [.30 * (.4 + .7 * lit), .24 * (.4 + .7 * lit), .42 * (.4 + .7 * lit)]; } }
        const heat = lock * .55 + far * .25, C1 = c.map((v, n) => Math.round(255 * cl(mix(v, [.92, .80, 1][n], heat)))), P = [...Q.map((x) => px(at(x, s))), ...Q.slice().reverse().map((x) => px(at(x, q)))];
        g.fillStyle = `rgba(${C1.join()},${a.toFixed(3)})`; g.beginPath(); P.forEach((p, n) => (n ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath(); g.fill(); if (a > .9) { g.strokeStyle = g.fillStyle; g.lineWidth = .6; g.stroke(); } }
      if (lock > .02 || far > .02) { g.globalCompositeOperation = 'lighter'; const al = (lock * .95 + far * .75) * a; for (const x of [cut, 1 - cut]) { const L = o.sec.map((s) => px(at(x, s, 1.12))); L.push(L[0]); wire(L, '236,214,255', al, 1.1); } if (lock > .5) glow(...px(at(1, [0, 0])), C.d * .028, '214,180,255', lock * .5 * A); if (far > .05) { const T = []; for (let n = 0; n <= 8; n++) { const w = Math.max(0, u - n * .035), ee = 1 - (1 - w) ** 2.6, ff = 1 - ee; T.push(px(spot(o, a0 + ff * .85 * (o.dark ? -1 : 1) + arc * .5, o.r + ff * 3.1, ff * side * 1.5))); } wire(T, '169,92,255', .5 * a * far ** .5, 1.4); } g.globalCompositeOperation = 'source-over'; }
    } };
  }
  function heart(A) { const u = sm(.42, 1.2, t), f = sm(FIRE - .16, FIRE + .16, t), r = .955 * u0() * ZOOM / EYE; if (u <= 0) return; g.globalCompositeOperation = 'lighter'; glow(C.x, C.y, r * mix(.5, 1.25, u) * (1 + f * 1.7), '255,190,250', A * (.34 * u + .5 * f)); glow(C.x, C.y, r * (2.2 + 1.6 * f), '150,70,255', A * (.30 * u + .35 * f)); g.globalCompositeOperation = 'source-over'; }

  function draw() {
    const w = host.clientWidth || innerWidth, h = host.clientHeight || innerHeight, k = Math.min(2, devicePixelRatio || 1); if (W !== w || Hh !== h || K !== k) { W = w; Hh = h; K = k; cv.width = Math.round(w * k); cv.height = Math.round(h * k); }
    C = o.at(); const p = parts(t), A = p.draw; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.setTransform(K, 0, 0, K, 0, 0); g.lineCap = g.lineJoin = 'round'; g.globalCompositeOperation = 'lighter';
    glow(C.x, C.y, C.d * .9, '96,44,190', .16 * sm(.1, 1.4, t) * A); const s = sm(0, .14, t) * (1 - sm(.4, .8, t)); glow(C.x, C.y, 16 + 20 * s, '241,230,255', s); lines(A);
    const L = []; for (const q of RINGS) for (let i = 0; i < q.n; i++) { const x = plate(q, i, A); if (x) L.push(x); } L.sort((a, b) => a.z - b.z); g.globalCompositeOperation = 'source-over'; let mid = false; const ball = () => { mid = true; heart(A); g.globalCompositeOperation = 'lighter'; shells(A); g.globalCompositeOperation = 'source-over'; }; for (const x of L) { if (!mid && x.z >= 0) ball(); x.draw(); } if (!mid) ball();
    /* the light: once, outward */ const f = cl((t - FIRE) / .7); if (f > 0 && f < 1) { g.globalCompositeOperation = 'lighter'; const e = out3(f), a = (1 - f) ** 1.7; glow(C.x, C.y, C.d * mix(.2, .75, e), '214,170,255', .55 * a); for (const [m, wd, b] of [[1, 2.2, .95], [.95, 1, .4], [.88, 1, .2]]) { g.strokeStyle = `rgba(226,206,255,${(a * b).toFixed(3)})`; g.lineWidth = wd; g.beginPath(); g.arc(C.x, C.y, C.d * mix(.16, .78, e) * m, 0, TAU); g.stroke(); } }
    if (o.onLight) o.onLight(p.light); if (p.plates > locked && t < FIRE) { locked = p.plates; if (o.onLock) o.onLock(locked, p.all); } frames += 1;
  }
  const finish = () => { if (over) return; over = true; cancelAnimationFrame(raf); cv.remove(); if (o.onLight) o.onLight(1); if (o.onEnd) o.onEnd(); };
  function frame(n) { if (over) return; if (!last) { last = n; first = n; } t += Math.min(.5, (n - last) / 1000) * fast; last = n; if (t >= LONG || n - first > 3700) { finish(); return; } const s = performance.now(); draw(); const ms = performance.now() - s; spent += ms; worst = Math.max(worst, ms); raf = requestAnimationFrame(frame); }
  if (o.still) finish(); else raf = requestAnimationFrame(frame);
  /* he has seen it, or he is already talking: the parts fly home in a third of a second and the light goes on */
  return { hurry() { if (over || fast > 1) return; if (t < FIRE) fast = Math.max(1, (FIRE - t) / .22); const back = () => { if (over) return; if (t >= FIRE) fast = 2; else setTimeout(back, 16); }; back(); }, end: finish, set(v) { t = v; cancelAnimationFrame(raf); draw(); }, get t() { return t; }, get done() { return over; }, get stats() { return { frames, ms: frames ? spent / frames : 0, worst }; } };
}
