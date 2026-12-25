/* 02 Signals (reference edit: "landscape of signals", 1.2-1.7 s: bundles of thin rainbow cables strung from slim lamp pylons down to the
 * ground and between the pylons like a circus tent, a pale balloon floating beside them, a dark contour-line terrain with glowing blobs).
 * REAL DATA (nq/dataroom.json). The map is a chart lying on the floor: left to right = time over the newest 3 sessions of 5-minute bars
 * (nq5), newest on the left (where the balloon floats), oldest on the right; front to back = price (higher prices further back).
 *  - Towers = the reference levels (levels[]: prior day high/low/close, POC, value area, overnight, IB); equal prices share one tower. A tower
 *    stands on its price, over its busiest stretch (the average time of its bars in the twelfth of the window where most of them came);
 *    its height and lamp = how many 5-minute bars came closest to that level
 *    (the busiest levels tower over the rest; the three busiest wear the big heads: rotor, ring box, barrel; the others a small dish).
 *  - Threads = every 5-minute bar, from its close on the map up to the lamp of the level its high-low range came closest to (ties: the close),
 *    braided into one rope per level per time slice of the window, so a level's ropes reach every part of the time axis where price came to it.
 *    Thread colour = the bar's time of day (Asia cyan, London green to gold, New York orange to pink); lamp colour = the level's side (warm
 *    above price = buy-side, cool below = sell-side). Brightness and the light pulses = the newest bars.
 *  - Cables between towers = each time price moved from one level's zone into the other's (one strand per move): each strand hangs lowest at
 *    the time of its move (between the two towers); old moves sag to the floor, the newest hang taut and bright.
 *  - Terrain = a flat slab: volume traded at each time and price (each bar's volume spread over its high-low range, smoothed) over the
 *    5-session volume at price (vp), drawn as fine contour lines (with a little noise so they read as a map, not as rings); level lines and the
 *    NQ-now line are drawn across it; glowing blobs = each session's POC and the biggest volume nodes; dust = the bars' volume; falling drops =
 *    the newest bars landing; the balloon = NQ now (over the newest bar, on the current price), bobbing with the last hour of 1-minute closes.
 *    Labels = the two levels nearest to price. */
