/* Hub 08 · Scout · THE OBSIDIAN stone (day-1220-scout; owner 12-20: "I don't like the honeycomb ... maybe the obsidian controls
 * everything. Everything we learn as Olympus as a whole, through trading, business, everything stays in that Olympus or obsidian").
 * A real-looking piece of black volcanic glass drawn on a 2D canvas at the device's own pixel ratio: a seeded irregular shard (the
 * convex hull of jittered points on a stretched ball, two sharp tips), flat glassy facets, conchoidal ripples (the curved shells
 * obsidian breaks in) that catch the light as it turns, a cold blue-white specular edge light, a rim light on the silhouette, and
 * neon violet light glowing in a network of cracks that runs across the facets. glow (0..1) brightens the cracks when a fact lands.
 * Facts can sit inside it as tiny lights (inclusions) in their spider's colour; a picked one shines.
 * Speed: everything is laid out once (typed arrays); a frame only rotates points and fills paths with constant colour strings and
 * globalAlpha: no allocation per frame, no layout reads. */

const TAU = Math.PI * 2;

function seeded(seed) {
  let s = (seed >>> 0) || 0x2545f491;
  return () => { s = (Math.imul(s ^ (s >>> 15), 2246822507) + 0x6d2b79f5) >>> 0; return s / 4294967296; };
}
const norm3 = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; v[0] /= l; v[1] /= l; v[2] /= l; return v; };

