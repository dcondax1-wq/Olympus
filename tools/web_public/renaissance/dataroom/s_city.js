/* 09 Session city (reference edit, 6.1-6.7 s: "CITY" - dozens of grey-white point-cloud towers stacked deep on a dark ground, dense at
 * the base and sparse at the top, seen from a low angle while the camera slowly flies in; small rotating point-cloud objects in framed
 * panels in the upper corners, a tab row, a typed log, faint HUD lines).
 * REAL DATA (nq/dataroom.json: sessions = the last 20 NQ sessions, nq5 = the newest 3 sessions of 5-minute bars, ref_day):
 * one city block per session on a calendar grid (rows = weeks, the newest week in front; columns = Monday..Friday). Each block holds five
 * towers built from that session's own fields, all on one height scale (one floor = 50 points):
 *   full day = high - low, New York hours = rth_h - rth_l, overnight = on_h - on_l, first hour = ib_h - ib_l, value area = vah - val.
 * Footprint area = the contracts traded in that span where the file has them: full day v, New York hours rth_v, outside New York hours
 * v - rth_v, value area 70% of the profile's volume (its definition); the first hour has no volume in the file: a fixed thin needle.
 * A tower's dots sit where the day traded: floors inside the value area hold 70% of the day's dots, the POC floor doubled, floors traded
 * only overnight sparser; every facade thins a little with height (a scan's falloff), so the city is dense at the base like the clip.
 * Older days are dimmer, the newest complete day (ref_day) is the brightest and labelled; the session still in progress is open-topped
 * scaffolding with a scan at its top, its New York hours / first hour lots dashed (not traded yet). Empty lots = weekdays outside the 20.
 * Panels: 01 = the newest 3 sessions' 5-minute volume by time x price (a terrain), 02 = this city as a height field; the log = the newest
 * sessions' range and volume; tabs = the weeks. Nothing is typed in: no sessions = "waiting for data".
 * Motion: the blocks rise oldest to newest (a scan band at the build front), then a slow, low fly-in with a drift, a scan plane sweeping up.
 */
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const md = (s) => { const m = /(\d{4})-(\d{2})-(\d{2})/.exec(String(s || '')); return m ? `${MON[+m[2] - 1]} ${+m[3]}` : ''; };
const FLOOR = 50;          // points per floor
const fin = (x) => typeof x === 'number' && Number.isFinite(x);
const mil = (v) => (v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : v >= 1e3 ? (v / 1e3).toFixed(0) + 'K' : String(Math.round(v)));
/* the five towers of a block: price span (the session's own fields) and slot in the 1 x 1 lot (x, z; +z faces the camera): the tall ones
 * (full day, New York hours) at the back, the short ones (overnight, first hour, value area) in front, so the block steps up away from you */
const KINDS = [
  { k: 'full', lo: 'l', hi: 'h', slot: [-0.21, -0.2] },
  { k: 'rth', lo: 'rth_l', hi: 'rth_h', slot: [0.235, -0.215] },
  { k: 'on', lo: 'on_l', hi: 'on_h', slot: [-0.29, 0.27] },
  { k: 'ib', lo: 'ib_l', hi: 'ib_h', slot: [-0.05, 0.27] },
  { k: 'va', lo: 'val', hi: 'vah', slot: [0.25, 0.235] },
];
/** contracts traded in that span (null = not in the file): outside New York hours = v - rth_v (all of it before the open); value area = 70% */
const volOf = (k, s) => (k === 'full' ? s.v : k === 'rth' ? s.rth_v : k === 'on' ? (fin(s.rth_v) ? s.v - s.rth_v : s.v)
  : k === 'va' ? 0.7 * (fin(s.rth_v) ? s.rth_v : s.v) : null);

