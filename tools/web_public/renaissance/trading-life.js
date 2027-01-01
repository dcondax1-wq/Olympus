/* TRADING'S LIVING LIGHT (owner 2027-01-01: "Nothing really moves unless I make it move", "Move every page"). Two canvases over the finished ridge of trading-hero.js, through the same camera:
 * only light moves, the line itself, its price and its words stay exactly what the bars say.
 *   the runner   a light goes along NQ's session, pin by pin, up and down its falls, and arrives at the last price; from there a faint wave spreads through the glass
 *   the field    soft patches of light drift over the seams of the glass; single cells glimmer, on the ridge and round it; sparks run along the seams and turn corners
 *   the air      fine dust, and the last price's own light, slowly stronger and weaker
 * Cheap: the lit glass is drawn once. Its patches of light are so soft that 15 pictures a second are smooth (one copy each, .tr-glass); the rest is some 200 small quads a frame on
 * .tr-life, and no picture copy at all. It stops in the background, off screen, under an intro film, and it is not there at all
 * when he wants things still (renaissance/motion.js). Behind a slow screen it draws every second frame. mount(view) -> { field(f), quiet(on) }, called by trading-hero.js. */
const ICE = '74,168,246', HOT = '226,244,255', NONE = { field() {}, quiet() {} };
const sheet = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
const any = (a, b) => a + Math.random() * (b - a), one = (L) => L[(Math.random() * L.length) | 0];
function blob(stops) { const c = sheet(128, 128), x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); stops.forEach(([p, col, a]) => g.addColorStop(p, `rgba(${col},${a})`)); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return c; }

