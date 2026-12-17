/* 03 Order flow (reference edit: "JEV Trading Desk", the pink hourglass vortex beside an evidence-matrix heat map, 1.7-2.2 s).
 * REAL DATA (nq/of_strip.json: the footprint of the newest recorded day, RTH 5-minute bars, each with 2-point cells [price, buy lots, sell lots]):
 *  - every swirl line is a slice of traded volume (one line per ~400 lots of one cell): aggressive buying on the top bowl, aggressive selling
 *    on the bottom skirt, so line density = volume and a line's brightness = its cell's size. Lines start at the rim and wind about one turn
 *    into the waist (near-circular grooves out wide, steep at the neck, like the reference whirlpool).
 *  - around the vortex = the day in volume time: each bar owns a slice of the circle as wide as its volume (the open is a wide slice, lunch thin).
 *  - top lines whiten where buyers beat sellers in that cell; bottom lines deepen to red where sellers did.
 *  - the waist = the day's most-traded price (POC); the speckled disc inside it = the day's volume profile seen from above (centre = POC).
 *  - the silk body = the same volume blurred into a surface (one density texture); light and particles run down the lines into the waist;
 *    the sparkle at each rim sits where each line starts (the same volume slices).
 *  - spin: the side that won the day sets the direction, net delta / volume sets the speed.
 *  - heat map (right) = the footprint cells summed into 1-hour x price blocks: pink to white = buyers won the block, grey to deep red = sellers,
 *    dark = no trade there; the lit column = the hour facing you on the top rim.
 *  - labels: the bar with the most buying, the bar with the most selling, the busiest price, the day's strongest absorption. */
const TAU = Math.PI * 2;
/* the hourglass: waist radius, top / bottom rim radius and height, flare (linear share + power), twist (rad) and its power */
const SH = { RW: 1.2, RT: 4.1, RB: 4.4, HT: 1.55, HB: 1.35, LIN: 0.12, Q: 3.3, TW: 6.2, GP: 2.0 };
const HE = 0.62;                                   // line sampling: h = h0 (1-u)^HE, between even-in-angle (0.5) and even-in-height (1)
const EL = 0.43;                                   // camera elevation (rad): the reference looks into the bowl from ~25 degrees
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const memo = new WeakMap();

function dow(y, m, d) { const t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]; if (m < 3) y -= 1; return (y + Math.floor(y / 4) - Math.floor(y / 100) + Math.floor(y / 400) + t[m - 1] + d) % 7; }

/* the footprint day, summed once per source object */
function prep(D) {
  const S = D && D.ofStrip;
  if (!S || typeof S !== 'object') return null;
  if (memo.has(S)) return memo.get(S);
  const bars = (Array.isArray(S.bars) ? S.bars : []).filter((b) => b && Array.isArray(b.cells) && b.cells.length);
  if (!bars.length) { memo.set(S, null); return null; }
  const bucket = +S.bucket > 0 ? +S.bucket : 2;
  let buy = 0, sell = 0, hi = -Infinity, lo = Infinity, maxCell = 1, run = 0;
  const vp = new Map(), bv = [], cum = [], bd = [];
  let ab = null;                                                   // the day's strongest absorption (largest absorbed delta)
  bars.forEach((b, i) => {
    let s = 0, d = 0;
    for (const c of b.cells) {
      const B = Math.max(0, +c[1] || 0), A = Math.max(0, +c[2] || 0), px = +c[0];
      buy += B; sell += A; s += B + A; d += B - A;
      if (isFinite(px)) { vp.set(px, (vp.get(px) || 0) + B + A); hi = Math.max(hi, px + bucket); lo = Math.min(lo, px); }
      maxCell = Math.max(maxCell, B, A);
    }
    cum.push(run); bv.push(s); run += s; bd.push(isFinite(+b.d) ? +b.d : d);
    for (const a of (Array.isArray(b.abs) ? b.abs : [])) {
      if (a && isFinite(+a.px) && isFinite(+a.dz) && (!ab || Math.abs(+a.dz) > Math.abs(ab.dz))) ab = { i, px: +a.px, dz: +a.dz, who: String(a.who || '') };
    }
  });
  if (!(run > 0) || !isFinite(hi) || !isFinite(lo)) { memo.set(S, null); return null; }
  let poc = lo, pv = -1;
  for (const [px, v] of vp) if (v > pv) { pv = v; poc = px; }
  let iBuy = 0, iSell = 0;
  bd.forEach((d, i) => { if (d > bd[iBuy]) iBuy = i; if (d < bd[iSell]) iSell = i; });
  const delta = bd.reduce((a, b) => a + b, 0);
  const pocC = poc + bucket / 2, maxDist = Math.max(bucket, hi - pocC, pocC - lo);
  /* heat map blocks: 1 hour (12 five-minute bars) x a round price band, about 8 rows (the reference's big-square evidence matrix) */
  const span = Math.max(bucket, hi - lo), want = span / 8;
  const band = [5, 10, 20, 25, 50, 75, 100, 150, 200, 250, 500, 1000].find((x) => x >= want) || Math.ceil(want / 1000) * 1000;
  const lo0 = Math.floor(lo / band) * band, rows = Math.max(1, Math.min(16, Math.ceil((hi - lo0) / band)));
  const per = 12, cols = Math.max(1, Math.ceil(bars.length / per));
  const gb = new Float64Array(cols * rows), gs = new Float64Array(cols * rows);
  bars.forEach((b, i) => {
    const ci = Math.floor(i / per);
    for (const c of b.cells) {
      const ri = Math.max(0, Math.min(rows - 1, Math.floor((+c[0] - lo0) / band)));
      gb[ri * cols + ci] += Math.max(0, +c[1] || 0); gs[ri * cols + ci] += Math.max(0, +c[2] || 0);
    }
  });
  const md = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(S.day || ''));
  const dayTxt = md ? `${WD[dow(+md[1], +md[2], +md[3])]} ${MON[+md[2] - 1]} ${+md[3]}` : (S.day ? String(S.day) : 'The newest day');
  const P = { bars, n: bars.length, bucket, buy, sell, vol: run, delta, poc, pocC, maxDist, hi, lo, maxCell, bv, cum, bd, iBuy, iSell, ab,
    grid: { cols, rows, band, lo0, gb, gs, per }, dayTxt, paper: !!S.paper };
  memo.set(S, P);
  return P;
}

