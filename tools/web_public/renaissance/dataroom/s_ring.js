/* 04 The ring (reference edit: the thick torus wrapped in columns of grey and white text, 2.3-2.8 s; seen from about 35 degrees above,
 * turning slowly, stacked lanes like a newspaper rolled into a ring, a few lines lit white and red, soft depth fade, a faint glow).
 * REAL DATA: every text tile is a real line, nothing typed in: the accounts (D.accounts, live from the PC: profit, $ to the goal, drawdown
 * room, today, equity), ATLAS's first-payout line, the Monte Carlo odds (nq/core.json), the next econ events (nq/econ_calendar.json), the
 * room's levels with prices (nq/dataroom.json), the brief (headline, where price is, VIX / VXN / ATR, next Tier-1, every bot's own rule
 * text: "Stop 1 tick past the sweep", the one target), the LIT regime (nq/lit_regime.json), the edge per bot (edge.json), every live
 * trade and the newest backtest trades (trading/trades.json), the leak ledger (trading/leaks.json), the 20 sessions, the volume shelf and
 * the newest 1-minute bars. White plates = each account's profit line; red = losses. One atlas canvas (red channel = grey text, green =
 * white text, blue = red text), one mesh for every tile (lanes turn in the vertex shader), a dark core torus under the grooves.
 * A source that is missing has no tiles; with no PC report the caption says the accounts are waiting for data. */
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const TAU = Math.PI * 2;
let HID = null;                                     // core's H.hidden, set by hud() / build()
const HIDE = { test: (s) => (HID ? HID(s) : true) };   // hidden bots never show (house rule)
const FIRST_PAYOUT = 250;                          // ATLAS's first payout request: MFFU's minimum, $250 at $1,350 (owner 2026-11-23, ren-live.js)
const num = (x) => (x == null || x === '' || !isFinite(+x) ? null : +x);
/* the accounts as the PC lists them; a name that is only the account's id is never shown (house rule): it reads 'Account N' */
const accts = (D) => (D.accounts || []).filter((a) => a && a.name && !HIDE.test(String(a.name)))
  .map((a, i) => (String(a.name) === String(a.id) || /^\w*\d{5,}\w*$/.test(String(a.name)) ? Object.assign({}, a, { name: `Account ${i + 1}` }) : a));
const md = (d) => String(d || '').slice(5);       // '2026-12-17' -> '12-17'