/** build the stone once: points -> convex hull -> edges, conchoidal ripples, the crack network */
export function stoneMesh(seed = 7, nPts = 20) {
  const rnd = seeded(seed);
  const P = [];
  const ax = [1.18, 0.9, 0.74];
  for (let i = 0; i < nPts; i++) {
    let x = rnd() * 2 - 1, y = rnd() * 2 - 1, z = rnd() * 2 - 1;
    const l = Math.hypot(x, y, z) || 1, r = 0.8 + rnd() * 0.32;
    x = (x / l) * r * ax[0]; y = (y / l) * r * ax[1]; z = (z / l) * r * ax[2];
    P.push([x, y, z]);
  }
  P.push([1.3, 0.16 + rnd() * 0.1, 0.05], [-1.08, -0.3, -0.12 + rnd() * 0.1], [0.12, 0.98, 0.26]);   // two sharp tips + a crest: a shard, not a pebble
  const rr = P.map((p) => Math.hypot(p[0], p[1], p[2])).sort((a, b) => a - b), mx = rr[rr.length - 1];   // the longest tip reaches r
  for (const p of P) { p[0] /= mx; p[1] /= mx; p[2] /= mx; }
  /* the convex hull, brute force (23 points, once) */
  const F = [], n = P.length, eps = 1e-7;
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) for (let k = j + 1; k < n; k++) {
    const a = P[i], b = P[j], c = P[k];
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    if (Math.hypot(nx, ny, nz) < 1e-9) continue;
    let pos = 0, neg = 0;
    for (let m = 0; m < n && !(pos && neg); m++) {
      if (m === i || m === j || m === k) continue;
      const d = nx * (P[m][0] - a[0]) + ny * (P[m][1] - a[1]) + nz * (P[m][2] - a[2]);
      if (d > eps) pos++; else if (d < -eps) neg++;
    }
    if (pos && neg) continue;
    F.push(pos ? [i, k, j] : [i, j, k]);                 // outward normal = counter-clockwise from outside
  }
  const used = [...new Set(F.flat())], remap = {};
  used.forEach((v, i) => { remap[v] = i; });
  const V = used.length, NF = F.length;
  const vx = new Float32Array(V), vy = new Float32Array(V), vz = new Float32Array(V);
  used.forEach((v, i) => { vx[i] = P[v][0]; vy[i] = P[v][1]; vz[i] = P[v][2]; });
  const fa = new Int16Array(NF), fb = new Int16Array(NF), fc = new Int16Array(NF);
  const fnx = new Float32Array(NF), fny = new Float32Array(NF), fnz = new Float32Array(NF), tint = new Float32Array(NF);
  F.forEach((f, i) => {
    const a = remap[f[0]], b = remap[f[1]], c = remap[f[2]];
    fa[i] = a; fb[i] = b; fc[i] = c;
    const ux = vx[b] - vx[a], uy = vy[b] - vy[a], uz = vz[b] - vz[a], wx = vx[c] - vx[a], wy = vy[c] - vy[a], wz = vz[c] - vz[a];
    const nn = norm3([uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx]);
    fnx[i] = nn[0]; fny[i] = nn[1]; fnz[i] = nn[2];
    tint[i] = rnd();                                     // each facet its own faint sheen
  });
  /* edges: each shared by two faces (front / back decides interior vs silhouette) */
  const em = new Map(), E = [];
  const edge = (a, b, f) => { const k = a < b ? a * 256 + b : b * 256 + a; let e = em.get(k); if (!e) { e = [Math.min(a, b), Math.max(a, b), f, -1]; em.set(k, e); E.push(e); } else e[3] = f; return e; };
  const fe = [];
  for (let i = 0; i < NF; i++) fe.push([edge(fa[i], fb[i], i), edge(fb[i], fc[i], i), edge(fc[i], fa[i], i)]);
  const ea = new Int16Array(E.length), eb = new Int16Array(E.length), ef1 = new Int16Array(E.length), ef2 = new Int16Array(E.length);
  E.forEach((e, i) => { ea[i] = e[0]; eb[i] = e[1]; ef1[i] = e[2]; ef2[i] = e[3]; e.i = i; });
  /* conchoidal ripples: 3 arcs around one corner of each larger facet, inside the facet (radius < the corner's height) */
  const RP = 7, arcs = [], arcF = [];
  for (let i = 0; i < NF; i++) {
    const c0 = [fa[i], fb[i], fc[i]][Math.floor(rnd() * 3)], o = [fa[i], fb[i], fc[i]].filter((x) => x !== c0);
    const A = [vx[c0], vy[c0], vz[c0]], B = [vx[o[0]], vy[o[0]], vz[o[0]]], C = [vx[o[1]], vy[o[1]], vz[o[1]]];
    const u = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], w = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    const cr = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
    const area = Math.hypot(cr[0], cr[1], cr[2]) / 2, bc = Math.hypot(C[0] - B[0], C[1] - B[1], C[2] - B[2]), h = (2 * area) / (bc || 1);
    if (area < 0.06) continue;
    const e1 = norm3(u.slice()), d = w[0] * e1[0] + w[1] * e1[1] + w[2] * e1[2];
    const e2 = norm3([w[0] - d * e1[0], w[1] - d * e1[1], w[2] - d * e1[2]]);
    const th = Math.atan2(w[0] * e2[0] + w[1] * e2[1] + w[2] * e2[2], d);
    for (const k of [0.34, 0.58, 0.8]) {
      const r = h * k * (0.9 + rnd() * 0.15);
      for (let s = 0; s < RP; s++) {
        const a = th * (0.04 + (0.92 * s) / (RP - 1)), wob = 1 + 0.05 * Math.sin(s * 1.7 + k * 9);
        arcs.push(A[0] + r * wob * (Math.cos(a) * e1[0] + Math.sin(a) * e2[0]), A[1] + r * wob * (Math.cos(a) * e1[1] + Math.sin(a) * e2[1]),
          A[2] + r * wob * (Math.cos(a) * e1[2] + Math.sin(a) * e2[2]));
      }
      arcF.push(i);
    }
  }
  /* the crack network: walks across neighbouring facets, entering and leaving through shared edges (so the cracks join up) */
  const cracks = [], crackF = [];
  const onEdge = (e, u) => [vx[ea[e.i]] + (vx[eb[e.i]] - vx[ea[e.i]]) * u, vy[ea[e.i]] + (vy[eb[e.i]] - vy[ea[e.i]]) * u, vz[ea[e.i]] + (vz[eb[e.i]] - vz[ea[e.i]]) * u];
  const walks = 7;
  for (let w = 0; w < walks; w++) {
    let f = Math.floor(rnd() * NF), ein = fe[f][Math.floor(rnd() * 3)], pin = onEdge(ein, 0.3 + rnd() * 0.4);
    const steps = 3 + Math.floor(rnd() * 3);
    for (let s = 0; s < steps; s++) {
      const outs = fe[f].filter((e) => e !== ein), eo = outs[Math.floor(rnd() * outs.length)], pout = onEdge(eo, 0.25 + rnd() * 0.5);
      const ctr = [(vx[fa[f]] + vx[fb[f]] + vx[fc[f]]) / 3, (vy[fa[f]] + vy[fb[f]] + vy[fc[f]]) / 3, (vz[fa[f]] + vz[fb[f]] + vz[fc[f]]) / 3];
      const j = 0.18 + rnd() * 0.22;                     // the jag: the middle pulled toward the facet's centre
      const mid = [(pin[0] + pout[0]) / 2 * (1 - j) + ctr[0] * j, (pin[1] + pout[1]) / 2 * (1 - j) + ctr[1] * j, (pin[2] + pout[2]) / 2 * (1 - j) + ctr[2] * j];
      cracks.push(...pin, ...mid, ...pout); crackF.push(f);
      if (rnd() < 0.3) {                                 // a short branch
        const br = [mid[0] + (ctr[0] - mid[0]) * 0.8, mid[1] + (ctr[1] - mid[1]) * 0.8, mid[2] + (ctr[2] - mid[2]) * 0.8];
        cracks.push(...mid, ...mid, ...br); crackF.push(f);
      }
      const nf = eo[2] === f ? eo[3] : eo[2];
      if (nf < 0) break;
      f = nf; ein = eo; pin = pout;
    }
  }
  const NA = arcF.length, NC = crackF.length;
  return {
    V, NF, NE: E.length, NA, NC, RP, vx, vy, vz, fa, fb, fc, fnx, fny, fnz, tint, ea, eb, ef1, ef2,
    arcs: new Float32Array(arcs), arcF: Int16Array.from(arcF), cracks: new Float32Array(cracks), crackF: Int16Array.from(crackF),
    /* per-frame scratch (reused) */
    px: new Float32Array(V), py: new Float32Array(V), pz: new Float32Array(V), front: new Uint8Array(NF),
    rnx: new Float32Array(NF), rny: new Float32Array(NF), rnz: new Float32Array(NF), spec: new Float32Array(NF),
    halos: new Map(), inc: null,
  };
}