export default {
  id: 'signals', kicker: 'NQ / Liquidity map', title: 'Signals', accent: 'gold',
  hud(D) {
    const M = model(D);
    if (!M || !M.lv.length) return { caption: 'waiting for data', nums: [] };
    const up = M.lv.filter((l) => l.px > M.P).length, dn = M.lv.filter((l) => l.px < M.P).length;
    const nr = M.lv.reduce((a, b) => (Math.abs(b.px - M.P) < Math.abs(a.px - M.P) ? b : a));
    const d = nr.px - M.P, ad = Math.abs(Math.round(d)), where = d >= 0 ? 'above' : 'below';
    const side = up === 0 ? `all ${dn} levels sit below NQ` : dn === 0 ? `all ${up} levels sit above NQ` : `${up} level${up === 1 ? ' sits' : 's sit'} above NQ, ${dn} below`;
    return {
      caption: M.bars.length
        ? `Each tower is a price level traders watch; each thread is a 5-minute bar tied to the level it came closest to. Now ${side}; nearest: ${nr.long}, ${ad} pts ${where}.`
        : `Now ${side}; nearest: ${nr.long}, ${ad} pts ${where}. The 5-minute threads are waiting for data.`,
      nums: [
        { v: D.H.pts(M.P), k: D.priceLive ? 'NQ live' : 'NQ last', tone: 'acc' },
        { v: `${up} / ${dn}`, k: 'above/below' },
        { v: (d > 0 ? '+' : d < 0 ? '-' : '') + ad, k: ('pts to ' + nr.tag).slice(0, 14), tone: d >= 0 ? 'up' : 'down' },
      ],
    };
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(46, ctx.w / ctx.h, 0.1, 200);
    const M = model(D) || { P: 0, Pm: 0, lv: [], bars: [], tie: [], seg: [], day: [], S: 0.01 };
    const rnd = H.rng(2026), dpr = ctx.renderer && ctx.renderer.getPixelRatio ? ctx.renderer.getPixelRatio() : 1;
    const mats = [];

    /* ---------------------------------------------------------------- the map: time (x) x price (z), height = volume */
    const XA = -4.6, XB = 4.6, TX0 = -8.8, TX1 = 8.8, TZ0 = -6.2, TZ1 = 5.0, HMAX = 0.42;
    const NX = lite ? 110 : 160, NZ = lite ? 70 : 100;
    const nb = M.bars.length, xOfI = (i) => (nb > 1 ? XB - (i / (nb - 1)) * (XB - XA) : XA);   // newest = XA (left)
    const zOf = (p) => -(p - M.Pm) * M.S;
    const gx = (x) => ((x - TX0) / (TX1 - TX0)) * (NX - 1), gz = (z) => ((z - TZ0) / (TZ1 - TZ0)) * (NZ - 1);
    const raw = new Float32Array(NX * NZ);
    M.bars.forEach((b, i) => {
      const fx = gx(xOfI(i)), ix = Math.floor(fx), wx = fx - ix;
      const a = Math.max(0, Math.floor(gz(zOf(b.h)))), c = Math.min(NZ - 1, Math.ceil(gz(zOf(b.l))));
      if (c < a || ix < 0 || ix >= NX - 1) return;
      const v = (b.v || 1) / (c - a + 1);
      for (let iz = a; iz <= c; iz++) { raw[iz * NX + ix] += v * (1 - wx); raw[iz * NX + ix + 1] += v * wx; }
    });
    const fine = blur(raw, NX, NZ, 1.1, 1.0), wide = blur(raw, NX, NZ, 5, 6);
    const mf = maxOf(fine) || 1, mw = maxOf(wide) || 1;
    /* the 5-session volume at price (vp) under it, strongest over the bars' time span */
    const vp = D.vp && Array.isArray(D.vp.vol) && D.vp.vol.length ? D.vp : null, vpMax = vp ? Math.max(1, ...vp.vol) : 1;
    const vpAt = (p) => { if (!vp) return 0; const f = (p - vp.lo) / vp.step - 0.5, i = Math.floor(f), k = f - i; const a = vp.vol[i] || 0, b = vp.vol[i + 1] || 0; return (a + (b - a) * k) / vpMax; };
    const G = new Float32Array(NX * NZ);
    let gmax = 1e-6;
    for (let ix = 0; ix < NX; ix++) {
      const x = TX0 + (ix / (NX - 1)) * (TX1 - TX0), band = 0.1 + 0.9 * H.smooth(XA - 2.5, XA + 0.5, x) * (1 - H.smooth(XB - 0.3, XB + 2.5, x));
      for (let iz = 0; iz < NZ; iz++) {
        const z = TZ0 + (iz / (NZ - 1)) * (TZ1 - TZ0), j = iz * NX + ix;
        const g = 0.6 * (fine[j] / mf) + 0.4 * (wide[j] / mw) + 0.3 * (M.S ? vpAt(M.Pm - z / M.S) : 0) * band;
        G[j] = g; if (g > gmax) gmax = g;
      }
    }
    for (let j = 0; j < G.length; j++) G[j] = HMAX * Math.pow(G[j] / gmax, 0.8);
    const hAt = (x, z) => {
      const fx = H.clamp(gx(x), 0, NX - 1.001), fz = H.clamp(gz(z), 0, NZ - 1.001), ix = Math.floor(fx), iz = Math.floor(fz), kx = fx - ix, kz = fz - iz;
      const a = G[iz * NX + ix], b = G[iz * NX + ix + 1], c = G[(iz + 1) * NX + ix], d = G[(iz + 1) * NX + ix + 1];
      return (a * (1 - kx) + b * kx) * (1 - kz) + (c * (1 - kx) + d * kx) * kz;
    };
    const anchors = M.bars.map((b, i) => { const x = xOfI(i), z = zOf(b.c); return new THREE.Vector3(x, hAt(x, z) + 0.02, z); });
    const tod = M.bars.map((b) => todColor(THREE, etHour(b.t)));

    /* towers (one per level price): on their price, at the average time of their bars; height = bars tied */
    const T = M.lv.map((l) => ({ l, n: 0, xs: 0, z: zOf(l.px), up: l.px >= M.P, bn: new Float32Array(12), bx: new Float32Array(12) }));
    M.tie.forEach((k, i) => {
      if (k < 0) return; const t = T[k], b = Math.min(11, Math.floor((i / Math.max(1, nb)) * 12));
      t.n++; t.bn[b]++; t.bx[b] += xOfI(i);
    });
    /* each tower stands over its busiest stretch: the average time of its bars in the 1/12 of the window where most of them came */
    T.forEach((t) => { let b = 0; for (let j = 1; j < 12; j++) if (t.bn[j] > t.bn[b]) b = j; if (t.bn[b]) t.xs = (t.bx[b] / t.bn[b]) * t.n; });
    const nMax = Math.max(1, ...T.map((t) => t.n));
    const ups = T.filter((t) => t.up).sort((a, b) => a.l.px - b.l.px), dns = T.filter((t) => !t.up).sort((a, b) => b.l.px - a.l.px);
    const WARM = [0x47b5ff, 0xff6a3d, 0xff7a1a, 0xff5a5a, 0xff4fa0, 0xff2e7e], COOL = [0x9dff5a, 0x3dff8f, 0x2fe0b0, 0x19c6b0, 0x38e8ff, 0x4fb8ff];
    ups.forEach((t, i) => { t.col = new THREE.Color(WARM[Math.min(i, WARM.length - 1)]); });
    dns.forEach((t, i) => { t.col = new THREE.Color(COOL[Math.min(i, COOL.length - 1)]); });
    /* the busiest two or three levels tower over the rest (steeper than linear), a level few bars came near stays a short post */
    T.forEach((t) => { t.f = t.n / nMax; t.x = t.n ? t.xs / t.n : XA - 0.4; t.h = t.n ? 1.3 + 5.6 * Math.pow(t.f, 1.15) : 0.9; });
    /* keep two towers from standing inside each other */
    const byX = T.slice().sort((a, b) => a.x - b.x);
    for (let i = 0; i < byX.length; i++) for (let j = 0; j < i; j++) {
      const a = byX[j], b = byX[i];
      if (Math.abs(a.z - b.z) < 0.45 && Math.abs(a.x - b.x) < 0.55) b.x = a.x + (b.x >= a.x ? 0.55 : -0.55);
    }
    T.forEach((t) => { t.foot = new THREE.Vector3(t.x, hAt(t.x, t.z), t.z); t.head = new THREE.Vector3(t.x, t.foot.y + t.h, t.z); });
    const rank = T.slice().sort((a, b) => b.n - a.n);

    const terrain = buildTerrain();
    scene.add(terrain.mesh);

    /* ---------------------------------------------------------------- threads + cables: one LineSegments, pulses in the shader */
    const fib = { pos: [], col: [], k: [], p: [], lc: new THREE.Color() };
    /* one rope per tower per time slice of the window: a level price kept coming back to sends ropes across the whole time axis (a tent) */
    const NBIN = lite ? 12 : 18, binOf = (i) => Math.min(NBIN - 1, Math.floor((i / Math.max(1, nb)) * NBIN));
    const ropes = new Map();
    M.tie.forEach((k, i) => {
      if (k < 0) return; const key = k * 1000 + binOf(i); let r = ropes.get(key);
      if (!r) { r = { k, c: new THREE.Vector3(), n: 0, col: new THREE.Color(0, 0, 0), rec: 0 }; ropes.set(key, r); }
      r.c.add(anchors[i]); r.n++; r.col.r += tod[i].r; r.col.g += tod[i].g; r.col.b += tod[i].b; r.rec += nb > 1 ? i / (nb - 1) : 1;
    });
    for (const r of ropes.values()) { r.c.multiplyScalar(1 / r.n); r.col.multiplyScalar(1 / r.n); r.rec /= r.n; }
    const vMax = Math.max(1, ...M.bars.map((b) => b.v || 0));
    const qa = new THREE.Vector3(), qb = new THREE.Vector3(), n1 = new THREE.Vector3(), n2 = new THREE.Vector3(), dir = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
    const cc = new THREE.Color();
    /* a hanging cable from the lamp B down to the ground point A: long ropes sag like a tent's guy lines */
    const cable = (out, B, A, u, sagK) => {
      out.lerpVectors(B, A, u); const dh = Math.max(0, B.y - A.y), L = B.distanceTo(A);
      out.y -= Math.min(sagK * L, 0.3 * dh + 0.05) * 4 * u * (1 - u); return out;
    };
    const NSEG = lite ? 12 : 18, step = lite ? 2 : 1;
    for (let i = 0; i < nb; i += step) {
      const k = M.tie[i]; if (k < 0) continue;
      const t = T[k], r = ropes.get(k * 1000 + binOf(i)), A = anchors[i], B = t.head;
      const rec = nb > 1 ? i / (nb - 1) : 1, vk = Math.pow((M.bars[i].v || 0) / vMax, 0.5);
      dir.subVectors(r.c, B).normalize(); n1.crossVectors(dir, UP); if (n1.lengthSq() < 1e-6) n1.set(1, 0, 0); n1.normalize(); n2.crossVectors(dir, n1).normalize();
      const DUP = lite || t.f < 0.25 ? 1 : 2;              // a level few bars came near gets single, dimmer strands
      for (let dd = 0; dd < DUP; dd++) {
        /* recency + volume set the light; a level few bars came near (a short tower) glows less, so the busy levels read first */
        const bright = 0.78 * (0.38 + 0.5 * Math.pow(rec, 1.5)) * (0.65 + 0.35 * vk) * (dd ? 0.6 : 1) * (0.28 + 0.72 * Math.pow(t.f, 0.7));
        const rr = 0.015 + 0.06 * rnd(), ph = rnd() * 6.283, tw = 1.2 + rnd() * 2.4, seed = rnd(), sag = 0.2 + 0.1 * rnd();
        let px = 0, py = 0, pz = 0;
        for (let s = 0; s <= NSEG; s++) {
          const kk = s / NSEG, u = 1 - kk;                   // kk: 0 at the ground, 1 at the lamp
          cable(qa, B, r.c, u, sag); cable(qb, B, A, u, sag);
          const w = H.smooth(0.68, 0.995, u), o = rr * Math.pow(Math.sin(Math.PI * u), 0.7), a = ph + tw * u, ca = Math.cos(a), sa = Math.sin(a);
          const x = qa.x + (qb.x - qa.x) * w + (n1.x * ca + n2.x * sa) * o;
          const y = qa.y + (qb.y - qa.y) * w + (n1.y * ca + n2.y * sa) * o;
          const z = qa.z + (qb.z - qa.z) * w + (n1.z * ca + n2.z * sa) * o;
          cc.copy(tod[i]).lerp(r.col, 0.45).lerp(t.col, H.smooth(0.65, 1.0, kk) * 0.45).multiplyScalar(bright * (0.8 + 0.3 * Math.pow(kk, 4)) * (0.5 + 0.5 * H.smooth(0, 0.35, kk)));
          if (s > 0) {
            fib.pos.push(px, py, pz, x, y, z); fib.k.push((s - 1) / NSEG, kk); fib.p.push(seed, rec, seed, rec);
            fib.col.push(fib.lc.r, fib.lc.g, fib.lc.b, cc.r, cc.g, cc.b);
          }
          fib.lc.copy(cc); px = x; py = y; pz = z;
        }
      }
    }
    /* cables between towers: one strand per move between the two levels' zones */
    const pairs = new Map();
    for (let i = 1; i < nb; i++) {
      const a = M.tie[i - 1], b = M.tie[i]; if (a < 0 || b < 0 || a === b) continue;
      const key = Math.min(a, b) * 100 + Math.max(a, b); let q = pairs.get(key); if (!q) { q = []; pairs.set(key, q); } q.push(i);
    }
    /* long catenaries between the lamps (the reference's tent): each strand hangs lowest at the time of its move (kept between the two
       towers); old moves sag down to the floor, the newest hang taut near the lower lamp */
    const CSEG = lite ? 16 : 30, halos = [];
    /* three strands per move while the line budget allows (~40k segments with the threads), else two */
    const kept = [...pairs.values()].reduce((a, q) => a + Math.min(q.length, lite ? 10 : 24), 0);
    const CDUP = lite ? 1 : fib.pos.length / 6 + kept * 3 * CSEG <= 39000 ? 3 : 2;
    const pMax = Math.max(1, ...[...pairs.values()].map((q) => q.length));
    for (const [key, mv] of pairs) {
      const ta = T[Math.floor(key / 100)], tb = T[key % 100], keep = mv.slice(-(lite ? 10 : 24));   // the newest moves
      const ya = ta.head.y, yb = tb.head.y, gnd = Math.max(ta.foot.y, tb.foot.y) + 0.3, top = Math.min(ya, yb) - 0.15;
      const ddx = tb.head.x - ta.head.x, ddz = tb.head.z - ta.head.z, dl = Math.hypot(ddx, ddz) || 1, sx = -ddz / dl, sz = ddx / dl;
      const cpath = (out, u, um, yl, lat) => {
        const sw = lat * Math.sin(Math.PI * u);
        out.set(ta.head.x + ddx * u + sx * sw, 0, ta.head.z + ddz * u + sz * sw);
        const k = u < um ? (um - u) / um : (u - um) / (1 - um);
        out.y = yl + ((u < um ? ya : yb) - yl) * k * k;
        return out;
      };
      const umOf = (i) => (Math.abs(ddx) > 0.8 ? H.clamp((xOfI(i) - ta.head.x) / ddx, 0.22, 0.78) : 0.5);
      let recS = 0;
      for (const i of keep) {
        const rec = nb > 1 ? i / (nb - 1) : 1, seed = rnd(), lat0 = (rnd() - 0.5) * 0.5, br = (0.7 + 0.6 * rec) * (0.85 + 0.3 * rnd());
        const um = umOf(i) + (rnd() - 0.5) * 0.06, yl = gnd + Math.max(0, top - gnd) * (0.06 + 0.7 * Math.pow(rec, 1.6)) + 0.12 * rnd();
        recS += rec;
        for (let dd = 0; dd < CDUP; dd++) {
          const lat = lat0 + dd * 0.05, y2 = yl + dd * 0.035;
          let px = 0, py = 0, pz = 0;
          for (let s = 0; s <= CSEG; s++) {
            const u = s / CSEG; cpath(qa, u, um, y2, lat);
            cc.copy(ta.col).lerp(tb.col, u).multiplyScalar(br * (dd ? 0.5 : 1));
            if (s > 0) { fib.pos.push(px, py, pz, qa.x, qa.y, qa.z); fib.k.push((s - 1) / CSEG, u); fib.p.push(seed, rec, seed, rec); fib.col.push(fib.lc.r, fib.lc.g, fib.lc.b, cc.r, cc.g, cc.b); }
            fib.lc.copy(cc); px = qa.x; py = qa.y; pz = qa.z;
          }
        }
      }
      /* one soft glow along the pair's typical strand */
      const rm = recS / Math.max(1, keep.length), um = umOf(keep[Math.floor(keep.length / 2)]);
      const yl = gnd + Math.max(0, top - gnd) * (0.06 + 0.7 * Math.pow(rm, 1.6));
      const pts = []; for (let s = 0; s <= 24; s++) pts.push(cpath(new THREE.Vector3(), s / 24, um, yl, 0));
      halos.push({ pts, ca: ta.col, cb: tb.col, w: 0.12 + 0.26 * Math.sqrt(Math.min(mv.length, 24) / Math.min(pMax, 24)), seed: rnd(), rec: rm, end: 0 });
    }
    /* each rope's glow: soft light along the braid from its foot (k = 0) to the lamp (k = 1); wider = more bars, pulses = newer bars */
    const rMax = Math.max(1, ...[...ropes.values()].map((r) => r.n));
    for (const r of ropes.values()) {
      const t = T[r.k], pts = [], dim = 0.3 + 0.7 * Math.pow(t.f, 0.7);
      for (let s = 0; s <= 20; s++) pts.push(cable(new THREE.Vector3(), t.head, r.c, 1 - s / 20, 0.25));
      halos.push({ pts, ca: r.col.clone().multiplyScalar(dim), cb: t.col.clone().multiplyScalar(dim), w: 0.08 + 0.3 * Math.sqrt(r.n / rMax), seed: rnd(), rec: r.rec, end: 1 });
    }
    let haloMat = null;
    if (halos.length) {
      let nv = 0; for (const h of halos) nv += h.pts.length * 2;
      const hp = new Float32Array(nv * 3), ht = new Float32Array(nv * 3), hs = new Float32Array(nv * 2), hc = new Float32Array(nv * 3), hq = new Float32Array(nv * 4), idx = [];
      let v = 0;
      for (const h of halos) {
        const n = h.pts.length, v0 = v;
        for (let i = 0; i < n; i++) {
          const a = h.pts[Math.max(0, i - 1)], b = h.pts[Math.min(n - 1, i + 1)], k = i / (n - 1), p = h.pts[i];
          cc.copy(h.ca).lerp(h.cb, h.end ? H.smooth(0.6, 1, k) * 0.7 : k);
          for (let sd = -1; sd <= 1; sd += 2) {
            hp[v * 3] = p.x; hp[v * 3 + 1] = p.y; hp[v * 3 + 2] = p.z; ht[v * 3] = b.x - a.x; ht[v * 3 + 1] = b.y - a.y; ht[v * 3 + 2] = b.z - a.z;
            hs[v * 2] = sd; hs[v * 2 + 1] = k; hc[v * 3] = cc.r; hc[v * 3 + 1] = cc.g; hc[v * 3 + 2] = cc.b;
            hq[v * 4] = h.w; hq[v * 4 + 1] = h.seed; hq[v * 4 + 2] = h.rec; hq[v * 4 + 3] = h.end; v++;
          }
        }
        for (let i = 0; i < n - 1; i++) { const j = v0 + i * 2; idx.push(j, j + 1, j + 2, j + 1, j + 3, j + 2); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(hp, 3)); g.setAttribute('aTan', new THREE.BufferAttribute(ht, 3));
      g.setAttribute('aS', new THREE.BufferAttribute(hs, 2)); g.setAttribute('aC', new THREE.BufferAttribute(hc, 3)); g.setAttribute('aQ', new THREE.BufferAttribute(hq, 4));
      g.setIndex(idx);
      haloMat = new THREE.ShaderMaterial({
        uniforms: { uT: { value: 0 }, uOp: { value: 0.42 } },
        /* a camera-facing strip: each vertex steps sideways, across the line of sight */
        vertexShader: `attribute vec3 aTan; attribute vec2 aS; attribute vec3 aC; attribute vec4 aQ; varying vec3 vC; varying float vK; varying float vS; varying vec3 vQ;
          void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); vec3 tv = (modelViewMatrix * vec4(aTan, 0.)).xyz;
            vec3 sd = cross(tv, mv.xyz); float L = length(sd); sd = L > 1e-6 ? sd / L : vec3(1., 0., 0.);
            mv.xyz += sd * aS.x * aQ.x * .5; vC = aC; vK = aS.y; vS = aS.x; vQ = aQ.yzw; gl_Position = projectionMatrix * mv; }`,
        fragmentShader: `uniform float uT; uniform float uOp; varying vec3 vC; varying float vK; varying float vS; varying vec3 vQ;
          void main(){
            float rev = clamp((uT - .2 - vQ.x * .45) * 1.6, 0., 1.);
            if (vK > rev + .001) discard;
            float across = exp(-vS * vS * 3.2);
            float sp = .1 + .14 * fract(vQ.x * 5.31), ph = fract(uT * sp + vQ.x * 2.9);
            float d = vK - ph; d -= floor(d + .5);
            float pulse = exp(-d * d * 70.) * (.3 + 1.4 * vQ.y * vQ.y);
            float foot = vQ.z > .5 ? smoothstep(.12, .5, vK) : 1.7;
            float sh = .85 + .15 * sin(uT * 1.9 + vQ.x * 40.);
            gl_FragColor = vec4(vC * across * foot * (.22 * sh + pulse * .8) * uOp, 1.);
          }`,
        transparent: true, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      });
      const haloMesh = new THREE.Mesh(g, haloMat); haloMesh.frustumCulled = false; haloMesh.renderOrder = 2; scene.add(haloMesh); mats.push(haloMat);
    }
    const fibMat = new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uOp: { value: 0.42 } },
      vertexShader: `attribute vec3 aC; attribute float aK; attribute vec2 aP; varying vec3 vC; varying float vK; varying vec2 vP;
        void main(){ vC = aC; vK = aK; vP = aP; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
      fragmentShader: `uniform float uT; uniform float uOp; varying vec3 vC; varying float vK; varying vec2 vP;
        void main(){
          float rev = clamp((uT - .1 - vP.x * .5) * 1.7, 0., 1.);
          if (vK > rev + .001) discard;
          float sp = .16 + .2 * fract(vP.x * 7.13), ph = fract(uT * sp + vP.x * 3.7);
          float d = vK - ph; d -= floor(d + .5);
          float pulse = exp(-d * d * 1400.) * (.1 + 2.4 * vP.y * vP.y * vP.y * vP.y);
          float tip = rev < .999 ? smoothstep(rev - .1, rev, vK) * 1.4 : 0.;
          float sh = .8 + .2 * sin(uT * 2.3 + vP.x * 61.);
          vec3 c = vC * (sh + pulse * 2.6 + tip) + vec3(.9, .9, .85) * (pulse * .35 + tip * .25) * length(vC);
          gl_FragColor = vec4(c * uOp, 1.);
        }`,
      transparent: true, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending,
    });
    mats.push(fibMat);
    if (fib.pos.length) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(fib.pos), 3));
      g.setAttribute('aC', new THREE.BufferAttribute(new Float32Array(fib.col), 3));
      g.setAttribute('aK', new THREE.BufferAttribute(new Float32Array(fib.k), 1));
      g.setAttribute('aP', new THREE.BufferAttribute(new Float32Array(fib.p), 2));
      const fibres = new THREE.LineSegments(g, fibMat); fibres.frustumCulled = false; fibres.renderOrder = 3; scene.add(fibres);
    }

    /* ---------------------------------------------------------------- pylons: slim lattice masts + small metal lamp heads */
    const lat = [];
    for (const t of T) {
      const top = t.head.y + 0.05, bot = t.foot.y - 0.05, rb = 0.05 + 0.012 * t.h, rt = 0.018, legs = 3, big = t.f >= 0.25;
      const P3 = (j, y) => { const a = (j / legs) * Math.PI * 2 + 0.4, r = rb + (rt - rb) * ((y - bot) / Math.max(0.01, top - bot)); return [t.x + Math.cos(a) * r, y, t.z + Math.sin(a) * r]; };
      for (let j = 0; j < legs; j++) lat.push(...P3(j, bot), ...P3(j, top));
      for (let y = bot, dy = big ? 0.2 : 0.34; y + dy <= top; y += dy) for (let j = 0; j < legs; j++) lat.push(...P3(j, y), ...P3((j + 1) % legs, y + dy));
    }
    if (lat.length) { const mast = H.lines(new Float32Array(lat), 0x737a82, { opacity: 0.42 }); mast.renderOrder = 2; scene.add(mast); }
    const metal = new THREE.MeshStandardMaterial({ color: 0x50555b, roughness: 0.5, metalness: 0.55 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x26292d, roughness: 0.65, metalness: 0.4 });
    const pale = new THREE.MeshStandardMaterial({ color: 0x9da2a8, roughness: 0.42, metalness: 0.45, side: THREE.DoubleSide });
    const heads = new THREE.Group(); scene.add(heads); let ringM = null;
    const part = (geo, mat, x, y, z, rx = 0, ry = 0, rz = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.rotation.set(rx, ry, rz); heads.add(m); return m; };
    /* heads from plain shapes, after the reference: the busiest level wears a lamp can with a ring-box collar, a long rotor and a mast; the
       second a box with a turning ring over it; the third a short barrel (the small cannon); the rest a small dish on a stub */
    rank.forEach((t, i) => {
      const s = i === 0 ? 1.3 : i === 1 ? 1.1 : i === 2 ? 0.95 : 0.55 + 0.35 * Math.sqrt(t.f), y0 = t.head.y + 0.07, x = t.x, z = t.z;
      if (i < 3) {
        part(new THREE.CylinderGeometry(0.13 * s, 0.13 * s, 0.34 * s, 20), metal, x, y0 + 0.17 * s, z);
        part(new THREE.ConeGeometry(0.1 * s, 0.12 * s, 16), dark, x, y0 - 0.02, z, Math.PI);
      }
      if (i === 0) {
        part(new THREE.CylinderGeometry(0.175 * s, 0.175 * s, 0.05 * s, 28), pale, x, y0 + 0.035 * s, z);        // ring-box collar
        part(new THREE.CylinderGeometry(0.05 * s, 0.13 * s, 0.07 * s, 20), dark, x, y0 + 0.375 * s, z);
        part(new THREE.BoxGeometry(2.8, 0.035, 0.11), dark, x - 0.25, y0 + 0.45 * s, z, 0, 0.25, 0);               // rotor
        part(new THREE.CylinderGeometry(0.012, 0.012, 0.5, 6), dark, x, y0 + 0.65 * s, z);
      } else if (i === 1) {
        part(new THREE.BoxGeometry(0.4 * s, 0.17 * s, 0.3 * s), dark, x, y0 + 0.43 * s, z);
        part(new THREE.CylinderGeometry(0.01, 0.01, 0.2 * s, 6), dark, x, y0 + 0.6 * s, z);
        ringM = part(new THREE.TorusGeometry(0.22, 0.018, 8, 48), pale, x, y0 + 0.92 * s, z);
      } else if (i === 2) {
        part(new THREE.CylinderGeometry(0.11 * s, 0.11 * s, 0.66 * s, 18), metal, x - 0.08 * s, y0 + 0.47 * s, z, 0, 0.35, Math.PI / 2);   // barrel
        part(new THREE.CylinderGeometry(0.08 * s, 0.08 * s, 0.05 * s, 18), pale, x - 0.42 * s, y0 + 0.47 * s, z + 0.12 * s, 0, 0.35, Math.PI / 2);
        part(new THREE.BoxGeometry(0.03, 0.18 * s, 0.22 * s), pale, x + 0.2 * s, y0 + 0.6 * s, z, 0, 0, -0.45);       // fin
      } else {
        part(new THREE.CylinderGeometry(0.018, 0.026, 0.16 * s, 6), dark, x, y0 + 0.06 * s, z);
        part(new THREE.SphereGeometry(0.17 * s, 18, 5, 0, Math.PI * 2, 0, 0.85), pale, x, y0 + 0.2 * s, z + 0.02, Math.PI + 0.75);   // dish, open to the sky
        part(new THREE.CylinderGeometry(0.008, 0.008, 0.16 * s, 4), dark, x, y0 + 0.26 * s, z + 0.07 * s, 0.75);
      }
    });

    /* glows: lamps (colour halo + white core), rope feet on the ground */
    const gl = [], gc = [], gs = [];
    const pushG = (v, col, size, k = 1) => { gl.push(v.x, v.y, v.z); gc.push(col.r * k, col.g * k, col.b * k); gs.push(size); };
    const white = new THREE.Color(0xfff6e8);
    rank.forEach((t, i) => {
      if (!t.n) return; const f = Math.pow(t.f, 0.8);              // small lamps for the levels few bars came near; white cores on the big three
      pushG(t.head, t.col, 20 + 84 * f, 0.2); pushG(t.head, t.col, 7 + 33 * f, 0.85);
      if (i < 3) pushG(t.head, white, 5 + 10 * f, 1);
    });
    for (const r of ropes.values()) { if (r.n < 3) continue; const f = Math.min(1, r.n / 40); pushG(r.c, r.col, 5 + 12 * f, 0.5 + 0.35 * f); }
    let glows = null;
    if (gl.length) {
      glows = H.points(new Float32Array(gl), new Float32Array(gc), new Float32Array(gs), { opacity: 0.9, sizeAtten: true });
      glows.material.uniforms.uTex.value = H.glowTex(); glows.material.uniforms.uPx.value = dpr; glows.material.uniforms.uSize.value = 0.055; glows.renderOrder = 4; scene.add(glows);
    }

    /* dust on the map = the bars' volume (each bar sheds specks over its high-low range) */
    const per = lite ? 6 : 11, dpos = [], dcol = [], dsz = [];
    M.bars.forEach((b, i) => {
      const x0 = xOfI(i), m = Math.max(1, Math.round(per * (0.4 + 1.2 * Math.pow((b.v || 0) / vMax, 0.6))));
      for (let j = 0; j < m; j++) {
        const z = zOf(b.l + (b.h - b.l) * rnd()) + (rnd() - 0.5) * 0.25, x = x0 + (rnd() - 0.5) * 0.12;
        dpos.push(x, hAt(x, z) + 0.012, z); const w = 0.3 + 0.35 * rnd(), c = tod[i];
        dcol.push(w * (0.75 + 0.25 * c.r), w * (0.75 + 0.25 * c.g), w * (0.75 + 0.25 * c.b)); dsz.push(1 + rnd() * 1.3);
      }
    });
    if (dpos.length) { const dust = H.points(new Float32Array(dpos), new Float32Array(dcol), new Float32Array(dsz), { opacity: 0.7 }); dust.material.uniforms.uPx.value = dpr; dust.renderOrder = 1; scene.add(dust); }

    /* drops: the newest bars falling onto the map (a glowing head + a short tail) */
    const ND = Math.min(lite ? 8 : 14, nb);
    let drops = null, tails = null;
    if (ND) {
      const dd = new Float32Array(ND * 4), dc = new Float32Array(ND * 3), td = new Float32Array(ND * 8), te = new Float32Array(ND * 2), tc = new Float32Array(ND * 6);
      for (let j = 0; j < ND; j++) {
        const i = Math.max(0, nb - 1 - j * 3), a = anchors[i], c = tod[i], ph = (j * 0.618) % 1;
        dd.set([a.x, a.y, a.z, ph], j * 4); dc.set([c.r, c.g, c.b], j * 3);
        td.set([a.x, a.y, a.z, ph, a.x, a.y, a.z, ph], j * 8); te.set([0, 1], j * 2); tc.set([c.r, c.g, c.b, c.r, c.g, c.b], j * 6);
      }
      const dropMat = new THREE.ShaderMaterial({
        uniforms: { uT: { value: 0 }, uPx: { value: dpr }, uTex: { value: H.glowTex() } },
        vertexShader: `attribute vec4 aD; attribute vec3 aC; uniform float uT; uniform float uPx; varying vec3 vC; varying float vA;
          void main(){ float ph = fract(uT * .22 + aD.w); float y = aD.y + (1. - ph) * (1. - ph) * 3.4;
            vec4 mv = modelViewMatrix * vec4(aD.x, y, aD.z, 1.); gl_Position = projectionMatrix * mv;
            float land = smoothstep(.9, 1., ph) * (1. - smoothstep(.985, 1., ph));
            vA = smoothstep(0., .2, ph) * (1. - smoothstep(.97, 1., ph)) + land * 1.4;
            vC = aC; gl_PointSize = (10. + 34. * land) * uPx * 14. / max(1., -mv.z); }`,
        fragmentShader: `uniform sampler2D uTex; varying vec3 vC; varying float vA;
          void main(){ float a = texture2D(uTex, gl_PointCoord).a * vA; gl_FragColor = vec4((vC * .8 + .45) * a, a); }`,
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      });
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(ND * 3), 3));
      g.setAttribute('aD', new THREE.BufferAttribute(dd, 4)); g.setAttribute('aC', new THREE.BufferAttribute(dc, 3));
      drops = new THREE.Points(g, dropMat); drops.frustumCulled = false; drops.renderOrder = 5; scene.add(drops); mats.push(dropMat); H._px.add(dropMat);
      const tailMat = new THREE.ShaderMaterial({
        uniforms: { uT: { value: 0 } },
        vertexShader: `attribute vec4 aD; attribute float aE; attribute vec3 aC; uniform float uT; varying vec3 vC; varying float vA;
          void main(){ float ph = fract(uT * .22 + aD.w); float y = aD.y + (1. - ph) * (1. - ph) * 3.4 + aE * (.2 + .8 * ph);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(aD.x, y, aD.z, 1.);
            vA = (1. - aE) * smoothstep(0., .25, ph) * (1. - smoothstep(.95, 1., ph)); vC = aC; }`,
        fragmentShader: `varying vec3 vC; varying float vA; void main(){ gl_FragColor = vec4((vC * .8 + .2) * vA, 1.); }`,
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      });
      const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.BufferAttribute(new Float32Array(ND * 6), 3));
      g2.setAttribute('aD', new THREE.BufferAttribute(td, 4)); g2.setAttribute('aE', new THREE.BufferAttribute(te, 1)); g2.setAttribute('aC', new THREE.BufferAttribute(tc, 3));
      tails = new THREE.LineSegments(g2, tailMat); tails.frustumCulled = false; tails.renderOrder = 5; scene.add(tails); mats.push(tailMat);
    }

    /* the balloon = NQ now: over the newest bar on the current price, bobbing with the last hour of 1-minute closes */
    const nowX = nb ? XA : 0, nowZ = zOf(M.P), now = new THREE.Vector3(nowX, hAt(nowX, nowZ), nowZ);
    const bal = new THREE.Group(); scene.add(bal);
    const ballMat = new THREE.MeshStandardMaterial({ color: 0x8e8f8d, roughness: 0.96, metalness: 0 });
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.55, 40, 28), ballMat); ball.scale.set(1, 1.14, 1); bal.add(ball);
    const knot = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.1, 10), ballMat); knot.rotation.x = Math.PI; knot.position.y = -0.66; bal.add(knot);
    const strPos = new Float32Array(6), str = H.lines(strPos, 0x8a8a8a, { opacity: 0.6 }); scene.add(str);
    const BAL0 = new THREE.Vector3(now.x + 0.85, now.y + 4.4, now.z + 0.6);
    const m1 = (D.nq1 || []).slice(-60).map((b) => b.c).filter((x) => isFinite(x));
    const m1lo = m1.length ? Math.min(...m1) : 0, m1hi = m1.length ? Math.max(...m1) : 1;
    const bob = (t) => { if (m1.length < 2) return 0; const f = (t * 2) % (m1.length - 1), i = Math.floor(f), k = f - i; const c = m1[i] + (m1[i + 1] - m1[i]) * k; return ((c - m1lo) / Math.max(1, m1hi - m1lo) - 0.5) * 0.45; };

    /* light (only the balloon and the metal heads take it) */
    scene.add(new THREE.HemisphereLight(0xdfe7ef, 0x0b0b0b, 0.6));
    const sun = new THREE.DirectionalLight(0xffffff, 1.25); sun.position.set(-6, 9, 7); scene.add(sun);
    const rim = new THREE.DirectionalLight(0xffd2a8, 0.5); rim.position.set(5, 3, -6); scene.add(rim);

    /* camera: looks along the price axis at the tower cluster, drifting slowly */
    const tgt = new THREE.Vector3();
    const wsum = T.reduce((a, t) => a + t.n + 1, 0) || 1;
    const tallest = Math.max(3, ...T.map((t) => t.head.y));
    tgt.set(H.clamp(T.reduce((a, t) => a + t.x * (t.n + 1), 0) / wsum * 0.25, -0.8, 0.8), tallest * 0.46, H.clamp(T.reduce((a, t) => a + t.z * (t.n + 1), 0) / wsum, -2.5, 2.5));
    let R0 = 16;
    const fovT = Math.tan((camera.fov * Math.PI) / 360);

    /* labels: the nearest level above and below price, then the next nearest; side and length chosen once (at first show) so each box
       fits the screen, stays off the HUD and clear of the others */
    const near = T.slice().sort((a, b) => Math.abs(a.l.px - M.P) - Math.abs(b.l.px - M.P));
    const pick = [near.find((t) => t.l.px > M.P), near.find((t) => t.l.px < M.P)].filter(Boolean);
    for (const t of near) if (pick.length < 3 && !pick.includes(t)) pick.push(t);
    const L = pick.map((t) => {
      const d = t.l.px - M.P, tail = ` ${H.pts(t.l.px)} · ${d >= 0 ? '+' : '-'}${Math.abs(Math.round(d))} pts`;
      const h = ctx.label(t.l.name + tail, {}); h.v.set(t.head.x, t.head.y + 0.22, t.head.z); h.show(false);
      return { h, t, full: t.l.name + tail, short: t.l.tag + tail, ok: false };
    });
    let VW = ctx.w, VH = ctx.h, placed = false;
    const pv = new THREE.Vector3();
    function placeLabels() {
      placed = true; camera.updateMatrixWorld(); const boxes = [], obst = [];
      for (const t of rank.slice(0, 3)) {
        pv.set(t.x, t.head.y + 0.45, t.z).project(camera); const x = ((pv.x + 1) / 2) * VW, y = ((1 - pv.y) / 2) * VH;
        obst.push({ t, x0: x - 18, x1: x + 18, y0: y - 34, y1: y + 18 });
      }
      const hit = (b, o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0;
      for (let li = 0; li < L.length; li++) {
        const l = L[li]; l.ok = false;
        if (li > 1 && VW < 600) continue;               // a phone shows the nearest level above and below only
        pv.copy(l.h.v).project(camera);
        const px = ((pv.x + 1) / 2) * VW, py = ((1 - pv.y) / 2) * VH;
        if (pv.z > 1 || py < 40 || py > VH * 0.6) continue;
        let done = false;
        for (const avoid of [true, false]) for (const txt of [l.full, l.short]) {
          if (done) break;
          const bw = 16 + txt.length * 7.3, sides = px > VW / 2 ? ['left', 'right'] : ['right', 'left'];
          for (const sd of sides) {
            const x0 = sd === 'right' ? px + 10 : px - 10 - bw, b = { x0, x1: x0 + bw, y0: py - 24, y1: py };
            if (b.x0 < 4 || b.x1 > VW - 4 || boxes.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 + 4 && b.y1 > o.y0 - 4)) continue;
            if (avoid && obst.some((o) => o.t !== l.t && hit(b, o))) continue;
            l.h.text(txt); l.h.el.classList.toggle('is-left', sd === 'left'); boxes.push(b); l.ok = done = true; break;
          }
          if (done) break;
        }
      }
    }

    return {
      scene, camera, bloom: { strength: 0.62, radius: 0.55, threshold: 0.3 },
      resize(w, h) {
        const asp = w / Math.max(1, h); VW = w; VH = h; placed = false;
        R0 = Math.max(4.9 / (fovT * asp), 6.6 / fovT);
        /* lens shift: keep the towers clear of the HUD (bottom on a phone, bottom-left on a desktop) */
        camera.setViewOffset(w, h, asp > 1.2 ? -Math.round(w * 0.13) : 0, Math.round(h * (asp < 0.8 ? 0.15 : asp < 1.2 ? 0.11 : 0.1)), w, h);
      },
      update(t) {
        const az = -0.06 + 0.13 * Math.sin(t * 0.15 - 0.6), el = 0.41 + 0.03 * Math.sin(t * 0.11 + 0.8), R = R0 * (1.05 - 0.07 * H.easeInOut(Math.min(1, t / 9)));
        camera.position.set(tgt.x + R * Math.sin(az) * Math.cos(el), tgt.y + R * Math.sin(el), tgt.z + R * Math.cos(az) * Math.cos(el));
        camera.lookAt(tgt);
        fibMat.uniforms.uT.value = t;
        if (haloMat) haloMat.uniforms.uT.value = t;
        terrain.mat.uniforms.uT.value = t;
        if (drops) { drops.material.uniforms.uT.value = t; tails.material.uniforms.uT.value = t; }
        if (glows) glows.material.uniforms.uOpacity.value = (0.78 + 0.12 * Math.sin(t * 2.4)) * H.smooth(0.1, 0.9, t);
        if (ringM) ringM.rotation.y = t * 0.6;
        bal.position.set(BAL0.x + 0.06 * Math.sin(t * 0.5), BAL0.y + bob(t) + 0.05 * Math.sin(t * 0.9), BAL0.z);
        bal.rotation.z = 0.05 * Math.sin(t * 0.7);
        strPos[0] = bal.position.x; strPos[1] = bal.position.y - 0.7; strPos[2] = bal.position.z;
        strPos[3] = now.x; strPos[4] = now.y; strPos[5] = now.z;
        str.geometry.attributes.position.needsUpdate = true;
        if (t > 1.0 && !placed) placeLabels();
        for (let i = 0; i < L.length; i++) L[i].h.show(t > 1.0 && L[i].ok);
      },
      dispose() { for (const m of mats) H._px.delete(m); },
    };

    /* ---------------------------------------------------------------- terrain mesh with contour lines + glowing nodes */
    function buildTerrain() {
      const geo = new THREE.PlaneGeometry(TX1 - TX0, TZ1 - TZ0, NX - 1, NZ - 1);
      geo.rotateX(-Math.PI / 2); geo.translate((TX0 + TX1) / 2, 0, (TZ0 + TZ1) / 2);
      const p = geo.attributes.position;
      for (let iz = 0; iz < NZ; iz++) for (let ix = 0; ix < NX; ix++) p.setY(iz * NX + ix, G[iz * NX + ix]);
      geo.computeVertexNormals();
      /* glowing nodes: each session's POC + the biggest local volume peaks */
      const blobs = [], sess = new Map();
      M.bars.forEach((b, i) => { const d = M.day[i]; let s = sess.get(d); if (!s) { s = { x: 0, n: 0 }; sess.set(d, s); } s.x += xOfI(i); s.n++; });
      const SS = (D.sessions || []).filter((s) => sess.has(s.d) && isFinite(+s.poc));
      SS.forEach((s, j) => {
        const x = sess.get(s.d).x / sess.get(s.d).n, z = zOf(+s.poc);
        if (z > TZ0 + 1 && z < TZ1 - 1) blobs.push({ x, z, r: 0.6, a: 1, c: new THREE.Color([0x47b5ff, 0xff6a3d, 0xff4fa0, 0xff5a5a][Math.min(3, SS.length - 1 - j)]) });
      });
      const peaks = [];
      for (let iz = 2; iz < NZ - 2; iz++) for (let ix = 2; ix < NX - 2; ix++) {
        const j = iz * NX + ix, v = G[j]; if (v < 0.3 * HMAX) continue;
        let mx = true; for (let dz = -2; dz <= 2 && mx; dz++) for (let dx = -2; dx <= 2; dx++) if ((dx || dz) && G[j + dz * NX + dx] > v) { mx = false; break; }
        if (mx) peaks.push({ x: TX0 + (ix / (NX - 1)) * (TX1 - TX0), z: TZ0 + (iz / (NZ - 1)) * (TZ1 - TZ0), v });
      }
      peaks.sort((a, b) => b.v - a.v);
      for (const pk of peaks) {
        if (blobs.length >= 8) break;
        if (blobs.some((b) => Math.hypot(b.x - pk.x, b.z - pk.z) < 1.2)) continue;
        const ib = H.clamp(Math.round(((XB - pk.x) / (XB - XA)) * (nb - 1)), 0, Math.max(0, nb - 1));
        blobs.push({ x: pk.x, z: pk.z, r: 0.45, a: 0.8, c: tod[ib] ? tod[ib].clone() : new THREE.Color(0xff6a3d) });
      }
      const uB = [], uBC = [], uLz = [], uLc = [];
      for (let j = 0; j < 8; j++) { const b = blobs[j]; uB.push(b ? new THREE.Vector4(b.x, b.z, b.r, b.a) : new THREE.Vector4(0, 0, 1, 0)); uBC.push(b ? b.c : new THREE.Color(0)); }
      for (let j = 0; j < 10; j++) { const t = T[j]; uLz.push(t ? t.z : 99); uLc.push(t ? t.col.clone() : new THREE.Color(0)); }
      const mat = new THREE.ShaderMaterial({
        uniforms: { uT: { value: 0 }, uB: { value: uB }, uBC: { value: uBC }, uLz: { value: uLz }, uLc: { value: uLc }, uNow: { value: zOf(M.P) },
          uBox: { value: new THREE.Vector4(TX0, TX1, TZ0, TZ1) }, uH: { value: HMAX }, uX: { value: new THREE.Vector2(XA, XB) } },
        vertexShader: `varying vec3 vW; varying vec3 vN; void main(){ vW = position; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
        fragmentShader: `uniform float uT; uniform vec4 uB[8]; uniform vec3 uBC[8]; uniform float uLz[10]; uniform vec3 uLc[10]; uniform float uNow;
          uniform vec4 uBox; uniform float uH; uniform vec2 uX; varying vec3 vW; varying vec3 vN;
          float band(float v, float w){ float f = abs(fract(v - .5) - .5); return 1. - smoothstep(0., w, f); }
          float hs(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
          float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
            return mix(mix(hs(i), hs(i + vec2(1., 0.)), f.x), mix(hs(i + vec2(0., 1.)), hs(i + vec2(1., 1.)), f.x), f.y); }
          void main(){
            float h = vW.y / uH;
            /* fine contour lines of the volume, wiggled by a little noise and laid along the time axis, so the slab reads as a dense map */
            float nz = vn(vW.xz * vec2(1.2, 2.3)) * .6 + vn(vW.xz * vec2(3.3, 5.4) + 4.7) * .27 + vn(vW.xz * vec2(8.6, 11.) + 1.3) * .13;
            float f = h * 21. + nz * 3.8 + vW.z * 1.05 + .15, fw = max(fwidth(f), 1e-4);
            float aa = 1. - smoothstep(.35, .85, fw);
            float line = band(f, fw * .95) * aa, major = band(f / 5., fw * .2) * aa;
            float ex = smoothstep(uBox.x, uBox.x + 3.4, vW.x) * (1. - smoothstep(uBox.y - 3.4, uBox.y, vW.x));
            float ez = smoothstep(uBox.z, uBox.z + 2.6, vW.z) * (1. - smoothstep(uBox.w - 1.6, uBox.w, vW.z));
            float edge = ex * ez;
            vec3 glow = vec3(0.);
            for (int i = 0; i < 8; i++) { vec2 d = (vW.xz - uB[i].xy) / uB[i].z; glow += uBC[i] * exp(-dot(d, d) * 1.5) * uB[i].w * (.8 + .2 * sin(uT * 1.7 + float(i) * 1.9)); }
            float span = smoothstep(uX.x - 1.5, uX.x, vW.x) * (1. - smoothstep(uX.y + .6, uX.y + 2.5, vW.x));
            float fz = fwidth(vW.z) * 1.4;
            vec3 lane = vec3(0.);
            for (int i = 0; i < 10; i++) lane += uLc[i] * (1. - smoothstep(0., fz, abs(vW.z - uLz[i])));
            float nowL = (1. - smoothstep(0., fz * 1.2, abs(vW.z - uNow))) * (1. - smoothstep(uX.x - .5, uX.y, vW.x));
            float lit = .55 + .45 * clamp(dot(normalize(vN), normalize(vec3(-.4, .8, .5))), 0., 1.);
            vec3 base = vec3(.016, .019, .022) * lit + vec3(.045, .05, .055) * h;
            float lw = (.2 + .5 * h) * (1. + major * .5);
            vec3 col = base + glow * .3 + line * (vec3(.6, .62, .64) * lw + glow * 1.5);
            col += lane * .16 * span + vec3(.85) * nowL * .3;
            gl_FragColor = vec4(col * edge, 1.);
          }`,
        extensions: { derivatives: true },
      });
      const mesh = new THREE.Mesh(geo, mat); mesh.renderOrder = 0;
      return { mesh, mat };
    }
  },
};