export default {
  id: 'ring', kicker: 'Accounts / Everything at once', title: 'The ring', accent: 'white', reelAt: 1.6,
  hud(D) {
    HID = D.H.hidden;
    const H = D.H, A = accts(D);
    if (!A.length) {
      const nl = (D.levels || []).length, ne = (D.econ || []).length;
      return { caption: 'Every tile on the ring is a real line from the bot: levels, news, rules and trades. Account balances: waiting for data from the PC.',
        nums: [{ v: nl ? String(nl) : '—', k: 'levels' }, { v: ne ? String(ne) : '—', k: 'news events' }] };
    }
    const tot = A.reduce((s, a) => s + (num(a.profit) || 0), 0);
    const lit = A.find((a) => a.id === 'lit'), atl = A.find((a) => a.kind === 'funded'), neg = A.filter((a) => (num(a.profit) || 0) < 0).length;
    let saidPass = false;
    const left = A.map((a) => {
      const nm = String(a.name).replace(/\s+funded$/i, ''), g = num(a.toGo);
      if (g == null) return null;
      if (a.kind === 'funded') return g > 0 ? `${nm} ${H.usd(g)} to first payout` : `${nm} can ask for its first payout`;
      if (g <= 0) return `${nm} at its target`;
      const s = `${nm} ${H.usd(g)}${saidPass ? '' : ' to pass'}`; saidPass = true; return s;
    }).filter(Boolean);
    const nums = [{ v: H.usd(tot, true), k: `${A.length} accounts`, tone: tot >= 0 ? 'up' : 'down' }];
    if (lit && num(lit.toGo) != null) nums.push({ v: H.usd(lit.toGo), k: '50K to pass', tone: 'acc' });
    if (atl && num(atl.toGo) != null) nums.push({ v: H.usd(atl.toGo), k: 'to payout' });
    else if (neg) nums.push({ v: String(neg), k: 'in the red', tone: 'down' });
    const list = left.length > 1 ? `${left.slice(0, -1).join(', ')} and ${left[left.length - 1]}` : left.join('');
    return {
      caption: `Every tile is a real line from the bot. The ${A.length} accounts are ${H.usd(tot, true)} together${left.length ? `; still to go: ${list}` : ''}.`,
      nums,
    };
  },
  build(ctx) {
    HID = ctx.H.hidden;
    const { THREE, H, D, lite } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, ctx.w / ctx.h, 0.05, 80);
    scene.add(camera);                                        // the top cards ride with the camera
    const rnd = H.rng(404), A = accts(D);
    const tot = A.reduce((s, a) => s + (num(a.profit) || 0), 0);

    /* ---------------------------------------------------------------- 1. every real line -> text blocks -> one atlas canvas */
    const blocks = gather(D, H, A, lite);
    const AW = 2048, AH = lite ? 1024 : 2048, PX = lite ? 14 : 15, LH = Math.round(PX * 1.2), PADX = 7, PADY = 5;
    const cv = document.createElement('canvas'); cv.width = AW; cv.height = AH;
    const g = cv.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, AW, AH); g.textBaseline = 'top';
    const FONT = (tn) => `${tn === 'w' ? 700 : 600} ${PX}px ${MONO}`;
    const INK = { n: 'rgb(236,0,0)', d: 'rgb(128,0,0)', w: 'rgb(0,255,0)', r: 'rgb(0,0,255)' };
    for (const b of blocks) {
      let w = 0;
      for (const ln of b.lines) { let lw = 0; for (const [s, tn] of ln) { g.font = FONT(tn); lw += g.measureText(s).width; } w = Math.max(w, lw); }
      b.w = Math.ceil(w) + PADX * 2; b.h = b.lines.length * LH + PADY * 2 - (LH - PX); b.asp = b.w / b.h;
    }
    const order = blocks.slice().sort((a, b) => (b.pri - a.pri) || (b.lines.length - a.lines.length));
    const packed = []; let px = 2, py = 2, sh = 0;
    for (const b of order) {                                   // shelf packing, most important first
      if (b.w > AW - 4) continue;
      if (px + b.w > AW - 2) { px = 2; py += sh + 3; sh = 0; }
      if (py + b.h > AH - 10) continue;
      b.x = px; b.y = py; px += b.w + 3; sh = Math.max(sh, b.h); packed.push(b);
    }
    let lineCount = 0;
    for (const b of packed) {
      b.lines.forEach((ln, i) => {
        let xx = b.x + PADX; const yy = b.y + PADY + i * LH;
        for (const [s, tn] of ln) { g.font = FONT(tn); g.fillStyle = INK[tn] || INK.n; g.fillText(s, xx, yy); xx += g.measureText(s).width; }
      });
      lineCount += b.lines.length;
    }
    const blankU = (AW - 4) / AW, blankV = 4 / AH;             // a black corner the packer never uses: blank slabs
    const atlas = new THREE.CanvasTexture(cv);
    atlas.anisotropy = Math.min(lite ? 4 : 8, ctx.renderer.capabilities.getMaxAnisotropy ? ctx.renderer.capabilities.getMaxAnisotropy() : 4);
    atlas.minFilter = THREE.LinearMipmapLinearFilter; atlas.magFilter = THREE.LinearFilter; atlas.generateMipmaps = true;

    /* ---------------------------------------------------------------- 2. the faceted torus: lanes around the tube, tiles along each lane */
    /* fewer, wider lanes than a plain mesh would use: the reference reads as big single lines of text per lane, not a grey mosaic */
    const R0 = 1, r0 = 0.52, NL = lite ? 30 : 40, dV = TAU / NL, EL = 0.52;
    const lanes = [];
    for (let i = 0; i < NL; i++) {
      const v0 = i * dV, v1 = v0 + dV;
      const a0 = [R0 + r0 * Math.cos(v0), r0 * Math.sin(v0)], a1 = [R0 + r0 * Math.cos(v1), r0 * Math.sin(v1)];
      let nx = a1[1] - a0[1], ny = -(a1[0] - a0[0]); const ch = Math.hypot(nx, ny); nx /= ch; ny /= ch;
      if (nx * ((a0[0] + a1[0]) / 2 - R0) + ny * ((a0[1] + a1[1]) / 2) < 0) { nx = -nx; ny = -ny; }
      const vis = Math.max(nx * Math.cos(EL) + ny * Math.sin(EL), -nx * Math.cos(EL) + ny * Math.sin(EL));
      const ext = 0.006 + (rnd() < 0.5 ? rnd() * 0.022 : rnd() * 0.005);
      const spin = rnd() < 0.42 ? 1 + (rnd() < 0.5 ? -1 : 1) * (0.07 + rnd() * 0.12) : 1;
      lanes.push({ i, v: (v0 + v1) / 2, a0, a1, nx, ny, ch, vis, ext, spin, off: (rnd() - 0.5) * 2.8, rho: (a0[0] + a1[0]) / 2 });
    }
    const P = [], N = [], UV = [], LOC = [], TL = [], LN = [], IDX = [];
    let nv = 0;
    function tile(L, u0, u1, b, kind, lift, delay) {
      const nS = Math.max(2, Math.ceil((u1 - u0) / (TAU / 150))), q0 = lift ? 0.04 : 0.1, q1 = 1 - q0, e = L.ext + (lift || 0);
      const lo = [L.a0[0] + (L.a1[0] - L.a0[0]) * q0 + L.nx * e, L.a0[1] + (L.a1[1] - L.a0[1]) * q0 + L.ny * e];
      const hi = [L.a0[0] + (L.a1[0] - L.a0[0]) * q1 + L.nx * e, L.a0[1] + (L.a1[1] - L.a0[1]) * q1 + L.ny * e];
      const tone = rnd(), rr = rnd(), base = nv;
      for (let j = 0; j <= nS; j++) {
        const s = j / nS, uu = u1 - s * (u1 - u0), c = Math.cos(uu), sn = Math.sin(uu);
        for (let k = 0; k < 2; k++) {
          const Q = k ? hi : lo;
          P.push(Q[0] * c, Q[1], Q[0] * sn); N.push(L.nx * c, L.ny, L.nx * sn);
          if (b) UV.push((b.x + s * b.w) / AW, 1 - (b.y + (1 - k) * b.h) / AH); else UV.push(blankU, blankV);
          LOC.push(s, k); TL.push(tone, kind, delay, rr); LN.push(L.spin, L.off); nv++;
        }
      }
      for (let j = 0; j < nS; j++) { const a = base + j * 2; IDX.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    }
    /* what goes where: key lines (accounts, rules, levels, news, edge, regime) on the lanes the camera sees, fillers everywhere.
     * Each lane prefers one text size (1, 2 or 3 lines per tile): the lanes facing the camera mostly carry single big lines, like the
     * reference's "independent.replay" bands; the far and side lanes the denser small print. */
    const keysR = [[], [], [], []], fillR = [[], [], [], []];
    for (const b of packed) {
      const r = Math.min(3, b.lines.length);
      if (b.pri >= 1) { for (let k = 0; k < (b.rep == null ? 1 : b.rep); k++) keysR[r].push(b); } else fillR[r].push(b);
    }
    for (const keys of keysR.concat(fillR)) for (let i = keys.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); const tmp = keys[i]; keys[i] = keys[j]; keys[j] = tmp; }
    const kiR = [0, 0, 0, 0], fiR = [0, 0, 0, 0];
    const ORD = [null, [1, 2, 3], [2, 1, 3], [3, 2, 1]];
    function pick(R, wantKey) {
      for (const r of ORD[R]) {
        if (wantKey && keysR[r].length) return keysR[r][kiR[r]++ % keysR[r].length];
        if (!wantKey && fillR[r].length) return fillR[r][fiR[r]++ % fillR[r].length];
      }
      for (const r of ORD[R]) { if (keysR[r].length) return keysR[r][kiR[r]++ % keysR[r].length]; if (fillR[r].length) return fillR[r][fiR[r]++ % fillR[r].length]; }
      return packed[0];
    }
    const byAsp = packed.slice().sort((a, b) => a.asp - b.asp);
    for (const L of lanes) {
      if (L.vis < -0.42 || !packed.length) continue;          // the underside nobody sees: the dark core covers it
      const tH = L.ch * 0.84, gap = 0.024 / L.rho, pk = L.vis > 0.5 ? 0.5 : L.vis > 0.05 ? 0.24 : 0.06;
      const rows = L.vis > 0.3 ? (rnd() < 0.68 ? 1 : 2) : rnd() < 0.3 ? 1 : rnd() < 0.62 ? 2 : 3;
      let u = rnd() * TAU; const end = u + TAU - gap;
      for (let guard = 0; guard < 400; guard++) {
        let b = pick(rnd() < 0.8 ? rows : 1 + Math.floor(rnd() * 3), rnd() < pk);
        let du = (b.asp * tH) / L.rho;
        if (u + du > end) {                                    // the lane's last gap: the longest line that still fits, else a blank slab
          const room = ((end - u) * L.rho) / tH; b = null;
          for (let k = byAsp.length - 1; k >= 0; k--) if (byAsp[k].asp <= room) { b = byAsp[Math.max(0, k - Math.floor(rnd() * Math.min(6, k + 1)))]; break; }
          if (b) { du = (b.asp * tH) / L.rho; tile(L, u, u + du, b, b.red ? 3 : 0, 0, 0.06 + rnd() * 0.62); u += du + gap; }
          if (end - u > gap * 1.5) tile(L, u, end, null, 0, 0, 0.06 + rnd() * 0.62);
          break;
        }
        tile(L, u, u + du, b, b.red ? 3 : 0, 0, 0.06 + rnd() * 0.62); u += du + gap;
      }
    }
    /* the plates: each account's profit line raised and lit (white = profit, red = a loss), spread round the ring on the top lanes */
    const topL = lanes.filter((L) => L.v > 0.38 && L.v < 1.95).sort((a, b) => a.v - b.v);
    const plates = [];
    const mains = A.map((a, i) => ({ a, i, b: packed.find((x) => x.acct === i && x.plate) })).filter((x) => x.b);
    const totB = packed.find((x) => x.total);
    const byP = A.map((a, i) => [num(a.profit) || 0, i]).sort((x, y) => y[0] - x[0]);
    const bestI = byP.length ? byP[0][1] : -1, worstI = byP.length && byP[byP.length - 1][0] < 0 ? byP[byP.length - 1][1] : -1;
    if (topL.length) {
      mains.forEach(({ a, i, b }, mi) => {
        /* a few highlighted lines, not a band of stickers: the best account 3 times, a losing one twice, the rest once */
        const reps = Math.max(1, (i === bestI ? 3 : i === worstI ? 2 : mains.length > 3 ? 1 : 2) - (lite && i === bestI ? 1 : 0));
        for (let j = 0; j < reps; j++) {
          const L = topL[(mi * 2 + j * 3 + 1) % topL.length], tH = L.ch * 0.94, du = (b.asp * tH) / L.rho;
          const uc = (TAU * (j + (mi + 0.5) / mains.length)) / reps + (rnd() - 0.5) * 0.25;
          const red = (num(a.profit) || 0) < 0;
          const lift = 0.014 + 0.0035 * (plates.length % 5);     /* each plate its own height: two that overlap never z-fight */
          tile(L, uc - du / 2, uc + du / 2, b, red ? 2 : 1, lift, 0.7 + mi * 0.06 + j * 0.03);
          const e = L.ext + lift, rc = (L.a0[0] + L.a1[0]) / 2 + L.nx * e, yc = (L.a0[1] + L.a1[1]) / 2 + L.ny * e;
          plates.push({ acct: i, L, uc, du, rc, yc });
        }
      });
      if (totB) for (let j = 0; j < (lite ? 1 : 2); j++) {
        const L = topL[(j * 5 + 3) % topL.length], tH = L.ch * 0.94, du = (totB.asp * tH) / L.rho, uc = Math.PI * j + 0.9;
        tile(L, uc - du / 2, uc + du / 2, totB, tot < 0 ? 2 : 1, 0.0155 + 0.0035 * j, 0.66 + j * 0.05);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2)); geo.setAttribute('aLoc', new THREE.Float32BufferAttribute(LOC, 2));
    geo.setAttribute('aTile', new THREE.Float32BufferAttribute(TL, 4)); geo.setAttribute('aLane', new THREE.Float32BufferAttribute(LN, 2));
    geo.setIndex(IDX);
    const U = {
      uMap: { value: atlas }, uT: { value: 0 }, uRot: { value: 0 }, uIntro: { value: 1 }, uL: { value: new THREE.Vector3(0.42, 1, 0.5).normalize() },
      uFogN: { value: 4 }, uFogF: { value: 8 }, uBg: { value: new THREE.Color(0.016, 0.016, 0.016) },
    };
    /* tones (linear; the core shows them through an sRGB blit): the reference is a DARK ring whose text is the light - slabs about as dark
     * as the room (sRGB ~40-75), grey text ~200, white lines blooming, reds muted. */
    const mat = new THREE.ShaderMaterial({
      uniforms: U, extensions: { derivatives: true },
      vertexShader: `attribute vec2 aLoc; attribute vec4 aTile; attribute vec2 aLane; uniform float uRot; uniform float uIntro;
        varying vec2 vUv; varying vec2 vLoc; varying vec4 vTile; varying vec3 vN; varying vec3 vW;
        void main(){ float a = uRot * aLane.x + aLane.y * uIntro, c = cos(a), s = sin(a);
          vec3 p = vec3(c * position.x - s * position.z, position.y, s * position.x + c * position.z);
          vec3 n = vec3(c * normal.x - s * normal.z, normal.y, s * normal.x + c * normal.z);
          vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; vN = mat3(modelMatrix) * n; vUv = uv; vLoc = aLoc; vTile = aTile;
          gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform sampler2D uMap; uniform float uT; uniform vec3 uL; uniform float uFogN; uniform float uFogF; uniform vec3 uBg;
        varying vec2 vUv; varying vec2 vLoc; varying vec4 vTile; varying vec3 vN; varying vec3 vW;
        void main(){
          vec3 m = texture2D(uMap, vUv).rgb;
          vec3 Nn = normalize(vN), V = normalize(cameraPosition - vW), L = normalize(uL);
          float dif = max(dot(Nn, L), 0.), ndv = max(dot(Nn, V), 0.), spec = pow(max(dot(Nn, normalize(L + V)), 0.), 22.);
          float lit = .12 + 1. * dif, kind = vTile.y;
          vec2 e = min(vLoc, 1. - vLoc), fw = fwidth(vLoc) * 1.5 + 1e-5;
          float aa = smoothstep(0., fw.x, e.x) * smoothstep(0., fw.y, e.y);     /* the tile's own edge melts into the groove (no stair steps) */
          float rim = smoothstep(0., .035, e.x) * smoothstep(0., .18, e.y);
          float pale = step(.955, vTile.x) * step(kind, .5);                   /* a few lit tiles, dark ink (the reference's bright slabs) */
          vec3 slab = vec3(mix(.018, .068, vTile.x * vTile.x)) * lit * mix(.55, 1., rim) + spec * .06;
          slab = mix(slab, vec3(.3) * (.3 + .8 * dif) * mix(.75, 1., rim) + spec * .14, pale);
          if (kind > 2.5) slab = vec3(.07, .006, .012) * (.3 + lit) * mix(.55, 1., rim) + spec * .05;
          float age = uT - vTile.z, on = smoothstep(0., .22, age), typed = step(vLoc.x, age * 2.6 - .3);
          float ph = fract(uT * .09 + vTile.w * 13.7);
          float fl = smoothstep(0., .012, ph) * (1. - smoothstep(.012, .06, ph)) * step(.6, fract(vTile.w * 7.31));
          float sh = .42 + .62 * lit;
          vec3 txt = m.r * vec3(.6) * sh * (1. + fl * 1.6) + m.g * vec3(1.75) * sh + m.b * vec3(.78, .05, .07) * sh;
          txt = mix(txt, vec3(.01) + m.b * vec3(.42, 0., .02), pale);
          float ink = min(1., (m.r + m.g + m.b) * 1.3) * typed;
          vec3 col = mix(slab, txt, ink);
          if (kind > .5 && kind < 1.5) {
            vec3 pl = vec3(.66) * (.42 + .62 * dif) + spec * .22;
            col = mix(pl * mix(.72, 1., rim), vec3(.01), min(1., (m.r + m.g) * 1.3) * typed);
            col = mix(col, vec3(.45, .02, .04), m.b * typed);
          } else if (kind > 1.5 && kind < 2.5) {
            vec3 pl = vec3(.22, .012, .022) * (.42 + .62 * dif) + spec * .08;
            col = mix(pl * mix(.72, 1., rim), vec3(1.5), ink);
          }
          col = mix(vec3(.004 + .01 * dif), col, aa);
          float fog = smoothstep(uFogN, uFogF, length(cameraPosition - vW));
          col = mix(col, uBg, fog * .78);
          col *= mix(.42, 1., smoothstep(0., .4, ndv));
          gl_FragColor = vec4(mix(vec3(.005 + .012 * dif), col, on), 1.); }`,
    });
    const ring = new THREE.Mesh(geo, mat); ring.frustumCulled = false; ring.renderOrder = 2; scene.add(ring);

    /* the dark core under the tiles (its facets line up with the lanes): the grooves between lanes and tiles */
    const coreGeo = new THREE.TorusGeometry(R0, r0 * 0.992, NL, lite ? 96 : 144); coreGeo.rotateX(-Math.PI / 2);
    const coreMat = new THREE.ShaderMaterial({
      uniforms: { uL: U.uL, uFogN: U.uFogN, uFogF: U.uFogF, uBg: U.uBg, uOn: { value: 0 } },
      vertexShader: `varying vec3 vN; varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = mat3(modelMatrix) * normal;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform vec3 uL; uniform float uFogN; uniform float uFogF; uniform vec3 uBg; uniform float uOn; varying vec3 vN; varying vec3 vW;
        void main(){ float dif = max(dot(normalize(vN), normalize(uL)), 0.); vec3 col = vec3(.004 + .012 * dif);
          col = mix(col, uBg, smoothstep(uFogN, uFogF, length(cameraPosition - vW)) * .7); gl_FragColor = vec4(col * uOn, 1.); }`,
    });
    const coreT = new THREE.Mesh(coreGeo, coreMat); coreT.renderOrder = 1; scene.add(coreT);

    /* the room: a dark grey studio falloff behind the ring (no hue) */
    const bgMat = new THREE.ShaderMaterial({
      uniforms: { uAsp: { value: ctx.w / ctx.h }, uC: { value: new THREE.Vector2(0.5, 0.62) } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, .9999, 1.); }',
      fragmentShader: `uniform float uAsp; uniform vec2 uC; varying vec2 vUv;
        void main(){ vec2 p = (vUv - uC) * vec2(uAsp, 1.); float r = length(p);
          gl_FragColor = vec4(vec3(mix(.024, .004, smoothstep(.05, .95, r))), 1.); }`,
      depthTest: false, depthWrite: false,
    });
    const bg = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), bgMat); bg.frustumCulled = false; bg.renderOrder = -100; scene.add(bg);

    /* the top strip + the rules card (the reference's "340,000 LINES" row and its code panel), every value from the data */
    const liveN = ((D.trades && D.trades.trades) || []).filter((x) => x && /^live\./.test(x.id || '') && !HIDE.test([x.bot, x.acct, x.an].join(' '))).length;
    const stats = [];
    if (A.length) stats.push([String(A.length), 'accounts'], [H.usd(tot, true), 'total', tot < 0 ? 'r' : 'w']);
    if (liveN) stats.push([String(liveN), 'live fills']);
    stats.push([H.int(lineCount), 'lines on the ring']);
    const card = rulesCard(D, H);
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const cards = [];
    function mkCard(draw, wd, ht) {
      const c = draw(wd, ht, dpr * 1.5), tx = new THREE.CanvasTexture(c); tx.minFilter = THREE.LinearFilter; tx.generateMipmaps = false;
      const m = new THREE.ShaderMaterial({
        uniforms: { map: { value: tx }, uOp: { value: 0 }, uRev: { value: 0 } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: `uniform sampler2D map; uniform float uOp; uniform float uRev; varying vec2 vUv;
          void main(){ vec4 c = texture2D(map, vUv); float v = step(vUv.x, uRev); float edge = v * smoothstep(uRev - .06, uRev, vUv.x) * step(uRev, .999);
            gl_FragColor = vec4(c.rgb + edge * .5, c.a * v * uOp); }`,
        transparent: true, depthWrite: false,
      });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m); mesh.renderOrder = -50; camera.add(mesh);
      const it = { mesh, m, tx, wd, ht }; cards.push(it); return it;
    }
    const stripC = mkCard((w, h, k) => drawStrip(stats, w, h, k), 358, 18);
    const codeC = card ? mkCard((w, h, k) => drawCode(card, w, h, k), 358, 16 + card.rows.length * 11 + 6) : null;

    /* labels: the best account and (when one is down) the worst, pinned to their plates as the ring turns */
    const tags = [];
    if (A.length) {
      for (const [i, cls] of [[bestI, ''], [worstI, 'is-dim']]) {
        if (i < 0) continue;
        const a = A[i], cand = plates.filter((p) => p.acct === i);
        if (!cand.length) continue;
        const txt = `${a.name} ${H.usd(num(a.profit), a.kind !== 'funded')}`;
        tags.push({ cand, h: ctx.label(txt, { cls }), left: null, bw: txt.length * 7.3 + 22 });
      }
    }

    /* framing: the ring in the upper ~60% on a phone (the HUD owns the bottom), right of the HUD on a desktop. A longer lens than a plain
     * 3D view (the reference's ring barely shrinks toward the back); the first shot is close, the ring wider than the phone, like the edit */
    const F = { fov: 34, cx: 0.5, cy: 0.36, dC: 5, dF: 7, look: -0.05, labTop: 0.13 };
    function layout(w, h) {
      const asp = w / h, k = H.smooth(0.7, 1.35, asp);
      F.fov = H.lerp(34, 30, k); F.cx = H.lerp(0.5, 0.645, k); F.cy = H.lerp(0.405, 0.45, k);
      const tn = Math.tan((F.fov * Math.PI) / 360), Wd = 2 * (R0 + r0);
      const dist = (fw, fh) => Math.max(Wd / fw / (2 * tn * asp), 2.55 / fh / (2 * tn));
      F.dC = dist(H.lerp(1.22, 0.56, k), H.lerp(0.98, 0.8, k)); F.dF = dist(H.lerp(0.95, 0.44, k), H.lerp(0.7, 0.58, k));
      camera.fov = F.fov; camera.aspect = asp;
      camera.setViewOffset(w, h, Math.round((0.5 - F.cx) * w), Math.round((0.5 - F.cy) * h), w, h);
      bgMat.uniforms.uAsp.value = asp; bgMat.uniforms.uC.value.set(F.cx, 1 - F.cy);
      /* cards: design px (left, top) -> camera space at depth 14 (behind the ring) */
      const zc = 14, hh = zc * tn, hw = hh * asp, ox = (0.5 - F.cx) * w, oy = (0.5 - F.cy) * h;
      const place = (it, x0, y0, wd, ht) => {
        if (!it) return;
        const fx = x0 + wd / 2 + ox, fy = y0 + ht / 2 + oy;
        it.mesh.position.set(((fx / w) * 2 - 1) * hw, (1 - (fy / h) * 2) * hh, -zc);
        it.mesh.scale.set((wd / w) * 2 * hw, (ht / h) * 2 * hh, 1);
      };
      const desk = asp > 1.1, gx = desk ? 40 : 16, cw = desk ? Math.min(460, w * 0.4) : w - 32;
      const sc = cw / 358;
      place(stripC, gx, desk ? 78 : 64, cw, 18 * sc);
      if (codeC) place(codeC, gx, (desk ? 78 : 64) + 22 * sc, cw, codeC.ht * sc);
      /* labels stay below the phone's top cards (their box sits 22 px over the dot); on a desktop the cards are off to the left */
      F.labTop = desk ? 0.1 : ((64 + 22 * sc + (codeC ? codeC.ht * sc : 0) + 34) / h);
    }
    layout(ctx.w, ctx.h);

    const tv = new THREE.Vector3(), tn3 = new THREE.Vector3(), tc = new THREE.Vector3(), tp = new THREE.Vector3();
    let W = ctx.w, Hh = ctx.h;
    return {
      scene, camera, bloom: { strength: 0.72, radius: 0.42, threshold: 0.72 },
      resize(w, h) { W = w; Hh = h; layout(w, h); },
      dispose() { atlas.dispose(); for (const c of cards) c.tx.dispose(); },
      update(t) {
        /* camera: the close hero shot (the reference's first frames), then a slow pull back and down to the whole ring, then it breathes */
        const k = H.easeInOut((t - 1.0) / 3.6), late = H.smooth(4.6, 8, t);
        const d = H.lerp(F.dC, F.dF, k) * (1 + 0.035 * Math.sin(t * 0.21) * late) * (1.06 - 0.06 * H.easeOut(t / 1.4));
        const el = ((H.lerp(32, 22, k) + 2.4 * Math.sin(t * 0.16) * late) * Math.PI) / 180;
        const az = 0.16 * Math.sin(t * 0.07) * late;
        camera.position.set(Math.sin(az) * Math.cos(el) * d, Math.sin(el) * d, Math.cos(az) * Math.cos(el) * d);
        camera.lookAt(0, F.look, 0); camera.updateMatrixWorld();
        /* the ring: spins in and settles, each lane at its own pace (a few drift slightly faster or slower), then turns slowly */
        const rot = -0.1 * t - 1.35 * Math.pow(1 - H.easeOut(t / 2.3), 2), intro = Math.pow(1 - H.easeOut(t / 1.9), 1.6);
        U.uT.value = t; U.uRot.value = rot; U.uIntro.value = intro;
        U.uFogN.value = d - 0.35; U.uFogF.value = d + 2.5;
        coreMat.uniforms.uOn.value = H.smooth(0, 0.3, t);
        for (let i = 0; i < cards.length; i++) {
          const c = cards[i], dl = 0.25 + i * 0.12;
          c.m.uniforms.uRev.value = H.easeOut((t - dl) / 0.6); c.m.uniforms.uOp.value = 0.92 * H.smooth(dl, dl + 0.2, t);
        }
        /* labels: the plate facing us best (front lanes first), only while it sits in the clear part of the screen; the second tag keeps
         * to the other half of the ring so the two never stack */
        let sx0 = -1, sy0 = -1;
        const syC = (1 - tp.set(0, F.look, 0).project(camera).y) / 2;   /* the ring's centre on screen: tags ride the far half only */
        for (let ti = 0; ti < tags.length; ti++) {
          const tg = tags[ti]; let bs = 0.25, bx = 0, by = 0, bz = 0, bsx = -1, bsy = 0, bp = null;
          for (const p of tg.cand) {
            const a = rot * p.L.spin + p.L.off * intro, u = p.uc + a, c = Math.cos(u), s = Math.sin(u);
            tv.set(p.rc * c, p.yc, p.rc * s); tn3.set(p.L.nx * c, p.L.ny, p.L.nx * s);
            tc.copy(camera.position).sub(tv).normalize();
            const f = tn3.dot(tc) + 0.25 * (tv.z / 1.5); if (f < bs) continue;
            const pr = tp.copy(tv).project(camera), sx = (pr.x + 1) / 2, sy = (1 - pr.y) / 2;
            if (sx < 0.08 || sx > 0.92 || sy < F.labTop || sy > Math.min(0.57, syC)) continue;
            if (sx0 >= 0 && Math.abs(sy - sy0) * Hh < 40 && Math.abs(sx - sx0) * W < 260) continue;
            bs = f; bx = tv.x; by = tv.y; bz = tv.z; bsx = sx; bsy = sy; bp = p;
          }
          if (bsx >= 0 && t > 1.3) {
            /* the dot goes on the plate's outer end and the box opens away from the plate, to whichever side it fits on screen */
            const p = bp, a = rot * p.L.spin + p.L.off * intro;
            let lx = 9, rx = -9, l3x = 0, l3y = 0, l3z = 0, r3x = 0, r3y = 0, r3z = 0;
            for (let q = 0; q < 2; q++) {
              const u = p.uc + (q - 0.5) * p.du + a, c = Math.cos(u), s = Math.sin(u);
              tv.set(p.rc * c, p.yc, p.rc * s); const qx = tp.copy(tv).project(camera).x;
              if (qx < lx) { lx = qx; l3x = tv.x; l3y = tv.y; l3z = tv.z; }
              if (qx > rx) { rx = qx; r3x = tv.x; r3y = tv.y; r3z = tv.z; }
            }
            const rpx = ((rx + 1) / 2) * W, lpx = ((lx + 1) / 2) * W, cpx = bsx * W;
            let left = false, okk = true;
            if (rpx + tg.bw < W - 6) tg.h.v.set(r3x, r3y, r3z);
            else if (lpx - tg.bw > 6) { left = true; tg.h.v.set(l3x, l3y, l3z); }
            else { tg.h.v.set(bx, by, bz); left = cpx + tg.bw > W - 6; okk = left ? cpx - tg.bw > 6 : true; }   /* long plate: from its middle */
            tg.h.show(okk); sx0 = bsx; sy0 = bsy;
            if (left !== tg.left) { tg.left = left; tg.h.el.classList.toggle('is-left', left); }
          } else tg.h.show(false);
        }
      },
    };
  },
};

