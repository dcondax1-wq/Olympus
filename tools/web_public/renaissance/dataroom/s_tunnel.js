/* 10 Trade tunnel (reference edit: "COST LAB", 6.7-7.2 s: a ball of thin green hair-lines inside a ring wall of dot-matrix data,
 * glowing crescent trails (green, red, a few white) sweeping in and converging on the wall, the wall's outer edge a bright green line,
 * a fringe of data columns radiating beyond it, a curved column of small ring markers, a boxed red cost tag, slow rotation).
 * REAL DATA (trading/trades.json, trading/leaks.json; nothing typed in):
 *  - each light trail = one trade of the log, newest first (live and paper bright, backtest dimmer): green = won, red = lost,
 *    white = scratch (|R| < 0.1); its length = |R|; where it lands on the wall = the time of day it fired (01:00 ET high, 11:00 low;
 *    longs a touch above, shorts below); longs bow one way, shorts the other. One trail every 0.24 s flies in from the left and lands
 *    on the wall's inner edge; the newest 96 (48 lite) in a loop.
 *  - the wall = the trade log itself, one row per trade (day, time, side, bot and model, $ result, exit) with the R in big dot-matrix
 *    figures (two staggered columns), newest under the green NEWEST bar, older rows below, laid once round the ring; it turns slowly.
 *  - the fringe beyond the wall = three columns per trade, in step with its row: grey = the $ it risked then the tip = its $ result
 *    (green won, red lost, white flat); above it the stop distance in points; below it the contracts.
 *  - the hair-line ball = every trade in the log as one near-meridian great circle (its day and time turn it, its R tilts it; green won,
 *    rose-silver lost, silver flat). The bottom HUD zone is dimmed in the wall, ball and trail shaders so the caption stays readable.
 *  - the marker column = every week in the log: hollow ring = the week's net R up, red square = down.
 *  - the tag = the leak ledger's newest week (week_leaked: live minus the backtest of the same trades, costs in).
 * A missing source shows "waiting for data" in the caption and leaves its part out (never a made-up value). Account ids never show. */
const TAU = Math.PI * 2;
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const md = (d) => String(d || '').slice(5);                    // '2026-12-15' -> '12-15'
const mins = (hm) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(hm || '')); return m ? +m[1] * 60 + +m[2] : 0; };
const kind = (r) => (r >= 0.1 ? 'w' : r <= -0.1 ? 'l' : 's');
const fmtR = (r) => (r >= 0 ? '+' : '−') + Math.abs(r).toFixed(1) + ' R';

