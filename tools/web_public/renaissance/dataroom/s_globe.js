/* 11 World sessions (reference edit, 7.3-7.7 s: "AGENT LAB" - a huge wireframe globe of very many thin great-circle arcs in white, green
 * and pink, semi-transparent and layered like several overlapping spheres, smaller globes around it, slowly turning while the camera
 * pushes in).
 * REAL DATA (nq/dataroom.json nq1 = the newest 24 h of NQ 1-minute bars; nq/econ_calendar.json):
 *  - the globe is the trading clock. Every 1-minute bar is one short great-circle arc drawn where the sun stood at noon at that minute,
 *    so Asia's minutes fall over Asia, London's over Europe, New York's over the Americas; its latitude = its price inside the 24 h range
 *    (north = higher), its length = the minute's range, it leans with the candle (up / down body, wicks). Pink = Asia (18:00-03:00 ET),
 *    green = London (03:00-09:30), white = New York (09:30-17:00).
 *  - the web: every minute also casts one long dim great circle through its spot on the same heading (reach = its contracts), which
 *    knits the whole sphere like the reference's ball of arcs.
 *  - every 5 minutes is one long great-circle arc through the same spot (length = its volume) on its session's shell: three nested
 *    shells (Asia outside, New York inside) = the reference's layered spheres.
 *  - the rim: one unclosed arc per hour round the limb, at its ET hour on a clock face (midnight top, 6 AM right, noon bottom),
 *    reaching further round the more contracts traded, further out the bigger the hour's range.
 *  - hand-off arcs between the futures centres (Sydney / Tokyo / Hong Kong -> London / Frankfurt -> New York / Chicago -> Asia), one arc
 *    per 5 points the session moved (10 on a slow phone); a session still running draws only the share of its hours that has passed.
 *  - city clusters: one dot per minute of each session at its centres (dot size = contracts that minute).
 *  - US economic events (econ_calendar) = pink pins on Washington / New York (height = impact; the next one after the bars pulses).
 *  - three smaller globes = the three sessions, size = the points each moved, each built from its own minutes.
 * Labels: the three sessions' points, the next US event. Nothing typed in: no bars = "waiting for data" over a dark globe.
 * Motion: the whole 24 h shows dimly from the first frame, then replays (the minutes flare up in time order while a meridian sweeps
 * west with the sun); the globe turns the way the earth does, seen over the middle of the seven centres (about 32 E) so Asia, Europe
 * and the US pins face the camera together, while the camera pushes in. update(t) is a pure function of t.
 * Review 12-17: base visibility (never starts empty), the web layer, unclosed rim arcs, the centres-wide view, limb easing and a
 * phone-size line opacity (the New York open was a white blur), city clusters spread, sun line only during the replay.
 */
const DEG = Math.PI / 180, DAY = 86400;
const SESS = [
  { k: 'asia', name: 'Asia', col: 0xff5f86, a: 1080, len: 540, cities: [0, 1, 2], shell: 1.03 },
  { k: 'london', name: 'London', col: 0x63ff9c, a: 180, len: 390, cities: [3, 4], shell: 1.0 },
  { k: 'ny', name: 'New York', col: 0xdcf1ff, a: 570, len: 450, cities: [5, 6], shell: 0.97 },
];
const CITY = [
  { n: 'Tokyo', lat: 35.68, lon: 139.69 }, { n: 'Hong Kong', lat: 22.32, lon: 114.17 }, { n: 'Sydney', lat: -33.87, lon: 151.21 },
  { n: 'London', lat: 51.51, lon: -0.13 }, { n: 'Frankfurt', lat: 50.11, lon: 8.68 },
  { n: 'New York', lat: 40.71, lon: -74.01 }, { n: 'Chicago', lat: 41.88, lon: -87.63 },
  { n: 'Washington', lat: 38.9, lon: -77.04 },
];
const CREAM = 0xd6e7f3, PINK = 0xff3d9e, WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/* ---------------------------------------------------------------- New York clock without Date (pure arithmetic, DST rule of the US) */
function civ(y, m, d) { y -= m <= 2 ? 1 : 0; const era = Math.floor(y / 400), yoe = y - era * 400, doy = Math.floor((153 * (m + (m > 2 ? -3 : 9)) + 2) / 5) + d - 1; return era * 146097 + yoe * 365 + Math.floor(yoe / 4) - Math.floor(yoe / 100) + doy - 719468; }
function yearOf(z) { z += 719468; const era = Math.floor(z / 146097), doe = z - era * 146097, yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365), doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100)), mp = Math.floor((5 * doy + 2) / 153), m = mp < 10 ? mp + 3 : mp - 9; return yoe + era * 400 + (m <= 2 ? 1 : 0); }
const wday = (z) => (((z + 4) % 7) + 7) % 7;   // 1970-01-01 was a Thursday; 0 = Sunday
const _dst = new Map();
function etOff(t) {   // seconds to add to UTC: EDT from the 2nd Sunday of March 2:00 to the 1st Sunday of November 2:00, else EST
  const y = yearOf(Math.floor(t / DAY)); let r = _dst.get(y);
  if (!r) { const m1 = civ(y, 3, 1), n1 = civ(y, 11, 1); r = [(m1 + ((7 - wday(m1)) % 7) + 7) * DAY + 7 * 3600, (n1 + ((7 - wday(n1)) % 7)) * DAY + 6 * 3600]; _dst.set(y, r); }
  return t >= r[0] && t < r[1] ? -4 * 3600 : -5 * 3600;
}
const etMin = (t) => { const l = t + etOff(t); return Math.floor((((l % DAY) + DAY) % DAY) / 60); };
/* ET wall time of an econ event ("2026-12-16", "08:30") -> unix seconds */
function evT(e) {
  const dm = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(e && e.date || '')), tm = /^(\d{1,2}):(\d{2})$/.exec(String(e && e.time || ''));
  if (!dm || !tm) return null;
  const loc = civ(+dm[1], +dm[2], +dm[3]) * DAY + +tm[1] * 3600 + +tm[2] * 60;
  return loc - etOff(loc + 5 * 3600);
}
/* the session of an ET minute of the day: 0 Asia 18:00-03:00, 1 London 03:00-09:30, 2 New York 09:30-17:00, -1 the daily break */
const sessOf = (m) => (m >= 1080 || m < 180 ? 0 : m < 570 ? 1 : m < 1020 ? 2 : -1);
const sessPos = (si, m) => (si === 0 ? (m >= 1080 ? m - 1080 : m + 360) : m - SESS[si].a);
/* where the sun stands at noon at unix time t (degrees, east +): the trading day follows it west */
const sunLon = (t) => ((((12 - (((t % DAY) + DAY) % DAY) / 3600) * 15 + 540) % 360) + 360) % 360 - 180;