/* ---------------------------------------------------------------- data model (shared by hud and build) */
const NAMES = { pdh: 'Prior day high', pdl: 'Prior day low', pdc: 'Prior day close', poc: 'Prior day POC', vah: 'Value area high', val: 'Value area low',
  onh: 'Overnight high', onl: 'Overnight low', ibh: 'IB high', ibl: 'IB low' };
const TAGS = { pdh: 'PDH', pdl: 'PDL', pdc: 'PDC', poc: 'POC', vah: 'VAH', val: 'VAL', onh: 'ONH', onl: 'ONL', ibh: 'IBH', ibl: 'IBL' };
const ORDER = ['pdh', 'pdl', 'onh', 'onl', 'poc', 'vah', 'val', 'ibh', 'ibl', 'pdc'];
function model(D) {
  const n5 = (D.nq5 || []).filter((b) => b && [b.t, b.h, b.l, b.c].every((x) => isFinite(x)));
  let P = D.price != null && isFinite(D.price) ? +D.price : n5.length ? n5[n5.length - 1].c : null;
  const raw = (D.levels || []).filter((l) => l && isFinite(+l.px) && +l.px > 0);
  if (P == null && raw.length) P = raw.reduce((a, l) => a + +l.px, 0) / raw.length;
  if (P == null) return null;
  const lv = [];
  for (const l of raw.slice().sort((a, b) => ORDER.indexOf(a.k) - ORDER.indexOf(b.k))) {
    const px = +l.px, m = lv.find((x) => Math.abs(x.px - px) < 0.5);
    const nm = l.label || NAMES[l.k] || String(l.k), tg = TAGS[l.k] || String(l.k).toUpperCase().slice(0, 4);
    if (m) { m.names.push(nm); m.tags.push(tg); } else lv.push({ px, names: [nm], tags: [tg] });
  }
  lv.sort((a, b) => a.px - b.px);
  for (const l of lv) {
    l.name = l.names.length > 1 ? l.tags.join(' = ') : l.names[0];
    l.long = l.names.length > 1 ? l.names[0] + ' (= ' + l.names.slice(1).join(', ').toLowerCase() + ')' : l.names[0];
    l.tag = l.tags[0];
  }
  /* each bar -> the level its high-low range came closest to (inside the range = 0; ties -> nearest to the close) */
  const tie = n5.map((b) => {
    let best = -1, bd = Infinity, bc = Infinity;
    lv.forEach((l, k) => { const d = b.l <= l.px && l.px <= b.h ? 0 : Math.min(Math.abs(b.h - l.px), Math.abs(b.l - l.px)), c = Math.abs(b.c - l.px); if (d < bd || (d === bd && c < bc)) { best = k; bd = d; bc = c; } });
    return best;
  });
  /* session blocks (Asia 18:00-03:00 ET, London 03:00-09:30, New York 09:30-17:00) and the session date of each bar */
  const seg = [], day = []; let sid = 0, prevS = -1, prevT = -1;
  n5.forEach((b) => {
    const h = etHour(b.t), s = h >= 18 || h < 3 ? 0 : h < 9.5 ? 1 : 2;
    if (prevT >= 0 && (s !== prevS || b.t - prevT > 3600)) sid++;
    seg.push(sid); prevS = s; prevT = b.t; day.push(etDate(b.t + 6 * 3600));
  });
  /* price -> depth: the bars, the levels and NQ now fill about 7 world units */
  let lo = P, hi = P;
  for (const l of lv) { lo = Math.min(lo, l.px); hi = Math.max(hi, l.px); }
  for (const b of n5) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); }
  return { P, Pm: (lo + hi) / 2, lv, bars: n5, tie, seg, day, S: 7 / Math.max(80, hi - lo) };
}