/* the trade log, newest first (hidden bots out) */
function rows(D) {
  const src = D && D.trades && Array.isArray(D.trades.trades) ? D.trades.trades : [];
  const out = [];
  for (const x of src) {
    if (!x || [x.bot, x.acct, x.id, x.an].some((v) => D.H.hidden(v))) continue;   // hidden bots never show (house rule)
    const r = +x.r; if (!isFinite(r)) continue;
    const id = String(x.id || ''), from = String(x.src || id.split('.')[0] || '');
    out.push({ t: +x.t || 0, day: String(x.day || ''), hm: String(x.hm || ''), side: String(x.side || '').toUpperCase(), bot: String(x.bot || ''),
      m: String(x.m || ''), k: String(x.k || ''), r, usd: isFinite(+x.usd) ? +x.usd : 0, risk: isFinite(+x.risk) ? +x.risk : 0,
      live: from === 'live', paper: from === 'paper', an: x.an ? String(x.an) : '', id, e: +x.e, s: +x.s, q: +x.q });
  }
  out.sort((a, b) => (b.t - a.t) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  return out;
}
/* the leak ledger's newest week: { v (negative = leaked), wk 'Nov 30', md '11-30' } */
function leak(D) {
  const L = D && D.leaks; if (!L || L.week_leaked == null || !isFinite(+L.week_leaked)) return null;
  const w = String(L.week || ''), m = /^\d{4}-(\d{2})-(\d{2})/.exec(w);
  return { v: +L.week_leaked, wk: m ? `${MON[+m[1] - 1]} ${+m[2]}` : 'the newest week', md: m ? `${m[1]}-${m[2]}` : '' };
}
/* 3 x 5 dot-matrix figures for the wall's R column */
const GLYPH = { 0: '111101101101111', 1: '010110010010111', 2: '111001111100111', 3: '111001111001111', 4: '101101111001001', 5: '111100111001111',
  6: '111100111101111', 7: '111001001001001', 8: '111101111101111', 9: '111101111001111', '+': '000010111010000', '-': '000000111000000',
  '.': '000000000000010' };

export default {
  id: 'tunnel', kicker: 'Bots / Cost and results', title: 'Trade tunnel', accent: 'green', reelAt: 1.1,
  hud(D) {
    const H = D.H, T = rows(D), lk = leak(D);
    const lkTxt = lk ? `the week of ${lk.wk} leaked ${H.usd(Math.abs(lk.v))} vs the backtest` : 'the leak ledger is waiting for data';
    const lkNum = lk ? { v: H.usd(lk.v), k: 'wk leak', tone: lk.v < 0 ? 'down' : 'up' } : null;
    if (!T.length) return { caption: `Each light trail will be one trade: the trade log is waiting for data; ${lkTxt}.`, nums: lkNum ? [lkNum] : [] };
    const L = T.filter((x) => x.live), set = L.length ? L : T;
    const won = set.filter((x) => kind(x.r) === 'w').length, netR = set.reduce((s, x) => s + x.r, 0), usd = set.reduce((s, x) => s + x.usd, 0);
    const nA = new Set(L.map((x) => x.an).filter(Boolean)).size;
    const who = L.length ? `Live so far: ${set.length} trades${nA > 1 ? ` on ${nA} accounts` : ''}` : `The log (backtest): ${set.length} trades`;
    const nums = [
      { v: String(set.length), k: L.length ? 'live' : 'trades', tone: 'acc' },
      { v: String(won), k: 'won', tone: 'up' },
      { v: (netR >= 0 ? '+' : '−') + Math.abs(netR).toFixed(1) + 'R', k: 'net R', tone: netR >= 0 ? 'up' : 'down' },
    ];
    if (lkNum) nums.push(lkNum);
    return {
      caption: `Each trail is one trade: green won, red lost, white flat. ${who}, ${won} won, net ${fmtR(netR)} (${H.usd(usd, true)}); ${lkTxt}.`,
      nums,
    };
  },

  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(46, ctx.w / ctx.h, 0.1, 200);
    const T = rows(D), n = T.length, lk = leak(D);
    const rnd = H.rng(1010);
    const RS = 6.5;                 // the hair-line ball
    const RA = 6.8;                 // the trails' sphere: they converge on its pole P = (RA, 0, 0), on the wall's inner edge
    const R1 = 7.0, R2 = 8.7;       // the wall (ring band) inner / outer radius (the reference's proportions: band = 0.24 x radius)
    const world = new THREE.Group(); scene.add(world);
    const ring = new THREE.Group(); world.add(ring);           // the wall + fringe: turns slowly about its centre
    const A_NEW = 0.2;                                        // where the NEWEST bar sits at t = 0 (radians, right side of the ring)
    const RING_W = 0.018;                                      // the ring's turn, rad/s (the log scrolls up)

    /* ---------------------------------------------------------------- 1. the wall: the trade log once round the ring on one tall canvas
     * (x = radial, inner -> outer; y = angle, newest at the top). Drawn on a 320 x 8192 design grid (the ring's own aspect at radius ~7.9,
     * so the dot figures stay square); lite or a small GPU: the same drawing at half scale. */
    const big = !lite && (ctx.renderer.capabilities.maxTextureSize || 4096) >= 8192, SC = big ? 1 : 0.5;
    const DW = 320, DH = 8192, HEAD = 30;
    const NR = Math.min(n, 330), pitch = NR ? Math.min(40, (DH - HEAD) / NR) : 25;
    const cv = document.createElement('canvas'); cv.width = DW * SC; cv.height = DH * SC;
    const g = cv.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, cv.width, cv.height); g.scale(SC, SC); g.textBaseline = 'middle';
    const maxRisk = Math.max(1, ...T.map((x) => x.risk)), maxUsd = Math.max(1, ...T.map((x) => Math.abs(x.usd)));
    const INK = { w: '#3dff8f', l: '#ff4d4d', s: '#d8e2dc' };
    /* separators (concentric circles on the ring) + the NEWEST bar */
    g.fillStyle = 'rgba(61,255,143,.2)'; g.fillRect(66, HEAD, 1, DH - HEAD); g.fillRect(272, HEAD, 1, DH - HEAD);
    g.fillStyle = 'rgba(61,255,143,.75)'; g.fillRect(0, HEAD - 5, DW, 2.5);
    g.font = `700 12px ${MONO}`; g.fillStyle = '#3dff8f'; g.fillText(n ? 'TRADE LOG · NEWEST' : 'TRADE LOG · WAITING FOR DATA', 5, 13);
    if (n) { g.fillStyle = '#9fb8a8'; g.font = `600 10px ${MONO}`; g.fillText(`${n} ROWS`, 262, 13); }
    const rowY = new Float32Array(NR);
    /* a dot-matrix figure block: on-dots white with a share of dots in the result's colour, off-dots faint */
    const dots = (str, bx, by, dp, rad, tintP, tintC, alpha) => {
      let cx = bx;
      for (let c = 0; c < str.length; c++) {
        const bits = GLYPH[str[c]] || GLYPH['.'];
        for (let q = 0; q < 15; q++) {
          const px = cx + (q % 3) * dp + dp / 2, py = by + Math.floor(q / 3) * dp + dp / 2;
          if (bits[q] === '1') { g.fillStyle = tintC && rnd() < tintP ? tintC : '#f2f8f4'; g.globalAlpha = alpha; g.beginPath(); g.arc(px, py, rad, 0, TAU); g.fill(); }
          else { g.fillStyle = '#8a968f'; g.globalAlpha = 0.13 * alpha; g.beginPath(); g.arc(px, py, rad * 0.72, 0, TAU); g.fill(); }
        }
        cx += 4 * dp;
      }
      g.globalAlpha = 1;
    };
    for (let i = 0; i < NR; i++) {
      const x = T[i], y0 = HEAD + i * pitch, yc = y0 + pitch / 2, kd = kind(x.r), hot = x.live || x.paper;
      rowY[i] = yc;
      g.font = `500 9.5px ${MONO}`;
      g.fillStyle = x.live ? '#a6ffc8' : x.paper ? '#7fd6a0' : '#41a066'; g.fillText(`${md(x.day)} ${x.hm}`, 3, yc - 5.5);
      g.fillStyle = hot ? '#9ab0a2' : '#5d786a'; g.fillText(`${(x.side || '?')[0]} ${x.bot === 'ATLAS' ? 'ATL' : x.bot.slice(0, 3)}${x.m ? ' ' + x.m.replace('/', '') : ''}`, 3, yc + 5.5);
      /* the R in big dot figures, two staggered columns (each block two rows tall) */
      const rs = Math.abs(x.r) >= 10 ? String(Math.round(Math.abs(x.r))) : Math.abs(x.r).toFixed(1);
      dots(rs, i % 2 ? 172 : 72, y0 + 2, 8.6, 2.7, 0.12, kd === 's' ? '' : INK[kd], hot ? 1 : 0.8);
      g.font = `500 9.5px ${MONO}`;
      g.globalAlpha = hot ? 1 : 0.7; g.fillStyle = INK[kd];
      g.fillText(`${x.usd >= 0 ? '+' : '-'}${Math.abs(Math.round(x.usd)).toLocaleString('en-US')}`, 276, yc - 5.5);
      g.globalAlpha = 1; g.fillStyle = '#56685d';
      g.fillText(/TARGET/.test(x.k) ? 'TGT' : /STOP/.test(x.k) ? 'STP' : /BE/.test(x.k) ? 'BE' : /HAND/.test(x.k) ? 'HND' : x.k.slice(0, 3), 276, yc + 5.5);
      g.fillStyle = 'rgba(61,255,143,.55)'; g.fillRect(DW - (i % 5 === 0 ? 9 : 4), Math.round(yc), i % 5 === 0 ? 9 : 4, 1.2);   // the ruler on the outer edge
    }
    const wallTex = new THREE.CanvasTexture(cv);
    wallTex.colorSpace = THREE.SRGBColorSpace; wallTex.wrapS = THREE.ClampToEdgeWrapping; wallTex.wrapT = THREE.RepeatWrapping;
    wallTex.generateMipmaps = true; wallTex.minFilter = THREE.LinearMipmapLinearFilter; wallTex.magFilter = THREE.LinearFilter;
    try { wallTex.anisotropy = Math.min(lite ? 2 : 8, ctx.renderer.capabilities.getMaxAnisotropy()); } catch (e) { /* */ }

    /* the band: uv.x = radial (inner -> outer), uv.y = angle / 2 pi (the canvas top = just below the seam at angle 0) */
    const SEG = lite ? 200 : 360, RAD = 3;
    const bp = [], buv = [], bi = [];
    for (let j = 0; j <= RAD; j++) {
      const f = j / RAD, r = R1 + (R2 - R1) * f, z = 0.25 - 0.5 * f;            // a shallow cone: the wall leans away outward
      for (let i = 0; i <= SEG; i++) { const a = (i / SEG) * TAU; bp.push(Math.cos(a) * r, Math.sin(a) * r, z); buv.push(f, i / SEG); }
    }
    for (let j = 0; j < RAD; j++) for (let i = 0; i < SEG; i++) { const a = j * (SEG + 1) + i, b = a + SEG + 1; bi.push(a, b, a + 1, b, b + 1, a + 1); }
    const bandGeo = new THREE.BufferGeometry();
    bandGeo.setAttribute('position', new THREE.Float32BufferAttribute(bp, 3)); bandGeo.setAttribute('uv', new THREE.Float32BufferAttribute(buv, 2)); bandGeo.setIndex(bi);
    /* the bottom HUD zone (phone: the whole width; desktop: the left text block) is dimmed so the caption stays readable */
    const HUD = { value: new THREE.Vector3(1.2, 0.37, 0.55) }, RES = { value: new THREE.Vector2(1, 1) };
    const backing = new THREE.Mesh(bandGeo, new THREE.MeshBasicMaterial({ color: 0x020805, transparent: true, opacity: 0.9, depthWrite: false, side: THREE.DoubleSide }));
    backing.renderOrder = 2; ring.add(backing);
    const wallMat = new THREE.ShaderMaterial({
      uniforms: { uTex: { value: wallTex }, uT: { value: 0 }, uRev: { value: 0 }, uOp: { value: 1 }, uHud: HUD, uRes: RES },
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }`,
      fragmentShader: `uniform sampler2D uTex; uniform float uT; uniform float uRev; uniform float uOp; varying vec2 vUv; uniform vec3 uHud; uniform vec2 uRes; float hudFade(){ vec2 f = gl_FragCoord.xy / uRes; return 1. - uHud.z * smoothstep(uHud.y + .07, uHud.y - .05, f.y) * smoothstep(uHud.x + .12, uHud.x - .04, f.x); }
        void main(){ vec3 c = texture2D(uTex, vUv).rgb;
          float rev = smoothstep(vUv.x * .55, vUv.x * .55 + .3, uRev);                 /* the log writes itself in from the inner edge */
          float a = fract(vUv.y * 3. - uT * .09);                                        /* slow refresh sweeps running round the wall */
          float sweep = 1. + .5 * smoothstep(.86, 1., a) * (1. - smoothstep(.99, 1., a));
          gl_FragColor = vec4(c * rev * sweep * uOp * hudFade(), 1.); }`,
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    });
    const wall = new THREE.Mesh(bandGeo, wallMat); wall.renderOrder = 3; ring.add(wall);

    /* the wall's edges: a bright green outer line (it glows), a dim inner line, a faint guide beyond */
    const circ = (r, z, nS) => { const p = []; for (let i = 0; i <= nS; i++) { const a = (i / nS) * TAU; p.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, z)); } return p; };
    const outer = H.ribbon(circ(R2 + 0.03, -0.25, SEG), 0.04, 0x3dff8f, { alpha: () => 1, opacity: 0.85, soft: 0.4 }); outer.renderOrder = 5; ring.add(outer);
    const ilp = [], ilc = [];
    for (const [r, z, c] of [[R1, 0.25, 0.2], [R2 + 0.3, -0.27, 0.07]]) {
      const Pp = circ(r, z, SEG);
      for (let i = 0; i < SEG; i++) { ilp.push(Pp[i].x, Pp[i].y, Pp[i].z, Pp[i + 1].x, Pp[i + 1].y, Pp[i + 1].z); for (let q = 0; q < 2; q++) ilc.push(c * 0.5, c * 1.6, c); }
    }
    const edges = H.lines(new Float32Array(ilp), new Float32Array(ilc), { opacity: 1 }); edges.renderOrder = 5; ring.add(edges);

    /* ---------------------------------------------------------------- 2. the fringe: three columns per trade, in step with its row:
     * the middle one = grey $ risked then the $ result (green won, red lost, white flat); above = the stop in points; below = contracts */
    const fp = new Float32Array(NR * 4 * 6), fc = new Float32Array(NR * 4 * 6);
    let fk = 0;
    const GREEN = [0.12, 0.95, 0.36], RED = [1.0, 0.16, 0.13], WHITE = [0.75, 0.8, 0.77];
    const stopPts = (x) => { const v = Math.abs((+x.e || 0) - (+x.s || 0)); return isFinite(v) && v < 400 ? v : 0; };
    const maxPts = Math.max(1, ...T.slice(0, NR).map(stopPts)), maxQ = Math.max(1, ...T.slice(0, NR).map((x) => +x.q || 0));
    const seg = (a, ra, rb, c0, c1) => {
      const ca = Math.cos(a), sa = Math.sin(a), z = -0.27;
      fp.set([ca * ra, sa * ra, z, ca * rb, sa * rb, z - 0.04 * (rb - ra)], fk * 6); fc.set([c0[0], c0[1], c0[2], c1[0], c1[1], c1[2]], fk * 6); fk++;
    };
    for (let i = 0; i < NR; i++) {
      const x = T[i], kd = kind(x.r), hot = x.live || x.paper ? 1.3 : 0.75, r0 = R2 + 0.12;
      const a = TAU * (1 - rowY[i] / DH), da = TAU * (pitch * 0.3) / DH;
      const lg = 0.4 + 2.3 * Math.pow(x.risk / maxRisk, 0.8), lt = 0.14 + 2.6 * Math.pow(Math.abs(x.usd) / maxUsd, 0.5);
      const tip = kd === 'w' ? GREEN : kd === 'l' ? RED : WHITE;
      seg(a, r0, r0 + lg, [0.32, 0.37, 0.34], [0.09, 0.11, 0.1]);
      seg(a, r0 + lg, r0 + lg + lt, tip.map((v) => v * hot), tip.map((v) => v * hot * 0.3));
      seg(a + da, r0, r0 + 0.25 + 3.2 * Math.pow(stopPts(x) / maxPts, 0.7), [0.22, 0.24, 0.23], [0.04, 0.05, 0.045]);
      seg(a - da, r0, r0 + 0.15 + 1.6 * Math.pow((+x.q || 0) / maxQ, 0.5), [0.08, 0.36, 0.16], [0.02, 0.1, 0.05]);
    }
    const fringe = H.lines(fp.subarray(0, fk * 6), fc.subarray(0, fk * 6), { opacity: 0.9 }); fringe.renderOrder = 4; ring.add(fringe);

    /* ---------------------------------------------------------------- 3. the hair-line ball: every trade = one great circle */
    const NS = lite ? 40 : 64, NB = n;
    const hp = new Float32Array(NB * NS * 6), hc = new Float32Array(NB * NS * 6);
    const up = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3(), nv = new THREE.Vector3();
    const d0 = n ? Date.parse(T[n - 1].day + 'T12:00:00Z') || 0 : 0;
    for (let j = 0; j < NB; j++) {
      const x = T[j], dayN = d0 ? ((Date.parse(x.day + 'T12:00:00Z') || d0) - d0) / 864e5 : j;
      /* small tilts keep the circles near-meridians (the reference's long top-to-bottom strands); the R still sets the tilt */
      const lam = TAU * ((dayN * 0.1618 + mins(x.hm) / 1440) % 1), bet = 0.3 * Math.tanh(x.r / 2.5) + (rnd() - 0.5) * 0.24;
      nv.set(Math.cos(bet) * Math.cos(lam), Math.sin(bet), Math.cos(bet) * Math.sin(lam)).normalize();
      up.set(0, 1, 0); if (Math.abs(nv.y) > 0.9) up.set(1, 0, 0);
      e1.crossVectors(nv, up).normalize(); e2.crossVectors(nv, e1).normalize();
      const kd = kind(x.r), base = kd === 'w' ? [0.3, 0.86, 0.46] : kd === 'l' ? [0.66, 0.54, 0.54] : [0.58, 0.66, 0.61];   // green won, rose-silver lost, silver flat
      const br = (x.live || x.paper ? 0.3 : 0.19) * (0.7 + 0.6 * rnd()), ph = rnd() * TAU, rr = RS * (0.985 + 0.03 * rnd());
      for (let s = 0; s < NS; s++) {
        const a0 = (s / NS) * TAU, a1 = ((s + 1) / NS) * TAU, o = (j * NS + s) * 6;
        hp[o] = (Math.cos(a0) * e1.x + Math.sin(a0) * e2.x) * rr; hp[o + 1] = (Math.cos(a0) * e1.y + Math.sin(a0) * e2.y) * rr; hp[o + 2] = (Math.cos(a0) * e1.z + Math.sin(a0) * e2.z) * rr;
        hp[o + 3] = (Math.cos(a1) * e1.x + Math.sin(a1) * e2.x) * rr; hp[o + 4] = (Math.cos(a1) * e1.y + Math.sin(a1) * e2.y) * rr; hp[o + 5] = (Math.cos(a1) * e1.z + Math.sin(a1) * e2.z) * rr;
        const v0 = br * (0.25 + 0.75 * Math.pow(0.5 + 0.5 * Math.sin(a0 * 2 + ph), 1.5)), v1 = br * (0.25 + 0.75 * Math.pow(0.5 + 0.5 * Math.sin(a1 * 2 + ph), 1.5));
        hc[o] = base[0] * v0; hc[o + 1] = base[1] * v0; hc[o + 2] = base[2] * v0; hc[o + 3] = base[0] * v1; hc[o + 4] = base[1] * v1; hc[o + 5] = base[2] * v1;
      }
    }
    const ballGeo = new THREE.BufferGeometry();
    ballGeo.setAttribute('position', new THREE.BufferAttribute(hp, 3)); ballGeo.setAttribute('color', new THREE.BufferAttribute(hc, 3));
    const ballMat = new THREE.ShaderMaterial({
      uniforms: { uOp: { value: 0 }, uHud: HUD, uRes: RES },
      vertexShader: `varying vec3 vC; varying float vF; void main(){ vC = color; vec4 w = modelMatrix * vec4(position,1.);
          vF = mix(.3, 1.25, smoothstep(-6.5, 6.5, w.z));                     /* the far side of the ball dimmer: depth */
          gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform float uOp; varying vec3 vC; varying float vF; uniform vec3 uHud; uniform vec2 uRes; float hudFade(){ vec2 f = gl_FragCoord.xy / uRes; return 1. - uHud.z * smoothstep(uHud.y + .07, uHud.y - .05, f.y) * smoothstep(uHud.x + .12, uHud.x - .04, f.x); } void main(){ gl_FragColor = vec4(vC * vF * uOp * hudFade(), 1.); }`,
      vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const ball = new THREE.LineSegments(ballGeo, ballMat); ball.frustumCulled = false; ball.renderOrder = 1; world.add(ball);

    /* ---------------------------------------------------------------- 4. the week markers: a latitude ring around the trails' pole axis */
    const weeks = new Map();
    for (const x of T) {
      const ms = Date.parse(x.day + 'T12:00:00Z'); if (!isFinite(ms)) continue;      // the trade's own day (never the clock)
      const k = Math.floor((ms / 864e5 + 3) / 7);                                    // Monday-based week number
      weeks.set(k, (weeks.get(k) || 0) + x.r);
    }
    const W = [...weeks.entries()].sort((a, b) => b[0] - a[0]), NW = W.length;
    const mp = new Float32Array(Math.max(1, NW) * 3), mc = new Float32Array(Math.max(1, NW) * 3), mk = new Float32Array(Math.max(1, NW));
    const TH_M = 0.6, RM = RA * 1.01;
    W.forEach(([, r], i) => {
      const psi = Math.PI / 2 - 0.25 - (i / Math.max(8, NW)) * TAU;                  // newest week at the top of the column, older going down
      mp[i * 3] = RM * Math.cos(TH_M); mp[i * 3 + 1] = RM * Math.sin(TH_M) * Math.sin(psi); mp[i * 3 + 2] = RM * Math.sin(TH_M) * Math.cos(psi);
      const dn = r < 0; mk[i] = dn ? 1 : 0;
      const c = dn ? [1, 0.22, 0.2] : [0.85, 0.92, 0.88]; mc.set(c, i * 3);
    });
    const markGeo = new THREE.BufferGeometry();
    markGeo.setAttribute('position', new THREE.BufferAttribute(mp, 3)); markGeo.setAttribute('color', new THREE.BufferAttribute(mc, 3));
    markGeo.setAttribute('aK', new THREE.BufferAttribute(mk, 1)); markGeo.setDrawRange(0, NW);
    const markMat = new THREE.ShaderMaterial({
      uniforms: { uPx: { value: ctx.renderer.getPixelRatio ? ctx.renderer.getPixelRatio() : 1 }, uOp: { value: 0 }, uSize: { value: 8 } },
      vertexShader: `attribute float aK; varying vec3 vC; varying float vK; varying float vF; uniform float uPx; uniform float uSize;
        void main(){ vC = color; vK = aK; vec4 w = modelMatrix * vec4(position,1.); vF = smoothstep(-.4, 1.6, w.z);
          vec4 mv = viewMatrix * w; gl_Position = projectionMatrix * mv; gl_PointSize = uSize * uPx * (aK > .5 ? .62 : 1.) * clamp(11. / max(1., -mv.z), .6, 1.3); }`,
      fragmentShader: `varying vec3 vC; varying float vK; varying float vF; uniform float uOp;
        void main(){ vec2 p = gl_PointCoord * 2. - 1.; float a;
          if (vK > .5) { a = 1. - smoothstep(.72, .9, max(abs(p.x), abs(p.y))); }      /* a losing week: a small red square */
          else { float r = length(p); a = smoothstep(.5, .66, r) * (1. - smoothstep(.8, .98, r)); }   /* a winning week: a hollow ring */
          a *= vF * uOp; gl_FragColor = vec4(vC * a, a); }`,
      vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    H._px.add(markMat);                                         // the core keeps uPx = the device pixel ratio
    const marks = new THREE.Points(markGeo, markMat); marks.frustumCulled = false; marks.renderOrder = 6; world.add(marks);

    /* ---------------------------------------------------------------- 5. the light trails: one per trade, newest first, flying into the wall */
    const NA = Math.min(n, lite ? 48 : 96), K = 40, GAP = 0.24, LEAD = 1.9, PERIOD = Math.max(1, NA) * GAP;
    const base = new THREE.InstancedBufferGeometry();
    const kA = new Float32Array((K + 1) * 2), sA = new Float32Array((K + 1) * 2), idx = [];
    for (let i = 0; i <= K; i++) for (let s = 0; s < 2; s++) { kA[i * 2 + s] = i / K; sA[i * 2 + s] = s ? 1 : -1; }
    for (let i = 0; i < K; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    base.setAttribute('position', new THREE.BufferAttribute(new Float32Array((K + 1) * 2 * 3), 3));
    base.setAttribute('aK', new THREE.BufferAttribute(kA, 1)); base.setAttribute('aSide', new THREE.BufferAttribute(sA, 1)); base.setIndex(idx);
    const iA = new Float32Array(Math.max(1, NA) * 4), iB = new Float32Array(Math.max(1, NA) * 4), iC = new Float32Array(Math.max(1, NA) * 3), iS = new Float32Array(Math.max(1, NA) * 2);
    for (let i = 0; i < NA; i++) {
      const x = T[i], kd = kind(x.r), ar = Math.min(Math.abs(x.r), 8), hot = x.live || x.paper, lg = x.side !== 'SHORT';
      const tod = H.clamp((mins(x.hm) - 60) / 600, 0, 1);                            // 01:00 ET lands high on the wall, 11:00 low
      const al = 0.34 * (1 - 2 * tod) + (lg ? 0.04 : -0.04) + (rnd() - 0.5) * 0.14, rl = R1 - 0.12;
      iA[i * 4] = Math.cos(al) * rl; iA[i * 4 + 1] = Math.sin(al) * rl;             // where it lands on the wall's inner edge
      iA[i * 4 + 2] = al * 0.7 + (rnd() - 0.5) * 0.9;                               // its heading as it lands (radial +- 25 deg)
      iA[i * 4 + 3] = (lg ? 1 : -1) * (0.1 + 0.12 * rnd());                         // its curvature: longs bow one way, shorts the other
      iB[i * 4] = i * GAP - LEAD;                                                   // birth (newest first)
      iB[i * 4 + 1] = 1.75 + 0.45 * rnd();                                          // speed, units/s
      iB[i * 4 + 2] = (0.08 + 0.06 * Math.min(1, ar / 4)) * (hot ? 1.15 : 1);       // half width at the belly
      iB[i * 4 + 3] = hot ? 0.9 : 0.6;                                              // live / paper brighter than the backtest
      const c = kd === 'w' ? [0.22, 1.0, 0.45] : kd === 'l' ? [1.0, 0.2, 0.16] : [0.9, 0.95, 0.93];
      iC.set(c, i * 3);
      iS[i * 2] = 1.6 + 1.6 * rnd();                                                // where the head starts (units before the wall)
      iS[i * 2 + 1] = Math.min(6.8, 2.0 + 0.7 * ar);                                // length = |R| (long thin sweeps, as in the reference)
    }
    base.setAttribute('iA', new THREE.InstancedBufferAttribute(iA, 4)); base.setAttribute('iB', new THREE.InstancedBufferAttribute(iB, 4));
    base.setAttribute('iC', new THREE.InstancedBufferAttribute(iC, 3)); base.setAttribute('iS', new THREE.InstancedBufferAttribute(iS, 2));
    base.instanceCount = NA;
    const arcMat = new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uPeriod: { value: PERIOD }, uOp: { value: 1 }, uHud: HUD, uRes: RES },
      vertexShader: `attribute float aK; attribute float aSide; attribute vec4 iA; attribute vec4 iB; attribute vec3 iC; attribute vec2 iS;
        uniform float uT; uniform float uPeriod;
        varying vec3 vC; varying float vS; varying float vA; varying float vK;
        /* the point s units back along the trail from where it lands (a circular arc of curvature iA.w, heading iA.z at the landing) */
        vec3 path(float s){
          vec2 L = iA.xy, h = vec2(cos(iA.z), sin(iA.z)), nr = vec2(-h.y, h.x);
          float k = iA.w; vec2 C = L + nr / k, r0 = L - C; float a = -k * s, c = cos(a), sn = sin(a);
          vec2 p = C + vec2(c * r0.x - sn * r0.y, sn * r0.x + c * r0.y);
          return vec3(p, .3 + .16 * s); }
        void main(){
          float tl = uT - iB.x; tl = tl >= 0. ? mod(tl, uPeriod) : -1.;
          float len = iS.y, v = iB.y, s0 = iS.x;
          float head = max(0., s0 - v * tl), tail = max(0., s0 + len - v * tl);
          if (tl < 0.) { head = 0.; tail = 0.; }
          float span = tail - head, s = mix(tail, head, aK);
          vec4 pw = modelMatrix * vec4(path(s), 1.);
          vec4 qw = modelMatrix * vec4(path(s - .05), 1.);
          vec3 Tg = normalize(qw.xyz - pw.xyz + vec3(1e-5)), V = normalize(cameraPosition - pw.xyz), N = normalize(cross(Tg, V));
          float belly = pow(max(0., sin(3.14159 * aK)), .75);
          float w = min(iB.z, span * .08) * belly;                                       /* a crescent stays long and thin */
          pw.xyz += N * aSide * w;
          gl_Position = projectionMatrix * viewMatrix * pw;
          float env = smoothstep(0., .3, tl) * smoothstep(0., .25, span);
          vA = iB.w * env; vC = iC; vS = aSide; vK = aK; }`,
      fragmentShader: `uniform float uOp; varying vec3 vC; varying float vS; varying float vA; varying float vK;
        uniform vec3 uHud; uniform vec2 uRes; float hudFade(){ vec2 f = gl_FragCoord.xy / uRes; return 1. - uHud.z * smoothstep(uHud.y + .07, uHud.y - .05, f.y) * smoothstep(uHud.x + .12, uHud.x - .04, f.x); }
        void main(){ float x = vS;
          /* a smooth glowing crescent (the reference's light trails): a soft body, a hot rim on one edge, a fine inner streak */
          float body = 1. - smoothstep(.25, 1., abs(x));
          float rim = exp(-pow((x - .62) / .16, 2.));
          float core = exp(-pow((x + .1) / .22, 2.));
          float streak = .12 * exp(-pow((x + .55) / .08, 2.));
          float along = (.18 + .82 * pow(vK, 1.3)) * (1. - smoothstep(.93, 1., vK) * .55);   /* brighter toward the head */
          float a = vA * uOp * along * (body * .38 + rim * .9 + core * .35 + streak) * hudFade();
          vec3 col = mix(vC, vec3(1.), rim * .32);
          gl_FragColor = vec4(col * 1.3, a); }`,
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    });
    const arcs = new THREE.Mesh(base, arcMat); arcs.frustumCulled = false; arcs.renderOrder = 7; world.add(arcs);

    /* ---------------------------------------------------------------- 6. labels: the newest trade's row, the leak tag, the best live trade (wide) */
    const labs = [];
    if (n) {
      const x = T[0], ow = kind(x.r) === 'w' ? 'won' : kind(x.r) === 'l' ? 'lost' : 'flat';
      labs.push({ row: 0, wide: false, h: ctx.label(`Newest ${md(x.day)} ${x.side} · ${ow}`, { side: 'left' }) });
      let bi2 = -1; T.forEach((y, i) => { if (y.live && i < NR && (bi2 < 0 || y.usd > T[bi2].usd)) bi2 = i; });
      if (bi2 > 0) labs.push({ row: bi2, wide: true, h: ctx.label(`Best live ${md(T[bi2].day)} ${fmtR(T[bi2].r).replace(' ', '')} · ${H.usd(T[bi2].usd, true)}`, { side: 'left', cls: 'is-dim' }) });
    }
    /* the leak tag: the reference's boxed red "COST CHECK" tag parked over the fringe (a two-line box, no dot; it holds a screen spot) */
    let leakLab = null;
    const tagV = new THREE.Vector3();
    if (lk) {
      leakLab = ctx.label(`LEAK CHECK ${H.usd(lk.v)}`, { side: 'left' });
      const sp = leakLab.el.querySelector('span'), dot = leakLab.el.querySelector('i');
      if (dot) dot.style.display = 'none';
      if (sp) {
        sp.textContent = '';
        const hd = document.createElement('b'), vl = document.createElement('em');
        hd.textContent = 'LEAK CHECK'; vl.textContent = H.usd(lk.v); const wk = document.createElement('b'); wk.textContent = lk.md ? `WK ${lk.md}` : 'NEWEST WK';
        Object.assign(hd.style, { display: 'block', font: `600 9px/13px ${MONO}`, letterSpacing: '.08em', color: '#ff8f8f', opacity: '.85' });
        Object.assign(vl.style, { display: 'block', font: `600 13px/17px ${MONO}`, fontStyle: 'normal', color: '#ff5252' });
        Object.assign(wk.style, { display: 'block', font: `500 9px/12px ${MONO}`, letterSpacing: '.06em', color: '#d86a6a' });
        sp.appendChild(hd); sp.appendChild(vl); sp.appendChild(wk);
        Object.assign(sp.style, { top: '-18px', padding: '3px 7px 4px', border: '1px solid rgba(255,77,77,.6)', borderRight: '1px solid rgba(255,77,77,.6)',
          background: 'rgba(16,2,2,.62)', boxShadow: '0 0 14px rgba(255,60,60,.18)' });
      }
    }

    /* ---------------------------------------------------------------- camera: a slow push in, a slow turn; P parked high on the phone */
    const P = new THREE.Vector3(RA, 0, 0), aim = new THREE.Vector3();
    let fr = { dist: 13, sx: 0.4, sy: 0.33, yaw: -0.2, pitch: -0.1, k: 0 };
    function framing(w, h) {
      const a = w / Math.max(1, h), k = H.smooth(0.6, 1.5, a);                    // 0 = phone portrait, 1 = desktop
      fr = { dist: H.lerp(10.9, 10.8, k), sx: H.lerp(0.43, 0.58, k), sy: H.lerp(0.33, 0.4, k), yaw: H.lerp(-0.24, -0.3, k), pitch: H.lerp(-0.12, -0.1, k), k };
      camera.fov = H.lerp(50, 44, k);
      camera.setViewOffset(w, h, w * (0.5 - fr.sx), h * (0.5 - fr.sy), w, h);
      const pr = ctx.renderer.getPixelRatio ? ctx.renderer.getPixelRatio() : 1;
      RES.value.set(w * pr, h * pr); HUD.value.set(H.lerp(1.2, 0.44, k), H.lerp(0.37, 0.36, k), H.lerp(0.5, 0.6, k));
    }
    framing(ctx.w, ctx.h);

    return {
      scene, camera, bloom: { strength: 0.9, radius: 0.5, threshold: 0.3 },
      resize(w, h) { framing(w, h); },
      dispose() { wallTex.dispose(); base.dispose(); H._px.delete(markMat); },
      update(t) {
        /* camera */
        const push = H.easeInOut(t / 9), yaw = fr.yaw + 0.09 * (1 - push) - 0.02 * Math.sin(t * 0.21), pit = fr.pitch + 0.02 * Math.sin(t * 0.17);
        const dist = fr.dist * (1.1 - 0.16 * push);
        world.rotation.z = 0.035 - 0.011 * t;                                         // the whole room rolls slowly
        aim.copy(P);
        camera.position.set(P.x + Math.sin(yaw) * Math.cos(pit) * dist, P.y + Math.sin(pit) * dist, P.z + Math.cos(yaw) * Math.cos(pit) * dist);
        camera.lookAt(aim);
        /* the wall turns, the ball turns about its own tilted axis, the trails' fan turns about the pole axis */
        ring.rotation.z = A_NEW + RING_W * t;
        wallMat.uniforms.uT.value = t; wallMat.uniforms.uRev.value = H.clamp(t / 0.9, 0, 1) * 1.05;
        ball.rotation.set(0.12, 0.6 + t * 0.05, 0.16);                                // spins about its (near-vertical) axis
        ballMat.uniforms.uOp.value = H.smooth(0, 0.7, t);
        marks.rotation.x = 0.12 * t; markMat.uniforms.uOp.value = H.smooth(0.15, 0.8, t);
        arcMat.uniforms.uT.value = t;
        fringe.material.opacity = 0.9 * H.smooth(0.1, 0.9, t); outer.material.uniforms.uOpacity.value = 0.95 * H.smooth(0, 0.5, t);
        /* labels ride the rows they name */
        for (const l of labs) {
          const aw = TAU * (1 - rowY[l.row] / DH) + ring.rotation.z + world.rotation.z, rr = R1 + 0.42 * (R2 - R1);   // ring and room turn about z only
          l.h.v.set(Math.cos(aw) * rr, Math.sin(aw) * rr, 0.05);
          l.h.show(t > 0.5 && (!l.wide || fr.k > 0.5));
        }
        if (leakLab) {                                                                   /* right edge, over the fringe; a slight float */
          camera.updateMatrixWorld();
          tagV.set(0.955, H.lerp(0.5, 0.3, fr.k) + 0.012 * Math.sin(t * 0.35), 0.5).unproject(camera);
          leakLab.v.copy(tagV); leakLab.show(t > 0.7);
        }
      },
    };
  },
};