/** lights inside the stone: one per fact, grouped by source in slices around the long axis (seeded, laid out once per set) */
export function stoneSpots(M, items, groupOf, nGroups, hashOf) {
  const n = items.length, x = new Float32Array(n), y = new Float32Array(n), z = new Float32Array(n), g = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    const k = groupOf(items[i]), h1 = hashOf(items[i], 1), h2 = hashOf(items[i], 2), h3 = hashOf(items[i], 3);
    const a = ((k + 0.12 + h1 * 0.76) / Math.max(1, nGroups)) * TAU, r = 0.22 + 0.42 * Math.sqrt(h2);
    x[i] = (h3 * 2 - 1) * 0.62; y[i] = Math.cos(a) * r * 0.78; z[i] = Math.sin(a) * r * 0.62;
    g[i] = k;
  }
  M.inc = { n, x, y, z, g, sx: new Float32Array(n), sy: new Float32Array(n), sz: new Float32Array(n) };
  return M.inc;
}

const LK = norm3([-0.5, 0.62, 0.6]), HK = norm3([LK[0], LK[1], LK[2] + 1]);     // key light: cold, upper left, in front
const LR = norm3([0.85, -0.05, -0.35]), HR = norm3([LR[0], LR[1], LR[2] + 1]);  // rim light: from behind on the right

/** draw one frame. o: { x, y, r (css px), yaw, pitch, roll, glow 0..1, light (light theme), dpr, cols (inclusion colours),
 *  pick (inclusion index or -1), pickG (its group or -1), lw (line scale), detail (0 icon / 1 large) } */