/* ET clock without Date: US daylight time from the 2nd Sunday of March 07:00 UTC to the 1st Sunday of November 06:00 UTC */
function dfc(y, m, d) { y -= m <= 2 ? 1 : 0; const era = Math.floor(y / 400), yoe = y - era * 400, doy = Math.floor((153 * (m + (m > 2 ? -3 : 9)) + 2) / 5) + d - 1;
  return era * 146097 + yoe * 365 + Math.floor(yoe / 4) - Math.floor(yoe / 100) + doy - 719468; }
function civil(z) { z += 719468; const era = Math.floor(z / 146097), doe = z - era * 146097, yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
  const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100)), mp = Math.floor((5 * doy + 2) / 153), d = doy - Math.floor((153 * mp + 2) / 5) + 1, m = mp < 10 ? mp + 3 : mp - 9;
  return { y: yoe + era * 400 + (m <= 2 ? 1 : 0), m, d }; }
function etOff(t) {
  const y = civil(Math.floor(t / 86400)).y, wd = (n) => (((n + 4) % 7) + 7) % 7, mar = dfc(y, 3, 1), nov = dfc(y, 11, 1);
  const on = (mar + ((7 - wd(mar)) % 7) + 7) * 86400 + 7 * 3600, off = (nov + ((7 - wd(nov)) % 7)) * 86400 + 6 * 3600;
  return t >= on && t < off ? 4 : 5;
}
function etHour(t) { const s = t - etOff(t) * 3600; return ((((s % 86400) + 86400) % 86400) / 3600); }
function etDate(t) { const c = civil(Math.floor((t - etOff(t) * 3600) / 86400)); return `${c.y}-${String(c.m).padStart(2, '0')}-${String(c.d).padStart(2, '0')}`; }