export default {
  id: 'vortex', kicker: 'NQ / Footprint', title: 'Order flow', accent: 'pink',
  hud(D) {
    const P = prep(D), H = D.H;
    if (!P) return { caption: 'Footprint: waiting for data.', nums: [] };
    const head = P.paper ? `${P.dayTxt}, the recorded paper day: ` : `${P.dayTxt}: `;
    const won = P.delta === 0 ? 'buyers and sellers came out even' : `${P.delta < 0 ? 'sellers' : 'buyers'} won by ${H.int(Math.abs(P.delta))} contracts`;
    return {
      caption: `${head}${won}. The top swirl is buying, the bottom is selling; the bright waist is the busiest price.`,
      nums: [
        { v: (P.delta > 0 ? '+' : '') + H.int(P.delta), k: 'net delta', tone: P.delta > 0 ? 'up' : P.delta < 0 ? 'down' : '' },
        { v: H.int(P.poc), k: 'most traded', tone: 'acc' },
        { v: P.vol >= 1e6 ? (P.vol / 1e6).toFixed(2) + 'M' : Math.round(P.vol / 1e3) + 'K', k: 'contracts' },
      ],
    };
  },
  build(ctx) {
    const { THREE, H, lite } = ctx, P = prep(ctx.D);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(44, ctx.w / ctx.h, 0.1, 200);
    scene.add(camera);
    const rnd = H.rng(303);
    const hand = P && P.delta < 0 ? -1 : 1;                       // the winner sets the spin (and the spiral's hand)
    const tw = SH.TW * hand;
    const omega = hand * (P ? 0.06 + 0.12 * Math.min(1, Math.abs(P.delta) / Math.max(1, 0.01 * P.vol)) : 0.05);
    const root = new THREE.Group(); scene.add(root);
    const topG = new THREE.Group(), botG = new THREE.Group(); root.add(topG, botG);
    const rad = (h, s) => { const R = s > 0 ? SH.RT : SH.RB; return SH.RW + (R - SH.RW) * (SH.LIN * h + (1 - SH.LIN) * Math.pow(h, SH.Q)); };
    const yOf = (h, s) => s * (s > 0 ? SH.HT : SH.HB) * h;
    const shapeU = () => ({ uRW: { value: SH.RW }, uRT: { value: SH.RT }, uRB: { value: SH.RB }, uHT: { value: SH.HT }, uHB: { value: SH.HB },
      uLin: { value: SH.LIN }, uQ: { value: SH.Q }, uTw: { value: tw }, uGp: { value: SH.GP } });
    const GL_SHAPE = `uniform float uRW, uRT, uRB, uHT, uHB, uLin, uQ, uTw, uGp;
      float rad(float h, float s){ float R = s > 0. ? uRT : uRB; return uRW + (R - uRW) * (uLin * h + (1. - uLin) * pow(max(h, 0.), uQ)); }
      float yOf(float h, float s){ return s * (s > 0. ? uHT : uHB) * h; }
      float phi(float h){ return uTw * pow(max(h, 0.), uGp); }`;
    const timed = [], owned = [];

    /* ---------------------------------------------------------------- the swirl lines: one per slice of a cell's buy / sell lots */
    /* a line runs from its rim point (h0) to the waist, sampled close to evenly in ANGLE (h = h0 (1-u)^HE), so the long near-circular
     * grooves out wide stay smooth and the steep neck still gets enough samples (no kinks) */
    const target = lite ? 600 : 1150, SEG = lite ? 20 : 32;
    const LPL = P ? Math.max(1, P.vol / target) : 1;
    const lines = [[], []];                                            // [top (buy), bottom (sell)]: [th0, h0, I, dom, ph]
    if (P) P.bars.forEach((b, i) => {
      for (const c of b.cells) {
        const B = Math.max(0, +c[1] || 0), A = Math.max(0, +c[2] || 0), tot = B + A, ds = tot ? (B - A) / tot : 0;
        for (let side = 0; side < 2; side++) {
          const lots = side ? A : B, n = Math.floor(lots / LPL + rnd());
          for (let k = 0; k < n; k++) lines[side].push([TAU * (P.cum[i] + rnd() * P.bv[i]) / P.vol, 0.93 + 0.07 * rnd(), 0.35 + 0.65 * Math.sqrt(lots / P.maxCell), side ? -ds : ds, rnd()]);
        }
      }
    });
    const NDEN = 128, den = new Float32Array(NDEN * 2), dom = new Float32Array(NDEN * 2);
    const COL = { top: [1.0, 0.3, 0.72], topW: [1.0, 0.7, 0.9], bot: [1.0, 0.22, 0.56], botR: [0.92, 0.08, 0.22], white: [1.0, 0.9, 0.97] };
    /* the side of each flare that faces you glows, the far side dims: you look INTO the top bowl and ONTO the bottom skirt */
    const GL_FACE = `uniform float uDimSide;
      float facing(vec3 p, float s){ float h = clamp(abs(p.y) / (s > 0. ? uHT : uHB), 0., 1.), th = atan(p.z, p.x);
        float R = s > 0. ? uRT : uRB, dy = s * (s > 0. ? uHT : uHB), dr = (R - uRW) * (uLin + (1. - uLin) * uQ * pow(max(h, 1e-3), uQ - 1.));
        vec3 nw = normalize(mat3(modelMatrix) * (s * vec3(cos(th) * dy, -dr, sin(th) * dy)));
        vec4 wp = modelMatrix * vec4(p, 1.); float f = dot(nw, normalize(cameraPosition - wp.xyz));
        return mix(uDimSide, 1., smoothstep(-.12, .12, -s * f)); }`;
    /* the top bowl hides the skirt behind it (a solid funnel, like the reference): a skirt point shows only when the ray from the camera
     * passes outside the bowl at every height, or down through the throat; behind the bowl it keeps a faint uOcc */
    const GL_OCC = `uniform float uOcc;
      float pen(vec3 c, vec3 w, float hk){ float l = (uHT * hk - c.y) / (w.y - c.y); vec2 q = c.xz + (w.xz - c.xz) * l; return rad(hk, 1.) - length(q); }
      float occl(vec3 w){ vec3 c = cameraPosition; float l0 = -c.y / (w.y - c.y);
        float thr = smoothstep(uRW * 1.05, uRW * .9, length(c.xz + (w.xz - c.xz) * l0));
        float M = max(max(pen(c, w, 1.), pen(c, w, .8)), max(max(pen(c, w, .6), pen(c, w, .4)), pen(c, w, .2)));
        return mix(uOcc, 1., max(thr, smoothstep(.15, -.15, M))); }`;
    const lineMat = (s) => new THREE.ShaderMaterial({
      uniforms: Object.assign(shapeU(), { uT: { value: 0 }, uRev: { value: 0 }, uOp: { value: (lite ? 1.3 : 1) * 0.12 }, uFlow: { value: 0.07 }, uS: { value: s }, uDimSide: { value: s > 0 ? 0.18 : 0.3 }, uOcc: { value: 0.1 } }),
      vertexShader: `${GL_SHAPE} ${GL_FACE} ${GL_OCC} uniform float uS; attribute vec3 aC; attribute vec2 aU; varying vec3 vC; varying float vU; varying float vPh;
        void main(){ vC = aC * facing(position, uS) * (uS < 0. ? occl((modelMatrix * vec4(position, 1.)).xyz) : 1.); vU = aU.x; vPh = aU.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
      fragmentShader: `uniform float uT, uRev, uOp, uFlow; varying vec3 vC; varying float vU; varying float vPh;
        void main(){ if (vU > uRev) discard;
          float p = fract(vPh + uT * uFlow * (.6 + .8 * vPh)), d = vU - p; d -= floor(d + .5);
          float comet = exp(-d * d * 900.) + .3 * exp(-max(0., -d) * 14.) * step(d, 0.) * step(-.2, d);
          float a = uOp * (.5 + 2.2 * comet) * smoothstep(0., .02, vU) * (1. + 1.3 * (1. - smoothstep(0., .06, vU))) * (1. + 1.8 * smoothstep(.8, 1., vU));
          gl_FragColor = vec4(vC * a, 1.); }`,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const lineObjs = [];
    for (let side = 0; side < 2; side++) {
      const s = side ? -1 : 1, Ls = lines[side], nv = Ls.length * SEG * 2;
      if (!nv) continue;
      const lp = new Float32Array(nv * 3), lc = new Float32Array(nv * 3), lu = new Float32Array(nv * 2), base = [0, 0, 0];
      let v = 0;
      for (const [th0, h0, I, dm, ph] of Ls) {
        const a = side ? COL.bot : COL.top, b = side ? COL.botR : COL.topW, w = Math.max(0, Math.min(1, dm * 4));
        for (let q = 0; q < 3; q++) base[q] = a[q] + (b[q] - a[q]) * w;
        const p0 = Math.pow(h0, SH.GP);
        for (let j = 0; j < SEG; j++) for (let e = 0; e < 2; e++) {
          const u = (j + e) / SEG, h = h0 * Math.pow(1 - u, HE), th = th0 + s * tw * (p0 - Math.pow(h, SH.GP)), r = rad(h, s), wz = Math.pow(u, 6) * 0.55;
          lp[v * 3] = Math.cos(th) * r; lp[v * 3 + 1] = yOf(h, s); lp[v * 3 + 2] = Math.sin(th) * r;
          for (let q = 0; q < 3; q++) lc[v * 3 + q] = (base[q] + (COL.white[q] - base[q]) * wz) * I;
          lu[v * 2] = u; lu[v * 2 + 1] = ph; v++;
        }
        const cw = (((th0 + s * tw * Math.pow(h0, SH.GP)) / TAU) % 1 + 1) % 1, bi = Math.floor(cw * NDEN) % NDEN;
        den[side * NDEN + bi] += I; dom[side * NDEN + bi] += I * dm;
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(lp, 3)); g.setAttribute('aC', new THREE.BufferAttribute(lc, 3)); g.setAttribute('aU', new THREE.BufferAttribute(lu, 2));
      const m = lineMat(s), obj = new THREE.LineSegments(g, m); obj.frustumCulled = false;
      (side ? botG : topG).add(obj); timed.push(m); lineObjs.push(obj);
    }

    /* ---------------------------------------------------------------- the silk: the same volume as a glowing body of fine grooves */
    const denData = new Uint8Array(NDEN * 4);
    for (let side = 0; side < 2; side++) {
      const src = den.subarray(side * NDEN, side * NDEN + NDEN), sm = new Float32Array(NDEN), dm = new Float32Array(NDEN);
      for (let i = 0; i < NDEN; i++) {            /* blur around the circle (7 bins) */
        let a = 0, b = 0, wsum = 0;
        for (let k = -3; k <= 3; k++) { const j = (i + k + NDEN) % NDEN, w = 4 - Math.abs(k); a += src[j] * w; b += dom[side * NDEN + j] * w; wsum += w; }
        sm[i] = a / wsum; dm[i] = a > 0 ? b / a : 0;
      }
      let mx = 1e-9; for (let i = 0; i < NDEN; i++) mx = Math.max(mx, sm[i]);
      for (let i = 0; i < NDEN; i++) {
        denData[i * 4 + side] = P ? Math.round(255 * Math.pow(sm[i] / mx, 0.5)) : 60;
        denData[i * 4 + 2 + side] = Math.round(255 * Math.max(0, Math.min(1, dm[i] * 4)));
      }
    }
    const denTex = new THREE.DataTexture(denData, NDEN, 1, THREE.RGBAFormat);
    denTex.wrapS = THREE.RepeatWrapping; denTex.magFilter = THREE.LinearFilter; denTex.minFilter = THREE.LinearFilter; denTex.needsUpdate = true;
    owned.push(denTex);
    const hazes = [];
    for (let side = 0; side < 2; side++) {
      const s = side ? -1 : 1, NT = lite ? 72 : 128, NH = lite ? 16 : 30;
      const pos = new Float32Array((NT + 1) * (NH + 1) * 3), uvh = new Float32Array((NT + 1) * (NH + 1) * 2), idx = [];
      for (let i = 0; i <= NT; i++) for (let j = 0; j <= NH; j++) {
        const k = i * (NH + 1) + j, a = (i / NT) * TAU, h = Math.pow(j / NH, 0.7), r = rad(h, s);
        pos[k * 3] = Math.cos(a) * r; pos[k * 3 + 1] = yOf(h, s); pos[k * 3 + 2] = Math.sin(a) * r; uvh[k * 2] = a; uvh[k * 2 + 1] = h;
      }
      for (let i = 0; i < NT; i++) for (let j = 0; j < NH; j++) { const a = i * (NH + 1) + j, b = a + NH + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aTH', new THREE.BufferAttribute(uvh, 2)); g.setIndex(idx);
      const m = new THREE.ShaderMaterial({
        uniforms: Object.assign(shapeU(), { uDen: { value: denTex }, uS: { value: s }, uN1: { value: lite ? 260 : 420 }, uN2: { value: lite ? 430 : 700 }, uOp: { value: 0 }, uBody: { value: 0 }, uT: { value: 0 }, uOcc: { value: 0.1 } }),
        vertexShader: `${GL_SHAPE} ${GL_OCC} attribute vec2 aTH; uniform float uS; varying vec2 vTH; varying vec3 vN; varying vec3 vV; varying float vO;
          void main(){ float th = aTH.x, h = aTH.y, R = uS > 0. ? uRT : uRB, dy = uS * (uS > 0. ? uHT : uHB);
            float dr = (R - uRW) * (uLin + (1. - uLin) * uQ * pow(max(h, 1e-3), uQ - 1.));
            vec3 n = normalize(vec3(cos(th) * dy, -dr, sin(th) * dy));
            vec4 mv = modelViewMatrix * vec4(position, 1.); vN = normalMatrix * n; vV = -mv.xyz; vTH = aTH;
            vO = uS < 0. ? occl((modelMatrix * vec4(position, 1.)).xyz) : 1.;
            gl_Position = projectionMatrix * mv; }`,
        fragmentShader: `${GL_SHAPE} uniform sampler2D uDen; uniform float uS, uN1, uN2, uOp, uBody, uT; varying vec2 vTH; varying vec3 vN; varying vec3 vV; varying float vO;
          float hash(float n){ return fract(sin(n * 12.9898) * 43758.5453); }
          float fam(float x, float N, float seed){ float w = max(fwidth(x), 1e-4), id = floor(x + .5), d = abs(x - id) / w;
            float b = .12 + .88 * pow(hash(mod(id, N) + seed), 3.);
            return mix(max(0., 1. - d * .85) * b, .3 * min(1., w), smoothstep(.3, .85, w)); }
          void main(){ float h = vTH.y, c = vTH.x + uS * phi(h);
            vec4 dd = texture2D(uDen, vec2(c / 6.2831853, .5));
            float den = uS > 0. ? dd.r : dd.g, dm = uS > 0. ? dd.b : dd.a;
            float x1 = c / 6.2831853 * uN1, x2 = (c + .37) / 6.2831853 * uN2 + .35 * sin(h * 6. + c * 3.);
            float l = fam(x1, uN1, 1.7) + .6 * fam(x2, uN2, 9.1);
            float fd = dot(normalize(uS * vN), normalize(vV)), side = mix(.32, 1., smoothstep(-.12, .12, -uS * fd));
            float nk = pow(1. - h, 2.5), fr = mix(min(3., 1. / max(.3, abs(fd))), min(7., 1. / max(.12, abs(fd))), nk) * side;
            float edge = (1. - smoothstep(.9, 1., h)) * smoothstep(0., .04, h);
            vec3 pink = uS > 0. ? mix(vec3(1., .3, .72), vec3(1., .66, .88), dm * .6) : mix(vec3(1., .22, .56), vec3(.92, .08, .22), dm * .7);
            vec3 col = mix(pink, vec3(1., .88, .96), pow(1. - h, 7.) * .55);
            float a = l * (.15 + .85 * den) * fr * edge * uOp;
            /* the body: a deep magenta glow over the surface (denser where more volume traded), brighter toward the neck */
            vec3 bodyC = uS > 0. ? vec3(.62, .1, .36) : vec3(.6, .08, .28);
            float body = (.25 + .75 * den) * min(3.2, .55 + .45 * fr) * side * edge * (1. + 2.6 * pow(1. - h, 3.)) * uBody;
            gl_FragColor = vec4((col * a + bodyC * body) * vO, 1.); }`,
        transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      });
      m.extensions = { derivatives: true };
      const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; (side ? botG : topG).add(mesh); hazes.push(m); timed.push(m);
    }

    /* ---------------------------------------------------------------- particles streaming down every line into the waist (and spraying at the lip) */
    const streams = [];
    for (let side = 0; side < 2; side++) {
      const s = side ? -1 : 1, Ls = lines[side], PK = lite ? 5 : 10, n = Ls.length * PK;
      if (!n) continue;
      const aP = new Float32Array(n * 4), aQ = new Float32Array(n * 4);
      let k = 0;
      for (const [th0, h0, I] of Ls) for (let q = 0; q < PK; q++, k++) {
        aP[k * 4] = th0 + (rnd() - 0.5) * 0.03; aP[k * 4 + 1] = h0; aP[k * 4 + 2] = s; aP[k * 4 + 3] = (q + rnd()) / PK;
        aQ[k * 4] = rnd(); aQ[k * 4 + 1] = rnd() * 2 - 1; aQ[k * 4 + 2] = 1.0 + 1.6 * rnd() * rnd(); aQ[k * 4 + 3] = I * (0.35 + 0.65 * rnd());
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
      g.setAttribute('aP', new THREE.BufferAttribute(aP, 4)); g.setAttribute('aQ', new THREE.BufferAttribute(aQ, 4));
      const m = new THREE.ShaderMaterial({
        uniforms: Object.assign(shapeU(), { uT: { value: 0 }, uFlow: { value: 0.045 }, uPx: { value: 1 }, uOp: { value: 0 }, uSpray: { value: 0.55 }, uDimSide: { value: 0.35 }, uOcc: { value: 0.1 } }),
        vertexShader: `${GL_SHAPE} ${GL_FACE} ${GL_OCC} attribute vec4 aP; attribute vec4 aQ; uniform float uT, uFlow, uPx, uOp, uSpray; varying float vA; varying vec3 vC;
          void main(){ float s = aP.z, h0 = aP.y, sp = uFlow * (.7 + .6 * fract(aP.w * 13.37));
            float u = fract(aP.w + uT * sp), h = h0 * pow(max(1. - u, 0.), ${HE.toFixed(3)}), th = aP.x + s * (phi(h0) - phi(h)), spr = smoothstep(.86, 1., u);
            float r = rad(h, s) + (aQ.x - .5) * .06 + uSpray * spr * spr * aQ.x * aQ.x;
            vec3 p = vec3(cos(th) * r, yOf(h, s) + aQ.y * .04 + s * .3 * spr * spr * aQ.x, sin(th) * r);
            vec4 mv = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv;
            vA = aQ.w * uOp * smoothstep(0., .08, u) * (1. - smoothstep(.95, 1., u)) * mix(facing(p, s), 1., spr) * (s < 0. ? occl((modelMatrix * vec4(p, 1.)).xyz) : 1.);
            vec3 pink = s > 0. ? vec3(1., .36, .76) : vec3(1., .26, .6);
            vC = mix(pink, vec3(1., .92, .97), smoothstep(.75, 1., u) * .6);
            gl_PointSize = max(1., aQ.z * uPx * (.8 + .9 * spr)); }`,
        fragmentShader: `varying float vA; varying vec3 vC;
          void main(){ vec2 q = gl_PointCoord - .5; float a = max(0., 1. - dot(q, q) * 4.); gl_FragColor = vec4(vC * a * a * vA, 1.); }`,
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      });
      H._px.add(m);                                                    // the core keeps uPx = device pixel ratio
      const pts = new THREE.Points(g, m); pts.frustumCulled = false; (side ? botG : topG).add(pts); streams.push(m); timed.push(m);
    }

    /* ---------------------------------------------------------------- rim sparkle: a glint where every line (volume slice) starts, twinkling */
    const sparks = [];
    for (let side = 0; side < 2; side++) {
      const s = side ? -1 : 1, Ls = lines[side], PK = lite ? 2 : 3, n = Ls.length * PK;
      if (!n) continue;
      const pos = new Float32Array(n * 3), aS = new Float32Array(n * 3);
      let k = 0;
      for (const [th0, h0, I] of Ls) for (let q = 0; q < PK; q++, k++) {
        const hh = Math.min(1, h0 + (rnd() - 0.6) * 0.06), th = th0 + (rnd() - 0.5) * 0.05, r = rad(hh, s) + (rnd() - 0.35) * 0.16;
        pos[k * 3] = Math.cos(th) * r; pos[k * 3 + 1] = yOf(hh, s) + (rnd() - 0.5) * 0.08; pos[k * 3 + 2] = Math.sin(th) * r;
        aS[k * 3] = rnd() * TAU; aS[k * 3 + 1] = 0.8 + 1.4 * rnd() * rnd(); aS[k * 3 + 2] = I * (0.3 + 0.7 * rnd());
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aS', new THREE.BufferAttribute(aS, 3));
      const m = new THREE.ShaderMaterial({
        uniforms: Object.assign(shapeU(), { uT: { value: 0 }, uPx: { value: 1 }, uOp: { value: 0 }, uS: { value: s }, uDimSide: { value: 0.4 }, uOcc: { value: 0.1 } }),
        vertexShader: `${GL_SHAPE} ${GL_FACE} ${GL_OCC} attribute vec3 aS; uniform float uT, uPx, uOp, uS; varying float vA;
          void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv;
            float tw = .45 + .55 * sin(uT * (1.3 + aS.y) + aS.x);
            vA = aS.z * uOp * tw * tw * facing(position, uS) * (uS < 0. ? occl((modelMatrix * vec4(position, 1.)).xyz) : 1.); gl_PointSize = max(1., aS.y * uPx * (.7 + .5 * tw)); }`,
        fragmentShader: `varying float vA;
          void main(){ vec2 q = gl_PointCoord - .5; float a = max(0., 1. - dot(q, q) * 4.); gl_FragColor = vec4(vec3(1., .78, .92) * a * a * vA, 1.); }`,
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      });
      H._px.add(m);
      const pts = new THREE.Points(g, m); pts.frustumCulled = false; (side ? botG : topG).add(pts); sparks.push(m); timed.push(m);
    }

    /* ---------------------------------------------------------------- the waist: the busiest price as a ring, the day's volume profile as a disc */
    const ringP = [], NR = 160;
    for (let i = 0; i < NR; i++) {
      const a = (i / NR) * TAU, b = ((i + 1) / NR) * TAU;
      ringP.push(Math.cos(a) * SH.RW, 0, Math.sin(a) * SH.RW, Math.cos(b) * SH.RW, 0, Math.sin(b) * SH.RW);
    }
    const ring = H.lines(new Float32Array(ringP), 0xfff0f6, { opacity: 0.4 }); root.add(ring);
    let disc = null;
    const discR = (px) => SH.RW * 0.94 * Math.pow(Math.min(1, Math.abs(px - P.pocC) / P.maxDist), 0.75);
    if (P) {
      const ND = lite ? 2500 : 6000, LPD = P.vol / ND, dp = [], dc = [];
      P.bars.forEach((b, i) => {
        for (const c of b.cells) {
          const B = Math.max(0, +c[1] || 0), A = Math.max(0, +c[2] || 0), tot = B + A, n = Math.floor(tot / LPD + rnd());
          const r0 = discR(+c[0] + P.bucket / 2), buyW = tot ? B / tot : 0.5;
          for (let k = 0; k < n; k++) {
            const rr = r0 + (rnd() - 0.5) * 0.03, th = TAU * (P.cum[i] + rnd() * P.bv[i]) / P.vol;
            dp.push(Math.cos(th) * rr, (rnd() - 0.5) * 0.03, Math.sin(th) * rr);
            const w = 0.55 + 0.45 * rnd();
            dc.push(w, w * (0.35 + 0.5 * buyW), w * (0.55 + 0.35 * buyW));
          }
        }
      });
      disc = H.points(new Float32Array(dp), new Float32Array(dc), lite ? 1.9 : 1.7, { opacity: 0 }); topG.add(disc);
    }

    /* ---------------------------------------------------------------- the heat map panel (camera space, top right): cells price x hour */
    const panel = new THREE.Group(); camera.add(panel);
    const PZ = 3, G = P ? P.grid : null;
    const bg = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: 0x060205, transparent: true, opacity: 0, depthTest: false, depthWrite: false }));
    bg.renderOrder = 20; panel.add(bg);
    const frame = H.lines(new Float32Array([-.5, -.5, 0, .5, -.5, 0, .5, -.5, 0, .5, .5, 0, .5, .5, 0, -.5, .5, 0, -.5, .5, 0, -.5, -.5, 0]), 0x8a3460, { opacity: 0, blending: THREE.NormalBlending });
    frame.material.depthTest = false; frame.renderOrder = 21; panel.add(frame);
    const rule = H.lines(new Float32Array([-.5, 0, 0, .5, 0, 0]), 0x5a2442, { opacity: 0, blending: THREE.NormalBlending });
    rule.material.depthTest = false; rule.renderOrder = 21; panel.add(rule);
    let cells = null, cellMat = null, title = null, gridTex = null;
    if (G) {
      const gd = new Uint8Array(G.cols * G.rows * 4);
      let gmax = 1; for (let i = 0; i < G.gb.length; i++) gmax = Math.max(gmax, G.gb[i] + G.gs[i]);
      const mixc = (a, b, k) => a.map((x, q) => x + (b[q] - x) * k);
      for (let i = 0; i < G.gb.length; i++) {
        const v = G.gb[i] + G.gs[i]; let c = [16, 7, 11];                  // no trade in this hour at this price: dark
        if (v > 0) {
          const vs = 0.42 + 0.58 * Math.sqrt(v / gmax), ds = (G.gb[i] - G.gs[i]) / v;
          if (ds > 0.01) c = mixc([236, 58, 140], [255, 228, 242], Math.min(1, (ds - 0.01) / 0.07));        // buyers won: hot pink -> white
          else if (ds < -0.01) c = mixc([132, 52, 72], [214, 22, 54], Math.min(1, (-ds - 0.01) / 0.07));   // sellers won: grey-red -> deep red
          else c = [168, 96, 124];                                                                          // even: dusty rose
          c = c.map((x) => Math.round(x * vs));
        }
        gd[i * 4] = c[0]; gd[i * 4 + 1] = c[1]; gd[i * 4 + 2] = c[2]; gd[i * 4 + 3] = 255;
      }
      gridTex = new THREE.DataTexture(gd, G.cols, G.rows, THREE.RGBAFormat);
      gridTex.magFilter = THREE.NearestFilter; gridTex.minFilter = THREE.NearestFilter; gridTex.needsUpdate = true; owned.push(gridTex);
      cellMat = new THREE.ShaderMaterial({
        uniforms: { uG: { value: gridTex }, uDim: { value: new THREE.Vector2(G.cols, G.rows) }, uCur: { value: -9 }, uRev: { value: 0 }, uOp: { value: 0 } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: `uniform sampler2D uG; uniform vec2 uDim; uniform float uCur, uRev, uOp; varying vec2 vUv;
          void main(){ vec2 g = vUv * uDim, c = floor(g), f = fract(g); vec2 m2 = step(vec2(.09), f) * step(f, vec2(.91));
            vec4 k = texture2D(uG, (c + .5) / uDim); float on = 1. - step(uRev * uDim.x, c.x);
            float cur = 1. - smoothstep(0., .6, abs(c.x + .5 - uCur));
            vec3 col = k.rgb * (1. + .55 * cur) + vec3(.12, .03, .07) * cur;
            gl_FragColor = vec4(col, m2.x * m2.y * on * uOp); }`,
        transparent: true, depthWrite: false, depthTest: false,
      });
      cells = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), cellMat); cells.renderOrder = 22; panel.add(cells);
      const tt = H.textTex(['FOOTPRINT', `${G.per * 5} MIN x ${G.band} PT`], { px: 34, weight: 600, colors: ['#ffd3e8', '#b98aa2'], pad: 2 });
      title = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tt.tex, transparent: true, opacity: 0, depthTest: false, depthWrite: false }));
      title.userData.aspect = tt.aspect; title.renderOrder = 22; panel.add(title);
    }

    /* ---------------------------------------------------------------- framing (phone: vortex up top, wider than the screen like the reference; desktop: centred, panel right) */
    const aim = new THREE.Vector3(0, 0, 0), PV = new THREE.Vector3();
    const LAY = { dist: 14, w: ctx.w, h: ctx.h, rect: [0, 0, 0, 0], hud: null };
    function px2cam(px, py) { PV.set((px / LAY.w) * 2 - 1, 1 - (py / LAY.h) * 2, 0.5).applyMatrix4(camera.projectionMatrixInverse); return PV.multiplyScalar(-PZ / PV.z); }
    function layout(w, h) {
      LAY.w = w; LAY.h = h;
      const a = w / h, portrait = a < 1;
      LAY.hud = portrait ? null : [0, h * 0.66, 670, h];                 // desktop: the HUD text block sits bottom left
      camera.fov = portrait ? 44 : 36; camera.aspect = a;
      const tanV = Math.tan((camera.fov * Math.PI) / 360), tanH = tanV * a, se = Math.sin(EL), ce = Math.cos(EL);
      const VWd = 2 * Math.max(SH.RT, SH.RB), VHt = SH.HT * ce + SH.RT * se + SH.HB * ce + SH.RB * se;
      const wantW = portrait ? 1.22 : 0.52, wantH = portrait ? 0.42 : 0.64;
      LAY.dist = Math.max(VWd / (wantW * 2 * tanH), VHt / (wantH * 2 * tanV));
      const cx = portrait ? 0.5 : 0.555, cy = portrait ? 0.335 : 0.4;
      camera.setViewOffset(w, h, (0.5 - cx) * w, (0.5 - cy) * h, w, h);
      camera.updateProjectionMatrix();
      if (!G) return;
      const pw = portrait ? Math.round(Math.min(132, w * 0.3)) : Math.round(Math.min(230, w * 0.15));
      const x0 = portrait ? w - 14 - pw : w - Math.max(56, w * 0.05) - pw, y0 = portrait ? 52 : Math.round(h * 0.16);
      const pad = Math.max(5, Math.round(pw * 0.05)), th = Math.round(pw * 0.25), gw = pw - 2 * pad, gh = (gw / G.cols) * G.rows, ph = pad + th + gh + pad;
      const upp = (2 * PZ * tanV) / h;                                // camera units per css px at the panel's depth
      const put = (o, x, y, sw, sh) => { const p = px2cam(x, y); o.position.set(p.x, p.y, -PZ); o.scale.set(sw * upp, sh * upp, 1); };
      put(bg, x0 + pw / 2, y0 + ph / 2, pw, ph); put(frame, x0 + pw / 2, y0 + ph / 2, pw, ph);
      put(rule, x0 + pw / 2, y0 + pad + th - 2, gw, 1);
      put(cells, x0 + pad + gw / 2, y0 + pad + th + gh / 2, gw, gh);
      const tH = th * 0.82, tW = tH * title.userData.aspect;
      put(title, x0 + pad + Math.min(tW, gw) / 2, y0 + pad + th / 2 - 2, Math.min(tW, gw), tH * Math.min(1, gw / tW));
      LAY.rect = [x0 - 6, y0 - 6, x0 + pw + 6, y0 + ph + 6];
    }
    layout(ctx.w, ctx.h);

    /* ---------------------------------------------------------------- labels: most buying bar (top rim), most selling bar (bottom rim), the POC, absorption */
    const Lb = [];
    let aTop0 = 0, aBot0 = 0;
    const midTh = (i) => (TAU * (P.cum[i] + 0.5 * P.bv[i])) / P.vol;
    if (P) {
      /* phase the two flares so the labelled bars sit back-left (top) and front-right (bottom) at t = 2 s; the spin then carries them */
      aTop0 = midTh(P.iBuy) - (Math.PI + (hand < 0 ? 0.62 : 1.02)) - omega * 2;   // it drifts right (sellers) or left (buyers)
      aBot0 = midTh(P.iSell) - (Math.PI / 2 - 0.55) - omega * 2;
      const fmt = (d) => (d > 0 ? '+' : '') + H.int(d);
      const mk = (txt, o, side) => Object.assign({ h: ctx.label(txt, side ? { side } : {}), tw: txt.length * 7.3 + 18, left: !!side }, o);
      if (P.bd[P.iBuy] > 0) Lb.push(mk(`${P.bars[P.iBuy].t} ${fmt(P.bd[P.iBuy])} delta`, { th: midTh(P.iBuy), s: 1, hh: 0.96 }));
      if (P.bd[P.iSell] < 0) Lb.push(mk(`${P.bars[P.iSell].t} ${fmt(P.bd[P.iSell])} delta`, { th: midTh(P.iSell), s: -1, hh: 0.96 }));
      Lb.push(mk(`POC ${H.int(P.poc)}`, { poc: true }, 'left'));
      /* the strongest absorption sits on the volume-profile disc: its bar's angle, its price's distance from the POC */
      if (P.ab) Lb.push(mk(`${P.bars[P.ab.i].t} absorbed ${H.int(P.ab.px)}`, { th: midTh(P.ab.i), ab: true, rr: discR(P.ab.px) }));
    }
    const tmp = new THREE.Vector3();
    function fits(L, sx, sy, R, lf) {
      const x0 = lf ? sx - 10 - L.tw : sx + 10, x1 = lf ? sx - 10 : sx + 10 + L.tw;
      return x0 > 4 && x1 < LAY.w - 4 && !hitRect(R, x0, x1, sy) && !hitRect(LAY.hud, x0, x1, sy);
    }
    function hitRect(Q, x0, x1, sy) { return !!Q && x1 > Q[0] && x0 < Q[2] && sy - 24 < Q[3] && sy - 2 > Q[1]; }
    const spinUp = (t) => -hand * 0.7 * Math.pow(1 - H.easeOut(t / 2.2), 1);
    const boxes = [];                                                  // tag boxes already placed this frame (no two tags overlap)
    for (let i = 0; i < 4; i++) boxes.push([0, 0, 0, 0, 0]);

    return {
      scene, camera, bloom: { strength: 1.0, radius: 0.6, threshold: 0.4 },
      resize(w, h) { layout(w, h); },
      dispose() { for (const o of owned) o.dispose(); },
      update(t) {
        const su = spinUp(t), aT = aTop0 + omega * t + su, aB = aBot0 + omega * t + su;
        topG.rotation.y = aT; botG.rotation.y = aB;
        for (let i = 0; i < timed.length; i++) timed[i].uniforms.uT.value = t;
        const rev = H.easeOut((t - 0.05) / 1.1) * 1.02;
        for (let i = 0; i < lineObjs.length; i++) lineObjs[i].material.uniforms.uRev.value = rev;
        for (let i = 0; i < hazes.length; i++) { hazes[i].uniforms.uOp.value = 0.1 * H.smooth(0, 0.9, t); hazes[i].uniforms.uBody.value = 0.095 * H.smooth(0.05, 1.0, t); }
        for (let i = 0; i < streams.length; i++) streams[i].uniforms.uOp.value = 0.55 * H.smooth(0.2, 1.1, t);
        for (let i = 0; i < sparks.length; i++) sparks[i].uniforms.uOp.value = 1.3 * H.smooth(0.3, 1.2, t);
        if (disc) disc.material.uniforms.uOpacity.value = 0.75 * H.smooth(0.3, 1.2, t);
        ring.material.opacity = 0.5 * H.smooth(0.2, 1.0, t) * (0.85 + 0.15 * Math.sin(t * 2.3));
        /* camera: a slow push in from slightly above, breathing a touch */
        const k = H.easeOut(t / 2.6), el = EL + 0.025 * Math.sin(t * 0.21 + 0.6), dist = LAY.dist * (1.08 - 0.08 * k);
        camera.position.set(aim.x + Math.sin(t * 0.07) * 0.25, aim.y + Math.sin(el) * dist, Math.cos(el) * dist);
        camera.lookAt(aim); camera.updateMatrixWorld();
        /* the panel: fades in, reveals left to right, the cursor = the hour facing you on the top rim */
        const po = G ? H.smooth(0.35, 1.0, t) : 0;
        bg.material.opacity = 0.9 * po; frame.material.opacity = 0.9 * po; rule.material.opacity = 0.8 * po;
        if (cellMat) {
          cellMat.uniforms.uOp.value = po; cellMat.uniforms.uRev.value = H.easeOut((t - 0.45) / 1.2) * 1.001;
          const f = ((((Math.PI / 2 + aT) / TAU) % 1) + 1) % 1, fv = f * P.vol;
          let i = 0; while (i < P.n - 1 && P.cum[i + 1] <= fv) i++;
          cellMat.uniforms.uCur.value = t > 1.6 ? Math.floor(i / G.per) + 0.5 : -9;
          title.material.opacity = 0.95 * po;
        }
        /* labels */
        let nb = 0;
        for (let li = 0; li < Lb.length; li++) {
          const L = Lb[li]; let z;
          if (L.poc) { tmp.set(-SH.RW * 1.02, 0, 0); z = 0; }
          else if (L.ab) { const a = L.th - aT; tmp.set(Math.cos(a) * L.rr, 0, Math.sin(a) * L.rr); z = 0; }
          else {
            const a = L.th - (L.s > 0 ? aT : aB), r = rad(L.hh, L.s);
            tmp.set(Math.cos(a) * r, yOf(L.hh, L.s), Math.sin(a) * r); z = tmp.z;
          }
          L.h.v.copy(tmp);
          PV.copy(tmp).project(camera);
          const sx = (PV.x + 1) / 2 * LAY.w, sy = (1 - PV.y) / 2 * LAY.h, R = LAY.rect;
          /* the tag's box on either side of its dot: keep it on screen, off the heat map and off the tags already placed */
          const clear = (lf) => { const x0 = lf ? sx - 10 - L.tw : sx + 10, x1 = lf ? sx - 10 : sx + 10 + L.tw;
            for (let q = 0; q < nb; q++) { const B = boxes[q]; if (x1 > B[0] && x0 < B[1] && sy - 24 < B[3] && sy + 2 > B[2]) return false; } return true; };
          let left = L.poc ? true : L.ab ? PV.x > 0.3 : PV.x > 0.05;
          if (!(fits(L, sx, sy, R, left) && clear(left)) && fits(L, sx, sy, R, !left) && clear(!left)) left = !left;
          const okHalf = L.poc || L.ab ? true : L.s > 0 ? z < 0.2 : z > -0.2;
          const floor = LAY.w < LAY.h ? 0.6 : 0.9;                     // phone: the HUD covers the bottom 40%; desktop: fits() keeps off its block
          const ok = okHalf && fits(L, sx, sy, R, left) && clear(left) && sy < LAY.h * floor && sy > 64 && t > (L.ab ? 1.4 : 1.1);
          L.h.show(ok);
          if (ok && nb < boxes.length) { const B = boxes[nb++]; B[0] = left ? sx - 10 - L.tw : sx + 10; B[1] = left ? sx - 10 : sx + 10 + L.tw; B[2] = sy - 24; B[3] = sy + 2; }
          if (left !== L.left) { L.left = left; L.h.el.classList.toggle('is-left', left); }
        }
      },
    };
  },
};