/* the newest 24 h cut into session pieces; per session the piece with the most minutes (ties: the newer) */
const _memo = new WeakMap();
function model(D) {
  const m1 = (D.nq1 || []).filter((b) => b && isFinite(b.t) && isFinite(b.h) && isFinite(b.l) && isFinite(b.o) && isFinite(b.c));
  const keyObj = D.nq1 || _memo;
  if (_memo.has(keyObj) && _memo.get(keyObj).n0 === m1.length) return _memo.get(keyObj);
  const segs = []; let cur = null, hi = -Infinity, lo = Infinity;
  for (let i = 0; i < m1.length; i++) {
    const b = m1[i], mm = etMin(b.t), si = sessOf(mm);
    hi = Math.max(hi, b.h); lo = Math.min(lo, b.l); b._si = si;
    if (si < 0) { cur = null; continue; }
    if (!cur || cur.si !== si || b.t - cur.t1 > 7200) { cur = { si, i0: i, i1: i, t0: b.t, t1: b.t, p1: 0, o: b.o, c: b.c, hi: b.h, lo: b.l, vol: 0, n: 0 }; segs.push(cur); }
    cur.i1 = i; cur.t1 = b.t; cur.p1 = sessPos(si, mm); cur.c = b.c; cur.hi = Math.max(cur.hi, b.h); cur.lo = Math.min(cur.lo, b.l); cur.vol += b.v || 0; cur.n++;
  }
  segs.forEach((s, j) => { s.range = s.hi - s.lo; s.done = j < segs.length - 1 || s.p1 >= SESS[s.si].len - 2; s.prog = Math.min(1, (s.p1 + 1) / SESS[s.si].len); });
  const pick = SESS.map((_, si) => { let best = null; for (const s of segs) if (s.si === si && (!best || s.n >= best.n)) best = s; return best; });
  const out = { n0: m1.length, m1, segs, pick, hi, lo, t0: m1.length ? m1[0].t : 0, t1: m1.length ? m1[m1.length - 1].t : 0 };
  _memo.set(keyObj, out); return out;
}
function pctl(arr, q) { if (!arr.length) return 1; const s = arr.slice().sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(q * (s.length - 1)))] || 1; }
const rgb = (hex) => [((hex >> 16) & 255) / 255, ((hex >> 8) & 255) / 255, (hex & 255) / 255];
const mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
function sph(lat, lon, r, o) { const p = lat * DEG, l = lon * DEG, c = Math.cos(p); o[0] = Math.sin(l) * c * r; o[1] = Math.sin(p) * r; o[2] = Math.cos(l) * c * r; return o; }
function eventCity(e) { return /federalreserve|dol\b|bls|census|bea\b|treasury|derived/i.test(String(e.src || '')) || /speech|claims|cpi|ppi|nfp|payroll|gdp|pce|retail|fomc|fed/i.test(String(e.kind || '') + ' ' + String(e.title || '')) ? 7 : 5; }

/* line + point shaders: additive, back half dimmer, the rim a little brighter, revealed by the 24 h replay clock (aK = when) */
/* uBase: what is not replayed yet still shows dimly, so the globe is full from the first frame (the reference never starts empty) */
const LV = `attribute float aK; attribute float aA; attribute float aS; attribute float aP;
  uniform float uClock; uniform float uT; uniform float uHead; uniform float uOpacity; uniform float uBack; uniform float uRim; uniform float uBase;
  varying vec3 vC; varying float vA;
  void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); vec3 c = (modelViewMatrix * vec4(0., 0., 0., 1.)).xyz;
    float f = dot(normalize(mv.xyz - c), normalize(-c));
    float side = mix(uBack, 1., smoothstep(-.3, .25, f)), rim = mix(1., .42 + .58 * smoothstep(0., .32, abs(f)), uRim);   // the limb packs lines edge-on: ease it so it stays a band of lines, not a white blur
    float d = uClock - aK, on = mix(uBase, 1., clamp(d / .02, 0., 1.)), head = 1. + uHead * 2.2 * exp(-max(d, 0.) * 45.) * step(0., d);
    float fl = 1.; if (aP >= 0.) { float q = fract(uT * .28 + aP); fl = .45 + 1.8 * smoothstep(.13, 0., abs(aS - q)); }
    vA = aA * on * side * rim * head * fl * uOpacity; vC = color; gl_Position = projectionMatrix * mv; }`;