export function mount(el) {
  const W = window, D = document, H = D.documentElement;
  if (!el || (W.OlyMotion ? W.OlyMotion.still : W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches)) return NONE;
  const cv = sheet(1, 1), c = cv.getContext('2d'); cv.className = 'tr-life'; const gl = sheet(1, 1), m = gl.getContext('2d'); gl.className = 'tr-life tr-glass';
  for (const e of [gl, cv]) { e.setAttribute('aria-hidden', 'true'); el.appendChild(e); }
  const GLOW = blob([[0, HOT, 0.95], [0.1, HOT, 0.5], [0.28, ICE, 0.26], [0.6, ICE, 0.07], [1, ICE, 0]]), SOFT = blob([[0, '255,255,255', 1], [0.45, '255,255,255', 0.52], [1, '255,255,255', 0]]);
  let F = null, job = 0, raf = 0, last = 0, t = 0, seen = true, odd = false, half = false, slow = 0;

  /** everything that never changes for these bars: the ridge's pins in the order of the session, the free cells of the glass, the glass fully lit (ridge cut out) */
  function* prepare(f) {
    const { at, grid, cols, w, h, glass, top: RY, half: hf } = f, k = f.k, G = { w, h, k, cols, at, glass }, block = new Set(), pin = [];
    const quad = (y, x, z, r) => { const a = at([x - r, y, z - r]), b = at([x + r, y, z - r]), d = at([x + r, y, z + r]), e = at([x - r, y, z + r]); return [a[0], a[1], b[0], b[1], d[0], d[1], e[0], e[1]]; };
    let from = grid[0].z;
    for (const g of grid) {      // one column: from where the last one ended to where this one ends, its extremes on the way
      const lo = Math.floor(g.z0), hi = Math.floor(g.z1), L = []; for (let z = lo; z <= hi; z += 1) { L.push(z + 0.5); for (let b = 0; b < 3; b += 1) block.add(`${g.i},${z + b}`); }
      if (g.z < from) L.reverse(); from = g.z;
      for (const z of L) { const q = quad(RY, g.x, z, hf), lowA = at([g.x - hf, glass, z - hf]), lowB = at([g.x + hf, glass, z - hf]); pin.push({ q, f: [q[0], q[1], q[2], q[3], lowB[0], lowB[1], lowA[0], lowA[1]], x: (q[0] + q[4]) / 2, y: (q[1] + q[5]) / 2 }); }
      if (g.i % 16 === 0) yield;
    }
    const end = grid[cols - 1], E = at([end.x, RY, end.z]); G.pin = pin; G.end = E; G.topY = Math.min(...pin.map((p) => p.y)); G.block = block;
    const free = (x, z) => !block.has(`${Math.round(x + cols / 2 - 0.5)},${Math.floor(z)}`); G.free = free;
    const edge = (X, Y) => { const g = f.ground(X, Y); return g; }, zt = Math.ceil(edge(w / 2, 0)[1]), zb = Math.floor(edge(w / 2, h)[1]), side = cols / 2 + 10, cell = [], off = cols % 2 ? 0 : 0.5;
    const near = new Float32Array(cols).fill(0); grid.forEach((g) => { near[g.i] = (g.z0 + g.z1) / 2; });
    for (let z = zt; z >= zb; z -= 1) {
      for (let x = -Math.ceil(side) + off; x <= side; x += 1) {
        const z5 = z + 0.5, m = at([x, glass, z5]); if (m[0] < 2 || m[0] > w - 2 || m[1] < G.topY - 40 || m[1] > h || !free(x, z5)) continue;
        const i = Math.max(0, Math.min(cols - 1, Math.round(x + cols / 2 - 0.5))), away = Math.abs(z5 - near[i]);
        cell.push({ x, z: z5, q: quad(glass, x, z5, 0.45), r: Math.hypot(x - end.x, z5 - end.z), n: Math.random(), g: Math.exp(-away / 9) });
      }
      yield;
    }
    G.cell = cell.sort((a, b) => a.r - b.r); G.close = cell.filter((e) => e.g > 0.16); yield;
    // the glass, every seam lit: the film's own all-lit picture on a phone, drawn once on a wide screen
    const L = sheet(w * k, h * k), x = L.getContext('2d'); x.imageSmoothingQuality = 'high';
    if (f.img) x.drawImage(f.img, 0, 0, L.width, L.height);
    x.scale(k, k);
    if (!f.img) { x.lineWidth = 0.8; let n = 0; for (const e of cell) { x.strokeStyle = `rgba(${ICE},${(0.5 + 0.5 * e.n).toFixed(2)})`; trace(x, e.q, true); x.stroke(); if ((n += 1) % 300 === 0) yield; } }
    yield; x.globalCompositeOperation = 'destination-out'; x.fillStyle = '#000'; x.beginPath(); for (const p of pin) { trace(x, p.q); trace(x, p.f); } x.fill();
    x.globalCompositeOperation = 'destination-in'; const m = x.createLinearGradient(0, G.topY - 50, 0, h); m.addColorStop(0, 'rgba(0,0,0,0)'); m.addColorStop(0.16, '#000'); m.addColorStop(0.72, '#000'); m.addColorStop(1, 'rgba(0,0,0,.25)'); x.fillStyle = m; x.fillRect(0, 0, w, h);
    G.lit = L;
    const big = f.wide ? 1 : 0, s = f.wide ? Math.min(1.5, w / 1000) : 1;
    G.patch = Array.from({ length: 5 + 3 * big }, (_, i) => ({ x: Math.random(), y: any(0.12, 0.95), r: any(80, 150) * s * (1 + 0.25 * big), v: any(16, 40) * s * (i % 3 ? 1 : -1), p: any(0, 6), s: any(0.16, 0.34) }));
    G.dust = Array.from({ length: 44 + 40 * big }, () => ({ x: any(0, w), y: any(G.topY - 70, h), d: any(0.3, 1), p: any(0, 6), s: any(0.4, 1.3) }));
    G.tw = Array.from({ length: 26 + 22 * big }, () => ({ on: pin })); G.fl = Array.from({ length: 34 + 30 * big }, () => ({ on: G.close })); [...G.tw, ...G.fl].forEach((g) => { spark(g); g.a = any(0, g.d); });
    G.run = { s: -6, v: 0 }; G.wave = []; G.seam = Array.from({ length: 5 + 5 * big }, () => ({ left: 0, wait: any(0, 3) })); G.big = big;
    return G;
  }
  function spark(g) { g.e = one(g.on); g.a = 0; g.d = any(1.1, 3.2); g.m = any(0.3, 1); }
  function trace(x, q, open) { if (open) x.beginPath(); x.moveTo(q[0], q[1]); x.lineTo(q[2], q[3]); x.lineTo(q[4], q[5]); x.lineTo(q[6], q[7]); x.closePath(); }
  const puff = (x, y, r, a, flat) => { if (a <= 0.004) return; c.globalAlpha = Math.min(1, a); c.drawImage(GLOW, x - r, y - r * (flat || 1), 2 * r, 2 * r * (flat || 1)); };
  /** many small quads of about the same strength go out as one shape: eight strengths, eight fills */
  const BIN = Array.from({ length: 8 }, () => []);
  function put(q, a) { const i = Math.min(7, Math.floor(a * 8)); if (a > 0.02) BIN[i].push(q); }
  function flush(col, k) { c.fillStyle = `rgb(${col})`; for (let i = 0; i < 8; i += 1) { const B = BIN[i]; if (!B.length) continue; c.globalAlpha = (i + 0.5) / 8 * k; c.beginPath(); for (const q of B) trace(c, q); c.fill(); B.length = 0; } }

  /** 1. patches of light over the lit seams, on a canvas of their own */
  function patches(G) {
    const { w, h, k } = G; m.setTransform(k, 0, 0, k, 0, 0); m.globalCompositeOperation = 'source-over'; m.globalAlpha = 1; m.clearRect(0, 0, w, h);
    for (const p of G.patch) { const L = w + 2 * p.r, x = ((p.x * L + p.v * t) % L + L) % L - p.r, y = G.topY + p.y * (h - G.topY) + Math.sin(t * p.s + p.p) * 34; m.globalAlpha = 0.62 + 0.3 * Math.sin(t * p.s * 1.7 + p.p); m.drawImage(SOFT, x - p.r, y - p.r * 0.56, 2 * p.r, 1.12 * p.r); }
    m.globalAlpha = 1; m.setTransform(1, 0, 0, 1, 0, 0); m.globalCompositeOperation = 'source-in'; m.drawImage(G.lit, 0, 0);
  }
  function paint(dt) {
    const G = F, { w, h, k, pin } = G; t += dt;
    c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; c.clearRect(0, 0, cv.width, cv.height);
    if ((G.due = (G.due || 0) - dt) <= 0) { G.due = 1 / 15; patches(G); }
    c.setTransform(k, 0, 0, k, 0, 0);
    // 2. cells that glimmer round the ridge, and the wave that leaves the last price
    for (const g of G.fl) { g.a += dt; if (g.a > g.d) spark(g); const s = Math.sin(Math.PI * g.a / g.d); put(g.e.q, s * s * g.m * (0.14 + 0.5 * g.e.g)); }
    for (const v of G.wave) {
      v.r += dt * v.v; const a = 0.5 * Math.pow(1 - v.r / v.R, 1.6), C = G.cell; let lo = 0, hi = C.length; while (lo < hi) { const q = (lo + hi) >> 1; if (C[q].r < v.r - 2.6) lo = q + 1; else hi = q; }
      for (; lo < C.length && C[lo].r < v.r + 0.8; lo += 1) { const e = C[lo], d = v.r - e.r; put(e.q, a * (d < 0 ? 1 + d / 0.8 : 1 - d / 2.6) * (0.25 + 0.75 * e.n)); }
    }
    G.wave = G.wave.filter((v) => v.r < v.R); flush('120,200,255', 1);
    // 3. sparks along the seams of the glass, round a corner now and then; they die at the ridge and before the words above it
    c.lineWidth = G.big ? 1.3 : 1.1; c.lineCap = 'round';
    for (const s of G.seam) {
      if (s.left <= 0) { s.wait -= dt; if (s.wait > 0) continue; const e = one(G.close); s.p = [[e.x + 0.5, e.z + 0.5]]; s.h = Math.random() < 0.5 ? [Math.random() < 0.5 ? 1 : -1, 0] : [0, Math.random() < 0.6 ? -1 : 1]; s.left = s.all = any(12, 30); s.f = 0; s.v = any(9, 17); }
      s.f += dt * s.v;
      while (s.f >= 1 && s.left > 0) { s.f -= 1; s.left -= 1; const q = s.p[0], n = [q[0] + s.h[0], q[1] + s.h[1]]; if (!G.free(n[0], n[1]) || !G.free(n[0] - 1, n[1] - 1) || G.at([n[0], G.glass, n[1]])[1] < G.topY - 6) { s.left = Math.min(s.left, 2); break; } s.p.unshift(n); if (s.p.length > 7) s.p.pop(); if (Math.random() < 0.11) s.h = s.h[0] ? [0, Math.random() < 0.5 ? 1 : -1] : [Math.random() < 0.5 ? 1 : -1, 0]; }
      if (s.left <= 0) { s.wait = any(0.4, 3.4); continue; }
      const P = s.p.map((q) => G.at([q[0], G.glass, q[1]])), q = G.at([s.p[0][0] + s.h[0] * Math.min(1, s.f), G.glass, s.p[0][1] + s.h[1] * Math.min(1, s.f)]), a = Math.min(1, (s.all - s.left + s.f) / 3, (s.left - s.f) / 4); P.unshift(q); c.strokeStyle = `rgb(${HOT})`;
      for (let i = P.length - 1; i > 0; i -= 1) { c.globalAlpha = Math.max(0, a * 0.8 * Math.pow(1 - i / 8, 1.7)); c.beginPath(); c.moveTo(P[i][0], P[i][1]); c.lineTo(P[i - 1][0], P[i - 1][1]); c.stroke(); }
      puff(q[0], q[1], G.big ? 11 : 8, a * 0.75);
    }
    // 4. the ridge: pins that glimmer, then the light that runs along the session
    for (const g of G.tw) { g.a += dt; if (g.a > g.d) spark(g); const s = Math.sin(Math.PI * g.a / g.d); put(g.e.q, 0.72 * s * s * g.m); }
    const R = G.run, N = pin.length, TAIL = G.big ? 46 : 34; if (R.wait > 0) R.wait -= dt; else R.s += dt * N / (G.big ? 8.2 : 6.4);
    if (R.s > -5 && !(R.wait > 0)) {
      const a0 = Math.max(0, Math.ceil(R.s - TAIL)), b0 = Math.min(N - 1, Math.floor(R.s + 3)), A = [];
      for (let i = a0; i <= b0; i += 1) { const d = R.s - i, a = d < 0 ? 1 + d / 3.2 : Math.pow(1 - d / TAIL, 2.2); A.push([pin[i], a]); put(pin[i].q, 0.96 * a); }
      flush(HOT, 1); for (const [p, a] of A) put(p.f, 0.6 * a); flush('150,212,255', 1);
      for (const [d, r, a] of [[0, 46, 0.9], [5, 36, 0.5], [11, 32, 0.34], [18, 28, 0.2], [26, 26, 0.1]]) { const i = R.s - d; if (i < 0) continue; const p = pin[Math.min(N - 1, Math.floor(i))], q = pin[Math.min(N - 1, Math.floor(i) + 1)], u = i % 1, over = Math.max(0, i - N + 1); puff(p.x + (q.x - p.x) * u, p.y + (q.y - p.y) * u, r * (G.big ? 1.25 : 1), a * Math.max(0, 1 - over / 20)); }
      if (!R.hit && R.s >= N - 1) { R.hit = true; R.glow = 1; const far = G.cell.length ? G.cell[G.cell.length - 1].r : 0; G.wave.push({ r: 1, v: G.big ? 24 : 17, R: Math.min(far, G.big ? 74 : 52) }); }
      if (R.s > N + TAIL) { R.s = -5; R.hit = false; R.wait = any(0.6, 2.2); }
    } else flush(HOT, 1);
    // 5. the last price holds the light it was given
    R.glow = Math.max(0, (R.glow || 0) - dt / 3.4); puff(G.end[0], G.end[1], G.big ? 40 : 32, 0.3 + 0.17 * Math.sin(t * 1.15) + 0.5 * R.glow * R.glow);
    // 6. dust in the light
    c.fillStyle = `rgb(${HOT})`;
    for (const d of G.dust) {
      d.x += dt * (3 + 9 * d.d); d.y -= dt * 3.4 * d.d; if (d.x > w + 4) d.x = -4; if (d.y < G.topY - 90) { d.y = h; d.x = any(0, w); }
      const y = d.y + Math.sin(t * 0.5 * d.s + d.p) * 6, a = (0.16 + 0.5 * d.d) * (0.55 + 0.45 * Math.sin(t * d.s + d.p)) * Math.min(1, Math.max(0, (y - G.topY + 90) / 90)), s = 0.5 + d.d * 0.9; if (a > 0.02) { c.globalAlpha = a; c.fillRect(d.x, y, s, s); }
    }
  }
  const held = () => D.hidden || (W.HS && W.HS.held && W.HS.held());
  function step(n) {
    raf = 0; const gap = n - last; if (half && (odd = !odd)) { raf = W.requestAnimationFrame(step); return; }
    last = n; if (gap > 26 && gap < 300 && !half) { if ((slow += 1) > 50) half = true; } else if (slow > 0) slow -= 0.5;      // a screen that cannot keep up: every second frame, evenly
    paint(Math.min(0.06, Math.max(0, gap / 1000))); go();
  }
  function go() { const on = F && seen && !held(); if (on && !raf) raf = W.requestAnimationFrame(step); else if (!on && raf) { W.cancelAnimationFrame(raf); raf = 0; } }
  try { new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; go(); }).observe(el); } catch (e) { /* always on then */ }
  try { new MutationObserver(go).observe(H, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* */ }
  D.addEventListener('visibilitychange', go); W.addEventListener('pageshow', go);
  return {
    /** new bars, or another width: prepared in slices of 5 ms, then it lives on them */
    field(f) {
      const me = (job += 1), gen = prepare({ ...f, k: Math.min(2, f.k, Math.sqrt(2.6e6 / (f.w * f.h))) }); F = null; go();
      const slice = () => { if (me !== job) return; const t0 = performance.now(); let r; do { r = gen.next(); } while (!r.done && performance.now() - t0 < 5); if (!r.done) { setTimeout(slice, 8); return; } F = r.value; for (const e of [gl, cv]) { e.width = F.lit.width; e.height = F.lit.height; el.appendChild(e); } gl.style.opacity = F.big ? 0.62 : 0.85; slow = 0; last = performance.now(); go(); };
      setTimeout(slice, 30);
    },
    /** his finger is on the line: the light steps back, what he reads is the brightest thing there */
    quiet(on) { cv.style.opacity = on ? '.16' : ''; gl.style.opacity = on ? '.16' : F && !F.big ? '.85' : '.62'; },
  };
}