/* ------------------------------------------------------------------------------------------------ the lines (all real) */
/* blocks: { lines: [[[text, tone], ...], ...], pri: 2 key | 1 | 0 filler, rep, red, acct, plate, total }; tone n grey | d dim | w white | r red */
function gather(D, H, A, lite) {
  const out = [];
  const T = (s, tn = 'n') => [String(s), tn];
  const add = (lines, pri, extra) => {
    const L = lines.filter((ln) => ln && ln.length).map((ln) => ln.filter((sg) => sg && sg[0] !== '' && sg[0] !== 'undefined' && sg[0] !== 'null'));
    if (!L.length || L.some((ln) => !ln.length) || L.some((ln) => ln.some((sg) => HIDE.test(sg[0])))) return null;
    const b = Object.assign({ lines: L, pri, rep: 1, red: false }, extra || {}); out.push(b); return b;
  };
  const para = (s, n, per, pri, tn, extra) => { const ls = wrap(s, n); for (let i = 0; i < ls.length; i += per) add(ls.slice(i, i + per).map((x) => [T(x, tn || 'n')]), pri, extra); };
  const usd = (x, sg) => H.usd(x, sg), pts = (x) => H.pts(x), R = (r) => (r == null ? '' : `${r >= 0 ? '+' : ''}${(+r).toFixed(2)}R`);

  /* the accounts, live from the PC */
  let tot = 0;
  A.forEach((a, i) => {
    const p = num(a.profit), funded = a.kind === 'funded', g = num(a.toGo); tot += p || 0;
    const goal = g == null ? '' : g > 0 ? `${usd(g)} ${a.goalWord || (funded ? 'to first payout' : 'to pass')}` : funded ? 'first payout reached' : 'target reached';
    add([[T(String(a.name).toUpperCase() + ' ', 'w'), T(usd(p, !funded), p < 0 ? 'r' : 'w')]], 2, { acct: i, plate: true, red: p < 0, rep: 0 });
    add([[T(a.name + ' ', 'n'), T(usd(p, !funded), p < 0 ? 'r' : 'w')], [T(goal)]], 2, { red: p < 0, rep: 2 });
    if (goal) add([[T(`${a.name} ${usd(p, !funded)} · ${goal}`, p < 0 ? 'r' : 'n')]], 1, { red: p < 0 });
    const det = [];
    if (num(a.goal) != null) det.push([T(funded ? 'payout line ' : 'pass line ', 'd'), T(usd(a.goal))]);
    if (num(a.room) != null) det.push([T('drawdown room ', 'd'), T(usd(a.room))]);
    if (num(a.today) != null) det.push([T('today ', 'd'), T(usd(a.today, true), a.today < 0 ? 'r' : 'n')]);
    if (det.length) add([[T(a.name)], ...det.slice(0, 2)], 1);
    const eq = Array.isArray(a.eq) ? a.eq.map(Number).filter(isFinite) : [];
    if (eq.length > 1) add([[T(`${a.name} equity`, 'd')], [T(eq.slice(-5).map((v) => H.int(v)).join(' '))]], 1);
    if (funded && g != null && num(a.goal) != null) {
      const nm = String(a.name).replace(/\s+funded$/i, '');
      add([[T(`${nm} first payout`, 'w')], [T(`$${FIRST_PAYOUT} at ${usd(a.goal)}`)], [T(g > 0 ? `${usd(g)} to go` : 'ready to ask', g > 0 ? 'n' : 'w')]], 2, { rep: 2 });
      add([[T(`${nm} payout `, 'd'), T(`$${FIRST_PAYOUT} at ${usd(a.goal)}`, 'w'), T(g > 0 ? ` · ${usd(g)} to go` : ' · ready to ask')]], 2, { rep: 2 });
    }
  });
  if (A.length) {
    add([[T(`${A.length} ACCOUNTS `, 'w'), T(usd(tot, true), tot < 0 ? 'r' : 'w')]], 2, { total: true, rep: 0 });
    add([[T(`${A.length} accounts `), T(usd(tot, true), tot < 0 ? 'r' : 'w')], [T('total profit, live from the PC', 'd')]], 2);
  }
  /* Monte Carlo odds (nq/core.json) */
  for (const m of (D.mc && D.mc.accounts) || []) {
    if (!m || HIDE.test(m.name)) continue;
    if (num(m.pass_odds) != null) add([[T(`${m.name} pass odds `), T(`${(+m.pass_odds).toFixed(1)}%`, 'w')], [T(`median ${m.pass_median} sessions -> ${md(m.pass_median_date)}`, 'd')], [T(`ruin ${m.ruin}% · ${m.n} runs`, 'd')]], 1);
    if (num(m.first_odds) != null) add([[T(`${m.name} 1st payout `), T(`${(+m.first_odds).toFixed(1)}%`, 'w')], [T(`median ${m.first_median} sessions -> ${md(m.first_median_date)}`, 'd')]], 1);
  }
  for (const s of (D.mc && D.mc.studies) || []) {
    if (!s || HIDE.test(s.title + s.id)) continue;
    add([[T(s.title, 'n')], [T(`pass ${s.pass_odds}% · median ${s.median_days} d`, 'd')], [T(`ruin ${s.ruin}% · DD p90 ${usd(s.dd_p90)}`, 'd')]], 1);
  }
  /* the next econ events */
  const B = D.src && D.src.brief, today = (B && B.day) || (D.asof ? String(D.asof).slice(0, 10) : '');
  for (const e of (D.econ || []).filter((x) => x && x.title && (!today || String(x.date) >= today))) {
    add([[T(`${wd(e.date)} ${md(e.date)} ${e.time} ET`, 'd')], ...wrap(e.title, 24).slice(0, 2).map((x) => [T(x, e.impact === 'high' ? 'w' : 'n')])], 2);
    add([[T(`${md(e.date)} ${e.time} `, 'd'), T(wrap(e.title, 30)[0], e.impact === 'high' ? 'w' : 'n')]], 1);
  }
  /* the room's levels */
  for (const l of D.levels || []) {
    if (!l || num(l.px) == null) continue;
    add([[T(String(l.k).toUpperCase() + ' ', 'w'), T(pts(l.px))], [T(l.label || '', 'd')]], 2);
    add([[T(`levels.${l.k} `, 'd'), T(pts(l.px))]], 1);
  }
  /* the brief. One snapshot: the room's own levels win. The brief's PDH/PDL (and its "where price is" line built on them) can come from
   * another "prior day" (the cloud bars a half session behind), so they are left out whenever the room carries its own. */
  const roomK = new Set((D.levels || []).map((l) => String(l && l.k).toLowerCase()));
  if (B) {
    if (B.headline) { for (const s of String(B.headline).split(/(?<=\.)\s+/)) add(wrap(s, 34).slice(0, 2).map((x) => [T(x, 'w')]), 2); }
    const mk = B.market || {};
    if (mk.where_text && !roomK.has('pdh')) para(mk.where_text, 28, 3, 1);
    for (const [nm, x] of [['VIX', mk.vix], ['VXN', mk.vxn]]) if (x && num(x.value) != null) {
      add([[T(`${nm} `), T(String(x.value), 'w'), T(` ${x.band || ''}`, 'd')], [T(`day move ${Math.round(x.day_move_pts)} pts`, 'd')]], 2);
      add([[T(`${nm.toLowerCase()}.band `, 'd'), T(String(x.band || x.value), 'w'), T(` ${Math.round(x.day_move_pts)} pts/day`)]], 1);
    }
    if (num(mk.atr_pts) != null) add([[T('ATR 14d '), T(`${Math.round(mk.atr_pts)} pts`, 'w')]], 1);
    for (const l of mk.levels || []) if (l && num(l.price) != null && !roomK.has(String(l.name).toLowerCase())) add([[T(`${l.name} `, 'w'), T(pts(l.price))], [T(`${l.dist_pts > 0 ? '+' : ''}${Math.round(l.dist_pts)} pts from price`, 'd')]], 1);
    const nt = B.news && B.news.next_tier1;
    if (nt && nt.event) add([[T('next Tier-1', 'd')], [T(nt.event, 'w')], [T(`${md(nt.date)} ${nt.time} ET · in ${nt.in_days} days`)]], 2);
    if (B.bias) { add([[T('brief.bias ', 'd'), T(String(B.bias.call || '—'), 'w')]], 1); if (B.bias.verdict) para(B.bias.verdict, 30, 3, 0); }
    for (const bt of B.bots || []) {
      if (!bt || HIDE.test(String(bt.name) + String(bt.id))) continue;
      add([[T(bt.name, 'w')], [T((bt.windows || []).map((w) => `${w.from}-${w.to}`).join(' ') + ` ET · max ${bt.max_trades}/day`, 'd')]], 1);
      for (const c of clauses(bt.waiting_for)) {
        const key = /^stop\b|target\b/i.test(c);
        para(c, 28, 2, key ? 2 : 1, key ? 'w' : 'n', { rep: key ? 2 : 1 });
      }
      if (bt.news_rule) para(bt.news_rule, 30, 3, 0);
    }
    for (const s of (B.notes || []).concat(B.market_brain || [])) para(s, 30, 3, 0);
  }
  /* the LIT regime */
  const G = D.regime;
  if (G && G.regime) {
    add([[T('regime ', 'd'), T(String(G.regime).toUpperCase(), 'w')], [T(`ATR ${G.atr_today} vs normal ${G.atr_normal}`)], [T(`x${G.atr_ratio} · ${G.atr_basis || ''}`, 'd')]], 2);
    add([[T('lit.regime ', 'd'), T(String(G.regime).toUpperCase(), 'w'), T(` · ATR x${G.atr_ratio}`)]], 2);
    if (num(G.killed_pct) != null) add([[T(`killed ${G.killed_pct}% of ${G.candidates} setups`)], [T(`normal ${G.killed_normal_pct}% · drought ${G.killed_drought_pct}%`, 'd')]], 1);
    if (num(G.tpw) != null) { const low = G.design_lo != null && G.tpw < G.design_lo; add([[T(`LIT ${G.trades_20} trades / ${G.sessions} sessions`)], [T(`${G.tpw} a week · design ${G.design_lo}-${G.design_hi}`, low ? 'r' : 'n')]], 2, { red: low }); }
    if (G.line) para(G.line, 26, 2, 1);
    for (const r of (G.atr_series || []).slice().reverse()) if (r && r.length > 1) add([[T(`${md(r[0])} ATR `, 'd'), T(String(r[1]))]], 0);
  }
  /* the edge per bot */
  const E = D.edge && D.edge.bots;
  if (E) for (const k of Object.keys(E)) {
    const e = E[k]; if (!e || HIDE.test(k + ' ' + e.name)) continue;
    const bad = (num(e.usd_month) != null && e.usd_month < 0) || /red/i.test(String(e.light));
    add([[T(`${e.name} PF `), T(String(e.pf), bad ? 'r' : 'w'), T(` · win ${e.win}%`)], [T(`${e.tpw} a week · `), T(`${usd(e.usd_month, true)}/month`, bad ? 'r' : 'w')], [T(`${e.light} · ${e.n} trades · ${e.sessions} sessions`, 'd')]], 2, { red: bad, rep: 2 });
    add([[T(`edge.${k}.pf `, 'd'), T(String(e.pf), bad ? 'r' : 'w')]], 1, { red: bad });
    add([[T(`${e.name} PF `), T(String(e.pf), bad ? 'r' : 'w'), T(` · ${e.tpw}/wk · `, 'd'), T(`${usd(e.usd_month, true)}/mo`, bad ? 'r' : 'w')]], 2, { red: bad });
    if (e.basis) para(e.basis, 30, 2, 0);
  }
  /* trades: every live fill, then the newest backtest trades */
  const TR = (D.trades && D.trades.trades) || [];
  const ok = (x) => x && !HIDE.test([x.bot, x.acct, x.an].join(' '));
  for (const x of TR.filter((x) => ok(x) && /^live\./.test(x.id || '')).reverse()) {
    /* a losing trade keeps its red figure; the red slabs stay for the accounts, the edge and the leaks (red is the accent, not the floor) */
    add([[T(`${md(x.day)} ${x.hm} `, 'd'), T(`${x.side} ${x.bot}${x.m ? ' ' + x.m : ''}`), T(x.an ? ` ${x.an}` : '', 'd')], [T(usd(x.usd, true), x.usd < 0 ? 'r' : 'w'), T(` ${x.k} ${R(x.r)}`)]], 1);
    add([[T(`live ${md(x.day)} ${x.bot} `, 'd'), T(usd(x.usd, true), x.usd < 0 ? 'r' : 'n'), T(` ${x.k}`, 'd')]], 0);
  }
  for (const x of TR.filter((x) => ok(x) && /^backtest\./.test(x.id || '')).slice(-(lite ? 60 : 150)).reverse()) {
    add([[T('bt ', 'd'), T(`${md(x.day)} ${x.hm} ${x.side} ${x.bot} ${x.k} `), T(R(x.r), x.r < 0 ? 'r' : 'n')]], 0);
  }
  /* the leak ledger */
  const LK = D.leaks;
  if (LK) {
    if (LK.line) para(LK.line, 28, 3, 1, 'n', { red: true });
    const s = LK.since_live;
    if (s) {
      add([[T('since live ', 'd'), T(`leaked ${usd(s.leaked, true)}`, 'r')], [T(`windfall ${usd(s.windfall, true)}`)], [T(`net ${usd(s.net, true)}`, 'w')]], 2);
      for (const x of s.top || []) if (x && num(x.usd) != null) add([[T(x.bucket)], [T(md(x.day) + ' ', 'd'), T(usd(x.usd, true), x.usd < 0 ? 'r' : 'n')]], 1, { red: x.usd < 0 });
    }
  }
  /* sessions, the volume shelf, VIX closes, the newest 1-minute bars */
  for (const s of (D.sessions || []).slice().reverse()) {
    add([[T(`${md(s.d)} NQ `, 'd'), T(`H ${pts(s.h)} L ${pts(s.l)}`)], [T(`C ${pts(s.c)} `), T(`POC ${pts(s.poc)}`, 'd')]], 0);
    add([[T(`${md(s.d)} POC `, 'd'), T(pts(s.poc))]], 0);
  }
  const vp = D.vp;
  if (vp && Array.isArray(vp.vol)) {
    vp.vol.map((v, i) => [v, vp.lo + i * vp.step]).sort((a, b) => b[0] - a[0]).slice(0, lite ? 8 : 16)
      .forEach(([v, p]) => add([[T('vol @ ', 'd'), T(pts(p) + ' '), T(H.int(v), 'd')]], 0));
  }
  const vx = D.daily && D.daily.vix && D.daily.vix.rows ? D.daily.vix.rows.slice(-20).reverse() : [];
  for (const r of vx) add([[T(`VIX ${md(r[0])} `, 'd'), T((+r[1]).toFixed(2))]], 0);
  const m1 = D.nq1 || [], st = 6;
  for (let i = m1.length - 1, n = 0; i >= 0 && n < (lite ? 60 : 170); i -= st, n++) {
    const b = m1[i], ch = b.c - b.o;
    add([[T(H.et(b.t) + ' ', 'd'), T(pts(b.c) + ' '), T(`${ch >= 0 ? '+' : ''}${ch.toFixed(2)}`, ch < 0 ? 'r' : 'n')]], 0);
  }
  return out;
}