export function stoneDraw(g, M, o) {
  const cy = Math.cos(o.yaw), sy = Math.sin(o.yaw), cp = Math.cos(o.pitch), sp = Math.sin(o.pitch), cr = Math.cos(o.roll || 0), sr = Math.sin(o.roll || 0);
  const R = o.r, X = o.x, Y = o.y, light = !!o.light, glow = o.glow || 0, lw = o.lw || 1, big = (o.detail || 0) > 0;
  const rot = (x, y, z, out, i) => {                     // yaw (y axis), pitch (x axis), roll (z axis)
    const x1 = x * cy + z * sy, z1 = -x * sy + z * cy;
    const y2 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
    out[0] = x1 * cr - y2 * sr; out[1] = x1 * sr + y2 * cr; out[2] = z2;
  };
  const T = SCR;
  for (let i = 0; i < M.V; i++) {
    rot(M.vx[i], M.vy[i], M.vz[i], T, 0);
    const f = 1 / (1 - T[2] * 0.16);
    M.px[i] = X + T[0] * R * f; M.py[i] = Y - T[1] * R * f; M.pz[i] = T[2];
  }
  for (let i = 0; i < M.NF; i++) {
    rot(M.fnx[i], M.fny[i], M.fnz[i], T, 0);
    M.rnx[i] = T[0]; M.rny[i] = T[1]; M.rnz[i] = T[2];
    M.front[i] = T[2] > 0.02 ? 1 : 0;
  }
  /* the halo: violet light the cracks throw on what is behind (one gradient sprite per size, kept) */
  const hs = o.halo || 1.9, hk = Math.round(R * hs) + (light ? 'l' : 'd');
  let H = M.halos.get(hk);                              // one sprite per size + theme, kept (the corner and the colony chip differ)
  if (!H) {
    const s = Math.ceil(R * hs), cv = (typeof OffscreenCanvas === 'function') ? new OffscreenCanvas(s * 2, s * 2) : document.createElement('canvas');
    cv.width = s * 2; cv.height = s * 2;
    const h = cv.getContext('2d'), gr = h.createRadialGradient(s, s, R * 0.3, s, s, s);
    gr.addColorStop(0, light ? 'rgba(110,60,240,0.16)' : 'rgba(139,92,255,0.5)'); gr.addColorStop(0.4, light ? 'rgba(110,60,240,0.04)' : 'rgba(139,92,255,0.12)');
    gr.addColorStop(1, 'rgba(139,92,255,0)');
    h.fillStyle = gr; h.fillRect(0, 0, s * 2, s * 2);
    H = { cv, s };
    if (M.halos.size > 12) M.halos.clear();
    M.halos.set(hk, H);
  }
  g.globalAlpha = Math.min(1, (light ? 0.6 : 0.4) + glow * 0.6);
  g.drawImage(H.cv, X - H.s, Y - H.s * 0.92);
  /* a soft contact shadow under it (light theme: it sits on white) */
  if (light) { g.globalAlpha = 0.16; g.fillStyle = '#1a1626'; g.beginPath(); g.ellipse(X, Y + R * 0.64, R * 0.66, R * 0.075, 0, 0, TAU); g.fill(); }
  /* facets: black glass, a faint sheen, the key light's diffuse and a sharp specular, the rim light behind */
  for (let i = 0; i < M.NF; i++) {
    if (!M.front[i]) continue;
    const nx = M.rnx[i], ny = M.rny[i], nz = M.rnz[i];
    const dif = Math.max(0, nx * LK[0] + ny * LK[1] + nz * LK[2]);
    const sk = Math.max(0, nx * HK[0] + ny * HK[1] + nz * HK[2]), sr2 = Math.max(0, nx * HR[0] + ny * HR[1] + nz * HR[2]);
    const spec = Math.pow(sk, 70) * 0.95 + Math.pow(sk, 14) * 0.06, rim = Math.pow(sr2, 16) * 0.5, fres = Math.pow(1 - nz, 3), sky = ny > 0 ? ny * ny : 0;
    M.spec[i] = Math.min(1, spec + rim * 0.6);
    const a = M.fa[i], b = M.fb[i], c = M.fc[i];
    g.beginPath(); g.moveTo(M.px[a], M.py[a]); g.lineTo(M.px[b], M.py[b]); g.lineTo(M.px[c], M.py[c]); g.closePath();
    g.globalAlpha = 1; g.fillStyle = '#050509'; g.fill();
    g.globalAlpha = 0.03 + dif * 0.1 + M.tint[i] * 0.04; g.fillStyle = '#2b3550'; g.fill();
    if (fres > 0.02) { g.globalAlpha = fres * 0.14; g.fillStyle = '#5a6b98'; g.fill(); }
    if (rim > 0.01) { g.globalAlpha = Math.min(0.42, rim); g.fillStyle = '#7f9cff'; g.fill(); }
    if (spec > 0.008) { g.globalAlpha = Math.min(0.5, spec * 0.55); g.fillStyle = '#eef5ff'; g.fill(); }
    /* glass, not rock: the sky and the light reflect as bands that fade down from the facet's top edge (a gradient without one) */
    const sh = sky * (0.16 + M.tint[i] * 0.08) + spec * 0.4;
    if (sh > 0.012) {
      let p = a, q = b, r = c;                            // p-q = the facet's highest edge on screen, r the far corner
      const mab = M.py[a] + M.py[b], mbc = M.py[b] + M.py[c], mca = M.py[c] + M.py[a];
      if (mbc < mab && mbc <= mca) { p = b; q = c; r = a; } else if (mca < mab && mca < mbc) { p = c; q = a; r = b; }
      g.fillStyle = spec > 0.2 ? '#f4f8ff' : '#9fb4e6';
      for (let k = 0; k < 2; k++) {
        const f = k ? 0.2 : 0.55;
        g.beginPath(); g.moveTo(M.px[p], M.py[p]); g.lineTo(M.px[q], M.py[q]);
        g.lineTo(M.px[q] + (M.px[r] - M.px[q]) * f, M.py[q] + (M.py[r] - M.py[q]) * f); g.lineTo(M.px[p] + (M.px[r] - M.px[p]) * f, M.py[p] + (M.py[r] - M.py[p]) * f);
        g.closePath(); g.globalAlpha = Math.min(0.75, sh * (k ? 0.9 : 0.55)); g.fill();
      }
      g.beginPath(); g.moveTo(M.px[a], M.py[a]); g.lineTo(M.px[b], M.py[b]); g.lineTo(M.px[c], M.py[c]); g.closePath();
    }
    if (glow > 0.02) { g.globalAlpha = glow * 0.07; g.fillStyle = '#8b5cff'; g.fill(); }
  }
  /* conchoidal ripples: thin shells that flash as the facet turns into the light */
  if (M.NA) {
    g.lineWidth = Math.max(0.5, 0.7 * lw); g.strokeStyle = '#d9e6ff';
    for (let q = 0; q < M.NA; q++) {
      const f = M.arcF[q]; if (!M.front[f]) continue;
      g.globalAlpha = 0.03 + M.spec[f] * 0.6 + (M.rny[f] > 0 ? M.rny[f] * 0.07 : 0);
      g.beginPath();
      for (let s = 0; s < M.RP; s++) {
        const j = (q * M.RP + s) * 3; rot(M.arcs[j], M.arcs[j + 1], M.arcs[j + 2], T, 0);
        const ff = 1 / (1 - T[2] * 0.16), x = X + T[0] * R * ff, y = Y - T[1] * R * ff;
        if (s) g.lineTo(x, y); else g.moveTo(x, y);
      }
      g.stroke();
    }
  }
  /* lights inside: the facts, each in its spider's colour (large view only) */
  const I = M.inc;
  if (big && I && I.n && o.cols) {
    g.globalCompositeOperation = light ? 'source-over' : 'lighter';
    for (let i = 0; i < I.n; i++) { rot(I.x[i], I.y[i], I.z[i], T, 0); const f = 1 / (1 - T[2] * 0.16); I.sx[i] = X + T[0] * R * f; I.sy[i] = Y - T[1] * R * f; I.sz[i] = T[2]; }
    const pg = o.pickG == null ? -1 : o.pickG, sz = Math.max(1.2, R * 0.016);
    for (let k = 0; k < o.cols.length; k++) {
      g.fillStyle = o.cols[k];
      for (let i = 0; i < I.n; i++) {
        if (I.g[i] !== k || i === o.pick) continue;
        const dep = 0.5 + I.sz[i] * 0.5, same = pg === k ? 1 : 0;
        g.globalAlpha = (pg >= 0 && !same ? 0.14 : 0.3 + same * 0.4) * (0.45 + dep * 0.55);
        const s = sz * (0.8 + dep * 0.5) * (same ? 1.35 : 1);
        g.fillRect(I.sx[i] - s / 2, I.sy[i] - s / 2, s, s);
      }
    }
    if (o.pick >= 0 && o.pick < I.n) {
      const x = I.sx[o.pick], y = I.sy[o.pick];
      g.fillStyle = o.cols[I.g[o.pick]] || '#fff';
      g.globalAlpha = 0.22; g.beginPath(); g.arc(x, y, sz * 6.5, 0, TAU); g.fill();
      g.globalAlpha = 0.55; g.beginPath(); g.arc(x, y, sz * 3, 0, TAU); g.fill();
      g.globalAlpha = 1; g.fillStyle = '#ffffff'; g.beginPath(); g.arc(x, y, sz * 1.3, 0, TAU); g.fill();
    }
    g.globalCompositeOperation = 'source-over';
  }
  /* cracks: neon violet light from inside (three strokes: the bloom, the glow, the hot core) */
  const Ic = Math.min(1, 0.42 + glow * 0.75);
  crackPath(g, M, T, rot, X, Y, R, 1);
  g.globalCompositeOperation = light ? 'source-over' : 'lighter';
  g.lineCap = 'round'; g.lineJoin = 'round';
  g.globalAlpha = 0.1 * Ic * (light ? 0.7 : 1); g.strokeStyle = '#7c4dff'; g.lineWidth = 5.5 * lw; g.stroke();
  g.globalAlpha = 0.38 * Ic; g.strokeStyle = light ? '#7c4dff' : '#a47bff'; g.lineWidth = 2.1 * lw; g.stroke();
  g.globalAlpha = 0.9 * Ic; g.strokeStyle = light ? '#d9c8ff' : '#f1e9ff'; g.lineWidth = 0.85 * lw; g.stroke();
  g.globalCompositeOperation = 'source-over';
  /* edges: a cold specular line on the sharp edges, a brighter rim on the silhouette */
  g.lineWidth = Math.max(0.6, 0.9 * lw); g.strokeStyle = '#cfe0ff';
  g.beginPath();
  for (let e = 0; e < M.NE; e++) {
    const f1 = M.ef1[e], f2 = M.ef2[e], a1 = f1 >= 0 && M.front[f1], a2 = f2 >= 0 && M.front[f2];
    if (!a1 && !a2) continue;
    if (a1 !== a2) { g.moveTo(M.px[M.ea[e]], M.py[M.ea[e]]); g.lineTo(M.px[M.eb[e]], M.py[M.eb[e]]); }
  }
  g.globalAlpha = light ? 0.5 : 0.34; g.stroke();
  for (let e = 0; e < M.NE; e++) {                      // interior edges: brightness from the brighter of the two facets
    const f1 = M.ef1[e], f2 = M.ef2[e];
    if (f1 < 0 || f2 < 0 || !M.front[f1] || !M.front[f2]) continue;
    const s = Math.max(M.spec[f1], M.spec[f2]);
    g.globalAlpha = 0.035 + s * 0.55;
    g.beginPath(); g.moveTo(M.px[M.ea[e]], M.py[M.ea[e]]); g.lineTo(M.px[M.eb[e]], M.py[M.eb[e]]); g.stroke();
  }
  g.globalAlpha = 1; g.lineCap = 'butt'; g.lineJoin = 'miter';
}
const SCR = new Float32Array(3);

function crackPath(g, M, T, rot, X, Y, R) {
  g.beginPath();
  for (let q = 0; q < M.NC; q++) {
    if (!M.front[M.crackF[q]]) continue;
    for (let s = 0; s < 3; s++) {
      const j = q * 9 + s * 3; rot(M.cracks[j], M.cracks[j + 1], M.cracks[j + 2], T, 0);
      const f = 1 / (1 - T[2] * 0.16), x = X + T[0] * R * f, y = Y - T[1] * R * f;
      if (s) g.lineTo(x, y); else g.moveTo(x, y);
    }
  }
}

/** the nearest inclusion to a point (css px), within lim; -1 when none */
export function stoneNear(M, x, y, lim, ok) {
  const I = M.inc; if (!I) return -1;
  let best = -1, bd = lim * lim;
  for (let i = 0; i < I.n; i++) { if (ok && !ok(i)) continue; const d = (I.sx[i] - x) ** 2 + (I.sy[i] - y) ** 2; if (d < bd) { bd = d; best = i; } }
  return best;
}