/* time of day -> colour: Asia cyan (18:00) -> London green (03:00) -> lime before the bell -> the New York open (09:30) steps to orange ->
   pink (17:00). No violet; no gold (owner 12-19 "nothing is that gold stuff": the ramp skips hue 34-70, the open is a clean step). */
function todColor(THREE, h) {
  const s = (h - 18 + 24) % 24; let hue;
  if (s < 9) hue = 190 - (s / 9) * 68; else if (s < 15.5) hue = 122 - ((s - 9) / 6.5) * 46; else hue = 18 - ((s - 15.5) / 7.5) * 50;
  return new THREE.Color().setHSL((((hue % 360) + 360) % 360) / 360, 0.95, 0.58);
}

/* separable gaussian blur of an NX x NZ grid */
function blur(src, NX, NZ, sx, sz) {
  const kern = (s) => { const r = Math.max(1, Math.ceil(s * 2.5)), k = []; let t = 0; for (let i = -r; i <= r; i++) { const v = Math.exp(-(i * i) / (2 * s * s)); k.push(v); t += v; } return { r, k: k.map((v) => v / t) }; };
  const kx = kern(sx), kz = kern(sz), tmp = new Float32Array(src.length), out = new Float32Array(src.length);
  for (let z = 0; z < NZ; z++) for (let x = 0; x < NX; x++) { let a = 0; for (let i = -kx.r; i <= kx.r; i++) { const xx = x + i; if (xx >= 0 && xx < NX) a += src[z * NX + xx] * kx.k[i + kx.r]; } tmp[z * NX + x] = a; }
  for (let z = 0; z < NZ; z++) for (let x = 0; x < NX; x++) { let a = 0; for (let i = -kz.r; i <= kz.r; i++) { const zz = z + i; if (zz >= 0 && zz < NZ) a += tmp[zz * NX + x] * kz.k[i + kz.r]; } out[z * NX + x] = a; }
  return out;
}
function maxOf(a) { let m = 0; for (let i = 0; i < a.length; i++) if (a[i] > m) m = a[i]; return m; }