/* the rules card: Zlarior's own rule text from the brief (no paraphrase: clauses with the brackets dropped) + the edge of each bot */
function rulesCard(D, H) {
  const B = D.src && D.src.brief, lit = B && (B.bots || []).find((b) => b && b.id === 'lit');
  const rows = [];
  if (lit && lit.waiting_for) {
    const cs = clauses(lit.waiting_for).map((c) => c.replace(/\s*\([^)]*\)/g, '').trim());
    for (const c of cs) if (/^a sweep|^entry|^stop\b|^target/i.test(c)) rows.push([c, /^stop\b|^target/i.test(c) ? 'w' : 'n']);
  }
  const E = D.edge && D.edge.bots;
  if (E) for (const k of Object.keys(E)) {
    const e = E[k]; if (!e || HIDE.test(k + ' ' + e.name)) continue;
    const bad = (num(e.usd_month) != null && e.usd_month < 0) || /red/i.test(String(e.light));
    rows.push([`${e.name} PF ${e.pf} · ${e.tpw}/wk · ${H.usd(e.usd_month, true)}/mo`, bad ? 'r' : 'w', `# ${e.light}`]);
  }
  if (!rows.length) return null;
  return { head: `${lit ? lit.name : 'the bots'} / rules from the brief${B && B.day ? ' · ' + md(B.day) : ''}`, rows: rows.slice(0, 6) };
}
function drawStrip(items, W, Hh, k) {
  const c = document.createElement('canvas'); c.width = Math.round(W * k); c.height = Math.round(Hh * k);
  const g = c.getContext('2d'); g.scale(k, k); g.textBaseline = 'middle';
  let x = 0; const y = Hh / 2 - 1;
  for (const [v, key, tn] of items) {
    g.font = `700 8.5px ${MONO}`; g.fillStyle = tn === 'r' ? '#ff5c6c' : '#f2f2f2'; g.fillText(v, x, y); x += g.measureText(v).width + 4;
    g.font = `600 7px ${MONO}`; g.fillStyle = '#8c8c8c'; const kk = key.toUpperCase(); g.fillText(kk, x, y + 0.5); x += g.measureText(kk).width + 14;
    if (x > W) break;
  }
  g.fillStyle = 'rgba(255,255,255,.16)'; g.fillRect(0, Hh - 1.5, W, 0.7);
  return c;
}
function drawCode(card, W, Hh, k) {
  const c = document.createElement('canvas'); c.width = Math.round(W * k); c.height = Math.round(Hh * k);
  const g = c.getContext('2d'); g.scale(k, k); g.textBaseline = 'middle';
  g.fillStyle = 'rgba(16,16,16,.86)'; g.fillRect(0, 0, W, Hh);
  g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1; g.strokeRect(0.5, 0.5, W - 1, Hh - 1);
  g.font = `600 6.5px ${MONO}`; g.fillStyle = '#b8454f'; g.fillText(fit(g, card.head.toUpperCase(), W - 12), 6, 8);
  card.rows.forEach(([txt, tn, cm], i) => {
    const y = 20 + i * 11;
    g.font = `500 7px ${MONO}`; g.fillStyle = '#4a4a4a'; g.fillText(String(i + 1).padStart(2, '0'), 6, y);
    g.fillStyle = '#2c2c2c'; g.fillRect(20, y - 4, 1, 8);
    g.font = `${tn === 'w' ? 600 : 500} 7.5px ${MONO}`; g.fillStyle = tn === 'r' ? '#ff5c6c' : tn === 'w' ? '#ffffff' : '#c4c4c4';
    let room = W - 34;
    if (cm) { g.font = `600 7px ${MONO}`; const cw = g.measureText(cm).width; g.fillText(cm, W - 8 - cw, y); room -= cw + 10; g.font = `${tn === 'w' ? 600 : 500} 7.5px ${MONO}`; }
    g.fillText(fit(g, txt, room), 26, y);
  });
  return c;
}
function fit(g, s, maxW) { if (g.measureText(s).width <= maxW) return s; while (s.length > 1 && g.measureText(s + '…').width > maxW) s = s.slice(0, -1); return s + '…'; }
/* split a rule sentence on , ; . at bracket depth 0 (so "(at least 1.5R, banked at 8R)" stays whole) */
function clauses(s) {
  const out = [], str = String(s || ''); let depth = 0, cur = '';
  for (let i = 0; i < str.length; i++) {
    const ch = str[i];
    if (ch === '(') depth++; else if (ch === ')') depth = Math.max(0, depth - 1);
    if (depth === 0 && (ch === ';' || ch === ',' || (ch === '.' && (i === str.length - 1 || str[i + 1] === ' ')))) { if (cur.trim()) out.push(cur.trim()); cur = ''; continue; }
    cur += ch;
  }
  if (cur.trim()) out.push(cur.trim());
  return out;
}
function wrap(s, n) {
  const out = []; let cur = '';
  for (const w of String(s || '').split(/\s+/).filter(Boolean)) {
    if (!cur) cur = w; else if ((cur + ' ' + w).length <= n) cur += ' ' + w; else { out.push(cur); cur = w; }
    while (cur.length > n) { out.push(cur.slice(0, n)); cur = cur.slice(n); }
  }
  if (cur) out.push(cur);
  return out;
}
/* weekday of a 'YYYY-MM-DD' (Sakamoto; no clock involved) */
function wd(ymd) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(ymd || '')); if (!m) return '';
  let y = +m[1]; const mo = +m[2], d = +m[3], t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]; if (mo < 3) y -= 1;
  return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][(y + Math.floor(y / 4) - Math.floor(y / 100) + Math.floor(y / 400) + t[mo - 1] + d) % 7];
}