const LF = `varying vec3 vC; varying float vA; void main(){ gl_FragColor = vec4(vC * vA, vA); }`;
const PV = `attribute float aSize; attribute float aK; attribute float aA; attribute float aP;
  uniform float uClock; uniform float uT; uniform float uHead; uniform float uOpacity; uniform float uPx; uniform float uBack; uniform float uBase;
  varying vec3 vC; varying float vA;
  void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); vec3 c = (modelViewMatrix * vec4(0., 0., 0., 1.)).xyz;
    float f = dot(normalize(mv.xyz - c), normalize(-c)), side = mix(uBack, 1., smoothstep(-.25, .2, f));
    float d = uClock - aK, on = mix(uBase, 1., clamp(d / .02, 0., 1.)), pul = aP > 0. ? 1. + .5 * (.5 + .5 * sin(uT * 4.2)) : 1.;
    float limb = aP > 0. ? 1. : .2 + .8 * smoothstep(.0, .4, abs(f));   // a cluster seen edge-on would stack into one white streak
    vA = aA * on * side * limb * uOpacity; vC = color; gl_Position = projectionMatrix * mv;
    gl_PointSize = max(1., aSize * uPx * pul * (1. + 1.3 * uHead * exp(-max(d, 0.) * 50.) * step(0., d))); }`;
const PF = `uniform sampler2D uTex; varying vec3 vC; varying float vA;
  void main(){ float a = texture2D(uTex, gl_PointCoord).a * vA; gl_FragColor = vec4(vC * a, a); }`;