export default {
  id: 'city', kicker: 'NQ / The last 20 sessions', title: 'Session city', accent: 'white', reelAt: 0.75,
  hud(D) {
    const m = model(D), H = D.H;
    if (!m) return { caption: 'waiting for data: the session file is not loaded yet.', nums: [] };
    const n = m.done.length || m.list.length;
    return {
      caption: `Each block is one day: towers as tall as its full day, New York hours, overnight, first hour and value area. ` +
        `${n} days averaged ${H.int(m.avg)} points; the biggest, ${md(m.big.d)}, moved ${H.int(m.big.range)}${m.big.part ? ' so far' : ''}.`,
      nums: [
        { v: H.int(m.avg), k: 'avg day pts', tone: '' },
        { v: H.int(m.big.range), k: `${md(m.big.d)} biggest`, tone: 'acc' },
        { v: H.int(m.newest.range), k: `${md(m.newest.d)} range`, tone: '' },
      ],
    };
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const m = model(D);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(44, ctx.w / ctx.h, 0.1, 140);
    scene.add(camera);
    const rnd = H.rng(1209), texs = [];
    const PITCH = 1, HMAX = 4.6, KW = 0.21, IBW = 0.07, FALL = 0.5;

    /* ---------------------------------------------------------------- the blocks: five towers per session (one Points draw for the city) */
    const towers = [], ghosts = [];
    let kH = 0, nW = 0;
    const lastI = m ? Math.max(1, m.list.length - 1) : 1;
    if (m) {
      kH = HMAX / Math.max(1, m.maxR); nW = m.weeks.length;
      for (const x of m.list) {
        const s = x.s, lx = (x.wd - 2) * PITCH, lz = (x.r - (nW - 1) / 2) * PITCH;
        KINDS.forEach((K, ki) => {
          const lo = s[K.lo], hi = s[K.hi], cx = lx + K.slot[0], cz = lz + K.slot[1];
          if (!(fin(lo) && fin(hi) && hi > lo)) { if (x.part) ghosts.push({ cx, cz }); return; }
          const vol = volOf(K.k, s), a = fin(vol) && vol > 0 ? KW * Math.sqrt(Math.max(0.02, vol / m.maxV)) : IBW;
          towers.push({ x, K, lo, hi, cx, cz, a, h: Math.max(0.04, (hi - lo) * kH), del: 0.05 + (x.i / lastI) * 0.55 + ki * 0.04 });
        });
      }
    }
    const NT = m ? (lite ? 32000 : 66000) : 0, NG = lite ? 3000 : 5500, N = NT + NG;
    const pos = new Float32Array(N * 3), aA = new Float32Array(N * 4), aB = new Float32Array(N * 2);
    let n = 0;
    const put = (x, y, z, del, y01, br, sz, fl) => {
      if (n >= N) return;
      const i3 = n * 3, i4 = n * 4, i2 = n * 2;
      pos[i3] = x; pos[i3 + 1] = y; pos[i3 + 2] = z; aA[i4] = del; aA[i4 + 1] = y01; aA[i4 + 2] = br; aA[i4 + 3] = rnd();
      aB[i2] = sz; aB[i2 + 1] = fl; n++;
    };
    const expo = () => -Math.log(1 - rnd() * 0.985);
    const dashSq = (cx, cz, a, y, br, del) => {
      for (let p = 0; p < 8 * a; p += 0.03) {
        if (((p / 0.09) | 0) % 2) continue;
        const sd = (p / (2 * a)) | 0, u = (p - sd * 2 * a) - a;
        const px = sd === 0 ? u : sd === 1 ? a : sd === 2 ? -u : -a, pz = sd === 0 ? -a : sd === 1 ? u : sd === 2 ? a : -u;
        put(cx + px, y, cz + pz, del, 0, br, 1.3, 0);
      }
    };
    if (m) {
      /* dots per tower follow its visible area (two lit faces + roof + a foot of haze) */
      const areas = towers.map((T) => 2 * T.a * T.h * 1.6 + 4 * T.a * T.a * 0.8 + 0.015), sumA = areas.reduce((a, b) => a + b, 0);
      const fs = FLOOR * kH, prof = new Map();
      for (const x of m.list) {     // the session's profile: 70% of its volume inside the value area, the rest over the rest of the range
        const s = x.s, hasVA = fin(s.vah) && fin(s.val) && s.vah > s.val, rth = fin(s.rth_h) && fin(s.rth_l) && s.rth_h > s.rth_l;
        const fVA = hasVA ? Math.max(1, (Math.min(s.vah, s.h) - Math.max(s.val, s.l)) / FLOOR) : 1, fOut = Math.max(1, x.range / FLOOR - fVA);
        prof.set(x, { hasVA, rth, dVA: 0.7 / fVA, dOut: 0.3 / fOut });
      }
      towers.forEach((T, ti) => {
        const x = T.x, s = x.s, P = prof.get(x), span = T.hi - T.lo, nf = Math.max(1, Math.ceil(span / FLOOR));
        const w = new Float32Array(nf), on = new Uint8Array(nf);
        let tot = 0;
        for (let k = 0; k < nf; k++) {
          const mid = Math.min(T.hi, T.lo + (k + 0.5) * FLOOR);
          let q = P.hasVA ? (mid >= s.val && mid <= s.vah ? P.dVA : P.dOut) : 1;
          if (fin(s.poc) && Math.abs(mid - s.poc) <= FLOOR / 2) q *= 2;
          if (P.rth && (mid > s.rth_h || mid < s.rth_l)) { q *= 0.55; on[k] = 1; }
          if (k === nf - 1) q *= Math.max(0.2, Math.min(1, (span - k * FLOOR) / FLOOR));   // the top floor is partial
          w[k] = q; tot += q;
        }
        const cap = (5 / nf) * tot; tot = 0;
        for (let k = 0; k < nf; k++) { w[k] = Math.min(w[k], cap); tot += w[k]; }
        for (let k = 0, c = 0; k < nf; k++) { c += w[k] / tot; w[k] = c; }
        const pick = () => { const u = rnd(); let k = 0; while (k < nf - 1 && w[k] < u) k++; return k; };
        const rec = x.i / lastI, tb = x.part ? 0.85 : x === m.newest ? 1.2 : 0.6 + 0.4 * Math.pow(rec, 1.2);
        const fl = x.part ? 1 : x === m.newest ? 2 : 0;
        const cnt = Math.round((NT * areas[ti]) / sumA), a = T.a, h = T.h, cx = T.cx, cz = T.cz, del = T.del;
        for (let j = 0; j < cnt; j++) {
          const r = rnd();
          if (r < 0.7) {                                   // facades: fine dim grain on the two lit faces, a hint of slabs and window columns
            let k = 0, y = 0;
            for (let tr = 0; tr < 4; tr++) { k = pick(); y = k * fs + rnd() * Math.max(0, Math.min(fs, h - k * fs)); if (rnd() > (FALL * y) / HMAX) break; }
            if (rnd() < 0.12) y = Math.min(h, Math.round(y / fs) * fs + (rnd() - 0.5) * 0.008);
            const f = x.part ? (rnd() * 4) | 0 : rnd() < 0.62 ? 0 : 2;
            let u = (rnd() * 2 - 1) * a;
            if (rnd() < 0.3) u = H.clamp(Math.round(u / 0.045) * 0.045, -a, a) + (rnd() - 0.5) * 0.006;
            const e = a + (rnd() - 0.5) * 0.012;
            const px = f < 2 ? u : f === 2 ? e : -e, pz = f < 2 ? (f === 0 ? e : -e) : u;
            const gl = rnd(), sh = f === 2 ? 0.78 : 1;      // the side face a little darker than the front: a lit face and a shaded one
            put(cx + px, y, cz + pz, del, y / h, sh * tb * (on[k] ? 0.5 : 1) * (0.1 + 0.6 * gl * gl * gl), 1.2 + 0.6 * (1 - gl), fl);
          } else if (r < 0.745) {                          // the vertical edges (the front corner and the two silhouette corners)
            const k = pick(), y = Math.min(h, k * fs + rnd() * fs);
            if (x.part && ((y / fs) * 2 | 0) % 2) continue;   // dashed: still being built
            const c = x.part ? (rnd() * 4) | 0 : 1 + ((rnd() * 3) | 0), sx = c & 1 ? 1 : -1, sz = c & 2 ? 1 : -1;
            put(cx + sx * a + (rnd() - 0.5) * 0.01, y, cz + sz * a + (rnd() - 0.5) * 0.01, del, y / h, tb * (on[k] ? 0.32 : 0.55), 1.3, fl);
          } else if (r < 0.8) {                            // the roof rim: the brightest line of a tower, like the clip's lit roofs
            if (x.part) continue;
            const p = rnd() * 4, sd = p | 0, u = (p - sd) * 2 - 1;
            const px = sd < 2 ? u * a : sd === 2 ? a : -a, pz = sd < 2 ? (sd === 0 ? a : -a) : u * a;
            put(cx + px * (1 - rnd() * rnd() * 0.3), h - expo() * 0.012, cz + pz * (1 - rnd() * rnd() * 0.3), del, 1, tb * 0.8, 1.3, fl);
          } else if (r < 0.88) {                           // the roof: a lighter cap
            if (x.part) continue;
            put(cx + (rnd() * 2 - 1) * a, h - rnd() * 0.02, cz + (rnd() * 2 - 1) * a, del, 1, tb * 0.5, 1.2, fl);
          } else {                                         // the scan haze at the foot of the walls (dense at the base)
            const f = (rnd() * 4) | 0, u = (rnd() * 2 - 1) * (a + 0.04), d = Math.min(0.24, a + 0.008 + expo() * 0.035);
            const px = f < 2 ? u : f === 2 ? d : -d, pz = f < 2 ? (f === 0 ? d : -d) : u, y = expo() * 0.07 * (0.25 + rnd());
            put(cx + px, y, cz + pz, del * 0.6, 0, tb * 0.2 * (0.5 + 0.5 * rnd()), 1.3, 0);
          }
        }
      });
      /* streets: the calendar grid's cell lines, dotted; empty lots = weekdays outside the 20 sessions; dashed lots of the open day */
      const z0 = -nW / 2 * PITCH, z1 = nW / 2 * PITCH, x0 = -2.5 * PITCH, x1 = 2.5 * PITCH, st = lite ? 0.05 : 0.034;
      for (let i = 0; i <= 5; i++) for (let z = z0 - 0.7; z < z1 + 0.7; z += st) put(x0 + i * PITCH + (rnd() - 0.5) * 0.02, 0, z + (rnd() - 0.5) * 0.02, 0, 0, 0.1, 1.2, 0);
      for (let i = 0; i <= nW; i++) for (let xx = x0 - 0.7; xx < x1 + 0.7; xx += st) put(xx + (rnd() - 0.5) * 0.02, 0, z0 + i * PITCH + (rnd() - 0.5) * 0.02, 0, 0, 0.1, 1.2, 0);
      const occ = new Set(m.list.map((x) => x.r * 5 + x.wd));
      for (let r = 0; r < nW; r++) for (let c = 0; c < 5; c++) if (!occ.has(r * 5 + c)) dashSq((c - 2) * PITCH, (r - (nW - 1) / 2) * PITCH, 0.36, 0.005, 0.22, 0.1);
      for (const g of ghosts) dashSq(g.cx, g.cz, 0.09, 0.005, 0.3, 0.6);
    }
    /* the ground: a low scan mist over the city block (dense at the towers' feet), fading out to a faint plane */
    const gX = 2.5 * PITCH + 0.45, gZ = (m ? nW : 4) / 2 * PITCH + 0.45;
    while (n < N) {
      if (rnd() < 0.6) put((rnd() * 2 - 1) * gX, expo() * 0.04, (rnd() * 2 - 1) * gZ, 0, 0, 0.05 + 0.09 * rnd(), 1.1, 0);
      else {
        const rr = Math.sqrt(-2 * Math.log(1 - rnd() * 0.999)) * 3.4, an = rnd() * Math.PI * 2;
        put(Math.cos(an) * rr, expo() * 0.02, Math.sin(an) * rr * 0.9, 0, 0, 0.035 + 0.07 * rnd(), 1.1, 0);
      }
    }
    const U = { uT: { value: 0 }, uPx: { value: 1 }, uDur: { value: 0.42 }, uScan: { value: -9 }, uPart: { value: 0.9 }, uPulse: { value: 0 }, uNear: { value: 9 }, uFar: { value: 22 }, uGrain: { value: 9.5 }, uSz: { value: lite ? 1.3 : 1 } };
    const cg = new THREE.BufferGeometry();
    cg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    cg.setAttribute('aA', new THREE.BufferAttribute(aA, 4));
    cg.setAttribute('aB', new THREE.BufferAttribute(aB, 2));
    cg.setDrawRange(0, n);
    const cmat = new THREE.ShaderMaterial({
      uniforms: U,
      vertexShader: `attribute vec4 aA; attribute vec2 aB; uniform float uT, uPx, uSz, uDur, uScan, uPart, uPulse, uNear, uFar; varying float vA;
        void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv;
          float k = (uT - aA.x) / uDur, front = k * 1.04;
          float vis = step(aA.y, front + .0001) * step(0., k);
          float band = exp(-pow((front - aA.y) * 14., 2.)) * (1. - smoothstep(.98, 1.1, k));
          float tw = .8 + .2 * sin(uT * (1.3 + aA.w * 2.7) + aA.w * 37.);
          float scan = exp(-pow((position.y - uScan) * 4., 2.));
          float part = step(.5, aB.y) * step(aB.y, 1.5), nw = step(1.5, aB.y);
          float bp = part * exp(-pow((aA.y - uPart) * 10., 2.)) * 1.2;
          float d = -mv.z, fog = 1. - .62 * smoothstep(uNear, uFar, d);
          vA = vis * (aA.z * tw * fog * (1. + nw * uPulse) + band * .5 * (.3 + aA.z) + scan * (.5 * aA.z + .015) * fog + bp * .6);
          gl_PointSize = max(1., aB.x * uSz * uPx * clamp(11. / d, .7, 1.45) * (1. + band * .5)); }`,
      fragmentShader: `varying float vA;
        void main(){ vec2 q = gl_PointCoord - .5; float r = dot(q, q) * 4.; float a = smoothstep(1., .1, r) * vA; if (a < .002) discard;
          gl_FragColor = vec4(vec3(.85, .89, .93), min(1., a)); }`,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const cityPts = new THREE.Points(cg, cmat); cityPts.frustumCulled = false; cityPts.renderOrder = 2; scene.add(cityPts);
    /* depth-only boxes inside each finished tower (a scan only sees the near walls): they rise with the tower's build */
    const solid = towers.filter((T) => !T.x.part);
    if (solid.length) {
      const bg = new THREE.BoxGeometry(1, 1, 1); bg.translate(0, 0.5, 0);
      const ib = new THREE.InstancedBufferGeometry(); ib.index = bg.index; ib.setAttribute('position', bg.getAttribute('position')); ib.setAttribute('normal', bg.getAttribute('normal'));
      const at = new Float32Array(solid.length * 4), ad = new Float32Array(solid.length);
      solid.forEach((T, i) => { at[i * 4] = T.cx; at[i * 4 + 1] = T.cz; at[i * 4 + 2] = T.a * 2 * 0.955; at[i * 4 + 3] = T.h * 0.985; ad[i] = T.del; });
      ib.setAttribute('aT', new THREE.InstancedBufferAttribute(at, 4)); ib.setAttribute('aD', new THREE.InstancedBufferAttribute(ad, 1));
      ib.instanceCount = solid.length;
      /* ...and they carry the scan's dim body: the dense haze between the dots in the reference (front face lit, side face shaded, the roof
       * lightest, denser at the base than at the top, fading with distance), far below the dots so the dots stay the picture */
      const om = new THREE.ShaderMaterial({
        uniforms: U,
        vertexShader: `attribute vec4 aT; attribute float aD; uniform float uT, uDur, uNear, uFar; varying float vF; varying vec3 vW; varying vec3 vN;
          void main(){ float k = clamp((uT - aD) / uDur * 1.04, 0., 1.); vec3 p = position;
            p.x = aT.x + p.x * aT.z; p.z = aT.y + p.z * aT.z; float y = p.y * aT.w; p.y = y * k - (k <= 0. ? 9. : 0.);
            vec4 mv = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv;
            float face = normal.y > .5 ? 1.25 : normal.z > .5 ? 1. : normal.x > .5 ? .72 : .45;
            float fog = 1. - .62 * smoothstep(uNear, uFar, -mv.z);
            vF = .012 * face * fog; vW = vec3(p.x, y, p.z); vN = normal; }`,
        /* the scan's grain: a soft dot in some cells of a fine grid on each face (fixed to the wall), more of them low on the tower, a
         * dark body between them; linear values (the output is sRGB-encoded) */
        fragmentShader: `uniform float uGrain; varying float vF; varying vec3 vW; varying vec3 vN;
          float h21(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
          float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
            return mix(mix(h21(i), h21(i + vec2(1., 0.)), f.x), mix(h21(i + vec2(0., 1.)), h21(i + vec2(1., 1.)), f.x), f.y); }
          void main(){ vec2 uv = abs(vN.y) > .5 ? vW.xz : abs(vN.z) > .5 ? vW.xy : vW.zy;
            vec2 g = uv / vec2(.019, .024), c = floor(g), f = g - c - .5;
            float r = h21(c), o = h21(c + 17.3), lo = clamp(vW.y / 3.6, 0., 1.), mt = vn(uv / vec2(.09, .12) + 5.3);
            float on = smoothstep(mix(.18, .55, lo) - .42 * (mt - .5), 1., r) * (1. - smoothstep(.18, .5, length(f - (vec2(o, fract(o * 7.7)) - .5) * .4)));
            float base = 1. - .45 * lo;
            gl_FragColor = vec4(vec3(.85, .89, .93) * vF * base * (.2 + .3 * mt + uGrain * on * (.55 + .9 * mt)), 1.); }`,
        depthWrite: true, depthTest: true,
      });
      const occ = new THREE.Mesh(ib, om); occ.frustumCulled = false; occ.renderOrder = -5; scene.add(occ);
    }

    /* ---------------------------------------------------------------- HUD (screen-locked, children of the camera) */
    const hud = new THREE.Group(); camera.add(hud);
    let W = Math.max(1, ctx.w), Hh = Math.max(1, ctx.h), top = 60, ox = 0, oy = 0, wide = W / Hh > 1.05;
    const tanH = () => Math.tan((camera.fov * Math.PI) / 360);
    const cam = (px, py, dz, out) => out.set((((px + ox) / W) * 2 - 1) * tanH() * camera.aspect * dz, (1 - ((py + oy) / Hh) * 2) * tanH() * dz, -dz);
    const pmat = (tex) => new THREE.ShaderMaterial({
      uniforms: { map: { value: tex }, uOp: { value: 0 }, uRev: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D map; uniform float uOp, uRev; varying vec2 vUv;
        void main(){ vec4 c = texture2D(map, vUv); float vis = step(1. - vUv.y, uRev); gl_FragColor = vec4(c.rgb, c.a * uOp * vis); }`,
      transparent: true, depthTest: false, depthWrite: false,
    });
    const panels = [];      // { mesh, mat, tex, rect, d }
    const mkPanel = (o, d, ro) => {
      const tex = panelTex(THREE, o); texs.push(tex);
      const mat = pmat(tex), mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat); mesh.renderOrder = ro || 20; mesh.frustumCulled = false;
      hud.add(mesh); const p = { mesh, mat, tex, o, d }; panels.push(p); return p;
    };
    const placeRect = (mesh, x, y, w, h) => { cam(x + w / 2, y + h / 2, 1, mesh.position); const q = (2 * tanH()) / Hh; mesh.scale.set(w * q, h * q, 1); };

    /* the two point-cloud objects (01 volume terrain, 02 height field) */
    const objs = [];
    const terr = terrain(D, lite), hf = m ? heightField(towers, nW, HMAX, lastI, lite) : null;
    for (const [src, spin, tilt] of [[terr, 0.22, 0.62], [hf, -0.18, 0.7]]) {
      const g = new THREE.Group(), inner = new THREE.Group(); g.add(inner); hud.add(g);
      if (src) {
        const p = H.points(src.pos, src.col, 1.5, { opacity: 0 }); p.material.depthTest = false; p.renderOrder = 26; inner.add(p);
        objs.push({ g, inner, p, spin, tilt });
      } else objs.push({ g, inner, p: null, spin, tilt });
    }

    /* panel text (every value from the data) */
    const b5 = D.nq5 || [];
    const v5 = b5.reduce((a, b) => a + (fin(b.v) ? b.v : 0), 0);
    const lastS = m ? m.list[m.list.length - 1] : null;
    let pL, pR, pC, pT, hudBot = 200;
    function buildPanels() {
      for (const p of panels) { hud.remove(p.mesh); p.mesh.geometry.dispose(); p.mat.dispose(); p.tex.dispose(); texs.splice(texs.indexOf(p.tex), 1); }
      panels.length = 0;
      const g = wide ? 40 : 16, pw = wide ? Math.round(Math.min(250, W * 0.17)) : Math.round((W - 2 * g) * 0.27);
      const ph = wide ? Math.round(pw * 0.6) : Math.round(pw * 0.86), y0 = top + (wide ? 14 : 6);
      const L = { x: g, y: y0, w: pw, h: ph }, R = { x: W - g - pw, y: y0, w: pw, h: ph };
      const cfree = R.x - 8 - (L.x + pw + 8), cw0 = Math.min(cfree, 420);
      const C = { x: L.x + pw + 8 + Math.round((cfree - cw0) / 2), y: y0, w: cw0, h: ph };
      pL = mkPanel({ w: L.w, h: L.h, bg: 'rgba(0,0,0,.5)', frame: true, title: '01 / VOLUME · 5 MIN', tag: b5.length ? '3 SESS' : '',
        foot: b5.length ? [`${H.int(b5.length)} BARS`, `${mil(v5)}`] : ['waiting for data', ''] }, 0.15);
      pR = mkPanel({ w: R.w, h: R.h, bg: 'rgba(0,0,0,.5)', frame: true, title: '02 / HEIGHT FIELD', tag: m ? `${towers.length} TOWERS` : '',
        foot: m ? [`MAX ${H.int(m.maxR)}`, `AVG ${H.int(m.avg)}`] : ['waiting for data', ''] }, 0.25);
      pL.rect = L; pR.rect = R;
      if (C.w >= 118 && m) {
        const rows = m.list.slice(-5), cw = C.w, cols = cw >= 200;
        const lines = rows.map((x) => {
          const day = x.d.slice(5), rg = H.int(x.range).padStart(5), vol = mil(x.v).padStart(5);
          const txt = cols ? `${day}  range ${rg}  vol ${vol}${x.part ? '  open' : ''}` : `${day} ${rg} pts ${x.part ? 'open' : vol}`;
          return [txt, x.part ? '#f4f6f8' : x === m.newest ? '#ffffff' : '#9c9c9c', x === m.newest || x.part ? 600 : 500, String(x.i + 1).padStart(2, '0')];
        });
        pC = mkPanel({ w: C.w, h: C.h, bg: 'rgba(0,0,0,.5)', frame: true, title: 'SESSIONS / LOG', tag: lastS ? md(lastS.d).toUpperCase() : '', lines }, 0.35);
        pC.rect = C; pC.typed = true; pC.nl = lines.length; pC.lh = Math.min(11, (C.h - 26) / Math.max(1, lines.length)); pC.hh = C.h;
      } else pC = null;
      /* the tab row: the weeks (the newest underlined), sessions / contracts on the right */
      const TW = R.x + pw - L.x, ty = y0 + ph + 8;
      pT = mkPanel({ w: TW, h: 16, tabs: m ? m.weeks.map((wk) => 'WK ' + md(wk).toUpperCase()) : ['waiting for data'],
        right: m ? `${m.list.length} SESSIONS / ${mil(m.totV)}` : '' }, 0.45);
      pT.rect = { x: L.x, y: ty, w: TW, h: 16 }; hudBot = ty + 20;
      for (const p of panels) placeRect(p.mesh, p.rect.x, p.rect.y, p.rect.w, p.rect.h);
      /* objects sit inside the panels at depth 4 */
      const DZ = 4, q = (2 * tanH() * DZ) / Hh;
      [[L, objs[0]], [R, objs[1]]].forEach(([rc, o]) => {
        cam(rc.x + rc.w / 2, rc.y + 16 + (rc.h - 30) / 2, DZ, o.g.position);
        o.g.scale.setScalar(Math.min(rc.w * 0.4, (rc.h - 30) * 0.62) * q);
      });
    }

    /* ---------------------------------------------------------------- camera: low, a slow fly-in with a drift (a lens shift keeps the
     * towers' verticals near straight) */
    const POSE_P = { fov: 42, dist: 16.5, az: 0.42, daz: 0.14, cy: 3.6, dcy: 0.2, tx: -0.45, ty: 1.4, tz: 0.1, dtx: 0.25, fly: 1.9, oy: 0.06 };
    const POSE_W = { fov: 36, dist: 14.5, az: 0.45, daz: 0.14, cy: 3.7, dcy: 0.2, tx: -0.3, ty: 2.0, tz: 0.1, dtx: 0.2, fly: 1.6, oy: -0.075 };
    const base = Object.assign({}, POSE_P);
    function pose(t) {
      const k = H.easeInOut(Math.min(1, t / 10)), f = H.easeOut(Math.min(1, t / 8));
      const az = base.az + base.daz * k + 0.01 * Math.sin(t * 0.4), dist = base.dist - base.fly * f, tx = base.tx + base.dtx * k;
      camera.position.set(tx + Math.sin(az) * dist, base.cy + base.dcy * k + 0.03 * Math.sin(t * 0.33), base.tz + Math.cos(az) * dist);
      camera.lookAt(tx, base.ty, base.tz);
    }
    function setBase() {
      wide = W / Hh > 1.05;
      Object.assign(base, wide ? POSE_W : POSE_P);
      camera.fov = base.fov; camera.aspect = W / Hh;
      oy = Math.round(Hh * base.oy); ox = wide ? -Math.round(W * 0.1) : 0;
      camera.setViewOffset(W, Hh, ox, oy, W, Hh); camera.updateProjectionMatrix();
      U.uPx.value = ctx.renderer.getPixelRatio(); U.uNear.value = base.dist - 3.5; U.uFar.value = base.dist + 6;
      try { const tb = ctx.section.ownerDocument.querySelector('.dr-top'); top = Math.max(36, tb ? Math.round(tb.getBoundingClientRect().bottom) : 56); } catch (e) { top = 56; }
    }
    setBase();
    const _v = new THREE.Vector3();
    const _s = { x: 0, y: 0 };
    const scr = (v, out) => { _v.copy(v).project(camera); out.x = ((_v.x + 1) / 2) * W; out.y = ((1 - _v.y) / 2) * Hh; return out; };
    buildPanels();
    /* labels (newest complete day, the biggest day, the open day), on each day's full-day tower. Each: try the roof, then lower on the
     * tower, right or left of it; keep the first spot that stays clear of the panels, the HUD text (bottom 40%), the screen edges and the
     * labels already placed, at both ends of the camera move */
    const want = [];
    if (m) {
      const tw = (x) => towers.find((T) => T.x === x && T.K.k === 'full');
      want.push({ T: tw(m.newest), txt: `${md(m.newest.d)} · ${H.int(m.newest.range)} pts range`, cls: '', at: tw(m.newest).del + 0.45 });
      if (m.big !== m.newest) want.push({ T: tw(m.big), txt: `${md(m.big.d)} · biggest · ${H.int(m.big.range)}`, cls: 'is-dim', at: 1.1 });
      if (m.part && m.part !== m.big) want.push({ T: tw(m.part), txt: `${md(m.part.d)} · ${H.int(m.part.range)} so far`, cls: 'is-dim', at: 1.3 });
    }
    const L = [];
    function placeLabels(create) {
      const boxes = [], P0 = new THREE.Vector3();
      want.forEach((w, i) => {
        const bw = w.txt.length * 7.25 + 16, T = w.T;
        let best = null;
        for (const f of [1, 0.82, 0.64]) {
          P0.set(T.cx, T.h * f + (f === 1 ? 0.04 : 0), T.cz);
          const ends = [2, 9].map((tt) => { pose(tt); camera.updateMatrixWorld(); return scr(P0, { x: 0, y: 0 }); });
          const sides = create ? (ends[0].x < W * 0.55 ? ['right', 'left'] : ['left', 'right']) : [L[i].side];
          for (const sd of sides) {
            const ok = ends.every((p) => {
              const x0 = sd === 'right' ? p.x + 10 : p.x - 10 - bw, b = { x0, x1: x0 + bw, y0: p.y - 23, y1: p.y + 1 };
              const xr = b.y1 < Hh / 2 - 170 || b.y0 > Hh / 2 + 170 ? W - 6 : W - 36;
              if (b.x0 < 4 || b.x1 > xr || b.y0 < hudBot || b.y1 > Hh * (wide ? 0.92 : 0.6) || (wide && b.x0 < 680 && b.y1 > Hh * 0.66)) return false;
              return !boxes.some((o) => !(b.x1 < o.x0 || b.x0 > o.x1 || b.y1 < o.y0 || b.y0 > o.y1));
            });
            if (ok) { best = { sd, v: P0.clone(), bs: ends.map((p) => { const x0 = sd === 'right' ? p.x + 10 : p.x - 10 - bw; return { x0, x1: x0 + bw, y0: p.y - 23, y1: p.y + 1 }; }) }; break; }
          }
          if (best) break;
        }
        if (best) boxes.push(...best.bs);
        if (create) L.push({ h: ctx.label(w.txt, { side: best ? best.sd : 'right', cls: w.cls }), side: best ? best.sd : 'right', v: best ? best.v : null, at: w.at });
        else L[i].v = best ? best.v : null;
        if (L[i].v) L[i].h.v.copy(L[i].v);
      });
    }
    placeLabels(true);

    return {
      scene, camera, bloom: { strength: 0.8, radius: 0.65, threshold: 0.1 },
      resize(w, h) { W = Math.max(1, w); Hh = Math.max(1, h); setBase(); buildPanels(); placeLabels(false); },
      dispose() { for (const t of texs) t.dispose(); },
      update(t) {
        U.uT.value = t;
        U.uScan.value = t < 1.5 ? -9 : (((t - 1.5) % 4.6) / 4.6) * (HMAX + 1.4) - 0.5;
        U.uPart.value = 0.84 + 0.14 * Math.sin(t * 2.3);
        U.uPulse.value = 0.25 * (0.5 + 0.5 * Math.sin(t * 2.6));
        pose(t);
        /* panels: fade + rows arrive; the log types its lines one by one */
        for (const p of panels) {
          const a = H.smooth(p.d, p.d + 0.4, t);
          p.mat.uniforms.uOp.value = 0.92 * a;
          if (p.typed) {
            const k = Math.min(p.nl, Math.floor(H.smooth(p.d, p.d + 1.3, t) * (p.nl + 0.999)));
            p.mat.uniforms.uRev.value = k ? Math.min(1, (22 + (k - 1) * p.lh + p.lh * 0.5 + 1.5) / p.hh) : 16 / p.hh;
          } else p.mat.uniforms.uRev.value = H.easeOut((t - p.d) / 0.45);
        }
        for (let i = 0; i < objs.length; i++) {
          const o = objs[i]; if (!o.p) continue;
          o.inner.rotation.set(o.tilt + 0.05 * Math.sin(t * 0.5 + i), t * o.spin + i * 0.9, 0);
          o.p.material.uniforms.uOpacity.value = 0.9 * H.smooth(0.2 + i * 0.1, 0.8 + i * 0.1, t);
        }
        camera.updateMatrixWorld();
        for (const l of L) {
          if (!l.v) { l.h.show(false); continue; }
          const p = scr(l.v, _s);
          l.h.show(t > l.at && p.y > hudBot && (wide ? p.y < Hh * 0.92 && !(p.x < 690 && p.y > Hh * 0.66) : p.y < Hh * 0.6));
        }
      },
    };
  },
};

/* ------------------------------------------------------------------------------------------------ data */
function model(D) {
  const raw = (D && D.sessions) || [];
  const ss = raw.filter((s) => s && /^\d{4}-\d{2}-\d{2}$/.test(String(s.d)) && fin(s.h) && fin(s.l) && s.h > s.l)
    .slice().sort((a, b) => (a.d < b.d ? -1 : a.d > b.d ? 1 : 0)).slice(-20);
  if (!ss.length) return null;
  const ref = D.room && D.room.ref_day ? String(D.room.ref_day) : '';
  const list = ss.map((s, i) => {
    const dn = dayNum(s.d), dow = (((dn + 4) % 7) + 7) % 7;                 // 0 = Sunday (1970-01-01 was a Thursday)
    const wd = Math.min(4, Math.max(0, dow - 1));
    const wk = civil(dn - ((dow + 6) % 7));                                  // that week's Monday
    const part = ref ? s.d > ref : i === ss.length - 1 && s.rth_c == null;
    return { s, d: s.d, wd, wk, range: s.h - s.l, v: fin(s.v) ? s.v : 0, part, i };
  });
  const weeks = [...new Set(list.map((x) => x.wk))].sort();
  for (const x of list) x.r = weeks.indexOf(x.wk);
  const done = list.filter((x) => !x.part), pool = done.length ? done : list;
  return {
    list, weeks, done, newest: pool[pool.length - 1], big: list.reduce((a, b) => (b.range > a.range ? b : a)),
    avg: pool.reduce((a, b) => a + b.range, 0) / pool.length, maxR: Math.max(...list.map((x) => x.range)),
    maxV: Math.max(1, ...list.map((x) => x.v)), totV: list.reduce((a, b) => a + b.v, 0), part: list.find((x) => x.part) || null,
  };
}
/* calendar arithmetic without Date objects: days since 1970-01-01 <-> 'YYYY-MM-DD' (civil-from-days) */
function dayNum(d) { const m = /(\d{4})-(\d{2})-(\d{2})/.exec(d); return Math.floor(Date.UTC(+m[1], +m[2] - 1, +m[3]) / 864e5); }
function civil(z) {
  z += 719468; const era = Math.floor(z / 146097), doe = z - era * 146097;
  const yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
  const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100)), mp = Math.floor((5 * doy + 2) / 153);
  const d = doy - Math.floor((153 * mp + 2) / 5) + 1, mo = mp < 10 ? mp + 3 : mp - 9, y = yoe + era * 400 + (mo <= 2 ? 1 : 0);
  return `${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
}

/* 01: the newest 3 sessions' 5-minute volume as a terrain: x = time, z = price, height = contracts traded there */
function terrain(D, lite) {
  const b = (D.nq5 || []).filter((x) => fin(x.h) && fin(x.l) && fin(x.v));
  if (b.length < 12) return null;
  let lo = Infinity, hi = -Infinity; for (const x of b) { lo = Math.min(lo, x.l); hi = Math.max(hi, x.h); }
  if (!(hi > lo)) return null;
  const NX = lite ? 30 : 44, NZ = lite ? 16 : 24, g = new Float64Array(NX * NZ);
  b.forEach((x, i) => {
    const cx = Math.min(NX - 1, Math.floor((i / b.length) * NX));
    const z0 = Math.min(NZ - 1, Math.floor(((x.l - lo) / (hi - lo)) * NZ)), z1 = Math.min(NZ - 1, Math.floor(((x.h - lo) / (hi - lo)) * NZ));
    const per = x.v / (z1 - z0 + 1); for (let z = z0; z <= z1; z++) g[cx * NZ + z] += per;
  });
  let mx = 0; for (const v of g) mx = Math.max(mx, v);
  const rnd = (() => { let s = 77; return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; })();
  const P = [], Cc = [];
  for (let i = 0; i < NX; i++) for (let k = 0; k < NZ; k++) {
    const v = g[i * NZ + k], hh = mx > 0 ? Math.sqrt(v / mx) : 0, x = (i / (NX - 1) - 0.5) * 2, z = (k / (NZ - 1) - 0.5) * 1.3;
    P.push(x + (rnd() - 0.5) * 0.03, -0.25, z + (rnd() - 0.5) * 0.03); const c0 = 0.25 + 0.15 * rnd(); Cc.push(c0, c0, c0);
    if (v <= 0) continue;
    const top = -0.25 + hh * 0.75;
    P.push(x, top, z); const c1 = 0.55 + 0.45 * hh; Cc.push(c1, c1, c1);
    const nk = Math.round(hh * 5);
    for (let j = 0; j < nk; j++) { P.push(x + (rnd() - 0.5) * 0.02, -0.25 + rnd() * (top + 0.25), z + (rnd() - 0.5) * 0.02); const c2 = 0.3 + 0.3 * hh; Cc.push(c2, c2, c2); }
  }
  return { pos: new Float32Array(P), col: new Float32Array(Cc) };
}
/* 02: this city as a height field (a 5 x weeks block of lots, each tower's roof + edges), centred on 0 */
function heightField(towers, nW, hMax, lastI, lite) {
  if (!towers.length) return null;
  const P = [], Cc = [], s = 1 / Math.max(2.6, nW * 0.55), hs = 0.55 / hMax;
  let seed = 91; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const step = lite ? 0.05 : 0.034;
  for (const T of towers) {
    const cx = T.cx * s, cz = T.cz * s, a = T.a * s, h = T.h * hs, b = 0.35 + 0.65 * (T.x.i / lastI);
    for (let u = -a; u <= a + 1e-6; u += step) for (let w = -a; w <= a + 1e-6; w += step) { P.push(cx + u, h - 0.3, cz + w); Cc.push(b, b, b); }
    for (const [sx, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) for (let y = 0; y < h; y += step * 2) { P.push(cx + sx * a, y - 0.3, cz + sz * a); const c = b * 0.55; Cc.push(c, c, c); }
    for (let j = 0; j < 3; j++) { P.push(cx + (rnd() - 0.5) * 2 * a, -0.3 + rnd() * h, cz + (rnd() - 0.5) * 2 * a); const c = b * 0.35; Cc.push(c, c, c); }
  }
  for (let x = -2.5; x <= 2.5; x += 0.25) for (let z = -nW / 2; z <= nW / 2; z += 0.25) { P.push(x * s, -0.3, z * s); Cc.push(0.18, 0.18, 0.18); }
  return { pos: new Float32Array(P), col: new Float32Array(Cc) };
}

/* ------------------------------------------------------------------------------------------------ textures */
/** a HUD panel drawn at 2x: frame + corner ticks, title / tag, footer, log lines, or a tab row */
function panelTex(THREE, o) {
  const S = 2, W = Math.max(8, Math.round(o.w)), Hh = Math.max(8, Math.round(o.h));
  const c = document.createElement('canvas'); c.width = W * S; c.height = Hh * S;
  const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle';
  if (o.tabs) {
    g.fillStyle = 'rgba(255,255,255,.14)'; g.fillRect(0, Hh - 1, W, 1);
    let x = 2; g.font = `500 7px ${MONO}`;
    const room = W - (o.right ? g.measureText(o.right).width + 14 : 0);
    o.tabs.forEach((s, i) => {
      const cur = i === o.tabs.length - 1, tw = g.measureText(s).width;
      if (x + tw > room) return;
      if (cur) { g.fillStyle = 'rgba(255,255,255,.1)'; g.fillRect(x - 3, 1, tw + 6, Hh - 3); g.fillStyle = '#f4f6f8'; g.fillRect(x, Hh - 4, tw, 1); }
      g.fillStyle = cur ? '#f4f6f8' : '#7a7a7a'; g.fillText(s, x, Hh / 2 - 1); x += tw + 12;
    });
    if (o.right) { g.textAlign = 'right'; g.fillStyle = '#a8a8a8'; g.fillText(o.right, W - 2, Hh / 2 - 1); }
  } else {
    if (o.bg) { g.fillStyle = o.bg; g.fillRect(0, 0, W, Hh); }
    if (o.frame) {
      g.strokeStyle = 'rgba(255,255,255,.17)'; g.lineWidth = 1; g.strokeRect(0.5, 0.5, W - 1, Hh - 1);
      g.strokeStyle = 'rgba(255,255,255,.6)'; const q = 5;
      for (const [x, y, dx, dy] of [[0, 0, 1, 1], [W, 0, -1, 1], [0, Hh, 1, -1], [W, Hh, -1, -1]]) {
        g.beginPath(); g.moveTo(x + 0.5 * dx, y + q * dy); g.lineTo(x + 0.5 * dx, y + 0.5 * dy); g.lineTo(x + q * dx, y + 0.5 * dy); g.stroke();
      }
    }
    if (o.title) {
      g.font = `600 7.5px ${MONO}`; g.fillStyle = '#ececec'; g.fillText(o.title, 5, 8); const tw = g.measureText(o.title).width;
      g.font = `500 6.5px ${MONO}`;
      if (o.tag && 5 + tw + 8 + g.measureText(o.tag).width <= W - 5) { g.fillStyle = '#8c8c8c'; g.textAlign = 'right'; g.fillText(o.tag, W - 5, 8); g.textAlign = 'left'; }
      g.fillStyle = 'rgba(255,255,255,.12)'; g.fillRect(4, 14, W - 8, 1);
    }
    if (o.foot) {
      g.font = `500 6.5px ${MONO}`; g.fillStyle = '#9a9a9a'; g.fillText(o.foot[0], 5, Hh - 7);
      g.textAlign = 'right'; g.fillText(o.foot[1], W - 5, Hh - 7); g.textAlign = 'left';
    }
    if (o.lines) {
      let y = 22; const lh = Math.min(11, (Hh - 26) / Math.max(1, o.lines.length));
      o.lines.forEach((L, i) => {
        g.font = `${L[2] || 500} 7px ${MONO}`; g.fillStyle = '#5a5a5a'; g.fillText(L[3] || '', 5, y);
        g.fillStyle = L[1] || '#bdbdbd'; g.fillText(L[0], 19, y);
        if (i === o.lines.length - 1) { const tw = g.measureText(L[0]).width; g.fillStyle = 'rgba(244,246,248,.85)'; g.fillRect(21 + tw, y - 4, 4, 8); }
        y += lh;
      });
    }
  }
  const tex = new THREE.CanvasTexture(c); tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  return tex;
}