export default {
  id: 'globe', kicker: 'Markets / Around the clock', title: 'World sessions', accent: 'green', reelAt: 2.4,
  hud(D) {
    const M = model(D), H = D.H, P = M.pick.filter(Boolean);
    if (!P.length) return { caption: 'waiting for data: the 24 hours of NQ minutes are not loaded yet.', nums: [] };
    const big = P.reduce((a, b) => (b.range > a.range ? b : a)), last = M.segs[M.segs.length - 1];
    const out = {
      caption: `${SESS[big.si].name} moved NQ the most in the last 24 h: ${H.int(big.range)} points${big.done ? '' : ` (to ${H.et(big.t1)} ET)`}. ` +
        'Each line is one minute, drawn over the part of the world trading it: pink Asia, green London, white New York.',
      nums: SESS.map((s, i) => ({ v: M.pick[i] ? H.int(M.pick[i].range) : '—', k: s.name + ' pts', tone: M.pick[i] === big ? 'acc' : '' })),
    };
    if (last && !last.done && M.pick[last.si] !== last) out.asof = `Last on file, ${SESS[last.si].name}: ${H.int(last.range)} pts (to ${H.et(last.t1)} ET)`;
    return out;
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const M = model(D), m1 = M.m1, NB = m1.length, has = NB > 1;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, ctx.w / ctx.h, 0.05, 80);
    const root = new THREE.Group(), tilt = new THREE.Group(), spin = new THREE.Group();
    scene.add(root); root.add(tilt); tilt.add(spin);
    const rnd = H.rng(1217);
    const U = { clock: { value: 0 }, t: { value: 0 }, head: { value: 1 }, base: { value: 0.38 } };
    const px = ctx.renderer && ctx.renderer.getPixelRatio ? ctx.renderer.getPixelRatio() : 1;
    const COL = SESS.map((s) => rgb(s.col)), CR = rgb(CREAM);
    const lineMat = (op, back, rim) => new THREE.ShaderMaterial({
      uniforms: { uClock: U.clock, uT: U.t, uHead: U.head, uBase: U.base, uOpacity: { value: op }, uBack: { value: back }, uRim: { value: rim } },
      vertexShader: LV, fragmentShader: LF, vertexColors: true, transparent: true, depthWrite: false, depthTest: false,
      blending: THREE.AdditiveBlending, premultipliedAlpha: true,
    });
    const ptMat = (tex, op, back) => {
      const m = new THREE.ShaderMaterial({
        uniforms: { uClock: U.clock, uT: U.t, uHead: U.head, uBase: U.base, uOpacity: { value: op }, uBack: { value: back }, uPx: { value: px }, uTex: { value: tex } },
        vertexShader: PV, fragmentShader: PF, vertexColors: true, transparent: true, depthWrite: false, depthTest: false,
        blending: THREE.AdditiveBlending, premultipliedAlpha: true,
      });
      H._px.add(m); return m;
    };
    /* a growable line buffer: segments with colour, reveal key, alpha, position along the arc and flow phase (-1 = none) */
    const Buf = () => ({ p: [], c: [], k: [], a: [], s: [], f: [] });
    const P0 = [0, 0, 0], P1 = [0, 0, 0];
    function poly(B, n, at, col, k0, k1, a, s0, s1, ph, taper) {
      at(0, P0);
      for (let i = 1; i <= n; i++) {
        const u0 = (i - 1) / n, u = i / n; at(u, P1);
        B.p.push(P0[0], P0[1], P0[2], P1[0], P1[1], P1[2]);
        B.c.push(col[0], col[1], col[2], col[0], col[1], col[2]);
        B.k.push(k0 + (k1 - k0) * u0, k0 + (k1 - k0) * u);
        const t0 = taper ? 0.3 + 0.7 * Math.sin(Math.PI * u0) : 1, t1 = taper ? 0.3 + 0.7 * Math.sin(Math.PI * u) : 1;
        B.a.push(a * t0, a * t1); B.s.push(s0 + (s1 - s0) * u0, s0 + (s1 - s0) * u); B.f.push(ph, ph);
        P0[0] = P1[0]; P0[1] = P1[1]; P0[2] = P1[2];
      }
    }
    function mesh(B, mat) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(B.p), 3));
      g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(B.c), 3));
      g.setAttribute('aK', new THREE.BufferAttribute(new Float32Array(B.k), 1));
      g.setAttribute('aA', new THREE.BufferAttribute(new Float32Array(B.a), 1));
      g.setAttribute('aS', new THREE.BufferAttribute(new Float32Array(B.s), 1));
      g.setAttribute('aP', new THREE.BufferAttribute(new Float32Array(B.f), 1));
      const l = new THREE.LineSegments(g, mat); l.frustumCulled = false; return l;
    }
    /* a great-circle arc centred on (lat, lon), heading th (0 = east, + = north), length L (radians), radius r */
    const _p = [0, 0, 0], _d = [0, 0, 0];
    function gcArc(B, lat, lon, th, L, r, n, col, k0, k1, a) {
      const la = lat * DEG, lo = lon * DEG, sl = Math.sin(la), cl = Math.cos(la), so = Math.sin(lo), co = Math.cos(lo), ct = Math.cos(th), st = Math.sin(th);
      _p[0] = so * cl; _p[1] = sl; _p[2] = co * cl;
      _d[0] = co * ct - so * sl * st; _d[1] = cl * st; _d[2] = -so * ct - co * sl * st;
      const px0 = _p[0], py0 = _p[1], pz0 = _p[2], dx = _d[0], dy = _d[1], dz = _d[2];
      poly(B, n, (u, o) => { const x = (u - 0.5) * L, c = Math.cos(x), s = Math.sin(x); o[0] = (px0 * c + dx * s) * r; o[1] = (py0 * c + dy * s) * r; o[2] = (pz0 * c + dz * s) * r; }, col, k0, k1, a, 0, 1, -1, true);
    }
    /* the candle's heading: the vector (wick balance, body). Up body = north, down = south, a longer upper wick tips it east, a longer
     * lower wick west, so the arcs point every way the candles did */
    const heading = (o, h, l, c) => Math.atan2(c - o, h + l - o - c + 1e-6);

    const B = Buf();
    const span = Math.max(1, M.hi - M.lo), LAT0 = -48, LAT1 = 66;
    const latOf = (p) => LAT0 + ((LAT1 - LAT0) * (p - M.lo)) / span;
    const key = (t) => (M.t1 > M.t0 ? (t - M.t0) / (M.t1 - M.t0) : 1);
    const step = lite ? 2 : 1, dim = lite ? 1 : 0.8;
    const r95 = pctl(m1.map((b) => b.h - b.l), 0.95), v95 = pctl(m1.map((b) => b.v || 0), 0.97);

    /* 1. every minute: a short arc where the sun stood at noon, latitude = price, length = range */
    for (let i = 0; i < NB; i += step) {
      const b = m1[i], si = b._si; if (si < 0) continue;
      const rg = Math.max(0.25, b.h - b.l), k = key(b.t);
      gcArc(B, latOf((b.h + b.l) / 2), sunLon(b.t), heading(b.o, b.h, b.l, b.c), Math.min(30, 2.5 + rg * 0.85) * DEG, 1.0,
        lite ? 3 : 4, mix(COL[si], CR, 0.25), k, k + 0.004, Math.min(0.7, 0.14 + 0.5 * Math.pow(rg / r95, 0.7)) * dim);
    }
    /* 1b. the web: every minute also casts one long, dim great circle through its spot along the same heading (reach = the contracts
     * that minute, brightness = its range), so the 24 h knit the whole sphere into the reference's ball of crossing arcs; busier minutes
     * sit a touch further out (the layered shells) */
    for (let i = 0; i < NB; i += step) {
      const b = m1[i], si = b._si; if (si < 0) continue;
      const rg = Math.max(0.25, b.h - b.l), k = key(b.t), vv = Math.min(1, (b.v || 0) / v95);
      gcArc(B, latOf((b.h + b.l) / 2), sunLon(b.t), heading(b.o, b.h, b.l, b.c), (26 + 104 * Math.pow(vv, 0.6)) * DEG, SESS[si].shell + 0.022 * vv - 0.008,
        lite ? 7 : 8, mix(COL[si], CR, 0.55), k, k + 0.03, (0.03 + 0.095 * Math.pow(Math.min(1, rg / r95), 0.6)) * (lite ? 1.25 : 1));
    }
    /* 2. every 5 minutes: a long arc on its session's shell, length = volume */
    const bk = [];
    for (const b of m1) {
      if (b._si < 0) continue;
      const q = Math.floor(b.t / 300); let x = bk.length ? bk[bk.length - 1] : null;
      if (!x || x.q !== q) { x = { q, t0: b.t, t1: b.t, o: b.o, h: b.h, l: b.l, c: b.c, v: 0, si: b._si }; bk.push(x); }
      x.t1 = b.t; x.h = Math.max(x.h, b.h); x.l = Math.min(x.l, b.l); x.c = b.c; x.v += b.v || 0;
    }
    const bv = pctl(bk.map((x) => x.v), 0.97), br = pctl(bk.map((x) => x.h - x.l), 0.95);
    for (const x of bk) {
      const rg = Math.max(0.5, x.h - x.l), k = key(x.t0);
      gcArc(B, latOf(x.c), sunLon((x.t0 + x.t1) / 2), heading(x.o, x.h, x.l, x.c), 0.5 + 2.9 * Math.pow(Math.min(1, x.v / bv), 0.65), SESS[x.si].shell,
        lite ? 12 : 20, mix(COL[x.si], CR, 0.5), k, k + 0.05, (0.035 + 0.13 * Math.pow(Math.min(1, rg / br), 0.6)) * dim);
    }
    /* 3. the hand-offs: arcs from each session's centres to the next session's, one per 5 points it moved */
    const maxR = Math.max(1, ...M.segs.map((s) => s.range)), VA = [0, 0, 0], VB = [0, 0, 0];
    for (const S of M.segs) {
      const ns = (S.si + 1) % 3, src = SESS[S.si].cities, dst = SESS[ns].cities;
      const cnt = Math.max(3, Math.round(S.range / (lite ? 10 : 5))), share = S.done ? 1 : Math.max(0.06, S.prog), k0 = key(S.t1) - 0.03, a0 = (0.045 + 0.11 * (S.range / maxR)) * dim;
      for (let j = 0; j < cnt; j++) {
        const A = CITY[src[j % src.length]], Z = CITY[dst[(j + Math.floor(j / src.length)) % dst.length]];
        const ja = rnd() * Math.PI * 2, jr = Math.sqrt(rnd()) * 9, jb = rnd() * Math.PI * 2, jq = Math.sqrt(rnd()) * 9;
        sph(A.lat + Math.cos(ja) * jr, A.lon + Math.sin(ja) * jr / Math.cos(A.lat * DEG), 1, VA);
        sph(Z.lat + Math.cos(jb) * jq, Z.lon + Math.sin(jb) * jq / Math.cos(Z.lat * DEG), 1, VB);
        const dot = Math.max(-1, Math.min(1, VA[0] * VB[0] + VA[1] * VB[1] + VA[2] * VB[2])), om = Math.acos(dot), so = Math.sin(om) || 1e-4;
        const hgt = 0.012 + 0.085 * (om / Math.PI) * (0.4 + 1.2 * rnd()), ax = VA[0], ay = VA[1], az = VA[2], bx = VB[0], by = VB[1], bz = VB[2];
        poly(B, lite ? 12 : 16, (u, o) => {
          const s = u * share, wa = Math.sin((1 - s) * om) / so, wb = Math.sin(s * om) / so, e = 1 + hgt * Math.sin(Math.PI * s);
          o[0] = (ax * wa + bx * wb) * e; o[1] = (ay * wa + by * wb) * e; o[2] = (az * wa + bz * wb) * e;
        }, COL[S.si], k0, k0 + 0.08 * share, a0 * (0.75 + 0.5 * rnd()), 0, share, rnd(), true);
      }
    }
    if (!has) {   // waiting for data: only a faint graticule (structure, no numbers)
      const g = rgb(0x6f8a78);
      for (let lo = -180; lo < 180; lo += 15) poly(B, 36, (u, o) => sph(-84 + 168 * u, lo, 1, o), g, 0, 0, 0.12, 0, 1, -1, true);
      for (let la = -75; la <= 75; la += 15) poly(B, 72, (u, o) => sph(la, -180 + 360 * u, 1, o), g, 0, 0, 0.1, 0, 1, -1, false);
    }
    const globe = mesh(B, lineMat(1, 0.5, 1)); spin.add(globe);
    let nSeg = B.p.length / 6;

    /* 4. the city clusters: one dot per minute at the session's centres (round robin), size = contracts */
    const cp = [], cc = [], cs = [], ck = [], ca = [], cf = [], cnt = CITY.map(() => 0), cvol = CITY.map(() => 0), cfirst = CITY.map(() => 2), V = [0, 0, 0];
    for (let i = 0; i < NB; i += step) {
      const b = m1[i], si = b._si; if (si < 0) continue;
      const cl = SESS[si].cities, ci = cl[i % cl.length], j = cnt[ci]++, C0 = CITY[ci], vv = Math.pow(Math.min(1, (b.v || 0) / v95), 0.55);
      cvol[ci] += b.v || 0; if (cfirst[ci] > 1) cfirst[ci] = key(b.t);
      const rr = 0.7 * Math.sqrt(j + 0.5) * (lite ? 1.4 : 1), an = j * 2.39996;   // wide enough to read as a cluster of dots, not one white knot
      sph(C0.lat + rr * Math.cos(an), C0.lon + (rr * Math.sin(an)) / Math.cos(C0.lat * DEG), 1.006 + 0.02 * vv, V);
      cp.push(V[0], V[1], V[2]); cc.push(COL[si][0], COL[si][1], COL[si][2]); cs.push(1 + 2.2 * vv); ck.push(key(b.t)); ca.push(0.1 + 0.32 * vv); cf.push(0);
    }
    /* city halos (size = the contracts traded while that centre led) + the econ pins' heads, in the same draw */
    const maxCv = Math.max(1, ...cvol), hp = [], hc = [], hs = [], hk = [], ha = [], hf = [];
    CITY.forEach((C0, ci) => {
      if (!cvol[ci]) return; const w = Math.sqrt(cvol[ci] / maxCv), si = SESS.findIndex((s) => s.cities.includes(ci));
      sph(C0.lat, C0.lon, 1.01, V); hp.push(V[0], V[1], V[2]); hc.push(...COL[si]); hs.push(8 + 16 * w); hk.push(cfirst[ci]); ha.push(0.05 + 0.12 * w); hf.push(0);
    });
    /* 5. US economic events: pink pins on Washington / New York */
    const asofT = (D.room && D.room.asof_t) || M.t1 || 0;
    const evs = (D.econ || []).map((e) => ({ e, t: evT(e) })).filter((x) => x.t != null).sort((a, b) => a.t - b.t).slice(0, 14);
    const next = evs.find((x) => x.t >= asofT) || null, PK = rgb(PINK), pinB = Buf(), pinTop = new THREE.Vector3();
    const usedAt = [0, 0, 0, 0, 0, 0, 0, 0];
    for (const x of evs) {
      const ci = eventCity(x.e), j = usedAt[ci]++, C0 = CITY[ci], an = j * 2.4 + (ci === 7 ? 0.8 : 0), rr = j ? 0.9 + 0.55 * Math.sqrt(j) : 0;
      const lat = C0.lat + rr * Math.cos(an), lon = C0.lon + (rr * Math.sin(an)) / Math.cos(C0.lat * DEG);
      const hgt = /high/i.test(x.e.impact) ? 0.19 : /med/i.test(x.e.impact) ? 0.13 : 0.085, fut = x.t >= asofT, isN = x === next;
      sph(lat, lon, 1.0, VA); sph(lat, lon, 1 + hgt, VB);
      const ax = VA[0], ay = VA[1], az = VA[2], bx = VB[0], by = VB[1], bz = VB[2];
      poly(pinB, 6, (u, o) => { o[0] = ax + (bx - ax) * u; o[1] = ay + (by - ay) * u; o[2] = az + (bz - az) * u; }, PK, 0.9, 0.95, fut ? (isN ? 1 : 0.7) : 0.3, 0, 1, -1, false);
      hp.push(VB[0], VB[1], VB[2]); hc.push(...PK); hs.push(isN ? 11 : fut ? 6 : 4); hk.push(0.92); ha.push(fut ? 1 : 0.45); hf.push(isN ? 1 : 0);
      if (isN) pinTop.set(VB[0], VB[1], VB[2]);
    }
    if (pinB.p.length) { spin.add(mesh(pinB, lineMat(1, 0.25, 0))); nSeg += pinB.p.length / 6; }
    const ptsGeo = (p, c, s, k, a, f) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(p), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(c), 3));
      g.setAttribute('aSize', new THREE.BufferAttribute(new Float32Array(s), 1)); g.setAttribute('aK', new THREE.BufferAttribute(new Float32Array(k), 1));
      g.setAttribute('aA', new THREE.BufferAttribute(new Float32Array(a), 1)); g.setAttribute('aP', new THREE.BufferAttribute(new Float32Array(f), 1));
      return g;
    };
    if (cp.length) { const o = new THREE.Points(ptsGeo(cp, cc, cs, ck, ca, cf), ptMat(H.dotTex(), 0.9, 0.18)); o.frustumCulled = false; spin.add(o); }
    if (hp.length) { const o = new THREE.Points(ptsGeo(hp, hc, hs, hk, ha, hf), ptMat(H.glowTex(), 1, 0.15)); o.frustumCulled = false; spin.add(o); }

    /* 6. the sun meridian: sweeps west through the 24 h during the replay, then rests where the newest bar's sun stood */
    const swB = Buf();
    poly(swB, 40, (u, o) => sph(-80 + 160 * u, 0, 1.045, o), mix(rgb(0xd6ffe6), CR, 0.3), 0, 0, 0.9, 0, 1, -1, true);
    const sweepMat = lineMat(0.8, 0.3, 0), sweep = new THREE.Group(); sweep.add(mesh(swB, sweepMat)); spin.add(sweep);

    /* 7. the rim: one camera-facing ring per hour (one merged draw per globe); further out = a bigger hour, brighter = more contracts */
    const hours = [];
    for (const b of m1) {
      if (b._si < 0) continue;
      const q = Math.floor(b.t / 3600); let x = hours.length ? hours[hours.length - 1] : null;
      if (!x || x.q !== q) { x = { q, t0: b.t, h: b.h, l: b.l, v: 0, si: b._si }; hours.push(x); }
      x.h = Math.max(x.h, b.h); x.l = Math.min(x.l, b.l); x.v += b.v || 0;
    }
    /* each hour is a partial arc round the limb, not a closed circle (the reference's rim is a band of many unclosed arcs): it sits at
     * its ET hour on a clock face (midnight at the top, 6 AM right, noon bottom, 6 PM left), reaches further round the more contracts
     * traded, sits further out the bigger the hour's range */
    const rings = [], RS = lite ? 96 : 160;
    const addRings = (list, center, rad) => {
      const b = Buf();
      for (const r of list) {
        const n = Math.max(10, Math.round((RS * r.span) / (Math.PI * 2)));
        poly(b, n, (u, o) => { const a = r.a0 + (u - 0.5) * r.span; o[0] = Math.cos(a) * r.r; o[1] = Math.sin(a) * r.r; o[2] = 0; }, r.col, r.k, r.k, r.a, 0, 1, -1, r.span < 6);
      }
      if (!b.p.length) return;
      const m = mesh(b, lineMat(1, 1, 0)); scene.add(m); rings.push({ m, center, rad }); nSeg += b.p.length / 6;
    };
    const hourRings = (list, r0, dr, kOff) => {
      const mr = Math.max(1, ...list.map((x) => x.h - x.l)), mv = Math.max(1, ...list.map((x) => x.v));
      return list.map((x) => ({ r: r0 + dr * ((x.h - x.l) / mr), col: mix(COL[x.si], CR, 0.45), a: (0.06 + 0.2 * Math.sqrt(x.v / mv)) * dim, k: kOff ? key(x.t0) : 0,
        a0: Math.PI / 2 - (Math.floor(etMin(x.t0) / 60) + 0.5) * (Math.PI / 12), span: 0.9 + 3.4 * Math.sqrt(x.v / mv) }));
    };
    const GC = new THREE.Vector3();
    addRings(has ? hourRings(hours, 0.976, 0.05, true) : [{ r: 1, col: CR, a: 0.15, k: 0, a0: 0, span: Math.PI * 2 }], GC, 1.05);
    /* 8. the faint body haze */
    const haze = (col, op, sc) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: H.glowTex(), color: col, transparent: true, opacity: op, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending })); sp.scale.set(sc, sc, 1); return sp; };
    root.add(haze(0x101c14, 0.7, 3.3));
    /* the warm core (the reference's dim red inner sphere), tinted by the session that moved NQ most */
    const bigS = M.pick.filter(Boolean).reduce((a, b) => (!a || b.range > a.range ? b : a), null);
    if (bigS) root.add(haze([0x2c0c14, 0x0c2a16, 0x2a241c][bigS.si], 0.75, 2.2));

    /* 9. the three session globes around it: size = points moved, each made of its own minutes */
    const SAT = [   // phone (p) and wide screen (q) spots: on a desktop the HUD sits bottom-left, so no globe goes there
      { p: [1.1, -0.18, -0.55], q: [1.12, -0.32, -0.55], side: 'left', lab: [-0.62, 0.66], hz: 0x2a0c14 },
      { p: [-1.02, 0.98, -0.85], q: [-0.98, 0.8, -0.85], side: 'right', lab: [0.52, 0.6], hz: 0x0b2614 },
      { p: [-1.04, -0.6, 0.05], q: [0.98, 0.95, -1.1], side: 'right', lab: [0.62, 0.5], hz: 0x22201a },
    ];
    const sats = [];
    SESS.forEach((s, si) => {
      const S = M.pick[si]; if (!S) return;
      const rs = 0.2 + 0.42 * (S.range / maxR), SB = Buf(), sp = Math.max(1, S.range), sl = (p) => -46 + (110 * (p - S.lo)) / sp;
      for (let i = S.i0; i <= S.i1; i += step) {
        const b = m1[i]; if (b._si !== si) continue;
        const rg = Math.max(0.25, b.h - b.l), k = key(b.t), lon = -180 + (360 * sessPos(si, etMin(b.t))) / s.len;
        gcArc(SB, sl((b.h + b.l) / 2), lon, heading(b.o, b.h, b.l, b.c), Math.min(30, Math.max(2, rg * 1.1)) * DEG, 1, 3, COL[si], k, k + 0.004, Math.min(0.9, 0.18 + 0.6 * Math.pow(rg / r95, 0.7)));
      }
      for (const x of bk) {
        if (x.si !== si || x.t0 < S.t0 || x.t0 > S.t1) continue;
        const rg = Math.max(0.5, x.h - x.l), k = key(x.t0), lon = -180 + (360 * sessPos(si, etMin(x.t0))) / s.len;
        gcArc(SB, sl(x.c), lon, heading(x.o, x.h, x.l, x.c), 0.8 + 4.2 * Math.pow(Math.min(1, x.v / bv), 0.65), 1, lite ? 10 : 16, mix(COL[si], CR, 0.4), k, k + 0.05, 0.1 + 0.3 * Math.pow(Math.min(1, rg / br), 0.6));
      }
      const g = new THREE.Group(); g.scale.setScalar(rs);
      const smat = lineMat(0.7, 0.3, 0.7); g.add(mesh(SB, smat)); root.add(g); nSeg += SB.p.length / 6;
      const hz = haze(SAT[si].hz, 0.55, rs * 3.2); root.add(hz);
      const C = new THREE.Vector3(); addRings(hourRings(hours.filter((x) => x.si === si && x.t0 >= S.t0 - 3600 && x.t0 <= S.t1), 0.965 * rs, 0.06 * rs, true), C, rs * 1.03);
      sats.push({ si, g, hz, rs, C, r0: si * 1.7, mat: smat });
    });

    /* labels: the three sessions (on their globes) + the next US event (on its pin) */
    const L = [];
    for (const st of sats) {
      const S = M.pick[st.si];
      L.push({ h: ctx.label(`${SESS[st.si].name} · ${H.int(S.range)} pts${S.done ? '' : ` to ${H.et(S.t1)}`}`, { side: SAT[st.si].side }), st });
    }
    let evL = null, evLeft = false;
    if (next && has) {   // "next" is measured from the bars' own time: without bars it could tag an event that is already past
      const z = Math.floor((next.t + etOff(next.t)) / DAY), hm = /^(\d{1,2}):(\d{2})$/.exec(next.e.time), h12 = ((+hm[1] + 11) % 12) + 1;
      const ttl = String(next.e.title).replace(/\s*\(.*?\)\s*/g, ' ').replace(/\s+[mqy]\/[mqy]$/i, '').replace(/^Speech:\s*/i, 'Fed: ').trim();
      evL = ctx.label(`US ${WD[wday(z)]} ${h12}:${hm[2]} ${+hm[1] < 12 ? 'AM' : 'PM'} · ${ttl.length > 24 ? ttl.slice(0, 23) + '…' : ttl}`, { side: 'right', cls: 'is-dim' });
    }

    /* composition: the globe in the upper ~60% on a phone, right of the HUD on a desktop */
    const base = { d: 5, x: 0, y: 0.7, w: ctx.w }, T25 = Math.tan(25 * DEG);
    function layout(w, h) {
      const a = w / h; let rpx, cx, cy; base.w = w;
      if (a < 0.8) { rpx = 0.5 * w; cx = 0.5 * w; cy = 0.335 * h; }
      else if (a < 1.25) { rpx = 0.34 * Math.min(w, h); cx = 0.55 * w; cy = 0.38 * h; }
      else { rpx = 0.37 * h; cx = 0.6 * w; cy = 0.48 * h; }
      base.d = h / 2 / (rpx * T25); base.x = ((cx / w) * 2 - 1) * base.d * T25 * a; base.y = (1 - (cy / h) * 2) * base.d * T25;
      /* the same lines on a smaller globe stack more per pixel (additive): a phone-sized globe draws them fainter so the New York open
       * stays a web of lines instead of a white blur (desktop = 1) */
      const dens = H.clamp(rpx / 330, 0.68, 1); globe.material.uniforms.uOpacity.value = dens;
      for (const s of sats) { const q = a >= 1.25 ? SAT[s.si].q : SAT[s.si].p; s.g.position.set(q[0], q[1], q[2]); s.hz.position.copy(s.g.position); s.mat.uniforms.uOpacity.value = 0.7 * dens; }
    }
    layout(ctx.w, ctx.h);

    /* the view: from about 46 N over the middle of the seven futures centres at t = 3 s (the longitude opposite the widest gap between
     * them, the Pacific: about 32 E), so Asia, Europe and the US pins all face the camera at once, turning the way the earth does */
    const lons = CITY.slice(0, 7).map((c) => ((c.lon % 360) + 360) % 360).sort((a, b) => a - b);
    let gapAt = 0, gap = -1;
    lons.forEach((l, i) => { const nx = i + 1 < lons.length ? lons[i + 1] : lons[0] + 360; if (nx - l > gap) { gap = nx - l; gapAt = l + gap / 2; } });
    const focus = ((gapAt + 360) % 360) - 180;   // the opposite side of the gap, in -180..180
    const W = 0.05, TILT = 0.8, phi0 = -focus * DEG - W * 3;
    const tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3(), cam = new THREE.Vector3();
    scene.userData.stats = { segs: nSeg, pts: (cp.length + hp.length) / 3 };   // perf check: window.DR.S.built

    return {
      scene, camera, bloom: { strength: 0.6, radius: 0.45, threshold: 0.42 },
      resize(w, h) { layout(w, h); },
      update(t) {
        U.t.value = t;
        const ck = has ? H.easeInOut(H.clamp(t / 2.2, 0, 1)) * 1.06 : 1.06;
        U.clock.value = ck; U.head.value = has ? 1 - H.smooth(2.0, 2.6, t) : 0;
        const k = 1.14 - 0.27 * H.easeOut(t / 6.5) + 0.008 * Math.sin(t * 0.4);   // the reference's slow push-in
        camera.position.set(0.05 * Math.sin(t * 0.3), 0.03 * Math.sin(t * 0.23), base.d * k);
        root.position.set(base.x * k, base.y * k, 0);
        tilt.rotation.x = TILT + 0.03 * Math.sin(t * 0.21);
        spin.rotation.y = phi0 + W * t;
        sweep.rotation.y = (has ? sunLon(M.t0 + (M.t1 - M.t0) * Math.min(1, ck)) : 0) * DEG;
        sweepMat.uniforms.uOpacity.value = has ? 0.9 * (1 - H.smooth(2.0, 2.8, t)) : 0;   // only the replay's sun line; at rest it would be one stray line
        for (const s of sats) { s.g.rotation.y = s.r0 + t * (s.si % 2 ? -0.09 : 0.07); s.g.rotation.x = 0.35 + 0.08 * Math.sin(t * 0.2 + s.si); }
        scene.updateMatrixWorld(); camera.updateMatrixWorld();   // labels project with this frame's camera (the film jumps)
        GC.copy(root.position);
        for (const s of sats) s.C.copy(root.position).add(s.g.position);
        cam.copy(camera.position);
        for (const r of rings) {
          tmp.subVectors(cam, r.center); const Dd = Math.max(r.rad * 1.01, tmp.length());
          tmp.multiplyScalar(1 / Dd);
          r.m.position.copy(r.center).addScaledVector(tmp, (r.rad * r.rad) / Dd);
          r.m.scale.setScalar(Math.sqrt(Math.max(0, 1 - (r.rad / Dd) ** 2)));   // radii are baked in
          r.m.lookAt(cam); r.m.updateMatrixWorld();
        }
        for (const l of L) {
          const s = l.st, lab = SAT[s.si].lab;
          l.h.v.set(s.C.x + lab[0] * s.rs, s.C.y + lab[1] * s.rs, s.C.z); l.h.show(t > 1.0 + s.si * 0.15);
        }
        if (evL) {
          spin.localToWorld(tmp.copy(pinTop)); evL.v.copy(tmp);
          const fx = tmp.x - GC.x, fy = tmp.y - GC.y, fz = tmp.z - GC.z, cx = cam.x - GC.x, cy = cam.y - GC.y, cz = cam.z - GC.z;
          const f = (fx * cx + fy * cy + fz * cz) / (Math.hypot(fx, fy, fz) * Math.hypot(cx, cy, cz) || 1);
          evL.show(t > 1.6 && f > 0.25);
          /* the tag's text points away from the globe (clear of the session tags on it), but never off the screen's edge */
          const pn = tmp.project(camera).x, gn = tmp2.copy(GC).project(camera).x, sx = ((pn + 1) / 2) * base.w;
          let left = pn < gn;
          if (left && sx < 270) left = false; else if (!left && sx > base.w - 270) left = true;
          if (left !== evLeft) { evLeft = left; evL.el.classList.toggle('is-left', left); }
        }
      },
    };
  },
};
